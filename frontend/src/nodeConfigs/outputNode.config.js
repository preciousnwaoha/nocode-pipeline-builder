// frontend/src/nodeConfigs/outputNode.config.ts
import { Upload } from 'lucide-react';

export const outputNodeConfig = {
  type: 'output',
  label: 'Output',
  description: 'Define output results from the pipeline',
  icon: Upload,

  style: {
    width: 200,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'outputValue',
      label: 'Value',
      defaultValue: '',
      desc: 'Output value (supports variables)',
    },
    {
      type: 'dropdown',
      name: 'outputType',
      label: 'Type',
      defaultValue: 'Text',
      desc: 'Output display type',
      options: ['Text', 'Image', 'File'],
    }
  ],

  // Output node has no output fields (it's a terminal node)
  outputFields: [],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: []
  }
};
