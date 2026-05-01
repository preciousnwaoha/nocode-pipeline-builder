import { Search } from 'lucide-react';

export const webSearchNodeConfig = {
  type: 'webSearch',
  label: 'Web Search',
  description: 'Search the web and return formatted results',
  icon: Search,

  style: {
    width: 260,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'query',
      label: 'Search Query',
      defaultValue: '',
      desc: 'Search terms (supports variables)',
    },
    {
      type: 'dropdown',
      name: 'provider',
      label: 'Provider',
      defaultValue: 'exa',
      desc: 'Search provider',
      options: ['exa', 'tavily', 'brave'],
    },
    {
      type: 'integer',
      name: 'maxResults',
      label: 'Max Results',
      defaultValue: 5,
      desc: 'Results to return (1–20)',
    },

    // ── Exa options ───────────────────────────────────────────────────────────
    {
      type: 'dropdown',
      name: 'searchType',
      label: 'Search Type',
      defaultValue: 'auto',
      desc: 'auto is best for most queries; deep/deep-reasoning for research (slower)',
      options: ['auto', 'neural', 'fast', 'instant', 'deep-lite', 'deep', 'deep-reasoning'],
      showWhen: { field: 'provider', value: 'exa' },
    },
    {
      type: 'dropdown',
      name: 'category',
      label: 'Category',
      defaultValue: 'general',
      desc: 'Restrict results to a content type; "general" applies no filter',
      options: ['general', 'company', 'people', 'research paper', 'news', 'personal site', 'financial report'],
      showWhen: { field: 'provider', value: 'exa' },
    },

    // ── Tavily options ────────────────────────────────────────────────────────
    {
      type: 'dropdown',
      name: 'searchDepth',
      label: 'Search Depth',
      defaultValue: 'basic',
      desc: '"advanced" returns higher-quality ranking at the cost of latency',
      options: ['basic', 'advanced'],
      showWhen: { field: 'provider', value: 'tavily' },
    },
    {
      type: 'dropdown',
      name: 'topic',
      label: 'Topic',
      defaultValue: 'general',
      desc: 'Optimise result ranking for a specific domain',
      options: ['general', 'news', 'finance'],
      showWhen: { field: 'provider', value: 'tavily' },
    },

    // ── Brave options ─────────────────────────────────────────────────────────
    {
      type: 'dropdown',
      name: 'freshness',
      label: 'Freshness',
      defaultValue: '',
      desc: 'Limit results by publication date (empty = any time)',
      options: ['', 'pd', 'pw', 'pm', 'py'],
      showWhen: { field: 'provider', value: 'brave' },
    },
    {
      type: 'text',
      name: 'country',
      label: 'Country',
      defaultValue: '',
      desc: 'ISO 3166-1 alpha-2 country code to bias results (e.g. US, GB)',
      minRows: 1,
      maxRows: 1,
      showWhen: { field: 'provider', value: 'brave' },
    },
  ],

  outputFields: [
    {
      label: 'results',
      type: 'text',
      desc: 'Formatted search results (numbered list)',
    },
    {
      label: 'result_snippets',
      type: 'list',
      desc: 'List of result snippets',
    },
    {
      label: 'result_urls',
      type: 'list',
      desc: 'List of result URLs',
    },
  ],

  handles: {
    targets: [],
    sources: [],
  },
};
