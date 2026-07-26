from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ChatCreateRequest(BaseModel):
    kb_id: UUID
    visitor_id: str = ""


class ChatResponse(BaseModel):
    id: UUID
    kb_id: UUID
    title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class Citation(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_title: str
    snippet: str
    score: float = 0.0


class MessageRequest(BaseModel):
    chat_id: UUID
    content: str = Field(min_length=1, max_length=8000)


class MessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    citations: list[Citation] = []
    latency_ms: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatHistoryResponse(BaseModel):
    chat: ChatResponse
    messages: list[MessageResponse]


class FeedbackRequest(BaseModel):
    message_id: UUID
    rating: int = Field(ge=-1, le=1)
    comment: str = ""

    @property
    def is_valid_rating(self) -> bool:
        return self.rating in (-1, 1)
