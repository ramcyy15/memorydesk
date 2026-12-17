"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _csv(value: str | None, default: str = "") -> tuple[str, ...]:
    raw = (value if value is not None else "").strip()
    if not raw:
        raw = default.strip()
    if not raw:
        return ()
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _int(value: str | None, default: int) -> int:
    try:
        return int((value or "").strip())
    except ValueError:
        return default


def _float(value: str | None, default: float) -> float:
    try:
        return float((value or "").strip())
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    supabase_url: str
    supabase_secret_key: str
    chat_model: str
    extract_model: str
    embed_model: str
    embedding_dim: int
    match_count: int
    chat_confidence: float
    cors_origins: tuple[str, ...]
    cors_origin_regex: str | None
    admin_api_key: str | None
    rate_limit_per_minute: int
    docs_dir: Path

    def missing_required(self) -> list[str]:
        required = {
            "GEMINI_API_KEY": self.gemini_api_key,
            "SUPABASE_URL": self.supabase_url,
            "SUPABASE_SECRET_KEY": self.supabase_secret_key,
        }
        return [name for name, value in required.items() if not value]


@lru_cache
def get_settings() -> Settings:
    origins = _csv(os.getenv("CORS_ORIGINS"), "http://localhost:3000")
    regex = (os.getenv("CORS_ORIGIN_REGEX") or "").strip() or None
    admin_key = (os.getenv("ADMIN_API_KEY") or "").strip() or None
    docs_dir_env = (os.getenv("DOCS_DIR") or "").strip()
    docs_dir = Path(docs_dir_env) if docs_dir_env else BACKEND_DIR / "docs"

    return Settings(
        gemini_api_key=(os.getenv("GEMINI_API_KEY") or "").strip(),
        supabase_url=(os.getenv("SUPABASE_URL") or "").strip(),
        supabase_secret_key=(os.getenv("SUPABASE_SECRET_KEY") or "").strip(),
        chat_model=(os.getenv("GEMINI_CHAT_MODEL") or "gemini-3.5-flash").strip(),
        extract_model=(os.getenv("GEMINI_EXTRACT_MODEL") or "gemini-3.5-flash-lite").strip(),
        embed_model=(os.getenv("GEMINI_EMBED_MODEL") or "gemini-embedding-001").strip(),
        embedding_dim=_int(os.getenv("EMBEDDING_DIM"), 768),
        match_count=_int(os.getenv("MATCH_COUNT"), 3),
        chat_confidence=_float(os.getenv("CHAT_CONFIDENCE"), 0.7),
        cors_origins=origins,
        cors_origin_regex=regex,
        admin_api_key=admin_key,
        rate_limit_per_minute=_int(os.getenv("RATE_LIMIT_PER_MINUTE"), 40),
        docs_dir=docs_dir,
    )
