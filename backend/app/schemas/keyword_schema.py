"""
CVREDICT - Keyword Schemas
Version: 1.0.0

Pydantic schemas for keyword creation,
updating, and retrieving.
"""

from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

KeywordCategory = Literal["MUST_HAVE", "GOOD_TO_HAVE", "NEGATIVE"]

MatchType = Literal["EXACT", "PARTIAL"]


class KeywordCreateRequest(BaseModel):
    """Request schema for creating a keyword."""

    keyword: str = Field(..., min_length=1, max_length=200, description="Keyword text")

    category: KeywordCategory

    weight: float = Field(default=10.0, ge=0.0, description="Keyword scoring weight")

    match_type: MatchType = "EXACT"

    is_mandatory: bool = False

    is_active: bool = True


class KeywordUpdateRequest(BaseModel):
    """Request schema for updating a keyword."""

    keyword: str | None = Field(default=None, min_length=1, max_length=200)

    category: KeywordCategory | None = None

    weight: float | None = Field(default=None, ge=0.0)

    match_type: MatchType | None = None

    is_mandatory: bool | None = None

    is_active: bool | None = None


class KeywordResponse(BaseModel):
    """Response schema for a keyword."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    keyword: str
    category: KeywordCategory
    weight: float
    match_type: MatchType
    is_mandatory: bool
    is_active: bool
