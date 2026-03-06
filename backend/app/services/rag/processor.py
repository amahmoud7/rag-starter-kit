"""
Document processor for extracting text from various file formats.
"""

import asyncio
import logging
import os
from pathlib import Path
from typing import BinaryIO

import pdfplumber
from docx import Document as DocxDocument

from app.config import settings
from app.core.exceptions import DocumentProcessingError, UnsupportedDocumentTypeError
from app.models.document import DocumentMetadata

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Extracts text and metadata from documents."""

    SUPPORTED_TYPES = {".pdf", ".docx", ".doc", ".txt"}

    async def process(self, file_path: str) -> tuple[str, DocumentMetadata]:
        """
        Process a document and extract text and metadata.

        Args:
            file_path: Path to the document file

        Returns:
            Tuple of (extracted_text, metadata)
        """
        path = Path(file_path)
        extension = path.suffix.lower()

        if extension not in self.SUPPORTED_TYPES:
            raise UnsupportedDocumentTypeError(extension)

        try:
            if extension == ".pdf":
                text, metadata = await self._process_pdf(file_path)
            elif extension in (".docx", ".doc"):
                text, metadata = await self._process_docx(file_path)
            elif extension == ".txt":
                text, metadata = await self._process_txt(file_path)
            else:
                raise UnsupportedDocumentTypeError(extension)

            metadata.word_count = len(text.split())
            logger.info("Processed %s: %d words extracted", path.name, metadata.word_count)
            return text, metadata

        except Exception as e:
            if isinstance(e, (UnsupportedDocumentTypeError, DocumentProcessingError)):
                raise
            logger.error("Failed to process %s: %s", path.name, e)
            raise DocumentProcessingError(path.name, str(e))

    async def _process_pdf(self, file_path: str) -> tuple[str, DocumentMetadata]:
        """Extract text and metadata from PDF."""
        def _extract():
            text_parts = []
            metadata = DocumentMetadata()
            with pdfplumber.open(file_path) as pdf:
                metadata.page_count = len(pdf.pages)
                if pdf.metadata:
                    metadata.title = pdf.metadata.get("Title")
                    metadata.author = pdf.metadata.get("Author")
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            return "\n\n".join(text_parts), metadata

        return await asyncio.to_thread(_extract)

    async def _process_docx(self, file_path: str) -> tuple[str, DocumentMetadata]:
        """Extract text and metadata from DOCX."""
        def _extract():
            doc = DocxDocument(file_path)
            metadata = DocumentMetadata()
            core_props = doc.core_properties
            if core_props:
                metadata.title = core_props.title
                metadata.author = core_props.author
                if core_props.created:
                    metadata.created_date = core_props.created
            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)
            metadata.page_count = len(doc.sections)
            return "\n\n".join(text_parts), metadata

        return await asyncio.to_thread(_extract)

    async def _process_txt(self, file_path: str) -> tuple[str, DocumentMetadata]:
        """Extract text from plain text file."""
        def _extract():
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            metadata = DocumentMetadata()
            metadata.page_count = 1
            return text, metadata

        return await asyncio.to_thread(_extract)

    async def process_file_object(
        self,
        file: BinaryIO,
        filename: str,
        temp_dir: str | None = None
    ) -> tuple[str, DocumentMetadata]:
        """
        Process an uploaded file object.

        Args:
            file: File-like object
            filename: Original filename
            temp_dir: Directory for temporary files

        Returns:
            Tuple of (extracted_text, metadata)
        """
        temp_dir = temp_dir or settings.local_storage_path
        os.makedirs(temp_dir, exist_ok=True)

        temp_path = os.path.join(temp_dir, f"temp_{filename}")

        try:
            content = await asyncio.to_thread(file.read)
            await asyncio.to_thread(Path(temp_path).write_bytes, content)
            return await self.process(temp_path)
        finally:
            if os.path.exists(temp_path):
                await asyncio.to_thread(os.remove, temp_path)
