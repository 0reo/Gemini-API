from __future__ import annotations

from pathlib import Path

from .settings import ServerSettings

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"})

DOCUMENT_SUFFIXES = frozenset(
    {
        ".pdf",
        ".txt",
        ".md",
        ".markdown",
        ".rst",
        ".rtf",
        ".doc",
        ".docx",
        ".odt",
        ".epub",
    }
)

DATA_SUFFIXES = frozenset(
    {
        ".csv",
        ".tsv",
        ".json",
        ".jsonl",
        ".ndjson",
        ".xml",
        ".yaml",
        ".yml",
        ".toml",
        ".xls",
        ".xlsx",
        ".ods",
        ".ppt",
        ".pptx",
        ".odp",
        ".ics",
        ".vtt",
        ".srt",
    }
)

CODE_SUFFIXES = frozenset(
    {
        ".py",
        ".pyi",
        ".ipynb",
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
        ".go",
        ".rs",
        ".java",
        ".kt",
        ".kts",
        ".scala",
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".hpp",
        ".cs",
        ".m",
        ".mm",
        ".rb",
        ".php",
        ".pl",
        ".lua",
        ".swift",
        ".dart",
        ".r",
        ".jl",
        ".sh",
        ".bash",
        ".zsh",
        ".fish",
        ".ps1",
        ".sql",
        ".html",
        ".htm",
        ".css",
        ".scss",
        ".sass",
        ".less",
        ".vue",
        ".svelte",
        ".graphql",
        ".proto",
        ".tf",
        ".dockerfile",
        ".diff",
        ".patch",
        ".log",
    }
)

DEFAULT_UPLOAD_SUFFIXES = (
    IMAGE_SUFFIXES | DOCUMENT_SUFFIXES | DATA_SUFFIXES | CODE_SUFFIXES
)

# Well-known extension-less text files. Matched on the exact (case-insensitive)
# filename only — never a blanket "no extension is fine" rule, which would let
# arbitrary binaries and credential files through.
ALLOWED_STEMS = frozenset(
    {
        "dockerfile",
        "containerfile",
        "makefile",
        "justfile",
        "rakefile",
        "gemfile",
        "pipfile",
        "procfile",
        "vagrantfile",
        "brewfile",
        "license",
        "licence",
        "copying",
        "readme",
        "changelog",
        "authors",
        "contributing",
        "notice",
        "codeowners",
    }
)

# Credential-bearing extensions. These are refused even when an operator widens
# the allow-list via GEMINI_UPLOAD_ALLOWED_EXTENSIONS / _EXTRA_EXTENSIONS, so a
# broad override cannot accidentally exfiltrate a private key.
BLOCKED_SUFFIXES = frozenset(
    {
        ".pem",
        ".key",
        ".crt",
        ".cer",
        ".der",
        ".p12",
        ".pfx",
        ".jks",
        ".keystore",
        ".ppk",
        ".asc",
        ".gpg",
        ".pgp",
        ".kdbx",
    }
)

_BLOCKED_NAMES = frozenset(
    {
        ".env",
        ".netrc",
        ".npmrc",
        ".pgpass",
        ".git-credentials",
        "credentials.json",
        "credentials",
        "secrets.json",
        "service-account.json",
        "token.json",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
        "authorized_keys",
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


class UploadRejected(ValueError):
    """An attachment was refused by the upload guard.

    Distinct from a generic ValueError, and self-identifying in its message, so a
    rejection can never be mistaken for the model declining to read a file.
    """

    def __init__(self, target: str, reason: str) -> None:
        super().__init__(f"upload guard refused {target!r}: {reason}")
        self.target = target
        self.reason = reason


# Images arrive as data-URIs with no filename; name them from the MIME type so the
# upload keeps a correct extension and content type.
_IMAGE_MIME_SUFFIX = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
    "image/svg+xml": ".svg",
}


def image_filename_for_mime(mime: str, index: int) -> str:
    """Filename for an inline image, derived from its declared MIME type."""
    mime_norm = (mime or "").split(";", 1)[0].strip().lower()
    return f"image_{index}{_IMAGE_MIME_SUFFIX.get(mime_norm, '.png')}"


def validate_upload_bytes(data: bytes, filename: str, settings: ServerSettings) -> str:
    """Validate an in-memory attachment and return a safe basename.

    Applies the same name/extension/size rules as the path-based guard. Path
    containment does not apply -- these bytes never came from disk.
    """
    safe_name = Path(filename or "").name.strip()
    if not safe_name:
        raise UploadRejected(filename or "<unnamed>", "attachment has no filename")

    if not data:
        raise UploadRejected(safe_name, "attachment is empty")

    if len(data) > settings.max_upload_bytes:
        raise UploadRejected(
            safe_name,
            f"exceeds max upload size ({len(data)} > {settings.max_upload_bytes} bytes)",
        )

    if safe_name in _BLOCKED_NAMES or safe_name.startswith(".env"):
        raise UploadRejected(safe_name, "blocked filename")

    suffix = Path(safe_name).suffix.lower()
    if suffix in BLOCKED_SUFFIXES:
        raise UploadRejected(safe_name, f"credential file type {suffix}")

    allowed = settings.upload_allowed_extensions
    if suffix not in allowed and safe_name.lower() not in ALLOWED_STEMS:
        raise UploadRejected(
            safe_name,
            f"extension {suffix!r} is not allowed; "
            "set GEMINI_UPLOAD_EXTRA_EXTENSIONS to permit more types",
        )

    return safe_name


def _is_under_root(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_allowed_upload(path: str, settings: ServerSettings) -> Path:
    """Resolve and validate a local file path before upload to Gemini.

    Accepts any file type on the configured allow-list (images, documents, data
    and source files). Path containment, blocked names, sensitive directories,
    credential extensions and the size cap are enforced regardless of type.
    """
    if not path or not str(path).strip():
        raise UploadRejected("<empty>", "no path given")

    raw = Path(path).expanduser()
    if not raw.is_absolute():
        if len(settings.upload_roots) == 1:
            raw = (settings.upload_roots[0] / raw).resolve()
        else:
            raw = (Path.cwd() / raw).resolve()

    resolved = raw.resolve(strict=False)
    if not resolved.is_file():
        raise UploadRejected(str(path), "not a readable file")

    if resolved.name in _BLOCKED_NAMES or resolved.name.startswith(".env"):
        raise UploadRejected(resolved.name, "blocked filename")

    for part in resolved.parts:
        if part in _BLOCKED_DIR_PARTS:
            raise UploadRejected(str(resolved), f"path crosses sensitive directory {part!r}")

    suffix = resolved.suffix.lower()
    if suffix in BLOCKED_SUFFIXES:
        raise UploadRejected(resolved.name, f"credential file type {suffix}")

    allowed = settings.upload_allowed_extensions
    if suffix not in allowed and resolved.name.lower() not in ALLOWED_STEMS:
        raise UploadRejected(
            resolved.name,
            f"extension {suffix!r} is not allowed; "
            "set GEMINI_UPLOAD_EXTRA_EXTENSIONS to permit more types",
        )

    size = resolved.stat().st_size
    if size > settings.max_upload_bytes:
        raise UploadRejected(
            resolved.name,
            f"exceeds max upload size ({size} > {settings.max_upload_bytes} bytes)",
        )

    if not any(_is_under_root(resolved, root.resolve()) for root in settings.upload_roots):
        roots = ", ".join(str(r) for r in settings.upload_roots)
        raise UploadRejected(
            str(resolved), f"path is outside every allowed upload root ({roots})"
        )

    return resolved


def validate_image_bytes(data: bytes, mime: str, settings: ServerSettings) -> None:
    """Validate in-memory image bytes before upload (OpenAI image_url data-URIs)."""
    target = mime or "<inline image>"
    if not data:
        raise UploadRejected(target, "image payload is empty")
    if len(data) > settings.max_upload_bytes:
        raise UploadRejected(
            target,
            f"exceeds max upload size ({len(data)} > {settings.max_upload_bytes} bytes)",
        )
    mime_norm = (mime or "").split(";", 1)[0].strip().lower()
    if not mime_norm.startswith("image/"):
        raise UploadRejected(target, f"not an image MIME type: {mime_norm or mime!r}")
    if mime_norm not in _ALLOWED_IMAGE_MIMES:
        raise UploadRejected(target, f"unsupported image MIME type: {mime_norm}")
