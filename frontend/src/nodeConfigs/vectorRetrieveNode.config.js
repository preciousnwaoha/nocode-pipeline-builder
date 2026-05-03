import { SearchCode } from 'lucide-react';

export const vectorRetrieveNodeConfig = {
  type: 'vectorRetrieve',
  label: 'Vector Retrieve',
  description: 'Search a Knowledge Base by semantic similarity',
  icon: SearchCode,

  style: { width: 240, height: 'auto' },

  fields: [
    {
      type: 'text',
      name: 'query',
      label: 'Query',
      defaultValue: '',
      desc: 'Search query (supports variables)',
    },
    {
      type: 'kbPicker',
      name: 'knowledge_base_id',
      label: 'Knowledge Base',
      defaultValue: '',
      desc: 'Knowledge Base to search',
    },
    {
      type: 'integer',
      name: 'top_k',
      label: 'Top K',
      defaultValue: 5,
      desc: 'Results to return',
      halfWidth: true,
    },
    {
      type: 'float',
      name: 'score_threshold',
      label: 'Min Score',
      defaultValue: '',
      min: 0,
      max: 1,
      step: 0.05,
      desc: 'Minimum similarity 0–1 (optional)',
      halfWidth: true,
    },
  ],

  outputFields: [
    { label: 'results',         type: 'list',   desc: 'Retrieved chunk texts' },
    { label: 'result_scores',   type: 'list',   desc: 'Similarity scores' },
    { label: 'result_metadata', type: 'list',   desc: 'Chunk metadata' },
    { label: 'context',         type: 'text',   desc: 'Chunks joined for LLM prompt' },
  ],

  handles: { targets: [], sources: [] },
};
