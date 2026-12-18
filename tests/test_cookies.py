"""Tests for cookie persistence helpers."""

from pathlib import Path
from unittest.mock import MagicMock

from gemini_webapi.server.cookies import persist_cookies


def test_persist_cookies_creates_parent_directory(tmp_path):
    target = tmp_path / "nested" / "gemini" / "cookies.json"
    persist_cookies(target, {}, {"__Secure-1PSID": "abc"})
    assert target.is_file()
    assert target.read_text(encoding="utf-8").find("__Secure-1PSID") >= 0
    assert oct(target.stat().st_mode & 0o777) == oct(0o600)
