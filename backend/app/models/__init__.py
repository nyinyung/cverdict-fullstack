"""
CVREDICT - Models Package
Version: 1.0.0
"""

from app.models.cv_model import CVFile
from app.models.keyword_model import Keyword
from app.models.candidate_model import CandidateResult
from app.models.screening_model import ScreeningConfig

__all__ = [
    "CVFile",
    "Keyword",
    "CandidateResult",
    "ScreeningConfig",
]
