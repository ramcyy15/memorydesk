"""Lazily created third-party clients (Gemini + Supabase)."""

from __future__ import annotations

from functools import lru_cache

from google import genai
from supabase import Client, create_client

from .config import get_settings


@lru_cache
def get_gemini() -> genai.Client:
    settings = get_settings()
    return genai.Client(api_key=settings.gemini_api_key)


@lru_cache
def get_supabase() -> Client:
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_secret_key)
