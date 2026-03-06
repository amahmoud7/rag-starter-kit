"""
Main RAG pipeline orchestrating document processing and retrieval.
"""

import uuid
from typing import Any

from app.config import settings
from app.db.vector_db import PineconeRepository
from app.db.supabase import DocumentRepository
from app.services.rag.processor import DocumentProcessor
from app.services.rag.chunker import DocumentChunker
from app.services.rag.embedder import embedding_service
from app.services.rag.retriever import retriever_service
from app.services.rag.reranker import reranker_service
from app.models.document import Document, DocumentStatus, DocumentChunk, DocumentSearchResult


class RAGPipeline:
    """
    Main RAG pipeline for processing documents and answering queries.
    """
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.chunker = DocumentChunker()
        self.pinecone = PineconeRepository()
        self.doc_repo = DocumentRepository()
    
    async def index_document(
        self,
        document_id: str,
        file_path: str,
        document_type: str = "general"
    ) -> int:
        """
        Process and index a document.
        
        Args:
            document_id: ID of the document
            file_path: Path to the document file
            document_type: Type for namespace selection
            
        Returns:
            Number of chunks indexed
        """
        await self.doc_repo.update(document_id, {"status": DocumentStatus.PROCESSING.value})
        
        try:
            text, metadata = await self.processor.process(file_path)
            
            chunks = self.chunker.chunk(text, document_id)
            
            if not chunks:
                await self.doc_repo.update(document_id, {
                    "status": DocumentStatus.INDEXED.value,
                    "chunk_count": 0
                })
                return 0
            
            chunk_texts = [c.content for c in chunks]
            embeddings = await embedding_service.embed_batch(chunk_texts)
            
            doc_data = await self.doc_repo.get_by_id(document_id)
            doc_name = doc_data.get("name", "") if doc_data else ""
            
            vectors = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                vector_id = f"{document_id}_{i}"
                vectors.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": {
                        "document_id": document_id,
                        "document_name": doc_name,
                        "chunk_index": i,
                        "content": chunk.content[:1000],
                        "token_count": chunk.token_count
                    }
                })
            
            namespace = self.pinecone.get_namespace(document_type)
            await self.pinecone.upsert_vectors(vectors, namespace)
            
            await self.doc_repo.update(document_id, {
                "status": DocumentStatus.INDEXED.value,
                "chunk_count": len(chunks),
                "metadata": metadata.model_dump()
            })
            
            return len(chunks)
            
        except Exception as e:
            await self.doc_repo.update(document_id, {
                "status": DocumentStatus.FAILED.value
            })
            raise
    
    async def query(
        self,
        query: str,
        document_ids: list[str] | None = None,
        document_types: list[str] | None = None,
        top_k: int = 5
    ) -> list[DocumentSearchResult]:
        """
        Query the RAG system for relevant documents.
        
        Args:
            query: User query
            document_ids: Optional filter by document IDs
            document_types: Optional filter by document types
            top_k: Number of results to return
            
        Returns:
            List of relevant document chunks
        """
        results = await retriever_service.retrieve(
            query=query,
            top_k=settings.retrieval_top_k,
            document_ids=document_ids,
            document_types=document_types
        )
        
        results = await reranker_service.deduplicate(results)
        
        results = await reranker_service.rerank(
            query=query,
            results=results,
            top_k=top_k
        )
        
        return results
    
    async def delete_document(self, document_id: str) -> None:
        """Remove a document from the index."""
        await self.pinecone.delete_by_document(document_id)
    
    async def get_context_for_query(
        self,
        query: str,
        document_ids: list[str] | None = None,
        max_tokens: int = 3000
    ) -> tuple[str, list[DocumentSearchResult]]:
        """
        Get formatted context for LLM from query results.
        
        Args:
            query: User query
            document_ids: Optional document filter
            max_tokens: Maximum tokens for context
            
        Returns:
            Tuple of (formatted_context, source_results)
        """
        results = await self.query(query, document_ids=document_ids)
        
        context_parts = []
        total_tokens = 0
        included_results = []
        
        for result in results:
            chunk_tokens = len(result.content.split()) * 1.3
            if total_tokens + chunk_tokens > max_tokens:
                break
            
            context_parts.append(
                f"[Source: {result.document_name}, Section {result.chunk_index + 1}]\n"
                f"{result.content}"
            )
            total_tokens += chunk_tokens
            included_results.append(result)
        
        context = "\n\n---\n\n".join(context_parts)
        return context, included_results


rag_pipeline = RAGPipeline()
