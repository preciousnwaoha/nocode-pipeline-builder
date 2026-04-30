import { Timer } from 'lucide-react';

export const waitNodeConfig = {
  type: 'wait',
  label: 'Wait',
  description: 'Pause execution for specified duration',
  icon: Timer,

  style: {
    width: 200,
    height: 'auto',
  },

  fields: [
    {
      type: 'integer',
      name: 'duration',
      label: 'Wait Time',
      defaultValue: 1,
      desc: 'Duration to wait',
    },
    {
      type: 'dropdown',
      name: 'unit',
      label: 'Time Unit',
      defaultValue: 'seconds',
      desc: 'Unit of time',
      options: ['seconds', 'minutes', 'hours'],
    }
  ],

  outputFields: [
    {
      label: 'done',
      type: 'text',
      desc: 'Wait completion signal',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
