from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router as api_router
from app.utils.exceptions import (
    CandidateNotFoundError,
    FileValidationError,
    KeywordValidationError,
    ScreeningError,
    TextExtractionError,
)
from app.utils.response import error_response, success_response

logger = logging.getLogger("cvredict")

ALLOWED_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

HTTP_STATUS_CODE_MAP: dict[int, str] = {
    400: "VALIDATION_ERROR",
    404: "CANDIDATE_NOT_FOUND",
    405: "VALIDATION_ERROR",
    413: "FILE_TOO_LARGE",
    415: "UNSUPPORTED_FILE_TYPE",
    422: "VALIDATION_ERROR",
    500: "INTERNAL_SERVER_ERROR",
}


def _json_error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


def create_app() -> FastAPI:
    application = FastAPI(
        title="CVREDICT API",
        description="CV Scanner & Candidate Ranking System (local, deterministic, in-memory).",
        version="1.0.0",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    application.include_router(api_router)

    @application.get("/api/health", tags=["Health"])
    async def health_check() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content=success_response(
                {"status": "healthy"},
                "Backend is running",
            ),
        )

    @application.exception_handler(FileValidationError)
    async def file_validation_error_handler(
        request: Request, exc: FileValidationError
    ) -> JSONResponse:
        message = str(exc) or "File validation failed"
        lowered = message.lower()
        if "size" in lowered or "large" in lowered or "10 mb" in lowered:
            return _json_error(413, message, "FILE_TOO_LARGE")
        if (
            "unsupported" in lowered
            or "extension" in lowered
            or "format" in lowered
            or "type" in lowered
        ):
            return _json_error(415, message, "UNSUPPORTED_FILE_TYPE")
        return _json_error(422, message, "VALIDATION_ERROR")

    @application.exception_handler(TextExtractionError)
    async def text_extraction_error_handler(
        request: Request, exc: TextExtractionError
    ) -> JSONResponse:
        return _json_error(
            422,
            str(exc) or "Failed to extract text from file",
            "TEXT_EXTRACTION_FAILED",
        )

    @application.exception_handler(KeywordValidationError)
    async def keyword_validation_error_handler(
        request: Request, exc: KeywordValidationError
    ) -> JSONResponse:
        return _json_error(
            422,
            str(exc) or "Invalid keyword data",
            "VALIDATION_ERROR",
        )

    @application.exception_handler(CandidateNotFoundError)
    async def candidate_not_found_error_handler(
        request: Request, exc: CandidateNotFoundError
    ) -> JSONResponse:
        return _json_error(
            404,
            str(exc) or "Candidate not found",
            "CANDIDATE_NOT_FOUND",
        )

    @application.exception_handler(ScreeningError)
    async def screening_error_handler(
        request: Request, exc: ScreeningError
    ) -> JSONResponse:
        return _json_error(
            400,
            str(exc) or "Screening failed",
            "SCREENING_FAILED",
        )

    @application.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details: list[str] = []
        for error in exc.errors():
            location = ".".join(
                str(part) for part in error.get("loc", ()) if part != "body"
            )
            reason = error.get("msg", "Invalid value")
            details.append(f"{location}: {reason}" if location else str(reason))
        message = "; ".join(details) if details else "Validation failed"
        return _json_error(422, message, "VALIDATION_ERROR")

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = HTTP_STATUS_CODE_MAP.get(exc.status_code, "INTERNAL_SERVER_ERROR")
        message = str(exc.detail) if exc.detail else "Request failed"
        return _json_error(exc.status_code, message, code)

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled exception during request: %s", request.url.path)
        return _json_error(
            500,
            "Internal server error",
            "INTERNAL_SERVER_ERROR",
        )

    return application


app: FastAPI = create_app()
