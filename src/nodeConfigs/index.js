// Import all node configurations
import { inputNodeConfig } from './inputNode.config';
import { outputNodeConfig } from './outputNode.config';
import { llmNodeConfig } from './llmNode.config';
import { textNodeConfig } from './textNode.config';
import { fileNodeConfig } from './fileNode.config';
import { webSearchNodeConfig } from './webSearchNode.config';
import { apiNodeConfig } from './apiNode.config';
import { timeNodeConfig } from './timeNode.config';
import { waitNodeConfig } from './waitNode.config';
import { youtubeTranscriptNodeConfig } from './youtubeTranscriptNode.config';

/**
 * Central registry of all node configurations
 * Maps node type to its configuration object
 */
export const nodeConfigs = {
  // Core nodes
  input: inputNodeConfig,
  output: outputNodeConfig,
  llm: llmNodeConfig,
  text: textNodeConfig,

  // Additional nodes
  file: fileNodeConfig,
  webSearch: webSearchNodeConfig,
  api: apiNodeConfig,
  time: timeNodeConfig,
  wait: waitNodeConfig,
  youtubeTranscript: youtubeTranscriptNodeConfig,
};

/**
 * Get configuration for a specific node type
 * @param {string} type - The node type
 * @returns {object} The node configuration
 */
export const getNodeConfig = (type) => {
  return nodeConfigs[type] || null;
};

/**
 * Get all available node types
 * @returns {string[]} Array of node type identifiers
 */
export const getNodeTypes = () => {
  return Object.keys(nodeConfigs);
};
