// src/utils/variableExtractor.js
/**
 * Extracts variables from text in {{ node_id.output_field }} format
 *
 * @param {string} text - The text to extract variables from
 * @returns {Array<{nodeId: string, outputField: string, fullReference: string}>} - Array of unique variable references
 *
 * @example
 * extractVariables("Hello {{ input_0.text }}")
 * // [{ nodeId: "input_0", outputField: "text", fullReference: "input_0.text" }]
 *
 * extractVariables("{{ llm_1.response }} and {{ input_0.text }}")
 * // [{ nodeId: "input_0", outputField: "text", ... }, { nodeId: "llm_1", outputField: "response", ... }]
 */
export function extractVariables(text) {
  if (!text || typeof text !== 'string') return [];

  // Regex: {{ followed by node_id.output_field pattern
  // node_id format: type_number (e.g., input_0, llm_2)
  // output_field: valid identifier
  const variableRegex = /\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}/g;
  const matches = new Map(); // Use Map to deduplicate by full reference
  let match;

  while ((match = variableRegex.exec(text)) !== null) {
    const nodeId = match[1];
    const outputField = match[2];
    const fullReference = `${nodeId}.${outputField}`;

    if (!matches.has(fullReference)) {
      matches.set(fullReference, {
        nodeId,
        outputField,
        fullReference
      });
    }
  }

  // Sort by nodeId, then by outputField
  return Array.from(matches.values()).sort((a, b) => {
    if (a.nodeId === b.nodeId) {
      return a.outputField.localeCompare(b.outputField);
    }
    return a.nodeId.localeCompare(b.nodeId);
  });
}

/**
 * Validates if a variable reference is correctly formatted
 * @param {string} text - The variable reference (without {{ }})
 * @returns {boolean} - True if valid
 *
 * @example
 * isValidVariableFormat("input_0.text") // true
 * isValidVariableFormat("invalid") // false
 */
export function isValidVariableFormat(text) {
  if (!text) return false;
  const validFormat = /^[a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*$/;
  return validFormat.test(text);
}

/**
 * Removes all variables from a specific source node from the text
 * @param {string} text - The text containing variables
 * @param {string} sourceNodeId - The node ID to remove variables from
 * @returns {string} - Text with source node variables removed
 *
 * @example
 * removeVariablesFromSource("Hello {{ input_0.text }} {{ llm_1.response }}", "input_0")
 * // "Hello  {{ llm_1.response }}"
 */
export function removeVariablesFromSource(text, sourceNodeId) {
  if (!text || !sourceNodeId) return text;

  // Create regex that matches {{ sourceNodeId.anything }}
  const sourceRegex = new RegExp(`\\{\\{\\s*${sourceNodeId}\\.[a-zA-Z_][a-zA-Z0-9_]*\\s*\\}\\}`, 'g');
  return text.replace(sourceRegex, '').trim();
}

