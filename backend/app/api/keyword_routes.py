from __future__ import annotations

import uuid

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.models.keyword_model import Keyword
from app.schemas.keyword_schema import (
    KeywordCreateRequest,
    KeywordUpdateRequest,
)
from app.storage import memory_store
from app.utils.exceptions import KeywordValidationError
from app.utils.response import error_response, success_response
from app.utils.validators import validate_keyword

router = APIRouter(prefix="/api/keywords", tags=["Keywords"])

KEYWORD_FIELDS: tuple[str, ...] = (
    "keyword",
    "category",
    "weight",
    "match_type",
    "is_mandatory",
    "is_active",
)


def _error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


def _serialize(keyword: Keyword) -> dict:
    return {
        "id": keyword["id"],
        "keyword": keyword["keyword"],
        "category": keyword["category"],
        "weight": keyword["weight"],
        "match_type": keyword["match_type"],
        "is_mandatory": keyword["is_mandatory"],
        "is_active": keyword["is_active"],
    }


@router.get("")
async def get_keywords() -> JSONResponse:
    keywords = memory_store.get_all_keywords()
    data = [_serialize(item) for item in keywords]
    return JSONResponse(
        status_code=200,
        content=success_response(data, "Keywords retrieved"),
    )


@router.post("")
async def create_keyword(payload: KeywordCreateRequest) -> JSONResponse:
    raw_data = payload.model_dump()

    try:
        result = validate_keyword(raw_data)
        cleaned = (
            result["data"] if isinstance(result, dict) and "data" in result else result
        )
    except (KeywordValidationError, ValueError) as exc:
        return _error(422, str(exc) or "Invalid keyword data", "VALIDATION_ERROR")

    keyword: Keyword = {
        "id": str(uuid.uuid4()),
        "keyword": cleaned["keyword"],
        "category": cleaned["category"],
        "weight": float(cleaned["weight"]),
        "match_type": cleaned["match_type"],
        "is_mandatory": bool(cleaned["is_mandatory"]),
        "is_active": bool(cleaned["is_active"]),
    }

    saved = memory_store.add_keyword(keyword)

    return JSONResponse(
        status_code=201,
        content=success_response(_serialize(saved), "Keyword created"),
    )


@router.put("/{keyword_id}")
async def update_keyword(
    keyword_id: str, payload: KeywordUpdateRequest
) -> JSONResponse:
    existing = memory_store.get_keyword(keyword_id)
    if existing is None:
        return _error(404, "Keyword not found", "KEYWORD_NOT_FOUND")

    merged: dict = {field: existing[field] for field in KEYWORD_FIELDS}
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field in KEYWORD_FIELDS:
        if field in changes:
            merged[field] = changes[field]

    try:
        result = validate_keyword(merged)
        cleaned = (
            result["data"] if isinstance(result, dict) and "data" in result else result
        )
    except (KeywordValidationError, ValueError) as exc:
        return _error(422, str(exc) or "Invalid keyword data", "VALIDATION_ERROR")

    update_data = {
        "keyword": cleaned["keyword"],
        "category": cleaned["category"],
        "weight": float(cleaned["weight"]),
        "match_type": cleaned["match_type"],
        "is_mandatory": bool(cleaned["is_mandatory"]),
        "is_active": bool(cleaned["is_active"]),
    }

    updated = memory_store.update_keyword(keyword_id, update_data)
    if updated is None:
        return _error(404, "Keyword not found", "KEYWORD_NOT_FOUND")

    return JSONResponse(
        status_code=200,
        content=success_response(_serialize(updated), "Keyword updated"),
    )


@router.delete("/{keyword_id}")
async def delete_keyword(keyword_id: str) -> JSONResponse:
    existing = memory_store.get_keyword(keyword_id)
    if existing is None:
        return _error(404, "Keyword not found", "KEYWORD_NOT_FOUND")

    deleted = memory_store.delete_keyword(keyword_id)
    if not deleted:
        return _error(404, "Keyword not found", "KEYWORD_NOT_FOUND")

    return JSONResponse(
        status_code=200,
        content=success_response({"deleted": True}, "Keyword deleted"),
    )
