import { useState, useRef, useEffect, useMemo, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  type DisplayPreferences,
  type AccountSettingsView,
  type WebAuthenticatedSession,
  accountActions,
  settingsFailureStatus,
  useAccountSettings,
  settingsKey,
} from '../application/account-settings';
import { useAuthenticationMethodsQuery } from '../application/auth-methods';
import { displayZone } from '../../../platform/display-preferences';
import { ProfileDialog } from './first-profile-panel';
import { AccessSecurityPage } from './access-security-page';
import { SuggestionSettings } from './suggestion-settings';
import { MemorySettings } from './memory-settings';
import './account-settings.css';

import {
  Directory,
  Supplement,
  SettingsIconGlyph,
  useDirectory,
  type SettingsSection,
} from './settings-directory';
export { SettingsIconGlyph, type SettingsSection };
function useLabels() {
  const { t } = useTranslation('common');
  return t(($) => $.common.shell.account.preferences, { returnObjects: true });
}
export function AccountPhoto({
  src,
  fallback,
}: {
  src: string | null | undefined;
  fallback: ReactNode;
}) {
  const [failed, setFailed] = useState<string>();
  return src &&
    src !== failed &&
    /^https:\/\/lh[0-9]+\.googleusercontent\.com\//.test(src) ? (
    <img
      className="settings-avatar"
      src={src}
      referrerPolicy="no-referrer"
      alt=""
      onError={() => setFailed(src)}
    />
  ) : (
    fallback
  );
}
function Status({ retry }: { retry?: () => void }) {
  const l = useLabels();
  return retry ? (
    <div className="settings-error" role="alert">
      {l.unavailable}{' '}
      <button type="button" onClick={retry}>
        {l.retry}
      </button>
    </div>
  ) : (
    <p role="status">{l.loading}</p>
  );
}
type EditProps = {
  session: WebAuthenticatedSession;
  cancel: () => void;
  onSaved: () => void;
  onDirty: (value: boolean) => void;
  onBusy: (value: boolean) => void;
};

function EditProfile({ session, cancel, onSaved, onDirty, onBusy }: EditProps) {
  const query = useQuery({
    queryKey: [
      'auth',
      'editable-profile',
      session.account_ref,
      session.auth_session_ref,
    ],
    queryFn: ({ signal }) => accountActions.getProfile(signal),
    retry: false,
    staleTime: Infinity,
    gcTime: 0,
  });
  if (query.isError) return <Status retry={() => void query.refetch()} />;
  if (!query.data) return <Status />;
  return (
    <ProfileDialog
      key={query.data.revision}
      offer={query.data}
      csrfToken={session.csrf_token}
      embedded
      dismiss={cancel}
      onSaved={async () => {
        onSaved();
        await query.refetch();
      }}
      onBusy={onBusy}
      onDirty={onDirty}
    />
  );
}

function General({
  initial,
  session,
  cancel,
  onSaved,
  onDirty,
  onBusy,
  reload,
}: EditProps & { initial: DisplayPreferences; reload: () => void }) {
  const [draft, setDraft] = useState(initial);
  const [base, setBase] = useState(initial);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<'conflict' | 'invalid' | 'error'>();
  const { t } = useTranslation('common');
  const l = useLabels();
  const zones = useMemo(() => {
    const device = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const all =
      typeof Intl.supportedValuesOf === 'function'
        ? Intl.supportedValuesOf('timeZone')
        : [];
    return [
      ...new Set([
        'UTC',
        device,
        ...all,
        ...(initial.fixed_zone_id ? [initial.fixed_zone_id] : []),
      ]),
    ].sort();
  }, [initial.fixed_zone_id]);
  const update = (patch: Partial<DisplayPreferences>) => {
    const value = { ...draft, ...patch };
    setDraft(value);
    onDirty(JSON.stringify(value) !== JSON.stringify(base));
    if (error !== 'conflict') setError(undefined);
  };
  async function save() {
    if (
      saving ||
      error === 'conflict' ||
      JSON.stringify(base) === JSON.stringify(draft)
    )
      return;
    setSaving(true);
    onBusy(true);
    try {
      await accountActions.savePreferences(session.csrf_token, draft);
      setDraft({ ...draft, revision: draft.revision + 1 });
      setBase({ ...draft, revision: draft.revision + 1 });
      onSaved();
    } catch (e) {
      const status = settingsFailureStatus(e);
      setError(
        status === 409 ? 'conflict' : status === 422 ? 'invalid' : 'error',
      );
    } finally {
      setSaving(false);
      onBusy(false);
    }
  }
  return (
    <form
      className="settings-edit"
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
    >
      <fieldset disabled={saving}>
        <label>
          {t(($) => $.common.shell.account.language)}
          <select
            value={draft.ui_locale ?? ''}
            onChange={(e) => {
              const v = e.target.value;
              update({ ui_locale: v === 'it' || v === 'en' ? v : null });
            }}
          >
            <option value="">{l.auto}</option>
            <option value="it">Italiano</option>
            <option value="en">English</option>
          </select>
        </label>
        <h3>{l.time}</h3>
        <label>
          {l.zone}
          <select
            value={draft.fixed_zone_id ?? ''}
            onChange={(e) => update({ fixed_zone_id: e.target.value || null })}
          >
            <option value="">
              {l.device} · {Intl.DateTimeFormat().resolvedOptions().timeZone}
            </option>
            {zones.map((z) => (
              <option key={z}>{z}</option>
            ))}
          </select>
        </label>
        <label>
          {l.date}
          <select
            value={draft.date_style}
            onChange={(e) => {
              const v = e.target.value;
              if (v === 'long' || v === 'iso' || v === 'dmy' || v === 'mdy')
                update({ date_style: v });
            }}
          >
            <option value="long">{l.long}</option>
            <option value="dmy">31/12/2026</option>
            <option value="mdy">12/31/2026</option>
            <option value="iso">2026-12-31</option>
          </select>
        </label>
        <label>
          {l.hour}
          <select
            value={draft.hour_cycle}
            onChange={(e) =>
              update({ hour_cycle: e.target.value === 'h12' ? 'h12' : 'h23' })
            }
          >
            <option value="h23">{l.twenty}</option>
            <option value="h12">{l.twelve}</option>
          </select>
        </label>
        <p>{l.hint}</p>
      </fieldset>
      {error && (
        <div role="alert" className="settings-error">
          {error === 'conflict'
            ? l.conflict
            : error === 'invalid'
              ? t(($) => $.common.shell.account.firstProfile.invalid)
              : t(($) => $.common.shell.account.firstProfile.error)}{' '}
          {error === 'conflict' && (
            <button type="button" onClick={reload}>
              {l.reload}
            </button>
          )}
        </div>
      )}
      <footer>
        <button type="button" disabled={saving} onClick={cancel}>
          {l.cancel}
        </button>
        <button
          type="submit"
          disabled={
            saving ||
            (!!error && error === 'conflict') ||
            JSON.stringify(base) === JSON.stringify(draft)
          }
        >
          {t(($) => $.common.shell.account.firstProfile.save)}
        </button>
      </footer>
    </form>
  );
}

function Account({
  data,
  manage,
  change,
}: {
  data: AccountSettingsView;
  manage: () => void;
  change: (k: SettingsSection) => void;
}) {
  const { i18n } = useTranslation('common');
  const registered = new Intl.DateTimeFormat(i18n.resolvedLanguage, {
    dateStyle: 'long',
    timeZone: displayZone(data.preferences.fixed_zone_id),
  }).format(new Date(data.registered_at));
  const methods = useAuthenticationMethodsQuery();
  const l = useLabels();
  return (
    <>
      <dl>
        <div>
          <dt>{l.identity}</dt>
          <dd>{data.display_name ?? l.missing}</dd>
        </div>
        <div>
          <dt>{l.email}</dt>
          <dd>{data.email ?? l.missing}</dd>
        </div>
        <div>
          <dt>{l.registered}</dt>
          <dd>{registered}</dd>
        </div>
      </dl>
      <button
        className="settings-manage"
        type="button"
        onClick={() => change('profile')}
      >
        {l.edit} →
      </button>
      <h3>{l.methods}</h3>
      {methods.isError ? (
        <Status retry={() => void methods.refetch()} />
      ) : methods.data ? (
        <dl>
          <div>
            <dt>{l.password}</dt>
            <dd>{methods.data.password_established ? l.active : l.none}</dd>
          </div>
          {methods.data.providers.map((p) => (
            <div key={p.external_identity_ref}>
              <dt>
                {p.provider_code === 'google'
                  ? 'Google'
                  : p.provider_code === 'apple'
                    ? 'Apple'
                    : p.provider_code}
              </dt>
              <dd>{p.provider_email_address ?? l.linked}</dd>
            </div>
          ))}
          {!!methods.data.active_passkey_count && (
            <div>
              <dt>{l.passkeys}</dt>
              <dd>{methods.data.active_passkey_count}</dd>
            </div>
          )}
        </dl>
      ) : (
        <Status />
      )}
      <button type="button" className="settings-manage" onClick={manage}>
        {l.manage} <span aria-hidden="true">→</span>
      </button>
      <button
        type="button"
        className="settings-manage"
        onClick={() => change('connections')}
      >
        {l.connections} →
      </button>
    </>
  );
}

function Sessions({
  session,
  data,
  onBusy,
}: {
  session: WebAuthenticatedSession;
  data: AccountSettingsView;
  onBusy: (busy: boolean) => void;
}) {
  const { i18n } = useTranslation('common');
  const l = useLabels();
  const [state, setState] = useState<'idle' | 'pending' | 'error' | 'done'>(
    'idle',
  );
  const inventory = useQuery({
    queryKey: [
      'auth',
      'sessions',
      session.account_ref,
      session.auth_session_ref,
    ],
    queryFn: ({ signal }) => accountActions.listSessions(signal),
    retry: false,
    gcTime: 0,
  });
  if (inventory.isError)
    return <Status retry={() => void inventory.refetch()} />;
  if (!inventory.data) return <Status />;
  const rows = inventory.data.sessions;
  const fmt = new Intl.DateTimeFormat(i18n.resolvedLanguage, {
    dateStyle: 'medium',
    timeStyle: 'short',
    hourCycle: data.preferences.hour_cycle,
    timeZone: displayZone(data.preferences.fixed_zone_id),
  });
  async function revoke() {
    if (state === 'pending' || !window.confirm(l.askRevoke)) return;
    setState('pending');
    onBusy(true);
    try {
      await accountActions.revokeOthers(session.csrf_token);
      await inventory.refetch({ throwOnError: true });
      setState('done');
    } catch {
      setState('error');
    } finally {
      onBusy(false);
    }
  }
  return (
    <>
      <p>{l.sessionHint}</p>
      {rows.map((entry, i) => (
        <section className="settings-session" key={entry.authenticated_at + i}>
          <h3>
            <SettingsIconGlyph section="sessions" />
            {entry.current ? l.session : l.other}
          </h3>
          <dl>
            {[
              [l.start, entry.authenticated_at],
              [l.last, entry.last_activity_at],
              [l.expires, entry.expires_at],
            ].map(([label, date]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{fmt.format(new Date(date!))}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
      {rows.some((r) => !r.current) ? (
        <button
          type="button"
          disabled={state === 'pending'}
          className="settings-manage"
          onClick={() => void revoke()}
        >
          {l.revoke}
        </button>
      ) : (
        <p>{l.single}</p>
      )}
      {state === 'error' && <p role="alert">{l.revokeError}</p>}
      {state === 'done' && <p role="status">{l.revoked}</p>}
    </>
  );
}
function Download({
  session,
  onBusy,
}: {
  session: WebAuthenticatedSession;
  onBusy: (busy: boolean) => void;
}) {
  const l = useLabels();
  const [state, setState] = useState<'idle' | 'pending' | 'error'>('idle');
  async function download() {
    if (state === 'pending') return;
    setState('pending');
    onBusy(true);
    try {
      const payload = await accountActions.exportProfile(session.account_ref);
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(payload, null, 2)], {
          type: 'application/json',
        }),
      );
      const link = document.createElement('a');
      link.download = 'dante-profile.json';
      link.href = url;
      try {
        link.click();
      } finally {
        window.setTimeout(() => URL.revokeObjectURL(url), 30000);
      }
      setState('idle');
    } catch {
      setState('error');
    } finally {
      onBusy(false);
    }
  }
  return (
    <>
      <h3>{l.exportTitle}</h3>
      <p>{l.exportHint}</p>
      <button
        className="settings-manage"
        type="button"
        disabled={state === 'pending'}
        onClick={() => void download()}
      >
        {l.file}
      </button>
      {state === 'error' && <p role="alert">{l.exportError}</p>}
    </>
  );
}
function Security({
  session,
  data,
}: {
  session: WebAuthenticatedSession;
  data: AccountSettingsView;
}) {
  const { i18n } = useTranslation('common');
  const l = useLabels();
  const fmt = new Intl.DateTimeFormat(i18n.resolvedLanguage, {
    dateStyle: 'medium',
    timeStyle: 'short',
    hourCycle: data.preferences.hour_cycle,
    timeZone: displayZone(data.preferences.fixed_zone_id),
  });
  return (
    <>
      <h3>{l.session}</h3>
      <dl>
        <div>
          <dt>{l.verified}</dt>
          <dd>{fmt.format(new Date(session.recent_auth_at))}</dd>
        </div>
        <div>
          <dt>{l.expires}</dt>
          <dd>{fmt.format(new Date(session.expires_at))}</dd>
        </div>
      </dl>
      <AccessSecurityPage embedded />
    </>
  );
}

type SettingsDialogProps = {
  initial: SettingsSection;
  openHealth?: boolean;
  session: WebAuthenticatedSession;
  onClose: () => void;
};

export function AccountSettingsDialog(props: SettingsDialogProps) {
  // The dialog also owns busy, dirty and saved state. Reset it together
  // with the private editor even for a new session of the same account.
  const { account_ref, auth_session_ref } = props.session;
  return (
    <SessionSettings
      key={[account_ref, auth_session_ref].join(':')}
      {...props}
    />
  );
}

function SessionSettings({
  initial,
  openHealth = false,
  session,
  onClose,
}: SettingsDialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const [section, setSection] = useState(initial);
  const [knowledge, setKnowledge] = useState(
    initial === 'profile' && openHealth,
  );
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [saved, setSaved] = useState(false);
  const [generation, setGeneration] = useState(0);
  const client = useQueryClient();
  const query = useAccountSettings();
  const { t } = useTranslation('common');
  const l = useLabels();
  const { entries } = useDirectory();
  const knowledgeLabel = t(($) => $.common.shell.memory.knowledge);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  useEffect(() => {
    if (body.current) body.current.scrollTop = 0;
  }, [section, generation, knowledge]);
  function confirmLeave() {
    return !busy && (!dirty || window.confirm(l.leave));
  }
  function change(next: SettingsSection) {
    if ((next === section && !knowledge) || !confirmLeave()) return;
    setKnowledge(false);
    setDirty(false);
    setSaved(false);
    setSection(next);
  }
  function close() {
    if (confirmLeave()) onClose();
  }
  function reset() {
    if (!confirmLeave()) return;
    if (section === 'profile') {
      client.removeQueries({
        queryKey: [
          'auth',
          'editable-profile',
          session.account_ref,
          session.auth_session_ref,
        ],
        exact: true,
      });
    }
    setDirty(false);
    setSaved(false);
    setGeneration((n) => n + 1);
  }
  function savedChanges() {
    setDirty(false);
    setSaved(true);
    void client.invalidateQueries({ queryKey: settingsKey });
  }
  const edit = {
    session,
    onBusy: setBusy,
    onDirty: (v: boolean) => {
      setDirty(v);
      setSaved(false);
    },
    cancel: reset,
    onSaved: savedChanges,
  };
  const data = query.data;
  return createPortal(
    <dialog
      className="settings-window"
      aria-labelledby="settings-title"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <div className="settings-layout">
        <header className="settings-heading">
          <h2 id="settings-title">
            {t(($) => $.common.shell.account.settings)}
          </h2>
          <button
            type="button"
            disabled={busy}
            onClick={close}
            aria-label={t(($) => $.common.shell.account.firstProfile.close)}
          >
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              aria-hidden="true"
            >
              <path d="m6 6 12 12M6 18 18 6" />
            </svg>
          </button>
        </header>
        <Directory section={section} busy={busy} change={change}>
          <div className="settings-owner">
            <span>
              <AccountPhoto
                src={data?.picture_url}
                fallback={<SettingsIconGlyph section="profile" />}
              />
            </span>
            <div>
              <strong>
                {data?.display_name ?? t(($) => $.common.shell.account.title)}
              </strong>
              <small>{data?.email}</small>
            </div>
          </div>
        </Directory>
        <div ref={body} className="settings-body" key={section + generation}>
          <div className="settings-caption">
            <h2>{knowledge ? knowledgeLabel : entries[section].title}</h2>
            {saved && <span role="status">{l.saved}</span>}
          </div>
          {data && query.isError && (
            <Status retry={() => void query.refetch()} />
          )}
          {!data ? (
            query.isError ? (
              <Status retry={() => void query.refetch()} />
            ) : (
              <Status />
            )
          ) : section === 'suggestions' ? (
            <SuggestionSettings {...edit} />
          ) : section === 'memory' ? (
            <MemorySettings scope="chat" {...edit} />
          ) : section === 'general' ? (
            <General
              {...edit}
              initial={data.preferences}
              reload={() => {
                if (!confirmLeave()) return;
                setBusy(true);
                void query
                  .refetch()
                  .then((result) => {
                    if (result.isSuccess) {
                      setDirty(false);
                      setGeneration((n) => n + 1);
                    }
                  })
                  .finally(() => setBusy(false));
              }}
            />
          ) : section === 'profile' ? (
            <>
              <button
                type="button"
                className="settings-jump"
                disabled={busy}
                onClick={() => {
                  if (!confirmLeave()) return;
                  setDirty(false);
                  setSaved(false);
                  setKnowledge(!knowledge);
                }}
              >
                {knowledge
                  ? '← ' + t(($) => $.common.shell.account.profile)
                  : knowledgeLabel + ' →'}
              </button>
              {knowledge ? (
                <MemorySettings
                  scope="personal"
                  openHealth={openHealth}
                  {...edit}
                />
              ) : (
                <EditProfile {...edit} />
              )}
            </>
          ) : section === 'account' ? (
            <Account
              data={data}
              change={change}
              manage={() => change('security')}
            />
          ) : section === 'security' ? (
            <>
              <button
                type="button"
                className="settings-jump"
                onClick={() => change('sessions')}
              >
                <SettingsIconGlyph section="sessions" />
                {l.sessions} →
              </button>
              <Security data={data} session={session} />
            </>
          ) : section === 'sessions' ? (
            <Sessions data={data} session={session} onBusy={setBusy} />
          ) : section === 'privacy' ? (
            <Download session={session} onBusy={setBusy} />
          ) : section === 'connections' ? (
            <>
              <p>{l.appsHint}</p>
              <AccessSecurityPage embedded providersOnly />
            </>
          ) : (
            <Supplement section={section} change={change} />
          )}
        </div>
      </div>
    </dialog>,
    document.body,
  );
}
