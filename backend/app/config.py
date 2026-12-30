"""
CVREDICT - Application Configuration
Version: 1.0.0

Central configuration for file uploads and screening defaults.
"""

# Maximum upload size: 10 MB per file
MAX_FILE_SIZE: int = 10 * 1024 * 1024

# Supported file extensions
ALLOWED_EXTENSIONS: set[str] = {
    ".pdf",
    ".docx",
    ".txt",
}

# Screening score configuration
DEFAULT_PASSING_SCORE: float = 70.0

DEFAULT_CONSIDERATION_SCORE: float = 40.0

DEFAULT_MAX_SCORE: float = 100.0
