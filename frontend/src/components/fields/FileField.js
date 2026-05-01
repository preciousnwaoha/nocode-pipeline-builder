import React, { useState } from 'react';
import { Upload, X } from 'lucide-react';
import { useStore } from '../../store';

/**
 * Composite file field — inner "Upload | Variable" toggle.
 *
 * Writes multiple keys into node.data via onChange(fieldName, value):
 *   fileInputMode  – 'upload' | 'variable'
 *   file           – backend file reference returned by /files/upload
 *   file_name      – string (name of the picked file)
 *   fileVariable   – string ('{{ nodeId.file }}')
 */
const BACKEND = 'http://localhost:8000';

const FileField = ({ data, onChange, currentNodeId }) => {
  const fileInputMode = data.fileInputMode || 'upload';
  const uploadedName  = data.file_name || data.file?.filename || '';
  const fileVariable  = data.fileVariable  || '';

  const getAvailableVariables = useStore(s => s.getAvailableVariables);
  const [varOpen, setVarOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');

  // Filter to outputs whose type is 'file' (e.g. input node's 'file' output).
  const allVars  = getAvailableVariables(currentNodeId);
  const fileVars = allVars.filter(v => v.outputType === 'file');

  const handleInnerMode = (mode) => {
    onChange('fileInputMode', mode);
    setVarOpen(false);
  };

  const handleFilePick = async (e) => {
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
      onChange('file', body.file);
      onChange('file_name', body.file?.filename || file.name);
    } catch (err) {
      setUploadError(err.message);
      onChange('file', null);
      onChange('file_name', '');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleClearFile = () => {
    onChange('file', null);
    onChange('file_name', '');
    setUploadError('');
  };

  const handleVarSelect = (v) => {
    onChange('fileVariable', `{{ ${v.nodeId}.${v.outputField} }}`);
    setVarOpen(false);
  };

  const handleClearVar = () => onChange('fileVariable', '');

  return (
    <div className="space-y-2">
      {/* ── Inner toggle: Upload | Variable ──────────────────────── */}
      <div className="flex items-center gap-2">
        <div className="flex text-[0.65rem] border border-slate-200 dark:border-border rounded overflow-hidden">
          {[['upload', 'Upload'], ['variable', 'Variable']].map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => handleInnerMode(val)}
              className={[
                'px-2.5 py-1 transition-colors nodrag nopan',
                fileInputMode === val
                  ? 'bg-slate-700 text-white dark:bg-slate-600'
                  : 'bg-white dark:bg-gray-800 text-slate-500 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-gray-700',
              ].join(' ')}
            >
              {label}
            </button>
          ))}
        </div>
        {/* File type badge */}
        <span className="ml-auto text-[0.6rem] px-1.5 py-0.5 bg-pink-100 dark:bg-pink-900/30 text-pink-600 dark:text-pink-400 rounded font-medium">
          File
        </span>
      </div>

      {/* ── Upload mode ──────────────────────────────────────────── */}
      {fileInputMode === 'upload' && (
        <div>
          {uploadedName ? (
            <div className="flex items-center gap-2 px-3 py-2 border border-slate-200 dark:border-border rounded bg-slate-50 dark:bg-gray-800">
              <Upload size={13} className="text-slate-400 flex-shrink-0" />
              <span className="text-xs text-gray-700 dark:text-gray-200 flex-1 truncate">{uploadedName}</span>
              <button
                type="button"
                onClick={handleClearFile}
                className="text-slate-400 hover:text-red-500 transition-colors nodrag nopan"
              >
                <X size={13} />
              </button>
            </div>
          ) : (
            <label className="flex items-center gap-2 px-3 py-2 border border-dashed border-slate-300 dark:border-border rounded cursor-pointer hover:border-primary-400 transition-colors">
              <Upload size={13} className="text-slate-400 flex-shrink-0" />
              <span className="text-xs text-gray-500 dark:text-gray-400">
                {uploading ? 'Uploading...' : 'Select File'}
              </span>
              <input type="file" className="hidden" onChange={handleFilePick} disabled={uploading} />
            </label>
          )}
          {uploadError && (
            <p className="mt-1 text-[0.6rem] text-red-500 leading-relaxed">{uploadError}</p>
          )}
        </div>
      )}

      {/* ── Variable mode ────────────────────────────────────────── */}
      {fileInputMode === 'variable' && (
        <div className="relative">
          {fileVariable ? (
            <div className="flex items-center gap-2 px-2 py-1.5 border border-primary-300 dark:border-primary-700 rounded bg-primary-50 dark:bg-primary-900/20">
              <span className="text-xs text-primary-700 dark:text-primary-300 font-mono flex-1 truncate">
                {fileVariable}
              </span>
              <button
                type="button"
                onClick={handleClearVar}
                className="text-slate-400 hover:text-red-500 transition-colors nodrag nopan"
              >
                <X size={13} />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setVarOpen(v => !v)}
              className="w-full text-left px-2 py-1.5 text-xs text-slate-400 dark:text-slate-500
                         border border-dashed border-slate-300 dark:border-border rounded
                         hover:border-primary-400 transition-colors nodrag nopan"
            >
              {fileVars.length === 0 ? 'No file outputs available' : 'Select a file variable...'}
            </button>
          )}

          {/* Variable dropdown */}
          {varOpen && fileVars.length > 0 && (
            <div className="absolute top-full left-0 right-0 mt-1 z-50 border border-slate-200 dark:border-border rounded bg-white dark:bg-gray-800 shadow-lg max-h-36 overflow-y-auto">
              {fileVars.map(v => (
                <button
                  key={`${v.nodeId}.${v.outputField}`}
                  type="button"
                  onClick={() => handleVarSelect(v)}
                  className="w-full text-left px-3 py-2 text-xs hover:bg-slate-50 dark:hover:bg-gray-700 flex items-center justify-between gap-2 nodrag nopan border-b border-slate-50 dark:border-border last:border-0"
                >
                  <span className="font-mono text-gray-700 dark:text-gray-300 truncate">
                    {v.nodeName}.{v.outputField}
                  </span>
                  <span className={[
                    'text-[0.55rem] px-1 py-0.5 rounded flex-shrink-0',
                    v.outputType === 'file'
                      ? 'bg-pink-100 text-pink-600 dark:bg-pink-900/30 dark:text-pink-400'
                      : 'bg-blue-100 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400',
                  ].join(' ')}>
                    {v.outputType}
                  </span>
                </button>
              ))}
            </div>
          )}

          {fileVars.length === 0 && (
            <p className="mt-1 text-[0.6rem] text-slate-400 italic">
              Connect a node with a file output first.
            </p>
          )}
        </div>
      )}
    </div>
  );
};

export default FileField;
