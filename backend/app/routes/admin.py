from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from ..config import get_settings
from ..schemas import IngestResponse
from ..services.ingest import ingest_documents

router = APIRouter(tags=["admin"])


@router.post("/api/admin/ingest", response_model=IngestResponse)
def post_ingest(
    x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> IngestResponse:
    """Re-embed and upsert help docs. Protected by the ADMIN_API_KEY secret."""
    configured_key = get_settings().admin_api_key
    if not configured_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ADMIN_API_KEY is not configured on the server.",
        )
    if not x_admin_key or not hmac.compare_digest(x_admin_key, configured_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin key.",
        )
    result = ingest_documents()
    return IngestResponse(**result)
