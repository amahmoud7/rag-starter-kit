"""Unit tests for the retriever service."""
import pytest
from unittest.mock import MagicMock, patch, AsyncMock


class TestRetrieverService:
    """Tests for the RetrieverService class."""

    @pytest.fixture
    def mock_embedder(self):
        """Create a mock embedder."""
        embedder = MagicMock()
        embedder.embed_text = AsyncMock(return_value=[0.1] * 384)
        return embedder

    @pytest.fixture
    def mock_pinecone(self):
        """Create a mock Pinecone repository."""
        pinecone = MagicMock()
        pinecone.query = AsyncMock(return_value=[
            {
                "id": "doc-1_0",
                "score": 0.95,
                "metadata": {
                    "document_id": "doc-1",
                    "document_name": "Contract.pdf",
                    "content": "Sample contract text",
                    "chunk_index": 0,
                },
            },
            {
                "id": "doc-2_1",
                "score": 0.85,
                "metadata": {
                    "document_id": "doc-2",
                    "document_name": "Agreement.pdf",
                    "content": "Sample agreement text",
                    "chunk_index": 1,
                },
            },
        ])
        return pinecone

    @pytest.mark.asyncio
    async def test_retrieve_returns_results(self, mock_embedder, mock_pinecone):
        """Test that retrieval returns results."""
        with patch("app.services.rag.retriever.embedding_service", mock_embedder), \
             patch("app.services.rag.retriever.PineconeRepository", return_value=mock_pinecone):
            from app.services.rag.retriever import RetrieverService

            retriever = RetrieverService()
            retriever.pinecone = mock_pinecone
            results = await retriever.retrieve("What are the contract terms?")

            assert len(results) == 2
            assert results[0].score == 0.95
            assert results[0].document_name == "Contract.pdf"

    @pytest.mark.asyncio
    async def test_retrieve_with_document_filter(self, mock_embedder, mock_pinecone):
        """Test retrieval with document ID filter."""
        with patch("app.services.rag.retriever.embedding_service", mock_embedder), \
             patch("app.services.rag.retriever.PineconeRepository", return_value=mock_pinecone):
            from app.services.rag.retriever import RetrieverService

            retriever = RetrieverService()
            retriever.pinecone = mock_pinecone
            results = await retriever.retrieve(
                "What are the contract terms?",
                document_ids=["doc-1"],
            )

            # Verify filter was passed to Pinecone query
            mock_pinecone.query.assert_called_once()
            call_kwargs = mock_pinecone.query.call_args.kwargs
            assert call_kwargs["filter"] == {"document_id": {"$in": ["doc-1"]}}

    @pytest.mark.asyncio
    async def test_retrieve_with_min_score(self, mock_embedder, mock_pinecone):
        """Test retrieval filters by minimum score."""
        with patch("app.services.rag.retriever.embedding_service", mock_embedder), \
             patch("app.services.rag.retriever.PineconeRepository", return_value=mock_pinecone):
            from app.services.rag.retriever import RetrieverService

            retriever = RetrieverService()
            retriever.pinecone = mock_pinecone
            results = await retriever.retrieve(
                "What are the contract terms?",
                min_score=0.9,
            )

            # Should only return the result with score >= 0.9
            assert len(results) == 1
            assert results[0].score >= 0.9

    @pytest.mark.asyncio
    async def test_retrieve_handles_empty_results(self, mock_embedder, mock_pinecone):
        """Test retrieval handles empty results gracefully."""
        mock_pinecone.query = AsyncMock(return_value=[])

        with patch("app.services.rag.retriever.embedding_service", mock_embedder), \
             patch("app.services.rag.retriever.PineconeRepository", return_value=mock_pinecone):
            from app.services.rag.retriever import RetrieverService

            retriever = RetrieverService()
            retriever.pinecone = mock_pinecone
            results = await retriever.retrieve("Nonexistent query")

            assert results == []
