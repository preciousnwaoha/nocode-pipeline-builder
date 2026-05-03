// Execution panel — right-side panel for staging inputs and viewing outputs.
//
// Layout:
//   ┌─ Tab bar ──────────────────────────────────┐
//   │  All | Inputs | Outputs                     │
//   ├─ Body (scrollable) ────────────────────────┤
//   │  Contents depend on active tab              │
//   ├─ Run button ───────────────────────────────┤
//   └────────────────────────────────────────────┘

import { useState, useEffect, useRef } from 'react';
import { useStore } from '../../store';
import { Play, Loader, CheckCircle, XCircle, FileText, Upload, Download, Image as ImageIcon, File, List, Clock, ChevronRight, Zap, Plus, Database } from 'lucide-react';

const BACKEND = 'http://localhost:8000';

// ---------------------------------------------------------------------------
// Markdown detection helper
// ---------------------------------------------------------------------------

const looksLikeMarkdown = (text) =>
  /^#{1,6}\s|\*\*[\s\S]+?\*\*|^- |\n- |^```|^\d+\. /m.test(text);

// ---------------------------------------------------------------------------
// File download helper
// ---------------------------------------------------------------------------

const downloadContent = (content, nodeId) => {
  const ext = looksLikeMarkdown(content) ? '.md' : '.txt';
  const blob = new Blob([content], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${nodeId}${ext}`;
  a.click();
  URL.revokeObjectURL(url);
};

// ---------------------------------------------------------------------------
// Widget rendered for a single input node
// ---------------------------------------------------------------------------

const InputNodeWidget = ({ node, updateNodeField, runResult }) => {
    const inputType   = node.data.inputType || 'Text Field';
    const displayName = node.data.name || node.id;
    const [uploading, setUploading] = useState(false);
    const [uploadError, setUploadError] = useState('');

    const borderColor =
        runResult?.status === 'success' ? 'border-l-green-400'
        : runResult?.status === 'error'   ? 'border-l-red-400'
        : 'border-l-slate-300 dark:border-l-slate-600';

    return (
        <div className={`border-l-2 ${borderColor} pl-3`}>
            {/* Node label + type badge */}
            <div className="flex items-center justify-between mb-1.5 gap-2">
                <span className="text-xs font-medium text-gray-700 dark:text-gray-300 font-mono truncate">
                    {displayName}
                </span>
                <span className="flex-shrink-0 text-[0.6rem] px-1.5 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded-full">
                    {inputType}
                </span>
            </div>

            {/* Text Field */}
            {inputType === 'Text Field' && (
                <textarea
                    rows={3}
                    placeholder="Enter text…"
                    value={node.data.text || ''}
                    onChange={e => updateNodeField(node.id, 'text', e.target.value)}
                    className="w-full text-xs p-2 border border-slate-200 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 placeholder-gray-400 dark:placeholder-gray-600 resize-none focus:outline-none focus:ring-1 focus:ring-blue-400 transition-colors"
                />
            )}

            {/* File */}
            {inputType === 'File' && (
                <>
                    <label className="flex items-center gap-2 cursor-pointer px-3 py-2 border border-dashed border-slate-300 dark:border-border rounded hover:border-blue-400 transition-colors">
                        <Upload size={13} className="text-slate-400 flex-shrink-0" />
                        <span className="text-xs text-gray-500 dark:text-gray-400 truncate">
                            {uploading ? 'Uploading...' : (node.data.file_name || node.data.file?.filename || 'Choose file...')}
                        </span>
                        <input
                            type="file"
                            className="hidden"
                            disabled={uploading}
                            onChange={async e => {
                                const file = e.target.files?.[0];
                                if (!file) return;
                                setUploading(true);
                                setUploadError('');
                                try {
                                    const form = new FormData();
                                    form.append('file', file);
                                    const response = await fetch(`${BACKEND}/files/upload`, {
                                        method: 'POST',
                                        body: form,
                                    });
                                    const body = await response.json().catch(() => ({}));
                                    if (!response.ok) {
                                        throw new Error(body.detail || `Upload failed with HTTP ${response.status}`);
                                    }
                                    updateNodeField(node.id, 'file', body.file);
                                    updateNodeField(node.id, 'file_name', body.file?.filename || file.name);
                                } catch (err) {
                                    setUploadError(err.message);
                                    updateNodeField(node.id, 'file', null);
                                    updateNodeField(node.id, 'file_name', '');
                                } finally {
                                    setUploading(false);
                                    e.target.value = '';
                                }
                            }}
                        />
                    </label>
                    {uploadError && (
                        <p className="mt-1.5 text-[0.65rem] text-red-600 dark:text-red-400 font-mono">
                            {uploadError}
                        </p>
                    )}
                </>
            )}

            {/* Per-node run error */}
            {runResult?.status === 'error' && runResult.error && (
                <p className="mt-1.5 text-[0.65rem] text-red-600 dark:text-red-400 font-mono">
                    {runResult.error}
                </p>
            )}
        </div>
    );
};

// ---------------------------------------------------------------------------
// Single output result card
// ---------------------------------------------------------------------------

const OutputCard = ({ nodeId, output }) => {
    const rawValue = output.value;
    // If the backend sent a JSON array (e.g. result_urls / result_snippets), treat it as a list
    const isList   = Array.isArray(rawValue);
    const value    = isList ? rawValue : String(rawValue ?? '');
    // Auto-detect list type if the resolved value is an array, regardless of outputType
    const outType  = isList ? 'List' : (output.type || 'Text');
    const [expanded, setExpanded] = useState(true);

    const typeColors = {
        Text:  'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300',
        Image: 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300',
        File:  'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300',
        List:  'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300',
    };

    const typeIcon = {
        Text:  <FileText size={11} className="text-gray-400 flex-shrink-0" />,
        Image: <ImageIcon size={11} className="text-gray-400 flex-shrink-0" />,
        File:  <File size={11} className="text-gray-400 flex-shrink-0" />,
        List:  <List size={11} className="text-gray-400 flex-shrink-0" />,
    };

    return (
        <div>
            {/* Header row */}
            <div className="flex items-center gap-1.5 mb-1">
                {typeIcon[outType] ?? typeIcon.Text}
                <p className="text-[0.65rem] font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide font-mono flex-1">
                    {nodeId}
                </p>
                <span className={`text-[0.6rem] px-1.5 py-0.5 rounded-full font-medium ${typeColors[outType] ?? typeColors.Text}`}>
                    {outType}
                </span>
            </div>

            {/* Content */}
            {outType === 'List' ? (
                <div className="border border-slate-200 dark:border-border rounded overflow-hidden">
                    {value.length === 0 ? (
                        <p className="px-2 py-1.5 text-xs text-gray-400 dark:text-gray-500 italic">
                            (empty list)
                        </p>
                    ) : (
                        <ol className="divide-y divide-slate-100 dark:divide-border">
                            {value.map((item, i) => (
                                <li key={i} className="flex gap-2 px-2 py-1.5 text-xs bg-slate-50 dark:bg-gray-800">
                                    <span className="flex-shrink-0 text-[0.6rem] font-mono text-gray-400 dark:text-gray-500 w-4 text-right mt-[1px]">
                                        {i + 1}
                                    </span>
                                    <span className="text-gray-800 dark:text-gray-200 font-mono break-all leading-relaxed">
                                        {String(item)}
                                    </span>
                                </li>
                            ))}
                        </ol>
                    )}
                </div>
            ) : outType === 'Image' ? (
                // Try to render as an image (URL or base64)
                value.startsWith('http') || value.startsWith('data:image') ? (
                    <img
                        src={value}
                        alt={nodeId}
                        className="w-full rounded border border-slate-200 dark:border-border"
                    />
                ) : (
                    <div className="p-2 bg-slate-50 dark:bg-gray-800 border border-slate-200 dark:border-border rounded text-xs text-gray-800 dark:text-gray-200 font-mono break-all leading-relaxed whitespace-pre-wrap">
                        {value}
                    </div>
                )
            ) : outType === 'File' ? (
                <div>
                    {/* Preview */}
                    <div
                        className="p-2 bg-slate-50 dark:bg-gray-800 border border-slate-200 dark:border-border rounded max-h-48 overflow-y-auto cursor-pointer"
                        onClick={() => setExpanded(e => !e)}
                        title="Click to expand / collapse"
                    >
                        <pre className="text-xs text-gray-800 dark:text-gray-200 font-mono whitespace-pre-wrap break-all leading-relaxed">
                            {expanded ? value : value.slice(0, 200) + (value.length > 200 ? '…' : '')}
                        </pre>
                    </div>
                    {/* Download button */}
                    <button
                        onClick={() => downloadContent(value, nodeId)}
                        className="mt-1.5 flex items-center gap-1.5 text-[0.65rem] text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-200 transition-colors"
                    >
                        <Download size={11} />
                        Download {looksLikeMarkdown(value) ? '.md' : '.txt'}
                    </button>
                </div>
            ) : (
                // Text (default)
                <div className="p-2 bg-slate-50 dark:bg-gray-800 border border-slate-200 dark:border-border rounded">
                    <p className="text-xs text-gray-800 dark:text-gray-200 font-mono break-all leading-relaxed whitespace-pre-wrap">
                        {value}
                    </p>
                </div>
            )}
        </div>
    );
};

// ---------------------------------------------------------------------------
// Live streaming token display for LLM nodes
// ---------------------------------------------------------------------------

const StreamingTokenBox = ({ nodeId, token }) => (
    <div className="border-l-2 border-l-blue-400 pl-3">
        <div className="flex items-center gap-1.5 mb-1">
            <Zap size={11} className="text-blue-400 flex-shrink-0 animate-pulse" />
            <p className="text-[0.65rem] font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide font-mono flex-1">
                {nodeId}
            </p>
            <span className="text-[0.6rem] px-1.5 py-0.5 rounded-full font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                streaming
            </span>
        </div>
        <div className="p-2 bg-slate-50 dark:bg-gray-800 border border-slate-200 dark:border-border rounded">
            <p className="text-xs text-gray-800 dark:text-gray-200 font-mono break-all leading-relaxed whitespace-pre-wrap">
                {token}<span className="inline-block w-1.5 h-3.5 bg-blue-500 dark:bg-blue-400 ml-0.5 animate-pulse align-text-bottom" />
            </p>
        </div>
    </div>
);

// ---------------------------------------------------------------------------
// Outputs section — shows placeholders pre-run, values post-run
// ---------------------------------------------------------------------------

const OutputsSection = ({ runStatus, runError, finalOutputs, nodeRunResults, outputNodes, streamingTokens }) => {
    if (runStatus === 'idle') {
        if (outputNodes.length === 0) {
            return (
                <p className="text-xs text-gray-400 dark:text-gray-500 italic leading-relaxed">
                    Drag an Output node onto the canvas. Its result will appear here after a run.
                </p>
            );
        }
        return (
            <div className="space-y-3">
                {outputNodes.map(node => (
                    <div key={node.id} className="border-l-2 border-l-slate-200 dark:border-l-slate-600 pl-3">
                        <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-medium text-gray-500 dark:text-gray-400 font-mono truncate">
                                {node.data.name || node.id}
                            </span>
                            <span className="flex-shrink-0 text-[0.6rem] px-1.5 py-0.5 bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400 rounded-full">
                                {node.data.outputType || 'Text'}
                            </span>
                        </div>
                        <p className="text-[0.65rem] text-gray-400 dark:text-gray-500 italic mt-0.5">
                            Run the pipeline to see output
                        </p>
                    </div>
                ))}
            </div>
        );
    }

    if (runStatus === 'running') {
        const streamingEntries = Object.entries(streamingTokens || {});
        return (
            <div className="space-y-3">
                <div className="flex items-center gap-2 text-blue-500">
                    <Loader size={13} className="animate-spin flex-shrink-0" />
                    <span className="text-xs">Executing nodes…</span>
                </div>
                {streamingEntries.map(([nodeId, token]) => (
                    token ? <StreamingTokenBox key={nodeId} nodeId={nodeId} token={token} /> : null
                ))}
            </div>
        );
    }

    if (runStatus === 'error') {
        const failedNodes = Object.entries(nodeRunResults).filter(([, r]) => r.status === 'error');
        return (
            <div className="space-y-2">
                <div className="flex items-center gap-1.5 text-red-600 dark:text-red-400">
                    <XCircle size={13} className="flex-shrink-0" />
                    <span className="text-xs font-medium">Run failed</span>
                </div>
                {runError && (
                    <div className="p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded text-xs text-red-700 dark:text-red-400 font-mono whitespace-pre-wrap break-all leading-relaxed">
                        {runError}
                    </div>
                )}
                {failedNodes.map(([nodeId, r]) => (
                    <div key={nodeId} className="p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded">
                        <p className="text-[0.65rem] font-semibold text-red-600 dark:text-red-400 mb-0.5 font-mono">{nodeId}</p>
                        <p className="text-xs text-red-700 dark:text-red-400 font-mono break-all">{r.error}</p>
                    </div>
                ))}
            </div>
        );
    }

    // success
    const outputEntries = Object.entries(finalOutputs);
    const executedCount = Object.keys(nodeRunResults).length;

    return (
        <div className="space-y-3">
            <div className="flex items-center gap-1.5 text-green-600 dark:text-green-400">
                <CheckCircle size={13} className="flex-shrink-0" />
                <span className="text-xs font-medium">
                    {executedCount} node{executedCount !== 1 ? 's' : ''} executed
                </span>
            </div>

            {outputEntries.length === 0 ? (
                <p className="text-xs text-gray-400 dark:text-gray-500 italic">
                    No output nodes in workflow.
                </p>
            ) : (
                outputEntries.map(([nodeId, output]) => (
                    <OutputCard key={nodeId} nodeId={nodeId} output={output} />
                ))
            )}
        </div>
    );
};

// ---------------------------------------------------------------------------
// Knowledge Base management section
// ---------------------------------------------------------------------------

const KnowledgeSection = () => {
  const [kbs, setKbs]             = useState([]);
  const [loading, setLoading]     = useState(true);
  const [expanded, setExpanded]   = useState({});     // { [kbId]: bool }
  const [chunks, setChunks]       = useState({});     // { [kbId]: ChunkRecord[] }
  const [chunkLoading, setChunkLoading] = useState({}); // { [kbId]: bool }
  const [chunkOffset, setChunkOffset]  = useState({});  // { [kbId]: int }
  const [confirmClear, setConfirmClear] = useState(null); // kbId to confirm clear
  const [confirmDelete, setConfirmDelete] = useState(null); // kbId to confirm delete
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName]       = useState('');
  const [newModel, setNewModel]     = useState('text-embedding-3-small');
  const [creating, setCreating]     = useState(false);

  const CHUNK_PAGE = 20;

  const fetchKBs = () => {
    setLoading(true);
    fetch(`${BACKEND}/knowledge-bases`)
      .then(r => r.json())
      .then(data => { setKbs(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(() => { fetchKBs(); }, []);

  const fetchChunks = async (kbId, reset = false) => {
    const offset = reset ? 0 : (chunkOffset[kbId] || 0);
    setChunkLoading(p => ({ ...p, [kbId]: true }));
    try {
      const r = await fetch(`${BACKEND}/knowledge-bases/${kbId}/chunks?limit=${CHUNK_PAGE}&offset=${offset}`);
      const data = await r.json();
      setChunks(p => ({
        ...p,
        [kbId]: reset ? data : [...(p[kbId] || []), ...data],
      }));
      setChunkOffset(p => ({ ...p, [kbId]: offset + data.length }));
    } finally {
      setChunkLoading(p => ({ ...p, [kbId]: false }));
    }
  };

  const toggleExpand = (kbId) => {
    const next = !expanded[kbId];
    setExpanded(p => ({ ...p, [kbId]: next }));
    if (next && !chunks[kbId]) fetchChunks(kbId, true);
  };

  const handleClear = async (kbId) => {
    await fetch(`${BACKEND}/knowledge-bases/${kbId}/chunks`, { method: 'DELETE' });
    setConfirmClear(null);
    setChunks(p => ({ ...p, [kbId]: [] }));
    setChunkOffset(p => ({ ...p, [kbId]: 0 }));
    fetchKBs();
  };

  const handleDelete = async (kbId) => {
    await fetch(`${BACKEND}/knowledge-bases/${kbId}`, { method: 'DELETE' });
    setConfirmDelete(null);
    setKbs(p => p.filter(k => k.id !== kbId));
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      const r = await fetch(`${BACKEND}/knowledge-bases`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName.trim(), embedding_model: newModel }),
      });
      const kb = await r.json();
      setKbs(p => [kb, ...p]);
      setShowCreate(false);
      setNewName('');
    } finally {
      setCreating(false);
    }
  };

  if (loading) return <p className="text-xs text-gray-400 dark:text-gray-500 italic">Loading knowledge bases…</p>;

  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <p className="text-[0.65rem] font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider">
          {kbs.length} Knowledge Base{kbs.length !== 1 ? 's' : ''}
        </p>
        <button
          onClick={() => setShowCreate(s => !s)}
          className="flex items-center gap-1 text-[0.65rem] px-2 py-0.5 rounded border border-blue-300 dark:border-blue-800 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors"
        >
          <Plus size={11} /> New
        </button>
      </div>

      {/* Inline create form */}
      {showCreate && (
        <form onSubmit={handleCreate} className="p-2 border border-blue-200 dark:border-blue-900/50 rounded bg-blue-50 dark:bg-blue-900/10 space-y-1.5">
          <input
            type="text" value={newName} onChange={e => setNewName(e.target.value)}
            placeholder="Knowledge base name" autoFocus
            className="w-full px-2 py-1 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
          <select value={newModel} onChange={e => setNewModel(e.target.value)}
            className="w-full px-2 py-1 text-xs border border-gray-300 dark:border-border rounded bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500">
            {['text-embedding-3-small','text-embedding-3-large','text-embedding-ada-002'].map(m => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
          <div className="flex gap-1.5">
            <button type="submit" disabled={creating || !newName.trim()}
              className="flex-1 py-1 text-xs rounded bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-50">
              {creating ? 'Creating…' : 'Create'}
            </button>
            <button type="button" onClick={() => { setShowCreate(false); setNewName(''); }}
              className="px-2 py-1 text-xs rounded border border-gray-300 dark:border-border text-gray-600 dark:text-gray-300">
              Cancel
            </button>
          </div>
        </form>
      )}

      {kbs.length === 0 && !showCreate && (
        <p className="text-xs text-gray-400 dark:text-gray-500 italic">
          No knowledge bases yet — create one to start building RAG pipelines.
        </p>
      )}

      {/* KB cards */}
      {kbs.map(kb => (
        <div key={kb.id} className="border border-slate-200 dark:border-border rounded overflow-hidden">
          {/* Card header */}
          <div className="px-3 py-2 bg-slate-50 dark:bg-gray-800/60">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs font-medium text-gray-800 dark:text-gray-200 truncate">{kb.name}</p>
                <p className="text-[0.6rem] text-gray-400 dark:text-gray-500 font-mono mt-0.5">
                  {kb.embedding_model} · {kb.chunk_count} chunks · {kb.doc_count} docs
                </p>
              </div>
              <div className="flex items-center gap-1 flex-shrink-0">
                {/* View chunks toggle */}
                <button
                  onClick={() => toggleExpand(kb.id)}
                  className={[
                    'text-[0.6rem] px-1.5 py-0.5 rounded border transition-colors',
                    expanded[kb.id]
                      ? 'border-blue-300 dark:border-blue-800 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20'
                      : 'border-gray-300 dark:border-border text-gray-500 dark:text-gray-400 hover:border-blue-300'
                  ].join(' ')}
                >
                  {expanded[kb.id] ? 'Hide' : 'Chunks'}
                </button>

                {/* Clear */}
                {confirmClear === kb.id ? (
                  <button onClick={() => handleClear(kb.id)}
                    className="text-[0.6rem] px-1.5 py-0.5 rounded bg-orange-500 text-white hover:bg-orange-600">
                    Confirm
                  </button>
                ) : (
                  <button onClick={() => setConfirmClear(kb.id)}
                    className="text-[0.6rem] px-1.5 py-0.5 rounded border border-gray-300 dark:border-border text-gray-500 dark:text-gray-400 hover:border-orange-400 hover:text-orange-500 transition-colors">
                    Clear
                  </button>
                )}

                {/* Delete */}
                {confirmDelete === kb.id ? (
                  <button onClick={() => handleDelete(kb.id)}
                    className="text-[0.6rem] px-1.5 py-0.5 rounded bg-red-500 text-white hover:bg-red-600">
                    Delete
                  </button>
                ) : (
                  <button onClick={() => setConfirmDelete(kb.id)}
                    className="text-[0.6rem] px-1.5 py-0.5 rounded border border-gray-300 dark:border-border text-gray-500 dark:text-gray-400 hover:border-red-400 hover:text-red-500 transition-colors">
                    <XCircle size={10} />
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Chunk list */}
          {expanded[kb.id] && (
            <div className="border-t border-slate-200 dark:border-border">
              {chunkLoading[kb.id] && !chunks[kb.id]?.length ? (
                <p className="px-3 py-2 text-[0.6rem] text-gray-400 dark:text-gray-500 italic">Loading chunks…</p>
              ) : chunks[kb.id]?.length === 0 ? (
                <p className="px-3 py-2 text-[0.6rem] text-gray-400 dark:text-gray-500 italic">No chunks stored yet.</p>
              ) : (
                <>
                  <ol className="divide-y divide-slate-100 dark:divide-border max-h-64 overflow-y-auto">
                    {(chunks[kb.id] || []).map((chunk, i) => (
                      <li key={chunk.id} className="px-3 py-1.5">
                        <div className="flex gap-1.5 items-start">
                          <span className="text-[0.55rem] font-mono text-gray-400 dark:text-gray-500 w-5 flex-shrink-0 text-right mt-[1px]">{i + 1}</span>
                          <div className="flex-1 min-w-0">
                            <p className="text-[0.65rem] text-gray-700 dark:text-gray-300 font-mono leading-relaxed line-clamp-2 break-all">
                              {chunk.text}
                            </p>
                            <p className="text-[0.55rem] text-gray-400 dark:text-gray-500 font-mono mt-0.5">
                              doc: {chunk.doc_id.slice(0, 16)}… · chunk {chunk.chunk_index}
                            </p>
                          </div>
                        </div>
                      </li>
                    ))}
                  </ol>
                  {(chunks[kb.id]?.length || 0) < kb.chunk_count && (
                    <button
                      onClick={() => fetchChunks(kb.id, false)}
                      disabled={chunkLoading[kb.id]}
                      className="w-full py-1.5 text-[0.65rem] text-blue-600 dark:text-blue-400 hover:bg-slate-50 dark:hover:bg-gray-800/50 border-t border-slate-100 dark:border-border transition-colors"
                    >
                      {chunkLoading[kb.id] ? 'Loading…' : `Load more (${kb.chunk_count - (chunks[kb.id]?.length || 0)} remaining)`}
                    </button>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

// ---------------------------------------------------------------------------
// Run history section
// ---------------------------------------------------------------------------

const statusIcon = {
  success: <CheckCircle size={12} className="text-green-500 flex-shrink-0" />,
  error:   <XCircle size={12}    className="text-red-500 flex-shrink-0" />,
  running: <Loader size={12}     className="text-blue-500 animate-spin flex-shrink-0" />,
};

const HistorySection = ({ currentRunId }) => {
  const [runs, setRuns]           = useState([]);
  const [loading, setLoading]     = useState(true);
  const [selected, setSelected]   = useState(null);
  const [detail, setDetail]       = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fetchRuns = () => {
    setLoading(true);
    fetch(`${BACKEND}/runs?limit=30`)
      .then(r => r.json())
      .then(data => { setRuns(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(() => { fetchRuns(); }, [currentRunId]);

  const handleSelect = async (run) => {
    if (selected?.id === run.id) { setSelected(null); setDetail(null); return; }
    setSelected(run);
    setLoadingDetail(true);
    try {
      const r = await fetch(`${BACKEND}/runs/${run.id}`);
      setDetail(await r.json());
    } finally {
      setLoadingDetail(false);
    }
  };

  if (loading) return <p className="text-xs text-gray-400 dark:text-gray-500 italic">Loading history…</p>;
  if (runs.length === 0) return <p className="text-xs text-gray-400 dark:text-gray-500 italic">No runs yet — click Run Pipeline to start.</p>;

  return (
    <div className="space-y-1">
      {runs.map(run => (
        <div key={run.id}>
          <button
            onClick={() => handleSelect(run)}
            className={[
              'w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-left transition-colors',
              selected?.id === run.id
                ? 'bg-slate-100 dark:bg-gray-800'
                : 'hover:bg-slate-50 dark:hover:bg-gray-800/50',
            ].join(' ')}
          >
            {statusIcon[run.status] ?? statusIcon.error}
            <div className="flex-1 min-w-0">
              <p className="text-[0.65rem] font-mono text-gray-600 dark:text-gray-300 truncate">
                {run.workflow_name || run.id.slice(0, 12) + '…'}
              </p>
              <p className="text-[0.6rem] text-gray-400 dark:text-gray-500">
                {run.started_at ? new Date(run.started_at).toLocaleString() : '—'}
              </p>
            </div>
            <ChevronRight
              size={12}
              className={['text-slate-300 dark:text-slate-600 transition-transform flex-shrink-0',
                selected?.id === run.id ? 'rotate-90' : ''].join(' ')}
            />
          </button>

          {/* Expanded detail */}
          {selected?.id === run.id && (
            <div className="ml-5 mt-1 mb-2 space-y-1.5 border-l-2 border-slate-200 dark:border-border pl-3">
              {loadingDetail ? (
                <p className="text-[0.6rem] text-gray-400 dark:text-gray-500">Loading…</p>
              ) : detail ? (
                <>
                  {detail.error && (
                    <p className="text-[0.65rem] text-red-500 dark:text-red-400 font-mono break-all">{detail.error}</p>
                  )}
                  {(detail.node_runs || []).map(nr => (
                    <div key={nr.node_id} className="flex items-start gap-1.5">
                      {statusIcon[nr.status] ?? statusIcon.error}
                      <div className="flex-1 min-w-0">
                        <p className="text-[0.6rem] font-mono text-gray-700 dark:text-gray-300">{nr.node_id}</p>
                        {nr.model && (
                          <p className="text-[0.55rem] text-gray-400 dark:text-gray-500 font-mono">
                            {nr.provider} · {nr.model}
                          </p>
                        )}
                        {nr.token_usage && (
                          <p className="text-[0.55rem] text-gray-400 dark:text-gray-500 font-mono">
                            {nr.token_usage.input_tokens}↑ {nr.token_usage.output_tokens}↓ tokens
                            {nr.cost_estimate != null && (
                              <span className="ml-1 text-green-600 dark:text-green-400">
                                ${nr.cost_estimate.toFixed(6)}
                              </span>
                            )}
                          </p>
                        )}
                        {nr.error && (
                          <p className="text-[0.55rem] text-red-500 dark:text-red-400 font-mono break-all">{nr.error}</p>
                        )}
                      </div>
                    </div>
                  ))}
                </>
              ) : null}
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

// ---------------------------------------------------------------------------
// Panel root
// ---------------------------------------------------------------------------

export const ExecutionPanel = () => {
    const nodes               = useStore(s => s.nodes);
    const edges               = useStore(s => s.edges);
    const runStatus           = useStore(s => s.runStatus);
    const runError            = useStore(s => s.runError);
    const finalOutputs        = useStore(s => s.finalOutputs);
    const nodeRunResults      = useStore(s => s.nodeRunResults);
    const runId               = useStore(s => s.runId);
    const currentWorkflowId   = useStore(s => s.currentWorkflowId);
    const setRunning          = useStore(s => s.setRunning);
    const setRunComplete      = useStore(s => s.setRunComplete);
    const setRunFailed        = useStore(s => s.setRunFailed);
    const updateNodeField     = useStore(s => s.updateNodeField);

    const [activeTab, setActiveTab] = useState('all');
    // { [nodeId]: accumulatedTokens } — live streaming text per LLM node
    const [streamingTokens, setStreamingTokens] = useState({});
    const abortRef = useRef(null);

    const isRunning      = runStatus === 'running';
    const inputNodes     = nodes.filter(n => n.data?.nodeType === 'input');
    const outputNodes    = nodes.filter(n => n.data?.nodeType === 'output');
    const pendingEdges   = edges.filter(e => e.data?.isPending);
    const hasPendingEdges = pendingEdges.length > 0;

    const handleRun = async () => {
        if (hasPendingEdges || isRunning) return;

        setRunning();
        setStreamingTokens({});

        const payload = {
            nodes: nodes.map(n => ({ id: n.id, type: n.type, data: n.data })),
            edges: edges.map(e => ({
                source: e.source,
                target: e.target,
                sourceHandle: e.sourceHandle,
                targetHandle: e.targetHandle,
            })),
        };

        const streamUrl = currentWorkflowId
            ? `${BACKEND}/workflows/run/stream?workflow_id=${encodeURIComponent(currentWorkflowId)}`
            : `${BACKEND}/workflows/run/stream`;

        const controller = new AbortController();
        abortRef.current = controller;

        let response;
        try {
            response = await fetch(streamUrl, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: controller.signal,
            });
            if (!response.ok) {
                const body = await response.json().catch(() => ({}));
                throw new Error(body.detail ?? `Server error (HTTP ${response.status})`);
            }
        } catch (err) {
            if (err.name !== 'AbortError') {
                setRunFailed(null, `Could not reach backend: ${err.message}`, {});
            }
            return;
        }

        // Read SSE stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        const nodeResultsMap = {};

        try {
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n\n');
                buffer = lines.pop(); // keep incomplete chunk

                for (const line of lines) {
                    if (!line.startsWith('data: ')) continue;
                    let event;
                    try {
                        event = JSON.parse(line.slice(6));
                    } catch {
                        continue;
                    }

                    switch (event.type) {
                        case 'llm_token':
                            setStreamingTokens(prev => ({
                                ...prev,
                                [event.node_id]: (prev[event.node_id] || '') + event.token,
                            }));
                            break;

                        case 'node_completed':
                        case 'node_failed':
                            nodeResultsMap[event.node_id] = {
                                status: event.type === 'node_completed' ? 'success' : 'error',
                                outputs: event.outputs ?? {},
                                error: event.error ?? null,
                                token_usage: event.token_usage ?? null,
                                cost_estimate: event.cost_estimate ?? null,
                                model: event.model ?? null,
                                provider: event.provider ?? null,
                            };
                            break;

                        case 'run_completed':
                            setStreamingTokens({});
                            setRunComplete(event.run_id, nodeResultsMap, event.final_outputs ?? {});
                            break;

                        case 'run_failed':
                            setStreamingTokens({});
                            setRunFailed(event.run_id, event.error ?? 'Run failed.', nodeResultsMap);
                            break;

                        default:
                            break;
                    }
                }
            }
        } catch (err) {
            if (err.name !== 'AbortError') {
                setStreamingTokens({});
                setRunFailed(null, `Stream interrupted: ${err.message}`, nodeResultsMap);
            }
        }
    };

    const tabs = [
        { id: 'all',       label: 'All' },
        { id: 'inputs',    label: `Inputs${inputNodes.length ? ` (${inputNodes.length})` : ''}` },
        { id: 'outputs',   label: `Outputs${outputNodes.length ? ` (${outputNodes.length})` : ''}` },
        { id: 'history',   label: 'History' },
        { id: 'knowledge', label: 'Knowledge' },
    ];

    const showInputs    = activeTab === 'all' || activeTab === 'inputs';
    const showOutputs   = activeTab === 'all' || activeTab === 'outputs';
    const showHistory   = activeTab === 'history';
    const showKnowledge = activeTab === 'knowledge';

    return (
        <div className="w-full border-l border-slate-200 dark:border-border bg-white dark:bg-surface flex flex-col overflow-hidden">
            {/* Panel header */}
            <div className="px-4 py-3 border-b border-slate-200 dark:border-border flex-shrink-0">
                <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">Pipeline Runner</h2>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">Provide inputs · run · see outputs</p>
            </div>

            {/* Tab bar */}
            <div className="flex border-b border-slate-200 dark:border-border flex-shrink-0">
                {tabs.map(tab => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={[
                            'flex-1 py-2 text-[0.7rem] font-medium transition-colors',
                            activeTab === tab.id
                                ? 'border-b-2 border-blue-500 text-blue-600 dark:text-blue-400'
                                : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200',
                        ].join(' ')}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Scrollable body */}
            <div className="flex-1 overflow-y-auto min-h-0">
                {/* ── Inputs ── */}
                {showInputs && (
                    <div className={`px-4 py-4 ${showOutputs ? 'border-b border-slate-100 dark:border-border' : ''}`}>
                        <h3 className="text-[0.65rem] font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-3">
                            Inputs
                        </h3>

                        {inputNodes.length === 0 ? (
                            <p className="text-xs text-gray-400 dark:text-gray-500 italic leading-relaxed">
                                Drag an Input node onto the canvas. Its value widget will appear here.
                            </p>
                        ) : (
                            <div className="space-y-5">
                                {inputNodes.map(node => (
                                    <InputNodeWidget
                                        key={node.id}
                                        node={node}
                                        updateNodeField={updateNodeField}
                                        runResult={nodeRunResults[node.id]}
                                    />
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* ── Outputs ── */}
                {showOutputs && (
                    <div className="px-4 py-4">
                        <h3 className="text-[0.65rem] font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-3">
                            Outputs
                        </h3>
                        <OutputsSection
                            runStatus={runStatus}
                            runError={runError}
                            finalOutputs={finalOutputs}
                            nodeRunResults={nodeRunResults}
                            outputNodes={outputNodes}
                            streamingTokens={streamingTokens}
                        />
                    </div>
                )}

                {/* ── History ── */}
                {showHistory && (
                    <div className="px-4 py-4">
                        <h3 className="text-[0.65rem] font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-3">
                            Run History
                        </h3>
                        <HistorySection currentRunId={runId} />
                    </div>
                )}

                {/* ── Knowledge ── */}
                {showKnowledge && (
                    <div className="px-4 py-4">
                        <KnowledgeSection />
                    </div>
                )}
            </div>

            {/* ── Run button — sticks to bottom ── */}
            <div className="px-4 py-3 border-t border-slate-200 dark:border-border flex-shrink-0">
                {hasPendingEdges && !isRunning && (
                    <p className="text-xs text-orange-600 dark:text-orange-400 mb-2 leading-snug">
                        {pendingEdges.length} pending connection{pendingEdges.length !== 1 ? 's' : ''} — add variables first.
                    </p>
                )}
                <button
                    onClick={handleRun}
                    disabled={isRunning || hasPendingEdges}
                    className={[
                        'w-full flex items-center justify-center gap-2',
                        'px-4 py-2.5 rounded-lg text-sm font-medium text-white transition-all',
                        isRunning || hasPendingEdges
                            ? 'bg-gray-400 dark:bg-gray-600 cursor-not-allowed'
                            : 'bg-blue-600 hover:bg-blue-700 active:bg-blue-800 shadow hover:shadow-md',
                    ].join(' ')}
                >
                    {isRunning ? (
                        <><Loader size={15} className="animate-spin" /> Running…</>
                    ) : (
                        <><Play size={15} /> Run Pipeline</>
                    )}
                </button>
            </div>
        </div>
    );
};
