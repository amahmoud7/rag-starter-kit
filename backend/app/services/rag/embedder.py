"""
Embedding service for generating vector representations.
"""

from typing import Any
import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.core.exceptions import EmbeddingError


class EmbeddingService:
    """Generates embeddings for text using SentenceTransformers."""
    
    _model: SentenceTransformer | None = None
    
    @classmethod
    def get_model(cls) -> SentenceTransformer:
        """Get or initialize the embedding model."""
        if cls._model is None:
            cls._model = SentenceTransformer(settings.embedding_model)
        return cls._model
    
    async def embed_text(self, text: str) -> list[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            model = self.get_model()
            embedding = model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            raise EmbeddingError(f"Failed to embed text: {str(e)}")
    
    async def embed_batch(
        self,
        texts: list[str],
        batch_size: int = 32,
        show_progress: bool = False
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process at once
            show_progress: Whether to show progress bar
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        try:
            model = self.get_model()
            embeddings = model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=show_progress,
                convert_to_numpy=True
            )
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            raise EmbeddingError(f"Failed to embed batch: {str(e)}")
    
    async def compute_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float]
    ) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score between 0 and 1
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    @property
    def dimension(self) -> int:
        """Get the embedding dimension."""
        return settings.embedding_dimension


embedding_service = EmbeddingService()
