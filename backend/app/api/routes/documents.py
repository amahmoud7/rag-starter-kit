"""
Document upload and management API routes.
"""

import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status, UploadFile, File, Form, BackgroundTasks

from app.api.deps import CurrentUser, get_storage_service
from app.config import settings
from app.db.supabase import DocumentRepository
from app.services.rag.pipeline import rag_pipeline
from app.services.extraction.entity_extractor import entity_extractor
from app.models.document import (
    Document, DocumentCreate, DocumentResponse, DocumentType, DocumentStatus
)

logger = logging.getLogger(__name__)

router = APIRouter()
doc_repo = DocumentRepository()


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}
MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".txt": "text/plain"
}


async def process_document_background(document_id: str, file_path: str, document_type: str, user_id: str):
    """Background task to process and index a document."""
    try:
        await rag_pipeline.index_document(document_id, file_path, document_type)

        from app.services.rag.processor import DocumentProcessor
        processor = DocumentProcessor()
        text, _ = await processor.process(file_path)
        await entity_extractor.process_document(document_id, text, user_id)

    except Exception as e:
        logger.error("Background processing failed for document %s: %s", document_id, e)
        await doc_repo.update(document_id, {
            "status": DocumentStatus.FAILED.value,
            "metadata": {"error": str(e)}
        })


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    document_type: DocumentType = Form(DocumentType.OTHER),
    description: Optional[str] = Form(None),
    tags: str = Form("")
):
    """Upload a new document."""
    filename = file.filename or "unknown"
    ext = os.path.splitext(filename)[1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size {size_mb:.1f}MB exceeds limit of {settings.max_upload_size_mb}MB"
        )

    await file.seek(0)

    # Save file using the configured storage backend
    storage = get_storage_service()
    file_path = await storage.save(file.file, filename, MIME_TYPES.get(ext, ""))

    document_id = str(uuid.uuid4())
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    doc_data = {
        "id": document_id,
        "name": filename,
        "document_type": document_type.value,
        "description": description,
        "tags": tag_list,
        "user_id": current_user.id,
        "file_path": file_path,
        "file_size": len(content),
        "mime_type": MIME_TYPES.get(ext, "application/octet-stream"),
        "status": DocumentStatus.PENDING.value,
        "metadata": {},
        "chunk_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    created = await doc_repo.create(doc_data)

    background_tasks.add_task(
        process_document_background,
        document_id,
        file_path,
        document_type.value,
        current_user.id
    )

    return DocumentResponse(**created)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    current_user: CurrentUser,
    document_type: Optional[DocumentType] = None,
    doc_status: Optional[DocumentStatus] = None,
    limit: int = 100,
    offset: int = 0
):
    """List user's documents with optional filtering."""
    docs = await doc_repo.get_by_user(
        current_user.id,
        document_type=document_type.value if document_type else None,
        status=doc_status.value if doc_status else None,
        limit=limit,
        offset=offset
    )
    return [DocumentResponse(**doc) for doc in docs]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, current_user: CurrentUser):
    """Get document details."""
    doc = await doc_repo.get_by_id(document_id)

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if doc["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return DocumentResponse(**doc)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: str, current_user: CurrentUser):
    """Delete a document and its index."""
    doc = await doc_repo.get_by_id(document_id)

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if doc["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    await rag_pipeline.delete_document(document_id)

    if doc.get("file_path"):
        storage = get_storage_service()
        await storage.delete(doc["file_path"])

    await doc_repo.delete(document_id)


@router.post("/search")
async def search_documents(
    current_user: CurrentUser,
    query: str,
    document_types: Optional[list[DocumentType]] = None,
    top_k: int = 10
):
    """Search documents using vector similarity."""
    type_values = [dt.value for dt in document_types] if document_types else None

    user_docs = await doc_repo.get_by_user(current_user.id, limit=1000)
    user_doc_ids = [d["id"] for d in user_docs]

    results = await rag_pipeline.query(
        query=query,
        document_ids=user_doc_ids,
        document_types=type_values,
        top_k=top_k
    )

    return {
        "query": query,
        "results": [
            {
                "document_id": r.document_id,
                "document_name": r.document_name,
                "chunk_index": r.chunk_index,
                "content": r.content,
                "score": r.score
            }
            for r in results
        ]
    }
