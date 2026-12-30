"""
CVREDICT - Keyword Model
Version: 1.0.0

Defines the structure of screening keywords.
"""

from typing import TypedDict


class Keyword(TypedDict):
    """
    Represents a keyword used for CV screening.

    Attributes:
        id: Unique keyword identifier (UUID).
        keyword: Keyword text to search for in CV content.
        category: MUST_HAVE, GOOD_TO_HAVE, or NEGATIVE.
        weight: Scoring weight assigned to the keyword.
        match_type: EXACT or PARTIAL.
        is_mandatory: Whether the keyword is mandatory.
        is_active: Whether the keyword is enabled.
    """

    id: str
    keyword: str
    category: str
    weight: float
    match_type: str
    is_mandatory: bool
    is_active: bool
