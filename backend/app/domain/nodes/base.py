from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext


class BaseNodeExecutor(ABC):
    """
    Interface every node executor must implement.

    execute() receives a NodeExecutionContext where resolved_inputs already has
    all {{ var }} references substituted with real values from upstream nodes.
    It must return a dict keyed by the node's output field names.
    """

    @abstractmethod
    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        ...
