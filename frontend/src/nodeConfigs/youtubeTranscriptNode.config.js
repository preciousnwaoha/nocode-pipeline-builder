import { Youtube } from 'lucide-react';

export const youtubeTranscriptNodeConfig = {
  type: 'youtubeTranscript',
  label: 'YouTube Transcript',
  description: 'Extract transcript from YouTube video',
  icon: Youtube,

  style: {
    width: 260,
    height: 'auto',
  },

  fields: [
    {
      type: 'text',
      name: 'url',
      label: 'URL',
      defaultValue: '',
      desc: 'YouTube video URL',
    }
  ],

  outputFields: [
    {
      label: 'transcript',
      type: 'text',
      desc: 'Video transcript text',
    }
  ],

  handles: {
    targets: [],
    sources: []
  }
};
