from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from curl_cffi.requests import Cookies

from ..client import GeminiClient
from ..constants import AccountStatus
from ..exceptions import AuthError, TimeoutError as GeminiTimeoutError
from ..utils import set_log_level
from ..utils.load_browser_cookies import HAS_BC3, load_browser_cookies
from ..utils.rotate_1psidts import purge_cookie_cache_except
from .cookies import load_cookies_with_meta, persist_cookies
from .session_gate import ServiceBusyError, SessionGate
from .session_health import is_account_ready, merge_session_health
from .settings import ServerSettings


@dataclass
class GeminiRuntime:
    settings: ServerSettings
    client: GeminiClient
    json_cookies: dict[str, str] = field(default_factory=dict)
    gate: SessionGate = field(default_factory=SessionGate)
    _watchdog_task: asyncio.Task | None = field(default=None, repr=False)

    @classmethod
    def build_client(cls, settings: ServerSettings) -> tuple[GeminiClient, dict[str, str]]:
        json_cookies: dict[str, str] = {}
        if settings.cookies_json and settings.cookies_json.is_file():
            json_cookies, _ = load_cookies_with_meta(settings.cookies_json)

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

        extra = {
            k: v
            for k, v in json_cookies.items()
            if k not in {"__Secure-1PSID", "__Secure-1PSIDTS"}
        }
        client = GeminiClient(
            secure_1psid=psid,
            secure_1psidts=psidts or "",
            cookies=extra or None,
            proxy=settings.proxy,
        )
        return client, json_cookies

    @staticmethod
    def _merge_browser_cookies(
        client: GeminiClient,
        json_cookies: dict[str, str],
        *,
        verbose: bool = False,
    ) -> bool:
        """Load live __Secure-1PSID* from the browser into the client jar."""
        if not HAS_BC3:
            return False
        browser_cookies = load_browser_cookies(
            domain_name="google.com",
            verbose=verbose,
        )
        psid = None
        psidts = None
        for cookie_list in browser_cookies.values():
            temp = {c["name"]: c["value"] for c in cookie_list}
            candidate = temp.get("__Secure-1PSID")
            if candidate:
                psid = candidate
                psidts = temp.get("__Secure-1PSIDTS", "")
                break
        if not psid:
            return False
        client._cookies = Cookies()
        client._cookies.set("__Secure-1PSID", psid, domain=".google.com")
        if psidts:
            client._cookies.set("__Secure-1PSIDTS", psidts, domain=".google.com")
        json_cookies["__Secure-1PSID"] = psid
        if psidts:
            json_cookies["__Secure-1PSIDTS"] = psidts
        return True

    @classmethod
    async def create(cls, settings: ServerSettings) -> GeminiRuntime:
        set_log_level("DEBUG" if settings.verbose else "WARNING")
        client, json_cookies = cls.build_client(settings)
        runtime = cls(
            settings=settings,
            client=client,
            json_cookies=json_cookies,
            gate=SessionGate(retry_after=settings.busy_retry_after),
        )
        await runtime._init_client()
        if (
            settings.persist_cookies
            and settings.cookies_json
            and not json_cookies.get("__Secure-1PSID")
        ):
            persist_cookies(
                settings.cookies_json,
                json_cookies,
                dict(client.cookies),
                verbose=settings.verbose,
            )
        runtime._watchdog_task = asyncio.create_task(runtime._session_watchdog())
        return runtime

    async def _init_client(self) -> None:
        await self.client.init(
            timeout=self.settings.request_timeout,
            auto_refresh=True,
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
                dict(self.client.cookies),
                verbose=self.settings.verbose,
            )
        if self.client:
            await self.client.close()

    @property
    def gemini(self) -> GeminiClient:
        return self.client

    def health_status(self) -> dict[str, Any]:
        return merge_session_health(
            self.gate.status(),
            client_running=self.client._running,
            account_status=self.client.account_status,
            stuck=self.gate.is_stuck(
                self.settings.session_max_seconds,
                client_running=self.client._running,
            ),
        )

    async def try_refresh_auth(self) -> bool:
        """Reload cookies from disk/browser and re-init when the session is not authenticated."""
        if is_account_ready(self.client.account_status):
            return True

        await self.client.close()

        loaded = False
        if HAS_BC3 and not self.settings.use_file_cookies:
            loaded = self._merge_browser_cookies(
                self.client,
                self.json_cookies,
                verbose=self.settings.verbose,
            )
            if loaded:
                browser_psid = self.json_cookies.get("__Secure-1PSID")
                purge_cookie_cache_except(browser_psid)

        if not loaded and self.settings.cookies_json and self.settings.cookies_json.is_file():
            self.json_cookies, _ = load_cookies_with_meta(self.settings.cookies_json)
            self.client._cookies = Cookies()
            for name, value in self.json_cookies.items():
                if value and name.startswith("__Secure-"):
                    self.client._cookies.set(name, value, domain=".google.com")

        try:
            await self._init_client()
        except Exception:
            self.client.account_status = AccountStatus.UNAUTHENTICATED
            return False

        if (
            is_account_ready(self.client.account_status)
            and self.settings.persist_cookies
            and self.settings.cookies_json
        ):
            persist_cookies(
                self.settings.cookies_json,
                self.json_cookies,
                dict(self.client.cookies),
                verbose=self.settings.verbose,
            )
        return is_account_ready(self.client.account_status)

    async def ensure_can_generate(self) -> None:
        """Fail fast (or refresh cookies) before starting a long upstream generation."""
        if is_account_ready(self.client.account_status):
            return True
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
        if self.gate.is_busy():
            status = self.health_status()
            status["probe"] = "skipped_busy"
            return status
        await asyncio.wait_for(
            self.client._fetch_user_status(),
            timeout=timeout,
        )
        status = self.health_status()
        status["probe"] = "ok"
        return status

    @asynccontextmanager
    async def locked(self, label: str = "mcp", *, wait: bool = False):
        """Acquire the session gate (503 via ServiceBusyError when wait=False)."""
        async with self.gate.acquire(label, wait=wait):
            yield self

    @asynccontextmanager
    async def temporary_timeout(self, timeout: float | None):
        """Override GeminiClient timeout for a single request."""
        if timeout is None:
            yield
            return
        client = self.client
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

    async def abort_upstream(self) -> None:
        """Tear down the live HTTP session to stop an in-flight generation."""
        self.gate.request_cancel()
        if self.client:
            await self.client.close()

    async def reinit_session(self) -> None:
        """Re-create the Gemini client after abort or stuck detection."""
        await self.client.init(
            timeout=self.settings.request_timeout,
            auto_refresh=True,
            verbose=self.settings.verbose,
        )

    async def heal_stuck_session(self) -> bool:
        """Force-cancel, abort upstream, and re-init if stuck beyond session_max_seconds."""
        if not self.gate.is_stuck(
            self.settings.session_max_seconds,
            client_running=self.client._running,
        ):
            return False
        await self.gate.force_release()
        await self.abort_upstream()
        await self.reinit_session()
        return True

    async def run_session_work(
        self,
        label: str,
        factory: Callable[[], Awaitable[Any]],
        *,
        wait: bool = False,
        timeout: float | None = None,
        on_disconnect: Callable[[], Awaitable[bool]] | None = None,
    ) -> Any:
        """Run one Gemini operation under the session gate with timeout and cancel."""
        effective_timeout = timeout if timeout is not None else self.settings.request_timeout
        async with self.gate.acquire(label, wait=wait):
            await self.ensure_can_generate()
            async with self.temporary_timeout(timeout):
                work = asyncio.create_task(factory())
                watchers: list[asyncio.Task] = []
                if on_disconnect is not None:
                    watchers.append(
                        asyncio.create_task(
                            self._cancel_on_disconnect(on_disconnect, work)
                        )
                    )
                watchers.append(asyncio.create_task(self._cancel_on_gate(work)))
                try:
                    done, _ = await asyncio.wait({work}, timeout=effective_timeout)
                    if not done:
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
                    for watcher in watchers:
                        with contextlib.suppress(asyncio.CancelledError):
                            await watcher

    async def _cancel_on_disconnect(
        self,
        is_disconnected: Callable[[], Awaitable[bool]],
        work: asyncio.Task,
    ) -> None:
        while not work.done():
            if await is_disconnected():
                self.gate.request_cancel()
                work.cancel()
                await self.abort_upstream()
                return
            await asyncio.sleep(0.2)

    async def _cancel_on_gate(self, work: asyncio.Task) -> None:
        await self.gate.wait_cancelled()
        if not work.done():
            work.cancel()

    async def _session_watchdog(self) -> None:
        interval = max(5.0, min(30.0, self.settings.session_max_seconds / 4))
        while True:
            await asyncio.sleep(interval)
            try:
                if not self.gate.is_busy():
                    if self.client.account_status == AccountStatus.UNAUTHENTICATED:
                        await self.try_refresh_auth()
                await self.heal_stuck_session()
            except Exception:
                if self.settings.verbose:
                    from ..utils.logger import logger

                    logger.exception("Session watchdog heal failed")
