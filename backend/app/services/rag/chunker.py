"""
Document chunker for RAG pipeline.
Splits documents into semantically meaningful chunks preserving structure.

CUSTOMIZATION: Update SECTION_PATTERNS to match your domain's document structure.
Examples:
  - Legal: ARTICLE, Section, WHEREAS, IN WITNESS WHEREOF
  - Technical: Chapter, Procedure, Step, WARNING, NOTE
  - Service: Issue Description, Resolution, Root Cause, Parts Used
"""

import re
from typing import Iterator
from dataclasses import dataclass

from app.config import settings


@dataclass
class Chunk:
    """Represents a document chunk."""
    content: str
    index: int
    token_count: int
    metadata: dict


class DocumentChunker:
    """
    Chunks documents while preserving semantic boundaries.

    CUSTOMIZATION: Override SECTION_PATTERNS with patterns that match
    section headers in your domain's documents.
    """

    # CUSTOMIZATION: Replace these patterns with your domain's section markers.
    # Each pattern is a regex that matches the start of a new section.
    SECTION_PATTERNS = [
        r"^(?:CHAPTER|Chapter|SECTION|Section)\s+[IVXLCDM\d]+",  # Numbered sections
        r"^\d+\.\s+[A-Z]",                                        # "1. Title" format
        r"^\([a-z]\)\s+",                                          # "(a) " format
        r"^\d+\.\d+",                                              # "1.1" format
        r"^#{1,6}\s+",                                             # Markdown headers
        r"^[A-Z][A-Z\s]{5,}$",                                    # ALL CAPS headers
    ]

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        min_chunk_size: int = 100
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self.min_chunk_size = min_chunk_size
        self._compiled_patterns = [re.compile(p, re.MULTILINE) for p in self.SECTION_PATTERNS]

    def chunk(self, text: str, document_id: str = "") -> list[Chunk]:
        """
        Split text into chunks preserving document structure.

        Args:
            text: Full document text
            document_id: ID of source document

        Returns:
            List of Chunk objects
        """
        paragraphs = self._split_into_paragraphs(text)
        sections = self._group_into_sections(paragraphs)
        chunks = self._create_chunks_from_sections(sections, document_id)
        return chunks

    def _split_into_paragraphs(self, text: str) -> list[str]:
        """Split text into paragraphs."""
        paragraphs = re.split(r"\n\s*\n", text)
        return [p.strip() for p in paragraphs if p.strip()]

    def _is_section_header(self, text: str) -> bool:
        """Check if text looks like a section header."""
        for pattern in self._compiled_patterns:
            if pattern.match(text.strip()):
                return True
        return False

    def _group_into_sections(self, paragraphs: list[str]) -> list[list[str]]:
        """Group paragraphs into logical sections."""
        sections = []
        current_section = []

        for para in paragraphs:
            if self._is_section_header(para) and current_section:
                sections.append(current_section)
                current_section = [para]
            else:
                current_section.append(para)

        if current_section:
            sections.append(current_section)

        return sections

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count (roughly 4 chars per token)."""
        return len(text) // 4

    def _create_chunks_from_sections(
        self,
        sections: list[list[str]],
        document_id: str
    ) -> list[Chunk]:
        """Create chunks from sections respecting size limits."""
        chunks = []
        chunk_index = 0

        for section in sections:
            section_text = "\n\n".join(section)
            section_tokens = self._estimate_tokens(section_text)

            if section_tokens <= self.chunk_size:
                if section_tokens >= self.min_chunk_size:
                    chunks.append(Chunk(
                        content=section_text,
                        index=chunk_index,
                        token_count=section_tokens,
                        metadata={"document_id": document_id}
                    ))
                    chunk_index += 1
            else:
                sub_chunks = list(self._split_large_section(section, document_id, chunk_index))
                chunks.extend(sub_chunks)
                chunk_index += len(sub_chunks)

        chunks = self._add_overlap(chunks)
        return chunks

    def _split_large_section(
        self,
        paragraphs: list[str],
        document_id: str,
        start_index: int
    ) -> Iterator[Chunk]:
        """Split a large section into smaller chunks."""
        current_chunk = []
        current_tokens = 0
        chunk_index = start_index

        for para in paragraphs:
            para_tokens = self._estimate_tokens(para)

            if current_tokens + para_tokens > self.chunk_size and current_chunk:
                chunk_text = "\n\n".join(current_chunk)
                yield Chunk(
                    content=chunk_text,
                    index=chunk_index,
                    token_count=current_tokens,
                    metadata={"document_id": document_id}
                )
                chunk_index += 1

                overlap_paras = self._get_overlap_content(current_chunk)
                current_chunk = overlap_paras + [para]
                current_tokens = self._estimate_tokens("\n\n".join(current_chunk))
            else:
                current_chunk.append(para)
                current_tokens += para_tokens

        if current_chunk and current_tokens >= self.min_chunk_size:
            chunk_text = "\n\n".join(current_chunk)
            yield Chunk(
                content=chunk_text,
                index=chunk_index,
                token_count=current_tokens,
                metadata={"document_id": document_id}
            )

    def _get_overlap_content(self, paragraphs: list[str]) -> list[str]:
        """Get paragraphs for overlap from end of chunk."""
        overlap_tokens = 0
        overlap_paras = []

        for para in reversed(paragraphs):
            para_tokens = self._estimate_tokens(para)
            if overlap_tokens + para_tokens <= self.chunk_overlap:
                overlap_paras.insert(0, para)
                overlap_tokens += para_tokens
            else:
                break

        return overlap_paras

    def _add_overlap(self, chunks: list[Chunk]) -> list[Chunk]:
        """Add overlap context to chunk metadata."""
        for i, chunk in enumerate(chunks):
            if i > 0:
                chunk.metadata["prev_chunk_id"] = i - 1
            if i < len(chunks) - 1:
                chunk.metadata["next_chunk_id"] = i + 1
        return chunks
