// frontend/src/nodeConfigs/llmNode.config.js
import { Sparkles } from 'lucide-react';

export const llmNodeConfig = {
  type: 'llm',
  label: 'LLM',
  description: 'Large Language Model processing',
  icon: Sparkles,

  style: {
    width: 240,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'system',
      label: 'System Prompt',
      defaultValue: '',
      desc: 'System instructions for the LLM',
    },
    {
      type: 'text',
      name: 'prompt',
      label: 'Prompt',
      defaultValue: '',
      desc: 'User prompt (supports variables)',
    },
    {
      type: 'dropdown',
      name: 'model',
      label: 'Model',
      defaultValue: 'gpt-4',
      desc: 'LLM model to use',
      options: ['gpt-4', 'gpt-3.5-turbo', 'claude-3', 'claude-2'],
    }
  ],

  outputFields: [
    {
      label: 'response',
      type: 'text',
      desc: 'LLM response',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
