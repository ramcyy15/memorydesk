from __future__ import annotations

import logging

from fastapi import APIRouter, Response, status

from ..clients import get_supabase
from ..schemas import HealthResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)
APP_VERSION = "1.0.0"


@router.get("/api/health", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    database = "ok"
    try:
        get_supabase().table("customers").select("id").limit(1).execute()
    except Exception:
        logger.exception("Health check database probe failed")
        database = "error"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        status="ok" if database == "ok" else "degraded",
        database=database,
        version=APP_VERSION,
    )
