import { DatabaseZap } from 'lucide-react';

export const vectorUpsertNodeConfig = {
  type: 'vectorUpsert',
  label: 'Vector Upsert',
  description: 'Embed and store text chunks in a Knowledge Base',
  icon: DatabaseZap,

  style: { width: 240, height: 'auto' },

  fields: [
    {
      type: 'text',
      name: 'chunks',
      label: 'Chunks',
      defaultValue: '',
      desc: 'List of text chunks to embed and store (from Text Splitter)',
    },
    {
      type: 'kbPicker',
      name: 'knowledge_base_id',
      label: 'Knowledge Base',
      defaultValue: '',
      desc: 'Target Knowledge Base',
    },
    {
      type: 'text',
      name: 'doc_id',
      label: 'Document ID',
      defaultValue: '',
      desc: 'Source document identifier (optional — auto-generated if blank)',
    },
    {
      type: 'text',
      name: 'metadata',
      label: 'Metadata (JSON)',
      defaultValue: '',
      desc: 'Optional JSON key-value pairs attached to every chunk',
    },
  ],

  outputFields: [
    { label: 'upserted_count', type: 'number', desc: 'Number of chunks stored' },
    { label: 'doc_id',         type: 'text',   desc: 'Document ID used' },
  ],

  handles: { targets: [], sources: [] },
};
