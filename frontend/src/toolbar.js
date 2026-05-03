// Top Toolbar — node library + workflow management bar

import { useState, useEffect } from 'react';
import { DraggableNode } from './draggableNode';
import { nodeConfigs } from './nodeConfigs';
import { useStore } from './store';
import { Sun, Moon, Save, FolderOpen, Plus, Check, AlertCircle, X, Trash2 } from 'lucide-react';

const BACKEND = 'http://localhost:8000';

// ---------------------------------------------------------------------------
// Load Workflow Modal — with multi-select delete + per-row confirmation
// ---------------------------------------------------------------------------

const LoadModal = ({ onClose, onLoad }) => {
  const [workflows, setWorkflows]   = useState([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState('');
  const [selected, setSelected]     = useState(new Set());   // ids checked for bulk delete
  const [confirmBulk, setConfirmBulk] = useState(false);     // bulk delete confirm step
  const [confirmId, setConfirmId]   = useState(null);        // single-item confirm step
  const [deleting, setDeleting]     = useState(false);
  const [deleteErr, setDeleteErr]   = useState('');

  const fetchList = () => {
    setLoading(true);
    fetch(`${BACKEND}/workflows`)
      .then(r => r.json())
      .then(data => { setWorkflows(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => { setError('Could not load workflows'); setLoading(false); });
  };

  useEffect(() => { fetchList(); }, []);

  const toggleSelect = (id) => {
    setSelected(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
    setConfirmId(null);
  };

  const toggleAll = () => {
    if (selected.size === workflows.length) {
      setSelected(new Set());
    } else {
      setSelected(new Set(workflows.map(w => w.id)));
    }
    setConfirmId(null);
  };

  const deleteIds = async (ids) => {
    setDeleting(true);
    setDeleteErr('');
    try {
      await Promise.all(ids.map(id =>
        fetch(`${BACKEND}/workflows/${id}`, { method: 'DELETE' })
          .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); })
      ));
      setWorkflows(prev => prev.filter(w => !ids.includes(w.id)));
      setSelected(prev => { const next = new Set(prev); ids.forEach(id => next.delete(id)); return next; });
    } catch (err) {
      setDeleteErr(`Delete failed: ${err.message}`);
    } finally {
      setDeleting(false);
      setConfirmBulk(false);
      setConfirmId(null);
    }
  };

  const allChecked = workflows.length > 0 && selected.size === workflows.length;
  const someChecked = selected.size > 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-white dark:bg-surface border border-slate-200 dark:border-border rounded-xl shadow-2xl w-[480px] max-h-[72vh] flex flex-col overflow-hidden">

        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 dark:border-border flex-shrink-0">
          <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">Load Workflow</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors">
            <X size={16} />
          </button>
        </div>

        {/* Bulk actions bar — shown when any are selected */}
        {someChecked && (
          <div className="flex items-center gap-3 px-4 py-2 bg-red-50 dark:bg-red-900/20 border-b border-red-100 dark:border-red-800 flex-shrink-0">
            {confirmBulk ? (
              <>
                <span className="text-xs text-red-700 dark:text-red-400 flex-1">
                  Delete {selected.size} workflow{selected.size > 1 ? 's' : ''}? This cannot be undone.
                </span>
                <button
                  onClick={() => deleteIds([...selected])}
                  disabled={deleting}
                  className="text-xs font-medium px-2.5 py-1 rounded bg-red-600 text-white hover:bg-red-700 transition-colors disabled:opacity-50"
                >
                  {deleting ? 'Deleting…' : 'Confirm Delete'}
                </button>
                <button
                  onClick={() => setConfirmBulk(false)}
                  className="text-xs text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
                >
                  Cancel
                </button>
              </>
            ) : (
              <>
                <span className="text-xs text-red-700 dark:text-red-400 flex-1">
                  {selected.size} selected
                </span>
                <button
                  onClick={() => setConfirmBulk(true)}
                  className="flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded border border-red-300 dark:border-red-700 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors"
                >
                  <Trash2 size={12} /> Delete selected
                </button>
                <button
                  onClick={() => setSelected(new Set())}
                  className="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
                >
                  Clear
                </button>
              </>
            )}
          </div>
        )}

        {/* Column header row */}
        {!loading && workflows.length > 0 && (
          <div className="flex items-center gap-3 px-4 py-2 border-b border-slate-100 dark:border-border bg-slate-50 dark:bg-gray-900/40 flex-shrink-0">
            <input
              type="checkbox"
              checked={allChecked}
              onChange={toggleAll}
              className="w-3.5 h-3.5 rounded accent-primary-600 cursor-pointer"
            />
            <span className="text-[0.65rem] font-medium text-slate-400 dark:text-slate-500 uppercase tracking-wide">
              Name
            </span>
          </div>
        )}

        {/* List */}
        <div className="flex-1 overflow-y-auto">
          {loading && <p className="text-xs text-gray-400 dark:text-gray-500 p-4">Loading…</p>}
          {error   && <p className="text-xs text-red-500 p-4">{error}</p>}
          {!loading && !error && workflows.length === 0 && (
            <p className="text-xs text-gray-400 dark:text-gray-500 italic p-4">No saved workflows yet.</p>
          )}

          {deleteErr && (
            <p className="text-xs text-red-500 px-4 py-2">{deleteErr}</p>
          )}

          <div>
            {workflows.map(wf => (
              <div
                key={wf.id}
                className={[
                  'flex items-center gap-3 px-4 border-b border-slate-50 dark:border-border last:border-0',
                  confirmId === wf.id ? 'bg-red-50 dark:bg-red-900/20' : selected.has(wf.id) ? 'bg-primary-50 dark:bg-primary-900/10' : '',
                ].join(' ')}
              >
                {/* Checkbox */}
                <input
                  type="checkbox"
                  checked={selected.has(wf.id)}
                  onChange={() => toggleSelect(wf.id)}
                  className="w-3.5 h-3.5 rounded accent-primary-600 cursor-pointer flex-shrink-0"
                />

                {confirmId === wf.id ? (
                  /* Inline single-item confirm */
                  <div className="flex-1 flex items-center gap-3 py-2.5">
                    <span className="text-xs text-red-700 dark:text-red-400 flex-1 truncate">
                      Delete "{wf.name}"?
                    </span>
                    <button
                      onClick={() => deleteIds([wf.id])}
                      disabled={deleting}
                      className="text-xs font-medium px-2 py-0.5 rounded bg-red-600 text-white hover:bg-red-700 transition-colors disabled:opacity-50"
                    >
                      {deleting ? '…' : 'Delete'}
                    </button>
                    <button
                      onClick={() => setConfirmId(null)}
                      className="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  /* Normal row */
                  <>
                    <button
                      onClick={() => onLoad(wf)}
                      className="flex-1 text-left py-2.5 min-w-0 group"
                    >
                      <p className="text-sm font-medium text-gray-800 dark:text-gray-100 group-hover:text-primary-600 truncate">
                        {wf.name}
                      </p>
                      {wf.description && (
                        <p className="text-xs text-gray-400 dark:text-gray-500 mt-0.5 truncate">{wf.description}</p>
                      )}
                      <p className="text-[0.6rem] text-gray-300 dark:text-gray-600 mt-0.5 font-mono">
                        {wf.updated_at ? new Date(wf.updated_at).toLocaleString() : ''}
                      </p>
                    </button>
                    <button
                      onClick={() => { setConfirmId(wf.id); setConfirmBulk(false); }}
                      title="Delete"
                      className="flex-shrink-0 p-1 text-slate-300 dark:text-slate-600 hover:text-red-500 dark:hover:text-red-400 transition-colors"
                    >
                      <Trash2 size={13} />
                    </button>
                  </>
                )}
              </div>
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
  const autoSaveStatus      = useStore(s => s.autoSaveStatus);
  const theme               = useStore(s => s.theme);
  const toggleTheme         = useStore(s => s.toggleTheme);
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

        {/* Auto-save indicator */}
        {currentWorkflowId && autoSaveStatus === 'saving' && (
          <span className="text-[0.65rem] text-slate-400">saving…</span>
        )}
        {currentWorkflowId && autoSaveStatus === 'saved' && (
          <span className="text-[0.65rem] text-green-500">auto-saved</span>
        )}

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

        {/* Spacer + theme toggle — pinned to the right */}
        <div className="ml-auto">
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
      </div>
    </>
  );
};

// ---------------------------------------------------------------------------
// Main toolbar
// ---------------------------------------------------------------------------

export const PipelineToolbar = () => {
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
    // Knowledge / RAG
    { type: 'textSplitter',      label: 'Text Splitter' },
    { type: 'vectorUpsert',      label: 'Vector Upsert' },
    { type: 'vectorRetrieve',    label: 'Vector Retrieve' },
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
        <div className="mb-3">
          <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">
            Node Library
          </h2>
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
