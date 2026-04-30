from __future__ import annotations

import asyncio
from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


_UNIT_MULTIPLIERS = {
    "seconds": 1,
    "minutes": 60,
    "hours": 3600,
}


class WaitExecutor(BaseNodeExecutor):
    """
    Pauses execution for the configured duration.
    Uses asyncio.sleep so it does not block the event loop.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        duration = float(ctx.resolved_inputs.get("duration", 1))
        unit = ctx.resolved_inputs.get("unit", "seconds")
        multiplier = _UNIT_MULTIPLIERS.get(unit, 1)
        await asyncio.sleep(duration * multiplier)
        return {"done": "complete"}
