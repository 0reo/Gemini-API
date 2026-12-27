"""Tests for cookie jar ordering during Gemini init.

These assert the observable outcome -- which cookie source ends up authenticating
-- rather than any internal jar-assembly helper, so they survive upstream
restructuring of get_access_token.
"""

from __future__ import annotations

import importlib
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from curl_cffi.requests import Cookies

# utils/__init__ re-exports the function under its own module's name, so both
# `from ... import get_access_token` and `import ...get_access_token as gat` bind
# the FUNCTION, not the module. Fetch the module explicitly so patch.object works.
gat = importlib.import_module("gemini_webapi.utils.get_access_token")

BROWSER_PSID = "browser-psid"
STALE_PSID = "stale-cache-psid"
FILE_PSID = "file-psid"

_PAYLOAD = ("token", "build", "sid", "en", "push")


def _browser_cookies(psid: str = BROWSER_PSID):
    return {
        "brave": [
            {
                "name": "__Secure-1PSID",
                "value": psid,
                "domain": ".google.com",
                "path": "/",
                "expires": None,
            },
            {
                "name": "__Secure-1PSIDTS",
                "value": "browser-ts",
                "domain": ".google.com",
                "path": "/",
                "expires": None,
            },
            {
                "name": "SID",
                "value": "browser-sid",
                "domain": ".google.com",
                "path": "/",
                "expires": None,
            },
            {
                "name": "__Secure-OSID",
                "value": "browser-osid",
                "domain": "gemini.google.com",
                "path": "/",
                "expires": None,
            },
            {
                "name": "HSID",
                "value": "browser-hsid",
                "domain": ".google.com",
                "path": "/",
                "expires": None,
            },
        ]
    }


def _cached_jar(psid: str = STALE_PSID) -> Cookies:
    jar = Cookies()
    jar.set("__Secure-1PSID", psid, domain=".google.com", secure=True)
    jar.set("__Secure-1PSIDTS", "stale-ts", domain=".google.com", secure=True)
    return jar


def _patched_init(tried: list[str]):
    """Patch the network so the FIRST jar tried wins, and record every attempt."""

    async def fake_send_request(_client, jar, verbose=False):
        tried.append(gat.extract_cookie_value(jar, "__Secure-1PSID") or "?")
        return MagicMock()

    return (
        patch.object(gat, "_send_request", AsyncMock(side_effect=fake_send_request)),
        patch.object(gat, "_extract_payload", return_value=_PAYLOAD),
        patch.object(gat, "AsyncSession", MagicMock()),
    )


class TestCookieJarOrdering(unittest.IsolatedAsyncioTestCase):
    async def test_browser_beats_stale_cache_when_no_explicit_psid(self):
        """The regression: a stale cache file must not beat a logged-in browser."""
        tried: list[str] = []
        send, payload, session = _patched_init(tried)

        with send, payload, session, patch.object(
            gat, "load_browser_cookies", return_value=_browser_cookies()
        ), patch.object(gat, "get_cookie_cache_dir") as cache_dir, patch.object(
            gat, "_load_cached_jar", return_value=_cached_jar()
        ):
            cache_dir.return_value.glob.return_value = [
                MagicMock(
                    name=".cached_cookies_0123456789abcdef0123456789abcdef.json",
                    stat=MagicMock(return_value=MagicMock(st_mtime=1)),
                )
            ]
            result = await gat.get_access_token(base_cookies={})

        self.assertEqual(tried[0], BROWSER_PSID, f"browser must be first, got {tried}")
        self.assertTrue(result.cookie_source.startswith("Browser"))

    async def test_browser_jar_keeps_sid_and_gemini_host_cookies(self):
        """The browser jar must keep SID@.google.com and gemini.google.com host
        cookies, but drop other .google.com cookies (e.g. HSID)."""
        seen_jars: list[Cookies] = []

        async def fake_send_request(_client, jar, verbose=False):
            seen_jars.append(jar)
            return MagicMock()

        with patch.object(gat, "_send_request", AsyncMock(side_effect=fake_send_request)), patch.object(
            gat, "_extract_payload", return_value=_PAYLOAD
        ), patch.object(gat, "AsyncSession", MagicMock()), patch.object(
            gat, "load_browser_cookies", return_value=_browser_cookies()
        ), patch.object(gat, "get_cookie_cache_dir") as cache_dir:
            cache_dir.return_value.glob.return_value = []
            await gat.get_access_token(base_cookies={})

        self.assertTrue(seen_jars, "no jar was sent")
        names = {c.name for c in seen_jars[0].jar}
        self.assertIn("__Secure-1PSID", names)
        self.assertIn("__Secure-1PSIDTS", names)
        self.assertIn("SID", names)
        self.assertIn("__Secure-OSID", names)
        self.assertNotIn("HSID", names)

    async def test_cache_still_beats_browser_when_psid_is_explicit(self):
        """An explicit PSID means 'use this session', whose freshest PSIDTS is cached."""
        tried: list[str] = []
        send, payload, session = _patched_init(tried)

        base = Cookies()
        base.set("__Secure-1PSID", FILE_PSID, domain=".google.com", secure=True)

        with send, payload, session, patch.object(
            gat, "load_browser_cookies", return_value=_browser_cookies(FILE_PSID)
        ), patch.object(gat, "get_cookies_cache_path") as cache_path, patch.object(
            gat, "_load_cached_jar", return_value=_cached_jar(FILE_PSID)
        ):
            cache_path.return_value = MagicMock(is_file=MagicMock(return_value=True))
            result = await gat.get_access_token(base_cookies=base)

        self.assertEqual(result.cookie_source, "Cache", f"expected Cache, got {tried}")
