# Setup Guide

## Prerequisites

- Python 3.12+
- Node.js 18+ (frontend)
- [Optional] Docker (for running PostgreSQL + pgvector locally)

---

## Environment Variables

Create a `.env` file inside `backend/` (or export these in your shell). All keys are optional — only set what you need for the features you intend to use.

### LLM Providers

| Variable | Required for |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI models (gpt-4o, gpt-4.1, etc.) and OpenAI embeddings |
| `ANTHROPIC_API_KEY` | Anthropic models (claude-*) |
| `GEMINI_API_KEY` | Google Gemini models |
| `OPENROUTER_API_KEY` | OpenRouter (access to 100+ models via one API) |

You only need to set the keys for providers you actually use. The LLM node will show an error at runtime if a model is selected whose provider key is not configured.

### Web Search

| Variable | Required for |
|----------|-------------|
| `EXA_API_KEY` | Exa search (default provider) |
| `TAVILY_API_KEY` | Tavily search (alternative) |
| `BRAVE_API_KEY` | Brave search (alternative) |

Exa is the default search provider. At least one key is needed to use the Web Search node.

### Embeddings

| Variable | Required for |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI embeddings (falls back to this if no embedding key set) |
| `OPENAI_EMBEDDING_KEY` | Optional separate OpenAI key dedicated to embeddings |

If `OPENAI_EMBEDDING_KEY` is not set, embeddings use `OPENAI_API_KEY`. You only need one of the two.

### Database

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./nocode_pipeline.db` | SQLite for local dev. Set to `postgresql+asyncpg://user:pass@host/db` for PostgreSQL |

Local dev uses SQLite automatically. No extra config needed.

### Vector Store

| Variable | Default | Description |
|----------|---------|-------------|
| `VECTOR_STORE_TYPE` | `chroma` | `chroma` \| `pgvector` \| `pinecone` |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | Where ChromaDB stores data on disk (chroma only) |
| `PINECONE_API_KEY` | — | Required when `VECTOR_STORE_TYPE=pinecone` |
| `PINECONE_INDEX_NAME` | — | Required when `VECTOR_STORE_TYPE=pinecone` |

See the [RAG & Knowledge Bases](./rag-knowledge-bases.md) doc for how to choose and configure a vector store backend.

### File Storage

| Variable | Default | Description |
|----------|---------|-------------|
| `FILE_STORAGE_DIR` | `/tmp/nocode-pipeline-builder-files` | Where uploaded files are stored locally |

---

## Python Packages

Install all dependencies:

```bash
cd backend
pip install -r requirements.txt
```

### What gets installed

| Package | Purpose |
|---------|---------|
| `fastapi`, `uvicorn` | HTTP server |
| `pydantic`, `pydantic-settings` | Validation and config |
| `sqlalchemy[asyncio]`, `aiosqlite` | Database ORM + SQLite driver (local dev) |
| `asyncpg` | PostgreSQL async driver (needed for pgvector) |
| `pgvector` | pgvector SQLAlchemy integration |
| `alembic` | Database migrations (for PostgreSQL path) |
| `httpx` | Outbound HTTP calls |
| `openai` | OpenAI LLM + embedding calls |
| `anthropic` | Anthropic API |
| `google-genai` | Google Gemini API |
| `chromadb` | Local vector store (default dev backend) |
| `pinecone` | Pinecone managed vector store |
| `pytest`, `pytest-asyncio` | Testing |

You do not need all of these for every use case. For example, if you only use ChromaDB locally and never pgvector, you don't need `asyncpg` or `alembic` at runtime. They are all listed in `requirements.txt` for completeness.

---

## Running Locally (SQLite + ChromaDB)

This is the zero-setup dev path. No database or Docker required.

```bash
# 1. Install deps
cd backend
pip install -r requirements.txt

# 2. Add at least one LLM provider key
echo "OPENAI_API_KEY=sk-..." > .env

# 3. Start the server
uvicorn app.main:app --reload
```

The server starts at `http://localhost:8000`. SQLite and ChromaDB initialise automatically on first run.

---

## Running with PostgreSQL + pgvector

Use this when you want the pgvector backend for Knowledge Base storage.

```bash
# 1. Start PostgreSQL with pgvector pre-installed
docker compose up -d   # uses docker-compose.yml at the repo root

# 2. Install deps
cd backend
pip install -r requirements.txt

# 3. Run database migrations
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
  alembic upgrade head

# 4. Start the server
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
VECTOR_STORE_TYPE=pgvector \
  uvicorn app.main:app --reload
```

Or add these two variables to your `.env` file instead of setting them inline.

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Tests use SQLite in-memory and do not require any external services.

---

## Frontend

```bash
cd frontend
npm install
npm start
```

The frontend runs at `http://localhost:3000` and calls the backend at `http://localhost:8000`.
