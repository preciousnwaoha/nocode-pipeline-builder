// src/components/BaseNode/BaseNode.js
import React, { useCallback, useRef, useState } from "react";
import { Handle, Position } from "reactflow";
import { useStore } from "../../store";
import { FieldRenderer } from "./FieldRenderer";
import {
  CircleXIcon,
  InfoIcon,
  PanelRightCloseIcon,
  PanelRightOpenIcon,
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
  const edges = useStore((state) => state.edges);
  const nodes = useStore((state) => state.nodes);

  const [outputsShown, setOutputsShown] = useState(true);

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

  // Render dynamic source handles based on output fields
  const renderSourceHandles = () => {
    if (!outputFields || outputFields.length === 0) return null;

    return outputFields.map((field, index) => {
      const total = outputFields.length;
      const topPercent = ((index + 1) / (total + 1)) * 100;

      return (
        <Handle
          key={`source-${field.label}`}
          type="source"
          position={Position.Right}
          id={`${id}-${field.label}`}
          style={{
            top: `${topPercent}%`,
            width: "0.6rem",
            height: "0.6rem",
            border: "1.5px solid white",
          }}
          className=" !bg-blue-500"
        />
      );
    });
  };

  // Render single target handle (centered vertically)
  // Input node should NOT have a target handle (it's a source-only node)
  const renderTargetHandle = () => {
    if (data.nodeType === "input") {
      return null;
    }

    return (
      <Handle
        type="target"
        position={Position.Left}
        id={`${id}-target`}
        style={{
          top: "50%",
          width: "0.6rem",
          height: "0.6rem",
          border: "1.5px solid white",
        }}
        className=" !bg-blue-500"
      />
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
      className="relative bg-white border-2 border-gray-300 rounded-lg shadow-lg hover:shadow-xl transition-all p-1 "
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
        <div className="flex justify-between items-center gap-2 mb-2 ">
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
              className="text-slate-600 hover:text-slate-700 flex-shrink-0"
              // onClick={}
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
            className="nodrag nopan w-full px-2 py-1 text-xs font-mono border border-blue-500 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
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
      {config.fields && config.fields.length > 0 && (
        <div className="space-y-3">
          {config.fields.map((field) => (
            <div key={field.name} className="space-y-1">
              <div className="flex justify-between items-center gap-2 ">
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

              <FieldRenderer
                field={field}
                value={data[field.name]}
                onChange={handleFieldChange}
                onBlur={handleFieldBlur}
                currentNodeId={id}
              />
            </div>
          ))}
        </div>
      )}

      {/* Render source handles (dynamic based on output fields) */}
      {renderSourceHandles()}

      {/* Output fields */}
      {!outputsShown && (
        <div
          className="nodrag nopan border border-blue-200 bg-blue-100 rounded-r-md p-1 absolute left-full top-1 cursor-pointer "
          onClick={() => setOutputsShown(true)}
        >
          <PanelRightOpenIcon size={16} className="text-primary-700" />
        </div>
      )}
      {outputsShown && (
        <div className=" border border-blue-200 bg-white rounded-r-md absolute left-full top-0  h-full w-36 overflow-hidden">
          <div className="flex items-center gap-1 border-b border-primary-400 bg-slate-300 p-1">
            <div
              className="nodrag nopan cursor-pointer"
              onClick={() => setOutputsShown(false)}
            >
              <PanelRightCloseIcon
                size={16}
                className="text-primary-700 hover:text-primary-600"
              />
            </div>

            <h4>Output fields</h4>
          </div>

          {/* Show available output fields */}
        </div>
      )}
    </div>
  );
};
