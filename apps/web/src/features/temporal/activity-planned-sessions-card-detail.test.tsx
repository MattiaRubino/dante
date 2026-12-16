import { fetchRequestUrl } from '../../test-support/fetch-request';
// @vitest-environment jsdom

import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ActivityPlannedSessionsCardDetail } from './activity-planned-sessions-card-detail';
import {
  ActivityCardReadsContext,
  createActivityCardReads,
} from './activity-card-reads';
import { invalidateTemporalPlanningRead } from './timeline-invalidation';

const ACTIVITY = '0199a8c0-6e72-7cd1-9be1-b3f51406728e';
const ENVELOPE = '0199a8c0-6e72-7cd1-9be1-b3f514067290';
const SESSION_A = '0199a8c0-6e72-7cd1-9be1-b3f514067291';
const SESSION_B = '0199a8c0-6e72-7cd1-9be1-b3f514067292';

describe('Activity planned Sessions card detail', () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('keeps the surviving interval subscribed and rejects stale children after a planning change', async () => {
    const reads = createActivityCardReads();
    const requests: { signal: AbortSignal; finish: (count: number) => void }[] =
      [];
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>(
        (_, init) =>
          new Promise<Response>((resolve) => {
            requests.push({
              signal: init!.signal!,
              finish: (count) =>
                resolve(
                  Response.json({
                    parent_activity_ref: ACTIVITY,
                    schedules: [SESSION_A, SESSION_B]
                      .slice(0, count)
                      .map((schedule_ref) => ({
                        schedule_ref,
                        role_code: 'planned',
                      })),
                  }),
                ),
            });
          }),
      ),
    );
    const cards = (ids: string[]) => (
      <ActivityCardReadsContext.Provider value={reads}>
        {ids.map((id) => (
          <ActivityPlannedSessionsCardDetail
            key={id}
            activityRef={ACTIVITY}
            visible
            variant="indicator"
          />
        ))}
      </ActivityCardReadsContext.Provider>
    );
    const view = render(cards(['one', 'two']));
    expect(requests).toHaveLength(1);
    view.rerender(cards(['two']));
    expect(requests[0]!.signal.aborted).toBe(false);
    act(() => invalidateTemporalPlanningRead());
    expect(requests[0]!.signal.aborted).toBe(true);
    expect(requests).toHaveLength(2);
    requests[1]!.finish(2);
    await screen.findByLabelText('2 sessioni pianificate');
    await act(async () => {
      requests[0]!.finish(1);
      await Promise.resolve();
    });
    expect(screen.getByLabelText('2 sessioni pianificate')).toBeTruthy();
  });

  it.each(['disabled', 'record'])(
    'renders independently startable named Sessions without a live main in %s mode',
    async (mode) => {
      const children = {
        parent_activity_ref: ACTIVITY,
        session_capture_mode: mode,
        child_guard_mode: 'none',
        schedules: [
          {
            schedule_ref: ENVELOPE,
            role_code: 'envelope',
            presentation_order: 0,
            display_name: null,
            temporal_form: 'named_zone_local',
            starts_local_at: '2026-10-04T18:00:00',
            ends_local_at: '2026-10-04T21:00:00',
          },
          {
            schedule_ref: SESSION_A,
            role_code: 'planned',
            presentation_order: 1,
            display_name: 'Teoria',
            temporal_form: 'named_zone_local',
            starts_local_at: '2026-10-04T18:00:00',
            ends_local_at: '2026-10-04T19:00:00',
          },
          {
            schedule_ref: SESSION_B,
            role_code: 'planned',
            presentation_order: 2,
            display_name: 'Esercizi',
            temporal_form: 'named_zone_local',
            starts_local_at: '2026-10-04T20:00:00',
            ends_local_at: '2026-10-04T21:00:00',
          },
        ],
        children: [],
      };
      const fetchFn = vi.fn<typeof fetch>((input) =>
        Promise.resolve(
          Response.json(
            fetchRequestUrl(input).endsWith('/sessions') ? [] : children,
          ),
        ),
      );
      vi.stubGlobal('fetch', fetchFn);

      const { container } = render(
        <ActivityPlannedSessionsCardDetail activityRef={ACTIVITY} visible />,
      );

      expect(await screen.findByText('Teoria')).toBeTruthy();
      expect(screen.getByText('Esercizi')).toBeTruthy();
      expect(screen.queryByText('18:00–19:00')).toBeNull();
      expect(screen.queryByText('20:00–21:00')).toBeNull();
      const rows = container.querySelectorAll(
        '.timeline-activity-planned-sessions__row',
      );
      expect(rows).toHaveLength(2);
      expect(
        container
          .querySelector('.timeline-activity-planned-sessions__list')
          ?.getAttribute('tabindex'),
      ).toBeNull();
      for (const row of rows) {
        expect(row.querySelector('[aria-label="Avvia"]')).not.toBeNull();
        expect(
          row.querySelector<HTMLButtonElement>('[aria-label="Termina"]')
            ?.disabled,
        ).toBe(true);
      }
      await waitFor(() =>
        expect(
          [
            ...container.querySelectorAll<HTMLButtonElement>(
              '[aria-label="Avvia"]',
            ),
          ].every((button) => !button.disabled),
        ).toBe(true),
      );
      expect(screen.queryByText('Avvia prima la principale')).toBeNull();
      expect(
        container.querySelectorAll('[data-activity-planned-sessions]'),
      ).toHaveLength(1);
      expect(
        fetchFn.mock.calls.some(([input]) =>
          fetchRequestUrl(input).includes(`/activities/${ACTIVITY}/children`),
        ),
      ).toBe(true);
    },
  );

  it('keeps the Session heading outside the keyboard-scrollable list of many rows', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) =>
        Promise.resolve(
          Response.json(
            fetchRequestUrl(input).endsWith('/sessions')
              ? []
              : {
                  parent_activity_ref: ACTIVITY,
                  session_capture_mode: 'record',
                  schedules: Array.from({ length: 7 }, (_, index) => ({
                    schedule_ref: `planned-${index}`,
                    role_code: 'planned',
                    presentation_order: index + 1,
                    display_name: `Sessione ${index + 1}`,
                  })),
                },
          ),
        ),
      ),
    );
    const { container } = render(
      <ActivityPlannedSessionsCardDetail activityRef={ACTIVITY} visible />,
    );
    expect(await screen.findByText('Sessione 7')).toBeTruthy();
    const section = container.querySelector(
      '.timeline-activity-planned-sessions',
    );
    const list = screen.getByRole('region', { name: 'Sessioni pianificate' });
    expect(section?.firstElementChild?.textContent?.trim()).toBe('Sessioni');
    expect(section?.lastElementChild).toBe(list);
    expect(list.getAttribute('tabindex')).toBe('0');
    expect(
      list.querySelectorAll('.timeline-activity-planned-sessions__row'),
    ).toHaveLength(7);
    expect(list.querySelectorAll('[aria-label="Avvia"]')).toHaveLength(7);
  });

  it('reads one canonical list for 100 independent rows per Activity change and ignores unrelated changes', async () => {
    const children = {
      parent_activity_ref: ACTIVITY,
      session_capture_mode: 'record',
      schedules: Array.from({ length: 100 }, (_, index) => ({
        schedule_ref: 'planned-' + index,
        role_code: 'planned',
        presentation_order: index + 1,
        display_name: 'Sessione ' + (index + 1),
      })),
    };
    const reads = vi.fn(() => Response.json([]));
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) =>
        Promise.resolve(
          fetchRequestUrl(input).endsWith('/sessions')
            ? reads()
            : Response.json(children),
        ),
      ),
    );
    const { container } = render(
      <ActivityPlannedSessionsCardDetail activityRef={ACTIVITY} visible />,
    );
    await act(async () => {});
    expect(container.querySelectorAll('[aria-label="Avvia"]')).toHaveLength(
      100,
    );
    expect(reads).toHaveBeenCalledTimes(1);
    for (const ref of ['unrelated', ACTIVITY]) {
      await act(async () => {
        window.dispatchEvent(
          new CustomEvent('dante:session-changed', { detail: ref }),
        );
        await Promise.resolve();
      });
      expect(reads).toHaveBeenCalledTimes(ref === ACTIVITY ? 2 : 1);
    }
    expect(container.querySelectorAll('[aria-label="Avvia"]')).toHaveLength(
      100,
    );
  });

  it('retires a late detail read when hidden and withholds independent Play until recovery', async () => {
    const children = {
      parent_activity_ref: ACTIVITY,
      session_capture_mode: 'record',
      schedules: [
        {
          schedule_ref: SESSION_A,
          role_code: 'planned',
          display_name: 'Studio',
        },
      ],
    };
    let finish!: (value: Response) => void;
    const reads = vi
      .fn<() => Promise<Response>>()
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            finish = resolve;
          }),
      )
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce(Response.json([]));
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) =>
        fetchRequestUrl(input).endsWith('/sessions')
          ? reads()
          : Promise.resolve(Response.json(children)),
      ),
    );
    const detail = (
      <ActivityPlannedSessionsCardDetail activityRef={ACTIVITY} visible />
    );
    const view = render(detail);
    const play = () =>
      screen.getByRole<HTMLButtonElement>('button', { name: 'Avvia' });
    await act(async () => {});
    expect(play().disabled).toBe(true);
    view.rerender(
      <ActivityPlannedSessionsCardDetail
        activityRef={ACTIVITY}
        visible={false}
      />,
    );
    view.rerender(detail);
    await act(async () => {});
    expect(play().disabled).toBe(true);
    await act(async () => {
      finish(Response.json([]));
      await Promise.resolve();
    });
    expect(play().disabled).toBe(true);
    await act(async () => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
      await Promise.resolve();
    });
    expect(play().disabled).toBe(false);
    expect(reads).toHaveBeenCalledTimes(3);
  });

  it('shows Play only while main is active and replaces it with review on Stop', async () => {
    let mainStopped = false;
    let mainPaused = false;
    const children = {
      parent_activity_ref: ACTIVITY,
      session_capture_mode: 'live',
      schedules: [
        {
          schedule_ref: SESSION_A,
          role_code: 'planned',
          presentation_order: 1,
          display_name: 'Teoria',
        },
        {
          schedule_ref: SESSION_B,
          role_code: 'planned',
          presentation_order: 2,
          display_name: 'Esercizi',
        },
      ],
    };
    const main = () => ({
      session_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067293',
      planned_schedule_ref: null,
      subject_native_ref: ACTIVITY,
      timing_material_state_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067294',
      started_at: '2026-10-17T19:00:00Z',
      ended_at: mainStopped ? '2026-10-17T19:05:00Z' : null,
      evaluated_at: '2026-10-17T19:05:00Z',
      open: !mainStopped,
      replayed: false,
      paused: mainPaused,
      elapsed_seconds: 300,
      active_seconds: 300,
      paused_seconds: 0,
      duration_evaluations: [],
    });
    const fetchFn = vi.fn<typeof fetch>((input) =>
      Promise.resolve(
        Response.json(
          fetchRequestUrl(input).endsWith('/sessions') ? [main()] : children,
        ),
      ),
    );
    vi.stubGlobal('fetch', fetchFn);
    const { container } = render(
      <ActivityPlannedSessionsCardDetail activityRef={ACTIVITY} visible />,
    );
    await screen.findByText('Teoria');
    await waitFor(() =>
      expect(container.querySelectorAll('[aria-label="Avvia"]')).toHaveLength(
        2,
      ),
    );

    // Paused main cannot admit a child Start either.
    mainPaused = true;
    act(() => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
    });
    expect(await screen.findAllByText('Principale in pausa')).toHaveLength(2);
    const pausedPlay = container.querySelectorAll<HTMLButtonElement>(
      '[aria-label="Avvia"]',
    );
    expect(pausedPlay).toHaveLength(2);
    expect([...pausedPlay].every((button) => button.disabled)).toBe(true);

    mainStopped = true;
    mainPaused = false;
    act(() => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
    });
    expect(await screen.findAllByText('Da registrare')).toHaveLength(2);
    expect(container.querySelectorAll('[aria-label="Avvia"]')).toHaveLength(0);
  });

  it('keeps a paused child clock and Stop while parent Pause blocks child Resume', async () => {
    let mainPaused = false;
    let childPaused = false;
    const started = '2026-10-18T09:44:00Z';
    const listed = () => [
      {
        session_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067293',
        planned_schedule_ref: null,
        subject_native_ref: ACTIVITY,
        timing_material_state_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067294',
        started_at: started,
        ended_at: null,
        evaluated_at: new Date().toISOString(),
        open: true,
        replayed: false,
        paused: mainPaused,
        elapsed_seconds: 20,
        active_seconds: 18,
        paused_seconds: 2,
        duration_evaluations: [],
      },
      {
        session_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067299',
        planned_schedule_ref: SESSION_A,
        subject_native_ref: ACTIVITY,
        timing_material_state_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067298',
        started_at: started,
        ended_at: null,
        evaluated_at: new Date().toISOString(),
        open: true,
        replayed: false,
        paused: childPaused,
        elapsed_seconds: 9,
        active_seconds: 6,
        paused_seconds: 3,
        duration_evaluations: [],
      },
    ];
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) =>
        Promise.resolve(
          Response.json(
            fetchRequestUrl(input).endsWith('/sessions')
              ? listed()
              : {
                  parent_activity_ref: ACTIVITY,
                  schedules: [
                    {
                      schedule_ref: SESSION_A,
                      role_code: 'planned',
                      display_name: 'Teoria',
                    },
                  ],
                },
          ),
        ),
      ),
    );
    const { container } = render(
      <ActivityPlannedSessionsCardDetail
        activityRef={ACTIVITY}
        visible
        timeZone="Europe/Rome"
      />,
    );
    expect(await screen.findByText('Teoria')).toBeTruthy();
    await waitFor(() =>
      expect(container.querySelector('[aria-label="Pausa"]')).not.toBeNull(),
    );

    mainPaused = true;
    childPaused = true;
    await act(async () => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
      await Promise.resolve();
    });
    expect(
      await screen.findByText('Avviata alle 11:44 · In pausa 00:00:06'),
    ).toBeTruthy();
    const resume = screen.getByRole<HTMLButtonElement>('button', {
      name: 'Riprendi',
    });
    expect(resume.disabled).toBe(true);
    expect(
      screen.getByRole<HTMLButtonElement>('button', { name: 'Termina' })
        .disabled,
    ).toBe(false);

    mainPaused = false;
    await act(async () => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
      await Promise.resolve();
    });
    await waitFor(() => expect(resume.disabled).toBe(false));
    expect(
      screen.getByText('Avviata alle 11:44 · In pausa 00:00:06'),
    ).toBeTruthy();
  });

  it('keeps a recorded internal Session as one named row with its own final timing after main Stop', async () => {
    const child = {
      session_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067299',
      planned_schedule_ref: SESSION_A,
      subject_native_ref: ACTIVITY,
      timing_material_state_ref: '0199a8c0-6e72-7cd1-9be1-b3f514067298',
      started_at: '2026-10-18T08:22:00Z',
      ended_at: '2026-10-18T08:30:00Z',
      evaluated_at: '2026-10-18T08:30:00Z',
      open: false,
      replayed: false,
      paused: false,
      elapsed_seconds: 480,
      active_seconds: 420,
      paused_seconds: 60,
      duration_evaluations: [],
    };
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) =>
        Promise.resolve(
          Response.json(
            fetchRequestUrl(input).endsWith('/sessions')
              ? [child]
              : {
                  parent_activity_ref: ACTIVITY,
                  schedules: [
                    {
                      schedule_ref: SESSION_A,
                      role_code: 'planned',
                      display_name: 'Teoria',
                    },
                  ],
                },
          ),
        ),
      ),
    );
    const { container } = render(
      <ActivityPlannedSessionsCardDetail
        activityRef={ACTIVITY}
        visible
        timeZone="Europe/Rome"
      />,
    );
    expect(await screen.findByText('Teoria')).toBeTruthy();
    expect(
      await screen.findByText('10:22–10:30 · Totale attivo 00:07:00'),
    ).toBeTruthy();
    expect(
      container.querySelectorAll('.timeline-activity-planned-sessions__row'),
    ).toHaveLength(1);
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    expect(screen.queryByText('Sessione principale')).toBeNull();
  });

  it('does not fetch or render nested detail while the Activity card is closed', () => {
    const fetchFn = vi.fn<typeof fetch>();
    vi.stubGlobal('fetch', fetchFn);

    const { container } = render(
      <ActivityPlannedSessionsCardDetail
        activityRef={ACTIVITY}
        visible={false}
      />,
    );

    expect(fetchFn).not.toHaveBeenCalled();
    expect(
      container.querySelector('[data-activity-planned-sessions]'),
    ).toBeNull();
  });

  it('updates the card indicator after Modifica adds an internal Session', async () => {
    let planned = false;
    const fetchFn = vi.fn<typeof fetch>(() =>
      Promise.resolve(
        Response.json({
          parent_activity_ref: ACTIVITY,
          schedules: planned
            ? [
                {
                  schedule_ref: SESSION_A,
                  role_code: 'planned',
                  presentation_order: 1,
                  display_name: 'Nuova',
                },
              ]
            : [],
        }),
      ),
    );
    vi.stubGlobal('fetch', fetchFn);
    const { container } = render(
      <ActivityPlannedSessionsCardDetail
        activityRef={ACTIVITY}
        visible
        variant="indicator"
      />,
    );
    await act(async () => {
      await Promise.resolve();
    });
    expect(
      container.querySelector('[data-activity-planned-sessions]'),
    ).toBeNull();
    planned = true;
    act(() => invalidateTemporalPlanningRead());
    expect(await screen.findByLabelText('1 sessioni pianificate')).toBeTruthy();
    expect(fetchFn).toHaveBeenCalledTimes(2);
  });
});
