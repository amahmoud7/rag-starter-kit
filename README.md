# Legal RAG System

A LOIS-style AI-powered legal document assistant for law firms. This system provides intelligent document retrieval and question-answering capabilities using Retrieval-Augmented Generation (RAG).

## Features

- **Chat Interface**: Ask questions about your legal documents and get AI-powered answers with source citations
- **Document Library**: Upload, organize, and manage legal documents (contracts, case files, corporate docs)
- **Routines**: Automate recurring queries with scheduled execution
- **Saved Prompts**: Create and share reusable prompt templates
- **Role-Based Access**: Admin, Lawyer, and Paralegal roles with appropriate permissions
- **Cloud Backups**: Automatic S3 backups for data protection

## Tech Stack

### Backend
- FastAPI (Python 3.11+)
- Supabase (PostgreSQL)
- Pinecone (Vector Database)
- Claude API (LLM)
- SentenceTransformers (Embeddings)

### Frontend
- SvelteKit
- Tailwind CSS
- TypeScript

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (optional)

### Environment Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd legal-rag
```

2. Set up backend environment:
```bash
cd backend
cp .env.example .env
# Edit .env with your API keys
pip install -r requirements.txt
```

3. Set up frontend environment:
```bash
cd frontend
cp .env.example .env
# Edit .env with your API URL
npm install
```

### Running Locally

**Backend:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm run dev
```

### Using Docker

```bash
docker-compose up -d
```

## External Services Setup

### Supabase
1. Create a project at [supabase.com](https://supabase.com)
2. Run the SQL schema (see `docs/schema.sql`)
3. Copy the URL and anon key to your `.env`

### Pinecone
1. Create an account at [pinecone.io](https://pinecone.io)
2. Create an index with dimension 384 (for all-MiniLM-L6-v2)
3. Copy the API key to your `.env`

### Claude API
1. Get an API key from [Anthropic](https://console.anthropic.com)
2. Add the key to your `.env`

### AWS S3 (Optional - for backups)
1. Create an S3 bucket
2. Create IAM credentials with S3 access
3. Add credentials to your `.env`

## Project Structure

```
legal-rag/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   ├── core/            # Security, permissions
│   │   ├── db/              # Database clients
│   │   ├── models/          # Pydantic models
│   │   └── services/        # Business logic
│   │       ├── rag/         # RAG pipeline
│   │       ├── llm/         # LLM integration
│   │       └── storage/     # File storage
│   └── tests/               # Test suite
│
├── frontend/                # SvelteKit frontend
│   ├── src/
│   │   ├── routes/          # Pages
│   │   └── lib/
│   │       ├── api/         # API client
│   │       ├── components/  # UI components
│   │       └── stores/      # State management
│   └── static/
│
└── docker-compose.yml       # Local development
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Get current user

### Chat
- `POST /api/chat` - Create chat
- `GET /api/chat` - List chats
- `POST /api/chat/{id}/message` - Send message

### Documents
- `POST /api/documents/upload` - Upload document
- `GET /api/documents` - List documents
- `POST /api/documents/search` - Search documents

### Routines
- `POST /api/routines` - Create routine
- `GET /api/routines` - List routines
- `POST /api/routines/{id}/run` - Execute routine

### Admin
- `POST /api/admin/backup` - Create backup
- `GET /api/admin/users` - List users

## Testing

```bash
cd backend
pytest
```

## Deployment

### Backend
Deploy the backend to your local server or cloud provider using Docker:

```bash
docker build -t legal-rag-backend ./backend
docker run -p 8000:8000 --env-file .env legal-rag-backend
```

### Frontend
Deploy to Vercel:

```bash
cd frontend
vercel
```

## License

Proprietary - All rights reserved.

## Support

For support, please contact your system administrator.
