"""
Code Execution node executor — scaffold.

SECURITY NOTE
─────────────
Arbitrary code execution is **disabled** and will remain disabled until a
proper sandbox/container worker exists. Running user-authored code directly
in the FastAPI process allows:

  • Reading environment variables (API keys, secrets)
  • Arbitrary network access to internal services
  • Forking infinite processes (CPU/RAM exhaustion)
  • Writing to the filesystem

Production architecture required before enabling:
  1. Separate worker service (NOT the FastAPI process)
  2. Per-run container or microVM with no access to .env
  3. CPU / memory / time limits
  4. Restricted filesystem and network
  5. Stdout/stderr capture with size limits
  6. Queue-based execution + result storage

For local development you can later add:
  ENABLE_UNSAFE_LOCAL_CODE_EXECUTION=false
and refuse to run unless it is explicitly set to "true". It must default false.

See backend/docs/node-contracts.md for the full safety checklist.
"""
from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


class CodeExecutionExecutor(BaseNodeExecutor):
    """
    Scaffold: Code Execution node.

    Always raises RuntimeError — code execution is intentionally disabled
    until a secure sandbox worker is added.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        language = ctx.resolved_inputs.get("language", "python")
        raise RuntimeError(
            f"Code execution is not enabled (language={language!r}). "
            "A sandbox worker is required before the Code Execution node can run. "
            "See backend/docs/node-contracts.md for the production safety requirements."
        )
