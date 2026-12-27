from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

_DEFAULT_MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MiB
_MAX_CONCURRENT_CAP = 16


def _parse_max_concurrent(raw: str | None) -> int:
    """Parse GEMINI_MAX_CONCURRENT; clamp to [1, _MAX_CONCURRENT_CAP]."""
    try:
        value = int(raw) if raw is not None and str(raw).strip() else 1
    except ValueError:
        value = 1
    return max(1, min(_MAX_CONCURRENT_CAP, value))


def _parse_extensions(raw: str | None) -> frozenset[str]:
    """Parse a comma/space-separated extension list into normalized suffixes."""
    if not raw or not raw.strip():
        return frozenset()
    parsed: set[str] = set()
    for part in raw.replace(",", " ").split():
        part = part.strip().lower()
        if not part:
            continue
        parsed.add(part if part.startswith(".") else f".{part}")
    return frozenset(parsed)


def _resolve_upload_extensions() -> frozenset[str]:
    """Allow-list of uploadable extensions, honoring operator overrides.

    ``GEMINI_UPLOAD_ALLOWED_EXTENSIONS`` replaces the built-in list outright;
    ``GEMINI_UPLOAD_EXTRA_EXTENSIONS`` adds to whichever list is in effect.
    Credential extensions in ``upload_guard.BLOCKED_SUFFIXES`` are refused
    regardless of either setting.
    """
    from .upload_guard import DEFAULT_UPLOAD_SUFFIXES

    replacement = _parse_extensions(os.getenv("GEMINI_UPLOAD_ALLOWED_EXTENSIONS"))
    extra = _parse_extensions(os.getenv("GEMINI_UPLOAD_EXTRA_EXTENSIONS"))
    base = replacement or DEFAULT_UPLOAD_SUFFIXES
    return frozenset(base | extra)


def _default_upload_extensions() -> frozenset[str]:
    """Built-in allow-list, ignoring env overrides (dataclass field default)."""
    from .upload_guard import DEFAULT_UPLOAD_SUFFIXES

    return DEFAULT_UPLOAD_SUFFIXES


def _parse_upload_roots(raw: str | None) -> tuple[Path, ...]:
    if not raw or not raw.strip():
        return (Path.cwd().resolve(),)
    roots: list[Path] = []
    for part in raw.replace(":", os.pathsep).split(","):
        part = part.strip()
        if part:
            roots.append(Path(part).expanduser().resolve())
    return tuple(roots) if roots else (Path.cwd().resolve(),)


@dataclass(frozen=True)
class ServerSettings:
    cookies_json: Path | None
    secure_1psid: str | None
    secure_1psidts: str | None
    proxy: str | None
    request_timeout: float
    persist_cookies: bool
    verbose: bool
    host: str
    port: int
    api_key: str | None
    upload_roots: tuple[Path, ...]
    max_upload_bytes: int
    openai_temporary: bool
    session_max_seconds: float
    busy_retry_after: int
    health_probe_timeout: float
    use_file_cookies: bool
    max_concurrent: int = 1
    upload_allowed_extensions: frozenset[str] = field(
        default_factory=_default_upload_extensions
    )

    @classmethod
    def from_env(cls) -> ServerSettings:
        cookies_raw = os.getenv("GEMINI_COOKIES_JSON")
        openai_temp_raw = os.getenv("GEMINI_OPENAI_TEMPORARY", "1").lower()
        request_timeout = float(os.getenv("GEMINI_REQUEST_TIMEOUT", "300"))
        session_max_raw = os.getenv("GEMINI_SESSION_MAX_SECONDS")
        session_max = (
            float(session_max_raw)
            if session_max_raw
            else max(request_timeout * 2, 900.0)
        )
        return cls(
            cookies_json=Path(cookies_raw).expanduser() if cookies_raw else None,
            secure_1psid=os.getenv("GEMINI_SECURE_1PSID"),
            secure_1psidts=os.getenv("GEMINI_SECURE_1PSIDTS"),
            proxy=os.getenv("GEMINI_PROXY") or os.getenv("HTTPS_PROXY"),
            request_timeout=request_timeout,
            persist_cookies=os.getenv("GEMINI_PERSIST_COOKIES", "1").lower()
            not in {"0", "false", "no"},
            verbose=os.getenv("GEMINI_VERBOSE", "").lower() in {"1", "true", "yes"},
            host=os.getenv("GEMINI_SERVER_HOST", "127.0.0.1"),
            port=int(os.getenv("GEMINI_SERVER_PORT", "8765")),
            api_key=os.getenv("GEMINI_SERVER_API_KEY"),
            upload_roots=_parse_upload_roots(os.getenv("GEMINI_UPLOAD_ROOTS")),
            max_upload_bytes=int(
                os.getenv("GEMINI_MAX_UPLOAD_BYTES", str(_DEFAULT_MAX_UPLOAD_BYTES))
            ),
            openai_temporary=openai_temp_raw not in {"0", "false", "no"},
            session_max_seconds=session_max,
            busy_retry_after=int(os.getenv("GEMINI_BUSY_RETRY_AFTER", "5")),
            health_probe_timeout=float(
                os.getenv("GEMINI_HEALTH_PROBE_TIMEOUT", "15")
            ),
            use_file_cookies=os.getenv("GEMINI_USE_FILE_COOKIES", "").lower()
            in {"1", "true", "yes"},
            max_concurrent=_parse_max_concurrent(os.getenv("GEMINI_MAX_CONCURRENT")),
            upload_allowed_extensions=_resolve_upload_extensions(),
        )
