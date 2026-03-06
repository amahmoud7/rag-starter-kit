"""
Document models for file management and metadata.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """
    Types of documents.
    CUSTOMIZATION: Replace with your domain's document categories.
    Examples:
      - Legal: contract, case_file, brief, motion
      - Service: service_report, maintenance_manual, technical_bulletin
      - Medical: patient_record, lab_result, prescription
    """
    REPORT = "report"
    MANUAL = "manual"
    REFERENCE = "reference"
    CORRESPONDENCE = "correspondence"
    FORM = "form"
    OTHER = "other"


class DocumentStatus(str, Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    """Metadata extracted from document."""
    title: Optional[str] = None
    author: Optional[str] = None
    created_date: Optional[datetime] = None
    keywords: list[str] = Field(default_factory=list)
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    language: str = "en"
    # CUSTOMIZATION: Add domain-specific metadata fields
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class DocumentBase(BaseModel):
    """Base document model."""
    name: str = Field(..., min_length=1, max_length=255)
    document_type: DocumentType = DocumentType.OTHER
    description: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class DocumentCreate(DocumentBase):
    """Model for document upload."""
    pass


class Document(DocumentBase):
    """Full document model."""
    id: str
    user_id: str
    file_path: str
    file_size: int
    mime_type: str
    status: DocumentStatus = DocumentStatus.PENDING
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    chunk_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
    indexed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    """Document response model."""
    id: str
    name: str
    document_type: DocumentType
    description: Optional[str]
    tags: list[str]
    file_size: int
    mime_type: str
    status: DocumentStatus
    metadata: DocumentMetadata
    chunk_count: int
    created_at: datetime
    indexed_at: Optional[datetime]

    class Config:
        from_attributes = True


class DocumentChunk(BaseModel):
    """Represents a chunk of a document for indexing."""
    id: str
    document_id: str
    chunk_index: int
    content: str
    token_count: int
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[list[float]] = None


class DocumentSearchResult(BaseModel):
    """Search result from vector database."""
    document_id: str
    document_name: str
    chunk_id: str
    chunk_index: int
    content: str
    score: float
    metadata: dict[str, Any]
