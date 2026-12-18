// @vitest-environment jsdom
/* eslint-disable @typescript-eslint/require-await -- Fetch doubles intentionally resolve asynchronously. */
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { Temporal } from '@dante/time';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import {
  sessionPanelReadPath,
  useSessionPanel,
} from '../../../temporal/use-session-panel';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';
import { useSessionPanelPresentation } from './timeline-session-panel';

const activity = '0199a111-1111-7111-8111-111111111111';
const planned = '0199a222-2222-7222-8222-222222222222';
const session = '0199a333-3333-7333-8333-333333333333';
const state = '0199a444-4444-7444-8444-444444444444';
const nextState = '0199a555-5555-7555-8555-555555555555';
const now = '2026-10-09T10:00:00Z';
const requestPath = (input: RequestInfo | URL) =>
  input instanceof Request ? input.url : input.toString();
const requestBody = (init?: RequestInit) =>
  JSON.parse(typeof init?.body === 'string' ? init.body : '{}') as Record<
    string,
    unknown
  >;

function Harness({
  enabled = true,
  activityColor,
}: {
  enabled?: boolean;
  activityColor?: (activityRef: string) => string | null;
}) {
  const controller = useSessionPanel(enabled);
  const view = useSessionPanelPresentation(controller, activityColor);
  return (
    <section>
      <nav>{view.control}</nav>
      <div className="timeline-session-panel__edge-host">{view.panel}</div>
    </section>
  );
}

const row = () => ({
  planned_schedule_ref: planned,
  name: 'Ripasso',
  starts_at: null,
  execution: null,
});
function feed(rows: unknown[] = [row()]) {
  return {
    evaluated_at: now,
    next_change_at: null,
    visuals: [],
    groups: rows.length
      ? [{ activity_ref: activity, title: 'Studio', rows }]
      : [],
  };
}

function runtime(paused = false, open = true) {
  return {
    session_ref: session,
    subject_native_ref: activity,
    timing_material_state_ref: paused ? nextState : state,
    planned_schedule_ref: planned,
    started_at: now,
    ended_at: open ? null : now,
    open,
    replayed: false,
    paused,
    evaluated_at: now,
    elapsed_seconds: 0,
    paused_seconds: 0,
    active_seconds: 0,
    duration_evaluations: [],
  };
}

beforeEach(() => {
  Object.defineProperty(document, 'visibilityState', {
    configurable: true,
    value: 'visible',
  });
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('Timeline Session panel integration', () => {
  it.each([200, 503])(
    'ignores an obsolete HTTP %i during a queued placement refresh',
    async (status) => {
      let finish!: (response: Response) => void;
      let latest!: (response: Response) => void;
      const fetcher = vi
        .fn()
        .mockReturnValueOnce(
          new Promise<Response>((resolve) => {
            finish = resolve;
          }),
        )
        .mockReturnValueOnce(
          new Promise<Response>((resolve) => {
            latest = resolve;
          }),
        );
      vi.stubGlobal('fetch', fetcher);
      render(<Harness />);
      await waitFor(() => expect(fetcher).toHaveBeenCalledOnce());
      act(() => invalidateTemporalTimelineRead());
      await act(async () => {
        finish(Response.json(feed(), { status }));
        await Promise.resolve();
      });
      await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
      expect(
        screen.queryByRole('button', { name: 'Avvia · Ripasso' }),
      ).toBeNull();
      expect(screen.queryByRole('alert')).toBeNull();
      await act(async () => {
        latest(Response.json(feed([{ ...row(), name: 'Nuova' }])));
        await Promise.resolve();
      });
      expect(
        await screen.findByRole('button', { name: 'Avvia · Nuova' }),
      ).toBeTruthy();
    },
  );

  it('keeps the factual day in scope while viewing an occurrence planned two days later', () => {
    const path = sessionPanelReadPath(
      '2026-11-05',
      'Europe/Rome',
      false,
      Temporal.PlainDate.from('2026-11-03'),
    );
    const query = new URL(path, 'https://dante.test').searchParams;
    expect(query.get('visible_start_at')).toBe('2026-11-01T23:00:00Z');
    expect(query.get('visible_end_at')).toBe('2026-11-06T23:00:00Z');

    const distant = sessionPanelReadPath(
      '2031-11-05',
      'Europe/Rome',
      false,
      Temporal.PlainDate.from('2026-11-03'),
    );
    const distantQuery = new URL(distant, 'https://dante.test').searchParams;
    expect(distantQuery.get('visible_start_at')).toBe('2031-10-28T23:00:00Z');
    expect(distantQuery.get('visible_end_at')).toBe('2031-11-12T23:00:00Z');
  });

  it('shows a Session immediately after an accepted placement invalidation', async () => {
    let current = feed([]);
    const fetcher = vi.fn(async () => Response.json(current));
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    await waitFor(() => expect(fetcher).toHaveBeenCalledOnce());
    current = feed();
    act(() => invalidateTemporalTimelineRead());
    expect(
      await screen.findByRole('button', { name: 'Avvia · Ripasso' }),
    ).toBeTruthy();
    expect(fetcher).toHaveBeenCalledTimes(2);
  });

  it('colors only the owning Activity card without changing Session controls', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => Response.json(feed())),
    );
    render(
      <Harness
        activityColor={(ref) => (ref === activity ? '#33B679' : null)}
      />,
    );
    const card = await screen.findByRole('region', { name: 'Studio' });
    expect(
      card.style.getPropertyValue('--timeline-session-activity-color'),
    ).toBe('#33B679');
    expect(
      screen.getByRole('button', { name: 'Avvia · Ripasso' }),
    ).toBeTruthy();
  });

  it('groups sessions, opens on arrival, preserves dismissal and restores keyboard focus', async () => {
    let current = feed([]);
    const fetcher = vi.fn(async () => Response.json(current));
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    await waitFor(() => expect(fetcher).toHaveBeenCalledOnce());
    expect(screen.queryByRole('complementary')).toBeNull();
    current = feed([
      row(),
      { ...row(), planned_schedule_ref: state, name: 'Esercizi' },
    ]);
    fireEvent(window, new Event('focus'));
    expect(await screen.findByRole('complementary')).toBeTruthy();
    expect(screen.queryByText('Imminenti, in corso o in pausa')).toBeNull();
    expect(screen.getAllByRole('region', { name: 'Studio' })).toHaveLength(1);
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
    const trigger = screen.getByRole('button', {
      name: 'Sessioni disponibili · 2',
    });
    expect(trigger.getAttribute('data-timeline-tooltip')).toBe('Sessioni');
    expect(screen.getByRole('complementary').parentElement?.className).toBe(
      'timeline-session-panel__edge-host',
    );
    expect(screen.getByRole('complementary').parentElement).not.toBe(
      trigger.parentElement,
    );
    fireEvent.keyDown(screen.getByRole('complementary'), { key: 'Escape' });
    expect(screen.queryByRole('complementary')).toBeNull();
    expect(document.activeElement).toBe(trigger);
    fireEvent(window, new Event('focus'));
    await waitFor(() =>
      expect(fetcher.mock.calls.length).toBeGreaterThanOrEqual(3),
    );
    expect(screen.queryByRole('complementary')).toBeNull();
    fireEvent.click(trigger);
    expect(screen.getByRole('complementary')).toBeTruthy();
  });

  it('shows all configured child controls when the main starts hours before its plan', async () => {
    const mainRef = '0199a666-6666-7666-8666-666666666666';
    const main = {
      planned_schedule_ref: null,
      name: 'Sessione attività',
      starts_at: null,
      execution: {
        session_ref: mainRef,
        timing_material_state_ref: state,
        paused: false,
      },
    };
    const children = [
      { ...row(), name: 'Ripasso' },
      { ...row(), planned_schedule_ref: nextState, name: 'Esercizi' },
    ];
    // Before Play there is no five-minute preview and no panel group.
    let current = feed([]);
    const requests: string[] = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL) => {
      requests.push(requestPath(input));
      return Response.json(current);
    });
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    await waitFor(() => expect(fetcher).toHaveBeenCalledOnce());
    expect(screen.queryByRole('complementary')).toBeNull();

    // The main Session is started via its separate card/Inspector control.
    // No child command has been sent and neither child is auto-running.
    current = feed([main, ...children]);
    fireEvent(window, new Event('dante:session-changed'));
    expect(
      await screen.findByRole('button', { name: 'Sessioni disponibili · 3' }),
    ).toBeTruthy();
    expect(screen.getByRole('region', { name: 'Studio' })).toBeTruthy();
    expect(screen.getAllByRole('listitem')).toHaveLength(3);
    const activityCard = screen.getByRole('region', { name: 'Studio' });
    expect(
      activityCard.classList.contains('timeline-session-panel__card'),
    ).toBe(true);
    expect(
      Array.from(
        activityCard.querySelectorAll(
          'li .timeline-session-panel__name > span',
        ),
      ).map((name) => name.textContent),
    ).toEqual(['Sessione principale', 'Ripasso', 'Esercizi']);
    expect(
      screen.getByRole('button', { name: 'Pausa · Sessione attività' }),
    ).toBeTruthy();
    for (const name of ['Ripasso', 'Esercizi']) {
      const play = screen.getByRole<HTMLButtonElement>('button', {
        name: `Avvia · ${name}`,
      });
      expect(play.disabled).toBe(false);
    }
    expect(requests.every((path) => path.endsWith('/session-panel'))).toBe(
      true,
    );

    // Pausing the main keeps children visible but prevents independent
    // Start; resuming is an explicit main action, never an auto child Start.
    current = feed([
      { ...main, execution: { ...main.execution, paused: true } },
      ...children,
    ]);
    fireEvent(window, new Event('dante:session-changed'));
    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: 'Riprendi · Sessione attività' }),
      ).toBeTruthy(),
    );
    for (const name of ['Ripasso', 'Esercizi']) {
      expect(
        screen.getByRole<HTMLButtonElement>('button', {
          name: `Avvia · ${name}`,
        }).disabled,
      ).toBe(true);
    }

    // After main Stop, those early-ready rows disappear again until preview.
    current = feed([]);
    fireEvent(window, new Event('dante:session-changed'));
    await waitFor(() => expect(screen.queryByRole('complementary')).toBeNull());
  });

  it('executes start → pause → resume → stop with CSRF and accepted CAS; reads once per panel, not per row', async () => {
    const dispatched = vi.spyOn(window, 'dispatchEvent');
    let execution: null | {
      session_ref: string;
      timing_material_state_ref: string;
      paused: boolean;
    } = null;
    let stopped = false;
    const commands: { path: string; body: Record<string, unknown> }[] = [];
    const fetcher = vi.fn(
      async (input: RequestInfo | URL, init?: RequestInit) => {
        const path = requestPath(input);
        if (path.endsWith('/session-panel'))
          return Response.json(
            stopped ? feed([]) : feed([{ ...row(), execution }]),
          );
        if (path === '/api/v1/auth/session')
          return Response.json({ authenticated: true, csrf_token: 'csrf' });
        expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('csrf');
        const body = requestBody(init);
        commands.push({ path, body });
        const result = runtime(path.endsWith('/pause'), !path.endsWith('/end'));
        stopped = !result.open;
        execution = result.open
          ? {
              session_ref: result.session_ref,
              timing_material_state_ref: result.timing_material_state_ref,
              paused: result.paused,
            }
          : null;
        return Response.json(result);
      },
    );
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    fireEvent.click(
      await screen.findByRole('button', { name: 'Avvia · Ripasso' }),
    );
    await waitFor(() =>
      expect(
        dispatched.mock.calls.filter(
          ([event]) => event.type === 'dante:session-started',
        ),
      ).toHaveLength(1),
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Pausa · Ripasso' }),
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Riprendi · Ripasso' }),
    );
    await screen.findByRole('button', { name: 'Pausa · Ripasso' });
    fireEvent.click(screen.getByRole('button', { name: 'Termina · Ripasso' }));
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Avvia · Ripasso' }),
      ).toBeNull(),
    );
    expect(
      dispatched.mock.calls.filter(
        ([event]) => event.type === 'dante:session-started',
      ),
    ).toHaveLength(1);
    expect(commands.map((c) => c.path)).toEqual([
      `/api/v1/temporal/activities/${activity}/planned-sessions/${planned}/sessions`,
      `/api/v1/temporal/sessions/${session}/pause`,
      `/api/v1/temporal/sessions/${session}/resume`,
      `/api/v1/temporal/sessions/${session}/end`,
    ]);
    expect(commands[1]?.body.expected_material_state_ref).toBe(state);
    expect(commands[2]?.body.expected_material_state_ref).toBe(nextState);
    expect(new Set(commands.map((c) => c.body.operation_id)).size).toBe(4);
    expect(
      fetcher.mock.calls.some(([path]) =>
        /\/children$|\/execution-policy$/.test(requestPath(path)),
      ),
    ).toBe(false);
  });

  it.each([
    { statuses: [200], expectedReads: 2, fails: false },
    { statuses: [503, 200], expectedReads: 3, fails: false },
    { statuses: [503, 503], expectedReads: 3, fails: true },
  ])(
    'reconciles an accepted start once and retries only a failed read ($statuses)',
    async ({ statuses, expectedReads, fails }) => {
      vi.useFakeTimers();
      let reads = 0;
      let writes = 0;
      const running = {
        ...row(),
        execution: {
          session_ref: session,
          timing_material_state_ref: state,
          paused: false,
        },
      };
      vi.stubGlobal('fetch', async (input: RequestInfo | URL) => {
        const path = requestPath(input);
        if (path.endsWith('/session-panel')) {
          if (++reads === 1) return Response.json(feed());
          return Response.json(feed([running]), {
            status: statuses[reads - 2] ?? 500,
          });
        }
        if (path.endsWith('/auth/session'))
          return Response.json({ authenticated: true, csrf_token: 'csrf' });
        writes++;
        return Response.json(runtime());
      });
      render(<Harness />);
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1);
      });
      fireEvent.click(screen.getByRole('button', { name: 'Avvia · Ripasso' }));
      // Drain immediate queued reads without reaching the 30s poll.
      await act(async () => {
        await vi.advanceTimersByTimeAsync(10);
      });
      expect(reads).toBe(expectedReads);
      expect(writes).toBe(1);
      expect(screen.queryByRole('alert') !== null).toBe(fails);
      expect(
        screen.getByRole<HTMLButtonElement>('button', {
          name: 'Pausa · Ripasso',
        }).disabled,
      ).toBe(fails);
    },
  );

  it('prevents duplicate clicks and preserves the operation ID after an uncertain failure', async () => {
    const dispatched = vi.spyOn(window, 'dispatchEvent');
    let release: (value: Response) => void = () => undefined;
    const ids: string[] = [];
    const fetcher = vi.fn(
      async (input: RequestInfo | URL, init?: RequestInit) => {
        if (requestPath(input).endsWith('/session-panel'))
          return Response.json(feed());
        if (requestPath(input).endsWith('/auth/session'))
          return Response.json({ authenticated: true, csrf_token: 'csrf' });
        const operation = requestBody(init).operation_id;
        if (typeof operation !== 'string')
          throw new Error('Missing operation ID');
        ids.push(operation);
        return new Promise<Response>((resolve) => {
          release = resolve;
        });
      },
    );
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    const play = await screen.findByRole('button', { name: 'Avvia · Ripasso' });
    fireEvent.click(play);
    fireEvent.click(play);
    await waitFor(() => expect(ids).toHaveLength(1));
    expect(play.hasAttribute('disabled')).toBe(true);
    await act(async () =>
      release(
        Response.json(
          { detail: 'Conflitto: aggiorna e riprova.' },
          { status: 409 },
        ),
      ),
    );
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(
      dispatched.mock.calls.filter(
        ([event]) => event.type === 'dante:session-started',
      ),
    ).toHaveLength(0);
    await waitFor(() => expect(play.hasAttribute('disabled')).toBe(false));
    expect(
      fetcher.mock.calls.filter(([url]) =>
        requestPath(url).endsWith('/session-panel'),
      ),
    ).toHaveLength(2);
    fireEvent.click(play);
    await waitFor(() => expect(ids).toHaveLength(2));
    expect(ids[1]).toBe(ids[0]);
    await act(async () => release(Response.json(runtime())));
  });

  it('shows read failure with retry, keeps stale rows visible but disables commands', async () => {
    let fail = false;
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        fail ? Response.json({}, { status: 503 }) : Response.json(feed()),
      ),
    );
    render(<Harness />);
    await screen.findByRole('button', { name: 'Avvia · Ripasso' });
    fail = true;
    fireEvent(window, new Event('focus'));
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(
      screen
        .getByRole('button', { name: 'Avvia · Ripasso' })
        .hasAttribute('disabled'),
    ).toBe(true);
    fail = false;
    fireEvent.click(screen.getByRole('button', { name: 'Riprova' }));
    await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
  });

  it('refreshes at the server boundary without relying on the device date and suspends hidden polling', async () => {
    vi.useFakeTimers();
    const fetcher = vi.fn(async () =>
      Response.json({ ...feed(), next_change_at: '2026-10-09T10:00:02Z' }),
    );
    vi.stubGlobal('fetch', fetcher);
    const view = render(<Harness />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(fetcher).toHaveBeenCalledOnce();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1999);
    });
    expect(fetcher).toHaveBeenCalledOnce();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    expect(fetcher).toHaveBeenCalledTimes(2);
    Object.defineProperty(document, 'visibilityState', {
      configurable: true,
      value: 'hidden',
    });
    fireEvent(document, new Event('visibilitychange'));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(60_000);
    });
    expect(fetcher).toHaveBeenCalledTimes(2);
    Object.defineProperty(document, 'visibilityState', {
      configurable: true,
      value: 'visible',
    });
    fireEvent(document, new Event('visibilitychange'));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(fetcher).toHaveBeenCalledTimes(3);
    view.unmount();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(60_000);
    });
    expect(fetcher).toHaveBeenCalledTimes(3);
  });

  it('does not activate network reads in the frozen fixture boundary', () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    render(<Harness enabled={false} />);
    expect(fetcher).not.toHaveBeenCalled();
  });
  it('shows a timed internal in the five-minute preview but blocks premature Play', async () => {
    const fetcher = vi.fn(async () =>
      Response.json(
        feed([
          {
            planned_schedule_ref: null,
            name: 'Sessione attività',
            starts_at: null,
            execution: null,
          },
          { ...row(), starts_at: '2026-10-09T10:05:00Z' },
        ]),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    render(<Harness />);
    const internal = await screen.findByRole('button', {
      name: 'Avvia · Ripasso',
    });
    expect(internal.hasAttribute('disabled')).toBe(true);
    expect(screen.getByText('Imminente · attende orario')).toBeTruthy();
    expect(
      screen
        .getByRole('button', { name: 'Avvia · Sessione attività' })
        .hasAttribute('disabled'),
    ).toBe(false);
    expect(fetcher).toHaveBeenCalledOnce();
  });

  it('keeps Stop enabled but forbids internal Resume while the main is paused', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        Response.json(
          feed([
            {
              planned_schedule_ref: null,
              name: 'Sessione attività',
              starts_at: null,
              execution: {
                session_ref: '0199a666-6666-7666-8666-666666666666',
                timing_material_state_ref: state,
                paused: true,
              },
            },
            {
              ...row(),
              execution: {
                session_ref: session,
                timing_material_state_ref: nextState,
                paused: true,
              },
            },
          ]),
        ),
      ),
    );
    render(<Harness />);
    const resume = await screen.findByRole('button', {
      name: 'Riprendi · Ripasso',
    });
    expect(resume.hasAttribute('disabled')).toBe(true);
    expect(
      screen
        .getByRole('button', { name: 'Termina · Ripasso' })
        .hasAttribute('disabled'),
    ).toBe(false);
    expect(
      screen
        .getByRole('button', { name: 'Riprendi · Sessione attività' })
        .hasAttribute('disabled'),
    ).toBe(false);
  });
});
