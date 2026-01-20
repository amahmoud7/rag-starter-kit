"""Unit tests for the retriever service."""
import pytest
from unittest.mock import MagicMock, patch


class TestRetriever:
    """Tests for the Retriever class."""

    @pytest.fixture
    def mock_embedder(self):
        """Create a mock embedder."""
        embedder = MagicMock()
        embedder.embed_text.return_value = [0.1] * 384
        return embedder

    @pytest.fixture
    def mock_pinecone(self):
        """Create a mock Pinecone database."""
        pinecone = MagicMock()
        pinecone.query.return_value = {
            "matches": [
                MagicMock(
                    score=0.95,
                    metadata={
                        "document_id": "doc-1",
                        "document_name": "Contract.pdf",
                        "text": "Sample contract text",
                        "chunk_index": 0,
                    },
                ),
                MagicMock(
                    score=0.85,
                    metadata={
                        "document_id": "doc-2",
                        "document_name": "Agreement.pdf",
                        "text": "Sample agreement text",
                        "chunk_index": 1,
                    },
                ),
            ]
        }
        return pinecone

    def test_retrieve_returns_results(self, mock_embedder, mock_pinecone):
        """Test that retrieval returns results."""
        from app.services.rag.retriever import Retriever

        retriever = Retriever(embedder=mock_embedder, pinecone_db=mock_pinecone)
        results = retriever.retrieve("What are the contract terms?")

        assert len(results) == 2
        assert results[0].score == 0.95
        assert results[0].document_name == "Contract.pdf"

    def test_retrieve_with_document_filter(self, mock_embedder, mock_pinecone):
        """Test retrieval with document ID filter."""
        from app.services.rag.retriever import Retriever

        retriever = Retriever(embedder=mock_embedder, pinecone_db=mock_pinecone)
        results = retriever.retrieve(
            "What are the contract terms?",
            document_ids=["doc-1"],
        )

        # Verify filter was passed to Pinecone
        mock_pinecone.query.assert_called_once()
        call_args = mock_pinecone.query.call_args
        assert call_args.kwargs["filter_dict"] == {"document_id": {"$in": ["doc-1"]}}

    def test_retrieve_with_min_score(self, mock_embedder, mock_pinecone):
        """Test retrieval filters by minimum score."""
        from app.services.rag.retriever import Retriever

        retriever = Retriever(embedder=mock_embedder, pinecone_db=mock_pinecone)
        results = retriever.retrieve(
            "What are the contract terms?",
            min_score=0.9,
        )

        # Should only return the result with score >= 0.9
        assert len(results) == 1
        assert results[0].score >= 0.9

    def test_retrieve_with_top_k(self, mock_embedder, mock_pinecone):
        """Test retrieval respects top_k limit."""
        from app.services.rag.retriever import Retriever

        retriever = Retriever(embedder=mock_embedder, pinecone_db=mock_pinecone)
        results = retriever.retrieve(
            "What are the contract terms?",
            top_k=1,
        )

        # top_k is passed to Pinecone
        mock_pinecone.query.assert_called_once()
        assert mock_pinecone.query.call_args.kwargs["top_k"] == 1

    def test_retrieve_handles_empty_results(self, mock_embedder, mock_pinecone):
        """Test retrieval handles empty results gracefully."""
        from app.services.rag.retriever import Retriever

        mock_pinecone.query.return_value = {"matches": []}

        retriever = Retriever(embedder=mock_embedder, pinecone_db=mock_pinecone)
        results = retriever.retrieve("Nonexistent query")

        assert results == []
