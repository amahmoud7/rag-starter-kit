"""
Reranker service for improving retrieval results.
"""

from typing import Any
from app.config import settings
from app.models.document import DocumentSearchResult
from app.services.rag.embedder import embedding_service


class RerankerService:
    """Reranks retrieval results using cross-encoder or heuristics."""
    
    def __init__(self):
        self._cross_encoder = None
    
    async def rerank(
        self,
        query: str,
        results: list[DocumentSearchResult],
        top_k: int | None = None
    ) -> list[DocumentSearchResult]:
        """
        Rerank search results for better relevance.
        
        Args:
            query: Original query
            results: Initial search results
            top_k: Number of results to return after reranking
            
        Returns:
            Reranked list of results
        """
        top_k = top_k or settings.rerank_top_k
        
        if not results:
            return []
        
        scored_results = await self._compute_rerank_scores(query, results)
        
        scored_results.sort(key=lambda x: x[1], reverse=True)
        
        reranked = [r for r, _ in scored_results[:top_k]]
        return reranked
    
    async def _compute_rerank_scores(
        self,
        query: str,
        results: list[DocumentSearchResult]
    ) -> list[tuple[DocumentSearchResult, float]]:
        """Compute reranking scores using multiple signals."""
        scored = []
        
        query_lower = query.lower()
        query_terms = set(query_lower.split())
        
        for result in results:
            content_lower = result.content.lower()
            
            base_score = result.score
            
            term_overlap = sum(1 for term in query_terms if term in content_lower)
            term_bonus = term_overlap * 0.05
            
            exact_match_bonus = 0.1 if query_lower in content_lower else 0
            
            length_factor = min(len(result.content) / 1000, 1.0) * 0.05
            
            final_score = base_score + term_bonus + exact_match_bonus + length_factor
            scored.append((result, final_score))
        
        return scored
    
    async def deduplicate(
        self,
        results: list[DocumentSearchResult],
        similarity_threshold: float = 0.9
    ) -> list[DocumentSearchResult]:
        """Remove near-duplicate chunks from results."""
        if len(results) <= 1:
            return results
        
        unique_results = [results[0]]
        
        for result in results[1:]:
            is_duplicate = False
            for unique in unique_results:
                if unique.document_id == result.document_id:
                    overlap = self._compute_text_overlap(
                        unique.content, result.content
                    )
                    if overlap > similarity_threshold:
                        is_duplicate = True
                        break
            
            if not is_duplicate:
                unique_results.append(result)
        
        return unique_results
    
    def _compute_text_overlap(self, text1: str, text2: str) -> float:
        """Compute Jaccard similarity between two texts."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0


reranker_service = RerankerService()
