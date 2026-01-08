import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useStore } from '../../store';
import { extractVariables } from '../../utils/variableExtractor';

/**
 * TextField component with variable autocomplete and inline chip display
 * Variables look like chips but are fully editable text
 */
const TextField = ({ value = '', onChange, currentNodeId, minRows = 3, maxRows = 6 }) => {
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [dropdownStep, setDropdownStep] = useState(1);
  const [selectedNodeForVariable, setSelectedNodeForVariable] = useState(null);

  const editorRef = useRef(null);
  const dropdownRef = useRef(null);
  const prevVariablesRef = useRef([]);
  const debounceTimerRef = useRef(null);
  const isInitializedRef = useRef(false);
  const cursorPositionRef = useRef(0); // Track cursor position when {{ is typed

  const getAvailableVariables = useStore(state => state.getAvailableVariables);
  const isValidVariable = useStore(state => state.isValidVariable);

  // Get available variables (with cycle detection)
  const availableVariables = getAvailableVariables(currentNodeId);

  // Group variables by node
  const nodeGroups = availableVariables.reduce((acc, v) => {
    if (!acc[v.nodeId]) {
      acc[v.nodeId] = {
        nodeId: v.nodeId,
        nodeName: v.nodeName,
        nodeLabel: v.nodeLabel,
        nodeIcon: v.nodeIcon,
        outputFields: []
      };
    }
    acc[v.nodeId].outputFields.push({
      label: v.outputField,
      type: v.outputType,
      desc: v.outputDesc
    });
    return acc;
  }, {});

  const nodes = Object.values(nodeGroups);

  // Helper to escape HTML
  const escapeHtml = (text) => {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  };

  // Helper to restore cursor
  const restoreCursor = (offset) => {
    if (!editorRef.current) return;

    try {
      const selection = window.getSelection();
      const range = document.createRange();

      let currentOffset = 0;
      const walker = document.createTreeWalker(
        editorRef.current,
        NodeFilter.SHOW_TEXT,
        null,
        false
      );

      let node;
      while ((node = walker.nextNode())) {
        const nodeLength = node.textContent.length;
        if (currentOffset + nodeLength >= offset) {
          range.setStart(node, offset - currentOffset);
          range.collapse(true);
          selection.removeAllRanges();
          selection.addRange(range);
          return;
        }
        currentOffset += nodeLength;
      }

      // Fallback: place at end
      if (editorRef.current.lastChild) {
        range.selectNodeContents(editorRef.current);
        range.collapse(false);
        selection.removeAllRanges();
        selection.addRange(range);
      }
    } catch (e) {
      // Silently fail
    }
  };

  // Update the visual display of the contentEditable with styled HTML
  const updateDisplay = useCallback((text) => {
    if (!editorRef.current) return;

    // Save cursor position
    const selection = window.getSelection();
    let cursorOffset = 0;
    if (selection.rangeCount > 0) {
      const range = selection.getRangeAt(0);
      const preCaretRange = range.cloneRange();
      preCaretRange.selectNodeContents(editorRef.current);
      preCaretRange.setEnd(range.endContainer, range.endOffset);
      cursorOffset = preCaretRange.toString().length;
    }

    // Build HTML with styled spans for variables (no React components)
    let html = '';
    let lastIndex = 0;
    const variableRegex = /\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*\}\}/g;
    let match;

    while ((match = variableRegex.exec(text)) !== null) {
      // Add text before variable
      if (match.index > lastIndex) {
        html += escapeHtml(text.slice(lastIndex, match.index));
      }

      // Add variable as styled span
      const nodeId = match[1];
      const outputField = match[2];
      const isValid = isValidVariable(nodeId, outputField);
      const colorClass = isValid ? 'bg-blue-100 text-blue-800 border-blue-300' : 'bg-red-100 text-red-800 border-red-300';

      html += `<span class="variable-chip ${colorClass}" contenteditable="false" style="display: inline-flex; align-items: center; gap: 0.125rem; padding: 0.125rem 0.375rem; margin: 0 0.125rem; border-radius: 0.25rem; font-size: 0.75rem; font-family: monospace; border: 1px solid;">${escapeHtml(match[0])}</span>`;

      lastIndex = match.index + match[0].length;
    }

    // Add remaining text
    if (lastIndex < text.length) {
      html += escapeHtml(text.slice(lastIndex));
    }

    editorRef.current.innerHTML = html || '';

    // Restore cursor position
    restoreCursor(cursorOffset);
  }, [isValidVariable]);

  // Initialize contentEditable with initial value (only once)
  useEffect(() => {
    if (!isInitializedRef.current && editorRef.current && value) {
      updateDisplay(value);
      isInitializedRef.current = true;
    }
  }, [value, updateDisplay]);

  // Helper: Compare two arrays of variables for equality
  const areVariablesEqual = useCallback((vars1, vars2) => {
    if (vars1.length !== vars2.length) return false;

    const set1 = new Set(vars1.map(v => `${v.nodeId}:${v.outputField}`));
    const set2 = new Set(vars2.map(v => `${v.nodeId}:${v.outputField}`));

    if (set1.size !== set2.size) return false;

    for (const item of set1) {
      if (!set2.has(item)) return false;
    }

    return true;
  }, []);

  // Debounced onChange - reads from DOM and calls parent onChange
  const triggerOnChange = useCallback(() => {
    if (!editorRef.current) return;

    const text = getTextContent(editorRef.current);
    const currentVariables = extractVariables(text);
    const variablesChanged = !areVariablesEqual(prevVariablesRef.current, currentVariables);

    if (variablesChanged) {
      // Variables changed - sync immediately
      onChange(text);
      prevVariablesRef.current = currentVariables;
    } else {
      // Regular text - debounce
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }

      debounceTimerRef.current = setTimeout(() => {
        onChange(text);
      }, 500);
    }
  }, [onChange, areVariablesEqual]);

  // Extract text content from contentEditable (plain text only)
  const getTextContent = useCallback((element) => {
    if (!element) return '';
    // Simply get text content - works for both plain text and styled spans
    return element.textContent || '';
  }, []);

  // Handle input - just trigger onChange, DON'T update display (browser handles typing)
  const handleInput = useCallback(() => {
    if (!editorRef.current) return;

    // Trigger onChange (debounced)
    triggerOnChange();

    // Check for {{ trigger for autocomplete
    const selection = window.getSelection();
    if (selection.rangeCount > 0) {
      const range = selection.getRangeAt(0);
      const preCaretRange = range.cloneRange();
      preCaretRange.selectNodeContents(editorRef.current);
      preCaretRange.setEnd(range.endContainer, range.endOffset);
      const textBeforeCursor = preCaretRange.toString();
      const lastTwoChars = textBeforeCursor.slice(-2);

      if (lastTwoChars === '{{' && nodes.length > 0) {
        // Save cursor position when {{ is typed
        cursorPositionRef.current = textBeforeCursor.length;
        setIsDropdownOpen(true);
        setDropdownStep(1);
        setSelectedNodeForVariable(null);
      } else if (isDropdownOpen) {
        const hasOpenBrace = textBeforeCursor.includes('{{');
        if (!hasOpenBrace) {
          setIsDropdownOpen(false);
          setDropdownStep(1);
          setSelectedNodeForVariable(null);
        }
      }
    }
  }, [triggerOnChange, nodes.length, isDropdownOpen]);

  // Handle blur - update display to show chips (delayed to allow dropdown clicks)
  const handleBlur = useCallback(() => {
    // Delay to allow dropdown clicks to register first
    setTimeout(() => {
      if (!editorRef.current || isDropdownOpen) return;

      const text = getTextContent(editorRef.current);
      updateDisplay(text);
    }, 200);
  }, [getTextContent, updateDisplay, isDropdownOpen]);

  // Handle focus - remove chips, show plain text for editing
  const handleFocus = useCallback(() => {
    if (!editorRef.current) return;

    const text = getTextContent(editorRef.current);
    editorRef.current.textContent = text; // Plain text only
  }, [getTextContent]);

  // Handle output field selection (step 2)
  const handleOutputFieldSelect = useCallback((outputField) => {
    if (!editorRef.current) return;

    const text = getTextContent(editorRef.current);
    const cursorPos = cursorPositionRef.current;

    // Find the {{ before saved cursor position
    const textBeforeCursor = text.slice(0, cursorPos);
    const lastBraceIndex = textBeforeCursor.lastIndexOf('{{');

    if (lastBraceIndex !== -1) {
      const variableText = `{{ ${selectedNodeForVariable.nodeId}.${outputField.label} }}`;
      const newText = text.slice(0, lastBraceIndex) + variableText + text.slice(cursorPos);
      const newCursorPos = lastBraceIndex + variableText.length;

      // Set as plain text first so user can continue typing
      editorRef.current.textContent = newText;

      // Trigger onChange
      triggerOnChange();

      setIsDropdownOpen(false);
      setDropdownStep(1);
      setSelectedNodeForVariable(null);

      // Focus editor and place cursor after variable
      setTimeout(() => {
        editorRef.current?.focus();

        const selection = window.getSelection();
        const range = document.createRange();

        if (editorRef.current.firstChild) {
          const offset = Math.min(newCursorPos, editorRef.current.firstChild.textContent.length);
          range.setStart(editorRef.current.firstChild, offset);
          range.collapse(true);
          selection.removeAllRanges();
          selection.addRange(range);
        }
      }, 0);
    }
  }, [getTextContent, selectedNodeForVariable, triggerOnChange]);

  // Handle node selection (step 1)
  const handleNodeSelect = useCallback((node) => {
    setSelectedNodeForVariable(node);
    setDropdownStep(2);
  }, []);

  // Handle keyboard shortcuts
  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Escape' && isDropdownOpen) {
      e.preventDefault();
      setIsDropdownOpen(false);
      setDropdownStep(1);
      return;
    }
  }, [isDropdownOpen]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target) &&
        editorRef.current &&
        !editorRef.current.contains(event.target)
      ) {
        setIsDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Calculate min and max height based on rows
  const lineHeight = 1.5; // em units
  const fontSize = 0.875; // text-sm is 0.875rem (14px)
  const padding = 0.5 * 2; // py-2 is 0.5rem top and bottom
  const minHeight = minRows * lineHeight * fontSize + padding;
  const maxHeight = maxRows * lineHeight * fontSize + padding;

  return (
    <div className="relative nodrag">
      {/* ContentEditable field */}
      <div
        ref={editorRef}
        contentEditable
        onInput={handleInput}
        onFocus={handleFocus}
        onBlur={handleBlur}
        onKeyDown={handleKeyDown}
        className="nodrag nopan w-full overflow-y-auto px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm font-mono"
        style={{
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
          minHeight: `${minHeight}rem`,
          maxHeight: `${maxHeight}rem`,
          lineHeight: lineHeight
        }}
        suppressContentEditableWarning
        data-placeholder="Type {{ to insert variables..."
      />

      {/* Add placeholder styling */}
      <style jsx>{`
        [contenteditable][data-placeholder]:empty:before {
          content: attr(data-placeholder);
          color: #9ca3af;
          pointer-events: none;
        }
      `}</style>

      {/* Autocomplete Dropdown */}
      {isDropdownOpen && (
        <div
          ref={dropdownRef}
          className="absolute z-50 mt-1 w-64 bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto"
        >
          {dropdownStep === 1 ? (
            // Step 1: Select Node
            <div className="py-1">
              <div className="px-3 py-2 text-xs font-semibold text-gray-500 uppercase">
                Select Node
              </div>
              {nodes.length === 0 ? (
                <div className="px-3 py-2 text-sm text-gray-500">
                  No available variables
                </div>
              ) : (
                nodes.map((node) => (
                  <button
                    key={node.nodeId}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => handleNodeSelect(node)}
                    className="w-full px-3 py-2 text-left hover:bg-blue-50 flex items-center gap-2"
                  >
                    {node.nodeIcon && <node.nodeIcon size={16} className="text-gray-600" />}
                    <div>
                      <div className="text-sm font-medium">{node.nodeName}</div>
                      <div className="text-xs text-gray-500">{node.nodeLabel}</div>
                    </div>
                  </button>
                ))
              )}
            </div>
          ) : (
            // Step 2: Select Output Field
            <div className="py-1">
              <div className="px-3 py-2 text-xs font-semibold text-gray-500 uppercase flex items-center justify-between">
                <span>Select Output Field</span>
                <button
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => {
                    setDropdownStep(1);
                    setSelectedNodeForVariable(null);
                  }}
                  className="text-blue-600 hover:text-blue-800 text-xs"
                >
                  Back
                </button>
              </div>
              <div className="px-3 py-1 text-xs text-gray-600 bg-gray-50">
                {selectedNodeForVariable?.nodeName}
              </div>
              {selectedNodeForVariable?.outputFields.map((field) => (
                <button
                  key={field.label}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => handleOutputFieldSelect(field)}
                  className="w-full px-3 py-2 text-left hover:bg-blue-50"
                >
                  <div className="text-sm font-medium">{field.label}</div>
                  <div className="text-xs text-gray-500">{field.desc}</div>
                  <div className="text-xs text-gray-400 mt-0.5">type: {field.type}</div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default TextField;
