"""
CVREDICT - Upload Schemas
Version: 1.0.0

Pydantic schemas for CV upload and CV list responses.
"""

from pydantic import BaseModel, Field


class UploadedCVItem(BaseModel):
    """Information about an uploaded CV."""

    id: str
    filename: str
    upload_status: str
    parse_status: str


class FailedUploadItem(BaseModel):
    """Information about a failed CV upload."""

    filename: str
    error: str


class CVListItem(BaseModel):
    """Information displayed in the uploaded CV list."""

    id: str
    filename: str
    file_size: int
    parse_status: str


class UploadData(BaseModel):
    """Upload operation result."""

    uploaded: list[UploadedCVItem] = Field(default_factory=list)
    failed: list[FailedUploadItem] = Field(default_factory=list)


class UploadResponse(BaseModel):
    """Response returned after uploading CV files."""

    success: bool = True
    data: UploadData
    message: str = "Upload completed"


class CVListResponse(BaseModel):
    """Response containing uploaded CV records."""

    success: bool = True
    data: list[CVListItem] = Field(default_factory=list)
    message: str = "CV list retrieved"
