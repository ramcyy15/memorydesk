"""CLI: embed backend/docs/*.md into Supabase doc_chunks.

Usage (from backend/):  python scripts/ingest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.services.ingest import ingest_documents  # noqa: E402


def main() -> int:
    settings = get_settings()
    missing = settings.missing_required()
    if missing:
        print("Missing required env vars: " + ", ".join(missing))
        return 1
    result = ingest_documents()
    print(
        f"Embedded and upserted {result['chunks']} chunks from "
        f"{len(result['sources'])} files: {', '.join(result['sources'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
