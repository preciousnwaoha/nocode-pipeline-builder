import { Clock } from 'lucide-react';

export const timeNodeConfig = {
  type: 'time',
  label: 'Time',
  description: 'Get current time or format a manual date/time',
  icon: Clock,

  style: {
    width: 220,
    height: 'auto',
  },

  fields: [
    {
      type: 'segmented',
      name: 'mode',
      label: 'Mode',
      defaultValue: 'now',
      options: ['now()', 'Manual'],
      optionValues: ['now', 'manual'],
    },
    {
      type: 'datetime',
      name: 'manualTime',
      label: 'Manual Time',
      defaultValue: '',
      desc: 'Date/time to use when mode is "manual"',
      showWhen: { field: 'mode', value: 'manual' },
    },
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
      defaultValue: 'ISO',
      desc: 'Date/time output format',
      options: ['MM/DD/YYYY', 'DD/MM/YYYY', 'YYYY-MM-DD', 'timestamp', 'ISO', 'human'],
    }
  ],

  outputFields: [
    {
      label: 'now',
      type: 'text',
      desc: 'Formatted time string',
    }
  ],

  handles: {
    targets: [],
    sources: []
  }
};
