# Graph Report - Gemini-API  (2026-06-28)

## Corpus Check
- 39 files · ~29,594 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 510 nodes · 1058 edges · 26 communities (22 shown, 4 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 70 edges (avg confidence: 0.6)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fbe07905`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Model Output and Candidate Models|Model Output and Candidate Models]]
- [[_COMMUNITY_Core Client Configurations|Core Client Configurations]]
- [[_COMMUNITY_Command Line Interface Commands|Command Line Interface Commands]]
- [[_COMMUNITY_Gem Management Operations|Gem Management Operations]]
- [[_COMMUNITY_Client Integration Testing|Client Integration Testing]]
- [[_COMMUNITY_Async Media Download Management|Async Media Download Management]]
- [[_COMMUNITY_RPC Batch Execution|RPC Batch Execution]]
- [[_COMMUNITY_Chat Management Operations|Chat Management Operations]]
- [[_COMMUNITY_Content Generation and Streaming|Content Generation and Streaming]]
- [[_COMMUNITY_Gem Management Tests|Gem Management Tests]]
- [[_COMMUNITY_Brand Assets and Icons|Brand Assets and Icons]]
- [[_COMMUNITY_Brand Identity and Banners|Brand Identity and Banners]]
- [[_COMMUNITY_API Logos and Graphics|API Logos and Graphics]]
- [[_COMMUNITY_Image Saving Tests|Image Saving Tests]]
- [[_COMMUNITY_Placeholder and Sample Data|Placeholder and Sample Data]]
- [[_COMMUNITY_Session Cookie Management|Session Cookie Management]]
- [[_COMMUNITY_Package Root Directory|Package Root Directory]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 36|Community 36]]
- [[_COMMUNITY_Community 40|Community 40]]
- [[_COMMUNITY_Community 54|Community 54]]
- [[_COMMUNITY_Community 58|Community 58]]
- [[_COMMUNITY_Community 59|Community 59]]
- [[_COMMUNITY_Community 60|Community 60]]

## God Nodes (most connected - your core abstractions)
1. `GeminiClient` - 44 edges
2. `ModelOutput` - 36 edges
3. `TestGeminiClient` - 31 edges
4. `ChatSession` - 29 edges
5. `RPCData` - 25 edges
6. `get_nested_value()` - 25 edges
7. `Usage` - 22 edges
8. `Model` - 19 edges
9. `AvailableModel` - 19 edges
10. `Candidate` - 19 edges

## Surprising Connections (you probably didn't know these)
- `_build_client()` --calls--> `GeminiClient`  [INFERRED]
  cli.py → src/gemini_webapi/client.py
- `_init_client()` --calls--> `set_log_level()`  [INFERRED]
  cli.py → src/gemini_webapi/utils/logger.py
- `TestGeminiClient` --uses--> `Model`  [INFERRED]
  tests/test_client_features.py → src/gemini_webapi/constants.py
- `TestGeminiClient` --uses--> `AuthError`  [INFERRED]
  tests/test_client_features.py → src/gemini_webapi/exceptions.py
- `TestGemMixin` --uses--> `AuthError`  [INFERRED]
  tests/test_gem_mixin.py → src/gemini_webapi/exceptions.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Sample PDF Document Structure** — assets_sample_sample_pdf, assets_sample_pdf_format, assets_sample_lorem_ipsum [INFERRED 0.75]
- **Gemini Wordmark Visual Composition** — assets_banner_gemini_wordmark, assets_banner_star_icon, assets_banner_color_gradient [EXTRACTED 1.00]
- **Favicon Visual Identity** — assets_favicon_four_pointed_star, assets_favicon_purple_cyan_gradient, assets_favicon_black_background [EXTRACTED 1.00]
- **Dual Sparkle Logo Composition** — assets_logo_gemini_api_brand_mark, assets_logo_primary_sparkle, assets_logo_accent_sparkle, assets_logo_radial_gradient [EXTRACTED 1.00]

## Communities (26 total, 4 thin omitted)

### Community 0 - "Model Output and Candidate Models"
Cohesion: 0.22
Nodes (5): Response, Get the full size URL of an image., Execute a batch of requests to Gemini API.          Parameters         ---------, Send initial RPC calls to set up the session., Send required setup activity to Gemini.

### Community 1 - "Core Client Configurations"
Cohesion: 0.40
Nodes (3): build_model_header(), Builds the complete HTTP header dictionary required for model selection., Dynamically build the request header for this model.          Returns         --

### Community 2 - "Command Line Interface Commands"
Cohesion: 0.17
Nodes (21): _build_client(), build_parser(), _cleanup(), cmd_ask(), cmd_download(), cmd_inspect(), cmd_list(), cmd_read() (+13 more)

### Community 4 - "Gem Management Operations"
Cohesion: 0.10
Nodes (12): GemMixin, Mixin class providing gem-related functionality for GeminiClient., Returns a `GemJar` object containing cached gems.         Only available after c, Update an existing custom gem.          Parameters         ----------         ge, Delete a custom gem.          Parameters         ----------         gem: `Gem |, Gem, GemJar, Returns a new `GemJar` containing gems that match the given filters.          Pa (+4 more)

### Community 7 - "Async Media Download Management"
Cohesion: 0.06
Nodes (48): Enum, Exception, IntEnum, ChatSession, Chat data to retrieve conversation history. Only if all 3 ids are provided will, AccountStatus, Endpoint, ErrorCode (+40 more)

### Community 10 - "RPC Batch Execution"
Cohesion: 0.16
Nodes (10): GeminiClient, Cookies, Returns the cookies used for the current session., Returns a `ChatSession` object attached to this client.          Parameters, Set the cookies to use for the session., Get SNlM0e value as access token. Without this token posting will fail with 400, Close the client and save cookies.          Parameters         ----------, Reset the timer for closing the client when a new request is made. (+2 more)

### Community 12 - "Chat Management Operations"
Cohesion: 0.06
Nodes (41): Pattern, ChatMixin, Fetch the complete conversation history by chat ID, ordered from the latest turn, Mixin class providing chat management functionality for GeminiClient.      Handl, Fetch the latest model response from a chat by its cid.          ``read_chat`` r, Fetch and parse recent chats., Delete a specific conversation by chat id.          Parameters         ---------, List all conversations.          Returns         -------         `list[gemini_we (+33 more)

### Community 13 - "Content Generation and Streaming"
Cohesion: 0.08
Nodes (24): Apply System Prompt with Gemini Gems, Check and Switch to Other Reply Candidates, Continue Previous Conversations, Conversations Across Multiple Turns, Create a Custom Gem, Delete a Custom Gem, Delete Previous Conversations from Gemini History, Generate and Edit Images (+16 more)

### Community 17 - "Brand Assets and Icons"
Cohesion: 0.33
Nodes (7): Black Background, Favicon (Gemini Sparkle Icon), Four-Pointed Star, Gemini Brand Logo, Minimalist Icon Design, Purple-to-Cyan Gradient, Sparkle Shape (Concave Star)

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
Cohesion: 0.18
Nodes (10): Any, AsyncSession, Path, Base implementation: simple download., Internal helper to download a file and determine its extension., A single video object returned from Gemini.      Parameters     ----------     u, Internal method for GeneratedVideo, handling thumbnails and polling., Internal method for GeneratedMedia, handling audio/video downloads and polling. (+2 more)

### Community 25 - "Community 25"
Cohesion: 0.06
Nodes (27): BaseModel, Parses individual candidate data from the Gemini response.          Parameters, Choose a candidate from the last `ModelOutput` to control the ongoing conversati, Fetch the conversation history for this session.          Parameters         ---, Candidate, A single reply candidate object in the model output. A full response from Gemini, Auto unescape HTML entities in text/thoughts if any., ChatHistory (+19 more)

### Community 30 - "Community 30"
Cohesion: 0.31
Nodes (5): AsyncSession, Path, Base implementation: simple download., Internal method for saving GeneratedImage, handling full size resolution., Saves the image to disk.          Parameters         ----------         path: `s

### Community 33 - "Community 33"
Cohesion: 0.06
Nodes (37): Dependabot Configuration, github-actions Package Ecosystem, pip Package Ecosystem, ncipollo/release-action, Semver Tag Push Trigger, Create GitHub Release Workflow, Build Package Job, gemini-webapi PyPI Package (+29 more)

### Community 36 - "Community 36"
Cohesion: 0.18
Nodes (9): Send a deep research prompt and extract the plan Gemini proposes.          Param, Confirm and start a deep research plan.          Parameters         ----------, Mixin class providing deep research workflow helpers., Poll deep research status until completion or timeout.          Parameters, Probe account/model capability RPCs and return raw parsed snapshots., Run a full deep research cycle: plan → start → wait → result.          Parameter, ResearchMixin, DeepResearchStatus (+1 more)

### Community 40 - "Community 40"
Cohesion: 0.28
Nodes (9): _generate_random_name(), parse_file_name(), AsyncSession, BytesIO, Path, Parse the file name from the given path or generate a random one for in-memory d, Generate a random filename using a large integer for better performance., Upload a file to Google's server and return its identifier.      Parameters (+1 more)

### Community 54 - "Community 54"
Cohesion: 0.14
Nodes (8): Fetch user status and parse available models dynamically from the Gemini API., List all available models for the current account.         Model list is only av, Map numeric account status codes to AccountStatus enum members.          Paramet, AvailableModel, Build a mapping from `model_id` to `model_name` for all registered models., Check if the model is restricted to Gemini Advanced/Plus tiers., Derive (capacity, capacity_field) from account flags.          Parameters, Available model resolved dynamically from the Gemini RPC API.      Combines mode

### Community 58 - "Community 58"
Cohesion: 0.23
Nodes (5): Any, Resolve a model name string to an :class:`AvailableModel` (preferred)         or, Try to upgrade a :class:`Model` enum to an :class:`AvailableModel`         from, Internal method which actually sends content generation requests., Model

### Community 59 - "Community 59"
Cohesion: 0.26
Nodes (7): BytesIO, Path, Generates contents with prompt.         Use as a shortcut for `GeminiClient.gene, Generates contents with prompt in streaming mode within this chat session., Send warmup RPC calls before querying., Generates contents with prompt.          Parameters         ----------         p, Generates contents with prompt in streaming mode.          This method sends a r

### Community 60 - "Community 60"
Cohesion: 0.40
Nodes (4): gemini-webapi, GEMINI_COOKIES_JSON, PYTHONPATH, python

## Ambiguous Edges - Review These
- `Google Gemini Web App` → `acheong08/Bard`  [AMBIGUOUS]
  README.md · relation: conceptually_related_to

## Knowledge Gaps
- **54 isolated node(s):** `python`, `PYTHONPATH`, `GEMINI_COOKIES_JSON`, `gemini-webapi`, `Features` (+49 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `Google Gemini Web App` and `acheong08/Bard`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **Why does `GeminiClient` connect `RPC Batch Execution` to `Model Output and Candidate Models`, `Command Line Interface Commands`, `Gem Management Operations`, `Community 36`, `Client Integration Testing`, `Async Media Download Management`, `Chat Management Operations`, `Gem Management Tests`, `Image Saving Tests`, `Community 54`, `Community 25`, `Community 58`, `Community 59`?**
  _High betweenness centrality (0.111) - this node is a cross-community bridge._
- **Why does `TestGeminiClient` connect `Client Integration Testing` to `Community 58`, `Gem Management Operations`, `Async Media Download Management`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Why does `ModelOutput` connect `Community 25` to `Community 58`, `Community 59`, `Chat Management Operations`, `Async Media Download Management`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `GeminiClient` (e.g. with `_build_client()` and `AccountStatus`) actually correct?**
  _`GeminiClient` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `ModelOutput` (e.g. with `ChatHistory` and `ChatTurn`) actually correct?**
  _`ModelOutput` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 4 inferred relationships involving `TestGeminiClient` (e.g. with `Model` and `AuthError`) actually correct?**
  _`TestGeminiClient` has 4 INFERRED edges - model-reasoned connections that need verification._