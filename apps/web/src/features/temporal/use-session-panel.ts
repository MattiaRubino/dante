import { SessionPanelResponse, type SessionPanelRow } from '@dante/api-client';
import { Temporal, type PlainDate } from '@dante/time';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { createWebFetch } from '../../platform/api/web-fetch';
import { createRemoteTemporalSessionDataSource } from './remote-session-data-source';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';

export type SessionVisual = Readonly<{
  activity_ref: string;
  session_ref: string;
  planned_schedule_ref: string | null;
  started_at: string;
  ended_at: string | null;
  pause_ranges: readonly Readonly<{
    started_at: string;
    ended_at: string | null;
  }>[];
}>;

// Preserve the generated API schema's optional visuals (including undefined)
// without re-declaring it incompatibly under exactOptionalPropertyTypes.
export type SessionPanelSnapshot = SessionPanelResponse &
  Readonly<{
    clientReceivedAt?: number;
  }>;
export type SessionPanelCommand = 'play' | 'stop';

// Applies to both CSRF and mutation requests; no permanently disabled controls.
const boundedFetch: typeof fetch = (input, init) =>
  globalThis.fetch(input, {
    ...init,
    signal: init?.signal
      ? AbortSignal.any([init.signal, AbortSignal.timeout(12_000)])
      : AbortSignal.timeout(12_000),
  });

export const sessionPanelRowKey = (activityRef: string, row: SessionPanelRow) =>
  `${activityRef}:${row.planned_schedule_ref ?? 'activity'}:${row.execution?.session_ref ?? 'ready'}`;

export function sessionPanelReadPath(
  viewedDateIso?: string | null,
  effectiveZoneId?: string | null,
  weekView = false,
  today?: PlainDate,
): string {
  if (!viewedDateIso || !effectiveZoneId)
    return '/api/v1/temporal/session-panel';
  try {
    const day = Temporal.PlainDate.from(viewedDateIso);
    const firstDay = weekView ? day.subtract({ days: day.dayOfWeek - 1 }) : day;
    const endDay = firstDay.add({ days: weekView ? 7 : 1 });
    const currentDay = today ?? Temporal.Now.plainDateISO(effectiveZoneId);
    let start =
      Temporal.PlainDate.compare(currentDay, firstDay) < 0
        ? currentDay
        : firstDay;
    let end =
      Temporal.PlainDate.compare(currentDay, endDay) >= 0
        ? currentDay.add({ days: 1 })
        : endDay;
    start = start.subtract({ days: 1 });
    end = end.add({ days: 1 });
    // The endpoint permits at most 31 days. Distant history/future keeps a
    // bounded read around the viewed date instead of widening indefinitely.
    if (end.since(start).total('days') > 29) {
      start = firstDay.subtract({ days: 7 });
      end = endDay.add({ days: 7 });
    }
    const from = start
      .toZonedDateTime({ timeZone: effectiveZoneId, plainTime: '00:00' })
      .toInstant()
      .toString();
    const until = end
      .toZonedDateTime({ timeZone: effectiveZoneId, plainTime: '00:00' })
      .toInstant()
      .toString();
    const params = new URLSearchParams({
      visible_start_at: from,
      visible_end_at: until,
    });
    return `/api/v1/temporal/session-panel?${params}`;
  } catch {
    return '/api/v1/temporal/session-panel';
  }
}

export function useSessionPanel(
  enabled = true,
  viewedDateIso?: string | null,
  effectiveZoneId?: string | null,
  weekView = false,
) {
  const readPath = sessionPanelReadPath(
    viewedDateIso,
    effectiveZoneId,
    weekView,
  );
  const [snapshot, setSnapshot] = useState<SessionPanelSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [open, setOpen] = useState(true);
  const refreshRef = useRef<() => void>(() => undefined);
  const locks = useRef(new Set<string>());
  const readVersion = useRef(0);
  const retryReadback = useRef(false);
  const retryOperations = useRef(new Map<string, string>());
  const mounted = useRef(false);
  const source = useMemo(
    () => createRemoteTemporalSessionDataSource(boundedFetch),
    [],
  );

  useEffect(() => {
    if (!enabled) return;
    mounted.current = true;
    let disposed = false;
    let controller: AbortController | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let queued = false;
    const webFetch = createWebFetch(boundedFetch);
    const read = async () => {
      if (disposed || document.visibilityState === 'hidden') return;
      if (controller) {
        queued = true;
        return;
      }
      clearTimeout(timer);
      controller = new AbortController();
      const version = readVersion.current;
      const canRetry = retryReadback.current;
      retryReadback.current = false;
      let delay = 30_000;
      try {
        const response = await webFetch(readPath, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error('Sessioni non disponibili.');
        const next: SessionPanelSnapshot = {
          ...SessionPanelResponse.parse(await response.json()),
          clientReceivedAt: Date.now(),
        };
        if (disposed) return;
        if (version !== readVersion.current) {
          queued = true;
          return;
        }
        setSnapshot(next);
        setError(null);
        if (next.next_change_at) {
          // Server-relative scheduling avoids dependence on a skewed device clock.
          delay = Math.min(
            delay,
            Math.max(
              100,
              Date.parse(next.next_change_at) - Date.parse(next.evaluated_at),
            ),
          );
        }
      } catch {
        if (!disposed && version === readVersion.current) {
          setError('Impossibile aggiornare le sessioni. Riprova.');
          if (canRetry) queued = true;
        }
      } finally {
        controller = null;
        if (!disposed) {
          if (queued) {
            queued = false;
            timer = setTimeout(() => void read(), 0);
          } else timer = setTimeout(() => void read(), delay);
        }
      }
    };
    const refresh = () => {
      void read();
    };
    const visibility = () => {
      clearTimeout(timer);
      if (document.visibilityState !== 'hidden') refresh();
    };
    refreshRef.current = refresh;
    // A write from another surface also supersedes any in-flight panel read.
    const invalidate = () => {
      readVersion.current += 1;
      refresh();
    };
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidate);
    window.addEventListener('dante:session-changed', invalidate);
    window.addEventListener('focus', refresh);
    window.addEventListener('online', refresh);
    document.addEventListener('visibilitychange', visibility);
    refresh();
    return () => {
      disposed = true;
      mounted.current = false;
      clearTimeout(timer);
      controller?.abort();
      unsubscribe();
      window.removeEventListener('dante:session-changed', invalidate);
      window.removeEventListener('focus', refresh);
      window.removeEventListener('online', refresh);
      document.removeEventListener('visibilitychange', visibility);
      refreshRef.current = () => undefined;
    };
  }, [enabled, readPath]);

  const [commandErrors, setCommandErrors] = useState<
    Readonly<Record<string, string>>
  >({});
  const command = useCallback(
    async (
      activityRef: string,
      row: SessionPanelRow,
      action: SessionPanelCommand,
    ) => {
      const key = sessionPanelRowKey(activityRef, row);
      if (locks.current.has(key)) return;
      locks.current.add(key);
      setPending(new Set(locks.current));
      setCommandErrors((value) => ({ ...value, [key]: '' }));
      const intent = `${key}:${row.execution?.timing_material_state_ref ?? 'new'}:${action}`;
      const operationId =
        retryOperations.current.get(intent) ?? crypto.randomUUID();
      retryOperations.current.set(intent, operationId);
      try {
        const execution = row.execution;
        let result;
        if (execution) {
          const transition =
            action === 'stop'
              ? source.end
              : execution.paused
                ? source.resume
                : source.pause;
          result = await transition(
            execution.session_ref,
            execution.timing_material_state_ref,
            operationId,
          );
        } else if (action === 'play') {
          if (row.planned_schedule_ref)
            result = await source.startPlanned(
              activityRef,
              row.planned_schedule_ref,
              operationId,
            );
          else
            result = await source.start('activity', activityRef, operationId);
        }
        retryOperations.current.delete(intent);
        if (result && mounted.current) {
          const accepted = result;
          setSnapshot((value) =>
            value === null
              ? null
              : {
                  ...value,
                  groups: value.groups.flatMap((group) => {
                    if (group.activity_ref !== activityRef) return [group];
                    if (action === 'stop' && !accepted.open) {
                      // Main Stop atomically closes the entire open group;
                      // an internal Stop removes only that finished row.
                      if (row.planned_schedule_ref === null) return [];
                      const remaining = group.rows.filter(
                        (current) =>
                          sessionPanelRowKey(activityRef, current) !== key,
                      );
                      return remaining.length
                        ? [{ ...group, rows: remaining }]
                        : [];
                    }
                    return [
                      {
                        ...group,
                        rows: group.rows.map((current) =>
                          sessionPanelRowKey(activityRef, current) !== key
                            ? current
                            : {
                                ...current,
                                execution: accepted.open
                                  ? {
                                      session_ref: accepted.sessionRef,
                                      timing_material_state_ref:
                                        accepted.timingMaterialStateRef,
                                      paused: accepted.paused,
                                    }
                                  : null,
                              },
                        ),
                      },
                    ];
                  }),
                },
          );
        }
        // Our own listener also refreshes this panel. Reserve the second
        // read for recovery if the first one fails, never replay the write.
        if (mounted.current) retryReadback.current = true;
        window.dispatchEvent(
          new CustomEvent('dante:session-changed', { detail: activityRef }),
        );
        if (action === 'play' && !execution && result) {
          window.dispatchEvent(
            new CustomEvent('dante:session-started', { detail: activityRef }),
          );
        }
      } catch (cause) {
        if (mounted.current) {
          setCommandErrors((value) => ({
            ...value,
            [key]:
              cause instanceof Error
                ? cause.message
                : 'Comando non riuscito. Aggiorna e riprova.',
          }));
          // An uncertain write emits no success notification. Reconcile
          // locally and reject any read started before the response.
          readVersion.current += 1;
          refreshRef.current();
        }
      } finally {
        locks.current.delete(key);
        if (mounted.current) setPending(new Set(locks.current));
      }
    },
    [source],
  );

  return {
    snapshot,
    error,
    commandErrors,
    pending,
    open,
    setOpen,
    command,
    refresh: useCallback(() => refreshRef.current(), []),
  };
}

export type SessionPanelController = ReturnType<typeof useSessionPanel>;
