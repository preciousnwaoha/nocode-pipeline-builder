"""
Workflow (sub-workflow) node executor.

Loads a saved workflow by workflowId from the database and runs it as a
sub-execution inside the parent run. The output of the sub-workflow's output
node(s) becomes the "output" field of this node.

Cycle prevention: tracks the chain of workflow IDs currently executing
(ctx.workflow_stack). If workflowId is already in the stack, execution is
rejected with a clear error rather than recursing indefinitely.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict

import app.db.engine as _db_engine
from app.db.repositories.workflows import WorkflowRepository
from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.domain.nodes.registry import default_registry
from app.schemas.workflow import WorkflowDefinition


class WorkflowNodeExecutor(BaseNodeExecutor):
    """Runs a saved workflow as a sub-execution and returns its final outputs."""

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        workflow_id = (ctx.resolved_inputs.get("workflowId") or "").strip()
        if not workflow_id:
            raise ValueError("Workflow node: 'workflowId' is required.")

        if workflow_id in ctx.workflow_stack:
            raise RuntimeError(
                f"Workflow node: circular reference detected — "
                f"workflow '{workflow_id}' is already executing in this call chain."
            )

        # Load the workflow definition from the database
        async with _db_engine.AsyncSessionLocal() as session:
            repo = WorkflowRepository(session)
            row = await repo.get(workflow_id)

        if row is None:
            raise RuntimeError(
                f"Workflow node: workflow '{workflow_id}' not found. "
                "Save the workflow first before referencing it."
            )

        # Build the sub-workflow definition
        try:
            sub_definition = WorkflowDefinition(**row.definition)
        except Exception as exc:
            raise RuntimeError(
                f"Workflow node: could not parse workflow '{workflow_id}': {exc}"
            ) from exc

        # Run the sub-workflow with the updated stack to prevent cycles
        from app.domain.execution.engine import ExecutionEngine  # local to avoid circular import

        sub_engine = ExecutionEngine(default_registry)
        sub_result = await sub_engine.run(
            sub_definition,
            run_id=str(uuid.uuid4()),
            workflow_stack=ctx.workflow_stack | {workflow_id},
        )

        if not sub_result.is_success:
            raise RuntimeError(
                f"Workflow node: sub-workflow '{workflow_id}' failed — {sub_result.error}"
            )

        # Merge all output node values into a single dict keyed by node_id
        # and also expose them flattened under their field names for easy access
        combined: Dict[str, Any] = {}
        for node_id, outputs in sub_result.final_outputs.items():
            for field_name, value in (outputs or {}).items():
                combined[f"{node_id}__{field_name}"] = value

        # Primary "output" key — the first output node's value field (most common case)
        for outputs in sub_result.final_outputs.values():
            if isinstance(outputs, dict):
                primary = outputs.get("outputValue") or next(iter(outputs.values()), None)
                if primary is not None:
                    combined["output"] = primary
                    break

        return combined
