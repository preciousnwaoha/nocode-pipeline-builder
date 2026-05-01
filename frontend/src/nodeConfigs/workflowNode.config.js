import { GitBranch } from 'lucide-react';

export const workflowNodeConfig = {
  type: 'workflow',
  label: 'Workflow',
  // Note: requires saved workflow storage before this node can execute.
  // See backend/docs/node-contracts.md for the persistence roadmap.
  description: 'Run a saved workflow as a sub-workflow (requires persistence layer)',
  icon: GitBranch,

  style: {
    width: 240,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'workflowId',
      label: 'Workflow ID',
      defaultValue: '',
      desc: 'ID of the saved workflow to run',
    }
  ],

  outputFields: [
    { label: 'output', type: 'text', desc: 'Final output of the sub-workflow' },
  ],

  handles: {
    targets: [],
    sources: []
  }
};
