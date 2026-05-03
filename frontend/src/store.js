// frontend/src/store.js
import { create } from "zustand";
import { applyNodeChanges, applyEdgeChanges, MarkerType } from "reactflow";
import { extractVariables } from "./utils/variableExtractor";
import { nodeConfigs } from "./nodeConfigs";

const BACKEND = 'http://localhost:8000';

// ---------------------------------------------------------------------------
// Auto-save — module-level debounce timer (not reactive state)
// ---------------------------------------------------------------------------
let _autoSaveTimer = null;

const _scheduleAutoSave = (get, set) => {
  if (_autoSaveTimer) clearTimeout(_autoSaveTimer);
  set({ autoSaveStatus: 'pending' });
  _autoSaveTimer = setTimeout(async () => {
    const { currentWorkflowId, saveWorkflow } = get();
    if (!currentWorkflowId) {
      set({ autoSaveStatus: 'idle' });
      return; // only auto-save workflows that have been manually saved at least once
    }
    set({ autoSaveStatus: 'saving' });
    try {
      await saveWorkflow();
      set({ autoSaveStatus: 'saved' });
      setTimeout(() => set({ autoSaveStatus: 'idle' }), 2000);
    } catch {
      set({ autoSaveStatus: 'idle' }); // silent — manual save shows errors
    }
  }, 1500);
};

export const useStore = create((set, get) => ({
  // Theme state with localStorage persistence
  theme:
    typeof window !== "undefined"
      ? localStorage.getItem("theme") || "dark"
      : "dark",

  setTheme: (theme) => {
    localStorage.setItem("theme", theme);
    set({ theme });
  },

  toggleTheme: () => {
    const newTheme = get().theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", newTheme);
    set({ theme: newTheme });
  },

  nodes: [],
  edges: [],

  // ---------------------------------------------------------------------------
  // Saved workflow identity
  // ---------------------------------------------------------------------------
  currentWorkflowId: null,    // null = unsaved
  currentWorkflowName: 'Untitled Workflow',
  autoSaveStatus: 'idle',     // 'idle' | 'pending' | 'saving' | 'saved'

  setWorkflowName: (name) => set({ currentWorkflowName: name }),

  newWorkflow: async () => {
    // Pick a name that doesn't collide with existing saved workflows
    let existingNames = [];
    try {
      const resp = await fetch(`${BACKEND}/workflows`);
      if (resp.ok) existingNames = (await resp.json()).map(w => w.name);
    } catch { /* network down — proceed with fallback */ }

    const base = 'Untitled Workflow';
    let name = base;
    if (existingNames.includes(name)) {
      let i = 1;
      while (existingNames.includes(`${base} ${i}`)) i++;
      name = `${base} ${i}`;
    }

    set({
      nodes: [],
      edges: [],
      currentWorkflowId: null,
      currentWorkflowName: name,
      runStatus: 'idle',
      nodeRunResults: {},
      runError: null,
      finalOutputs: {},
      runId: null,
    });
  },

  // Called once on app mount — loads the most recently updated workflow, if any
  initWorkspace: async () => {
    try {
      const resp = await fetch(`${BACKEND}/workflows`);
      if (!resp.ok) return;
      const list = await resp.json();
      if (!Array.isArray(list) || list.length === 0) return;

      // Most recently updated first
      const sorted = [...list].sort(
        (a, b) => new Date(b.updated_at) - new Date(a.updated_at)
      );
      const latest = sorted[0];

      const full = await fetch(`${BACKEND}/workflows/${latest.id}`);
      if (!full.ok) return;
      get().loadWorkflow(await full.json());
    } catch { /* server not running yet — silently stay on blank canvas */ }
  },

  saveWorkflow: async () => {
    const { nodes, edges, currentWorkflowId, currentWorkflowName } = get();
    const definition = {
      nodes: nodes.map(n => ({ id: n.id, type: n.type, position: n.position, data: n.data })),
      edges: edges.map(e => ({ id: e.id, source: e.source, target: e.target, sourceHandle: e.sourceHandle, targetHandle: e.targetHandle })),
    };
    const body = { name: currentWorkflowName, definition };

    const url = currentWorkflowId
      ? `${BACKEND}/workflows/${currentWorkflowId}`
      : `${BACKEND}/workflows`;
    const method = currentWorkflowId ? 'PUT' : 'POST';

    const resp = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!resp.ok) throw new Error(`Save failed: HTTP ${resp.status}`);
    const saved = await resp.json();
    set({ currentWorkflowId: saved.id, currentWorkflowName: saved.name });
    return saved;
  },

  loadWorkflow: (record) => {
    // record: { id, name, definition: { nodes, edges } }
    const nodes = (record.definition?.nodes || []).map(n => ({
      id: n.id,
      type: n.type || n.data?.nodeType || 'default',
      position: n.position || { x: 100, y: 100 },
      data: n.data || {},
    }));
    const edgesRaw = record.definition?.edges || [];
    const edges = edgesRaw.map(e => ({
      id: e.id || `${e.source}->${e.target}`,
      source: e.source,
      target: e.target,
      sourceHandle: e.sourceHandle,
      targetHandle: e.targetHandle,
      type: 'customEdge',
      animated: true,
      markerEnd: { type: MarkerType.Arrow, height: '20px', width: '20px' },
      data: { isPending: false },
    }));
    set({
      nodes,
      edges,
      currentWorkflowId: record.id,
      currentWorkflowName: record.name,
      runStatus: 'idle',
      nodeRunResults: {},
      runError: null,
      finalOutputs: {},
      runId: null,
    });
  },

  // ---------------------------------------------------------------------------
  // Workflow execution state
  // runStatus:      'idle' | 'running' | 'success' | 'error'
  // nodeRunResults: { [nodeId]: { status: 'success'|'error', outputs: {}, error: string|null } }
  // runError:       workflow-level error (validation failure, network error, etc.)
  // finalOutputs:   { [nodeId]: { value, type } } — only output nodes
  // ---------------------------------------------------------------------------
  runStatus: 'idle',
  nodeRunResults: {},
  runError: null,
  finalOutputs: {},
  runId: null,

  setRunning: () => set({
    runStatus: 'running',
    nodeRunResults: {},
    runError: null,
    finalOutputs: {},
    runId: null,
  }),

  setRunComplete: (runId, nodeResultsMap, finalOutputs) => set({
    runStatus: 'success',
    nodeRunResults: nodeResultsMap,
    finalOutputs,
    runId,
  }),

  setRunFailed: (runId, error, nodeResultsMap) => set({
    runStatus: 'error',
    nodeRunResults: nodeResultsMap,
    runError: error,
    runId,
  }),

  clearRun: () => set({
    runStatus: 'idle',
    nodeRunResults: {},
    runError: null,
    finalOutputs: {},
    runId: null,
  }),

  // Node counters for ID generation - dynamically created from nodeConfigs
  nodeCounters: Object.keys(nodeConfigs).reduce((acc, key) => {
    acc[key] = 0;
    return acc;
  }, {}),

  // Get unique node ID in format: type_index (e.g., input_0, llm_2)
  getNodeID: (type) => {
    const { nodeCounters } = get();
    const count = nodeCounters[type] || 0;
    set({ nodeCounters: { ...nodeCounters, [type]: count + 1 } });
    return `${type}_${count}`;
  },

  addNode: (node) => {
    set({
      nodes: [...get().nodes, node],
    });
  },

  onNodesChange: (changes) => {
    set({
      nodes: applyNodeChanges(changes, get().nodes),
    });
    // Sync edges when nodes are deleted
    const deletedNodes = changes.filter((c) => c.type === "remove");
    if (deletedNodes.length > 0) {
      get().syncEdgesWithVariables();
    }
    _scheduleAutoSave(get, set);
  },

  onEdgesChange: (changes) => {
    set({
      edges: applyEdgeChanges(changes, get().edges),
    });
    _scheduleAutoSave(get, set);
  },

  // Manual edge creation (drag from handle to handle) creates PENDING edge
  onConnect: (connection) => {
    // Prevent self-edges — a node cannot connect to itself
    if (connection.source === connection.target) return;
    const { edges } = get();
    const newEdge = {
      ...connection,
      id: `${connection.source}->${connection.target}`,
      type: "customEdge",
      animated: true,
      markerEnd: { type: MarkerType.Arrow, height: "20px", width: "20px" },
      data: { isPending: true }, // Mark as pending - needs variable to be valid
    };
    set({ edges: [...edges, newEdge] });
  },

  updateNodeField: (nodeId, fieldName, fieldValue) => {
    set({
      nodes: get().nodes.map((node) => {
        if (node.id === nodeId) {
          return {
            ...node,
            data: { ...node.data, [fieldName]: fieldValue },
          };
        }
        return node;
      }),
    });

    // Special case: Input node type change updates output fields dynamically
    const node = get().nodes.find((n) => n.id === nodeId);
    if (node && node.data.nodeType === "input" && fieldName === "inputType") {
      // Force re-sync to update available variables for other nodes
      setTimeout(() => get().syncEdgesWithVariables(), 100);
    } else {
      // Always sync edges after field changes (debounced)
      get().syncEdgesWithVariables();
    }
    _scheduleAutoSave(get, set);
  },

  // Get dynamic output fields for a node (filters by `for` property if present)
  getNodeOutputFields: (nodeId) => {
    const { nodes } = get();
    const node = nodes.find((n) => n.id === nodeId);
    if (!node) return [];

    const config = nodeConfigs[node.data.nodeType];
    if (!config || !config.outputFields) return [];

    // Filter output fields based on `for` property
    // If outputField has `for`, check if it matches the controlling dropdown's value
    return config.outputFields.filter((field) => {
      if (!field.for) return true; // No condition, always include

      // Find the dropdown field that controls this output
      const controllingField = config.fields?.find(
        (f) => f.type === "dropdown" && f.options?.includes(field.for),
      );

      if (!controllingField) return true; // No controlling field found, include

      // Check if current value matches the `for` condition
      const currentValue =
        node.data[controllingField.name] ?? controllingField.defaultValue;
      return currentValue === field.for;
    });
  },

  // Validate if a variable reference is valid (node exists and has that output field)
  isValidVariable: (nodeId, outputField) => {
    const { nodes } = get();
    const node = nodes.find((n) => n.id === nodeId);
    if (!node) return false;

    const outputFields = get().getNodeOutputFields(nodeId);
    return outputFields.some((field) => field.label === outputField);
  },

  // Extract all variables used in a node's text/integer fields
  extractNodeVariables: (nodeId) => {
    const { nodes } = get();
    const node = nodes.find((n) => n.id === nodeId);
    if (!node) return [];

    const config = nodeConfigs[node.data.nodeType];
    if (!config) return [];

    const variables = new Map(); // Use Map to deduplicate

    config.fields
      .filter((field) => ["text", "integer"].includes(field.type))
      .forEach((field) => {
        const value = node.data[field.name];
        if (value) {
          const extracted = extractVariables(value);
          extracted.forEach((v) => {
            const key = `${v.nodeId}:${v.outputField}`;
            variables.set(key, {
              nodeId: v.nodeId,
              outputField: v.outputField,
            });
          });
        }
      });

    return Array.from(variables.values());
  },

  // Build dependency graph: nodeId -> [dependencies]
  buildDependencyMap: () => {
    const { nodes } = get();
    const map = new Map();

    nodes.forEach((node) => {
      const vars = get().extractNodeVariables(node.id);
      const dependencies = vars.map((v) => v.nodeId);
      map.set(node.id, dependencies);
    });

    return map;
  },

  // Get all nodes that depend on the given node (for cycle detection)
  getDependentNodes: (nodeId, dependencyMap) => {
    const dependents = new Set();

    const traverse = (currentId) => {
      for (const [node, deps] of dependencyMap.entries()) {
        if (deps.includes(currentId) && !dependents.has(node)) {
          dependents.add(node);
          traverse(node); // Recursively find transitive dependents
        }
      }
    };

    traverse(nodeId);
    return dependents;
  },

  // Get all available variables for autocomplete (with cycle detection + type filtering)
  getAvailableVariables: (currentNodeId, filterType = null) => {
    const { nodes } = get();
    const dependencyMap = get().buildDependencyMap();
    const dependents = get().getDependentNodes(currentNodeId, dependencyMap);

    const availableVariables = [];

    nodes
      .filter((node) => node.id !== currentNodeId && !dependents.has(node.id))
      .forEach((node) => {
        const config = nodeConfigs[node.data.nodeType];
        if (!config) return;

        const outputFields = get().getNodeOutputFields(node.id);

        outputFields
          .filter((field) => !filterType || field.type === filterType)
          .forEach((field) => {
            availableVariables.push({
              nodeId: node.id,
              nodeName: node.data.name || node.id,
              nodeLabel: config.label,
              nodeIcon: config.icon,
              outputField: field.label,
              outputType: field.type,
              outputDesc: field.desc,
            });
          });
      });

    return availableVariables;
  },

  // Synchronize edges with variables used in fields
  syncEdgesWithVariables: () => {
    const { nodes, edges } = get();
    const newEdges = [];
    const edgeMap = new Map(); // Track source->target pairs

    // Step 1: Create edges based on variables used
    nodes.forEach((targetNode) => {
      const vars = get().extractNodeVariables(targetNode.id);
      const sourceNodes = new Set(vars.map((v) => v.nodeId));

      sourceNodes.forEach((sourceId) => {
        const edgeId = `${sourceId}->${targetNode.id}`;
        const existingEdge = edges.find(
          (e) => e.source === sourceId && e.target === targetNode.id,
        );

        if (existingEdge) {
          // Upgrade pending edge to valid (or keep valid)
          newEdges.push({
            ...existingEdge,
            type: "customEdge",
            animated: true,
            markerEnd: {
              type: MarkerType.Arrow,
              height: "20px",
              width: "20px",
              // color: "blue",
            },
            data: { ...existingEdge.data, isPending: false },
          });
        } else {
          // Create new valid edge
          newEdges.push({
            id: edgeId,
            source: sourceId,
            target: targetNode.id,
            type: "customEdge",
            animated: true,
            markerEnd: {
              type: MarkerType.Arrow,
              height: "20px",
              width: "20px",
              // color: "blue",
            },
            data: { isPending: false },
          });
        }

        edgeMap.set(edgeId, true);
      });
    });

    // Step 2: Preserve manually-created pending edges (user dragged but no variable yet)
    // Drop any whose source or target node no longer exists.
    const nodeIds = new Set(nodes.map((n) => n.id));
    edges.forEach((edge) => {
      const edgeId = `${edge.source}->${edge.target}`;
      if (
        !edgeMap.has(edgeId) &&
        edge.data?.isPending &&
        nodeIds.has(edge.source) &&
        nodeIds.has(edge.target)
      ) {
        newEdges.push(edge);
      }
    });

    set({ edges: newEdges });
  },

  // Rename node and update all variable references
  renameNode: (nodeId, newName) => {
    const { nodes } = get();

    // Sanitize: replace spaces with underscores
    const sanitizedName = newName.replace(/\s+/g, "_");

    // Check uniqueness
    const isDuplicate = nodes.some(
      (n) =>
        n.id !== nodeId &&
        (n.data.name === sanitizedName || n.id === sanitizedName),
    );
    if (isDuplicate) {
      console.warn(`Node name "${sanitizedName}" already exists`);
      return false;
    }

    // Update the node's name
    set({
      nodes: nodes.map((node) => {
        if (node.id === nodeId) {
          return {
            ...node,
            data: { ...node.data, name: sanitizedName },
          };
        }
        return node;
      }),
    });

    // Note: We keep node.id unchanged, only update data.name
    // Variables still reference the original node.id (e.g., input_0)
    // The displayed name is node.data.name

    return true;
  },
}));
