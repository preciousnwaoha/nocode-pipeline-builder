from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


class TextExecutor(BaseNodeExecutor):
    """
    Passes the (variable-resolved) text value straight through.
    Variable substitution has already been done by the engine before execute() is called.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        return {"text": ctx.resolved_inputs.get("text", "")}
