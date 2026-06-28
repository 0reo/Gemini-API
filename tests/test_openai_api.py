"""Tests for OpenAI-compatible HTTP shim helpers and handlers."""

from __future__ import annotations

import asyncio
import base64
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from gemini_webapi.exceptions import UsageLimitExceeded
from gemini_webapi.server.openai_api import handle_chat_completions, openai_models_payload
from gemini_webapi.server.openai_helpers import (
    chat_completion_payload,
    exception_to_http,
    finish_reason,
    parse_messages,
    resolve_temporary,
)
from gemini_webapi.server.runtime import GeminiRuntime
from gemini_webapi.server.settings import ServerSettings
from gemini_webapi.types import Candidate, ModelOutput


def _settings(tmp_path: Path | None = None) -> ServerSettings:
    base = ServerSettings.from_env()
    return ServerSettings(
        cookies_json=base.cookies_json,
        secure_1psid=base.secure_1psid,
        secure_1psidts=base.secure_1psidts,
        proxy=base.proxy,
        request_timeout=base.request_timeout,
        persist_cookies=base.persist_cookies,
        verbose=base.verbose,
        host=base.host,
        port=base.port,
        api_key=base.api_key or "test-key",
        upload_roots=(tmp_path.resolve(),) if tmp_path else base.upload_roots,
        max_upload_bytes=base.max_upload_bytes,
        openai_temporary=True,
    )


def _runtime(client: MagicMock | None = None) -> GeminiRuntime:
    settings = _settings()
    return GeminiRuntime(
        settings=settings,
        client=client or MagicMock(),
        json_cookies={},
    )


def _output(text: str) -> ModelOutput:
    return ModelOutput(
        metadata=["c_test", "r_test", "rc_test"],
        candidates=[Candidate(rcid="rc_test", text=text)],
    )


def test_parse_messages_flattens_system_and_user():
    prompt, files = parse_messages(
        [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"},
        ],
        _settings(),
    )
    assert "system: You are helpful." in prompt
    assert "user: Hello" in prompt
    assert files == []


def test_parse_messages_decodes_image_url_data_uri():
    png = b"\x89PNG\r\n\x1a\n" + b"x" * 8
    b64 = base64.b64encode(png).decode("ascii")
    prompt, files = parse_messages(
        [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Describe this"},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }
        ],
        _settings(),
    )
    assert "Describe this" in prompt
    assert len(files) == 1
    assert files[0] == png


def test_parse_messages_rejects_http_image_url():
    with pytest.raises(ValueError, match="data:image"):
        parse_messages(
            [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": "https://example.com/a.png"},
                        }
                    ],
                }
            ],
            _settings(),
        )


def test_resolve_temporary_defaults_true():
    settings = _settings()
    assert resolve_temporary({}, settings) is True


def test_resolve_temporary_honors_body_flag():
    settings = _settings()
    assert resolve_temporary({"temporary": False}, settings) is False
    assert resolve_temporary({"extra_body": {"temporary": False}}, settings) is False


def test_finish_reason_length_when_max_tokens_exceeded():
    output = _output("word " * 100)
    assert finish_reason(output, max_completion_tokens=10) == "length"


def test_finish_reason_stop_when_under_limit():
    output = _output("short reply")
    assert finish_reason(output, max_completion_tokens=100) == "stop"


def test_chat_completion_payload_shape():
    output = _output("Hello")
    payload = chat_completion_payload(
        output,
        "gemini-3-flash",
        prompt="user: Hi",
        max_completion_tokens=100,
    )
    assert payload["object"] == "chat.completion"
    assert payload["choices"][0]["message"]["content"] == "Hello"
    assert payload["choices"][0]["finish_reason"] == "stop"
    assert payload["usage"]["completion_tokens"] >= 1
    assert payload["gemini"]["text"] == "Hello"


def test_exception_to_http_maps_usage_limit():
    status, payload = exception_to_http(UsageLimitExceeded("limit hit"))
    assert status == 429
    assert payload["error"]["type"] == "rate_limit_error"


def test_handle_chat_completions_non_streaming():
    async def run():
        client = MagicMock()
        client.generate_content = AsyncMock(return_value=_output("Done"))
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {
                "model": "gemini-3-flash",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )
        body = json.loads(response.body)
        assert body["choices"][0]["message"]["content"] == "Done"
        client.generate_content.assert_awaited_once()
        kwargs = client.generate_content.await_args.kwargs
        assert kwargs["temporary"] is True
        assert kwargs["model"] == "gemini-3-flash"

    asyncio.run(run())


def test_handle_chat_completions_passes_files_from_image_url():
    async def run():
        png = b"\x89PNG\r\n\x1a\n" + b"x" * 8
        b64 = base64.b64encode(png).decode("ascii")
        client = MagicMock()
        client.generate_content = AsyncMock(return_value=_output("seen"))
        runtime = _runtime(client)

        await handle_chat_completions(
            runtime,
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Look"},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{b64}"},
                            },
                        ],
                    }
                ],
            },
        )
        kwargs = client.generate_content.await_args.kwargs
        assert kwargs["files"] == [png]

    asyncio.run(run())


def test_handle_chat_completions_requires_messages():
    async def run():
        runtime = _runtime()
        response = await handle_chat_completions(runtime, {"messages": []})
        assert response.status_code == 400

    asyncio.run(run())


def test_handle_chat_completions_maps_upstream_errors():
    async def run():
        client = MagicMock()
        client.generate_content = AsyncMock(side_effect=UsageLimitExceeded("limit"))
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "Hi"}]},
        )
        assert response.status_code == 429

    asyncio.run(run())


def test_handle_chat_completions_streaming_chunks():
    async def run():
        async def fake_stream(*args, **kwargs):
            yield _output("Hel")
            final = _output("Hello")
            final.candidates[0].text_delta = "lo"
            yield final

        client = MagicMock()
        client.generate_content_stream = fake_stream
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {
                "messages": [{"role": "user", "content": "Count"}],
                "stream": True,
            },
        )
        chunks = []
        async for part in response.body_iterator:
            chunks.append(part if isinstance(part, str) else part.decode("utf-8"))
        text = "".join(chunks)
        assert "chat.completion.chunk" in text
        assert "[DONE]" in text

    asyncio.run(run())


def test_openai_models_payload_uses_model_name():
    client = MagicMock()
    model = MagicMock()
    model.model_name = "gemini-3-flash"
    client.list_models.return_value = [model]
    runtime = _runtime(client)
    payload = openai_models_payload(runtime)
    assert payload["data"][0]["id"] == "gemini-3-flash"
