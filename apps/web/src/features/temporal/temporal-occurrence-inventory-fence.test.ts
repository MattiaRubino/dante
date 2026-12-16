import { describe, expect, it, vi } from 'vitest';

import {
  createRemoteRecurringSeriesEdit,
  SeriesConfirmationUnknownError,
} from './remote-recurring-series-edit';
import { createRemoteTemporalTimelineDataSource } from './remote-timeline-read';
import { withTemporalOccurrenceInventoryFence } from './temporal-occurrence-inventory-fence';

const SOURCE = '0199a111-1111-7111-8111-111111111111';
const SELECTED = '0199a222-2222-7222-8222-222222222222';
const STATE = '0199a333-3333-7333-8333-333333333333';
const WINDOW = {
  startDate: '2026-11-09',
  endDateExclusive: '2026-12-01',
  operationId: 'inventory-fence:window',
};
const INTENT = {
  selectedRef: SELECTED,
  source: {
    sourceRef: SOURCE,
    owner: 'routine' as const,
    selectedDate: '2026-11-16',
    editRevision: 1,
    recurrenceStateRef: STATE,
    title: 'Serie in modifica',
    description: null,
    location: null,
    colorCode: null,
    recurrence: { pattern_code: 'weekly_weekdays' },
    structure: { activity_template: {} },
  },
  scope: 'this_and_following' as const,
  recurrence: { pattern_code: 'weekly_weekdays' },
  structure: { activity_template: {} },
  profilePatch: { title: 'Titolo aggiornato' },
  operationId: 'inventory-fence:series',
};
const PREVIEW = {
  source_native_ref: SOURCE,
  owner_kind: 'routine',
  selected_occurrence_ref: SELECTED,
  fingerprint: 'a'.repeat(64),
  target_occurrence_refs: [SELECTED],
  new_expected_count: 1,
  protected_occurrences: [],
};
const CHECKPOINT = {
  start_date: WINDOW.startDate,
  end_date_exclusive: WINDOW.endDateExclusive,
  effective_zone_id: 'Europe/Rome',
  source_count: 1,
  occurrence_count: 36,
  replayed_source_count: 0,
};

function heldResponse() {
  let complete!: (response: Response) => void;
  const promise = new Promise<Response>((resolve) => {
    complete = resolve;
  });
  return { promise, complete };
}

async function flushMicrotasks(): Promise<void> {
  for (let i = 0; i < 8; i += 1) {
    await Promise.resolve();
  }
}

function requestUrl(input: RequestInfo | URL): string {
  if (typeof input === 'string') return input;
  if (input instanceof URL) return input.href;
  return input.url;
}

describe('recurring review and Timeline checkpoint admission', () => {
  it('waits for a running checkpoint before preview', async () => {
    const checkpointResponse = heldResponse();
    const calls: string[] = [];
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return checkpointResponse.promise;
      }
      if (url.endsWith('/series-edit-preview')) {
        calls.push('preview');
        return Promise.resolve(Response.json(PREVIEW));
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }

    const checkpoint = timeline.checkpointWindow(WINDOW);
    await vi.waitFor(() => expect(calls).toContain('checkpoint'));
    const preview = series.preview(INTENT);
    await flushMicrotasks();
    expect(calls).toEqual(['checkpoint']);

    checkpointResponse.complete(Response.json(CHECKPOINT));
    await expect(checkpoint).resolves.toMatchObject({ occurrenceCount: 36 });
    await expect(preview).resolves.toMatchObject({
      fingerprint: PREVIEW.fingerprint,
    });
    expect(calls).toEqual(['checkpoint', 'preview']);
  });

  it('defers checkpoint during an active series preview', async () => {
    const previewResponse = heldResponse();
    const calls: string[] = [];
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/series-edit-preview')) {
        calls.push('preview');
        return previewResponse.promise;
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return Promise.resolve(Response.json(CHECKPOINT));
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }

    const preview = series.preview(INTENT);
    await vi.waitFor(() => expect(calls).toContain('preview'));
    const checkpoint = timeline.checkpointWindow(WINDOW);
    await flushMicrotasks();
    expect(calls).toEqual(['preview']);

    previewResponse.complete(Response.json(PREVIEW));
    await expect(preview).resolves.toMatchObject({
      fingerprint: PREVIEW.fingerprint,
    });
    await expect(checkpoint).resolves.toMatchObject({ occurrenceCount: 36 });
    expect(calls).toEqual(['preview', 'checkpoint']);
  });

  it('releases subsequent operations after a failed checkpoint', async () => {
    await expect(
      withTemporalOccurrenceInventoryFence(() =>
        Promise.reject(new Error('checkpoint rejected')),
      ),
    ).rejects.toThrow('checkpoint rejected');
    await expect(
      withTemporalOccurrenceInventoryFence(() =>
        Promise.resolve('preview permitted'),
      ),
    ).resolves.toBe('preview permitted');
  });

  it('preserves HTTP 409 without silent retry or acceptance', async () => {
    const checkpointResponse = heldResponse();
    const calls: string[] = [];
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return checkpointResponse.promise;
      }
      if (url.endsWith('/series-edit')) {
        calls.push('accept');
        return Promise.resolve(
          Response.json({ detail: 'Stale series.' }, { status: 409 }),
        );
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }

    const checkpoint = timeline.checkpointWindow(WINDOW);
    await vi.waitFor(() => expect(calls).toContain('checkpoint'));
    const accepted = series.accept(INTENT, {
      fingerprint: PREVIEW.fingerprint,
      targetRefs: [SELECTED],
      newExpectedCount: 1,
      protected: [],
    });
    await flushMicrotasks();
    expect(calls).toEqual(['checkpoint']);

    checkpointResponse.complete(Response.json(CHECKPOINT));
    await checkpoint;
    await expect(accepted).rejects.toThrow(
      'La ricorrenza o una delle istanze è cambiata.',
    );
    expect(calls).toEqual(['checkpoint', 'accept']);
  });

  it.each(['offline', 'truncated', 'gateway'])(
    'retains the review for manual receipt recovery after %s delivery',
    async (failure) => {
      const sent: unknown[] = [];
      const series = createRemoteRecurringSeriesEdit((input, init) => {
        const url = requestUrl(input);
        if (url.endsWith('/auth/session'))
          return Promise.resolve(
            Response.json({
              authenticated: true,
              csrf_token: 'csrf-test',
            }),
          );
        if (url.endsWith('/series-edit-preview'))
          return Promise.resolve(Response.json(PREVIEW));
        if (!url.endsWith('/series-edit'))
          throw new Error('Unexpected request');
        sent.push(init?.body);
        if (sent.length === 1) {
          if (failure === 'offline')
            return Promise.reject(new TypeError('Network failure'));
          if (failure === 'truncated')
            return Promise.resolve(new Response('{'));
          return Promise.resolve(new Response(null, { status: 502 }));
        }
        return Promise.resolve(
          Response.json({
            source_native_ref: SOURCE,
            recurrence_state_ref: STATE,
            superseded_count: 1,
            protected_count: 0,
            preserved_occurrence_ref: null,
            replayed: true,
          }),
        );
      });
      const { review, lease } = await series.beginReview(INTENT);
      const checkpoint = vi.fn(() => Promise.resolve());
      const queued = withTemporalOccurrenceInventoryFence(checkpoint);
      try {
        await expect(
          series.accept(INTENT, review, lease),
        ).rejects.toBeInstanceOf(SeriesConfirmationUnknownError);
        expect(sent).toHaveLength(1);
        expect(checkpoint).not.toHaveBeenCalled();
        await series.accept(INTENT, review, lease);
        expect(sent).toEqual([expect.any(String), sent[0]]);
      } finally {
        lease.release();
      }
      await queued;
      expect(checkpoint).toHaveBeenCalledTimes(1);
    },
  );

  it('does not report lost delivery for an unauthenticated preflight', async () => {
    const fetchFn = vi
      .fn<typeof globalThis.fetch>()
      .mockResolvedValue(Response.json({ authenticated: false }));
    await expect(
      createRemoteRecurringSeriesEdit(fetchFn).accept(INTENT, {
        fingerprint: PREVIEW.fingerprint,
        targetRefs: [SELECTED],
        newExpectedCount: 1,
        protected: [],
      }),
    ).rejects.toThrow('Sessione non autenticata.');
    expect(fetchFn).toHaveBeenCalledTimes(1);
    expect(fetchFn.mock.calls[0]?.[0]).toBe('/api/v1/auth/session');
  });

  it('keeps the inventory fixed after preview until acceptance completes', async () => {
    const acceptedResponse = heldResponse();
    const calls: string[] = [];
    const acceptedPayload = {
      source_native_ref: SOURCE,
      recurrence_state_ref: STATE,
      superseded_count: 1,
      protected_count: 0,
      preserved_occurrence_ref: null,
      replayed: false,
    };
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/series-edit-preview')) {
        calls.push('preview');
        return Promise.resolve(Response.json(PREVIEW));
      }
      if (url.endsWith('/series-edit')) {
        calls.push('accept');
        return acceptedResponse.promise;
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return Promise.resolve(Response.json(CHECKPOINT));
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }

    const { review, lease } = await series.beginReview(INTENT);
    try {
      const checkpoint = timeline.checkpointWindow(WINDOW);
      await flushMicrotasks();
      expect(calls).toEqual(['preview']);

      const accepted = series.accept(INTENT, review, lease);
      await vi.waitFor(() => expect(calls).toContain('accept'));
      expect(calls).toEqual(['preview', 'accept']);
      acceptedResponse.complete(Response.json(acceptedPayload));
      await expect(accepted).resolves.toBeUndefined();
      await flushMicrotasks();
      expect(calls).toEqual(['preview', 'accept']);

      lease.release();
      await expect(checkpoint).resolves.toMatchObject({ occurrenceCount: 36 });
      expect(calls).toEqual(['preview', 'accept', 'checkpoint']);
    } finally {
      acceptedResponse.complete(Response.json(acceptedPayload));
      lease.release();
    }
  });

  it('unblocks queued checkpoints when the human review is cancelled', async () => {
    const calls: string[] = [];
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/series-edit-preview')) {
        calls.push('preview');
        return Promise.resolve(Response.json(PREVIEW));
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return Promise.resolve(Response.json(CHECKPOINT));
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }

    const { lease } = await series.beginReview(INTENT);
    try {
      const checkpoint = timeline.checkpointWindow(WINDOW);
      await flushMicrotasks();
      expect(calls).toEqual(['preview']);
      lease.release();
      lease.release(); // Cancel and component cleanup may both release.
      await expect(checkpoint).resolves.toMatchObject({ occurrenceCount: 36 });
      expect(calls).toEqual(['preview', 'checkpoint']);
      await expect(
        lease.run(() => Promise.resolve('stale acceptance')),
      ).rejects.toThrow('Recurring review already closed.');
    } finally {
      lease.release();
    }
  });

  it('releases the held inventory automatically on a rejected preview', async () => {
    const calls: string[] = [];
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) => {
      const url = requestUrl(input);
      if (url.endsWith('/auth/session')) {
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-test' }),
        );
      }
      if (url.endsWith('/series-edit-preview')) {
        calls.push('preview');
        return Promise.resolve(
          Response.json({ detail: 'Invalid preview.' }, { status: 409 }),
        );
      }
      if (url.endsWith('/occurrences/checkpoint')) {
        calls.push('checkpoint');
        return Promise.resolve(Response.json(CHECKPOINT));
      }
      throw new Error('Unexpected request: ' + url);
    });
    const timeline = createRemoteTemporalTimelineDataSource(
      fetchFn,
      () => 'Europe/Rome',
    );
    const series = createRemoteRecurringSeriesEdit(fetchFn);
    if (!timeline.checkpointWindow) {
      throw new Error('Checkpoint capability missing.');
    }
    await expect(series.beginReview(INTENT)).rejects.toThrow(
      'La ricorrenza o una delle istanze è cambiata.',
    );
    await expect(timeline.checkpointWindow(WINDOW)).resolves.toMatchObject({
      occurrenceCount: 36,
    });
    expect(calls).toEqual(['preview', 'checkpoint']);
  });
});
