"""
Unit tests for the document chunker.
"""

import pytest
from app.services.rag.chunker import DocumentChunker, Chunk


class TestDocumentChunker:
    """Tests for DocumentChunker class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.chunker = DocumentChunker(chunk_size=200, chunk_overlap=50, min_chunk_size=20)

    def test_init_with_defaults(self):
        """Test chunker initialization with default settings."""
        chunker = DocumentChunker()
        assert chunker.chunk_size == 600
        assert chunker.chunk_overlap == 100
        assert chunker.min_chunk_size == 100

    def test_init_with_custom_settings(self):
        """Test chunker initialization with custom settings."""
        assert self.chunker.chunk_size == 200
        assert self.chunker.chunk_overlap == 50

    def test_chunk_simple_text(self):
        """Test chunking of simple text."""
        text = "This is a simple paragraph for testing. " * 10
        chunks = self.chunker.chunk(text, "doc-1")

        assert len(chunks) >= 1
        assert all(isinstance(c, Chunk) for c in chunks)

    def test_chunk_with_sections(self, sample_legal_text):
        """Test chunking of text with document sections."""
        chunks = self.chunker.chunk(sample_legal_text, "doc-1")

        assert len(chunks) > 0
        for chunk in chunks:
            assert "document_id" in chunk.metadata
            assert chunk.metadata["document_id"] == "doc-1"

    def test_is_section_header(self):
        """Test section header detection."""
        assert self.chunker._is_section_header("Section 1.1")
        assert self.chunker._is_section_header("1. Introduction")
        assert self.chunker._is_section_header("# Main Heading")
        assert not self.chunker._is_section_header("Regular paragraph text")

    def test_estimate_tokens(self):
        """Test token estimation."""
        text = "This is a test sentence with about ten words."
        tokens = self.chunker._estimate_tokens(text)

        expected = len(text) // 4
        assert tokens == expected

    def test_empty_text(self):
        """Test chunking of empty text."""
        chunks = self.chunker.chunk("", "doc-1")
        assert len(chunks) == 0

    def test_chunk_indices_sequential(self, sample_legal_text):
        """Test that chunk indices are sequential."""
        chunks = self.chunker.chunk(sample_legal_text, "doc-1")

        for i, chunk in enumerate(chunks):
            assert chunk.index == i
