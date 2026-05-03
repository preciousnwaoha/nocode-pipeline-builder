// frontend/src/nodeConfigs/index.js
import { inputNodeConfig }          from './inputNode.config';
import { outputNodeConfig }         from './outputNode.config';
import { llmNodeConfig }            from './llmNode.config';
import { textNodeConfig }           from './textNode.config';
import { webSearchNodeConfig }      from './webSearchNode.config';
import { apiNodeConfig }            from './apiNode.config';
import { timeNodeConfig }           from './timeNode.config';
import { waitNodeConfig }           from './waitNode.config';
import { youtubeTranscriptNodeConfig } from './youtubeTranscriptNode.config';
import { fileLoaderNodeConfig }     from './fileLoaderNode.config';
import { urlScraperNodeConfig }     from './urlScraperNode.config';
import { codeExecutionNodeConfig }  from './codeExecutionNode.config';
import { workflowNodeConfig }       from './workflowNode.config';
import { textSplitterNodeConfig }   from './textSplitterNode.config';
import { vectorUpsertNodeConfig }   from './vectorUpsertNode.config';
import { vectorRetrieveNodeConfig } from './vectorRetrieveNode.config';

/**
 * Central registry of all node configurations.
 * Maps node type → config object.
 */
export const nodeConfigs = {
  // Core I/O
  input:              inputNodeConfig,
  output:             outputNodeConfig,

  // AI / LLM
  llm:                llmNodeConfig,

  // Data / text
  text:               textNodeConfig,
  fileLoader:         fileLoaderNodeConfig,

  // Web
  webSearch:          webSearchNodeConfig,
  urlScraper:         urlScraperNodeConfig,
  api:                apiNodeConfig,
  youtubeTranscript:  youtubeTranscriptNodeConfig,

  // Knowledge / RAG
  textSplitter:       textSplitterNodeConfig,
  vectorUpsert:       vectorUpsertNodeConfig,
  vectorRetrieve:     vectorRetrieveNodeConfig,

  // Utilities
  time:               timeNodeConfig,
  wait:               waitNodeConfig,

  // Advanced / scaffolds
  codeExecution:      codeExecutionNodeConfig,
  workflow:           workflowNodeConfig,
};

export const getNodeConfig = (type) => nodeConfigs[type] || null;
export const getNodeTypes  = ()     => Object.keys(nodeConfigs);
