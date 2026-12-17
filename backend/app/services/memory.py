"""Customer fact extraction and long-term memory storage (Supabase)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from google.genai import types

from ..clients import get_gemini, get_supabase
from ..config import get_settings
from ..exceptions import ConflictStateError, NotFoundError, UpstreamError
from ..schemas import Fact

logger = logging.getLogger(__name__)

EXTRACT_INSTRUCTION = """
You are a customer fact extraction system.

Your task is to extract facts about the customer from a single message.

RULES:
1. Extract only facts the customer explicitly states about themselves or their company.
2. Ignore questions, greetings, and one-off requests or instructions—unless they state an ongoing user preference (such as a preferred reply style or format), which counts as a fact.
3. Do not infer, assume, or invent facts.
4. Use only the predefined keys below. Never create new keys.
5. The evidence_quote must be copied word for word from the original message.
6. Every extracted fact must have direct supporting evidence.
7. If no qualifying facts are found, return an empty list.
8. Do not extract facts about other people.

ALLOWED KEYS:
- company
- plan
- team_size
- reply_style
- language
- timezone

ALLOWED CATEGORIES:
- account
- preference

OUTPUT FORMAT:
Return valid JSON only, without Markdown or explanations.

Example:
[
    {
        "key": "company",
        "value": "Example Company",
        "evidence_quote": "I work at Example Company.",
        "category": "account",
        "statement": "The customer works at Example Company."
    }
]

If no facts are found, return:
[]

IMPORTANT:
- Always use the exact allowed key names.
- Never invent or rename keys.
- Never paraphrase evidence_quote.
- Preserve the original meaning of extracted values.
""".strip()


def extract_facts(message: str) -> list[Fact]:
    """Ask Gemini to extract customer facts from a single message."""
    settings = get_settings()
    try:
        response = get_gemini().models.generate_content(
            model=settings.extract_model,
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=EXTRACT_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=list[Fact],
            ),
        )
    except Exception as exc:  # google-genai raises several transport/API errors
        raise UpstreamError("Fact extraction is temporarily unavailable.") from exc

    parsed = response.parsed or []
    return list(parsed)


def load_memories(customer_id: int) -> list[dict]:
    """Return active memories for a customer, oldest first."""
    try:
        response = (
            get_supabase()
            .table("memories")
            .select("*")
            .eq("status", "active")
            .eq("customer_id", customer_id)
            .order("created_at")
            .execute()
        )
    except Exception as exc:
        logger.exception("Failed to load memories")
        raise UpstreamError("Could not load customer memories.") from exc
    return response.data or []


def load_pending_memories(customer_id: int) -> list[dict]:
    """Return memories awaiting confirmation for a customer, oldest first."""
    try:
        response = (
            get_supabase()
            .table("memories")
            .select("*")
            .eq("status", "pending")
            .eq("customer_id", customer_id)
            .order("id")
            .execute()
        )
    except Exception as exc:
        logger.exception("Failed to load pending memories")
        raise UpstreamError("Could not load pending customer memories.") from exc
    return response.data or []


def count_pending_memories(customer_id: int) -> int:
    try:
        response = (
            get_supabase()
            .table("memories")
            .select("id")
            .eq("status", "pending")
            .eq("customer_id", customer_id)
            .execute()
        )
    except Exception as exc:
        logger.exception("Failed to count pending memories")
        raise UpstreamError("Could not check pending memory changes.") from exc
    return len(response.data or [])


def get_pending_conflicts(customer_id: int) -> list[dict]:
    """Build conflict descriptions for every pending memory of a customer."""
    try:
        supabase = get_supabase()
        pending = (
            supabase.table("memories")
            .select("*")
            .eq("customer_id", customer_id)
            .eq("status", "pending")
            .order("id")
            .execute()
            .data
            or []
        )
        conflicts: list[dict] = []
        for memory in pending:
            active_rows = (
                supabase.table("memories")
                .select("id,value")
                .eq("customer_id", customer_id)
                .eq("key", memory["key"])
                .eq("status", "active")
                .neq("id", memory["id"])
                .order("last_confirmed_at", desc=True)
                .limit(1)
                .execute()
                .data
                or []
            )
            old = active_rows[0] if active_rows else None
            conflicts.append(
                {
                    "memory_id": memory["id"],
                    "old_memory_id": old["id"] if old else None,
                    "category": memory["category"],
                    "key": memory["key"],
                    "existing_value": old["value"] if old else "—",
                    "new_value": memory["value"],
                    "statement": memory["statement"],
                    "evidence_quote": memory.get("evidence_quote"),
                }
            )
        return conflicts
    except Exception as exc:
        logger.exception("Failed to build pending conflicts")
        raise UpstreamError("Could not load pending confirmations.") from exc


def save_facts(customer_id: int, message_id: int, facts: list[Fact]) -> list[dict]:
    """Persist facts; return conflicts that need customer confirmation."""
    if not facts:
        return []

    settings = get_settings()
    supabase = get_supabase()
    now = datetime.now(timezone.utc).isoformat()
    rows: list[dict] = []
    conflicts: list[dict] = []

    try:
        for fact in facts:
            res = (
                supabase.table("memories")
                .select("id,value")
                .eq("customer_id", customer_id)
                .eq("key", fact.key)
                .eq("status", "active")
                .order("last_confirmed_at", desc=True)
                .limit(1)
                .execute()
            )

            if not res.data:
                rows.append(
                    {
                        "customer_id": customer_id,
                        "source_message_id": message_id,
                        "category": fact.category,
                        "key": fact.key,
                        "value": fact.value,
                        "statement": fact.statement,
                        "evidence_quote": fact.evidence_quote,
                        "confidence": settings.chat_confidence,
                    }
                )
                continue

            active = res.data[0]
            if active["value"].strip().lower() == fact.value.strip().lower():
                supabase.table("memories").update({"last_confirmed_at": now}).eq(
                    "id", active["id"]
                ).execute()
                continue

            new_res = (
                supabase.table("memories")
                .insert(
                    {
                        "customer_id": customer_id,
                        "source_message_id": message_id,
                        "category": fact.category,
                        "key": fact.key,
                        "value": fact.value,
                        "statement": fact.statement,
                        "evidence_quote": fact.evidence_quote,
                        "status": "pending",
                        "confidence": settings.chat_confidence,
                    }
                )
                .execute()
            )
            new_row = new_res.data[0]
            conflicts.append(
                {
                    "memory_id": new_row["id"],
                    "old_id": active["id"],
                    "category": fact.category,
                    "key": fact.key,
                    "existing_value": active["value"],
                    "new_value": fact.value,
                }
            )

        if rows:
            supabase.table("memories").insert(rows).execute()
    except Exception as exc:
        logger.exception("Failed to save memories")
        raise UpstreamError("Could not save customer memories.") from exc

    return conflicts


ACCOUNT_KEYS = {"company", "plan", "team_size"}


def _category_for_key(key: str) -> str:
    return "account" if key in ACCOUNT_KEYS else "preference"


def _statement_for_key(key: str, value: str) -> str:
    statements = {
        "company": f"The customer's company is {value}.",
        "plan": f"The customer is on the {value} plan.",
        "team_size": f"The customer's team size is {value}.",
        "reply_style": f"The customer prefers {value} replies.",
        "language": f"The customer prefers replies in {value}.",
        "timezone": f"The customer's timezone is {value}.",
    }
    return statements.get(key, f"The customer's {key.replace('_', ' ')} is {value}.")


def _ensure_no_pending(customer_id: int) -> None:
    if count_pending_memories(customer_id) > 0:
        raise ConflictStateError(
            "Confirm or reject the pending memory change before editing saved memories."
        )


def add_manual_memory(customer_id: int, key: str, value: str) -> None:
    """Create a manually entered memory, updating the active value for that key."""
    _ensure_no_pending(customer_id)
    supabase = get_supabase()
    now = datetime.now(timezone.utc).isoformat()
    clean = value.strip()
    statement = _statement_for_key(key, clean)
    try:
        existing = (
            supabase.table("memories")
            .select("id")
            .eq("customer_id", customer_id)
            .eq("key", key)
            .eq("status", "active")
            .order("last_confirmed_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        if existing:
            supabase.table("memories").update(
                {
                    "category": _category_for_key(key),
                    "value": clean,
                    "statement": statement,
                    "evidence_quote": None,
                    "last_confirmed_at": now,
                }
            ).eq("id", existing[0]["id"]).execute()
        else:
            supabase.table("memories").insert(
                {
                    "customer_id": customer_id,
                    "category": _category_for_key(key),
                    "key": key,
                    "value": clean,
                    "statement": statement,
                    "evidence_quote": None,
                    "confidence": 1.0,
                    "status": "active",
                    "last_confirmed_at": now,
                }
            ).execute()
    except ConflictStateError:
        raise
    except Exception as exc:
        logger.exception("Failed to add manual memory")
        raise UpstreamError("Could not save the memory.") from exc


def update_manual_memory(customer_id: int, memory_id: int, value: str) -> None:
    """Edit the value of an active memory."""
    _ensure_no_pending(customer_id)
    supabase = get_supabase()
    clean = value.strip()
    now = datetime.now(timezone.utc).isoformat()
    try:
        rows = (
            supabase.table("memories")
            .select("id,key,status")
            .eq("id", memory_id)
            .eq("customer_id", customer_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows or rows[0].get("status") != "active":
            raise NotFoundError("Memory not found.")
        memory = rows[0]
        supabase.table("memories").update(
            {
                "value": clean,
                "statement": _statement_for_key(memory["key"], clean),
                "evidence_quote": None,
                "last_confirmed_at": now,
            }
        ).eq("id", memory_id).execute()
    except (NotFoundError, ConflictStateError):
        raise
    except Exception as exc:
        logger.exception("Failed to update memory")
        raise UpstreamError("Could not update the memory.") from exc


def delete_memory(customer_id: int, memory_id: int) -> None:
    """Delete an active memory and clear any superseded references to it."""
    _ensure_no_pending(customer_id)
    supabase = get_supabase()
    try:
        rows = (
            supabase.table("memories")
            .select("id,status")
            .eq("id", memory_id)
            .eq("customer_id", customer_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows or rows[0].get("status") != "active":
            raise NotFoundError("Memory not found.")
        try:
            supabase.table("memories").update({"superseded_by": None}).eq(
                "superseded_by", memory_id
            ).eq("customer_id", customer_id).execute()
        except Exception:
            logger.warning("Could not clear superseded_by references", exc_info=True)
        supabase.table("memories").delete().eq("id", memory_id).eq(
            "customer_id", customer_id
        ).execute()
    except (NotFoundError, ConflictStateError):
        raise
    except Exception as exc:
        logger.exception("Failed to delete memory")
        raise UpstreamError("Could not delete the memory.") from exc


def resolve_conflict(customer_id: int, memory_id: int, accepted: bool) -> dict:
    """Activate/supersede (accepted) or reject (declined) a pending memory."""
    supabase = get_supabase()
    try:
        pending_rows = (
            supabase.table("memories")
            .select("*")
            .eq("id", memory_id)
            .eq("customer_id", customer_id)
            .eq("status", "pending")
            .limit(1)
            .execute()
            .data
            or []
        )
        if not pending_rows:
            raise ConflictStateError(
                "That memory change is no longer pending. Refresh the desk."
            )
        new_memory = pending_rows[0]

        old_rows = (
            supabase.table("memories")
            .select("id,value")
            .eq("customer_id", customer_id)
            .eq("key", new_memory["key"])
            .eq("status", "active")
            .neq("id", memory_id)
            .order("last_confirmed_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        old_memory = old_rows[0] if old_rows else None
        now = datetime.now(timezone.utc).isoformat()

        if accepted:
            supabase.table("memories").update(
                {"status": "active", "last_confirmed_at": now}
            ).eq("id", memory_id).execute()
            if old_memory:
                supabase.table("memories").update(
                    {"status": "superseded", "superseded_by": memory_id}
                ).eq("id", old_memory["id"]).execute()
        else:
            supabase.table("memories").update({"status": "rejected"}).eq(
                "id", memory_id
            ).execute()

        return {
            "key": new_memory["key"],
            "category": new_memory["category"],
            "new_value": new_memory["value"],
            "old_value": old_memory["value"] if old_memory else None,
            "accepted": accepted,
        }
    except ConflictStateError:
        raise
    except Exception as exc:
        logger.exception("Failed to resolve memory conflict")
        raise UpstreamError("Could not update customer memory.") from exc
