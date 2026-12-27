"""Pydantic request/response models for the chat API."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str = Field(default="default", max_length=128)


class SourceReference(BaseModel):
    document: str
    section: str | None = None
    page: int | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    grounded: bool
    conversation_id: str


class ResetRequest(BaseModel):
    conversation_id: str = Field(default="default", max_length=128)


class ErrorResponse(BaseModel):
    detail: str
