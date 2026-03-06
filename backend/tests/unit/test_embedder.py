"""Unit tests for the embedding service."""
import pytest
from unittest.mock import patch, MagicMock
import numpy as np


class TestEmbeddingService:
    """Tests for the EmbeddingService class."""

    @pytest.fixture
    def mock_model(self):
        """Create a mock SentenceTransformer model."""
        with patch("app.services.rag.embedder.SentenceTransformer") as mock:
            model_instance = MagicMock()
            # Return numpy array of correct dimension
            model_instance.encode.return_value = np.array([0.1] * 384)
            model_instance.get_sentence_embedding_dimension.return_value = 384
            mock.return_value = model_instance
            yield model_instance

    @pytest.mark.asyncio
    async def test_embed_single_text(self, mock_model):
        """Test embedding a single text."""
        from app.services.rag.embedder import EmbeddingService

        # Reset the class-level model to force reload
        EmbeddingService._model = None

        embedder = EmbeddingService()
        result = await embedder.embed_text("Sample text")

        assert isinstance(result, list)
        assert len(result) == 384
        mock_model.encode.assert_called_once()

    @pytest.mark.asyncio
    async def test_embed_batch_texts(self, mock_model):
        """Test embedding multiple texts in batch."""
        from app.services.rag.embedder import EmbeddingService

        EmbeddingService._model = None

        # Return batch of embeddings
        mock_model.encode.return_value = np.array([[0.1] * 384, [0.2] * 384])

        embedder = EmbeddingService()
        texts = ["First text", "Second text"]
        result = await embedder.embed_batch(texts)

        assert len(result) == 2
        assert all(len(emb) == 384 for emb in result)

    @pytest.mark.asyncio
    async def test_embed_empty_batch(self, mock_model):
        """Test embedding empty batch returns empty list."""
        from app.services.rag.embedder import EmbeddingService

        EmbeddingService._model = None

        embedder = EmbeddingService()
        result = await embedder.embed_batch([])

        assert result == []
        mock_model.encode.assert_not_called()

    def test_get_dimension(self, mock_model):
        """Test getting embedding dimension."""
        from app.services.rag.embedder import EmbeddingService

        EmbeddingService._model = None

        embedder = EmbeddingService()
        dim = embedder.dimension

        assert dim == 384

    def test_model_lazy_loading(self, mock_model):
        """Test that model is lazily loaded."""
        from app.services.rag.embedder import EmbeddingService

        EmbeddingService._model = None

        embedder = EmbeddingService()
        # Model should not be loaded yet
        # Access the model via get_model()
        _ = embedder.get_model()
        # Now it should be loaded
        assert EmbeddingService._model is not None
