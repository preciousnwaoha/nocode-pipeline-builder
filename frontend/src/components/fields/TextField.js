/**
 * My TextField Component - Text Input with Variable Support
 *
 * Uses Slate.js for rich text editing with embedded variable chips.
 * Features:
 * - Two-step variable selection: type "{{" to trigger autocomplete
 * - First select a node, then select an output field
 * - Variables render as inline chips with delete functionality
 * - Automatic edge creation when variables are added
 * - Cycle detection prevents circular dependencies
 * - Serializes to format: {{ nodeId.outputField }}
 */
import React, { useCallback, useMemo, useState, useEffect, useRef } from 'react';
import { createEditor, Transforms, Editor, Range, Text } from 'slate';
import { Slate, Editable, withReact, useFocused, useSelected, ReactEditor } from 'slate-react';
import { withHistory } from 'slate-history';
import { X, ChevronRight, Box } from 'lucide-react';
import { useStore } from '../../store';
import { useSlateStatic } from 'slate-react';

// --- Types & Constants ---
const VARIABLE_NODE_TYPE = 'variable';

// --- Utility: Serialization ---
const serialize = (nodes) => {
  return nodes.map(n => {
    if (Text.isText(n)) return n.text;
    if (n.type === VARIABLE_NODE_TYPE) return `{{ ${n.nodeId}.${n.outputField} }}`;
    // Handle paragraph/block nodes by serializing their children
    if (n.children) return serialize(n.children);
    return '';
  }).join('');
};


const deserialize = (text) => {
  if (!text) return [{ type: 'paragraph', children: [{ text: '' }] }];
  
  const nodes = [];
  let lastIndex = 0;
  const regex = /\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*\}\}/g;
  let match;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push({ text: text.slice(lastIndex, match.index) });
    }
    nodes.push({
      type: VARIABLE_NODE_TYPE,
      nodeId: match[1],
      outputField: match[2],
      children: [{ text: '' }]
    });
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < text.length) {
    nodes.push({ text: text.slice(lastIndex) });
  } else if (nodes.length === 0) {
    nodes.push({ text: '' });
  }

  return [{ type: 'paragraph', children: nodes }];
};

// --- Plugin: Logic ---
const withVariables = (editor) => {
  const { isVoid, isInline } = editor;
  editor.isInline = (element) => element.type === VARIABLE_NODE_TYPE ? true : isInline(element);
  editor.isVoid = (element) => element.type === VARIABLE_NODE_TYPE ? true : isVoid(element);
  return editor;
};

// --- Component: Variable Chip ---
const VariableElement = ({ attributes, children, element }) => {
  const selected = useSelected();
  const focused = useFocused();
  const editor = useSlateStatic();

  // Pls, I am subscribing to nodes to trigger re-render when any node changes
  // This ensures validation updates when source node output fields change
  const nodes = useStore(state => state.nodes);
  const isValidVariable = useStore(state => state.isValidVariable);
  const isValid = isValidVariable(element.nodeId, element.outputField);

  const handleDelete = (e) => {
    e.preventDefault();
    const path = ReactEditor.findPath(editor, element);
    Transforms.removeNodes(editor, { at: path });
  };

  return (
    <span
      {...attributes}
      contentEditable={false}
      className={`
        inline-flex items-center gap-1 px-1.5 py-0.5 mx-0.5 my-0.5
        rounded text-xs font-mono align-middle
        transition-colors cursor-default select-none
        border
        ${selected && focused ? 'ring-2 ring-offset-1 ring-blue-400' : ''}
        ${isValid 
          ? 'bg-blue-100 text-blue-800 border-blue-300' 
          : 'bg-red-100 text-red-800 border-red-300'
        }
      `}
    >
      <span>{element.nodeId}.{element.outputField}</span>
      <button 
        onMouseDown={handleDelete}
        className="rounded-full p-0.5 hover:bg-black/10 transition-colors"
      >
        <X size={10} />
      </button>
      {children}
    </span>
  );
};



// --- MAIN COMPONENT ---
const TextField = ({ value = '', onChange, onBlur, currentNodeId, minRows = 2, maxRows = 6 }) => {
  // Create editor - we'll recreate it when external value changes
  const [editorKey, setEditorKey] = useState(0);
  const editor = useMemo(
    () => withVariables(withHistory(withReact(createEditor()))),
    [editorKey] // Recreate editor when key changes
  );
  const getAvailableVariables = useStore(state => state.getAvailableVariables);
  // Subscribe to nodes to trigger re-render when any node changes
  // This ensures availableVariables updates when source node output fields change
  const nodes = useStore(state => state.nodes);

  // State
  const [targetRange, setTargetRange] = useState(null);
  const [search, setSearch] = useState('');
  const [step, setStep] = useState(1); // 1 = Select Node, 2 = Select Field
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const optionRefs = useRef([]);

  // Ref to track if change is internal (user typing) vs external (store update)
  const isInternalChange = useRef(false);
  // Track the last value we sent to parent to detect external changes
  const lastSentValue = useRef(value);
  
  // Data Preparation - recalculate when nodes change (e.g., source node output fields update)
  const availableVariables = useMemo(() => getAvailableVariables(currentNodeId), [getAvailableVariables, currentNodeId, nodes]);
  
  // Group variables by Node for Step 1
  const nodesMap = useMemo(() => {
    const map = new Map();
    availableVariables.forEach(v => {
      if (!map.has(v.nodeId)) {
        map.set(v.nodeId, {
          id: v.nodeId,
          name: v.nodeName,
          label: v.nodeLabel,
          icon: v.nodeIcon, // Lucide Icon Component
          fields: []
        });
      }
      map.get(v.nodeId).fields.push({
        label: v.outputField,
        type: v.outputType,
        desc: v.outputDesc
      });
    });
    return Array.from(map.values());
  }, [availableVariables]);

  // Compute initial value for this editor instance
  const initialValue = useMemo(() => deserialize(value), [editorKey, value]);

  // Sync external value changes to editor (e.g., when variable added from warning)
  useEffect(() => {
    // Skip if this was an internal change (user typing)
    if (isInternalChange.current) {
      isInternalChange.current = false;
      lastSentValue.current = value;
      return;
    }

    // Check if value changed externally (not from my own onChange)
    if (value !== lastSentValue.current) {
      // External change detected - reset editor by changing key
      // This forces Slate to reinitialize with fresh state
      lastSentValue.current = value;
      setEditorKey(k => k + 1);
      setTargetRange(null); // Close any open dropdown
    }
  }, [value]);

  // Filter Options logic
  const filteredOptions = useMemo(() => {
    if (step === 1) {
      // Filter Nodes
      const query = search.toLowerCase();
      return nodesMap.filter(node => 
        node.id.toLowerCase().includes(query) || 
        node.label.toLowerCase().includes(query)
      );
    } else {
      // Filter Fields for selected Node
      const node = nodesMap.find(n => n.id === selectedNodeId);
      if (!node) return [];
      const query = search.toLowerCase();
      return node.fields.filter(f => f.label.toLowerCase().includes(query));
    }
  }, [step, search, nodesMap, selectedNodeId]);

  // Reset index and refs when options change
  useEffect(() => {
    optionRefs.current = [];
    setSelectedIndex(0);
  }, [filteredOptions.length, step]);

  // Scroll selected item into view when navigating with arrow keys
  useEffect(() => {
    if (targetRange && optionRefs.current[selectedIndex]) {
      optionRefs.current[selectedIndex].scrollIntoView({
        block: 'nearest',
        behavior: 'smooth'
      });
    }
  }, [selectedIndex, targetRange]);


  // --- Logic: Detect Context (Step 1 vs Step 2) ---
  const handleOnChange = (newValue) => {
    const serialized = serialize(newValue);
    isInternalChange.current = true; // Mark as internal change
    lastSentValue.current = serialized; // Track what we're sending
    onChange(serialized);
    
    const { selection } = editor;
    if (selection && Range.isCollapsed(selection)) {
      const [start] = Range.edges(selection);
      const path = start.path;
      const offset = start.offset;
      const text = Editor.string(editor, path);
      const textBefore = text.slice(0, offset);

      // Regex 1: Detect Step 2 (e.g., "{{ input_0.")
      // Matches "{{ " followed by chars, then a dot, then optional chars
      const step2Match = textBefore.match(/\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]*)$/);

      if (step2Match) {
        const nodeId = step2Match[1];
        const currentSearch = step2Match[2] || '';
        
        // Check if this node actually exists in our available nodes
        const nodeExists = nodesMap.find(n => n.id === nodeId);
        
        if (nodeExists) {
            setTargetRange({
                anchor: { path, offset: offset - step2Match[0].length },
                focus: { path, offset }
            });
            setStep(2);
            setSelectedNodeId(nodeId);
            setSearch(currentSearch);
            return;
        }
      }

      // Regex 2: Detect Step 1 (e.g., "{{ inp")
      // Matches "{{ " followed by optional chars (no dot yet)
      const step1Match = textBefore.match(/\{\{\s*([a-zA-Z0-9_]*)$/);

      if (step1Match) {
        const currentSearch = step1Match[1];
        setTargetRange({
            anchor: { path, offset: offset - step1Match[0].length },
            focus: { path, offset }
        });
        setStep(1);
        setSelectedNodeId(null);
        setSearch(currentSearch);
        return;
      }
    }
    
    setTargetRange(null);
  };

  // --- Actions ---

  const handleSelect = (option) => {
    if (!targetRange) return;

    if (step === 1) {
      // Step 1: User selected a Node -> Insert "nodeId." and stay in text mode
      const nodeId = option.id;
      
      // Replace the current search text (e.g. "{{ inp") with "{{ input_0."
      Transforms.select(editor, targetRange);
      
      // I want to keep the opening {{, just update the inside
      // But simplifying: delete range, insert complete start string
      Transforms.delete(editor);
      Transforms.insertText(editor, `{{ ${nodeId}.`);
      
      // handleOnChange will immediately fire, detect the dot, and switch to Step 2
    } 
    else {
      // Step 2: User selected a Field -> Convert to Chip
      Transforms.select(editor, targetRange);
      Transforms.delete(editor); // Delete "{{ nodeId.field" (partial)
      
      const variableNode = {
        type: VARIABLE_NODE_TYPE,
        nodeId: selectedNodeId,
        outputField: option.label,
        children: [{ text: '' }],
      };
      
      Transforms.insertNodes(editor, variableNode);
      Transforms.move(editor);
      setTargetRange(null); // Close dropdown
    }
  };

  const handleKeyDown = (event) => {
    if (!targetRange) return;

    if (filteredOptions.length === 0 && event.key !== 'Escape') {
        // Allow typing if no options, unless escape
        return;
    }

    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        setSelectedIndex((prev) => (prev + 1) % filteredOptions.length);
        break;
      case 'ArrowUp':
        event.preventDefault();
        setSelectedIndex((prev) => (prev - 1 + filteredOptions.length) % filteredOptions.length);
        break;
      case 'Tab':
      case 'Enter':
        event.preventDefault();
        if (filteredOptions.length > 0) {
            handleSelect(filteredOptions[selectedIndex]);
        }
        break;
      case 'Escape':
        event.preventDefault();
        setTargetRange(null);
        break;
    }
  };

  // Handle blur - flush changes immediately to trigger edge sync
  const handleBlur = useCallback(() => {
    if (onBlur) {
      onBlur(serialize(editor.children));
    }
  }, [editor, onBlur]);

  const renderElement = useCallback((props) => {
    switch (props.element.type) {
      case VARIABLE_NODE_TYPE:
        return <VariableElement {...props} />;
      default:
        return <p {...props.attributes} className="mb-0 leading-normal">{props.children}</p>;
    }
  }, []);

  return (
    <div 
      className="nodrag nopan relative w-full border border-gray-300 rounded-md bg-white text-sm font-mono p-2 focus-within:ring-2 focus-within:ring-blue-500 focus-within:border-transparent transition-all cursor-text"
      onClick={(e) => e.stopPropagation()}
    >
      <Slate key={editorKey} editor={editor} initialValue={initialValue} onChange={handleOnChange}>
        <Editable
            renderElement={renderElement}
            onKeyDown={handleKeyDown}
            onBlur={handleBlur}
            placeholder="Type {{ to add variable..."
            className="outline-none overflow-y-auto"
            style={{
              minHeight: `${minRows * 24}px`,
              maxHeight: `${maxRows * 24}px`,
            }}
            spellCheck={false}
        />
        
        {targetRange && filteredOptions.length > 0 && (
            <div className="absolute z-50 left-0 -bottom-2 translate-y-full w-64 bg-white rounded-lg shadow-xl border border-gray-200 overflow-hidden max-h-56 overflow-y-auto flex flex-col">
                
                {/* Header indicating context */}
                <div className="bg-gray-50 px-3 py-1.5 text-xs font-semibold text-gray-500 border-b border-gray-100 flex items-center gap-1">
                    {step === 1 ? 'Select Node' : (
                        <>
                            <span>{selectedNodeId}</span>
                            <ChevronRight size={12} />
                            <span>Select Field</span>
                        </>
                    )}
                </div>

                {/* Options List */}
                {filteredOptions.map((option, index) => (
                    <div
                        key={step === 1 ? option.id : option.label}
                        ref={(el) => (optionRefs.current[index] = el)}
                        onMouseDown={(e) => {
                            e.preventDefault(); // Prevent focus loss
                            handleSelect(option);
                        }}
                        className={`
                            px-3 py-2 cursor-pointer flex items-center gap-3 transition-colors
                            ${index === selectedIndex ? 'bg-blue-50' : 'hover:bg-gray-50'}
                        `}
                    >
                         {/* Render Logic for Step 1 (Node) vs Step 2 (Field) */}
                         {step === 1 ? (
                             <>
                                <div className={`w-6 h-6 rounded flex items-center justify-center ${index === selectedIndex ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-500'}`}>
                                    {option.icon ? <option.icon size={14} /> : <Box size={14} />}
                                </div>
                                <div className="flex flex-col">
                                    <span className="font-medium text-xs text-gray-900">{option.id}</span>
                                    <span className="text-[10px] text-gray-500">{option.label}</span>
                                </div>
                                <ChevronRight size={14} className="ml-auto text-gray-400" />
                             </>
                         ) : (
                             <>
                                <div className="flex flex-col">
                                    <div className="flex items-center gap-2">
                                        <span className="font-medium text-xs text-gray-900">{option.label}</span>
                                        <span className="px-1 py-0.5 rounded bg-gray-100 text-[9px] text-gray-500 uppercase">{option.type}</span>
                                    </div>
                                    <span className="text-[10px] text-gray-500">{option.desc}</span>
                                </div>
                             </>
                         )}
                    </div>
                ))}
            </div>
        )}
      </Slate>
    </div>
  );
};

export default TextField;