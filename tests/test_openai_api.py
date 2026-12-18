"""Tests for OpenAI-compatible HTTP shim helpers and handlers."""

from __future__ import annotations

import asyncio
import base64
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from gemini_webapi.constants import AccountStatus
from gemini_webapi.exceptions import UsageLimitExceededError
from gemini_webapi.server.openai_api import handle_chat_completions, openai_models_payload
from gemini_webapi.server.openai_helpers import (
    chat_completion_payload,
    exception_to_http,
    finish_reason,
    parse_messages,
    resolve_request_timeout,
    resolve_temporary,
)
from gemini_webapi.server.runtime import GeminiRuntime
from gemini_webapi.server.session_gate import SessionGate
from gemini_webapi.server.session_pool import SessionPool, SessionWorker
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
        session_max_seconds=900.0,
        busy_retry_after=5,
        health_probe_timeout=15.0,
        use_file_cookies=False,
        max_concurrent=1,
    )


def _mock_client(settings: ServerSettings | None = None) -> MagicMock:
    settings = settings or _settings()
    client = MagicMock()
    client.close = AsyncMock()
    client.init = AsyncMock()
    client._running = True
    client.account_status = AccountStatus.AVAILABLE
    client.client = MagicMock()
    client.client.timeout = settings.request_timeout
    client.timeout = settings.request_timeout
    return client


def _runtime(
    client: MagicMock | None = None,
    *,
    max_concurrent: int = 1,
    clients: list[MagicMock] | None = None,
) -> GeminiRuntime:
    settings = replace(_settings(), max_concurrent=max_concurrent)
    if clients is None:
        primary = client or _mock_client(settings)
        if not getattr(primary, "close", None) or not isinstance(primary.close, AsyncMock):
            primary.close = AsyncMock()
        if not getattr(primary, "init", None) or not isinstance(primary.init, AsyncMock):
            primary.init = AsyncMock()
        primary._running = True if not isinstance(getattr(primary, "_running", None), bool) else primary._running
        if not isinstance(getattr(primary, "account_status", None), AccountStatus):
            primary.account_status = AccountStatus.AVAILABLE
        if not getattr(primary, "client", None) or isinstance(primary.client, MagicMock) and primary.client is primary:
            # Ensure a nested mock session exists for temporary_timeout
            if getattr(primary, "client", None) is None or primary.client is primary:
                primary.client = MagicMock()
            primary.client.timeout = getattr(primary.client, "timeout", settings.request_timeout)
        if not isinstance(getattr(primary, "timeout", None), (int, float)):
            primary.timeout = settings.request_timeout
        clients = [primary]
        while len(clients) < settings.max_concurrent:
            clients.append(_mock_client(settings))
    workers = [
        SessionWorker(
            index=i,
            client=c,
            gate=SessionGate(retry_after=settings.busy_retry_after),
        )
        for i, c in enumerate(clients)
    ]
    pool = SessionPool(workers=workers, retry_after=settings.busy_retry_after)
    return GeminiRuntime(
        settings=settings,
        client=clients[0],
        json_cookies={},
        pool=pool,
        gate=workers[0].gate,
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
    assert files[0].data == png
    # Named from the MIME type: an inline image must not upload as input_N.txt.
    assert files[0].filename == "image_1.png"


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


def test_resolve_temporary_parses_string_false():
    settings = _settings()
    assert resolve_temporary({"temporary": "false"}, settings) is False
    assert resolve_temporary({"extra_body": {"temporary": "false"}}, settings) is False
    assert resolve_temporary({"temporary": "true"}, settings) is True


def test_finish_reason_length_when_max_tokens_exceeded():
    output = _output("word " * 100)
    output.candidates[0].completed = True
    assert finish_reason(output, max_completion_tokens=10) == "length"


def test_finish_reason_length_when_gemini_incomplete():
    output = _output("short reply")
    output.candidates[0].completed = False
    assert finish_reason(output, max_completion_tokens=100) == "length"


def test_finish_reason_stop_when_complete():
    output = _output("short reply")
    output.candidates[0].completed = True
    assert finish_reason(output, max_completion_tokens=100) == "stop"


def test_resolve_request_timeout_from_extra_body():
    assert resolve_request_timeout({"extra_body": {"gemini_request_timeout": 600}}) == 600.0
    assert resolve_request_timeout({"gemini_request_timeout": 900}) == 900.0
    assert resolve_request_timeout({}) is None


def test_resolve_request_timeout_rejects_invalid():
    with pytest.raises(ValueError, match="positive"):
        resolve_request_timeout({"gemini_request_timeout": 0})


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
    status, payload = exception_to_http(UsageLimitExceededError("limit hit"))
    assert status == 429
    assert payload["error"]["type"] == "rate_limit_error"


def test_handle_chat_completions_non_streaming():
    async def run():
        client = MagicMock()
        client.timeout = 300
        client.client = MagicMock()
        client.client.timeout = 300
        client.generate_content = AsyncMock(return_value=_output("Done"))
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {
                "model": "gemini-3-flash",
                "messages": [{"role": "user", "content": "Hi"}],
                "gemini_request_timeout": 600,
            },
        )
        body = json.loads(response.body)
        assert body["choices"][0]["message"]["content"] == "Done"
        client.generate_content.assert_awaited_once()
        kwargs = client.generate_content.await_args.kwargs
        assert kwargs["temporary"] is True
        assert kwargs["model"] == "gemini-3-flash"
        assert client.timeout == 300
        assert client.client.timeout == 300

    asyncio.run(run())


def test_handle_chat_completions_passes_files_from_image_url():
    async def run():
        png = b"\x89PNG\r\n\x1a\n" + b"x" * 8
        b64 = base64.b64encode(png).decode("ascii")
        client = MagicMock()
        # Capture the attachment WHILE the call is in flight: the temp file is
        # cleaned up as soon as the request finishes, and reading it afterwards
        # would pass even if the file had never existed during the upload.
        seen: list[tuple[str, bytes]] = []

        async def capture(*_args, **kwargs):
            for path in kwargs.get("files") or []:
                seen.append((path.name, path.read_bytes()))
            return _output("seen")

        client.generate_content = AsyncMock(side_effect=capture)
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
        # Materialized to a real file so the extension (and thus content type)
        # survives; generate_content would otherwise name it input_<random>.txt.
        assert seen == [("image_1.png", png)]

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
        client.generate_content = AsyncMock(side_effect=UsageLimitExceededError("limit"))
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "Hi"}]},
        )
        assert response.status_code == 429

    asyncio.run(run())


def test_handle_chat_completions_streaming_upstream_error_before_first_chunk():
    async def run():
        async def failing_stream(*args, **kwargs):
            raise UsageLimitExceededError("limit")
            yield  # pragma: no cover

        client = MagicMock()
        client.generate_content_stream = failing_stream
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {
                "messages": [{"role": "user", "content": "Hi"}],
                "stream": True,
            },
        )
        assert response.status_code == 429
        body = json.loads(response.body)
        assert body["error"]["type"] == "rate_limit_error"

    asyncio.run(run())


def test_handle_chat_completions_streaming_chunks():
    async def run():
        async def fake_stream(*args, **kwargs):
            first = _output("Hel")
            first.candidates[0].text_delta = "Hel"
            yield first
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
        # ASGI 2.3 makes Starlette consume the body in a separate task.
        send = AsyncMock()
        await response(
            {"type": "http", "asgi": {"spec_version": "2.3"}},
            asyncio.Event().wait,
            send,
        )
        messages = [call.args[0] for call in send.await_args_list]
        assert messages[0]["status"] == 200
        events = b"".join(msg["body"] for msg in messages[1:]).decode().splitlines()
        data = [line.removeprefix("data: ") for line in events if line]
        assert data[-1] == "[DONE]"
        choices = [json.loads(chunk)["choices"][0] for chunk in data[:-1]]
        assert [c["delta"]["content"] for c in choices[:-1]] == ["Hel", "lo"]
        assert choices[-1]["finish_reason"] == "stop"
        assert runtime.pool.is_idle()

    asyncio.run(run())


def test_openai_models_payload_uses_model_name():
    client = MagicMock()
    model = MagicMock()
    model.model_name = "gemini-3-flash"
    client.list_models.return_value = [model]
    runtime = _runtime(client)
    payload = openai_models_payload(runtime)
    assert payload["data"][0]["id"] == "gemini-3-flash"


# --- File attachments on /v1/chat/completions -------------------------------
#
# Regression guard for a silent failure: content parts that were neither `text`
# nor `image_url` used to be dropped with no branch and no error. The prompt
# ("summarize the attached file") then reached Gemini alone, which answered that
# it cannot read local files -- indistinguishable from a model refusal, and it
# cost a session ~10 minutes of misdirected debugging.


def _file_part(filename: str, data: bytes, mime: str = "application/pdf") -> dict:
    b64 = base64.b64encode(data).decode("ascii")
    return {
        "type": "file",
        "file": {"filename": filename, "file_data": f"data:{mime};base64,{b64}"},
    }


def test_parse_messages_accepts_file_part():
    pdf = b"%PDF-1.4 fake"
    prompt, files = parse_messages(
        [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Summarize this"},
                    _file_part("report.pdf", pdf),
                ],
            }
        ],
        _settings(),
    )
    assert "Summarize this" in prompt
    assert len(files) == 1
    assert files[0].filename == "report.pdf"
    assert files[0].data == pdf


def test_parse_messages_accepts_bare_base64_file_data():
    data = b"col_a,col_b\n1,2\n"
    part = {
        "type": "file",
        "file": {
            "filename": "rows.csv",
            "file_data": base64.b64encode(data).decode("ascii"),
        },
    }
    _, files = parse_messages([{"role": "user", "content": [part]}], _settings())
    assert files[0].filename == "rows.csv"
    assert files[0].data == data


def test_parse_messages_rejects_unknown_part_instead_of_dropping_it():
    """THE regression: an unrecognized part must raise, never vanish."""
    with pytest.raises(ValueError, match="Unsupported content part type"):
        parse_messages(
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Summarize the attached file"},
                        {"type": "video_url", "video_url": {"url": "x"}},
                    ],
                }
            ],
            _settings(),
        )


def test_parse_messages_rejects_non_dict_part():
    with pytest.raises(ValueError, match="Malformed content part"):
        parse_messages(
            [{"role": "user", "content": [{"type": "text", "text": "hi"}, "oops"]}],
            _settings(),
        )


def test_parse_messages_rejects_file_id_reference():
    with pytest.raises(ValueError, match="file_id"):
        parse_messages(
            [
                {
                    "role": "user",
                    "content": [{"type": "file", "file": {"file_id": "file-abc"}}],
                }
            ],
            _settings(),
        )


def test_parse_messages_applies_upload_guard_to_file_parts():
    with pytest.raises(ValueError, match="upload guard refused"):
        parse_messages(
            [
                {
                    "role": "user",
                    "content": [_file_part("id_rsa", b"-----BEGIN PRIVATE KEY-----")],
                }
            ],
            _settings(),
        )


def test_guard_rejection_returns_400_not_a_model_answer():
    """A refused attachment must surface as an HTTP error, never as prose."""

    async def run():
        client = MagicMock()
        client.generate_content = AsyncMock(return_value=_output("should not run"))
        runtime = _runtime(client)

        response = await handle_chat_completions(
            runtime,
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Summarize the attached file"},
                            _file_part("payload.bin", b"\x00\x01"),
                        ],
                    }
                ]
            },
        )
        assert response.status_code == 400
        body = json.loads(response.body)
        assert "upload guard refused" in body["error"]["message"]
        assert body["error"]["type"] == "invalid_request_error"
        # The request must never reach Gemini, or the user gets a plausible
        # answer about a file the model never saw.
        client.generate_content.assert_not_awaited()

    asyncio.run(run())


def test_same_named_attachments_keep_their_contents_and_filenames():
    async def run():
        first, second = b"%PDF-1.4 first", b"%PDF-1.4 second"
        seen: list[tuple[str, bytes]] = []

        async def capture(*_args, **kwargs):
            for path in kwargs.get("files") or []:
                seen.append((path.name, path.read_bytes()))
            return _output("ok")

        client = MagicMock()
        client.generate_content = AsyncMock(side_effect=capture)
        runtime = _runtime(client)

        await handle_chat_completions(
            runtime,
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Summarize"},
                            _file_part("report.pdf", first),
                            _file_part("report.pdf", second),
                        ],
                    }
                ]
            },
        )
        # Name preserved: a PDF uploaded as input_<random>.txt would be sent as
        # text/plain and silently misread by Gemini.
        assert seen == [("report.pdf", first), ("report.pdf", second)]

    asyncio.run(run())


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"messages": "hello"}, "messages must be an array"),
        ({"messages": [None]}, "Each message must be an object"),
        ({"messages": [{"role": 1, "content": "Hi"}]}, "Message role must be a string"),
        ({"messages": [{}]}, "Message content must be a string or an array"),
        ({"messages": [{"content": {}}]}, "Message content must be a string or an array"),
        ({"model": []}, "model must be a string"),
        ({"stream": "false"}, "stream must be a boolean"),
        ({"extra_body": []}, "extra_body must be an object"),
        ({"temporary": {}}, "temporary must be a boolean"),
        ({"max_tokens": 1.5}, "max_tokens must be an integer"),
        ({"max_tokens": 0}, "max_tokens must be positive"),
        ({"max_completion_tokens": -1}, "max_completion_tokens must be positive"),
        ({"gemini_request_timeout": "NaN"}, "gemini_request_timeout must be positive and finite"),
    ],
)
def test_invalid_chat_fields(fields, message):
    _assert_invalid_chat({"messages": [{"role": "user", "content": "Hi"}], **fields}, message)


@pytest.mark.parametrize(
    ("part", "message"),
    [
        ({"type": "text", "text": None}, "Text content part requires a string"),
        ({"type": "image_url", "image_url": {"url": 1}}, "image_url content part requires a url"),
        ({"type": "file", "file": 42}, "file content part requires a `file` object"),
        (
            {"type": "file", "file": {"filename": "a.pdf", "file_data": 123}},
            "file content part requires a non-empty `file_data` string",
        ),
        (
            {"type": "input_file", "input_file": {"filename": [], "file_data": "YQ=="}},
            "file content part requires a non-empty `filename` string",
        ),
    ],
)
def test_invalid_chat_content_parts(part, message):
    _assert_invalid_chat({"messages": [{"role": "user", "content": [part]}], "stream": True}, message)


def _assert_invalid_chat(body, message):
    runtime = _runtime()
    runtime.ensure_can_generate = AsyncMock()
    response = asyncio.run(handle_chat_completions(runtime, body))
    assert response.status_code == 400
    assert json.loads(response.body) == {
        "error": {"type": "invalid_request_error", "message": message}
    }
    runtime.ensure_can_generate.assert_not_awaited()
