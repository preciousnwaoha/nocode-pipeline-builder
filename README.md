# VectorShift Pipeline Builder - Frontend

A React-based visual pipeline builder with a config-driven node system, variable support, and dark/light theming.

## Quick Start

```bash
npm install
npm start
```

The app runs at `http://localhost:3000`.

## Architecture Overview

### Config-Driven Node System

All nodes use a single `BaseNode` component with configuration objects. To add a new node:

1. Create a config file in `src/nodeConfigs/` (see `webSearchNode.config.js` as example)
2. Import and register in `src/nodeConfigs/index.js`
3. Add to toolbar in `src/toolbar.js`
4. Add counter in `src/store.js`

### Key Files

| File | Description |
|------|-------------|
| `src/nodeConfigs/index.js` | Central registry of all node configurations |
| `src/components/BaseNode/BaseNode.js` | Universal node renderer - handles all node types |
| `src/components/BaseNode/FieldRenderer.js` | Maps field types to UI components |
| `src/components/fields/TextField.js` | Slate-based smart input with variable support |
| `src/store.js` | Zustand store - manages nodes, edges, variables, theme |
| `src/ui.js` | React Flow canvas with minimap and controls |

### Variable System

Variables use the format `{{ nodeId.outputField }}`. The TextField component:
- Triggers autocomplete when user types `{{`
- Uses two-step selection: first pick node, then output field
- Renders variables as inline chips
- Automatically creates edges when variables are added
- Prevents circular dependencies via cycle detection

### Theme System

- Uses Tailwind CSS with class-based dark mode
- Theme persists in localStorage
- Toggle via sun/moon icon in toolbar

## Node Configuration Schema

```javascript
{
  type: 'nodeType',           // Unique identifier
  label: 'Display Name',      // Shown in toolbar and node header
  description: 'Description', // Help text
  icon: LucideIcon,           // Icon component from lucide-react
  style: { width: 240 },      // Node dimensions
  fields: [                   // Input fields
    { type: 'text', name: 'fieldName', label: 'Label', defaultValue: '', desc: 'Help' }
  ],
  outputFields: [             // Output values exposed to other nodes
    { label: 'output', type: 'text', desc: 'Description' }
  ]
}
```

### Field Types

- `text` - Smart text input with variable support
- `integer` - Number input with variable support
- `dropdown` - Select dropdown
- `switch` - Boolean toggle
- `node_link` - Link to another node

## Project Structure

```
src/
├── components/
│   ├── BaseNode/
│   │   ├── BaseNode.js      # Universal node renderer
│   │   └── FieldRenderer.js # Field type dispatcher
│   ├── fields/
│   │   ├── TextField.js     # Slate-based variable input
│   │   ├── IntegerInput.js  # Number input
│   │   ├── Dropdown.js      # Select dropdown
│   │   └── Switch.js        # Toggle switch
│   └── CustomEdge.js        # Edge with disconnect button
├── nodeConfigs/             # Node type configurations
├── utils/
│   └── variableExtractor.js # Regex parser for {{ }} syntax
├── store.js                 # Zustand global state
├── ui.js                    # React Flow canvas
├── toolbar.js               # Node palette + theme toggle
└── submit.js                # Backend integration
```
