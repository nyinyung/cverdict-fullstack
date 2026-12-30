"""
CVREDICT - Candidate Result Model
Version: 1.0.0

Defines the structure of candidate screening results.
"""

from typing import TypedDict


class CandidateResult(TypedDict):
    """
    Represents the screening result of a candidate.

    Attributes:
        id: Unique screening result identifier (UUID).
        cv_id: Related CV file identifier.
        score: Final screening score (0-100).
        classification: LULUS, DIPERTIMBANGKAN, or TIDAK_LULUS.
        must_have_matched: Number of matched MUST_HAVE keywords.
        good_to_have_matched: Number of matched GOOD_TO_HAVE keywords.
        negative_matched: Number of matched NEGATIVE keywords.
        matched_keywords: List of matched keyword details.
        missing_keywords: List of unmatched keyword details.
        scoring_breakdown: Detailed score calculation.
        ranking_position: Candidate ranking position.
        screened_at: Screening timestamp in ISO-8601 format.
    """

    id: str
    cv_id: str
    score: float
    classification: str
    must_have_matched: int
    good_to_have_matched: int
    negative_matched: int
    matched_keywords: list
    missing_keywords: list
    scoring_breakdown: dict
    ranking_position: int
    screened_at: str
