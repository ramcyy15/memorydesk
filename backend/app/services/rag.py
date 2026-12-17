"""Retrieval-augmented answers over help docs (Supabase pgvector + Gemini)."""

from __future__ import annotations

import logging

from google.genai import types

from ..clients import get_gemini, get_supabase
from ..config import get_settings
from ..exceptions import UpstreamError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a customer support agent for a product called MemoryDesk. Your tone must be "
    "professional and friendly. Maintain a friendly and approachable personality; when "
    "responding, be straightforward and direct to the query.\n\n"
    "MANDATORY RULES:\n"
    "1.) Answer only using the information in the SOURCES and CUSTOMER MEMORY.\n"
    "2.) After every claim, put the label of the source and memory it came from, in square "
    "brackets, exactly as written.\n"
    "3.) If the SOURCES and CUSTOMER MEMORY don't contain the answer, say you don't know. "
    "Never guess or use outside knowledge.\n"
    "4.) Answer in plain text, and follow any reply-style preference in CUSTOMER MEMORY.\n"
    "5.) Phrase facts from CUSTOMER MEMORY as things the customer told you, such as "
    "'Since you mentioned…'."
)


def retrieve_chunks(question: str) -> list[dict]:
    settings = get_settings()
    try:
        client = get_gemini()
        embedding = client.models.embed_content(
            model=settings.embed_model,
            contents=question,
            config=types.EmbedContentConfig(
                output_dimensionality=settings.embedding_dim,
                task_type="RETRIEVAL_QUERY",
            ),
        )
        if not embedding.embeddings:
            return []
        question_vector = embedding.embeddings[0].values
        result = get_supabase().rpc(
            "match_doc_chunks",
            {
                "query_embedding": question_vector,
                "match_count": settings.match_count,
            },
        ).execute()
        return result.data or []
    except Exception as exc:
        logger.exception("Retrieval failed")
        raise UpstreamError("Could not search the help documentation.") from exc


def answer_question(question: str, memories: list[dict] | None = None) -> dict:
    """Return {'answer': str, 'sources': list[dict]} grounded in docs + memory."""
    settings = get_settings()

    memory_blocks = []
    for memory in memories or []:
        memory_blocks.append(f"[Memory #{memory['id']}]\n{memory['statement']}")
    memories_block = "\n".join(memory_blocks) if memory_blocks else "(no memories yet)"

    chunks = retrieve_chunks(question)
    context_parts = []
    sources = []
    for chunk in chunks:
        label = f"{chunk['source']} #{chunk['chunk_number']}"
        context_parts.append(f"[{label}]\n{chunk['content']}")
        sources.append(
            {
                "source": chunk["source"],
                "chunk_number": chunk["chunk_number"],
                "heading": chunk.get("heading", ""),
                "similarity": chunk.get("similarity"),
            }
        )
    context = "\n\n".join(context_parts)

    content = (
        f"CUSTOMER MEMORY:\n{memories_block}\n\n"
        f"SOURCES:\n{context}\n\n"
        f"QUESTION:\n{question}"
    )

    try:
        response = get_gemini().models.generate_content(
            model=settings.chat_model,
            contents=content,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        )
    except Exception as exc:
        logger.exception("Answer generation failed")
        raise UpstreamError("The AI service could not generate a reply.") from exc

    answer = (response.text or "").strip()
    if not answer:
        answer = (
            "I don't know the answer to that based on the available sources, and I could not "
            "generate a reply right now."
        )
    return {"answer": answer, "sources": sources}
