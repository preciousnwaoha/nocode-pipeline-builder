import { Globe } from 'lucide-react';

export const urlScraperNodeConfig = {
  type: 'urlScraper',
  label: 'URL Scraper',
  description: 'Fetch and extract text from a web page',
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
      desc: 'Page to scrape (supports variables)',
      minRows: 1,
      maxRows: 4,
    },
    {
      type: 'switch',
      name: 'scrapeSubpages',
      label: 'Scrape Subpages',
      defaultValue: false,
      desc: 'Follow and scrape linked pages (not yet implemented)',
    },
    {
      type: 'switch',
      name: 'useProxy',
      label: 'Use Proxy',
      defaultValue: false,
      desc: 'Route through proxy (not yet implemented)',
    },
    {
      type: 'integer',
      name: 'maxPages',
      label: 'Max Pages',
      defaultValue: 1,
      desc: 'Page limit (1–20)',
    }
  ],

  outputFields: [
    { label: 'text',  type: 'text', desc: 'Extracted page text' },
    { label: 'pages', type: 'text', desc: 'Scraped URL(s)' },
  ],

  handles: {
    targets: [],
    sources: []
  }
};
