// Submit workflow pipeline to backend

import { useState } from 'react';
import { useStore } from './store';
import { Send } from 'lucide-react';

export const SubmitButton = () => {
    const [isLoading, setIsLoading] = useState(false);
    const { nodes, edges } = useStore((state) => ({
        nodes: state.nodes,
        edges: state.edges,
    }));

    // Check for pending edges
    const pendingEdges = edges.filter(edge => edge.data?.isPending);
    const hasPendingEdges = pendingEdges.length > 0;

    const handleSubmit = async () => {
        // Block submission if there are pending edges
        if (hasPendingEdges) {
            alert(`Cannot submit pipeline: ${pendingEdges.length} pending connection(s)

Pending connections require variables to be added from the source node.
Please either:
1. Add variables using the yellow chips in the target nodes
2. Remove pending connections by clicking the X button on the edge

Pending connections are shown in orange/yellow.`);
            return;
        }

        setIsLoading(true);

        try {
            // Prepare pipeline data
            const pipeline = {
                nodes: nodes.map(node => ({
                    id: node.id,
                    type: node.type,
                    data: node.data,
                })),
                edges: edges.map(edge => ({
                    source: edge.source,
                    target: edge.target,
                    sourceHandle: edge.sourceHandle,
                    targetHandle: edge.targetHandle,
                }))
            };

            // Send POST request to backend
            const response = await fetch('http://localhost:8000/workflows/validate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(pipeline),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const result = await response.json();

            // Display results in alert
            const errorLines = result.errors?.length
                ? result.errors.map(e => `  • [${e.code}] ${e.message}`).join('\n')
                : '  None';
            const warnLines = result.warnings?.length
                ? result.warnings.map(w => `  • ${w.message}`).join('\n')
                : '  None';

            const message = `Pipeline Analysis:

Nodes: ${nodes.length}  |  Edges: ${edges.length}
Valid: ${result.is_valid ? 'Yes ✓' : 'No ✗'}
${result.is_valid ? `Execution order: ${result.topological_order.join(' → ')}` : ''}
Errors:
${errorLines}
Warnings:
${warnLines}`;

            alert(message);

        } catch (error) {
            const errorMessage = `Error submitting pipeline:

${error.message}

Please ensure:
- Backend server is running (http://localhost:8000)
- Pipeline has at least one node
- All connections are valid`;

            alert(errorMessage);
            console.error('Pipeline submission error:', error);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="fixed bottom-6 right-6 z-10">
            <div className="relative group">
                <button
                    onClick={handleSubmit}
                    disabled={isLoading || hasPendingEdges}
                    className={`
                        flex items-center gap-2
                        font-medium
                        px-6 py-3 rounded-lg
                        shadow-lg hover:shadow-xl
                        transition-all
                        ${hasPendingEdges
                            ? 'bg-orange-500 cursor-not-allowed'
                            : 'bg-blue-600 hover:bg-blue-700'
                        }
                        ${isLoading ? 'bg-gray-600 cursor-not-allowed' : ''}
                        text-white
                    `}
                    title={hasPendingEdges ? `Cannot submit: ${pendingEdges.length} pending connection(s)` : ''}
                >
                    <Send size={18} />
                    <span>
                        {isLoading ? 'Submitting...' : hasPendingEdges ? `Pending Connections (${pendingEdges.length})` : 'Submit Pipeline'}
                    </span>
                </button>

                {/* Tooltip for pending edges */}
                {hasPendingEdges && !isLoading && (
                    <div className="absolute bottom-full right-0 mb-2 w-64 p-3 bg-gray-900 text-white text-xs rounded-lg shadow-xl opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none">
                        <p className="font-semibold mb-1">⚠️ Cannot Submit</p>
                        <p className="mb-2">{pendingEdges.length} pending connection(s) need variables.</p>
                        <p className="text-gray-300">
                            Add variables using the yellow chips in target nodes, or remove connections.
                        </p>
                        <div className="absolute bottom-0 right-4 transform translate-y-1/2 rotate-45 w-2 h-2 bg-gray-900"></div>
                    </div>
                )}
            </div>
        </div>
    );
};
