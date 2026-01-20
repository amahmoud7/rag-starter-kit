"""
Case extraction service for extracting structured data from documents.
"""

import json
from typing import Any

from app.services.llm.claude import claude_service
from app.services.llm.prompts import CASE_EXTRACTION_SYSTEM_PROMPT
from app.db.supabase import CaseRepository, CaseDocumentRepository, DocumentRepository
from app.models.case import CaseCreate, ExtractedCaseData, CaseType


class CaseExtractor:
    """Extracts case information from legal documents."""
    
    def __init__(self):
        self.case_repo = CaseRepository()
        self.case_doc_repo = CaseDocumentRepository()
        self.doc_repo = DocumentRepository()
    
    async def extract_from_text(self, document_text: str) -> ExtractedCaseData:
        """Extract case data from document text using Claude."""
        truncated_text = document_text[:15000]
        
        response = await claude_service.generate(
            query=f"""Extract case information from this document:

{truncated_text}""",
            system_prompt=CASE_EXTRACTION_SYSTEM_PROMPT,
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
            
            case_type = None
            if data.get("case_type"):
                try:
                    case_type = CaseType(data["case_type"])
                except ValueError:
                    case_type = CaseType.OTHER
            
            return ExtractedCaseData(
                case_name=data.get("case_name"),
                case_number=data.get("case_number"),
                case_type=case_type,
                client_name=data.get("client_name"),
                opposing_party=data.get("opposing_party"),
                date_opened=data.get("date_opened"),
                key_dates=data.get("key_dates", {}),
                financial_data=data.get("financial_data", {}),
                parties=data.get("parties", []),
                confidence_score=data.get("confidence_score", 0.0)
            )
            
        except json.JSONDecodeError:
            return ExtractedCaseData(confidence_score=0.0)
    
    async def link_to_existing_case(self, extracted: ExtractedCaseData) -> str | None:
        """Find matching case by case number."""
        if not extracted.case_number:
            return None
        
        existing = await self.case_repo.get_by_case_number(extracted.case_number)
        if existing:
            return existing["id"]
        
        return None
    
    async def create_case_from_extraction(
        self,
        extracted: ExtractedCaseData,
        user_id: str
    ) -> str:
        """Create a new case from extracted data."""
        case_data = {
            "case_name": extracted.case_name or "Untitled Case",
            "case_number": extracted.case_number,
            "case_type": extracted.case_type.value if extracted.case_type else "other",
            "client_name": extracted.client_name,
            "opposing_party": extracted.opposing_party,
            "date_opened": extracted.date_opened,
            "status": "active"
        }
        
        if extracted.financial_data:
            if "estimated_value" in extracted.financial_data:
                case_data["estimated_value"] = extracted.financial_data["estimated_value"]
            if "medical_expenses" in extracted.financial_data:
                case_data["total_medical_expenses"] = extracted.financial_data["medical_expenses"]
        
        result = await self.case_repo.create(case_data)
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
                "case_id": None,
                "status": "low_confidence",
                "extracted_data": extracted.model_dump()
            }
        
        case_id = await self.link_to_existing_case(extracted)
        
        if not case_id and extracted.case_name:
            case_id = await self.create_case_from_extraction(extracted, user_id)
        
        if case_id:
            await self.case_doc_repo.create({
                "case_id": case_id,
                "document_id": document_id,
                "document_role": "other",
                "extracted_data": extracted.model_dump()
            })
        
        return {
            "case_id": case_id,
            "status": "linked" if case_id else "no_case_created",
            "extracted_data": extracted.model_dump()
        }


case_extractor = CaseExtractor()
