"""
Entity extraction service for extracting structured data from documents.

CUSTOMIZATION: Modify the extraction logic and field mapping
for your domain. For example:
  - Service: extract customer, equipment, issue, resolution, parts
  - Legal: extract case name, parties, dates, financial data
  - Medical: extract patient, diagnosis, treatment, outcomes
"""

import json
import logging
from typing import Any

from app.services.llm.claude import claude_service
from app.services.llm.prompts import ENTITY_EXTRACTION_SYSTEM_PROMPT
from app.db.supabase import CaseRepository, CaseDocumentRepository, DocumentRepository
from app.models.entity import EntityCreate, ExtractedEntityData, EntityType

logger = logging.getLogger(__name__)


class EntityExtractor:
    """Extracts structured entity information from documents."""

    def __init__(self):
        self.entity_repo = CaseRepository()
        self.entity_doc_repo = CaseDocumentRepository()
        self.doc_repo = DocumentRepository()

    async def extract_from_text(self, document_text: str) -> ExtractedEntityData:
        """Extract entity data from document text using LLM."""
        truncated_text = document_text[:15000]

        response = await claude_service.generate(
            query=f"""Extract structured information from this document:

{truncated_text}""",
            system_prompt=ENTITY_EXTRACTION_SYSTEM_PROMPT,
            max_tokens=1000,
            temperature=0.1
        )

        try:
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]

            data = json.loads(response.strip())

            entity_type = None
            if data.get("entity_type"):
                try:
                    entity_type = EntityType(data["entity_type"])
                except ValueError:
                    entity_type = EntityType.OTHER

            return ExtractedEntityData(
                name=data.get("name"),
                entity_number=data.get("entity_number"),
                entity_type=entity_type,
                people=data.get("people", []),
                key_dates=data.get("key_dates", {}),
                metrics=data.get("metrics", {}),
                status=data.get("status"),
                confidence_score=data.get("confidence_score", 0.0)
            )

        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM extraction response as JSON")
            return ExtractedEntityData(confidence_score=0.0)

    async def link_to_existing_entity(self, extracted: ExtractedEntityData) -> str | None:
        """Find matching entity by entity number."""
        if not extracted.entity_number:
            return None

        existing = await self.entity_repo.get_by_case_number(extracted.entity_number)
        if existing:
            return existing["id"]

        return None

    async def create_entity_from_extraction(
        self,
        extracted: ExtractedEntityData,
        user_id: str
    ) -> str:
        """Create a new entity from extracted data."""
        entity_data = {
            "name": extracted.name or "Untitled Entity",
            "entity_number": extracted.entity_number,
            "entity_type": extracted.entity_type.value if extracted.entity_type else "other",
            "status": "active",
            "metadata": {
                "people": extracted.people,
                "key_dates": {k: str(v) for k, v in extracted.key_dates.items()},
                "metrics": extracted.metrics,
            }
        }

        result = await self.entity_repo.create(entity_data)
        return result["id"]

    async def process_document(
        self,
        document_id: str,
        document_text: str,
        user_id: str
    ) -> dict[str, Any]:
        """Full extraction pipeline for a document."""
        extracted = await self.extract_from_text(document_text)

        if extracted.confidence_score < 0.3:
            return {
                "entity_id": None,
                "status": "low_confidence",
                "extracted_data": extracted.model_dump()
            }

        entity_id = await self.link_to_existing_entity(extracted)

        if not entity_id and extracted.name:
            entity_id = await self.create_entity_from_extraction(extracted, user_id)

        if entity_id:
            await self.entity_doc_repo.create({
                "entity_id": entity_id,
                "document_id": document_id,
                "document_role": "other",
                "extracted_data": extracted.model_dump()
            })

        return {
            "entity_id": entity_id,
            "status": "linked" if entity_id else "no_entity_created",
            "extracted_data": extracted.model_dump()
        }


entity_extractor = EntityExtractor()
