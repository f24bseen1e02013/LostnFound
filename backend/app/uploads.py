"""Safe image storage helpers (SRS FR-13, FR-14, NFR-SEC05).

LESSON 12 - Never trust an upload. The file NAME and the Content-Type header both come from the
client, so an attacker can send a script called "cute.jpg". We therefore:
  1. check the file's real first bytes ("magic bytes") against an allowlist,
  2. ignore the client's file name and invent our own random one,
  3. never put uploads where the server could run them as code (SVG/HTML are not allowed).
"""
import uuid
from pathlib import Path

from .config import settings

MEDIA_TYPES = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
EXTENSIONS = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}
ALLOWED_LABELS = ["JPEG", "PNG", "WebP"]


def detect_image_type(data: bytes) -> str | None:
    """Return 'jpeg' / 'png' / 'webp' judging by the file's content, or None."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def upload_root() -> Path:
    root = Path(settings.upload_dir) / "reports"
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_image(data: bytes, kind: str) -> str:
    name = uuid.uuid4().hex + EXTENSIONS[kind]  # random name: no overwrites, no path tricks
    (upload_root() / name).write_bytes(data)
    return name


def image_path(name: str) -> Path:
    return upload_root() / Path(name).name  # .name drops any folder part


def delete_file(name: str) -> None:
    try:
        image_path(name).unlink(missing_ok=True)
    except OSError:
        pass  # a leftover file is harmless; do not fail the request


def media_type_for(name: str) -> str:
    for kind, ext in EXTENSIONS.items():
        if name.endswith(ext):
            return MEDIA_TYPES[kind]
    return "application/octet-stream"
