"""
ExecutionEngine — runs a WorkflowDefinition node by node.

Flow:
  1. Validate the workflow (reuse the existing validator)
  2. Determine execution order (topological sort)
  3. For each node in order:
       a. Resolve {{ var }} references using already-collected outputs
       b. Look up the node's executor in the registry
       c. Call executor.execute(ctx) and collect outputs
  4. Return an ExecutionResult with per-node results and final outputs
"""
from __future__ import annotations

import uuid
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional

from app.domain.execution.context import ExecutionResult, NodeExecutionContext, NodeResult
from app.domain.nodes.registry import ExecutorRegistry
from app.domain.workflow.graph import (
    VARIABLE_PATTERN,
    extract_variables,
    get_node_runtime_type,
    iter_string_values,
)
from app.domain.workflow.validator import validate_workflow
from app.schemas.workflow import WorkflowDefinition


def _resolve_variables(value: Any, node_outputs: Dict[str, Dict[str, Any]]) -> Any:
    """
    Recursively substitute {{ nodeId.field }} in any value.
    - Strings: all variable references are replaced with their runtime values.
    - Dicts/lists: walked recursively.
    - Other types: returned unchanged.

    If the entire string is a single variable reference and the resolved value
    is not itself a string, the original typed value is returned (preserving int,
    bool, list, etc.). This avoids converting everything to "str(value)".
    """
    if isinstance(value, str):
        matches = list(VARIABLE_PATTERN.finditer(value))
        # Whole-value variable — preserve the original type
        if len(matches) == 1 and matches[0].group(0) == value.strip():
            node_id, field_name = matches[0].group(1), matches[0].group(2)
            resolved = node_outputs.get(node_id, {}).get(field_name)
            return resolved if resolved is not None else value
        # Inline variable(s) inside a larger string — always a string result
        def _sub(m: Any) -> str:
            node_id, field_name = m.group(1), m.group(2)
            val = node_outputs.get(node_id, {}).get(field_name, m.group(0))
            # Lists inline → newline-separated (better for LLM prompts than Python repr)
            if isinstance(val, list):
                return "\n".join(str(item) for item in val)
            return str(val)
        return VARIABLE_PATTERN.sub(_sub, value)
    if isinstance(value, dict):
        return {k: _resolve_variables(v, node_outputs) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_variables(item, node_outputs) for item in value]
    return value


def _build_execution_order(workflow: WorkflowDefinition) -> List[str]:
    """
    Pure topological sort for the execution engine.
    Assumes the workflow has already been validated (no cycles, no unknown nodes).
    Dependency edges come from both explicit edges and variable references.
    """
    node_ids = {n.id for n in workflow.nodes}
    graph: Dict[str, set] = defaultdict(set)
    indegree: Dict[str, int] = {n.id: 0 for n in workflow.nodes}

    def add(source: str, target: str) -> None:
        if source != target and target not in graph[source]:
            graph[source].add(target)
            indegree[target] += 1

    for edge in workflow.edges:
        if edge.source in node_ids and edge.target in node_ids:
            add(edge.source, edge.target)

    for node in workflow.nodes:
        for text in iter_string_values(node.data):
            for src_id, _ in extract_variables(text):
                if src_id in node_ids:
                    add(src_id, node.id)

    queue = deque(nid for nid, deg in indegree.items() if deg == 0)
    order: List[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for neighbor in graph[current]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)
    return order


class ExecutionEngine:
    def __init__(self, registry: ExecutorRegistry) -> None:
        self._registry = registry

    async def run(
        self,
        workflow: WorkflowDefinition,
        run_id: Optional[str] = None,
        workflow_stack: Optional[frozenset] = None,
    ) -> ExecutionResult:
        run_id = run_id or str(uuid.uuid4())
        _stack = workflow_stack or frozenset()

        # Validate first — do not run an invalid workflow
        validation = validate_workflow(workflow)
        if not validation.is_valid:
            messages = [e.message for e in validation.errors]
            return ExecutionResult(
                run_id=run_id,
                is_success=False,
                error=f"Validation failed: {messages}",
            )

        node_map = {n.id: n for n in workflow.nodes}
        order = _build_execution_order(workflow)
        node_outputs: Dict[str, Dict[str, Any]] = {}
        node_results: List[NodeResult] = []

        for node_id in order:
            node = node_map[node_id]
            node_type = get_node_runtime_type(node)

            executor = self._registry.get(node_type)
            if executor is None:
                result = NodeResult(
                    node_id=node_id,
                    outputs={},
                    error=(
                        f"No executor registered for node type '{node_type}'. "
                        f"Registered types: {self._registry.registered_types()}"
                    ),
                )
                node_results.append(result)
                return ExecutionResult(
                    run_id=run_id,
                    is_success=False,
                    node_results=node_results,
                    error=result.error,
                )

            resolved = _resolve_variables(dict(node.data), node_outputs)
            ctx = NodeExecutionContext(
                run_id=run_id,
                node_id=node_id,
                node_type=node_type,
                config=dict(node.data),
                resolved_inputs=resolved,
                workflow_stack=_stack,
            )

            try:
                outputs = await executor.execute(ctx)
                node_outputs[node_id] = outputs
                node_results.append(NodeResult(node_id=node_id, outputs=outputs))
            except Exception as exc:
                result = NodeResult(node_id=node_id, outputs={}, error=str(exc))
                node_results.append(result)
                return ExecutionResult(
                    run_id=run_id,
                    is_success=False,
                    node_results=node_results,
                    error=f"Node '{node_id}' raised: {exc}",
                )

        # Collect rendered values from all output nodes
        final_outputs: Dict[str, Any] = {
            node.id: node_outputs.get(node.id, {})
            for node in workflow.nodes
            if get_node_runtime_type(node) == "output"
        }

        return ExecutionResult(
            run_id=run_id,
            is_success=True,
            node_results=node_results,
            final_outputs=final_outputs,
        )
