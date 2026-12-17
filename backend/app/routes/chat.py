from __future__ import annotations

from fastapi import APIRouter

from ..schemas import ConflictResolve, MessageCreate, SnapshotOut
from ..services.desk import (
    post_customer_message,
    resolve_conflict_route,
    retry_answer,
)

router = APIRouter(tags=["chat"])


@router.post(
    "/api/conversations/{conversation_id}/messages", response_model=SnapshotOut
)
def post_message(conversation_id: int, payload: MessageCreate) -> SnapshotOut:
    return post_customer_message(conversation_id, payload.content)


@router.post("/api/conversations/{conversation_id}/answer", response_model=SnapshotOut)
def post_answer(conversation_id: int) -> SnapshotOut:
    """Retry generating the pending reply after a transient failure."""
    return retry_answer(conversation_id)


@router.post("/api/conflicts/{memory_id}/resolve", response_model=SnapshotOut)
def post_resolve_conflict(memory_id: int, payload: ConflictResolve) -> SnapshotOut:
    return resolve_conflict_route(
        payload.conversation_id, memory_id, payload.accepted
    )
