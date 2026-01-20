from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user: str = Field(default="anonymous", description="User identifier")
    message: str = Field(..., min_length=1, description="User message")


class ChatResponse(BaseModel):
    answer: str
    source: Literal["faq", "ai", "ticket"]
    ticket_id: Optional[int] = None


class FAQIn(BaseModel):
    question: str = Field(..., min_length=3)
    answer: str = Field(..., min_length=1)
    tags: str = Field(default="", description="Comma-separated tags")


class FAQOut(FAQIn):
    id: int
    created_at: str


class TicketOut(BaseModel):
    id: int
    user: str
    message: str
    status: str
    created_at: str
    updated_at: str


class TicketUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"]


class LogOut(BaseModel):
    id: int
    user: str
    role: Literal["user", "assistant"]
    content: str
    created_at: str
