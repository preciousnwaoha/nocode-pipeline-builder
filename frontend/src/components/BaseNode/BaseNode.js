// frontend/src/components/BaseNode/BaseNode.js
import React, { useCallback, useRef, useState } from "react";
import { Handle, Position } from "reactflow";
import { useStore } from "../../store";
import { FieldRenderer } from "./FieldRenderer";
import {
  CircleXIcon,
  InfoIcon,
  PanelLeftCloseIcon,
  PanelLeftOpenIcon,
  Plus,
  CheckCircle,
  XCircle,
  Loader,
} from "lucide-react";

/**
 * Base node component that renders nodes based on configuration
 * Features:
 * - Editable node name
 * - Dynamic handle rendering based on outputFields
 * - Pending edge warning UI
 * - Variable-based edge management
 */
export const BaseNode = ({ id, data, config }) => {
  const updateNodeField = useStore((state) => state.updateNodeField);
  const renameNode = useStore((state) => state.renameNode);
  const getNodeOutputFields = useStore((state) => state.getNodeOutputFields);
  const extractNodeVariables = useStore((state) => state.extractNodeVariables);
  const isValidVariable = useStore((state) => state.isValidVariable);
  const onNodesChange = useStore((state) => state.onNodesChange);
  const edges = useStore((state) => state.edges);
  const nodes = useStore((state) => state.nodes);

  // Handle node deletion
  const handleDeleteNode = () => {
    onNodesChange([{ type: "remove", id }]);
  };

  const [outputsShown, setOutputsShown] = useState(false);

  // Check for invalid variable references in this node
  const usedVariables = extractNodeVariables(id);
  const invalidVariables = usedVariables.filter(
    (v) => !isValidVariable(v.nodeId, v.outputField)
  );

  const [isEditingName, setIsEditingName] = useState(false);
  const [tempName, setTempName] = useState(data.name || id);
  const debounceTimers = useRef({});

  // Debounced update for text inputs (300ms delay)
  const debouncedUpdate = useCallback(
    (fieldName, value) => {
      if (debounceTimers.current[fieldName]) {
        clearTimeout(debounceTimers.current[fieldName]);
      }

      debounceTimers.current[fieldName] = setTimeout(() => {
        updateNodeField(id, fieldName, value);
      }, 300);
    },
    [id, updateNodeField]
  );

  // Handle field changes
  const handleFieldChange = useCallback(
    (fieldName, value) => {
      const field = config.fields?.find((f) => f.name === fieldName);

      // Use debouncing for text/integer, immediate for others
      if (field?.type === "text" || field?.type === "integer") {
        debouncedUpdate(fieldName, value);
      } else {
        updateNodeField(id, fieldName, value);
      }
    },
    [id, config.fields, debouncedUpdate, updateNodeField]
  );

  // Handle blur events - save immediately
  const handleFieldBlur = useCallback(
    (fieldName, value) => {
      if (debounceTimers.current[fieldName]) {
        clearTimeout(debounceTimers.current[fieldName]);
      }
      updateNodeField(id, fieldName, value);
    },
    [id, updateNodeField]
  );

  // Handle name editing
  const handleNameBlur = () => {
    if (tempName && tempName !== (data.name || id)) {
      renameNode(id, tempName);
    }
    setIsEditingName(false);
  };

  const handleNameKeyDown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleNameBlur();
    } else if (e.key === "Escape") {
      setTempName(data.name || id);
      setIsEditingName(false);
    }
  };

  // Get dynamic output fields for this node
  const outputFields = getNodeOutputFields(id);

  // Render single source handle (centered vertically) with plus icon
  // One handle gives access to all output fields via the variable system
  const renderSourceHandle = () => {
    if (!outputFields || outputFields.length === 0) return null;

    return (
      <div
        className="absolute right-0 top-1/2 -translate-y-1/2 translate-x-1/2 z-10"
        style={{ width: "1rem", height: "1rem" }}
      >
        <Handle
          type="source"
          position={Position.Right}
          id={`${id}-output`}
          style={{
            position: "relative",
            top: 0,
            left: 0,
            transform: "none",
            width: "100%",
            height: "100%",
            border: "1.5px solid white",
          }}
          className="!bg-primary-500"
        />
        <Plus
          size={8}
          className="absolute inset-0 m-auto text-white pointer-events-none"
          strokeWidth={3}
        />
      </div>
    );
  };

  // Render single target handle (centered vertically) with plus icon
  // Input node should NOT have a target handle (it's a source-only node)
  const renderTargetHandle = () => {
    if (data.nodeType === "input") {
      return null;
    }

    return (
      <div
        className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1/2 z-10"
        style={{ width: "1rem", height: "1rem" }}
      >
        <Handle
          type="target"
          position={Position.Left}
          id={`${id}-target`}
          style={{
            position: "relative",
            top: 0,
            left: 0,
            transform: "none",
            width: "100%",
            height: "100%",
            border: "1.5px solid white",
          }}
          className="!bg-primary-500"
        />
        <Plus
          size={10}
          className="absolute inset-0 m-auto text-white pointer-events-none"
          strokeWidth={3}
        />
      </div>
    );
  };

  // Check for pending edges
  const pendingEdges = edges.filter(
    (e) => e.target === id && e.data?.isPending
  );

  // Get source nodes for pending edges
  const pendingSourceNodes = pendingEdges
    .map((edge) => {
      const sourceNode = nodes.find((n) => n.id === edge.source);
      return sourceNode;
    })
    .filter(Boolean);

  // Handle adding variable from pending edge warning
  const handleAddVariableFromWarning = (sourceNodeId, outputField) => {
    // Find first text field and append variable
    const firstTextField = config.fields?.find((f) => f.type === "text");
    if (firstTextField) {
      const currentValue = data[firstTextField.name] || "";
      const variable = `{{ ${sourceNodeId}.${outputField} }}`;
      const newValue = currentValue ? `${currentValue} ${variable}` : variable;
      updateNodeField(id, firstTextField.name, newValue);
    }
  };

  const IconComponent = config.icon;
  const nodeWidth = config.style?.width || 200;
  const nodeHeight = config.style?.height || "auto";

  return (
    <div
      className="relative bg-white border-2 border-blue-200 rounded-xl shadow-lg hover:shadow-xl transition-all p-1 pb-2"
      style={{
        minWidth: nodeWidth,
        width: nodeWidth,
        minHeight: nodeHeight === "auto" ? 80 : nodeHeight,
        height: nodeHeight === "auto" ? "auto" : nodeHeight,
      }}
    >
      {/* Render target handle (single, centered) */}
      {renderTargetHandle()}

      {/* Node header with icon and label */}
      <div className="border border-slate-300 rounded-md bg-slate-200 px-1 py-1 mb-2">
        <div className="flex justify-between items-center gap-2 mb-1 ">
          <div className="flex items-center gap-2">
            {IconComponent && (
              <IconComponent
                size={16}
                className="text-primary-600 flex-shrink-0"
              />
            )}
            <h3 className="text-sm font-medium text-gray-800">
              {config.label}
            </h3>
          </div>

          {/* Icons */}
          <div className="nodrag nopan flex items-center gap-2 cursor-pointer">
            {/* Remove node */}
            <CircleXIcon
              size={16}
              className="text-slate-600 hover:text-red-700 flex-shrink-0 transition-colors"
              onClick={handleDeleteNode}
            />
          </div>
        </div>

        <div className="flex items-start gap-1 mt-1">
          <InfoIcon
            size={12}
            className="text-slate-600 flex-shrink-0 translate-y-[2px]"
          />
          <p className="text-[0.65rem] text-left font-light text-gray-800 ">
            {config.description}
          </p>
        </div>
      </div>

      {/* Editable Node Name */}
      <div className="mb-2 nodrag">
        {isEditingName ? (
          <input
            type="text"
            value={tempName}
            onChange={(e) => setTempName(e.target.value)}
            onBlur={handleNameBlur}
            onKeyDown={handleNameKeyDown}
            className="nodrag nopan w-full px-2 py-1 text-xs font-mono border border-primary-500 rounded focus:outline-none focus:ring-2 focus:ring-primary-500"
            autoFocus
          />
        ) : (
          <div
            onClick={() => {
              setIsEditingName(true);
              setTempName(data.name || id);
            }}
            className="nodrag bg-blue-200 text-center px-2 py-1 text-xs font-mono text-gray-600 hover:bg-gray-100 rounded-md cursor-pointer"
            title="Click to edit node name"
          >
            {data.name || id}
          </div>
        )}
      </div>

      {/* Invalid Variables Error UI */}
      {invalidVariables.length > 0 && (
        <div className="mb-3 p-2 bg-red-50 border-l-4 border-red-500 rounded">
          <p className="text-xs text-red-800 font-medium mb-1">
            Invalid variable references:
          </p>
          <div className="flex flex-wrap gap-1">
            {invalidVariables.map((v) => (
              <span
                key={`${v.nodeId}.${v.outputField}`}
                className="px-2 py-1 text-xs bg-red-100 text-red-700 rounded border border-red-300 font-mono"
              >
                {v.nodeId}.{v.outputField}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Pending Edge Warning UI */}
      {pendingSourceNodes.length > 0 && (
        <div className="mb-3 p-2 bg-yellow-50 border-l-4 border-yellow-500 rounded">
          {pendingSourceNodes.map((sourceNode) => {
            const sourceOutputFields = sourceNode
              ? getNodeOutputFields(sourceNode.id)
              : [];

            return (
              <div key={sourceNode.id} className="mb-2 last:mb-0">
                <p className="text-xs text-yellow-800 mb-1">
                  Connection from{" "}
                  <strong>{sourceNode.data.name || sourceNode.id}</strong>{" "}
                  requires a variable:
                </p>
                <div className="flex flex-wrap gap-1">
                  {sourceOutputFields.map((field) => (
                    <button
                      key={field.label}
                      onClick={() =>
                        handleAddVariableFromWarning(sourceNode.id, field.label)
                      }
                      className="px-2 py-1 text-xs bg-yellow-200 hover:bg-yellow-300 rounded border border-yellow-400 transition-colors"
                    >
                      {field.label}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Render fields */}
      {config.fields && config.fields.length > 0 && (() => {
        const visibleFields = config.fields.filter(field => {
          if (!field.showWhen) return true;
          // Fall back to the condition field's defaultValue if node data hasn't stored it yet
          const condFieldConfig = config.fields.find(f => f.name === field.showWhen.field);
          const condValue = data[field.showWhen.field] ?? condFieldConfig?.defaultValue;
          return condValue === field.showWhen.value;
        });
        if (visibleFields.length === 0) return null;
        // Group consecutive halfWidth fields into pairs for side-by-side rendering
        const fieldRows = [];
        let fi = 0;
        while (fi < visibleFields.length) {
          if (visibleFields[fi].halfWidth && visibleFields[fi + 1]?.halfWidth) {
            fieldRows.push([visibleFields[fi], visibleFields[fi + 1]]);
            fi += 2;
          } else {
            fieldRows.push([visibleFields[fi]]);
            fi += 1;
          }
        }

        const renderFieldCell = (field, isPair) => (
          <div key={field.name} className={`space-y-1${isPair ? ' flex-1 min-w-0' : ''}`}>
            {!field.hideLabel && (
              <div className="flex justify-between items-center gap-2">
                <label
                  htmlFor={`field-${field.name}`}
                  className="block text-xs font-medium text-gray-700"
                >
                  {field.label}
                </label>
                <div className="py-0.5 px-1.5 bg-blue-100 rounded-[3px] text-[0.65rem] capitalize">
                  {field.type}
                </div>
              </div>
            )}
            <FieldRenderer
              field={field}
              value={data[field.name]}
              data={data}
              onChange={handleFieldChange}
              onBlur={handleFieldBlur}
              currentNodeId={id}
            />
          </div>
        );

        return (
          <div className="space-y-3">
            {fieldRows.map((row, rowIdx) => {
              const isPair = row.length === 2;
              return isPair ? (
                <div key={rowIdx} className="flex gap-2">
                  {row.map(field => renderFieldCell(field, true))}
                </div>
              ) : (
                renderFieldCell(row[0], false)
              );
            })}
          </div>
        );
      })()}

      {/* Render single source handle */}
      {renderSourceHandle()}

      {/* Output fields sidebar - LEFT side of node */}
      {!outputsShown && outputFields && outputFields.length > 0 && (
        <div
          className="nodrag nopan border border-blue-200 bg-blue-100 rounded-r-md p-1 absolute left-full top-1 cursor-pointer transition-all duration-200"
          onClick={() => setOutputsShown(true)}
        >
          <PanelLeftOpenIcon size={16} className="text-primary-700" />
        </div>
      )}
      {outputsShown && outputFields && outputFields.length > 0 && (
        <div className="border border-blue-200  bg-white rounded-r-xl absolute left-full top-0 h-full w-36 overflow-hidden transition-all duration-200 -translate-x-1 -z-10 pl-1">
          <div className="flex items-center gap-2 border-b border-primary-400 bg-slate-200 p-1.5">
            <div
              className="nodrag nopan cursor-pointer"
              onClick={() => setOutputsShown(false)}
            >
              <PanelLeftCloseIcon
                size={16}
                className="text-primary-700 hover:text-primary-600"
              />
            </div>

            <h4 className="text-xs font-medium">Outputs fields</h4>
          </div>

          {/* Show available output fields */}
          <div className="p-2 space-y-2">
            {outputFields.map((field) => (
              <div
                key={field.label}
                className="flex items-center justify-between gap-1 mb-0.5"
              >
                <div className="flex-col">
                  <div className="text-[0.65rem] text-left font-medium text-gray-800">
                    {field.label}
                  </div>

                  {field.desc && (
                    <p className="text-[0.5rem] text-gray-500">{field.desc}</p>
                  )}
                </div>

                <div>
                  <span className="px-1 py-0.5 bg-blue-100 rounded text-[0.6rem] text-primary-700 capitalize mb-1">
                    {field.type}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
