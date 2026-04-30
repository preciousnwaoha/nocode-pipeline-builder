# No-Code AI Pipeline Builder — Backend Spec & Plan

## 1. Purpose

This backend powers a visual, no-code AI pipeline builder where users compose workflows from drag-and-drop nodes in the frontend. A workflow may include:

* input nodes (text, file, webhook payload, etc.)
* transformation nodes (text processing, prompt formatting, parsing, branching)
* AI nodes (LLM, image generation, speech, embeddings)
* external integration nodes (web search, API calls, time, YouTube transcript, etc.)
* output nodes (text, image, structured JSON, file)

The backend must turn the graph created in the UI into a validated, executable workflow that can be run reliably, observed in real time, extended by plugins, and scaled over time.

This project should feel like a serious open-source platform, not a demo.

---

## 2. Product Goals

### Primary goals

1. Parse and validate user-created graphs.
2. Execute graphs deterministically when possible.
3. Support async LLM and tool integrations.
4. Preserve a clean node registry architecture so new node types can be added easily.
5. Provide a foundation for RAG, vector stores, caching, retries, evaluations, and tracing.
6. Expose a stable API for the frontend.
7. Support future execution modes: synchronous, background, streaming, scheduled, and event-triggered.

### Secondary goals

1. Provide a clear project structure suitable for open source.
2. Make node behavior configurable through schemas rather than hardcoded handlers.
3. Support provider abstraction across OpenAI, Anthropic, Gemini, OpenRouter, and future providers.
4. Keep the system easy to test and extend.

---

## 3. What Exists Today

### Current frontend behavior

The frontend already has a node registry, dynamic fields, variable extraction, and connection management. The current design is already close to a runtime model:

* nodes store `id`, `type`, and `data`
* edges connect node outputs to downstream nodes
* variables are referenced in text fields as `{{ nodeId.outputField }}`
* dynamic output handles are inferred from node configs
* pending edges are created when users connect nodes before inserting variables

### Current backend behavior

The current backend:

* exposes a basic `/pipelines/parse` endpoint
* counts nodes and edges
* checks DAG validity with Kahn’s algorithm
* has a simple `Node`, `Edge`, and `Pipeline` Pydantic model

> **Naming note:** `app/schemas/workflow.py` previously contained a `Workflow` class
> that represented the raw graph (nodes + edges). This has been renamed to
> `WorkflowDefinition` to match the domain model above. A separate `WorkflowRecord`
> schema now represents the saved record with identity fields.

### Gap

The backend does not yet:

* validate node configs against schemas
* resolve variable references
* build an executable DAG
* execute nodes
* manage errors and retries
* support persistence
* stream progress or outputs
* support provider adapters or caching

---

## 4. Stack Choices

This project should use a pragmatic, production-friendly stack that is modern enough to impress, but boring enough to maintain.

### Backend

* **Python 3.12+**
* **FastAPI** for HTTP APIs and streaming endpoints
* **Pydantic v2** for schemas, validation, and serialized contracts
* **Uvicorn** as the ASGI server in development and deployment
* **SQLAlchemy 2.x** or **SQLModel** for database access, depending on how opinionated the ORM layer should be
* **Alembic** for migrations
* **httpx** for outbound HTTP calls to providers and external APIs
* **tenacity** for retries and backoff policies
* **orjson** for fast JSON serialization where useful
* **pytest** + **pytest-asyncio** for testing

### Primary storage

* **Supabase/PostgreSQL** as the source of truth for:

  * workflows
  * workflow versions
  * runs
  * node runs
  * user/auth metadata
  * credentials metadata
  * eval results
  * audit trails

Supabase is a good fit for the MVP because it gives managed Postgres plus a lot of infrastructure leverage while keeping the project open-source friendly. The important point is that the app should remain portable and not become dependent on Supabase-specific features for core workflow logic.

### Cache and ephemeral state

* **Redis** for:

  * short-lived caching
  * rate limiting
  * locks
  * execution state
  * streaming checkpoints
  * deduplication
  * queue coordination
  * embedding cache / semantic cache where useful

Redis should be treated as a fast operational layer, not as the system of record. It is useful around embeddings and LLMs because it can reduce repeated work, but it should not own the canonical workflow data.

### Background jobs / async work

* Start with a simple execution layer inside FastAPI for small runs.
* Move long-running workflows to a worker only when needed.
* Good candidates for a later job layer:

  * **RQ** for simple Python-first jobs
  * **Dramatiq** if you want a clean middle ground
  * **Celery** only if the project truly needs a heavy distributed task system

For this project, the preferred path is:

1. synchronous or lightly async MVP execution inside FastAPI
2. isolate the execution engine so it is not coupled to request handling
3. add a background worker only when workflow duration, concurrency, or retries demand it

This keeps the architecture clean without forcing premature job infrastructure.

### Vector database

Keep the vector layer abstract from day one.

Recommended options:

* **pgvector** as the default for the MVP
* **Pinecone** as a pluggable production option later
* **Redis Vector Search** as another possible plugin if it fits a use case

The default should be **Postgres + pgvector** because it keeps the stack compact and easy to self-host. Pinecone should absolutely remain supported later, but as an adapter behind the same retrieval interface rather than the primary assumption.

### File/object storage

Use object storage for uploaded files, extracted artifacts, and large run outputs.

Recommended options:

* **S3-compatible storage** in production
* **Supabase Storage** if you want to keep the MVP ecosystem compact
* **MinIO** for local/dev and self-hosted deployments

### Observability

* structured logging with JSON output
* **OpenTelemetry** for tracing
* metrics suitable for later dashboards

### LangChain / LangGraph usage

LangChain is included intentionally for learning and market relevance, but it must not become the architecture.

Use LangChain selectively for:

* provider adapters
* retrievers
* tool wrappers
* chain utilities
* agent-style subflows when they genuinely fit

Do **not** use LangChain to own the entire workflow engine, graph execution model, or core data contracts. The backend should remain the system that defines workflows, execution, persistence, and observability.

LangGraph can be introduced later for specific graph-oriented subflows or agent orchestration patterns, but the no-code pipeline builder itself should stay backend-native and not be constrained by LangChain abstractions.

### Frontend/backend boundary

The frontend should remain the visual editor, while the backend owns:

* validation
* execution
* provider adapters
* persistence
* caching
* retrieval
* evaluation
* secrets handling
* execution tracing

### Core architectural choice

The backend should be built as a **workflow execution platform**, not just an API wrapper around LLM providers.

## 5. Backend Design Principles

### 4.1 Separate graph structure from execution

The graph the UI emits is not the same thing as the execution plan.

The backend should transform:

* **UI graph** → **validated workflow model** → **execution plan** → **runtime results**

### 4.2 Prefer explicit schemas over implicit behavior

Every node type should have a schema defining:

* input fields
* output fields
* supported handle types
* validation rules
* execution contract
* provider-specific parameters, if any

### 4.3 Keep node execution isolated

Node execution should be handled through a registry and executor interface, not hardcoded inside API routes.

### 4.4 Make async the default

The backend will spend much of its time waiting on APIs, databases, and network services. Async I/O should be the default execution style.

### 4.5 Make observability first-class

Every run should produce useful trace data:

* node status
* start/end timestamps
* latency
* tokens used
* cache hits
* provider name
* retries
* output previews
* errors

### 4.6 Design for growth

The architecture should tolerate future additions such as:

* conditional branching
* loops
* subflows
* cron triggers
* human-in-the-loop approval nodes
* vector retrieval
* evaluation jobs
* workflow versioning

---

## 5. Domain Model

## 5.1 Core entities

Two concepts are central to the data model and must never be conflated:

```
Workflow (WorkflowRecord) — the saved record
WorkflowDefinition        — the graph itself
```

### Workflow (WorkflowRecord)

The **saved record** stored in the database. Carries identity and ownership.

Fields:

* `id`
* `name`
* `description`
* `owner_id`      ← the user who owns this workflow
* `created_at`
* `updated_at`
* `definition`    ← contains the WorkflowDefinition (nodes + edges)

> A user can own **multiple** Workflows. The frontend currently manages one active
> workflow at a time, but the data model supports many workflows per user from day one.
> Every execution run references a `workflow_id`, so workflows must be saved before
> they can be run or have history.

### WorkflowDefinition

The **graph itself** — what the frontend sends and what the execution engine operates on. It has no identity of its own; that belongs to the enclosing WorkflowRecord.

Fields:

* `nodes`
* `edges`
* `metadata`
* `entrypoint`
* `output_nodes`

### NodeDefinition

Represents one node in a workflow.

Fields:

* `id`
* `type`
* `data`
* `position`
* `ui_metadata`

### EdgeDefinition

Represents a directed dependency.

Fields:

* `source`
* `target`
* `source_handle`
* `target_handle`
* `data`

### NodeSpec

Static schema for a node type.

Fields:

* `type`
* `label`
* `description`
* `category`
* `inputs`
* `outputs`
* `required_fields`
* `optional_fields`
* `runtime_strategy`

### ExecutionRun

A single workflow execution instance.

Fields:

* `id`
* `workflow_id`
* `status`
* `started_at`
* `finished_at`
* `trigger_source`
* `input_payload`
* `output_payload`
* `error`

### NodeRun

Execution record for one node within a run.

Fields:

* `id`
* `run_id`
* `node_id`
* `status`
* `started_at`
* `finished_at`
* `input_data`
* `output_data`
* `error`
* `token_usage`
* `cost_estimate`
* `retry_count`

---

## 6. Execution Model

## 6.1 Graph validation pipeline

Before execution, the backend should validate:

1. node ids are unique
2. node types are recognized
3. required fields are present
4. field values satisfy schema constraints
5. edges reference existing nodes
6. graph is acyclic when the node type requires a DAG
7. variable references resolve to valid upstream outputs
8. target nodes do not depend on downstream nodes
9. output node requirements are satisfied
10. provider-specific settings are valid

### Validation output should include

* `is_valid`
* `errors[]`
* `warnings[]`
* `resolved_graph`
* `topological_order`

## 6.2 Execution stages

Execution should happen in these phases:

1. **compile**

   * convert raw pipeline JSON into a typed workflow model
   * resolve variables and dependencies
   * validate the graph

2. **plan**

   * determine execution order
   * identify parallelizable groups
   * resolve cached results where possible

3. **run**

   * execute nodes in order or in dependency layers
   * collect outputs
   * persist node run results

4. **finalize**

   * compute final outputs
   * mark run complete or failed
   * emit traces and metrics

## 6.3 Execution behavior

The execution engine should support:

* sequential nodes
* parallel execution of independent branches
* retryable tasks
* timeouts
* streaming outputs
* partial completion
* cancellation
* resume from checkpoints later

---

## 7. Node System Architecture

## 7.1 Node registry

A central registry maps node types to implementation objects.

Example categories:

* `input`
* `transform`
* `llm`
* `retrieval`
* `integration`
* `output`
* `utility`
* `control_flow`

Each node type should expose:

* schema
* validator
* executor
* default config
* icon/label metadata for the frontend, if shared from backend

## 7.2 Recommended interface

Each node implementation should support something like:

* `validate(config, context)`
* `resolve_inputs(inputs, variables)`
* `execute(context)`
* `describe()`

## 7.3 Node execution context

Every node should receive a context object with:

* `run_id`
* `workflow_id`
* `node_id`
* `node_config`
* `resolved_inputs`
* `secrets`
* `tenant_id`
* `request_id`
* `cache`
* `logger`
* `tracer`

## 7.4 Node types to support early

Recommended first wave:

* input
* text
* output
* llm
* webSearch
* api
* time
* wait
* youtubeTranscript

Recommended second wave:

* embeddings
* vector retrieve
* rerank
* parser/formatter
* router/branch
* merge
* conditional
* loop
* image generation
* file loaders

---

## 8. Data Flow and Variable Resolution

The frontend currently uses variable syntax like `{{ nodeId.outputField }}`.

The backend should formalize this into a resolver.

## 8.1 Resolution rules

* Variables reference upstream outputs only.
* Variables should be resolved before a node executes.
* Missing variables should raise validation or runtime errors depending on strictness.
* Type coercion should be explicit.

## 8.2 Supported variable sources

* upstream node outputs
* workflow inputs
* secrets/environment references
* runtime context values
* cached lookup results

## 8.3 Recommended expression system

Start simple:

* `{{ nodeId.outputField }}`
* `{{ input.someField }}`
* `{{ env.MY_KEY }}`

Later you can expand to:

* simple filters
* formatting functions
* safe expressions
* Jinja-like templates

Do not allow arbitrary Python evaluation.

---

## 9. API Design

## 9.1 Current endpoint

Current:

* `GET /`
* `POST /pipelines/parse`

## 9.2 Recommended API surface

### Health and diagnostics

* `GET /health`
* `GET /version`
* `GET /ready`

### Workflow management (save, load, list, update)

These endpoints operate on **WorkflowRecord** — the saved record with id, owner, and name.
A user can own many workflows; `GET /workflows` always returns a list even when only one exists.

* `POST /workflows`                → create and save a new workflow (returns id)
* `GET /workflows`                 → list all workflows owned by the current user
* `GET /workflows/{workflow_id}`   → load a specific saved workflow by id
* `PUT /workflows/{workflow_id}`   → update a workflow's name, description, or definition
* `DELETE /workflows/{workflow_id}` → delete a saved workflow

### Validation

* `POST /workflows/validate`       → validate a WorkflowDefinition without saving or running it

### Execution

* `POST /runs`                     → execute a saved workflow by workflow_id (creates a run record)
* `GET /runs/{run_id}`             → get a single execution run with status and outputs
* `GET /runs/{run_id}/nodes`       → get per-node execution records for a run
* `POST /runs/{run_id}/cancel`     → cancel an in-progress run
* `GET /runs/{run_id}/stream`      → stream real-time progress events for a run

### Workflow history

Run history is always attached to a saved workflow via `workflow_id`. A workflow must
exist before it can be run or accumulate history.

* `GET /workflows/{workflow_id}/runs`  → list all execution runs for a specific workflow (most recent first)

This endpoint is the foundation for the "show past runs" UI feature. Each entry in the
list includes the run's id, status, started_at, finished_at, and a summary of outputs
or errors. The full node-level detail lives on `GET /runs/{run_id}/nodes`.

### Node metadata

* `GET /node-types`
* `GET /node-types/{type}`

### Integrations

* `GET /providers`
* `POST /providers/test`

### Evaluation

* `POST /evals`
* `GET /evals/{eval_id}`
* `POST /evals/{eval_id}/run`

## 9.3 Response philosophy

All API responses should be:

* stable
* typed
* versioned where needed
* frontend-friendly
* debug-friendly without leaking secrets

---

## 10. Backend Project Structure

The backend should use a layered structure that cleanly separates transport, business logic, integrations, persistence, and infrastructure.

```text
backend/
  app/
    main.py

    core/
      config.py
      logging.py
      exceptions.py
      security.py
      database.py
      redis.py
      deps.py

    api/
      routes/
        health.py
        workflows.py
        runs.py
        node_types.py
        providers.py
      deps.py

    domain/
      workflow/
        entities.py
        validator.py
        graph.py
      execution/
        engine.py
        state.py
        resolver.py
      nodes/
        base.py
        registry.py
        specs.py
      provider/
        contracts.py
        errors.py
      evaluation/
        entities.py
        scoring.py

    schemas/
      common.py
      workflow.py
      run.py
      provider.py
      evaluation.py

    integrations/
      llm/
        openai.py
        anthropic.py
        gemini.py
        openrouter.py
      vector/
        pgvector.py
        pinecone.py
        redis_vector.py
      storage/
        s3.py
        supabase_storage.py
      tools/
        web_search.py
        youtube.py
        http.py

    storage/
      models/
        workflow.py
        run.py
        node_run.py
        credential.py
        evaluation.py
      repositories/
        workflow_repo.py
        run_repo.py
        credential_repo.py
        evaluation_repo.py

    services/
      workflow_service.py
      validation_service.py
      execution_service.py
      variable_service.py
      provider_service.py
      evaluation_service.py
      cache_service.py

    workers/
      tasks.py
      runner.py
      scheduler.py
      checkpoints.py

  tests/
    api/
    domain/
    integrations/
    services/
    storage/

```

### Folder responsibilities

* **core/**: shared infrastructure and cross-cutting concerns.
* **api/**: FastAPI routes and HTTP concerns only.
* **domain/**: business rules, execution semantics, graph logic, and node abstractions.
* **schemas/**: Pydantic request/response contracts.
* **integrations/**: provider adapters and third-party system wrappers.
* **storage/**: persistence models and repository implementations.
* **services/**: application use-cases that coordinate domain logic, storage, and integrations.
* **workers/**: background execution entry points and scheduled jobs.
* **tests/**: unit, integration, and end-to-end coverage.

### Architectural rule

Business behavior belongs in `domain/`, orchestration belongs in `services/`, and HTTP handlers in `api/` should stay thin.

## 11. Persistence Plan

## 11.1 What should be stored

* workflows (WorkflowRecord — id, name, owner_id, timestamps, definition)
* workflow versions
* node configs
* run history (ExecutionRun — always references a workflow_id; a workflow must be saved before it can be run)
* node run history
* traces
* evaluations
* cached artifacts
* user/provider settings
* secrets references, not raw secrets

> Runs are always attached to a `workflow_id`. This is an intentional constraint:
> saving a workflow gives it a stable identity that run history can be grouped under.
> An unsaved graph cannot accumulate run history.

## 11.2 Recommended storage layer

Start simple:

* PostgreSQL for durable relational data
* Redis for caching and ephemeral run state
* object storage for large payloads and files

Later:

* vector DB for embeddings and retrieval
* event store or queue for execution tasks

## 11.3 Versioning

Workflows should be versioned because node schemas and runtime behavior will evolve.

Every execution should reference an immutable workflow version.

---

## 12. LLM Provider Abstraction

The project should not be tied to a single provider.

## 12.1 Provider adapter interface

Each provider adapter should normalize:

* text generation
* streaming generation
* embeddings
* image generation
* tool calling
* model listing
* usage/cost metadata

## 12.2 Providers to support

* OpenAI
* Anthropic
* Gemini
* OpenRouter

## 12.3 Normalization strategy

Convert provider-specific payloads into a shared internal contract:

* `messages`
* `system_prompt`
* `tools`
* `temperature`
* `max_tokens`
* `stream`
* `usage`
* `cost_estimate`

This keeps node code provider-agnostic.

---

## 13. Caching Strategy

Caching is valuable for both speed and cost reduction.

## 13.1 What to cache

* deterministic node outputs
* retrieval results
* prompt templates
* provider model metadata
* embeddings for repeated content
* normalized API responses

## 13.2 Cache keys

Cache keys should include:

* node type
* node config hash
* resolved inputs hash
* provider name
* model name
* workflow version
* tenant/user scope

## 13.3 Redis use cases

* short-lived execution state
* rate limiting
* response caching
* locks
* job coordination
* resumable streaming state

---

## 14. RAG and Vector Support

RAG should be treated as a first-class subsystem, not a one-off feature.

## 14.1 Core components

* document ingestion
* chunking
* embedding generation
* vector storage
* retrieval
* reranking
* context assembly
* citation/debug output

## 14.2 Node types to add later

* file loader
* URL loader
* text splitter
* embedder
* vector upsert
* vector retrieve
* rerank
* context builder

## 14.3 Storage choices

Plan for a pluggable vector store layer so you can support:

* Pinecone
* pgvector
* Redis vector search
* local/dev store

---

## 15. Evaluation Framework

A modern AI platform should include evals.

## 15.1 Eval goals

* compare prompt versions
* compare model choices
* measure retrieval quality
* measure structured output accuracy
* detect regressions over time

## 15.2 Eval entities

* dataset
* test case
* expected output
* rubric
* judge model
* score
* run metadata

## 15.3 Eval node types or services

Eventually support:

* scoring nodes
* batch run evaluator
* human review queue
* benchmark reports

---

## 16. Observability and Debugging

This project will be more impressive if it is easy to understand when something fails.

## 16.1 Recommended signals

* structured logs
* traces per workflow run
* traces per node
* metrics per provider
* token/cost accounting
* cache hit ratios
* failure rates
* retry counts

## 16.2 Debug experience

For each run, the UI/backend should be able to show:

* graph path executed
* node inputs and outputs
* execution timing
* resolved variables
* provider response metadata
* errors with stack traces hidden by default but available in dev or admin mode

---

## 17. Security and Secrets

## 17.1 Secret handling

Never store provider API keys directly in plain workflow definitions.

Use:

* encrypted credential storage
* secret references by id
* environment-based fallback for local dev

## 17.2 Security requirements

* validate user input
* limit request payload sizes
* protect against prompt injection in tool nodes
* sanitize logs
* enforce per-user or per-tenant access control
* time out all external calls
* rate limit expensive endpoints

---

## 18. Testing Strategy

## 18.1 Unit tests

Should cover:

* DAG validation
* node schema validation
* variable extraction/resolution
* provider adapter normalization
* caching key generation
* retry logic
* error mapping

## 18.2 Integration tests

Should cover:

* workflow validation endpoint
* run execution on a sample graph
* provider mock responses
* Redis cache behavior
* DB persistence

## 18.3 End-to-end tests

Should cover:

* create a workflow in API
* run it
* verify outputs and traces
* verify failure handling

## 18.4 Golden tests for nodes

For LLM prompt nodes and tool nodes, store fixtures that verify expected input/output shapes.

---

## 19. Implementation Order

Build the backend in this order so the architecture stays stable as features are added:

1. Define the Pydantic schemas for all core entities, using the correct names:
   `WorkflowDefinition` (the graph), `WorkflowRecord` (the saved record), `Node`, `Edge`,
   `ExecutionRun`, `NodeRun`. Establish the naming convention before any domain logic is written.
2. Implement the node registry and node contracts.
3. Move DAG validation and variable-resolution logic into the domain layer.
4. Implement the workflow execution engine.
5. Add provider adapters behind a shared interface.
6. Add persistence models and repositories (aligned to the schema names from step 1).
7. Add workflow CRUD endpoints so workflows can be saved, loaded, and listed by id.
8. Add Redis-backed caching and execution state where useful.
9. Add run history and tracing (using `workflow_id` as the foreign key on every run).
10. Add RAG/vector-store abstractions.
11. Add background workers only if needed for long-running executions.
12. Add evaluation jobs and comparison tooling.
13. Expand node types and integrations.

## 20. Recommended MVP Scope

To keep momentum high, the first real backend version should support:

* validating a workflow graph
* resolving variables
* executing a DAG
* input → text → llm → output
* provider adapter for one model provider
* structured error handling
* a run record with execution trace

That alone is already a strong foundation.

---

## 21. Suggested Immediate Backend Refactor

The current `main.py` should be split into separate modules early.

Suggested near-term structure:

* `main.py` for app creation and route registration
* `schemas.py` for Pydantic models
* `validation.py` for DAG and workflow checks
* `registry.py` for node specs and executor lookup
* `executor.py` for workflow execution
* `providers/` for model integrations
* `services/` for business logic

This will keep the backend from becoming a monolith.

---

## 22. Open Questions to Resolve Early

These are architecture decisions worth locking down before the project grows too much:

1. Is workflow execution strictly DAG-based at first, or will loops/branches be supported soon?
2. Will node connections be explicit edges only, or should variable references also count as implicit dependencies?
3. Should execution be synchronous in the request cycle, or job-based from day one?
4. How will secrets be stored and referenced?
5. Will workflow definitions be versioned from the beginning?
6. Should output nodes support multiple output formats immediately?
7. How much of the node registry should be shared between frontend and backend?

---

## 23. Definition of Done for Backend MVP

The backend MVP is ready when:

* a workflow can be created and validated
* a workflow can be executed end-to-end
* node outputs are resolved correctly through variables
* errors are understandable and consistent
* at least one provider is integrated cleanly
* a run history exists
* the codebase is modular enough to extend safely
* the README explains how to run, test, and extend the backend

---

## 24. Next Practical Step

Implement the backend foundation in this order:

1. formal schema models
2. node registry
3. workflow validation service
4. variable resolver
5. execution engine
6. provider adapter interface
7. run tracking persistence
8. tests

That sequence keeps the project aligned with the frontend you already have while preparing for real AI pipeline execution.
