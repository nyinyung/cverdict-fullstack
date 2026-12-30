"""
CVREDICT - Screening Configuration Model
Version: 1.0.0

Defines the configuration used by the CV screening engine.

All configuration data is stored in memory.
No database is required.
"""

from typing import TypedDict


class ScreeningConfig(TypedDict):
    """
    Represents CV screening configuration.

    Attributes:
        passing_score: Minimum score required to pass.
        consideration_score: Minimum score for consideration.
        max_score: Maximum possible screening score.
        min_must_have_matches: Minimum number of MUST_HAVE
            keywords that must be matched.
        require_all_must_have: Whether all mandatory
            MUST_HAVE keywords must be matched.
    """

    passing_score: float
    consideration_score: float
    max_score: float
    min_must_have_matches: int
    require_all_must_have: bool
