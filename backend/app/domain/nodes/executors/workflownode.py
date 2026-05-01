"""
Workflow (sub-workflow) node executor — scaffold.

Requires a workflow persistence/storage layer before it can be implemented.
Until that exists, all execution attempts return a RuntimeError.

Dependencies needed:
  • Saved workflow repository (database or file-system store)
  • Workflow loader that resolves workflowId → WorkflowDefinition
  • Cycle prevention: running workflow A inside workflow A must be blocked
  • Input/output mapping between the parent and child workflow

See backend/docs/node-contracts.md for the full roadmap.
"""
from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


class WorkflowNodeExecutor(BaseNodeExecutor):
    """
    Scaffold: Workflow node (sub-workflow runner).

    Always raises RuntimeError until workflow storage is implemented.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        workflow_id = ctx.resolved_inputs.get("workflowId", "")
        raise RuntimeError(
            f"Workflow node cannot run workflow {workflow_id!r}: "
            "workflow persistence/storage is not yet implemented. "
            "See backend/docs/node-contracts.md for details."
        )
