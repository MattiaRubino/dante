import { useTranslation } from 'react-i18next';

import {
  AccountPhoto,
  SettingsIconGlyph,
  type SettingsSection,
  useAccountSettings,
  useAuthSessionQuery,
  useLogOutMutation,
} from '../../features/access';
import { UserIcon } from './icons';

type AccountMenuContentProps = {
  onSelect: (section: SettingsSection) => void;
};

export function AccountMenuContent({ onSelect }: AccountMenuContentProps) {
  const { data: session } = useAuthSessionQuery();
  const { data } = useAccountSettings();
  const logout = useLogOutMutation();
  const { t } = useTranslation('common');

  const l = t(($) => $.common.shell.account.preferences, {
    returnObjects: true,
  });
  const actions = [
    ['profile', l.edit],
    ['general', t(($) => $.common.shell.account.settings)],
    ['account', t(($) => $.common.shell.account.title)],
    ['security', l.protection],
    ['sessions', l.sessions],
    ['connections', l.connections],
    ['privacy', l.privacy],
    ['personalization', l.personalization],
    ['appearance', l.appearance],
    ['help', l.help],
  ] as const;
  return (
    <div className="app-menu-content app-account-menu-content">
      <header className="app-account-card">
        <span className="app-account-avatar" aria-hidden="true">
          <AccountPhoto src={data?.picture_url} fallback={<UserIcon />} />
        </span>
        <span>
          <strong>
            {data?.display_name ?? t(($) => $.common.shell.account.title)}
          </strong>
          <small>
            {data?.email ??
              t(($) => $.common.shell.account.identityUnavailable)}
          </small>
        </span>
      </header>

      <div className="app-menu-list" role="none">
        {actions.map(([key, label]) => (
          <button
            type="button"
            key={key}
            role="menuitem"
            className="app-menu-item"
            disabled={!session?.authenticated}
            onClick={() => onSelect(key)}
          >
            <SettingsIconGlyph section={key} />
            <span>{label}</span>
            <svg
              className="account-next"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              aria-hidden="true"
            >
              <path d="m9 6 6 6-6 6" />
            </svg>
          </button>
        ))}
      </div>
      {logout.isError && (
        <span role="alert">
          {t(($) => $.common.shell.account.preferences.logError)}
        </span>
      )}
      <div className="app-menu-separator" role="separator" />

      <button
        type="button"
        role="menuitem"
        className={
          session?.authenticated
            ? 'app-menu-item app-account-logout'
            : 'app-menu-item app-account-logout is-unavailable'
        }
        aria-disabled={!session?.authenticated || logout.isPending}
        aria-describedby={
          session?.authenticated ? undefined : 'app-account-logout-reason'
        }
        onClick={() => {
          if (session?.authenticated && !logout.isPending)
            logout.mutate(
              { csrfToken: session.csrf_token },
              { onSuccess: () => window.location.replace('/') },
            );
        }}
      >
        <svg
          width="20"
          height="20"
          aria-hidden="true"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M10 4H4v16h6M10 12h11m-5-5 5 5-5 5" />
        </svg>
        <span>{t(($) => $.common.shell.account.logout)}</span>
        {!session?.authenticated && (
          <small id="app-account-logout-reason">
            {t(($) => $.common.shell.account.logoutUnavailable)}
          </small>
        )}
      </button>
    </div>
  );
}
