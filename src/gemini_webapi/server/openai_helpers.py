from __future__ import annotations

import base64
import io
import re
import time
import uuid
from typing import Any

from ..exceptions import (
    APIError,
    AuthError,
    GeminiError,
    ModelInvalidError,
    TemporarilyBlockedError,
    TimeoutError as GeminiTimeoutError,
    UsageLimitExceededError,
)
from ..types import ModelOutput
from .session_gate import ServiceBusyError
from .settings import ServerSettings
from .upload_guard import validate_image_bytes

_DATA_URI_RE = re.compile(
    r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.+)$",
    re.DOTALL,
)


def openai_error_payload(message: str, error_type: str) -> dict[str, Any]:
    return {"error": {"message": message, "type": error_type}}


def exception_to_http(exc: BaseException) -> tuple[int, dict[str, Any]]:
    if isinstance(exc, ServiceBusyError):
        return 503, openai_error_payload(str(exc), "server_busy")
    if isinstance(exc, AuthError):
        return 401, openai_error_payload(str(exc) or "Authentication failed", "auth_error")
    if isinstance(exc, UsageLimitExceededError):
        return 429, openai_error_payload(str(exc), "rate_limit_error")
    if isinstance(exc, TemporarilyBlockedError):
        return 429, openai_error_payload(str(exc), "rate_limit_error")
    if isinstance(exc, GeminiTimeoutError):
        return 504, openai_error_payload(str(exc), "timeout")
    if isinstance(exc, ModelInvalidError):
        return 400, openai_error_payload(str(exc), "invalid_request_error")
    if isinstance(exc, ValueError):
        return 400, openai_error_payload(str(exc), "invalid_request_error")
    if isinstance(exc, APIError):
        return 502, openai_error_payload(str(exc), "upstream_error")
    if isinstance(exc, GeminiError):
        return 502, openai_error_payload(str(exc), "upstream_error")
    return 500, openai_error_payload(str(exc) or "Internal server error", "server_error")


def parse_messages(
    messages: list[dict[str, Any]],
    settings: ServerSettings,
) -> tuple[str, list[bytes | io.BytesIO]]:
    """Flatten OpenAI chat messages to a prompt and optional image attachments."""
    parts: list[str] = []
    files: list[bytes | io.BytesIO] = []

    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if isinstance(content, list):
            text_bits: list[str] = []
            for part in content:
                if not isinstance(part, dict):
                    continue
                part_type = part.get("type")
                if part_type == "text":
                    text_bits.append(part.get("text", ""))
                elif part_type == "image_url":
                    image_url = part.get("image_url") or {}
                    url = image_url.get("url", "") if isinstance(image_url, dict) else ""
                    if not url:
                        raise ValueError("image_url content part requires a url")
                    files.append(_decode_image_url(url, settings))
            content = "\n".join(text_bits)
        parts.append(f"{role}: {content}")

    return "\n\n".join(parts), files


def _decode_image_url(url: str, settings: ServerSettings) -> bytes:
    if url.startswith("data:"):
        match = _DATA_URI_RE.match(url.strip())
        if not match:
            raise ValueError("Invalid image data URI; expected data:image/...;base64,...")
        mime, payload = match.group(1), match.group(2)
        try:
            data = base64.b64decode(payload, validate=True)
        except Exception as exc:
            raise ValueError("Invalid base64 in image_url data URI") from exc
        validate_image_bytes(data, mime, settings)
        return data
    raise ValueError(
        "Only data:image/...;base64,... image_url values are supported on /v1/chat/completions"
    )


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
        raise ValueError(f"Invalid boolean value: {value!r}")
    return bool(value)


def resolve_temporary(body: dict[str, Any], settings: ServerSettings) -> bool:
    if "temporary" in body:
        return _parse_bool(body["temporary"])
    extra = body.get("extra_body")
    if isinstance(extra, dict) and "temporary" in extra:
        return _parse_bool(extra["temporary"])
    return settings.openai_temporary


def resolve_max_completion_tokens(body: dict[str, Any]) -> int | None:
    for key in ("max_completion_tokens", "max_tokens"):
        value = body.get(key)
        if value is not None:
            try:
                return int(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{key} must be an integer") from exc
    return None


def resolve_request_timeout(body: dict[str, Any]) -> float | None:
    """Per-request timeout override (seconds). Falls back to client init timeout."""
    for source in (body, body.get("extra_body")):
        if not isinstance(source, dict):
            continue
        if "gemini_request_timeout" not in source:
            continue
        value = source["gemini_request_timeout"]
        try:
            timeout = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("gemini_request_timeout must be a number") from exc
        if timeout <= 0:
            raise ValueError("gemini_request_timeout must be positive")
        return timeout
    return None


def estimate_token_count(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


def finish_reason(
    output: ModelOutput | None,
    *,
    max_completion_tokens: int | None = None,
    truncated: bool = False,
) -> str:
    if truncated:
        return "length"
    if output is None:
        return "stop"
    candidate = output.candidates[output.chosen]
    if candidate.completed is False:
        return "length"
    text = output.text or ""
    if max_completion_tokens is not None and estimate_token_count(text) >= max_completion_tokens:
        return "length"
    return "stop"


def usage_payload(
    prompt: str,
    output: ModelOutput | None,
) -> dict[str, int]:
    prompt_tokens = estimate_token_count(prompt)
    completion_tokens = estimate_token_count(output.text if output else "")
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }


def chat_completion_payload(
    output: ModelOutput | None,
    model: str,
    *,
    prompt: str = "",
    max_completion_tokens: int | None = None,
    truncated: bool = False,
) -> dict[str, Any]:
    text = output.text if output else ""
    from .serialize import model_output_to_dict

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": finish_reason(
                    output,
                    max_completion_tokens=max_completion_tokens,
                    truncated=truncated,
                ),
            }
        ],
        "usage": usage_payload(prompt, output),
        "gemini": model_output_to_dict(output),
    }
