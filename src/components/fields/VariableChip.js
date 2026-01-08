import React from 'react';
import { X } from 'lucide-react';
import { useStore } from '../../store';

/**
 * VariableChip component
 * Displays a variable reference as a non-editable chip with remove button
 * Format: {{ node_id.output_field }}
 */
const VariableChip = ({ nodeId, outputField, onRemove, className = '' }) => {
  const isValidVariable = useStore(state => state.isValidVariable);

  // Check if variable is valid (node exists and has that output field)
  const isValid = isValidVariable(nodeId, outputField);

  return (
    <span
      contentEditable={false}
      className={`
        variable-chip inline-flex items-center gap-0.5 px-1.5 py-0.5 mx-0.5
        rounded text-xs font-mono
        ${isValid
          ? 'bg-blue-100 text-blue-800 border border-blue-300'
          : 'bg-red-100 text-red-800 border border-red-300'
        }
        ${className}
      `}
      data-node-id={nodeId}
      data-output-field={outputField}
      data-variable-text={`{{ ${nodeId}.${outputField} }}`}
    >
      <button
        type="button"
        onClick={(e) => {
          e.preventDefault();
          e.stopPropagation();
          onRemove();
        }}
        className="hover:bg-blue-200 rounded p-0.5 transition-colors"
        contentEditable={false}
        tabIndex={-1}
        style={{ cursor: 'pointer' }}
      >
        <X size={10} />
      </button>
      <span>
        {`{{ ${nodeId}.${outputField} }}`}
      </span>
    </span>
  );
};

export default VariableChip;
