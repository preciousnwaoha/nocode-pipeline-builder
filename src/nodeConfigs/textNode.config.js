// src/nodeConfig/textNode.config.js
import { Type } from 'lucide-react';

export const textNodeConfig = {
  type: 'text',
  label: 'Text',
  description: 'Text input with variable support',
  icon: Type,

  style: {
    width: 250,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'text',
      label: 'Text',
      defaultValue: '',
      desc: 'Enter text with variables',
    }
  ],

  outputFields: [
    {
      label: 'text',
      type: 'text',
      desc: 'Text output',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
