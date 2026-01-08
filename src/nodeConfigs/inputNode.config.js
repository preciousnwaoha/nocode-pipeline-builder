// src/nodeConfig/inputNode.config.js
import { Download } from 'lucide-react';

export const inputNodeConfig = {
  type: 'input',
  label: 'Input',
  description: 'Define input parameters for the pipeline',
  icon: Download,

  style: {
    width: 200,
    height: 'auto',
  },

  fields: [
    {
      type: 'dropdown',
      name: 'inputType',
      label: 'Type',
      defaultValue: 'Text Field',
      desc: 'Select input type',
      options: ['Text Field', 'File'],
    }
  ],

  // Output fields are dynamic based on inputType (handled in store.getNodeOutputFields)
  outputFields: [
    {
      label: 'text',
      type: 'text',
      desc: 'Input text content',
    }
  ],

  handles: {
    targets: [],
    sources: [] // Dynamic based on outputFields
  }
};
