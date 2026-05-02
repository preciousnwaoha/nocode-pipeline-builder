from __future__ import annotations

# Naming convention used throughout this codebase:
#
#   WorkflowDefinition — the graph itself: nodes, edges, and their configuration.
#                        This is what the frontend sends to the backend.
#
#   WorkflowRecord     — the saved record in the database: id, name, owner_id,
#                        timestamps, and a reference to the WorkflowDefinition.
#                        A user can own multiple WorkflowRecords.
#
# Do not use bare "Workflow" as a class name — it is ambiguous.

from typing import Any, Dict, List, Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


# ---------------------------------------------------------------------------
# Workflow CRUD request/response schemas
# ---------------------------------------------------------------------------

class WorkflowSaveRequest(BaseModel):
    name: str
    description: Optional[str] = None
    definition: "WorkflowDefinition"


class WorkflowUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    definition: Optional["WorkflowDefinition"] = None


class WorkflowListItem(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Run history schemas
# ---------------------------------------------------------------------------

class NodeRunRecord(BaseModel):
    node_id: str
    node_type: str
    status: str
    outputs: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class RunRecord(BaseModel):
    id: str
    workflow_id: Optional[str] = None
    status: str
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    final_outputs: Dict[str, Any] = Field(default_factory=dict)
    node_runs: List[NodeRunRecord] = Field(default_factory=list)


class RunListItem(BaseModel):
    id: str
    workflow_id: Optional[str] = None
    workflow_name: Optional[str] = None
    status: str
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class Edge(BaseModel):
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None


class Node(BaseModel):
    id: str
    type: str = "default"
    data: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow")


class WorkflowDefinition(BaseModel):
    """The graph itself — nodes, edges, and their configuration.
    This is what the frontend sends and what the execution engine runs.
    It does not carry identity (id, owner, timestamps) — that lives in WorkflowRecord.
    """
    nodes: List[Node] = Field(default_factory=list)
    edges: List[Edge] = Field(default_factory=list)


class WorkflowRecord(BaseModel):
    """A saved workflow in the database.
    Carries identity (id, owner_id, name, timestamps) and embeds a WorkflowDefinition.
    A single user can own many WorkflowRecords. The frontend currently manages one
    active workflow at a time, but the data model supports multiple from day one.
    """
    id: str
    name: str
    description: Optional[str] = None
    owner_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    definition: WorkflowDefinition = Field(default_factory=WorkflowDefinition)


class NodeRunResult(BaseModel):
    node_id: str
    outputs: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class RunResponse(BaseModel):
    run_id: str
    is_success: bool
    node_results: List[NodeRunResult] = Field(default_factory=list)
    final_outputs: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class ValidationIssue(BaseModel):
    code: str
    message: str
    node_id: Optional[str] = None
    edge_index: Optional[int] = None
    severity: Literal["error", "warning"] = "error"


class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[ValidationIssue] = Field(default_factory=list)
    warnings: List[ValidationIssue] = Field(default_factory=list)
    topological_order: List[str] = Field(default_factory=list)