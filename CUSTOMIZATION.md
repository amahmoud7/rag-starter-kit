# Customization Guide

This guide walks you through adapting the RAG Starter Kit for your specific domain.

## Quick Start: 8 Files to Customize

To adapt this template for your domain, modify these files in order:

### 1. System Prompts — `backend/app/services/llm/prompts.py`

This is the **most impactful** file to customize. It defines how the AI assistant behaves.

- `ASSISTANT_SYSTEM_PROMPT` — Main persona and behavior rules
- `SQL_GENERATION_SYSTEM_PROMPT` — Database schema and query examples
- `ENTITY_EXTRACTION_SYSTEM_PROMPT` — What structured data to extract from documents

**Example**: For a service report system, change the assistant prompt to:
> "You are an AI assistant for field service analytics at a semiconductor equipment company..."

### 2. Document Chunker — `backend/app/services/rag/chunker.py`

Update `SECTION_PATTERNS` to match your document structure.

**Example** section patterns:
- **Legal**: `ARTICLE`, `Section`, `WHEREAS`, `IN WITNESS WHEREOF`
- **Service**: `Issue Description`, `Resolution`, `Parts Used`, `Root Cause`
- **Medical**: `Assessment`, `Plan`, `Diagnosis`, `Medications`

### 3. Domain Models — `backend/app/models/entity.py`

Rename and extend the `Entity` model with your domain's fields.

**Example** for a service report domain:
```python
class EntityType(str, Enum):
    SERVICE_REPORT = "service_report"
    MAINTENANCE_MANUAL = "maintenance_manual"
    TECHNICAL_BULLETIN = "technical_bulletin"
```

### 4. Entity Extraction — `backend/app/services/extraction/entity_extractor.py`

Customize what fields the LLM extracts from documents.

### 5. Document Types — `backend/app/models/document.py`

Update `DocumentType` enum with your domain's document categories.

### 6. Vector Namespaces — `backend/app/db/vector_db.py`

Update `PineconeRepository.NAMESPACES` to match your document types.

### 7. Roles & Permissions — `backend/app/core/permissions.py`

Update `UserRole` enum and `ROLE_PERMISSIONS` mapping.

**Example** roles:
- **Legal**: Admin, Lawyer, Paralegal
- **Service**: Admin, FSE, Manager
- **Medical**: Admin, Doctor, Nurse

### 8. Query Router — `backend/app/services/query/text_to_sql.py`

Update `STRUCTURED_INDICATORS` and `DOCUMENT_INDICATORS` with domain-specific keywords.

---

## Frontend Customization

### Branding
- Update app name in `frontend/src/routes/+page.svelte`
- Update navigation labels in `frontend/src/routes/+layout.svelte`
- Customize Tailwind colors in `frontend/tailwind.config.js` (`brand-*` palette)

### Environment
- Set `VITE_API_URL` to your backend URL in `frontend/.env`

---

## Infrastructure Customization

### `.env` Configuration
Copy `backend/.env.example` to `backend/.env` and fill in:
1. **Always change**: JWT_SECRET, SUPABASE_URL/KEY, PINECONE_API_KEY, ANTHROPIC_API_KEY
2. **Per domain**: APP_NAME, PINECONE_INDEX, CHUNK_SIZE, EMBEDDING_MODEL
3. **Optional**: AWS S3 credentials (falls back to local storage)

### Database Schema
Apply `docs/schema.sql` to your Supabase project, then customize the entity tables.

### Docker
```bash
docker-compose up -d    # Start both backend and frontend
docker-compose logs -f  # View logs
```

---

## Adding New Features

### New API Endpoints
1. Create model in `backend/app/models/`
2. Add repository in `backend/app/db/supabase.py`
3. Create route in `backend/app/api/routes/`
4. Register router in `backend/app/main.py`

### New Document Processors
Extend `DocumentProcessor` in `backend/app/services/rag/processor.py` to handle new file types.

### New LLM Providers
Add a new service in `backend/app/services/llm/` following the pattern in `claude.py`.
