"""Safe local storage for uploaded image files."""

from __future__ import annotations

import hashlib
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", PROJECT_ROOT / "storage" / "uploads"))
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/webp": (".webp", b"RIFF"),
}


class ImageUploadError(Exception):
    """Base exception for client-side image upload problems."""

    status_code = 400


class EmptyImageError(ImageUploadError):
    """The uploaded file is empty."""


class ImageTooLargeError(ImageUploadError):
    """The uploaded file is larger than the configured maximum."""

    status_code = 413


class UnsupportedImageError(ImageUploadError):
    """The content type or file signature is not supported."""

    status_code = 415


@dataclass(frozen=True)
class StoredImage:
    file_name: str
    content_type: str
    storage_path: str
    file_size_bytes: int
    sha256: str


def validate_image_content(*, content_type: str | None, content: bytes) -> str:
    """Pure validation: return extension for supported image content or raise an error."""
    if not content:
        raise EmptyImageError("Передан пустой файл изображения.")
    if len(content) > MAX_IMAGE_SIZE_BYTES:
        raise ImageTooLargeError("Размер изображения превышает 10 МБ.")
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise UnsupportedImageError("Поддерживаются только PNG, JPEG и WebP.")

    extension, signature = ALLOWED_IMAGE_TYPES[content_type]
    if not content.startswith(signature):
        raise UnsupportedImageError("Содержимое файла не соответствует указанному формату изображения.")
    if content_type == "image/webp" and content[8:12] != b"WEBP":
        raise UnsupportedImageError("Файл не является изображением WebP.")
    return extension


def normalize_image_filename(filename: str | None, extension: str) -> str:
    """Pure filename normalization; user-provided path components are discarded."""
    original_name = (filename or f"upload{extension}").replace("\\", "/").split("/")[-1]
    return original_name[:255] or f"upload{extension}"


def calculate_sha256(content: bytes) -> str:
    """Pure transformation: calculate a hexadecimal SHA-256 digest."""
    return hashlib.sha256(content).hexdigest()


def store_image(*, filename: str | None, content_type: str | None, content: bytes) -> StoredImage:
    """Persist a validated image; filesystem I/O is isolated in this function."""
    extension = validate_image_content(content_type=content_type, content=content)
    original_name = normalize_image_filename(filename, extension)
    target_dir = UPLOAD_DIR.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    generated_name = f"{uuid.uuid4().hex}{extension}"
    target_path = target_dir / generated_name
    target_path.write_bytes(content)

    try:
        relative_path = target_path.relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        # A custom UPLOAD_DIR may be outside the project root (for example in tests).
        relative_path = str(target_path)

    return StoredImage(
        file_name=original_name,
        content_type=content_type,
        storage_path=relative_path,
        file_size_bytes=len(content),
        sha256=calculate_sha256(content),
    )


def remove_image(storage_path: str | None) -> None:
    """Remove a stored image after its database row has been deleted."""
    if not storage_path:
        return
    candidate = Path(storage_path)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    resolved = candidate.resolve()
    allowed_root = UPLOAD_DIR.resolve()
    if allowed_root not in resolved.parents:
        return
    if resolved.is_file():
        resolved.unlink()
