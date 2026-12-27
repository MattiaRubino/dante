import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createRoot } from 'react-dom/client';
import { i18n } from '../../src/bootstrap/i18n';
import { AccountSettingsDialog } from '../../src/features/access/ui/account-settings';
import { NotificationCenter } from '../../src/app-shell/ui/notifications';

const params = new URLSearchParams(location.search);
const client = new QueryClient();
const root = createRoot(document.getElementById('root')!);

function mount() {
  const session = {
    authenticated: true as const,
    account_ref:
      (Reflect.get(window, 'profileFixtureAccount') as string | undefined) ??
      crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2027-01-14T10:00:00Z',
    expires_at: '2027-01-15T10:00:00Z',
    csrf_token: 'test-session',
  };
  client.setQueryData(['auth', 'session'], session);
  client.setQueryData(
    ['auth', 'account-settings', session.account_ref, session.auth_session_ref],
    {
      account_ref: session.account_ref,
      display_name: 'Test',
      registered_at: '2026-09-01T10:00:00Z',
      email: null,
      picture_url: null,
      preferences: {
        ui_locale: 'it',
        fixed_zone_id: null,
        hour_cycle: 'h23',
        date_style: 'long',
        revision: 0,
      },
    },
  );
  Reflect.set(
    window,
    'fixtureSettings',
    client.getQueryData([
      'auth',
      'account-settings',
      session.account_ref,
      session.auth_session_ref,
    ]),
  );
  root.render(
    <QueryClientProvider client={client}>
      {params.has('notifications') ? (
        <NotificationCenter session={session} onOpen={() => {}} />
      ) : (
        <AccountSettingsDialog
          session={session}
          initial="profile"
          openHealth
          onClose={() => root.unmount()}
        />
      )}
    </QueryClientProvider>,
  );
}

void i18n.changeLanguage(params.has('en') ? 'en' : 'it').then(() => {
  window.addEventListener('fixture:account', mount);
  mount();
});
