import React from 'react';
import { getBezierPath, EdgeLabelRenderer } from 'reactflow';
import { X } from 'lucide-react';
import { useStore } from '../store';
import { nodeConfigs } from '../nodeConfigs';
import { removeVariablesFromSource } from '../utils/variableExtractor';

/**
 * CustomEdge component with disconnect button
 * Features:
 * - Renders smoothstep edge path
 * - Shows disconnect button (X) at path center
 * - Different colors for pending (yellow) vs valid (blue) edges
 * - Clicking X removes all variables from source node and deletes edge
 */
const CustomEdge = ({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  source,
  target,
  markerEnd,
  data,
  style = {},
}) => {
  const nodes = useStore(state => state.nodes);
  const updateNodeField = useStore(state => state.updateNodeField);
  const onEdgesChange = useStore(state => state.onEdgesChange);

  // Check if edge is pending
  const isPending = data?.isPending || false;

  // Get edge path
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  // Handle disconnect
  const handleDisconnect = (event) => {
    event.stopPropagation();

    // Find target node
    const targetNode = nodes.find(n => n.id === target);
    if (!targetNode) return;

    const config = nodeConfigs[targetNode.data.nodeType];
    if (!config) return;

    // Remove all variables from source node in all text/integer fields
    config.fields
      .filter(field => ['text', 'integer'].includes(field.type))
      .forEach(field => {
        const currentValue = targetNode.data[field.name];
        if (currentValue) {
          const cleanedValue = removeVariablesFromSource(currentValue, source);
          if (cleanedValue !== currentValue) {
            updateNodeField(target, field.name, cleanedValue);
          }
        }
      });

    // Remove the edge
    onEdgesChange([{ type: 'remove', id }]);
  };

  return (
    <>
      {/* Edge path */}
      <path
        id={id}
        className={isPending ? 'react-flow__edge-path' : 'react-flow__edge-path'}
        d={edgePath}
        markerEnd={markerEnd}
      
        style={{
          ...style,
          stroke: isPending ? '#f59e0b' : '#3b82f6', // orange for pending, blue for valid
          strokeWidth: 2,
          fill: 'none',
        }}
      />

      {/* Disconnect button at edge center */}
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            pointerEvents: 'all',
          }}
          className="nodrag nopan"
        >
          <button
            onClick={handleDisconnect}
            className={`
              w-6 h-6 rounded-full border-2 flex items-center justify-center
              transition-all duration-200 shadow-md
              ${isPending
                ? 'bg-yellow-100 border-yellow-500 hover:bg-yellow-200'
                : 'bg-blue-100 border-blue-500 hover:bg-blue-200'
              }
            `}
            title="Disconnect (removes variables)"
          >
            <X size={14} className={isPending ? 'text-yellow-700' : 'text-blue-700'} />
          </button>
        </div>
      </EdgeLabelRenderer>
    </>
  );
};

export default CustomEdge;
