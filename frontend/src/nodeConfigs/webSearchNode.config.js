import { Search } from 'lucide-react';

export const webSearchNodeConfig = {
  type: 'webSearch',
  label: 'Web Search',
  description: 'Search the web using Google',
  icon: Search,

  style: {
    width: 240,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'query',
      label: 'Search Query',
      defaultValue: '',
      desc: 'Enter search terms (supports variables)',
    },
    {
      type: 'integer',
      name: 'maxResults',
      label: 'Max Results',
      defaultValue: 10,
      desc: 'Maximum number of results (1-100)',
    }
  ],

  outputFields: [
    {
      label: 'snippets',
      type: 'text[]',
      desc: 'Search result snippets',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
