// src/components/BaseNode/FieldRenderer.js
import React from 'react';
import TextField from '../fields/TextField';
import Dropdown from '../fields/Dropdown';
import IntegerInput from '../fields/IntegerInput';
import Switch from '../fields/Switch';
import NodeLink from '../fields/NodeLink';

/**
 * Renders different field types based on field configuration
 * Maps field types to appropriate components
 */
export const FieldRenderer = ({ field, value, onChange, onBlur, currentNodeId }) => {
  const fieldId = `field-${field.name}`;

  // Handler for field changes
  const handleChange = (newValue) => {
    onChange(field.name, newValue);
  };

  switch (field.type) {
    case 'text':
      return (
        <TextField
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
          onBlur={(val) => onBlur && onBlur(field.name, val)}
          currentNodeId={currentNodeId}
          fieldConfig={field}
        />
      );

    case 'integer':
      return (
        <IntegerInput
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
          onBlur={(val) => onBlur && onBlur(field.name, val)}
          currentNodeId={currentNodeId}
          fieldConfig={field}
        />
      );

    case 'dropdown':
      return (
        <Dropdown
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
          options={field.options || []}
          label={field.label}
          desc={field.desc}
        />
      );

    case 'switch':
      return (
        <Switch
          value={value ?? field.defaultValue ?? false}
          onChange={handleChange}
          label={field.label}
          desc={field.desc}
        />
      );

    case 'node_link':
      return (
        <NodeLink
          linkedNodeId={field.linkedNodeId}
          label={field.label}
          desc={field.desc}
          onNavigate={(nodeId) => {
            // Node navigation would focus the linked node in the canvas
            console.log('Navigate to node:', nodeId);
          }}
        />
      );

    // Legacy field types (for backward compatibility)
    case 'number':
      return (
        <input
          id={fieldId}
          type="number"
          value={value ?? field.defaultValue ?? ''}
          onChange={(e) => onChange(field.name, e.target.value)}
          onBlur={(e) => onBlur && onBlur(field.name, e.target.value)}
          placeholder={field.placeholder}
          min={field.validation?.min}
          max={field.validation?.max}
          className="w-full px-2 py-1 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      );

    case 'select':
      return (
        <select
          id={fieldId}
          value={value ?? field.defaultValue ?? ''}
          onChange={(e) => onChange(field.name, e.target.value)}
          className="w-full px-2 py-1 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {field.options?.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      );

    case 'textarea':
      return (
        <textarea
          id={fieldId}
          value={value ?? field.defaultValue ?? ''}
          onChange={(e) => onChange(field.name, e.target.value)}
          onBlur={(e) => onBlur && onBlur(field.name, e.target.value)}
          placeholder={field.placeholder}
          rows={field.rows || 3}
          className="w-full px-2 py-1 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
        />
      );

    case 'checkbox':
      return (
        <input
          id={fieldId}
          type="checkbox"
          checked={value ?? field.defaultValue ?? false}
          onChange={(e) => onChange(field.name, e.target.checked)}
          className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500 focus:ring-2"
        />
      );

    default:
      return null;
  }
};
