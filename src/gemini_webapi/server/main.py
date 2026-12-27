from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .auth import http_auth_middleware
from .mcp_app import build_mcp
from .settings import ServerSettings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gemini web API — MCP server (stdio or HTTP) with optional OpenAI-compatible endpoints",
    )
    parser.add_argument(
        "--transport",
        choices=("stdio", "http"),
        default="stdio",
        help="MCP transport (default: stdio). OpenAI /v1/* routes are HTTP-only.",
    )
    parser.add_argument("--host", help="HTTP bind host (default: GEMINI_SERVER_HOST or 127.0.0.1)")
    parser.add_argument("--port", type=int, help="HTTP bind port (default: GEMINI_SERVER_PORT or 8765)")
    parser.add_argument(
        "--cookies-json",
        type=str,
        help="Path to Google cookies JSON (or set GEMINI_COOKIES_JSON)",
    )
    args = parser.parse_args(argv)

    settings = ServerSettings.from_env()
    overrides = {}
    if args.cookies_json:
        overrides["cookies_json"] = Path(args.cookies_json).expanduser()
    if args.host:
        overrides["host"] = args.host
    if args.port:
        overrides["port"] = args.port
    if overrides:
        settings = replace(settings, **overrides)

    mcp = build_mcp(settings)

    if args.transport == "stdio":
        mcp.run(transport="stdio")
        return 0

    middleware = http_auth_middleware(settings)
    mcp.run(
        transport="http",
        host=settings.host,
        port=settings.port,
        middleware=middleware,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
