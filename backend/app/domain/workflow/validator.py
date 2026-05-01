from __future__ import annotations

from collections import defaultdict, deque
from typing import Any, Dict, List, Set

from app.domain.nodes.specs import NodeSpec, get_node_spec
from app.domain.workflow.graph import (
    extract_variables,
    get_node_runtime_type,
    iter_string_values,
)
from app.schemas.workflow import Node, ValidationIssue, ValidationResult, WorkflowDefinition


def _validate_node_fields(
    node_id: str,
    node_data: Dict[str, Any],
    spec: NodeSpec,
) -> List[ValidationIssue]:
    """
    Validate each field in node_data against its NodeFieldSpec.
    Checks: required, enum membership, numeric type and range, URL scheme.
    """
    issues: List[ValidationIssue] = []

    for field_spec in spec.fields:
        value = node_data.get(field_spec.name)
        is_absent = value is None or value == ""

        # Required check — must come before type checks
        if field_spec.required and is_absent:
            issues.append(ValidationIssue(
                code="missing_required_field",
                message=f'Node "{node_id}" is missing required field "{field_spec.name}".',
                node_id=node_id,
            ))
            continue

        if is_absent:
            continue  # Optional field not provided — nothing more to check

        str_value = str(value)

        if field_spec.field_type == "enum":
            if str_value not in field_spec.enum_values:
                opts = ", ".join(f'"{v}"' for v in field_spec.enum_values)
                issues.append(ValidationIssue(
                    code="invalid_enum_value",
                    message=(
                        f'Node "{node_id}" field "{field_spec.name}" has invalid value '
                        f'"{value}". Allowed: {opts}.'
                    ),
                    node_id=node_id,
                ))

        elif field_spec.field_type in ("float", "int"):
            try:
                num = float(str_value)
                if field_spec.field_type == "int" and num != int(num):
                    raise ValueError("not a whole number")
            except (TypeError, ValueError):
                kind = "whole number" if field_spec.field_type == "int" else "number"
                issues.append(ValidationIssue(
                    code="invalid_field_type",
                    message=f'Node "{node_id}" field "{field_spec.name}" must be a {kind}, got "{value}".',
                    node_id=node_id,
                ))
                continue

            if field_spec.min_value is not None and num < field_spec.min_value:
                issues.append(ValidationIssue(
                    code="field_out_of_range",
                    message=(
                        f'Node "{node_id}" field "{field_spec.name}" must be '
                        f'>= {field_spec.min_value}, got {value}.'
                    ),
                    node_id=node_id,
                ))
            if field_spec.max_value is not None and num > field_spec.max_value:
                issues.append(ValidationIssue(
                    code="field_out_of_range",
                    message=(
                        f'Node "{node_id}" field "{field_spec.name}" must be '
                        f'<= {field_spec.max_value}, got {value}.'
                    ),
                    node_id=node_id,
                ))

        elif field_spec.field_type == "url":
            # Skip format check when the value is (or contains) a template variable —
            # it will be resolved to a real URL before execution.
            if "{{" in str_value:
                pass
            elif not (str_value.startswith("http://") or str_value.startswith("https://")):
                issues.append(ValidationIssue(
                    code="invalid_url",
                    message=(
                        f'Node "{node_id}" field "{field_spec.name}" must be a valid '
                        f'HTTP/HTTPS URL, got "{value}".'
                    ),
                    node_id=node_id,
                ))

    return issues


def _has_kv_rows(value: Any) -> bool:
    return isinstance(value, list) and any(
        isinstance(row, dict) and row.get("key") for row in value
    )


def _validate_cross_fields(node: Node, node_type: str) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    data = node.data

    if node_type == "fileLoader":
        source_mode = data.get("sourceMode")
        if source_mode == "upload":
            input_mode = data.get("fileInputMode") or "upload"
            if input_mode == "upload" and not data.get("file"):
                issues.append(ValidationIssue(
                    code="missing_required_field",
                    message=f'Node "{node.id}" is missing required field "file".',
                    node_id=node.id,
                ))
            elif input_mode == "variable" and not data.get("fileVariable"):
                issues.append(ValidationIssue(
                    code="missing_required_field",
                    message=f'Node "{node.id}" is missing required field "fileVariable".',
                    node_id=node.id,
                ))
            elif input_mode not in ("upload", "variable"):
                issues.append(ValidationIssue(
                    code="invalid_enum_value",
                    message=f'Node "{node.id}" field "fileInputMode" must be "upload" or "variable".',
                    node_id=node.id,
                ))
        elif source_mode == "filename" and not data.get("fileNameInput"):
            issues.append(ValidationIssue(
                code="missing_required_field",
                message=f'Node "{node.id}" is missing required field "fileNameInput".',
                node_id=node.id,
            ))

    if node_type == "time":
        if data.get("mode") == "manual" and not data.get("manualTime"):
            issues.append(ValidationIssue(
                code="missing_required_field",
                message=f'Node "{node.id}" is missing required field "manualTime".',
                node_id=node.id,
            ))

    if node_type == "api":
        method = str(data.get("method") or "GET").upper()
        has_files = _has_kv_rows(data.get("files"))
        body_raw = data.get("bodyRaw") is True or str(data.get("bodyRaw")).lower() in ("true", "yes", "1")
        if has_files and method == "GET":
            issues.append(ValidationIssue(
                code="invalid_field_combination",
                message=f'Node "{node.id}" cannot send multipart files with GET.',
                node_id=node.id,
            ))
        if has_files and body_raw:
            issues.append(ValidationIssue(
                code="invalid_field_combination",
                message=f'Node "{node.id}" cannot combine raw JSON body with multipart files.',
                node_id=node.id,
            ))

    return issues


def validate_workflow(workflow: WorkflowDefinition) -> ValidationResult:
    errors: List[ValidationIssue] = []
    warnings: List[ValidationIssue] = []

    node_ids: Set[str] = set()
    node_map: Dict[str, Node] = {}

    # 1) Unique node ids + known node types
    for node in workflow.nodes:
        if node.id in node_ids:
            errors.append(ValidationIssue(
                code="duplicate_node_id",
                message=f'Duplicate node id "{node.id}".',
                node_id=node.id,
            ))
            continue

        node_ids.add(node.id)
        node_map[node.id] = node

        node_type = get_node_runtime_type(node)
        spec = get_node_spec(node_type)
        if spec is None:
            errors.append(ValidationIssue(
                code="unknown_node_type",
                message=f'Unknown node type "{node_type}" on node "{node.id}".',
                node_id=node.id,
            ))
            continue

        # 2) Full field schema validation (type, required, enum, range, URL)
        errors.extend(_validate_node_fields(node.id, node.data, spec))
        errors.extend(_validate_cross_fields(node, node_type))

    # 3) Edges reference existing nodes; explicit self-edges are rejected early
    for index, edge in enumerate(workflow.edges):
        if edge.source == edge.target:
            errors.append(ValidationIssue(
                code="self_edge",
                message=f'Edge at index {index} connects node "{edge.source}" to itself.',
                edge_index=index,
            ))
            continue  # Skip source/target existence checks for self-edges
        if edge.source not in node_ids:
            errors.append(ValidationIssue(
                code="unknown_edge_source",
                message=f'Edge source "{edge.source}" does not exist.',
                edge_index=index,
            ))
        if edge.target not in node_ids:
            errors.append(ValidationIssue(
                code="unknown_edge_target",
                message=f'Edge target "{edge.target}" does not exist.',
                edge_index=index,
            ))

    # 4) Variable references resolve to real, currently-available outputs
    #    Uses resolve_output_fields(node_data) — conditional outputs are only
    #    valid when their condition is actually met in the source node's config.
    for node in workflow.nodes:
        node_type = get_node_runtime_type(node)
        spec = get_node_spec(node_type)
        if spec is None:
            continue

        for string_value in iter_string_values(node.data):
            for source_node_id, output_field in extract_variables(string_value):
                if source_node_id not in node_ids:
                    errors.append(ValidationIssue(
                        code="unknown_variable_source",
                        message=f'Node "{node.id}" references unknown node "{source_node_id}".',
                        node_id=node.id,
                    ))
                    continue

                source_node = node_map[source_node_id]
                source_type = get_node_runtime_type(source_node)
                source_spec = get_node_spec(source_type)
                if source_spec is None:
                    continue

                # Resolve against the source node's actual config, not all possible outputs
                available = source_spec.resolve_output_fields(source_node.data)
                if output_field not in available:
                    errors.append(ValidationIssue(
                        code="unknown_variable_field",
                        message=(
                            f'Node "{node.id}" references output field '
                            f'"{output_field}" on "{source_node_id}", '
                            f'but it is not available given its current configuration. '
                            f'Available: {available or ["(none)"]}'
                        ),
                        node_id=node.id,
                    ))

    # 5) Build dependency graph (edges + implicit variable dependencies)
    graph: Dict[str, Set[str]] = defaultdict(set)
    indegree: Dict[str, int] = {node.id: 0 for node in workflow.nodes}

    def add_dependency(source: str, target: str) -> None:
        if source == target:
            errors.append(ValidationIssue(
                code="self_dependency",
                message=f'Node "{target}" depends on itself.',
                node_id=target,
            ))
            return
        if target not in graph[source]:
            graph[source].add(target)
            indegree[target] += 1

    for edge in workflow.edges:
        if edge.source in node_ids and edge.target in node_ids:
            add_dependency(edge.source, edge.target)

    for node in workflow.nodes:
        for string_value in iter_string_values(node.data):
            for source_node_id, _ in extract_variables(string_value):
                if source_node_id in node_ids:
                    add_dependency(source_node_id, node.id)

    # 6) Topological sort — Kahn's algorithm
    queue = deque(nid for nid, deg in indegree.items() if deg == 0)
    topological_order: List[str] = []
    while queue:
        current = queue.popleft()
        topological_order.append(current)
        for neighbor in graph[current]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)

    # 7) Cycle detection
    if len(topological_order) != len(workflow.nodes):
        errors.append(ValidationIssue(
            code="cycle_detected",
            message="The workflow graph contains a cycle.",
        ))

    is_valid = len(errors) == 0
    return ValidationResult(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
        topological_order=topological_order if is_valid else [],
    )
