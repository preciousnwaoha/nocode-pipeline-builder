// src/toolbar.js

import { DraggableNode } from './draggableNode';
import { nodeConfigs } from './nodeConfigs';

export const PipelineToolbar = () => {
    // Get all node types from config registry
    const nodeTypes = [
        { type: 'input', label: 'Input' },
        { type: 'output', label: 'Output' },
        { type: 'llm', label: 'LLM' },
        { type: 'text', label: 'Text' },
        { type: 'webSearch', label: 'Web Search' },
        { type: 'api', label: 'API' },
        { type: 'time', label: 'Time' },
        { type: 'wait', label: 'Wait' },
    ];

    return (
        <div className="bg-surface border-b border-border p-6">
            <h2 className="text-lg font-semibold text-gray-100 mb-4">Node Library</h2>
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
