"""
Data types flowing through the execution engine.

NodeExecutionContext  — what every node executor receives
NodeResult           — what a single node produces (or fails with)
ExecutionResult      — the full outcome of running a workflow
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class NodeExecutionContext:
    """
    Everything a node executor needs to run one node.

    config          — the raw node.data dict as the user configured it
    resolved_inputs — same dict but with all {{ var }} references substituted
                      with the actual runtime values from upstream outputs
    workflow_stack  — frozenset of workflow IDs already executing in this call
                      chain; used by WorkflowNodeExecutor to detect recursion
    """
    run_id: str
    node_id: str
    node_type: str
    config: Dict[str, Any]
    resolved_inputs: Dict[str, Any]
    workflow_stack: frozenset = field(default_factory=frozenset)


@dataclass
class NodeResult:
    node_id: str
    outputs: Dict[str, Any]
    error: Optional[str] = None

    @property
    def succeeded(self) -> bool:
        return self.error is None


@dataclass
class ExecutionResult:
    run_id: str
    is_success: bool
    node_results: List[NodeResult] = field(default_factory=list)
    # Keyed by output node id — the rendered final values from every output node
    final_outputs: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def outputs_for(self, node_id: str) -> Dict[str, Any]:
        for result in self.node_results:
            if result.node_id == node_id:
                return result.outputs
        return {}
