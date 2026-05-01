import { FolderOpen } from 'lucide-react';

export const fileLoaderNodeConfig = {
  type: 'fileLoader',
  label: 'File Loader',
  description: 'Load a file into the workflow (scaffold — requires storage backend)',
  icon: FolderOpen,

  style: {
    width: 240,
    height: 'auto',
  },

  fields: [
    {
      type: 'segmented',
      name: 'sourceMode',
      label: 'Source',
      defaultValue: 'upload',
      options: ['Select / Upload File', 'File Name'],
      optionValues: ['upload', 'filename'],
    },
    {
      type: 'fileField',
      name: 'fileUpload',
      label: 'File',
      defaultValue: '',
      showWhen: { field: 'sourceMode', value: 'upload' },
    },
    {
      type: 'text',
      name: 'fileNameInput',
      label: 'File Name',
      defaultValue: '',
      desc: 'Enter a filename or use a variable (e.g. {{ node.filename }})',
      minRows: 1,
      maxRows: 4,
      showWhen: { field: 'sourceMode', value: 'filename' },
    },
    {
      type: 'switch',
      name: 'processAsText',
      label: 'Process as Text',
      defaultValue: false,
      desc: 'Extract text content from the file',
    },
  ],

  outputFields: [
    { label: 'file',           type: 'file',  desc: 'Raw file object' },
    { label: 'processed_text', type: 'text',  desc: 'Extracted text content' },
    { label: 'filename',       type: 'text',  desc: 'File name' },
  ],

  handles: {
    targets: [],
    sources: []
  }
};
