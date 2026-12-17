from __future__ import annotations

from fastapi import APIRouter

from ..schemas import MemoryCreate, MemoryUpdate, SnapshotOut
from ..services.desk import (
    add_memory_route,
    delete_memory_route,
    update_memory_route,
)

router = APIRouter(tags=["memories"])


@router.post("/api/conversations/{conversation_id}/memories", response_model=SnapshotOut)
def post_memory(conversation_id: int, payload: MemoryCreate) -> SnapshotOut:
    """Add a memory manually, updating the active value for that key."""
    return add_memory_route(conversation_id, payload.key, payload.value)


@router.patch(
    "/api/conversations/{conversation_id}/memories/{memory_id}",
    response_model=SnapshotOut,
)
def patch_memory(
    conversation_id: int, memory_id: int, payload: MemoryUpdate
) -> SnapshotOut:
    """Edit the value of an active memory."""
    return update_memory_route(conversation_id, memory_id, payload.value)


@router.delete(
    "/api/conversations/{conversation_id}/memories/{memory_id}",
    response_model=SnapshotOut,
)
def remove_memory(conversation_id: int, memory_id: int) -> SnapshotOut:
    """Delete an active memory."""
    return delete_memory_route(conversation_id, memory_id)
