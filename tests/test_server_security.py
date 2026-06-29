"""Tests for MCP server security helpers."""

from pathlib import Path

import pytest

from gemini_webapi.server.auth import validate_http_startup
from gemini_webapi.server.settings import ServerSettings
from gemini_webapi.server.upload_guard import resolve_allowed_image


def _settings(tmp_path: Path, **kwargs) -> ServerSettings:
    base = ServerSettings.from_env()
    return ServerSettings(
        cookies_json=base.cookies_json,
        secure_1psid=base.secure_1psid,
        secure_1psidts=base.secure_1psidts,
        proxy=base.proxy,
        request_timeout=base.request_timeout,
        persist_cookies=base.persist_cookies,
        verbose=base.verbose,
        host=base.host,
        port=base.port,
        api_key=base.api_key,
        upload_roots=(tmp_path.resolve(),),
        max_upload_bytes=kwargs.get("max_upload_bytes", base.max_upload_bytes),
        openai_temporary=base.openai_temporary,
        session_max_seconds=900.0,
        busy_retry_after=5,
        health_probe_timeout=15.0,
        use_file_cookies=False,
    )


def test_http_startup_requires_api_key():
    settings = ServerSettings.from_env()
    settings = ServerSettings(
        cookies_json=settings.cookies_json,
        secure_1psid=settings.secure_1psid,
        secure_1psidts=settings.secure_1psidts,
        proxy=settings.proxy,
        request_timeout=settings.request_timeout,
        persist_cookies=settings.persist_cookies,
        verbose=settings.verbose,
        host=settings.host,
        port=settings.port,
        api_key=None,
        upload_roots=settings.upload_roots,
        max_upload_bytes=settings.max_upload_bytes,
        openai_temporary=settings.openai_temporary,
        session_max_seconds=settings.session_max_seconds,
        busy_retry_after=settings.busy_retry_after,
        health_probe_timeout=settings.health_probe_timeout,
        use_file_cookies=settings.use_file_cookies,
    )
    with pytest.raises(SystemExit):
        validate_http_startup(settings)


def test_resolve_allowed_image_accepts_png(tmp_path):
    img = tmp_path / "photo.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")
    resolved = resolve_allowed_image(str(img), _settings(tmp_path))
    assert resolved == img.resolve()


def test_resolve_allowed_image_rejects_outside_root(tmp_path):
    outside = tmp_path.parent / "outside.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ValueError, match="upload root"):
        resolve_allowed_image(str(outside), _settings(tmp_path))


def test_resolve_allowed_image_rejects_non_image(tmp_path):
    secret = tmp_path / "notes.txt"
    secret.write_text("hello")
    with pytest.raises(ValueError, match="extension"):
        resolve_allowed_image(str(secret), _settings(tmp_path))


def test_resolve_allowed_image_rejects_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SECRET=1")
    with pytest.raises(ValueError, match="blocked"):
        resolve_allowed_image(str(env_file), _settings(tmp_path))
