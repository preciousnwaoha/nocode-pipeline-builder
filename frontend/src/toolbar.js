// Top Toolbar for picking nodes

import { DraggableNode } from "./draggableNode";
import { nodeConfigs } from "./nodeConfigs";
import { useStore } from "./store";
import { Sun, Moon } from "lucide-react";

export const PipelineToolbar = () => {
  const { theme, toggleTheme } = useStore((state) => ({
    theme: state.theme,
    toggleTheme: state.toggleTheme,
  }));

  const nodeTypes = [
    // Core I/O
    { type: "input",             label: "Input" },
    { type: "output",            label: "Output" },
    // AI
    { type: "llm",               label: "LLM" },
    // Data / text
    { type: "text",              label: "Text" },
    { type: "fileLoader",        label: "File Loader" },
    // Web
    { type: "webSearch",         label: "Web Search" },
    { type: "urlScraper",        label: "URL Scraper" },
    { type: "api",               label: "API" },
    { type: "youtubeTranscript", label: "YouTube" },
    // Utilities
    { type: "time",              label: "Time" },
    { type: "wait",              label: "Wait" },
    // Advanced / scaffolds
    { type: "codeExecution",     label: "Code" },
    { type: "workflow",          label: "Workflow" },
  ];

  return (
    <div className="bg-white dark:bg-surface border-b border-slate-200 dark:border-border p-6 transition-colors">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-100">
          Workflow Node Library
        </h2>

        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="p-2 rounded-lg bg-slate-100 dark:bg-gray-800 hover:bg-slate-200 dark:hover:bg-gray-700 transition-colors"
          title={
            theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
          }
        >
          {theme === "dark" ? (
            <Sun size={20} className="text-primary-400" />
          ) : (
            <Moon size={20} className="text-slate-600" />
          )}
        </button>
      </div>
      <div className="flex flex-wrap gap-3">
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
  );
};
