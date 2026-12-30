from typing import Any

from app.models.candidate_model import CandidateResult
from app.storage import memory_store


def _resolve_filename(candidate: CandidateResult) -> str:
    """
    Resolve the filename for tie-breaking.

    CandidateResult itself does not store the filename, so it is looked up
    from the CV record in the memory store. An optional 'filename' key on the
    candidate (as returned by some API responses) is used first if present.
    """
    inline_filename: Any = candidate.get("filename")  # type: ignore[attr-defined]
    if isinstance(inline_filename, str) and inline_filename != "":
        return inline_filename.lower()

    cv = memory_store.get_cv(candidate.get("cv_id", ""))
    if cv is None:
        return ""
    return str(cv.get("filename", "")).lower()


def rank_candidates(candidates: list[CandidateResult]) -> list[CandidateResult]:
    """
    Sort candidates and assign ranking_position (starting at 1).

    Sorting order:
        1. score descending
        2. must_have_matched descending
        3. good_to_have_matched descending
        4. filename ascending (final tie-breaker)
    """
    if not candidates:
        return []

    def sort_key(candidate: CandidateResult) -> tuple:
        return (
            -float(candidate.get("score", 0.0)),
            -int(candidate.get("must_have_matched", 0)),
            -int(candidate.get("good_to_have_matched", 0)),
            _resolve_filename(candidate),
        )

    ranked = sorted(candidates, key=sort_key)

    for position, candidate in enumerate(ranked, start=1):
        candidate["ranking_position"] = position

    return ranked
