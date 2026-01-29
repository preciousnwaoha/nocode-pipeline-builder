import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import { useStore } from '../../store';
import { extractVariables } from '../../utils/variableExtractor';

/**
 * IntegerInput component with variable support
 * Features:
 * - Allows typing numbers directly OR selecting integer-type variables
 * - Type filtering: only shows integer output fields in autocomplete
 * - Shows error if non-integer variable is present
 */
const IntegerInput = ({ value = '', onChange, currentNodeId, fieldConfig }) => {
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [dropdownPosition, setDropdownPosition] = useState({ top: 0, left: 0 });

  const inputRef = useRef(null);
  const dropdownRef = useRef(null);

  const getAvailableVariables = useStore(state => state.getAvailableVariables);
  // Subscribe to nodes to trigger re-render when any node changes
  // This ensures availableVariables updates when source node output fields change
  const nodes = useStore(state => state.nodes);

  // Get available INTEGER variables only (with cycle detection + type filtering)
  // Recalculate when nodes change (e.g., source node output fields update)
  const availableVariables = useMemo(
    () => getAvailableVariables(currentNodeId, 'integer'),
    [getAvailableVariables, currentNodeId, nodes]
  );

  // Check if current value has variables and validate types
  const variables = extractVariables(String(value));
  const hasInvalidVariable = variables.some(v => {
    const matchingVar = availableVariables.find(
      av => av.nodeId === v.nodeId && av.outputField === v.outputField
    );
    return !matchingVar; // If not in integer variables list, it's invalid
  });

  // Handle input changes
  const handleInput = useCallback((e) => {
    const text = e.target.value;
    onChange(text);

    // Check if user is typing {{
    if (text.endsWith('{{')) {
      // Open dropdown
      const rect = inputRef.current.getBoundingClientRect();

      setDropdownPosition({
        top: rect.bottom + window.scrollY + 5,
        left: rect.left + window.scrollX
      });
      setIsDropdownOpen(true);
    }
  }, [onChange]);

  // Handle variable selection
  const handleVariableSelect = (variable) => {
    const variableText = `{{ ${variable.nodeId}.${variable.outputField} }}`;

    // Replace the {{ with the full variable
    const currentText = String(value);
    const newText = currentText.slice(0, -2) + variableText;
    onChange(newText);

    // Close dropdown
    setIsDropdownOpen(false);

    // Focus input
    setTimeout(() => {
      if (inputRef.current) {
        inputRef.current.focus();
      }
    }, 0);
  };

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target) &&
        !inputRef.current.contains(event.target)
      ) {
        setIsDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Handle escape key
  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      setIsDropdownOpen(false);
    }
  };

  return (
    <div className="relative w-full nodrag">
      {/* Input */}
      <input
        ref={inputRef}
        type="text"
        value={value}
        onChange={handleInput}
        onKeyDown={handleKeyDown}
        className={`nodrag nopan w-full px-3 py-2 border rounded-md focus:outline-none focus:ring-2 text-sm ${
          hasInvalidVariable
            ? 'border-red-500 focus:ring-red-500 bg-red-50'
            : 'border-gray-300 focus:ring-blue-500'
        }`}
        placeholder="Enter number or {{ for variable"
      />

      {hasInvalidVariable && (
        <div className="mt-1 text-xs text-red-600">
          ⚠️ Invalid variable type (must be integer)
        </div>
      )}

      {/* Autocomplete Dropdown */}
      {isDropdownOpen && (
        <div
          ref={dropdownRef}
          className="absolute z-50 mt-1 w-64 bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto"
        >
          <div className="py-1">
            <div className="px-3 py-2 text-xs font-semibold text-gray-500 uppercase">
              Select Integer Variable
            </div>
            {availableVariables.length === 0 ? (
              <div className="px-3 py-2 text-sm text-gray-500">
                No integer variables available
              </div>
            ) : (
              availableVariables.map((variable) => (
                <button
                  key={`${variable.nodeId}.${variable.outputField}`}
                  onClick={() => handleVariableSelect(variable)}
                  className="w-full px-3 py-2 text-left hover:bg-blue-50 flex items-center gap-2"
                >
                  {variable.nodeIcon && <variable.nodeIcon size={16} className="text-gray-600" />}
                  <div className="flex-1">
                    <div className="text-sm font-medium">
                      {variable.nodeId}.{variable.outputField}
                    </div>
                    <div className="text-xs text-gray-500">{variable.nodeLabel}</div>
                  </div>
                  <div className="text-xs text-blue-600 font-mono">integer</div>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default IntegerInput;
