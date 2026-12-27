from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from curl_cffi.requests import Cookies

from ..client import GeminiClient
from ..constants import AccountStatus
from ..exceptions import AuthError, TimeoutError as GeminiTimeoutError
from ..utils import set_log_level
from ..utils.load_browser_cookies import HAS_BC3
from .cookies import load_cookies_with_meta, persist_cookies
from .session_gate import ServiceBusyError, SessionGate
from .session_health import is_account_ready, merge_session_health
from .session_pool import SessionPool, SessionWorker
from .settings import ServerSettings

_active_client: ContextVar[GeminiClient | None] = ContextVar(
    "gemini_active_client", default=None
)
_active_worker: ContextVar[SessionWorker | None] = ContextVar(
    "gemini_active_worker", default=None
)


def _cookie_map(client: GeminiClient) -> dict[str, str]:
    jar = client.cookies
    try:
        entries = list(jar.jar)
    except (AttributeError, TypeError):
        return {}
    return {
        cookie.name: cookie.value
        for cookie in entries
        if getattr(cookie, "name", None) and getattr(cookie, "value", None)
    }


def _cookie_entries(client: GeminiClient) -> list[dict]:
    """Scoped cookie entries from `client`'s jar (issue #2).

    Unlike `_cookie_map`, this keeps each cookie's original host, path, secure
    flag and lifetime, so Gemini host cookies are never widened to `.google.com`
    when cloning, syncing or persisting a session.
    """
    jar = client.cookies
    try:
        entries = list(jar.jar)
    except (AttributeError, TypeError):
        return []
    out: list[dict] = []
    for cookie in entries:
        name, value = getattr(cookie, "name", None), getattr(cookie, "value", None)
        if not name or not value:
            continue
        entry: dict = {
            "name": str(name),
            "value": str(value),
            "domain": getattr(cookie, "domain", None) or ".google.com",
            "path": getattr(cookie, "path", None) or "/",
            "secure": bool(getattr(cookie, "secure", True)),
        }
        if getattr(cookie, "expires", None) is not None:
            entry["expires"] = cookie.expires
        out.append(entry)
    return out


@dataclass
class GeminiRuntime:
    settings: ServerSettings
    client: GeminiClient
    json_cookies: dict[str, str] = field(default_factory=dict)
    pool: SessionPool | None = None
    gate: SessionGate | None = None
    _refresh_lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)
    _watchdog_task: asyncio.Task | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.pool is None:
            gate = self.gate or SessionGate(retry_after=self.settings.busy_retry_after)
            self.gate = gate
            self.pool = SessionPool(
                workers=[SessionWorker(index=0, client=self.client, gate=gate)],
                retry_after=self.settings.busy_retry_after,
            )
        elif self.gate is None:
            self.gate = self.pool.primary.gate

    @classmethod
    def build_client(cls, settings: ServerSettings) -> tuple[GeminiClient, dict[str, str]]:
        json_cookies: dict[str, str] = {}
        json_meta: dict = {}
        if settings.cookies_json and settings.cookies_json.is_file():
            try:
                json_cookies, json_meta = load_cookies_with_meta(settings.cookies_json)
            except (OSError, ValueError) as exc:
                raise RuntimeError("Cannot read the server cookie file.") from exc

        # Explicit env vars always win. With browser-cookie3 installed,
        # GEMINI_COOKIES_JSON is a persist target by default — not a hard pin
        # on stale file cookies — unless GEMINI_USE_FILE_COOKIES=1.
        psid = settings.secure_1psid
        psidts = settings.secure_1psidts
        if settings.use_file_cookies or not HAS_BC3:
            psid = psid or json_cookies.get("__Secure-1PSID")
            psidts = psidts or json_cookies.get("__Secure-1PSIDTS")

        if not psid:
            if HAS_BC3:
                return GeminiClient(proxy=settings.proxy), json_cookies
            raise AuthError(
                "Missing __Secure-1PSID. Set GEMINI_COOKIES_JSON or GEMINI_SECURE_1PSID, "
                "or install browser-cookie3 (pip install gemini_webapi[browser]) and log in "
                "to https://gemini.google.com in your browser."
            )

        # Scoped entries preserve host/path/secure/lifetime from the JSON file
        # (issue #2); plain name->value dicts fall back to the `.google.com` default.
        scoped = []
        for k, v in json_cookies.items():
            if k in {"__Secure-1PSID", "__Secure-1PSIDTS"}:
                continue
            m = json_meta.get(k, {})
            entry: dict = {"name": k, "value": v}
            if m.get("domain"):
                entry["domain"] = m["domain"]
            if m.get("path"):
                entry["path"] = m["path"]
            if m.get("secure") is not None:
                entry["secure"] = m["secure"]
            if m.get("expires_epoch") is not None:
                entry["expires"] = m["expires_epoch"]
            scoped.append(entry)
        client = GeminiClient(
            secure_1psid=psid,
            secure_1psidts=psidts or "",
            cookies=scoped or None,
            proxy=settings.proxy,
        )
        return client, json_cookies

    @classmethod
    def clone_client(cls, source: GeminiClient, *, proxy: str | None) -> GeminiClient:
        """Same-account clone: copy cookie values into a fresh GeminiClient."""
        entries = _cookie_entries(source)
        cookie_map = {e["name"]: e["value"] for e in entries}
        psid = cookie_map.get("__Secure-1PSID")
        if not psid:
            raise AuthError("Cannot clone session: __Secure-1PSID missing after init")
        return GeminiClient(
            secure_1psid=psid,
            secure_1psidts=cookie_map.get("__Secure-1PSIDTS", ""),
            cookies=entries or None,
            proxy=proxy,
        )

    @classmethod
    async def create(cls, settings: ServerSettings) -> GeminiRuntime:
        set_log_level("DEBUG" if settings.verbose else "WARNING")
        primary, json_cookies = cls.build_client(settings)
        await primary.init(
            timeout=settings.request_timeout,
            auto_refresh=True,
            verbose=settings.verbose,
        )

        workers = [
            SessionWorker(
                index=0,
                client=primary,
                gate=SessionGate(retry_after=settings.busy_retry_after),
            )
        ]
        for index in range(1, settings.max_concurrent):
            clone = cls.clone_client(primary, proxy=settings.proxy)
            await clone.init(
                timeout=settings.request_timeout,
                auto_refresh=False,
                verbose=settings.verbose,
            )
            workers.append(
                SessionWorker(
                    index=index,
                    client=clone,
                    gate=SessionGate(retry_after=settings.busy_retry_after),
                )
            )

        pool = SessionPool(workers=workers, retry_after=settings.busy_retry_after)
        runtime = cls(
            settings=settings,
            client=primary,
            json_cookies=json_cookies,
            pool=pool,
            gate=workers[0].gate,
        )
        if (
            settings.persist_cookies
            and settings.cookies_json
            and not json_cookies.get("__Secure-1PSID")
        ):
            persist_cookies(
                settings.cookies_json,
                json_cookies,
                _cookie_entries(primary),
                verbose=settings.verbose,
            )
        runtime._watchdog_task = asyncio.create_task(runtime._session_watchdog())
        return runtime

    async def _init_client(self, client: GeminiClient | None = None, *, auto_refresh: bool = True) -> None:
        target = client or self.client
        await target.init(
            timeout=self.settings.request_timeout,
            auto_refresh=auto_refresh,
            verbose=self.settings.verbose,
        )

    async def close(self) -> None:
        if self._watchdog_task:
            self._watchdog_task.cancel()
            try:
                await self._watchdog_task
            except asyncio.CancelledError:
                pass
            self._watchdog_task = None
        if (
            self.settings.persist_cookies
            and self.settings.cookies_json
            and self.client
        ):
            persist_cookies(
                self.settings.cookies_json,
                self.json_cookies,
                _cookie_entries(self.client),
                verbose=self.settings.verbose,
            )
        for worker in self.pool.workers if self.pool else []:
            if worker.client:
                await worker.client.close()

    @property
    def gemini(self) -> GeminiClient:
        return _active_client.get() or self.client

    def _sync_cookies_to_worker(self, worker: SessionWorker) -> None:
        if worker.index == 0 or not self.pool:
            return
        worker.client._base_psid = self.pool.primary.client._base_psid
        worker.client._cookies = Cookies()
        for entry in _cookie_entries(self.pool.primary.client):
            worker.client._cookies.set(
                entry["name"],
                entry["value"],
                domain=entry.get("domain") or ".google.com",
                path=entry.get("path") or "/",
                secure=bool(entry.get("secure", True)),
            )
        if worker.client.client is not None:
            worker.client.client.cookies = Cookies()
            worker.client.client.cookies.update(worker.client._cookies)

    async def _replace_clone_worker(self, worker: SessionWorker) -> None:
        """Close a non-primary worker and replace it with a fresh primary cookie clone."""
        if worker.index == 0 or not self.pool:
            raise ValueError("primary worker cannot be replaced via clone path")
        old = worker.client
        if old:
            await old.close()
        clone = self.clone_client(self.pool.primary.client, proxy=self.settings.proxy)
        await clone.init(
            timeout=self.settings.request_timeout,
            auto_refresh=False,
            verbose=self.settings.verbose,
        )
        worker.client = clone
        if _active_worker.get() is worker:
            _active_client.set(clone)

    @asynccontextmanager
    async def _bind_worker(self, worker: SessionWorker):
        self._sync_cookies_to_worker(worker)
        token_c = _active_client.set(worker.client)
        token_w = _active_worker.set(worker)
        try:
            yield worker
        finally:
            _active_client.reset(token_c)
            _active_worker.reset(token_w)

    def health_status(self) -> dict[str, Any]:
        pool = self.pool
        gate_status = pool.status() if pool else self.gate.status()
        stuck = False
        if pool:
            stuck = any(
                w.gate.is_stuck(
                    self.settings.session_max_seconds,
                    client_running=w.client._running,
                )
                for w in pool.workers
            )
        elif self.gate:
            stuck = self.gate.is_stuck(
                self.settings.session_max_seconds,
                client_running=self.client._running,
            )
        return merge_session_health(
            gate_status,
            client_running=self.client._running,
            account_status=self.client.account_status,
            stuck=stuck,
        )

    async def try_refresh_auth(self) -> bool:
        """Reload cookies from disk/browser and re-init when the session is not authenticated.

        Refuses to run while any pool worker is busy so in-flight generations are not torn down.
        """
        async with self._refresh_lock:
            return await self._refresh_idle_pool()

    async def _refresh_idle_pool(self) -> bool:
        if is_account_ready(self.client.account_status):
            return True
        if not self.pool.is_idle():
            return False

        # Reapply startup precedence without deleting other accounts' cache files.
        # Publish the new cache identity only once every worker is initialized.
        try:
            primary, cookies = self.build_client(self.settings)
            async with contextlib.AsyncExitStack() as cleanup:
                cleanup.push_async_callback(primary.close)
                for worker in self.pool.workers:
                    await worker.client.close()
                await self._init_client(primary, auto_refresh=True)
                if not is_account_ready(primary.account_status):
                    self.client.account_status = primary.account_status
                    return False
                clients = [primary]
                for _ in self.pool.workers[1:]:
                    clone = self.clone_client(primary, proxy=self.settings.proxy)
                    cleanup.push_async_callback(clone.close)
                    await self._init_client(clone, auto_refresh=False)
                    if not is_account_ready(clone.account_status):
                        return False
                    clients.append(clone)
                cleanup.pop_all()
        except AuthError:
            self.client.account_status = AccountStatus.UNAUTHENTICATED
            return False

        self.client = primary
        self.json_cookies = cookies
        for worker, client in zip(self.pool.workers, clients, strict=True):
            worker.client = client

        if (
            is_account_ready(self.client.account_status)
            and self.settings.persist_cookies
            and self.settings.cookies_json
        ):
            persist_cookies(
                self.settings.cookies_json,
                self.json_cookies,
                _cookie_entries(self.client),
                verbose=self.settings.verbose,
            )
        return is_account_ready(self.client.account_status)

    async def ensure_can_generate(self) -> None:
        """Fail fast (or refresh cookies) before starting a long upstream generation."""
        if is_account_ready(self.client.account_status):
            return
        try:
            await asyncio.wait_for(
                self.try_refresh_auth(),
                timeout=min(5.0, self.settings.health_probe_timeout),
            )
        except asyncio.TimeoutError:
            pass
        else:
            if is_account_ready(self.client.account_status):
                return
        raise AuthError(self.client.account_status.description)

    async def probe_upstream(self, timeout: float) -> dict[str, Any]:
        """Live upstream check: refresh account status from Gemini."""
        if self.pool and self.pool.all_busy():
            status = self.health_status()
            status["probe"] = "skipped_busy"
            return status
        if self.gate and self.gate.is_busy() and (not self.pool or self.pool.capacity == 1):
            status = self.health_status()
            status["probe"] = "skipped_busy"
            return status
        probe_client = self.client
        if self.pool:
            for worker in self.pool.workers:
                if not worker.gate.is_busy():
                    probe_client = worker.client
                    break
        await asyncio.wait_for(
            probe_client._fetch_user_status(),
            timeout=timeout,
        )
        status = self.health_status()
        status["probe"] = "ok"
        return status

    @asynccontextmanager
    async def locked(self, label: str = "mcp", *, wait: bool = False):
        """Acquire a free pool worker (503 via ServiceBusyError when wait=False)."""
        await self.ensure_can_generate()
        async with self.pool.acquire(label, wait=wait) as worker:
            async with self._bind_worker(worker):
                yield self

    @asynccontextmanager
    async def temporary_timeout(self, timeout: float | None, *, worker: SessionWorker | None = None):
        """Override GeminiClient timeout for a single request."""
        if timeout is None:
            yield
            return
        client = worker.client if worker is not None else self.gemini
        prev = client.timeout
        prev_session = client.client.timeout if client.client else None
        client.timeout = timeout
        if client.client is not None:
            client.client.timeout = timeout
        try:
            yield
        finally:
            client.timeout = prev
            if client.client is not None and prev_session is not None:
                client.client.timeout = prev_session

    async def abort_upstream(self, worker: SessionWorker | None = None) -> None:
        """Tear down the live HTTP session for the active (or primary) worker."""
        worker = worker or _active_worker.get()
        if worker is not None:
            worker.gate.request_cancel()
            if worker.client:
                await worker.client.close()
            return
        if self.gate:
            self.gate.request_cancel()
        if self.client:
            await self.client.close()

    async def reinit_session(self, worker: SessionWorker | None = None) -> None:
        """Re-create the active (or primary) Gemini client after abort or stuck detection."""
        worker = worker or _active_worker.get()
        if worker is not None:
            if worker.index == 0:
                await self._init_client(worker.client, auto_refresh=True)
            else:
                await self._replace_clone_worker(worker)
            return
        await self._init_client(self.client, auto_refresh=True)

    async def heal_stuck_session(self) -> bool:
        """Force-cancel, abort upstream, and re-init any stuck workers."""
        if not self.pool:
            if not self.gate or not self.gate.is_stuck(
                self.settings.session_max_seconds,
                client_running=self.client._running,
            ):
                return False
            await self.gate.force_release()
            await self.abort_upstream()
            await self.reinit_session()
            return True

        healed = False
        for worker in self.pool.workers:
            if not worker.gate.is_stuck(
                self.settings.session_max_seconds,
                client_running=worker.client._running,
            ):
                continue
            await worker.gate.force_release()
            worker.gate.request_cancel()
            if worker.index == 0:
                if worker.client:
                    await worker.client.close()
                await self._init_client(worker.client, auto_refresh=True)
            else:
                await self._replace_clone_worker(worker)
            healed = True
        return healed

    async def run_session_work(
        self,
        label: str,
        factory: Callable[[], Awaitable[Any]],
        *,
        wait: bool = False,
        timeout: float | None = None,
        on_disconnect: Callable[[], Awaitable[bool]] | None = None,
    ) -> Any:
        """Run one Gemini operation under a free pool worker with timeout and cancel."""
        effective_timeout = timeout if timeout is not None else self.settings.request_timeout
        await self.ensure_can_generate()
        async with self.pool.acquire(label, wait=wait) as worker:
            async with self._bind_worker(worker):
                async with self.temporary_timeout(timeout):
                    work = asyncio.create_task(factory())
                    watchers: list[asyncio.Task] = []
                    if on_disconnect is not None:
                        watchers.append(
                            asyncio.create_task(
                                self._cancel_on_disconnect(on_disconnect, work)
                            )
                        )
                    watchers.append(asyncio.create_task(self._cancel_on_gate(worker, work)))
                    try:
                        done, _ = await asyncio.wait({work}, timeout=effective_timeout)
                        if not done:
                            if not work.cancelling():
                                work.cancel()
                            await self.abort_upstream()
                            with contextlib.suppress(asyncio.CancelledError, Exception):
                                await asyncio.wait_for(work, timeout=3)
                            await self.reinit_session()
                            raise GeminiTimeoutError(
                                f"Request exceeded timeout ({effective_timeout}s)"
                            )
                        if work.cancelled():
                            await self.abort_upstream()
                            with contextlib.suppress(asyncio.CancelledError, Exception):
                                await asyncio.wait_for(work, timeout=3)
                            await self.reinit_session()
                            raise GeminiTimeoutError("Request cancelled")
                        exc = work.exception()
                        if exc is not None:
                            raise exc
                        return work.result()
                    finally:
                        for watcher in watchers:
                            watcher.cancel()
                        # asyncio.wait leaves the generation running if its caller
                        # is cancelled. Drain it before returning this worker.
                        if not work.done():
                            if not work.cancelling():
                                work.cancel()
                            try:
                                await work
                            except asyncio.CancelledError:
                                pass
                            except Exception as exc:
                                # Report cleanup errors without replacing caller cancellation.
                                asyncio.get_running_loop().call_exception_handler(
                                    {"message": "Generation cleanup failed", "exception": exc}
                                )
                        for watcher in watchers:
                            with contextlib.suppress(asyncio.CancelledError):
                                await watcher

    async def _cancel_on_disconnect(
        self,
        is_disconnected: Callable[[], Awaitable[bool]],
        work: asyncio.Task,
    ) -> None:
        while not work.done():
            if await is_disconnected() and not work.done() and not work.cancelling():
                worker = _active_worker.get()
                if worker is not None:
                    worker.gate.request_cancel()
                work.cancel()
                await self.abort_upstream()
                return
            await asyncio.sleep(0.2)

    async def _cancel_on_gate(self, worker: SessionWorker, work: asyncio.Task) -> None:
        await worker.gate.wait_cancelled()
        if not work.done() and not work.cancelling():
            work.cancel()

    async def _session_watchdog(self) -> None:
        interval = max(5.0, min(30.0, self.settings.session_max_seconds / 4))
        while True:
            await asyncio.sleep(interval)
            try:
                if self.pool is not None:
                    if self.pool.is_idle() and (
                        self.client.account_status == AccountStatus.UNAUTHENTICATED
                    ):
                        await self.try_refresh_auth()
                elif self.gate and not self.gate.is_busy():
                    if self.client.account_status == AccountStatus.UNAUTHENTICATED:
                        await self.try_refresh_auth()
                await self.heal_stuck_session()
            except Exception:
                if self.settings.verbose:
                    from ..utils.logger import logger

                    logger.exception("Session watchdog heal failed")
