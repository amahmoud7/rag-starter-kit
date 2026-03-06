# RAG Starter Kit

A domain-agnostic Retrieval-Augmented Generation (RAG) system. Fork this template, customize ~8 files, and ship a production RAG application for any domain.

**Built with:** FastAPI + SvelteKit + Supabase + Pinecone + Claude API

## What You Get

- **RAG Chat**: Upload documents, ask questions, get AI answers with source citations
- **Document Pipeline**: Upload (PDF/DOCX/TXT) → chunk → embed → vector store → retrieval
- **Streaming Responses**: Server-sent events for real-time AI responses
- **Text-to-SQL**: Natural language queries against your structured data
- **Entity Extraction**: Automatically extract structured data from unstructured documents
- **Roles & Permissions**: Admin / Manager / User with fine-grained RBAC
- **Saved Prompts & Routines**: Reusable templates and scheduled automated queries
- **Rate Limiting**: API abuse protection via slowapi
- **Health Checks**: `/health` and `/health/ready` endpoints with dependency status
- **Structured Logging**: JSON-formatted logs throughout

## How to Customize

See **[CUSTOMIZATION.md](CUSTOMIZATION.md)** for the full guide. In short, modify these 8 files:

| # | File | What to change |
|---|------|----------------|
| 1 | `services/llm/prompts.py` | System prompts (persona, instructions) |
| 2 | `services/rag/chunker.py` | Section patterns for your document types |
| 3 | `models/entity.py` | Domain entity fields and types |
| 4 | `services/extraction/entity_extractor.py` | What to extract from documents |
| 5 | `models/document.py` | Document type categories |
| 6 | `db/vector_db.py` | Pinecone namespace mapping |
| 7 | `core/permissions.py` | User roles and permissions |
| 8 | `services/query/text_to_sql.py` | Query routing keywords |

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Supabase project ([supabase.com](https://supabase.com))
- Pinecone index ([pinecone.io](https://pinecone.io)) — dimension 384, cosine metric
- Anthropic API key ([console.anthropic.com](https://console.anthropic.com))

### Setup

```bash
git clone <repository-url>
cd rag-starter-kit
make setup          # Install dependencies, create .env
# Edit backend/.env with your API keys
make dev            # Start backend (:8000) + frontend (:5173)
```

Or with Docker:
```bash
cp backend/.env.example backend/.env
# Edit backend/.env
docker-compose up -d
```

### Apply Database Schema
Run `docs/schema.sql` in your Supabase SQL editor to create all tables.

## Architecture

```
rag-starter-kit/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/routes/      # REST API endpoints
│   │   ├── core/            # Security, permissions, exceptions
│   │   ├── db/              # Supabase + Pinecone clients
│   │   ├── models/          # Pydantic data models
│   │   └── services/
│   │       ├── rag/         # Pipeline, chunker, embedder, retriever, reranker
│   │       ├── llm/         # Claude integration + system prompts
│   │       ├── query/       # Text-to-SQL + query routing
│   │       ├── extraction/  # Entity extraction from documents
│   │       └── storage/     # Local filesystem + S3 backends
│   └── tests/
├── frontend/                # SvelteKit + Tailwind CSS + TypeScript
│   └── src/
│       ├── routes/          # Pages (chat, library, admin, auth)
│       └── lib/             # API client, stores, components
├── docs/
│   └── schema.sql           # Database schema
├── CUSTOMIZATION.md         # Step-by-step domain adaptation guide
├── Makefile                 # Common dev commands
└── docker-compose.yml
```

## API Reference

All endpoints are prefixed with `/api/v1`.

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login and get JWT |
| GET | `/auth/me` | Get current user |
| POST | `/chat` | Create chat session |
| GET | `/chat` | List chats |
| POST | `/chat/{id}/message` | Send message (RAG response) |
| POST | `/chat/{id}/message/stream` | Send message (SSE streaming) |
| POST | `/documents/upload` | Upload and process document |
| GET | `/documents` | List documents |
| POST | `/documents/search` | Vector similarity search |
| POST | `/query` | Execute structured or document query |
| POST | `/cases` | Create domain entity |
| GET | `/cases` | List entities |
| GET | `/health` | Basic health check |
| GET | `/health/ready` | Readiness check (dependency status) |

## Development

```bash
make test           # Run all tests
make test-cov       # Tests with coverage
make lint           # Check code style
make format         # Auto-format code
make clean          # Remove caches
```

## Deployment

### Backend (Docker)
```bash
docker build -t rag-backend ./backend
docker run -p 8000:8000 --env-file backend/.env rag-backend
```

### Frontend (Vercel)
```bash
cd frontend && vercel
```

## License

MIT
