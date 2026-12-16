import { useEffect, useMemo, useRef, useState } from 'react';

import {
  createRemoteTemporalSessionDataSource,
  type SessionSubjectKind,
  type TemporalSessionView,
} from './remote-session-data-source';

type ListState = {
  rows: readonly TemporalSessionView[] | null;
  failed: boolean;
  receivedAt: number;
};

// One owner per mounted subject. Planned rows filter this same response by
// Schedule. No response is shared with another card, edit form or account.
export function useSubjectSessionList(
  kind: SessionSubjectKind,
  subjectRef: string,
  enabled: boolean,
  visibleSessionKey?: string,
) {
  const [source] = useState(createRemoteTemporalSessionDataSource);
  const [state, setState] = useState<ListState>({
    rows: null,
    failed: false,
    receivedAt: 0,
  });
  const reload = useRef<() => Promise<void>>(() => Promise.resolve());
  const readback = useRef<Promise<void>>(Promise.resolve());

  useEffect(() => {
    if (!enabled) return;
    let generation = 0;
    const read = async () => {
      const current = ++generation;
      try {
        const rows = await source.list(kind, subjectRef);
        if (current === generation)
          setState({ rows, failed: false, receivedAt: Date.now() });
      } catch (error) {
        if (current !== generation) return;
        setState((previous) => ({ ...previous, failed: true }));
        throw error;
      }
    };
    reload.current = read;
    const refresh = (event: Event) => {
      if (event instanceof CustomEvent && event.detail === subjectRef) {
        readback.current = read();
        void readback.current.catch(() => undefined);
      }
    };
    window.addEventListener('dante:session-changed', refresh);
    void read().catch(() => undefined);
    return () => {
      ++generation;
      reload.current = () => Promise.resolve();
      readback.current = Promise.resolve();
      window.removeEventListener('dante:session-changed', refresh);
    };
  }, [enabled, kind, subjectRef, source, visibleSessionKey]);

  const changed = (started?: TemporalSessionView) => {
    // An accepted Start already carries the timing token for Pause. A replay
    // or a newer observation must instead wait for authoritative readback.
    if (
      started?.open &&
      !started.replayed &&
      started.subjectNativeRef === subjectRef
    ) {
      const receivedAt = Date.now();
      setState((previous) => {
        if (
          previous !== state ||
          !previous.rows ||
          previous.failed ||
          previous.rows.some((row) => row.sessionRef === started.sessionRef)
        ) {
          return previous;
        }
        return { rows: [...previous.rows, started], failed: false, receivedAt };
      });
    }
    // dispatchEvent runs listeners synchronously. Return the read already
    // started by the notification, including for the initiating row.
    window.dispatchEvent(
      new CustomEvent('dante:session-changed', { detail: subjectRef }),
    );
    return readback.current;
  };

  const bySchedule = useMemo(() => {
    const grouped = new Map<string | null, TemporalSessionView[]>();
    for (const row of state.rows ?? []) {
      const key = row.plannedScheduleRef ?? null;
      const group = grouped.get(key);
      if (group) group.push(row);
      else grouped.set(key, [row]);
    }
    return grouped;
  }, [state.rows]);

  return {
    ...state,
    bySchedule,
    kind,
    subjectRef,
    source,
    changed,
    reload: () => reload.current(),
  };
}

export type SubjectSessionList = ReturnType<typeof useSubjectSessionList>;
