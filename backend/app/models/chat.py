"""
Chat and message models for conversation management.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Role of the message sender."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class QueryType(str, Enum):
    """Type of query for routing."""
    STRUCTURED = "structured"  # SQL query against case database
    DOCUMENT_SEARCH = "document_search"  # RAG search
    HYBRID = "hybrid"  # Both structured and document search


class SourceCitation(BaseModel):
    """Citation for a source document."""
    document_id: str
    document_name: str
    chunk_id: Optional[str] = None
    chunk_index: Optional[int] = None
    content_snippet: str
    relevance_score: float
    page_number: Optional[int] = None


class QueryResult(BaseModel):
    """Result of a structured query."""
    query_type: QueryType
    sql_generated: Optional[str] = None
    columns: list[str] = Field(default_factory=list)
    results: list[dict[str, Any]] = Field(default_factory=list)
    total_count: int = 0


class MessageBase(BaseModel):
    """Base message model."""
    content: str = Field(..., min_length=1)


class MessageCreate(MessageBase):
    """Model for creating a new message."""
    document_ids: list[str] = Field(default_factory=list)


class Message(MessageBase):
    """Full message model."""
    id: str
    chat_id: str
    role: MessageRole
    sources: list[SourceCitation] = Field(default_factory=list)
    query_result: Optional[QueryResult] = None
    created_at: datetime
    tokens_used: Optional[int] = None

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """Message response model."""
    id: str
    role: MessageRole
    content: str
    sources: list[SourceCitation]
    query_result: Optional[QueryResult]
    created_at: datetime

    class Config:
        from_attributes = True


class ChatBase(BaseModel):
    """Base chat model."""
    title: Optional[str] = None


class ChatCreate(ChatBase):
    """Model for creating a new chat."""
    document_ids: list[str] = Field(default_factory=list)


class Chat(ChatBase):
    """Full chat model."""
    id: str
    user_id: str
    document_ids: list[str] = Field(default_factory=list)
    message_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    """Chat response model."""
    id: str
    title: Optional[str]
    document_ids: list[str]
    message_count: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ChatWithMessages(ChatResponse):
    """Chat response with messages included."""
    messages: list[MessageResponse] = Field(default_factory=list)


class StreamingChunk(BaseModel):
    """Chunk of a streaming response."""
    content: str
    is_complete: bool = False
    sources: Optional[list[SourceCitation]] = None
    query_result: Optional[QueryResult] = None
