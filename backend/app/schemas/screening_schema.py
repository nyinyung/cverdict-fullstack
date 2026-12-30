"""
CVREDICT - Screening Schemas
Version: 1.0.0

Pydantic schemas for screening configuration,
screening results, and screening summaries.
"""

from pydantic import BaseModel, Field, model_validator


class ScreeningConfigRequest(BaseModel):
    """Request schema for screening configuration."""

    passing_score: float = Field(default=70.0, ge=0.0, le=100.0)

    consideration_score: float = Field(default=40.0, ge=0.0, le=100.0)

    max_score: float = Field(default=100.0, gt=0.0)

    min_must_have_matches: int = Field(default=1, ge=0)

    require_all_must_have: bool = False

    @model_validator(mode="after")
    def validate_thresholds(self):
        """Ensure screening thresholds are logically valid."""

        if self.consideration_score > self.passing_score:
            raise ValueError("Consideration score cannot exceed passing score")

        if self.passing_score > self.max_score:
            raise ValueError("Passing score cannot exceed maximum score")

        if self.consideration_score > self.max_score:
            raise ValueError("Consideration score cannot exceed maximum score")

        return self


class ScreeningResultResponse(BaseModel):
    """Response schema for an individual screening result."""

    id: str
    cv_id: str
    filename: str

    score: float = Field(ge=0.0, le=100.0)

    classification: str

    must_have_matched: int
    good_to_have_matched: int
    negative_matched: int

    matched_keywords: list[dict] = Field(default_factory=list)

    missing_keywords: list[dict] = Field(default_factory=list)

    scoring_breakdown: dict = Field(default_factory=dict)

    ranking_position: int = 0


class ScreeningSummaryResponse(BaseModel):
    """Response schema for screening statistics."""

    total_cvs: int = 0
    total_screened: int = 0
    total_passed: int = 0
    total_considered: int = 0
    total_rejected: int = 0

    average_score: float = 0.0

    top_candidate: dict | None = None
