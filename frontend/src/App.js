// src/App.js
import { useEffect } from 'react';
import { PipelineToolbar } from './toolbar';
import { PipelineUI } from './ui';
import { ExecutionPanel } from './components/ExecutionPanel/ExecutionPanel';
import { useStore } from './store';

function App() {
  const theme = useStore(state => state.theme);

  // Apply theme class to document root for Tailwind dark mode
  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [theme]);

  return (
    <div className="h-screen bg-slate-100 dark:bg-background flex flex-col transition-colors overflow-hidden">
      <PipelineToolbar />
      {/* Canvas + execution panel side-by-side, fills remaining height */}
      <div className="flex flex-1 min-h-0">
        <PipelineUI />
        <ExecutionPanel />
      </div>
    </div>
  );
}

export default App;
