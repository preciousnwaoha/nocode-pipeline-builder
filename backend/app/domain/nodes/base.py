from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict

from app.domain.execution.context import NodeExecutionContext


class BaseNodeExecutor(ABC):
    """
    Interface every node executor must implement.

    execute() receives a NodeExecutionContext where resolved_inputs already has
    all {{ var }} references substituted with real values from upstream nodes.
    It must return a dict keyed by the node's output field names.

    stream_execute() is the streaming variant. It is an async generator that
    yields intermediate token events and a final "done" event:
      {"type": "token", "token": str}      — partial text (LLM nodes only)
      {"type": "done",  "outputs": dict}   — final outputs (same shape as execute())

    Default: wraps execute() and yields a single "done" event.
    Override in executors that support true token streaming (e.g. LLMExecutor).
    """

    @abstractmethod
    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        ...

    async def stream_execute(
        self, ctx: NodeExecutionContext
    ) -> AsyncGenerator[Dict[str, Any], None]:
        outputs = await self.execute(ctx)
        yield {"type": "done", "outputs": outputs}
