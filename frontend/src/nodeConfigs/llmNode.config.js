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
      type: 'dropdown',
      name: 'provider',
      label: 'Provider',
      defaultValue: 'openai',
      desc: 'LLM provider',
      options: ['openai', 'anthropic', 'gemini', 'openrouter'],
    },
    {
      type: 'dropdown',
      name: 'model',
      label: 'Model',
      defaultValue: 'gpt-4o',
      desc: 'Model — filtered by provider',
      dependsOnField: 'provider',
      optionsByDependency: {
        openai:      ['gpt-4o', 'gpt-4o-mini', 'gpt-4.1', 'gpt-4.1-mini'],
        anthropic:   ['claude-opus-4-7', 'claude-sonnet-4-6', 'claude-haiku-4-5'],
        gemini:      ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash'],
        openrouter:  ['or/claude-3.5-sonnet', 'or/gemini-2.0-flash', 'or/llama-3.3-70b', 'or/deepseek-r1', 'or/mistral-small'],
      },
    },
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
      type: 'float',
      name: 'temperature',
      label: 'Temperature',
      defaultValue: 0.7,
      min: 0,
      max: 2,
      step: 0.1,
      desc: 'Randomness 0–2',
      halfWidth: true,
    },
    {
      type: 'integer',
      name: 'maxTokens',
      label: 'Max Tokens',
      defaultValue: 1024,
      desc: 'Output token limit',
      halfWidth: true,
    },
    {
      type: 'switch',
      name: 'stream',
      label: 'Stream response',
      defaultValue: true,
      desc: 'Stream tokens as they arrive',
    },
  ],

  outputFields: [
    {
      label: 'response',
      type: 'text',
      desc: 'LLM response text',
    },
    {
      label: 'usage_input_tokens',
      type: 'number',
      desc: 'Tokens sent to model',
    },
    {
      label: 'usage_output_tokens',
      type: 'number',
      desc: 'Tokens generated',
    },
    {
      label: 'cost_estimate',
      type: 'number',
      desc: 'USD cost estimate',
    },
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
