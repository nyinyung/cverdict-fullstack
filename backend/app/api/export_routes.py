from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response

from app.services.export_service import export_candidates_csv
from app.storage import memory_store
from app.utils.response import error_response

router = APIRouter(prefix="/api/export", tags=["Export"])


def _error(status_code: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_response(message, code),
    )


@router.get("/csv")
async def export_csv() -> Response:
    try:
        candidates = list(memory_store.get_all_candidate_results())
        candidates.sort(key=lambda r: r.get("ranking_position", 0))

        csv_bytes = export_candidates_csv(candidates)
    except Exception:
        return _error(
            500,
            "Failed to export ranking to CSV",
            "INTERNAL_SERVER_ERROR",
        )

    return Response(
        content=csv_bytes,
        status_code=200,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="cvredict-ranking.csv"',
        },
    )
