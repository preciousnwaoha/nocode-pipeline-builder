// KnowledgeBasePicker — dropdown of existing Knowledge Bases with inline create
import { useState, useEffect } from 'react';
import { Plus, Database, Loader } from 'lucide-react';

const BACKEND = 'http://localhost:8000';

const DEFAULT_EMBEDDING_MODELS = ['text-embedding-3-small', 'text-embedding-3-large', 'text-embedding-ada-002'];

export const KnowledgeBasePicker = ({ value, onChange }) => {
  const [kbs, setKbs]               = useState([]);
  const [loading, setLoading]       = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating]     = useState(false);
  const [createError, setCreateError] = useState('');
  const [newName, setNewName]       = useState('');
  const [newModel, setNewModel]     = useState('text-embedding-3-small');

  const fetchKBs = () => {
    setLoading(true);
    fetch(`${BACKEND}/knowledge-bases`)
      .then(r => r.json())
      .then(data => { setKbs(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(() => { fetchKBs(); }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    setCreateError('');
    try {
      const r = await fetch(`${BACKEND}/knowledge-bases`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName.trim(), embedding_model: newModel }),
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const kb = await r.json();
      setKbs(prev => [kb, ...prev]);
      onChange(kb.id);
      setShowCreate(false);
      setNewName('');
    } catch (err) {
      setCreateError(err.message);
    } finally {
      setCreating(false);
    }
  };

  const selectedKB = kbs.find(k => k.id === value);

  return (
    <div className="space-y-1.5">
      {/* Dropdown */}
      <div className="flex gap-1.5">
        <div className="relative flex-1">
          {loading ? (
            <div className="flex items-center gap-1.5 px-2 py-1.5 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-400">
              <Loader size={11} className="animate-spin" /> Loading…
            </div>
          ) : (
            <select
              value={value ?? ''}
              onChange={e => onChange(e.target.value)}
              className="w-full px-2 py-1.5 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="">— select a Knowledge Base —</option>
              {kbs.map(kb => (
                <option key={kb.id} value={kb.id}>
                  {kb.name} ({kb.chunk_count} chunks)
                </option>
              ))}
            </select>
          )}
        </div>
        <button
          type="button"
          onClick={() => setShowCreate(s => !s)}
          title="Create new Knowledge Base"
          className="flex items-center gap-0.5 px-2 py-1.5 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-600 dark:text-gray-300 hover:bg-slate-50 dark:hover:bg-gray-700 transition-colors"
        >
          <Plus size={12} />
        </button>
      </div>

      {/* Selected KB info pill */}
      {selectedKB && (
        <div className="flex items-center gap-1 text-[0.6rem] text-gray-400 dark:text-gray-500 font-mono">
          <Database size={9} />
          {selectedKB.embedding_model} · {selectedKB.chunk_count} chunks · {selectedKB.doc_count} docs
        </div>
      )}

      {/* Inline create form */}
      {showCreate && (
        <form
          onSubmit={handleCreate}
          className="mt-1 p-2 border border-blue-200 dark:border-blue-900/50 rounded bg-blue-50 dark:bg-blue-900/10 space-y-1.5"
        >
          <p className="text-[0.65rem] font-semibold text-blue-700 dark:text-blue-400">New Knowledge Base</p>
          <input
            type="text"
            value={newName}
            onChange={e => setNewName(e.target.value)}
            placeholder="Name"
            autoFocus
            className="w-full px-2 py-1 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
          <select
            value={newModel}
            onChange={e => setNewModel(e.target.value)}
            className="w-full px-2 py-1 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            {DEFAULT_EMBEDDING_MODELS.map(m => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
          {createError && (
            <p className="text-[0.6rem] text-red-500 dark:text-red-400 font-mono">{createError}</p>
          )}
          <div className="flex gap-1.5">
            <button
              type="submit"
              disabled={creating || !newName.trim()}
              className="flex-1 py-1 text-xs rounded bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-50 transition-colors"
            >
              {creating ? 'Creating…' : 'Create'}
            </button>
            <button
              type="button"
              onClick={() => { setShowCreate(false); setNewName(''); setCreateError(''); }}
              className="px-2 py-1 text-xs rounded border border-gray-300 dark:border-border text-gray-600 dark:text-gray-300 hover:bg-slate-50 dark:hover:bg-gray-700 transition-colors"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
