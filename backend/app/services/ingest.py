"""Split help docs into heading sections, embed them, and upsert to Supabase."""

from __future__ import annotations

import logging
from pathlib import Path

from google.genai import types

from ..clients import get_gemini, get_supabase
from ..config import get_settings
from ..exceptions import UpstreamError

logger = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 50


def chunk_documents(docs_dir: Path) -> list[dict]:
    """One chunk per `## section`, preserving file name + section number."""
    chunks: list[dict] = []
    if not docs_dir.exists():
        raise FileNotFoundError(f"Docs directory not found: {docs_dir}")

    for file_path in sorted(docs_dir.glob("**/*.md")):
        content = file_path.read_text(encoding="utf-8")
        raw_pieces = content.split("## ")
        chunk_counter = 1
        for piece in raw_pieces[1:]:
            lines = piece.splitlines()
            if not lines:
                continue
            heading = lines[0].strip()
            text = "\n".join(lines[1:]).strip()
            if not text:
                continue
            chunks.append(
                {
                    "source": file_path.name,
                    "chunk_number": chunk_counter,
                    "heading": heading,
                    "content": text,
                }
            )
            chunk_counter += 1
    return chunks


def ingest_documents() -> dict:
    """Re-embed every help doc chunk and upsert into `doc_chunks`."""
    settings = get_settings()
    chunks = chunk_documents(settings.docs_dir)
    if not chunks:
        return {"chunks": 0, "sources": []}

    texts = [[chunk["heading"], chunk["content"]] for chunk in chunks]
    vectors: list[list[float]] = []
    try:
        client = get_gemini()
        for start in range(0, len(texts), EMBED_BATCH_SIZE):
            batch = texts[start : start + EMBED_BATCH_SIZE]
            response = client.models.embed_content(
                model=settings.embed_model,
                contents=batch,
                config=types.EmbedContentConfig(
                    output_dimensionality=settings.embedding_dim,
                    task_type="RETRIEVAL_DOCUMENT",
                ),
            )
            if not response.embeddings or len(response.embeddings) != len(batch):
                raise UpstreamError("Embedding response was incomplete.")
            vectors.extend(list(embedding.values) for embedding in response.embeddings)
    except UpstreamError:
        raise
    except Exception as exc:
        logger.exception("Embedding failed during ingest")
        raise UpstreamError("Could not generate embeddings for the help docs.") from exc

    rows = []
    for chunk, vector in zip(chunks, vectors):
        rows.append(
            {
                "source": chunk["source"],
                "chunk_number": chunk["chunk_number"],
                "heading": chunk["heading"],
                "content": chunk["content"],
                "embedding": vector,
            }
        )

    try:
        get_supabase().table("doc_chunks").upsert(
            rows, on_conflict="source,chunk_number"
        ).execute()
    except Exception as exc:
        logger.exception("Upsert failed during ingest")
        raise UpstreamError("Could not save embedded help docs to Supabase.") from exc

    return {"chunks": len(rows), "sources": sorted({row["source"] for row in rows})}
