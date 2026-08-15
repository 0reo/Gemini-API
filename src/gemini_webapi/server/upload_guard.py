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
        raise ValueError("file path is empty")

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
    if suffix in BLOCKED_SUFFIXES:
        raise ValueError(f"Refusing to upload credential file type: {suffix}")

    allowed = settings.upload_allowed_extensions
    if suffix not in allowed and resolved.name.lower() not in ALLOWED_STEMS:
        raise ValueError(
            f"Refusing extension {suffix!r}; allowed: {sorted(allowed)}. "
            "Set GEMINI_UPLOAD_EXTRA_EXTENSIONS to permit more types."
        )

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
