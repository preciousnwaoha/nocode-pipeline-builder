import { FileText } from 'lucide-react';

export const fileNodeConfig = {
  type: 'file',
  label: 'File',
  description: 'Read and process files',
  icon: FileText,

  style: {
    width: 220,
    height: 'auto',
  },

  fields: [
    {
      name: 'filePath',
      label: 'File Path',
      type: 'text',
      defaultValue: '',
      placeholder: '/path/to/file.txt',
    },
    {
      name: 'fileType',
      label: 'File Type',
      type: 'select',
      defaultValue: 'Text',
      options: ['Text', 'JSON', 'CSV', 'XML'],
    }
  ],

  handles: {
    targets: [],
    sources: [
      {
        id: 'content',
        label: '',
        position: 'right',
      }
    ]
  }
};
