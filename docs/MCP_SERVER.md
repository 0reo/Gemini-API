<!-- generated-by: gsd-doc-writer -->

# MCP Server & OpenAI Gateway

The `gemini_webapi.server` package exposes Google Gemini web access as an [MCP](https://modelcontextprotocol.io/) server (for Cursor and other MCP clients) and, in HTTP mode, as a minimal OpenAI-compatible API.

## Install

Server dependencies are optional:

```bash
pip install -e ".[server]"
```

This pulls in `fastmcp` (≥3.1) and `uvicorn` (≥0.30). Python ≥3.10 is required.

## Quick start

### Authentication (Gemini account)

The server uses the same cookie-based auth as the library CLI. Set one of:

- `GEMINI_COOKIES_JSON` — path to a cookies JSON file (recommended), or
- `GEMINI_SECURE_1PSID` and optionally `GEMINI_SECURE_1PSIDTS`

See [Cookie Setup](../README.md#cookie-setup) in the README for how to export cookies from [gemini.google.com](https://gemini.google.com).

### stdio (Cursor / local MCP)

No HTTP API key is required. MCP speaks over stdin/stdout.

```bash
export GEMINI_COOKIES_JSON="$HOME/.config/gemini/cookies.json"

# Either entry point:
gemini-webapi-server --transport stdio
python -m gemini_webapi.server --transport stdio
```

### HTTP (MCP + OpenAI shim)

HTTP mode **requires** `GEMINI_SERVER_API_KEY` at startup. Every HTTP request (MCP and `/v1/*`) must send `Authorization: Bearer <key>`.

```bash
export GEMINI_COOKIES_JSON="$HOME/.config/gemini/cookies.json"
export GEMINI_SERVER_API_KEY="change-me-to-a-long-random-secret"

gemini-webapi-server --transport http --host 127.0.0.1 --port 8765
```

Default bind: `127.0.0.1:8765` (overridable via `GEMINI_SERVER_HOST` / `GEMINI_SERVER_PORT` or `--host` / `--port`).

| Surface | Method | Path |
|---------|--------|------|
| MCP (streamable HTTP) | POST | `/mcp` |
| OpenAI models | GET | `/v1/models` |
| OpenAI chat | POST | `/v1/chat/completions` |

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_COOKIES_JSON` | Yes* | — | Path to Google cookies JSON file |
| `GEMINI_SECURE_1PSID` | Yes* | — | `__Secure-1PSID` cookie value (if not using JSON file) |
| `GEMINI_SECURE_1PSIDTS` | No | — | `__Secure-1PSIDTS` cookie value |
| `GEMINI_SERVER_API_KEY` | HTTP only | — | Bearer token for all HTTP routes; startup fails if unset in HTTP mode |
| `GEMINI_SERVER_HOST` | No | `127.0.0.1` | HTTP bind address |
| `GEMINI_SERVER_PORT` | No | `8765` | HTTP bind port |
| `GEMINI_UPLOAD_ROOTS` | No | current working directory | Comma- or `PATH`-separated directories allowed for `image_path` uploads |
| `GEMINI_MAX_UPLOAD_BYTES` | No | `20971520` (20 MiB) | Max size for local image uploads via `gemini_generate` |
| `GEMINI_PROXY` / `HTTPS_PROXY` | No | — | Outbound HTTP proxy |
| `GEMINI_REQUEST_TIMEOUT` | No | `300` | Gemini client request timeout (seconds) |
| `GEMINI_PERSIST_COOKIES` | No | `1` | Write refreshed cookies back to `GEMINI_COOKIES_JSON` on shutdown (`0`/`false`/`no` to disable) |
| `GEMINI_VERBOSE` | No | off | Enable debug logging (`1`/`true`/`yes`) |

\*At least `GEMINI_COOKIES_JSON` or `GEMINI_SECURE_1PSID` must be set.

CLI override: `--cookies-json PATH` sets the cookies file path.

## MCP tools (15)

All tools return JSON strings (serialized with `orjson`).

| Tool | Access | Description |
|------|--------|-------------|
| `gemini_generate` | write | Single-turn generation; optional `image_path`, `model`, `temporary` |
| `gemini_chat_send` | write | Send a follow-up in an existing `chat_id` |
| `gemini_chat_list` | read | List recent conversations |
| `gemini_chat_read` | read | Read history for a `chat_id` (`max_turns` default 20) |
| `gemini_chat_delete` | destructive | Delete a conversation |
| `gemini_models_list` | read | List models for the authenticated account |
| `gemini_account_inspect` | read | Probe account capabilities and feature flags |
| `gemini_research_start` | write | Create and start a deep-research plan |
| `gemini_research_status` | read | Check if deep research has finished |
| `gemini_research_result` | read | Fetch the latest deep-research report |
| `gemini_research_run` | write | Plan, run, wait, and return result (`timeout_seconds` default 1800) |
| `gemini_gems_list` | read | List custom gems (`include_hidden` optional) |
| `gemini_gem_create` | write | Create a custom gem |
| `gemini_gem_update` | write | Update an existing gem |
| `gemini_gem_delete` | destructive | Delete a custom gem |

## OpenAI-compatible client

Point any OpenAI SDK or HTTP client at the HTTP server. Streaming is supported when `"stream": true`.

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8765/v1",
    api_key="change-me-to-a-long-random-secret",  # same as GEMINI_SERVER_API_KEY
)

# List models
print(client.models.list())

# Chat completion (non-streaming)
response = client.chat.completions.create(
    model="gemini-2.5-flash",
    messages=[{"role": "user", "content": "Hello"}],
)
print(response.choices[0].message.content)

# Streaming
stream = client.chat.completions.create(
    model="gemini-2.5-flash",
    messages=[{"role": "user", "content": "Count to five"}],
    stream=True,
)
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

`POST /v1/chat/completions` maps the OpenAI `messages` array to a single prompt and calls `generate_content` (or `generate_content_stream`). Responses include a `gemini` field with full Gemini metadata on non-streaming completions.

Model names must match those returned by `GET /v1/models` or `gemini_models_list`.

## Security

### HTTP bearer auth (fail closed)

- `GEMINI_SERVER_API_KEY` must be set before HTTP transport starts; otherwise the process exits with an error.
- `BearerAuthMiddleware` applies to **all** HTTP routes, including MCP (`/mcp`) and OpenAI (`/v1/*`).
- Requests without a matching `Authorization: Bearer <key>` header receive `401` with `{"error": "Unauthorized"}`.
- stdio transport does not use this key — it is intended for trusted local use (e.g. Cursor).

### Local image uploads (`gemini_generate`)

When `image_path` is provided, `upload_guard.resolve_allowed_image` validates the file before upload:

- Path must resolve to a regular file under an allowed root (`GEMINI_UPLOAD_ROOTS`, default: cwd).
- Extension must be an image: `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.bmp`, `.svg`.
- MIME type (when detectable) must start with `image/`.
- Size must not exceed `GEMINI_MAX_UPLOAD_BYTES`.
- Blocked filenames: `.env`, `credentials.json`, `secrets.json`, `id_rsa`, `id_ed25519`, `known_hosts`, and any name starting with `.env`.
- Blocked directory components: `.ssh`, `.gnupg`, `.aws`, `.config`.

Bind HTTP to `127.0.0.1` unless you intentionally expose the server on a network interface, and use a strong random API key.

## Cursor wiring

The repo includes a ready-made MCP config at `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "gemini-webapi": {
      "command": "python",
      "args": ["-m", "gemini_webapi.server", "--transport", "stdio"],
      "env": {
        "PYTHONPATH": "${workspaceFolder}/src",
        "GEMINI_COOKIES_JSON": "${env:GEMINI_COOKIES_JSON}"
      }
    }
  }
}
```

Set `GEMINI_COOKIES_JSON` in your shell environment before opening Cursor. `PYTHONPATH` points at the local `src/` tree so the server runs from a dev checkout without a separate install.

### MCP development skills

Vendored Cursor skills live under `.cursor/skills/` (from [anthropics/mcp-server-dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/mcp-server-dev)):

- `build-mcp-server` — MCP server design and HTTP deployment patterns
- `build-mcp-app` — interactive MCP UI widgets
- `build-mcpb` — local stdio MCPB packaging

See `.cursor/skills/mcp-server-dev/README.md` for the upstream index.

## Package layout

```
src/gemini_webapi/server/
├── main.py          # CLI entry (gemini-webapi-server)
├── mcp_app.py       # FastMCP app and 15 tools
├── openai_api.py    # /v1/models, /v1/chat/completions
├── auth.py          # Bearer middleware and HTTP startup guard
├── upload_guard.py  # image_path validation
├── settings.py      # Environment configuration
├── runtime.py       # GeminiClient lifecycle
├── cookies.py       # Cookie JSON load/persist
└── serialize.py     # Tool response serialization
```
