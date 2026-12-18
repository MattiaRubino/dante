import { SessionEditorAttempt } from '@dante/api-client';
import { useEffect, useState } from 'react';
import { createWebFetch } from '../../platform/api/web-fetch';
import {
  parsePlannedSessions,
  type PlannedSessionStructure,
} from './activity-planned-sessions-card-detail';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';
import {
  formatSeconds,
  measures,
  meetsCriterion,
  sessionValues,
  timeUnit,
  type Metric,
  type AttemptTiming,
} from './objective-measure';
import type { ObjectiveView } from './remote-reality-objective-data-source';

type Facts = {
  owner: string;
  structure: PlannedSessionStructure;
  attempts: AttemptTiming[];
};
export function useSessionFacts(owner: string | null) {
  const [facts, setFacts] = useState<Facts | null | 'error'>(null);
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    if (!owner) return;
    const webFetch = createWebFetch(globalThis.fetch);
    const base = '/api/v1/temporal/activities/' + encodeURIComponent(owner);
    let current: AbortController | undefined;
    const refresh = () => {
      current?.abort();
      current = new AbortController();
      const { signal } = current;
      const read = async (path: string): Promise<unknown> => {
        const response = await webFetch(base + path, {
          cache: 'no-store',
          signal,
        });
        if (!response.ok) throw new Error();
        return response.json();
      };
      void Promise.all([read('/children'), read('/sessions/editor')])
        .then(([structure, attempts]) => {
          if (signal.aborted) return;
          if (!Array.isArray(attempts)) throw new Error();
          setFacts({
            owner,
            structure: parsePlannedSessions(structure, owner),
            attempts: attempts.map((row: unknown) =>
              SessionEditorAttempt.parse(row),
            ),
          });
          setNow(Date.now());
        })
        .catch(() => {
          if (!signal.aborted) setFacts('error');
        });
    };
    refresh();
    const unsubscribe = subscribeTemporalTimelineInvalidation(
      refresh,
      `activity:${owner}`,
    );
    window.addEventListener('dante:session-changed', refresh);
    return () => {
      current?.abort();
      unsubscribe();
      window.removeEventListener('dante:session-changed', refresh);
    };
  }, [owner]);
  const live =
    !!facts &&
    facts !== 'error' &&
    facts.owner === owner &&
    facts.attempts.some((row) => row.ended_at === null);
  useEffect(() => {
    if (!live) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [live]);
  return {
    facts: facts === 'error' || facts?.owner === owner ? facts : null,
    now,
  };
}

export function SessionObjective({
  objective,
  source,
  state,
  target,
}: Readonly<{
  objective: ObjectiveView;
  source: { metric: Metric; slot: number };
  state: ReturnType<typeof useSessionFacts>;
  target: string;
}>) {
  const { facts, now } = state;
  const { metric, slot } = source;
  const data = facts === 'error' ? null : facts;
  const row = data?.structure.rows.find((item) => item.order === slot);
  const ref = slot === 0 ? null : row?.scheduleRef;
  const name = slot === 0 ? 'Sessione attività' : row?.name;
  const skipped =
    ref !== undefined && data?.structure.notPerformed?.includes(ref);
  const attempt = data?.attempts.find((a) => a.planned_schedule_ref === ref);
  const values = attempt && sessionValues(attempt, now);
  let status = 'Non registrata';
  if (!facts) status = 'Caricamento…';
  else if (!data || ref === undefined || (attempt && !values))
    status = 'Sessione non disponibile';
  else if (skipped) status = 'Non svolta · Non raggiunto';
  else if (values && attempt) {
    const value = values[metric];
    const display =
      metric === 'performed'
        ? ''
        : (timeUnit(objective.unitCode)
            ? formatSeconds(value)
            : String(value)) + ' · ';
    const reached = meetsCriterion(
      objective.comparatorCode,
      value,
      objective.targetValue,
      objective.targetMin,
      objective.targetMax,
    );
    status =
      display +
      (attempt.ended_at === null
        ? attempt.pause_ranges.some((p) => !p.ended_at)
          ? 'In pausa'
          : 'In corso'
        : reached
          ? 'Raggiunto'
          : 'Non raggiunto');
  }
  return (
    <div
      className="timeline-objective-controls__item"
      data-objective-ref={objective.objectiveRef}
    >
      <div className="timeline-objective-controls__summary">
        <span
          className="timeline-objective-controls__name"
          title={objective.label}
        >
          {objective.label}
        </span>
        <em>{status}</em>
      </div>
      <div className="timeline-objective-controls__details">
        <small>
          {[name, measures[metric][0], metric !== 'performed' ? target : null]
            .filter(Boolean)
            .join(' · ')}
        </small>
      </div>
    </div>
  );
}
