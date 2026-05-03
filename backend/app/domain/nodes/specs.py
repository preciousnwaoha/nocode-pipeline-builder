"""
Node specification registry.

Each NodeSpec describes a node type's contract:
  - fields:   per-field schema (type, required, enum options, numeric ranges, URL)
  - outputs:  output fields the node can produce

OutputField supports conditional visibility via (condition_field, condition_value).
This mirrors the frontend's `for` property on outputFields — an output is only
available when node.data[condition_field] == condition_value.

NodeFieldSpec drives both validation and (eventually) documentation / code-gen:
  - field_type: "str" | "int" | "float" | "enum" | "url"
  - required:   missing or empty value → missing_required_field error
  - enum_values: exhaustive list of accepted strings for "enum" fields
  - min_value / max_value: inclusive bounds for numeric fields

The resolver — NodeSpec.resolve_output_fields(node_data) — returns only the
fields actually available given the node's current configuration, enabling
precise variable validation and accurate autocomplete.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class NodeFieldSpec:
    """
    Schema for a single configurable field on a node.

    field_type values:
      "str"   — any non-empty string (for required fields) or any string (optional)
      "int"   — whole number; coerced from str/float at validation time
      "float" — decimal number; coerced from str/int at validation time
      "enum"  — one of enum_values (case-sensitive, matches frontend dropdown options)
      "url"   — must start with http:// or https://
    """
    name: str
    field_type: str  # "str" | "int" | "float" | "enum" | "url"
    required: bool = True
    enum_values: Tuple[str, ...] = ()
    min_value: Optional[float] = None
    max_value: Optional[float] = None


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
    fields: List[NodeFieldSpec] = field(default_factory=list)
    outputs: List[OutputField] = field(default_factory=list)

    @property
    def required_fields(self) -> List[str]:
        """Backward-compatible list of required field names."""
        return [f.name for f in self.fields if f.required]

    def resolve_output_fields(self, node_data: Dict[str, Any]) -> List[str]:
        """
        Return the output field names available given the node's current config.

        Only fields whose condition is satisfied (or that have no condition) are
        included. This is used by the validator and execution engine to check that
        {{ nodeId.field }} references point to real, currently-available outputs.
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


# ---------------------------------------------------------------------------
# Registry
# Enum values mirror the frontend dropdown options exactly. If a dropdown
# is added or its options change, update both the frontend config and here.
# ---------------------------------------------------------------------------

NODE_SPECS: Dict[str, NodeSpec] = {
    # -------------------------------------------------------------------------
    # input — outputs depend on inputType dropdown selection
    # -------------------------------------------------------------------------
    "input": NodeSpec(
        type="input",
        label="Input",
        fields=[
            NodeFieldSpec(
                name="inputType",
                field_type="enum",
                required=True,
                enum_values=("Text Field", "File"),
            ),
        ],
        outputs=[
            OutputField(name="text",        condition_field="inputType", condition_value="Text Field"),
            OutputField(name="file",        condition_field="inputType", condition_value="File"),
            OutputField(name="parsed_text", condition_field="inputType", condition_value="File"),
            OutputField(name="file_name",   condition_field="inputType", condition_value="File"),
        ],
    ),

    # -------------------------------------------------------------------------
    # text
    # -------------------------------------------------------------------------
    "text": NodeSpec(
        type="text",
        label="Text",
        fields=[
            NodeFieldSpec(name="text", field_type="str", required=True),
        ],
        outputs=[OutputField(name="text")],
    ),

    # -------------------------------------------------------------------------
    # llm
    # model enum mirrors frontend llmNode.config.js options
    # temperature / maxTokens are optional advanced fields
    # -------------------------------------------------------------------------
    "llm": NodeSpec(
        type="llm",
        label="LLM",
        fields=[
            # provider is frontend-only UX; backend routing is by model display name
            NodeFieldSpec(name="provider",    field_type="str",   required=False),
            NodeFieldSpec(name="system",      field_type="str",   required=False),
            NodeFieldSpec(name="prompt",      field_type="str",   required=True),
            NodeFieldSpec(
                name="model",
                field_type="enum",
                required=True,
                # Keep in sync with: frontend llmNode.config.js options
                #   openai.py, anthropic.py, gemini.py, openrouter.py provider configs
                enum_values=(
                    # OpenAI
                    "gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini",
                    # Anthropic
                    "claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5",
                    # Gemini
                    "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash",
                    # OpenRouter (or/ prefix)
                    "or/claude-3.5-sonnet", "or/gemini-2.0-flash",
                    "or/llama-3.3-70b", "or/deepseek-r1", "or/mistral-small",
                ),
            ),
            NodeFieldSpec(name="temperature", field_type="float", required=False, min_value=0.0, max_value=2.0),
            NodeFieldSpec(name="maxTokens",   field_type="int",   required=False, min_value=1,   max_value=32768),
        ],
        outputs=[
            OutputField(name="response"),
            OutputField(name="usage_input_tokens"),
            OutputField(name="usage_output_tokens"),
            OutputField(name="cost_estimate"),
        ],
    ),

    # -------------------------------------------------------------------------
    # output — terminal node, no downstream outputs
    # outputType enum mirrors frontend outputNode.config.js options
    # -------------------------------------------------------------------------
    "output": NodeSpec(
        type="output",
        label="Output",
        fields=[
            NodeFieldSpec(name="outputValue", field_type="str",  required=True),
            NodeFieldSpec(
                name="outputType",
                field_type="enum",
                required=True,
                enum_values=("Text", "Image", "File"),
            ),
        ],
        outputs=[],
    ),

    # -------------------------------------------------------------------------
    # webSearch
    # provider: optional enum — defaults to "exa"
    # maxResults: optional int, 1-20 (Exa/Tavily/Brave all support up to 20)
    # Provider-specific fields are optional str; validated by the provider at runtime.
    # -------------------------------------------------------------------------
    "webSearch": NodeSpec(
        type="webSearch",
        label="Web Search",
        fields=[
            NodeFieldSpec(name="query", field_type="str", required=True),
            NodeFieldSpec(
                name="provider",
                field_type="enum",
                required=False,
                enum_values=("exa", "tavily", "brave"),
            ),
            NodeFieldSpec(
                name="maxResults",
                field_type="int",
                required=False,
                min_value=1,
                max_value=20,
            ),
            # Exa-specific (all optional)
            NodeFieldSpec(name="searchType", field_type="str", required=False),
            NodeFieldSpec(name="category",   field_type="str", required=False),
            # Tavily-specific (all optional)
            NodeFieldSpec(name="searchDepth", field_type="str", required=False),
            NodeFieldSpec(name="topic",       field_type="str", required=False),
            # Brave-specific (all optional)
            NodeFieldSpec(name="freshness",   field_type="str", required=False),
            NodeFieldSpec(name="country",     field_type="str", required=False),
        ],
        outputs=[
            OutputField(name="results"),
            OutputField(name="result_snippets"),
            OutputField(name="result_urls"),
        ],
    ),

    # -------------------------------------------------------------------------
    # api
    # method enum mirrors frontend apiNode.config.js options.
    # The KV array fields (headers, queryParams, body, files) arrive as JSON
    # arrays from the frontend; treated as "str" here since the schema
    # validator only enforces presence and enum/url constraints.
    # -------------------------------------------------------------------------
    "api": NodeSpec(
        type="api",
        label="API",
        fields=[
            NodeFieldSpec(name="url", field_type="url", required=True),
            NodeFieldSpec(
                name="method",
                field_type="enum",
                required=True,
                enum_values=("GET", "POST", "PUT", "DELETE", "PATCH"),
            ),
            NodeFieldSpec(name="headers",        field_type="str", required=False),
            NodeFieldSpec(name="queryParams",    field_type="str", required=False),
            NodeFieldSpec(name="body",           field_type="str", required=False),
            NodeFieldSpec(name="bodyRaw",        field_type="str", required=False),
            NodeFieldSpec(name="bodyRawContent", field_type="str", required=False),
            NodeFieldSpec(name="files",          field_type="str", required=False),
        ],
        outputs=[
            OutputField(name="response"),
            OutputField(name="status_code"),
        ],
    ),

    # -------------------------------------------------------------------------
    # time
    # All fields optional for backward compatibility with old nodes.
    # mode: "now" (default) | "manual"
    # manualTime: used only when mode=="manual"; validated by executor at runtime
    # -------------------------------------------------------------------------
    "time": NodeSpec(
        type="time",
        label="Time",
        fields=[
            NodeFieldSpec(
                name="timezone",
                field_type="enum",
                required=False,
                enum_values=("UTC", "EST", "PST", "CST", "MST", "GMT", "CET", "JST", "IST"),
            ),
            NodeFieldSpec(
                name="format",
                field_type="enum",
                required=False,
                enum_values=("MM/DD/YYYY", "DD/MM/YYYY", "YYYY-MM-DD", "timestamp", "ISO", "human"),
            ),
            NodeFieldSpec(
                name="mode",
                field_type="enum",
                required=False,
                enum_values=("now", "manual"),
            ),
            NodeFieldSpec(name="manualTime", field_type="str", required=False),
        ],
        outputs=[OutputField(name="now")],
    ),

    # -------------------------------------------------------------------------
    # wait
    # duration: 0 – 3600 s (max 1 hour in seconds; multiplied by unit)
    # unit enum mirrors frontend waitNode.config.js options
    # -------------------------------------------------------------------------
    "wait": NodeSpec(
        type="wait",
        label="Wait",
        fields=[
            NodeFieldSpec(name="duration", field_type="float", required=True, min_value=0.0, max_value=3600.0),
            NodeFieldSpec(
                name="unit",
                field_type="enum",
                required=False,
                enum_values=("seconds", "minutes", "hours"),
            ),
        ],
        outputs=[OutputField(name="done")],
    ),

    # -------------------------------------------------------------------------
    # youtubeTranscript
    # -------------------------------------------------------------------------
    "youtubeTranscript": NodeSpec(
        type="youtubeTranscript",
        label="YouTube Transcript",
        fields=[
            NodeFieldSpec(name="url", field_type="url", required=True),
        ],
        outputs=[OutputField(name="transcript")],
    ),

    # -------------------------------------------------------------------------
    # fileLoader — scaffold
    # sourceMode required: "upload" (FileField composite) | "filename" (text input)
    # Sub-keys written by the FileField component are optional str fields.
    # -------------------------------------------------------------------------
    "fileLoader": NodeSpec(
        type="fileLoader",
        label="File Loader",
        fields=[
            NodeFieldSpec(
                name="sourceMode",
                field_type="enum",
                required=True,
                enum_values=("upload", "filename"),
            ),
            NodeFieldSpec(name="fileInputMode",  field_type="str", required=False),
            NodeFieldSpec(name="fileVariable",   field_type="str", required=False),
            NodeFieldSpec(name="file_name",      field_type="str", required=False),
            NodeFieldSpec(name="fileNameInput",  field_type="str", required=False),
            NodeFieldSpec(name="processAsText",  field_type="str", required=False),
        ],
        outputs=[
            OutputField(name="file"),
            OutputField(name="processed_text"),
            OutputField(name="filename"),
        ],
    ),

    # -------------------------------------------------------------------------
    # urlScraper — partially implemented (single-page only)
    # scrapeSubpages / useProxy / maxPages are optional and executor-validated
    # -------------------------------------------------------------------------
    "urlScraper": NodeSpec(
        type="urlScraper",
        label="URL Scraper",
        fields=[
            NodeFieldSpec(name="url", field_type="url", required=True),
            NodeFieldSpec(
                name="maxPages",
                field_type="int",
                required=False,
                min_value=1,
                max_value=20,
            ),
        ],
        outputs=[
            OutputField(name="text"),
            OutputField(name="pages"),
        ],
    ),

    # -------------------------------------------------------------------------
    # codeExecution — scaffold only; execution disabled until sandbox exists
    # -------------------------------------------------------------------------
    "codeExecution": NodeSpec(
        type="codeExecution",
        label="Code Execution",
        fields=[
            NodeFieldSpec(
                name="language",
                field_type="enum",
                required=True,
                enum_values=("python", "javascript", "bash"),
            ),
            NodeFieldSpec(name="code", field_type="str", required=True),
            NodeFieldSpec(name="input", field_type="str", required=False),
        ],
        outputs=[
            OutputField(name="stdout"),
            OutputField(name="stderr"),
            OutputField(name="result"),
            OutputField(name="exit_code"),
        ],
    ),

    # -------------------------------------------------------------------------
    # workflow — scaffold only; requires workflow persistence layer
    # -------------------------------------------------------------------------
    "workflow": NodeSpec(
        type="workflow",
        label="Workflow",
        fields=[
            NodeFieldSpec(name="workflowId", field_type="str", required=True),
        ],
        outputs=[
            OutputField(name="output"),
        ],
    ),

    # -------------------------------------------------------------------------
    # textSplitter — splits text into overlapping chunks for RAG ingestion
    # chunk_size / chunk_overlap are optional int fields; validated at runtime
    # -------------------------------------------------------------------------
    "textSplitter": NodeSpec(
        type="textSplitter",
        label="Text Splitter",
        fields=[
            NodeFieldSpec(name="text",          field_type="str", required=True),
            NodeFieldSpec(name="chunk_size",    field_type="int", required=False,
                          min_value=50, max_value=8192),
            NodeFieldSpec(name="chunk_overlap", field_type="int", required=False,
                          min_value=0,  max_value=4096),
        ],
        outputs=[
            OutputField(name="chunks"),
            OutputField(name="chunk_count"),
        ],
    ),

    # -------------------------------------------------------------------------
    # vectorUpsert — embeds chunks and stores them in a Knowledge Base
    # knowledge_base_id is a runtime reference; validated by executor
    # -------------------------------------------------------------------------
    "vectorUpsert": NodeSpec(
        type="vectorUpsert",
        label="Vector Upsert",
        fields=[
            NodeFieldSpec(name="chunks",            field_type="str", required=True),
            NodeFieldSpec(name="knowledge_base_id", field_type="str", required=True),
            NodeFieldSpec(name="doc_id",            field_type="str", required=False),
            NodeFieldSpec(name="metadata",          field_type="str", required=False),
        ],
        outputs=[
            OutputField(name="upserted_count"),
            OutputField(name="doc_id"),
        ],
    ),

    # -------------------------------------------------------------------------
    # vectorRetrieve — embeds a query and searches a Knowledge Base
    # -------------------------------------------------------------------------
    "vectorRetrieve": NodeSpec(
        type="vectorRetrieve",
        label="Vector Retrieve",
        fields=[
            NodeFieldSpec(name="query",             field_type="str",   required=True),
            NodeFieldSpec(name="knowledge_base_id", field_type="str",   required=True),
            NodeFieldSpec(name="top_k",             field_type="int",   required=False,
                          min_value=1, max_value=20),
            NodeFieldSpec(name="score_threshold",   field_type="float", required=False,
                          min_value=0.0, max_value=1.0),
        ],
        outputs=[
            OutputField(name="results"),
            OutputField(name="result_scores"),
            OutputField(name="result_metadata"),
            OutputField(name="context"),
        ],
    ),
}


def get_node_spec(node_type: str) -> Optional[NodeSpec]:
    return NODE_SPECS.get(node_type)
