from __future__ import annotations

from fastapi import APIRouter

from app.api.candidate_routes import router as candidate_router
from app.api.export_routes import router as export_router
from app.api.keyword_routes import router as keyword_router
from app.api.screening_routes import router as screening_router
from app.api.upload_routes import router as upload_router

router = APIRouter()

router.include_router(upload_router)
router.include_router(keyword_router)
router.include_router(screening_router)
router.include_router(candidate_router)
router.include_router(export_router)
