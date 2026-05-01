import { Globe } from 'lucide-react';

export const apiNodeConfig = {
  type: 'api',
  label: 'API',
  description: 'Make an HTTP request to any URL',
  icon: Globe,

  style: {
    width: 320,
    height: 'auto',
  },

  fields: [
    {
      type: 'dropdown',
      name: 'method',
      label: 'Method',
      defaultValue: 'GET',
      options: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
    },
    {
      type: 'text',
      name: 'url',
      label: 'URL',
      defaultValue: '',
      desc: 'Request URL (supports variables)',
      minRows: 1,
      maxRows: 2,
    },
    // apiTabs renders without a label row (hideLabel: true)
    {
      type: 'apiTabs',
      name: 'requestConfig',
      label: '',
      defaultValue: '',
      hideLabel: true,
    },
  ],

  outputFields: [
    {
      label: 'response',
      type: 'text',
      desc: 'Response body (JSON pretty-printed if applicable)',
    },
    {
      label: 'status_code',
      type: 'text',
      desc: 'HTTP status code (e.g. "200")',
    },
  ],

  handles: {
    targets: [],
    sources: [],
  },
};
