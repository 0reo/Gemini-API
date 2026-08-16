from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastmcp import Context, FastMCP

from ..constants import Model
from .openai_api import register_openai_routes
from .runtime import GeminiRuntime
from .session_gate import ServiceBusyError
from .upload_guard import resolve_allowed_upload
from .serialize import (
    chat_history_to_dict,
    chat_info_list,
    dumps,
    gem_to_dict,
    model_output_to_dict,
    research_result_to_dict,
)
from .settings import ServerSettings


def _runtime(ctx: Context) -> GeminiRuntime:
    return ctx.lifespan_context["runtime"]


def _model_or_unspecified(model: str | None):
    """Coerce an omitted model to UNSPECIFIED; the client rejects None outright."""
    return model if model is not None else Model.UNSPECIFIED


def _resolve_attachments(
    runtime: GeminiRuntime,
    file_path: str | None = None,
    file_paths: list[str] | None = None,
    image_path: str | None = None,
    image_paths: list[str] | None = None,
) -> list[Path] | None:
    """Validate every attachment path; `image_*` are legacy aliases of `file_*`."""
    paths: list[str] = []
    if file_paths:
        paths.extend(file_paths)
    if file_path:
        paths.append(file_path)
    if image_paths:
        paths.extend(image_paths)
    if image_path:
        paths.append(image_path)
    if not paths:
        return None
    return [resolve_allowed_upload(path, runtime.settings) for path in paths]


@asynccontextmanager
async def _locked(ctx: Context | None):
    runtime = _runtime(ctx)
    try:
        async with runtime.locked("mcp", wait=False):
            await runtime.ensure_can_generate()
            yield runtime
    except ServiceBusyError as exc:
        raise RuntimeError(
            f"Server busy serving another request; retry in {exc.retry_after}s"
        ) from exc


def build_mcp(settings: ServerSettings) -> FastMCP:
    @asynccontextmanager
    async def lifespan(_server: FastMCP):
        runtime = await GeminiRuntime.create(settings)
        try:
            yield {"runtime": runtime}
        finally:
            await runtime.close()

    mcp = FastMCP(
        name="gemini-webapi",
        instructions=(
            "Google Gemini web client. Use gemini_generate for single-turn prompts, "
            "attaching local files (PDF, text, code, data, images) with file_path or "
            "file_paths, gemini_chat_send to continue a chat_id (also accepts "
            "file_path/file_paths), gemini_chat_list/read/delete for "
            "history, gemini_models_list for models, gemini_research_* for deep research, "
            "and gemini_gems_* for custom gems."
        ),
        lifespan=lifespan,
    )

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_generate(
        prompt: Annotated[str, "User message or question"],
        model: Annotated[str | None, "Model name; omit for default"] = None,
        file_path: Annotated[
            str | None,
            "Optional local file to attach (PDF, text, code, data, image, ...)",
        ] = None,
        file_paths: Annotated[
            list[str] | None,
            "Optional list of local files to attach in one turn",
        ] = None,
        image_path: Annotated[
            str | None, "Deprecated alias for file_path"
        ] = None,
        image_paths: Annotated[
            list[str] | None, "Deprecated alias for file_paths"
        ] = None,
        temporary: Annotated[bool, "Hide chat from Gemini history"] = False,
        ctx: Context | None = None,
    ) -> str:
        """Single-turn generation (maps to generate_content). Returns text and metadata."""
        async with _locked(ctx) as runtime:
            files = _resolve_attachments(
                runtime, file_path, file_paths, image_path, image_paths
            )
            output = await runtime.gemini.generate_content(
                prompt,
                files=files,
                model=_model_or_unspecified(model),
                temporary=temporary,
            )
            return dumps(model_output_to_dict(output))

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_chat_send(
        chat_id: Annotated[str, "Existing chat ID (cid)"],
        prompt: Annotated[str, "Follow-up message"],
        model: Annotated[str | None, "Model name override"] = None,
        file_path: Annotated[
            str | None,
            "Optional local file to attach (PDF, text, code, data, image, ...)",
        ] = None,
        file_paths: Annotated[
            list[str] | None,
            "Optional list of local files to attach to this message",
        ] = None,
        ctx: Context | None = None,
    ) -> str:
        """Send a message in an existing chat session."""
        async with _locked(ctx) as runtime:
            files = _resolve_attachments(runtime, file_path, file_paths)
            client = runtime.gemini
            chat_model = _model_or_unspecified(model)
            latest = await client.fetch_latest_chat_response(chat_id)
            if latest:
                chat = client.start_chat(
                    metadata=list(latest.metadata),
                    cid=chat_id,
                    rcid=latest.rcid,
                    model=chat_model,
                )
            else:
                chat = client.start_chat(cid=chat_id, model=chat_model)
            output = await chat.send_message(prompt, files=files)
            return dumps(model_output_to_dict(output))

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_chat_list(ctx: Context | None = None) -> str:
        """List recent Gemini web conversations."""
        async with _locked(ctx) as runtime:
            await runtime.gemini._fetch_recent_chats()
            return dumps(chat_info_list(runtime.gemini.list_chats()))

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_chat_read(
        chat_id: Annotated[str, "Chat ID to read"],
        max_turns: Annotated[int, "Maximum turns to return"] = 20,
        ctx: Context | None = None,
    ) -> str:
        """Read conversation history for a chat."""
        async with _locked(ctx) as runtime:
            history = await runtime.gemini.read_chat(chat_id, limit=max_turns)
            return dumps(chat_history_to_dict(history))

    @mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True})
    async def gemini_chat_delete(
        chat_id: Annotated[str, "Chat ID to delete"],
        ctx: Context | None = None,
    ) -> str:
        """Delete a conversation by chat ID."""
        async with _locked(ctx) as runtime:
            await runtime.gemini.delete_chat(chat_id)
            return dumps({"deleted": chat_id})

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_models_list(ctx: Context | None = None) -> str:
        """List models available for the authenticated account."""
        async with _locked(ctx) as runtime:
            models = runtime.gemini.list_models() or []
            return dumps(
                [
                    {
                        "name": m.model_name,
                        "model_id": m.model_id,
                        "display_name": m.display_name,
                        "advanced_only": m.advanced_only,
                    }
                    for m in models
                ]
            )

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_account_inspect(ctx: Context | None = None) -> str:
        """Probe account capabilities and feature availability."""
        async with _locked(ctx) as runtime:
            snapshot = await runtime.gemini.inspect_account_status()
            return dumps(snapshot)

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_research_start(
        prompt: Annotated[str, "Deep research topic or question"],
        model: Annotated[str | None, "Model override"] = None,
        ctx: Context | None = None,
    ) -> str:
        """Create and start a deep research plan. Returns chat_id and plan metadata."""
        async with _locked(ctx) as runtime:
            plan = await runtime.gemini.create_deep_research_plan(
                prompt=prompt,
                model=_model_or_unspecified(model),
            )
            await runtime.gemini.start_deep_research(plan=plan)
            return dumps(
                {
                    "chat_id": plan.cid,
                    "title": plan.title,
                    "eta_text": plan.eta_text,
                    "steps": plan.steps,
                }
            )

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_research_status(
        chat_id: Annotated[str, "Research chat ID"],
        ctx: Context | None = None,
    ) -> str:
        """Check whether deep research has finished for a chat."""
        async with _locked(ctx) as runtime:
            latest = await runtime.gemini.read_chat(chat_id, limit=1)
            if latest and latest.turns and latest.turns[0].role == "model":
                text = latest.turns[0].text
                return dumps(
                    {
                        "status": "done",
                        "response_length": len(text),
                        "preview": text[:500],
                    }
                )
            return dumps({"status": "in_progress"})

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_research_result(
        chat_id: Annotated[str, "Research chat ID"],
        ctx: Context | None = None,
    ) -> str:
        """Fetch the latest deep research report text."""
        async with _locked(ctx) as runtime:
            output = await runtime.gemini.fetch_latest_chat_response(chat_id)
            return dumps(model_output_to_dict(output))

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_research_run(
        prompt: Annotated[str, "Deep research topic"],
        timeout_seconds: Annotated[int, "Max wait time"] = 1800,
        ctx: Context | None = None,
    ) -> str:
        """Run full deep research: plan, start, wait, return result."""
        async with _locked(ctx) as runtime:
            result = await runtime.gemini.deep_research(
                prompt=prompt,
                timeout=float(timeout_seconds),
            )
            return dumps(research_result_to_dict(result))

    @mcp.tool(annotations={"readOnlyHint": True})
    async def gemini_gems_list(
        include_hidden: Annotated[bool, "Include hidden gems"] = False,
        ctx: Context | None = None,
    ) -> str:
        """List custom Gemini gems."""
        async with _locked(ctx) as runtime:
            jar = await runtime.gemini.fetch_gems(include_hidden=include_hidden)
            return dumps([gem_to_dict(g) for g in jar.values()])

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_gem_create(
        name: Annotated[str, "Gem display name"],
        prompt: Annotated[str, "System prompt for the gem"],
        description: Annotated[str, "Short description"] = "",
        ctx: Context | None = None,
    ) -> str:
        """Create a custom gem."""
        async with _locked(ctx) as runtime:
            gem = await runtime.gemini.create_gem(name, prompt, description)
            return dumps(gem_to_dict(gem))

    @mcp.tool(annotations={"readOnlyHint": False})
    async def gemini_gem_update(
        gem_id: Annotated[str, "Gem ID to update"],
        name: Annotated[str | None, "New name"] = None,
        prompt: Annotated[str | None, "New prompt"] = None,
        description: Annotated[str | None, "New description"] = None,
        ctx: Context | None = None,
    ) -> str:
        """Update an existing custom gem."""
        async with _locked(ctx) as runtime:
            jar = await runtime.gemini.fetch_gems()
            existing = jar.get(gem_id)
            if not existing:
                raise ValueError(f"Gem not found: {gem_id}")
            updated = await runtime.gemini.update_gem(
                gem_id,
                name=name or existing.name,
                prompt=prompt or (existing.prompt or ""),
                description=description if description is not None else (existing.description or ""),
            )
            return dumps(gem_to_dict(updated))

    @mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True})
    async def gemini_gem_delete(
        gem_id: Annotated[str, "Gem ID to delete"],
        ctx: Context | None = None,
    ) -> str:
        """Delete a custom gem."""
        async with _locked(ctx) as runtime:
            await runtime.gemini.delete_gem(gem_id)
            return dumps({"deleted": gem_id})

    register_openai_routes(mcp)
    return mcp
