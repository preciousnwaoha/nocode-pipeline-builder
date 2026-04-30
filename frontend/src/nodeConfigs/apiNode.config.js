import { Globe } from 'lucide-react';

export const apiNodeConfig = {
  type: 'api',
  label: 'API',
  description: 'Make HTTP requests to external APIs',
  icon: Globe,

  style: {
    width: 240,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'url',
      label: 'URL',
      defaultValue: '',
      desc: 'API endpoint URL (supports variables)',
    },
    {
      type: 'dropdown',
      name: 'method',
      label: 'Method',
      defaultValue: 'GET',
      desc: 'HTTP method',
      options: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
    },
    {
      type: 'text',
      name: 'body',
      label: 'Body',
      defaultValue: '',
      desc: 'Request body (JSON, supports variables)',
    },
    {
      type: 'text',
      name: 'headers',
      label: 'Headers',
      defaultValue: '',
      desc: 'Request headers (JSON, supports variables)',
    }
  ],

  outputFields: [
    {
      label: 'response',
      type: 'text',
      desc: 'API response',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
