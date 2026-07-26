from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class KnowledgeBaseResponse(BaseModel):
    id: UUID
    name: str
    description: str
    document_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    source_type: str
    file_type: str
    status: str
    version: int
    error_message: str
    chunk_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int


class ChunkPreview(BaseModel):
    id: UUID
    chunk_index: int
    content: str
    token_count: int
