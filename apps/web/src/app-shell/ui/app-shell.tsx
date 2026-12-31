import { Outlet } from '@tanstack/react-router';
import { useTranslation } from 'react-i18next';

import './app-shell.css';
import './app-shell-theme.css';
import './app-shell-p1-polish.css';
import { useAuthSessionQuery } from '../../features/access';
import { GlobalTopbar } from './global-topbar';

export function AppShell() {
  const { t } = useTranslation('common');

  // Replace the entire private subtree in the same commit, before the next paint.
  const { data: session } = useAuthSessionQuery();
  const scope = session?.authenticated
    ? session.account_ref + ':' + session.auth_session_ref
    : 'anonymous';
  return (
    <div key={scope} className="app-shell" data-app-region="shell">
      <a className="app-skip-link" href="#app-route-content">
        {t(($) => $.common.shell.actions.skipToContent)}
      </a>
      <GlobalTopbar />
      <div id="app-route-content" className="app-shell-route" tabIndex={-1}>
        <Outlet />
      </div>
    </div>
  );
}
