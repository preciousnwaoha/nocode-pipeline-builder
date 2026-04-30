from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


class OutputExecutor(BaseNodeExecutor):
    """
    Terminal node — captures the final resolved value and its display type.
    Returns them so the engine can include them in final_outputs.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        return {
            "value": ctx.resolved_inputs.get("outputValue", ""),
            "type": ctx.resolved_inputs.get("outputType", "Text"),
        }
