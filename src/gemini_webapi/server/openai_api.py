from __future__ import annotations

import json
import time
import uuid
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse

from ..constants import Model
from .openai_helpers import (
    chat_completion_payload,
    exception_to_http,
    finish_reason,
    openai_error_payload,
    parse_messages,
    resolve_max_completion_tokens,
    resolve_temporary,
)
from .runtime import GeminiRuntime


def _runtime_from_mcp(mcp) -> GeminiRuntime:
    result = getattr(mcp, "_lifespan_result", None) or {}
    runtime = result.get("runtime")
    if runtime is None:
        raise RuntimeError("Gemini runtime is not initialized yet")
    return runtime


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


async def handle_chat_completions(
    runtime: GeminiRuntime,
    body: dict[str, Any],
) -> JSONResponse | StreamingResponse:
    messages = body.get("messages") or []
    if not messages:
        return JSONResponse(
            openai_error_payload("messages is required", "invalid_request_error"),
            status_code=400,
        )

    try:
        prompt, files = parse_messages(messages, runtime.settings)
        max_completion_tokens = resolve_max_completion_tokens(body)
        temporary = resolve_temporary(body, runtime.settings)
    except ValueError as exc:
        return JSONResponse(
            openai_error_payload(str(exc), "invalid_request_error"),
            status_code=400,
        )

    model = body.get("model") or Model.UNSPECIFIED
    stream = bool(body.get("stream"))
    file_args = files or None

    if stream:

        async def event_stream():
            completion_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"
            accumulated = ""
            last_output = None
            try:
                async with runtime.request_lock:
                    async for output in runtime.gemini.generate_content_stream(
                        prompt,
                        files=file_args,
                        model=model,
                        temporary=temporary,
                    ):
                        last_output = output
                        if output.text_delta:
                            accumulated += output.text_delta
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
            except Exception as exc:
                status, payload = exception_to_http(exc)
                yield f"data: {json.dumps({'error': payload['error'], 'status': status})}\n\n"
                yield "data: [DONE]\n\n"
                return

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

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    try:
        async with runtime.request_lock:
            output = await runtime.gemini.generate_content(
                prompt,
                files=file_args,
                model=model,
                temporary=temporary,
            )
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
        return await handle_chat_completions(runtime, body)
