// @vitest-environment jsdom
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Temporal } from '@dante/time';

import {
  activityHasSessionRecordings,
  ActivitySessionRecordingEditor,
} from './activity-session-recording-editor';

import { EventDetailDialog } from './timeline-overlays';

const ACTIVITY = '019b0000-0000-7000-8000-000000000001';
const MAIN = '019b0000-0000-7000-8000-000000000002';

function setClock(
  card: HTMLElement,
  interval: number,
  edge: 'Inizio' | 'Fine',
  date: string,
  time: string,
) {
  if (
    !within(card).queryByRole('textbox', {
      name: `Intervallo ${interval} · ${edge}: ore`,
    })
  ) {
    const register = within(card).queryByRole('button', {
      name: 'Registra',
    });
    if (register) fireEvent.click(register);
  }
  const label = `Intervallo ${interval}`;
  const dateLabel = `${label} · Data ${edge === 'Inizio' ? 'inizio' : 'fine'}`;
  const dateTrigger = within(card).getByRole('button', {
    name: new RegExp(`^${dateLabel}:`),
  });
  if (dateTrigger.getAttribute('data-temporal-date') !== date) {
    fireEvent.click(dateTrigger);
    const picker = screen.getByRole('dialog', { name: dateLabel });
    const day = picker.querySelector<HTMLButtonElement>(
      `button[data-temporal-date="${date}"]`,
    );
    expect(day).not.toBeNull();
    fireEvent.click(day!);
  }
  fireEvent.change(
    within(card).getByRole('textbox', { name: `${label} · ${edge}: ore` }),
    {
      target: { value: time.slice(0, 2) },
    },
  );
  fireEvent.change(
    within(card).getByRole('textbox', { name: `${label} · ${edge}: minuti` }),
    { target: { value: time.slice(3) } },
  );
}

const fetchPath = (input: RequestInfo | URL): string =>
  typeof input === 'string'
    ? input
    : input instanceof URL
      ? input.href
      : input.url;
const mockResponse = (body: unknown, init?: ResponseInit): Promise<Response> =>
  Promise.resolve(Response.json(body, init));

const requestBodyText = (init?: RequestInit): string => {
  if (typeof init?.body !== 'string')
    throw new Error('Expected a JSON request body');
  return init.body;
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const NAMED = '019b0000-0000-7000-8000-000000000003';
const ATTEMPT = '019b0000-0000-7000-8000-000000000004';
type FixtureRecord = {
  session_ref: string;
  planned_schedule_ref: string | null;
  timing_material_state_ref: string;
  started_at: string;
  ended_at: string | null;
  pause_ranges: { started_at: string; ended_at: string | null }[];
};
function outcomeFixture({
  main = true,
  recorded = false,
  open = false,
  absent = false,
  conflict = false,
  stale = false,
  extra = false,
  splitMain = false,
  childRecording = '',
  extraAbsent = false,
}: {
  main?: boolean;
  recorded?: boolean;
  open?: boolean;
  absent?: boolean;
  conflict?: boolean;
  stale?: boolean;
  extra?: boolean;
  splitMain?: boolean;
  childRecording?: '' | 'open' | 'ended' | 'absent';
  extraAbsent?: boolean;
} = {}) {
  const initialRecords: FixtureRecord[] = recorded
    ? [
        {
          session_ref: ATTEMPT,
          planned_schedule_ref: main ? null : NAMED,
          timing_material_state_ref: ACTIVITY,
          started_at: new Date(Date.now() - 3_600_000).toISOString(),
          ended_at: open
            ? null
            : new Date(Date.now() - 1_800_000).toISOString(),
          pause_ranges: splitMain
            ? [
                {
                  started_at: new Date(Date.now() - 3_000_000).toISOString(),
                  ended_at: new Date(Date.now() - 2_400_000).toISOString(),
                },
              ]
            : [],
        },
      ]
    : [];
  const model = {
    records: initialRecords,
    marks: absent ? (main ? [null, NAMED] : [NAMED]) : [],
    writes: [] as {
      deletions?: {
        expected_fingerprint: string;
        session_refs: string[];
        not_performed: (string | null)[];
      };
      commands: {
        planned_schedule_ref: string | null;
        started_at: string;
        ended_at: string;
        pause_ranges: FixtureRecord['pause_ranges'];
      }[];
      not_performed: (string | null)[];
      reopen_not_performed: (string | null)[];
      outcome_operation_id: string;
    }[],
    deletes: [] as unknown[],
    rejectSave: conflict,
    readbackMarks: null as (string | null)[] | null,
    closed: vi.fn(),
  };
  if (childRecording === 'absent') model.marks = [NAMED];
  else if (childRecording)
    model.records.push({
      session_ref: '019b0000-0000-7000-8000-000000000099',
      planned_schedule_ref: NAMED,
      timing_material_state_ref: ACTIVITY,
      started_at: new Date(Date.now() - 3_000_000).toISOString(),
      ended_at:
        childRecording === 'ended'
          ? new Date(Date.now() - 2_000_000).toISOString()
          : null,
      pause_ranges: [],
    });
  if (extraAbsent) model.marks.push(MAIN);
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: main ? 'record_and_live' : 'disabled',
          not_performed: model.readbackMarks ?? model.marks,
          schedules: [
            {
              schedule_ref: NAMED,
              role_code: 'planned',
              display_name: 'Focus',
              presentation_order: 0,
            },
            ...(extra
              ? [
                  {
                    schedule_ref: MAIN,
                    role_code: 'planned',
                    display_name: 'Seconda',
                    presentation_order: 1,
                  },
                ]
              : []),
          ],
        });
      if (path.endsWith('/sessions/editor')) return mockResponse(model.records);
      if (path.endsWith('/auth/session'))
        return mockResponse({ authenticated: true, csrf_token: 'test' });
      if (path.endsWith('/session-impact'))
        return mockResponse({
          fingerprint: 'a'.repeat(64),
          attempts: model.records.map((row) => ({
            session_ref: row.session_ref,
            planned_schedule_ref: row.planned_schedule_ref,
            timing_material_state_ref: stale
              ? MAIN
              : row.timing_material_state_ref,
            status: row.ended_at ? 'conclusa' : 'in corso',
          })),
        });
      if (init?.method === 'DELETE') {
        model.deletes.push(JSON.parse(requestBodyText(init)) as unknown);
        if (conflict)
          return mockResponse({ detail: 'Changed' }, { status: 409 });
        model.records = model.records.filter(
          (row) => !path.endsWith('/' + row.session_ref),
        );
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      if (path.endsWith('/sessions/editor/batch') && init?.method === 'POST') {
        const body = JSON.parse(
          requestBodyText(init),
        ) as (typeof model.writes)[number];
        model.writes.push(body);
        if (model.rejectSave)
          return mockResponse({ detail: 'Changed' }, { status: 409 });
        if (body.deletions) {
          model.records = model.records.filter(
            (row) => !body.deletions!.session_refs.includes(row.session_ref),
          );
          model.marks = body.deletions.not_performed.includes(null)
            ? []
            : model.marks.filter(
                (ref) => !body.deletions!.not_performed.includes(ref),
              );
        }
        model.marks = body.reopen_not_performed.includes(null)
          ? []
          : model.marks.filter(
              (ref) => !body.reopen_not_performed.includes(ref),
            );
        model.marks = [
          ...new Set([
            ...model.marks,
            ...body.not_performed.flatMap((ref) =>
              ref === null ? [null, NAMED, ...(extra ? [MAIN] : [])] : [ref],
            ),
          ]),
        ];
        const added = body.commands.map((command) => ({
          ...command,
          session_ref: ATTEMPT,
          timing_material_state_ref: ACTIVITY,
        }));
        model.records.push(...added);
        return mockResponse(
          added.map((row) => ({
            session_ref: row.session_ref,
            timing_material_state_ref: row.timing_material_state_ref,
          })),
        );
      }
      throw new Error('Unexpected request: ' + path);
    }),
  );
  render(
    <ActivitySessionRecordingEditor
      activityRef={ACTIVITY}
      activityTitle="Registrazioni"
      timeZone="Etc/UTC"
      onClose={model.closed}
    />,
  );
  return model;
}

describe('Activity Session recording editor', () => {
  it('shares initial reads in one Inspector and refreshes after a Session change or reopen', async () => {
    const fetcher = vi.fn((input: RequestInfo | URL) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record',
          schedules: [],
        });
      if (path.endsWith('/sessions')) return mockResponse([]);
      return mockResponse({ detail: 'Unavailable' }, { status: 503 });
    });
    vi.stubGlobal('fetch', fetcher);
    const counts = () =>
      ['/children', '/sessions'].map(
        (suffix) =>
          fetcher.mock.calls.filter(([url]) =>
            fetchPath(url).endsWith('/' + ACTIVITY + suffix),
          ).length,
      );
    const open = async () => {
      const view = render(
        <EventDetailDialog
          detail={{
            title: 'Allenamento',
            dateKey: '2026-11-20',
            startMinute: 900,
            endMinute: 930,
            groupLabel: 'Salute',
            ownerKind: 'activity',
          }}
          sessionSubject={{ kind: 'activity', ref: ACTIVITY }}
          opener={null}
          onClose={vi.fn()}
          onActivitySaved={vi.fn()}
          onActivityDeleted={vi.fn()}
        />,
      );
      await screen.findByRole('button', {
        name: 'Registrazioni delle Sessioni',
      });
      return view;
    };
    const first = await open();
    expect(counts()).toEqual([1, 1]);
    act(() => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY }),
      );
    });
    await waitFor(() => expect(counts()).toEqual([2, 2]));
    first.unmount();
    await open();
    expect(counts()).toEqual([3, 3]);
  });

  it('does not expose the action without a configured or historical Session', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        mockResponse(
          fetchPath(input).endsWith('/children')
            ? {
                parent_activity_ref: ACTIVITY,
                session_capture_mode: 'disabled',
                schedules: [],
              }
            : [],
        ),
      ),
    );
    expect(await activityHasSessionRecordings(ACTIVITY)).toBe(false);
  });

  it('exposes a configured main Session even if the recordings endpoint is unavailable', async () => {
    const fetcher = vi.fn((input: RequestInfo | URL) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'live',
          schedules: [],
        });
      if (path.endsWith('/sessions'))
        return mockResponse({ detail: 'Unavailable' }, { status: 503 });
      throw new Error(`Unexpected request: ${path}`);
    });
    vi.stubGlobal('fetch', fetcher);
    expect(await activityHasSessionRecordings(ACTIVITY)).toBe(true);
    expect(
      fetcher.mock.calls.some(([path]) =>
        fetchPath(path).endsWith('/sessions/editor'),
      ),
    ).toBe(false);
  });

  it('exposes planned Sessions without depending on the editor endpoint', async () => {
    const fetcher = vi.fn((input: RequestInfo | URL) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'disabled',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Sessione 1',
            },
          ],
        });
      if (path.endsWith('/sessions')) return mockResponse([]);
      throw new Error(`Unexpected request: ${path}`);
    });
    vi.stubGlobal('fetch', fetcher);
    expect(await activityHasSessionRecordings(ACTIVITY)).toBe(true);
    expect(fetcher).toHaveBeenCalledTimes(2);
  });

  it('exposes historical attempts even when capture is disabled now', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        mockResponse(
          fetchPath(input).endsWith('/children')
            ? {
                parent_activity_ref: ACTIVITY,
                session_capture_mode: 'disabled',
                schedules: [],
              }
            : [{ session_ref: MAIN }],
        ),
      ),
    );
    expect(await activityHasSessionRecordings(ACTIVITY)).toBe(true);
  });

  it('records the main once and corrects its intervals with the same Session identity', async () => {
    let recorded: unknown[] = [];
    const submitted: Record<string, unknown>[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children')) {
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [],
        });
      }
      if (path.endsWith('/sessions/editor/batch') && init?.method === 'POST') {
        const body = JSON.parse(
          typeof init.body === 'string' ? init.body : '',
        ) as { commands: Record<string, unknown>[] };
        expect(body.commands).toHaveLength(1);
        const command = body.commands[0]!;
        submitted.push(command);
        recorded = [
          {
            session_ref: MAIN,
            planned_schedule_ref: null,
            timing_material_state_ref: '019b0000-0000-7000-8000-000000000003',
            started_at: command.started_at,
            ended_at: command.ended_at,
            pause_ranges: command.pause_ranges,
          },
        ];
        return mockResponse(recorded);
      }
      if (path.endsWith('/sessions/editor')) return mockResponse(recorded);
      if (path.endsWith('/auth/session'))
        return mockResponse({ csrf_token: 'test' });
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const main = await screen.findByText('Sessione attività');
    const group = main.closest<HTMLElement>(
      'section.timeline-session-editor__group',
    );
    expect(group).not.toBeNull();
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    setClock(group!, 1, 'Inizio', yesterday, '09:00');
    setClock(group!, 1, 'Fine', yesterday, '10:00');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    const correct = await screen.findByRole('button', { name: 'Correggi' });
    expect(submitted).toHaveLength(1);
    expect(submitted[0]?.session_ref).toBeNull();
    fireEvent.click(correct);
    fireEvent.click(
      within(group!).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    expect(
      within(group!)
        .getByRole('button', { name: /^Intervallo 1 · Data inizio:/ })
        .getAttribute('data-temporal-date'),
    ).toBe(yesterday);
    setClock(group!, 1, 'Fine', yesterday, '09:20');
    setClock(group!, 2, 'Inizio', yesterday, '09:30');
    setClock(group!, 2, 'Fine', yesterday, '09:40');
    fireEvent.click(
      within(group!).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    setClock(group!, 3, 'Inizio', yesterday, '09:50');
    setClock(group!, 3, 'Fine', yesterday, '10:00');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(submitted).toHaveLength(2));
    expect(submitted[1]?.session_ref).toBe(MAIN);
    expect(submitted[1]?.pause_ranges).toEqual([
      {
        started_at: yesterday + 'T09:20:00.000Z',
        ended_at: yesterday + 'T09:30:00.000Z',
      },
      {
        started_at: yesterday + 'T09:40:00.000Z',
        ended_at: yesterday + 'T09:50:00.000Z',
      },
    ]);
  });

  it('adds a blank row with the original controls and never changes the preceding interval', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    fireEvent.click(within(group).getByRole('button', { name: 'Registra' }));
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    expect(
      group.querySelectorAll('.timeline-session-editor__parent-interval'),
    ).toHaveLength(2);
    const firstEnd = within(group).getByRole('textbox', {
      name: 'Intervallo 1 · Fine: minuti',
    });
    const previousClock = within(group)
      .getByRole('group', { name: 'Intervallo 1 · Fine' })
      .querySelector<HTMLInputElement>('.temporal-create-time-raw-input')!;
    const savedClock = previousClock.value;
    fireEvent.change(firstEnd, { target: { value: '99' } });
    expect(firstEnd).toHaveProperty('value', savedClock.slice(3));
    expect(previousClock.value).toBe(savedClock);
    const blankEnd = within(group).getByRole('textbox', {
      name: 'Intervallo 2 · Fine: minuti',
    });
    fireEvent.change(blankEnd, { target: { value: '60' } });
    expect(blankEnd).toHaveProperty('value', '');
    const expectedStart = Temporal.PlainTime.from(previousClock.value)
      .add({ minutes: 1 })
      .toString({ smallestUnit: 'minute' });
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: ore',
      }),
    ).toHaveProperty('value', expectedStart.slice(0, 2));
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: minuti',
      }),
    ).toHaveProperty('value', expectedStart.slice(3));
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 2 · Fine: minuti',
      }),
    ).toHaveProperty('value', '');
    expect(
      within(group).getByRole('button', { name: 'Rimuovi intervallo 2' }),
    ).toBeTruthy();
    expect(
      within(group).queryByRole('button', {
        name: /Crea spazio|Applica orari/,
      }),
    ).toBeNull();
    expect(
      group.querySelector('input[type="time"], input[type="date"]'),
    ).toBeNull();
    expect(screen.queryByRole('alert')).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    expect(
      within(group).getByText(/Non puoi registrare nel futuro\. Fine massima:/),
    ).toBeTruthy();
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:10');
    await act(async () => {});
    setClock(group, 2, 'Inizio', yesterday, '09:11');
    setClock(group, 2, 'Fine', yesterday, '09:20');
    await act(async () => {});
    const end = within(group).getByRole('textbox', {
      name: 'Intervallo 2 · Fine: minuti',
    });
    await act(async () => {
      end.focus();
      end.blur();
      await Promise.resolve();
    });
    expect(within(group).queryByText('Fine mancante.')).toBeNull();
    expect(firstEnd).toHaveProperty('value', '10');
    expect(end).toHaveProperty('value', '20');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('lets hour arrows move a whole interval into the past without snapping the first clock back', async () => {
    const day = '2026-12-09';
    const clock = vi
      .spyOn(Temporal.Now, 'instant')
      .mockReturnValue(Temporal.Instant.from(day + 'T09:00:00Z'));
    try {
      vi.stubGlobal(
        'fetch',
        vi.fn((input: RequestInfo | URL) => {
          const path = fetchPath(input);
          if (path.endsWith('/children'))
            return mockResponse({
              parent_activity_ref: ACTIVITY,
              session_capture_mode: 'record_and_live',
              schedules: [],
            });
          if (path.endsWith('/sessions/editor')) return mockResponse([]);
          throw new Error('Unexpected request: ' + path);
        }),
      );
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Test"
          timeZone="Etc/UTC"
          onClose={vi.fn()}
        />,
      );
      const group = (
        await screen.findByText('Sessione attività')
      ).closest<HTMLElement>('section')!;
      setClock(group, 1, 'Fine', day, '08:31');
      const hour = (edge: 'Inizio' | 'Fine') =>
        within(group).getByRole('textbox', {
          name: `Intervallo 1 · ${edge}: ore`,
        });

      fireEvent.click(
        within(group).getByRole('button', {
          name: 'Intervallo 1 · Fine: diminuisci ora',
        }),
      );
      expect(hour('Fine')).toHaveProperty('value', '07');
      expect(hour('Inizio')).toHaveProperty('value', '08');
      expect(within(group).getByText('Durata minima: 1 min.')).toBeTruthy();
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      expect(within(group).getByText('Durata minima: 1 min.')).toBeTruthy();
      expect(
        vi
          .mocked(fetch)
          .mock.calls.some(
            ([input, init]) =>
              fetchPath(input).endsWith('/sessions/editor/batch') &&
              init?.method === 'POST',
          ),
      ).toBe(false);
      fireEvent.click(
        within(group).getByRole('button', {
          name: 'Intervallo 1 · Inizio: diminuisci ora',
        }),
      );
      expect(hour('Inizio')).toHaveProperty('value', '07');
      expect(hour('Fine')).toHaveProperty('value', '07');
      expect(within(group).queryByText('Durata minima: 1 min.')).toBeNull();
      fireEvent.click(
        within(group).getByRole('button', {
          name: 'Intervallo 1 · Fine: diminuisci 1 minuto',
        }),
      );
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 1 · Fine: minuti',
        }),
      ).toHaveProperty('value', '30');
      fireEvent.click(
        within(group).getByRole('button', {
          name: 'Intervallo 1 · Inizio: diminuisci 1 minuto',
        }),
      );
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 1 · Inizio: minuti',
        }),
      ).toHaveProperty('value', '29');
      expect(within(group).queryByText('Durata minima: 1 min.')).toBeNull();
    } finally {
      clock.mockRestore();
    }
  });

  it('leaves an impossible end empty when no slot exists and revalidates after time advances', async () => {
    const day = new Date().toISOString().slice(0, 10);
    const clock = vi
      .spyOn(Temporal.Now, 'instant')
      .mockReturnValue(Temporal.Instant.from(day + 'T19:14:00Z'));
    try {
      vi.stubGlobal(
        'fetch',
        vi.fn((input: RequestInfo | URL) => {
          const path = fetchPath(input);
          if (path.endsWith('/children'))
            return mockResponse({
              parent_activity_ref: ACTIVITY,
              session_capture_mode: 'record_and_live',
              schedules: [],
            });
          if (path.endsWith('/sessions/editor')) return mockResponse([]);
          throw new Error('Unexpected request: ' + path);
        }),
      );
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Test"
          timeZone="Etc/UTC"
          onClose={vi.fn()}
        />,
      );
      const group = (
        await screen.findByText('Sessione attività')
      ).closest<HTMLElement>('section')!;
      const confirm = async (interval: number, edge: 'Inizio' | 'Fine') => {
        await act(async () => {});
        const field = within(group).getByRole('textbox', {
          name: 'Intervallo ' + interval + ' · ' + edge + ': minuti',
        });
        await act(async () => {
          field.focus();
          field.blur();
          await Promise.resolve();
        });
        return field;
      };
      setClock(group, 1, 'Fine', day, '19:13');
      await confirm(1, 'Fine');
      fireEvent.click(
        within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
      );
      setClock(group, 2, 'Inizio', day, '19:17');
      await confirm(2, 'Inizio');
      setClock(group, 2, 'Fine', day, '19:23');
      await confirm(2, 'Fine');
      await waitFor(() => {
        expect(
          within(group).getByRole('textbox', {
            name: 'Intervallo 2 · Fine: minuti',
          }),
        ).toHaveProperty('value', '');
      });
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 2 · Inizio: minuti',
        }),
      ).toHaveProperty('value', '17');
      expect(
        within(group).getByText(
          /Non puoi registrare nel futuro. Fine massima: 19:14/,
        ),
      ).toBeTruthy();
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 1 · Fine: minuti',
        }),
      ).toHaveProperty('value', '13');
      clock.mockReturnValue(Temporal.Instant.from(day + 'T19:25:00Z'));
      setClock(group, 2, 'Fine', day, '19:23');
      expect(await confirm(2, 'Fine')).toHaveProperty('value', '23');
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 2 · Inizio: minuti',
        }),
      ).toHaveProperty('value', '17');
      expect(
        within(group).queryByText(/termina l’intervallo 1 entro le/),
      ).toBeNull();
      expect(screen.queryByRole('alert')).toBeNull();
    } finally {
      clock.mockRestore();
    }
  });

  it('keeps a child with no remaining parent time editable, without creating duplicate clocks', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor')) return mockResponse([]);
      if (init?.method === 'POST') throw new Error('No invalid POST expected');
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:30');
    fireEvent.click(
      within(group).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(within(group).getByRole('button', { name: 'Lettura' }));
    const child = within(group)
      .getByText('Lettura', { selector: 'h3' })
      .closest<HTMLElement>('article')!;
    fireEvent.click(
      within(child).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: ore',
      }),
    ).toHaveProperty('value', '09');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: minuti',
      }),
    ).toHaveProperty('value', '31');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 2 · Fine: minuti',
      }),
    ).toHaveProperty('value', '');
    expect(
      within(child).getByRole('button', { name: 'Rimuovi intervallo 2' }),
    ).toBeTruthy();
    setClock(child, 2, 'Fine', yesterday, '09:45');
    await act(async () => {});
    const impossibleChildEnd = within(child).getByRole('textbox', {
      name: 'Intervallo 2 · Fine: minuti',
    });
    await act(async () => {
      impossibleChildEnd.focus();
      impossibleChildEnd.blur();
      await Promise.resolve();
    });
    expect(impossibleChildEnd).toHaveProperty('value', '');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: minuti',
      }),
    ).toHaveProperty('value', '31');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    expect(within(child).getByText('Fine mancante.')).toBeTruthy();
    expect(fetcher.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(
      false,
    );

    setClock(child, 1, 'Fine', yesterday, '09:10');
    await act(async () => {});
    setClock(child, 2, 'Inizio', yesterday, '09:15');
    setClock(child, 2, 'Fine', yesterday, '09:25');
    await act(async () => {});
    const secondEnd = within(child).getByRole('textbox', {
      name: 'Intervallo 2 · Fine: minuti',
    });
    await act(async () => {
      secondEnd.focus();
      secondEnd.blur();
      await Promise.resolve();
    });
    expect(within(child).queryByText('Fine mancante.')).toBeNull();
    expect(secondEnd).toHaveProperty('value', '25');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('keeps the same draft and operation when canonical readback is incomplete', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const submitted: string[] = [];
    let written: Record<string, unknown> | null = null;
    let readsAfterWrite = 0;
    const onSaved = vi.fn();
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [],
          });
        if (path.endsWith('/auth/session'))
          return mockResponse({ csrf_token: 'test' });
        if (
          path.endsWith('/sessions/editor/batch') &&
          init?.method === 'POST'
        ) {
          const command = (
            JSON.parse(typeof init.body === 'string' ? init.body : '') as {
              commands: Array<Record<string, unknown>>;
            }
          ).commands[0]!;
          submitted.push(String(command.operation_id));
          written = {
            ...command,
            session_ref: MAIN,
            timing_material_state_ref: '019b0000-0000-7000-8000-000000000003',
          };
          return mockResponse([written]);
        }
        if (path.endsWith('/sessions/editor')) {
          if (!written) return mockResponse([]);
          readsAfterWrite += 1;
          return mockResponse(readsAfterWrite === 1 ? [] : [written]);
        }
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
        onSaved={onSaved}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:30');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await screen.findByText(/Registrazione non confermata dalla rilettura/);
    expect(
      group.querySelectorAll('.timeline-session-editor__parent-interval'),
    ).toHaveLength(1);
    expect(onSaved).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    expect(submitted).toHaveLength(2);
    expect(submitted[1]).toBe(submitted[0]);
  });

  it('preserves the repeated local hour when correcting a recorded Session', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        mockResponse(
          fetchPath(input).endsWith('/children')
            ? {
                parent_activity_ref: ACTIVITY,
                session_capture_mode: 'record_and_live',
                schedules: [],
              }
            : [
                {
                  session_ref: MAIN,
                  planned_schedule_ref: null,
                  timing_material_state_ref:
                    '019b0000-0000-7000-8000-000000000003',
                  started_at: '2020-10-25T00:30:00Z',
                  ended_at: '2020-10-25T02:30:00Z',
                  pause_ranges: [],
                },
              ],
        ),
      ),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Europe/Rome"
        onClose={vi.fn()}
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Correggi' }));
    expect(
      screen.getByLabelText('Intervallo 1 · Inizio · occorrenza dell’ora'),
    ).toHaveProperty('value', 'earlier');
  });

  it('configures a child before saving its main, then submits one atomic group', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const sent: Record<string, unknown>[][] = [];
    let records: Record<string, unknown>[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor/batch') && init?.method === 'POST') {
        const body = JSON.parse(
          typeof init.body === 'string' ? init.body : '',
        ) as {
          commands: Record<string, unknown>[];
        };
        sent.push(body.commands);
        records = body.commands.map((command, index) => ({
          session_ref: index ? MAIN : '019b0000-0000-7000-8000-000000000004',
          planned_schedule_ref: command.planned_schedule_ref,
          timing_material_state_ref: '019b0000-0000-7000-8000-000000000005',
          started_at: command.started_at,
          ended_at: command.ended_at,
          pause_ranges: command.pause_ranges,
        }));
        return mockResponse(records);
      }
      if (path.endsWith('/sessions/editor')) return mockResponse(records);
      if (path.endsWith('/auth/session'))
        return mockResponse({ csrf_token: 'test' });
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const main = await screen.findByText('Sessione attività');
    const group = main.closest<HTMLElement>(
      'section.timeline-session-editor__group',
    )!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '10:00');
    fireEvent.click(
      within(group).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(within(group).getByRole('button', { name: 'Lettura' }));
    const child = within(group)
      .getByText('Lettura', { selector: 'h3' })
      .closest('article')!;
    setClock(child, 1, 'Inizio', yesterday, '09:15');
    setClock(child, 1, 'Fine', yesterday, '09:35');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toHaveLength(2);
    expect(sent[0]?.[0]?.planned_schedule_ref).toBeNull();
    expect(sent[0]?.[1]?.planned_schedule_ref).toBe(MAIN);
    expect(sent[0]?.[0]?.session_ref).toBeNull();
    expect(sent[0]?.[1]?.session_ref).toBeNull();
    await waitFor(() =>
      expect(
        within(group).getAllByRole('button', { name: 'Correggi' }),
      ).toHaveLength(2),
    );
  });

  it('keeps a child outside its parent editable, highlights its range and offers explicit bounds correction', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      void init;
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor'))
        return mockResponse([
          {
            session_ref: 'parent',
            planned_schedule_ref: null,
            timing_material_state_ref: 'parent-state',
            started_at: yesterday + 'T09:00:00Z',
            ended_at: yesterday + 'T10:00:00Z',
            pause_ranges: [
              {
                started_at: yesterday + 'T09:20:00Z',
                ended_at: yesterday + 'T09:30:00Z',
              },
            ],
          },
        ]);
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const options = await screen.findAllByRole('button', {
      name: /Registra sessione/,
    });
    expect(options).toHaveLength(2);
    fireEvent.click(options[0]!);
    fireEvent.click(screen.getByRole('button', { name: 'Lettura' }));
    const child = screen
      .getByText('Lettura', { selector: 'h3' })
      .closest('article')!;
    setClock(child, 1, 'Inizio', yesterday, '09:15');
    setClock(child, 1, 'Fine', yesterday, '09:35');
    expect(within(child).getByText(/Inizio minimo|Fine massima/)).toBeTruthy();
    expect(child.querySelector('[data-invalid]')).not.toBeNull();
    expect(
      within(child).getByRole('textbox', { name: 'Intervallo 1 · Fine: ore' }),
    ).toHaveProperty('value', '09');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '35');
    // Only the invalid end control is marked, and blur clamps it.
    expect(
      child.querySelector('[data-time-field$=".start"][data-time-invalid]'),
    ).toBeNull();
    expect(
      child.querySelector('[data-time-field$=".end"][data-time-invalid]'),
    ).not.toBeNull();
    expect(
      within(child).queryByRole('button', { name: 'Adatta ai limiti' }),
    ).toBeNull();
    await act(async () => {});
    const endField = within(child).getByRole('textbox', {
      name: 'Intervallo 1 · Fine: minuti',
    });
    await act(async () => {
      endField.focus();
      endField.blur();
      await Promise.resolve();
    });
    expect(
      within(child).getByRole('textbox', { name: 'Intervallo 1 · Fine: ore' }),
    ).toHaveProperty('value', '09');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '20');
    expect(within(child).queryByText(/Inizio minimo|Fine massima/)).toBeNull();
    expect(fetcher.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(
      false,
    );
  });

  it('treats three unrecorded named Sessions as independent editable blocks when main is disabled', async () => {
    const planned = [
      MAIN,
      '019b0000-0000-7000-8000-000000000006',
      '019b0000-0000-7000-8000-000000000007',
    ];
    const submissions: Record<string, unknown>[][] = [];
    let stored: Record<string, unknown>[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'disabled',
          schedules: planned.map((schedule_ref, index) => ({
            schedule_ref,
            role_code: 'planned',
            presentation_order: index + 1,
            display_name: 'Sessione ' + (index + 1),
          })),
        });
      if (path.endsWith('/sessions/editor/batch') && init?.method === 'POST') {
        const payload = JSON.parse(
          typeof init.body === 'string' ? init.body : '',
        ) as {
          commands: Record<string, unknown>[];
        };
        submissions.push(payload.commands);
        stored = payload.commands.map((command, index) => ({
          session_ref: planned[index],
          planned_schedule_ref: command.planned_schedule_ref,
          timing_material_state_ref: planned[index],
          started_at: command.started_at,
          ended_at: command.ended_at,
          pause_ranges: command.pause_ranges,
        }));
        return mockResponse(stored);
      }
      if (path.endsWith('/sessions/editor')) return mockResponse(stored);
      if (path.endsWith('/auth/session'))
        return mockResponse({ csrf_token: 'test' });
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Scrivere"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const independent = await screen.findByText('Sessione 1');
    const list = independent.closest('[aria-label="Sessioni non registrate"]');
    expect(list).not.toBeNull();
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    for (const [index, title] of [
      'Sessione 1',
      'Sessione 2',
      'Sessione 3',
    ].entries()) {
      const choice = within(list as HTMLElement)
        .getByText(title, { selector: 'h3' })
        .closest('article')!;
      fireEvent.click(within(choice).getByRole('button', { name: 'Registra' }));
      const card = screen
        .getByText(title, { selector: 'h3' })
        .closest('article')!;
      setClock(card, 1, 'Inizio', yesterday, '09:00');
      setClock(card, 1, 'Fine', yesterday, '10:00');
      expect(index).toBeGreaterThanOrEqual(0);
    }
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(submissions).toHaveLength(1));
    expect(submissions[0]).toHaveLength(3);
    expect(
      submissions[0]!.map((command) => command.planned_schedule_ref),
    ).toEqual(planned);
  });

  it('resumes one child in both main intervals, persists a single paused attempt, and keeps Save outside the scroller', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const onSaved = vi.fn();
    const onClose = vi.fn();
    const posted: Array<{ commands: Array<Record<string, unknown>> }> = [];
    let stored: Record<string, unknown>[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/auth/session'))
        return mockResponse({ csrf_token: 'test' });
      if (path.endsWith('/sessions/editor/batch') && init?.method === 'POST') {
        const request = JSON.parse(
          typeof init.body === 'string' ? init.body : '',
        ) as {
          commands: Array<Record<string, unknown>>;
        };
        posted.push(request);
        stored = request.commands.map((command, index) => ({
          session_ref:
            index === 0
              ? '019b0000-0000-7000-8000-000000000004'
              : '019b0000-0000-7000-8000-000000000005',
          timing_material_state_ref:
            index === 0
              ? '019b0000-0000-7000-8000-000000000006'
              : '019b0000-0000-7000-8000-000000000007',
          planned_schedule_ref: command.planned_schedule_ref,
          started_at: command.started_at,
          ended_at: command.ended_at,
          pause_ranges: command.pause_ranges,
        }));
        return mockResponse(stored);
      }
      if (path.endsWith('/sessions/editor')) return mockResponse(stored);
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={onClose}
        onSaved={onSaved}
      />,
    );
    const mainTitle = await screen.findByText('Sessione attività');
    const group = mainTitle.closest<HTMLElement>(
      'section.timeline-session-editor__group',
    )!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:15');
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    setClock(group, 2, 'Inizio', yesterday, '09:20');
    setClock(group, 2, 'Fine', yesterday, '09:35');
    const parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    expect(parents).toHaveLength(2);

    fireEvent.click(
      within(parents[0]!).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(
      within(parents[0]!).getByRole('button', { name: 'Lettura' }),
    );
    const firstChild =
      parents[0]!.querySelector<HTMLElement>('article.is-child')!;
    setClock(firstChild, 1, 'Inizio', yesterday, '09:02');
    setClock(firstChild, 1, 'Fine', yesterday, '09:12');

    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: 'Lettura · Riprendi' }),
    );
    const secondChild =
      parents[1]!.querySelector<HTMLElement>('article.is-child')!;
    expect(secondChild).not.toBeNull();
    setClock(secondChild, 2, 'Inizio', yesterday, '09:22');
    setClock(secondChild, 2, 'Fine', yesterday, '09:32');
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(1);
    expect(parents[1]!.querySelectorAll('article.is-child')).toHaveLength(1);
    expect(group.querySelectorAll('article.is-child')).toHaveLength(2);

    const region = screen.getByRole('region', {
      name: 'Intervalli e Sessioni',
    });
    const save = screen.getByRole('button', { name: 'Salva modifiche' });
    expect(region.contains(save)).toBe(false);
    expect(save.closest('footer')?.className).toContain(
      'timeline-session-editor__footer',
    );
    fireEvent.click(save);
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    expect(onClose).not.toHaveBeenCalled();
    expect(posted).toHaveLength(1);
    expect(posted[0]!.commands).toHaveLength(2);
    expect(posted[0]!.commands[0]!.planned_schedule_ref).toBeNull();
    expect(posted[0]!.commands[1]!.planned_schedule_ref).toBe(MAIN);
    expect(posted[0]!.commands[1]!.pause_ranges).toEqual([
      {
        started_at: yesterday + 'T09:12:00.000Z',
        ended_at: yesterday + 'T09:22:00.000Z',
      },
    ]);
    expect(stored).toHaveLength(2);
    expect(group.querySelectorAll('article.is-child')).toHaveLength(2);
  });

  it('continues an already recorded child across a parent pause by correcting the same attempt', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const mainRef = '019b0000-0000-7000-8000-000000000004';
    const childRef = '019b0000-0000-7000-8000-000000000005';
    const mainState = '019b0000-0000-7000-8000-000000000006';
    const childState = '019b0000-0000-7000-8000-000000000007';
    const onSaved = vi.fn();
    const parent = {
      session_ref: mainRef,
      timing_material_state_ref: mainState,
      planned_schedule_ref: null,
      started_at: yesterday + 'T09:00:00Z',
      ended_at: yesterday + 'T09:35:00Z',
      pause_ranges: [
        {
          started_at: yesterday + 'T09:15:00Z',
          ended_at: yesterday + 'T09:20:00Z',
        },
      ],
    };
    let records: Record<string, unknown>[] = [
      parent,
      {
        session_ref: childRef,
        timing_material_state_ref: childState,
        planned_schedule_ref: MAIN,
        started_at: yesterday + 'T09:02:00Z',
        ended_at: yesterday + 'T09:12:00Z',
        pause_ranges: [],
      },
    ];
    const corrections: Array<Record<string, unknown>> = [];
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [
              {
                schedule_ref: MAIN,
                role_code: 'planned',
                presentation_order: 1,
                display_name: 'Lettura',
              },
            ],
          });
        if (path.endsWith('/auth/session'))
          return mockResponse({ csrf_token: 'test' });
        if (
          path.endsWith('/sessions/editor/batch') &&
          init?.method === 'POST'
        ) {
          const payload = JSON.parse(
            typeof init.body === 'string' ? init.body : '',
          ) as {
            commands: Array<Record<string, unknown>>;
          };
          expect(payload.commands).toHaveLength(1);
          corrections.push(payload.commands[0]!);
          records = [
            parent,
            {
              ...payload.commands[0]!,
              session_ref: childRef,
              timing_material_state_ref: '019b0000-0000-7000-8000-000000000008',
            },
          ];
          return mockResponse(records.slice(1));
        }
        if (path.endsWith('/sessions/editor')) return mockResponse(records);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
        onSaved={onSaved}
      />,
    );
    const first = await screen.findByText('Sessione attività');
    const group = first.closest<HTMLElement>(
      'section.timeline-session-editor__group',
    )!;
    const parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    expect(parents).toHaveLength(2);
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(1);
    expect(parents[1]!.querySelectorAll('article.is-child')).toHaveLength(0);
    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: 'Lettura · Riprendi' }),
    );
    const secondChild =
      parents[1]!.querySelector<HTMLElement>('article.is-child')!;
    expect(secondChild).not.toBeNull();
    setClock(secondChild, 2, 'Inizio', yesterday, '09:22');
    setClock(secondChild, 2, 'Fine', yesterday, '09:32');
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    expect(corrections).toHaveLength(1);
    expect(corrections[0]?.session_ref).toBe(childRef);
    expect(corrections[0]?.expected_material_state_ref).toBe(childState);
    expect(corrections[0]?.pause_ranges).toHaveLength(1);
    expect(records).toHaveLength(2);
    expect(group.querySelectorAll('article.is-child')).toHaveLength(2);
  });

  it('keeps a child attached and all its clock fields writable while the main interval becomes temporarily invalid', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const posted: unknown[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor')) return mockResponse([]);
      if (init?.method === 'POST') posted.push(init);
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '10:00');
    fireEvent.click(
      within(group).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(within(group).getByRole('button', { name: 'Lettura' }));
    const parent = group.querySelector<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    )!;
    const child = parent.querySelector<HTMLElement>('article.is-child')!;
    setClock(child, 1, 'Inizio', yesterday, '09:10');
    setClock(child, 1, 'Fine', yesterday, '09:40');
    // A temporarily inverted parent interval must not unmount the child,
    // reset its time inputs, or close its edit controls.
    const mainFields = parent.querySelector<HTMLElement>(
      ':scope > .timeline-session-editor__interval-block',
    )!;
    setClock(mainFields, 1, 'Fine', yesterday, '08:55');
    expect(parent.querySelector('article.is-child')).toBe(child);
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Inizio: ore',
      }),
    ).toHaveProperty('value', '09');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '40');
    setClock(mainFields, 1, 'Fine', yesterday, '10:15');
    expect(parent.querySelector('article.is-child')).toBe(child);
    setClock(child, 1, 'Fine', yesterday, '09:50');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '50');
    expect(posted).toHaveLength(0);
  });

  it('does not move a resumed child between main slices while editing its clock across a parent boundary', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [
              {
                schedule_ref: MAIN,
                role_code: 'planned',
                presentation_order: 1,
                display_name: 'Lettura',
              },
            ],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:15');
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    setClock(group, 2, 'Inizio', yesterday, '09:20');
    setClock(group, 2, 'Fine', yesterday, '09:40');
    const parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(
      within(parents[1]!).getByRole('button', { name: 'Lettura' }),
    );
    const child = parents[1]!.querySelector<HTMLElement>('article.is-child')!;
    setClock(child, 1, 'Inizio', yesterday, '09:25');
    setClock(child, 1, 'Fine', yesterday, '09:35');
    // The edited time now starts in the *first* parent slice, but the row
    // must not jump away from the second parent while it is incomplete.
    setClock(child, 1, 'Inizio', yesterday, '09:10');
    expect(parents[1]!.querySelector('article.is-child')).toBe(child);
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(0);
    expect(within(child).getByText(/Inizio minimo|Fine massima/)).toBeTruthy();
    setClock(child, 1, 'Inizio', yesterday, '09:25');
    expect(parents[1]!.querySelector('article.is-child')).toBe(child);
    expect(within(child).queryByText(/Inizio minimo|Fine massima/)).toBeNull();
    // Even while a main clock is temporarily inverted, the other parent
    // and its child remain reachable and independently editable.
    const firstMain = parents[0]!.querySelector<HTMLElement>(
      ':scope > .timeline-session-editor__interval-block',
    )!;
    setClock(firstMain, 1, 'Fine', yesterday, '08:30');
    expect(parents[1]!.querySelector('article.is-child')).toBe(child);
    setClock(firstMain, 1, 'Fine', yesterday, '09:15');
    expect(parents[1]!.querySelector('article.is-child')).toBe(child);
  });

  it('allows all three named children to be edited independently without locking the others when one is invalid', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const planned = [
      MAIN,
      '019b0000-0000-7000-8000-000000000006',
      '019b0000-0000-7000-8000-000000000007',
    ];
    const onSaved = vi.fn();
    const submitted: Array<Array<Record<string, unknown>>> = [];
    let records: Record<string, unknown>[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: planned.map((schedule_ref, index) => ({
              schedule_ref,
              role_code: 'planned',
              presentation_order: index + 1,
              display_name: 'Sessione ' + (index + 1),
            })),
          });
        if (path.endsWith('/auth/session'))
          return mockResponse({ csrf_token: 'test' });
        if (
          path.endsWith('/sessions/editor/batch') &&
          init?.method === 'POST'
        ) {
          const payload = JSON.parse(requestBodyText(init)) as {
            commands: Array<Record<string, unknown>>;
          };
          submitted.push(payload.commands);
          records = payload.commands.map((command, index) => ({
            ...command,
            session_ref:
              '019b0000-0000-7000-8000-0000000000' + String(index + 10),
            timing_material_state_ref:
              '019b0000-0000-7000-8000-0000000000' + String(index + 20),
          }));
          return mockResponse(records);
        }
        if (path.endsWith('/sessions/editor')) return mockResponse(records);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
        onSaved={onSaved}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '10:00');
    const parent = group.querySelector<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    )!;
    for (const name of ['Sessione 1', 'Sessione 2', 'Sessione 3']) {
      fireEvent.click(
        within(parent).getByRole('button', { name: /Registra sessione/ }),
      );
      fireEvent.click(within(parent).getByRole('button', { name }));
    }
    expect(parent.querySelectorAll('article.is-child')).toHaveLength(3);
    const cards = ['Sessione 1', 'Sessione 2', 'Sessione 3'].map((name) =>
      within(parent)
        .getByText(name, { selector: 'h3' })
        .closest<HTMLElement>('article')!,
    );
    setClock(cards[0]!, 1, 'Inizio', yesterday, '09:05');
    setClock(cards[0]!, 1, 'Fine', yesterday, '09:15');
    setClock(cards[1]!, 1, 'Inizio', yesterday, '10:15');
    setClock(cards[1]!, 1, 'Fine', yesterday, '10:30');
    expect(
      within(cards[1]!).getByText(/Inizio minimo|Fine massima/),
    ).toBeTruthy();
    setClock(cards[2]!, 1, 'Inizio', yesterday, '09:20');
    setClock(cards[2]!, 1, 'Fine', yesterday, '09:30');
    expect(parent.querySelectorAll('article.is-child')).toHaveLength(3);
    expect(
      within(cards[0]!).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '15');
    expect(
      within(cards[2]!).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '30');
    setClock(cards[1]!, 1, 'Inizio', yesterday, '09:35');
    setClock(cards[1]!, 1, 'Fine', yesterday, '09:45');
    expect(
      within(cards[1]!).queryByText(/Inizio minimo|Fine massima/),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    expect(submitted).toHaveLength(1);
    expect(submitted[0]).toHaveLength(4);
    expect(
      submitted[0]!.map((command) => command.planned_schedule_ref),
    ).toEqual([null, ...planned]);
    expect(
      new Set(submitted[0]!.map((command) => command.planned_schedule_ref))
        .size,
    ).toBe(4);
  });

  it('restores child placement when a recorded main interval deletion is cancelled', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const main = {
      session_ref: '019b0000-0000-7000-8000-000000000004',
      planned_schedule_ref: null,
      timing_material_state_ref: '019b0000-0000-7000-8000-000000000009',
      started_at: yesterday + 'T09:00:00Z',
      ended_at: yesterday + 'T09:35:00Z',
      pause_ranges: [
        {
          started_at: yesterday + 'T09:15:00Z',
          ended_at: yesterday + 'T09:20:00Z',
        },
      ],
    };
    const child = {
      session_ref: '019b0000-0000-7000-8000-000000000005',
      planned_schedule_ref: MAIN,
      timing_material_state_ref: '019b0000-0000-7000-8000-000000000010',
      started_at: yesterday + 'T09:22:00Z',
      ended_at: yesterday + 'T09:32:00Z',
      pause_ranges: [],
    };
    const fetcher = vi.fn((input: RequestInfo | URL) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor')) return mockResponse([main, child]);
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    let parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    expect(parents).toHaveLength(2);
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(0);
    expect(parents[1]!.querySelectorAll('article.is-child')).toHaveLength(1);
    const firstMain = parents[0]!.querySelector<HTMLElement>(
      ':scope > .timeline-session-editor__interval-block',
    )!;
    fireEvent.click(
      within(firstMain).getByRole('button', { name: 'Correggi' }),
    );
    fireEvent.click(
      within(firstMain).getByRole('button', { name: 'Rimuovi intervallo 1' }),
    );
    parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    expect(parents).toHaveLength(1);
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(1);
    fireEvent.click(within(group).getByRole('button', { name: 'Annulla' }));
    parents = group.querySelectorAll<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    );
    expect(parents).toHaveLength(2);
    expect(parents[0]!.querySelectorAll('article.is-child')).toHaveLength(0);
    expect(parents[1]!.querySelectorAll('article.is-child')).toHaveLength(1);
    expect(fetcher).toHaveBeenCalledTimes(2);
  });

  it('lets an unrecorded child be drafted while the main end clock is temporarily before its start', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    const writes: unknown[] = [];
    const fetcher = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = fetchPath(input);
      if (path.endsWith('/children'))
        return mockResponse({
          parent_activity_ref: ACTIVITY,
          session_capture_mode: 'record_and_live',
          schedules: [
            {
              schedule_ref: MAIN,
              role_code: 'planned',
              presentation_order: 1,
              display_name: 'Lettura',
            },
          ],
        });
      if (path.endsWith('/sessions/editor')) return mockResponse([]);
      if (init?.method === 'POST') writes.push(init);
      throw new Error('Unexpected request: ' + path);
    });
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="test1"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '08:50');
    const parent = group.querySelector<HTMLElement>(
      '.timeline-session-editor__parent-interval',
    )!;
    const add = within(parent).getByRole('button', {
      name: /Registra sessione/,
    });
    expect(add).not.toHaveProperty('disabled', true);
    const endMinute = within(parent).getByRole('textbox', {
      name: 'Intervallo 1 · Fine: minuti',
    });
    act(() => endMinute.focus());
    // Native mousedown would blur the clock and insert validation before
    // pointerup. Keep focus until the button's activation has been delivered.
    expect(fireEvent.mouseDown(add, { button: 0 })).toBe(false);
    expect(document.activeElement).toBe(endMinute);
    fireEvent.mouseUp(add, { button: 0 });
    fireEvent.click(add);
    fireEvent.click(within(parent).getByRole('button', { name: 'Lettura' }));
    const child = parent.querySelector<HTMLElement>('article.is-child')!;
    expect(child).not.toBeNull();
    const mainFields = parent.querySelector<HTMLElement>(
      ':scope > .timeline-session-editor__interval-block',
    )!;
    setClock(mainFields, 1, 'Fine', yesterday, '09:30');
    expect(parent.querySelector('article.is-child')).toBe(child);
    setClock(child, 1, 'Inizio', yesterday, '09:05');
    setClock(child, 1, 'Fine', yesterday, '09:20');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '20');
    expect(writes).toHaveLength(0);
  });

  it('normalizes the confirmed second start to one minute after the previous end', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Test"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:15');
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    setClock(group, 2, 'Inizio', yesterday, '09:05');
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: minuti',
      }),
    ).toHaveProperty('value', '05');
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '15');
    const startField = within(group).getByRole('textbox', {
      name: 'Intervallo 2 · Inizio: minuti',
    });
    await act(async () => {
      startField.focus();
      startField.blur();
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 2 · Inizio: minuti',
        }),
      ).toHaveProperty('value', '16');
    });
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('normalizes a named Session end to its parent maximum only after commit', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [
              {
                schedule_ref: MAIN,
                role_code: 'planned',
                presentation_order: 1,
                display_name: 'Lettura',
              },
            ],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Test"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:20');
    fireEvent.click(
      within(group).getByRole('button', { name: /Registra sessione/ }),
    );
    fireEvent.click(within(group).getByRole('button', { name: 'Lettura' }));
    const child = within(group)
      .getByText('Lettura', { selector: 'h3' })
      .closest<HTMLElement>('article')!;
    setClock(child, 1, 'Fine', yesterday, '09:40');
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveProperty('value', '40');
    const endField = within(child).getByRole('textbox', {
      name: 'Intervallo 1 · Fine: minuti',
    });
    await act(async () => {
      endField.focus();
      endField.blur();
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(
        within(child).getByRole('textbox', {
          name: 'Intervallo 1 · Fine: minuti',
        }),
      ).toHaveProperty('value', '20');
    });
    expect(within(child).queryByText(/Inizio minimo|Fine massima/)).toBeNull();
  });

  it('normalizes three main intervals when edited from bottom to top', async () => {
    const yesterday = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Test"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    const group = (
      await screen.findByText('Sessione attività')
    ).closest<HTMLElement>('section.timeline-session-editor__group')!;
    setClock(group, 1, 'Inizio', yesterday, '09:00');
    setClock(group, 1, 'Fine', yesterday, '09:10');
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    setClock(group, 2, 'Fine', yesterday, '09:20');
    fireEvent.click(
      within(group).getByRole('button', { name: /Aggiungi intervallo/ }),
    );
    expect(
      group.querySelectorAll('.timeline-session-editor__parent-interval'),
    ).toHaveLength(3);

    // TimeControl schedules focus to the minute field after editing the hour.
    // Drain those tasks, then use real focus transitions rather than dispatching
    // a synthetic blur while document.activeElement still points inside it.
    await act(async () => {});
    expect(
      within(group).getByRole('textbox', {
        name: 'Intervallo 2 · Inizio: minuti',
      }),
    ).toHaveProperty('value', '11');

    const confirmClock = async (interval: number, edge: 'Inizio' | 'Fine') => {
      await act(async () => {});
      const field = within(group).getByRole('textbox', {
        name: 'Intervallo ' + interval + ' · ' + edge + ': minuti',
      });
      await act(async () => {
        field.focus();
        field.blur();
        await Promise.resolve();
      });
      expect(document.activeElement).not.toBe(field);
    };

    setClock(group, 3, 'Inizio', yesterday, '09:18');
    await confirmClock(3, 'Inizio');
    await waitFor(() =>
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 3 · Inizio: minuti',
        }),
      ).toHaveProperty('value', '21'),
    );

    setClock(group, 2, 'Fine', yesterday, '09:30');
    await confirmClock(2, 'Fine');
    await waitFor(() =>
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 2 · Fine: minuti',
        }),
      ).toHaveProperty('value', '20'),
    );

    setClock(group, 1, 'Fine', yesterday, '09:19');
    await confirmClock(1, 'Fine');
    await waitFor(() =>
      expect(
        within(group).getByRole('textbox', {
          name: 'Intervallo 1 · Fine: minuti',
        }),
      ).toHaveProperty('value', '10'),
    );
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it.each(['initial', 'recording', 'non-performance'])(
    'footer Cancel closes the %s editor without persisting the draft',
    async (state) => {
      const closed = vi.fn();
      const fetcher = vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      });
      vi.stubGlobal('fetch', fetcher);
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Test"
          timeZone="Etc/UTC"
          onClose={closed}
        />,
      );
      await screen.findByText('Sessione attività');
      if (state !== 'initial')
        fireEvent.click(
          screen.getByRole('button', {
            name: state === 'recording' ? 'Registra' : 'Non svolta',
          }),
        );
      const readsBeforeClose = fetcher.mock.calls.length;
      const footer = screen.getByRole('contentinfo');
      fireEvent.click(
        within(footer).getByRole('button', {
          name: 'Annulla',
        }),
      );
      if (state !== 'initial') {
        expect(closed).not.toHaveBeenCalled();
        fireEvent.click(
          screen.getByRole('button', { name: 'Scarta modifiche' }),
        );
      }
      expect(closed).toHaveBeenCalledOnce();
      expect(fetcher).toHaveBeenCalledTimes(readsBeforeClose);
    },
  );

  it('starts with an explicit main choice and dynamically removes assigned children from Non registrate', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = fetchPath(input);
        if (path.endsWith('/children'))
          return mockResponse({
            parent_activity_ref: ACTIVITY,
            session_capture_mode: 'record_and_live',
            schedules: [
              {
                schedule_ref: MAIN,
                role_code: 'planned',
                display_name: 'Focus',
                presentation_order: 0,
              },
            ],
          });
        if (path.endsWith('/sessions/editor')) return mockResponse([]);
        throw new Error('Unexpected request: ' + path);
      }),
    );
    render(
      <ActivitySessionRecordingEditor
        activityRef={ACTIVITY}
        activityTitle="Test"
        timeZone="Etc/UTC"
        onClose={vi.fn()}
      />,
    );
    await screen.findByText('Sessione attività');
    expect(
      screen.queryByRole('textbox', { name: 'Intervallo 1 · Inizio: ore' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Registra' }));
    const notPerformed = screen.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    expect(
      within(notPerformed).getByRole('heading', { name: 'Focus' }),
    ).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Registra sessione/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Focus' }));
    expect(
      screen.queryByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeNull();
    fireEvent.click(
      screen.getByRole('button', { name: 'Rimuovi Focus da intervallo 1' }),
    );
    const restored = screen.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    expect(
      within(restored).getByRole('heading', { name: 'Focus' }),
    ).toBeTruthy();
  });
  it.each(['Registra', 'Non svolta'])(
    'omits Sessioni non svolte for a main without children after %s',
    async (choice) => {
      vi.stubGlobal(
        'fetch',
        vi.fn((input: RequestInfo | URL) => {
          const path = fetchPath(input);
          if (path.endsWith('/children'))
            return mockResponse({
              parent_activity_ref: ACTIVITY,
              session_capture_mode: 'record_and_live',
              schedules: [],
            });
          if (path.endsWith('/sessions/editor')) return mockResponse([]);
          throw new Error('Unexpected request: ' + path);
        }),
      );
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Test"
          timeZone="Etc/UTC"
          onClose={vi.fn()}
        />,
      );
      await screen.findByText('Sessione attività');
      fireEvent.click(screen.getByRole('button', { name: choice }));
      expect(
        screen.queryByRole('region', { name: 'Sessioni non svolte' }),
      ).toBeNull();
      expect(screen.queryByText('Nessuna Sessione non svolta.')).toBeNull();
    },
  );
  it.each([true, false])(
    'saves an explicit non-performance without timing, main enabled=%s',
    async (mainEnabled) => {
      let marks: (string | null)[] = [];
      let payload: {
        commands: unknown[];
        not_performed: (string | null)[];
      } | null = null;
      const closed = vi.fn();
      vi.stubGlobal(
        'fetch',
        vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
          const path = fetchPath(input);
          if (path.endsWith('/children'))
            return mockResponse({
              parent_activity_ref: ACTIVITY,
              session_capture_mode: mainEnabled
                ? 'record_and_live'
                : 'disabled',
              not_performed: marks,
              schedules: [
                {
                  schedule_ref: MAIN,
                  role_code: 'planned',
                  display_name: 'Focus',
                  presentation_order: 0,
                },
              ],
            });
          if (path.endsWith('/sessions/editor')) return mockResponse([]);
          if (path.endsWith('/auth/session'))
            return mockResponse({ csrf_token: 'test' });
          if (
            path.endsWith('/sessions/editor/batch') &&
            init?.method === 'POST'
          ) {
            payload = JSON.parse(requestBodyText(init)) as typeof payload;
            marks = mainEnabled ? [null, MAIN] : [MAIN];
            return mockResponse([]);
          }
          throw new Error('Unexpected request: ' + path);
        }),
      );
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Test"
          timeZone="Etc/UTC"
          onClose={closed}
        />,
      );
      await screen.findByText(mainEnabled ? 'Sessione attività' : 'Focus');
      fireEvent.click(screen.getByRole('button', { name: 'Non svolta' }));
      expect(screen.queryByRole('textbox', { name: /Inizio: ore/ })).toBeNull();
      expect(closed).not.toHaveBeenCalled();
      if (mainEnabled) {
        const absent = screen.getByRole('region', {
          name: 'Sessioni non svolte',
        });
        expect(within(absent).getByRole('listitem').textContent).toBe('Focus');
      }
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() => expect(closed).toHaveBeenCalledOnce());
      expect(payload).toEqual({
        commands: [],
        not_performed: [mainEnabled ? null : MAIN],
        reopen_not_performed: [],
        outcome_operation_id: expect.any(String) as unknown,
      });
    },
  );
  it.each([
    [true, false],
    [false, false],
    [true, true],
    [false, true],
  ])(
    'corrects a saved non-performance without losing the choice, main=%s record=%s',
    async (mainEnabled, record) => {
      const target = mainEnabled ? null : MAIN;
      let marks: (string | null)[] = [target];
      let records: unknown[] = [];
      const posted: Record<string, unknown>[] = [];
      const closed = vi.fn();
      vi.stubGlobal(
        'fetch',
        vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
          const path = fetchPath(input);
          if (path.endsWith('/children'))
            return mockResponse({
              parent_activity_ref: ACTIVITY,
              session_capture_mode: mainEnabled
                ? 'record_and_live'
                : 'disabled',
              not_performed: marks,
              schedules: mainEnabled
                ? []
                : [
                    {
                      schedule_ref: MAIN,
                      role_code: 'planned',
                      display_name: 'Focus',
                      presentation_order: 0,
                    },
                  ],
            });
          if (path.endsWith('/sessions/editor')) return mockResponse(records);
          if (path.endsWith('/auth/session'))
            return mockResponse({ csrf_token: 'test' });
          if (
            path.endsWith('/sessions/editor/batch') &&
            init?.method === 'POST' &&
            typeof init.body === 'string'
          ) {
            const body = JSON.parse(init.body) as {
              commands: { started_at: string; ended_at: string }[];
              reopen_not_performed: (string | null)[];
            };
            posted.push(body);
            marks = [];
            const command = body.commands[0];
            if (command)
              records = [
                {
                  ...command,
                  session_ref: MAIN,
                  planned_schedule_ref: target,
                  timing_material_state_ref: ACTIVITY,
                  pause_ranges: [],
                },
              ];
            return mockResponse(
              command
                ? [{ session_ref: MAIN, timing_material_state_ref: ACTIVITY }]
                : [],
            );
          }
          throw new Error('Unexpected request: ' + path);
        }),
      );
      render(
        <ActivitySessionRecordingEditor
          activityRef={ACTIVITY}
          activityTitle="Correzione"
          timeZone="Etc/UTC"
          onClose={closed}
        />,
      );
      fireEvent.click(await screen.findByRole('button', { name: 'Correggi' }));
      expect(screen.getByRole('button', { name: /^Registra$/ })).toBeTruthy();
      expect(posted).toHaveLength(0);
      if (record)
        fireEvent.click(screen.getByRole('button', { name: /^Registra$/ }));
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() => expect(closed).toHaveBeenCalledOnce());
      expect(posted[0]).toMatchObject({
        reopen_not_performed: [target],
        not_performed: [],
      });
      expect((posted[0]?.commands as unknown[]).length).toBe(record ? 1 : 0);
    },
  );
  it('keeps untouched children unregistered when saving a real main', async () => {
    const model = outcomeFixture();
    await screen.findByText('Sessione attività');
    fireEvent.click(screen.getByRole('button', { name: 'Registra' }));
    expect(
      screen.getByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeTruthy();
    expect(
      screen.queryByRole('region', { name: 'Sessioni non svolte' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
    expect(model.writes[0]?.commands).toHaveLength(1);
    expect(model.writes[0]?.not_performed).toEqual([]);
    expect(model.marks).toEqual([]);
  });

  it.each([false, true])(
    'registers an untouched child directly under an unchanged saved main, splitMain=%s',
    async (splitMain) => {
      const model = outcomeFixture({
        recorded: true,
        extra: true,
        splitMain,
        childRecording: splitMain ? '' : 'ended',
      });
      const before = structuredClone(model.records);
      const missing = await screen.findByRole('region', {
        name: 'Sessioni non registrate',
      });
      const choice = within(missing)
        .getByRole('heading', { name: 'Seconda' })
        .closest('article')!;
      expect(
        within(choice).getByRole('button', { name: 'Non svolta' }),
      ).toBeTruthy();
      fireEvent.click(within(choice).getByRole('button', { name: 'Registra' }));
      const main = screen
        .getByText('Sessione attività')
        .closest('section.has-main')!;
      const parents = main.querySelectorAll<HTMLElement>(
        ':scope > .timeline-session-editor__parent-interval',
      );
      expect(parents).toHaveLength(splitMain ? 2 : 1);
      const child = within(parents[0]!)
        .getByRole('heading', { name: 'Seconda' })
        .closest('article')!;
      expect(
        within(child).getByRole('textbox', {
          name: 'Intervallo 1 · Inizio: ore',
        }),
      ).toHaveProperty('value', before[0]!.started_at.slice(11, 13));
      const end = splitMain
        ? before[0]!.pause_ranges[0]!.started_at
        : before[0]!.ended_at!;
      expect(
        within(child).getByRole('textbox', {
          name: 'Intervallo 1 · Fine: minuti',
        }),
      ).toHaveProperty('value', end.slice(14, 16));
      for (const parent of parents) {
        // The parent stays in its saved summary; only the chosen child opens.
        expect(
          parent.querySelector(
            ':scope > .timeline-session-editor__interval-block input',
          ),
        ).toBeNull();
      }
      if (splitMain)
        expect(
          within(parents[1]!).queryByRole('heading', { name: 'Seconda' }),
        ).toBeNull();
      expect(model.records).toEqual(before);
      expect(model.writes).toEqual([]);
      fireEvent.click(
        within(child).getByRole('button', {
          name: 'Rimuovi Seconda da intervallo 1',
        }),
      );
      const restored = screen.getByRole('region', {
        name: 'Sessioni non registrate',
      });
      const restoredChoice = within(restored)
        .getByRole('heading', { name: 'Seconda' })
        .closest('article')!;
      expect(
        within(restoredChoice).getByRole('button', { name: 'Registra' }),
      ).toBeTruthy();
      expect(
        screen.getByRole('button', { name: 'Salva modifiche' }),
      ).toHaveProperty('disabled', true);
      expect(model.records).toEqual(before);
    },
  );

  it('registers a child from the unregistered section while its main is still a draft', async () => {
    const model = outcomeFixture();
    fireEvent.click(await screen.findByRole('button', { name: 'Registra' }));
    const missing = screen.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    fireEvent.click(within(missing).getByRole('button', { name: 'Registra' }));
    expect(
      screen.queryByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeNull();
    const child = screen
      .getByRole('heading', { name: 'Focus' })
      .closest('article')!;
    expect(
      within(child).getByRole('textbox', {
        name: 'Intervallo 1 · Inizio: minuti',
      }),
    ).toBeTruthy();
    expect(model.writes).toEqual([]);
    expect(model.marks).toEqual([]);
  });

  it('keeps retroactive child registration disabled while the main is live', async () => {
    const model = outcomeFixture({ recorded: true, open: true });
    const missing = await screen.findByRole('region', {
      name: 'Sessioni non registrate',
    });
    const record = within(missing).getByRole('button', { name: 'Registra' });
    expect(record).toHaveProperty('disabled', true);
    fireEvent.click(record);
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', true);
    expect(model.writes).toEqual([]);
  });

  it('moves an explicitly absent child out of unregistered and excludes it from the interval menu until cancelled', async () => {
    const model = outcomeFixture();
    await screen.findByText('Sessione attività');
    fireEvent.click(screen.getByRole('button', { name: 'Registra' }));
    const missing = screen.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    fireEvent.click(
      within(missing).getByRole('button', { name: 'Non svolta' }),
    );
    expect(
      screen.queryByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeNull();
    const absent = screen.getByRole('region', { name: 'Sessioni non svolte' });
    expect(within(absent).getByText('Focus')).toBeTruthy();
    expect(
      screen.queryByRole('button', { name: /Registra sessione/ }),
    ).toBeNull();
    expect(model.writes).toEqual([]);
    fireEvent.click(within(absent).getByRole('button', { name: 'Annulla' }));
    expect(
      screen.queryByRole('region', { name: 'Sessioni non svolte' }),
    ).toBeNull();
    expect(
      screen.getByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeTruthy();
    expect(
      screen.getByRole('button', { name: /Registra sessione/ }),
    ).toBeTruthy();
  });

  it.each([
    [true, false],
    [false, false],
    [true, true],
    [false, true],
  ])(
    'stages a factual deletion and persists it only on Save, main=%s open=%s',
    async (main, open) => {
      const model = outcomeFixture({ main, open, recorded: true });
      fireEvent.click(
        await screen.findByRole('button', { name: 'Elimina registrazione' }),
      );
      const dialog = await screen.findByRole('alertdialog', {
        name: 'Eliminare la registrazione?',
      });
      expect(dialog.textContent).toContain(
        'Tempi e pause saranno cancellati definitivamente.',
      );
      if (open) expect(dialog.textContent).toContain('cronometro');
      expect(model.deletes).toEqual([]);
      fireEvent.click(
        within(dialog).getByRole('button', { name: 'Sì, elimina' }),
      );
      await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
      expect(model.deletes).toEqual([]);
      expect(model.writes).toEqual([]);
      expect(model.records).toHaveLength(1);
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
      expect(model.writes[0]?.deletions).toMatchObject({
        session_refs: [ATTEMPT],
      });
      expect(model.records).toEqual([]);
      expect(model.marks).toEqual([]);
    },
  );

  it('cancels the deletion dialog with Escape without closing the editor or deleting timing', async () => {
    const model = outcomeFixture({ recorded: true });
    fireEvent.click(
      await screen.findByRole('button', { name: 'Elimina registrazione' }),
    );
    const dialog = await screen.findByRole('alertdialog');
    await waitFor(() =>
      expect(document.activeElement).toBe(
        within(dialog).getByRole('button', { name: 'Annulla' }),
      ),
    );
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('alertdialog')).toBeNull();
    expect(model.deletes).toEqual([]);
    expect(model.records).toHaveLength(1);
    expect(model.closed).not.toHaveBeenCalled();
  });

  it.each([true, false])(
    'reports deletion conflict or stale preview without removing timing, stale=%s',
    async (stale) => {
      const model = outcomeFixture({ recorded: true, stale, conflict: !stale });
      fireEvent.click(
        await screen.findByRole('button', { name: 'Elimina registrazione' }),
      );
      if (!stale) {
        const dialog = await screen.findByRole('alertdialog');
        fireEvent.click(
          within(dialog).getByRole('button', { name: 'Sì, elimina' }),
        );
        fireEvent.click(
          screen.getByRole('button', { name: 'Salva modifiche' }),
        );
      }
      await screen.findByRole('alert');
      expect(screen.queryByRole('alertdialog')).toBeNull();
      expect(model.records).toHaveLength(1);
      expect(model.deletes).toHaveLength(0);
      expect(model.writes).toHaveLength(stale ? 0 : 1);
      expect(model.closed).not.toHaveBeenCalled();
    },
  );

  it.each([true, false])(
    'stages saved Non svolta deletion until the shared Save, main=%s',
    async (main) => {
      const model = outcomeFixture({ main, absent: true });
      fireEvent.click(
        await screen.findByRole('button', { name: 'Elimina registrazione' }),
      );
      const dialog = await screen.findByRole('alertdialog');
      expect(dialog.textContent).toContain('Non svolta');
      expect(model.writes).toEqual([]);
      fireEvent.click(
        within(dialog).getByRole('button', { name: 'Sì, elimina' }),
      );
      await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
      expect(model.writes).toEqual([]);
      expect(model.marks.length).toBeGreaterThan(0);
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
      expect(model.writes[0]).toMatchObject({
        commands: [],
        not_performed: [],
        deletions: { not_performed: [main ? null : NAMED] },
      });
      expect(model.marks).toEqual([]);
      expect(model.deletes).toEqual([]);
      expect(model.closed).toHaveBeenCalledOnce();
    },
  );
  it('discards a staged deletion and another Session draft together on Cancel', async () => {
    const model = outcomeFixture({ main: false, recorded: true, extra: true });
    const missing = await screen.findByRole('region', {
      name: 'Sessioni non registrate',
    });
    const choice = within(missing)
      .getByRole('heading', { name: 'Seconda' })
      .closest('article')!;
    fireEvent.click(within(choice).getByRole('button', { name: 'Registra' }));
    const card = screen
      .getByRole('heading', { name: 'Seconda' })
      .closest('article')!;
    const previousDay = new Date(Date.now() - 86_400_000)
      .toISOString()
      .slice(0, 10);
    setClock(card, 1, 'Inizio', previousDay, '08:00');
    setClock(card, 1, 'Fine', previousDay, '09:00');
    fireEvent.click(
      screen.getByRole('button', { name: 'Elimina registrazione' }),
    );
    const dialog = await screen.findByRole('alertdialog');
    fireEvent.click(
      within(dialog).getByRole('button', { name: 'Sì, elimina' }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    expect(
      within(card).getByRole('textbox', { name: 'Intervallo 1 · Inizio: ore' }),
    ).toHaveProperty('value', '08');
    expect(model.deletes).toHaveLength(0);
    expect(model.writes).toEqual([]);
    fireEvent.click(
      within(screen.getByRole('contentinfo')).getByRole('button', {
        name: 'Annulla',
      }),
    );
    expect(model.closed).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Scarta modifiche' }));
    expect(model.closed).toHaveBeenCalledOnce();
    expect(model.records).toHaveLength(1);
    expect(model.writes).toEqual([]);
  });
  it.each(['open', 'ended', 'absent'] as const)(
    'blocks main deletion until the saved child recording is removed, child=%s',
    async (childRecording) => {
      const model = outcomeFixture({ recorded: true, childRecording });
      await screen.findByText('Sessione attività');
      const controls = screen.getAllByRole('button', {
        name: 'Elimina registrazione',
      });
      expect(controls[0]).toHaveProperty('disabled', true);
      expect(controls[0]).toHaveProperty(
        'title',
        'Elimina prima le registrazioni delle Sessioni secondarie.',
      );
      expect(controls[1]).toHaveProperty('disabled', false);
      fireEvent.click(controls[1]!);
      const dialog = await screen.findByRole('alertdialog');
      fireEvent.click(
        within(dialog).getByRole('button', { name: 'Sì, elimina' }),
      );
      await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
      expect(
        screen.getByRole('button', { name: 'Elimina registrazione' }),
      ).toHaveProperty('disabled', false);
      expect(
        model.records.some((row) => row.planned_schedule_ref === null),
      ).toBe(true);
    },
  );

  it('keeps Correggi/Annulla next to deletion in the same interval action group', async () => {
    outcomeFixture({ recorded: true });
    const correct = await screen.findByRole('button', { name: 'Correggi' });
    const actions = correct.closest('.timeline-session-editor__actions')!;
    expect(
      within(actions as HTMLElement).getByRole('button', {
        name: 'Elimina registrazione',
      }),
    ).toBeTruthy();
    fireEvent.click(correct);
    const cancel = screen
      .getAllByRole('button', { name: 'Annulla' })
      .find((button) =>
        button.closest('.timeline-session-editor__interval-heading'),
      )!;
    expect(cancel).toBeTruthy();
    expect(
      within(cancel.parentElement!).getByRole('button', {
        name: 'Elimina registrazione',
      }),
    ).toBeTruthy();
    fireEvent.click(cancel);
    expect(screen.getByRole('button', { name: 'Correggi' })).toBeTruthy();
  });

  it.each(['footer', 'close', 'escape'] as const)(
    'keeps a staged deletion while continuing after a %s close request, then discards without writes',
    async (entry) => {
      const model = outcomeFixture({ recorded: true });
      fireEvent.click(
        await screen.findByRole('button', { name: 'Elimina registrazione' }),
      );
      const confirmation = await screen.findByRole('alertdialog', {
        name: 'Eliminare la registrazione?',
      });
      fireEvent.click(
        within(confirmation).getByRole('button', { name: 'Sì, elimina' }),
      );
      await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
      const requestClose = () => {
        if (entry === 'escape') {
          fireEvent.keyDown(
            screen.getByRole('dialog', {
              name: 'Registrazioni delle Sessioni',
            }),
            { key: 'Escape' },
          );
        } else if (entry === 'close') {
          fireEvent.click(
            screen.getByRole('button', { name: 'Chiudi registrazioni' }),
          );
        } else {
          fireEvent.click(
            within(screen.getByRole('contentinfo')).getByRole('button', {
              name: 'Annulla',
            }),
          );
        }
      };
      requestClose();
      const discard = screen.getByRole('alertdialog', {
        name: 'Modifiche non salvate',
      });
      fireEvent.click(
        within(discard).getByRole('button', { name: 'Continua a modificare' }),
      );
      expect(model.closed).not.toHaveBeenCalled();
      expect(
        screen.getByRole('button', { name: 'Salva modifiche' }),
      ).toHaveProperty('disabled', false);
      expect(model.records).toHaveLength(1);
      expect(model.writes).toEqual([]);
      expect(model.deletes).toEqual([]);
      requestClose();
      fireEvent.click(screen.getByRole('button', { name: 'Scarta modifiche' }));
      expect(model.closed).toHaveBeenCalledOnce();
      expect(model.records).toHaveLength(1);
      expect(model.writes).toEqual([]);
      expect(model.deletes).toEqual([]);
    },
  );

  it('saves explicitly staged child and main deletions in one group without calling standalone DELETE', async () => {
    const model = outcomeFixture({ recorded: true, childRecording: 'ended' });
    const originals = model.records.map((row) => row.session_ref);
    await screen.findByText('Sessione attività');
    const deleteButtons = screen.getAllByRole('button', {
      name: 'Elimina registrazione',
    });
    expect(deleteButtons[0]).toHaveProperty('disabled', true);
    fireEvent.click(deleteButtons[1]!);
    fireEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Sì, elimina',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    fireEvent.click(
      screen.getByRole('button', { name: 'Elimina registrazione' }),
    );
    fireEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Sì, elimina',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    expect(model.records.map((row) => row.session_ref)).toEqual(originals);
    expect(model.writes).toEqual([]);
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]?.deletions?.session_refs.slice().sort()).toEqual(
      originals.slice().sort(),
    );
    expect(model.writes[0]?.commands).toEqual([]);
    expect(model.records).toEqual([]);
    expect(model.deletes).toEqual([]);
  });

  it.each(['absent', 'mixed'] as const)(
    'accepts a saved main absence that recreates staged %s child outcomes by cascade',
    async (kind) => {
      const model = outcomeFixture({
        recorded: true,
        childRecording: kind === 'mixed' ? 'ended' : 'absent',
        extra: kind === 'mixed',
        extraAbsent: kind === 'mixed',
      });
      const originals = model.records.map((row) => row.session_ref);
      const originalMarks = [...model.marks];
      await screen.findByText('Sessione attività');
      for (let index = 0; index < (kind === 'mixed' ? 2 : 1); index++) {
        const childDelete = screen
          .getAllByRole('button', { name: 'Elimina registrazione' })
          .find((button) => !(button as HTMLButtonElement).disabled)!;
        expect(childDelete).toBeTruthy();
        fireEvent.click(childDelete);
        fireEvent.click(
          within(await screen.findByRole('alertdialog')).getByRole('button', {
            name: 'Sì, elimina',
          }),
        );
        await waitFor(() =>
          expect(screen.queryByRole('alertdialog')).toBeNull(),
        );
      }
      fireEvent.click(
        screen.getByRole('button', { name: 'Elimina registrazione' }),
      );
      fireEvent.click(
        within(await screen.findByRole('alertdialog')).getByRole('button', {
          name: 'Sì, elimina',
        }),
      );
      await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
      const main = screen
        .getByRole('heading', { name: 'Sessione attività' })
        .closest('section')!;
      fireEvent.click(within(main).getByRole('button', { name: 'Non svolta' }));
      expect(model.records.map((row) => row.session_ref)).toEqual(originals);
      expect(model.marks).toEqual(originalMarks);
      expect(model.writes).toEqual([]);
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
      expect(model.records).toEqual([]);
      expect(model.marks).toEqual(
        kind === 'mixed' ? [null, NAMED, MAIN] : [null, NAMED],
      );
      expect(model.writes).toHaveLength(1);
      expect(model.writes[0]).toMatchObject({
        commands: [],
        not_performed: [null],
        deletions: { not_performed: originalMarks },
      });
      expect(model.writes[0]!.deletions!.session_refs.slice().sort()).toEqual(
        originals.slice().sort(),
      );
      expect(model.deletes).toEqual([]);
      expect(screen.queryByRole('alert')).toBeNull();
    },
  );

  it('still refuses a retained deleted child absence when no replacement main absence was requested', async () => {
    const model = outcomeFixture({ recorded: true, childRecording: 'absent' });
    const controls = await screen.findAllByRole('button', {
      name: 'Elimina registrazione',
    });
    fireEvent.click(
      controls.find((button) => !(button as HTMLButtonElement).disabled)!,
    );
    fireEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Sì, elimina',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    model.readbackMarks = [NAMED];
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      'Eliminazione Non svolta non confermata dalla rilettura. Riprova.',
    );
    expect(model.closed).not.toHaveBeenCalled();
    expect(model.records).toHaveLength(1);
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]!.not_performed).toEqual([]);
    expect(model.writes[0]!.deletions!.not_performed).toEqual([NAMED]);
  });

  it('keeps an unchanged outcome retry identity but replaces it after canceling a named absence', async () => {
    const model = outcomeFixture({ main: false, extra: true, conflict: true });
    const missing = await screen.findByRole('region', {
      name: 'Sessioni non registrate',
    });
    for (const name of ['Focus', 'Seconda']) {
      const row = within(missing)
        .getByRole('heading', { name })
        .closest('article')!;
      fireEvent.click(within(row).getByRole('button', { name: 'Non svolta' }));
    }
    const save = screen.getByRole('button', { name: 'Salva modifiche' });
    fireEvent.click(save);
    await screen.findByRole('alert');
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]!.not_performed).toEqual([NAMED, MAIN]);

    fireEvent.click(save);
    await screen.findByRole('alert');
    expect(model.writes).toHaveLength(2);
    expect(model.writes[1]).toEqual(model.writes[0]);

    const absent = screen.getByRole('region', { name: 'Sessioni non svolte' });
    const second = within(absent).getByText('Seconda').closest('li')!;
    fireEvent.click(within(second).getByRole('button', { name: 'Annulla' }));
    model.rejectSave = false;
    fireEvent.click(save);
    await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
    expect(model.writes).toHaveLength(3);
    expect(model.writes[2]!.not_performed).toEqual([NAMED]);
    expect(model.writes[2]!.outcome_operation_id).not.toBe(
      model.writes[0]!.outcome_operation_id,
    );
    expect(model.marks).toEqual([NAMED]);
  });

  it('uses a fresh Save identity when a drafted main absence is canceled but its staged deletion remains', async () => {
    const model = outcomeFixture({ recorded: true, conflict: true });
    fireEvent.click(
      await screen.findByRole('button', { name: 'Elimina registrazione' }),
    );
    fireEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Sì, elimina',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    const main = screen
      .getByRole('heading', { name: 'Sessione attività' })
      .closest('section')!;
    fireEvent.click(within(main).getByRole('button', { name: 'Non svolta' }));
    const save = screen.getByRole('button', { name: 'Salva modifiche' });
    fireEvent.click(save);
    await screen.findByRole('alert');
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]!.not_performed).toEqual([null]);

    fireEvent.click(within(main).getByRole('button', { name: 'Annulla' }));
    model.rejectSave = false;
    fireEvent.click(save);
    await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
    expect(model.writes).toHaveLength(2);
    expect(model.writes[1]!.not_performed).toEqual([]);
    expect(model.writes[1]!.deletions).toEqual(model.writes[0]!.deletions);
    expect(model.writes[1]!.outcome_operation_id).not.toBe(
      model.writes[0]!.outcome_operation_id,
    );
    expect(model.records).toEqual([]);
    expect(model.marks).toEqual([]);
  });

  it('keeps a refused deletion draft and retries the unchanged Save with the same operation identity', async () => {
    const model = outcomeFixture({ recorded: true, conflict: true });
    fireEvent.click(
      await screen.findByRole('button', { name: 'Elimina registrazione' }),
    );
    fireEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Sì, elimina',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull());
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await screen.findByRole('alert');
    expect(model.records).toHaveLength(1);
    expect(model.closed).not.toHaveBeenCalled();
    expect(model.writes).toHaveLength(1);
    const first = model.writes[0];
    expect(first?.outcome_operation_id).toEqual(expect.any(String));
    model.rejectSave = false;
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(model.closed).toHaveBeenCalledOnce());
    expect(model.writes).toHaveLength(2);
    expect(model.writes[1]).toEqual(first);
    expect(model.records).toEqual([]);
    expect(model.deletes).toEqual([]);
  });
});
