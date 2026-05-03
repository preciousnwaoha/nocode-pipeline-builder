// src/components/BaseNode/FieldRenderer.js
import React from 'react';
import TextField from '../fields/TextField';
import Dropdown from '../fields/Dropdown';
import IntegerInput from '../fields/IntegerInput';
import Switch from '../fields/Switch';
import NodeLink from '../fields/NodeLink';
import SegmentedControl from '../fields/SegmentedControl';
import DatetimeInput from '../fields/DatetimeInput';
import FileField from '../fields/FileField';
import ApiTabsField from '../fields/ApiTabsField';
import KeyValueField from '../fields/KeyValueField';
import WorkflowPickerField from '../fields/WorkflowPickerField';
import { KnowledgeBasePicker } from '../fields/KnowledgeBasePicker';

/**
 * Renders different field types based on field configuration
 * Maps field types to appropriate components
 */
export const FieldRenderer = ({ field, value, data, onChange, onBlur, currentNodeId }) => {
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
          minRows={field.minRows}
          maxRows={field.maxRows}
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

    case 'float':
      return (
        <input
          type="number"
          step={field.step ?? 0.1}
          min={field.min ?? undefined}
          max={field.max ?? undefined}
          value={value ?? field.defaultValue ?? ''}
          onChange={e => onChange(field.name, e.target.value === '' ? '' : parseFloat(e.target.value))}
          onBlur={e => onBlur && onBlur(field.name, e.target.value)}
          placeholder={String(field.defaultValue ?? '')}
          className="w-full px-2 py-1.5 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500 transition-colors"
        />
      );

    case 'dropdown': {
      // Support dependent dropdowns: options filtered by another field's value
      let options = field.options || [];
      if (field.dependsOnField && field.optionsByDependency) {
        const depValue = data?.[field.dependsOnField];
        options = field.optionsByDependency[depValue] ?? field.options ?? [];
      }
      // If current value is not in the new option list, reset to first available
      const currentValue = value ?? field.defaultValue ?? '';
      const resolvedValue = options.includes(currentValue) ? currentValue : (options[0] ?? '');
      if (resolvedValue !== currentValue && resolvedValue !== '') {
        // Defer the reset to avoid setState-during-render
        setTimeout(() => onChange(field.name, resolvedValue), 0);
      }
      return (
        <Dropdown
          value={resolvedValue}
          onChange={handleChange}
          options={options}
          label={field.label}
          desc={field.desc}
        />
      );
    }

    case 'switch':
      return (
        <Switch
          value={value ?? field.defaultValue ?? false}
          onChange={handleChange}
          label={field.label}
          desc={field.desc}
        />
      );

    case 'segmented':
      return (
        <SegmentedControl
          options={field.options || []}
          optionValues={field.optionValues || field.options || []}
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
          size="sm"
        />
      );

    case 'datetime':
      return (
        <DatetimeInput
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
          onBlur={(val) => onBlur && onBlur(field.name, val)}
        />
      );

    case 'fileField':
      // FileField writes multiple keys directly into node.data (fileInputMode, file_name,
      // fileVariable), so it needs the raw onChange(fieldName, value) handler, not wrapped.
      return (
        <FileField
          data={data}
          onChange={onChange}
          currentNodeId={currentNodeId}
        />
      );

    case 'workflowPicker':
      return (
        <WorkflowPickerField
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
        />
      );

    case 'kbPicker':
      return (
        <KnowledgeBasePicker
          value={value ?? field.defaultValue ?? ''}
          onChange={handleChange}
        />
      );

    case 'keyValue':
      // Stores a [{key, value}] array at field.name in node.data.
      // Config options: keyType, valueType, addLabel, keyPlaceholder, valuePlaceholder
      return (
        <KeyValueField
          rows={value ?? field.defaultValue ?? []}
          onChange={handleChange}
          keyType={field.keyType}
          valueType={field.valueType}
          addLabel={field.addLabel}
          keyPlaceholder={field.keyPlaceholder}
          valuePlaceholder={field.valuePlaceholder}
        />
      );

    case 'apiTabs':
      // ApiTabsField writes multiple keys (headers, queryParams, body, bodyRaw,
      // bodyRawContent, files) directly into node.data.
      return (
        <ApiTabsField
          data={data}
          onChange={onChange}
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
