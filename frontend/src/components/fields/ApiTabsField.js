import React, { useState } from 'react';
import KeyValueField from './KeyValueField';

/**
 * Composite field that renders the Headers / Query / Body / Files tab section
 * of the API node.
 *
 * Writes directly into node.data via onChange(fieldName, value):
 *   headers         — [{key, value}] (request headers)
 *   queryParams     — [{key, value}] (URL query parameters)
 *   body            — [{key, value}] (form body key-value pairs)
 *   bodyRaw         — boolean        (use raw JSON textarea instead of kv pairs)
 *   bodyRawContent  — string         (raw JSON string, used when bodyRaw=true)
 *   files           — [{key, value}] (multipart file references)
 *
 * The KV row UI is provided by KeyValueField.
 */

const TABS = ['Headers', 'Query', 'Body', 'Files'];

const TAB_CONFIG = {
  Headers: { field: 'headers',     valueType: 'Text', addLabel: 'Add Header' },
  Query:   { field: 'queryParams', valueType: 'Text', addLabel: 'Add Query Param' },
  Body:    { field: 'body',        valueType: 'Text', addLabel: 'Add Body Param' },
  Files:   { field: 'files',       valueType: 'File', addLabel: 'Add File' },
};

const ApiTabsField = ({ data, onChange }) => {
  const [activeTab, setActiveTab] = useState('Headers');
  const cfg = TAB_CONFIG[activeTab];

  const getRows = (field) => {
    const val = data[field];
    return Array.isArray(val) ? val : [];
  };

  const bodyRaw = !!data.bodyRaw;

  return (
    <div>
      {/* Tab bar */}
      <div className="flex border border-slate-200 dark:border-border rounded-t overflow-hidden">
        {TABS.map(tab => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={[
              'flex-1 py-1.5 text-[0.65rem] font-medium transition-colors nodrag nopan',
              activeTab === tab
                ? 'bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-100 border-b-2 border-primary-500'
                : 'bg-slate-50 dark:bg-gray-900 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-gray-800',
            ].join(' ')}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab body */}
      <div className="border border-t-0 border-slate-200 dark:border-border rounded-b bg-slate-50/50 dark:bg-gray-900/30 p-2">

        {/* Body-only: Use raw JSON toggle */}
        {activeTab === 'Body' && (
          <div className="flex items-center justify-between pb-1.5 border-b border-slate-100 dark:border-border mb-2">
            <span className="text-[0.65rem] font-medium text-gray-700 dark:text-gray-300">
              Use raw JSON
            </span>
            <div className="flex items-center gap-1.5">
              <span className="text-[0.6rem] text-gray-400 dark:text-gray-500">
                {bodyRaw ? 'Yes' : 'No'}
              </span>
              <button
                type="button"
                onClick={() => onChange('bodyRaw', !bodyRaw)}
                className={[
                  'relative inline-flex h-4 w-7 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent',
                  'transition-colors duration-200 nodrag nopan',
                  bodyRaw ? 'bg-primary-600' : 'bg-slate-300 dark:bg-slate-600',
                ].join(' ')}
                aria-pressed={bodyRaw}
              >
                <span
                  className={[
                    'pointer-events-none inline-block h-3 w-3 transform rounded-full bg-white shadow',
                    'ring-0 transition duration-200 ease-in-out',
                    bodyRaw ? 'translate-x-3' : 'translate-x-0',
                  ].join(' ')}
                />
              </button>
            </div>
          </div>
        )}

        {/* Raw JSON textarea (Body + bodyRaw=true) */}
        {activeTab === 'Body' && bodyRaw ? (
          <textarea
            value={data.bodyRawContent || ''}
            onChange={e => onChange('bodyRawContent', e.target.value)}
            placeholder={'{\n  "key": "value"\n}'}
            rows={5}
            className="nodrag nopan w-full px-2 py-1.5 text-xs border border-slate-200 dark:border-border rounded
                       bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200
                       placeholder-gray-400 dark:placeholder-gray-600
                       focus:outline-none focus:ring-1 focus:ring-primary-500 font-mono resize-none"
          />
        ) : (
          <KeyValueField
            rows={getRows(cfg.field)}
            onChange={newRows => onChange(cfg.field, newRows)}
            valueType={cfg.valueType}
            addLabel={cfg.addLabel}
          />
        )}
      </div>
    </div>
  );
};

export default ApiTabsField;
