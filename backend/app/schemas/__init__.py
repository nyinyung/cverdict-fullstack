"""
CVREDICT - Schemas Package
Version: 1.0.0
"""

from app.schemas.upload_schema import (
    UploadResponse,
    CVListResponse,
)

from app.schemas.keyword_schema import (
    KeywordCreateRequest,
    KeywordUpdateRequest,
    KeywordResponse,
)

from app.schemas.screening_schema import (
    ScreeningConfigRequest,
    ScreeningResultResponse,
    ScreeningSummaryResponse,
)

from app.schemas.candidate_schema import (
    CandidateResponse,
    CandidateDetailResponse,
)

__all__ = [
    "UploadResponse",
    "CVListResponse",
    "KeywordCreateRequest",
    "KeywordUpdateRequest",
    "KeywordResponse",
    "ScreeningConfigRequest",
    "ScreeningResultResponse",
    "ScreeningSummaryResponse",
    "CandidateResponse",
    "CandidateDetailResponse",
]
