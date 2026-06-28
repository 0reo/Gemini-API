from __future__ import annotations

import json
import time
import uuid
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse

from ..constants import Model
from .runtime import GeminiRuntime
from .serialize import model_output_to_dict


def _runtime_from_mcp(mcp) -> GeminiRuntime:
    result = getattr(mcp, "_lifespan_result", None) or {}
    runtime = result.get("runtime")
    if runtime is None:
        raise RuntimeError("Gemini runtime is not initialized yet")
    return runtime


def _openai_models(runtime: GeminiRuntime) -> dict[str, Any]:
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


def _messages_to_prompt(messages: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if isinstance(content, list):
            text_bits = [
                p.get("text", "")
                for p in content
                if isinstance(p, dict) and p.get("type") == "text"
            ]
            content = "\n".join(text_bits)
        parts.append(f"{role}: {content}")
    return "\n\n".join(parts)


def _chat_completion_payload(output, model: str) -> dict[str, Any]:
    text = output.text if output else ""
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        "gemini": model_output_to_dict(output),
    }


def register_openai_routes(mcp) -> None:
    """Attach OpenAI-compatible routes (HTTP transport only)."""

    @mcp.custom_route("/v1/models", methods=["GET"])
    async def list_models(request: Request) -> JSONResponse:
        runtime = _runtime_from_mcp(mcp)
        return JSONResponse(_openai_models(runtime))

    @mcp.custom_route("/v1/chat/completions", methods=["POST"])
    async def chat_completions(request: Request):
        runtime = _runtime_from_mcp(mcp)
        body = await request.json()
        messages = body.get("messages") or []
        if not messages:
            return JSONResponse(
                {
                    "error": {
                        "message": "messages is required",
                        "type": "invalid_request",
                    }
                },
                status_code=400,
            )

        model = body.get("model") or Model.UNSPECIFIED
        stream = bool(body.get("stream"))
        prompt = _messages_to_prompt(messages)

        if stream:

            async def event_stream():
                async for output in runtime.gemini.generate_content_stream(
                    prompt,
                    model=model,
                ):
                    if output.text_delta:
                        payload = {
                            "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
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
                finish = {
                    "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": str(model),
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                }
                yield f"data: {json.dumps(finish)}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(event_stream(), media_type="text/event-stream")

        output = await runtime.gemini.generate_content(prompt, model=model)
        return JSONResponse(_chat_completion_payload(output, str(model)))
