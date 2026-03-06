"""
Domain entity models for structured data management.

CUSTOMIZATION: Rename and modify these models to match your domain.
Examples:
  - Legal: Case, CaseType, CaseStatus
  - Service: ServiceReport, EquipmentType, ReportStatus
  - Medical: PatientRecord, RecordType, RecordStatus
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class EntityType(str, Enum):
    """
    Types of domain entities.
    CUSTOMIZATION: Replace with your domain's entity categories.
    """
    GENERAL = "general"
    REPORT = "report"
    PROJECT = "project"
    TICKET = "ticket"
    OTHER = "other"


class EntityStatus(str, Enum):
    """Status of an entity."""
    ACTIVE = "active"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ON_HOLD = "on_hold"


class DocumentRole(str, Enum):
    """
    Role of a document linked to an entity.
    CUSTOMIZATION: Replace with your domain's document roles.
    """
    PRIMARY = "primary"
    SUPPORTING = "supporting"
    REFERENCE = "reference"
    ATTACHMENT = "attachment"
    OTHER = "other"


class EntityBase(BaseModel):
    """Base entity model."""
    name: str = Field(..., min_length=1, max_length=255)
    entity_number: Optional[str] = Field(None, max_length=100)
    entity_type: EntityType = EntityType.GENERAL
    status: EntityStatus = EntityStatus.ACTIVE

    # CUSTOMIZATION: Add domain-specific fields here
    # Example for Service: customer_name, equipment_model, serial_number
    owner_name: Optional[str] = None
    description: Optional[str] = None
    notes: Optional[str] = None

    # Dates
    date_opened: Optional[date] = None
    date_closed: Optional[date] = None
    deadline: Optional[date] = None

    # CUSTOMIZATION: Add domain-specific metadata as needed
    metadata: dict[str, Any] = Field(default_factory=dict)


class EntityCreate(EntityBase):
    """Model for creating an entity."""
    owner_id: Optional[str] = None


class EntityUpdate(BaseModel):
    """Model for updating an entity."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    entity_number: Optional[str] = None
    entity_type: Optional[EntityType] = None
    status: Optional[EntityStatus] = None
    owner_name: Optional[str] = None
    description: Optional[str] = None
    notes: Optional[str] = None
    date_opened: Optional[date] = None
    date_closed: Optional[date] = None
    deadline: Optional[date] = None
    owner_id: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


class Entity(EntityBase):
    """Full entity model."""
    id: str
    owner_id: Optional[str] = None
    last_activity_date: Optional[date] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class EntityResponse(BaseModel):
    """Entity response model."""
    id: str
    name: str
    entity_number: Optional[str]
    entity_type: EntityType
    status: EntityStatus
    owner_name: Optional[str]
    description: Optional[str]
    date_opened: Optional[date]
    date_closed: Optional[date]
    deadline: Optional[date]
    last_activity_date: Optional[date]
    owner_id: Optional[str]
    metadata: dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class EntityDocument(BaseModel):
    """Link between entity and document."""
    id: str
    entity_id: str
    document_id: str
    document_role: DocumentRole = DocumentRole.OTHER
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    class Config:
        from_attributes = True


class EntityDocumentCreate(BaseModel):
    """Model for linking document to entity."""
    document_id: str
    document_role: DocumentRole = DocumentRole.OTHER


class EntityWithDocuments(EntityResponse):
    """Entity response with linked documents."""
    documents: list[dict[str, Any]] = Field(default_factory=list)


class ExtractedEntityData(BaseModel):
    """
    Structured data extracted from a document.
    CUSTOMIZATION: Add fields specific to your domain's extraction needs.
    """
    name: Optional[str] = None
    entity_number: Optional[str] = None
    entity_type: Optional[EntityType] = None
    people: list[str] = Field(default_factory=list)
    key_dates: dict[str, date] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    status: Optional[str] = None
    confidence_score: float = 0.0
