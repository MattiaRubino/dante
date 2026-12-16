import { fetchRequestBody } from '../../test-support/fetch-request';
import { describe, expect, it, vi } from 'vitest';

import { createRemoteRealityObjectiveDataSource } from './remote-reality-objective-data-source';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';

const ref = '0199a567-8888-7888-8888-012345678901';

function response(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('Objective card reads', () => {
  it('passes cancellation to the in-flight GET without affecting the next read', async () => {
    const controller = new AbortController();
    const fetchFn = vi
      .fn<typeof fetch>()
      .mockImplementationOnce((input, init) => {
        const signal = input instanceof Request ? input.signal : init?.signal;
        if (!signal) throw new Error('Missing cancellation signal');
        return new Promise<Response>((_, reject) => {
          signal.addEventListener(
            'abort',
            () => reject(new DOMException('Aborted', 'AbortError')),
            {
              once: true,
            },
          );
        });
      })
      .mockResolvedValueOnce(response([]));
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    const pending = source.listObjectives('event', ref, controller.signal);
    controller.abort();
    await expect(pending).rejects.toMatchObject({ name: 'AbortError' });
    await expect(source.listObjectives('event', ref)).resolves.toEqual([]);
    expect(fetchFn).toHaveBeenCalledTimes(2);
  });
});

describe('M2 Objective corrections', () => {
  it('refreshes Timeline card details only after an accepted batch edit', async () => {
    let accepted = false;
    const refresh = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(refresh);
    const fetchFn = vi.fn((input: RequestInfo | URL): Promise<Response> => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (uri.endsWith('/auth/session'))
        return Promise.resolve(
          response({ authenticated: true, csrf_token: 'csrf' }),
        );
      if (uri.endsWith('/objective-edits'))
        return Promise.resolve(
          accepted ? response([]) : response({ detail: 'Conflict' }, 409),
        );
      throw new Error(`Unexpected request ${uri}`);
    });
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    const edit = {
      add: [],
      revise: [],
      retire: [
        {
          objectiveRef: ref,
          operationId: 'retire:accepted',
          expectedRevision: 1,
        },
      ],
    };
    try {
      await expect(source.applyActivityEdits(ref, edit)).rejects.toThrow(
        'Conflict',
      );
      expect(refresh).not.toHaveBeenCalled();
      accepted = true;
      await source.applyActivityEdits(ref, edit);
      expect(refresh).toHaveBeenCalledTimes(1);
    } finally {
      unsubscribe();
    }
  });

  it('revises an unrecorded Objective, then records and corrects its accepted result', async () => {
    const posts: unknown[] = [];
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const uri =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (uri.endsWith('/auth/session'))
          return Promise.resolve(
            response({
              authenticated: true,
              csrf_token: 'csrf',
            }),
          );
        if (uri.endsWith('/definition') && init?.method === 'GET') {
          return Promise.resolve(
            response({
              objective_ref: ref,
              definition_revision: 2,
              label: '7 km',
              result_kind: 'quantity',
              comparator_code: 'gte',
              target_value: 7,
              target_min: null,
              target_max: null,
              unit_code: 'km',
              presentation_order: 0,
              evaluation_state_ref: null,
            }),
          );
        }
        if (uri.endsWith('/definition') && init?.method === 'PUT') {
          expect(new Headers(init.headers).get('X-Dante-CSRF')).toBe('csrf');
          posts.push(JSON.parse(fetchRequestBody(init.body)) as unknown);
          return Promise.resolve(
            response({
              objective_ref: ref,
              definition_revision: 3,
              evaluation_state_ref: null,
              assessment_code: null,
              replayed: false,
            }),
          );
        }
        if (uri.endsWith('/result') && init?.method === 'POST') {
          posts.push(JSON.parse(fetchRequestBody(init.body)) as unknown);
          return Promise.resolve(
            response(
              {
                objective_ref: ref,
                observation_ref: 'observation1',
                evaluation_state_ref: 'state1',
                assessment_code: 'satisfied',
                replayed: false,
              },
              201,
            ),
          );
        }
        if (uri.endsWith('/correction') && init?.method === 'POST') {
          posts.push(JSON.parse(fetchRequestBody(init.body)) as unknown);
          return Promise.resolve(
            response({
              objective_ref: ref,
              observation_ref: 'observation2',
              evaluation_state_ref: 'state3',
              assessment_code: 'not_satisfied',
              replayed: false,
            }),
          );
        }
        throw new Error(`Unexpected request ${uri} ${init?.method}`);
      },
    );
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    const state = await source.getDefinition(ref);
    expect(state.definitionRevision).toBe(2);
    expect(state.targetValue).toBe(7);
    await source.reviseDefinition(ref, {
      operationId: 'definition:3',
      expectedRevision: state.definitionRevision,
      label: '6 km',
      resultKind: 'quantity',
      comparatorCode: 'gte',
      targetValue: 6,
      targetMin: null,
      targetMax: null,
      unitCode: 'km',
      presentationOrder: 0,
    });
    await source.recordResult(ref, {
      operationId: 'result:initial',
      observedNumeric: 8,
    });
    await source.correctResult(ref, {
      operationId: 'result:correct',
      expectedEvaluationStateRef: 'state1',
      observedBoolean: null,
      observedNumeric: 5,
      qualitativeCode: null,
      assessmentCode: null,
    });
    expect(posts).toEqual([
      {
        operation_id: 'definition:3',
        expected_revision: 2,
        scope_code: 'only_this',
        expected_source_revision: null,
        expected_recurrence_state_ref: null,
        expected_verification_revision: null,
        verification_mode: null,
        label: '6 km',
        result_kind: 'quantity',
        comparator_code: 'gte',
        target_value: 6,
        target_min: null,
        target_max: null,
        unit_code: 'km',
        presentation_order: 0,
      },
      {
        operation_id: 'result:initial',
        observed_boolean: null,
        observed_numeric: 8,
        qualitative_code: null,
        assessment_code: null,
      },
      {
        operation_id: 'result:correct',
        expected_evaluation_state_ref: 'state1',
        observed_boolean: null,
        observed_numeric: 5,
        qualitative_code: null,
        assessment_code: null,
      },
    ]);
  });

  it('loads authoritative template origin and submits the following CAS', async () => {
    const received: unknown[] = [];
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const uri =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (uri.endsWith('/auth/session'))
          return Promise.resolve(
            response({
              authenticated: true,
              csrf_token: 'csrf',
            }),
          );
        if (uri.endsWith('/series-state') && init?.method === 'GET') {
          return Promise.resolve(
            response({
              source_native_ref: 'source-ref',
              occurrence_ref: 'occurrence-ref',
              template_slot: 0,
              source_revision: 3,
              recurrence_state_ref: 'recurrence-ref',
            }),
          );
        }
        if (uri.endsWith('/definition') && init?.method === 'PUT') {
          received.push(JSON.parse(fetchRequestBody(init.body)) as unknown);
          return Promise.resolve(
            response({
              objective_ref: ref,
              definition_revision: 4,
              source_revision: 4,
              evaluation_state_ref: null,
              assessment_code: null,
              replayed: false,
            }),
          );
        }
        throw new Error(`Unexpected URL ${uri}`);
      },
    );
    const remote = createRemoteRealityObjectiveDataSource(fetchFn);
    const state = await remote.getSeriesState(ref);
    expect(state?.templateSlot).toBe(0);
    expect(state?.sourceRevision).toBe(3);
    await remote.reviseDefinition(ref, {
      operationId: 'series:4',
      expectedRevision: 1,
      scopeCode: 'this_and_following',
      seriesState: state,
      label: '7 km',
      resultKind: 'quantity',
      comparatorCode: 'gte',
      targetValue: 7,
      targetMin: null,
      targetMax: null,
      unitCode: 'km',
      presentationOrder: 0,
    });
    expect(received).toEqual([
      expect.objectContaining({
        scope_code: 'this_and_following',
        expected_source_revision: 3,
        expected_recurrence_state_ref: 'recurrence-ref',
      }),
    ]);
  });

  it('deletes exactly one accepted result using CAS and invalidates Timeline only on success', async () => {
    const requests: Record<string, unknown>[] = [];
    let accepted = false;
    const refresh = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(refresh);
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const uri =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (uri.endsWith('/auth/session')) {
          return Promise.resolve(
            response({ authenticated: true, csrf_token: 'csrf' }),
          );
        }
        expect(uri).toBe(
          '/api/v1/temporal/objectives/' + ref + '/delete-recording',
        );
        expect(init?.method).toBe('POST');
        if (!init) throw new Error('Missing destructive HTTP request init.');
        expect(new Headers(init.headers).get('X-Dante-CSRF')).toBe('csrf');
        requests.push(
          JSON.parse(fetchRequestBody(init.body)) as Record<string, unknown>,
        );
        return Promise.resolve(
          accepted
            ? response({ objective_ref: ref, removed_observations: 2 })
            : response({ detail: 'La valutazione corrente è cambiata.' }, 409),
        );
      },
    );
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    try {
      await expect(
        source.deleteRecordedResult(ref, 'stale-state'),
      ).rejects.toThrow('La valutazione corrente è cambiata.');
      expect(refresh).not.toHaveBeenCalled();
      accepted = true;
      expect(await source.deleteRecordedResult(ref, 'current-state')).toBe(2);
      expect(requests).toEqual([
        { expected_evaluation_state_ref: 'stale-state' },
        { expected_evaluation_state_ref: 'current-state' },
      ]);
      expect(refresh).toHaveBeenCalledTimes(1);
    } finally {
      unsubscribe();
    }
  });

  it('refuses a malformed success body instead of claiming a result was deleted', async () => {
    const fetchFn = vi.fn((input: RequestInfo | URL): Promise<Response> => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (uri.endsWith('/auth/session')) {
        return Promise.resolve(
          response({ authenticated: true, csrf_token: 'csrf' }),
        );
      }
      return Promise.resolve(
        response({ objective_ref: 'wrong', removed_observations: 0 }),
      );
    });
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    await expect(
      source.deleteRecordedResult(ref, 'current-state'),
    ).rejects.toThrow('Eliminazione registrazione non coerente.');
  });

  it('does not convert a correction conflict into a false success', async () => {
    const fetchFn = vi.fn((input: RequestInfo | URL): Promise<Response> => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (uri.endsWith('/auth/session'))
        return Promise.resolve(
          response({
            authenticated: true,
            csrf_token: 'csrf',
          }),
        );
      return Promise.resolve(
        response({ detail: 'Current state changed' }, 409),
      );
    });
    const source = createRemoteRealityObjectiveDataSource(fetchFn);
    await expect(
      source.correctResult(ref, {
        operationId: 'result:conflict',
        expectedEvaluationStateRef: 'old',
        observedBoolean: true,
        observedNumeric: null,
        qualitativeCode: null,
        assessmentCode: null,
      }),
    ).rejects.toThrow('Current state changed');
  });
});
