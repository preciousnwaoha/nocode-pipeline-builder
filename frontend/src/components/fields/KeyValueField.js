import React from 'react';
import { Trash2, Plus } from 'lucide-react';

/**
 * Reusable key-value pair list field.
 *
 * Renders a grid of [Key | Value] rows with add/remove controls.
 * Used directly by ApiTabsField for each tab, and available as
 * `type: 'keyValue'` in FieldRenderer for any node config.
 *
 * Props:
 *   rows        — [{key, value}]  current pairs
 *   onChange    — (newRows) => void  called with updated array
 *   keyType     — string  badge label for the Key column  (default: 'Text')
 *   valueType   — string  badge label for the Value column (default: 'Text')
 *   addLabel    — string  label on the Add button          (default: 'Add Row')
 *   keyPlaceholder   — placeholder for key inputs
 *   valuePlaceholder — placeholder for value inputs
 */

const TYPE_BADGE = {
  Text: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
  File: 'bg-pink-100 dark:bg-pink-900/30 text-pink-600 dark:text-pink-400',
};

const KVInput = ({ value, onChange, placeholder }) => (
  <input
    type="text"
    value={value}
    onChange={e => onChange(e.target.value)}
    placeholder={placeholder}
    className="nodrag nopan w-full px-2 py-1.5 text-xs border border-slate-200 dark:border-border rounded
               bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200
               placeholder-gray-400 dark:placeholder-gray-600
               focus:outline-none focus:ring-1 focus:ring-primary-500 transition-colors"
  />
);

const KeyValueField = ({
  rows = [],
  onChange,
  keyType = 'Text',
  valueType = 'Text',
  addLabel = 'Add Row',
  keyPlaceholder = 'Key',
  valuePlaceholder,
}) => {
  const resolvedValuePlaceholder =
    valuePlaceholder ?? (valueType === 'File' ? '{{ node.file }}' : 'Value');

  const updateRow = (idx, part, val) => {
    const next = [...rows];
    next[idx] = { ...next[idx], [part]: val };
    onChange(next);
  };

  const removeRow = (idx) => {
    onChange(rows.filter((_, i) => i !== idx));
  };

  const addRow = () => {
    onChange([...rows, { key: '', value: '' }]);
  };

  return (
    <div className="space-y-1.5">
      {/* Column headers */}
      <div className="flex items-center gap-1.5 px-0.5">
        <div className="flex-1 flex items-center gap-1">
          <span className="text-[0.6rem] font-medium text-slate-500 dark:text-slate-400">Key</span>
          <span className={`text-[0.55rem] px-1 py-0.5 rounded font-medium ${TYPE_BADGE[keyType] || TYPE_BADGE.Text}`}>
            {keyType}
          </span>
        </div>
        <div className="flex-1 flex items-center gap-1">
          <span className="text-[0.6rem] font-medium text-slate-500 dark:text-slate-400">Value</span>
          <span className={`text-[0.55rem] px-1 py-0.5 rounded font-medium ${TYPE_BADGE[valueType] || TYPE_BADGE.Text}`}>
            {valueType}
          </span>
        </div>
        <div className="w-5 flex-shrink-0" />
      </div>

      {/* Rows */}
      {rows.map((row, i) => (
        <div key={i} className="flex items-center gap-1.5">
          <div className="flex-1">
            <KVInput
              value={row.key || ''}
              onChange={val => updateRow(i, 'key', val)}
              placeholder={keyPlaceholder}
            />
          </div>
          <div className="flex-1">
            <KVInput
              value={row.value || ''}
              onChange={val => updateRow(i, 'value', val)}
              placeholder={resolvedValuePlaceholder}
            />
          </div>
          <button
            type="button"
            onClick={() => removeRow(i)}
            className="nodrag nopan flex-shrink-0 text-slate-300 dark:text-slate-600 hover:text-red-500 dark:hover:text-red-400 transition-colors"
          >
            <Trash2 size={13} />
          </button>
        </div>
      ))}

      {/* Add button */}
      <button
        type="button"
        onClick={addRow}
        className="nodrag nopan w-full flex items-center justify-center gap-1 py-1.5 mt-0.5
                   text-[0.65rem] text-slate-500 dark:text-slate-400
                   hover:text-gray-700 dark:hover:text-gray-200
                   border border-dashed border-slate-200 dark:border-border rounded
                   hover:border-slate-400 dark:hover:border-slate-500 transition-colors"
      >
        <Plus size={11} />
        {addLabel}
      </button>
    </div>
  );
};

export default KeyValueField;
