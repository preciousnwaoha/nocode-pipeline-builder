from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

app = FastAPI()

# CORS configuration for localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Edge(BaseModel):
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None


class Node(BaseModel):
    id: str
    type: str
    data: Dict[str, Any]


class Pipeline(BaseModel):
    nodes: List[Node]
    edges: List[Edge]


@app.get('/')
def read_root():
    return {'Ping': 'Pong'}


def detect_dag(nodes: List[Node], edges: List[Edge]) -> bool:
    """
    Detect if graph is a DAG using Kahn's topological sort algorithm.
    Returns True if DAG (no cycles), False if cycles exist.
    """
    if not nodes:
        return True

    # Build node id set and initialize adjacency list and in-degree map
    node_ids = {n.id for n in nodes}
    adjacency = {node.id: [] for node in nodes}
    in_degree = {node.id: 0 for node in nodes}

     # Populate adjacency list and indegree counts
    for edge in edges:
        s, t = edge.source, edge.target
        # Some validation
        if s not in node_ids or t not in node_ids:
            raise ValueError(f"Edge references unknown node(s): {s} -> {t}")
        adjacency[s].append(t)
        in_degree[t] += 1
   

    # Kahn's algorithm - topological sort
    queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
    visited_count = 0

    # Process nodes with indegree 0, decrement neighbors' indegree
    while queue:
        current = queue.pop()
        visited_count += 1

        for neighbor in adjacency[current]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    # If we visited all nodes, it's a DAG
    return visited_count == len(nodes)


@app.post('/pipelines/parse')
def parse_pipeline(pipeline: Pipeline):
    """
    Parse pipeline and return analysis:
    - num_nodes: count of nodes
    - num_edges: count of edges
    - is_dag: whether graph is a DAG (no cycles)
    """
    num_nodes = len(pipeline.nodes)
    num_edges = len(pipeline.edges)
    is_dag = detect_dag(pipeline.nodes, pipeline.edges)

    return {
        'num_nodes': num_nodes,
        'num_edges': num_edges,
        'is_dag': is_dag
    }
