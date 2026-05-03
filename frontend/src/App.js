// src/App.js
import { useCallback, useEffect, useRef, useState } from 'react';
import { PipelineToolbar } from './toolbar';
import { PipelineUI } from './ui';
import { ExecutionPanel } from './components/ExecutionPanel/ExecutionPanel';
import { useStore } from './store';

const MIN_WIDTH = 256;
const MAX_WIDTH = 600;

function App() {
  const theme           = useStore(state => state.theme);
  const initWorkspace   = useStore(state => state.initWorkspace);
  const [panelWidth, setPanelWidth] = useState(360);
  const dragging = useRef(false);
  const startX = useRef(0);
  const startWidth = useRef(0);

  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [theme]);

  // Load the most recently edited workflow on first mount
  useEffect(() => { initWorkspace(); }, [initWorkspace]);

  const onMouseDown = useCallback((e) => {
    dragging.current = true;
    startX.current = e.clientX;
    startWidth.current = panelWidth;
    e.preventDefault();
  }, [panelWidth]);

  useEffect(() => {
    const onMove = (e) => {
      if (!dragging.current) return;
      const delta = startX.current - e.clientX; // drag left = expand panel
      const next = Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, startWidth.current + delta));
      setPanelWidth(next);
    };
    const onUp = () => { dragging.current = false; };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    return () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
    };
  }, []); // uses refs — no stale closure risk

  return (
    <div className="h-screen bg-slate-100 dark:bg-background flex flex-col transition-colors overflow-hidden">
      <PipelineToolbar />
      {/* Canvas + execution panel side-by-side, fills remaining height */}
      <div className="flex flex-1 min-h-0">
        <PipelineUI />
        {/* Drag handle */}
        <div
          onMouseDown={onMouseDown}
          className="w-1 cursor-col-resize flex-shrink-0 bg-slate-200 dark:bg-border hover:bg-primary-400 dark:hover:bg-primary-500 transition-colors"
        />
        {/* Panel container — width controlled by drag state */}
        <div style={{ width: panelWidth }} className="flex-shrink-0 flex flex-col min-h-0">
          <ExecutionPanel />
        </div>
      </div>
    </div>
  );
}

export default App;
