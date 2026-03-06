"""
Entity management API routes.
CUSTOMIZATION: These routes manage your domain's primary entities
(e.g., cases, service reports, patient records).
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, ManagerOrAdmin
from app.db.supabase import CaseRepository, CaseDocumentRepository
from app.models.entity import (
    Entity, EntityCreate, EntityUpdate, EntityResponse, EntityWithDocuments,
    EntityType, EntityStatus, EntityDocumentCreate
)


router = APIRouter()
entity_repo = CaseRepository()
entity_doc_repo = CaseDocumentRepository()


@router.post("", response_model=EntityResponse, status_code=status.HTTP_201_CREATED)
async def create_entity(entity_data: EntityCreate, current_user: ManagerOrAdmin):
    entity_dict = {
        "id": str(uuid.uuid4()),
        "name": entity_data.name,
        "entity_number": entity_data.entity_number,
        "entity_type": entity_data.entity_type.value,
        "status": entity_data.status.value,
        "owner_name": entity_data.owner_name,
        "description": entity_data.description,
        "owner_id": entity_data.owner_id or current_user.id,
        "date_opened": entity_data.date_opened.isoformat() if entity_data.date_opened else None,
        "date_closed": entity_data.date_closed.isoformat() if entity_data.date_closed else None,
        "deadline": entity_data.deadline.isoformat() if entity_data.deadline else None,
        "notes": entity_data.notes,
        "metadata": entity_data.metadata,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    created = await entity_repo.create(entity_dict)
    return EntityResponse(**created)


@router.get("", response_model=list[EntityResponse])
async def list_entities(
    current_user: CurrentUser,
    entity_status: Optional[EntityStatus] = None,
    entity_type: Optional[EntityType] = None,
    owner_name: Optional[str] = None,
    limit: int = 100
):
    entities = await entity_repo.search(
        status=entity_status.value if entity_status else None,
        case_type=entity_type.value if entity_type else None,
        client_name=owner_name,
        limit=limit
    )
    return [EntityResponse(**e) for e in entities]


@router.get("/{entity_id}", response_model=EntityWithDocuments)
async def get_entity(entity_id: str, current_user: CurrentUser):
    entity = await entity_repo.get_by_id(entity_id)
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found")
    docs = await entity_doc_repo.get_documents_for_case(entity_id)
    return EntityWithDocuments(**entity, documents=docs)


@router.put("/{entity_id}", response_model=EntityResponse)
async def update_entity(entity_id: str, entity_data: EntityUpdate, current_user: ManagerOrAdmin):
    entity = await entity_repo.get_by_id(entity_id)
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found")
    update_data = entity_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    update_data["last_activity_date"] = datetime.now(timezone.utc).date().isoformat()
    if "entity_type" in update_data and update_data["entity_type"] is not None:
        update_data["entity_type"] = update_data["entity_type"].value
    if "status" in update_data and update_data["status"] is not None:
        update_data["status"] = update_data["status"].value
    for field in ["date_opened", "date_closed", "deadline"]:
        if field in update_data and update_data[field] is not None:
            update_data[field] = update_data[field].isoformat()
    updated = await entity_repo.update(entity_id, update_data)
    return EntityResponse(**updated)


@router.delete("/{entity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entity(entity_id: str, current_user: ManagerOrAdmin):
    entity = await entity_repo.get_by_id(entity_id)
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found")
    await entity_repo.delete(entity_id)


@router.post("/{entity_id}/documents")
async def link_document(entity_id: str, doc_data: EntityDocumentCreate, current_user: ManagerOrAdmin):
    entity = await entity_repo.get_by_id(entity_id)
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found")
    link = {
        "id": str(uuid.uuid4()),
        "entity_id": entity_id,
        "document_id": doc_data.document_id,
        "document_role": doc_data.document_role.value,
        "extracted_data": {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    created = await entity_doc_repo.create(link)
    await entity_repo.update(entity_id, {"last_activity_date": datetime.now(timezone.utc).date().isoformat()})
    return created
