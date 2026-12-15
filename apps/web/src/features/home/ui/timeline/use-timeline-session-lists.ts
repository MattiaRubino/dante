import { useEffect, useMemo, useState } from 'react';

import {
  createRemoteTemporalSessionDataSource,
  type TemporalSessionView,
} from '../../../temporal/remote-session-data-source';
import type { TemporalTimelineWindow } from '../../../temporal/timeline-read';

type Rows = ReadonlyMap<string, readonly TemporalSessionView[]>;
const empty: Rows = new Map();

// The surface supplies sorted, unique refs across timed and all-day cards.
// Group and color projections can rebuild both arrays for the same window.
export function useTimelineSessionLists(
  activityRefs: readonly string[],
  windowSnapshot: TemporalTimelineWindow | null,
) {
  const key = useMemo(
    () => JSON.stringify(windowSnapshot ? activityRefs : []),
    [activityRefs, windowSnapshot],
  );
  const subjects = useMemo(() => new Set(JSON.parse(key) as string[]), [key]);
  const [source] = useState(createRemoteTemporalSessionDataSource);
  const [accepted, setAccepted] = useState<{
    subjects: ReadonlySet<string>;
    rows: Rows;
  } | null>(null);

  useEffect(() => {
    if (!subjects.size || !windowSnapshot) return;
    const pending = new Map<string, AbortController>();
    let disposed = false;

    // Publish a window in one render. A live change can overtake that batch
    // without waiting for other subjects or being undone by their responses.
    const read = async (refs: Iterable<string>) => {
      const results = await Promise.all(
        Array.from(refs, async (ref) => {
          pending.get(ref)?.abort();
          const controller = new AbortController();
          pending.set(ref, controller);
          try {
            const rows = await source.list('activity', ref, controller.signal);
            return { ref, controller, rows };
          } catch {
            return { ref, controller, rows: null };
          }
        }),
      );
      if (disposed) return;
      const current = results.filter(
        ({ ref, controller }) => pending.get(ref) === controller,
      );
      if (!current.length) return;
      for (const { ref } of current) pending.delete(ref);
      setAccepted((previous) => {
        const rows = new Map(
          previous?.subjects === subjects ? previous.rows : empty,
        );
        for (const result of current) {
          if (result.rows === null) rows.delete(result.ref);
          else rows.set(result.ref, result.rows);
        }
        return { subjects, rows };
      });
    };

    const refresh = (event: Event) => {
      if (
        event instanceof CustomEvent &&
        typeof event.detail === 'string' &&
        event.detail
      ) {
        if (subjects.has(event.detail)) void read([event.detail]);
      } else {
        void read(subjects);
      }
    };
    // Hydration reconciles old card refs in a layout effect. Let it finish
    // before issuing requests against a newly accepted window.
    queueMicrotask(() => {
      if (!disposed)
        void read([...subjects].filter((ref) => !pending.has(ref)));
    });
    window.addEventListener('dante:session-changed', refresh);
    return () => {
      disposed = true;
      window.removeEventListener('dante:session-changed', refresh);
      for (const controller of pending.values()) controller.abort();
    };
  }, [source, subjects, windowSnapshot]);

  return windowSnapshot && accepted?.subjects === subjects
    ? accepted.rows
    : empty;
}
