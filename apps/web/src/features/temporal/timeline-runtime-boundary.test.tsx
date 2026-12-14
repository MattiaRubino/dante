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
import { TIMELINE_VIEW_ZONE_STORAGE_KEY } from './timeline-view-zone';
import type {
  TemporalScheduleDataSource,
  TemporalScheduleRevisionRequest,
  TemporalScheduleUnscheduleRequest,
} from './schedule-data-source';
import type {
  TemporalTimelineDataSource,
  TemporalTimelineWindow,
} from './timeline-read';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';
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
