import { settingsCatalogue } from '@dante/i18n';
import { useState, useRef, useEffect, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
const icons = {
  general:
    'M3 7h5m4 0h9M3 17h9m4 0h5M12 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M16 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
  profile: 'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21a8 7 0 0 1 16 0',
  account: 'M3 5h18v14H3z M3 6l9 7 9-7',
  security: 'M12 2l8 3v6q0 7-8 11-8-4-8-11V5z M9 11l2 2 4-4',
  sessions: 'M2 4h20v13H2z M8 21h8 M12 17v4',
  connections:
    'M8 14l8-8 M11 7l3-3a5 5 0 0 1 7 7l-4 4 M7 9l-4 4a5 5 0 0 0 7 7l3-3',
  privacy: 'M5 10h14v11H5z M8 10V7a4 4 0 1 1 8 0v3 M12 14v3',
  appearance: 'M20 14A9 9 0 1 1 10 3a8 8 0 0 0 10 11Z',
  notifications: 'M4 17h16l-2-4V9A6 6 0 0 0 6 9v4zM10 20q2 3 4 0',
  accessibility:
    'M14 4a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M3 8q9 3 18 0 M12 10v4l-5 8M12 14l5 8',
  suggestions: 'M12 2l3 7 7 3-7 3-3 7-3-7-7-3 7-3z',
  memory: 'M6 3h12v18l-6-4-6 4V3z M9 7h6 M9 11h6',
  personalization: 'M12 2q1 9 10 10-9 1-10 10-1-9-10-10 9-1 10-10Z',
  voice: 'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v4',
  calendar: 'M3 5h18v16H3z M7 2v6 M17 2v6 M3 11h18 M7 16h3',
  worlds:
    'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20 M12 2q-9 10 0 20 9-10 0-20',
  sharing:
    'M8 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M22 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M22 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M8 11l8-5 M8 13l8 5',
  family:
    'M13 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M2 21a7 7 0 0 1 14 0 M17 5a4 4 0 0 1 0 7 M18 15q4 1 4 6',
  wellbeing: 'M12 21 3 12C-2 4 7 0 12 7c5-7 14-3 9 5Z',
  history: 'M3 4v6h6M3 10a9 9 0 1 1 1 7M12 7v5l4 2',
  storage: 'M3 6q9-7 18 0v12q-9 7-18 0z M3 6q9 7 18 0M3 12q9 7 18 0',
  ai: 'M2 12 9 9l3-7 3 7 7 3-7 3-3 7-3-7zM18 4h4m-2-2v4',
  integrations: 'M7 3v6m10-6v6M4 9h16v3a8 8 0 0 1-16 0z M12 20v2',
  billing: 'M2 5h20v14H2zM2 10h20M6 15h4',
  lifecycle: 'M4 6h16M4 12h16M4 18h10M17 16l3 2-3 2',
  permissions: 'M5 3h10l4 4v14H5z M14 3v5h5 M9 12h6 M9 16h4',
  keyboard: 'M2 5h20v14H2z M6 10h1m4 0h2m4 0h1M8 15h8',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 3l-1 2M12 17v.1',
};

export type SettingsSection = keyof typeof icons;
export function SettingsIconGlyph({ section }: { section: SettingsSection }) {
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
      aria-hidden="true"
    >
      <path d={icons[section]} />
    </svg>
  );
}
export function useDirectory() {
  const { t, i18n } = useTranslation('common');
  const a = t(($) => $.common.shell.account, { returnObjects: true });
  const l = a.preferences;
  const c = settingsCatalogue[i18n.resolvedLanguage === 'en' ? 'en' : 'it'];
  const p = a.firstProfile;
  const memory = t(($) => $.common.shell.memory, { returnObjects: true });
  const suggestions = t(($) => $.common.home.suggestions, {
    returnObjects: true,
  });
  const entries = {
    suggestions: {
      title: suggestions.title,
      terms: [
        suggestions.interests,
        suggestions.courses,
        suggestions.automatic,
      ],
    },
    memory: {
      title: memory.title,
      terms: [memory.summaries, memory.resume],
    },
    profile: {
      title: l.personal,
      terms: [
        a.profile,
        memory.knowledge,
        memory.minutes,
        memory.period,
        memory.forget,
        memory.statements,
        p.given,
        p.family,
        p.alias,
        p.birth,
        p.sex,
        p.city,
        p.nationality,
        p.country,
        p.height,
        p.weight,
        p.occupation,
        p.languages,
      ],
    },
    account: { title: a.title, terms: [l.email, l.registered, l.methods] },
    security: {
      title: l.protection,
      terms: [l.passkeys, l.password, l.verified],
    },
    sessions: { title: l.sessions, terms: [l.activity, l.session, l.revoke] },
    connections: { title: l.connections, terms: ['Google', l.linked] },
    general: {
      title: l.region,
      terms: [l.general, l.zone, l.date, l.hour, 'English', 'Italiano'],
    },
    privacy: { title: l.privacy, terms: [l.file, l.exportTitle, 'JSON'] },
    help: {
      title: l.help,
      terms: [l.guide, l.report, l.contactHelp, l.supportRequests],
    },
    keyboard: { title: l.keyboard, terms: [l.searchApp, l.esc, l.move] },
    ...c,
  };
  const groups: [string, SettingsSection[]][] = [
    [l.detailsGroup, ['profile', 'account', 'lifecycle', 'billing']],
    [l.loginGroup, ['security', 'sessions', 'connections', 'family']],
    [
      l.optionsGroup,
      [
        'general',
        'appearance',
        'accessibility',
        'notifications',
        'keyboard',
        'wellbeing',
      ],
    ],
    [
      l.appGroup,
      [
        'worlds',
        'calendar',
        'personalization',
        'memory',
        'suggestions',
        'ai',
        'voice',
        'integrations',
      ],
    ],
    [l.dataGroup, ['privacy', 'permissions', 'sharing', 'history', 'storage']],
    [l.supportGroup, ['help']],
  ];
  return { entries, groups, l };
}
type Change = (section: SettingsSection) => void;
function normalized(value: string) {
  return value
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim();
}
export function Directory({
  section,
  change,
  busy,
  children,
}: {
  section: SettingsSection;
  change: Change;
  busy: boolean;
  children: ReactNode;
}) {
  const { entries, groups, l } = useDirectory();
  const [input, setInput] = useState('');
  const selected = useRef<HTMLButtonElement>(null);
  const query = normalized(input);
  useEffect(() => {
    if (!query) selected.current?.scrollIntoView?.({ block: 'nearest' });
  }, [section, query]);
  const filtered = groups
    .map(([name, keys]) => ({
      name,
      keys: keys.filter((key) => {
        const page = entries[key];
        const terms =
          'items' in page
            ? page.items.flatMap((row) => [row.label, ...row.options])
            : page.terms;
        const haystack = normalized([name, page.title, ...terms].join(' '));
        return query.split(/\s+/).every((word) => haystack.includes(word));
      }),
    }))
    .filter((group) => group.keys.length > 0);
  function choose(key: SettingsSection) {
    change(key);
    setInput('');
  }
  return (
    <nav aria-labelledby="settings-title">
      {children}
      <div className="settings-search">
        <svg
          aria-hidden="true"
          width="18"
          height="18"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth="2"
          fill="none"
        >
          <circle cx="10" cy="10" r="7" />
          <path d="m15 15 6 6" />
        </svg>
        <input
          type="search"
          aria-label={l.search}
          placeholder={l.search}
          value={input}
          disabled={busy}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            const first = filtered[0]?.keys[0];
            if (e.key === 'Enter' && query && first) choose(first);
            if (e.key === 'Escape' && input) {
              e.preventDefault();
              setInput('');
            }
          }}
        />
      </div>
      <select
        className="settings-mobile"
        aria-label={l.select}
        value={query ? '' : section}
        disabled={busy || !filtered.length}
        onChange={(e) => {
          const target = filtered
            .flatMap((g) => g.keys)
            .find((k) => k === e.target.value);
          if (target) choose(target);
        }}
      >
        {query && (
          <option value="" disabled>
            {filtered.length ? l.select : l.notFound}
          </option>
        )}
        {filtered.map((g) => (
          <optgroup label={g.name} key={g.name}>
            {g.keys.map((k) => (
              <option key={k} value={k}>
                {entries[k].title}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
      <div className="settings-index">
        {!filtered.length && <p>{l.notFound}</p>}
        {filtered.map((g) => (
          <section key={g.name}>
            <h3>{g.name}</h3>
            {g.keys.map((k) => (
              <button
                key={k}
                ref={k === section ? selected : undefined}
                type="button"
                disabled={busy}
                aria-current={k === section ? 'page' : undefined}
                onClick={() => choose(k)}
              >
                <SettingsIconGlyph section={k} />
                {entries[k].title}
              </button>
            ))}
          </section>
        ))}
      </div>
    </nav>
  );
}
export function Supplement({
  section,
  change,
}: {
  section: SettingsSection;
  change: Change;
}) {
  const { entries, l } = useDirectory();
  const page = entries[section];
  if (section === 'keyboard')
    return (
      <dl>
        {[
          [l.searchApp, 'Ctrl / ⌘ + K'],
          [l.searchApp, '/'],
          [l.esc, 'Esc'],
          [l.move, 'Tab'],
        ].map(([label, key]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>
              <kbd>{key}</kbd>
            </dd>
          </div>
        ))}
      </dl>
    );
  if (section === 'help') {
    const faq = [
      [l.howProfile, l.profileAnswer, 'profile'],
      [l.howSessions, l.sessionsAnswer, 'sessions'],
      [l.howExport, l.exportAnswer, 'privacy'],
    ] as const;
    return (
      <>
        <h3>{l.guide}</h3>
        {faq.map(([question, answer, key]) => (
          <details key={key} className="settings-faq">
            <summary>{question}</summary>
            <p>{answer}</p>
            <button
              className="settings-manage"
              type="button"
              onClick={() => change(key)}
            >
              {entries[key].title} →
            </button>
          </details>
        ))}
        <dl>
          {[l.report, l.contactHelp, l.supportRequests].map((name) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{l.missing}</dd>
            </div>
          ))}
        </dl>
      </>
    );
  }
  if (!('items' in page)) return null;
  return (
    <>
      <div className="settings-preview">
        <strong>{l.preview}</strong>
        <p>{l.previewHint}</p>
      </div>
      <div className="settings-edit">
        {page.items.map((row) =>
          row.options.length ? (
            <label key={row.label}>
              {row.label}
              <select defaultValue="">
                <option value="">{l.select}</option>
                {row.options.map((option) => (
                  <option key={option}>{option}</option>
                ))}
              </select>
            </label>
          ) : (
            <details key={row.label} className="settings-faq">
              <summary>{row.label}</summary>
              <p>{row.detail}</p>
            </details>
          ),
        )}
      </div>
    </>
  );
}
