from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


class InputExecutor(BaseNodeExecutor):
    """
    Returns the user-supplied input value under the correct output field name.

    Text Field → { "text": <value of the text field> }
    File       → { "file": ..., "parsed_text": ..., "file_name": ... }
                 File handling is a stub until file upload is implemented.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        inputs = ctx.resolved_inputs
        input_type = inputs.get("inputType", "Text Field")

        if input_type == "Text Field":
            return {"text": inputs.get("text", "")}

        if input_type == "File":
            # File upload is not yet implemented — return stubs so the engine
            # can run without crashing. Real implementation will populate these
            # from uploaded file content.
            return {
                "file": inputs.get("file", None),
                "parsed_text": inputs.get("parsed_text", ""),
                "file_name": inputs.get("file_name", ""),
            }

        raise ValueError(f"InputExecutor: unknown inputType '{input_type}'")
