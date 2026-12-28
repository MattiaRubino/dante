import {
  type KeyboardEvent,
  type ReactNode,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from 'react';
import { useTranslation } from 'react-i18next';
import type {
  MemoryChange,
  MemoryPage,
  MemoryEntry,
  MemoryField,
  FieldChange,
} from '../application/memory';
import { useMemory, useHealthPermission } from '../application/memory';
import type { WebAuthenticatedSession } from '../application/account-settings';

// Keep the effective override next to its fallback. Sort a copy so a
// background refresh never changes the identity of an open editor.
function orderedFields(fields: readonly MemoryField[]) {
  return [...fields].sort((a, b) => {
    if (a.dimension !== b.dimension) return a.dimension === 'minutes' ? -1 : 1;
    if (!!a.pending !== !!b.pending) return a.pending ? 1 : -1;
    return Number(b.effective) - Number(a.effective);
  });
}

type Props = {
  scope: 'chat' | 'personal';
  openHealth?: boolean;
  session: WebAuthenticatedSession;
  onBusy: (value: boolean) => void;
  onDirty: (value: boolean) => void;
  onSaved: () => void;
  cancel: () => void;
};
type Action = Pick<
  MemoryChange,
  | 'action'
  | 'changes'
  | 'target'
  | 'series'
  | 'confirm_erasure'
  | 'control'
  | 'release'
  | 'inference'
  | 'scheduled_for'
  | 'current_since'
  | 'week_end'
>;
type Decision = NonNullable<MemoryChange['control']>;
type Statement = NonNullable<MemoryPage['declarations']>['items'][number];
type Deduction = NonNullable<MemoryPage['deductions']>[number];
type Draft =
  | { kind: 'adopt'; offer: Deduction }
  | {
      kind: 'release';
      entry: MemoryEntry;
      band: NonNullable<MemoryChange['release']>;
    }
  | {
      kind: 'decision';
      operation: Exclude<Decision['operation'], 'BLOCK_PURCHASE'>;
      item?: Statement;
      group?: 'habitGroup' | 'periodGroup';
    }
  | { kind: 'edit'; entry: MemoryEntry; field: MemoryField }
  | { kind: 'remove'; entry: MemoryEntry; field: MemoryField }
  | { kind: 'forget'; entry: MemoryEntry }
  | { kind: 'all' };

function currentForReview(
  draft: Draft | undefined,
  page: MemoryPage,
  entries: MemoryEntry[],
) {
  if (draft?.kind === 'decision' && draft.operation === 'CORRECT') {
    const { item } = draft;
    const d = page.declarations;
    if (!item || !d || d.habits_blocked || d.restrictions.includes(item.habit))
      return;
    return d.items.find(
      (row) => row.habit === item.habit && row.condition === item.condition,
    );
  }
  if (draft?.kind !== 'edit' || page.paused) return;
  const { field } = draft;
  const entry = entries.find(
    (e) =>
      e.target === draft.entry.target &&
      (e.series ?? null) === (draft.entry.series ?? null) &&
      !e.retired,
  );
  if (field.dimension === 'period' && page.declarations?.periods_blocked)
    return;
  return entry?.fields.find(
    (f) =>
      !f.masked &&
      f.dimension === field.dimension &&
      f.zone === field.zone &&
      f.weekly === field.weekly &&
      f.pending === field.pending &&
      f.effective === field.effective &&
      (!field.pending || f.since === field.since) &&
      (!field.weekly || f.until === field.until),
  );
}

export function MemorySettings(props: Props) {
  // A query key fences server data, but cannot clear an editor's local
  // draft, confirmation, old source labels or the permission review.
  const { account_ref, auth_session_ref } = props.session;
  return (
    <MemoryView
      key={[account_ref, auth_session_ref, props.scope].join(':')}
      {...props}
    />
  );
}

function useLiveView() {
  const active = useRef(false);
  useLayoutEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
    };
  }, []);
  return active;
}

function MemoryView({
  scope,
  openHealth = false,
  session,
  onBusy,
  onDirty,
  onSaved,
  cancel,
}: Props) {
  const { t, i18n } = useTranslation('common');
  const l = t(($) => $.common.shell.memory, { returnObjects: true });
  const entryTitle = (entry: MemoryEntry) =>
    entry.series ? l.series + ' · ' + entry.name : entry.name;
  const labels = t(($) => $.common.shell.account.preferences, {
    returnObjects: true,
  });
  const active = useLiveView();
  const [input, setInput] = useState('');
  const term = input.trim().replace(/\s+/gu, ' ');
  const [search, setSearch] = useState({ term: '', key: '' });
  useEffect(() => {
    if (term === search.term) return;
    const timeout = window.setTimeout(
      () => setSearch({ term, key: crypto.randomUUID() }),
      250,
    );
    return () => window.clearTimeout(timeout);
  }, [term, search.term]);
  const { query, apply } = useMemory(session, scope, search);
  const [health, showHealth] = useState(openHealth);
  const [changingHealth, setChangingHealth] = useState(false);
  const [draft, setDraft] = useState<Draft>();
  const [proposal, setProposal] = useState<string>();
  const [rejected, setRejected] = useState(false);
  const [saving, setSaving] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<'conflict' | 'error'>();
  const page = query.data?.pages[0];
  const [basis, setBasis] =
    useState<
      Pick<
        NonNullable<typeof page>,
        'revision' | 'generation' | 'zone' | 'week_end'
      >
    >();
  const searchBox = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLFieldSetElement>(null);
  const review = useRef<HTMLFormElement>(null);
  const reload = useRef<HTMLButtonElement>(null);
  const returnTo = useRef<number | undefined>(undefined);
  const appendFrom = useRef<number | undefined>(undefined);
  function choose(next?: Draft) {
    // The form replaces the list. An index is only valid for a cancellation
    // on the exact same projection, never for a new revision or a withdrawal.
    if (next && list.current) {
      returnTo.current = Array.from(
        list.current.querySelectorAll<HTMLButtonElement>('button[data-review]'),
      ).findIndex((button) => button === document.activeElement);
    } else if (stale) returnTo.current = -1;
    onDirty(!!next);
    setProposal(undefined);
    setRejected(false);
    setBasis(
      next && page
        ? {
            revision: page.revision,
            generation: page.generation,
            zone: page.zone,
            week_end: page.week_end,
          }
        : undefined,
    );
    setDraft(next);
  }
  // Never rebase an open review onto a newer projection, including a
  // scheduled change that becomes effective without a new owner revision.
  const stale =
    !!basis &&
    !!page &&
    (rejected ||
      basis.revision !== page.revision ||
      basis.generation !== page.generation ||
      basis.zone !== page.zone ||
      basis.week_end !== page.week_end ||
      (draft?.kind === 'adopt' &&
        (page.paused ||
          page.declarations?.periods_blocked ||
          page.declarations?.periods_rejected ||
          !page.deductions?.some(
            (d) =>
              d.basis === draft.offer.basis &&
              d.target === draft.offer.target &&
              d.name === draft.offer.name &&
              d.period === draft.offer.period &&
              d.count === draft.offer.count,
          ))) ||
      (draft &&
        'entry' in draft &&
        !query.data?.pages.some((p) =>
          p.entries.some(
            (entry) =>
              entry.target === draft.entry.target &&
              (entry.series ?? null) === (draft.entry.series ?? null) &&
              entry.retired === draft.entry.retired &&
              (!('field' in draft) ||
                entry.fields.some(
                  (f) =>
                    f.dimension === draft.field.dimension &&
                    f.weekly === draft.field.weekly &&
                    f.since === draft.field.since &&
                    f.zone === draft.field.zone &&
                    f.until === draft.field.until &&
                    f.pending === draft.field.pending &&
                    f.effective === draft.field.effective,
                )),
          ),
        )));
  useLayoutEffect(() => {
    if (draft) {
      if (!stale)
        review.current
          ?.querySelector<HTMLElement>('input,select,button[type=button]')
          ?.focus();
    } else if (returnTo.current !== undefined && list.current) {
      const button = list.current.querySelectorAll<HTMLButtonElement>(
        'button[data-review]',
      )[returnTo.current];
      returnTo.current = undefined;
      (button ?? searchBox.current)?.focus();
    }
  }, [draft, stale]);
  // The rejection may arrive before the current revision. The reload
  // control is disabled or absent until both operations finish.
  useLayoutEffect(() => {
    if (stale && !saving && !query.isFetching) reload.current?.focus();
  }, [stale, saving, query.isFetching]);

  useLayoutEffect(() => {
    const start = appendFrom.current;
    if (start === undefined || query.isFetching) return;
    appendFrom.current = undefined;
    if (document.activeElement === searchBox.current) return;
    if (query.isError) reload.current?.focus();
    else
      list.current
        ?.querySelectorAll<HTMLElement>('section[aria-label] > h3')
        .item(start)
        ?.focus();
  }, [query.isFetching, query.isError, query.data]);

  function reviewKey(event: KeyboardEvent<HTMLFormElement>) {
    if (
      draft?.kind === 'edit' ||
      (draft?.kind === 'decision' && draft.operation === 'CORRECT')
    )
      return;
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      if (!saving) choose();
    }
    if (event.key !== 'Tab' || saving) return;
    const controls = event.currentTarget.querySelectorAll<HTMLElement>(
      'input:enabled,select:enabled,button:enabled',
    );
    const first = controls[0];
    const last = controls[controls.length - 1];
    if (first && last && event.target === (event.shiftKey ? first : last)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
    }
  }
  async function save(change: Action) {
    if (!page || saving || stale || query.isFetching || error) return;
    setSaving(true);
    onBusy(true);
    let review = false;
    try {
      const command: MemoryChange = {
        ...change,
        request: crypto.randomUUID(),
        expected: (basis ?? page).revision,
        zone: (basis ?? page).zone,
        week_end: change.changes?.some((c) => c.weekly)
          ? (change.week_end ?? (basis ?? page).week_end)
          : undefined,
      };
      const result = await apply(command, () => {
        if (!active.current) return false;
        setChecking(true);
        return true;
      });
      if (!active.current) return;
      if (result.applied !== result.current) throw new Error('conflict');
      const fresh = await query.refetch({ throwOnError: true });
      if (!active.current) return;
      if (fresh.data?.pages[0]?.revision !== result.applied)
        throw new Error('conflict');
      onDirty(false);
      if (draft) returnTo.current = -1;
      onSaved();
    } catch (e) {
      if (!active.current) return;
      const conflict = e instanceof Error && e.message === 'conflict';
      if (conflict && draft && basis) {
        // A 409 may beat the Home hint. Never compare with the cached page
        // or retry the mutation, even when the owner revision is unchanged.
        setRejected(true);
        const fresh = await query
          .refetch({ throwOnError: true })
          .catch(() => undefined);
        if (!active.current) return;
        if (fresh?.data?.pages[0]) {
          review = true;
          return;
        }
      }
      onDirty(false);
      setError(conflict ? 'conflict' : 'error');
    } finally {
      if (!review) {
        setBasis(undefined);
        setDraft(undefined);
        setProposal(undefined);
      }
      if (active.current) onBusy(false);
      setChecking(false);
      setSaving(false);
    }
  }
  const failure =
    error ??
    (query.error?.message === 'conflict'
      ? 'conflict'
      : query.isError
        ? 'error'
        : undefined);
  function withSearch(content: ReactNode) {
    if (scope !== 'personal') return content;
    const label = t(($) => $.common.shell.topbar.search);
    return (
      <>
        <input
          ref={searchBox}
          type="search"
          aria-label={label}
          placeholder={label}
          maxLength={120}
          autoComplete="off"
          spellCheck={false}
          disabled={saving || changingHealth}
          value={input}
          onChange={(event) => setInput(event.currentTarget.value)}
        />
        {content}
      </>
    );
  }
  if (checking) return <p role="status">{l.checkingReceipt}</p>;
  if (term !== search.term)
    return withSearch(<p role="status">{labels.loading}</p>);
  if (failure)
    return withSearch(
      <div role="alert" className="settings-error">
        {l[failure]}{' '}
        <button ref={reload} type="button" onClick={cancel}>
          {l.reload}
        </button>
      </div>,
    );
  if (rejected && saving) return <p role="status">{labels.loading}</p>;
  if (!page) return withSearch(<p role="status">{labels.loading}</p>);
  const entries = query.data?.pages.flatMap((p) => p.entries) ?? [];
  const busy = saving || query.isFetching;
  const showDate = (date: string, zone: string) =>
    new Intl.DateTimeFormat(i18n.language, {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: zone,
    }).format(new Date(date)) +
    ' · ' +
    zone;
  function value(f: MemoryField) {
    return f.masked
      ? l.masked
      : f.period
        ? l[f.period]
        : String(f.minutes) + ' min';
  }
  function fieldChange(
    entry: MemoryEntry,
    change: FieldChange,
    field?: MemoryField,
  ) {
    void save({
      action: 'EDIT',
      target: entry.target,
      series: entry.series ?? undefined,
      changes: [change],
      scheduled_for: field?.pending ? field.since : undefined,
      current_since: field && !field.pending ? field.since : undefined,
      // Editing an existing override keeps its own civil boundary. A new
      // suspension instead uses the week shown on the suspension button.
      week_end: field?.weekly ? field.until : undefined,
      confirm_erasure: [
        'REMOVE_OVERRIDE',
        'RETIRE_BASE',
        'CANCEL_PENDING',
      ].includes(change.operation),
    });
  }
  if (scope === 'chat')
    return (
      <fieldset className="memory-list" disabled={busy} aria-busy={busy}>
        <label>
          <input
            type="checkbox"
            checked={!!page.chat_summaries}
            disabled={page.paused && !page.chat_summaries}
            onChange={(event) =>
              void save({
                action: event.target.checked ? 'SUMMARIES_ON' : 'SUMMARIES_OFF',
              })
            }
          />
          {l.summaries}
        </label>
        <p>{l.summaryScope}</p>

        {page.paused && (
          <>
            {' '}
            <p>{l.paused}</p>{' '}
            <button
              type="button"
              className="settings-manage"
              onClick={() =>
                void save({ action: page.paused ? 'RESUME' : 'PAUSE' })
              }
            >
              {page.paused ? l.resume : l.pause}
            </button>
          </>
        )}
      </fieldset>
    );
  const declarations = page.declarations;
  const statementName = (item: Statement) =>
    item.habit === 'lunch' && item.condition !== 'usual'
      ? l[item.condition]
      : l[item.habit] + ' · ' + l.conditions[item.condition];
  const time = (minute: number) =>
    [Math.floor(minute / 60), minute % 60]
      .map((n) => String(n).padStart(2, '0'))
      .join(':');
  if (stale && !saving) {
    // A withdrawn estimate must not become confirmable again if a later
    // refresh happens to restore the previous projection.
    if (draft?.kind === 'adopt' && !rejected) setRejected(true);
    const current =
      basis.zone === page.zone && basis.week_end === page.week_end
        ? currentForReview(draft, page, entries)
        : undefined;
    // Once the item disappears, a later item with the same label cannot
    // restore this comparison.
    if (!query.isFetching && !current && proposal) setProposal(undefined);
    const saved =
      current && ('minute' in current ? time(current.minute) : value(current));
    const proposed =
      draft?.kind === 'edit' && proposal
        ? draft.field.dimension === 'minutes'
          ? proposal + ' min'
          : proposal === 'morning' ||
              proposal === 'afternoon' ||
              proposal === 'evening'
            ? l[proposal]
            : undefined
        : proposal;
    return (
      <div role="alert" className="settings-error">
        {l.conflict}{' '}
        {!query.isFetching && proposed && saved && (
          <div>
            <div>
              {l.draftValue}: {proposed}
            </div>
            <div>
              {l.savedValue}: {saved}
            </div>
          </div>
        )}
        <button
          type="button"
          ref={reload}
          disabled={query.isFetching}
          onClick={() => choose()}
        >
          {l.reload}
        </button>
      </div>
    );
  }
  function decide(control: Decision, confirm = false) {
    void save({ action: 'DECLARATION', control, confirm_erasure: confirm });
  }
  if (draft?.kind === 'adopt') {
    const { offer } = draft;
    const current = !!basis && !stale;
    return (
      <form
        ref={review}
        aria-label={offer.name}
        onKeyDown={reviewKey}
        className="settings-edit memory-review"
        onSubmit={(event) => {
          event.preventDefault();
          if (current)
            void save({
              action: 'EDIT',
              target: offer.target,
              inference: offer.basis,
              changes: [
                {
                  weekly: false,
                  dimension: 'period',
                  operation: 'SET',
                  period: offer.period,
                },
              ],
            });
        }}
      >
        <strong>
          {offer.name} · {l[offer.period]}
        </strong>
        <p>{current ? l.adoptScope : l.conflict}</p>
        <footer>
          <button type="button" disabled={busy} onClick={() => choose()}>
            {labels.cancel}
          </button>
          <button type="submit" disabled={busy || !current}>
            {l.confirmChoice}
          </button>
        </footer>
      </form>
    );
  }
  if (draft?.kind === 'decision') {
    const { operation, item, group } = draft;
    const topic = item?.habit;
    const target = topic && topic !== 'lunch' ? { habit: topic } : {};
    return (
      <form
        ref={review}
        aria-label={l[operation]}
        onKeyDown={reviewKey}
        className="settings-edit memory-review"
        onSubmit={(event) => {
          event.preventDefault();
          if (operation === 'CORRECT' && item) {
            const value = new FormData(event.currentTarget).get('time');
            if (typeof value !== 'string' || !/^\d\d:\d\d$/.test(value)) return;
            const [h, m] = value.split(':').map(Number);
            if (h === undefined || m === undefined) return;
            decide({
              operation,
              ...target,
              situation: item.condition,
              minute: h * 60 + m,
            });
          } else if (operation === 'REMOVE' && item)
            decide({ operation, ...target, situation: item.condition }, true);
          else
            decide(
              { operation },
              operation !== 'REJECT' && operation !== 'REJECT_PERIODS',
            );
        }}
      >
        <h3>{l[operation]}</h3>
        {group && <p>{l[group]}</p>}
        {item && (
          <p>
            {statementName(item)} · {time(item.minute)} ·{' '}
            {item.source || l.lost}
          </p>
        )}
        {operation === 'CORRECT' && item ? (
          <label>
            {statementName(item)}
            <input
              required
              type="time"
              name="time"
              defaultValue={time(item.minute)}
              onChange={({ currentTarget: input }) =>
                setProposal(input.validity.valid ? input.value : undefined)
              }
            />
          </label>
        ) : (
          <p>
            {operation === 'REMOVE'
              ? l.removeStatement
              : operation === 'BLOCK_HABITS'
                ? l.blockScope
                : operation === 'BLOCK_PERIODS'
                  ? l.periodBlockScope
                  : operation === 'REJECT_PERIODS'
                    ? l.periodRejectScope
                    : operation === 'REJECT'
                      ? l.rejectScope
                      : l.removeBan}
          </p>
        )}
        <footer>
          <button type="button" disabled={busy} onClick={() => choose()}>
            {labels.cancel}
          </button>
          <button type="submit" disabled={busy}>
            {operation === 'CORRECT'
              ? t(($) => $.common.shell.account.firstProfile.save)
              : operation === 'BLOCK_HABITS' ||
                  operation === 'BLOCK_PERIODS' ||
                  operation === 'REMOVE'
                ? l.confirm
                : l.confirmChoice}
          </button>
        </footer>
      </form>
    );
  }
  if (draft) {
    const f = 'field' in draft ? draft.field : undefined;
    return (
      <form
        ref={review}
        aria-label={'entry' in draft ? entryTitle(draft.entry) : l.all}
        onKeyDown={reviewKey}
        className="settings-edit memory-review"
        onSubmit={(event) => {
          event.preventDefault();
          if (draft.kind === 'release') {
            void save({
              action: 'EDIT',
              target: draft.entry.target,
              series: draft.entry.series ?? undefined,
              release: draft.band,
              confirm_erasure: true,
            });
          } else if (draft.kind === 'edit') {
            const field = draft.field;
            const next = new FormData(event.currentTarget).get('value');
            if (typeof next !== 'string') return;
            if (field.dimension === 'minutes')
              fieldChange(
                draft.entry,
                {
                  operation: 'SET',
                  weekly: field.weekly,
                  dimension: 'minutes',
                  minutes: Number(next),
                },
                field,
              );
            else if (
              next === 'morning' ||
              next === 'afternoon' ||
              next === 'evening'
            )
              fieldChange(
                draft.entry,
                {
                  operation: 'SET',
                  weekly: field.weekly,
                  dimension: 'period',
                  period: next,
                },
                field,
              );
          } else if (draft.kind === 'remove') {
            fieldChange(
              draft.entry,
              {
                dimension: draft.field.dimension,
                weekly: draft.field.weekly,
                operation: draft.field.pending
                  ? 'CANCEL_PENDING'
                  : draft.field.weekly
                    ? 'REMOVE_OVERRIDE'
                    : 'RETIRE_BASE',
              },
              draft.field,
            );
          } else if (draft.kind === 'forget')
            void save({
              action: 'FORGET',
              target: draft.entry.target,
              series: draft.entry.series ?? undefined,
              confirm_erasure: true,
            });
          else void save({ action: 'FORGET_ALL', confirm_erasure: true });
        }}
      >
        <h3>{'entry' in draft ? entryTitle(draft.entry) : l.all}</h3>
        {f && (
          <p>
            {f.pending
              ? l.starting + ' ' + showDate(f.since, f.zone)
              : f.weekly
                ? l.weekly
                : l.base}{' '}
            · {l[f.dimension]} · {value(f)}
            {f.until && ' · ' + l.until + ' ' + showDate(f.until, f.zone)}
          </p>
        )}
        {draft.kind === 'edit' ? (
          <label>
            {l[draft.field.dimension]}
            {draft.field.dimension === 'minutes' ? (
              <input
                name="value"
                type="number"
                step={1}
                required
                min={1}
                max={1440}
                defaultValue={draft.field.minutes ?? ''}
                onChange={({ currentTarget: input }) =>
                  setProposal(
                    input.validity.valid
                      ? String(input.valueAsNumber)
                      : undefined,
                  )
                }
              />
            ) : (
              <select
                name="value"
                required
                defaultValue={draft.field.period ?? ''}
                onChange={(event) => setProposal(event.currentTarget.value)}
              >
                <option value="" disabled>
                  {labels.select}
                </option>
                {(['morning', 'afternoon', 'evening'] as const).map((p) => (
                  <option
                    key={p}
                    value={p}
                    disabled={draft.entry.exclusions?.some((x) => x.band === p)}
                  >
                    {l[p]}
                  </option>
                ))}
              </select>
            )}
          </label>
        ) : (
          <>
            <p>
              {draft.kind === 'all'
                ? l.clearAll
                : draft.kind === 'release'
                  ? l.releaseTime + ' · ' + l[draft.band]
                  : draft.kind === 'forget'
                    ? draft.entry.series
                      ? l.clearSeries
                      : l.clearOne
                    : f?.pending
                      ? l.cancelPending
                      : l.clearField}{' '}
              {f?.weekly && l.fallback}
            </p>
            <p>{l.scope}</p>
          </>
        )}
        <footer>
          <button disabled={busy} type="button" onClick={() => choose()}>
            {labels.cancel}
          </button>
          <button disabled={busy} type="submit">
            {draft.kind === 'edit'
              ? t(($) => $.common.shell.account.firstProfile.save)
              : l.confirm}
          </button>
        </footer>
      </form>
    );
  }
  // These two small projections are already authorized and complete on
  // page one. Search localized labels, never chat titles or excerpts.
  const matches = (label: string) =>
    label
      .toLocaleLowerCase(i18n.language)
      .includes(term.toLocaleLowerCase(i18n.language));
  const statements =
    declarations?.items.filter((item) =>
      matches(statementName(item) + ' ' + time(item.minute)),
    ) ?? [];
  const deductions =
    page.deductions?.filter((offer) =>
      matches(offer.name + ' ' + l[offer.period]),
    ) ?? [];
  const common = declarations?.common_minute;
  const showCommon = common != null && matches(l.common + ' ' + time(common));
  return withSearch(
    <fieldset
      ref={list}
      className="memory-list"
      disabled={busy || changingHealth}
      aria-busy={busy || changingHealth}
    >
      {!term && (
        <section>
          <button
            type="button"
            className="settings-manage"
            aria-expanded={health}
            disabled={changingHealth}
            onClick={() => showHealth(!health)}
          >
            {l.health}
          </button>
          {health && (
            <HealthPermission
              session={session}
              onBusy={(v) => {
                onBusy(v);
                setChangingHealth(v);
              }}
            />
          )}
        </section>
      )}
      {!term && <p>{l.intro}</p>}
      {declarations && (
        <>
          {(!term || statements.length > 0) && (
            <section>
              <h3>{l.statements}</h3>
              {!declarations.items.length && <p>{l.nothing}</p>}
              {statements.map((item) => (
                <div
                  className="memory-field"
                  key={item.habit + ':' + item.condition}
                >
                  <strong>
                    {statementName(item)} · {time(item.minute)}
                  </strong>
                  <span>
                    {item.source ? `${l.CHAT} · ${item.source}` : l.lost} ·{' '}
                    {showDate(item.recorded, page.zone)}
                  </span>
                  {item.corrected && <span>{l.corrected}</span>}
                  <div className="memory-actions">
                    {!declarations.restrictions.includes(item.habit) && (
                      <button
                        type="button"
                        className="settings-manage"
                        data-review=""
                        onClick={() =>
                          choose({
                            kind: 'decision',
                            operation: 'CORRECT',
                            item,
                          })
                        }
                      >
                        {l.CORRECT}
                      </button>
                    )}
                    <button
                      type="button"
                      className="settings-manage"
                      data-review=""
                      onClick={() =>
                        choose({ kind: 'decision', operation: 'REMOVE', item })
                      }
                    >
                      {l.REMOVE}
                    </button>
                  </div>
                </div>
              ))}
            </section>
          )}
          {(!term || deductions.length > 0 || showCommon) && (
            <section>
              <h3>{l.deductions}</h3>
              {deductions.map((offer) => (
                <div key={offer.basis} className="memory-field">
                  <strong>
                    {offer.name} · {l[offer.period]}
                  </strong>
                  <span>
                    {l.planChoices} · {offer.count}
                  </span>
                  <button
                    type="button"
                    className="settings-manage"
                    disabled={busy}
                    aria-label={l.adoptPeriod + ' · ' + offer.name}
                    data-review=""
                    onClick={() => choose({ kind: 'adopt', offer })}
                  >
                    {l.adoptPeriod}
                  </button>
                </div>
              ))}
              {showCommon ? (
                <p>
                  {l.common} · {time(common)}
                </p>
              ) : (
                !term && <p>{l.noCommon}</p>
              )}
              {!term && (
                <button
                  type="button"
                  className="settings-manage"

                  data-review=""
                  onClick={() =>
                    choose({
                      kind: 'decision',
                      operation: declarations.rejected
                        ? 'ALLOW_INFERENCE'
                        : 'REJECT',
                    })
                  }
                >
                  {declarations.rejected ? l.ALLOW_INFERENCE : l.REJECT}
                </button>
              )}
            </section>
          )}
          {!term && (
            <section>
              <h3>{l.restrictions}</h3>
              <div className="memory-field">
                <strong>
                  {l.habitGroup}
                  {declarations.habits_blocked && ' · ' + l.blocked}
                </strong>
                {!declarations.habits_blocked &&
                  declarations.restrictions.length > 0 && (
                    <span>
                      {l.blocked} ·{' '}
                      {declarations.restrictions.map((h) => l[h]).join(', ')}
                    </span>
                  )}
                {!declarations.habits_blocked && (
                  <button
                    type="button"
                    className="settings-manage"
                    aria-label={l.habitGroup + ' · ' + l.BLOCK_HABITS}
                    data-review=""
                    onClick={() =>
                      choose({
                        kind: 'decision',
                        group: 'habitGroup',
                        operation: 'BLOCK_HABITS',
                      })
                    }
                  >
                    {l.BLOCK_HABITS}
                  </button>
                )}
                {declarations.restrictions.length > 0 && (
                  <button
                    type="button"
                    className="settings-manage"
                    data-review=""
                    onClick={() =>
                      choose({
                        kind: 'decision',
                        group: 'habitGroup',
                        operation: 'UNBLOCK_HABITS',
                      })
                    }
                  >
                    {l.UNBLOCK_HABITS}
                  </button>
                )}
              </div>
              <div className="memory-field">
                <strong>
                  {l.periodGroup}
                  {declarations.periods_blocked && ' · ' + l.blocked}
                </strong>
                <div className="memory-actions">
                  <button
                    type="button"
                    className="settings-manage"
                    aria-label={
                      l.periodGroup +
                      ' · ' +
                      (declarations.periods_rejected
                        ? l.ALLOW_PERIODS
                        : l.REJECT_PERIODS)
                    }
                    data-review=""
                    onClick={() =>
                      choose({
                        kind: 'decision',
                        group: 'periodGroup',
                        operation: declarations.periods_rejected
                          ? 'ALLOW_PERIODS'
                          : 'REJECT_PERIODS',
                      })
                    }
                  >
                    {declarations.periods_rejected
                      ? l.ALLOW_PERIODS
                      : l.REJECT_PERIODS}
                  </button>
                  <button
                    type="button"
                    className="settings-manage"
                    aria-label={
                      l.periodGroup +
                      ' · ' +
                      (declarations.periods_blocked
                        ? l.UNBLOCK_PERIODS
                        : l.BLOCK_PERIODS)
                    }
                    data-review=""
                    onClick={() =>
                      choose({
                        kind: 'decision',
                        group: 'periodGroup',
                        operation: declarations.periods_blocked
                          ? 'UNBLOCK_PERIODS'
                          : 'BLOCK_PERIODS',
                      })
                    }
                  >
                    {declarations.periods_blocked
                      ? l.UNBLOCK_PERIODS
                      : l.BLOCK_PERIODS}
                  </button>
                </div>
              </div>
              <div className="memory-field">
                <strong>
                  {l.purchases}
                  {declarations.purchases && ' · ' + l.blocked}
                </strong>
                <button
                  type="button"
                  className="settings-manage"

                  data-review=""
                  onClick={() =>
                    declarations.purchases
                      ? choose({
                          kind: 'decision',
                          operation: 'UNBLOCK_PURCHASE',
                        })
                      : decide({ operation: 'BLOCK_PURCHASE' })
                  }
                >
                  {declarations.purchases
                    ? l.UNBLOCK_PURCHASE
                    : l.BLOCK_PURCHASE}
                </button>
              </div>
            </section>
          )}
        </>
      )}

      <div className="memory-actions">
        {!term && (!!entries.length || !!declarations?.items.length) && (
          <button
            type="button"
            className="settings-manage"
            data-review=""
            onClick={() => choose({ kind: 'all' })}
          >
            {l.all}
          </button>
        )}
      </div>
      {!entries.length && !term && <p role="status">{l.empty}</p>}
      {term &&
        !entries.length &&
        !statements.length &&
        !deductions.length &&
        !showCommon && <p role="status">{labels.notFound}</p>}
      {entries.map((entry) => (
        <section
          key={JSON.stringify([entry.series, entry.target])}
          aria-label={entryTitle(entry)}
        >
          <h3 tabIndex={-1}>
            {entryTitle(entry)}{' '}
            {entry.retired && (entry.series ? l.inactive : l.retired)}
          </h3>
          {entry.exclusions?.map(({ band, recorded }) => (
            <div className="memory-field" key={band}>
              <strong>
                {l.excludedTime} · {l[band]}
              </strong>
              <span>
                {l.CHAT} · {showDate(recorded, page.zone)}
              </span>
              {!entry.retired && (
                <div>
                  <button
                    type="button"
                    className="settings-manage"
                    data-review=""
                    onClick={() => choose({ kind: 'release', entry, band })}
                  >
                    {l.remove} · {l[band]}
                  </button>
                </div>
              )}
            </div>
          ))}
          {orderedFields(entry.fields).map((field) => {
            const suspend =
              !entry.retired &&
              !page.paused &&
              field.effective &&
              !field.masked;
            return (
              <div
                className="memory-field"
                key={String(field.weekly) + field.dimension + field.since}
              >
                <strong>
                  {l[field.dimension]} · {value(field)}
                </strong>
                <span>
                  {field.pending ? (
                    l.starting + ' ' + showDate(field.since, field.zone)
                  ) : (
                    <>
                      {field.weekly ? l.weekly : l.base} ·{' '}
                      {field.effective ? l.used : l.inactive}
                    </>
                  )}
                </span>
                {field.until && (
                  <span>
                    {l.until} {showDate(field.until, field.zone)}
                  </span>
                )}
                <span>
                  {l[field.origin]} · {showDate(field.recorded, field.zone)}
                  {field.origin === 'CHAT' &&
                    !field.source_available &&
                    ' · ' + l.lost}
                </span>
                <div className="memory-actions">
                  {!entry.retired && !page.paused && (
                    <button
                      className="settings-manage"
                      type="button"
                      data-review=""
                      onClick={() => choose({ kind: 'edit', entry, field })}
                    >
                      {l.edit}
                      {field.pending &&
                        ' · ' + showDate(field.since, field.zone)}
                    </button>
                  )}
                  {suspend && (
                    <button
                      className="settings-manage"
                      type="button"
                      onClick={() =>
                        fieldChange(entry, {
                          dimension: field.dimension,
                          weekly: true,
                          operation: 'MASK',
                        })
                      }
                    >
                      {l.mask} · {showDate(page.week_end, page.zone)}
                    </button>
                  )}
                  {!entry.retired && (
                    <button
                      type="button"
                      className="settings-manage"
                      data-review=""
                      onClick={() => choose({ kind: 'remove', entry, field })}
                    >
                      {l.remove}
                      {field.pending &&
                        ' · ' + showDate(field.since, field.zone)}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
          <button
            className="settings-manage"
            type="button"
            data-review=""
            onClick={() => choose({ kind: 'forget', entry })}
          >
            {entry.series ? l.forgetSeries : l.forget}
          </button>
        </section>
      ))}
      {query.hasNextPage && (
        <button
          type="button"
          className="settings-manage"
          onClick={() => {
            appendFrom.current = entries.length;
            void query.fetchNextPage();
          }}
        >
          {entries.some((entry) => entry.series) ? l.moreEntries : l.more}
        </button>
      )}
    </fieldset>,
  );
}

function HealthPermission({
  session,
  onBusy,
}: Pick<Props, 'session' | 'onBusy'>) {
  const { t } = useTranslation('common');
  const l = t(($) => $.common.shell.memory, { returnObjects: true });
  const labels = t(($) => $.common.shell.account.preferences, {
    returnObjects: true,
  });
  const active = useLiveView();
  const { query, decide } = useHealthPermission(session);
  const [checking, setChecking] = useState(false);
  const [failure, setFailure] = useState(false);
  const [review, setReview] = useState<string>();
  const current = query.data;
  async function change(decision: Parameters<typeof decide>[1]) {
    if (
      !current ||
      query.isFetching ||
      (decision === 'revoke' && review !== current.revision)
    )
      return;
    onBusy(true);
    setReview(undefined);
    try {
      const changed = await decide(
        current.revision,
        decision,
        crypto.randomUUID(),
        () => {
          if (!active.current) return false;
          setChecking(true);
          return true;
        },
      );
      if (!active.current) return;
      const fresh = await query.refetch({ throwOnError: true });
      if (changed.revision !== fresh.data?.revision) setFailure(true);
    } catch {
      setFailure(true);
    } finally {
      if (active.current) {
        setChecking(false);
        onBusy(false);
      }
    }
  }
  if (checking) return <p role="status">{l.checkingReceipt}</p>;
  if (failure || query.isError)
    return (
      <div role="alert">
        {l.error}{' '}
        <button
          type="button"
          onClick={() => {
            setFailure(false);
            setReview(undefined);
            void query.refetch();
          }}
        >
          {l.reload}
        </button>
      </div>
    );
  if (!current || query.isFetching)
    return <p role="status">{labels.loading}</p>;
  return (
    <>
      <p>{l.healthAvailability}</p>
      {!current.granted && !current.paused ? (
        <button
          className="settings-manage"
          type="button"
          onClick={() => void change('grant')}
        >
          {l.healthGrant}
        </button>
      ) : (
        <>
          <p role="status">
            {current.paused ? l.healthPaused : l.healthActive}
          </p>
          {review && review === current.revision ? (
            <>
              <p>{l.healthScope}</p>
              <button type="button" onClick={() => setReview(undefined)}>
                {labels.cancel}
              </button>
              <button type="button" onClick={() => void change('revoke')}>
                {l.healthErase}
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={() => void change(current.paused ? 'resume' : 'pause')}
              >
                {current.paused ? l.healthResume : l.healthPause}
              </button>
              <button
                type="button"
                onClick={() => setReview(current.revision ?? undefined)}
              >
                {l.healthRevoke}
              </button>
            </>
          )}
        </>
      )}
    </>
  );
}
