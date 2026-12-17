"""Pydantic models for API input/output and Gemini structured output."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

MemoryKey = Literal[
    "company", "plan", "team_size", "reply_style", "language", "timezone"
]


class Fact(BaseModel):
    category: Literal["account", "preference"]
    key: MemoryKey
    value: str
    statement: str
    evidence_quote: str


class SessionCreate(BaseModel):
    email: str = Field(max_length=254)
    name: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        # Allows reserved demo domains such as .test (unlike pydantic EmailStr).
        if not EMAIL_PATTERN.match(cleaned):
            raise ValueError("Enter a valid email address.")
        return cleaned

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: object) -> object:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value


class CustomerOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    email: str
    name: str | None = None
    created_at: datetime | None = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    customer_id: int
    started_at: datetime | None = None
    pending_turn_message_id: int | None = None


class SourceRef(BaseModel):
    source: str
    chunk_number: int
    heading: str = ""
    similarity: float | None = None


class MessageOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    conversation_id: int
    role: Literal["customer", "agent"]
    content: str
    created_at: datetime | None = None
    sources: list[SourceRef] | None = None


class MemoryOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    customer_id: int
    category: str
    key: str
    value: str
    statement: str
    evidence_quote: str | None = None
    confidence: float | None = None
    status: str
    superseded_by: int | None = None
    created_at: datetime | None = None
    last_confirmed_at: datetime | None = None


class ConflictOut(BaseModel):
    memory_id: int
    old_memory_id: int | None = None
    category: str
    key: str
    existing_value: str
    new_value: str
    statement: str
    evidence_quote: str | None = None


class SnapshotOut(BaseModel):
    customer: CustomerOut
    conversation: ConversationOut
    messages: list[MessageOut]
    memories: list[MemoryOut]
    pending_memories: list[MemoryOut] = Field(default_factory=list)
    pending_conflicts: list[ConflictOut]
    notice: str | None = None


class MemoryCreate(BaseModel):
    key: MemoryKey
    value: str = Field(min_length=1, max_length=200)

    @field_validator("value")
    @classmethod
    def strip_value(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Memory value cannot be empty.")
        return cleaned


class MemoryUpdate(BaseModel):
    value: str = Field(min_length=1, max_length=200)

    @field_validator("value")
    @classmethod
    def strip_value(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Memory value cannot be empty.")
        return cleaned


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned


class ConflictResolve(BaseModel):
    conversation_id: int
    accepted: bool


class IngestResponse(BaseModel):
    chunks: int
    sources: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "error"]
    version: str
