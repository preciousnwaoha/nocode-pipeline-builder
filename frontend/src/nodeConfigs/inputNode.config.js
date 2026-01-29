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

  // Output fields with conditional visibility based on inputType dropdown
  outputFields: [
    {
      label: 'text',
      type: 'text',
      desc: 'Input text content',
      for: 'Text Field',
    },
    {
      label: 'file',
      type: 'file',
      desc: 'Uploaded file',
      for: 'File',
    },
    {
      label: 'parsed_text',
      type: 'text',
      desc: 'Parsed file content',
      for: 'File',
    },
    {
      label: 'file_name',
      type: 'text',
      desc: 'File name',
      for: 'File',
    },
  ],

  handles: {
    targets: [],
    sources: [] // Dynamic based on outputFields
  }
};
