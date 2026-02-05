# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AxoBot is a production-grade, embeddable AI assistant platform with a tripartite architecture:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  CLIENT PLANE   │────▶│  CONTROL PLANE  │────▶│ COGNITIVE PLANE │
│  (Widget)       │     │  (Backend API)  │     │  (RAG Engine)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

- **Client Plane**: React widget with Shadow DOM isolation, WebSocket communication
- **Control Plane**: FastAPI backend with REST + WebSocket, multi-tenant architecture
- **Cognitive Plane**: LangGraph-based RAG pipeline with Google Gemini, ChromaDB vector store

## Development Commands

### Docker Workflow (Primary Method)

```bash
# Start all services
docker-compose up -d

# Restart specific service
docker-compose restart widget
docker-compose restart backend

# Rebuild after dependency changes
docker-compose up -d --build <service>

# View logs
docker-compose logs -f backend
docker-compose logs -f widget

# Stop all services
docker-compose down
```

### Backend (Manual Development)

```bash
cd backend

# Setup
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -e ".[dev]"

# Database
alembic upgrade head                    # Run migrations
alembic revision --autogenerate -m "msg" # Create migration

# Seed test tenant (required for widget to connect)
python seed_tenant.py

# Run server
uvicorn src.main:app --reload --port 8000

# Lint/Format
ruff check .
ruff format .

# Tests
pytest
pytest --cov=src --cov-report=term-missing
```

### Widget (Manual Development)

```bash
cd widget

# Setup - IMPORTANT: Create .env file first
echo "VITE_API_URL=http://localhost:8000" > .env

npm install

# Development
npm run dev          # Dev server on :5173
npm run build        # Production build
npm run lint         # ESLint
npm test             # Vitest unit tests
```

### Dashboard

```bash
cd dashboard

npm install
npm run dev          # Next.js dev server on :3000
npm run build        # Production build
```

## Critical Architecture Patterns

### Multi-Tenant Data Isolation

Every entity belongs to a `tenant_id`. The `Tenant` model is the root of all data:

```python
# All models reference tenant_id
class Session(Base):
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"))

class KnowledgeSource(Base):
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"))
```

When querying, always filter by tenant: `select(Model).where(Model.tenant_id == tenant_id)`

### Conversation State Machine (LangGraph)

The AI pipeline uses LangGraph for state management in [backend/src/services/orchestrator.py](backend/src/services/orchestrator.py:261):

```python
# State flows through nodes:
load_context → rewrite_query → classify_intent → [route by intent]
                                                  ├─ greeting → direct_response
                                                  ├─ action → execute_tool
                                                  └─ knowledge → retrieve_docs → grade_relevance → generate_response
```

Key nodes:
- **rewrite_query**: Contextualizes query using conversation history
- **classify_intent**: Routes to RAG vs direct response vs tool execution
- **retrieve_docs**: Hybrid retrieval from ChromaDB (per-tenant collections)
- **generate_response**: RAG with Google Gemini, streaming tokens

### WebSocket Communication

Real-time chat uses WebSocket protocol [backend/src/api/chat.py](backend/src/api/chat.py:107):

```python
# Client → Server messages
{"type": "user_message", "payload": {"content": "...", "conversation_id": "..."}}
{"type": "stop_generation", "payload": {}}

# Server → Client messages
{"type": "typing", "payload": {"status": "thinking"}}
{"type": "token", "payload": {"content": "word "}}
{"type": "message_complete", "payload": {"conversation_id": "...", "sources": [...]}}
{"type": "error", "payload": {"error_code": "...", "message": "..."}}
```

Widget connects at: `ws://localhost:8000/v1/chat/ws?token={jwt_token}`

### Widget Shadow DOM Isolation

Widget uses Shadow DOM ([widget/src/widget.tsx](widget/src/widget.tsx:51)) to prevent CSS conflicts:

```typescript
const shadow = host.attachShadow({ mode: 'open' });
// All styles injected into shadow root, isolated from host page
```

This enables embedding on any website without style interference.

### Session Authentication Flow

1. Widget calls `POST /v1/auth/session` with `tenant_id` → receives JWT token
2. JWT contains `{session_id, tenant_id, exp}`
3. WebSocket authenticates via token in query param: `?token={jwt}`
4. Backend verifies token, loads session, isolates data by tenant

## Development Tenant

**Test Tenant ID**: `11111111-1111-1111-1111-111111111111`

This tenant must exist in the database for the widget to connect. Seed it with:

```bash
cd backend
python seed_tenant.py  # Creates tenant + widget config if not exists
```

Widget initialization in [widget/index.html](widget/index.html:100):

```javascript
AxoBot.init({
  tenantId: '11111111-1111-1111-1111-111111111111',
  primaryColor: '#4F46E5',
  greeting: 'Hi! How can I help you today?'
});
```

## Services & Ports

| Service | Port | URL | Notes |
|---------|------|-----|-------|
| Backend API | 8000 | http://localhost:8000 | REST + WebSocket |
| Widget Dev | 5173 | http://localhost:5173 | Vite HMR enabled |
| Dashboard | 3000 | http://localhost:3000 | Next.js App Router |
| PostgreSQL | 5432 | - | Multi-tenant data |
| Redis | 6379 | - | Cache + Celery broker |

API docs: http://localhost:8000/docs (Swagger UI)

## Environment Configuration

### Root `.env` (used by docker-compose)

```bash
# AI/LLM - Required
GOOGLE_API_KEY=your_key_here

# Database (Docker uses internal network names)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/axobot

# Security
SECRET_KEY=your-secret-key-min-32-chars
```

### Widget `.env` (local development only)

```bash
# CRITICAL: Widget needs this to connect to backend
VITE_API_URL=http://localhost:8000
```

**Common Issue**: Widget shows "Connecting..." forever → Missing `widget/.env` file. Restart widget after creating it.

## Database Migrations (Alembic)

Migrations in [backend/alembic/versions/](backend/alembic/versions/)

```bash
# Apply migrations
alembic upgrade head

# Create new migration after model changes
alembic revision --autogenerate -m "add new field to tenant"

# Rollback one migration
alembic downgrade -1
```

**Important**: Always import new models in [backend/src/models/__init__.py](backend/src/models/__init__.py) for autogeneration to detect them.

## Vector Store (ChromaDB)

Per-tenant collections stored in `./chroma_data/` (persisted via Docker volume).

Collection naming: `tenant_{tenant_id}` ([backend/src/services/retriever.py](backend/src/services/retriever.py))

Documents chunked with:
- `CHUNK_SIZE=1000` characters
- `CHUNK_OVERLAP=200` characters
- Embeddings: `sentence-transformers/all-MiniLM-L6-v2` (local, no API cost)

## Celery Background Tasks

Worker processes crawling and document ingestion:

```bash
# In Docker
docker-compose logs -f celery

# Manual
celery -A src.celery_app worker --loglevel=info
```

Tasks defined in [backend/src/tasks/](backend/src/tasks/):
- `crawl_website_task`: Playwright-based web crawler
- `process_document_task`: PDF/DOCX processing with Unstructured

## Common Troubleshooting

### Widget won't connect ("Connecting..." forever)

1. Check tenant exists: `python backend/seed_tenant.py`
2. Verify `widget/.env` has `VITE_API_URL=http://localhost:8000`
3. Restart widget: `docker-compose restart widget` or restart Vite dev server
4. Check CORS: Backend `.env` should have `CORS_ORIGINS=["http://localhost:5173"]`
5. Check browser console for errors

### Database connection errors

- Ensure PostgreSQL is running: `docker-compose up -d postgres`
- Check connection string matches environment (Docker uses `@postgres:5432`, local uses `@localhost:5432`)
- Run migrations: `alembic upgrade head`

### "Module not found" in backend

- Activate venv: `source venv/bin/activate`
- Install with editable flag: `pip install -e ".[dev]"`
- The `[dev]` extra includes pytest, ruff, mypy

## Tech Stack Summary

| Layer | Technologies |
|-------|-------------|
| Backend | Python 3.11, FastAPI, SQLAlchemy (async), Pydantic, Structlog |
| AI/LLM | LangChain, LangGraph, Google Gemini 2.0 Flash, sentence-transformers |
| Widget | React 18, TypeScript, Vite, Zustand, Framer Motion, Shadow DOM |
| Dashboard | Next.js 14, React Server Components, TailwindCSS |
| Database | PostgreSQL 16, Redis 7, ChromaDB (local vector DB) |
| Tasks | Celery, Playwright (crawling), Unstructured (document parsing) |
| Infrastructure | Docker Compose, Alembic migrations, uvicorn ASGI server |
