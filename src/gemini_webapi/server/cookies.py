from __future__ import annotations

import json
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path


def parse_expiry(value) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            return int(float(raw))
        except ValueError:
            pass
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return int(dt.timestamp())
        except ValueError:
            pass
        try:
            dt = parsedate_to_datetime(raw)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return int(dt.timestamp())
        except Exception:
            return None
    return None


def load_cookies_with_meta(path: Path) -> tuple[dict[str, str], dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cookies: dict[str, str] = {}
    meta: dict = {}

    def _upsert(name, value, expires_raw=None, domain=None, path=None, secure=None):
        if not isinstance(name, str) or not name:
            return
        if not isinstance(value, str) or not value:
            return
        cookies[name] = value
        exp = parse_expiry(expires_raw)
        meta[name] = {
            "expires_raw": expires_raw,
            "expires_epoch": exp,
            "expires_iso": (
                datetime.fromtimestamp(exp, tz=timezone.utc)
                .isoformat()
                .replace("+00:00", "Z")
                if exp is not None
                else None
            ),
            "domain": domain or ".google.com",
            "path": path or "/",
            "secure": bool(secure) if secure is not None else True,
        }

    def _handle_obj(item):
        name = item.get("name")
        value = item.get("value")
        if name and value is not None:
            _upsert(
                name,
                value,
                item.get("expires") or item.get("expirationDate"),
                domain=item.get("domain"),
                path=item.get("path"),
                secure=item.get("secure"),
            )

    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str):
                _upsert(key, value)
            elif isinstance(value, dict) and "value" in value:
                _upsert(
                    key,
                    value["value"],
                    value.get("expires"),
                    domain=value.get("domain"),
                    path=value.get("path"),
                    secure=value.get("secure"),
                )
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                _handle_obj(item)

    return cookies, meta


def persist_cookies(
    path: Path,
    json_cookies: dict,
    live_cookies,
    *,
    verbose: bool = False,
) -> None:
    """Persist live cookies to `path`, preserving host/path/secure scope (issue #2).

    `live_cookies` may be a legacy ``name -> value`` dict (written as plain strings)
    or an iterable of scoped entry dicts written as objects carrying ``value``,
    ``domain``, ``path``, ``expires`` and ``secure``. Entries already in
    `json_cookies` but absent from the live jar keep their existing form, so scoped
    Gemini cookies are never flattened to ``.google.com``.
    """
    from ..utils.logger import logger

    if not path:
        return
    merged = dict(json_cookies or {})
    if isinstance(live_cookies, dict):
        for name, value in live_cookies.items():
            if isinstance(value, str) and value:
                merged[name] = value
    else:
        for entry in live_cookies or []:
            if isinstance(entry, dict):
                name, value = entry.get("name"), entry.get("value")
                if not name or not value:
                    continue
                obj = {"value": value}
                if entry.get("domain"):
                    obj["domain"] = entry["domain"]
                if entry.get("path"):
                    obj["path"] = entry["path"]
                if entry.get("expires") is not None:
                    obj["expires"] = entry["expires"]
                if entry.get("secure") is not None:
                    obj["secure"] = bool(entry["secure"])
                merged[name] = obj
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    path.chmod(0o600)
    if verbose:
        logger.debug(f"Persisted cookies to {path}")
