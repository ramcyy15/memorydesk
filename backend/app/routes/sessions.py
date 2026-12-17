from __future__ import annotations

from fastapi import APIRouter

from ..schemas import SessionCreate, SnapshotOut
from ..services.desk import create_session, get_snapshot

router = APIRouter(tags=["sessions"])


@router.post("/api/sessions", response_model=SnapshotOut)
def post_session(payload: SessionCreate) -> SnapshotOut:
    """Find or create a customer by email and open a fresh conversation."""
    return create_session(str(payload.email), payload.name)


@router.get("/api/conversations/{conversation_id}", response_model=SnapshotOut)
def get_conversation(conversation_id: int) -> SnapshotOut:
    return get_snapshot(conversation_id)
