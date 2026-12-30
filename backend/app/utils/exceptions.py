"""
CVREDICT - Custom Exceptions
Version: 1.0.0

Centralized exception classes for application errors.
"""


class FileValidationError(Exception):
    """Raised when an uploaded file fails validation."""


class TextExtractionError(Exception):
    """Raised when text extraction from a CV fails."""

    pass


class KeywordValidationError(Exception):
    """Raised when keyword data is invalid."""

    pass


class CandidateNotFoundError(Exception):
    """Raised when a candidate cannot be found."""

    pass


class ScreeningError(Exception):
    """Raised when the screening process fails."""

    pass
