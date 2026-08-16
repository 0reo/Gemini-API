"""Tests for MCP server security helpers."""

from pathlib import Path

import pytest

from gemini_webapi.server.auth import validate_http_startup
from gemini_webapi.server.settings import ServerSettings
from gemini_webapi.server.upload_guard import (
    DEFAULT_UPLOAD_SUFFIXES,
    resolve_allowed_upload,
)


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
        upload_allowed_extensions=kwargs.get(
            "upload_allowed_extensions", DEFAULT_UPLOAD_SUFFIXES
        ),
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


def test_resolve_allowed_upload_accepts_png(tmp_path):
    img = tmp_path / "photo.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")
    resolved = resolve_allowed_upload(str(img), _settings(tmp_path))
    assert resolved == img.resolve()


@pytest.mark.parametrize(
    "name",
    ["report.pdf", "notes.txt", "data.csv", "module.py", "config.yaml", "README.md"],
)
def test_resolve_allowed_upload_accepts_non_image_types(tmp_path, name):
    """Non-image attachments are the point of this guard; each must pass."""
    doc = tmp_path / name
    doc.write_text("hello")
    resolved = resolve_allowed_upload(str(doc), _settings(tmp_path))
    assert resolved == doc.resolve()


@pytest.mark.parametrize("name", ["Dockerfile", "Makefile", "LICENSE", "README"])
def test_resolve_allowed_upload_accepts_known_bare_filenames(tmp_path, name):
    doc = tmp_path / name
    doc.write_text("FROM python:3.12")
    assert resolve_allowed_upload(str(doc), _settings(tmp_path)) == doc.resolve()


def test_resolve_allowed_upload_still_rejects_unknown_bare_filename(tmp_path):
    """The stem allow-list is exact-match, not a blanket extension-less pass."""
    blob = tmp_path / "randombinary"
    blob.write_bytes(b"\x7fELF")
    with pytest.raises(ValueError, match="extension"):
        resolve_allowed_upload(str(blob), _settings(tmp_path))


def test_resolve_allowed_upload_rejects_outside_root(tmp_path):
    outside = tmp_path.parent / "outside.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ValueError, match="upload root"):
        resolve_allowed_upload(str(outside), _settings(tmp_path))


def test_resolve_allowed_upload_rejects_unlisted_extension(tmp_path):
    binary = tmp_path / "payload.bin"
    binary.write_bytes(b"\x00\x01")
    with pytest.raises(ValueError, match="extension"):
        resolve_allowed_upload(str(binary), _settings(tmp_path))


def test_resolve_allowed_upload_rejects_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SECRET=1")
    with pytest.raises(ValueError, match="blocked"):
        resolve_allowed_upload(str(env_file), _settings(tmp_path))


def test_resolve_allowed_upload_rejects_private_key_name(tmp_path):
    key = tmp_path / "id_rsa"
    key.write_text("-----BEGIN OPENSSH PRIVATE KEY-----")
    with pytest.raises(ValueError, match="blocked"):
        resolve_allowed_upload(str(key), _settings(tmp_path))


@pytest.mark.parametrize("sensitive_dir", [".ssh", ".gnupg", ".aws", ".config"])
def test_resolve_allowed_upload_rejects_sensitive_directory(tmp_path, sensitive_dir):
    """Widening allowed extensions must not open a path into credential dirs."""
    hidden = tmp_path / sensitive_dir
    hidden.mkdir()
    doc = hidden / "notes.txt"
    doc.write_text("token=abc123")
    with pytest.raises(ValueError, match="sensitive directory"):
        resolve_allowed_upload(str(doc), _settings(tmp_path))


def test_resolve_allowed_upload_rejects_credential_suffix_even_if_allowed(tmp_path):
    """BLOCKED_SUFFIXES must win over an operator-widened allow-list."""
    key = tmp_path / "server.pem"
    key.write_text("-----BEGIN CERTIFICATE-----")
    settings = _settings(
        tmp_path,
        upload_allowed_extensions=DEFAULT_UPLOAD_SUFFIXES | {".pem"},
    )
    with pytest.raises(ValueError, match="credential"):
        resolve_allowed_upload(str(key), settings)


def test_resolve_allowed_upload_rejects_oversize_file(tmp_path):
    doc = tmp_path / "big.txt"
    doc.write_text("x" * 128)
    with pytest.raises(ValueError, match="max upload size"):
        resolve_allowed_upload(str(doc), _settings(tmp_path, max_upload_bytes=16))


class _StubRuntime:
    def __init__(self, settings):
        self.settings = settings


def test_omitted_model_is_coerced_for_start_chat():
    """gemini_chat_send passed model=None straight through; start_chat rejects it."""
    from gemini_webapi.constants import Model
    from gemini_webapi.server.mcp_app import _model_or_unspecified

    assert _model_or_unspecified(None) is Model.UNSPECIFIED
    assert _model_or_unspecified("gemini-2.5-pro") == "gemini-2.5-pro"


def test_no_tool_passes_a_raw_optional_model_through():
    """Regression guard for the call sites, not just the helper.

    A bare `model=model` reaches GeminiClient._generate as None, which raises
    TypeError("'model' must be a `Model` enum, ...") at send time — this broke
    every gemini_chat_send and gemini_research_start call that omitted `model`.
    All three tools must route the optional argument through
    _model_or_unspecified().
    """
    from pathlib import Path

    from gemini_webapi.server import mcp_app

    source = Path(mcp_app.__file__).read_text()
    assert "model=model" not in source
    assert source.count("_model_or_unspecified(model)") == 3


def test_resolve_attachments_returns_none_without_paths(tmp_path):
    from gemini_webapi.server.mcp_app import _resolve_attachments

    assert _resolve_attachments(_StubRuntime(_settings(tmp_path))) is None


def test_resolve_attachments_accepts_legacy_image_aliases(tmp_path):
    """image_path/image_paths remain wired for existing client configs."""
    from gemini_webapi.server.mcp_app import _resolve_attachments

    doc = tmp_path / "report.pdf"
    doc.write_text("pdf")
    img = tmp_path / "photo.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")

    resolved = _resolve_attachments(
        _StubRuntime(_settings(tmp_path)),
        file_path=str(doc),
        image_path=str(img),
    )
    assert resolved == [doc.resolve(), img.resolve()]


def test_resolve_attachments_validates_every_path(tmp_path):
    """A bad path anywhere in the list must abort the whole upload."""
    from gemini_webapi.server.mcp_app import _resolve_attachments

    good = tmp_path / "ok.txt"
    good.write_text("fine")
    bad = tmp_path / ".env"
    bad.write_text("SECRET=1")

    with pytest.raises(ValueError, match="blocked"):
        _resolve_attachments(
            _StubRuntime(_settings(tmp_path)),
            file_paths=[str(good), str(bad)],
        )


def test_extra_extensions_env_extends_defaults(monkeypatch):
    monkeypatch.setenv("GEMINI_UPLOAD_EXTRA_EXTENSIONS", "bin, .parquet")
    monkeypatch.delenv("GEMINI_UPLOAD_ALLOWED_EXTENSIONS", raising=False)
    allowed = ServerSettings.from_env().upload_allowed_extensions
    assert {".bin", ".parquet"} <= allowed
    assert ".pdf" in allowed  # defaults retained


def test_allowed_extensions_env_replaces_defaults(monkeypatch):
    monkeypatch.setenv("GEMINI_UPLOAD_ALLOWED_EXTENSIONS", ".pdf,.txt")
    monkeypatch.delenv("GEMINI_UPLOAD_EXTRA_EXTENSIONS", raising=False)
    allowed = ServerSettings.from_env().upload_allowed_extensions
    assert allowed == {".pdf", ".txt"}


def test_resolve_allowed_upload_accepts_extension_added_via_env(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_UPLOAD_EXTRA_EXTENSIONS", "bin")
    monkeypatch.delenv("GEMINI_UPLOAD_ALLOWED_EXTENSIONS", raising=False)
    binary = tmp_path / "payload.bin"
    binary.write_bytes(b"\x00\x01")
    settings = _settings(
        tmp_path,
        upload_allowed_extensions=ServerSettings.from_env().upload_allowed_extensions,
    )
    assert resolve_allowed_upload(str(binary), settings) == binary.resolve()
