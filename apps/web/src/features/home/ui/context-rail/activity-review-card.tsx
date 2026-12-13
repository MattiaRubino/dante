import {
  useEffect,
  useId,
  useRef,
  useState,
  type CSSProperties,
  type ReactNode,
} from 'react';
import { Temporal } from '@dante/time';

import { createWebFetch } from '../../../../platform/api/web-fetch';
import {
  parsePlannedSessions,
  type PlannedSessionStructure,
} from '../../../temporal/activity-planned-sessions-card-detail';
import { createRemoteActivityInspector } from '../../../temporal/remote-activity-inspector';
import { TemporalKindMarker } from '../../../temporal-create/ui/temporal-kind-marker';
import type { ResolutionItem } from './resolution-queue-data-source';

export function reviewSessionName(item: ResolutionItem): string {
  return item.summary.replace(/ · (?:mai avviata|non registrata)$/u, '');
}

function scheduleLabel(
  row: Record<string, unknown>,
  timeZone: string,
): string | null {
  try {
    if (
      row.temporal_form === 'date_span' &&
      typeof row.start_date === 'string' &&
      typeof row.end_date_exclusive === 'string'
    ) {
      return `Tutto il giorno · ${row.start_date}–${Temporal.PlainDate.from(row.end_date_exclusive).subtract({ days: 1 }).toString()}`;
    }
    const instant =
      row.temporal_form === 'absolute' ||
      row.temporal_form === 'named_zone_local';
    const rawStart = instant
      ? (row.resolved_start_at ?? row.starts_at)
      : row.starts_local_at;
    const rawEnd = instant
      ? (row.resolved_end_at ?? row.ends_at)
      : row.ends_local_at;
    if (typeof rawStart !== 'string' || typeof rawEnd !== 'string') return null;
    const display = (value: string) =>
      instant
        ? Temporal.Instant.from(value)
            .toZonedDateTimeISO(timeZone)
            .toPlainDateTime()
        : Temporal.PlainDateTime.from(value);
    const start = display(rawStart),
      end = display(rawEnd);
    const clock = (at: Temporal.PlainDateTime) =>
      at.toPlainTime().toString({ smallestUnit: 'minute' });
    return `${clock(start)}–${clock(end)} · ${start.toPlainDate().toString()}${start.toPlainDate().equals(end.toPlainDate()) ? '' : '–' + end.toPlainDate().toString()}`;
  } catch {
    return null;
  }
}

/** One Activity card, with the same editor and explicit-outcome capability as Inspector. */
export function ActivityReviewCard({
  items,
  hidden = false,
  onSessionNames,
  accent,
  timeZone,
  onOpen,
  onResolved,
  children,
}: Readonly<{
  items: readonly ResolutionItem[];
  hidden?: boolean;
  onSessionNames?: (ref: string, names: string) => void;
  accent: string | null;
  timeZone: string;
  onOpen: (ref: string, title: string, opener: HTMLElement) => void;
  onResolved: () => void;
  children?: ReactNode;
}>) {
  const first = items[0]!;
  const hintId = useId();
  const [request] = useState(() => createWebFetch(globalThis.fetch));
  const [source] = useState(createRemoteActivityInspector);
  const [settings, setSettings] = useState<
    (PlannedSessionStructure & { labels: string[] }) | null
  >(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const busyRef = useRef(false);
  const operations = useRef(new Map<string, string>());
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    void request(
      `/api/v1/temporal/activities/${encodeURIComponent(first.subjectRef)}/children`,
      { signal: controller.signal },
    )
      .then(async (response) => {
        if (!response.ok) throw new Error('Dati attività non disponibili.');
        const value: unknown = await response.json();
        const structure = parsePlannedSessions(value, first.subjectRef);
        const rows = (value as { schedules: Record<string, unknown>[] })
          .schedules;
        const intervals = rows.filter((row) => row.role_code === 'interval');
        const plan = intervals.length
          ? intervals
          : rows.filter(
              (row) => row.role_code === 'envelope' || row.role_code === null,
            );
        const labels = plan
          .map((row) => scheduleLabel(row, timeZone))
          .filter((label): label is string => label !== null);
        if (active) {
          setSettings({ ...structure, labels });
          onSessionNames?.(
            first.subjectRef,
            structure.rows.map((row) => row.name).join(' '),
          );
        }
      })
      .catch(() => {
        /* Keep the queue/editor usable if optional plan details are unavailable. */
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [first.subjectRef, items, request, timeZone, onSessionNames]);
  const labels = settings?.labels ?? [];
  const pending = items
    .filter((item) => item.reasonCode === 'session_unstarted')
    .sort((a, b) => {
      if (a.plannedScheduleRef === null) return -1;
      if (b.plannedScheduleRef === null) return 1;
      const order = (ref: string) =>
        settings?.rows.findIndex((row) => row.scheduleRef === ref) ?? 0;
      return order(a.plannedScheduleRef) - order(b.plannedScheduleRef);
    });
  const mainPending = pending.some((item) => item.plannedScheduleRef === null);
  const hasMain =
    mainPending || (settings !== null && !settings.independentChildren);
  async function markAbsent(item: (typeof pending)[number]) {
    if (busyRef.current) return;
    busyRef.current = true;
    const key = item.plannedScheduleRef ?? 'main';
    setBusy(key);
    setError('');
    let operation = operations.current.get(key);
    if (!operation) {
      operation = crypto.randomUUID();
      operations.current.set(key, operation);
    }
    try {
      await source.recordSessionNotPerformed(
        item.subjectRef,
        item.plannedScheduleRef,
        operation,
      );
      operations.current.delete(key);
      onResolved();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Registrazione non riuscita. Riprova.',
      );
    } finally {
      busyRef.current = false;
      setBusy(null);
    }
  }
  return (
    <article
      className="home-past-card home-past-card--activity home-review-card"
      aria-label={`Da verificare: ${first.title}`}
      hidden={hidden}
      tabIndex={0}
      style={{ '--home-past-accent': accent ?? '#7F8B9D' } as CSSProperties}
      onClick={(event) => {
        if (busyRef.current) return;
        if (
          event.target instanceof Element &&
          event.target.closest('button,input,textarea,select,a')
        )
          return;
        onOpen(first.subjectRef, first.title, event.currentTarget);
      }}
      onKeyDown={(event) => {
        if (busyRef.current) return;
        if (
          event.target !== event.currentTarget ||
          !['Enter', ' '].includes(event.key)
        )
          return;
        event.preventDefault();
        onOpen(first.subjectRef, first.title, event.currentTarget);
      }}
    >
      <button
        className="home-review-card__open"
        type="button"
        aria-label={`Registra Sessioni: ${first.title}`}
        disabled={busy !== null}
        onClick={(event) =>
          onOpen(first.subjectRef, first.title, event.currentTarget)
        }
      >
        <span className="home-past-card__title">
          <TemporalKindMarker kind="activity" />
          <strong>{first.title}</strong>
        </span>
        <span className="home-past-card__time">
          {labels.length
            ? labels.join(' · ')
            : 'Da verificare dal ' +
              new Intl.DateTimeFormat('it-IT', {
                timeZone,
                day: 'numeric',
                month: 'short',
                hour: '2-digit',
                minute: '2-digit',
              }).format(new Date(first.effectiveAt))}
        </span>
      </button>
      {pending.length > 0 ? (
        <div className="home-review-card__sessions">
          <span className="home-review-card__label">
            Sessioni non registrate
          </span>
          {mainPending && pending.length > 1 ? (
            <p id={hintId} className="home-review-card__hint">
              Registra prima la Sessione attività. «Non svolta» include tutte le
              secondarie.
            </p>
          ) : null}
          <ul
            className={hasMain ? 'has-main' : undefined}
            aria-label={`Sessioni da verificare: ${first.title}`}
            tabIndex={0}
          >
            {pending.map((item) => {
              const key = item.plannedScheduleRef ?? 'main';
              const name =
                item.plannedScheduleRef === null
                  ? 'Sessione attività'
                  : settings?.rows.find(
                      (row) => row.scheduleRef === item.plannedScheduleRef,
                    )?.name || reviewSessionName(item);
              return (
                <li
                  key={key}
                  className={
                    hasMain && item.plannedScheduleRef !== null
                      ? 'is-secondary'
                      : undefined
                  }
                >
                  <span className="home-review-card__session-name">{name}</span>
                  <div className="home-review-card__actions">
                    <button
                      type="button"
                      disabled={
                        busy !== null ||
                        (mainPending && item.plannedScheduleRef !== null)
                      }
                      aria-describedby={
                        mainPending && item.plannedScheduleRef !== null
                          ? hintId
                          : undefined
                      }
                      aria-busy={busy === key}
                      aria-label={`Non svolta: ${name}`}
                      onClick={() => void markAbsent(item)}
                    >
                      Non svolta
                    </button>
                    <button
                      type="button"
                      disabled={
                        busy !== null ||
                        (mainPending && item.plannedScheduleRef !== null)
                      }
                      aria-describedby={
                        mainPending && item.plannedScheduleRef !== null
                          ? hintId
                          : undefined
                      }
                      aria-label={`Registra: ${name}`}
                      onClick={(event) =>
                        onOpen(
                          first.subjectRef,
                          first.title,
                          event.currentTarget,
                        )
                      }
                    >
                      Registra
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}
      {children}
      {error ? (
        <p className="home-review-card__error" role="alert">
          {error}
        </p>
      ) : null}
    </article>
  );
}
