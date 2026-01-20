"""
Case models for structured legal case data (LOIS-style).
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class CaseType(str, Enum):
    """Types of legal cases."""
    PERSONAL_INJURY = "personal_injury"
    CONTRACT = "contract"
    CORPORATE = "corporate"
    EMPLOYMENT = "employment"
    REAL_ESTATE = "real_estate"
    FAMILY = "family"
    CRIMINAL = "criminal"
    BANKRUPTCY = "bankruptcy"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    OTHER = "other"


class CaseStatus(str, Enum):
    """Status of a case."""
    ACTIVE = "active"
    PENDING = "pending"
    SETTLED = "settled"
    CLOSED = "closed"
    ON_HOLD = "on_hold"


class DocumentRole(str, Enum):
    """Role of a document in a case."""
    COMPLAINT = "complaint"
    ANSWER = "answer"
    MOTION = "motion"
    BRIEF = "brief"
    DISCOVERY = "discovery"
    DEPOSITION = "deposition"
    MEDICAL_RECORD = "medical_record"
    CONTRACT = "contract"
    SETTLEMENT = "settlement"
    CORRESPONDENCE = "correspondence"
    EVIDENCE = "evidence"
    OTHER = "other"


class CaseBase(BaseModel):
    """Base case model."""
    case_name: str = Field(..., min_length=1, max_length=255)
    case_number: Optional[str] = Field(None, max_length=100)
    case_type: CaseType = CaseType.OTHER
    status: CaseStatus = CaseStatus.ACTIVE
    
    # Parties
    client_name: Optional[str] = None
    opposing_party: Optional[str] = None
    
    # Financial fields
    estimated_value: Optional[Decimal] = None
    settlement_amount: Optional[Decimal] = None
    total_medical_expenses: Optional[Decimal] = None
    attorney_fees: Optional[Decimal] = None
    
    # Dates
    date_opened: Optional[date] = None
    date_closed: Optional[date] = None
    statute_deadline: Optional[date] = None
    next_court_date: Optional[date] = None
    
    # Additional info
    notes: Optional[str] = None


class CaseCreate(CaseBase):
    """Model for creating a case."""
    attorney_id: Optional[str] = None


class CaseUpdate(BaseModel):
    """Model for updating a case."""
    case_name: Optional[str] = Field(None, min_length=1, max_length=255)
    case_number: Optional[str] = None
    case_type: Optional[CaseType] = None
    status: Optional[CaseStatus] = None
    client_name: Optional[str] = None
    opposing_party: Optional[str] = None
    estimated_value: Optional[Decimal] = None
    settlement_amount: Optional[Decimal] = None
    total_medical_expenses: Optional[Decimal] = None
    attorney_fees: Optional[Decimal] = None
    date_opened: Optional[date] = None
    date_closed: Optional[date] = None
    statute_deadline: Optional[date] = None
    next_court_date: Optional[date] = None
    notes: Optional[str] = None
    attorney_id: Optional[str] = None


class Case(CaseBase):
    """Full case model."""
    id: str
    attorney_id: Optional[str] = None
    last_activity_date: Optional[date] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CaseResponse(BaseModel):
    """Case response model."""
    id: str
    case_name: str
    case_number: Optional[str]
    case_type: CaseType
    status: CaseStatus
    client_name: Optional[str]
    opposing_party: Optional[str]
    estimated_value: Optional[Decimal]
    settlement_amount: Optional[Decimal]
    total_medical_expenses: Optional[Decimal]
    attorney_fees: Optional[Decimal]
    date_opened: Optional[date]
    date_closed: Optional[date]
    statute_deadline: Optional[date]
    next_court_date: Optional[date]
    last_activity_date: Optional[date]
    attorney_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class CaseDocument(BaseModel):
    """Link between case and document."""
    id: str
    case_id: str
    document_id: str
    document_role: DocumentRole = DocumentRole.OTHER
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    class Config:
        from_attributes = True


class CaseDocumentCreate(BaseModel):
    """Model for linking document to case."""
    document_id: str
    document_role: DocumentRole = DocumentRole.OTHER


class CaseWithDocuments(CaseResponse):
    """Case response with linked documents."""
    documents: list[dict[str, Any]] = Field(default_factory=list)


class ExtractedCaseData(BaseModel):
    """Structured data extracted from a document."""
    case_name: Optional[str] = None
    case_number: Optional[str] = None
    case_type: Optional[CaseType] = None
    client_name: Optional[str] = None
    opposing_party: Optional[str] = None
    date_opened: Optional[date] = None
    key_dates: dict[str, date] = Field(default_factory=dict)
    financial_data: dict[str, Decimal] = Field(default_factory=dict)
    parties: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0
