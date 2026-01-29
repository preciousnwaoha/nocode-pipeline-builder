# VectorShift Pipeline Builder - Backend

A FastAPI backend that analyzes pipeline graphs for DAG validation.

## Quick Start

```bash
pip install fastapi uvicorn pydantic
uvicorn main:app --reload
```

The server runs at `http://localhost:8000`.

## API Endpoints

### Health Check
```
GET /
Response: { "Ping": "Pong" }
```

### Parse Pipeline
```
POST /pipelines/parse
Content-Type: application/json

Request Body:
{
  "nodes": [
    { "id": "input_0", "type": "input", "data": {...} }
  ],
  "edges": [
    { "source": "input_0", "target": "text_0" }
  ]
}

Response:
{
  "num_nodes": 2,
  "num_edges": 1,
  "is_dag": true
}
```

## Code Structure

### main.py

- **Pydantic Models**: `Node`, `Edge`, `Pipeline` for request validation
- **detect_dag()**: Uses Kahn's algorithm for topological sort to detect cycles
- **parse_pipeline()**: Endpoint that returns node/edge counts and DAG status

### DAG Detection Algorithm

Uses Kahn's topological sort:
1. Build adjacency list and in-degree map from edges
2. Start with nodes that have in-degree 0
3. Process each node, decrementing neighbors' in-degrees
4. If all nodes are visited, graph is a DAG (no cycles)

## CORS Configuration

Configured to allow requests from `http://localhost:3000` (React frontend).
