
"""
CVREDICT - CV File Model
Version: 1.0.0

Defines the structure of uploaded CV records.

All CV data is stored in memory.
No database is required.
"""

from typing import TypedDict


class CVFile(TypedDict):
    """
    Represents an uploaded CV document.

    Attributes:
        id: Unique CV identifier (UUID).
        filename: Original uploaded filename.
        extension: File extension (.pdf, .docx, .txt).
        file_size: Uploaded file size in bytes.
        extracted_text: Text extracted from the CV.
        upload_status: Upload processing status.
        parse_status: Text extraction status.
        created_at: Upload timestamp in ISO-8601 format.
    """

    id: str
    filename: str
    extension: str
    file_size: int
    extracted_text: str
    upload_status: str
    parse_status: str
    created_at: str
