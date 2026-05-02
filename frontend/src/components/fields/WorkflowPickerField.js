import React, { useEffect, useState } from 'react';
import { ChevronDown } from 'lucide-react';

const BACKEND = 'http://localhost:8000';

/**
 * Dropdown field that loads saved workflows from the backend.
 *
 * Writes the selected workflow's UUID into node.data[field.name].
 * Displays the workflow name as the label so the node stays readable.
 */
const WorkflowPickerField = ({ value, onChange }) => {
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [open, setOpen]           = useState(false);

  useEffect(() => {
    fetch(`${BACKEND}/workflows`)
      .then(r => r.json())
      .then(data => { setWorkflows(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const selected = workflows.find(w => w.id === value);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="nodrag nopan w-full flex items-center justify-between gap-2 px-2.5 py-1.5 text-xs
                   border border-slate-200 dark:border-border rounded bg-white dark:bg-gray-800
                   text-gray-800 dark:text-gray-200 hover:border-primary-400 transition-colors"
      >
        <span className={selected ? 'truncate' : 'text-gray-400 dark:text-gray-500'}>
          {loading ? 'Loading…' : selected ? selected.name : 'Select a workflow…'}
        </span>
        <ChevronDown size={12} className="flex-shrink-0 text-slate-400" />
      </button>

      {open && (
        <div className="absolute top-full left-0 right-0 mt-1 z-50 border border-slate-200 dark:border-border rounded
                        bg-white dark:bg-gray-800 shadow-lg max-h-48 overflow-y-auto">
          {workflows.length === 0 ? (
            <p className="px-3 py-2 text-xs text-gray-400 dark:text-gray-500 italic">
              No saved workflows yet.
            </p>
          ) : (
            workflows.map(wf => (
              <button
                key={wf.id}
                type="button"
                onClick={() => { onChange(wf.id); setOpen(false); }}
                className={[
                  'nodrag nopan w-full text-left px-3 py-2 text-xs transition-colors',
                  'hover:bg-slate-50 dark:hover:bg-gray-700',
                  'border-b border-slate-50 dark:border-border last:border-0',
                  wf.id === value ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300' : 'text-gray-800 dark:text-gray-200',
                ].join(' ')}
              >
                <div className="font-medium">{wf.name}</div>
                <div className="text-[0.6rem] text-gray-400 dark:text-gray-500 font-mono mt-0.5 truncate">{wf.id}</div>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default WorkflowPickerField;
