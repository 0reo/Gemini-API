

# MCP Server & OpenAI Gateway

The `gemini_webapi.server` package exposes Google Gemini web access as an [MCP](https://modelcontextprotocol.io/) server (for Cursor and other MCP clients) and, in HTTP mode, as a minimal OpenAI-compatible API.

## Install

Server dependencies are optional:

```bash
pip install -e ".[server]"
```

For **browser-cookie3** authentication (read cookies from your local browser — recommended for local Cursor use):

```bash
pip install -e ".[browser,server]"
```

This pulls in `fastmcp` (≥3.1), `uvicorn` (≥0.30), and optionally `browser-cookie3`. Python ≥3.10 is required.

After install, the `gemini-webapi-server` CLI is available on your PATH.

## Quick start



### Authentication (Gemini account)

The server uses the same cookie-based auth as the library. Credentials are resolved in this order:

1. **Environment variables** — `GEMINI_SECURE_1PSID` and optionally `GEMINI_SECURE_1PSIDTS` (always win when set)
2. **Browser cookies** — if `browser-cookie3` is installed (`gemini_webapi[browser]`), the server reads live cookies from your local browser during `init()`. This is the **default** for local use even when `GEMINI_COOKIES_JSON` is set.
3. **Cookies JSON file** — `GEMINI_COOKIES_JSON` is the **persist target** (and fallback when browser-cookie3 is unavailable). Set `GEMINI_USE_FILE_COOKIES=1` to pin auth to the file instead of the browser.

Choose the method that fits your setup:

- **Browser cookies (easiest locally)** — install `gemini_webapi[browser]`, log in at [gemini.google.com](https://gemini.google.com), set `GEMINI_COOKIES_JSON` only as a persist path. No manual DevTools export needed.
- **Cookies JSON file only** — set `GEMINI_USE_FILE_COOKIES=1` and keep `GEMINI_COOKIES_JSON` updated (see [Authentication](../README.md#authentication) in the README for manual export).
- **Env vars** — set `GEMINI_SECURE_1PSID` and optionally `GEMINI_SECURE_1PSIDTS`.

**Persisting cookies:** On first successful auth via browser cookies, if `GEMINI_COOKIES_JSON` points to a writable path and `GEMINI_PERSIST_COOKIES` is enabled (default), cookies are written to that file immediately after `init()` — not only on shutdown. Set `GEMINI_COOKIES_JSON` to a writable path (e.g. `$HOME/.config/gemini/cookies.json`) so the first successful login is persisted for Cursor/MCP restarts. The path is optional for a first run with browser cookies, but recommended as the persist target.

If no auth source is available, startup fails with an error mentioning `pip install gemini_webapi[browser]`.

### stdio (Cursor / local MCP)

No HTTP API key is required. MCP speaks over stdin/stdout.

**With browser cookies** (no manual export):

```bash
pip install -e ".[browser,server]"
# Log in to https://gemini.google.com in your browser first
export GEMINI_COOKIES_JSON="$HOME/.config/gemini/cookies.json"  # optional persist path
gemini-webapi-server --transport stdio
```

**With a cookies file:**

```bash
export GEMINI_COOKIES_JSON="$HOME/.config/gemini/cookies.json"
gemini-webapi-server --transport stdio
```



### HTTP (MCP + OpenAI shim)

HTTP mode **requires** `GEMINI_SERVER_API_KEY` at startup. Every HTTP request (MCP and `/v1/`*) must send `Authorization: Bearer <key>`.

```bash
export GEMINI_COOKIES_JSON="$HOME/.config/gemini/cookies.json"
export GEMINI_SERVER_API_KEY="change-me-to-a-long-random-secret"

gemini-webapi-server --transport http --host 127.0.0.1 --port 8765
```

Default bind: `127.0.0.1:8765` (overridable via `GEMINI_SERVER_HOST` / `GEMINI_SERVER_PORT` or `--host` / `--port`).


| Surface               | Method | Path                   |
| --------------------- | ------ | ---------------------- |
| MCP (streamable HTTP) | POST   | `/mcp`                 |
| OpenAI models         | GET    | `/v1/models`           |
| OpenAI chat           | POST   | `/v1/chat/completions` |
| Health / readiness    | GET    | `/healthz`             |
| Deep readiness probe  | GET    | `/readyz`              |




## Environment variables


| Variable                       | Required  | Default                                         | Description                                                                                                                     |
| ------------------------------ | --------- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `GEMINI_COOKIES_JSON`          | No*       | —                                               | Persist path for refreshed cookies; also used as auth source when browser-cookie3 is unavailable or `GEMINI_USE_FILE_COOKIES=1` |
| `GEMINI_SECURE_1PSID`          | No*       | —                                               | `__Secure-1PSID` cookie value (if not using JSON file)                                                                          |
| `GEMINI_SECURE_1PSIDTS`        | No        | —                                               | `__Secure-1PSIDTS` cookie value                                                                                                 |
| `GEMINI_COOKIE_PATH`           | No        | system temp dir (`/tmp/gemini_webapi` on Linux) | Directory for library auto-refresh cookie cache (`.cached_cookies_*.json`)                                                      |
| `GEMINI_SERVER_API_KEY`        | HTTP only | —                                               | Bearer token for all HTTP routes; startup fails if unset in HTTP mode                                                           |
| `GEMINI_SERVER_HOST`           | No        | `127.0.0.1`                                     | HTTP bind address                                                                                                               |
| `GEMINI_SERVER_PORT`           | No        | `8765`                                          | HTTP bind port                                                                                                                  |
| `GEMINI_UPLOAD_ROOTS`          | No        | current working directory                       | Comma- or `PATH`-separated directories allowed for `file_path` / `file_paths` uploads                                           |
| `GEMINI_MAX_UPLOAD_BYTES`      | No        | `20971520` (20 MiB)                             | Max size for a single local file upload                                                                                         |
| `GEMINI_UPLOAD_ALLOWED_EXTENSIONS` | No    | built-in list (images, docs, data, code)        | Comma/space-separated extensions that **replace** the built-in allow-list entirely                                              |
| `GEMINI_UPLOAD_EXTRA_EXTENSIONS` | No      | —                                               | Comma/space-separated extensions **added** to whichever allow-list is in effect                                                 |
| `GEMINI_PROXY` / `HTTPS_PROXY` | No        | —                                               | Outbound HTTP proxy                                                                                                             |
| `GEMINI_REQUEST_TIMEOUT`       | No        | `300`                                           | Gemini client request timeout (seconds)                                                                                         |
| `GEMINI_SESSION_MAX_SECONDS`   | No        | `max(GEMINI_REQUEST_TIMEOUT × 2, 900)`          | Hard ceiling for one in-flight generation; exceeded sessions are aborted and re-initialized                                     |
| `GEMINI_MAX_CONCURRENT`        | No        | `1`                                             | Same-account worker pool size (1–16). Each worker is a cloned `GeminiClient` with its own HTTP session                          |
| `GEMINI_BUSY_RETRY_AFTER`      | No        | `5`                                             | `Retry-After` header (seconds) on `503` when all pool workers are busy                                                          |
| `GEMINI_HEALTH_PROBE_TIMEOUT`  | No        | `15`                                            | Timeout (seconds) for `GET /readyz` upstream probe                                                                              |
| `GEMINI_USE_FILE_COOKIES`      | No        | `0`                                             | When `1`, auth uses `GEMINI_COOKIES_JSON` instead of live browser cookies                                                       |
| `GEMINI_PERSIST_COOKIES`       | No        | `1`                                             | Write refreshed cookies back to `GEMINI_COOKIES_JSON` after first successful init and on shutdown (`0`/`false`/`no` to disable) |
| `GEMINI_OPENAI_TEMPORARY`      | No        | `1`                                             | Default `temporary=True` for `/v1/chat/completions` (`0`/`false`/`no` to keep chats in Gemini history)                          |
| `GEMINI_VERBOSE`               | No        | off                                             | Enable debug logging (`1`/`true`/`yes`)                                                                                         |


At least one auth source must be available: `GEMINI_COOKIES_JSON`, `GEMINI_SECURE_1PSID`, or browser cookies via `browser-cookie3` (`gemini_webapi[browser]`). `GEMINI_COOKIES_JSON` is not strictly required when the browser extra is installed, but is recommended as the persist path.

CLI override: `--cookies-json PATH` sets the cookies file path.

## MCP tools (15)

All tools return JSON strings (serialized with `orjson`).


| Tool                     | Access      | Description                                                                          |
| ------------------------ | ----------- | ------------------------------------------------------------------------------------ |
| `gemini_generate`        | write       | Single-turn generation; optional `file_path` / `file_paths`, `model`, `temporary`    |
| `gemini_chat_send`       | write       | Send a follow-up in an existing `chat_id`; optional `file_path` / `file_paths`       |
| `gemini_chat_list`       | read        | List recent conversations                                                            |
| `gemini_chat_read`       | read        | Read history for a `chat_id` (`max_turns` default 20)                                |
| `gemini_chat_delete`     | destructive | Delete a conversation                                                                |
| `gemini_models_list`     | read        | List models for the authenticated account                                            |
| `gemini_account_inspect` | read        | Probe account capabilities and feature flags                                         |
| `gemini_research_start`  | write       | Create and start a deep-research plan                                                |
| `gemini_research_status` | read        | Check if deep research has finished                                                  |
| `gemini_research_result` | read        | Fetch the latest deep-research report                                                |
| `gemini_research_run`    | write       | Plan, run, wait, and return result (`timeout_seconds` default 1800)                  |
| `gemini_gems_list`       | read        | List custom gems (`include_hidden` optional)                                         |
| `gemini_gem_create`      | write       | Create a custom gem                                                                  |
| `gemini_gem_update`      | write       | Update an existing gem                                                               |
| `gemini_gem_delete`      | destructive | Delete a custom gem                                                                  |




## OpenAI-compatible client

HTTP mode exposes a minimal [OpenAI Chat Completions API](https://platform.openai.com/docs/api-reference/chat) at `/v1/chat/completions` and `/v1/models`. Use this when integrating tools that speak the OpenAI SDK (graphify semantic extraction, LangChain, custom scripts). Use **stdio MCP** when you want Cursor-native tools without running an HTTP server.

### When to use HTTP vs MCP stdio


| Mode                          | Best for                                                          |
| ----------------------------- | ----------------------------------------------------------------- |
| **HTTP** (`--transport http`) | OpenAI SDK clients, automation, multiple apps sharing one gateway |
| **stdio MCP**                 | Cursor / IDE integration, local tool calls, no Bearer token setup |




### Recommended environment for long jobs

`GEMINI_REQUEST_TIMEOUT` sets the **server startup default** (300s). It is read once when the MCP server initializes the `GeminiClient` — changing the env var requires restarting the server.

For **per-request** overrides without restart, send `gemini_request_timeout` (seconds) on `/v1/chat/completions`:

```json
{
  "model": "gemini-3-flash",
  "messages": [{"role": "user", "content": "..."}],
  "extra_body": {"gemini_request_timeout": 600}
}
```

Large prompts (structured JSON extraction, long documents) often need 600s or more:

```bash
export GEMINI_REQUEST_TIMEOUT=600   # startup default
export GEMINI_SERVER_API_KEY="change-me-to-a-long-random-secret"
gemini-webapi-server --transport http --host 127.0.0.1 --port 8765
```

Match your OpenAI client HTTP timeout to whichever value applies (startup default or per-request override).

### Concurrency and session hardening

The server uses **one Google account** (cookie-backed) per process, exposed as a **pool of cloned `GeminiClient` workers** (each with its own HTTP session). Size the pool with `GEMINI_MAX_CONCURRENT` (default `1`).

- **Up to N in-flight generations.** A request that arrives when every worker is busy receives `503 Service Unavailable` with `Retry-After` (default 5s) and `error.type: server_busy` — not silent queueing.
- **Same-account clones.** Workers share cookie identity; only worker 0 runs cookie auto-refresh. Abort/timeout/heal targets the busy worker only so siblings keep serving.
- **Per-request timeout.** Each call is bounded by `gemini_request_timeout` (or `GEMINI_REQUEST_TIMEOUT`). On timeout the upstream session for that worker is torn down and re-initialized.
- **Client disconnect cancel.** If the HTTP client drops the connection mid-generation, the in-flight work is cancelled and that worker’s session is reset so it cannot wedge the pool.
- **Stuck-session self-heal.** A background watchdog aborts and re-inits any worker whose generation exceeds `GEMINI_SESSION_MAX_SECONDS`.
- `GET /healthz` reports cached session state: `ready`, `generating`, `stuck`, `unauthenticated`, or `degraded` (HTTP 503 when the session cannot serve), plus `capacity` / `in_use` for the pool. Checks the gate **and** `account_status` from the last upstream sync — not just process liveness.
- `GET /readyz` performs a live `GetUserStatus` RPC (bounded by `GEMINI_HEALTH_PROBE_TIMEOUT`) before reporting readiness. Use this when you need to verify the cookie session can actually talk to Gemini, not only that the HTTP process is up.
- **Fail-fast auth** — `/v1/chat/completions` and MCP tools call `ensure_can_generate()` before starting a long upstream generation. Expired cookies return `401` immediately (after one browser/file cookie refresh attempt) instead of hanging until the client times out with HTTP 000.
- **Watchdog cookie refresh** — when the pool is not fully busy and `account_status` is `UNAUTHENTICATED`, the background watchdog reloads cookies from `GEMINI_COOKIES_JSON` and the browser (if `browser-cookie3` is installed) and re-inits the workers.

For graphify semantic labelling over `gemini-web`, set e.g. `GEMINI_MAX_CONCURRENT=4` (or 8) so parallel `/v1/chat/completions` calls use different workers instead of bouncing on `server_busy`. Large prompts can still take **many minutes** per call; Google account rate limits still apply. For bulk extraction at scale, prefer the paid Gemini API. See [Known issue: bulk extraction wedge](./KNOWN-ISSUE-bulk-extraction-wedge-2026-06-29.md) for background and mitigation history.

### Supported `/v1/chat/completions` fields


| Field                                  | Supported | Notes                                                                                                                  |
| -------------------------------------- | --------- | ---------------------------------------------------------------------------------------------------------------------- |
| `messages`                             | Yes       | Text roles; `image_url` data-URIs (`data:image/...;base64,...`); `file` parts with `filename` + `file_data`            |
| `model`                                | Yes       | Must match `GET /v1/models`                                                                                            |
| `stream`                               | Yes       | SSE chunks + `[DONE]`                                                                                                  |
| `max_completion_tokens` / `max_tokens` | Partial   | Heuristic only — see finish_reason below                                                                               |
| `gemini_request_timeout`               | Yes       | Per-request timeout in seconds (also via `extra_body.gemini_request_timeout`); overrides startup default for that call |
| `temporary`                            | Yes       | Default **true** (via `GEMINI_OPENAI_TEMPORARY=1`); set `"temporary": false` to keep chats in Gemini history           |
| `extra_body.temporary`                 | Yes       | Same as top-level `temporary`                                                                                          |
| `tools`, `response_format`, `seed`     | No        | Ignored                                                                                                                |


OpenAI-route generations default to **temporary mode** so batch jobs do not pollute gemini.google.com history. Disable with `"temporary": false` or `GEMINI_OPENAI_TEMPORARY=0`.

### Error responses

Upstream Gemini errors map to OpenAI-style bodies:


| HTTP  | `error.type`            | Cause                                                              |
| ----- | ----------------------- | ------------------------------------------------------------------ |
| `400` | `invalid_request_error` | Malformed JSON, bad `image_url`, invalid model                     |
| `401` | `auth_error`            | Cookie/auth failure                                                |
| `429` | `rate_limit_error`      | Usage limit / IP block                                             |
| `502` | `upstream_error`        | Gemini web API failure                                             |
| `503` | `server_busy`           | Session already serving another request (`Retry-After` header set) |
| `504` | `timeout`               | Request timeout or client disconnect cancel                        |


Non-streaming responses include `usage` token estimates and `finish_reason` (`stop` or `length`).

### `finish_reason` semantics

The OpenAI shim maps Gemini web signals as follows:

1. **Native (preferred)** — Gemini stream frames include a completion indicator (`candidate_data[8][0] == 2`). When the final candidate has `completed=False`, the shim returns `finish_reason: "length"` (response ended before Gemini marked the turn complete).
2. **Heuristic (fallback)** — If the client sends `max_completion_tokens` / `max_tokens`, a rough token estimate (`len(text) // 4`) may also yield `"length"`. Gemini web does not enforce OpenAI-style output caps.
3. **Default** — `"stop"` when the candidate is marked complete and no limit heuristic applies.

Token counts in `usage` are estimates, not billing-grade metrics.

### Python SDK example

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

### Example: graphify via custom OpenAI provider

[graphify](https://github.com/...) can use a custom OpenAI-compatible endpoint for semantic extraction:

```bash
export OPENAI_BASE_URL="http://127.0.0.1:8765/v1"
export OPENAI_API_KEY="$GEMINI_SERVER_API_KEY"
export GEMINI_REQUEST_TIMEOUT=600
gemini-webapi-server --transport http --host 127.0.0.1 --port 8765
```

Then point graphify's custom provider at the same base URL and API key. This is optional — graphify works without this server.

## Security



### HTTP bearer auth (fail closed)

- `GEMINI_SERVER_API_KEY` must be set before HTTP transport starts; otherwise the process exits with an error.
- `BearerAuthMiddleware` applies to **all** HTTP routes, including MCP (`/mcp`), OpenAI (`/v1/`*), `/healthz`, and `/readyz`.
- Requests without a matching `Authorization: Bearer <key>` header receive `401` with `{"error": "Unauthorized"}`.
- stdio transport does not use this key — it is intended for trusted local use (e.g. Cursor).



### Local file uploads (`gemini_generate`, `gemini_chat_send`)

Both tools accept `file_path` (one file) and `file_paths` (several). `image_path` / `image_paths` remain as deprecated aliases so existing client configs keep working; all four funnel through the same validation.

`upload_guard.resolve_allowed_upload` validates each path before upload:

- Path must resolve to a regular file under an allowed root (`GEMINI_UPLOAD_ROOTS`, default: cwd).
- Extension must be on the allow-list — images (`.png`, `.jpg`, `.svg`, ...), documents (`.pdf`, `.txt`, `.md`, `.docx`, ...), data (`.csv`, `.json`, `.yaml`, `.xlsx`, ...) and source files (`.py`, `.ts`, `.go`, `.sql`, ...). Override with `GEMINI_UPLOAD_ALLOWED_EXTENSIONS` (replace) or `GEMINI_UPLOAD_EXTRA_EXTENSIONS` (extend).
- Extension-less files are refused except for an exact-match list of well-known names (`Dockerfile`, `Makefile`, `LICENSE`, `README`, `CHANGELOG`, ...).
- Size must not exceed `GEMINI_MAX_UPLOAD_BYTES`.
- Blocked filenames: `.env*`, `.netrc`, `.npmrc`, `.pgpass`, `.git-credentials`, `credentials.json`, `secrets.json`, `service-account.json`, `token.json`, `id_rsa`, `id_dsa`, `id_ecdsa`, `id_ed25519`, `authorized_keys`, `known_hosts`.
- Blocked directory components: `.ssh`, `.gnupg`, `.aws`, `.config`.
- Blocked extensions (refused **even if** added to the allow-list): `.pem`, `.key`, `.crt`, `.cer`, `.der`, `.p12`, `.pfx`, `.jks`, `.keystore`, `.ppk`, `.asc`, `.gpg`, `.pgp`, `.kdbx`.

A rejected path aborts the whole call — no partial upload of a mixed batch.

Rejections raise `UploadRejected` and always identify themselves — `upload guard refused '<name>': <reason>`. MCP clients receive it as a tool error; the OpenAI shim returns `400 invalid_request_error`. A refused attachment **never** reaches Gemini, so a rejection can never be mistaken for the model declining to read a file.

### File uploads on `/v1/chat/completions`

The shim accepts the same file types as the MCP tools, as OpenAI `file` content parts (`input_file` is accepted as an alias):

```json
{"role": "user", "content": [
  {"type": "text", "text": "Summarize the attached report"},
  {"type": "file", "file": {
    "filename": "report.pdf",
    "file_data": "data:application/pdf;base64,JVBERi0xLjQK..."
  }}
]}
```

- `file_data` accepts a `data:<mime>;base64,...` URI or bare base64. `filename` is required — its extension is what the guard judges and what determines the upload's content type.
- `file_id` references are refused: the file must be inlined.
- Images continue to use `image_url` data-URIs and are named from their MIME type (`image_1.png`).
- **Every content part is consumed or rejected — never dropped.** An unrecognized `type` returns `400` naming the supported types. (Previously such parts were silently discarded, leaving the prompt to reach Gemini alone; the model then answered that it could not access local files, which read as a refusal rather than a dropped attachment.)

Bind HTTP to `127.0.0.1` unless you intentionally expose the server on a network interface, and use a strong random API key.

## Cursor wiring



### User-level install (recommended)

After `pip install -e ".[browser,server]"` (or a PyPI install with the same extras), add the server to your **user-level** Cursor MCP config at `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "gemini-webapi": {
      "command": "gemini-webapi-server",
      "args": ["--transport", "stdio"],
      "env": {
        "GEMINI_COOKIES_JSON": "/home/you/.config/gemini/cookies.json",
        "GEMINI_COOKIE_PATH": "/home/you/.config/gemini"
      }
    }
  }
}
```

With `browser-cookie3` installed, log in to [gemini.google.com](https://gemini.google.com) in your browser — no manual DevTools cookie export is needed. `GEMINI_COOKIES_JSON` is optional for the first run but recommended as the path where cookies are persisted after the first successful auth. `GEMINI_COOKIE_PATH` sets the directory for the library's auto-refresh cookie cache (defaults to the system temp directory).

Restart Cursor after editing the config.

### Project-level config (dev checkout)

The repo includes a ready-made MCP config at `.cursor/mcp.json` for working from a local checkout without a global pip install:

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

`PYTHONPATH` points at the local `src/` tree so the server runs from a dev checkout. Set `GEMINI_COOKIES_JSON` in your shell environment (or add it directly to the `env` block) before opening Cursor. With the `browser` extra installed, you can omit cookie env vars for the first run and rely on browser cookies instead.

### MCP development skills

Vendored Cursor skills live under `.cursor/skills/` (from [anthropics/mcp-server-dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/mcp-server-dev)):

- `build-mcp-server` — MCP server design and HTTP deployment patterns
- `build-mcp-app` — interactive MCP UI widgets
- `build-mcpb` — local stdio MCPB packaging

See `.cursor/skills/mcp-server-dev/README.md` for the upstream index.

## Troubleshooting



### Browser cookie auth on Linux

If the server fails with "Missing __Secure-1PSID" despite being logged in to Gemini in your browser:

1. **Confirm the browser extra is installed:** `pip install -e ".[browser,server]"` (or `gemini_webapi[browser]`).
2. **Unlock the keyring** — Chromium-based browsers store cookies behind the desktop keyring. Ensure your session keyring is unlocked (e.g. log in to your desktop session, or run `gnome-keyring-daemon` / `secret-tool lookup` as appropriate for your DE).
3. **Snap Chrome paths** — Snap-packaged Chrome may store cookies in non-standard locations that `browser-cookie3` cannot read. Try a non-snap browser (deb/rpm install, Firefox, Brave) or use a cookies JSON file instead.
4. **Stale cookie cache** — when using browser auth (default), live Brave/Chrome cookies take priority over `GEMINI_COOKIE_PATH/.cached_cookies_*.json`. If you previously used file cookies and see `UNAUTHENTICATED` despite being logged in, clear stale cache files and restart:

   ```bash
   rm -f ~/.config/gemini/.cached_cookies_*.json
   systemctl --user restart gemini-webapi
   ```

5. **Enable debug logs** — set `GEMINI_VERBOSE=1` in the MCP server env block and check Cursor's MCP output panel for messages such as "Permission denied while trying to load cookies" or "Login to gemini.google.com in your browser first."
6. **Supported browsers** — see the [browser_cookie3 README](https://github.com/borisbabic/browser_cookie3?tab=readme-ov-file#contribute) for platform and browser support.

As a fallback, export cookies manually (see [Authentication](../README.md#authentication) in the README) and set `GEMINI_COOKIES_JSON` to that file path.

## Package layout

```
src/gemini_webapi/server/
├── main.py          # CLI entry (gemini-webapi-server)
├── mcp_app.py       # FastMCP app and 15 tools
├── openai_api.py    # /v1/models, /v1/chat/completions route handlers
├── openai_helpers.py # Message parsing, vision, errors, finish_reason
├── auth.py          # Bearer middleware and HTTP startup guard
├── upload_guard.py  # file_path / image_path upload validation
├── settings.py      # Environment configuration
├── runtime.py       # GeminiClient lifecycle
├── cookies.py       # Cookie JSON load/persist
└── serialize.py     # Tool response serialization
```

