"""
Query API routes for structured and document-based queries.
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.api.deps import CurrentUser
from app.services.query.text_to_sql import text_to_sql_service, query_router
from app.services.rag.pipeline import rag_pipeline
from app.services.llm.claude import claude_service
from app.models.chat import QueryType, QueryResult


router = APIRouter()


class QueryRequest(BaseModel):
    query: str
    document_ids: list[str] | None = None


class QueryResponse(BaseModel):
    query_type: QueryType
    sql_generated: str | None = None
    columns: list[str] = []
    results: list[dict] = []
    total_count: int = 0
    content: str | None = None
    sources: list[dict] = []


@router.post("", response_model=QueryResponse)
async def execute_query(request: QueryRequest, current_user: CurrentUser):
    query_type = await query_router.classify(request.query)
    
    if query_type == QueryType.STRUCTURED:
        try:
            result = await text_to_sql_service.query(request.query)
            return QueryResponse(
                query_type=QueryType.STRUCTURED,
                sql_generated=result.sql_generated,
                columns=result.columns,
                results=result.results,
                total_count=result.total_count
            )
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    elif query_type == QueryType.DOCUMENT_SEARCH:
        context, search_results = await rag_pipeline.get_context_for_query(
            request.query,
            document_ids=request.document_ids
        )
        response = await claude_service.generate(query=request.query, context=context)
        return QueryResponse(
            query_type=QueryType.DOCUMENT_SEARCH,
            content=response,
            sources=[{
                "document_id": r.document_id,
                "document_name": r.document_name,
                "content": r.content[:200],
                "score": r.score
            } for r in search_results]
        )
    
    else:
        structured_result = await text_to_sql_service.query(request.query)
        context, search_results = await rag_pipeline.get_context_for_query(
            request.query,
            document_ids=request.document_ids
        )
        response = await claude_service.generate(query=request.query, context=context)
        return QueryResponse(
            query_type=QueryType.HYBRID,
            sql_generated=structured_result.sql_generated,
            columns=structured_result.columns,
            results=structured_result.results,
            total_count=structured_result.total_count,
            content=response,
            sources=[{
                "document_id": r.document_id,
                "document_name": r.document_name,
                "content": r.content[:200],
                "score": r.score
            } for r in search_results]
        )


@router.post("/sql")
async def generate_sql(request: QueryRequest, current_user: CurrentUser):
    try:
        sql = await text_to_sql_service.convert(request.query)
        return {"query": request.query, "sql": sql}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
