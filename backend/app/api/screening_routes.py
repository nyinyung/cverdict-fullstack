from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.screening_schema import ScreeningConfigRequest
from app.services import screening_service
from app.storage import memory_store
from app.utils.exceptions import ScreeningError
from app.utils.response import error_response, success_response
from app.utils.validators import validate_screening_config

router = APIRouter(prefix="/api/screening", tags=["Screening"])


def _error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


def _serialize_result(result: dict) -> dict:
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
    }


@router.post("/run")
async def run_screening(payload: dict) -> JSONResponse:
    cv_id = payload.get("cv_id") if isinstance(payload, dict) else None

    if not isinstance(cv_id, str) or not cv_id.strip():
        return _error(422, "cv_id is required", "VALIDATION_ERROR")

    cv_id = cv_id.strip()

    if memory_store.get_cv(cv_id) is None:
        return _error(404, "CV not found", "CANDIDATE_NOT_FOUND")

    try:
        result = screening_service.screen_cv(cv_id)
    except ScreeningError as exc:
        message = str(exc) or "Screening failed"
        if "not found" in message.lower():
            return _error(404, message, "CANDIDATE_NOT_FOUND")
        if "empty" in message.lower():
            return _error(422, message, "EMPTY_CV_TEXT")
        return _error(400, message, "SCREENING_FAILED")
    except Exception:
        return _error(500, "Unexpected error during screening", "INTERNAL_SERVER_ERROR")

    # Re-read from store so ranking_position reflects the latest ranking.
    latest = memory_store.get_candidate_result(result["id"]) or result

    return JSONResponse(
        status_code=200,
        content=success_response(_serialize_result(latest), "Screening completed"),
    )


@router.post("/run-all")
async def run_all_screening(payload: dict | None = None) -> JSONResponse:
    try:
        results = screening_service.screen_all_cvs()
    except ScreeningError as exc:
        return _error(400, str(exc) or "Screening failed", "SCREENING_FAILED")
    except Exception:
        return _error(
            500, "Unexpected error during bulk screening", "INTERNAL_SERVER_ERROR"
        )

    refreshed: list[dict] = []
    for item in results:
        latest = memory_store.get_candidate_result(item["id"]) or item
        refreshed.append(latest)

    refreshed.sort(key=lambda r: r.get("ranking_position", 0))

    total_passed = sum(1 for r in refreshed if r["classification"] == "LULUS")
    total_considered = sum(
        1 for r in refreshed if r["classification"] == "DIPERTIMBANGKAN"
    )
    total_rejected = sum(1 for r in refreshed if r["classification"] == "TIDAK_LULUS")

    data = {
        "total_processed": len(refreshed),
        "total_passed": total_passed,
        "total_considered": total_considered,
        "total_rejected": total_rejected,
        "results": [_serialize_result(r) for r in refreshed],
    }

    return JSONResponse(
        status_code=200,
        content=success_response(data, "Bulk screening completed"),
    )


@router.get("/config")
async def get_screening_config() -> JSONResponse:
    config = memory_store.get_screening_config()
    return JSONResponse(
        status_code=200,
        content=success_response(dict(config), "Configuration retrieved"),
    )


@router.put("/config")
async def update_screening_config(payload: ScreeningConfigRequest) -> JSONResponse:
    current = memory_store.get_screening_config()

    merged: dict = dict(current)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    merged.update(changes)

    try:
        cleaned = validate_screening_config(merged)
    except ValueError as exc:
        return _error(
            422, str(exc) or "Invalid screening configuration", "VALIDATION_ERROR"
        )
    except Exception as exc:
        message = str(exc) or "Invalid screening configuration"
        return _error(422, message, "VALIDATION_ERROR")

    new_config = {
        "passing_score": float(cleaned["passing_score"]),
        "consideration_score": float(cleaned["consideration_score"]),
        "max_score": float(cleaned["max_score"]),
        "min_must_have_matches": int(cleaned["min_must_have_matches"]),
        "require_all_must_have": bool(cleaned["require_all_must_have"]),
    }

    updated = memory_store.update_screening_config(new_config)

    return JSONResponse(
        status_code=200,
        content=success_response(dict(updated), "Configuration updated"),
    )


@router.get("/summary")
async def get_screening_summary() -> JSONResponse:
    try:
        summary = screening_service.get_screening_summary()
    except ScreeningError as exc:
        return _error(400, str(exc) or "Failed to build summary", "SCREENING_FAILED")
    except Exception:
        return _error(
            500, "Unexpected error while building summary", "INTERNAL_SERVER_ERROR"
        )

    return JSONResponse(
        status_code=200,
        content=success_response(summary, "Summary retrieved"),
    )
