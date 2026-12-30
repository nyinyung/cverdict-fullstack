from __future__ import annotations

import os

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.utils.exceptions import FileValidationError


def extract_file_extension(filename: str) -> str:
    """Return the lowercase file extension of `filename` including the leading dot.

    Returns an empty string when the filename has no extension.
    """
    if not isinstance(filename, str):
        return ""
    base_name = os.path.basename(filename.strip())
    _, extension = os.path.splitext(base_name)
    return extension.lower()


def validate_file(filename: str, file_size: int) -> dict:
    """Validate an uploaded file by name and size.

    Returns:
        {"valid": True, "message": "File accepted"} when the file is acceptable.

    Raises:
        FileValidationError: when the file fails validation. The exception's
        first argument is a human readable message and the exception carries
        `error_code` and `status_code` attributes for API error mapping.
    """
    if not isinstance(filename, str) or not filename.strip():
        raise _build_error(
            "Filename must not be empty",
            "VALIDATION_ERROR",
            400,
        )

    extension = extract_file_extension(filename)

    if not extension:
        raise _build_error(
            f"File '{filename}' has no extension. Allowed formats: {_allowed_formats_text()}",
            "UNSUPPORTED_FILE_TYPE",
            415,
        )

    if extension not in _normalized_allowed_extensions():
        raise _build_error(
            f"Unsupported file format '{extension}'. Allowed formats: {_allowed_formats_text()}",
            "UNSUPPORTED_FILE_TYPE",
            415,
        )

    if not isinstance(file_size, int) or isinstance(file_size, bool) or file_size < 0:
        raise _build_error(
            "File size is invalid",
            "VALIDATION_ERROR",
            400,
        )

    if file_size == 0:
        raise _build_error(
            f"File '{filename}' is empty",
            "VALIDATION_ERROR",
            400,
        )

    if file_size > MAX_FILE_SIZE:
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        raise _build_error(
            f"File '{filename}' exceeds the maximum size of {max_mb:.0f} MB",
            "FILE_TOO_LARGE",
            413,
        )

    return {"valid": True, "message": "File accepted"}


def _normalized_allowed_extensions() -> set[str]:
    normalized: set[str] = set()
    for ext in ALLOWED_EXTENSIONS:
        ext = str(ext).strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        normalized.add(ext)
    return normalized


def _allowed_formats_text() -> str:
    return ", ".join(sorted(_normalized_allowed_extensions()))


def _build_error(
    message: str, error_code: str, status_code: int
) -> FileValidationError:
    error = FileValidationError(message)
    error.error_code = error_code  # type: ignore[attr-defined]
    error.status_code = status_code  # type: ignore[attr-defined]
    return error
