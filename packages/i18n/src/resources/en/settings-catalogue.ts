export const catalogue = {
  appearance: {
    title: 'Appearance',
    items: [
      { label: 'Theme', options: ['System', 'Light', 'Dark'], detail: null },
      {
        label: 'Accent',
        options: ['Orange', 'Blue', 'Purple', 'Green'],
        detail: null,
      },
      { label: 'Density', options: ['Comfortable', 'Compact'], detail: null },
      {
        label: 'Home background',
        options: ['Image', 'Solid color'],
        detail: null,
      },
      {
        label: 'Panel transparency',
        options: ['Standard', 'Reduced'],
        detail: null,
      },
    ],
  },
  notifications: {
    title: 'Notifications',
    items: [
      {
        label: 'Reminders',
        options: ['In app', 'Email', 'Both'],
        detail: null,
      },
      {
        label: 'Upcoming events',
        options: ['5 minutes before', '15 minutes before', '1 hour before'],
        detail: null,
      },
      {
        label: 'Digest',
        options: ['Every morning', 'Every week', 'Never'],
        detail: null,
      },
      {
        label: 'Shared updates',
        options: ['All', 'Mentions only', 'None'],
        detail: null,
      },
      {
        label: 'Do not disturb',
        options: ['Off', 'At night', 'At weekends'],
        detail: null,
      },
      { label: 'Sounds', options: ['On', 'Off'], detail: null },
    ],
  },
  accessibility: {
    title: 'Accessibility',
    items: [
      {
        label: 'Text size',
        options: ['Default', 'Large', 'Extra large'],
        detail: null,
      },
      { label: 'Contrast', options: ['Default', 'High'], detail: null },
      {
        label: 'Reduce motion',
        options: ['System', 'On', 'Off'],
        detail: null,
      },
      { label: 'Captions', options: ['On', 'Off'], detail: null },
      {
        label: 'Focus indicator',
        options: ['Standard', 'Strong'],
        detail: null,
      },
    ],
  },
  personalization: {
    title: 'Personalization',
    items: [
      {
        label: 'How to address you',
        options: ['First name', 'Alias'],
        detail: null,
      },
      {
        label: 'Response style',
        options: ['Direct', 'Friendly', 'Formal'],
        detail: null,
      },
      {
        label: 'Detail level',
        options: ['Concise', 'Balanced', 'Detailed'],
        detail: null,
      },
      {
        label: 'Home suggestions',
        options: ['Always', 'On request', 'Never'],
        detail: null,
      },
      {
        label: 'World context',
        options: ['Current world only', 'Selected worlds'],
        detail: null,
      },
    ],
  },
  voice: {
    title: 'Voice and media',
    items: [
      {
        label: 'Voice language',
        options: ['Automatic', 'Italian', 'English'],
        detail: null,
      },
      {
        label: 'Reading speed',
        options: ['Slow', 'Normal', 'Fast'],
        detail: null,
      },
      {
        label: 'Transcription',
        options: ['Manual', 'Automatic'],
        detail: null,
      },
      {
        label: 'Autoplay',
        options: ['Always', 'Wi-Fi only', 'Never'],
        detail: null,
      },
      {
        label: 'Media quality',
        options: ['Automatic', 'High', 'Data saver'],
        detail: null,
      },
    ],
  },
  calendar: {
    title: 'Calendar and Timeline',
    items: [
      {
        label: 'Default view',
        options: ['Day', 'Week', 'Month'],
        detail: null,
      },
      { label: 'Start of week', options: ['Monday', 'Sunday'], detail: null },
      {
        label: 'Grid interval',
        options: ['15 minutes', '30 minutes', '1 hour'],
        detail: null,
      },
      {
        label: 'New event length',
        options: ['30 minutes', '1 hour'],
        detail: null,
      },
      { label: 'Show weekends', options: ['Yes', 'No'], detail: null },
      { label: 'Week numbers', options: ['On', 'Off'], detail: null },
    ],
  },
  worlds: {
    title: 'Home and Worlds',
    items: [
      {
        label: 'Start page',
        options: ['Home', 'Worlds', 'Today'],
        detail: null,
      },
      {
        label: 'World order',
        options: ['Manual', 'Recent', 'Alphabetical'],
        detail: null,
      },
      {
        label: 'Completed activities',
        options: ['Show', 'Hide'],
        detail: null,
      },
      { label: 'DANTE panel', options: ['Open', 'Collapsed'], detail: null },
      { label: 'Day view', options: ['Expanded', 'Compact'], detail: null },
    ],
  },
  sharing: {
    title: 'People and sharing',
    items: [
      {
        label: 'Profile visibility',
        options: ['Private', 'Contacts'],
        detail: null,
      },
      {
        label: 'Who can find you by email',
        options: ['No one', 'Contacts'],
        detail: null,
      },
      {
        label: 'World invitations',
        options: ['Contacts', 'No one'],
        detail: null,
      },
      {
        label: 'Calendar sharing',
        options: ['Free or busy', 'Full details'],
        detail: null,
      },
      {
        label: 'Default audience',
        options: ['Only me', 'Shared'],
        detail: null,
      },
      {
        label: 'Blocked people',
        options: [],
        detail: 'Blocked profiles and options to unblock them.',
      },
    ],
  },
  family: {
    title: 'Family and parental controls',
    items: [
      {
        label: 'Family group',
        options: [],
        detail: 'Members, roles and invitations.',
      },
      {
        label: 'Pending invitations',
        options: [],
        detail: 'Incoming and outgoing invitations and expiry dates.',
      },
      {
        label: 'Parental controls',
        options: [],
        detail: 'Rules for access to DANTE features.',
      },
      {
        label: 'Usage limits',
        options: [],
        detail: 'Daily time limits and schedules by weekday.',
      },
      {
        label: 'Trusted contact',
        options: [],
        detail: 'Contact selection, confirmation and withdrawal of consent.',
      },
      {
        label: 'Safety notifications',
        options: [],
        detail: 'Alerts for sign-ins and family rule changes.',
      },
    ],
  },
  wellbeing: {
    title: 'Digital wellbeing',
    items: [
      {
        label: 'Break reminders',
        options: ['Every 30 minutes', 'Every hour', 'Never'],
        detail: null,
      },
      { label: 'Screen time', options: ['Daily', 'Weekly'], detail: null },
      {
        label: 'Focus mode',
        options: ['Manual', 'From calendar'],
        detail: null,
      },
      { label: 'Bedtime', options: ['Manual', 'Automatic'], detail: null },
    ],
  },
  history: {
    title: 'History and activity',
    items: [
      {
        label: 'Activity log',
        options: [],
        detail: 'Activity by date, type and World.',
      },
      {
        label: 'Search history',
        options: [],
        detail: 'Recent searches and individual removal.',
      },
      {
        label: 'Archived conversations',
        options: [],
        detail: 'Search and restore conversations.',
      },
      {
        label: 'Saved items and collections',
        options: [],
        detail: 'Saved items and collections.',
      },
      {
        label: 'Trash',
        options: [],
        detail: 'Deleted items and recovery windows.',
      },
      {
        label: 'Auto-delete',
        options: ['After 30 days', 'After 90 days', 'Never'],
        detail: null,
      },
    ],
  },
  storage: {
    title: 'Storage',
    items: [
      {
        label: 'Storage usage',
        options: [],
        detail: 'Breakdown by content type and World.',
      },
      {
        label: 'Files and attachments',
        options: [],
        detail: 'Attachments sorted by size and date.',
      },
      {
        label: 'Images and videos',
        options: [],
        detail: 'Media, duplicates and original quality.',
      },
      {
        label: 'Automatic download',
        options: ['Never', 'Wi-Fi only', 'Always'],
        detail: null,
      },
      {
        label: 'Manage cache',
        options: [],
        detail: 'Local storage used by DANTE on this device.',
      },
    ],
  },
  ai: {
    title: 'Memory and AI assistant',
    items: [
      {
        label: 'Saved memories',
        options: [],
        detail: 'Remembered details with sources, corrections and removal.',
      },
      {
        label: 'Conversation history',
        options: [],
        detail: 'Which conversations to use as context.',
      },
      {
        label: 'Accessible profile data',
        options: [],
        detail: 'Profile fields that the assistant may read.',
      },
      {
        label: 'Permissions by world',
        options: [],
        detail: 'Separate read and edit permissions for each World.',
      },
      {
        label: 'Automatic suggestions',
        options: ['On request', 'When available'],
        detail: null,
      },
      {
        label: 'Action approval',
        options: [],
        detail: 'Actions that require approval before execution.',
      },
    ],
  },
  integrations: {
    title: 'Integrations and sync',
    items: [
      {
        label: 'External calendars',
        options: [],
        detail: 'Source calendars and sync direction.',
      },
      {
        label: 'Contacts',
        options: [],
        detail: 'Connected address books and duplicate handling.',
      },
      {
        label: 'Cloud services',
        options: [],
        detail: 'Storage connections and accessible folders.',
      },
      {
        label: 'Plugins',
        options: [],
        detail: 'Installed extensions and requested permissions.',
      },
      {
        label: 'Background sync',
        options: ['Manual', 'Automatic'],
        detail: null,
      },
      {
        label: 'Permission management',
        options: [],
        detail: 'Data shared with each service and access revocation.',
      },
    ],
  },
  billing: {
    title: 'Plan and billing',
    items: [
      {
        label: 'Plan and usage',
        options: [],
        detail: 'Included features, limits and usage for the period.',
      },
      {
        label: 'Subscriptions',
        options: [],
        detail: 'Renewals, expiry and cancellation options.',
      },
      {
        label: 'Payment methods',
        options: [],
        detail: 'Available payment methods and default selection.',
      },
      {
        label: 'Invoice history',
        options: [],
        detail: 'Invoices by period and downloadable receipts.',
      },
      {
        label: 'Billing details',
        options: [],
        detail: 'Billing name, address and tax information.',
      },
    ],
  },
  lifecycle: {
    title: 'Account management',
    items: [
      {
        label: 'Profile photo',
        options: [],
        detail:
          'DANTE currently shows the Google picture when available. Manual upload and removal are previews.',
      },
      {
        label: 'Change email address',
        options: [],
        detail:
          'New address and inbox verification. No email will be sent here.',
      },
      {
        label: 'Phone and recovery',
        options: [],
        detail: 'Phone and alternative recovery methods.',
      },
      {
        label: 'Home and work addresses',
        options: [],
        detail: 'Preferred addresses for travel and calendar events.',
      },
      {
        label: 'Two-step verification',
        options: [],
        detail:
          'Authenticator apps and backup codes. This preview enables no protection.',
      },
      {
        label: 'Deactivate account',
        options: [],
        detail:
          'Temporary suspension and reactivation options. Your account stays active.',
      },
      {
        label: 'Delete account',
        options: [],
        detail:
          'Permanent removal of your profile and associated data. This preview deletes nothing.',
      },
    ],
  },
  permissions: {
    title: 'Data controls',
    items: [
      {
        label: 'Cookies and similar technologies',
        options: [],
        detail: 'Preferences by category and duration.',
      },
      {
        label: 'Diagnostics and usage',
        options: [],
        detail: 'Diagnostic data types and sharing options.',
      },
      {
        label: 'Microphone permissions',
        options: [],
        detail:
          'Voice and transcription permissions. This preview does not request access.',
      },
      {
        label: 'Location access',
        options: [],
        detail:
          'Place and time zone permissions. No location is collected here.',
      },
      {
        label: 'Import data',
        options: [],
        detail: 'File formats and duplicate checks before importing.',
      },
      {
        label: 'Export all data',
        options: [],
        detail:
          'Full archive of activities, Worlds and attachments. Profile and preferences can already be downloaded under Privacy and data.',
      },
    ],
  },
};
