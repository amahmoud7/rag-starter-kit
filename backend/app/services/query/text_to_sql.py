"""
Text-to-SQL query service for structured queries.

CUSTOMIZATION: Update the QueryRouter indicators to match
common questions in your domain.
"""

import logging
from typing import Any
from enum import Enum

from app.services.llm.claude import claude_service
from app.services.llm.prompts import SQL_GENERATION_SYSTEM_PROMPT
from app.db.supabase import get_supabase
from app.core.exceptions import SQLGenerationError, SQLExecutionError
from app.models.chat import QueryType, QueryResult

logger = logging.getLogger(__name__)


class TextToSQLService:
    """Convert natural language queries to SQL."""

    FORBIDDEN_KEYWORDS = ["INSERT", "UPDATE", "DELETE", "DROP", "TRUNCATE", "ALTER", "CREATE"]

    async def convert(self, natural_query: str) -> str:
        """Convert natural language to SQL query."""
        try:
            sql = await claude_service.generate(
                query=natural_query,
                system_prompt=SQL_GENERATION_SYSTEM_PROMPT,
                max_tokens=500,
                temperature=0.1
            )

            sql = sql.strip()
            if sql.startswith("```sql"):
                sql = sql[6:]
            if sql.startswith("```"):
                sql = sql[3:]
            if sql.endswith("```"):
                sql = sql[:-3]
            sql = sql.strip()

            sql_upper = sql.upper()
            for keyword in self.FORBIDDEN_KEYWORDS:
                if keyword in sql_upper and "SELECT" not in sql_upper[:20]:
                    raise SQLGenerationError(f"Generated query contains forbidden keyword: {keyword}")

            if not sql_upper.strip().startswith("SELECT"):
                raise SQLGenerationError("Generated query is not a SELECT statement")

            return sql

        except SQLGenerationError:
            raise
        except Exception as e:
            raise SQLGenerationError(str(e))

    async def execute(self, sql: str) -> tuple[list[str], list[dict[str, Any]]]:
        """Execute SQL query and return results."""
        try:
            client = get_supabase()
            response = client.rpc("execute_readonly_query", {"query_text": sql}).execute()

            if response.data:
                columns = list(response.data[0].keys()) if response.data else []
                return columns, response.data

            return [], []

        except Exception as e:
            raise SQLExecutionError(str(e))

    async def query(self, natural_query: str) -> QueryResult:
        """Full pipeline: Natural language to SQL to results."""
        sql = await self.convert(natural_query)
        columns, results = await self.execute(sql)

        return QueryResult(
            query_type=QueryType.STRUCTURED,
            sql_generated=sql,
            columns=columns,
            results=results,
            total_count=len(results)
        )


class QueryRouter:
    """
    Routes queries to appropriate handler based on intent.

    CUSTOMIZATION: Update STRUCTURED_INDICATORS and DOCUMENT_INDICATORS
    with keywords common in your domain.
    """

    # CUSTOMIZATION: Keywords that indicate a structured/SQL query
    STRUCTURED_INDICATORS = [
        "show", "list", "find", "get", "count", "how many",
        "all", "total", "sum", "average", "maximum", "minimum",
        "greater than", "less than", "between", "equals",
        "status", "deadline", "created", "updated",
    ]

    # CUSTOMIZATION: Keywords that indicate a document search/RAG query
    DOCUMENT_INDICATORS = [
        "what does", "summarize", "explain",
        "describe", "according to", "in the document",
        "says", "mentions", "about", "tell me about",
    ]

    def __init__(self):
        self.text_to_sql = TextToSQLService()

    async def classify(self, query: str) -> QueryType:
        """Classify query as structured, document search, or hybrid."""
        query_lower = query.lower()

        structured_score = sum(1 for ind in self.STRUCTURED_INDICATORS if ind in query_lower)
        document_score = sum(1 for ind in self.DOCUMENT_INDICATORS if ind in query_lower)

        if structured_score > 0 and document_score > 0:
            return QueryType.HYBRID
        elif structured_score > document_score:
            return QueryType.STRUCTURED
        elif document_score > 0:
            return QueryType.DOCUMENT_SEARCH

        return QueryType.DOCUMENT_SEARCH

    async def route(self, query: str) -> tuple[QueryType, Any]:
        """Route query to appropriate handler."""
        query_type = await self.classify(query)

        if query_type == QueryType.STRUCTURED:
            result = await self.text_to_sql.query(query)
            return query_type, result

        return query_type, None


text_to_sql_service = TextToSQLService()
query_router = QueryRouter()
