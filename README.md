# AxoBot - AI Assistant Platform

A production-grade, embeddable AI assistant platform that enables any website owner to integrate an intelligent chatbot with just 1-2 lines of code.

## Architecture

The system uses a **tripartite architecture**:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  CLIENT PLANE   │────▶│  CONTROL PLANE  │────▶│ COGNITIVE PLANE │
│  (Widget)       │     │  (Backend API)  │     │  (RAG Engine)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend API** | Python 3.11, FastAPI, SQLAlchemy, Celery |
| **Widget** | React 18, TypeScript, Vite, Shadow DOM |
| **Dashboard** | Next.js 14, React, TailwindCSS |
| **Database** | PostgreSQL, Redis |
| **Vector DB** | ChromaDB (local, free) |
| **AI/LLM** | Google Gemini 2.0, OpenRouter, NVIDIA NIM, LangChain, LangGraph |
| **Embeddings** | sentence-transformers (local, free) |

## Quick Start

### Prerequisites

- Node.js 20+
- Python 3.11+
- Docker & Docker Compose
- **One of the following LLM API keys:**
  - Google AI Studio API Key (Gemini 2.0 Flash - free tier available)
  - OpenRouter API Key
  - NVIDIA NIM API Key
- ChromaDB runs locally (no API key needed)

### 1. Clone and Setup

```bash
cd ai_assistantV1

# Copy environment file
cp .env.example .env

# Edit .env with your API keys
```

### 2. Start with Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 3. Manual Development Setup

**Backend:**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -e ".[dev]"

# Run migrations
alembic upgrade head

# Start server
uvicorn src.main:app --reload
```

**Widget:**
```bash
cd widget
npm install
npm run dev
```

**Dashboard:**
```bash
cd dashboard
npm install
npm run dev
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| Backend API | 8000 | FastAPI REST + WebSocket |
| Widget Dev | 5173 | Vite dev server |
| Dashboard | 3000 | Next.js dev server |
| PostgreSQL | 5432 | Database |
| Redis | 6379 | Cache & Queue |

## Project Structure

```
ai_assistantV1/
├── backend/                 # FastAPI Backend
│   ├── src/
│   │   ├── api/            # API routes
│   │   ├── core/           # Config, database
│   │   ├── models/         # SQLAlchemy models
│   │   ├── services/       # Business logic
│   │   └── main.py         # Application entry
│   ├── alembic/            # Database migrations
│   └── tests/              # Backend tests
├── widget/                  # Embeddable Chat Widget
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── hooks/          # Custom hooks
│   │   ├── styles/         # CSS styles
│   │   └── widget.tsx      # Widget entry point
│   └── index.html          # Dev page
├── dashboard/              # Admin Dashboard
│   └── src/
│       └── app/            # Next.js app router
├── docker-compose.yml      # Docker orchestration
└── .env.example            # Environment template
```

## Widget Integration

Add to any website:

```html
<script>
  (function(w, d, id) {
    w.AxoBot = w.AxoBot || {};
    w.AxoBot.init = function(opts) { w.AxoBot._opts = opts; };
    var s = d.createElement('script');
    s.id = id; s.async = true;
    s.src = "https://cdn.axobot.ai/v1/widget.iife.js";
    d.head.appendChild(s);
  })(window, document, 'axobot-loader');

  AxoBot.init({
    tenantId: "your-tenant-id",
    primaryColor: "#4F46E5",
    greeting: "Hi! How can I help you today?"
  });
</script>
```

## API Documentation

When running locally, API docs are available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## License

MIT License - See LICENSE file for details.
