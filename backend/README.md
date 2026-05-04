# Backend

FastAPI execution engine for the No-Code AI Automation Pipeline Builder.

Responsible for workflow validation, graph execution, node dispatch, LLM provider integrations, RAG/vector store operations, and persistence.

---

## Quick start

```bash
cd backend
pip install -r requirements.txt
echo "OPENAI_API_KEY=sk-..." > .env
uvicorn app.main:app --reload
```

<!-- or
```
cd backend
python -m uvicorn app.main:app --reload
``` -->

Server runs at `http://localhost:8000`. Docs at `http://localhost:8000/docs`.

SQLite and ChromaDB initialise automatically — no database setup needed for local dev.

---

## Environment variables

At minimum, set one LLM provider key. Everything else has working defaults.

```env
# LLM providers — set the ones you use
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...
OPENROUTER_API_KEY=sk-or-...

# Web search (Exa is the default provider)
EXA_API_KEY=...

# Vector store — "chroma" (default, zero config) | "pgvector" | "pinecone"
VECTOR_STORE_TYPE=chroma
```

Full variable reference: [`docs/setup.md`](docs/setup.md)

---

## Running tests

```bash
pytest tests/ -v
```

---

## Project structure

```
backend/
├── app/
│   ├── main.py                        # FastAPI app + router registration
│   ├── core/
│   │   └── config.py                  # Pydantic settings — all env vars
│   ├── api/
│   │   └── routes/                    # HTTP handlers (thin — no business logic)
│   │       ├── workflows.py
│   │       ├── runs.py
│   │       ├── knowledge_bases.py
│   │       └── ...
│   ├── domain/
│   │   ├── workflow/
│   │   │   └── validator.py           # Graph validation (DAG, field checks, variables)
│   │   ├── execution/
│   │   │   └── engine.py             # Topological execution engine
│   │   └── nodes/
│   │       ├── specs.py               # NodeSpec definitions — field + output contracts
│   │       ├── registry.py            # type → executor mapping
│   │       └── executors/             # One file per node type
│   │           ├── llm.py
│   │           ├── vector_upsert.py
│   │           ├── vector_retrieve.py
│   │           └── ...
│   ├── integrations/
│   │   ├── llm/                       # LLM provider adapters
│   │   │   ├── base.py                # Contracts: LLMRequest, LLMResponse, BaseLLMProvider
│   │   │   ├── router.py              # model name → provider instance
│   │   │   ├── openai.py
│   │   │   ├── anthropic.py
│   │   │   ├── gemini.py
│   │   │   └── openrouter.py
│   │   ├── embeddings/                # Embedding provider adapters
│   │   │   ├── base.py
│   │   │   ├── openai.py
│   │   │   └── router.py
│   │   ├── vector/                    # Vector store backends
│   │   │   ├── base.py                # Contracts: ChunkRecord, SearchResult, BaseVectorStore
│   │   │   ├── chroma.py              # ChromaDB (local dev default)
│   │   │   ├── pgvector.py            # pgvector (self-hosted prod)
│   │   │   ├── pinecone_store.py      # Pinecone (managed cloud)
│   │   │   └── router.py             # VECTOR_STORE_TYPE → backend
│   │   └── search/                    # Web search providers (Exa, Tavily, Brave)
│   ├── db/
│   │   ├── engine.py                  # SQLAlchemy engine + session factory
│   │   ├── models.py                  # ORM models
│   │   └── repositories/             # Data access layer
│   └── schemas/                       # Pydantic request/response models
├── alembic/                           # Database migrations (for PostgreSQL)
├── tests/
├── docs/                              # Developer documentation
└── requirements.txt
```

### Architectural rules

- **API routes stay thin** — no business logic in route handlers
- **Node behavior belongs in executors** — one file per node type in `domain/nodes/executors/`
- **Field contracts belong in NodeSpec** — `domain/nodes/specs.py` is the source of truth
- **Provider details stay in integrations/** — executors call the router, not SDKs directly
- **Validation happens before execution** — the engine never runs an invalid graph

---

## Key APIs

### Health

```
GET /health → { "status": "ok" }
```

### Workflow validation

```
POST /workflows/validate
Body: { nodes: [...], edges: [...] }
→ { is_valid, errors, warnings, topological_order }
```

### Run a workflow

```
POST /run
Body: { nodes: [...], edges: [...] }
→ SSE stream of node execution events + final outputs
```

### Workflow CRUD

```
GET    /workflows           list saved workflows
POST   /workflows           save a workflow
GET    /workflows/{id}      load a workflow
PUT    /workflows/{id}      update a workflow
DELETE /workflows/{id}      delete a workflow
GET    /workflows/{id}/runs run history
```

### Knowledge Base management

```
GET    /knowledge-bases           list all KBs
POST   /knowledge-bases           create a KB
DELETE /knowledge-bases/{id}      delete KB + chunks
GET    /knowledge-bases/{id}/chunks  paginated chunk viewer
```

Full API docs available at `http://localhost:8000/docs` when the server is running.

---

## Adding a new node

1. Add a `NodeSpec` entry in `app/domain/nodes/specs.py` — defines input fields and output names
2. Create `app/domain/nodes/executors/mynode.py` — implements `async def execute(inputs, data) -> dict`
3. Register in `app/domain/nodes/registry.py`
4. Create `frontend/src/nodeConfigs/mynode.config.js` — field schema for the UI
5. Register in `frontend/src/nodeConfigs/index.js` and `frontend/src/toolbar.js`

See [`docs/node-contracts.md`](docs/node-contracts.md) for the full contract.

## Adding a new LLM provider

See [`docs/llm-integrations.md`](docs/llm-integrations.md) — step-by-step with code.

## Adding a new vector store backend

See [`docs/rag-knowledge-bases.md`](docs/rag-knowledge-bases.md) — step-by-step with code.

---

## PostgreSQL + pgvector (production)

```bash
# Start PostgreSQL with pgvector
docker compose up -d    # from repo root

# Run migrations
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
  alembic upgrade head

# Start with pgvector
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
VECTOR_STORE_TYPE=pgvector \
  uvicorn app.main:app --reload
```

---

## Documentation

| Doc | Contents |
|-----|---------|
| [`docs/setup.md`](docs/setup.md) | All environment variables, packages, run paths |
| [`docs/llm-integrations.md`](docs/llm-integrations.md) | How to add LLM providers and models |
| [`docs/rag-knowledge-bases.md`](docs/rag-knowledge-bases.md) | RAG concepts, embeddings, Knowledge Bases, how to extend |
| [`docs/node-contracts.md`](docs/node-contracts.md) | NodeSpec and executor contracts |
| [`docs/intro-doc.md`](docs/intro-doc.md) | Architecture overview |

---

## Tech stack

Python 3.12 · FastAPI · SQLAlchemy 2 (async) · Pydantic v2 · Alembic · pytest
