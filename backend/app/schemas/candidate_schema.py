"""
CVREDICT - Candidate Schemas
Version: 1.0.0

Pydantic schemas for candidate ranking,
candidate details, and candidate information.
"""

from pydantic import BaseModel, Field


class CandidateResponse(BaseModel):
    """Response schema for candidate ranking lists."""

    id: str
    cv_id: str
    filename: str

    score: float = Field(ge=0.0, le=100.0)

    classification: str

    must_have_matched: int = 0
    good_to_have_matched: int = 0
    negative_matched: int = 0

    ranking_position: int = 0


class CandidateDetailResponse(BaseModel):
    """Response schema for detailed candidate information."""

    id: str
    cv_id: str
    filename: str

    score: float = Field(ge=0.0, le=100.0)

    classification: str

    must_have_matched: int = 0
    good_to_have_matched: int = 0
    negative_matched: int = 0

    matched_keywords: list[dict] = Field(default_factory=list)

    missing_keywords: list[dict] = Field(default_factory=list)

    scoring_breakdown: dict = Field(default_factory=dict)

    ranking_position: int = 0

    extracted_text: str = ""

    screened_at: str | None = None
