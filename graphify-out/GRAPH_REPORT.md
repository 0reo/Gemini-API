# Graph Report - Gemini-API  (2026-08-20)

## Corpus Check
- 85 files · ~70,357 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1202 nodes · 2444 edges · 85 communities (65 shown, 20 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 162 edges (avg confidence: 0.61)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fcda1c95`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GeminiRuntime
- APIError
- run
- Build an MCP Server
- .decode_html
- DeepResearchDocument
- TestGeminiClient
- openai_api.py
- ext-apps messaging — widget ↔ host ↔ server
- get_access_token
- get_nested_value
- runtime.py
- chat_mixin.py
- Usage
- Build an MCP App (Interactive UI Widgets)
- Tool Design — Writing Tools Claude Uses Correctly
- SessionGate
- Favicon (Gemini Sparkle Icon)
- Gem
- Gemini Brand Banner
- Gemini-API Brand Logo
- AuthError
- Lorem ipsum
- Video
- gemini-webapi
- Citation
- test_server_security.py
- test_openai_api.py
- ChatHistory
- Auth for MCP Servers
- types/__init__.py
- Build an MCPB (Bundled Local MCP Server)
- extract_json_from_response
- Build and Publish Workflow
- research_mixin.py
- MCP Server & OpenAI Gateway
- constants.py
- Server capabilities — the rest of the spec
- Elicitation — spec-native user input
- Remote Streamable-HTTP MCP Server — Scaffold
- SessionPool
- Local MCP Security
- .test_cache_still_beats_browser_when_psid_is_explicit
- .cookies
- Iframe sandbox constraints
- Widget Templates
- Resources
- MCPB Manifest Schema (v0.4)
- Abuse protection for authless hosted servers
- Deploy to Cloudflare Workers
- rotate_1psidts.py
- Payload budgeting
- utils/__init__.py
- mcp_app.py
- AvailableModel
- ChatSession
- Version pins
- directory-checklist.md
- ChatSession
- GeminiClient
- gemini-webapi
- mcp-server-dev/README.md
- Gemini-API Project
- client.py
- Gemini-API: OpenAI HTTP shim — remaining work
- GeminiClient
- acheong08/Bard
- Gemini Gems
- browser-cookie3 Optional Dependency
- Google AI Studio
- Google Gemini Web App
- Google Generative AI Official API
- loguru Logging
- ModelOutput
- Gemini-API README
- ServerSettings
- upload_guard.py
- .create
- ModelOutput
- .dispatch
- TestResearchMixin
- Model
- .from_env
- .save
- TestGeminiClient

## God Nodes (most connected - your core abstractions)
1. `GeminiClient` - 67 edges
2. `ModelOutput` - 48 edges
3. `GeminiRuntime` - 41 edges
4. `TestGeminiClient` - 36 edges
5. `get_nested_value()` - 35 edges
6. `ChatSession` - 31 edges
7. `RPCData` - 30 edges
8. `ServerSettings` - 29 edges
9. `run()` - 28 edges
10. `AvailableModel` - 27 edges

## Surprising Connections (you probably didn't know these)
- `test_file_attachment_reaches_generate_content_with_its_filename()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_maps_upstream_errors()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_non_streaming()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_passes_files_from_image_url()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_requires_messages()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Sample PDF Document Structure** — assets_sample_sample_pdf, assets_sample_pdf_format, assets_sample_lorem_ipsum [INFERRED 0.75]
- **Gemini Wordmark Visual Composition** — assets_banner_gemini_wordmark, assets_banner_star_icon, assets_banner_color_gradient [EXTRACTED 1.00]
- **Favicon Visual Identity** — assets_favicon_four_pointed_star, assets_favicon_purple_cyan_gradient, assets_favicon_black_background [EXTRACTED 1.00]
- **Dual Sparkle Logo Composition** — assets_logo_gemini_api_brand_mark, assets_logo_primary_sparkle, assets_logo_accent_sparkle, assets_logo_radial_gradient [EXTRACTED 1.00]

## Communities (85 total, 20 thin omitted)

### Community 0 - "GeminiRuntime"
Cohesion: 0.11
Nodes (14): GeminiRuntime, Any, Load live __Secure-1PSID* from the browser into the client jar., Close a non-primary worker and replace it with a fresh primary cookie clone., Reload cookies from disk/browser and re-init when the session is not…, Fail fast (or refresh cookies) before starting a long upstream generation., Live upstream check: refresh account status from Gemini., Acquire a free pool worker (503 via ServiceBusyError when wait=False). (+6 more)

### Community 1 - "APIError"
Cohesion: 0.25
Nodes (7): AsyncSession, Returns the underlying http session, which only exists while the client is…, APIError, Exception, Exception for package-level errors which need to be fixed in the future…, Decorator to check if GeminiClient is running before making a request. Supports…, running()

### Community 2 - "run"
Cohesion: 0.09
Nodes (39): _build_client(), build_parser(), _cleanup(), cmd_ask(), cmd_download(), cmd_inspect(), cmd_list(), cmd_models() (+31 more)

### Community 3 - "Build an MCP Server"
Cohesion: 0.09
Nodes (22): 1. What does it connect to?, 2. Who will use it?, 3. How many distinct actions does it expose?, 4. Does a tool need mid-call user input or rich display?, 5. What auth does the upstream service use?, Beyond tools — the other primitives, Build an MCP Server, Elicitation (structured input, no UI build) (+14 more)

### Community 5 - "DeepResearchDocument"
Cohesion: 0.13
Nodes (9): DeepResearchDocument, Inline document a deep research turn attaches to its reply. Gemini delivers the…, Whether the document carries a finished report., The report as a self-contained markdown document. The body is returned as…, DeepResearchResult, BaseModel, The report document attached to the final turn, if the research produced one., The research report. Gemini delivers the report as an inline document and… (+1 more)

### Community 6 - "TestGeminiClient"
Cohesion: 0.11
Nodes (5): catch, No model argument leaves the choice to Google rather than to a hardcoded…, A `Model` member still works, mapped onto this account's models, and warns once., A model this account can actually use, chosen from what discovery found. Tests…, TestGeminiClient

### Community 7 - "openai_api.py"
Cohesion: 0.17
Nodes (19): BaseException, JSONResponse, _busy_response(), handle_chat_completions(), materialized_uploads(), openai_models_payload(), Any, Path (+11 more)

### Community 8 - "ext-apps messaging — widget ↔ host ↔ server"
Cohesion: 0.11
Nodes (18): `app.callServerTool({ name, arguments })`, `app.downloadFile({ name, mimeType, content })`, `app.getHostContext()` / `app.onhostcontextchanged = (ctx) => {...}`, `app.ontoolinput = ({ arguments }) => {...}`, `app.ontoolinputpartial = ({ arguments }) => {...}` / `app.ontoolcancelled = () => {...}`, `app.ontoolresult = ({ content }) => {...}`, `app.openLink({ url })`, `app.requestDisplayMode({ mode })` (+10 more)

### Community 9 - "get_access_token"
Cohesion: 0.13
Nodes (19): _extract_payload(), _fill_missing(), get_access_token(), _jar_signature(), _load_cached_jar(), AsyncSession, BrowserTypeLiteral, Cookies (+11 more)

### Community 10 - "get_nested_value"
Cohesion: 0.11
Nodes (19): Response, Name the usage window a quota bucket is reporting, by its reset time. The quota…, Get the full size URL of an image., Execute a batch of requests to Gemini API. The batch execution model header is…, Extract parts from a batch response and yield only those matching the target…, Send initial RPC calls to set up the session., Fetch user status and parse available models dynamically from the Gemini API.…, Fetch quota limits for Gemini models. Supports semantic selection of quota… (+11 more)

### Community 11 - "runtime.py"
Cohesion: 0.23
Nodes (10): IntEnum, AccountStatus, ErrorCode, Numeric status codes returned by the GetUserStatus RPC and their descriptions., Map numeric account status codes to AccountStatus enum members. Parameters…, Known error codes returned from server., account_state_name(), is_account_ready() (+2 more)

### Community 12 - "chat_mixin.py"
Cohesion: 0.11
Nodes (16): _batch_execute(), ChatMixin, _check_account_status(), _parse_candidate(), Any, List all conversations. Returns ------- `list[gemini_webapi.types.ChatInfo] |…, Fetch the complete conversation history by chat ID, ordered from the latest…, Fetch the latest model response from a chat by its cid. ``read_chat`` returns… (+8 more)

### Community 13 - "Usage"
Cohesion: 0.06
Nodes (36): Apply System Prompt with Gemini Gems, Authentication, Check and Switch to Other Reply Candidates, CLI Commands, CLI Tool, Continue Previous Conversations, Conversations Across Multiple Turns, Cookie Setup (+28 more)

### Community 14 - "Build an MCP App (Interactive UI Widgets)"
Cohesion: 0.14
Nodes (13): Architecture: two deployment shapes, Build an MCP App (Interactive UI Widgets), Claude host specifics, Design notes that save you a rewrite, How widgets attach to tools, MCPB-packaged MCP app (local + UI), Reference files, Remote MCP app (most common) (+5 more)

### Community 15 - "Tool Design — Writing Tools Claude Uses Correctly"
Cohesion: 0.14
Nodes (13): Anthropic Directory hard requirements, Bad, Content types beyond text, Descriptions, Disambiguate siblings, Errors, Good, How many tools? (+5 more)

### Community 16 - "SessionGate"
Cohesion: 0.15
Nodes (6): Exception, Raised when the single Gemini session is already serving a request., Non-blocking gate for one in-flight Gemini session operation., Cancel the active task and release the gate (session heal only)., ServiceBusyError, SessionGate

### Community 17 - "Favicon (Gemini Sparkle Icon)"
Cohesion: 0.33
Nodes (7): Black Background, Favicon (Gemini Sparkle Icon), Four-Pointed Star, Gemini Brand Logo, Minimalist Icon Design, Purple-to-Cyan Gradient, Sparkle Shape (Concave Star)

### Community 18 - "Gem"
Cohesion: 0.06
Nodes (24): ItemsView, KeysView, _batch_execute(), _check_account_status(), close(), GemMixin, Mixin class providing gem-related functionality for GeminiClient., Create a new custom gem. Parameters ---------- name: `str` Name of the custom… (+16 more)

### Community 19 - "Gemini Brand Banner"
Cohesion: 0.60
Nodes (6): Gemini Brand Banner, Black Background, Blue-Purple-Coral Gradient, Gemini Wordmark, Google Gemini Brand Identity, Four-Pointed Star Icon

### Community 20 - "Gemini-API Brand Logo"
Cohesion: 0.53
Nodes (6): Accent Four-Point Sparkle, Gemini-API Brand Logo, Gemini Brand Color Palette, Primary Four-Point Sparkle, Multicolor Radial Gradient Fill, Square Icon Canvas (1080x1080)

### Community 21 - "AuthError"
Cohesion: 0.19
Nodes (7): AuthError, Exception for authentication errors caused by invalid credentials/cookies., InitSession, NamedTuple, Everything a successful init attempt produced. Attributes ----------…, catch, TestGemMixin

### Community 22 - "Lorem ipsum"
Cohesion: 0.50
Nodes (4): Lorem ipsum, PDF File Format, Placeholder Text, Sample PDF

### Community 23 - "Video"
Cohesion: 0.17
Nodes (11): Any, AsyncSession, BaseModel, Path, Base implementation: simple download., Internal helper to download a file and determine its extension., A single video object returned from Gemini. Parameters ---------- url: `str`…, Internal method for GeneratedVideo, handling thumbnails and polling. (+3 more)

### Community 25 - "Citation"
Cohesion: 0.33
Nodes (3): Citation, BaseModel, A web source backing one of the `[cite: N]` markers in a reply. Citations are…

### Community 26 - "test_server_security.py"
Cohesion: 0.12
Nodes (31): parametrize, Path, Validate every attachment path; `image_*` are legacy aliases of `file_*`., _resolve_attachments(), Resolve and validate a local file path before upload to Gemini. Accepts any…, resolve_allowed_upload(), Path, Tests for MCP server security helpers. (+23 more)

### Community 27 - "test_openai_api.py"
Cohesion: 0.07
Nodes (55): Choose a candidate from the last `ModelOutput` to control the ongoing…, Attachment, chat_completion_payload(), _decode_file_part(), _decode_image_url(), estimate_token_count(), finish_reason(), _parse_bool() (+47 more)

### Community 28 - "ChatHistory"
Cohesion: 0.18
Nodes (6): Fetch the conversation history for this session. Parameters ---------- limit:…, ChatHistory, ChatTurn, BaseModel, Represents the complete history of a chat conversation, ordered from the latest…, Represents a single turn (message) in a chat conversation. Parameters…

### Community 29 - "Auth for MCP Servers"
Cohesion: 0.17
Nodes (11): Auth for MCP Servers, Claude-specific authentication, Hosting providers with built-in DCR/CIMD support, Local servers and OAuth, SDK helpers — don't hand-roll, The three tiers, Tier 1: No auth / static API key, Tier 2: OAuth 2.0 via CIMD (preferred per spec 2025-11-25) (+3 more)

### Community 30 - "types/__init__.py"
Cohesion: 0.14
Nodes (17): Parses individual candidate data from the Gemini response. Parameters…, Headers, Candidate, BaseModel, A single reply candidate object in the model output. A full response from…, GeneratedImage, Image, BaseModel (+9 more)

### Community 31 - "Build an MCPB (Bundled Local MCP Server)"
Cohesion: 0.17
Nodes (11): Build an MCPB (Bundled Local MCP Server), Build pipeline, Manifest, MCPB has no sandbox — security is on you, MCPB + UI widgets, Node, Python, Reference files (+3 more)

### Community 32 - "extract_json_from_response"
Cohesion: 0.10
Nodes (21): extract_json_from_response(), get_clean_text(), get_delta_by_fp_len(), get_field(), get_sparse_bundle(), Any, Read field `index` of a JSPB array from whichever form carries it. Checks the…, Incrementally parse Google's length-prefixed streaming frames without… (+13 more)

### Community 33 - "Build and Publish Workflow"
Cohesion: 0.19
Nodes (13): Dependabot Configuration, github-actions Package Ecosystem, pip Package Ecosystem, ncipollo/release-action, Semver Tag Push Trigger, Create GitHub Release Workflow, Build Package Job, gemini-webapi PyPI Package (+5 more)

### Community 34 - "research_mixin.py"
Cohesion: 0.16
Nodes (17): _parse_rpc_results(), Any, Send a deep research prompt and extract the plan Gemini proposes. Parameters…, Confirm and start a deep research plan. Parameters ---------- plan:…, Run a full deep research cycle: plan → confirm → wait → result. The plan and…, Mixin class providing deep research workflow helpers., Send one turn of the research conversation and return its output. Deep research…, ResearchMixin (+9 more)

### Community 35 - "MCP Server & OpenAI Gateway"
Cohesion: 0.05
Nodes (36): Cross-reference, Follow-up: same-account session pool, Known issue: server wedges under bulk / aborted load (HTTP 000), and large requests are very slow, Reproduction, Requested improvements (server side), Resolution (2026-06-29), Summary, Why this matters (+28 more)

### Community 36 - "constants.py"
Cohesion: 0.17
Nodes (15): Endpoint, format_http_version(), Log the :class:`Model` deprecation, once per call site., Format the raw HTTP version integer from curl_cffi into a human-readable string., warn_deprecated_model(), _generate_random_name(), parse_file_name(), AsyncSession (+7 more)

### Community 37 - "Server capabilities — the rest of the spec"
Cohesion: 0.20
Nodes (9): Cancellation — honor the abort signal, Completion — autocomplete for prompt args, `instructions` — system prompt injection, Logging — structured, level-aware, Progress — for long-running tools, Roots — query workspace boundaries, Sampling — delegate LLM calls to the host, Server capabilities — the rest of the spec (+1 more)

### Community 38 - "Elicitation — spec-native user input"
Cohesion: 0.22
Nodes (8): ⚠️ Check capability first — support is new, Elicitation — spec-native user input, fastmcp response_type shorthand, Schema constraints, Security, The canonical pattern, Three-state response, When to escalate to widgets

### Community 39 - "Remote Streamable-HTTP MCP Server — Scaffold"
Cohesion: 0.22
Nodes (8): Connect users, Deploy, Deployment checklist, FastMCP 3.x (Python), Remote Streamable-HTTP MCP Server — Scaffold, Search + execute pattern (large API surface), Test it, TypeScript SDK (`@modelcontextprotocol/sdk`)

### Community 40 - "SessionPool"
Cohesion: 0.15
Nodes (8): Any, One cookie-cloned GeminiClient with its own single-flight gate., Pool of same-account workers; acquire any free slot or raise ServiceBusyError., True when no worker holds a gate (safe to refresh/reclone the pool)., True when no free worker remains (pool saturated)., Acquire a free worker gate; return (worker, open async context manager)., SessionPool, SessionWorker

### Community 41 - "Local MCP Security"
Cohesion: 0.22
Nodes (8): Checklist before shipping, Command injection, Local MCP Security, Path traversal, Read-only by default, Resource limits, Roots — ask the host, don't hardcode, Secrets

### Community 42 - ".test_cache_still_beats_browser_when_psid_is_explicit"
Cohesion: 0.27
Nodes (9): _browser_cookies(), _cached_jar(), _patched_init(), Cookies, Tests for cookie jar ordering during Gemini init. These assert the observable…, Patch the network so the FIRST jar tried wins, and record every attempt., The regression: a stale cache file must not beat a logged-in browser., An explicit PSID means 'use this session', whose freshest PSIDTS is cached. (+1 more)

### Community 43 - ".cookies"
Cohesion: 0.50
Nodes (3): Cookies, Returns the cookies used for the current session., Set the cookies to use for the session.

### Community 44 - "Iframe sandbox constraints"
Cohesion: 0.25
Nodes (7): Debugging, External images, Iframe sandbox constraints, Inlining the ext-apps bundle, Outbound links, Problem → fix table, Theme & host styles

### Community 45 - "Widget Templates"
Cohesion: 0.25
Nodes (7): Carousel (multi-item display with actions), Confirm dialog, Display-only (chart / preview), Picker (single-select list), Progress (long-running), Serving widget HTML, Widget Templates

### Community 46 - "Resources"
Cohesion: 0.25
Nodes (7): Dynamic resources (URI templates), Prompts, Quick decision table, Resources, Resources & Prompts — the other two primitives, Static resources, Subscriptions

### Community 47 - "MCPB Manifest Schema (v0.4)"
Cohesion: 0.25
Nodes (7): `compatibility` — gate installs, MCPB Manifest Schema (v0.4), Minimal valid manifest, `server` — launch configuration, Top-level fields, `user_config` — install-time settings, What MCPB does NOT have

### Community 48 - "Abuse protection for authless hosted servers"
Cohesion: 0.29
Nodes (6): Abuse protection for authless hosted servers, Cache upstream responses, Hard-allowlisting Anthropic IPs is a product decision, Tiered token-bucket (per-replica backstop), `trust proxy` must match your topology, You don't get a per-user identity

### Community 49 - "Deploy to Cloudflare Workers"
Cohesion: 0.29
Nodes (6): Bootstrap, Deploy to Cloudflare Workers, OAuth, Run and deploy, `src/index.ts`, `wrangler.jsonc`

### Community 50 - "rotate_1psidts.py"
Cohesion: 0.19
Nodes (17): clear_cookies_cache(), _extract_cookie_value(), _get_cookie_cache_dir(), _get_cookies_cache_path(), purge_cookie_cache_except(), AsyncSession, Cookies, Path (+9 more)

### Community 51 - "Payload budgeting"
Cohesion: 0.40
Nodes (4): Heavy assets go via `callServerTool`, not the result, Payload budgeting, Strategy, Symptom → cause

### Community 52 - "utils/__init__.py"
Cohesion: 0.24
Nodes (6): ImageGenerationError, Exception for generated image parsing errors., load_browser_cookies(), Try to load cookies from all supported browsers and return combined cookiejar.…, Set the log level for gemini_webapi. The default log level is "INFO". Note:…, set_log_level()

### Community 53 - "mcp_app.py"
Cohesion: 0.29
Nodes (15): Context, FastMCP, build_mcp(), _locked(), _runtime(), Attach OpenAI-compatible routes (HTTP transport only)., register_openai_routes(), chat_history_to_dict() (+7 more)

### Community 54 - "AvailableModel"
Cohesion: 0.07
Nodes (19): List all available models for the current account. Model list is only available…, Resolve a model name, alias, display name or hex id against this client's…, Resolve a model name against the models this account discovered., build_model_header(), GRPC, Builds the complete HTTP header dictionary required for model selection., Google RPC ids used in Gemini API., AvailableModel (+11 more)

### Community 58 - "ChatSession"
Cohesion: 0.16
Nodes (9): ChatSession, Any, setter, Internal method which actually sends content generation requests. When a model…, Get the current compute-usage metrics from Gemini usage info., Returns a `ChatSession` object attached to this client. Parameters ----------…, Chat data to retrieve conversation history. Only if all 3 ids are provided will…, Exception for request timeouts. (+1 more)

### Community 59 - "GeminiClient"
Cohesion: 0.11
Nodes (19): GeminiClient, BrowserTypeLiteral, BytesIO, Path, Describe when a quota recovers, from the reset timestamps already cached.…, Check if the account is available for higher-level operations. Parameters…, Generates contents with prompt. Parameters ---------- prompt: `str` Text prompt…, Generates contents with prompt in streaming mode. This method sends a request… (+11 more)

### Community 60 - "gemini-webapi"
Cohesion: 0.40
Nodes (4): gemini-webapi, GEMINI_COOKIES_JSON, PYTHONPATH, python

### Community 63 - "client.py"
Cohesion: 0.17
Nodes (17): citation_numbers(), extract_citations(), Any, Resolving the `[cite: N]` markers Gemini leaves in grounded replies. Citations…, The citation numbers a marker declares, in order. Markers arrive as `" [cite:…, Resolve `[cite: N]` markers to the web sources backing them. Sources are…, get_rich_content_field(), Read field `index` of a candidate's `[12]` rich content block. (+9 more)

### Community 64 - "Gemini-API: OpenAI HTTP shim — remaining work"
Cohesion: 0.15
Nodes (12): Current state, Gap 1 — Vision / multimodal, Gap 2 — `max_completion_tokens` and `finish_reason`, Gap 3 — `temporary` mode, Gap 4 — Request timeout default, Gap 5 — Concurrent requests, Gap 6 — Error responses, Gap 7 — Tests (+4 more)

### Community 75 - "ServerSettings"
Cohesion: 0.17
Nodes (13): BaseHTTPMiddleware, Middleware, BearerAuthMiddleware, http_auth_middleware(), HTTP mode must authenticate every request; fail closed at startup., Require Authorization: Bearer on all HTTP routes (MCP + OpenAI)., validate_http_startup(), MCP and OpenAI-compatible HTTP server for gemini-webapi. (+5 more)

### Community 76 - "upload_guard.py"
Cohesion: 0.27
Nodes (8): _is_under_root(), Path, An attachment was refused by the upload guard. Distinct from a generic…, Validate an in-memory attachment and return a safe basename. Applies the same…, Validate in-memory image bytes before upload (OpenAI image_url data-URIs)., UploadRejected, validate_image_bytes(), validate_upload_bytes()

### Community 77 - ".create"
Cohesion: 0.19
Nodes (7): load_cookies_with_meta(), persist_cookies(), Path, _cookie_map(), Same-account clone: copy cookie values into a fresh GeminiClient., Tests for cookie persistence helpers., test_persist_cookies_creates_parent_directory()

### Community 78 - "ModelOutput"
Cohesion: 0.10
Nodes (10): fetch_latest_chat_response(), _has_report(), Poll the conversation until the research report appears, or until timeout.…, Whether a turn carries a finished research report rather than an empty…, ModelOutput, BaseModel, Classified output from gemini.google.com Parameters ---------- metadata:…, DeepResearchPlan (+2 more)

### Community 81 - "Model"
Cohesion: 0.22
Nodes (5): Enum, Upgrade a deprecated :class:`Model` member to this account's equivalent.…, Model, Deprecated, pending removal. Pass a model name string, or an…, Extract the internal model_id from the model_header.

### Community 82 - ".from_env"
Cohesion: 0.18
Nodes (11): _parse_extensions(), _parse_max_concurrent(), _parse_upload_roots(), Path, Parse GEMINI_MAX_CONCURRENT; clamp to [1, _MAX_CONCURRENT_CAP]., Parse a comma/space-separated extension list into normalized suffixes., Allow-list of uploadable extensions, honoring operator overrides.…, _resolve_upload_extensions() (+3 more)

### Community 83 - ".save"
Cohesion: 0.31
Nodes (5): AsyncSession, Path, Base implementation: simple download., Internal method for saving GeneratedImage, handling full size resolution.…, Saves the image to disk. Parameters ---------- path: `str`, optional Directory…

## Knowledge Gaps
- **238 isolated node(s):** `python`, `PYTHONPATH`, `GEMINI_COOKIES_JSON`, `gemini-webapi`, `What works today` (+233 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GeminiClient` connect `GeminiClient` to `GeminiRuntime`, `APIError`, `run`, `TestGeminiClient`, `get_nested_value`, `runtime.py`, `chat_mixin.py`, `SessionGate`, `Gem`, `AuthError`, `types/__init__.py`, `research_mixin.py`, `constants.py`, `.cookies`, `utils/__init__.py`, `AvailableModel`, `ChatSession`, `client.py`, `.create`, `TestResearchMixin`, `Model`, `TestGeminiClient`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Why does `ModelOutput` connect `ModelOutput` to `research_mixin.py`, `DeepResearchDocument`, `test_openai_api.py`, `chat_mixin.py`, `mcp_app.py`, `Citation`, `ChatSession`, `GeminiClient`, `ChatHistory`, `types/__init__.py`, `client.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Why does `TestGeminiClient` connect `TestGeminiClient` to `research_mixin.py`, `runtime.py`, `Model`, `utils/__init__.py`, `AuthError`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `GeminiClient` (e.g. with `_build_client()` and `AccountStatus`) actually correct?**
  _`GeminiClient` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Are the 10 inferred relationships involving `ModelOutput` (e.g. with `ChatHistory` and `ChatTurn`) actually correct?**
  _`ModelOutput` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `GeminiRuntime` (e.g. with `ServiceBusyError` and `SessionGate`) actually correct?**
  _`GeminiRuntime` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `TestGeminiClient` (e.g. with `AccountStatus` and `Model`) actually correct?**
  _`TestGeminiClient` has 5 INFERRED edges - model-reasoned connections that need verification._