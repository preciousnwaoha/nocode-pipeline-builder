// ui.js
// Displays the drag-and-drop UI
// --------------------------------------------------

import { useState, useRef, useCallback } from 'react';
import ReactFlow, { Controls, Background, MiniMap } from 'reactflow';
import { useStore } from './store';
import { shallow } from 'zustand/shallow';
import { BaseNode } from './components/BaseNode/BaseNode';
import { nodeConfigs } from './nodeConfigs';
import CustomEdge from './components/CustomEdge';

import 'reactflow/dist/style.css';

const gridSize = 20;
const proOptions = { hideAttribution: true };

// Dynamically generate nodeTypes from configs - use BaseNode for all types
const nodeTypes = Object.keys(nodeConfigs).reduce((acc, type) => {
  acc[type] = (props) => <BaseNode {...props} config={nodeConfigs[type]} />;
  return acc;
}, {});

// Custom edge types
const edgeTypes = {
  customEdge: CustomEdge,
};

const selector = (state) => ({
  nodes: state.nodes,
  edges: state.edges,
  getNodeID: state.getNodeID,
  addNode: state.addNode,
  onNodesChange: state.onNodesChange,
  onEdgesChange: state.onEdgesChange,
  onConnect: state.onConnect,
  theme: state.theme,
});

export const PipelineUI = () => {
    const reactFlowWrapper = useRef(null);
    const [reactFlowInstance, setReactFlowInstance] = useState(null);
    const {
      nodes,
      edges,
      getNodeID,
      addNode,
      onNodesChange,
      onEdgesChange,
      onConnect,
      theme
    } = useStore(selector, shallow);

    // Theme-aware colors
    const isDark = theme === 'dark';
    const bgColor = isDark ? '#0a0e1a' : '#e2e8f0';
    const gridColor = isDark ? '#2d3548' : '#94a3b8';
    const nodeColor = isDark ? '#1a1f2e' : '#e2e8f0';
    const maskColor = isDark ? 'rgba(10, 14, 26, 0.6)' : 'rgba(148, 163, 184, 0.4)';

    const getInitNodeData = (nodeID, type) => {
      let nodeData = { id: nodeID, nodeType: `${type}` };

      // Initialize field default values from config
      const config = nodeConfigs[type];
      if (config && config.fields) {
        config.fields.forEach(field => {
          nodeData[field.name] = field.defaultValue ?? '';
        });
      }

      return nodeData;
    }

    const onDrop = useCallback(
        (event) => {
          event.preventDefault();
    
          const reactFlowBounds = reactFlowWrapper.current.getBoundingClientRect();
          if (event?.dataTransfer?.getData('application/reactflow')) {
            const appData = JSON.parse(event.dataTransfer.getData('application/reactflow'));
            const type = appData?.nodeType;
      
            // check if the dropped element is valid
            if (typeof type === 'undefined' || !type) {
              return;
            }
      
            const position = reactFlowInstance.project({
              x: event.clientX - reactFlowBounds.left,
              y: event.clientY - reactFlowBounds.top,
            });

            const nodeID = getNodeID(type);
            const newNode = {
              id: nodeID,
              type,
              position,
              data: getInitNodeData(nodeID, type),
            };
      
            addNode(newNode);
          }
        },
        [reactFlowInstance]
    );

    const onDragOver = useCallback((event) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
    }, []);

    return (
        <div ref={reactFlowWrapper} className="w-full h-[calc(100vh-200px)] transition-colors" style={{ backgroundColor: bgColor }}>
            <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                onDrop={onDrop}
                onDragOver={onDragOver}
                onInit={setReactFlowInstance}
                nodeTypes={nodeTypes}
                edgeTypes={edgeTypes}
                proOptions={proOptions}
                snapGrid={[gridSize, gridSize]}
                connectionLineType='bezier'
                connectionLineStyle={{
                    stroke: '#64748b',
                    strokeWidth: 2,
                    strokeDasharray: '5,5',
                }}
            >
                <Background
                    color={gridColor}
                    gap={gridSize}
                    style={{ backgroundColor: bgColor }}
                />
                <Controls className="!bg-white dark:!bg-surface !border !border-slate-200 dark:!border-border !rounded-lg" />
                <MiniMap
                    nodeColor={nodeColor}
                    maskColor={maskColor}
                    className="!bg-white dark:!bg-surface !border !border-slate-200 dark:!border-border !rounded-lg"
                />
            </ReactFlow>
        </div>
    )
}
