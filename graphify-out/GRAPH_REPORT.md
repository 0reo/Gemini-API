# Graph Report - Gemini-API  (2026-06-28)

## Corpus Check
- 75 files · ~52,839 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 846 nodes · 1562 edges · 72 communities (64 shown, 8 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 95 edges (avg confidence: 0.65)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1c703ac8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Model Output and Candidate Models|Model Output and Candidate Models]]
- [[_COMMUNITY_Core Client Configurations|Core Client Configurations]]
- [[_COMMUNITY_Command Line Interface Commands|Command Line Interface Commands]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Gem Management Operations|Gem Management Operations]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Client Integration Testing|Client Integration Testing]]
- [[_COMMUNITY_Async Media Download Management|Async Media Download Management]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_RPC Batch Execution|RPC Batch Execution]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Chat Management Operations|Chat Management Operations]]
- [[_COMMUNITY_Content Generation and Streaming|Content Generation and Streaming]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Gem Management Tests|Gem Management Tests]]
- [[_COMMUNITY_Brand Assets and Icons|Brand Assets and Icons]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Brand Identity and Banners|Brand Identity and Banners]]
- [[_COMMUNITY_API Logos and Graphics|API Logos and Graphics]]
- [[_COMMUNITY_Image Saving Tests|Image Saving Tests]]
- [[_COMMUNITY_Placeholder and Sample Data|Placeholder and Sample Data]]
- [[_COMMUNITY_Session Cookie Management|Session Cookie Management]]
- [[_COMMUNITY_Package Root Directory|Package Root Directory]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]
- [[_COMMUNITY_Community 35|Community 35]]
- [[_COMMUNITY_Community 36|Community 36]]
- [[_COMMUNITY_Community 37|Community 37]]
- [[_COMMUNITY_Community 38|Community 38]]
- [[_COMMUNITY_Community 39|Community 39]]
- [[_COMMUNITY_Community 40|Community 40]]
- [[_COMMUNITY_Community 41|Community 41]]
- [[_COMMUNITY_Community 42|Community 42]]
- [[_COMMUNITY_Community 43|Community 43]]
- [[_COMMUNITY_Community 44|Community 44]]
- [[_COMMUNITY_Community 45|Community 45]]
- [[_COMMUNITY_Community 46|Community 46]]
- [[_COMMUNITY_Community 47|Community 47]]
- [[_COMMUNITY_Community 48|Community 48]]
- [[_COMMUNITY_Community 49|Community 49]]
- [[_COMMUNITY_Community 50|Community 50]]
- [[_COMMUNITY_Community 51|Community 51]]
- [[_COMMUNITY_Community 52|Community 52]]
- [[_COMMUNITY_Community 53|Community 53]]
- [[_COMMUNITY_Community 54|Community 54]]
- [[_COMMUNITY_Community 55|Community 55]]
- [[_COMMUNITY_Community 56|Community 56]]
- [[_COMMUNITY_Community 57|Community 57]]
- [[_COMMUNITY_Community 58|Community 58]]
- [[_COMMUNITY_Community 59|Community 59]]
- [[_COMMUNITY_Community 60|Community 60]]
- [[_COMMUNITY_Community 61|Community 61]]
- [[_COMMUNITY_Community 62|Community 62]]
- [[_COMMUNITY_Community 63|Community 63]]
- [[_COMMUNITY_Community 64|Community 64]]
- [[_COMMUNITY_Community 65|Community 65]]
- [[_COMMUNITY_Community 66|Community 66]]
- [[_COMMUNITY_Community 67|Community 67]]
- [[_COMMUNITY_Community 68|Community 68]]
- [[_COMMUNITY_Community 69|Community 69]]
- [[_COMMUNITY_Community 70|Community 70]]
- [[_COMMUNITY_Community 71|Community 71]]

## God Nodes (most connected - your core abstractions)
1. `GeminiClient` - 47 edges
2. `ModelOutput` - 43 edges
3. `TestGeminiClient` - 31 edges
4. `ChatSession` - 29 edges
5. `RPCData` - 25 edges
6. `get_nested_value()` - 25 edges
7. `ServerSettings` - 23 edges
8. `Usage` - 22 edges
9. `Model` - 21 edges
10. `Candidate` - 20 edges

## Surprising Connections (you probably didn't know these)
- `test_handle_chat_completions_maps_upstream_errors()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_non_streaming()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_passes_files_from_image_url()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_requires_messages()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py
- `test_handle_chat_completions_streaming_chunks()` --calls--> `run()`  [INFERRED]
  tests/test_openai_api.py → cli.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Sample PDF Document Structure** — assets_sample_sample_pdf, assets_sample_pdf_format, assets_sample_lorem_ipsum [INFERRED 0.75]
- **Gemini Wordmark Visual Composition** — assets_banner_gemini_wordmark, assets_banner_star_icon, assets_banner_color_gradient [EXTRACTED 1.00]
- **Favicon Visual Identity** — assets_favicon_four_pointed_star, assets_favicon_purple_cyan_gradient, assets_favicon_black_background [EXTRACTED 1.00]
- **Dual Sparkle Logo Composition** — assets_logo_gemini_api_brand_mark, assets_logo_primary_sparkle, assets_logo_accent_sparkle, assets_logo_radial_gradient [EXTRACTED 1.00]

## Communities (72 total, 8 thin omitted)

### Community 0 - "Model Output and Candidate Models"
Cohesion: 0.22
Nodes (5): ChatMixin, Fetch the complete conversation history by chat ID, ordered from the latest turn, Mixin class providing chat management functionality for GeminiClient.      Handl, Fetch the latest model response from a chat by its cid.          ``read_chat`` r, Delete a specific conversation by chat id.          Parameters         ---------

### Community 1 - "Core Client Configurations"
Cohesion: 0.20
Nodes (7): load_cookies_with_meta(), persist_cookies(), Path, load_browser_cookies(), Try to load cookies from all supported browsers and return combined cookiejar., Set the log level for gemini_webapi. The default log level is "INFO".      Note:, set_log_level()

### Community 2 - "Command Line Interface Commands"
Cohesion: 0.17
Nodes (21): _build_client(), build_parser(), _cleanup(), cmd_ask(), cmd_download(), cmd_inspect(), cmd_list(), cmd_read() (+13 more)

### Community 3 - "Community 3"
Cohesion: 0.09
Nodes (22): 1. What does it connect to?, 2. Who will use it?, 3. How many distinct actions does it expose?, 4. Does a tool need mid-call user input or rich display?, 5. What auth does the upstream service use?, Beyond tools — the other primitives, Build an MCP Server, Elicitation (structured input, no UI build) (+14 more)

### Community 4 - "Gem Management Operations"
Cohesion: 0.26
Nodes (10): Middleware, http_auth_middleware(), HTTP mode must authenticate every request; fail closed at startup., validate_http_startup(), MCP and OpenAI-compatible HTTP server for gemini-webapi., main(), _parse_upload_roots(), Path (+2 more)

### Community 5 - "Community 5"
Cohesion: 0.23
Nodes (7): Poll deep research status until completion or timeout.          Parameters, DeepResearchPlan, DeepResearchStatus, Status snapshot returned by the deep research polling RPC., Structured deep research plan extracted from Gemini's confirmation response., DeepResearchResult, High-level result of a deep research run.

### Community 7 - "Async Media Download Management"
Cohesion: 0.15
Nodes (15): Get the full size URL of an image., Create a new custom gem.          Parameters         ----------         name: `s, extract_json_from_response(), _get_char_count_for_utf16_units(), get_clean_text(), get_delta_by_fp_len(), get_nested_value(), parse_response_by_frame() (+7 more)

### Community 8 - "Community 8"
Cohesion: 0.11
Nodes (18): `app.callServerTool({ name, arguments })`, `app.downloadFile({ name, mimeType, content })`, `app.getHostContext()` / `app.onhostcontextchanged = (ctx) => {...}`, `app.ontoolinput = ({ arguments }) => {...}`, `app.ontoolinputpartial = ({ arguments }) => {...}` / `app.ontoolcancelled = () => {...}`, `app.ontoolresult = ({ content }) => {...}`, `app.openLink({ url })`, `app.requestDisplayMode({ mode })` (+10 more)

### Community 9 - "Community 9"
Cohesion: 0.15
Nodes (18): Enum, ChatSession, Chat data to retrieve conversation history. Only if all 3 ids are provided will, Endpoint, GRPC, Headers, Google RPC ids used in Gemini API., GeminiError (+10 more)

### Community 10 - "RPC Batch Execution"
Cohesion: 0.15
Nodes (10): GeminiClient, Cookies, Returns the cookies used for the current session., Returns a `ChatSession` object attached to this client.          Parameters, Set the cookies to use for the session., Get SNlM0e value as access token. Without this token posting will fail with 400, Start the background task to automatically refresh cookies., Send initial RPC calls to set up the session. (+2 more)

### Community 11 - "Community 11"
Cohesion: 0.48
Nodes (10): FastMCP, build_mcp(), chat_history_to_dict(), chat_info_list(), dumps(), gem_to_dict(), _image_dict(), model_output_to_dict() (+2 more)

### Community 12 - "Chat Management Operations"
Cohesion: 0.22
Nodes (4): Fetch and parse recent chats., List all conversations.          Returns         -------         `list[gemini_we, ChatInfo, Chat information from the user's account.      Parameters     ----------     cid

### Community 13 - "Content Generation and Streaming"
Cohesion: 0.10
Nodes (20): Apply System Prompt with Gemini Gems, Check and Switch to Other Reply Candidates, Continue Previous Conversations, Conversations Across Multiple Turns, Delete Previous Conversations from Gemini History, Generate and Edit Images, Generate Content, Generate Content with Files (+12 more)

### Community 14 - "Community 14"
Cohesion: 0.14
Nodes (13): Architecture: two deployment shapes, Build an MCP App (Interactive UI Widgets), Claude host specifics, Design notes that save you a rewrite, How widgets attach to tools, MCPB-packaged MCP app (local + UI), Reference files, Remote MCP app (most common) (+5 more)

### Community 15 - "Community 15"
Cohesion: 0.14
Nodes (13): Anthropic Directory hard requirements, Bad, Content types beyond text, Descriptions, Disambiguate siblings, Errors, Good, How many tools? (+5 more)

### Community 17 - "Brand Assets and Icons"
Cohesion: 0.33
Nodes (7): Black Background, Favicon (Gemini Sparkle Icon), Four-Pointed Star, Gemini Brand Logo, Minimalist Icon Design, Purple-to-Cyan Gradient, Sparkle Shape (Concave Star)

### Community 18 - "Community 18"
Cohesion: 0.16
Nodes (6): GeneratedMedia, GeneratedVideo, Video generated by Gemini.      Parameters     ----------     client_ref: `Gemin, A single video object returned from Gemini.      Parameters     ----------     u, Media (audio/video) generated by Google's AI.      Parameters     ----------, Video

### Community 19 - "Brand Identity and Banners"
Cohesion: 0.60
Nodes (6): Gemini Brand Banner, Black Background, Blue-Purple-Coral Gradient, Gemini Wordmark, Google Gemini Brand Identity, Four-Pointed Star Icon

### Community 20 - "API Logos and Graphics"
Cohesion: 0.53
Nodes (6): Accent Four-Point Sparkle, Gemini-API Brand Logo, Gemini Brand Color Palette, Primary Four-Point Sparkle, Multicolor Radial Gradient Fill, Square Icon Canvas (1080x1080)

### Community 22 - "Placeholder and Sample Data"
Cohesion: 0.50
Nodes (4): Lorem ipsum, PDF File Format, Placeholder Text, Sample PDF

### Community 23 - "Session Cookie Management"
Cohesion: 0.23
Nodes (8): Any, AsyncSession, Path, Base implementation: simple download., Internal helper to download a file and determine its extension., Internal method for GeneratedVideo, handling thumbnails and polling., Internal method for GeneratedMedia, handling audio/video downloads and polling., Saves the video to disk.          Parameters         ----------         path: `s

### Community 25 - "Community 25"
Cohesion: 0.16
Nodes (10): Parses individual candidate data from the Gemini response.          Parameters, Candidate, A single reply candidate object in the model output. A full response from Gemini, Auto unescape HTML entities in text/thoughts if any., GeneratedImage, Image, Image retrieved from web.      Returned when asking Gemini to "SEND an image of, Image generated by Gemini.      Returned when asking Gemini to "GENERATE an imag (+2 more)

### Community 26 - "Community 26"
Cohesion: 0.27
Nodes (11): _is_under_root(), Path, Resolve and validate a local image path before upload to Gemini., resolve_allowed_image(), Path, Tests for MCP server security helpers., _settings(), test_resolve_allowed_image_accepts_png() (+3 more)

### Community 27 - "Community 27"
Cohesion: 0.18
Nodes (6): BaseModel, Fetch the conversation history for this session.          Parameters         ---, ChatHistory, ChatTurn, Represents a single turn (message) in a chat conversation.      Parameters     -, Represents the complete history of a chat conversation, ordered from the latest

### Community 28 - "Community 28"
Cohesion: 0.17
Nodes (3): Choose a candidate from the last `ModelOutput` to control the ongoing conversati, ModelOutput, Classified output from gemini.google.com      Parameters     ----------     meta

### Community 29 - "Community 29"
Cohesion: 0.17
Nodes (11): Auth for MCP Servers, Claude-specific authentication, Hosting providers with built-in DCR/CIMD support, Local servers and OAuth, SDK helpers — don't hand-roll, The three tiers, Tier 1: No auth / static API key, Tier 2: OAuth 2.0 via CIMD (preferred per spec 2025-11-25) (+3 more)

### Community 30 - "Community 30"
Cohesion: 0.31
Nodes (5): AsyncSession, Path, Base implementation: simple download., Internal method for saving GeneratedImage, handling full size resolution., Saves the image to disk.          Parameters         ----------         path: `s

### Community 31 - "Community 31"
Cohesion: 0.17
Nodes (11): Build an MCPB (Bundled Local MCP Server), Build pipeline, Manifest, MCPB has no sandbox — security is on you, MCPB + UI widgets, Node, Python, Reference files (+3 more)

### Community 32 - "Community 32"
Cohesion: 0.33
Nodes (5): IntEnum, AccountStatus, ErrorCode, Numeric status codes returned by the GetUserStatus RPC and their descriptions., Known error codes returned from server.

### Community 33 - "Community 33"
Cohesion: 0.20
Nodes (12): Dependabot Configuration, github-actions Package Ecosystem, pip Package Ecosystem, ncipollo/release-action, Semver Tag Push Trigger, Create GitHub Release Workflow, Build Package Job, gemini-webapi PyPI Package (+4 more)

### Community 34 - "Community 34"
Cohesion: 0.50
Nodes (11): Pattern, _collect_research_notes(), _extract_chat_id(), extract_deep_research_plan(), extract_deep_research_status_payload(), _extract_research_id(), _find_first_dict_key(), _find_first_match() (+3 more)

### Community 35 - "Community 35"
Cohesion: 0.08
Nodes (26): Authentication (Gemini account), Browser cookie auth on Linux, Concurrency, Cursor wiring, Environment variables, Error responses, Example: graphify via custom OpenAI provider, HTTP bearer auth (fail closed) (+18 more)

### Community 36 - "Community 36"
Cohesion: 0.29
Nodes (6): BaseHTTPMiddleware, JSONResponse, Request, bearer_token_ok(), BearerAuthMiddleware, Require Authorization: Bearer on all HTTP routes (MCP + OpenAI).

### Community 37 - "Community 37"
Cohesion: 0.20
Nodes (9): Cancellation — honor the abort signal, Completion — autocomplete for prompt args, `instructions` — system prompt injection, Logging — structured, level-aware, Progress — for long-running tools, Roots — query workspace boundaries, Sampling — delegate LLM calls to the host, Server capabilities — the rest of the spec (+1 more)

### Community 38 - "Community 38"
Cohesion: 0.22
Nodes (8): ⚠️ Check capability first — support is new, Elicitation — spec-native user input, fastmcp response_type shorthand, Schema constraints, Security, The canonical pattern, Three-state response, When to escalate to widgets

### Community 39 - "Community 39"
Cohesion: 0.22
Nodes (8): Connect users, Deploy, Deployment checklist, FastMCP 3.x (Python), Remote Streamable-HTTP MCP Server — Scaffold, Search + execute pattern (large API surface), Test it, TypeScript SDK (`@modelcontextprotocol/sdk`)

### Community 40 - "Community 40"
Cohesion: 0.24
Nodes (13): _extract_cookie_value(), _get_cookie_cache_dir(), _get_cookies_cache_path(), AsyncSession, Cookies, Path, Save persistent cookies to cache file., Extract a cookie value from a curl_cffi Cookies jar. (+5 more)

### Community 41 - "Community 41"
Cohesion: 0.22
Nodes (8): Checklist before shipping, Command injection, Local MCP Security, Path traversal, Read-only by default, Resource limits, Roots — ask the host, don't hardcode, Secrets

### Community 42 - "Community 42"
Cohesion: 0.22
Nodes (7): Authentication, Features, <img src="https://raw.githubusercontent.com/HanaokaYuzu/Gemini-API/master/assets/logo.svg" width="35px" alt="Gemini Icon" /> Gemini-API, Installation, References, Stargazers, Table of Contents

### Community 43 - "Community 43"
Cohesion: 0.40
Nodes (3): Response, Execute a batch of requests to Gemini API.          Parameters         ---------, Send warmup RPC calls before querying.

### Community 44 - "Community 44"
Cohesion: 0.25
Nodes (7): Debugging, External images, Iframe sandbox constraints, Inlining the ext-apps bundle, Outbound links, Problem → fix table, Theme & host styles

### Community 45 - "Community 45"
Cohesion: 0.25
Nodes (7): Carousel (multi-item display with actions), Confirm dialog, Display-only (chart / preview), Picker (single-select list), Progress (long-running), Serving widget HTML, Widget Templates

### Community 46 - "Community 46"
Cohesion: 0.25
Nodes (7): Dynamic resources (URI templates), Prompts, Quick decision table, Resources, Resources & Prompts — the other two primitives, Static resources, Subscriptions

### Community 47 - "Community 47"
Cohesion: 0.25
Nodes (7): `compatibility` — gate installs, MCPB Manifest Schema (v0.4), Minimal valid manifest, `server` — launch configuration, Top-level fields, `user_config` — install-time settings, What MCPB does NOT have

### Community 48 - "Community 48"
Cohesion: 0.29
Nodes (6): Abuse protection for authless hosted servers, Cache upstream responses, Hard-allowlisting Anthropic IPs is a product decision, Tiered token-bucket (per-replica backstop), `trust proxy` must match your topology, You don't get a per-user identity

### Community 49 - "Community 49"
Cohesion: 0.29
Nodes (6): Bootstrap, Deploy to Cloudflare Workers, OAuth, Run and deploy, `src/index.ts`, `wrangler.jsonc`

### Community 51 - "Community 51"
Cohesion: 0.40
Nodes (4): Heavy assets go via `callServerTool`, not the result, Payload budgeting, Strategy, Symptom → cause

### Community 52 - "Community 52"
Cohesion: 0.11
Nodes (12): GemMixin, Mixin class providing gem-related functionality for GeminiClient., Returns a `GemJar` object containing cached gems.         Only available after c, Delete a custom gem.          Parameters         ----------         gem: `Gem |, Get a list of available gems from gemini, including system predefined gems and u, Gem, GemJar, Returns a new `GemJar` containing gems that match the given filters.          Pa (+4 more)

### Community 53 - "Community 53"
Cohesion: 0.21
Nodes (20): BaseException, handle_chat_completions(), Attach OpenAI-compatible routes (HTTP transport only)., register_openai_routes(), chat_completion_payload(), _decode_image_url(), estimate_token_count(), exception_to_http() (+12 more)

### Community 54 - "Community 54"
Cohesion: 0.14
Nodes (8): Fetch user status and parse available models dynamically from the Gemini API., List all available models for the current account.         Model list is only av, Map numeric account status codes to AccountStatus enum members.          Paramet, AvailableModel, Build a mapping from `model_id` to `model_name` for all registered models., Check if the model is restricted to Gemini Advanced/Plus tiers., Derive (capacity, capacity_field) from account flags.          Parameters, Available model resolved dynamically from the Gemini RPC API.      Combines mode

### Community 55 - "Community 55"
Cohesion: 0.50
Nodes (4): Create a Custom Gem, Delete a Custom Gem, Manage Custom Gems, Update an Existing Gem

### Community 58 - "Community 58"
Cohesion: 0.19
Nodes (6): Any, Resolve a model name string to an :class:`AvailableModel` (preferred)         or, Try to upgrade a :class:`Model` enum to an :class:`AvailableModel`         from, Internal method which actually sends content generation requests., Model, Extract the internal model_id from the model_header.

### Community 59 - "Community 59"
Cohesion: 0.23
Nodes (8): BytesIO, Path, Generates contents with prompt.         Use as a shortcut for `GeminiClient.gene, Generates contents with prompt in streaming mode within this chat session., Close the client and save cookies.          Parameters         ----------, Reset the timer for closing the client when a new request is made., Generates contents with prompt.          Parameters         ----------         p, Generates contents with prompt in streaming mode.          This method sends a r

### Community 60 - "Community 60"
Cohesion: 0.40
Nodes (4): gemini-webapi, GEMINI_COOKIES_JSON, PYTHONPATH, python

### Community 62 - "Community 62"
Cohesion: 0.14
Nodes (20): _output(), Path, Tests for OpenAI-compatible HTTP shim helpers and handlers., _runtime(), _settings(), test_chat_completion_payload_shape(), test_exception_to_http_maps_usage_limit(), test_finish_reason_length_when_max_tokens_exceeded() (+12 more)

### Community 63 - "Community 63"
Cohesion: 0.23
Nodes (6): Send a deep research prompt and extract the plan Gemini proposes.          Param, Confirm and start a deep research plan.          Parameters         ----------, Mixin class providing deep research workflow helpers., Probe account/model capability RPCs and return raw parsed snapshots., Run a full deep research cycle: plan → start → wait → result.          Parameter, ResearchMixin

### Community 64 - "Community 64"
Cohesion: 0.15
Nodes (12): Current state, Gap 1 — Vision / multimodal, Gap 2 — `max_completion_tokens` and `finish_reason`, Gap 3 — `temporary` mode, Gap 4 — Request timeout default, Gap 5 — Concurrent requests, Gap 6 — Error responses, Gap 7 — Tests (+4 more)

### Community 65 - "Community 65"
Cohesion: 0.23
Nodes (9): Exception, APIError, AuthError, ImageGenerationError, Exception for package-level errors which need to be fixed in the future developm, Exception for generated image parsing errors., Exception for authentication errors caused by invalid credentials/cookies., Decorator to check if GeminiClient is running before making a request.     Suppo (+1 more)

### Community 66 - "Community 66"
Cohesion: 0.22
Nodes (10): CLI Commands, CLI Tool, Cookie Setup, Deep Research Workflow, acheong08/Bard, Gemini-API Project, Google AI Studio, Google Gemini Web App (+2 more)

### Community 67 - "Community 67"
Cohesion: 0.28
Nodes (9): _generate_random_name(), parse_file_name(), AsyncSession, BytesIO, Path, Parse the file name from the given path or generate a random one for in-memory d, Generate a random filename using a large integer for better performance., Upload a file to Google's server and return its identifier.      Parameters (+1 more)

### Community 68 - "Community 68"
Cohesion: 0.25
Nodes (8): Deep Research, browser-cookie3 Optional Dependency, ChatSession, GeminiClient, Gemini Gems, gemini_webapi Python Package, loguru Logging, ModelOutput

### Community 69 - "Community 69"
Cohesion: 0.29
Nodes (6): Context, _runtime(), openai_models_payload(), Any, _runtime_from_mcp(), GeminiRuntime

### Community 70 - "Community 70"
Cohesion: 0.29
Nodes (4): Update an existing custom gem.          Parameters         ----------         ge, Serializes object into formatted payload ready for RPC call., Helper class containing necessary data for Google RPC calls.      Parameters, RPCData

### Community 71 - "Community 71"
Cohesion: 0.40
Nodes (3): build_model_header(), Builds the complete HTTP header dictionary required for model selection., Dynamically build the request header for this model.          Returns         --

## Ambiguous Edges - Review These
- `Google Gemini Web App` → `acheong08/Bard`  [AMBIGUOUS]
  README.md · relation: conceptually_related_to

## Knowledge Gaps
- **223 isolated node(s):** `python`, `PYTHONPATH`, `GEMINI_COOKIES_JSON`, `gemini-webapi`, `What works today` (+218 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `Google Gemini Web App` and `acheong08/Bard`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **Why does `GeminiClient` connect `RPC Batch Execution` to `Model Output and Candidate Models`, `Core Client Configurations`, `Command Line Interface Commands`, `Client Integration Testing`, `Async Media Download Management`, `Community 9`, `Gem Management Tests`, `Image Saving Tests`, `Community 25`, `Community 32`, `Community 43`, `Community 50`, `Community 52`, `Community 54`, `Community 58`, `Community 59`, `Community 63`, `Community 65`, `Community 69`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Why does `ModelOutput` connect `Community 28` to `Model Output and Candidate Models`, `Community 5`, `Community 27`, `Community 9`, `Community 11`, `Community 18`, `Community 53`, `Community 25`, `Community 58`, `Community 59`, `Community 62`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Why does `TestGeminiClient` connect `Client Integration Testing` to `Community 65`, `Community 58`, `Community 52`, `Community 9`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `GeminiClient` (e.g. with `_build_client()` and `AccountStatus`) actually correct?**
  _`GeminiClient` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `ModelOutput` (e.g. with `ChatHistory` and `ChatTurn`) actually correct?**
  _`ModelOutput` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 4 inferred relationships involving `TestGeminiClient` (e.g. with `Model` and `AuthError`) actually correct?**
  _`TestGeminiClient` has 4 INFERRED edges - model-reasoned connections that need verification._