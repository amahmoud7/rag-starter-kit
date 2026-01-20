"""
Cases API routes for structured case management.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, LawyerOrAdmin
from app.db.supabase import CaseRepository, CaseDocumentRepository
from app.models.case import (
    Case, CaseCreate, CaseUpdate, CaseResponse, CaseWithDocuments,
    CaseType, CaseStatus, CaseDocumentCreate
)


router = APIRouter()
case_repo = CaseRepository()
case_doc_repo = CaseDocumentRepository()


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_case(case_data: CaseCreate, current_user: LawyerOrAdmin):
    case_dict = {
        "id": str(uuid.uuid4()),
        "case_name": case_data.case_name,
        "case_number": case_data.case_number,
        "case_type": case_data.case_type.value,
        "status": case_data.status.value,
        "client_name": case_data.client_name,
        "opposing_party": case_data.opposing_party,
        "attorney_id": case_data.attorney_id or current_user.id,
        "estimated_value": float(case_data.estimated_value) if case_data.estimated_value else None,
        "settlement_amount": float(case_data.settlement_amount) if case_data.settlement_amount else None,
        "total_medical_expenses": float(case_data.total_medical_expenses) if case_data.total_medical_expenses else None,
        "attorney_fees": float(case_data.attorney_fees) if case_data.attorney_fees else None,
        "date_opened": case_data.date_opened.isoformat() if case_data.date_opened else None,
        "date_closed": case_data.date_closed.isoformat() if case_data.date_closed else None,
        "statute_deadline": case_data.statute_deadline.isoformat() if case_data.statute_deadline else None,
        "next_court_date": case_data.next_court_date.isoformat() if case_data.next_court_date else None,
        "notes": case_data.notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    created = await case_repo.create(case_dict)
    return CaseResponse(**created)


@router.get("", response_model=list[CaseResponse])
async def list_cases(
    current_user: CurrentUser,
    status: Optional[CaseStatus] = None,
    case_type: Optional[CaseType] = None,
    client_name: Optional[str] = None,
    limit: int = 100
):
    cases = await case_repo.search(
        status=status.value if status else None,
        case_type=case_type.value if case_type else None,
        client_name=client_name,
        limit=limit
    )
    return [CaseResponse(**c) for c in cases]


@router.get("/{case_id}", response_model=CaseWithDocuments)
async def get_case(case_id: str, current_user: CurrentUser):
    case = await case_repo.get_by_id(case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    docs = await case_doc_repo.get_documents_for_case(case_id)
    return CaseWithDocuments(**case, documents=docs)


@router.put("/{case_id}", response_model=CaseResponse)
async def update_case(case_id: str, case_data: CaseUpdate, current_user: LawyerOrAdmin):
    case = await case_repo.get_by_id(case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    update_data = case_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    update_data["last_activity_date"] = datetime.now(timezone.utc).date().isoformat()
    if "case_type" in update_data:
        update_data["case_type"] = update_data["case_type"].value
    if "status" in update_data:
        update_data["status"] = update_data["status"].value
    for field in ["estimated_value", "settlement_amount", "total_medical_expenses", "attorney_fees"]:
        if field in update_data and update_data[field] is not None:
            update_data[field] = float(update_data[field])
    for field in ["date_opened", "date_closed", "statute_deadline", "next_court_date"]:
        if field in update_data and update_data[field] is not None:
            update_data[field] = update_data[field].isoformat()
    updated = await case_repo.update(case_id, update_data)
    return CaseResponse(**updated)


@router.delete("/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(case_id: str, current_user: LawyerOrAdmin):
    case = await case_repo.get_by_id(case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    await case_repo.delete(case_id)


@router.post("/{case_id}/documents")
async def link_document(case_id: str, doc_data: CaseDocumentCreate, current_user: LawyerOrAdmin):
    case = await case_repo.get_by_id(case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    link = {
        "id": str(uuid.uuid4()),
        "case_id": case_id,
        "document_id": doc_data.document_id,
        "document_role": doc_data.document_role.value,
        "extracted_data": {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    created = await case_doc_repo.create(link)
    await case_repo.update(case_id, {"last_activity_date": datetime.now(timezone.utc).date().isoformat()})
    return created
