import { useEffect, useMemo, useRef, useState } from 'react';

import {
  createRemoteTemporalSessionDataSource,
  parseSessionList,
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
  initialRead?: (ref: string, signal: AbortSignal) => Promise<unknown>,
) {
  const [source] = useState(createRemoteTemporalSessionDataSource);
  const [state, setState] = useState<ListState>({
    rows: null,
    failed: false,
    receivedAt: 0,
  });
  const active = useRef<{
    kind: SessionSubjectKind;
    subjectRef: string;
    read: () => Promise<void>;
  } | null>(null);
  const ownNotification = useRef<Event | null>(null);

  useEffect(() => {
    if (!enabled) return;
    let generation = 0;
    const mount = initialRead ? new AbortController() : null;
    const read = async () => {
      const current = ++generation;
      try {
        const rows =
          current === 1 && initialRead && mount
            ? parseSessionList(await initialRead(subjectRef, mount.signal))
            : await source.list(kind, subjectRef);
        if (current === generation)
          setState({ rows, failed: false, receivedAt: Date.now() });
      } catch (error) {
        if (current !== generation) return;
        setState((previous) => ({ ...previous, failed: true }));
        throw error;
      }
    };
    active.current = { kind, subjectRef, read };
    const refresh = (event: Event) => {
      if (
        event !== ownNotification.current &&
        event instanceof CustomEvent &&
        event.detail === subjectRef
      ) {
        void read().catch(() => undefined);
      }
    };
    window.addEventListener('dante:session-changed', refresh);
    void read().catch(() => undefined);
    return () => {
      ++generation;
      mount?.abort();
      active.current = null;
      window.removeEventListener('dante:session-changed', refresh);
    };
  }, [enabled, kind, subjectRef, source, visibleSessionKey, initialRead]);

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
    // Queue the initiating control's read before the other panels compete
    // for browser connections. Only skip this exact synchronous notification.
    const current = active.current;
    const readback =
      current?.kind === kind && current.subjectRef === subjectRef
        ? current.read()
        : Promise.resolve();
    const notification = new CustomEvent('dante:session-changed', {
      detail: subjectRef,
    });
    ownNotification.current = notification;
    try {
      window.dispatchEvent(notification);
    } finally {
      ownNotification.current = null;
    }
    return readback;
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
    reload: () => active.current?.read() ?? Promise.resolve(),
  };
}

export type SubjectSessionList = ReturnType<typeof useSubjectSessionList>;
