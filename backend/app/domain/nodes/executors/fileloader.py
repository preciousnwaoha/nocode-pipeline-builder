"""
File Loader node executor.

Upload/variable modes operate on runtime file references produced by the
/files/upload API or another node's file output. Filename mode is metadata-only
until object-storage lookup by filename exists.

See backend/docs/node-contracts.md for the implementation roadmap.
"""
from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.storage.local_files import extract_text, is_file_ref


class FileLoaderExecutor(BaseNodeExecutor):
    """Loads a runtime file reference and optionally extracts text."""

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        source_mode = ctx.resolved_inputs.get("sourceMode", "upload")
        process_as_text = str(ctx.resolved_inputs.get("processAsText", "false")).lower() in (
            "true", "1", "yes",
        )

        if source_mode == "filename":
            filename = (ctx.resolved_inputs.get("fileNameInput") or "").strip()
            if not filename:
                raise ValueError("File Loader node: fileNameInput is required in filename mode.")
            return {"file": None, "processed_text": "", "filename": filename}

        file_input_mode = ctx.resolved_inputs.get("fileInputMode", "upload")
        file_ref = (
            ctx.resolved_inputs.get("fileVariable")
            if file_input_mode == "variable"
            else ctx.resolved_inputs.get("file")
        )
        if not is_file_ref(file_ref):
            raise ValueError(
                "File Loader node: expected an uploaded file reference or a file variable."
            )

        filename = str(file_ref.get("filename") or "")
        processed_text = extract_text(file_ref) if process_as_text else ""
        return {
            "file": file_ref,
            "processed_text": processed_text,
            "filename": filename,
        }
