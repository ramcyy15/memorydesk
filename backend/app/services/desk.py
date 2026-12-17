"""Conversation orchestration: sessions, messages, conflicts, answers."""

from __future__ import annotations

import logging

from ..clients import get_supabase
from ..exceptions import ConflictStateError, NotFoundError, UpstreamError
from ..schemas import (
    ConflictOut,
    ConversationOut,
    CustomerOut,
    MemoryOut,
    MessageOut,
    SnapshotOut,
    SourceRef,
)
from .memory import (
    add_manual_memory,
    count_pending_memories,
    delete_memory as delete_saved_memory,
    extract_facts,
    get_pending_conflicts,
    load_memories,
    load_pending_memories,
    resolve_conflict as resolve_memory_conflict,
    save_facts,
    update_manual_memory,
)
from .rag import answer_question

logger = logging.getLogger(__name__)


def _get_customer(customer_id: int) -> dict:
    rows = (
        get_supabase()
        .table("customers")
        .select("id,email,name,created_at")
        .eq("id", customer_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise NotFoundError("Customer not found.")
    return rows[0]


def _get_conversation(conversation_id: int) -> dict:
    try:
        rows = (
            get_supabase()
            .table("conversations")
            .select("*")
            .eq("id", conversation_id)
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception as exc:
        logger.exception("Failed to load conversation")
        raise UpstreamError("Could not load the conversation.") from exc
    if not rows:
        raise NotFoundError("Conversation not found.")
    return rows[0]


def _get_message(message_id: int) -> dict | None:
    rows = (
        get_supabase()
        .table("messages")
        .select("*")
        .eq("id", message_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else None


def _snapshot(conversation_id: int, notice: str | None = None) -> SnapshotOut:
    conversation = _get_conversation(conversation_id)
    try:
        supabase = get_supabase()
        customer = _get_customer(conversation["customer_id"])
        message_rows = (
            supabase.table("messages")
            .select(
                "id,conversation_id,role,content,created_at,sources"
            )
            .eq("conversation_id", conversation_id)
            .order("id")
            .execute()
            .data
            or []
        )
        memories = load_memories(conversation["customer_id"])
        pending_memories = load_pending_memories(conversation["customer_id"])
        conflicts = get_pending_conflicts(conversation["customer_id"])
    except (NotFoundError, UpstreamError):
        raise
    except Exception as exc:
        logger.exception("Failed to build conversation snapshot")
        raise UpstreamError("Could not load the conversation.") from exc

    messages: list[MessageOut] = []
    for row in message_rows:
        raw_sources = row.get("sources")
        parsed_sources = None
        if isinstance(raw_sources, list):
            parsed_sources = [SourceRef.model_validate(item) for item in raw_sources]
        messages.append(
            MessageOut(
                id=row["id"],
                conversation_id=row["conversation_id"],
                role=row["role"],
                content=row["content"],
                created_at=row.get("created_at"),
                sources=parsed_sources,
            )
        )

    return SnapshotOut(
        customer=CustomerOut.model_validate(customer),
        conversation=ConversationOut.model_validate(conversation),
        messages=messages,
        memories=[MemoryOut.model_validate(memory) for memory in memories],
        pending_memories=[
            MemoryOut.model_validate(memory) for memory in pending_memories
        ],
        pending_conflicts=[ConflictOut.model_validate(item) for item in conflicts],
        notice=notice,
    )


def ensure_customer(email: str, name: str | None) -> dict:
    supabase = get_supabase()
    normalized_email = email.strip().lower()
    clean_name = name.strip() if name and name.strip() else None
    try:
        rows = (
            supabase.table("customers")
            .select("id,email,name,created_at")
            .eq("email", normalized_email)
            .limit(1)
            .execute()
            .data
            or []
        )
        if rows:
            customer = rows[0]
            if clean_name and not customer.get("name"):
                updated = (
                    supabase.table("customers")
                    .update({"name": clean_name})
                    .eq("id", customer["id"])
                    .execute()
                )
                if updated.data:
                    customer = updated.data[0]
            return customer

        created = (
            supabase.table("customers")
            .insert({"email": normalized_email, "name": clean_name})
            .execute()
        )
        return created.data[0]
    except Exception as exc:
        # A concurrent request may have created the same email (unique constraint).
        try:
            rows = (
                supabase.table("customers")
                .select("id,email,name,created_at")
                .eq("email", normalized_email)
                .limit(1)
                .execute()
                .data
                or []
            )
            if rows:
                return rows[0]
        except Exception:
            pass
        logger.exception("Failed to ensure customer")
        raise UpstreamError("Could not create or load the customer.") from exc


def create_session(email: str, name: str | None) -> SnapshotOut:
    customer = ensure_customer(email, name)
    try:
        created = (
            get_supabase()
            .table("conversations")
            .insert({"customer_id": customer["id"]})
            .execute()
        )
        conversation_id = created.data[0]["id"]
    except Exception as exc:
        logger.exception("Failed to create conversation")
        raise UpstreamError("Could not start a new conversation.") from exc
    return _snapshot(conversation_id)


def get_snapshot(conversation_id: int) -> SnapshotOut:
    return _snapshot(conversation_id)


def _try_answer(conversation: dict, trigger_message: dict) -> str | None:
    """Generate + persist the agent reply. Returns a user-facing notice on failure."""
    supabase = get_supabase()
    conversation_id = conversation["id"]
    try:
        memories = load_memories(conversation["customer_id"])
        result = answer_question(trigger_message["content"], memories)
        supabase.table("messages").insert(
            {
                "conversation_id": conversation_id,
                "role": "agent",
                "content": result["answer"],
                "sources": result["sources"],
            }
        ).execute()
        supabase.table("conversations").update(
            {"pending_turn_message_id": None}
        ).eq("id", conversation_id).execute()
        return None
    except Exception:
        logger.exception("Failed to answer conversation %s", conversation_id)
        return (
            "Your message was saved, but the reply could not be generated. "
            "Press Retry to ask again."
        )


def post_customer_message(conversation_id: int, content: str) -> SnapshotOut:
    supabase = get_supabase()
    conversation = _get_conversation(conversation_id)
    customer_id = conversation["customer_id"]

    if count_pending_memories(customer_id) > 0:
        raise ConflictStateError(
            "Confirm or reject the pending memory change before sending a new message."
        )

    try:
        saved = (
            supabase.table("messages")
            .insert(
                {
                    "conversation_id": conversation_id,
                    "role": "customer",
                    "content": content,
                }
            )
            .execute()
        )
        message = saved.data[0]
    except Exception as exc:
        logger.exception("Failed to save customer message")
        raise UpstreamError("Could not save your message.") from exc

    notices: list[str] = []
    try:
        facts = extract_facts(content)
    except Exception:
        logger.exception("Fact extraction failed; continuing without new facts")
        facts = []
        notices.append(
            "Could not analyze this message for new facts; the reply uses existing memory only."
        )

    conflicts: list[dict] = []
    if facts:
        try:
            conflicts = save_facts(customer_id, message["id"], facts)
        except Exception:
            logger.exception("Saving facts failed; continuing without new facts")
            notices.append("New facts could not be saved to memory, so memory may be stale.")

    try:
        supabase.table("conversations").update(
            {"pending_turn_message_id": message["id"]}
        ).eq("id", conversation_id).execute()
    except Exception as exc:
        logger.exception("Failed to mark pending turn")
        raise UpstreamError("Could not update the conversation state.") from exc

    if not conflicts:
        notice = _try_answer(conversation, message)
        if notice:
            notices.append(notice)

    return _snapshot(conversation_id, notice=" ".join(notices) or None)


def resolve_conflict_route(
    conversation_id: int, memory_id: int, accepted: bool
) -> SnapshotOut:
    supabase = get_supabase()
    conversation = _get_conversation(conversation_id)
    customer_id = conversation["customer_id"]
    outcome = resolve_memory_conflict(customer_id, memory_id, accepted)

    key = outcome["key"]
    new_value = outcome["new_value"]
    old_value = outcome["old_value"]
    if accepted:
        customer_text = f"Yes. Please update my {key} to {new_value}."
        agent_text = f"Updated your {key} to {new_value}."
        if old_value:
            agent_text += f" The previous value ({old_value}) was marked as superseded."
        if outcome.get("category") == "preference":
            agent_text += " I will follow the new preference in future replies."
    else:
        customer_text = f"No. Keep my {key} as {old_value or 'the previous value'}."
        agent_text = (
            f"Understood — keeping your {key} as {old_value or 'the previous value'}. "
            "The suggested change was rejected."
        )

    try:
        supabase.table("messages").insert(
            [
                {
                    "conversation_id": conversation_id,
                    "role": "customer",
                    "content": customer_text,
                },
                {
                    "conversation_id": conversation_id,
                    "role": "agent",
                    "content": agent_text,
                },
            ]
        ).execute()
    except Exception as exc:
        logger.exception("Failed to save confirmation messages")
        raise UpstreamError("Could not save the confirmation.") from exc

    notice = None
    if count_pending_memories(customer_id) == 0:
        trigger_id = conversation.get("pending_turn_message_id")
        if trigger_id:
            trigger = _get_message(trigger_id)
            if trigger:
                notice = _try_answer(conversation, trigger)
            else:
                supabase.table("conversations").update(
                    {"pending_turn_message_id": None}
                ).eq("id", conversation_id).execute()

    return _snapshot(conversation_id, notice=notice)


def add_memory_route(conversation_id: int, key: str, value: str) -> SnapshotOut:
    conversation = _get_conversation(conversation_id)
    add_manual_memory(conversation["customer_id"], key, value)
    return _snapshot(conversation_id)


def update_memory_route(
    conversation_id: int, memory_id: int, value: str
) -> SnapshotOut:
    conversation = _get_conversation(conversation_id)
    update_manual_memory(conversation["customer_id"], memory_id, value)
    return _snapshot(conversation_id)


def delete_memory_route(conversation_id: int, memory_id: int) -> SnapshotOut:
    conversation = _get_conversation(conversation_id)
    delete_saved_memory(conversation["customer_id"], memory_id)
    return _snapshot(conversation_id)


def retry_answer(conversation_id: int) -> SnapshotOut:
    conversation = _get_conversation(conversation_id)
    if count_pending_memories(conversation["customer_id"]) > 0:
        raise ConflictStateError(
            "Confirm or reject the pending memory change before requesting a reply."
        )
    trigger_id = conversation.get("pending_turn_message_id")
    if not trigger_id:
        return _snapshot(conversation_id)
    trigger = _get_message(trigger_id)
    if not trigger:
        get_supabase().table("conversations").update(
            {"pending_turn_message_id": None}
        ).eq("id", conversation_id).execute()
        return _snapshot(conversation_id)
    notice = _try_answer(conversation, trigger)
    return _snapshot(conversation_id, notice=notice)
