# No-Code AI Pipeline Builder — Project Introduction

## What this project is

This is an open-source no-code AI pipeline builder for creating, testing, and running AI workflows visually.

A user can drag nodes onto a canvas, connect them into a flow, configure each node, and run the pipeline end to end. The backend resolves dependencies, validates the graph, executes nodes in the correct order, and returns outputs to the frontend.

At a high level, this is a visual orchestration platform for AI systems.

It is inspired by tools like n8n and VectorShift, but it is being built as an open-source project with a clean backend architecture, strong extensibility, and a roadmap toward modern AI workflow capabilities.

---

## What problem it solves

AI workflows are often glued together with scripts, notebooks, and one-off integrations. That works at first, but it becomes hard to maintain, debug, share, and extend.

This project solves that by giving users a structured way to build AI systems such as:

* text generation pipelines
* prompt chains
* RAG workflows
* content automation systems
* web search + summarization flows
* data extraction and transformation workflows
* API orchestration flows
* image generation and multimodal workflows

The result is a system that makes AI pipelines easier to build, understand, reuse, and scale.

---

## The product vision

The long-term vision is to build an open-source platform where people can:

* visually design AI workflows
* connect multiple model providers
* use retrieval and vector search
* cache expensive operations
* evaluate prompt and workflow quality
* plug in external tools and integrations
* run workflows reliably and inspect outputs
* extend the platform with new node types over time

The project should feel like a serious open-source platform that can grow into a real AI automation stack.

---

## Current frontend state

The frontend already provides the visual workflow editor.

Current capabilities include:

* drag-and-drop nodes
* editable node configurations
* dynamic node fields
* node linking and edge rendering
* variable references between nodes
* a growing node registry
* custom node UI components

The frontend is built with:

* React
* JavaScript
* Slate.js
* Tailwind CSS
* React Flow
* Zustand

The frontend is the canvas. The backend is the engine.

---

## Current backend direction

The backend is being designed as the execution and orchestration layer for the whole platform.

Its responsibilities include:

* validating workflows
* resolving variables
* building dependency graphs
* executing nodes in the correct order
* handling retries and failures
* calling external AI providers
* integrating tools and APIs
* storing workflow and run data
* caching results where useful
* supporting future RAG and eval systems

The backend is being built with Python and FastAPI.

---

## Core architectural idea

The project is not just a wrapper around AI APIs.

It is a workflow execution platform with a layered backend architecture.

### The main layers are:

* **API layer** — HTTP endpoints and request/response handling
* **Domain layer** — workflow rules, graph semantics, execution logic, node contracts
* **Services layer** — orchestration and use-case coordination
* **Integrations layer** — LLM providers, vector stores, external APIs, storage systems
* **Storage layer** — persistence models and repositories
* **Core layer** — config, logging, exceptions, shared infrastructure
* **Workers layer** — background execution and scheduled jobs when needed

This separation keeps the project maintainable, testable, and easy for contributors to understand.

---

## The backend stack

The working stack direction is:

* **Python 3.12+**
* **FastAPI**
* **Pydantic v2**
* **PostgreSQL / Supabase** as the system of record
* **Redis** for caching, locking, and ephemeral execution state
* **pgvector** as the default vector layer
* **Pinecone** as a later pluggable vector option
* **Supabase Storage** or **S3-compatible storage** for files and artifacts
* **OpenTelemetry** and structured logging for observability
* **LangChain / LangGraph** used selectively, not as the core platform

The goal is to keep the system practical, modern, and open-source friendly.

---

## Why the backend is structured this way

The platform needs to support a lot of future growth without becoming messy.

The architecture is designed so that:

* node execution is not hardcoded into API routes
* provider-specific behavior stays isolated
* workflow logic stays independent of infrastructure
* new integrations can be added without rewriting the engine
* vector search, caching, and evaluation can evolve independently
* the frontend can stay focused on user experience while the backend handles runtime behavior

This makes the project suitable for long-term open-source growth.

---

## How workflows work

Two concepts are central to the data model and must not be confused:

A **Workflow** (also called `WorkflowRecord`) is the **saved record**. It has an id, an
owner, a name, and timestamps. A user can create and own multiple workflows. Saving a
workflow gives it a stable identity that execution history can be grouped under.

A **WorkflowDefinition** is the **graph itself** — the set of nodes, edges, and
field configuration that describes what a workflow does. It is embedded inside a
WorkflowRecord. The frontend sends a WorkflowDefinition to the backend; the backend
validates and runs it.

This separation means users can rename, fork, and version workflows independently of
the graph structure. It also means run history (which is always keyed to a `workflow_id`)
requires a saved WorkflowRecord to exist first.

**Saved vs published state**

A saved workflow is the user's private working copy. Every save overwrites the same
WorkflowRecord. A future *published snapshot* will be a separate, explicitly promoted
version of the definition — one that other users can view or run. Editing a saved workflow
never affects the published snapshot until the user chooses to publish. Concretely:

* The `WorkflowRecord` table holds the owner's latest working definition only.
* A future `PublishedWorkflow` (or `SharedWorkflow`) table will hold immutable snapshots
  keyed by a publish event, not by save events.
* Run history is always tied to the `workflow_id` (the working record), not to any
  specific published snapshot.

This means the "Save" action is always safe — it is a private draft operation.

Each node in the graph has a type, configuration fields, and a defined output shape.

Node categories include:

* input nodes
* text nodes
* LLM nodes
* output nodes
* web search nodes
* API nodes
* time/wait nodes
* file and transcript nodes
* retrieval and vector nodes
* evaluation nodes
* control-flow nodes later on

The backend validates the graph, resolves variable references, determines execution order, and runs the workflow.

This graph-first model is what makes the project powerful.

---

## How the project supports learning and mastery

This project is also a deliberate way to master modern LLM engineering.

It is designed to force practical experience with:

* async Python
* provider abstraction
* prompt and tool orchestration
* structured output handling
* retrieval-augmented generation
* vector databases
* caching for cost reduction
* run tracing and observability
* evaluation workflows
* workflow versioning
* plugin architecture
* open-source project design

The goal is not just to use the latest tools.

The goal is to understand how they fit together in a real system.

---

## Where LangChain and LangGraph fit

LangChain is included as a skill-building and market-relevant layer, but it must not take over the platform.

It can be used for:

* provider utilities
* retrievers
* tool wrappers
* chain helpers
* agent-style subflows

LangGraph can be introduced later for graph-oriented agent patterns.

But the no-code workflow engine itself remains backend-native.

That keeps the project coherent and prevents the architecture from being shaped around a library instead of around the product.

---

## How the project improves over time

The platform should evolve in clear layers of capability.

### Early capability

* validate graphs
* save and load named workflow records
* run simple DAG workflows
* support basic LLM nodes
* resolve variables between nodes
* store run output and errors keyed to a workflow_id

### Expanded capability

* multiple provider support
* caching and cost reduction
* file inputs and richer tool nodes
* RAG workflows with retrieval and vector search
* better tracing and debugging
* reusable workflow templates

### Advanced capability

* evaluation datasets and scoring
* workflow version comparisons
* background job execution
* human-in-the-loop nodes
* richer control flow
* multi-tenant deployment patterns
* plugin ecosystem for community node contributions

The project should keep becoming more useful without losing clarity.

---

## What makes this project valuable as an open-source portfolio piece

This is not a throwaway demo.

It demonstrates the ability to build and maintain:

* a real backend architecture
* a workflow execution engine
* a plugin-ready node system
* AI provider integrations
* caching and retrieval systems
* a strong frontend/backend contract
* a serious open-source codebase with documentation

That combination shows senior-level engineering judgment.

---

## The intended audience

This document is meant to help any person, engineer, AI assistant, or code agent quickly understand:

* what the project is
* what problem it solves
* how the system is structured
* what the backend owns
* how the frontend and backend fit together
* what the learning goals are
* how the project is expected to grow

---

---
## Another picture

1. Validate workflow (validate a WorkflowDefinition without saving or running)
2. Save workflow (persist as a WorkflowRecord with id, owner_id, name, timestamps)
3. Load workflow (fetch a WorkflowRecord by id, returning its WorkflowDefinition)
4. Version workflow (attach versions to a WorkflowRecord so history is preserved)
5. Run workflow (execute a saved WorkflowRecord; creates an ExecutionRun keyed to workflow_id)
6. Store run history (ExecutionRun + NodeRun records, always grouped by workflow_id)
7. Show past runs in UI (list runs for a workflow; frontend currently manages one workflow at a time but the API returns lists from day one)
8. Add sharing / permissions
9. Add collaboration / public links


## One-sentence summary

This project is an open-source, no-code AI workflow platform that lets users visually build, run, and evolve AI pipelines while also serving as a serious backend and LLM engineering playground.
