"""
Retriever service for fetching relevant documents from Pinecone.
"""

from typing import Any

from app.config import settings
from app.core.exceptions import RetrievalError
from app.db.vector_db import PineconeRepository
from app.services.rag.embedder import embedding_service
from app.models.document import DocumentSearchResult


class RetrieverService:
    """Retrieves relevant document chunks from vector database."""
    
    def __init__(self):
        self.pinecone = PineconeRepository()
    
    async def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        document_types: list[str] | None = None,
        document_ids: list[str] | None = None,
        min_score: float = 0.5
    ) -> list[DocumentSearchResult]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Search query
            top_k: Number of results to return
            document_types: Filter by document types
            document_ids: Filter by specific document IDs
            min_score: Minimum similarity score
            
        Returns:
            List of DocumentSearchResult objects
        """
        top_k = top_k or settings.retrieval_top_k
        
        try:
            query_embedding = await embedding_service.embed_text(query)
            
            metadata_filter = {}
            if document_ids:
                metadata_filter["document_id"] = {"$in": document_ids}
            
            if document_types:
                namespaces = [self.pinecone.get_namespace(dt) for dt in document_types]
                results = await self.pinecone.query_multiple_namespaces(
                    vector=query_embedding,
                    namespaces=namespaces,
                    top_k=top_k,
                    filter=metadata_filter if metadata_filter else None
                )
            else:
                results = await self.pinecone.query(
                    vector=query_embedding,
                    top_k=top_k,
                    filter=metadata_filter if metadata_filter else None
                )
            
            search_results = []
            for match in results:
                if match["score"] >= min_score:
                    metadata = match.get("metadata", {})
                    search_results.append(DocumentSearchResult(
                        document_id=metadata.get("document_id", ""),
                        document_name=metadata.get("document_name", ""),
                        chunk_id=match["id"],
                        chunk_index=metadata.get("chunk_index", 0),
                        content=metadata.get("content", ""),
                        score=match["score"],
                        metadata=metadata
                    ))
            
            return search_results
            
        except Exception as e:
            raise RetrievalError(f"Search failed: {str(e)}")
    
    async def retrieve_for_document(
        self,
        query: str,
        document_id: str,
        top_k: int = 5
    ) -> list[DocumentSearchResult]:
        """Retrieve chunks from a specific document."""
        return await self.retrieve(
            query=query,
            top_k=top_k,
            document_ids=[document_id]
        )
    
    async def get_document_chunks(
        self,
        document_id: str,
        namespace: str = "general"
    ) -> list[dict[str, Any]]:
        """Get all chunks for a document."""
        try:
            results = await self.pinecone.query(
                vector=[0.0] * settings.embedding_dimension,
                top_k=1000,
                namespace=namespace,
                filter={"document_id": document_id}
            )
            return results
        except Exception as e:
            raise RetrievalError(f"Failed to get chunks: {str(e)}")


retriever_service = RetrieverService()
