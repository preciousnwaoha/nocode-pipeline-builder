"""
Node specification registry.

Each NodeSpec describes a node type's contract:
  - required_fields: field names that must be non-empty in node.data
  - outputs: the output fields the node can produce

OutputField supports conditional visibility via (condition_field, condition_value).
This mirrors the frontend's `for` property on outputFields — an output is only
available when node.data[condition_field] == condition_value.

The resolver — NodeSpec.resolve_output_fields(node_data) — returns only the
fields actually available given the node's current configuration, enabling
precise variable validation and accurate autocomplete.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class OutputField:
    """
    A single output field a node can produce.

    Unconditional (condition_field is None):
        Always available regardless of node config.

    Conditional (condition_field + condition_value set):
        Only available when node.data[condition_field] == condition_value.
        Maps directly to the frontend outputFields[].for property.
    """
    name: str
    condition_field: Optional[str] = None
    condition_value: Optional[str] = None


@dataclass(frozen=True)
class NodeSpec:
    type: str
    label: str
    required_fields: List[str] = field(default_factory=list)
    outputs: List[OutputField] = field(default_factory=list)

    def resolve_output_fields(self, node_data: Dict[str, Any]) -> List[str]:
        """
        Return the output field names available given the node's current config.

        Only fields whose condition is satisfied (or that have no condition) are
        returned. This is what the validator and execution engine should use —
        not all_output_field_names.
        """
        result = []
        for output in self.outputs:
            if output.condition_field is None:
                result.append(output.name)
            elif node_data.get(output.condition_field) == output.condition_value:
                result.append(output.name)
        return result

    @property
    def all_output_field_names(self) -> List[str]:
        """
        All possible output field names regardless of conditions.
        Useful for static analysis and documentation — do not use for validation.
        """
        return [o.name for o in self.outputs]


NODE_SPECS: Dict[str, NodeSpec] = {
    # -------------------------------------------------------------------------
    # input — outputs depend on inputType dropdown selection
    # -------------------------------------------------------------------------
    "input": NodeSpec(
        type="input",
        label="Input",
        required_fields=["inputType"],
        outputs=[
            OutputField(name="text",        condition_field="inputType", condition_value="Text Field"),
            OutputField(name="file",        condition_field="inputType", condition_value="File"),
            OutputField(name="parsed_text", condition_field="inputType", condition_value="File"),
            OutputField(name="file_name",   condition_field="inputType", condition_value="File"),
        ],
    ),

    # -------------------------------------------------------------------------
    # Unconditional nodes — all outputs always available
    # -------------------------------------------------------------------------
    "text": NodeSpec(
        type="text",
        label="Text",
        required_fields=["text"],
        outputs=[OutputField(name="text")],
    ),
    "llm": NodeSpec(
        type="llm",
        label="LLM",
        required_fields=["system", "prompt", "model"],
        outputs=[OutputField(name="response")],
    ),
    "output": NodeSpec(
        type="output",
        label="Output",
        required_fields=["outputValue", "outputType"],
        outputs=[],   # terminal node — produces no downstream outputs
    ),
    "webSearch": NodeSpec(
        type="webSearch",
        label="Web Search",
        required_fields=["query"],
        outputs=[OutputField(name="results")],
    ),
    "api": NodeSpec(
        type="api",
        label="API",
        required_fields=["url", "method"],
        outputs=[OutputField(name="response")],
    ),
    "time": NodeSpec(
        type="time",
        label="Time",
        required_fields=[],
        outputs=[OutputField(name="now")],
    ),
    "wait": NodeSpec(
        type="wait",
        label="Wait",
        required_fields=["duration"],
        outputs=[OutputField(name="done")],
    ),
    "youtubeTranscript": NodeSpec(
        type="youtubeTranscript",
        label="YouTube Transcript",
        required_fields=["url"],
        outputs=[OutputField(name="transcript")],
    ),
}


def get_node_spec(node_type: str) -> Optional[NodeSpec]:
    return NODE_SPECS.get(node_type)
