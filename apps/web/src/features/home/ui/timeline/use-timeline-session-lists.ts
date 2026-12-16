import { useEffect, useMemo, useState } from 'react';

import {
  createRemoteTemporalSessionDataSource,
  TemporalSessionRemoteError,
  type TemporalSessionView,
} from '../../../temporal/remote-session-data-source';
import type { TemporalTimelineWindow } from '../../../temporal/timeline-read';

type Rows = ReadonlyMap<string, readonly TemporalSessionView[]>;
const empty: Rows = new Map();
const maxSubjects = 24;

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
    type Group = { controller: AbortController; remaining: number };
    const pending = new Map<string, Group>();
    let disposed = false;

    const load = async (refs: string[]) => {
      const group = {
        controller: new AbortController(),
        remaining: refs.length,
      };
      for (const ref of refs) {
        const previous = pending.get(ref);
        if (previous && --previous.remaining === 0) previous.controller.abort();
        pending.set(ref, group);
      }
      const signal = group.controller.signal;
      if (refs.length > 1) {
        try {
          const lists = await source.listSubjects(refs, signal);
          return refs.map((ref) => ({
            ref,
            group,
            rows: lists.get(ref) ?? null,
          }));
        } catch (error) {
          // A deleted subject can invalidate a whole group. Recover its
          // siblings independently, never retry a revoked or retired read.
          if (
            signal.aborted ||
            !(error instanceof TemporalSessionRemoteError) ||
            error.status !== 404
          ) {
            return refs.map((ref) => ({ ref, group, rows: null }));
          }
        }
      }
      return Promise.all(
        refs.map(async (ref) => {
          if (pending.get(ref) !== group) return { ref, group, rows: null };
          try {
            const rows = await source.list('activity', ref, signal);
            return { ref, group, rows };
          } catch {
            return { ref, group, rows: null };
          }
        }),
      );
    };

    // Publish a window in one render. A live change can overtake that batch
    // without waiting for other subjects or being undone by their responses.
    const read = async (refs: Iterable<string>) => {
      const keys = [...refs];
      const groups = [];
      for (let i = 0; i < keys.length; i += maxSubjects) {
        groups.push(load(keys.slice(i, i + maxSubjects)));
      }
      const results = (await Promise.all(groups)).flat();
      if (disposed) return;
      const current = results.filter(
        ({ ref, group }) => pending.get(ref) === group,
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
      for (const group of new Set(pending.values())) group.controller.abort();
    };
  }, [source, subjects, windowSnapshot]);

  return windowSnapshot && accepted?.subjects === subjects
    ? accepted.rows
    : empty;
}
