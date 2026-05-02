import { GitBranch } from 'lucide-react';

export const workflowNodeConfig = {
  type: 'workflow',
  label: 'Workflow',
  description: 'Run a saved workflow as a sub-workflow',
  icon: GitBranch,

  style: {
    width: 260,
    height: 'auto',
  },

  fields: [
    {
      type: 'workflowPicker',
      name: 'workflowId',
      label: 'Workflow',
      defaultValue: '',
      desc: 'Select a saved workflow to run',
    },
  ],

  outputFields: [
    { label: 'output', type: 'text', desc: 'Final output of the sub-workflow' },
  ],

  handles: {
    targets: [],
    sources: []
  }
};
