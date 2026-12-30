from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.models.cv_model import CVFile
from app.services.file_service import extract_file_extension, validate_file
from app.services.ranking_engine import rank_candidates
from app.services.text_extractor import extract_text
from app.services.text_normalizer import normalize_text
from app.storage import memory_store
from app.utils.exceptions import FileValidationError, TextExtractionError
from app.utils.response import error_response, success_response

router = APIRouter(prefix="/api/upload", tags=["Upload"])

ERROR_STATUS_MAP: dict[str, int] = {
    "VALIDATION_ERROR": 422,
    "FILE_TOO_LARGE": 413,
    "UNSUPPORTED_FILE_TYPE": 415,
    "TEXT_EXTRACTION_FAILED": 422,
    "EMPTY_CV_TEXT": 422,
    "CANDIDATE_NOT_FOUND": 404,
    "INTERNAL_SERVER_ERROR": 500,
}


def _error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


def _normalized_allowed_extensions() -> set[str]:
    return {str(ext).lower().lstrip(".") for ext in ALLOWED_EXTENSIONS}


def _clean_extension(extension: str) -> str:
    return (extension or "").lower().lstrip(".")


def _failed_entry(filename: str, code: str, message: str) -> dict:
    return {
        "filename": filename,
        "error_code": code,
        "message": message,
    }


def _filename_exists(filename: str) -> bool:
    target = filename.strip().lower()
    return any(
        cv["filename"].strip().lower() == target for cv in memory_store.get_all_cvs()
    )


def _looks_like_ocr_error(error: Optional[str]) -> bool:
    return bool(error) and "ocr" in str(error).lower()


def _rerank_remaining_results() -> None:
    remaining = memory_store.get_all_candidate_results()
    if not remaining:
        return
    ranked = rank_candidates(remaining)
    for result in ranked:
        memory_store.save_candidate_result(result)


def _remove_candidate_artifacts(cv_id: str) -> None:
    results_to_remove = [
        result
        for result in memory_store.get_all_candidate_results()
        if result["cv_id"] == cv_id
    ]
    for result in results_to_remove:
        result_id = result["id"]
        match_ids = [
            match_id
            for match_id, match in memory_store.keyword_match_results.items()
            if match.get("candidate_result_id") == result_id
        ]
        for match_id in match_ids:
            memory_store.keyword_match_results.pop(match_id, None)
        memory_store.delete_candidate_result(result_id)

    if results_to_remove:
        _rerank_remaining_results()


async def _process_single_file(
    upload: UploadFile,
) -> tuple[Optional[dict], Optional[dict]]:
    """Process one uploaded file. Returns (uploaded_entry, failed_entry)."""
    filename = (upload.filename or "").strip()

    if not filename:
        return None, _failed_entry(
            "(unnamed)", "VALIDATION_ERROR", "Filename is missing"
        )

    try:
        file_bytes = await upload.read(MAX_FILE_SIZE + 1)
    except Exception:
        return None, _failed_entry(
            filename, "VALIDATION_ERROR", "Unable to read uploaded file"
        )
    finally:
        await upload.close()

    file_size = len(file_bytes)

    if file_size == 0:
        return None, _failed_entry(filename, "VALIDATION_ERROR", "File is empty")

    extension = _clean_extension(extract_file_extension(filename))

    try:
        validation = validate_file(filename, file_size)
    except FileValidationError as exc:
        validation = {"valid": False, "message": str(exc) or "File rejected"}

    if not validation.get("valid", False):
        if file_size > MAX_FILE_SIZE:
            code = "FILE_TOO_LARGE"
        elif extension not in _normalized_allowed_extensions():
            code = "UNSUPPORTED_FILE_TYPE"
        else:
            code = "VALIDATION_ERROR"
        return None, _failed_entry(
            filename, code, validation.get("message", "File rejected")
        )

    if _filename_exists(filename):
        return None, _failed_entry(
            filename,
            "VALIDATION_ERROR",
            "Duplicate filename detected in this session",
        )

    parse_status = "SUCCESS"
    extracted_text = ""

    try:
        extraction = extract_text(file_bytes, filename)
    except TextExtractionError as exc:
        return None, _failed_entry(
            filename,
            "TEXT_EXTRACTION_FAILED",
            str(exc) or "Failed to extract text from file",
        )
    except Exception:
        return None, _failed_entry(
            filename,
            "TEXT_EXTRACTION_FAILED",
            "Unexpected error while extracting text from file",
        )

    if not extraction.get("success", False):
        error_message = extraction.get("error")
        if extension == "pdf" and _looks_like_ocr_error(error_message):
            parse_status = "REQUIRES_OCR"
        else:
            return None, _failed_entry(
                filename,
                "TEXT_EXTRACTION_FAILED",
                error_message or "Failed to extract text from file",
            )
    else:
        raw_text = extraction.get("text") or ""
        if not raw_text.strip():
            if extension == "pdf":
                # Scanned PDF without an embedded text layer: OCR is out of MVP scope.
                parse_status = "REQUIRES_OCR"
            else:
                return None, _failed_entry(
                    filename,
                    "EMPTY_CV_TEXT",
                    "No readable text found in file",
                )
        else:
            extracted_text = normalize_text(raw_text)
            if not extracted_text.strip():
                return None, _failed_entry(
                    filename,
                    "EMPTY_CV_TEXT",
                    "No readable text found in file",
                )

    cv: CVFile = {
        "id": str(uuid.uuid4()),
        "filename": filename,
        "extension": extension,
        "file_size": file_size,
        "extracted_text": extracted_text,
        "upload_status": "SUCCESS",
        "parse_status": parse_status,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    saved = memory_store.add_cv(cv)

    return (
        {
            "id": saved["id"],
            "filename": saved["filename"],
            "upload_status": saved["upload_status"],
            "parse_status": saved["parse_status"],
        },
        None,
    )


@router.post("")
async def upload_cvs(files: list[UploadFile] = File(...)) -> JSONResponse:
    if not files:
        return _error(400, "No files were provided", "VALIDATION_ERROR")

    uploaded: list[dict] = []
    failed: list[dict] = []

    for upload in files:
        try:
            ok_entry, failed_entry = await _process_single_file(upload)
        except Exception:
            failed.append(
                _failed_entry(
                    (upload.filename or "(unnamed)"),
                    "INTERNAL_SERVER_ERROR",
                    "Unexpected error while processing file",
                )
            )
            continue

        if ok_entry is not None:
            uploaded.append(ok_entry)
        if failed_entry is not None:
            failed.append(failed_entry)

    if not uploaded and failed:
        first = failed[0]
        if len(failed) == 1:
            message = f"{first['filename']}: {first['message']}"
            code = first["error_code"]
        else:
            message = "All files failed: " + "; ".join(
                f"{item['filename']}: {item['message']}" for item in failed
            )
            codes = {item["error_code"] for item in failed}
            code = first["error_code"] if len(codes) == 1 else "VALIDATION_ERROR"
        return _error(ERROR_STATUS_MAP.get(code, 400), message, code)

    return JSONResponse(
        status_code=201,
        content=success_response(
            {"uploaded": uploaded, "failed": failed},
            "Upload completed",
        ),
    )


@router.get("")
async def list_uploaded_cvs() -> JSONResponse:
    cvs = sorted(
        memory_store.get_all_cvs(),
        key=lambda cv: cv.get("created_at", ""),
    )
    data = [
        {
            "id": cv["id"],
            "filename": cv["filename"],
            "extension": cv["extension"],
            "file_size": cv["file_size"],
            "upload_status": cv["upload_status"],
            "parse_status": cv["parse_status"],
            "created_at": cv["created_at"],
        }
        for cv in cvs
    ]
    return JSONResponse(
        status_code=200,
        content=success_response(data, "CV list retrieved"),
    )


@router.delete("/{cv_id}")
async def delete_uploaded_cv(cv_id: str) -> JSONResponse:
    cv = memory_store.get_cv(cv_id)
    if cv is None:
        return _error(404, "CV not found", "CANDIDATE_NOT_FOUND")

    _remove_candidate_artifacts(cv_id)

    deleted = memory_store.delete_cv(cv_id)
    if not deleted:
        return _error(404, "CV not found", "CANDIDATE_NOT_FOUND")

    return JSONResponse(
        status_code=200,
        content=success_response({"deleted": True}, "CV deleted"),
    )
