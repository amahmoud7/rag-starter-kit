"""
Document library browsing API routes.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser
from app.db.supabase import DocumentRepository
from app.models.document import DocumentType, DocumentStatus, DocumentResponse


router = APIRouter()
doc_repo = DocumentRepository()


@router.get("", response_model=dict)
async def browse_library(
    current_user: CurrentUser,
    document_type: Optional[DocumentType] = None,
    status: Optional[DocumentStatus] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20
):
    """Browse document library with filtering and pagination."""
    offset = (page - 1) * page_size
    
    # Get documents
    docs = await doc_repo.get_by_user(
        current_user.id,
        document_type=document_type.value if document_type else None,
        status=status.value if status else None,
        limit=page_size,
        offset=offset
    )
    
    # Get total count
    total = await doc_repo.count({"user_id": current_user.id})
    
    # Filter by search term if provided
    if search:
        search_lower = search.lower()
        docs = [d for d in docs if search_lower in d.get("name", "").lower()]
    
    return {
        "items": [DocumentResponse(**doc) for doc in docs],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }


@router.get("/stats")
async def get_library_stats(current_user: CurrentUser):
    """Get library statistics."""
    all_docs = await doc_repo.get_by_user(current_user.id, limit=10000)
    
    # Count by type
    by_type = {}
    for doc in all_docs:
        doc_type = doc.get("document_type", "other")
        by_type[doc_type] = by_type.get(doc_type, 0) + 1
    
    # Count by status
    by_status = {}
    for doc in all_docs:
        status = doc.get("status", "pending")
        by_status[status] = by_status.get(status, 0) + 1
    
    # Total size
    total_size = sum(doc.get("file_size", 0) for doc in all_docs)
    
    return {
        "total_documents": len(all_docs),
        "by_type": by_type,
        "by_status": by_status,
        "total_size_bytes": total_size,
        "total_size_mb": round(total_size / (1024 * 1024), 2)
    }


@router.get("/recent", response_model=list[DocumentResponse])
async def get_recent_documents(current_user: CurrentUser, limit: int = 10):
    """Get recently uploaded documents."""
    docs = await doc_repo.get_by_user(current_user.id, limit=limit)
    return [DocumentResponse(**doc) for doc in docs]
