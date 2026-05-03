import { Scissors } from 'lucide-react';

export const textSplitterNodeConfig = {
  type: 'textSplitter',
  label: 'Text Splitter',
  description: 'Split text into overlapping chunks for RAG ingestion',
  icon: Scissors,

  style: { width: 240, height: 'auto' },

  fields: [
    {
      type: 'text',
      name: 'text',
      label: 'Text',
      defaultValue: '',
      desc: 'Text to split (supports variables)',
    },
    {
      type: 'integer',
      name: 'chunk_size',
      label: 'Chunk Size',
      defaultValue: 512,
      desc: 'Characters per chunk',
      halfWidth: true,
    },
    {
      type: 'integer',
      name: 'chunk_overlap',
      label: 'Overlap',
      defaultValue: 50,
      desc: 'Overlap between chunks',
      halfWidth: true,
    },
  ],

  outputFields: [
    { label: 'chunks',      type: 'list',   desc: 'Array of text chunks' },
    { label: 'chunk_count', type: 'number', desc: 'Number of chunks produced' },
  ],

  handles: { targets: [], sources: [] },
};
