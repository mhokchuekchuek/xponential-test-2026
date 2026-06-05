"""Mall chatbot API schemas."""

from typing import Any

from pydantic import BaseModel, Field


class ShopSource(BaseModel):
    """Retrieved shop source used to ground an answer."""

    id: str | None = None
    score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    text: str | None = None


class ChatRequest(BaseModel):
    """Mall chatbot request schema."""

    query: str = Field(min_length=1)
    thread_id: str = Field(min_length=1)
    user_id: str | None = None
    include_sources: bool = False
    include_steps: bool = False


class ChatResponse(BaseModel):
    """Mall chatbot response schema."""

    response: str
    thread_id: str
    sources: list[ShopSource] | None = None
    steps: list[dict[str, Any]] | None = None
