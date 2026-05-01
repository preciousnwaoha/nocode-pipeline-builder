# Node Contracts

Status as of 2026-04-30.

---

## Status key

| Symbol | Meaning |
|--------|---------|
| ✅ | Fully implemented and tested |
| 🚧 | Scaffold — schema and validation complete, executor deferred |
| ⛔ | Intentionally disabled (safety/security) |

---

## Node contract table

| Node type | Label | Status | Required env vars | Notes |
|-----------|-------|--------|-------------------|-------|
| `input` | Input | ✅ | — | Text Field and File modes; File mode returns filename only |
| `output` | Output | ✅ | — | Terminal node; Text / Image / File render types |
| `text` | Text | ✅ | — | Template node; supports `{{ var }}` interpolation |
| `llm` | LLM | ✅ | `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` | Routes to OpenAI or Anthropic based on selected model |
| `time` | Time | ✅ | — | mode=now (default) or mode=manual; supports ISO/custom format |
| `wait` | Wait | ✅ | — | Seconds / minutes / hours; duration 0–3600 |
| `webSearch` | Web Search | ✅ | `GOOGLE_API_KEY`, `GOOGLE_SEARCH_ENGINE_ID` | Google Custom Search; max 10 results per request |
| `api` | API | 🚧 | — | No executor yet; validation passes |
| `youtubeTranscript` | YouTube Transcript | 🚧 | — | No executor yet; validation passes |
| `fileLoader` | File Loader | 🚧 | — | Requires file storage backend — see below |
| `urlScraper` | URL Scraper | ✅ (single page) | — | Subpage crawling and proxy not yet implemented |
| `codeExecution` | Code Execution | ⛔ | — | Disabled until sandbox worker exists — see below |
| `workflow` | Workflow | 🚧 | — | Requires workflow persistence layer — see below |

---

## Environment variables

```
# LLM providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Google Custom Search (webSearch node)
GOOGLE_API_KEY=AIza...
GOOGLE_SEARCH_ENGINE_ID=...  # "cx" parameter from Programmable Search Engine console
```

All keys are optional at startup; providers raise a `RuntimeError` with a clear
message if the key is missing when a node that needs it runs.

---

## Deferred nodes

### File Loader (`fileLoader`)

Full implementation requires:

1. **File upload storage** — an S3-compatible bucket or local object store
2. **File processing pipeline** — text extraction for PDF, DOCX, images (OCR), etc.
3. **Streaming support** — large files should not be loaded into memory entirely

The node schema (`sourceType`, `fileRef`, `processAsText`) is fully defined and
validated. The executor raises `NotImplementedError` for all source types until
the storage backend exists.

---

### URL Scraper (`urlScraper`)

**Implemented (single page):** fetches the URL via httpx, strips HTML tags,
returns plain text. Timeout: 30 s. Respects HTTP errors with clear messages.

**Not yet implemented:**
- `scrapeSubpages` — requires a crawl queue + depth/cycle tracking
- `useProxy` — requires proxy pool configuration

Enabling either unimplemented option returns `NotImplementedError`.

**Hard limits (always enforced):**
- Max 20 pages (even once subpage crawling is added)
- 30-second timeout per request
- Follows redirects, User-Agent set to `pipeline-bot/1.0`

---

### Code Execution (`codeExecution`) ⛔

**Execution is permanently disabled** until a secure sandbox worker is deployed.

Running user-authored code directly in the FastAPI process allows reading
environment variables (API keys), arbitrary network access, and resource
exhaustion. **Do not enable it here.**

#### Production architecture required

```
FastAPI API
  → validates workflow
  → creates code execution job
  → message queue (Redis / SQS / etc.)
  → isolated sandbox worker (separate process / container)
      → per-run microVM or container
      → no access to .env or internal network
      → CPU / memory / time limits
      → stdout/stderr captured with size cap
      → killed on timeout
  → result stored
  → FastAPI returns node result
```

#### Local unsafe mode (future, opt-in only)

If a dev mode is ever added, it must require explicit opt-in:

```
ENABLE_UNSAFE_LOCAL_CODE_EXECUTION=false  # must default false
```

And the executor must refuse to run unless it is set to `"true"`. It must never
default to enabled.

---

### Workflow node (`workflow`)

Runs a saved workflow as a sub-workflow. Requires:

1. **Workflow persistence** — a workflow repository (database or filesystem)
2. **Workflow loader** — resolves `workflowId` → `WorkflowDefinition`
3. **Cycle prevention** — running workflow A inside workflow A must raise an error
4. **I/O mapping** — input/output field mapping between parent and child

The executor raises `RuntimeError` until the persistence layer exists.

---

## Testing

```bash
cd backend

# All unit + integration (mocked) tests
pytest tests/ -v

# Time node only
pytest tests/test_time_node.py -v

# Web search (mocked)
pytest tests/test_websearch.py -v

# Scaffold nodes
pytest tests/test_scaffolds.py -v

# Real Google search (requires keys)
GOOGLE_API_KEY=... GOOGLE_SEARCH_ENGINE_ID=... \
  pytest tests/test_websearch.py -k integration -v
```
