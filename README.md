<div align="center">

# No-Code AI Automation Pipeline Builder

**Build, run, and iterate on AI workflows visually — no code required.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[**Live Demo**](#) · [**Documentation**](backend/docs/) · [**Report a Bug**](../../issues) · [**Request a Feature**](../../issues)

</div>

---

<!-- VIDEO PLACEHOLDER — replace with actual demo video/gif -->
<div align="center">
  <img src="https://placehold.co/900x500/1a1a2e/ffffff?text=Product+Demo+Video" alt="Product Demo" width="900" />
  <p><em>[ Product demo video goes here ]</em></p>
</div>

---

## What is this?

A visual drag-and-drop platform for building AI automation workflows. Connect nodes on a canvas to orchestrate LLMs, web search, RAG pipelines, file processing, API calls, and more — then run them with a single click.

Think of it as your own self-hosted AI automation platform. Design pipelines visually, inspect every node's output, iterate fast, and ship real AI systems — without writing boilerplate code.

---

## Why this project?

Most AI workflow tools are either:
- **Too simple** — good for demos, unusable for real systems
- **Too expensive** — closed source, vendor-locked, priced per seat
- **Too opinionated** — built around one framework or one provider

This project is none of those. It is open source, provider-agnostic, and built on a clean layered architecture that is designed to grow with your needs.

---

## Features

### Visual workflow editor
- Drag-and-drop nodes onto a canvas
- Connect nodes with edges — outputs flow into inputs automatically
- Reference any upstream output in any field with `{{ nodeId.outputName }}`
- Live variable autocomplete with cycle detection
- Dark and light mode

### 15+ built-in node types

| Category | Nodes |
|----------|-------|
| **I/O** | Input, Output |
| **AI / LLM** | LLM (multi-provider, streaming) |
| **Text** | Text, Text Splitter |
| **RAG** | Vector Upsert, Vector Retrieve |
| **Web** | Web Search, URL Scraper, YouTube Transcript, API |
| **Files** | File Loader |
| **Utilities** | Time, Wait, Code Execution, Workflow (sub-flows) |

### Multi-provider LLM support
Connect to any of these with just an API key:
- **OpenAI** — GPT-4o, GPT-4.1, GPT-4o-mini
- **Anthropic** — Claude models
- **Google** — Gemini models
- **OpenRouter** — 100+ models through one API (Llama, Mistral, DeepSeek, and more)

### RAG out of the box
Build retrieval-augmented pipelines without glue code:
1. Ingest: `File Loader → Text Splitter → Vector Upsert`
2. Query: `Input → Vector Retrieve → LLM → Output`

Pluggable vector store backends: **ChromaDB** (local dev), **pgvector** (self-hosted), **Pinecone** (managed cloud).

### Execution panel
- Run any workflow directly from the canvas
- Stream LLM responses token by token
- Inspect outputs of every node after each run
- View run history

---

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+

### 1. Clone

```bash
git clone https://github.com/your-org/nocode-pipeline-builder.git
cd nocode-pipeline-builder
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt

# Add at least one LLM provider key
echo "OPENAI_API_KEY=sk-..." > .env

uvicorn app.main:app --reload
# → http://localhost:8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm start
# → http://localhost:3000
```

Open `http://localhost:3000`, drag an **Input**, **LLM**, and **Output** node onto the canvas, connect them, and click **Run**.

> No database setup required for local development. SQLite and ChromaDB initialise automatically.

---

## Example workflows

### Summarise a web page
```
Input (URL) → URL Scraper → LLM [Summarize this: {{ urlScraper_0.content }}] → Output
```

### Answer questions from your documents
```
# Ingest (run once)
File Loader → Text Splitter → Vector Upsert [KB: "My Docs"]

# Query (run per question)
Input (question) → Vector Retrieve [KB: "My Docs"] → LLM → Output
```

### Research assistant
```
Input (topic) → Web Search → LLM [Write a report on: {{ input_0.text }}
                                   Using this research: {{ webSearch_0.results }}] → Output
```

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│   React Flow canvas · Zustand state · Tailwind CSS   │
└────────────────────────┬────────────────────────────┘
                         │ REST + SSE
┌────────────────────────▼────────────────────────────┐
│                  FastAPI Backend                     │
│                                                      │
│  API routes (thin) → Domain layer → Integrations    │
│                                                      │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────┐ │
│  │  Nodes   │  │ Execution │  │   Integrations   │ │
│  │ registry │  │  engine   │  │ LLM · Search     │ │
│  │ + specs  │  │ + DAG     │  │ Vector · Files   │ │
│  └──────────┘  └───────────┘  └──────────────────┘ │
│                                                      │
│  SQLite (dev) / PostgreSQL + pgvector (prod)         │
└─────────────────────────────────────────────────────┘
```

The backend is built in clearly separated layers:

| Layer | Responsibility |
|-------|---------------|
| **API** | HTTP handlers — thin, no business logic |
| **Domain** | Workflow validation, graph execution, node contracts |
| **Integrations** | LLM providers, vector stores, search, HTTP |
| **Storage** | SQLAlchemy models, repositories |
| **Core** | Config, exceptions, shared infrastructure |

---

## Configuration

All configuration is done through environment variables. Create a `.env` file in `backend/`:

```env
# LLM providers (set the ones you use)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...
OPENROUTER_API_KEY=sk-or-...

# Web search (Exa is default)
EXA_API_KEY=...

# Vector store (default: chroma — no config needed)
# VECTOR_STORE_TYPE=pgvector
# DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline
```

See [`backend/docs/setup.md`](backend/docs/setup.md) for the full list of environment variables and how to configure each vector store backend.

---

## Production deployment (pgvector)

```bash
# Start PostgreSQL with pgvector
docker compose up -d

# Run migrations
cd backend
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
  alembic upgrade head

# Start with PostgreSQL + pgvector
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/nocode_pipeline \
VECTOR_STORE_TYPE=pgvector \
  uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [`backend/docs/setup.md`](backend/docs/setup.md) | Environment variables and packages |
| [`backend/docs/llm-integrations.md`](backend/docs/llm-integrations.md) | How to add LLM providers and models |
| [`backend/docs/rag-knowledge-bases.md`](backend/docs/rag-knowledge-bases.md) | RAG, embeddings, and Knowledge Bases explained |
| [`backend/docs/node-contracts.md`](backend/docs/node-contracts.md) | Node spec and executor contracts |
| [`backend/docs/intro-doc.md`](backend/docs/intro-doc.md) | Architecture and project overview |

---

## Contributing

Contributions are very welcome. The most impactful ways to contribute:

- **Add a new node type** — see [`backend/docs/node-contracts.md`](backend/docs/node-contracts.md)
- **Add a new LLM provider** — see [`backend/docs/llm-integrations.md`](backend/docs/llm-integrations.md)
- **Add a new vector store backend** — see [`backend/docs/rag-knowledge-bases.md`](backend/docs/rag-knowledge-bases.md)
- **Report bugs** or **request features** via [Issues](../../issues)
- **Improve documentation**

Please open an issue before starting significant work, so we can discuss the approach first.

### Development setup

```bash
# Backend tests
cd backend && pytest tests/ -v

# Frontend
cd frontend && npm start
```

---

## Tech stack

**Backend:** Python 3.12 · FastAPI · SQLAlchemy · Pydantic v2 · Alembic

**Frontend:** React · React Flow · Zustand · Slate.js · Tailwind CSS

**LLM providers:** OpenAI · Anthropic · Google Gemini · OpenRouter

**Vector stores:** ChromaDB · pgvector · Pinecone

**Database:** SQLite (dev) · PostgreSQL (prod)

---

## License

[MIT](LICENSE) — free to use, modify, and distribute.

---

<div align="center">

If this project is useful to you, consider giving it a ⭐ — it helps others find it.

</div>
