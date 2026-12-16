import { useContext, useEffect, useMemo, useState } from 'react';
import { ActivityCardReadsContext } from './activity-card-reads';
import { createRemoteActivityEditSettings } from './remote-activity-edit-settings';

import './activity-session-card-controls.css';
import { createWebFetch } from '../../platform/api/web-fetch';

import { ActivityPlannedSessionsCardDetail } from './activity-planned-sessions-card-detail';
import {
  type TemporalSessionCapabilityDataSource,
  type SessionCaptureMode,
} from './remote-session-capability-data-source';
import { SessionSubjectControls } from './session-subject-controls';
import {
  cachedActivitySessionCapability,
  defaultActivitySessionSource,
  retainActivitySessionCardCapability,
} from './activity-session-capability-cache';

export function ActivitySessionCardControls({
  activityRef,
  label,
  interactive = true,
  showPlanned = true,
  shareCardSnapshot = false,
  variant = 'card',
  completed = false,
  visibleSessionRefs,
  locale,
  timeZone,
  source = defaultActivitySessionSource,
  onNotPerformedChange,
}: Readonly<{
  activityRef: string;
  label: string;
  interactive?: boolean;
  showPlanned?: boolean;
  shareCardSnapshot?: boolean;
  variant?: 'card' | 'inspector';
  completed?: boolean;
  visibleSessionRefs?: readonly string[];
  locale?: string;
  timeZone?: string;
  source?: TemporalSessionCapabilityDataSource;
  onNotPerformedChange?: (value: boolean) => void;
}>) {
  const [notPerformedRef, setNotPerformedRef] = useState<string | null>(null);
  const notPerformed = notPerformedRef === activityRef;
  const reads = useContext(ActivityCardReadsContext);
  useEffect(() => {
    let controller: AbortController | undefined;
    const read = (change?: Event) => {
      controller?.abort();
      controller = new AbortController();
      const { signal } = controller;
      void reads
        .marks(activityRef, change ?? 'mount', signal, async (sharedSignal) => {
          // A timed card also reads its initial edit snapshot in this commit.
          // It contains the same main mark. Session notifications always
          // require a new dedicated read, independent of card revisions.
          if (shareCardSnapshot && !change) {
            const snapshot = await reads
              .snapshot(activityRef, 0, sharedSignal, (requestSignal) =>
                createRemoteActivityEditSettings().load(
                  activityRef,
                  requestSignal,
                ),
              )
              .catch(() => null);
            if (sharedSignal.aborted) return null;
            if (snapshot?.notPerformed)
              return snapshot.notPerformed.includes(null);
          }
          const response = await createWebFetch(globalThis.fetch)(
            '/api/v1/temporal/activities/' +
              encodeURIComponent(activityRef) +
              '/sessions/not-performed',
            { signal: sharedSignal },
          );
          if (!response.ok) throw new Error('Esito non disponibile');
          const marks: unknown = await response.json();
          return Array.isArray(marks)
            ? marks.some(
                (mark: unknown) =>
                  mark !== null &&
                  typeof mark === 'object' &&
                  'planned_schedule_ref' in mark &&
                  mark.planned_schedule_ref === null,
              )
            : null;
        })
        .then((marked) => {
          if (!signal.aborted && marked !== null) {
            setNotPerformedRef(marked ? activityRef : null);
            onNotPerformedChange?.(marked);
          }
        })
        .catch(() => {});
    };
    read();
    const changed = (event: Event) => {
      if (event instanceof CustomEvent && event.detail === activityRef)
        read(event);
    };
    window.addEventListener('dante:session-changed', changed);
    return () => {
      controller?.abort();
      window.removeEventListener('dante:session-changed', changed);
    };
  }, [activityRef, onNotPerformedChange, reads, shareCardSnapshot]);
  // Returning to A after visiting B starts a new read, even with the same source.
  const policyRequest = useMemo(
    () => ({ activityRef, source }),
    [activityRef, source],
  );
  const [capability, setCapability] = useState<{
    request: typeof policyRequest;
    mode: SessionCaptureMode;
  } | null>(null);
  const mode = capability?.request === policyRequest ? capability.mode : null;

  useEffect(() => {
    const { activityRef, source } = policyRequest;
    let generation = 0;
    const release =
      source === defaultActivitySessionSource
        ? retainActivitySessionCardCapability(activityRef)
        : undefined;
    const read = () => {
      const current = ++generation;
      const pending =
        source === defaultActivitySessionSource
          ? cachedActivitySessionCapability(activityRef)
          : (source.activityMode?.(activityRef) ??
            source
              .activityEnabled(activityRef)
              .then((enabled) => (enabled ? 'live' : 'disabled')));
      void pending.then(
        (value) => {
          if (current === generation)
            setCapability({ request: policyRequest, mode: value });
        },
        () => {
          if (current === generation) {
            // Fail closed: an unread capability must never expose a runtime command.
            setCapability({ request: policyRequest, mode: 'disabled' });
          }
        },
      );
    };
    const changed = (event: Event) => {
      if (event instanceof CustomEvent && event.detail === activityRef) {
        // The accepted edit invalidates the cache before dispatching this event.
        // Do not retain the old permission while reading the new policy.
        setCapability(null);
        read();
      }
    };
    window.addEventListener(
      'dante:activity-session-capability-changed',
      changed,
    );
    read();
    return () => {
      ++generation;
      window.removeEventListener(
        'dante:activity-session-capability-changed',
        changed,
      );
      release?.();
    };
  }, [policyRequest]);

  const live = mode === 'live' || mode === 'record_and_live';

  if (variant === 'inspector' && !live) return null;
  if (completed && !showPlanned && !notPerformed) return null;

  return (
    <div
      className="timeline-activity-session-card-controls"
      data-timeline-activity-session-controls={activityRef}
    >
      {notPerformed && !onNotPerformedChange ? (
        <span>Sessione attività: non svolta</span>
      ) : null}
      {live && !completed && !notPerformed ? (
        <>
          <SessionSubjectControls
            kind="activity"
            subjectRef={activityRef}
            label={label}
            variant={variant === 'card' ? 'card' : 'detail'}
            compactRuntime
            inspectorSummary={variant === 'inspector'}
            {...(locale ? { locale } : {})}
            {...(timeZone ? { timeZone } : {})}
            interactive={interactive}
            allowLive
            {...(visibleSessionRefs === undefined
              ? {}
              : { visibleSessionRefs })}
          />
        </>
      ) : null}
      {showPlanned ? (
        <ActivityPlannedSessionsCardDetail
          activityRef={activityRef}
          visible
          variant="indicator"
        />
      ) : null}
    </div>
  );
}
