import uuid
from datetime import datetime, timezone
from typing import Any

from app.models.candidate_model import CandidateResult
from app.models.cv_model import CVFile
from app.models.keyword_model import Keyword
from app.services.classification_engine import (
    CLASSIFICATION_DIPERTIMBANGKAN,
    CLASSIFICATION_LULUS,
    CLASSIFICATION_TIDAK_LULUS,
    classify_candidate,
)
from app.services.keyword_matcher import match_keywords
from app.services.ranking_engine import rank_candidates
from app.services.scoring_engine import (
    CATEGORY_GOOD_TO_HAVE,
    CATEGORY_MUST_HAVE,
    CATEGORY_NEGATIVE,
    GOOD_TO_HAVE_SHARE,
    MUST_HAVE_SHARE,
    calculate_score,
)
from app.services.text_normalizer import normalize_text
from app.storage import memory_store
from app.utils.exceptions import CandidateNotFoundError, ScreeningError


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_active_keywords() -> list[Keyword]:
    return [kw for kw in memory_store.get_all_keywords() if kw.get("is_active", True)]


def _compute_contributions(
    active_keywords: list[Keyword],
    max_score: float,
) -> dict[str, float]:
    """
    Compute the per-keyword score contribution (if matched), mirroring the
    scoring_engine rules:
        MUST_HAVE     -> (weight / total MUST_HAVE weight) * max_score * 60%
        GOOD_TO_HAVE  -> (weight / total GOOD_TO_HAVE weight) * max_score * 40%
        NEGATIVE      -> -weight
    """
    must_have_total = 0.0
    good_to_have_total = 0.0

    for kw in active_keywords:
        weight = max(float(kw.get("weight", 0.0)), 0.0)
        category = kw.get("category")
        if category == CATEGORY_MUST_HAVE:
            must_have_total += weight
        elif category == CATEGORY_GOOD_TO_HAVE:
            good_to_have_total += weight

    contributions: dict[str, float] = {}
    for kw in active_keywords:
        weight = max(float(kw.get("weight", 0.0)), 0.0)
        category = kw.get("category")
        value = 0.0

        if category == CATEGORY_MUST_HAVE and must_have_total > 0:
            value = (weight / must_have_total) * (max_score * MUST_HAVE_SHARE)
        elif category == CATEGORY_GOOD_TO_HAVE and good_to_have_total > 0:
            value = (weight / good_to_have_total) * (max_score * GOOD_TO_HAVE_SHARE)
        elif category == CATEGORY_NEGATIVE:
            value = -weight

        contributions[kw["id"]] = round(value, 2)

    return contributions


def _remove_existing_result_for_cv(cv_id: str) -> None:
    """Remove any previous candidate result (and its match records) for a CV."""
    existing_ids = [
        result_id
        for result_id, result in memory_store.candidate_results.items()
        if result.get("cv_id") == cv_id
    ]

    for result_id in existing_ids:
        stale_match_ids = [
            match_id
            for match_id, match in memory_store.keyword_match_results.items()
            if match.get("candidate_result_id") == result_id
        ]
        for match_id in stale_match_ids:
            memory_store.keyword_match_results.pop(match_id, None)
        memory_store.delete_candidate_result(result_id)


def _recalculate_rankings() -> list[CandidateResult]:
    """Re-rank all stored candidate results and persist the new positions."""
    results = memory_store.get_all_candidate_results()
    ranked = rank_candidates(results)
    for candidate in ranked:
        memory_store.save_candidate_result(candidate)
    return ranked


def _screen_single(
    cv: CVFile,
    active_keywords: list[Keyword],
) -> CandidateResult:
    """
    Run the screening pipeline for one CV and store the result.
    Ranking is NOT recalculated here; callers must do it afterwards.
    """
    cv_id = cv["id"]

    if cv.get("parse_status") != "SUCCESS":
        raise ScreeningError(
            f"CV '{cv.get('filename', cv_id)}' could not be parsed and cannot be screened"
        )

    extracted_text = cv.get("extracted_text", "")
    if not isinstance(extracted_text, str) or extracted_text.strip() == "":
        raise ScreeningError(
            f"CV '{cv.get('filename', cv_id)}' has no readable text (EMPTY_CV_TEXT)"
        )

    config = memory_store.get_screening_config()
    max_score = float(config.get("max_score", 100.0))

    normalized_text = normalize_text(extracted_text)
    match_results = match_keywords(normalized_text, active_keywords)

    score_data = calculate_score(match_results, active_keywords, max_score)

    must_have_total = sum(
        1 for kw in active_keywords if kw.get("category") == CATEGORY_MUST_HAVE
    )

    classification = classify_candidate(
        score_data["score"],
        score_data["must_have_matched"],
        must_have_total,
        config,
    )

    matched_keywords: list[dict[str, Any]] = []
    missing_keywords: list[dict[str, Any]] = []

    for match in match_results:
        entry = {
            "keyword_id": match["keyword_id"],
            "keyword": match["keyword"],
            "category": match["category"],
            "matched": match["matched"],
            "occurrence_count": match["occurrence_count"],
            "weight": match["weight"],
        }
        if match["matched"]:
            matched_keywords.append(entry)
        elif match["category"] != CATEGORY_NEGATIVE:
            # An unmatched NEGATIVE keyword is a good outcome, not a gap.
            missing_keywords.append(entry)

    # Re-screening replaces the previous result of the same CV.
    _remove_existing_result_for_cv(cv_id)

    result_id = str(uuid.uuid4())
    screened_at = _now_iso()

    scoring_breakdown = dict(score_data["scoring_breakdown"])
    scoring_breakdown["must_have_total"] = must_have_total

    candidate_result: CandidateResult = {
        "id": result_id,
        "cv_id": cv_id,
        "score": score_data["score"],
        "classification": classification,
        "must_have_matched": score_data["must_have_matched"],
        "good_to_have_matched": score_data["good_to_have_matched"],
        "negative_matched": score_data["negative_matched"],
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "scoring_breakdown": scoring_breakdown,
        "ranking_position": 0,
        "screened_at": screened_at,
    }

    saved = memory_store.save_candidate_result(candidate_result)

    contributions = _compute_contributions(active_keywords, max_score)
    for match in match_results:
        match_id = str(uuid.uuid4())
        contribution = (
            contributions.get(match["keyword_id"], 0.0) if match["matched"] else 0.0
        )
        memory_store.keyword_match_results[match_id] = {
            "id": match_id,
            "candidate_result_id": result_id,
            "keyword_id": match["keyword_id"],
            "is_matched": match["matched"],
            "occurrence_count": match["occurrence_count"],
            "contribution_score": contribution,
        }

    return saved


def screen_cv(cv_id: str) -> CandidateResult:
    """
    Screen a single CV.

    Pipeline:
        1. Get CV from memory store.
        2. Get active keywords.
        3. Normalize extracted text.
        4. Match keywords.
        5. Calculate score.
        6. Classify candidate.
        7. Save candidate result (replacing any previous one for this CV).
        8. Recalculate ranking and return the updated candidate result.
    """
    cv = memory_store.get_cv(cv_id)
    if cv is None:
        raise CandidateNotFoundError(f"CV with id '{cv_id}' was not found")

    active_keywords = _get_active_keywords()
    if not active_keywords:
        raise ScreeningError(
            "No active keywords configured. Add keywords before screening"
        )

    saved = _screen_single(cv, active_keywords)
    _recalculate_rankings()

    refreshed = memory_store.get_candidate_result(saved["id"])
    return refreshed if refreshed is not None else saved


def screen_all_cvs() -> list[CandidateResult]:
    """
    Screen every uploaded CV and return the ranked list of results.

    CVs that cannot be screened (failed parsing or empty text) are skipped
    so that one bad file does not abort the whole batch.
    """
    cvs = memory_store.get_all_cvs()
    if not cvs:
        return []

    active_keywords = _get_active_keywords()
    if not active_keywords:
        raise ScreeningError(
            "No active keywords configured. Add keywords before screening"
        )

    for cv in cvs:
        try:
            _screen_single(cv, active_keywords)
        except ScreeningError:
            continue

    return _recalculate_rankings()


def get_screening_summary() -> dict[str, Any]:
    """Build the dashboard summary from the stored candidate results."""
    cvs = memory_store.get_all_cvs()
    results = _recalculate_rankings() if memory_store.candidate_results else []

    total_passed = sum(
        1 for r in results if r.get("classification") == CLASSIFICATION_LULUS
    )
    total_considered = sum(
        1 for r in results if r.get("classification") == CLASSIFICATION_DIPERTIMBANGKAN
    )
    total_rejected = sum(
        1 for r in results if r.get("classification") == CLASSIFICATION_TIDAK_LULUS
    )

    average_score = 0.0
    if results:
        average_score = round(
            sum(float(r.get("score", 0.0)) for r in results) / len(results), 2
        )

    top_candidate: dict[str, Any] | None = None
    if results:
        top = min(results, key=lambda r: int(r.get("ranking_position", 0) or 10**9))
        top_cv = memory_store.get_cv(top.get("cv_id", ""))
        top_candidate = {
            "id": top["id"],
            "filename": top_cv.get("filename", "") if top_cv else "",
            "score": top.get("score", 0.0),
        }

    return {
        "total_cvs": len(cvs),
        "total_screened": len(results),
        "total_passed": total_passed,
        "total_considered": total_considered,
        "total_rejected": total_rejected,
        "average_score": average_score,
        "top_candidate": top_candidate,
    }
