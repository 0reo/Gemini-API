from __future__ import annotations

import json
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Iterator

from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse

from ..exceptions import TimeoutError as GeminiTimeoutError
from .openai_helpers import (
    chat_completion_payload,
    exception_to_http,
    finish_reason,
    openai_error_payload,
    parse_messages,
    resolve_max_completion_tokens,
    resolve_request_timeout,
    resolve_temporary,
)
from .runtime import GeminiRuntime
from .session_gate import ServiceBusyError
from .session_health import readiness_http_code


def _runtime_from_mcp(mcp) -> GeminiRuntime:
    result = getattr(mcp, "_lifespan_result", None) or {}
    runtime = result.get("runtime")
    if runtime is None:
        raise RuntimeError("Gemini runtime is not initialized yet")
    return runtime


def _busy_response(retry_after: int) -> JSONResponse:
    return JSONResponse(
        openai_error_payload(
            "Server busy serving another Gemini request",
            "server_busy",
        ),
        status_code=503,
        headers={"Retry-After": str(retry_after)},
    )


def openai_models_payload(runtime: GeminiRuntime) -> dict[str, Any]:
    models = runtime.gemini.list_models() or []
    created = int(time.time())
    return {
        "object": "list",
        "data": [
            {
                "id": m.model_name,
                "object": "model",
                "created": created,
                "owned_by": "google-gemini-web",
            }
            for m in models
        ],
    }


def health_payload(runtime: GeminiRuntime) -> tuple[dict[str, Any], int]:
    status = runtime.health_status()
    state = status.get("state", "ready")
    return {"status": state, **status}, readiness_http_code(state)


async def ready_payload(
    runtime: GeminiRuntime,
    *,
    probe_timeout: float,
) -> tuple[dict[str, Any], int]:
    try:
        status = await runtime.probe_upstream(probe_timeout)
    except Exception as exc:
        http_status, payload = exception_to_http(exc)
        return (
            {
                "status": "probe_failed",
                **runtime.health_status(),
                "probe_error": payload["error"],
            },
            http_status,
        )
    state = status.get("state", "ready")
    if status.get("probe") == "skipped_busy":
        return status, 503
    return status, readiness_http_code(state)


@contextmanager
def materialized_uploads(attachments) -> Iterator[list[Path] | None]:
    """Write validated attachments to real files for the duration of one request.

    generate_content() names in-memory uploads `input_<random>.txt`, which would
    send a PDF as text/plain. Writing them out under their validated filenames
    keeps the extension -- and therefore the content type -- intact.
    """
    if not attachments:
        yield None
        return
    with tempfile.TemporaryDirectory(prefix="gemini-upload-") as tmpdir:
        paths = []
        for index, attachment in enumerate(attachments):
            # Preserve the upload name even when multiple files share it.
            target = Path(tmpdir) / str(index) / attachment.filename
            target.parent.mkdir()
            target.write_bytes(attachment.data)
            paths.append(target)
        yield paths


async def _stream_chat_events(
    runtime: GeminiRuntime,
    request: Request | None,
    *,
    prompt: str,
    attachments,
    model,
    temporary: bool,
    max_completion_tokens: int | None,
    request_timeout: float | None,
) -> AsyncIterator[str]:
    completion_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"
    last_output = None
    effective_timeout = request_timeout or runtime.settings.request_timeout
    started = time.time()

    async with runtime.pool.acquire("openai-chat-stream", wait=False) as worker:
        # Starlette can resume the generator in a different task after the first
        # chunk. Keep the worker explicit so no ContextVar token spans a yield.
        runtime._sync_cookies_to_worker(worker)
        async with runtime.temporary_timeout(request_timeout, worker=worker):
            # The temp files must outlive the whole stream: generate_content_stream
            # is lazy, so it uploads on first iteration, not at creation.
            with materialized_uploads(attachments) as file_args:
                async for output in worker.client.generate_content_stream(
                    prompt,
                    files=file_args,
                    model=model,
                    temporary=temporary,
                ):
                    if request is not None and await request.is_disconnected():
                        await runtime.abort_upstream(worker)
                        await runtime.reinit_session(worker)
                        return
                    if time.time() - started > effective_timeout:
                        await runtime.abort_upstream(worker)
                        await runtime.reinit_session(worker)
                        raise GeminiTimeoutError(
                            f"Request exceeded timeout ({effective_timeout}s)"
                        )
                    last_output = output
                    if output.text_delta:
                        payload = {
                            "id": completion_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": str(model),
                            "choices": [
                                {
                                    "index": 0,
                                    "delta": {"content": output.text_delta},
                                    "finish_reason": None,
                                }
                            ],
                        }
                        yield f"data: {json.dumps(payload)}\n\n"

    reason = finish_reason(
        last_output,
        max_completion_tokens=max_completion_tokens,
    )
    finish = {
        "id": completion_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": str(model),
        "choices": [{"index": 0, "delta": {}, "finish_reason": reason}],
    }
    yield f"data: {json.dumps(finish)}\n\n"
    yield "data: [DONE]\n\n"


async def handle_chat_completions(
    runtime: GeminiRuntime,
    body: dict[str, Any],
    request: Request | None = None,
) -> JSONResponse | StreamingResponse:
    messages = body.get("messages") or []
    if not messages:
        return JSONResponse(
            openai_error_payload("messages is required", "invalid_request_error"),
            status_code=400,
        )

    try:
        model = body.get("model")
        if model is not None and not isinstance(model, str):
            raise ValueError("model must be a string")
        stream = body.get("stream", False)
        if not isinstance(stream, bool):
            raise ValueError("stream must be a boolean")
        if "extra_body" in body and not isinstance(body["extra_body"], dict):
            raise ValueError("extra_body must be an object")
        prompt, attachments = parse_messages(messages, runtime.settings)
        max_completion_tokens = resolve_max_completion_tokens(body)
        temporary = resolve_temporary(body, runtime.settings)
        request_timeout = resolve_request_timeout(body)
    except ValueError as exc:
        return JSONResponse(
            openai_error_payload(str(exc), "invalid_request_error"),
            status_code=400,
        )

    # None means "let Google pick"; the deprecated Model enum is no longer needed.
    model = model or None
    disconnect = request.is_disconnected if request is not None else None

    if stream:
        try:
            await runtime.ensure_can_generate()
            stream_gen = _stream_chat_events(
                runtime,
                request,
                prompt=prompt,
                attachments=attachments,
                model=model,
                temporary=temporary,
                max_completion_tokens=max_completion_tokens,
                request_timeout=request_timeout,
            )
            first_chunk = await stream_gen.__anext__()
        except ServiceBusyError as exc:
            return _busy_response(exc.retry_after)
        except StopAsyncIteration:
            return JSONResponse(
                openai_error_payload("Empty streaming response", "upstream_error"),
                status_code=502,
            )
        except Exception as exc:
            status, payload = exception_to_http(exc)
            return JSONResponse(payload, status_code=status)

        async def replay_stream():
            yield first_chunk
            async for chunk in stream_gen:
                yield chunk

        return StreamingResponse(replay_stream(), media_type="text/event-stream")

    try:
        with materialized_uploads(attachments) as file_args:
            output = await runtime.run_session_work(
                "openai-chat",
                lambda: runtime.gemini.generate_content(
                    prompt,
                    files=file_args,
                    model=model,
                    temporary=temporary,
                ),
                wait=False,
                timeout=request_timeout,
                on_disconnect=disconnect,
            )
    except ServiceBusyError as exc:
        return _busy_response(exc.retry_after)
    except Exception as exc:
        status, payload = exception_to_http(exc)
        return JSONResponse(payload, status_code=status)

    return JSONResponse(
        chat_completion_payload(
            output,
            str(model),
            prompt=prompt,
            max_completion_tokens=max_completion_tokens,
        )
    )


def register_openai_routes(mcp) -> None:
    """Attach OpenAI-compatible routes (HTTP transport only)."""

    @mcp.custom_route("/healthz", methods=["GET"])
    async def healthz(request: Request) -> JSONResponse:
        runtime = _runtime_from_mcp(mcp)
        payload, code = health_payload(runtime)
        return JSONResponse(payload, status_code=code)

    @mcp.custom_route("/readyz", methods=["GET"])
    async def readyz(request: Request) -> JSONResponse:
        runtime = _runtime_from_mcp(mcp)
        timeout = runtime.settings.health_probe_timeout
        payload, code = await ready_payload(runtime, probe_timeout=timeout)
        return JSONResponse(payload, status_code=code)

    @mcp.custom_route("/v1/models", methods=["GET"])
    async def list_models(request: Request) -> JSONResponse:
        runtime = _runtime_from_mcp(mcp)
        return JSONResponse(openai_models_payload(runtime))

    @mcp.custom_route("/v1/chat/completions", methods=["POST"])
    async def chat_completions(request: Request):
        runtime = _runtime_from_mcp(mcp)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                openai_error_payload("Invalid JSON body", "invalid_request_error"),
                status_code=400,
            )
        if not isinstance(body, dict):
            return JSONResponse(
                openai_error_payload("Request body must be a JSON object", "invalid_request_error"),
                status_code=400,
            )
        return await handle_chat_completions(runtime, body, request=request)
