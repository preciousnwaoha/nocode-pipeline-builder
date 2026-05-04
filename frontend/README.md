# Frontend

React-based visual workflow editor for the No-Code AI Automation Pipeline Builder.

Built with React Flow, Zustand, Slate.js, and Tailwind CSS. Every node in the editor is rendered by a single config-driven `BaseNode` component — adding a new node type requires only a config file, with no changes to the core renderer.

---

## Quick start

```bash
cd frontend
npm install
npm start
```

App runs at `http://localhost:3000`. Requires the backend at `http://localhost:8000`.

---

## How the node system works

Every node on the canvas is the same `BaseNode` component, driven by a configuration object. The config declares what fields the node has, what type each field is, and what outputs the node exposes.

```
nodeConfigs/mynode.config.js    ← you write this
       ↓
nodeConfigs/index.js            ← register it here
       ↓
components/BaseNode/BaseNode.js ← renders it (no changes needed)
       ↓
components/BaseNode/FieldRenderer.js ← maps field types to UI components
```

### Adding a new node — 4 steps

**1. Create the config** in `src/nodeConfigs/`:

```javascript
// src/nodeConfigs/myNode.config.js
import { Sparkles } from 'lucide-react';

export const myNodeConfig = {
  type: 'myNode',
  label: 'My Node',
  description: 'What this node does',
  icon: Sparkles,
  style: { width: 260 },
  fields: [
    {
      name: 'inputText',
      type: 'text',
      label: 'Input',
      desc: 'Text to process',
      defaultValue: '',
    },
    {
      name: 'mode',
      type: 'dropdown',
      label: 'Mode',
      options: ['fast', 'accurate'],
      defaultValue: 'fast',
    },
  ],
  outputFields: [
    { label: 'result', type: 'text', desc: 'Processed output' },
  ],
};
```

**2. Register in `src/nodeConfigs/index.js`:**

```javascript
import { myNodeConfig } from './myNode.config';

export const nodeConfigs = {
  // ...existing nodes
  myNode: myNodeConfig,
};
```

**3. Add to the toolbar in `src/toolbar.js`:**

```javascript
// Add to the appropriate category array
{ type: 'myNode', label: 'My Node', icon: Sparkles },
```

**4. Add counter in `src/store.js`:**

```javascript
// In the nodeCounters initial state object
myNode: 0,
```

That's it. The node appears in the toolbar, renders on the canvas, and its outputs are available for other nodes to reference.

---

## Field types

| Type | Component | Description |
|------|-----------|-------------|
| `text` | `TextField` | Smart text input with `{{ variable }}` autocomplete |
| `integer` | `IntegerInput` | Number input with variable support |
| `float` | native `<input>` | Decimal number input |
| `dropdown` | `Dropdown` | Select from a list of options |
| `switch` | `Switch` | Boolean toggle |
| `segmented` | `SegmentedControl` | Button group for a small set of options |
| `datetime` | `DatetimeInput` | Date and time picker |
| `fileField` | `FileField` | File upload or variable reference |
| `keyValue` | `KeyValueField` | Dynamic key-value pair list |
| `apiTabs` | `ApiTabsField` | Headers / query params / body tabs for API nodes |
| `workflowPicker` | `WorkflowPickerField` | Pick a saved workflow (for sub-flow nodes) |
| `kbPicker` | `KnowledgeBasePicker` | Pick a Knowledge Base (for RAG nodes) |

### Dependent dropdowns

A dropdown can filter its options based on another field's value:

```javascript
{
  name: 'model',
  type: 'dropdown',
  dependsOnField: 'provider',
  optionsByDependency: {
    openai: ['gpt-4o', 'gpt-4o-mini'],
    anthropic: ['claude-3-5-sonnet', 'claude-3-haiku'],
  },
}
```

---

## Variable system

Variables let nodes reference the output of upstream nodes using the syntax `{{ nodeId.outputField }}`.

The `TextField` component handles this automatically:
- Typing `{{` opens an autocomplete dropdown
- First selection: pick an upstream node
- Second selection: pick one of that node's output fields
- The reference is rendered as an inline chip
- Connecting a variable automatically creates a canvas edge
- The variable resolver checks for circular dependencies and shows an error if found

Variables are resolved by the backend execution engine before each node runs. The frontend only stores the raw `{{ ... }}` template strings.

---

## State management

Global state lives in `src/store.js` (Zustand):

| State slice | Description |
|-------------|-------------|
| `nodes` | All nodes on the canvas (id, type, position, data) |
| `edges` | All edges between nodes |
| `nodeCounters` | Per-type counters for generating unique node IDs |
| `variables` | Available `{{ nodeId.output }}` references per node |
| `theme` | `"light"` or `"dark"`, persisted to localStorage |
| `runOutputs` | Execution results keyed by node ID |

Key actions: `onNodesChange`, `onEdgesChange`, `addNode`, `updateNodeField`, `setRunOutputs`.

---

## Project structure

```
src/
├── components/
│   ├── BaseNode/
│   │   ├── BaseNode.js          # Universal node renderer
│   │   └── FieldRenderer.js     # Maps field type → UI component
│   ├── ExecutionPanel/
│   │   └── ExecutionPanel.js    # Run panel, history, Knowledge Base tab
│   └── fields/
│       ├── TextField.js          # Slate.js-based input with variable chips
│       ├── IntegerInput.js
│       ├── Dropdown.js
│       ├── Switch.js
│       ├── SegmentedControl.js
│       ├── DatetimeInput.js
│       ├── FileField.js
│       ├── KeyValueField.js
│       ├── ApiTabsField.js
│       ├── WorkflowPickerField.js
│       └── KnowledgeBasePicker.js
├── nodeConfigs/
│   ├── index.js                  # Central node registry
│   ├── llmNode.config.js
│   ├── vectorUpsertNode.config.js
│   └── ...                       # One file per node type
├── utils/
│   └── variableExtractor.js      # Parses {{ }} syntax from Slate content
├── App.js                        # Root — React Flow + panel layout
├── ui.js                         # Canvas with minimap and controls
├── toolbar.js                    # Node palette + theme toggle
├── store.js                      # Zustand global state
└── submit.js                     # Workflow serialisation + backend calls
```

---

## Theme system

- Tailwind CSS with `darkMode: 'class'`
- Theme toggled by `store.js` `toggleTheme()` action
- Persisted to `localStorage`
- All components use `dark:` variants — no separate theme files

---

## Backend integration

The frontend talks to the backend via two mechanisms:

**REST** — workflow CRUD, Knowledge Base management, node metadata

**SSE (Server-Sent Events)** — streaming workflow execution. The backend streams node-by-node progress events and LLM tokens as they arrive. Handled in `src/submit.js`.

The backend URL defaults to `http://localhost:8000`. To change it, update the `BACKEND` constant in `src/submit.js` (and any field components that make direct API calls, e.g. `KnowledgeBasePicker.js`).

---

## Tech stack

React 18 · React Flow · Zustand · Slate.js · Tailwind CSS · Lucide Icons
