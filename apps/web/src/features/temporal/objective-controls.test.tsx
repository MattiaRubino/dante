// @vitest-environment jsdom
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

import type { ObjectiveView } from './remote-reality-objective-data-source';
import {
  formatSeconds,
  parseDuration,
  meetsCriterion,
  sessionUnit,
  sessionValues,
  durationUnit,
  remapSource,
} from './objective-measure';
import { SessionObjective } from './session-objective';
import { ObjectiveControls } from './objective-controls';
import { invalidateTemporalTimelineRead } from './timeline-invalidation';

const source = vi.hoisted(() => ({
  listObjectives: vi.fn(),
  listObjectiveInputDrafts: vi.fn(),
  stageObjectiveInput: vi.fn(),
  confirmObjectiveInput: vi.fn(),
  deleteRecordedResult: vi.fn(),
  correctResult: vi.fn(),
}));

vi.mock('./remote-reality-objective-data-source', () => ({
  createRemoteRealityObjectiveDataSource: () => source,
}));

const quantity: ObjectiveView = {
  objectiveRef: 'objective-1',
  label: 'Quanti chilometri?',
  resultKind: 'quantity',
  comparatorCode: 'gte',
  targetValue: 10,
  targetMin: null,
  targetMax: null,
  unitCode: 'km',
  presentationOrder: 0,
  observationRef: null,
  observedBoolean: null,
  observedNumeric: null,
  qualitativeCode: null,
  evaluationStateRef: null,
  assessmentCode: null,
};

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

it('keeps the refreshed Objective when the original read finishes last', async () => {
  let finish!: (rows: ObjectiveView[]) => void;
  source.listObjectives
    .mockReturnValueOnce(
      new Promise<ObjectiveView[]>((resolve) => {
        finish = resolve;
      }),
    )
    .mockResolvedValueOnce([{ ...quantity, label: 'Distanza aggiornata' }]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  act(() => invalidateTemporalTimelineRead());
  expect(await screen.findByText('Distanza aggiornata')).toBeTruthy();
  await act(async () => {
    finish([quantity]);
    await Promise.resolve();
  });
  expect(screen.queryByText(quantity.label)).toBeNull();
  expect(screen.getByText('Distanza aggiornata')).toBeTruthy();
});

it('clears the previous subject immediately and ignores its late refresh failure', async () => {
  let fail!: (reason: Error) => void;
  source.listObjectives
    .mockResolvedValueOnce([quantity])
    .mockReturnValueOnce(
      new Promise((_, reject) => {
        fail = reject;
      }),
    )
    .mockResolvedValueOnce([{ ...quantity, label: 'Altro obiettivo' }]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  const view = render(
    <ObjectiveControls kind="activity" subjectRef="activity-1" />,
  );
  await screen.findByText(quantity.label);
  act(() => invalidateTemporalTimelineRead());
  view.rerender(<ObjectiveControls kind="event" subjectRef="event-1" />);
  expect(screen.queryByText(quantity.label)).toBeNull();
  await screen.findByText('Altro obiettivo');
  await act(async () => {
    fail(new Error('old network failure'));
    await Promise.resolve();
  });
  expect(screen.queryByRole('alert')).toBeNull();
});

it('persists a provisional value, confirms explicitly, and never records on mere typing', async () => {
  let accepted = false;
  source.listObjectives.mockImplementation(() =>
    Promise.resolve([
      accepted
        ? {
            ...quantity,
            observationRef: 'observation-1',
            observedNumeric: 8,
            assessmentCode: 'partial',
          }
        : quantity,
    ]),
  );
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.stageObjectiveInput.mockImplementation(() =>
    Promise.resolve({
      objectiveRef: quantity.objectiveRef,
      revision: 1,
      payload: { observed_numeric: 8 },
      confirmedAt: null,
      updatedAt: '2026-10-10T19:00:00Z',
    }),
  );
  source.confirmObjectiveInput.mockImplementation(() => {
    accepted = true;
    return Promise.resolve();
  });

  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  const input = await screen.findByRole('spinbutton', {
    name: 'Valore reale per Quanti chilometri?',
  });
  fireEvent.change(input, { target: { value: '8' } });
  expect(input).toHaveProperty('value', '8');
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();

  await waitFor(() =>
    expect(source.stageObjectiveInput).toHaveBeenCalledWith(
      'objective-1',
      { observed_numeric: 8 },
      null,
      expect.any(String),
    ),
  );
  await waitFor(() =>
    expect(source.stageObjectiveInput).toHaveBeenCalledOnce(),
  );
  expect(screen.queryByText('Bozza salvata · non confermata')).toBeNull();
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Conferma obiettivo Quanti chilometri?',
    }),
  );
  await waitFor(() =>
    expect(source.confirmObjectiveInput).toHaveBeenCalledWith(
      'objective-1',
      1,
      expect.any(String),
    ),
  );
  await screen.findByText('Valore confermato · 8 km');
  expect(screen.getByRole('region', { name: 'Obiettivi' })).toBeTruthy();
});

it('allows only one explicit confirmation while the accepted observation is being read back', async () => {
  let finish!: (rows: ObjectiveView[]) => void;
  const pending = new Promise<ObjectiveView[]>((resolve) => {
    finish = resolve;
  });
  source.listObjectives
    .mockResolvedValueOnce([quantity])
    .mockReturnValueOnce(pending);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.stageObjectiveInput.mockResolvedValueOnce({
    objectiveRef: quantity.objectiveRef,
    revision: 1,
    payload: { observed_numeric: 0 },
    confirmedAt: null,
  });
  source.confirmObjectiveInput.mockResolvedValueOnce(undefined);
  render(<ObjectiveControls kind="event" subjectRef="event-1" />);
  const field = await screen.findByRole('spinbutton');
  fireEvent.change(field, { target: { value: '0' } });
  const confirm = screen.getByRole('button', { name: /Conferma obiettivo/ });
  fireEvent.click(confirm);
  await waitFor(() => expect(source.listObjectives).toHaveBeenCalledTimes(2));
  expect(field).toHaveProperty('disabled', true);
  expect(confirm).toHaveProperty('disabled', true);
  fireEvent.click(confirm);
  expect(source.confirmObjectiveInput).toHaveBeenCalledOnce();
  await act(async () => {
    finish([
      {
        ...quantity,
        observationRef: 'zero',
        observedNumeric: 0,
        evaluationStateRef: 'revision-zero',
      },
    ]);
    await pending;
  });
  expect(screen.getByText('Valore confermato · 0 km')).toBeTruthy();
  expect(
    screen.getByRole('button', { name: 'Correggi risultato' }),
  ).toHaveProperty('disabled', false);
});

it('waits for the accepted revision before another correction or deletion on that row', async () => {
  const first = {
    ...quantity,
    observationRef: 'observation-8',
    evaluationStateRef: 'revision-8',
    observedNumeric: 8,
  };
  const sibling = { ...quantity, objectiveRef: 'other', label: 'Pagine' };
  let finish!: (rows: ObjectiveView[]) => void;
  const pending = new Promise<ObjectiveView[]>((resolve) => {
    finish = resolve;
  });
  source.listObjectives
    .mockResolvedValueOnce([first, sibling])
    .mockReturnValueOnce(pending);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.correctResult.mockResolvedValueOnce(undefined);
  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  const correct = () =>
    screen.getByRole('button', { name: 'Correggi risultato' });
  await screen.findByText('Valore confermato · 8 km');
  fireEvent.click(correct());
  const field = () =>
    screen.getByRole('spinbutton', { name: /Quanti chilometri/ });
  fireEvent.change(field(), { target: { value: '12' } });
  fireEvent.click(screen.getByRole('button', { name: /Salva correzione/ }));
  await waitFor(() => expect(source.listObjectives).toHaveBeenCalledTimes(2));
  expect(correct()).toHaveProperty('disabled', true);
  expect(
    screen.getByRole('button', { name: 'Elimina registrazione' }),
  ).toHaveProperty('disabled', true);
  const other = screen.getByRole('spinbutton', { name: /Pagine/ });
  expect(other).toHaveProperty('disabled', false);
  fireEvent.change(other, { target: { value: '15' } });
  await act(async () => {
    finish([
      { ...first, observedNumeric: 12, evaluationStateRef: 'revision-12' },
      sibling,
    ]);
    await pending;
  });
  expect(other).toHaveProperty('value', '15');
  fireEvent.click(correct());
  expect(field()).toHaveProperty('value', '12');
  fireEvent.change(field(), { target: { value: '13' } });
  source.correctResult.mockRejectedValueOnce(new Error('Revisione superata'));
  fireEvent.click(screen.getByRole('button', { name: /Salva correzione/ }));
  await screen.findByText('Revisione superata');
  expect(source.correctResult).toHaveBeenLastCalledWith(
    quantity.objectiveRef,
    expect.objectContaining({
      expectedEvaluationStateRef: 'revision-12',
      observedNumeric: 13,
    }),
  );
  expect(field()).toHaveProperty('value', '13');
  expect(field()).toHaveProperty('disabled', false);
});

it('does not reuse a deleted result when the first readback fails and recovers on refresh', async () => {
  source.listObjectives
    .mockResolvedValueOnce([
      {
        ...quantity,
        observationRef: 'old',
        evaluationStateRef: 'rev',
        observedNumeric: 8,
      },
    ])
    .mockRejectedValueOnce(new Error('offline'))
    .mockResolvedValueOnce([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.deleteRecordedResult.mockResolvedValueOnce(1);
  render(<ObjectiveControls kind="event" subjectRef="event-1" />);
  fireEvent.click(
    await screen.findByRole('button', { name: 'Elimina registrazione' }),
  );
  fireEvent.click(screen.getByRole('button', { name: 'Sì, elimina' }));
  await screen.findByText('Obiettivi non disponibili.');
  expect(
    screen.getByRole('button', { name: 'Correggi risultato' }),
  ).toHaveProperty('disabled', true);
  act(() => invalidateTemporalTimelineRead());
  expect(await screen.findByRole('spinbutton')).toHaveProperty(
    'disabled',
    false,
  );
  expect(screen.queryByRole('alert')).toBeNull();
  expect(source.deleteRecordedResult).toHaveBeenCalledOnce();
});

it('keeps direct Inspector deletion explicit and refreshes the same card after acceptance', async () => {
  source.listObjectives
    .mockResolvedValueOnce([
      {
        ...quantity,
        observationRef: 'recorded',
        evaluationStateRef: 'revision',
        observedNumeric: 8,
      },
    ])
    .mockResolvedValue([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.deleteRecordedResult.mockResolvedValueOnce(1);
  render(
    <ObjectiveControls
      kind="activity"
      subjectRef="activity-1"
      validateOnConfirm
    />,
  );
  const correct = await screen.findByRole('button', {
    name: 'Correggi risultato',
  });
  expect(correct.textContent).toBe('Correggi');
  const body = correct.closest('.timeline-objective-controls__body');
  expect(
    body?.querySelector('.timeline-objective-controls__observation')
      ?.textContent,
  ).toContain('8 km');
  fireEvent.click(correct);
  const input = screen.getByRole('spinbutton', {
    name: 'Valore reale per Quanti chilometri?',
  });
  expect(input.closest('.timeline-objective-controls__body')).toBe(body);
  expect(
    screen
      .getByRole('button', { name: /Salva correzione/ })
      .closest('.timeline-objective-controls__body'),
  ).toBe(body);
  fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
  const remove = screen.getByRole('button', { name: 'Elimina registrazione' });
  expect(remove.textContent).toBe('Elimina');
  fireEvent.click(remove);
  expect(source.deleteRecordedResult).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Sì, elimina' }));
  await screen.findByRole('spinbutton', {
    name: 'Valore reale per Quanti chilometri?',
  });
  expect(source.deleteRecordedResult).toHaveBeenCalledWith(
    quantity.objectiveRef,
    'revision',
  );
});

it('loads a previously staged value without falsely confirming it', async () => {
  source.listObjectives.mockResolvedValue([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([
    {
      objectiveRef: quantity.objectiveRef,
      revision: 3,
      payload: { observed_numeric: 7 },
      confirmedAt: null,
      updatedAt: '2026-10-10T19:00:00Z',
    },
  ]);
  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  const input = await screen.findByRole('spinbutton', {
    name: 'Valore reale per Quanti chilometri?',
  });
  await waitFor(() => expect(input).toHaveProperty('value', '7'));
  expect(screen.queryByText('Bozza salvata · non confermata')).toBeNull();
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
});

it('keeps a long name readable without overlapping the numeric target and omits empty assessments', async () => {
  const longName = 'Obiettivo molto lungo per una finestra stretta '.repeat(4);
  source.listObjectives.mockResolvedValue([
    { ...quantity, label: longName },
    {
      ...quantity,
      objectiveRef: 'objective-2',
      label: 'Sì oppure no?',
      resultKind: 'boolean',
    },
  ]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);

  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  await screen.findByText('Obiettivo ≥ 10 km');
  const name = document.querySelector('.timeline-objective-controls__name');
  expect(name?.getAttribute('title')).toBe(longName);
  const list = screen.getByRole('group', { name: 'Elenco obiettivi' });
  expect(list.querySelectorAll(':scope > [data-objective-ref]')).toHaveLength(
    2,
  );
  expect(screen.getByText('Obiettivo ≥ 10 km')).toBeTruthy();
  expect(
    list.querySelector('.timeline-objective-controls__summary em'),
  ).toBeNull();
  expect(screen.queryByText('Sì / No')).toBeNull();
});

it('skips the obsolete Inspector read when the same save closes it', async () => {
  source.listObjectives.mockResolvedValue([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  const view = render(
    <ObjectiveControls
      kind="occurrence"
      subjectRef="first"
      parentKey="event:source"
    />,
  );
  await screen.findByText(quantity.label);
  act(() => {
    invalidateTemporalTimelineRead();
    view.rerender(<></>);
  });
  expect(source.listObjectives).toHaveBeenCalledOnce();
  expect(source.listObjectiveInputDrafts).toHaveBeenCalledOnce();
});

it('refreshes mounted Event objectives after an atomic editor save', async () => {
  source.listObjectives
    .mockResolvedValueOnce([])
    .mockResolvedValue([{ ...quantity, label: 'Risultato evento' }]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(<ObjectiveControls kind="event" subjectRef="event-1" />);
  await waitFor(() => expect(source.listObjectives).toHaveBeenCalledOnce());
  invalidateTemporalTimelineRead();
  await screen.findByText('Risultato evento');
  expect(source.listObjectives).toHaveBeenCalledWith('event', 'event-1');
});

it('shows Inspector Objective validation only after Confirm without writing invalid data', async () => {
  source.listObjectives.mockResolvedValue([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(
    <ObjectiveControls
      kind="activity"
      subjectRef="activity-1"
      validateOnConfirm
    />,
  );
  const field = await screen.findByRole('spinbutton', {
    name: 'Valore reale per Quanti chilometri?',
  });
  const confirm = screen.getByRole('button', {
    name: 'Conferma obiettivo Quanti chilometri?',
  });
  expect(field.getAttribute('aria-invalid')).toBeNull();
  expect((confirm as HTMLButtonElement).disabled).toBe(false);
  fireEvent.click(confirm);
  expect(field.getAttribute('aria-invalid')).toBe('true');
  expect(screen.getByRole('alert').textContent).toContain(
    'valore numerico valido',
  );
  expect(source.stageObjectiveInput).not.toHaveBeenCalled();
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
  fireEvent.click(confirm);
  expect(field.getAttribute('data-invalid-shake')).toBe('even');
  fireEvent.change(field, { target: { value: '0' } });
  expect(field.getAttribute('aria-invalid')).toBeNull();
  expect(screen.queryByRole('alert')).toBeNull();
});

it('requires a Confirm attempt for missing Event boolean results', async () => {
  source.listObjectives.mockResolvedValue([
    {
      ...quantity,
      resultKind: 'boolean',
      comparatorCode: null,
      label: 'Partecipazione',
    },
  ]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(
    <ObjectiveControls kind="event" subjectRef="event-1" validateOnConfirm />,
  );
  const select = await screen.findByRole('combobox', {
    name: 'Valore per Partecipazione',
  });
  expect(select.getAttribute('aria-invalid')).toBeNull();
  fireEvent.click(
    screen.getByRole('button', {
      name: 'Conferma obiettivo Partecipazione',
    }),
  );
  expect(select.getAttribute('aria-invalid')).toBe('true');
  expect(screen.getByRole('alert').textContent).toContain(
    'Seleziona un risultato',
  );
  fireEvent.change(select, { target: { value: 'false' } });
  expect(select.getAttribute('aria-invalid')).toBeNull();
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
});

it('disables Confirm outside the Inspector for a missing Objective value', async () => {
  source.listObjectives.mockResolvedValue([quantity]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(<ObjectiveControls kind="activity" subjectRef="activity-1" />);
  const button = await screen.findByRole<HTMLButtonElement>('button', {
    name: 'Conferma obiettivo Quanti chilometri?',
  });
  expect(button.disabled).toBe(true);
  fireEvent.click(button);
  expect(screen.queryByRole('alert')).toBeNull();
  expect(source.stageObjectiveInput).not.toHaveBeenCalled();
});

const attempt = {
  planned_schedule_ref: 'second',
  started_at: '2026-10-25T02:50:00+02:00',
  ended_at: '2026-10-25T02:30:00+01:00',
  pause_ranges: [
    {
      started_at: '2026-10-25T02:00:00+01:00',
      ended_at: '2026-10-25T02:05:00+01:00',
    },
  ],
};
it('evaluates a stopped recording across the repeated Rome hour, keeping all six measures distinct', () => {
  expect(sessionValues(attempt, 0)).toEqual({
    active: 2100,
    elapsed: 2400,
    pauses: 1,
    paused: 300,
    continuous: 1500,
    performed: 1,
  });
  const running = {
    ...attempt,
    ended_at: null,
    pause_ranges: [
      { started_at: attempt.pause_ranges[0]!.started_at, ended_at: null },
    ],
  };
  expect(sessionValues(running, Date.parse(attempt.ended_at))).toEqual({
    active: 600,
    elapsed: 2400,
    paused: 1800,
    pauses: 1,
    continuous: 600,
    performed: 0,
  });
  expect(meetsCriterion('between', 600, null, 600, 700)).toBe(true);
  expect(meetsCriterion('between', 700, null, 600, 700)).toBe(true);
  expect(meetsCriterion('lte', 701, 700, null, null)).toBe(false);
  expect(meetsCriterion('eq', 0, 0, null, null)).toBe(true);
  expect(remapSource(sessionUnit('active', 7), () => 1)).toBe(
    sessionUnit('active', 1),
  );
  expect(() => remapSource(sessionUnit('active', 7), () => 0)).toThrow();
});
it('tracks only the selected schedule across correction, deletion and Non svolta without an artificial zero', () => {
  const objective = {
    ...quantity,
    unitCode: sessionUnit('pauses', 2),
    targetValue: 1,
    comparatorCode: 'lte' as const,
  };
  const renderRow = (
    attempts: (typeof attempt)[],
    notPerformed: string[] = [],
  ) => (
    <SessionObjective
      objective={objective}
      source={{ metric: 'pauses', slot: 2 }}
      target="≤ 1"
      state={{
        now: 0,
        facts: {
          owner: 'a',
          attempts,
          structure: {
            independentChildren: true,
            intervals: [],
            notPerformed,
            rows: [
              { name: 'Corsa', scheduleRef: 'first', order: 1 },
              { name: 'Corsa', scheduleRef: 'second', order: 2 },
            ],
          },
        },
      }}
    />
  );
  const sibling = { ...attempt, planned_schedule_ref: 'first' };
  const view = render(renderRow([sibling, attempt]));
  expect(screen.getByText('1 · Raggiunto')).toBeTruthy();
  view.rerender(renderRow([sibling, { ...attempt, pause_ranges: [] }]));
  expect(screen.getByText('0 · Raggiunto')).toBeTruthy();
  view.rerender(renderRow([sibling]));
  expect(screen.getByText('Non registrata')).toBeTruthy();
  view.rerender(renderRow([sibling], ['second']));
  expect(screen.getByText('Non svolta · Non raggiunto')).toBeTruthy();
  expect(screen.queryByRole('button')).toBeNull();
});
it('locks future manual input, independent of Play', async () => {
  source.listObjectives.mockResolvedValue([
    { ...quantity, inputOpensAt: new Date(Date.now() + 3600000).toISOString() },
  ]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  render(<ObjectiveControls kind="activity" subjectRef="a" />);
  await screen.findByText('Compilabile dall’inizio programmato.');
  expect(screen.queryByRole('spinbutton')).toBeNull();
  expect(screen.queryByRole('button')).toBeNull();
});
it('keeps hours above 24 and stages integral seconds only on valid input', async () => {
  expect(parseDuration('25:60:00')).toBeNull();
  expect(parseDuration('12:10:60')).toBeNull();
  expect(formatSeconds(90000)).toBe('25:00:00');
  source.listObjectives.mockResolvedValue([
    {
      ...quantity,
      label: 'Studio',
      targetValue: 90000,
      unitCode: durationUnit,
    },
  ]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.stageObjectiveInput.mockResolvedValue({
    objectiveRef: quantity.objectiveRef,
    revision: 1,
    payload: { observed_numeric: 90000 },
    confirmedAt: null,
  });
  render(<ObjectiveControls kind="event" subjectRef="e" validateOnConfirm />);
  const hours = await screen.findByRole('textbox', {
    name: 'Durata per Studio: ore',
  });
  const minutes = screen.getByRole('textbox', {
    name: 'Durata per Studio: minuti',
  });
  const seconds = screen.getByRole('textbox', {
    name: 'Durata per Studio: secondi',
  });
  expect(screen.getByText('Obiettivo ≥ 25:00:00')).toBeTruthy();
  for (const field of [minutes, seconds]) {
    for (const digits of ['60', '99', '1e', '-5']) {
      fireEvent.change(field, { target: { value: digits } });
      expect(field).toHaveProperty('value', '');
    }
    fireEvent.blur(field);
  }
  fireEvent.paste(seconds, { clipboardData: { getData: () => '25:01:99' } });
  expect(seconds).toHaveProperty('value', '');
  expect(source.stageObjectiveInput).not.toHaveBeenCalled();
  fireEvent.change(hours, { target: { value: '24' } });
  fireEvent.blur(hours, { relatedTarget: minutes });
  fireEvent.change(minutes, { target: { value: '59' } });
  fireEvent.change(seconds, { target: { value: '59' } });
  fireEvent.change(seconds, { target: { value: '9' } });
  fireEvent.change(seconds, { target: { value: '99' } });
  expect(seconds).toHaveProperty('value', '59');
  fireEvent.keyDown(seconds, { key: 'ArrowUp' });
  expect(hours).toHaveProperty('value', '25');
  expect(minutes).toHaveProperty('value', '00');
  expect(seconds).toHaveProperty('value', '00');
  fireEvent.blur(seconds);
  await waitFor(() =>
    expect(source.stageObjectiveInput).toHaveBeenCalledOnce(),
  );
  expect(screen.queryByText('Bozza salvata · non confermata')).toBeNull();
  expect(source.stageObjectiveInput).toHaveBeenCalledWith(
    quantity.objectiveRef,
    { observed_numeric: 90000 },
    null,
    expect.any(String),
  );
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
});

it.each(['activity', 'event'] as const)(
  'opens a mounted %s exactly at the planned instant without Play or automatic confirmation',
  async (kind) => {
    vi.useFakeTimers();
    try {
      vi.setSystemTime(new Date('2026-03-29T01:59:59.000+01:00'));
      source.listObjectives.mockResolvedValue([
        { ...quantity, inputOpensAt: '2026-03-29T03:00:00+02:00' },
      ]);
      source.listObjectiveInputDrafts.mockResolvedValue([]);
      render(
        <ObjectiveControls kind={kind} subjectRef="clock" validateOnConfirm />,
      );
      await act(async () => {
        await vi.advanceTimersByTimeAsync(0);
      });
      expect(
        screen.getByText('Compilabile dall’inizio programmato.'),
      ).toBeTruthy();
      await act(async () => {
        await vi.advanceTimersByTimeAsync(999);
      });
      expect(screen.queryByRole('spinbutton')).toBeNull();
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1);
      });
      expect(screen.getByRole('spinbutton')).toHaveProperty('value', '');
      expect(
        screen.getByRole('button', { name: /Conferma obiettivo/ }),
      ).toBeTruthy();
      expect(source.stageObjectiveInput).not.toHaveBeenCalled();
      expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
    } finally {
      vi.useRealTimers();
    }
  },
);

it.each([
  {
    resultKind: 'boolean',
    value: 'false',
    payload: { observed_boolean: false },
  },
  { resultKind: 'quantity', value: '0', payload: { observed_numeric: 0 } },
  { resultKind: 'range', value: '0', payload: { observed_numeric: 0 } },
  {
    resultKind: 'qualitative',
    value: 'indeterminate',
    payload: {
      qualitative_code: 'indeterminate',
      assessment_code: 'indeterminate',
    },
  },
] as const)(
  'keeps an explicit $resultKind answer through a failed confirmation and retries the same draft revision',
  async ({ resultKind, value, payload }) => {
    const numeric = resultKind === 'range' || resultKind === 'quantity';
    const goal = {
      ...quantity,
      resultKind,
      comparatorCode:
        resultKind === 'range' ? 'between' : numeric ? 'gte' : null,
      targetValue: resultKind === 'quantity' ? 10 : null,
      targetMin: resultKind === 'range' ? 0 : null,
      targetMax: resultKind === 'range' ? 5 : null,
      unitCode: numeric ? 'km' : null,
    };
    source.listObjectives.mockResolvedValue([goal]);
    source.listObjectiveInputDrafts.mockResolvedValue([]);
    source.stageObjectiveInput.mockResolvedValue({
      objectiveRef: quantity.objectiveRef,
      revision: 7,
      payload,
      confirmedAt: null,
    });
    source.confirmObjectiveInput
      .mockRejectedValueOnce(new Error('Riprovare'))
      .mockResolvedValueOnce(undefined);
    const recorded = vi.fn();
    render(
      <ObjectiveControls
        kind="event"
        subjectRef="event"
        onRecorded={recorded}
        validateOnConfirm
      />,
    );
    const input = await screen.findByRole(numeric ? 'spinbutton' : 'combobox');
    const confirm = screen.getByRole('button', { name: /Conferma obiettivo/ });
    fireEvent.change(input, { target: { value } });
    fireEvent.blur(input, { relatedTarget: confirm });
    expect(source.stageObjectiveInput).not.toHaveBeenCalled();
    fireEvent.click(confirm);
    await screen.findByText('Riprovare');
    expect(input).toHaveProperty('value', value);
    expect(recorded).not.toHaveBeenCalled();
    expect(source.stageObjectiveInput).toHaveBeenCalledWith(
      quantity.objectiveRef,
      payload,
      null,
      expect.any(String),
    );
    fireEvent.click(confirm);
    await waitFor(() => expect(recorded).toHaveBeenCalledOnce());
    expect(source.stageObjectiveInput).toHaveBeenCalledOnce();
    expect(source.confirmObjectiveInput).toHaveBeenCalledTimes(2);
    for (const n of [1, 2]) {
      expect(source.confirmObjectiveInput).toHaveBeenNthCalledWith(
        n,
        quantity.objectiveRef,
        7,
        expect.any(String),
      );
    }
  },
);

it('keeps a conflicting correction local, cancels it and preserves the accepted result on failed deletion', async () => {
  source.listObjectives.mockResolvedValue([
    {
      ...quantity,
      observationRef: 'accepted',
      evaluationStateRef: 'revision-8',
      observedNumeric: 8,
      assessmentCode: 'not_satisfied',
    },
  ]);
  source.listObjectiveInputDrafts.mockResolvedValue([]);
  source.correctResult.mockRejectedValueOnce(new Error('Revisione superata'));
  source.deleteRecordedResult.mockRejectedValueOnce(new Error('Conflict'));
  const recorded = vi.fn();
  render(
    <ObjectiveControls
      kind="activity"
      subjectRef="activity"
      validateOnConfirm
      onRecorded={recorded}
    />,
  );
  fireEvent.click(
    await screen.findByRole('button', { name: 'Correggi risultato' }),
  );
  const field = screen.getByRole('spinbutton');
  expect(field).toHaveProperty('value', '8');
  fireEvent.change(field, { target: { value: '0' } });
  fireEvent.blur(field);
  fireEvent.click(screen.getByRole('button', { name: /Salva correzione/ }));
  await screen.findByText('Revisione superata');
  expect(source.correctResult).toHaveBeenCalledWith(
    quantity.objectiveRef,
    expect.objectContaining({
      observedNumeric: 0,
      expectedEvaluationStateRef: 'revision-8',
    }),
  );
  expect(field).toHaveProperty('value', '0');
  fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
  expect(screen.getByText('Valore confermato · 8 km')).toBeTruthy();
  const remove = screen.getByRole('button', { name: 'Elimina registrazione' });
  fireEvent.click(remove);
  fireEvent.keyDown(window, { key: 'Escape' });
  expect(source.deleteRecordedResult).not.toHaveBeenCalled();
  fireEvent.click(remove);
  fireEvent.click(screen.getByRole('button', { name: 'Sì, elimina' }));
  await screen.findByText('Eliminazione non riuscita. Aggiorna la scheda.');
  expect(source.deleteRecordedResult).toHaveBeenCalledOnce();
  expect(screen.getByText('Valore confermato · 8 km')).toBeTruthy();
  expect(source.stageObjectiveInput).not.toHaveBeenCalled();
  expect(source.confirmObjectiveInput).not.toHaveBeenCalled();
  expect(recorded).not.toHaveBeenCalled();
});

it.each([
  ['active', '00:35:00', 2100],
  ['elapsed', '00:40:00', 2400],
  ['paused', '00:05:00', 300],
  ['continuous', '00:25:00', 1500],
  ['pauses', '1', 1],
  ['performed', '', 1],
] as const)(
  'keeps %s provisional until Stop and distinguishes absence from deletion for the main Session',
  (metric, display, target) => {
    const main = { ...attempt, planned_schedule_ref: null };
    const objective = {
      ...quantity,
      unitCode: sessionUnit(metric, 0),
      comparatorCode:
        metric === 'performed' ? ('eq' as const) : ('lte' as const),
      targetValue: target,
    };
    const row = (status: 'live' | 'stopped' | 'absent' | 'missing') => (
      <SessionObjective
        objective={objective}
        source={{ metric, slot: 0 }}
        target={String(target)}
        state={{
          now: Date.parse(attempt.ended_at),
          facts: {
            owner: 'a',
            structure: {
              independentChildren: false,
              intervals: [],
              notPerformed: status === 'absent' ? [null] : [],
              rows: [{ name: 'Corsa', scheduleRef: 'second', order: 2 }],
            },
            attempts: [
              { ...attempt, pause_ranges: [] },
              ...(status === 'live'
                ? [{ ...main, ended_at: null }]
                : status === 'stopped'
                  ? [main]
                  : []),
            ],
          },
        }}
      />
    );
    const view = render(row('live'));
    const prefix = display ? display + ' · ' : '';
    expect(screen.getByText(prefix + 'In corso')).toBeTruthy();
    view.rerender(row('stopped'));
    expect(screen.getByText(prefix + 'Raggiunto')).toBeTruthy();
    view.rerender(row('missing'));
    expect(screen.getByText('Non registrata')).toBeTruthy();
    view.rerender(row('absent'));
    expect(screen.getByText('Non svolta · Non raggiunto')).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.queryByRole('spinbutton')).toBeNull();
  },
);

it('accumulates fractional intervals before rounding and rejects overlapping pauses', () => {
  const stamp = (ms: number) =>
    new Date(Date.UTC(2026, 0, 1) + ms).toISOString();
  const timing = {
    ...attempt,
    started_at: stamp(0),
    ended_at: stamp(3000),
    pause_ranges: [
      { started_at: stamp(600), ended_at: stamp(1200) },
      { started_at: stamp(1800), ended_at: stamp(2400) },
    ],
  };
  expect(sessionValues(timing, 0)).toEqual({
    active: 1,
    elapsed: 3,
    paused: 1,
    continuous: 0,
    performed: 1,
    pauses: 2,
  });
  expect(
    sessionValues(
      {
        ...timing,
        pause_ranges: [
          timing.pause_ranges[0]!,
          { started_at: stamp(1199), ended_at: stamp(1800) },
        ],
      },
      0,
    ),
  ).toBeNull();
});
