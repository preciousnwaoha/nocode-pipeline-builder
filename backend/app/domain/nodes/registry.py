from __future__ import annotations

from typing import Dict, Optional

from app.domain.nodes.base import BaseNodeExecutor


class ExecutorRegistry:
    """
    Maps node type strings to their executor instances.
    Executors are registered at startup; unregistered types produce a clear error
    at execution time rather than an AttributeError or silent failure.
    """

    def __init__(self) -> None:
        self._executors: Dict[str, BaseNodeExecutor] = {}

    def register(self, node_type: str, executor: BaseNodeExecutor) -> None:
        self._executors[node_type] = executor

    def get(self, node_type: str) -> Optional[BaseNodeExecutor]:
        return self._executors.get(node_type)

    def registered_types(self) -> list[str]:
        return list(self._executors.keys())


# Module-level default registry — populated in app/main.py at startup.
default_registry = ExecutorRegistry()
