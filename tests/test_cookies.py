"""Tests for cookie persistence helpers."""

import json

from gemini_webapi.server.cookies import load_cookies_with_meta, persist_cookies


def test_persist_cookies_creates_parent_directory(tmp_path):
    target = tmp_path / "nested" / "gemini" / "cookies.json"
    persist_cookies(target, {}, {"__Secure-1PSID": "abc"})
    assert target.is_file()
    assert target.read_text(encoding="utf-8").find("__Secure-1PSID") >= 0
    assert oct(target.stat().st_mode & 0o777) == oct(0o600)


def test_load_cookies_with_meta_preserves_scope(tmp_path):
    """Object-form entries keep their host/path/secure; legacy strings keep defaults."""
    src = tmp_path / "cookies.json"
    src.write_text(
        json.dumps(
            {
                "OSID": {
                    "value": "osid",
                    "domain": "gemini.google.com",
                    "path": "/app",
                    "secure": False,
                    "expires": 1893456000,
                },
                "SID": "sid-legacy",
            }
        ),
        encoding="utf-8",
    )

    cookies, meta = load_cookies_with_meta(src)

    assert cookies == {"OSID": "osid", "SID": "sid-legacy"}
    assert meta["OSID"]["domain"] == "gemini.google.com"
    assert meta["OSID"]["path"] == "/app"
    assert meta["OSID"]["secure"] is False
    assert meta["OSID"]["expires_epoch"] == 1893456000
    assert meta["SID"]["domain"] == ".google.com"
    assert meta["SID"]["path"] == "/"
    assert meta["SID"]["secure"] is True


def test_persist_cookies_writes_scoped_entries(tmp_path):
    """Scoped live entries are written as objects carrying their original scope."""
    target = tmp_path / "cookies.json"
    existing = {
        "OSID": {"value": "old-osid", "domain": "gemini.google.com", "path": "/", "secure": True},
        "SID": "old-sid",
    }
    live = [
        {
            "name": "OSID",
            "value": "new-osid",
            "domain": "gemini.google.com",
            "path": "/app",
            "secure": False,
            "expires": 1893456000,
        },
        {"name": "SID", "value": "new-sid"},
    ]

    persist_cookies(target, existing, live)

    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["OSID"] == {
        "value": "new-osid",
        "domain": "gemini.google.com",
        "path": "/app",
        "secure": False,
        "expires": 1893456000,
    }
    assert data["SID"] == {"value": "new-sid"}

    # The written form must round-trip back through the loader with scope intact.
    cookies, meta = load_cookies_with_meta(target)
    assert cookies["OSID"] == "new-osid"
    assert meta["OSID"]["domain"] == "gemini.google.com"
    assert meta["OSID"]["secure"] is False


def test_persist_cookies_keeps_entries_absent_from_live_jar(tmp_path):
    """Entries not in the live jar keep their existing form (never flattened)."""
    target = tmp_path / "cookies.json"
    existing = {
        "COMPASS": {"value": "c", "domain": "gemini.google.com", "path": "/", "secure": True},
        "SID": "old-sid",
    }

    persist_cookies(
        target, existing, [{"name": "SID", "value": "new-sid", "domain": ".google.com"}]
    )

    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["COMPASS"] == {
        "value": "c",
        "domain": "gemini.google.com",
        "path": "/",
        "secure": True,
    }
    assert data["SID"] == {"value": "new-sid", "domain": ".google.com"}
