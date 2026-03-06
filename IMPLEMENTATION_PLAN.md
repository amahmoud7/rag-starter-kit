# RAG Starter Kit — Implementation Plan

> **Note**: This document was the original architectural specification for LegalSense.
> It has been preserved as an architectural reference. The codebase has since been
> refactored into a domain-agnostic starter kit. See README.md and CUSTOMIZATION.md
> for current documentation.

## Implementation Status

| Component | Status |
|-----------|--------|
| FastAPI backend structure | Implemented |
| Authentication (JWT + RBAC) | Implemented |
| RAG pipeline (chunk → embed → retrieve → rerank) | Implemented |
| Claude API integration + streaming | Implemented |
| Document upload + processing (PDF/DOCX/TXT) | Implemented |
| Text-to-SQL query routing | Implemented |
| Entity extraction from documents | Implemented |
| Chat with source citations | Implemented |
| Saved prompts & routines | Implemented |
| SvelteKit frontend (all pages) | Implemented |
| Local + S3 storage backends | Implemented |
| Rate limiting | Implemented |
| Structured logging | Implemented |
| API versioning (/api/v1) | Implemented |
| Health checks with dependency status | Implemented |
| OpenAI integration | Framework only (not wired) |
| Email notifications | Not implemented |
| Full E2E test suite | Not implemented |

---

## Original Project Spec

---

## Requirements Summary

| Aspect | Choice |
|--------|--------|
| **Document Types** | Mixed practice: Contracts, Case Files, Corporate/Compliance |
| **Frontend** | SvelteKit (modern UI like LOIS) |
| **LLM** | Claude API + OpenAI GPT (configurable) |
| **Vector DB** | Pinecone |
| **Auth** | User accounts with roles (Admin, Lawyer, Paralegal) |
| **Storage** | Local primary, S3 for backups |
| **Deployment** | Hybrid (backend local server, frontend cloud) |
| **Features** | Chat, Document Library, Routines/Automation, Saved Prompts |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Legal RAG System Architecture                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────┐                    ┌────────────────────────────────┐ │
│  │   SvelteKit      │◄──── HTTPS ───────►│   FastAPI Backend              │ │
│  │   Frontend       │                    │   (Local Server)               │ │
│  │   (Vercel)       │                    │                                │ │
│  │                  │                    │   ┌──────────────────────────┐ │ │
│  │  - Chat UI       │                    │   │  RAG Pipeline            │ │ │
│  │  - Library       │                    │   │  - Document Processor    │ │ │
│  │  - Routines      │                    │   │  - Chunking Engine       │ │ │
│  │  - Saved Prompts │                    │   │  - Embedding Service     │ │ │
│  └──────────────────┘                    │   │  - Retrieval + Rerank    │ │ │
│                                          │   └──────────────────────────┘ │ │
│                                          └───────────────┬────────────────┘ │
│                                                          │                  │
│           ┌──────────────────┬───────────────────────────┼─────────────┐    │
│           │                  │                           │             │    │
│           ▼                  ▼                           ▼             ▼    │
│  ┌────────────────┐ ┌────────────────┐ ┌────────────────┐ ┌──────────────┐  │
│  │   Supabase     │ │   Pinecone     │ │  LLM Provider  │ │   AWS S3     │  │
│  │   (PostgreSQL) │ │   (Vectors)    │ │  (Selectable)  │ │   (Backup)   │  │
│  │                │ │                │ │                │ │              │  │
│  │  - Users/Auth  │ │  - Doc chunks  │ │  - Claude API  │ │  - Backups   │  │
│  │  - Chat history│ │  - Embeddings  │ │  - OpenAI GPT  │ │  - Archives  │  │
│  │  - Routines    │ │  - Metadata    │ │  (GPT-4/5.2)   │ │              │  │
│  │  - Documents   │ │                │ │                │ │              │  │
│  └────────────────┘ └────────────────┘ └────────────────┘ └──────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## LLM Provider Configuration

The system supports multiple LLM providers that can be switched via configuration:

### Supported Providers
| Provider | Models | Use Case |
|----------|--------|----------|
| **Anthropic Claude** | claude-3-opus, claude-3-sonnet, claude-3-haiku | Default, excellent for legal reasoning |
| **OpenAI** | gpt-4-turbo, gpt-4o, gpt-5.2 (when available) | Alternative, strong general capability |

### Configuration
```python
# backend/app/config.py
class LLMConfig:
    PROVIDER: str = "claude"  # or "openai"

    # Claude settings
    ANTHROPIC_API_KEY: str
    CLAUDE_MODEL: str = "claude-3-sonnet-20240229"

    # OpenAI settings
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4-turbo"  # or "gpt-5.2" when available
```

### LLM Service Interface
```python
# backend/app/services/llm/base.py
class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, messages: list, context: str) -> str: ...

    @abstractmethod
    async def stream(self, messages: list, context: str) -> AsyncIterator[str]: ...

# Implementations
class ClaudeProvider(LLMProvider): ...
class OpenAIProvider(LLMProvider): ...

# Factory
def get_llm_provider(provider: str = None) -> LLMProvider:
    provider = provider or settings.LLM_PROVIDER
    if provider == "claude":
        return ClaudeProvider()
    elif provider == "openai":
        return OpenAIProvider()
```

---

## Project Structure

```
legal-rag/
├── backend/                     # FastAPI Python backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Environment config
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── auth.py      # Authentication endpoints
│   │   │   │   ├── chat.py      # Chat/completion endpoints
│   │   │   │   ├── documents.py # Document upload/management
│   │   │   │   ├── library.py   # Document library browsing
│   │   │   │   ├── routines.py  # Automated workflows
│   │   │   │   ├── prompts.py   # Saved prompts CRUD
│   │   │   │   └── admin.py     # Admin/backup endpoints
│   │   │   └── deps.py          # Dependencies (auth, db)
│   │   ├── core/
│   │   │   ├── security.py      # JWT, password hashing
│   │   │   ├── permissions.py   # Role-based access control
│   │   │   └── exceptions.py    # Custom exceptions
│   │   ├── services/
│   │   │   ├── rag/
│   │   │   │   ├── pipeline.py      # Main RAG orchestration
│   │   │   │   ├── processor.py     # Document processing
│   │   │   │   ├── chunker.py       # Legal-aware chunking
│   │   │   │   ├── embedder.py      # Embedding generation
│   │   │   │   ├── retriever.py     # Pinecone retrieval
│   │   │   │   └── reranker.py      # Result reranking
│   │   │   ├── llm/
│   │   │   │   ├── base.py          # LLM provider interface
│   │   │   │   ├── claude.py        # Claude API client
│   │   │   │   ├── openai.py        # OpenAI API client
│   │   │   │   ├── factory.py       # Provider factory
│   │   │   │   └── prompts.py       # System prompts
│   │   │   ├── storage/
│   │   │   │   ├── s3.py            # AWS S3 operations
│   │   │   │   └── local.py         # Local file storage
│   │   │   └── scheduler.py         # Routine execution
│   │   ├── models/
│   │   │   ├── user.py          # User model
│   │   │   ├── document.py      # Document metadata
│   │   │   ├── chat.py          # Chat/message models
│   │   │   ├── routine.py       # Routine definitions
│   │   │   └── prompt.py        # Saved prompts
│   │   └── db/
│   │       ├── supabase.py      # Supabase client
│   │       └── pinecone.py      # Pinecone client
│   ├── tests/                   # TDD test suite
│   │   ├── conftest.py
│   │   ├── unit/
│   │   │   ├── test_chunker.py
│   │   │   ├── test_embedder.py
│   │   │   ├── test_retriever.py
│   │   │   ├── test_llm_providers.py
│   │   │   └── test_auth.py
│   │   ├── integration/
│   │   │   ├── test_rag_pipeline.py
│   │   │   ├── test_document_upload.py
│   │   │   └── test_chat_flow.py
│   │   └── e2e/
│   │       └── test_full_workflow.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/                    # SvelteKit frontend
│   ├── src/
│   │   ├── routes/
│   │   │   ├── +layout.svelte   # Main layout
│   │   │   ├── +page.svelte     # Landing/home
│   │   │   ├── chat/
│   │   │   │   ├── +page.svelte # Chat interface
│   │   │   │   └── [id]/+page.svelte
│   │   │   ├── library/
│   │   │   │   ├── +page.svelte # Document library
│   │   │   │   └── [id]/+page.svelte
│   │   │   ├── routines/
│   │   │   │   ├── +page.svelte # Routines list
│   │   │   │   └── new/+page.svelte
│   │   │   ├── prompts/
│   │   │   │   └── +page.svelte # Saved prompts
│   │   │   ├── admin/
│   │   │   │   └── +page.svelte # Admin panel
│   │   │   └── auth/
│   │   │       ├── login/+page.svelte
│   │   │       └── register/+page.svelte
│   │   ├── lib/
│   │   │   ├── components/
│   │   │   │   ├── Chat/
│   │   │   │   ├── Library/
│   │   │   │   ├── Routines/
│   │   │   │   └── common/
│   │   │   ├── stores/
│   │   │   │   ├── auth.ts
│   │   │   │   ├── chat.ts
│   │   │   │   └── documents.ts
│   │   │   ├── api/
│   │   │   │   └── client.ts    # API client
│   │   │   └── utils/
│   │   └── app.html
│   ├── static/
│   ├── tests/
│   │   └── *.test.ts
│   ├── package.json
│   ├── svelte.config.js
│   ├── tailwind.config.js
│   └── vite.config.ts
│
├── docker-compose.yml           # Local development
├── .github/
│   └── workflows/
│       └── ci.yml               # CI/CD pipeline
├── IMPLEMENTATION_PLAN.md       # This file
└── README.md
```

---

## Implementation Phases

### Phase 1: Foundation (Backend Core)
**Goal**: Set up project structure, authentication, and basic API

1. **Project Setup**
   - Initialize FastAPI backend with proper structure
   - Set up Supabase project (tables, RLS policies)
   - Configure environment variables
   - Set up pytest with TDD fixtures

2. **Authentication System**
   - User registration/login with Supabase Auth
   - JWT token handling
   - Role-based permissions (Admin, Lawyer, Paralegal)
   - Protected route middleware

3. **Database Schema** (Supabase/PostgreSQL)
   ```sql
   - users (id, email, role, created_at)
   - documents (id, name, type, user_id, metadata, created_at)
   - chats (id, user_id, title, created_at)
   - messages (id, chat_id, role, content, sources, created_at)
   - routines (id, user_id, name, query, schedule, is_active)
   - saved_prompts (id, user_id, name, category, template)
   ```

### Phase 2: RAG Pipeline
**Goal**: Build document processing and retrieval system

1. **Document Processor**
   - PDF text extraction (pdfplumber)
   - DOCX support (python-docx)
   - OCR fallback for scanned docs (optional)
   - Metadata extraction (dates, parties, doc type)

2. **Legal-Aware Chunker**
   - Chunk by semantic boundaries (sections, clauses, paragraphs)
   - Preserve legal citations and references
   - Target: 500-800 tokens per chunk
   - Overlap: 100 tokens for context continuity

3. **Embedding Service**
   - Model: `all-MiniLM-L6-v2` (same as TaxSense) or `legal-bert`
   - Batch processing for efficiency
   - Metadata attachment (doc_id, chunk_index, doc_type)

4. **Pinecone Integration**
   - Index setup with proper dimensions
   - Namespace per document type (contracts, cases, compliance)
   - Hybrid search: vector + metadata filtering
   - Top-k retrieval with reranking

5. **LLM Integration (Multi-Provider)**
   - Abstract LLM interface for provider switching
   - Claude API client with system prompts
   - OpenAI API client with system prompts
   - Runtime provider selection
   - Streaming response support
   - Source citation in responses

### Phase 3: Chat & Library Features
**Goal**: Implement core user-facing features

1. **Chat System**
   - Multi-turn conversation support
   - LLM provider selection per chat
   - Context from uploaded documents
   - Source citations with links
   - Chat history persistence
   - Export conversations

2. **Document Library**
   - Upload interface (drag-drop, bulk)
   - Document metadata display
   - Search and filter (by type, date, client)
   - Document preview
   - Delete/archive functionality

### Phase 4: Advanced Features (LOIS-style)
**Goal**: Add automation and productivity features

1. **Saved Prompts**
   - CRUD for prompt templates
   - Categories: Search, Report, Analyze, Summarize
   - Variable substitution in templates
   - Share prompts across team

2. **Routines/Automation**
   - Scheduled query execution (cron-based)
   - Alert conditions (e.g., "no communication > 60 days")
   - Email/notification delivery
   - Routine templates

### Phase 5: Frontend (SvelteKit)
**Goal**: Build modern, responsive UI

1. **Core Layout**
   - Navigation sidebar
   - Responsive design (Tailwind CSS)
   - Dark/light theme support

2. **Pages**
   - Login/Register
   - Chat interface (like LOIS)
   - Document Library with grid/list views
   - Routines management
   - Saved Prompts
   - Admin panel (user management, backups)
   - Settings (LLM provider selection)

3. **Components**
   - Chat message bubbles with citations
   - Document upload dropzone
   - Search/filter bars
   - Routine scheduler UI
   - LLM provider selector

### Phase 6: Integration & Deployment
**Goal**: Connect everything and deploy

1. **S3 Backup Integration**
   - Scheduled backups (daily)
   - Manual backup trigger
   - Restore functionality

2. **Deployment**
   - Backend: Docker container on local server
   - Frontend: Deploy to Vercel
   - Environment configuration
   - SSL/HTTPS setup

---

## API Endpoints

### Authentication
```
POST   /api/auth/register     - Register new user
POST   /api/auth/login        - Login, get JWT
POST   /api/auth/refresh      - Refresh token
GET    /api/auth/me           - Get current user
```

### Chat
```
POST   /api/chat              - Create new chat
GET    /api/chat              - List user's chats
GET    /api/chat/{id}         - Get chat with messages
POST   /api/chat/{id}/message - Send message, get response
DELETE /api/chat/{id}         - Delete chat
```

### Documents
```
POST   /api/documents/upload  - Upload document(s)
GET    /api/documents         - List documents (with filters)
GET    /api/documents/{id}    - Get document details
DELETE /api/documents/{id}    - Delete document
POST   /api/documents/search  - Search documents (Pinecone)
```

### Routines
```
POST   /api/routines          - Create routine
GET    /api/routines          - List routines
PUT    /api/routines/{id}     - Update routine
DELETE /api/routines/{id}     - Delete routine
POST   /api/routines/{id}/run - Execute routine manually
```

### Saved Prompts
```
POST   /api/prompts           - Create saved prompt
GET    /api/prompts           - List prompts (by category)
PUT    /api/prompts/{id}      - Update prompt
DELETE /api/prompts/{id}      - Delete prompt
```

### Admin
```
POST   /api/admin/backup      - Trigger S3 backup
POST   /api/admin/restore     - Restore from S3
GET    /api/admin/users       - List all users (admin only)
PUT    /api/admin/users/{id}  - Update user role
```

### Settings
```
GET    /api/settings/llm      - Get available LLM providers
PUT    /api/settings/llm      - Set default LLM provider
```

---

## Tech Stack Summary

| Layer | Technology |
|-------|------------|
| **Frontend** | SvelteKit, Tailwind CSS, TypeScript |
| **Backend** | FastAPI (Python 3.11+) |
| **Database** | Supabase (PostgreSQL) |
| **Vector DB** | Pinecone |
| **LLM** | Claude API + OpenAI API (configurable) |
| **Embeddings** | SentenceTransformers (all-MiniLM-L6-v2) |
| **PDF Processing** | pdfplumber, PyPDF2 |
| **Storage** | Local filesystem + AWS S3 |
| **Auth** | Supabase Auth + JWT |
| **Scheduler** | APScheduler (Python) |
| **Deployment** | Docker, Vercel |

---

## TDD Approach

For each feature, we follow Red-Green-Refactor:

1. **Write failing test** - Define expected behavior
2. **Implement minimum code** - Make test pass
3. **Refactor** - Clean up while keeping tests green

### Test Categories

**Unit Tests** (fast, isolated):
- Chunker logic
- Embedding generation
- Auth/permission checks
- Prompt template rendering
- LLM provider abstraction

**Integration Tests**:
- RAG pipeline end-to-end
- Document upload → index flow
- Chat message → response flow
- S3 backup/restore
- Claude ↔ OpenAI provider switching

**E2E Tests**:
- Full user workflow (login → upload → chat → export)
- Routine execution

---

## Verification Plan

1. **Backend API**:
   - Run `pytest` - all tests should pass
   - Test endpoints with Postman/curl
   - Verify Pinecone indexing with test documents

2. **RAG Quality**:
   - Upload sample legal documents
   - Ask test questions, verify relevant chunks retrieved
   - Check citation accuracy in responses
   - Test both Claude and OpenAI providers

3. **Frontend**:
   - Run SvelteKit dev server
   - Test all user flows manually
   - Verify responsive design

4. **Integration**:
   - Upload document → verify in library → ask question → verify retrieval
   - Create routine → wait for execution → verify results
   - Trigger backup → verify S3 contents
   - Switch LLM provider → verify responses work

---

## Environment Variables Required

```env
# Backend
SUPABASE_URL=
SUPABASE_KEY=
PINECONE_API_KEY=
PINECONE_INDEX=
PINECONE_ENVIRONMENT=

# LLM Providers
LLM_PROVIDER=claude  # or "openai"
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

# AWS
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_S3_BUCKET=
AWS_REGION=

# Security
JWT_SECRET=

# Frontend
PUBLIC_API_URL=
PUBLIC_SUPABASE_URL=
PUBLIC_SUPABASE_ANON_KEY=
```

---

## Next Steps

1. Initialize project structure
2. Set up Supabase project and schema
3. Create Pinecone index
4. Begin TDD implementation starting with RAG pipeline core
