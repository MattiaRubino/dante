// @vitest-environment jsdom
import {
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
  expect(screen.queryByText('Da verificare')).toBeNull();
  expect(screen.queryByText('Sì / No')).toBeNull();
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
