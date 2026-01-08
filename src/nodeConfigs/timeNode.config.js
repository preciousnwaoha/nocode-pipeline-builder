import { Clock } from 'lucide-react';

export const timeNodeConfig = {
  type: 'time',
  label: 'Time',
  description: 'Get current time in specified format',
  icon: Clock,

  style: {
    width: 220,
    height: 'auto',
  },

  fields: [
    {
      type: 'dropdown',
      name: 'timezone',
      label: 'Timezone',
      defaultValue: 'UTC',
      desc: 'Select timezone',
      options: ['UTC', 'EST', 'PST', 'CST', 'MST', 'GMT', 'CET', 'JST', 'IST'],
    },
    {
      type: 'dropdown',
      name: 'format',
      label: 'Output Format',
      defaultValue: 'MM/DD/YYYY',
      desc: 'Date/time format',
      options: ['MM/DD/YYYY', 'DD/MM/YYYY', 'YYYY-MM-DD', 'timestamp', 'ISO', 'human'],
    }
  ],

  outputFields: [
    {
      label: 'processed_time',
      type: 'text',
      desc: 'Formatted time output',
    }
  ],

  handles: {
    targets: [], // Dynamic based on variables used
    sources: [] // Dynamic based on outputFields
  }
};
