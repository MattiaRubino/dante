import { domElement } from '../../../test-support/dom-element';
import { fetchRequestBody } from '../../../test-support/fetch-request';
import { fetchRequestUrl } from '../../../test-support/fetch-request';
// @vitest-environment jsdom

import { Temporal } from '@dante/time';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';

import { i18n } from '../../../bootstrap/i18n';
import { HomeCreateInteractionBridge } from '../../home/ui/home-create-interaction-bridge';
import type {
  TemporalAuthorActivityRequest,
  TemporalAuthorEventRequest,
  TemporalAuthoringDataSource,
  TemporalAuthoredActivityResult,
  TemporalAuthoredEventResult,
} from '../../temporal';
import { TemporalReminderControl } from './temporal-create-quick-reminder';
import { TEMPORAL_CREATE_RECENT_COLORS_KEY } from './temporal-create-recent-colors';
import {
  TemporalCreateEntry,
  type TemporalCreateInvocation,
} from './temporal-create-entry';

const DEFAULT_COLOR = '#EA5C12';
const SCHEDULE_REF = '0199a111-1111-7111-8111-111111111120';

beforeAll(async () => {
  await i18n.changeLanguage('it');
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  vi.unstubAllGlobals();
});

function activityResult(
  title: string,
  scheduled = false,
  dateSpan = false,
): TemporalAuthoredActivityResult {
  return Object.freeze({
    item: Object.freeze({
      subjectRef: '0199a111-1111-7111-8111-111111111111',
      title,
      createdAt: Temporal.Instant.from('2026-09-30T19:00:00Z'),
      description: null,
      location: null,
      colorCode: null,
      lifeAreaRef: null,
      lifeAreaAssignmentRevision: null,
      lifeAreaColorCode: null,
      lifeAreaRevision: null,
    }),
    schedule:
      scheduled || dateSpan
        ? Object.freeze({
            scheduleRef: SCHEDULE_REF,
            placementMaterialStateRef: '0199a111-1111-7111-8111-111111111121',
            placement: dateSpan
              ? Object.freeze({
                  kind: 'date-span' as const,
                  startDate: Temporal.PlainDate.from('2026-09-30'),
                  endDateExclusive: Temporal.PlainDate.from('2026-10-01'),
                })
              : Object.freeze({
                  kind: 'absolute-interval' as const,
                  startsAt: Temporal.Instant.from('2026-09-30T19:00:00Z'),
                  endsAt: Temporal.Instant.from('2026-09-30T19:30:00Z'),
                }),
          })
        : null,
    sessionCaptureMode: 'record',
    childGuardMode: 'none',
    plannedSlices: Object.freeze([]),
    activityIntervals: Object.freeze([]),
    children: Object.freeze([]),
    replayed: false,
  });
}

function eventResult(
  title: string,
  scheduled = false,
  dateSpan = false,
): TemporalAuthoredEventResult {
  return Object.freeze({
    ...activityResult(title, scheduled, dateSpan),
    agendaRevision: 0,
    agendaParts: Object.freeze([]),
  });
}

function renderEntry(
  contexts: readonly {
    id: string;
    label: string;
    tone: 'personal';
    revision?: number;
    colorCode?: string | null;
  }[] = [],
  scheduledResult = false,
  defaultDate = '2026-09-30',
  invocation?: TemporalCreateInvocation,
  dateSpanReceipt = false,
) {
  const activityRequests: TemporalAuthorActivityRequest[] = [];
  const eventRequests: TemporalAuthorEventRequest[] = [];
  const onAuthoredDateSpan =
    vi.fn<
      (
        kind: 'activity' | 'event',
        authored: TemporalAuthoredActivityResult | TemporalAuthoredEventResult,
      ) => void
    >();
  const source: TemporalAuthoringDataSource = {
    authorActivity: vi.fn<TemporalAuthoringDataSource['authorActivity']>(
      (request: TemporalAuthorActivityRequest) => {
        activityRequests.push(request);
        return Promise.resolve(
          activityResult(request.title, scheduledResult, dateSpanReceipt),
        );
      },
    ),
    authorEvent: vi.fn<TemporalAuthoringDataSource['authorEvent']>(
      (request: TemporalAuthorEventRequest) => {
        eventRequests.push(request);
        return Promise.resolve(
          eventResult(request.title, scheduledResult, dateSpanReceipt),
        );
      },
    ),
  };
  const rendered = render(
    <>
      <HomeCreateInteractionBridge />
      <div data-home-context-create-host />
      <TemporalCreateEntry
        defaultDate={Temporal.PlainDate.from(defaultDate)}
        request={invocation ?? null}
        contexts={contexts}
        authoringDataSource={source}
        onPreview={() => undefined}
        onApplied={() => false}
        onAuthoredDateSpan={onAuthoredDateSpan}
        creationEnabled={false}
      />
    </>,
  );
  const quickAdd = rendered.container.querySelector<HTMLButtonElement>(
    '.dante-timeline-quick-add',
  );
  if (!quickAdd) throw new Error('Expected Create trigger.');
  if (!invocation) fireEvent.click(quickAdd);
  return { ...rendered, activityRequests, eventRequests, onAuthoredDateSpan };
}

describe('Temporal Create U2 entry', () => {
  it('hides the planned Session add control at capacity and restores it after removal', () => {
    renderEntry();
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));
    const addSession = () =>
      within(screen.getByLabelText('Aggiungi Sessione pianificata')).getByRole(
        'button',
        { name: 'Sessione' },
      );
    // The control remains mounted until the hundredth click. Avoid walking
    // the growing tree for each click but still exercise all 100 additions.
    const add = addSession();
    for (let index = 0; index < 100; index += 1) {
      fireEvent.click(add);
    }
    expect(screen.getAllByLabelText('Nome Sessione')).toHaveLength(100);
    expect(screen.queryByLabelText('Aggiungi Sessione pianificata')).toBeNull();
    fireEvent.click(
      screen.getAllByRole('button', { name: 'Rimuovi Sessione' })[0]!,
    );
    expect(screen.getAllByLabelText('Nome Sessione')).toHaveLength(99);
    fireEvent.click(addSession());
    expect(screen.getAllByLabelText('Nome Sessione')).toHaveLength(100);
    expect(screen.queryByLabelText('Aggiungi Sessione pianificata')).toBeNull();
  }, 15_000);

  it('stages Event placement protection in Advanced Create and sends it with Add', async () => {
    const { eventRequests, activityRequests } = renderEntry();
    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Riunione protetta' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));

    const lock = screen.getByRole('button', { name: 'Blocca spostamenti' });
    expect(lock.getAttribute('aria-pressed')).toBe('false');
    fireEvent.click(lock);
    expect(
      screen
        .getByRole('button', { name: 'Sblocca spostamenti' })
        .getAttribute('aria-pressed'),
    ).toBe('true');
    expect(eventRequests).toHaveLength(0);
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(eventRequests).toHaveLength(1));
    expect(eventRequests[0]?.placementProtected).toBe(true);
    expect(activityRequests).toHaveLength(0);
  });

  it('opens a duplicated Activity directly in Advanced with its saved draft', async () => {
    const fields = {
      kind: 'activity' as const,
      title: 'Copia lavoro',
      date: '2026-10-07',
      startTime: '09:00',
      durationMinutes: 60,
      timeSemantics: 'timed' as const,
    };
    const invocation: TemporalCreateInvocation = {
      id: 1,
      date: Temporal.PlainDate.from('2026-10-07'),
      seed: fields,
      duplicate: {
        fields,
        advanced: {
          realityMode: 'review_on_end',
          objectives: [
            {
              id: 'new-goal',
              label: 'Finire',
              resultKind: 'boolean',
              comparatorCode: null,
              targetValue: '',
              targetMin: '',
              targetMax: '',
              unitCode: '',
              verificationMode: 'review_on_end',
            },
          ],
        },
      },
    };
    const { activityRequests, eventRequests } = renderEntry(
      [],
      false,
      '2026-10-07',
      invocation,
    );
    await waitFor(() =>
      expect(
        document.querySelector('[data-temporal-create-surface="advanced"]'),
      ).toBeTruthy(),
    );
    expect(screen.getByDisplayValue('Copia lavoro')).toBeTruthy();
    expect(screen.getByDisplayValue('Finire')).toBeTruthy();
    expect(
      screen.queryByRole('combobox', { name: 'Verifica obiettivo 1' }),
    ).toBeNull();
    expect(activityRequests).toHaveLength(0);
    expect(eventRequests).toHaveLength(0);
  });
  it('retries an Inspector duplicate invocation when a context update cancels its pending animation frame', () => {
    const scheduled = new Map<number, FrameRequestCallback>();
    let nextHandle = 0;
    vi.stubGlobal(
      'requestAnimationFrame',
      vi.fn((callback: FrameRequestCallback): number => {
        const handle = ++nextHandle;
        scheduled.set(handle, callback);
        return handle;
      }),
    );
    vi.stubGlobal(
      'cancelAnimationFrame',
      vi.fn((handle: number) => {
        scheduled.delete(handle);
      }),
    );

    const date = Temporal.PlainDate.from('2026-10-07');
    const fields = {
      kind: 'event' as const,
      title: 'Event duplicato',
      date: date.toString(),
      startTime: '10:20',
      durationMinutes: 60,
      timeSemantics: 'timed' as const,
    };
    const invocation: TemporalCreateInvocation = {
      id: 73,
      date,
      seed: fields,
      duplicate: { fields, advanced: {} },
    };
    const onPreview = vi.fn();
    const onApplied = vi.fn(() => false);
    const view = render(
      <TemporalCreateEntry
        defaultDate={date}
        contexts={[]}
        request={invocation}
        onPreview={onPreview}
        onApplied={onApplied}
        creationEnabled={false}
      />,
    );

    // Simulate a fresh Life Area catalogue before the scheduled open runs.
    // The old effect cancelled its animation frame but had already marked
    // the duplicate as consumed, so no composer could ever open.
    view.rerender(
      <TemporalCreateEntry
        defaultDate={date}
        contexts={[
          { id: 'updated-area', label: 'Area aggiornata', tone: 'personal' },
        ]}
        request={invocation}
        onPreview={onPreview}
        onApplied={onApplied}
        creationEnabled={false}
      />,
    );
    act(() => {
      for (const [handle, callback] of [...scheduled]) {
        scheduled.delete(handle);
        callback(0);
      }
    });
    expect(
      document.querySelector('[data-temporal-create="composer"]'),
    ).not.toBeNull();
    expect(screen.getByDisplayValue('Event duplicato')).toBeTruthy();
  });

  it('creates a normal Event with inactive legacy Scheduling values via the canonical authoring endpoint', async () => {
    const invocation: TemporalCreateInvocation = {
      id: 1001,
      date: Temporal.PlainDate.from('2026-11-23'),
      seed: {
        kind: 'event',
        title: 'Riunione',
        date: '2026-11-23',
        timeSemantics: 'timed',
        startTime: '15:15',
        durationMinutes: 30,
        scheduling: {
          windowStartTime: '05:00',
          earliestStartTime: '07:00',
          deadlineTime: '23:00',
        },
      },
    };
    const { activityRequests, eventRequests } = renderEntry(
      [],
      true,
      '2026-11-23',
      invocation,
    );
    await screen.findByDisplayValue('Riunione');
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(eventRequests).toHaveLength(1));
    expect(eventRequests[0]).toMatchObject({
      title: 'Riunione',
      placement: { kind: 'named-zone-local-interval' },
    });
    expect(activityRequests).toHaveLength(0);
    expect(
      screen.queryByText(
        'Non è stato possibile applicare la creazione. La bozza è ancora qui.',
      ),
    ).toBeNull();
  });

  it('resets abandoned Activity Sessions, intervals and settings when switching to Event and back', async () => {
    const { activityRequests, eventRequests } = renderEntry(
      [],
      false,
      '2132-03-06',
    );
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Titolo comune' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));

    const startHour = screen.getByRole('textbox', { name: 'Inizio: ore' });
    fireEvent.change(startHour, { target: { value: '14' } });
    fireEvent.blur(startHour);
    expect(screen.getByRole('textbox', { name: 'Inizio: ore' })).toHaveProperty(
      'value',
      '14',
    );

    const addSession = screen.getByLabelText('Aggiungi Sessione pianificata');
    fireEvent.click(
      within(addSession).getByRole('button', { name: 'Sessione' }),
    );
    expect(
      document.querySelectorAll('[data-create-planned-session]'),
    ).toHaveLength(1);
    // Keep the Session blank: this used to block Event Create with
    // "Le Sessioni pianificate richiedono un'attività".
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiungi intervallo' }),
    );
    expect(
      document.querySelectorAll('.temporal-create-activity-interval'),
    ).toHaveLength(1);
    fireEvent.change(screen.getByLabelText('Area (opzionale)'), {
      target: { value: 'Area da scartare' },
    });
    fireEvent.change(
      screen.getByRole('textbox', { name: 'Descrizione avanzata' }),
      {
        target: { value: 'Descrizione da scartare' },
      },
    );

    const event = screen.getByRole('radio', { name: 'Evento' });
    expect(event.hasAttribute('disabled')).toBe(false);
    fireEvent.click(event);
    expect(
      screen
        .getByRole('radio', { name: 'Evento' })
        .getAttribute('aria-checked'),
    ).toBe('true');
    expect(
      document.querySelectorAll('[data-create-planned-session]'),
    ).toHaveLength(0);
    expect(
      document.querySelectorAll('.temporal-create-activity-interval'),
    ).toHaveLength(0);
    expect(screen.getByPlaceholderText('Titolo')).toHaveProperty(
      'value',
      'Titolo comune',
    );
    expect(screen.getByRole('textbox', { name: 'Inizio: ore' })).toHaveProperty(
      'value',
      '09',
    );
    expect(screen.getByLabelText('Area (opzionale)')).toHaveProperty(
      'value',
      '',
    );
    expect(
      screen.getByRole('textbox', { name: 'Descrizione avanzata' }),
    ).toHaveProperty('value', '');
    expect(screen.getByRole('combobox', { name: 'Ripeti' })).toHaveProperty(
      'value',
      'none',
    );

    fireEvent.click(screen.getByRole('radio', { name: 'Attività' }));
    expect(
      document.querySelectorAll('[data-create-planned-session]'),
    ).toHaveLength(0);
    expect(
      document.querySelectorAll('.temporal-create-activity-interval'),
    ).toHaveLength(0);
    expect(screen.getByPlaceholderText('Titolo')).toHaveProperty(
      'value',
      'Titolo comune',
    );

    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(eventRequests).toHaveLength(1));
    expect(eventRequests[0]?.title).toBe('Titolo comune');
    expect(activityRequests).toHaveLength(0);
    expect(
      screen.queryByText('Le Sessioni pianificate richiedono un’attività.'),
    ).toBeNull();
  });

  it('resets Event agenda, all-day, recurrence and objectives when switching to Activity', async () => {
    const { activityRequests, eventRequests } = renderEntry(
      [],
      false,
      '2132-03-06',
    );
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Identità mantenuta' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));
    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiungi punto alla scaletta' }),
    );
    fireEvent.change(
      screen.getByRole('textbox', { name: 'Punto scaletta 1' }),
      {
        target: { value: 'Da scartare' },
      },
    );
    fireEvent.click(screen.getByRole('button', { name: '+ Obiettivo' }));
    fireEvent.change(screen.getByRole('textbox', { name: 'Obiettivo 1' }), {
      target: { value: 'Obiettivo da scartare' },
    });
    fireEvent.change(screen.getByRole('combobox', { name: 'Ripeti' }), {
      target: { value: 'daily' },
    });
    expect(screen.getByRole('combobox', { name: 'Ripeti' })).toHaveProperty(
      'value',
      'daily',
    );
    fireEvent.click(screen.getByRole('radio', { name: 'Tutto il giorno' }));
    expect(
      screen
        .getByRole('radio', { name: 'Tutto il giorno' })
        .getAttribute('aria-checked'),
    ).toBe('true');

    fireEvent.click(screen.getByRole('radio', { name: 'Attività' }));
    expect(screen.getByPlaceholderText('Titolo')).toHaveProperty(
      'value',
      'Identità mantenuta',
    );
    expect(
      screen
        .getByRole('radio', { name: 'Orario' })
        .getAttribute('aria-checked'),
    ).toBe('true');
    expect(screen.queryByRole('textbox', { name: 'Obiettivo 1' })).toBeNull();
    expect(screen.getByRole('combobox', { name: 'Ripeti' })).toHaveProperty(
      'value',
      'none',
    );
    expect(
      document.querySelectorAll('[data-temporal-create-agenda-part]'),
    ).toHaveLength(0);

    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.title).toBe('Identità mantenuta');
    // Empty Sessions are omitted from the authoring request (not []); either
    // representation means the previous Event state was completely cleared.
    expect(activityRequests[0]?.plannedSlices ?? []).toEqual([]);
    expect(eventRequests).toHaveLength(0);
  });

  it('submits a named Session without a child clock or Sub-Activities', async () => {
    const { activityRequests } = renderEntry([], false, '2132-03-06');
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Progetto' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));

    expect(screen.queryByText('Sotto-attività')).toBeNull();

    const settings = document.querySelector('[data-create-structure-actions]');
    if (!settings) throw new Error('Expected Activity settings.');
    fireEvent.click(within(settings as HTMLElement).getByLabelText('Sessione'));

    const sessionActions = screen.getByLabelText(
      'Aggiungi Sessione pianificata',
    );
    fireEvent.click(
      within(sessionActions).getByRole('button', { name: 'Sessione' }),
    );
    const planned = document.querySelector('[data-create-planned-session]');
    if (!planned) throw new Error('Expected planned Session.');
    fireEvent.change(
      within(planned as HTMLElement).getByLabelText('Nome Sessione'),
      {
        target: { value: 'Ricerca fonti' },
      },
    );
    expect(
      within(planned as HTMLElement).queryByRole('button', { name: 'Orario' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.sessionCaptureMode).toBe('live');
    expect(activityRequests[0]?.plannedSliceNames).toEqual(['Ricerca fonti']);
    expect(activityRequests[0]?.plannedSlices).toEqual([null]);
    expect(activityRequests[0]?.children).toEqual([]);
  });

  it('lets a named Session save without a separate time range', async () => {
    const { activityRequests } = renderEntry([], false, '2132-03-06');
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Progetto' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));
    const actions = screen.getByLabelText('Aggiungi Sessione pianificata');
    fireEvent.click(within(actions).getByRole('button', { name: 'Sessione' }));
    const planned = document.querySelector(
      '[data-create-planned-session]',
    ) as HTMLElement;
    fireEvent.change(within(planned).getByLabelText('Nome Sessione'), {
      target: { value: 'Ricerca fonti' },
    });
    expect(
      within(planned).queryByRole('button', { name: 'Orario' }),
    ).toBeNull();
    expect(within(planned).queryByLabelText('Inizio Sessione: ore')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.plannedSlices).toEqual([null]);
    expect(activityRequests[0]?.plannedSliceNames).toEqual(['Ricerca fonti']);
  });

  it('discards a new named Session before Activity creation', async () => {
    const { activityRequests } = renderEntry([], false, '2132-03-06');
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Progetto' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));
    const actions = screen.getByLabelText('Aggiungi Sessione pianificata');
    fireEvent.click(within(actions).getByRole('button', { name: 'Sessione' }));
    const planned = document.querySelector(
      '[data-create-planned-session]',
    ) as HTMLElement;
    fireEvent.change(within(planned).getByLabelText('Nome Sessione'), {
      target: { value: 'Da scartare' },
    });
    fireEvent.click(
      within(planned).getByRole('button', { name: 'Rimuovi Sessione' }),
    );
    expect(document.querySelector('[data-create-planned-session]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.plannedSlices ?? []).toEqual([]);
    expect(activityRequests[0]?.plannedSliceNames ?? []).toEqual([]);
  });

  it('creates an Activity without requiring any Life Area and persists the DANTE default color', async () => {
    const { activityRequests } = renderEntry();

    expect(screen.queryByLabelText('Ripeti')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));
    expect(screen.getByLabelText('Ripeti')).toBeTruthy();
    fireEvent.click(
      screen.getByRole('button', { name: /Nascondi opzioni avanzate/ }),
    );
    expect(
      domElement(
        screen.getByRole('combobox', { name: 'Ricorda' }),
        HTMLButtonElement,
      ).disabled,
    ).toBe(false);
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Passeggiata' },
    });
    fireEvent.change(screen.getByLabelText('Località'), {
      target: { value: 'Lungofiume' },
    });
    fireEvent.change(screen.getByLabelText('Descrizione'), {
      target: { value: 'Lungo il fiume' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.lifeArea).toBeUndefined();
    expect(activityRequests[0]?.itemColorCode).toBe(DEFAULT_COLOR);
    expect(activityRequests[0]?.location).toBe('Lungofiume');
    expect(activityRequests[0]?.description).toBe('Lungo il fiume');
  });

  it('never exposes the presentation-only unassigned Timeline bucket as a selectable Life Area', () => {
    renderEntry([
      {
        id: 'legacy-unassigned',
        label: 'Senza Life Area',
        tone: 'personal',
      },
      {
        id: '0199a111-1111-7111-8111-111111111130',
        label: 'Corpo',
        tone: 'personal',
        revision: 1,
        colorCode: '#8E24AA',
      },
    ]);

    fireEvent.focus(screen.getByLabelText('Area (opzionale)'));

    expect(screen.getByRole('option', { name: 'Corpo' })).toBeTruthy();
    expect(
      screen.queryByRole('option', { name: 'Nessuna Life Area' }),
    ).toBeNull();
    expect(
      screen.queryByRole('option', { name: 'Senza Life Area' }),
    ).toBeNull();
  });

  it('keeps Life Area suggestions limited to existing canonical areas', () => {
    const first = renderEntry();
    const input = screen.getByLabelText('Area (opzionale)');

    fireEvent.focus(input);
    expect(screen.queryByRole('listbox')).toBeNull();

    fireEvent.change(input, { target: { value: 'Nuova area golden' } });
    expect(screen.queryByRole('listbox')).toBeNull();
    expect(screen.queryByText(/quando premi Aggiungi/i)).toBeNull();

    first.unmount();

    renderEntry([
      {
        id: '0199a111-1111-7111-8111-111111111130',
        label: 'Corpo',
        tone: 'personal',
        revision: 1,
        colorCode: '#8E24AA',
      },
    ]);

    const existingInput = screen.getByLabelText('Area (opzionale)');
    fireEvent.focus(existingInput);
    expect(screen.getByRole('listbox')).toBeTruthy();
    expect(screen.getByRole('option', { name: 'Corpo' })).toBeTruthy();

    fireEvent.change(existingInput, { target: { value: 'Non esiste' } });
    expect(screen.queryByRole('listbox')).toBeNull();
    expect(screen.queryByText(/quando premi Aggiungi/i)).toBeNull();
  });

  it('stages a new Life Area locally and sends the real default orange only with accepted Add', async () => {
    const { activityRequests } = renderEntry();

    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Studio' },
    });
    fireEvent.change(screen.getByLabelText('Area (opzionale)'), {
      target: { value: 'Formazione' },
    });

    expect(activityRequests).toHaveLength(0);
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.lifeArea).toEqual({
      newName: 'Formazione',
      colorCode: DEFAULT_COLOR,
    });
  });

  it('explains the Life Area name limit before sending an invalid create request', () => {
    const { activityRequests } = renderEntry();
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Studio' },
    });
    const input = screen.getByLabelText<HTMLInputElement>('Area (opzionale)');
    expect(input.maxLength).toBe(100);
    fireEvent.change(input, { target: { value: 'A'.repeat(101) } });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    expect(activityRequests).toHaveLength(0);
    expect(
      screen.getByText(
        'Il nome dell’area può contenere al massimo 100 caratteri.',
      ),
    ).toBeTruthy();
  });

  it('preserves the selected item color when typing a new Life Area name', async () => {
    const { activityRequests } = renderEntry();

    fireEvent.click(
      screen.getByRole('button', { name: 'Colore attività o evento' }),
    );
    const palette = screen.getByRole('dialog', { name: 'Scegli colore' });
    fireEvent.click(within(palette).getByRole('button', { name: 'Blu' }));

    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Studio blu' },
    });
    fireEvent.change(screen.getByLabelText('Area (opzionale)'), {
      target: { value: 'Formazione blu' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(activityRequests[0]?.lifeArea).toEqual({
      newName: 'Formazione blu',
      colorCode: '#4285F4',
    });
  });

  it('keeps curated colors and the custom picker inside one floating popup without dismissing Create', () => {
    renderEntry();

    fireEvent.click(
      screen.getByRole('button', { name: 'Colore attività o evento' }),
    );
    const palette = screen.getByRole('dialog', { name: 'Scegli colore' });

    expect(palette.classList.contains('is-floating')).toBe(true);
    expect(document.querySelector('input[type="color"]')).toBeNull();
    expect(within(palette).getByRole('button', { name: 'Rosso' })).toBeTruthy();
    expect(
      within(palette).getByRole('button', { name: 'Giallo' }),
    ).toBeTruthy();
    expect(within(palette).getByRole('button', { name: 'Blu' })).toBeTruthy();
    expect(within(palette).getByTitle('Arancione DANTE')).toBeTruthy();

    fireEvent.pointerDown(within(palette).getByRole('button', { name: 'Blu' }));
    fireEvent.click(within(palette).getByRole('button', { name: 'Blu' }));
    expect(
      document.querySelector('[data-temporal-create="composer"]'),
    ).toBeTruthy();

    fireEvent.click(
      within(palette).getByRole('button', { name: 'Colore personalizzato' }),
    );
    expect(
      within(palette).getByLabelText('Selettore colore personalizzato'),
    ).toBeTruthy();
    expect(within(palette).getByLabelText('Codice colore HEX')).toBeTruthy();
    expect(palette.querySelector('.react-colorful')).toBeTruthy();
    expect(
      screen.queryByRole('dialog', { name: 'Colore personalizzato' }),
    ).toBeNull();
    expect(
      document.querySelector('[data-temporal-create="composer"]'),
    ).toBeTruthy();
  });

  it('remembers only colors actually used when Add is submitted, not colors merely inspected', async () => {
    const { activityRequests } = renderEntry();

    fireEvent.click(
      screen.getByRole('button', { name: 'Colore attività o evento' }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Blu' }));
    expect(
      window.localStorage.getItem(TEMPORAL_CREATE_RECENT_COLORS_KEY),
    ).toBeNull();

    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Blu usato' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    expect(
      JSON.parse(
        window.localStorage.getItem(TEMPORAL_CREATE_RECENT_COLORS_KEY) ?? '[]',
      ),
    ).toEqual(['#4285F4']);
  });

  it('closes the reminder on losing a precise time and keeps it closed when restored', () => {
    const onChange = vi.fn();
    const reminder = (disabled: boolean) => (
      <TemporalReminderControl
        value={15}
        onChange={onChange}
        disabled={disabled}
      />
    );
    const { rerender } = render(reminder(false));
    const toggle = () => screen.getByRole('combobox', { name: 'Ricorda' });
    fireEvent.click(toggle());
    expect(screen.getByRole('listbox', { name: 'Ricorda' })).toBeTruthy();
    rerender(reminder(true));
    expect(toggle().getAttribute('aria-expanded')).toBe('false');
    expect(screen.queryByRole('listbox')).toBeNull();
    rerender(reminder(false));
    expect(screen.queryByRole('listbox')).toBeNull();
    expect(toggle().textContent).toContain('15 min prima');
    expect(onChange).not.toHaveBeenCalled();
  });

  it('configures B11 reminder only after accepted scheduled U2 authoring', async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = fetchRequestUrl(input);
      if (url.endsWith('/api/v1/temporal/worlds'))
        return Promise.resolve(Response.json({ items: [], selected: [] }));
      if (url.endsWith('/api/v1/auth/session')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ authenticated: true, csrf_token: 'csrf-test' }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.includes(`/api/v1/temporal/schedules/${SCHEDULE_REF}/reminder`)) {
        expect(init?.method).toBe('PUT');
        const body = JSON.parse(fetchRequestBody(init?.body ?? '{}')) as Record<
          string,
          unknown
        >;
        expect(body.enabled).toBe(true);
        expect(body.lead_minutes).toBe(15);
        return Promise.resolve(
          new Response(
            JSON.stringify({
              reminder_ref: '0199a111-1111-7111-8111-111111111122',
              schedule_ref: SCHEDULE_REF,
              material_state_ref: '0199a111-1111-7111-8111-111111111123',
              enabled: true,
              lead_minutes: 15,
              schedule_starts_at: '2026-09-30T19:00:00Z',
              due_at: '2026-09-30T18:45:00Z',
              disposition_code: 'pending',
              replayed: false,
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      throw new Error(`Unexpected fetch ${url}`);
    });
    vi.stubGlobal('fetch', fetchMock);

    const { activityRequests } = renderEntry([], true);
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Dentista' },
    });
    fireEvent.click(screen.getByRole('combobox', { name: 'Ricorda' }));
    fireEvent.click(
      screen.getByRole('option', { name: 'Ricorda · 15 min prima' }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    await waitFor(() =>
      expect(
        fetchMock.mock.calls.filter(
          ([url]) => !fetchRequestUrl(url).endsWith('/api/v1/temporal/worlds'),
        ),
      ).toHaveLength(2),
    );
    expect(
      fetchMock.mock.calls.filter(([url]) =>
        fetchRequestUrl(url).endsWith('/api/v1/temporal/worlds'),
      ),
    ).toHaveLength(1);
    expect(
      document.querySelector('[data-temporal-create="composer"]'),
    ).toBeNull();
  });

  for (const kind of ['activity', 'event'] as const) {
    for (const advanced of [false, true]) {
      it(
        'keeps the selection through a surface switch and submits ' +
          kind +
          ' in ' +
          (advanced ? 'advanced' : 'quick') +
          ' mode',
        async () => {
          const items = ['Corsa', 'Viaggi'].map((name, i) => ({
            name,
            id: '0199a111-1111-7111-8111-11111111111' + i,
            icon: 'run',
            color: '#57e0d2',
          }));
          vi.stubGlobal(
            'fetch',
            vi.fn(async (input: RequestInfo | URL) =>
              Response.json(
                fetchRequestUrl(input).endsWith('/temporal/worlds')
                  ? { items, selected: [] }
                  : [],
              ),
            ),
          );
          const { eventRequests, activityRequests } = renderEntry();
          if (kind === 'event')
            fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
          fireEvent.change(screen.getByPlaceholderText('Titolo'), {
            target: { value: 'Passeggiata' },
          });
          fireEvent.focus(
            screen.getByRole('combobox', { name: 'Cerca Mondi' }),
          );
          fireEvent.click(
            await screen.findByRole('option', { name: 'Viaggi' }),
          );
          fireEvent.click(screen.getByRole('button', { name: 'Fine' }));
          fireEvent.click(
            screen.getByRole('button', { name: /Opzioni avanzate/ }),
          );
          expect(
            await screen.findAllByRole('button', { name: 'Scollega Viaggi' }),
          ).toHaveLength(1);
          fireEvent.focus(
            screen.getByRole('combobox', { name: 'Cerca Mondi' }),
          );
          fireEvent.click(await screen.findByRole('option', { name: 'Corsa' }));
          fireEvent.click(screen.getByRole('button', { name: 'Fine' }));
          if (!advanced)
            fireEvent.click(
              screen.getByRole('button', { name: /Nascondi opzioni avanzate/ }),
            );
          fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));
          const requests =
            kind === 'activity' ? activityRequests : eventRequests;
          await waitFor(() => expect(requests).toHaveLength(1));
          expect(requests[0]?.worldRefs).toEqual([items[1]!.id, items[0]!.id]);
        },
      );
    }
  }

  it('routes a scheduled Event through the U2 Event endpoint', async () => {
    const { eventRequests } = renderEntry();

    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Workshop' },
    });
    fireEvent.change(screen.getByLabelText('Località'), {
      target: { value: 'Sala A' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(eventRequests).toHaveLength(1));
    expect(eventRequests[0]?.title).toBe('Workshop');
    expect(eventRequests[0]?.itemColorCode).toBe(DEFAULT_COLOR);
    expect(eventRequests[0]?.location).toBe('Sala A');
    expect(eventRequests[0]?.placement).toBeDefined();
  });

  it('persists Event expected participation through the proven B09 vertical', async () => {
    const eventRef = '0199a111-1111-7111-8111-111111111111';
    const participationBodies: Record<string, unknown>[] = [];
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = fetchRequestUrl(input);
      if (url.endsWith('/api/v1/temporal/person-referents')) {
        return Promise.resolve(
          new Response(JSON.stringify([]), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        );
      }
      if (url.endsWith('/api/v1/auth/session')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ authenticated: true, csrf_token: 'csrf-test' }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (
        url.endsWith(
          `/api/v1/temporal/events/${eventRef}/expected-participation`,
        )
      ) {
        expect(init?.method).toBe('PUT');
        const body = JSON.parse(fetchRequestBody(init?.body ?? '{}')) as Record<
          string,
          unknown
        >;
        participationBodies.push(body);
        return Promise.resolve(
          new Response(
            JSON.stringify({
              event_ref: eventRef,
              participant_person_ref: eventRef,
              participant_is_self: true,
              requirement_code: body.requirement_code,
              established_at: '2026-10-06T12:00:00Z',
              replayed: false,
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      throw new Error(`Unexpected fetch ${url}`);
    });
    vi.stubGlobal('fetch', fetchMock);

    const { eventRequests } = renderEntry();
    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Riunione partecipata' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Opzioni avanzate/ }));

    fireEvent.click(await screen.findByRole('button', { name: '＋ Aggiungi' }));
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(eventRequests).toHaveLength(1));
    await waitFor(() => expect(participationBodies).toHaveLength(1));
    expect(participationBodies[0]).toMatchObject({
      participant: 'self',
      requirement_code: 'required',
      expected_requirement_code: null,
    });
    expect(
      document.querySelector('[data-temporal-create="composer"]'),
    ).toBeNull();
  });

  it('shows the same explicit all-day start/end date controls for Activity and Event', async () => {
    const { activityRequests } = renderEntry();

    fireEvent.click(screen.getByRole('radio', { name: 'Tutto il giorno' }));
    expect(screen.getByRole('button', { name: /Data inizio:/ })).toBeTruthy();
    expect(screen.getByRole('button', { name: /Data fine:/ })).toBeTruthy();
    expect(
      screen
        .getByRole('button', { name: /Data inizio:/ })
        .closest('.temporal-create-date-picker--all-day'),
    ).toBeTruthy();
    expect(
      screen
        .getByRole('button', { name: /Data fine:/ })
        .closest('.temporal-create-date-picker--all-day'),
    ).toBeTruthy();

    fireEvent.change(screen.getByPlaceholderText('Titolo'), {
      target: { value: 'Giornata fotografica' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

    await waitFor(() => expect(activityRequests).toHaveLength(1));
    const placement = activityRequests[0]?.placement;
    expect(placement?.kind).toBe('date-span');
    if (placement?.kind !== 'date-span') {
      throw new Error('Expected all-day date-span placement.');
    }
    expect(placement.startDate.toString()).toBe('2026-09-30');
    expect(placement.endDateExclusive.toString()).toBe('2026-10-01');
    expect(screen.queryByText(/Schedule non è confermato/i)).toBeNull();
  });

  it.each(['activity', 'event'] as const)(
    'materializes an accepted %s date span immediately from U2',
    async (kind) => {
      const { onAuthoredDateSpan } = renderEntry(
        [],
        false,
        '2026-09-30',
        undefined,
        true,
      );
      if (kind === 'event')
        fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
      fireEvent.click(screen.getByRole('radio', { name: 'Tutto il giorno' }));
      fireEvent.change(screen.getByPlaceholderText('Titolo'), {
        target: { value: kind === 'event' ? 'Fiera' : 'Giornata fotografica' },
      });
      fireEvent.click(screen.getByRole('button', { name: 'Aggiungi' }));

      await waitFor(() => expect(onAuthoredDateSpan).toHaveBeenCalledTimes(1));
      expect(onAuthoredDateSpan.mock.calls[0]?.[0]).toBe(kind);
      expect(onAuthoredDateSpan.mock.calls[0]?.[1].schedule?.scheduleRef).toBe(
        SCHEDULE_REF,
      );
      expect(
        onAuthoredDateSpan.mock.calls[0]?.[1].schedule?.placement.kind,
      ).toBe('date-span');
    },
  );

  it('keeps an Event without accepted Schedule inactive until Add', () => {
    const { eventRequests } = renderEntry();
    fireEvent.click(screen.getByRole('radio', { name: 'Evento' }));
    expect(screen.queryByRole('radio', { name: 'Da collocare' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Salva bozza' })).toBeTruthy();
    expect(eventRequests).toHaveLength(0);
  });
});
