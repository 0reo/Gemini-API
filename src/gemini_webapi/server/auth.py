from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .settings import ServerSettings

def validate_http_startup(settings: ServerSettings) -> None:
    """HTTP mode must authenticate every request; fail closed at startup."""
    if not (settings.api_key and settings.api_key.strip()):
        raise SystemExit(
            "HTTP transport requires GEMINI_SERVER_API_KEY.\n"
            "Set a strong bearer token and send Authorization: Bearer <key> on every request.\n"
            "Use --transport stdio for local Cursor/IDE use without HTTP auth."
        )


def bearer_token_ok(request: Request, api_key: str) -> bool:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return False
    return auth.split(" ", 1)[1].strip() == api_key


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Require Authorization: Bearer on all HTTP routes (MCP + OpenAI)."""

    def __init__(self, app, *, api_key: str):
        super().__init__(app)
        self._api_key = api_key

    async def dispatch(self, request: Request, call_next):
        if not bearer_token_ok(request, self._api_key):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return await call_next(request)


def http_auth_middleware(settings: ServerSettings) -> list[Middleware]:
    validate_http_startup(settings)
    return [Middleware(BearerAuthMiddleware, api_key=settings.api_key)]
