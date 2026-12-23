# Known issue: server wedges under bulk / aborted load (HTTP 000), and large requests are very slow

**Date:** 2026-06-29 12:56 EDT
**Components:** `gemini-webapi` server `2.0.0.post10`, HTTP transport on `127.0.0.1:8765` (OpenAI-compatible `/v1`)
**Reported by:** Claude Code (Arena AMS session) during a graphify `gemini-web` bulk extraction
**Severity:** High for bulk/automation use — the server is a **shared host resource**; wedging it takes down every other client on the box.

## Summary

Using the server as graphify's `gemini-web` extraction backend (OpenAI-compatible
`/v1/chat/completions`) for a large knowledge-graph rebuild (352 files → ~18
chunks of up to ~60k tokens each), two problems surfaced:

1. **Very high per-request latency for large requests.** A trivial prompt
   (`"say hi"`, `{"ok": true}`) returns in **~1–3 s**. A ~60k-token extraction
   chunk took **~8–13 minutes** to return. Latency scales steeply with
   input/output size — not a throughput problem, a per-call wall-clock problem.

2. **The server wedged and did not recover.** After a client disconnected
   mid-generation (3 large requests in flight were killed) and a short
   concurrency probe (6 simultaneous `/v1/chat/completions`) was fired, the
   server stopped responding entirely: **every** subsequent request — including a
   trivial `"say OK"` — returned **HTTP 000 (no response)** within an 8–15 s
   timeout. The process stayed up and listening:

   ```
   ss -ltnp → LISTEN 127.0.0.1:8765 users:(("gemini-webapi-s",pid=1843305))
   ps       → gemini-webapi-server --transport http --host 127.0.0.1 --port 8765
              (18h uptime, ~0% CPU)
   ```

   It served nothing for several minutes even after the client's stuck `curl`s
   drained. The single cookie-backed `gemini.google.com` session appears to have
   gotten stuck mid-generation, with no timeout / cancellation / recovery, so the
   request queue head-of-line blocked indefinitely.

## Why this matters

- The server funnels all requests through **one** Gemini web session (this is by
  design — see graphify's `_gemini_web_lock` comment: *"gemini-web shares one
  cookie-backed session; parallel calls race on refresh"*). So concurrent clients
  do **not** get parallelism — they queue. A single slow or hung request blocks
  everyone.
- On this host the `:8765` server is **shared** across multiple concurrent agent
  sessions (graphify runs, `opencli gemini`, `gemini-web-cli`, vision scripts).
  One client wedging it is a host-wide outage of the backend.

## Reproduction

1. Have the HTTP server running on `:8765` with a valid Gemini session.
2. Fire several large `/v1/chat/completions` requests (tens of thousands of
   tokens of input, asking for a large structured-JSON output).
3. While they are generating, kill the client (drop the connections), then
   immediately fire a handful of concurrent requests.
4. Observe: new requests — even trivial ones — return HTTP 000 / time out; the
   server process stays alive but serves nothing; it does not self-recover.

## Requested improvements (server side)

1. **Per-request timeout + cancellation.** Bound each upstream Gemini generation;
   if a client disconnects, **abort** the in-flight generation rather than letting
   it pin the session. This is the single most important fix — it prevents one
   hung/aborted request from wedging the whole server.
2. **Backpressure instead of silent queueing.** Since there is effectively one
   session, either (a) serve one request at a time and return `429` / `503` (with
   `Retry-After`) when busy, or (b) maintain a small pool of sessions. Accepting
   concurrent requests and hanging is the worst option for clients — they can't
   tell "slow" from "dead."
3. **A real health/readiness endpoint** that reflects browser-session state
   (ready / generating / stuck), so clients can detect a wedge instead of eating
   HTTP 000 timeouts. A `/healthz` that does a cheap liveness check on the session
   would let callers fail fast and/or trigger a session refresh.
4. **Self-heal a stuck session.** If a generation exceeds a hard ceiling, tear
   down and re-init the browser session automatically rather than staying wedged
   until manually bounced.
5. **Document the latency envelope.** Make clear that large requests can take
   many minutes and that the backend is single-session (not parallel), so callers
   size their workloads accordingly (see the companion note filed in the graphify
   repo recommending the paid Gemini API for bulk extraction).

## Cross-reference

Companion note filed in `graphify/docs/` (`KNOWN-ISSUE-gemini-web-bulk-extraction-2026-06-29.md`)
covering the **client-side** half: graphify's extraction path does not force
serial for the `gemini-web` backend (its labeling path does), and lacks a
per-request timeout/retry around gemini-web calls.

## Resolution (2026-06-29)

Server-side mitigations landed on `feature/mcp-server`:

1. **Session gate** — non-blocking acquire; busy clients get `503` + `Retry-After`.
2. **`run_session_work`** — per-request timeout, client-disconnect cancel, upstream abort + re-init.
3. **`GET /healthz`** — reports `ready` / `generating` / `stuck`.
4. **Watchdog** — auto-heals sessions exceeding `GEMINI_SESSION_MAX_SECONDS`.
5. **Auth-aware health** — `/healthz` returns `unauthenticated` (503) when cookies are expired; `/readyz` live-probes upstream; generation fails fast with 401 instead of HTTP 000 hangs.

See `docs/MCP_SERVER.md` (Concurrency and session hardening) for env vars and client guidance.

## Follow-up: same-account session pool

The known-issue option “(b) maintain a small pool of sessions” is implemented via
`GEMINI_MAX_CONCURRENT` (default `1`). The server clones one cookie identity into
N `GeminiClient` workers (separate HTTP sessions). Parallel `/v1/chat/completions`
calls use free workers; only a fully saturated pool returns `503 server_busy`.
Abort/heal remain per-worker so one cancelled generation cannot wedge siblings.

---
*Filed from an Arena AMS graphify rebuild. The rebuild itself was unblocked by
switching strategy; this note captures the gemini-web server behavior so it can be
hardened for bulk/automation use.*
