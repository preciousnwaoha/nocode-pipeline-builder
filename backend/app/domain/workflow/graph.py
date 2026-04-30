"""
Shared graph utilities used by both the validator and the execution engine.

The variable syntax mirrors the frontend exactly:
  {{ nodeId.outputField }}

where both nodeId and outputField match [a-zA-Z_][a-zA-Z0-9_]* — alphanumeric
plus underscore, no hyphens. This is identical to the frontend's variableRegex
in src/utils/variableExtractor.js.
"""
from __future__ import annotations

import re
from typing import Any, Generator, List, Tuple

from app.schemas.workflow import Node


# Must stay in sync with the frontend's variableRegex in variableExtractor.js:
#   /\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}/g
VARIABLE_PATTERN = re.compile(
    r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}"
)


def iter_string_values(value: Any) -> Generator[str, None, None]:
    """Recursively yield every string buried inside dicts, lists, or plain values."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from iter_string_values(v)
    elif isinstance(value, list):
        for item in value:
            yield from iter_string_values(item)


def extract_variables(text: str) -> List[Tuple[str, str]]:
    """
    Return unique (node_id, output_field) pairs found in a string, preserving
    first-occurrence order then sorted by node_id → output_field.

    Mirrors the frontend's extractVariables() deduplication and sort behaviour.
    Duplicates (same node_id + output_field appearing more than once) are collapsed
    to a single entry.
    """
    seen: dict[str, Tuple[str, str]] = {}
    for node_id, output_field in VARIABLE_PATTERN.findall(text or ""):
        key = f"{node_id}.{output_field}"
        if key not in seen:
            seen[key] = (node_id, output_field)
    return sorted(seen.values(), key=lambda t: (t[0], t[1]))


def remove_variables_from_source(text: str, source_node_id: str) -> str:
    """
    Remove all {{ source_node_id.anything }} references from text.

    Mirrors the frontend's removeVariablesFromSource() in variableExtractor.js.
    Used when an edge is deleted and the source node's variables should be
    stripped from downstream text fields.
    """
    if not text or not source_node_id:
        return text
    pattern = re.compile(
        r"\{\{\s*" + re.escape(source_node_id) + r"\.[a-zA-Z_][a-zA-Z0-9_]*\s*\}\}"
    )
    return pattern.sub("", text).strip()


def get_node_runtime_type(node: Node) -> str:
    """
    The frontend stores the semantic node type in node.data['nodeType'].
    node.type is always 'default' in the current frontend build.
    Prefer nodeType, fall back to type.
    """
    return str(node.data.get("nodeType") or node.type)
