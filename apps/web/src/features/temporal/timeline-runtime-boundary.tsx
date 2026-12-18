import {
  Temporal,
  detectDeviceTimeZone,
  validateNamedTimeZone,
  type PlainDate,
} from '@dante/time';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { useTranslation } from 'react-i18next';

import './timeline-runtime-boundary.css';

import { systemTemporalIdFactory, type TemporalIdFactory } from './model';
import { createRemoteTemporalScheduleDataSource } from './remote-schedule-data-source';
import { createRemoteTemporalTimelineDataSource } from './remote-timeline-read';
import type {
  TemporalScheduleDataSource,
  TemporalScheduleRevisionRequest,
  TemporalScheduleRevisionResult,
  TemporalScheduleUnscheduleRequest,
  TemporalScheduleUnscheduleResult,
  TemporalScheduleUnscheduleUndoRequest,
  TemporalScheduleUnscheduleUndoResult,
} from './schedule-data-source';
import {
  invalidateTemporalPlanningRead,
  invalidateTemporalTimelineRead,
  subscribeTemporalTimelineInvalidation,
} from './timeline-invalidation';
import {
  projectTimelineWindowInZone,
  sameTimelineTimeZone,
  readTimelineViewZonePreference,
  saveTimelineViewZonePreference,
} from './timeline-view-zone';
import type {
  TemporalTimelineDataSource,
  TemporalTimelineWindow,
  TemporalTimelineWindowRequest,
  TemporalTimelineWindowCheckpointResult,
} from './timeline-read';

const INITIAL_WINDOW_PAST_DAYS = 7;
const INITIAL_WINDOW_FUTURE_DAYS = 35;
const PRIORITY_WINDOW_FUTURE_DAYS = 3;
const RETAIN_WINDOW_PAST_DAYS = 3;
const RETAIN_WINDOW_FUTURE_DAYS = 4;

export type TemporalTimelineRuntimeState =
  | Readonly<{ status: 'loading' }>
  | Readonly<{
      status: 'ready';
      effectiveZoneId: string;
      window: TemporalTimelineWindow | null;
    }>
  | Readonly<{ status: 'error' }>;

export type TemporalTimelineRuntimeContextValue = Readonly<{
  state: TemporalTimelineRuntimeState;
  refresh: () => void;
  /** null means automatic; a named zone affects presentation only. */
  viewZoneId: string | null;
  setViewZoneId: (zoneId: string | null) => void;
  reviseSchedule: (
    request: Omit<TemporalScheduleRevisionRequest, 'operationId'>,
  ) => Promise<TemporalScheduleRevisionResult>;
  unscheduleSchedule: (
    request: Omit<TemporalScheduleUnscheduleRequest, 'operationId'>,
  ) => Promise<TemporalScheduleUnscheduleResult>;
  undoScheduleUnschedule: (
    request: Omit<TemporalScheduleUnscheduleUndoRequest, 'operationId'>,
  ) => Promise<TemporalScheduleUnscheduleUndoResult>;
}>;

type TemporalTimelineReadAttempt = Readonly<{
  request: TemporalTimelineWindowRequest;
  priorityRequest: TemporalTimelineWindowRequest;
  source: TemporalTimelineDataSource;
  priorityOperationId: string | null;
  fullOperationId: string | null;
  retryRevision: number;
}>;

type TemporalTimelineSettledState =
  | Readonly<{
      attempt: TemporalTimelineReadAttempt;
      status: 'ready';
      window: TemporalTimelineWindow;
    }>
  | Readonly<{
      attempt: TemporalTimelineReadAttempt;
      status: 'error';
    }>;

type TemporalTimelineRuntimeBoundaryProps = Readonly<{
  children: ReactNode;
  viewedDateIso?: string | undefined;
  dataSource?: TemporalTimelineDataSource | undefined;
  scheduleDataSource?: TemporalScheduleDataSource | undefined;
  ids?: TemporalIdFactory | undefined;
  mode?: string | undefined;
}>;

const TemporalTimelineRuntimeContext =
  createContext<TemporalTimelineRuntimeContextValue | null>(null);

export function useOptionalTemporalTimelineRuntime(): TemporalTimelineRuntimeContextValue | null {
  return useContext(TemporalTimelineRuntimeContext);
}

export function useTemporalTimelineRuntime(): TemporalTimelineRuntimeContextValue {
  const value = useContext(TemporalTimelineRuntimeContext);
  if (value === null) {
    throw new Error(
      'useTemporalTimelineRuntime must be used inside TemporalTimelineRuntimeBoundary.',
    );
  }
  return value;
}

function resolveAnchorDate(viewedDateIso: string | undefined): PlainDate {
  if (viewedDateIso !== undefined) {
    try {
      return Temporal.PlainDate.from(viewedDateIso);
    } catch {
      // Route/view state is defensive: an invalid external date must not poison
      // the authenticated temporal read. Fall back to the device-local today.
    }
  }

  const zoneId = detectDeviceTimeZone();
  return Temporal.Now.zonedDateTimeISO(zoneId).toPlainDate();
}

// A zero occurrence count alone can still involve a current source or replay.
// Only an exact source-free checkpoint skipped the per-source write loop.
function hasNoRecurrenceSources(
  checkpoint: TemporalTimelineWindowCheckpointResult,
  range: TemporalTimelineWindowRequest,
): boolean {
  return (
    checkpoint.startDate === range.startDate &&
    checkpoint.endDateExclusive === range.endDateExclusive &&
    checkpoint.sourceCount === 0 &&
    checkpoint.occurrenceCount === 0 &&
    checkpoint.replayedSourceCount === 0
  );
}

function resolveRuntimeState(
  testMode: boolean,
  attempt: TemporalTimelineReadAttempt | null,
  settledState: TemporalTimelineSettledState | null,
  viewZoneId: string | null,
): TemporalTimelineRuntimeState {
  if (testMode) {
    return {
      status: 'ready',
      effectiveZoneId: viewZoneId ?? 'Etc/UTC',
      window: null,
    };
  }
  if (settledState?.attempt !== attempt) {
    // Refreshes of the same window keep the last accepted Timeline visible
    // until the new authoritative read settles. A different date range or
    // source cannot borrow that window's truth.
    if (
      settledState?.status !== 'ready' ||
      attempt === null ||
      settledState.attempt.source !== attempt.source ||
      settledState.attempt.request.startDate !== attempt.request.startDate ||
      settledState.attempt.request.endDateExclusive !==
        attempt.request.endDateExclusive
    ) {
      return { status: 'loading' };
    }
  }
  if (settledState.status === 'ready') {
    // A new view zone is visible synchronously from the already loaded
    // canonical instants. The authoritative read reconciles afterward.
    const displayZone =
      viewZoneId ??
      (settledState.attempt.request.viewZoneId
        ? detectDeviceTimeZone()
        : settledState.window.effectiveZoneId);
    const window = projectTimelineWindowInZone(
      settledState.window,
      displayZone,
    );
    return {
      status: 'ready',
      effectiveZoneId: window.effectiveZoneId,
      window,
    };
  }
  return { status: 'error' };
}

export function temporalTimelineInitialWindow(
  viewedDateIso: string | undefined,
): TemporalTimelineWindowRequest {
  const anchor = resolveAnchorDate(viewedDateIso);
  return {
    startDate: anchor.subtract({ days: INITIAL_WINDOW_PAST_DAYS }).toString(),
    endDateExclusive: anchor
      .add({ days: INITIAL_WINDOW_FUTURE_DAYS + 1 })
      .toString(),
  };
}

/** Scrolling within an already loaded window must not restart materialization. */
export function temporalTimelineWindowForView(
  viewedDateIso: string | undefined,
  previous: TemporalTimelineWindowRequest | null,
): TemporalTimelineWindowRequest {
  if (previous) {
    const viewed = resolveAnchorDate(viewedDateIso);
    const first = Temporal.PlainDate.from(previous.startDate).add({
      days: RETAIN_WINDOW_PAST_DAYS,
    });
    const last = Temporal.PlainDate.from(previous.endDateExclusive).subtract({
      days: RETAIN_WINDOW_FUTURE_DAYS,
    });
    if (
      Temporal.PlainDate.compare(viewed, first) >= 0 &&
      Temporal.PlainDate.compare(viewed, last) < 0
    ) {
      return previous;
    }
  }
  return temporalTimelineInitialWindow(viewedDateIso);
}

export function TemporalTimelineRuntimeBoundary({
  children,
  viewedDateIso,
  dataSource,
  scheduleDataSource,
  ids = systemTemporalIdFactory,
  mode = import.meta.env.MODE,
}: TemporalTimelineRuntimeBoundaryProps) {
  const { t } = useTranslation('common');
  const testMode = mode === 'test';
  const [viewZoneId, setStoredViewZoneId] = useState<string | null>(() =>
    testMode ? null : readTimelineViewZonePreference(),
  );
  const source = useMemo(
    () => dataSource ?? createRemoteTemporalTimelineDataSource(),
    [dataSource],
  );
  const mutationSource = useMemo(
    () => scheduleDataSource ?? createRemoteTemporalScheduleDataSource(),
    [scheduleDataSource],
  );
  const [windowSelection, setWindowSelection] = useState(() => ({
    viewedDateIso,
    testMode,
    request: testMode ? null : temporalTimelineInitialWindow(viewedDateIso),
  }));
  let request = windowSelection.request;
  if (
    windowSelection.viewedDateIso !== viewedDateIso ||
    windowSelection.testMode !== testMode
  ) {
    request = testMode
      ? null
      : temporalTimelineWindowForView(viewedDateIso, request);
    setWindowSelection({ viewedDateIso, testMode, request });
  }
  const viewedRequest = useMemo<TemporalTimelineWindowRequest | null>(
    () =>
      request === null || viewZoneId === null
        ? request
        : { ...request, viewZoneId },
    [request, viewZoneId],
  );
  const priorityRequest = useMemo(() => {
    if (request === null) return null;
    const anchor = Temporal.PlainDate.from(request.startDate).add({
      days: INITIAL_WINDOW_PAST_DAYS,
    });
    // The initial Timeline renders through day +3. Materialize that visible
    // range first so an early Session has its future planned source in view.
    return {
      startDate: anchor.subtract({ days: 1 }).toString(),
      endDateExclusive: anchor
        .add({ days: PRIORITY_WINDOW_FUTURE_DAYS + 1 })
        .toString(),
    };
  }, [request]);
  const [retryRevision, setRetryRevision] = useState(0);
  // A view-only zone switch must not run occurrence checkpoint/mutations.
  // Normal navigation, refresh and initial loading retain their checkpoints.
  const [viewOnlyRequestKey, setViewOnlyRequestKey] = useState<string | null>(
    null,
  );
  const setViewZoneId = useCallback(
    (zoneId: string | null) => {
      const next = zoneId === null ? null : validateNamedTimeZone(zoneId);
      saveTimelineViewZonePreference(next);
      setViewOnlyRequestKey(
        request === null
          ? null
          : `${request.startDate}/${request.endDateExclusive}/${retryRevision}`,
      );
      setStoredViewZoneId(next);
    },
    [request, retryRevision],
  );
  const readKey =
    request === null
      ? null
      : `${request.startDate}/${request.endDateExclusive}/${retryRevision}`;
  const viewOnly =
    viewOnlyRequestKey !== null && viewOnlyRequestKey === readKey;
  const attempt = useMemo<TemporalTimelineReadAttempt | null>(
    () =>
      testMode || viewedRequest === null || priorityRequest === null
        ? null
        : Object.freeze({
            request: viewedRequest,
            priorityRequest,
            source,
            priorityOperationId:
              source.checkpointWindow === undefined || viewOnly
                ? null
                : ids.operationId(),
            fullOperationId:
              source.checkpointWindow === undefined || viewOnly
                ? null
                : ids.operationId(),
            retryRevision,
          }),
    [
      ids,
      priorityRequest,
      viewedRequest,
      retryRevision,
      source,
      testMode,
      viewOnly,
    ],
  );
  const [settledState, setSettledState] =
    useState<TemporalTimelineSettledState | null>(null);

  useEffect(() => {
    if (attempt === null) {
      return;
    }

    const controller = new AbortController();
    const { signal } = controller;
    const {
      source,
      request,
      priorityRequest,
      priorityOperationId,
      fullOperationId,
    } = attempt;
    const preview = new AbortController();
    const publish = (window: TemporalTimelineWindow) => {
      if (!signal.aborted)
        setSettledState({ attempt, status: 'ready', window });
    };

    void (async () => {
      if (
        source.checkpointWindow &&
        priorityOperationId !== null &&
        fullOperationId !== null
      ) {
        // Only this attempt may use the early GET. It must never hold up a
        // checkpoint or the final authoritative read if the network stalls.
        let previewFailed = false;
        let previewZone: string | undefined;
        let expectedZone = request.viewZoneId;
        void source.loadWindow(request, preview.signal).then(
          (window) => {
            if (preview.signal.aborted) return;
            previewZone = window.effectiveZoneId;
            if (
              expectedZone &&
              !sameTimelineTimeZone(previewZone, expectedZone)
            ) {
              previewFailed = true;
              return;
            }
            publish(window);
          },
          () => {
            previewFailed = true;
          },
        );

        const priority = await source.checkpointWindow(
          { ...priorityRequest, operationId: priorityOperationId },
          signal,
        );
        if (signal.aborted) return;
        expectedZone = request.viewZoneId ?? priority.effectiveZoneId;
        if (
          previewFailed ||
          !hasNoRecurrenceSources(priority, priorityRequest) ||
          (previewZone && !sameTimelineTimeZone(previewZone, expectedZone))
        ) {
          preview.abort();
          const priorityWindow = await source.loadWindow(request, signal);
          if (signal.aborted) return;
          publish(priorityWindow);
        }

        // Even with no priority sources, a writer can introduce a series
        // before the full checkpoint. The viewing zone belongs to GET only.
        const full = await source.checkpointWindow(
          {
            startDate: request.startDate,
            endDateExclusive: request.endDateExclusive,
            operationId: fullOperationId,
          },
          signal,
        );
        if (signal.aborted) return;
        if (
          !hasNoRecurrenceSources(full, request) ||
          !sameTimelineTimeZone(priority.effectiveZoneId, full.effectiveZoneId)
        ) {
          preview.abort();
        }
      }
      const window = await source.loadWindow(request, signal);
      preview.abort();
      publish(window);
    })().catch(() => {
      preview.abort();
      if (!signal.aborted) setSettledState({ attempt, status: 'error' });
    });

    return () => {
      controller.abort();
      preview.abort();
    };
  }, [attempt]);

  const refresh = useCallback(() => {
    if (!testMode) {
      setRetryRevision((revision) => revision + 1);
    }
  }, [testMode]);

  useEffect(() => {
    if (testMode) {
      return;
    }
    return subscribeTemporalTimelineInvalidation(refresh);
  }, [refresh, testMode]);

  const reviseSchedule = useCallback(
    async (
      revision: Omit<TemporalScheduleRevisionRequest, 'operationId'>,
    ): Promise<TemporalScheduleRevisionResult> => {
      const result = await mutationSource.reviseSchedule({
        ...revision,
        operationId: ids.operationId(),
      });
      // The Session panel also depends on this placement. Notify every
      // timeline read consumer after the accepted revision, not only this view.
      invalidateTemporalTimelineRead();
      return result;
    },
    [ids, mutationSource],
  );

  const unscheduleSchedule = useCallback(
    async (
      command: Omit<TemporalScheduleUnscheduleRequest, 'operationId'>,
    ): Promise<TemporalScheduleUnscheduleResult> => {
      const result = await mutationSource.unscheduleSchedule({
        ...command,
        operationId: ids.operationId(),
      });
      invalidateTemporalPlanningRead();
      invalidateTemporalTimelineRead();
      refresh();
      return result;
    },
    [ids, mutationSource, refresh],
  );

  const undoScheduleUnschedule = useCallback(
    async (
      command: Omit<TemporalScheduleUnscheduleUndoRequest, 'operationId'>,
    ): Promise<TemporalScheduleUnscheduleUndoResult> => {
      const result = await mutationSource.undoScheduleUnschedule({
        ...command,
        operationId: ids.operationId(),
      });
      invalidateTemporalPlanningRead();
      invalidateTemporalTimelineRead();
      refresh();
      return result;
    },
    [ids, mutationSource, refresh],
  );

  const state = useMemo(
    () => resolveRuntimeState(testMode, attempt, settledState, viewZoneId),
    [testMode, attempt, settledState, viewZoneId],
  );
  const contextValue = useMemo<TemporalTimelineRuntimeContextValue>(
    () =>
      Object.freeze({
        state,
        refresh,
        viewZoneId,
        setViewZoneId,
        reviseSchedule,
        unscheduleSchedule,
        undoScheduleUnschedule,
      }),
    [
      refresh,
      reviseSchedule,
      setViewZoneId,
      state,
      viewZoneId,
      undoScheduleUnschedule,
      unscheduleSchedule,
    ],
  );

  return (
    <TemporalTimelineRuntimeContext.Provider value={contextValue}>
      <div
        className="temporal-timeline-runtime-boundary"
        data-temporal-read-state={state.status}
        data-temporal-effective-zone={
          state.status === 'ready' ? state.effectiveZoneId : undefined
        }
      >
        {children}

        {state.status === 'loading' ? (
          <div
            className="temporal-timeline-runtime-status"
            role="status"
            aria-live="polite"
          >
            {t(($) => $.common.temporalRuntime.timeline.loading)}
          </div>
        ) : null}

        {state.status === 'error' ? (
          <div
            className="temporal-timeline-runtime-status temporal-timeline-runtime-status--error"
            role="alert"
          >
            <strong>
              {t(($) => $.common.temporalRuntime.timeline.errorTitle)}
            </strong>
            <span>
              {t(($) => $.common.temporalRuntime.timeline.errorDescription)}
            </span>
            <button type="button" onClick={refresh}>
              {t(($) => $.common.temporalRuntime.timeline.retry)}
            </button>
          </div>
        ) : null}
      </div>
    </TemporalTimelineRuntimeContext.Provider>
  );
}
