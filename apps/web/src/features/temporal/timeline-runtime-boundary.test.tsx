import { Temporal } from '@dante/time';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';

import { i18n } from '../../bootstrap/i18n';
import { createDeterministicTemporalIdFactory } from './model';
import { createRemoteTemporalTimelineDataSource } from './remote-timeline-read';
import {
  fetchRequestBody,
  fetchRequestUrl,
} from '../../test-support/fetch-request';
import { TIMELINE_VIEW_ZONE_STORAGE_KEY } from './timeline-view-zone';
import type {
  TemporalScheduleDataSource,
  TemporalScheduleRevisionRequest,
  TemporalScheduleUnscheduleRequest,
} from './schedule-data-source';
import type {
  TemporalTimelineDataSource,
  TemporalTimelineWindow,
  TemporalTimelineWindowCheckpointResult,
} from './timeline-read';
import {
  invalidateTemporalTimelineRead,
  subscribeTemporalTimelineInvalidation,
} from './timeline-invalidation';
import {
  TemporalTimelineRuntimeBoundary,
  useTemporalTimelineRuntime,
} from './timeline-runtime-boundary';

beforeAll(async () => {
  await i18n.changeLanguage('it');
});

afterEach(() => {
  cleanup();
  window.localStorage.removeItem(TIMELINE_VIEW_ZONE_STORAGE_KEY);
});

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

function emptyWindow(): TemporalTimelineWindow {
  return {
    kind: 'empty',
    startDate: '2026-08-28',
    endDateExclusive: '2026-10-10',
    effectiveZoneId: 'Europe/Rome',
  };
}

const SCHEDULE_REF = '0199a8c0-5e72-7bc0-8ad0-a2f403f5617d';
const MATERIAL_STATE_REF = '0199a8c0-5e73-7bc0-8ad0-a2f403f5617d';
const NEXT_MATERIAL_STATE_REF = '0199a8c0-5e74-7bc0-8ad0-a2f403f5617d';

function RevisionProbe() {
  const { reviseSchedule } = useTemporalTimelineRuntime();
  const request: Omit<TemporalScheduleRevisionRequest, 'operationId'> = {
    scheduleRef: SCHEDULE_REF,
    expectedPlacementMaterialStateRef: MATERIAL_STATE_REF,
    placement: {
      kind: 'floating-local-interval',
      startsLocalAt: Temporal.PlainDateTime.from('2026-09-09T14:00'),
      endsLocalAt: Temporal.PlainDateTime.from('2026-09-09T15:00'),
    },
  };
  return (
    <button type="button" onClick={() => void reviseSchedule(request)}>
      revise
    </button>
  );
}

function UnscheduleProbe() {
  const { unscheduleSchedule, undoScheduleUnschedule } =
    useTemporalTimelineRuntime();
  const request: Omit<TemporalScheduleUnscheduleRequest, 'operationId'> = {
    scheduleRef: SCHEDULE_REF,
    expectedPlacementMaterialStateRef: MATERIAL_STATE_REF,
  };
  return (
    <>
      <button type="button" onClick={() => void unscheduleSchedule(request)}>
        unschedule
      </button>
      <button
        type="button"
        onClick={() =>
          void undoScheduleUnschedule({
            scheduleRef: SCHEDULE_REF,
            unscheduleOperationId: 'b02-d:operation:1',
          })
        }
      >
        undo-unschedule
      </button>
    </>
  );
}

function ZoneProbe() {
  const { state, viewZoneId, setViewZoneId } = useTemporalTimelineRuntime();
  return (
    <>
      <span data-testid="view-zone">
        {state.status === 'ready' ? state.effectiveZoneId : state.status}
      </span>
      <span data-testid="stored-view-zone">{viewZoneId ?? 'auto'}</span>
      <button type="button" onClick={() => setViewZoneId('Asia/Tokyo')}>
        Tokyo
      </button>
      <button type="button" onClick={() => setViewZoneId('America/New_York')}>
        New York
      </button>
      <button type="button" onClick={() => setViewZoneId(null)}>
        Automatic
      </button>
    </>
  );
}

function RefreshProbe() {
  const { state, refresh } = useTemporalTimelineRuntime();
  return (
    <>
      <span data-testid="read-state">{state.status}</span>
      <button type="button" onClick={refresh}>
        refresh
      </button>
    </>
  );
}

describe('TemporalTimelineRuntimeBoundary', () => {
  it('keeps the same authoritative window while scrolling two days forward', async () => {
    const checkpointWindow = vi.fn<
      NonNullable<TemporalTimelineDataSource['checkpointWindow']>
    >((request) =>
      Promise.resolve({
        ...request,
        effectiveZoneId: 'Europe/Rome',
        sourceCount: 1,
        occurrenceCount: 1,
        replayedSourceCount: 0,
      }),
    );
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(
      (request) =>
        Promise.resolve({
          kind: 'empty',
          ...request,
          effectiveZoneId: 'Europe/Rome',
        }),
    );
    const source = { checkpointWindow, loadWindow };
    const ids = createDeterministicTemporalIdFactory('window-scroll');
    const renderForDate = (date: string) => (
      <TemporalTimelineRuntimeBoundary
        viewedDateIso={date}
        dataSource={source}
        ids={ids}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>
    );
    const { rerender } = render(renderForDate('2026-11-03'));
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(3));
    expect(checkpointWindow).toHaveBeenCalledTimes(2);

    rerender(renderForDate('2026-11-05'));
    expect(screen.getByTestId('read-state').textContent).toBe('ready');
    expect(checkpointWindow).toHaveBeenCalledTimes(2);
    expect(loadWindow).toHaveBeenCalledTimes(3);

    rerender(renderForDate('2026-12-10'));
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(6));
    expect(checkpointWindow).toHaveBeenCalledTimes(4);
  });

  it('checkpoints the visible day first, then reconciles the complete window', async () => {
    const order: string[] = [];
    const priority = deferred<{
      startDate: string;
      endDateExclusive: string;
      effectiveZoneId: string;
      sourceCount: number;
      occurrenceCount: number;
      replayedSourceCount: number;
    }>();
    const full =
      deferred<
        Awaited<
          ReturnType<
            NonNullable<TemporalTimelineDataSource['checkpointWindow']>
          >
        >
      >();
    const checkpointWindow = vi.fn<
      NonNullable<TemporalTimelineDataSource['checkpointWindow']>
    >((request) => {
      order.push('checkpoint');
      return (
        request.startDate === '2026-09-03' ? priority.promise : full.promise
      ).then((result) => {
        order.push('checkpoint-complete');
        return result;
      });
    });
    const initialWindow = deferred<TemporalTimelineWindow>();
    let readCount = 0;
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() => {
      order.push('read');
      readCount += 1;
      return readCount === 1
        ? initialWindow.promise
        : Promise.resolve(emptyWindow());
    });

    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={{ checkpointWindow, loadWindow }}
        ids={createDeterministicTemporalIdFactory('b06-d')}
        mode="production"
      >
        <div>product-shell</div>
      </TemporalTimelineRuntimeBoundary>,
    );

    expect(checkpointWindow).toHaveBeenCalledWith(
      {
        operationId: 'b06-d:operation:1',
        startDate: '2026-09-03',
        endDateExclusive: '2026-09-08',
      },
      expect.any(AbortSignal),
    );
    expect(loadWindow).toHaveBeenCalledTimes(1);
    await act(async () => {
      initialWindow.resolve(emptyWindow());
      await initialWindow.promise;
    });
    expect(screen.getByText('product-shell')).toBeTruthy();
    expect(
      document.querySelector('[data-temporal-read-state="ready"]'),
    ).toBeTruthy();

    await act(async () => {
      priority.resolve({
        startDate: '2026-09-03',
        endDateExclusive: '2026-09-08',
        effectiveZoneId: 'Europe/Rome',
        sourceCount: 2,
        occurrenceCount: 7,
        replayedSourceCount: 0,
      });
      await priority.promise;
    });

    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(checkpointWindow).toHaveBeenCalledTimes(2));
    expect(checkpointWindow).toHaveBeenLastCalledWith(
      {
        operationId: 'b06-d:operation:2',
        startDate: '2026-08-28',
        endDateExclusive: '2026-10-10',
      },
      expect.any(AbortSignal),
    );
    await act(async () => {
      full.resolve({
        startDate: '2026-08-28',
        endDateExclusive: '2026-10-10',
        effectiveZoneId: 'Europe/Rome',
        sourceCount: 2,
        occurrenceCount: 7,
        replayedSourceCount: 0,
      });
      await full.promise;
    });
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(3));
    expect(order).toEqual([
      'read',
      'checkpoint',
      'checkpoint-complete',
      'read',
      'checkpoint',
      'checkpoint-complete',
      'read',
    ]);
  });

  it('does not let a late pre-checkpoint read overwrite the reconciled window', async () => {
    const first = deferred<TemporalTimelineWindow>();
    const loadWindow = vi
      .fn<TemporalTimelineDataSource['loadWindow']>()
      .mockImplementationOnce(() => first.promise)
      .mockResolvedValueOnce(emptyWindow())
      .mockResolvedValueOnce(emptyWindow());
    const source: TemporalTimelineDataSource = {
      checkpointWindow: vi.fn().mockResolvedValue({}),
      loadWindow,
    };
    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={source}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(3));
    await waitFor(() =>
      expect(screen.getByTestId('read-state').textContent).toBe('ready'),
    );
    await act(async () => {
      first.resolve({ ...emptyWindow(), effectiveZoneId: 'Etc/UTC' });
      await first.promise;
    });
    expect(
      document
        .querySelector('[data-temporal-read-state="ready"]')
        ?.getAttribute('data-temporal-effective-zone'),
    ).toBe('Europe/Rome');
  });

  it('fails closed if checkpoint fails after an early accepted read', async () => {
    const checkpoint = deferred<{
      startDate: string;
      endDateExclusive: string;
      effectiveZoneId: string;
      sourceCount: number;
      occurrenceCount: number;
      replayedSourceCount: number;
    }>();
    const source: TemporalTimelineDataSource = {
      checkpointWindow: () => checkpoint.promise,
      loadWindow: () => Promise.resolve(emptyWindow()),
    };
    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={source}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('read-state').textContent).toBe('ready'),
    );
    await act(async () => {
      checkpoint.reject(new Error('offline'));
      await checkpoint.promise.catch(() => undefined);
    });
    expect(screen.getByTestId('read-state').textContent).toBe('error');
    expect(screen.getByRole('alert').textContent).toContain(
      'Timeline non disponibile',
    );
  });

  it('fails closed if the complete checkpoint fails after the visible day is ready', async () => {
    const full =
      deferred<
        Awaited<
          ReturnType<
            NonNullable<TemporalTimelineDataSource['checkpointWindow']>
          >
        >
      >();
    const checkpointWindow = vi
      .fn<NonNullable<TemporalTimelineDataSource['checkpointWindow']>>()
      .mockResolvedValueOnce({
        startDate: '2026-09-03',
        endDateExclusive: '2026-09-08',
        effectiveZoneId: 'Europe/Rome',
        sourceCount: 1,
        occurrenceCount: 3,
        replayedSourceCount: 0,
      })
      .mockImplementationOnce(() => full.promise);
    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={{
          checkpointWindow,
          loadWindow: () => Promise.resolve(emptyWindow()),
        }}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() => expect(checkpointWindow).toHaveBeenCalledTimes(2));
    expect(screen.getByTestId('read-state').textContent).toBe('ready');

    await act(async () => {
      full.reject(new Error('full checkpoint failed'));
      await full.promise.catch(() => undefined);
    });
    expect(screen.getByTestId('read-state').textContent).toBe('error');
    expect(screen.getByRole('alert').textContent).toContain(
      'Timeline non disponibile',
    );
  });

  it('keeps the product visible while truthfully exposing an in-flight real read', async () => {
    const pending = deferred<TemporalTimelineWindow>();
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(
      () => pending.promise,
    );
    const source: TemporalTimelineDataSource = { loadWindow };
    const { container } = render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={source}
        mode="production"
      >
        <div>product-shell</div>
      </TemporalTimelineRuntimeBoundary>,
    );

    expect(screen.getByText('product-shell')).toBeTruthy();
    expect(screen.getByRole('status').textContent).toContain(
      'Caricamento timeline',
    );
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(1));

    await act(async () => {
      pending.resolve(emptyWindow());
      await pending.promise;
    });

    await waitFor(() => {
      expect(screen.queryByRole('status')).toBeNull();
    });
    expect(
      container.querySelector('[data-temporal-read-state="ready"]'),
    ).toBeTruthy();
    expect(
      container
        .querySelector('[data-temporal-read-state="ready"]')
        ?.getAttribute('data-temporal-effective-zone'),
    ).toBe('Europe/Rome');
  });

  it('keeps accepted Timeline content visible during a same-window refresh', async () => {
    const pending = deferred<TemporalTimelineWindow>();
    const loadWindow = vi
      .fn<TemporalTimelineDataSource['loadWindow']>()
      .mockResolvedValueOnce(emptyWindow())
      .mockImplementationOnce(() => pending.promise);
    const { container } = render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={{ loadWindow }}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('read-state').textContent).toBe('ready'),
    );

    fireEvent.click(screen.getByRole('button', { name: 'refresh' }));
    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(2));
    expect(screen.getByTestId('read-state').textContent).toBe('ready');
    expect(screen.queryByText('Caricamento timeline…')).toBeNull();
    expect(
      container.querySelector('[data-temporal-read-state="ready"]'),
    ).toBeTruthy();

    await act(async () => {
      pending.resolve(emptyWindow());
      await pending.promise;
    });
    expect(screen.getByTestId('read-state').textContent).toBe('ready');
  });

  it('shows a loading state when navigation requests a different date range', async () => {
    const pending = deferred<TemporalTimelineWindow>();
    const loadWindow = vi
      .fn<TemporalTimelineDataSource['loadWindow']>()
      .mockResolvedValueOnce(emptyWindow())
      .mockImplementationOnce(() => pending.promise);
    const source: TemporalTimelineDataSource = { loadWindow };
    const renderBoundary = (viewedDateIso: string) => (
      <TemporalTimelineRuntimeBoundary
        viewedDateIso={viewedDateIso}
        dataSource={source}
        mode="production"
      >
        <RefreshProbe />
      </TemporalTimelineRuntimeBoundary>
    );
    const view = render(renderBoundary('2026-09-04'));
    await waitFor(() =>
      expect(screen.getByTestId('read-state').textContent).toBe('ready'),
    );

    view.rerender(renderBoundary('2026-10-10'));
    expect(screen.getByTestId('read-state').textContent).toBe('loading');
    expect(screen.getByRole('status').textContent).toContain(
      'Caricamento timeline',
    );
    await act(async () => {
      pending.resolve(emptyWindow());
      await pending.promise;
    });
  });

  it('surfaces backend failure instead of replacing it with fake Timeline success', async () => {
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() =>
      Promise.reject(new Error('offline')),
    );
    const source: TemporalTimelineDataSource = { loadWindow };

    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={source}
        mode="production"
      >
        <div>product-shell</div>
      </TemporalTimelineRuntimeBoundary>,
    );

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Timeline non disponibile');
    expect(alert.textContent).toContain('Nessun dato finto');
    expect(screen.getByText('product-shell')).toBeTruthy();
  });

  it('retries the same governed read only after an explicit user retry', async () => {
    const first = deferred<TemporalTimelineWindow>();
    const loadWindow = vi
      .fn<TemporalTimelineDataSource['loadWindow']>()
      .mockImplementationOnce(() => first.promise)
      .mockImplementationOnce(() => Promise.resolve(emptyWindow()));
    const source: TemporalTimelineDataSource = { loadWindow };

    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        dataSource={source}
        mode="production"
      >
        <div>product-shell</div>
      </TemporalTimelineRuntimeBoundary>,
    );

    await act(async () => {
      first.reject(new Error('offline'));
      await first.promise.catch(() => undefined);
    });
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(loadWindow).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole('button', { name: 'Riprova' }));

    await waitFor(() => {
      expect(loadWindow).toHaveBeenCalledTimes(2);
      expect(screen.queryByRole('alert')).toBeNull();
    });
  });

  it('generates one operation id and reloads authoritative truth once after revision', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() =>
      Promise.resolve(emptyWindow()),
    );
    const dataSource: TemporalTimelineDataSource = { loadWindow };
    const reviseSchedule = vi.fn<TemporalScheduleDataSource['reviseSchedule']>(
      (request) => {
        if (request.placement.kind !== 'floating-local-interval') {
          return Promise.reject(
            new Error('Expected floating-local placement.'),
          );
        }
        return Promise.resolve({
          scheduleRef: request.scheduleRef,
          previousPlacementMaterialStateRef:
            request.expectedPlacementMaterialStateRef,
          placementMaterialStateRef: NEXT_MATERIAL_STATE_REF,
          placement: request.placement,
          replayed: false,
        });
      },
    );
    const scheduleDataSource: TemporalScheduleDataSource = {
      reviseSchedule,
      unscheduleSchedule: vi.fn(() =>
        Promise.reject(new Error('not expected')),
      ),
      undoScheduleUnschedule: vi.fn(() =>
        Promise.reject(new Error('not expected')),
      ),
    };

    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-09"
        dataSource={dataSource}
        scheduleDataSource={scheduleDataSource}
        ids={createDeterministicTemporalIdFactory('b02-c')}
        mode="production"
      >
        <RevisionProbe />
      </TemporalTimelineRuntimeBoundary>,
    );

    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(1));
    fireEvent.click(screen.getByRole('button', { name: 'revise' }));

    await waitFor(() => {
      expect(reviseSchedule).toHaveBeenCalledWith({
        operationId: 'b02-c:operation:1',
        scheduleRef: SCHEDULE_REF,
        expectedPlacementMaterialStateRef: MATERIAL_STATE_REF,
        placement: {
          kind: 'floating-local-interval',
          startsLocalAt: Temporal.PlainDateTime.from('2026-09-09T14:00'),
          endsLocalAt: Temporal.PlainDateTime.from('2026-09-09T15:00'),
        },
      });
      expect(loadWindow).toHaveBeenCalledTimes(2);
      expect(invalidated).toHaveBeenCalledTimes(1);
    });
    unsubscribe();
  });

  it('keeps frozen UI regression tests explicitly outside the real transport path', () => {
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() =>
      Promise.resolve(emptyWindow()),
    );
    const source: TemporalTimelineDataSource = { loadWindow };

    render(
      <TemporalTimelineRuntimeBoundary dataSource={source} mode="test">
        <div>fixture-product-shell</div>
      </TemporalTimelineRuntimeBoundary>,
    );

    expect(screen.getByText('fixture-product-shell')).toBeTruthy();
    expect(screen.queryByRole('status')).toBeNull();
    expect(screen.queryByRole('alert')).toBeNull();
    expect(loadWindow).not.toHaveBeenCalled();
  });

  it('uses fresh operation ids and reloads Timeline once for unschedule and Undo', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() =>
      Promise.resolve(emptyWindow()),
    );
    const unscheduleSchedule = vi.fn<
      TemporalScheduleDataSource['unscheduleSchedule']
    >((request) =>
      Promise.resolve({
        scheduleRef: request.scheduleRef,
        previousPlacementMaterialStateRef:
          request.expectedPlacementMaterialStateRef,
        unscheduleOperationId: request.operationId,
        replayed: false,
      }),
    );
    const undoScheduleUnschedule = vi.fn<
      TemporalScheduleDataSource['undoScheduleUnschedule']
    >((request) =>
      Promise.resolve({
        scheduleRef: request.scheduleRef,
        restoredFromPlacementMaterialStateRef: MATERIAL_STATE_REF,
        placementMaterialStateRef: NEXT_MATERIAL_STATE_REF,
        placement: {
          kind: 'floating-local-interval',
          startsLocalAt: Temporal.PlainDateTime.from('2026-09-09T10:00'),
          endsLocalAt: Temporal.PlainDateTime.from('2026-09-09T11:00'),
        },
        replayed: false,
      }),
    );
    const scheduleDataSource: TemporalScheduleDataSource = {
      reviseSchedule: vi.fn(() => Promise.reject(new Error('not expected'))),
      unscheduleSchedule,
      undoScheduleUnschedule,
    };

    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-09"
        dataSource={{ loadWindow }}
        scheduleDataSource={scheduleDataSource}
        ids={createDeterministicTemporalIdFactory('b02-d')}
        mode="production"
      >
        <UnscheduleProbe />
      </TemporalTimelineRuntimeBoundary>,
    );

    await waitFor(() => expect(loadWindow).toHaveBeenCalledTimes(1));
    fireEvent.click(screen.getByRole('button', { name: 'unschedule' }));
    await waitFor(() => {
      expect(unscheduleSchedule).toHaveBeenCalledWith({
        operationId: 'b02-d:operation:1',
        scheduleRef: SCHEDULE_REF,
        expectedPlacementMaterialStateRef: MATERIAL_STATE_REF,
      });
      expect(loadWindow).toHaveBeenCalledTimes(2);
      expect(invalidated).toHaveBeenCalledTimes(1);
    });

    fireEvent.click(screen.getByRole('button', { name: 'undo-unschedule' }));
    await waitFor(() => {
      expect(undoScheduleUnschedule).toHaveBeenCalledWith({
        operationId: 'b02-d:operation:2',
        scheduleRef: SCHEDULE_REF,
        unscheduleOperationId: 'b02-d:operation:1',
      });
      expect(loadWindow).toHaveBeenCalledTimes(3);
      expect(invalidated).toHaveBeenCalledTimes(2);
    });
    unsubscribe();
  });

  it('updates the rendered timezone synchronously and performs read-only reconciliation without another checkpoint', async () => {
    const pending = deferred<TemporalTimelineWindow>();
    const checkpointWindow = vi.fn<
      NonNullable<TemporalTimelineDataSource['checkpointWindow']>
    >((request) =>
      Promise.resolve({
        startDate: request.startDate,
        endDateExclusive: request.endDateExclusive,
        effectiveZoneId: 'Europe/Rome',
        sourceCount: 0,
        occurrenceCount: 0,
        replayedSourceCount: 0,
      }),
    );
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(
      (request) =>
        request.viewZoneId === 'Asia/Tokyo'
          ? pending.promise
          : Promise.resolve(emptyWindow()),
    );
    render(
      <TemporalTimelineRuntimeBoundary
        dataSource={{ checkpointWindow, loadWindow }}
        viewedDateIso="2026-09-04"
        mode="production"
      >
        <ZoneProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() => {
      expect(checkpointWindow).toHaveBeenCalledTimes(2);
      expect(screen.getByTestId('view-zone').textContent).toBe('Europe/Rome');
    });
    fireEvent.click(screen.getByRole('button', { name: 'Tokyo' }));
    expect(screen.getByTestId('view-zone').textContent).toBe('Asia/Tokyo');
    expect(screen.getByTestId('stored-view-zone').textContent).toBe(
      'Asia/Tokyo',
    );
    expect(window.localStorage.getItem(TIMELINE_VIEW_ZONE_STORAGE_KEY)).toBe(
      'Asia/Tokyo',
    );
    await waitFor(() => {
      expect(
        loadWindow.mock.calls.some(
          ([request]) => request.viewZoneId === 'Asia/Tokyo',
        ),
      ).toBe(true);
    });
    expect(checkpointWindow).toHaveBeenCalledTimes(2);

    await act(async () => {
      pending.resolve({ ...emptyWindow(), effectiveZoneId: 'Asia/Tokyo' });
      await pending.promise;
    });
    expect(screen.getByTestId('view-zone').textContent).toBe('Asia/Tokyo');

    fireEvent.click(screen.getByRole('button', { name: 'Automatic' }));
    expect(screen.getByTestId('stored-view-zone').textContent).toBe('auto');
    expect(
      window.localStorage.getItem(TIMELINE_VIEW_ZONE_STORAGE_KEY),
    ).toBeNull();
  });

  it('ignores a delayed earlier timezone response after a later selection wins', async () => {
    const tokyo = deferred<TemporalTimelineWindow>();
    const newYork = deferred<TemporalTimelineWindow>();
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(
      (request) =>
        request.viewZoneId === 'Asia/Tokyo'
          ? tokyo.promise
          : request.viewZoneId === 'America/New_York'
            ? newYork.promise
            : Promise.resolve(emptyWindow()),
    );
    render(
      <TemporalTimelineRuntimeBoundary
        dataSource={{ loadWindow }}
        viewedDateIso="2026-09-04"
        mode="production"
      >
        <ZoneProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('view-zone').textContent).toBe('Europe/Rome'),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Tokyo' }));
    await waitFor(() =>
      expect(
        loadWindow.mock.calls.some(
          ([request]) => request.viewZoneId === 'Asia/Tokyo',
        ),
      ).toBe(true),
    );
    fireEvent.click(screen.getByRole('button', { name: 'New York' }));
    expect(screen.getByTestId('view-zone').textContent).toBe(
      'America/New_York',
    );
    await waitFor(() =>
      expect(
        loadWindow.mock.calls.some(
          ([request]) => request.viewZoneId === 'America/New_York',
        ),
      ).toBe(true),
    );
    await act(async () => {
      tokyo.resolve({ ...emptyWindow(), effectiveZoneId: 'Asia/Tokyo' });
      await tokyo.promise;
    });
    expect(screen.getByTestId('view-zone').textContent).toBe(
      'America/New_York',
    );
    await act(async () => {
      newYork.resolve({
        ...emptyWindow(),
        effectiveZoneId: 'America/New_York',
      });
      await newYork.promise;
    });
    expect(screen.getByTestId('view-zone').textContent).toBe(
      'America/New_York',
    );
  });

  it('restores the previously selected IANA viewing zone immediately on a new mount', async () => {
    window.localStorage.setItem(TIMELINE_VIEW_ZONE_STORAGE_KEY, 'Asia/Tokyo');
    const loadWindow = vi.fn<TemporalTimelineDataSource['loadWindow']>(() =>
      Promise.resolve({ ...emptyWindow(), effectiveZoneId: 'Asia/Tokyo' }),
    );
    render(
      <TemporalTimelineRuntimeBoundary
        dataSource={{ loadWindow }}
        viewedDateIso="2026-09-04"
        mode="production"
      >
        <ZoneProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    expect(screen.getByTestId('stored-view-zone').textContent).toBe(
      'Asia/Tokyo',
    );
    await waitFor(() =>
      expect(loadWindow).toHaveBeenCalledWith(
        expect.objectContaining({ viewZoneId: 'Asia/Tokyo' }),
        expect.any(AbortSignal),
      ),
    );
    await waitFor(() =>
      expect(screen.getByTestId('view-zone').textContent).toBe('Asia/Tokyo'),
    );
  });
});

function occurrenceWindow(title: string): TemporalTimelineWindow {
  return {
    ...emptyWindow(),
    kind: 'window',
    items: [
      {
        kind: 'expected_occurrence',
        occurrenceRef: '0199a8c0-5e74-7bc0-8ad0-a2f403f5617d',
        sourceKind: 'routine',
        sourceNativeRef: '0199a8c0-5e75-7bc0-8ad0-a2f403f5617d',
        title,
        coordinate: {
          familyCode: 'cyclic-positional',
          generatedDate: Temporal.PlainDate.from('2026-09-04'),
          positionIndex: 1,
        },
      },
    ],
  };
}

function WindowProbe() {
  const { state } = useTemporalTimelineRuntime();
  return (
    <output data-testid="visible-window">
      {state.status === 'ready'
        ? state.window?.kind === 'window'
          ? state.window.items[0]?.title
          : 'empty'
        : state.status}
    </output>
  );
}

function controlledWindows() {
  const priority = deferred<TemporalTimelineWindowCheckpointResult>();
  const full = deferred<TemporalTimelineWindowCheckpointResult>();
  const early = deferred<TemporalTimelineWindow>();
  const intermediate = deferred<TemporalTimelineWindow>();
  const final = deferred<TemporalTimelineWindow>();
  const checkpointWindow = vi
    .fn<NonNullable<TemporalTimelineDataSource['checkpointWindow']>>()
    .mockReturnValueOnce(priority.promise)
    .mockReturnValueOnce(full.promise);
  const loadWindow = vi
    .fn<TemporalTimelineDataSource['loadWindow']>()
    .mockReturnValueOnce(early.promise)
    .mockImplementation(() =>
      checkpointWindow.mock.calls.length === 1
        ? intermediate.promise
        : final.promise,
    );
  const view = render(
    <TemporalTimelineRuntimeBoundary
      dataSource={{ checkpointWindow, loadWindow }}
      viewedDateIso="2026-09-04"
      ids={createDeterministicTemporalIdFactory('window-order')}
      mode="production"
    >
      <WindowProbe />
    </TemporalTimelineRuntimeBoundary>,
  );
  const visible = () => screen.getByTestId('visible-window').textContent;
  return {
    priority,
    full,
    early,
    intermediate,
    final,
    checkpointWindow,
    loadWindow,
    visible,
    view,
  };
}

const noSources = {
  startDate: '2026-09-03',
  endDateExclusive: '2026-09-08',
  effectiveZoneId: 'Europe/Rome',
  sourceCount: 0,
  occurrenceCount: 0,
  replayedSourceCount: 0,
};
const completeNoSources = {
  ...noSources,
  startDate: '2026-08-28',
  endDateExclusive: '2026-10-10',
};

async function deliver<T>(pending: ReturnType<typeof deferred<T>>, result: T) {
  await act(async () => {
    pending.resolve(result);
    await pending.promise;
  });
}

describe('Timeline checkpoint ordering', () => {
  it.each(['window', 'checkpoint'] as const)(
    'uses the first window with no recurrence sources when the %s finishes first',
    async (first) => {
      const {
        priority,
        full,
        early,
        final,
        checkpointWindow,
        loadWindow,
        visible,
      } = controlledWindows();
      if (first === 'window') {
        await deliver(early, emptyWindow());
        expect(visible()).toBe('empty');
      }
      await deliver(priority, noSources);
      expect(loadWindow).toHaveBeenCalledTimes(1);
      expect(checkpointWindow).toHaveBeenCalledTimes(2);
      if (first === 'checkpoint') {
        expect(visible()).toBe('loading');
        await deliver(early, emptyWindow());
      }
      expect(visible()).toBe('empty');
      expect(checkpointWindow.mock.calls.map(([r]) => r)).toEqual([
        {
          startDate: noSources.startDate,
          endDateExclusive: noSources.endDateExclusive,
          operationId: 'window-order:operation:1',
        },
        {
          startDate: completeNoSources.startDate,
          endDateExclusive: completeNoSources.endDateExclusive,
          operationId: 'window-order:operation:2',
        },
      ]);
      // Another writer may introduce a series between the two checkpoints.
      await deliver(full, {
        ...completeNoSources,
        sourceCount: 1,
        occurrenceCount: 1,
      });
      await deliver(final, occurrenceWindow('New instance'));
      expect(visible()).toBe('New instance');
      expect(loadWindow).toHaveBeenCalledTimes(2);
      expect(loadWindow.mock.calls.map(([request]) => request)).toEqual(
        Array(2).fill({
          startDate: completeNoSources.startDate,
          endDateExclusive: completeNoSources.endDateExclusive,
        }),
      );
    },
  );

  it('can show a slow first result after two source-free checkpoints without waiting for the final read', async () => {
    const { priority, full, early, final, loadWindow, visible } =
      controlledWindows();
    await deliver(priority, noSources);
    await deliver(full, completeNoSources);
    expect(loadWindow).toHaveBeenCalledTimes(2);
    await deliver(early, emptyWindow());
    expect(visible()).toBe('empty');
    await deliver(final, occurrenceWindow('Readback'));
    expect(visible()).toBe('Readback');
  });

  it('never waits for a stalled early GET or lets it overwrite final readback', async () => {
    const { priority, full, early, final, loadWindow, visible } =
      controlledWindows();
    await deliver(priority, noSources);
    await deliver(full, completeNoSources);
    await deliver(final, occurrenceWindow('Final'));
    expect(visible()).toBe('Final');
    expect(loadWindow.mock.calls[0]?.[1]?.aborted).toBe(true);
    await deliver(early, emptyWindow());
    expect(visible()).toBe('Final');
  });

  it('stops a pending first result when the full checkpoint has sources', async () => {
    const { priority, full, early, final, visible } = controlledWindows();
    await deliver(priority, noSources);
    await deliver(full, {
      ...completeNoSources,
      sourceCount: 1,
      occurrenceCount: 1,
    });
    await deliver(early, emptyWindow());
    expect(visible()).toBe('loading');
    await deliver(final, occurrenceWindow('Materialized'));
    expect(visible()).toBe('Materialized');
  });

  it.each([
    ['new instance', { sourceCount: 1, occurrenceCount: 1 }],
    ['source with no matching dates', { sourceCount: 1 }],
    ['replayed source', { sourceCount: 1, replayedSourceCount: 1 }],
    ['inconsistent counts', { occurrenceCount: 1 }],
    ['different priority range', { startDate: '2026-09-02' }],
  ] as const)('retains the intermediate GET for %s', async (_name, patch) => {
    const {
      priority,
      early,
      intermediate,
      full,
      final,
      checkpointWindow,
      loadWindow,
      visible,
    } = controlledWindows();
    await deliver(priority, { ...noSources, ...patch });
    expect(checkpointWindow).toHaveBeenCalledTimes(1);
    expect(loadWindow).toHaveBeenCalledTimes(2);
    expect(loadWindow.mock.calls[0]?.[1]?.aborted).toBe(true);
    await deliver(early, emptyWindow());
    expect(visible()).toBe('loading');
    await deliver(intermediate, occurrenceWindow('Priority'));
    expect(visible()).toBe('Priority');
    expect(checkpointWindow).toHaveBeenCalledTimes(2);
    await deliver(full, completeNoSources);
    await deliver(final, occurrenceWindow('Complete'));
    expect(visible()).toBe('Complete');
    expect(loadWindow).toHaveBeenCalledTimes(3);
  });

  it('recovers a failed first read through the priority read even if no sources exist', async () => {
    const { early, priority, intermediate, full, final, visible, loadWindow } =
      controlledWindows();
    await act(async () => {
      early.reject(new Error('offline'));
      await early.promise.catch(() => undefined);
    });
    await deliver(priority, noSources);
    await deliver(intermediate, emptyWindow());
    expect(visible()).toBe('empty');
    await deliver(full, completeNoSources);
    await deliver(final, occurrenceWindow('Complete'));
    expect(visible()).toBe('Complete');
    expect(loadWindow).toHaveBeenCalledTimes(3);
  });

  it('closes the provisional window on a failed final read and ignores delayed data', async () => {
    const { priority, early, full, final, visible } = controlledWindows();
    await deliver(priority, noSources);
    await deliver(full, completeNoSources);
    await act(async () => {
      final.reject(new Error('offline'));
      await final.promise.catch(() => undefined);
    });
    expect(visible()).toBe('error');
    await deliver(early, emptyWindow());
    expect(visible()).toBe('error');
  });

  it.each(['priority', 'full'])(
    'cannot start another GET after unmount during the %s checkpoint',
    async (stage) => {
      const {
        priority,
        full,
        intermediate,
        view,
        loadWindow,
        checkpointWindow,
      } = controlledWindows();
      if (stage === 'full') {
        await deliver(priority, { ...noSources, sourceCount: 1 });
        await deliver(intermediate, emptyWindow());
      }
      const before = loadWindow.mock.calls.length;
      view.unmount();
      expect(checkpointWindow.mock.calls.at(-1)?.[1]?.aborted).toBe(true);
      expect(loadWindow.mock.calls[0]?.[1]?.aborted).toBe(true);
      await deliver(priority, noSources);
      await deliver(full, completeNoSources);
      expect(loadWindow).toHaveBeenCalledTimes(before);
    },
  );
});

describe('Timeline generation and transport', () => {
  it('keeps viewing zone off both writes and reads the final window with the selected zone', async () => {
    window.localStorage.setItem(TIMELINE_VIEW_ZONE_STORAGE_KEY, 'Asia/Tokyo');
    const responses = [noSources, completeNoSources];
    const fetcher = vi.fn<typeof fetch>((input) => {
      const url = fetchRequestUrl(input);
      if (url === '/api/v1/auth/session')
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'token' }),
        );
      if (url === '/api/v1/temporal/occurrences/checkpoint') {
        const range = responses.shift();
        if (!range) throw new Error('Unexpected third checkpoint');
        return Promise.resolve(
          Response.json({
            start_date: range.startDate,
            end_date_exclusive: range.endDateExclusive,
            effective_zone_id: range.effectiveZoneId,
            source_count: 0,
            occurrence_count: 0,
            replayed_source_count: 0,
          }),
        );
      }
      return Promise.resolve(
        Response.json({
          kind: 'empty',
          start_date: completeNoSources.startDate,
          end_date_exclusive: completeNoSources.endDateExclusive,
          effective_zone_id: 'Asia/Tokyo',
        }),
      );
    });
    render(
      <TemporalTimelineRuntimeBoundary
        viewedDateIso="2026-09-04"
        mode="production"
        dataSource={createRemoteTemporalTimelineDataSource(
          fetcher,
          () => 'Europe/Rome',
        )}
        ids={createDeterministicTemporalIdFactory('view-order')}
      >
        <ZoneProbe />
      </TemporalTimelineRuntimeBoundary>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('view-zone').textContent).toBe('Asia/Tokyo'),
    );
    const get =
      '/api/v1/temporal/timeline/window?start_date=2026-08-28&end_date_exclusive=2026-10-10&view_zone_id=Asia%2FTokyo';
    const auth = '/api/v1/auth/session';
    const checkpoint = '/api/v1/temporal/occurrences/checkpoint';
    await waitFor(() =>
      expect(fetcher.mock.calls.map(([url]) => fetchRequestUrl(url))).toEqual([
        get,
        auth,
        checkpoint,
        auth,
        checkpoint,
        get,
      ]),
    );
    const writes = fetcher.mock.calls.filter(
      ([, init]) => init?.method === 'POST',
    );
    expect(
      writes.map(
        ([, init]) => JSON.parse(fetchRequestBody(init?.body)) as unknown,
      ),
    ).toEqual(
      [noSources, completeNoSources].map((range, i) => ({
        start_date: range.startDate,
        end_date_exclusive: range.endDateExclusive,
        operation_id: 'view-order:operation:' + (i + 1),
      })),
    );
    for (const [, init] of writes) {
      expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('token');
      expect(new Headers(init?.headers).get('X-Dante-Time-Zone')).toBe(
        'Europe/Rome',
      );
    }
  });

  it('ignores a pending early window from a different effective zone', async () => {
    const { priority, full, early, final, visible } = controlledWindows();
    await deliver(priority, noSources);
    await deliver(early, { ...emptyWindow(), effectiveZoneId: 'Asia/Tokyo' });
    expect(visible()).toBe('loading');
    await deliver(full, completeNoSources);
    await deliver(final, occurrenceWindow('Rome'));
    expect(visible()).toBe('Rome');
  });

  it('discards the previous generation on refresh while its full checkpoint is pending', async () => {
    const { priority, full, early, loadWindow, checkpointWindow, visible } =
      controlledWindows();
    await deliver(priority, noSources);
    expect(checkpointWindow).toHaveBeenCalledTimes(2);
    checkpointWindow
      .mockResolvedValueOnce(noSources)
      .mockResolvedValueOnce(completeNoSources);
    loadWindow
      .mockResolvedValueOnce(emptyWindow())
      .mockResolvedValueOnce(occurrenceWindow('Replacement'));
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() => expect(visible()).toBe('Replacement'));
    expect(loadWindow.mock.calls[0]?.[1]?.aborted).toBe(true);
    expect(checkpointWindow.mock.calls[1]?.[1]?.aborted).toBe(true);
    await deliver(early, emptyWindow());
    await deliver(full, completeNoSources);
    expect(checkpointWindow.mock.calls.map(([r]) => r.operationId)).toEqual(
      [1, 2, 3, 4].map((i) => 'window-order:operation:' + i),
    );
    expect(loadWindow).toHaveBeenCalledTimes(3);
    expect(visible()).toBe('Replacement');
  });
});
