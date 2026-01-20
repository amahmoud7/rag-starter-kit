"""
Unit tests for the legal document chunker.
"""

import pytest
from app.services.rag.chunker import LegalChunker, Chunk


class TestLegalChunker:
    """Tests for LegalChunker class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.chunker = LegalChunker(chunk_size=200, chunk_overlap=50, min_chunk_size=20)
    
    def test_init_with_defaults(self):
        """Test chunker initialization with default settings."""
        chunker = LegalChunker()
        assert chunker.chunk_size == 600
        assert chunker.chunk_overlap == 100
        assert chunker.min_chunk_size == 100
    
    def test_init_with_custom_settings(self):
        """Test chunker initialization with custom settings."""
        assert self.chunker.chunk_size == 200
        assert self.chunker.chunk_overlap == 50
    
    def test_chunk_simple_text(self):
        """Test chunking of simple text."""
        text = "This is a simple paragraph for testing."
        chunks = self.chunker.chunk(text, "doc-1")
        
        assert len(chunks) >= 1
        assert all(isinstance(c, Chunk) for c in chunks)
    
    def test_chunk_with_sections(self, sample_legal_text):
        """Test chunking of text with legal sections."""
        chunks = self.chunker.chunk(sample_legal_text, "doc-1")
        
        assert len(chunks) > 0
        # Verify chunk metadata
        for chunk in chunks:
            assert "document_id" in chunk.metadata
            assert chunk.metadata["document_id"] == "doc-1"
    
    def test_is_section_header(self):
        """Test section header detection."""
        assert self.chunker._is_section_header("ARTICLE I - DEFINITIONS")
        assert self.chunker._is_section_header("Section 1.1")
        assert self.chunker._is_section_header("1. Introduction")
        assert not self.chunker._is_section_header("Regular paragraph text")
    
    def test_estimate_tokens(self):
        """Test token estimation."""
        text = "This is a test sentence with about ten words."
        tokens = self.chunker._estimate_tokens(text)
        
        # Roughly 4 chars per token
        expected = len(text) // 4
        assert tokens == expected
    
    def test_preserve_citations(self):
        """Test legal citation extraction."""
        text = "See 42 U.S.C. § 1983 and 28 C.F.R. § 35.130"
        citations = self.chunker.preserve_citations(text)
        
        assert len(citations) >= 1
    
    def test_empty_text(self):
        """Test chunking of empty text."""
        chunks = self.chunker.chunk("", "doc-1")
        assert len(chunks) == 0
    
    def test_chunk_indices_sequential(self, sample_legal_text):
        """Test that chunk indices are sequential."""
        chunks = self.chunker.chunk(sample_legal_text, "doc-1")
        
        for i, chunk in enumerate(chunks):
            assert chunk.index == i
