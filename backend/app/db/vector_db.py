"""
Pinecone client for vector database operations.
"""

from typing import Any, Optional
from pinecone import Pinecone, ServerlessSpec

from app.config import settings


_pinecone_client: Optional[Pinecone] = None
_pinecone_index = None


async def init_pinecone() -> None:
    """Initialize the Pinecone client and ensure index exists."""
    global _pinecone_client, _pinecone_index
    
    if not settings.pinecone_api_key:
        print("Warning: Pinecone API key not configured")
        return
    
    _pinecone_client = Pinecone(api_key=settings.pinecone_api_key)
    
    # Check if index exists, create if not
    existing_indexes = [idx.name for idx in _pinecone_client.list_indexes()]
    
    if settings.pinecone_index not in existing_indexes:
        print(f"Creating Pinecone index: {settings.pinecone_index}")
        _pinecone_client.create_index(
            name=settings.pinecone_index,
            dimension=settings.embedding_dimension,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )
    
    _pinecone_index = _pinecone_client.Index(settings.pinecone_index)
    print(f"Pinecone index '{settings.pinecone_index}' initialized")


def get_pinecone():
    """Get the Pinecone index instance."""
    if _pinecone_index is None:
        raise RuntimeError("Pinecone not initialized. Call init_pinecone() first.")
    return _pinecone_index


class PineconeRepository:
    """Repository for Pinecone vector operations."""
    
    NAMESPACES = {
        "contracts": "contracts",
        "case_files": "case_files",
        "corporate": "corporate",
        "compliance": "compliance",
        "general": "general",
    }
    
    @property
    def index(self):
        return get_pinecone()
    
    def get_namespace(self, document_type: str) -> str:
        """Get namespace for document type."""
        return self.NAMESPACES.get(document_type, "general")
    
    async def upsert_vectors(
        self,
        vectors: list[dict[str, Any]],
        namespace: str = "general"
    ) -> int:
        """
        Upsert vectors to Pinecone.
        
        Args:
            vectors: List of dicts with 'id', 'values', and optional 'metadata'
            namespace: Namespace to upsert to
            
        Returns:
            Number of vectors upserted
        """
        if not vectors:
            return 0
        
        # Batch upsert in chunks of 100
        batch_size = 100
        total_upserted = 0
        
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch, namespace=namespace)
            total_upserted += len(batch)
        
        return total_upserted
    
    async def query(
        self,
        vector: list[float],
        top_k: int = 10,
        namespace: str | None = None,
        filter: dict[str, Any] | None = None,
        include_metadata: bool = True,
        include_values: bool = False
    ) -> list[dict[str, Any]]:
        """
        Query similar vectors.
        
        Args:
            vector: Query vector
            top_k: Number of results to return
            namespace: Namespace to search (None for all)
            filter: Metadata filter
            include_metadata: Include metadata in results
            include_values: Include vectors in results
            
        Returns:
            List of matches with id, score, and optional metadata/values
        """
        results = self.index.query(
            vector=vector,
            top_k=top_k,
            namespace=namespace or "",
            filter=filter,
            include_metadata=include_metadata,
            include_values=include_values
        )
        
        return [
            {
                "id": match.id,
                "score": match.score,
                "metadata": match.metadata if include_metadata else None,
                "values": match.values if include_values else None
            }
            for match in results.matches
        ]
    
    async def query_multiple_namespaces(
        self,
        vector: list[float],
        namespaces: list[str],
        top_k: int = 10,
        filter: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """
        Query across multiple namespaces and merge results.
        
        Args:
            vector: Query vector
            namespaces: List of namespaces to search
            top_k: Number of results per namespace
            filter: Metadata filter
            
        Returns:
            Merged and sorted results from all namespaces
        """
        all_results = []
        
        for namespace in namespaces:
            results = await self.query(
                vector=vector,
                top_k=top_k,
                namespace=namespace,
                filter=filter
            )
            for result in results:
                result["namespace"] = namespace
            all_results.extend(results)
        
        # Sort by score and return top_k
        all_results.sort(key=lambda x: x["score"], reverse=True)
        return all_results[:top_k]
    
    async def delete_by_document(
        self,
        document_id: str,
        namespace: str | None = None
    ) -> None:
        """
        Delete all vectors for a document.
        
        Args:
            document_id: Document ID to delete vectors for
            namespace: Namespace to delete from (None for all)
        """
        if namespace:
            self.index.delete(
                filter={"document_id": document_id},
                namespace=namespace
            )
        else:
            # Delete from all namespaces
            for ns in self.NAMESPACES.values():
                self.index.delete(
                    filter={"document_id": document_id},
                    namespace=ns
                )
    
    async def delete_vectors(
        self,
        ids: list[str],
        namespace: str = "general"
    ) -> None:
        """
        Delete vectors by ID.
        
        Args:
            ids: List of vector IDs to delete
            namespace: Namespace to delete from
        """
        self.index.delete(ids=ids, namespace=namespace)
    
    async def get_stats(self) -> dict[str, Any]:
        """Get index statistics."""
        stats = self.index.describe_index_stats()
        return {
            "total_vector_count": stats.total_vector_count,
            "dimension": stats.dimension,
            "namespaces": {
                ns: {"vector_count": info.vector_count}
                for ns, info in stats.namespaces.items()
            }
        }
    
    async def fetch_vectors(
        self,
        ids: list[str],
        namespace: str = "general"
    ) -> dict[str, Any]:
        """
        Fetch vectors by ID.
        
        Args:
            ids: List of vector IDs to fetch
            namespace: Namespace to fetch from
            
        Returns:
            Dict mapping id to vector data
        """
        response = self.index.fetch(ids=ids, namespace=namespace)
        return {
            id: {
                "id": vec.id,
                "values": vec.values,
                "metadata": vec.metadata
            }
            for id, vec in response.vectors.items()
        }
