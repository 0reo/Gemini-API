from __future__ import annotations

import mimetypes
from pathlib import Path

from .settings import ServerSettings

_IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"})
_BLOCKED_NAMES = frozenset(
    {
        ".env",
        "credentials.json",
        "secrets.json",
        "id_rsa",
        "id_ed25519",
        "known_hosts",
    }
)
_BLOCKED_DIR_PARTS = frozenset({".ssh", ".gnupg", ".aws", ".config"})
_ALLOWED_IMAGE_MIMES = frozenset(
    {
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/gif",
        "image/webp",
        "image/bmp",
        "image/svg+xml",
    }
)


def _is_under_root(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_allowed_image(path: str, settings: ServerSettings) -> Path:
    """Resolve and validate a local image path before upload to Gemini."""
    if not path or not str(path).strip():
        raise ValueError("image_path is empty")

    raw = Path(path).expanduser()
    if not raw.is_absolute():
        if len(settings.upload_roots) == 1:
            raw = (settings.upload_roots[0] / raw).resolve()
        else:
            raw = (Path.cwd() / raw).resolve()

    resolved = raw.resolve(strict=False)
    if not resolved.is_file():
        raise ValueError(f"Not a readable file: {path}")

    if resolved.name in _BLOCKED_NAMES or resolved.name.startswith(".env"):
        raise ValueError(f"Refusing to upload blocked filename: {resolved.name}")

    for part in resolved.parts:
        if part in _BLOCKED_DIR_PARTS:
            raise ValueError(f"Refusing to upload from sensitive directory: {part}")

    suffix = resolved.suffix.lower()
    if suffix not in _IMAGE_SUFFIXES:
        raise ValueError(
            f"Refusing non-image extension {suffix!r}; allowed: {sorted(_IMAGE_SUFFIXES)}"
        )

    mime = mimetypes.guess_type(resolved.name)[0]
    if mime and not mime.startswith("image/"):
        raise ValueError(f"Refusing non-image MIME type: {mime}")

    size = resolved.stat().st_size
    if size > settings.max_upload_bytes:
        raise ValueError(
            f"File exceeds max upload size ({size} > {settings.max_upload_bytes} bytes)"
        )

    if not any(_is_under_root(resolved, root.resolve()) for root in settings.upload_roots):
        roots = ", ".join(str(r) for r in settings.upload_roots)
        raise ValueError(f"Path must be under an allowed upload root ({roots})")

    return resolved


def validate_image_bytes(data: bytes, mime: str, settings: ServerSettings) -> None:
    """Validate in-memory image bytes before upload (OpenAI image_url data-URIs)."""
    if not data:
        raise ValueError("Empty image payload")
    if len(data) > settings.max_upload_bytes:
        raise ValueError(
            f"Image exceeds max upload size ({len(data)} > {settings.max_upload_bytes} bytes)"
        )
    mime_norm = (mime or "").split(";", 1)[0].strip().lower()
    if not mime_norm.startswith("image/"):
        raise ValueError(f"Refusing non-image MIME type: {mime_norm or mime!r}")
    if mime_norm not in _ALLOWED_IMAGE_MIMES:
        raise ValueError(f"Unsupported image MIME type: {mime_norm}")
