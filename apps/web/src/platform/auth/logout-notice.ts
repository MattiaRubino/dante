// Same-origin notification only. Never transfer an identity, credential or draft.
const channelName = 'dante.auth.logout';

export function publishLogout(): void {
  if (typeof BroadcastChannel === 'undefined') return;
  const channel = new BroadcastChannel(channelName);
  try {
    channel.postMessage('logout');
  } finally {
    channel.close();
  }
}

export function observeLogout(onLogout: () => void): () => void {
  if (typeof BroadcastChannel === 'undefined') return () => {};
  const channel = new BroadcastChannel(channelName);
  channel.onmessage = ({ data }) => {
    if (data === 'logout') onLogout();
  };
  return () => channel.close();
}
