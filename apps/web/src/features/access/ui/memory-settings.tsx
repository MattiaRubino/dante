import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type {
  MemoryChange,
  MemoryEntry,
  MemoryField,
  FieldChange,
} from '../application/memory';
import { useMemory } from '../application/memory';
import type { WebAuthenticatedSession } from '../application/account-settings';

type Props = {
  session: WebAuthenticatedSession;
  onBusy: (value: boolean) => void;
  onDirty: (value: boolean) => void;
  onSaved: () => void;
  cancel: () => void;
};
type Action = Pick<
  MemoryChange,
  'action' | 'changes' | 'target' | 'confirm_erasure'
>;
type Draft =
  | { kind: 'edit'; entry: MemoryEntry; field: MemoryField }
  | { kind: 'remove'; entry: MemoryEntry; field: MemoryField }
  | { kind: 'forget'; entry: MemoryEntry }
  | { kind: 'all' };

export function MemorySettings({
  session,
  onBusy,
  onDirty,
  onSaved,
  cancel,
}: Props) {
  const { t, i18n } = useTranslation('common');
  const l = t(($) => $.common.shell.memory, { returnObjects: true });
  const labels = t(($) => $.common.shell.account.preferences, {
    returnObjects: true,
  });
  const { query, apply } = useMemory(session);
  const [draft, setDraft] = useState<Draft>();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<'conflict' | 'error'>();
  const page = query.data?.pages[0];
  const [basis, setBasis] =
    useState<
      Pick<NonNullable<typeof page>, 'revision' | 'zone' | 'week_end'>
    >();
  function choose(next?: Draft) {
    onDirty(!!next);
    setBasis(
      next && page
        ? { revision: page.revision, zone: page.zone, week_end: page.week_end }
        : undefined,
    );
    setDraft(next);
  }
  async function save(change: Action) {
    if (!page || saving || query.isFetching || error) return;
    setSaving(true);
    onBusy(true);
    try {
      const command: MemoryChange = {
        ...change,
        request: crypto.randomUUID(),
        expected: (basis ?? page).revision,
        zone: (basis ?? page).zone,
        week_end: change.changes?.some((c) => c.weekly)
          ? (basis ?? page).week_end
          : undefined,
      };
      const result = await apply(command);
      if (result.applied !== result.current) throw new Error('conflict');
      const fresh = await query.refetch({ throwOnError: true });
      if (fresh.data?.pages[0]?.revision !== result.applied)
        throw new Error('conflict');
      onDirty(false);
      onSaved();
    } catch (e) {
      onDirty(false);
      setError(
        e instanceof Error && e.message === 'conflict' ? 'conflict' : 'error',
      );
    } finally {
      setBasis(undefined);
      setDraft(undefined);
      onBusy(false);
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
  if (failure)
    return (
      <div role="alert" className="settings-error">
        {l[failure]}{' '}
        <button type="button" onClick={cancel}>
          {l.reload}
        </button>
      </div>
    );
  if (!page) return <p role="status">{labels.loading}</p>;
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
  function fieldChange(entry: MemoryEntry, change: FieldChange) {
    void save({
      action: 'EDIT',
      target: entry.target,
      changes: [change],
      confirm_erasure: ['REMOVE_OVERRIDE', 'RETIRE_BASE'].includes(
        change.operation,
      ),
    });
  }
  if (draft) {
    const f = 'field' in draft ? draft.field : undefined;
    return (
      <form
        className="settings-edit memory-review"
        onSubmit={(event) => {
          event.preventDefault();
          if (draft.kind === 'edit') {
            const field = draft.field;
            const next = new FormData(event.currentTarget).get('value');
            if (typeof next !== 'string') return;
            if (field.dimension === 'minutes')
              fieldChange(draft.entry, {
                operation: 'SET',
                weekly: field.weekly,
                dimension: 'minutes',
                minutes: Number(next),
              });
            else if (
              next === 'morning' ||
              next === 'afternoon' ||
              next === 'evening'
            )
              fieldChange(draft.entry, {
                operation: 'SET',
                weekly: field.weekly,
                dimension: 'period',
                period: next,
              });
          } else if (draft.kind === 'remove') {
            fieldChange(draft.entry, {
              dimension: draft.field.dimension,
              weekly: draft.field.weekly,
              operation: draft.field.weekly ? 'REMOVE_OVERRIDE' : 'RETIRE_BASE',
            });
          } else if (draft.kind === 'forget')
            void save({
              action: 'FORGET',
              target: draft.entry.target,
              confirm_erasure: true,
            });
          else void save({ action: 'FORGET_ALL', confirm_erasure: true });
        }}
      >
        <h3>{'entry' in draft ? draft.entry.name : l.all}</h3>
        {f && (
          <p>
            {f.weekly ? l.weekly : l.base} · {l[f.dimension]} · {value(f)}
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
              />
            ) : (
              <select
                name="value"
                required
                defaultValue={draft.field.period ?? ''}
              >
                <option value="" disabled>
                  {labels.select}
                </option>
                {(['morning', 'afternoon', 'evening'] as const).map((p) => (
                  <option key={p} value={p}>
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
                : draft.kind === 'forget'
                  ? l.clearOne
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
  return (
    <fieldset className="memory-list" disabled={busy} aria-busy={busy}>
      <p>{page.paused ? l.paused : l.intro}</p>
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
      <div className="memory-actions">
        <button
          type="button"
          className="settings-manage"
          onClick={() =>
            void save({ action: page.paused ? 'RESUME' : 'PAUSE' })
          }
        >
          {page.paused ? l.resume : l.pause}
        </button>
        {!!entries.length && (
          <button
            type="button"
            className="settings-manage"
            onClick={() => choose({ kind: 'all' })}
          >
            {l.all}
          </button>
        )}
      </div>
      {!entries.length && <p role="status">{l.empty}</p>}
      {entries.map((entry) => (
        <section key={entry.target} aria-label={entry.name}>
          <h3>
            {entry.name} {entry.retired && l.retired}
          </h3>
          {entry.fields.map((field) => {
            const suspend =
              !entry.retired &&
              !page.paused &&
              field.effective &&
              !field.masked;
            return (
              <div
                className="memory-field"
                key={String(field.weekly) + field.dimension}
              >
                <strong>
                  {l[field.dimension]} · {value(field)}
                </strong>
                <span>
                  {field.weekly ? l.weekly : l.base} ·{' '}
                  {field.effective ? l.used : l.inactive}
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
                      onClick={() => choose({ kind: 'edit', entry, field })}
                    >
                      {l.edit}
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
                      onClick={() => choose({ kind: 'remove', entry, field })}
                    >
                      {l.remove}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
          <button
            className="settings-manage"
            type="button"
            onClick={() => choose({ kind: 'forget', entry })}
          >
            {l.forget}
          </button>
        </section>
      ))}
      {query.hasNextPage && (
        <button
          type="button"
          className="settings-manage"
          onClick={() => void query.fetchNextPage()}
        >
          {l.more}
        </button>
      )}
    </fieldset>
  );
}
