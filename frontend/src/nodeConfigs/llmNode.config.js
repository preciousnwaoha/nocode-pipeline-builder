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
      defaultValue: 'gpt-4o',
      desc: 'LLM model to use',
      options: ['gpt-4o', 'gpt-4o-mini', 'gpt-4.1', 'gpt-4.1-mini', 'claude-opus-4-7', 'claude-sonnet-4-6', 'claude-haiku-4-5'],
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
