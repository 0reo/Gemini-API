from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path

from ..client import GeminiClient
from ..exceptions import AuthError
from ..utils import set_log_level
from ..utils.load_browser_cookies import HAS_BC3
from .cookies import load_cookies_with_meta, persist_cookies
from .settings import ServerSettings


@dataclass
class GeminiRuntime:
    settings: ServerSettings
    client: GeminiClient
    json_cookies: dict[str, str] = field(default_factory=dict)
    request_lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    @classmethod
    def build_client(cls, settings: ServerSettings) -> tuple[GeminiClient, dict[str, str]]:
        json_cookies: dict[str, str] = {}
        if settings.cookies_json and settings.cookies_json.is_file():
            json_cookies, _ = load_cookies_with_meta(settings.cookies_json)

        psid = json_cookies.get("__Secure-1PSID") or settings.secure_1psid
        psidts = json_cookies.get("__Secure-1PSIDTS") or settings.secure_1psidts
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

    @classmethod
    async def create(cls, settings: ServerSettings) -> GeminiRuntime:
        set_log_level("DEBUG" if settings.verbose else "WARNING")
        client, json_cookies = cls.build_client(settings)
        await client.init(
            timeout=settings.request_timeout,
            auto_refresh=True,
            verbose=settings.verbose,
        )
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
        return cls(settings=settings, client=client, json_cookies=json_cookies)

    async def close(self) -> None:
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
