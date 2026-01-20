"""
Chat API routes for RAG-powered conversations.
"""

from datetime import datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser
from app.db.supabase import ChatRepository, MessageRepository
from app.services.rag.pipeline import rag_pipeline
from app.services.llm.claude import claude_service
from app.services.query.text_to_sql import query_router
from app.models.chat import (
    Chat, ChatCreate, ChatResponse, ChatWithMessages,
    Message, MessageCreate, MessageResponse, MessageRole,
    QueryType, SourceCitation
)


router = APIRouter()
chat_repo = ChatRepository()
message_repo = MessageRepository()


@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def create_chat(chat_data: ChatCreate, current_user: CurrentUser):
    """Create a new chat session."""
    chat_dict = {
        "id": str(uuid.uuid4()),
        "user_id": current_user.id,
        "title": chat_data.title,
        "document_ids": chat_data.document_ids,
        "message_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    created = await chat_repo.create(chat_dict)
    return ChatResponse(**created)


@router.get("", response_model=list[ChatResponse])
async def list_chats(current_user: CurrentUser, limit: int = 50):
    """List user's chat sessions."""
    chats = await chat_repo.get_by_user(current_user.id, limit=limit)
    return [ChatResponse(**chat) for chat in chats]


@router.get("/{chat_id}", response_model=ChatWithMessages)
async def get_chat(chat_id: str, current_user: CurrentUser):
    """Get a chat with all messages."""
    chat = await chat_repo.get_by_id(chat_id)
    
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    
    if chat["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    messages = await message_repo.get_by_chat(chat_id)
    
    return ChatWithMessages(
        **chat,
        messages=[MessageResponse(**msg) for msg in messages]
    )


@router.post("/{chat_id}/message", response_model=MessageResponse)
async def send_message(
    chat_id: str,
    message_data: MessageCreate,
    current_user: CurrentUser
):
    """Send a message and get AI response."""
    chat = await chat_repo.get_by_id(chat_id)
    
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    
    if chat["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    # Save user message
    user_message = {
        "id": str(uuid.uuid4()),
        "chat_id": chat_id,
        "role": MessageRole.USER.value,
        "content": message_data.content,
        "sources": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await message_repo.create(user_message)
    
    # Determine query type and get response
    query_type, structured_result = await query_router.route(message_data.content)
    
    if query_type == QueryType.STRUCTURED and structured_result:
        # Return structured query results
        response_content = f"Found {structured_result.total_count} results."
        sources = []
        query_result = structured_result
    else:
        # Use RAG for document search
        document_ids = chat.get("document_ids", []) + message_data.document_ids
        context, search_results = await rag_pipeline.get_context_for_query(
            message_data.content,
            document_ids=document_ids if document_ids else None
        )
        
        # Generate response with Claude
        response_content = await claude_service.generate(
            query=message_data.content,
            context=context
        )
        
        # Format sources
        sources = [
            SourceCitation(
                document_id=r.document_id,
                document_name=r.document_name,
                chunk_id=r.chunk_id,
                chunk_index=r.chunk_index,
                content_snippet=r.content[:200],
                relevance_score=r.score
            ).model_dump()
            for r in search_results
        ]
        query_result = None
    
    # Save assistant message
    assistant_message = {
        "id": str(uuid.uuid4()),
        "chat_id": chat_id,
        "role": MessageRole.ASSISTANT.value,
        "content": response_content,
        "sources": sources,
        "query_result": query_result.model_dump() if query_result else None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await message_repo.create(assistant_message)
    
    # Update chat
    await chat_repo.update(chat_id, {
        "message_count": chat.get("message_count", 0) + 2,
        "updated_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Auto-generate title if first message
    if chat.get("message_count", 0) == 0 and not chat.get("title"):
        title = message_data.content[:50] + "..." if len(message_data.content) > 50 else message_data.content
        await chat_repo.update(chat_id, {"title": title})
    
    return MessageResponse(**assistant_message)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(chat_id: str, current_user: CurrentUser):
    """Delete a chat session."""
    chat = await chat_repo.get_by_id(chat_id)
    
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    
    if chat["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    await chat_repo.delete(chat_id)
