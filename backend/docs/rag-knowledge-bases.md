# RAG, Embeddings & Knowledge Bases — Developer Guide

This document explains how Retrieval-Augmented Generation (RAG) works in this project, starting from first principles. If you have never worked with embeddings or vector databases before, start from the beginning. If you are already familiar, jump to the architecture sections.

---

## Part 1 — The Concepts

### What problem does RAG solve?

Language models are trained on a fixed dataset up to a certain date. They do not know about your company's internal documents, your product's latest release notes, or any private data. If you ask a model about that information, it will either say it does not know or — worse — make something up.

RAG solves this by giving the model relevant context at the time of the query. Instead of relying on what the model memorised during training, you:

1. Store your documents in a searchable index.
2. When a user asks a question, find the most relevant passages from your index.
3. Include those passages in the prompt you send to the model.
4. The model answers using the context you provided.

The model did not need to "know" the answer — you retrieved it and gave it to the model.

### What are embeddings?

An embedding is a list of numbers (a vector) that represents the meaning of a piece of text. The key property is that texts with similar meanings produce vectors that are close together in space.

For example:
- "How do I reset my password?" → `[0.12, -0.34, 0.89, ...]` (1536 numbers)
- "What are the steps to change my password?" → `[0.11, -0.36, 0.91, ...]` (very close)
- "What is the capital of France?" → `[0.78, 0.23, -0.45, ...]` (far away)

An embedding model takes text as input and returns this vector. The vectors themselves are meaningless to humans but allow a computer to measure how semantically similar two pieces of text are — regardless of the exact words used.

This project uses OpenAI's embedding models:
- `text-embedding-3-small` — 1536 numbers per text, fast, cheap, recommended default
- `text-embedding-3-large` — 3072 numbers per text, more accurate, higher cost
- `text-embedding-ada-002` — 1536 numbers, older model, still supported

### What is a vector database?

A vector database stores embeddings alongside the original text and lets you search by similarity rather than by exact keyword match. When you search for "password reset", it finds all stored passages whose embeddings are close to the embedding of "password reset" — even if they use different words like "change credentials" or "update login".

This project supports three vector store backends:
- **ChromaDB** — runs locally on your machine, no infrastructure needed. Good for development.
- **pgvector** — stores vectors in the same PostgreSQL database as the rest of your data. Good for self-hosted production.
- **Pinecone** — managed cloud vector database. Good for large scale without managing infrastructure.

### What is a Knowledge Base?

A Knowledge Base is the project's name for a named collection of embedded document chunks stored in the vector store. Think of it like a folder:

- It has a name ("Product Docs", "Customer FAQs").
- It is associated with one embedding model (all chunks in a KB use the same model).
- It tracks how many documents and chunks it contains.
- It exists independently of any workflow — you create it once and query it in many workflows.

Knowledge Bases are managed via the UI's **Knowledge** tab and via the `/knowledge-bases` API.

### What is chunking?

Documents are rarely short enough to embed whole. A 50-page PDF might have 100,000 tokens. Embedding models have limits (typically 8,000 tokens), and more importantly, large chunks produce vague embeddings — you want each chunk to represent one specific idea.

Chunking splits a document into smaller pieces (chunks) before embedding. Common strategies:
- **Character-based** — split every N characters, with M characters of overlap between adjacent chunks so ideas that span a boundary are not lost.
- **Token-based** — same idea but measured in tokens rather than characters.

This project's **Text Splitter** node handles chunking. Default chunk size is 512 characters with 50 characters of overlap.

---

## Part 2 — The RAG Workflow

A typical RAG setup uses two separate workflows:

### Ingest workflow (run once, or whenever documents change)

```
File Loader → Text Splitter → Vector Upsert [KB: "Product Docs"]
```

1. **File Loader** reads a PDF, text file, or other document and outputs its text content.
2. **Text Splitter** breaks the text into chunks.
3. **Vector Upsert** embeds each chunk and stores it in the Knowledge Base.

Run this workflow whenever you want to add or update documents in the Knowledge Base.

### Query workflow (run per user question)

```
Input (question) → Vector Retrieve [KB: "Product Docs", top_k: 5]
                 → LLM [prompt: "Answer using this context:\n{{ vectorRetrieve_0.context }}"]
                 → Output
```

1. **Input** receives the user's question.
2. **Vector Retrieve** embeds the question and finds the 5 most similar chunks in the KB.
3. The `context` output is those 5 chunks joined together, ready to paste into a prompt.
4. **LLM** receives the question and the retrieved context, and answers based on what it was given.

---

## Part 3 — The Three RAG Nodes

### Text Splitter (`textSplitter`)

**Input:** `text` (string), `chunk_size` (integer), `chunk_overlap` (integer), `split_by` (characters or tokens)

**Output:** `chunks` (list of strings), `chunk_count` (integer)

Implemented in `backend/app/domain/nodes/executors/text_splitter.py`. Pure Python, no external dependencies.

### Vector Upsert (`vectorUpsert`)

**Input:** `chunks` (list of strings), `knowledge_base_id` (KB picker), `doc_id` (optional string), `metadata` (optional JSON)

**Output:** `upserted_count` (integer), `doc_id` (string)

The `doc_id` identifies the source document. If you upsert the same `doc_id` again, the old chunks for that document are replaced — this lets you keep the KB up to date by re-running the ingest workflow when a document changes.

Internally:
1. Loads the KB record to find its `embedding_model`.
2. Calls the embedding provider to embed all chunks in one batch.
3. Stores the chunks + embeddings in the vector store.
4. Updates the KB's `doc_count` and `chunk_count` counters.

### Vector Retrieve (`vectorRetrieve`)

**Input:** `query` (string), `knowledge_base_id` (KB picker), `top_k` (integer, default 5), `score_threshold` (optional float)

**Outputs:**
- `results` — list of the top-k chunk texts
- `result_scores` — list of similarity scores (0 to 1, higher = more similar)
- `result_metadata` — list of metadata dicts
- `context` — all results joined into one string, ready to inject into a prompt

Internally:
1. Embeds the query using the KB's embedding model.
2. Searches the vector store for the `top_k` most similar chunks.
3. Filters out results below `score_threshold` if set.

The `context` output is what you use in the LLM prompt: `{{ vectorRetrieve_0.context }}`.

---

## Part 4 — The Code Architecture

```
app/integrations/
  embeddings/
    base.py         # EmbeddingRequest, EmbeddingResponse, BaseEmbeddingProvider
    openai.py       # OpenAI embedding provider
    router.py       # model name → provider lookup

  vector/
    base.py         # ChunkRecord, SearchResult, BaseVectorStore
    chroma.py       # ChromaDB backend (local dev)
    pgvector.py     # pgvector backend (self-hosted prod)
    pinecone_store.py  # Pinecone backend (managed cloud)
    router.py       # VECTOR_STORE_TYPE → backend instance

app/db/
  repositories/
    knowledge_bases.py  # CRUD for KnowledgeBaseModel

app/domain/nodes/executors/
  text_splitter.py    # TextSplitter node
  vector_upsert.py    # VectorUpsert node
  vector_retrieve.py  # VectorRetrieve node

app/api/routes/
  knowledge_bases.py  # /knowledge-bases REST API
```

### The embedding provider layer

`BaseEmbeddingProvider` defines one method:

```python
async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
```

`EmbeddingRequest` carries a list of texts and the model name. `EmbeddingResponse` carries a parallel list of float vectors (one per input text) and token usage.

`get_embedding_provider(model_name)` in `embeddings/router.py` returns the right provider for a given model name.

### The vector store layer

`BaseVectorStore` defines six methods:

```python
async def upsert(kb_id, chunks, embeddings) -> None
async def search(kb_id, query_embedding, top_k, score_threshold) -> list[SearchResult]
async def delete_kb(kb_id) -> None
async def list_chunks(kb_id, limit, offset) -> list[ChunkRecord]
async def delete_chunks_by_doc(kb_id, doc_id) -> int
async def clear_kb(kb_id) -> int
```

`get_vector_store()` in `vector/router.py` returns the configured backend (controlled by `VECTOR_STORE_TYPE` env var). The executors call this — they do not import ChromaDB or pgvector directly.

---

## Part 5 — Choosing a Vector Store Backend

| Backend | `VECTOR_STORE_TYPE` | Best for |
|---------|---------------------|---------|
| ChromaDB | `chroma` (default) | Local development — zero setup |
| pgvector | `pgvector` | Self-hosted production — same database as the rest of the app |
| Pinecone | `pinecone` | Managed cloud — large scale without infrastructure management |

See [setup.md](./setup.md) for the environment variables required for each backend.

**For local development:** ChromaDB starts automatically. No config needed. Data is persisted in `./chroma_db/`.

**For pgvector:** Run `docker compose up -d` to start PostgreSQL, then `alembic upgrade head` to create the schema. Set `DATABASE_URL` and `VECTOR_STORE_TYPE=pgvector` in your `.env`.

**For Pinecone:** Create an index in the Pinecone dashboard with dimension `1536` and metric `cosine`. Set `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` in your `.env`.

---

## Part 6 — Adding a New Embedding Provider

If you want to add support for a different embedding provider (e.g. Cohere, Mistral, a self-hosted model):

### Step 1 — Create `backend/app/integrations/embeddings/myprovider.py`

```python
from app.integrations.embeddings.base import BaseEmbeddingProvider, EmbeddingRequest, EmbeddingResponse

SUPPORTED_MODELS = frozenset({"my-embed-model-v1"})


class MyEmbeddingProvider(BaseEmbeddingProvider):
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        # 1. Get your API key from settings
        from app.core.config import settings
        api_key = settings.myprovider_api_key
        if not api_key:
            raise RuntimeError("MYPROVIDER_API_KEY is not set.")

        # 2. Call your embedding API
        import myprovider_sdk
        client = myprovider_sdk.Client(api_key=api_key)
        response = await client.embed(texts=request.texts, model=request.model)

        # 3. Return a normalised EmbeddingResponse
        #    embeddings must be a list[list[float]] — one vector per input text
        return EmbeddingResponse(
            embeddings=response.vectors,
            model=request.model,
            usage_tokens=response.token_count,
        )
```

### Step 2 — Register in `backend/app/integrations/embeddings/router.py`

```python
from app.integrations.embeddings.myprovider import SUPPORTED_MODELS as MY_MODELS, MyEmbeddingProvider

_my_provider = MyEmbeddingProvider()

def get_embedding_provider(model_name: str) -> BaseEmbeddingProvider:
    if model_name in OPENAI_MODELS:
        return _openai_provider
    if model_name in MY_MODELS:
        return _my_provider
    raise ValueError(f"No embedding provider for model '{model_name}'.")
```

Also add the model to `AVAILABLE_EMBEDDING_MODELS` so it appears in the Knowledge Base creation form.

### Step 3 — Add the API key to `backend/app/core/config.py`

```python
myprovider_api_key: Optional[str] = None
```

### Step 4 — Note the embedding dimension

Different models output different numbers of dimensions. The pgvector backend currently uses `vector(1536)`. If your model uses a different dimension (e.g. Cohere embed-v3 = 1024), the pgvector schema will need a migration to support it. ChromaDB and Pinecone handle multiple dimensions without schema changes.

---

## Part 7 — Adding a New Vector Store Backend

If you want to add support for a different vector database (e.g. Weaviate, Qdrant, Redis Vector Search):

### Step 1 — Create `backend/app/integrations/vector/mystore.py`

Implement all six methods from `BaseVectorStore`:

```python
from app.integrations.vector.base import BaseVectorStore, ChunkRecord, SearchResult

class MyVectorStore(BaseVectorStore):
    def __init__(self, ...):
        ...

    async def upsert(self, kb_id, chunks, embeddings) -> None:
        # Store each chunk alongside its embedding.
        # chunks[i] pairs with embeddings[i].
        # Use chunk.id as the primary key (re-upserting the same id updates it).
        ...

    async def search(self, kb_id, query_embedding, top_k=5, score_threshold=None):
        # Find the top_k chunks most similar to query_embedding.
        # Return list[SearchResult] ordered by score descending (higher = more similar).
        # Filter by score_threshold if set.
        ...

    async def delete_kb(self, kb_id) -> None:
        # Delete all chunks for this kb_id.
        ...

    async def list_chunks(self, kb_id, limit=50, offset=0):
        # Return chunks for the KB, paginated, ordered by doc_id + chunk_index.
        ...

    async def delete_chunks_by_doc(self, kb_id, doc_id) -> int:
        # Delete all chunks for one source document. Return count deleted.
        ...

    async def clear_kb(self, kb_id) -> int:
        # Delete all chunks in the KB. Return count deleted.
        ...
```

If your backend's SDK is synchronous, wrap calls in `asyncio.to_thread()` (as ChromaDB does).

### Step 2 — Register in `backend/app/integrations/vector/router.py`

```python
elif vst == "mystore":
    from app.integrations.vector.mystore import MyVectorStore
    _store = MyVectorStore(...)
```

Add any required config fields to `backend/app/core/config.py` and document them in `backend/docs/setup.md`.

---

## Part 8 — The Knowledge Base API

The backend exposes these REST endpoints for managing Knowledge Bases:

```
GET    /knowledge-bases                    list all KBs
POST   /knowledge-bases                    create a new KB
GET    /knowledge-bases/{id}               get KB metadata
PUT    /knowledge-bases/{id}               update name/description
DELETE /knowledge-bases/{id}               delete KB + all its chunks
GET    /knowledge-bases/{id}/chunks        list chunks (paginated: ?limit=50&offset=0)
DELETE /knowledge-bases/{id}/chunks        clear all chunks (reset to empty)
```

The `/knowledge-bases` routes are in `backend/app/api/routes/knowledge_bases.py`.

The `KnowledgeBaseModel` in `backend/app/db/models.py` stores KB metadata in the relational database (name, embedding model, chunk/doc counts). Chunk data itself lives in the vector store, not in the relational database — except for the pgvector backend, which uses the same PostgreSQL instance.

---

## Key files reference

| File | What it does |
|------|-------------|
| `integrations/embeddings/base.py` | Contracts: `EmbeddingRequest`, `EmbeddingResponse`, `BaseEmbeddingProvider` |
| `integrations/embeddings/openai.py` | OpenAI embedding implementation (reference) |
| `integrations/embeddings/router.py` | Model name → embedding provider lookup |
| `integrations/vector/base.py` | Contracts: `ChunkRecord`, `SearchResult`, `BaseVectorStore` |
| `integrations/vector/chroma.py` | ChromaDB backend (local dev) |
| `integrations/vector/pgvector.py` | pgvector backend (PostgreSQL prod) |
| `integrations/vector/pinecone_store.py` | Pinecone backend (managed cloud) |
| `integrations/vector/router.py` | `VECTOR_STORE_TYPE` → backend instance |
| `db/models.py` — `KnowledgeBaseModel` | Relational record: KB name, model, chunk counts |
| `db/repositories/knowledge_bases.py` | CRUD for KnowledgeBaseModel |
| `domain/nodes/executors/text_splitter.py` | TextSplitter node executor |
| `domain/nodes/executors/vector_upsert.py` | VectorUpsert node executor |
| `domain/nodes/executors/vector_retrieve.py` | VectorRetrieve node executor |
| `api/routes/knowledge_bases.py` | REST API for KB management |
