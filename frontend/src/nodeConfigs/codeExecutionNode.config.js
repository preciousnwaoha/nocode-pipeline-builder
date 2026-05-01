import { Terminal } from 'lucide-react';

export const codeExecutionNodeConfig = {
  type: 'codeExecution',
  label: 'Code Execution',
  // Note: execution is disabled — a sandbox worker is required before this node can run.
  // See backend/docs/node-contracts.md for safety requirements.
  description: 'Run code in a sandbox (requires sandbox worker — not yet enabled)',
  icon: Terminal,

  style: {
    width: 260,
    height: 'auto',
  },

  fields: [
    {
      type: 'dropdown',
      name: 'language',
      label: 'Language',
      defaultValue: 'python',
      desc: 'Programming language',
      options: ['python', 'javascript', 'bash'],
    },
    {
      type: 'text',
      name: 'code',
      label: 'Code',
      defaultValue: '',
      desc: 'Code to execute (supports variables)',
    },
    {
      type: 'text',
      name: 'input',
      label: 'Stdin',
      defaultValue: '',
      desc: 'Standard input (optional, supports variables)',
    }
  ],

  outputFields: [
    { label: 'stdout',    type: 'text', desc: 'Standard output' },
    { label: 'stderr',    type: 'text', desc: 'Standard error' },
    { label: 'result',    type: 'text', desc: 'Return value' },
    { label: 'exit_code', type: 'text', desc: 'Process exit code' },
  ],

  handles: {
    targets: [],
    sources: []
  }
};
