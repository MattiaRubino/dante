import { useContext, useEffect, useState, type ReactNode } from 'react';
import {
  ActivityCardReadsContext,
  type InspectorSessionReads,
} from './activity-card-reads';

import { createWebFetch } from '../../platform/api/web-fetch';
import { subscribeTemporalPlanningInvalidation } from './timeline-invalidation';
import { useSubjectSessionList } from './use-subject-session-list';
import { SessionSubjectControls } from './session-subject-controls';
import './activity-planned-sessions-card-detail.css';

type PlannedSession = Readonly<{
  scheduleRef: string;
  name: string;
  order: number;
}>;
export type ActivityScheduleInterval = Readonly<{
  scheduleRef: string;
  order: number;
  start: string;
  end: string;
  instant: boolean;
  zoneId: string | null;
}>;

export type PlannedSessionStructure = Readonly<{
  rows: readonly PlannedSession[];
  intervals: readonly ActivityScheduleInterval[];
  independentChildren: boolean;
  notPerformed?: readonly (string | null)[];
}>;

function record(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error('Struttura Activity non valida.');
  }
  return value as Record<string, unknown>;
}

export function parsePlannedSessions(
  value: unknown,
  activityRef: string,
): PlannedSessionStructure {
  const payload = record(value);
  if (
    payload.parent_activity_ref !== activityRef ||
    !Array.isArray(payload.schedules)
  ) {
    throw new Error('Struttura Activity non valida.');
  }

  const schedules = payload.schedules.map(record);
  const placedIntervals = schedules.filter(
    (row) => row.role_code === 'interval',
  );
  const intervals = placedIntervals.flatMap(
    (row, index): ActivityScheduleInterval[] => {
      if (typeof row.schedule_ref !== 'string') return [];
      const instant =
        row.temporal_form === 'named_zone_local' ||
        row.temporal_form === 'absolute';
      const start = instant
        ? (row.resolved_start_at ?? row.starts_at)
        : row.starts_local_at;
      const end = instant
        ? (row.resolved_end_at ?? row.ends_at)
        : row.ends_local_at;
      if (typeof start !== 'string' || typeof end !== 'string') return [];
      return [
        {
          scheduleRef: row.schedule_ref,
          order:
            typeof row.presentation_order === 'number' &&
            Number.isInteger(row.presentation_order)
              ? row.presentation_order
              : index + 1,
          start,
          end,
          instant,
          zoneId: typeof row.zone_id === 'string' ? row.zone_id : null,
        },
      ];
    },
  );

  return Object.freeze({
    notPerformed: Array.isArray(payload.not_performed)
      ? payload.not_performed.filter(
          (ref): ref is string | null =>
            ref === null || typeof ref === 'string',
        )
      : [],
    // Missing / unplaced placements may not masquerade as a complete schedule.
    intervals: Object.freeze(
      intervals.length === placedIntervals.length
        ? intervals.sort((left, right) => left.order - right.order)
        : [],
    ),
    // An absent capability cannot grant independent child Play.
    independentChildren:
      payload.session_capture_mode === 'disabled' ||
      payload.session_capture_mode === 'record',
    rows: Object.freeze(
      schedules
        .filter((row) => row.role_code === 'planned')
        .map((row, index) => {
          if (typeof row.schedule_ref !== 'string') {
            throw new Error('Sessione pianificata non valida.');
          }
          const order =
            typeof row.presentation_order === 'number' &&
            Number.isInteger(row.presentation_order)
              ? row.presentation_order
              : index + 1;
          return Object.freeze({
            scheduleRef: row.schedule_ref,
            name:
              typeof row.display_name === 'string' &&
              row.display_name.trim().length > 0
                ? row.display_name
                : `Sessione ${order}`,
            order,
          });
        })
        .sort((left, right) => left.order - right.order),
    ),
  });
}

/**
 * Planned Sessions are Activity-owned planning detail, never sibling Timeline
 * cards. The compact band exposes their count; detail controls are only
 * rendered in the Activity Inspector.
 */
type PlannedSessionCardProps = Readonly<{
  activityRef: string;
  visible: boolean;
  inspectorReads?: InspectorSessionReads;
  variant?: 'detail' | 'indicator';
  locale?: string;
  timeZone?: string;
  /** Inspector-only leading content shares this component's one /children read. */
  renderInspectorLeading?: (
    intervals: readonly ActivityScheduleInterval[],
  ) => ReactNode;
}>;

export function ActivityPlannedSessionsCardDetail(
  props: PlannedSessionCardProps,
) {
  // Hidden panels unmount instead of retaining a stale prior fetch or
  // resetting state synchronously inside an effect.
  if (!props.visible) return null;
  return (
    <PlannedSessionCardContent
      key={JSON.stringify([props.activityRef, props.variant ?? 'detail'])}
      {...props}
    />
  );
}

function PlannedSessionCardContent({
  activityRef,
  visible,
  variant = 'detail',
  locale,
  timeZone,
  renderInspectorLeading,
  inspectorReads,
}: PlannedSessionCardProps) {
  const [structure, setStructure] = useState<PlannedSessionStructure | null>(
    null,
  );
  const sessionList = useSubjectSessionList(
    'activity',
    activityRef,
    variant !== 'indicator',
    undefined,
    inspectorReads?.sessions,
  );
  const { bySchedule } = sessionList;
  const [revision, setRevision] = useState(0);
  const [sessionRevision, setSessionRevision] = useState(0);
  const reads = useContext(ActivityCardReadsContext);

  useEffect(() => {
    const onChange = (event: Event) => {
      if (event instanceof CustomEvent && event.detail === activityRef) {
        setSessionRevision((value) => value + 1);
      }
    };
    window.addEventListener('dante:session-changed', onChange);
    return () => window.removeEventListener('dante:session-changed', onChange);
  }, [activityRef]);

  useEffect(
    () =>
      subscribeTemporalPlanningInvalidation(
        () => setRevision((n) => n + 1),
        `activity:${activityRef}`,
      ),
    [activityRef],
  );

  useEffect(() => {
    let cancelled = false;
    const controller = new AbortController();
    const request =
      inspectorReads && revision === 0 && sessionRevision === 0
        ? inspectorReads.structure(activityRef, controller.signal)
        : reads.structure(
            activityRef,
            `${revision}:${sessionRevision}`,
            controller.signal,
            async (signal) => {
              const response = await createWebFetch(globalThis.fetch)(
                `/api/v1/temporal/activities/${encodeURIComponent(activityRef)}/children`,
                { signal },
              );
              if (!response.ok) {
                throw new Error(
                  `Activity detail rejected (${response.status}).`,
                );
              }
              return response.json() as Promise<unknown>;
            },
          );
    void request
      .then((result) => {
        if (!cancelled) {
          setStructure(parsePlannedSessions(result, activityRef));
        }
      })
      .catch(() => {
        if (!cancelled && !controller.signal.aborted) setStructure(null);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [activityRef, visible, revision, sessionRevision, reads, inspectorReads]);

  if (!visible) return null;
  const inspectorLeading = renderInspectorLeading?.(structure?.intervals ?? []);
  if (structure === null || structure.rows.length === 0) {
    // Keep the main Session subtree mounted across planning read refresh/failure.
    return inspectorLeading === undefined ? null : <>{inspectorLeading}</>;
  }
  const { rows, independentChildren } = structure;

  if (variant === 'indicator') {
    return (
      <div
        className="timeline-activity-planned-sessions__indicator"
        data-activity-planned-sessions={activityRef}
        aria-label={`${rows.length} sessioni pianificate`}
        title={`${rows.length} sessioni pianificate`}
      >
        <span>Sessioni</span>
        <strong>{rows.length}</strong>
      </div>
    );
  }

  const mainSessions = bySchedule.get(null) ?? [];
  const mainRunning = mainSessions.some(
    (session) => session.open && !session.paused,
  );
  const mainPaused = mainSessions.some(
    (session) => session.open && session.paused,
  );
  const mainStopped =
    mainSessions.length > 0 && !mainSessions.some((session) => session.open);

  return (
    <>
      {inspectorLeading}
      <div
        className="timeline-activity-planned-sessions"
        data-activity-planned-sessions={activityRef}
      >
        <span className="timeline-activity-planned-sessions__label">
          Sessioni
        </span>
        <div
          className="timeline-activity-planned-sessions__list"
          role={rows.length > 4 ? 'region' : undefined}
          aria-label={rows.length > 4 ? 'Sessioni pianificate' : undefined}
          tabIndex={rows.length > 4 ? 0 : undefined}
        >
          {rows.map((row) => (
            <div
              className="timeline-activity-planned-sessions__row"
              key={row.scheduleRef}
            >
              <span className="timeline-activity-planned-sessions__summary">
                <span
                  className="timeline-activity-planned-sessions__name"
                  title={row.name}
                >
                  {row.name}
                </span>
              </span>
              {structure.notPerformed?.includes(row.scheduleRef) ? (
                <span>Non svolta</span>
              ) : independentChildren ||
                mainRunning ||
                mainPaused ||
                bySchedule.has(row.scheduleRef) ? (
                <SessionSubjectControls
                  kind="activity"
                  subjectRef={activityRef}
                  plannedScheduleRef={row.scheduleRef}
                  sessionList={sessionList}
                  label={row.name}
                  variant="detail"
                  compactRuntime
                  inspectorSummary
                  showUnstartedStatus
                  unstartedStatus={
                    !independentChildren && mainPaused
                      ? 'Principale in pausa'
                      : 'Non avviata'
                  }
                  playEnabled={independentChildren || mainRunning}
                  {...(locale ? { locale } : {})}
                  {...(timeZone ? { timeZone } : {})}
                />
              ) : (
                <span className="timeline-activity-planned-sessions__state">
                  {mainStopped
                    ? 'Da registrare'
                    : mainPaused
                      ? 'Principale in pausa'
                      : 'Avvia prima la principale'}
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
