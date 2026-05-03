"""
Text Splitter node executor.

Splits a long text into overlapping chunks for downstream embedding and upsert.
Pure Python — no external dependencies.

Algorithm: recursive character splitting.
  1. Try to split on double newline (paragraph boundary)
  2. Fall back to single newline
  3. Fall back to sentence-ending punctuation + space
  4. Fall back to space (word boundary)
  5. Hard-cut on chunk_size if no separator found

Overlap copies the last `chunk_overlap` characters of the previous chunk to
the start of the next, preserving context across boundaries.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor

_SEPARATORS = ["\n\n", "\n", ". ", " "]


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Recursive character splitter with overlap."""
    if not text.strip():
        return []

    chunks: List[str] = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunk = text[start:].strip()
            if chunk:
                chunks.append(chunk)
            break

        # Look for the best split point within [start, end]
        split_at = end
        for sep in _SEPARATORS:
            pos = text.rfind(sep, start, end)
            if pos > start:
                split_at = pos + len(sep)
                break

        chunk = text[start:split_at].strip()
        if chunk:
            chunks.append(chunk)

        # Next start: split_at minus overlap
        start = max(start + 1, split_at - chunk_overlap)

    return chunks


class TextSplitterExecutor(BaseNodeExecutor):
    """
    Splits input text into overlapping chunks.

    Inputs:
      text          — the text to split (required)
      chunk_size    — target chunk length in characters (default 512)
      chunk_overlap — overlap between consecutive chunks in characters (default 50)

    Outputs:
      chunks        — list[str] of text chunks
      chunk_count   — int
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        text = str(ctx.resolved_inputs.get("text") or "").strip()
        if not text:
            raise ValueError(
                f"TextSplitter node '{ctx.node_id}': 'text' input is empty."
            )

        try:
            chunk_size = int(ctx.resolved_inputs.get("chunk_size") or 512)
        except (TypeError, ValueError):
            chunk_size = 512

        try:
            chunk_overlap = int(ctx.resolved_inputs.get("chunk_overlap") or 50)
        except (TypeError, ValueError):
            chunk_overlap = 50

        chunk_size = max(50, chunk_size)
        chunk_overlap = max(0, min(chunk_overlap, chunk_size // 2))

        chunks = _split_text(text, chunk_size, chunk_overlap)

        return {
            "chunks":      chunks,
            "chunk_count": len(chunks),
        }
