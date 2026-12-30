from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.services.ranking_engine import rank_candidates
from app.storage import memory_store
from app.utils.response import error_response, success_response
from app.utils.validators import validate_candidate_id

router = APIRouter(prefix="/api/candidates", tags=["Candidates"])

VALID_CLASSIFICATIONS: set[str] = {"LULUS", "DIPERTIMBANGKAN", "TIDAK_LULUS"}
VALID_SORT_FIELDS: set[str] = {
    "score",
    "filename",
    "ranking_position",
    "classification",
    "must_have_matched",
    "good_to_have_matched",
    "negative_matched",
    "screened_at",
}
VALID_ORDERS: set[str] = {"asc", "desc"}


def _error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


def _filename_of(result: dict) -> str:
    cv = memory_store.get_cv(result["cv_id"])
    return cv["filename"] if cv else ""


def _serialize_list_item(result: dict) -> dict:
    return {
        "id": result["id"],
        "cv_id": result["cv_id"],
        "filename": _filename_of(result),
        "score": result["score"],
        "classification": result["classification"],
        "must_have_matched": result["must_have_matched"],
        "good_to_have_matched": result["good_to_have_matched"],
        "negative_matched": result["negative_matched"],
        "matched_keywords": result["matched_keywords"],
        "missing_keywords": result["missing_keywords"],
        "ranking_position": result["ranking_position"],
    }


def _serialize_detail(result: dict) -> dict:
    cv = memory_store.get_cv(result["cv_id"])
    return {
        "id": result["id"],
        "cv_id": result["cv_id"],
        "filename": cv["filename"] if cv else "",
        "score": result["score"],
        "classification": result["classification"],
        "must_have_matched": result["must_have_matched"],
        "good_to_have_matched": result["good_to_have_matched"],
        "negative_matched": result["negative_matched"],
        "matched_keywords": result["matched_keywords"],
        "missing_keywords": result["missing_keywords"],
        "scoring_breakdown": result["scoring_breakdown"],
        "ranking_position": result["ranking_position"],
        "screened_at": result["screened_at"],
        "extracted_text": cv["extracted_text"] if cv else "",
    }


def _rerank_remaining_results() -> None:
    remaining = memory_store.get_all_candidate_results()
    if not remaining:
        return
    ranked = rank_candidates(remaining)
    for item in ranked:
        memory_store.save_candidate_result(item)


@router.get("")
async def get_candidates(
    classification: Optional[str] = Query(default=None),
    min_score: Optional[float] = Query(default=None),
    max_score: Optional[float] = Query(default=None),
    sort_by: Optional[str] = Query(default=None),
    order: Optional[str] = Query(default=None),
) -> JSONResponse:
    normalized_classification: Optional[str] = None
    if classification is not None and classification.strip():
        normalized_classification = classification.strip().upper()
        if normalized_classification not in VALID_CLASSIFICATIONS:
            return _error(
                422,
                "classification must be one of: LULUS, DIPERTIMBANGKAN, TIDAK_LULUS",
                "VALIDATION_ERROR",
            )

    if min_score is not None and max_score is not None and min_score > max_score:
        return _error(
            422,
            "min_score must not be greater than max_score",
            "VALIDATION_ERROR",
        )

    normalized_sort: Optional[str] = None
    if sort_by is not None and sort_by.strip():
        normalized_sort = sort_by.strip().lower()
        if normalized_sort not in VALID_SORT_FIELDS:
            return _error(
                422,
                "sort_by must be one of: " + ", ".join(sorted(VALID_SORT_FIELDS)),
                "VALIDATION_ERROR",
            )

    normalized_order: Optional[str] = None
    if order is not None and order.strip():
        normalized_order = order.strip().lower()
        if normalized_order not in VALID_ORDERS:
            return _error(
                422,
                "order must be either 'asc' or 'desc'",
                "VALIDATION_ERROR",
            )

    results = list(memory_store.get_all_candidate_results())

    if normalized_classification is not None:
        results = [
            r for r in results if r["classification"] == normalized_classification
        ]
    if min_score is not None:
        results = [r for r in results if r["score"] >= min_score]
    if max_score is not None:
        results = [r for r in results if r["score"] <= max_score]

    # Default ordering follows the official ranking.
    results.sort(key=lambda r: r.get("ranking_position", 0))

    if normalized_sort is not None:
        reverse = (normalized_order or "asc") == "desc"
        if normalized_sort == "filename":
            results.sort(key=lambda r: _filename_of(r).lower(), reverse=reverse)
        else:
            results.sort(key=lambda r: r.get(normalized_sort) or 0, reverse=reverse)
    elif normalized_order == "desc":
        results.reverse()

    data = [_serialize_list_item(r) for r in results]

    return JSONResponse(
        status_code=200,
        content=success_response(data, "Candidates retrieved"),
    )


@router.get("/{candidate_id}")
async def get_candidate_detail(candidate_id: str) -> JSONResponse:
    if not validate_candidate_id(candidate_id):
        return _error(422, "Invalid candidate id", "VALIDATION_ERROR")

    result = memory_store.get_candidate_result(candidate_id)
    if result is None:
        return _error(404, "Candidate not found", "CANDIDATE_NOT_FOUND")

    return JSONResponse(
        status_code=200,
        content=success_response(
            _serialize_detail(result), "Candidate detail retrieved"
        ),
    )


@router.delete("/{candidate_id}")
async def delete_candidate(candidate_id: str) -> JSONResponse:
    if not validate_candidate_id(candidate_id):
        return _error(422, "Invalid candidate id", "VALIDATION_ERROR")

    result = memory_store.get_candidate_result(candidate_id)
    if result is None:
        return _error(404, "Candidate not found", "CANDIDATE_NOT_FOUND")

    match_ids = [
        match_id
        for match_id, match in memory_store.keyword_match_results.items()
        if match.get("candidate_result_id") == candidate_id
    ]
    for match_id in match_ids:
        memory_store.keyword_match_results.pop(match_id, None)

    deleted = memory_store.delete_candidate_result(candidate_id)
    if not deleted:
        return _error(404, "Candidate not found", "CANDIDATE_NOT_FOUND")

    _rerank_remaining_results()

    return JSONResponse(
        status_code=200,
        content=success_response({"deleted": True}, "Candidate deleted"),
    )
