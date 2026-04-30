# No-Code AI Pipeline Builder — Backend

FastAPI backend for the no-code AI pipeline builder. Responsible for workflow validation,
execution, persistence, and provider integrations.

## Quick Start

```bash
pip install -r requirements.txt
python main.py          # runs on http://localhost:8000 with --reload
```

## API Endpoints

### Health

```
GET /health
→ { "status": "ok" }
```

### Validate a workflow

Accepts a `WorkflowDefinition` (nodes + edges) and returns a structured validation
result including topological order.

```
POST /workflows/validate
Content-Type: application/json

{
  "nodes": [
    { "id": "input_0", "type": "default", "data": { "nodeType": "input", "inputType": "Text Field" } },
    { "id": "llm_0",   "type": "default", "data": { "nodeType": "llm", "system": "You are helpful", "prompt": "Summarize: {{ input_0.text }}", "model": "gpt-4" } },
    { "id": "output_0","type": "default", "data": { "nodeType": "output", "outputValue": "{{ llm_0.response }}", "outputType": "Text" } }
  ],
  "edges": [
    { "source": "input_0", "target": "llm_0" },
    { "source": "llm_0",   "target": "output_0" }
  ]
}

→ { "is_valid": true, "errors": [], "warnings": [], "topological_order": ["input_0", "llm_0", "output_0"] }
```

## Key naming conventions

| Name | What it is |
|---|---|
| `WorkflowDefinition` | The graph itself — nodes, edges, and their configuration. What the frontend sends. |
| `WorkflowRecord` | The saved record in the database — id, name, owner_id, timestamps, and an embedded WorkflowDefinition. |

Do not use bare `Workflow` as a class or variable name. See `app/schemas/workflow.py` for the authoritative definitions.

## Running tests

```bash
pytest tests/ -v
```

## Project structure

```
backend/
  app/
    main.py                    # FastAPI app, routers registered here
    api/routes/
      health.py                # GET /health
      workflows.py             # POST /workflows/validate (more routes coming)
    domain/
      workflow/
        validator.py           # Full graph validation logic
      nodes/
        specs.py               # Node type registry (required + output fields)
    schemas/
      workflow.py              # WorkflowDefinition, WorkflowRecord, ValidationResult
  tests/
    test_validation.py         # Validation endpoint tests
  main.py                      # Entrypoint (runs uvicorn)
  requirements.txt
```

## CORS

Configured for `http://localhost:3000` (React frontend).
