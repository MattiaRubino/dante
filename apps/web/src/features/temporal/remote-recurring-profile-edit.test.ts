import { fetchRequestBody } from '../../test-support/fetch-request';
import { describe, expect, it, vi } from 'vitest';

import { createRemoteRecurringProfileEdit } from './remote-recurring-profile-edit';
import { createRemoteRecurringSeriesEdit } from './remote-recurring-series-edit';

const activityRef = '0199a111-1111-7111-8111-111111111111';
const occurrenceRef = '0199a222-2222-7222-8222-222222222222';
const sourceRef = '0199a333-3333-7333-8333-333333333333';
const recurrenceStateRef = '0199a444-4444-7444-8444-444444444444';

const response = (value: unknown, status = 200): Response =>
  new Response(JSON.stringify(value), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });

describe('Structural recurring series remote contract', () => {
  it('reviews one complete source revision and accepts only its matching fingerprint', async () => {
    const bodies: Record<string, unknown>[] = [];
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const path =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (path.endsWith('/series-edit-source'))
          return Promise.resolve(
            response({
              source_native_ref: sourceRef,
              owner_kind: 'event',
              selected_date: '2027-01-02',
              edit_revision: 2,
              recurrence_state_ref: recurrenceStateRef,
              title: 'Conferenza',
              description: null,
              location: null,
              color_code: null,
              recurrence: {
                family_code: 'calendar_wall_clock',
                ordinal_weekdays: [{ weekday_number: 2, ordinal: -1 }],
              },
              structure_snapshot: {
                version: 1,
                agenda_parts: ['Introduzione'],
              },
            }),
          );
        if (path.endsWith('/auth/session'))
          return Promise.resolve(
            response({ authenticated: true, csrf_token: 'csrf' }),
          );
        if (path.endsWith('/series-edit-preview')) {
          expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('csrf');
          bodies.push(
            JSON.parse(fetchRequestBody(init?.body)) as Record<string, unknown>,
          );
          return Promise.resolve(
            response({
              source_native_ref: sourceRef,
              owner_kind: 'event',
              selected_occurrence_ref: occurrenceRef,
              target_occurrence_refs: [occurrenceRef],
              protected_occurrences: [
                {
                  occurrence_ref: '0199a555-5555-7555-8555-555555555555',
                  expected_at: '2027-01-03T08:00:00Z',
                  reason: 'registration',
                },
              ],
              new_expected_count: 1,
              fingerprint: 'a'.repeat(64),
            }),
          );
        }
        if (path.endsWith('/series-edit')) {
          bodies.push(
            JSON.parse(fetchRequestBody(init?.body)) as Record<string, unknown>,
          );
          return Promise.resolve(
            response({
              source_native_ref: sourceRef,
              recurrence_state_ref: '0199a777-7777-7777-8777-777777777777',
              superseded_count: 1,
              protected_count: 1,
              preserved_occurrence_ref: null,
            }),
          );
        }
        throw new Error(`Unexpected request ${path}`);
      },
    );
    const remote = createRemoteRecurringSeriesEdit(fetchFn);
    const source = await remote.load(occurrenceRef);
    const intent = {
      selectedRef: occurrenceRef,
      source,
      scope: 'this_and_following' as const,
      recurrence: source.recurrence,
      structure: { ...source.structure, agenda_parts: ['Nuova introduzione'] },
      profilePatch: { title: 'Nuova conferenza' },
      operationId: 'series:one',
    };
    const preview = await remote.preview(intent);
    expect(preview.protected).toHaveLength(1);
    await remote.accept(intent, preview);
    expect(bodies).toEqual([
      expect.objectContaining({
        operation_id: 'series:one',
        expected_revision: 2,
        recurrence: source.recurrence,
        structure_snapshot: intent.structure,
        profile_patch: intent.profilePatch,
      }),
      expect.objectContaining({
        operation_id: 'series:one',
        expected_preview_fingerprint: 'a'.repeat(64),
      }),
    ]);
  });
});

describe('Recurring Activity metadata edit remote contract', () => {
  it('serializes selected Event placement protection in one occurrence transaction', async () => {
    const recorded: Record<string, unknown>[] = [];
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const path =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (path.endsWith('/auth/session')) {
          return Promise.resolve(
            response({ authenticated: true, csrf_token: 'csrf' }),
          );
        }
        if (path.endsWith('/event-local-edit')) {
          recorded.push(
            JSON.parse(fetchRequestBody(init?.body)) as Record<string, unknown>,
          );
          return Promise.resolve(
            response({
              revision: 3,
              source_native_ref: sourceRef,
              selected_occurrence_ref: occurrenceRef,
              target_occurrence_refs: [occurrenceRef],
              accepted_at: '2026-11-09T09:00:00Z',
              replayed: false,
            }),
          );
        }
        throw new Error('Unexpected Event local route ' + path);
      },
    );
    const source = createRemoteRecurringProfileEdit(fetchFn);
    await source.saveEventLocal(
      {
        occurrenceRef,
        sourceRef,
        editRevision: 2,
        recurrenceStateRef,
      },
      {},
      { agendaParts: [], lifeAreaRef: null, participants: [] },
      {
        schedule: null,
        placementLock: {
          scheduleRef: sourceRef,
          locked: true,
          expectedRevision: 0,
        },
        reminder: null,
        reality: null,
        objectives: null,
      },
      'event:lock:local',
    );
    expect(recorded).toHaveLength(1);
    expect(recorded[0]?.placement_lock).toEqual({
      schedule_ref: sourceRef,
      locked: true,
      expected_revision: 0,
    });
    expect(recorded[0]?.expected_revision).toBe(2);
    expect(recorded[0]?.expected_recurrence_state_ref).toBe(recurrenceStateRef);
  });

  // Regression 2026-11-09: the selected recurring Event instance could
  // save an existing area but not create a new one; the new-area intent must
  // be part of the same /event-local-edit transaction, never a separate POST.
  // Explicit null without new_life_area means removing the inherited area.
  it.each([
    {
      scenario: 'new area',
      lifeAreaRef: null,
      newArea: { name: 'Nuova Area Occorrenza', colorCode: '#FFD600' },
    },
    {
      scenario: 'remove inherited area',
      lifeAreaRef: null,
      newArea: undefined,
    },
  ])(
    'serializes the Event-only-this Life Area intent: $scenario',
    async (scenario) => {
      const recorded: unknown[] = [];
      const fetchFn = vi.fn(
        (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
          const path =
            typeof input === 'string'
              ? input
              : input instanceof URL
                ? input.href
                : input.url;
          if (path.endsWith('/auth/session')) {
            return Promise.resolve(
              response({ authenticated: true, csrf_token: 'csrf' }),
            );
          }
          if (path.endsWith('/event-local-edit')) {
            recorded.push(JSON.parse(fetchRequestBody(init?.body)) as unknown);
            return Promise.resolve(
              response({
                selected_occurrence_ref: occurrenceRef,
                source_native_ref: sourceRef,
                target_occurrence_refs: [occurrenceRef],
                replayed: false,
              }),
            );
          }
          throw new Error('Unexpected Event local request ' + path);
        },
      );
      await createRemoteRecurringProfileEdit(fetchFn).saveEventLocal(
        {
          occurrenceRef,
          sourceRef,
          editRevision: 2,
          recurrenceStateRef,
        },
        {},
        {
          agendaParts: [],
          lifeAreaRef: scenario.lifeAreaRef,
          participants: [],
          ...(scenario.newArea ? { newArea: scenario.newArea } : {}),
        },
        {
          schedule: null,
          placementLock: null,
          reminder: null,
          reality: null,
          objectives: null,
        },
        'event:area:only-this',
      );
      expect(recorded).toHaveLength(1);
      expect(recorded[0]).toMatchObject({
        expected_revision: 2,
        structure: {
          life_area_ref: null,
          ...(scenario.newArea
            ? {
                new_life_area: {
                  name: scenario.newArea.name,
                  color_code: '#FFD600',
                },
              }
            : {}),
        },
      });
      if (!scenario.newArea) {
        const payload = recorded[0] as { structure?: Record<string, unknown> };
        expect(payload.structure).not.toHaveProperty('new_life_area');
      }
    },
  );

  it.each([occurrenceRef, null, 'changed'])(
    'verifies a speculative Activity scope against the current origin %s',
    async (origin) => {
      let finish!: (value: Response) => void;
      const fetcher = vi.fn<typeof fetch>((input) => {
        const path = input instanceof Request ? input.url : input.toString();
        if (path.endsWith('/recurrence-origin'))
          return new Promise((resolve) => {
            finish = resolve;
          });
        const selected = path.includes('/changed/') ? 'changed' : occurrenceRef;
        const state = {
          selected_occurrence_ref: selected,
          source_native_ref: sourceRef,
          edit_revision: 4,
          recurrence_state_ref: recurrenceStateRef,
        };
        return Promise.resolve(
          response(
            path.endsWith('/profile-edit-state')
              ? state
              : {
                  ...state,
                  selected_protection:
                    selected === occurrenceRef ? 'registration' : null,
                  target_occurrence_refs: [selected],
                  protected_occurrences: [],
                  fingerprint: 'a'.repeat(32),
                },
          ),
        );
      });
      const remote = createRemoteRecurringProfileEdit(fetcher);
      const choice = remote.loadActivityChoice(activityRef, occurrenceRef);
      expect(fetcher).toHaveBeenCalledTimes(3);
      finish(response({ activity_ref: activityRef, occurrence_ref: origin }));
      if (origin === null) await expect(choice).resolves.toBeNull();
      else
        await expect(choice).resolves.toMatchObject({
          context: { occurrenceRef: origin },
          selectedProtection: origin === occurrenceRef ? 'registration' : null,
        });
      expect(fetcher).toHaveBeenCalledTimes(origin === 'changed' ? 5 : 3);
    },
  );

  it('refuses a denied origin even if the hinted reads also fail', async () => {
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(response({}, 403))
      .mockRejectedValueOnce(new Error('stale hint'))
      .mockRejectedValueOnce(new Error('stale preview'));
    await expect(
      createRemoteRecurringProfileEdit(fetcher).loadActivityChoice(
        activityRef,
        occurrenceRef,
      ),
    ).rejects.toThrow('Impossibile verificare la ricorrenza');
    expect(fetcher).toHaveBeenCalledTimes(3);
  });

  it('starts both scope reads before either finishes and rejects a concurrent revision', async () => {
    let finish!: (value: Response) => void;
    const state = {
      selected_occurrence_ref: occurrenceRef,
      source_native_ref: sourceRef,
      edit_revision: 4,
      recurrence_state_ref: recurrenceStateRef,
    };
    const preview = {
      ...state,
      selected_protection: 'registration',
      target_occurrence_refs: [occurrenceRef],
      protected_occurrences: [],
      fingerprint: 'a'.repeat(32),
    };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            finish = resolve;
          }),
      )
      .mockResolvedValueOnce(response(preview))
      .mockResolvedValueOnce(
        response({ activity_ref: activityRef, occurrence_ref: occurrenceRef }),
      )
      .mockResolvedValueOnce(response(state))
      .mockResolvedValueOnce(response({ ...preview, edit_revision: 5 }));
    const remote = createRemoteRecurringProfileEdit(fetcher);
    const choice = remote.loadOccurrenceChoice(occurrenceRef);
    await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
    expect(fetcher.mock.calls[1]?.[0]).toBe(
      `/api/v1/temporal/occurrences/${occurrenceRef}/profile-edit-preview?scope_code=only_this`,
    );
    finish(response(state));
    await expect(choice).resolves.toMatchObject({
      context: { occurrenceRef, sourceRef },
      selectedProtection: 'registration',
    });
    await expect(remote.loadActivityChoice(activityRef)).rejects.toThrow(
      'Anteprima ricorrenza cambiata',
    );
    expect(fetcher).toHaveBeenCalledTimes(5);
  });

  it('uses canonical origin/state and a single idempotent scoped POST', async () => {
    const requests: Record<string, unknown>[] = [];
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const path =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (path.endsWith('/recurrence-origin'))
          return Promise.resolve(
            response({
              activity_ref: activityRef,
              occurrence_ref: occurrenceRef,
            }),
          );
        if (path.endsWith('/profile-edit-state'))
          return Promise.resolve(
            response({
              selected_occurrence_ref: occurrenceRef,
              source_native_ref: sourceRef,
              edit_revision: 4,
              recurrence_state_ref: recurrenceStateRef,
              current_profile_patch: {},
            }),
          );
        if (path.includes('/profile-edit-preview?'))
          return Promise.resolve(
            response({
              source_native_ref: sourceRef,
              edit_revision: 4,
              recurrence_state_ref: recurrenceStateRef,
              selected_protection: null,
              target_occurrence_refs: [occurrenceRef],
              protected_occurrences: [],
              fingerprint: 'a'.repeat(32),
            }),
          );
        if (path.endsWith('/auth/session'))
          return Promise.resolve(
            response({
              authenticated: true,
              csrf_token: 'csrf-token',
            }),
          );
        if (path.endsWith('/profile-edit') && init?.method === 'POST') {
          expect(new Headers(init.headers).get('X-Dante-CSRF')).toBe(
            'csrf-token',
          );
          requests.push(
            JSON.parse(fetchRequestBody(init.body)) as Record<string, unknown>,
          );
          return Promise.resolve(
            response({
              revision: 5,
              source_native_ref: sourceRef,
              selected_occurrence_ref: occurrenceRef,
              target_occurrence_refs: [occurrenceRef],
              accepted_at: '2026-10-08T12:00:00Z',
              replayed: false,
            }),
          );
        }
        if (path.endsWith('/profile'))
          return Promise.resolve(
            response({
              activity_ref: activityRef,
              title: 'Nuovo titolo',
              description: null,
              location: 'Milano',
              color_code: '#ABCDEF',
              revision: 0,
            }),
          );
        throw new Error(`Unexpected endpoint: ${path}`);
      },
    );
    const remote = createRemoteRecurringProfileEdit(fetchFn);
    const context = await remote.loadActivityContext(activityRef);
    expect(context).toEqual({
      occurrenceRef,
      sourceRef,
      editRevision: 4,
      recurrenceStateRef,
    });
    if (!context) throw new Error('Expected recurring context');
    const preview = await remote.loadPreview(context, 'this_and_following');
    const next = await remote.saveActivityProfile(
      activityRef,
      context,
      'this_and_following',
      {
        title: 'Nuovo titolo',
        description: null,
        location: 'Milano',
        colorCode: '#ABCDEF',
      },
      'operation-1',
      preview,
    );
    expect(next.title).toBe('Nuovo titolo');
    expect(requests).toEqual([
      {
        operation_id: 'operation-1',
        expected_revision: 4,
        expected_recurrence_state_ref: recurrenceStateRef,
        scope_code: 'this_and_following',
        expected_preview_fingerprint: 'a'.repeat(32),
        profile_patch: {
          title: 'Nuovo titolo',
          description: null,
          location: 'Milano',
          color_code: '#ABCDEF',
        },
      },
    ]);
    expect(fetchFn).toHaveBeenCalledTimes(6);
  });

  it('verifies Vault membership without fetching edit state or caching the origin for Edit', async () => {
    const fetchFn = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(
        response({ activity_ref: activityRef, occurrence_ref: occurrenceRef }),
      )
      .mockResolvedValueOnce(
        response({ activity_ref: activityRef, occurrence_ref: null }),
      );
    const remote = createRemoteRecurringProfileEdit(fetchFn);
    expect(await remote.loadActivityOrigin(activityRef)).toBe(occurrenceRef);
    expect(await remote.loadActivityContext(activityRef)).toBeNull();
    expect(fetchFn.mock.calls.map(([url]) => url)).toEqual(
      Array(2).fill(
        `/api/v1/temporal/activities/${activityRef}/recurrence-origin`,
      ),
    );
  });

  it('rejects unknown membership and mismatched Activity identities', async () => {
    const fetchFn = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(response({ activity_ref: activityRef }))
      .mockResolvedValueOnce(
        response({ activity_ref: sourceRef, occurrence_ref: null }),
      );
    const remote = createRemoteRecurringProfileEdit(fetchFn);
    await expect(remote.loadActivityOrigin(activityRef)).rejects.toThrow(
      'Origine ricorrente non valida',
    );
    await expect(remote.loadActivityOrigin(activityRef)).rejects.toThrow(
      'Identità dell’attività non coerente',
    );
  });

  it('does not present a recurrence scope for a one-off Activity', async () => {
    const fetchFn = vi.fn(() =>
      Promise.resolve(
        response({
          activity_ref: activityRef,
          occurrence_ref: null,
        }),
      ),
    );
    const remote = createRemoteRecurringProfileEdit(fetchFn);
    expect(await remote.loadActivityContext(activityRef)).toBeNull();
    expect(fetchFn).toHaveBeenCalledTimes(1);
  });

  it('does not treat a conflict as success and does not re-read a false result', async () => {
    const fetchFn = vi.fn(
      (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const path =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (path.endsWith('/auth/session'))
          return Promise.resolve(
            response({
              authenticated: true,
              csrf_token: 'token',
            }),
          );
        if (path.endsWith('/profile-edit') && init?.method === 'POST') {
          return Promise.resolve(
            response({ code: 'temporal.recurrence_edit.conflict' }, 409),
          );
        }
        throw new Error(`Unexpected call ${path}`);
      },
    );
    const remote = createRemoteRecurringProfileEdit(fetchFn);
    await expect(
      remote.saveActivityProfile(
        activityRef,
        { occurrenceRef, sourceRef, editRevision: 4, recurrenceStateRef },
        'only_this',
        {
          title: 'Corretto',
          description: null,
          location: null,
          colorCode: null,
        },
        'same-op',
      ),
    ).rejects.toThrow('ricorrenza');
    expect(fetchFn).toHaveBeenCalledTimes(2);
  });
});
