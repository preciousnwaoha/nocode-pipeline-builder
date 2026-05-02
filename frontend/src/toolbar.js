// Top Toolbar — node library + workflow management bar

import { useState, useEffect } from 'react';
import { DraggableNode } from './draggableNode';
import { nodeConfigs } from './nodeConfigs';
import { useStore } from './store';
import { Sun, Moon, Save, FolderOpen, Plus, Check, AlertCircle, X } from 'lucide-react';

const BACKEND = 'http://localhost:8000';

// ---------------------------------------------------------------------------
// Load Workflow Modal
// ---------------------------------------------------------------------------

const LoadModal = ({ onClose, onLoad }) => {
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState('');

  useEffect(() => {
    fetch(`${BACKEND}/workflows`)
      .then(r => r.json())
      .then(data => { setWorkflows(data); setLoading(false); })
      .catch(() => { setError('Could not load workflows'); setLoading(false); });
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-white dark:bg-surface border border-slate-200 dark:border-border rounded-xl shadow-2xl w-[420px] max-h-[70vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 dark:border-border">
          <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">Load Workflow</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors">
            <X size={16} />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-3">
          {loading && <p className="text-xs text-gray-400 dark:text-gray-500 p-2">Loading…</p>}
          {error   && <p className="text-xs text-red-500 p-2">{error}</p>}
          {!loading && !error && workflows.length === 0 && (
            <p className="text-xs text-gray-400 dark:text-gray-500 italic p-2">No saved workflows yet.</p>
          )}
          <div className="space-y-1">
            {workflows.map(wf => (
              <button
                key={wf.id}
                onClick={() => onLoad(wf)}
                className="w-full text-left px-3 py-2.5 rounded-lg hover:bg-slate-50 dark:hover:bg-gray-800 transition-colors group"
              >
                <p className="text-sm font-medium text-gray-800 dark:text-gray-100 group-hover:text-primary-600">
                  {wf.name}
                </p>
                {wf.description && (
                  <p className="text-xs text-gray-400 dark:text-gray-500 mt-0.5 truncate">{wf.description}</p>
                )}
                <p className="text-[0.6rem] text-gray-300 dark:text-gray-600 mt-0.5 font-mono">
                  {wf.updated_at ? new Date(wf.updated_at).toLocaleString() : ''}
                </p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Workflow controls bar
// ---------------------------------------------------------------------------

const WorkflowBar = () => {
  const currentWorkflowId   = useStore(s => s.currentWorkflowId);
  const currentWorkflowName = useStore(s => s.currentWorkflowName);
  const setWorkflowName     = useStore(s => s.setWorkflowName);
  const saveWorkflow        = useStore(s => s.saveWorkflow);
  const loadWorkflow        = useStore(s => s.loadWorkflow);
  const newWorkflow         = useStore(s => s.newWorkflow);

  const [saving, setSaving]     = useState(false);
  const [saveOk, setSaveOk]     = useState(false);
  const [saveErr, setSaveErr]   = useState('');
  const [showLoad, setShowLoad] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    setSaveErr('');
    setSaveOk(false);
    try {
      await saveWorkflow();
      setSaveOk(true);
      setTimeout(() => setSaveOk(false), 2000);
    } catch (err) {
      setSaveErr(err.message);
      setTimeout(() => setSaveErr(''), 3000);
    } finally {
      setSaving(false);
    }
  };

  const handleLoad = async (record) => {
    // Fetch the full definition before loading
    const resp = await fetch(`${BACKEND}/workflows/${record.id}`);
    const full  = await resp.json();
    loadWorkflow(full);
    setShowLoad(false);
  };

  return (
    <>
      {showLoad && (
        <LoadModal
          onClose={() => setShowLoad(false)}
          onLoad={handleLoad}
        />
      )}

      <div className="flex items-center gap-2 px-6 py-2 border-b border-slate-200 dark:border-border bg-slate-50 dark:bg-gray-900/50">
        {/* Workflow name */}
        <input
          type="text"
          value={currentWorkflowName}
          onChange={e => setWorkflowName(e.target.value)}
          className="flex-1 max-w-xs text-sm px-2.5 py-1 border border-slate-200 dark:border-border rounded-md
                     bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200
                     focus:outline-none focus:ring-1 focus:ring-primary-500 transition-colors"
          placeholder="Workflow name…"
        />

        {/* Unsaved indicator */}
        {!currentWorkflowId && (
          <span className="text-[0.65rem] text-amber-500 font-medium">unsaved</span>
        )}

        {/* Save */}
        <button
          onClick={handleSave}
          disabled={saving}
          title="Save workflow"
          className={[
            'flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors',
            saving
              ? 'bg-slate-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
              : saveOk
              ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
              : 'bg-primary-600 hover:bg-primary-700 text-white',
          ].join(' ')}
        >
          {saveOk
            ? <><Check size={13} /> Saved</>
            : saving
            ? 'Saving…'
            : <><Save size={13} /> Save</>}
        </button>

        {/* Load */}
        <button
          onClick={() => setShowLoad(true)}
          title="Load workflow"
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-white dark:bg-gray-800 border border-slate-200 dark:border-border text-gray-700 dark:text-gray-300 hover:bg-slate-50 dark:hover:bg-gray-700 transition-colors"
        >
          <FolderOpen size={13} /> Load
        </button>

        {/* New */}
        <button
          onClick={newWorkflow}
          title="New workflow"
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-white dark:bg-gray-800 border border-slate-200 dark:border-border text-gray-700 dark:text-gray-300 hover:bg-slate-50 dark:hover:bg-gray-700 transition-colors"
        >
          <Plus size={13} /> New
        </button>

        {saveErr && (
          <div className="flex items-center gap-1 text-xs text-red-500">
            <AlertCircle size={12} />
            {saveErr}
          </div>
        )}
      </div>
    </>
  );
};

// ---------------------------------------------------------------------------
// Main toolbar
// ---------------------------------------------------------------------------

export const PipelineToolbar = () => {
  const { theme, toggleTheme } = useStore((state) => ({
    theme: state.theme,
    toggleTheme: state.toggleTheme,
  }));

  const nodeTypes = [
    // Core I/O
    { type: 'input',             label: 'Input' },
    { type: 'output',            label: 'Output' },
    // AI
    { type: 'llm',               label: 'LLM' },
    // Data / text
    { type: 'text',              label: 'Text' },
    { type: 'fileLoader',        label: 'File Loader' },
    // Web
    { type: 'webSearch',         label: 'Web Search' },
    { type: 'urlScraper',        label: 'URL Scraper' },
    { type: 'api',               label: 'API' },
    { type: 'youtubeTranscript', label: 'YouTube' },
    // Utilities
    { type: 'time',              label: 'Time' },
    { type: 'wait',              label: 'Wait' },
    // Advanced / scaffolds
    { type: 'codeExecution',     label: 'Code' },
    { type: 'workflow',          label: 'Workflow' },
  ];

  return (
    <div className="flex-shrink-0">
      {/* Workflow management bar */}
      <WorkflowBar />

      {/* Node library */}
      <div className="bg-white dark:bg-surface border-b border-slate-200 dark:border-border px-6 py-4 transition-colors">
        <div className="flex justify-between items-center mb-3">
          <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">
            Node Library
          </h2>
          <button
            onClick={toggleTheme}
            className="p-1.5 rounded-lg bg-slate-100 dark:bg-gray-800 hover:bg-slate-200 dark:hover:bg-gray-700 transition-colors"
            title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {theme === 'dark'
              ? <Sun size={16} className="text-primary-400" />
              : <Moon size={16} className="text-slate-600" />}
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {nodeTypes.map(({ type, label }) => {
            const config = nodeConfigs[type];
            return (
              <DraggableNode
                key={type}
                type={type}
                label={label}
                icon={config?.icon}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
};
