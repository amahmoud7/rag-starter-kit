"""
Supabase client for PostgreSQL database operations.
"""

import asyncio
import logging
from typing import Any, Optional

from supabase import create_client, Client
from supabase.lib.client_options import ClientOptions

from app.config import settings

logger = logging.getLogger(__name__)

_supabase_client: Optional[Client] = None


async def init_supabase() -> None:
    global _supabase_client

    if not settings.supabase_url or not settings.supabase_key:
        logger.warning("Supabase credentials not configured")
        return

    options = ClientOptions(
        postgrest_client_timeout=60,
        storage_client_timeout=120,
    )

    _supabase_client = await asyncio.to_thread(
        create_client, settings.supabase_url, settings.supabase_key, options
    )

    logger.info("Supabase client initialized")


def get_supabase() -> Client:
    if _supabase_client is None:
        raise RuntimeError("Supabase client not initialized.")
    return _supabase_client


class SupabaseRepository:
    def __init__(self, table_name: str):
        self.table_name = table_name

    @property
    def client(self) -> Client:
        return get_supabase()

    @property
    def table(self):
        return self.client.table(self.table_name)

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        response = await asyncio.to_thread(
            lambda: self.table.insert(data).execute()
        )
        return response.data[0] if response.data else {}

    async def get_by_id(self, id: str) -> Optional[dict[str, Any]]:
        response = await asyncio.to_thread(
            lambda: self.table.select("*").eq("id", id).execute()
        )
        return response.data[0] if response.data else None

    async def get_all(
        self,
        filters: dict[str, Any] | None = None,
        order_by: str = "created_at",
        ascending: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> list[dict[str, Any]]:
        def _query():
            query = self.table.select("*")
            if filters:
                for key, value in filters.items():
                    if isinstance(value, list):
                        query = query.in_(key, value)
                    else:
                        query = query.eq(key, value)
            query = query.order(order_by, desc=not ascending)
            query = query.range(offset, offset + limit - 1)
            return query.execute()

        response = await asyncio.to_thread(_query)
        return response.data or []

    async def update(self, id: str, data: dict[str, Any]) -> dict[str, Any]:
        response = await asyncio.to_thread(
            lambda: self.table.update(data).eq("id", id).execute()
        )
        return response.data[0] if response.data else {}

    async def delete(self, id: str) -> bool:
        response = await asyncio.to_thread(
            lambda: self.table.delete().eq("id", id).execute()
        )
        return len(response.data) > 0

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        def _query():
            query = self.table.select("*", count="exact")
            if filters:
                for key, value in filters.items():
                    query = query.eq(key, value)
            return query.execute()

        response = await asyncio.to_thread(_query)
        return response.count or 0


class UserRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("users")

    async def get_by_email(self, email: str) -> Optional[dict[str, Any]]:
        response = await asyncio.to_thread(
            lambda: self.table.select("*").eq("email", email).execute()
        )
        return response.data[0] if response.data else None


class DocumentRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("documents")

    async def get_by_user(self, user_id: str, document_type: str | None = None, status: str | None = None, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        filters = {"user_id": user_id}
        if document_type:
            filters["document_type"] = document_type
        if status:
            filters["status"] = status
        return await self.get_all(filters=filters, limit=limit, offset=offset)


class ChatRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("chats")

    async def get_by_user(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        return await self.get_all(filters={"user_id": user_id}, limit=limit)


class MessageRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("messages")

    async def get_by_chat(self, chat_id: str) -> list[dict[str, Any]]:
        return await self.get_all(filters={"chat_id": chat_id}, order_by="created_at", ascending=True, limit=1000)


class RoutineRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("routines")

    async def get_active_routines(self) -> list[dict[str, Any]]:
        return await self.get_all(filters={"is_active": True})

    async def get_by_user(self, user_id: str) -> list[dict[str, Any]]:
        return await self.get_all(filters={"user_id": user_id})


class PromptRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("saved_prompts")

    async def get_by_user_or_shared(self, user_id: str, category: str | None = None) -> list[dict[str, Any]]:
        user_prompts = await self.get_all(filters={"user_id": user_id})
        shared_response = await asyncio.to_thread(
            lambda: self.table.select("*").eq("is_shared", True).neq("user_id", user_id).execute()
        )
        shared_prompts = shared_response.data or []
        all_prompts = user_prompts + shared_prompts
        if category:
            all_prompts = [p for p in all_prompts if p.get("category") == category]
        return all_prompts


class CaseRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("cases")

    async def get_by_case_number(self, case_number: str) -> Optional[dict[str, Any]]:
        response = await asyncio.to_thread(
            lambda: self.table.select("*").eq("case_number", case_number).execute()
        )
        return response.data[0] if response.data else None

    async def search(self, status: str | None = None, case_type: str | None = None, attorney_id: str | None = None, client_name: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        def _query():
            query = self.table.select("*")
            if status:
                query = query.eq("status", status)
            if case_type:
                query = query.eq("case_type", case_type)
            if attorney_id:
                query = query.eq("attorney_id", attorney_id)
            if client_name:
                query = query.ilike("client_name", "%" + client_name + "%")
            return query.order("created_at", desc=True).limit(limit).execute()

        response = await asyncio.to_thread(_query)
        return response.data or []


class CaseDocumentRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("case_documents")

    async def get_documents_for_case(self, case_id: str) -> list[dict[str, Any]]:
        response = await asyncio.to_thread(
            lambda: self.table.select("*, documents(*)").eq("case_id", case_id).execute()
        )
        return response.data or []


class RoutineExecutionRepository(SupabaseRepository):
    def __init__(self):
        super().__init__("routine_executions")

    async def get_history(self, routine_id: str, limit: int = 20) -> list[dict[str, Any]]:
        return await self.get_all(filters={"routine_id": routine_id}, order_by="executed_at", ascending=False, limit=limit)
