import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { TemporalSessionView } from './remote-session-data-source';
import { SessionSubjectControls } from './session-subject-controls';

const source = vi.hoisted(() => ({
  list: vi.fn(),
  start: vi.fn(),
  pause: vi.fn(),
  resume: vi.fn(),
  end: vi.fn(),
  recordManual: vi.fn(),
}));

vi.mock('./remote-session-data-source', () => ({
  createRemoteTemporalSessionDataSource: () => source,
}));

const activityRef = 'activity-native-ref';
const occurrenceRef = 'occurrence-native-ref';
const sessionRef = 'session-ref-1';
const minimum = {
  constraintRef: 'constraint-ref',
  materialStateRef: 'rule-state-ref',
  minimumDurationMicroseconds: 86_400_000_000,
  strength: 'soft' as const,
  evaluation: 'pending' as const,
};

function session(
  overrides: Partial<TemporalSessionView> = {},
): TemporalSessionView {
  return {
    sessionRef,
    subjectNativeRef: activityRef,
    timingMaterialStateRef: 'timing-start',
    startedAt: '2026-09-24T10:00:00Z',
    endedAt: null,
    open: true,
    replayed: false,
    paused: false,
    evaluatedAt: '2026-09-24T10:00:01Z',
    elapsedSeconds: 0,
    pausedSeconds: 0,
    activeSeconds: 0,
    durationEvaluations: [minimum],
    ...overrides,
  };
}

beforeEach(() => {
  vi.stubGlobal('crypto', { randomUUID: () => 'operation-id' });
  Object.values(source).forEach((mock) => mock.mockReset());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('SessionSubjectControls B08-D whole workflow', () => {
  it('does not expose the old running Session when switching Activity', async () => {
    source.list.mockResolvedValueOnce([session()]).mockResolvedValueOnce([]);
    const view = render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Prima"
        compactRuntime
      />,
    );
    await screen.findByRole('button', { name: 'Pausa' });
    view.rerender(
      <SessionSubjectControls
        kind="activity"
        subjectRef="other"
        label="Seconda"
        compactRuntime
      />,
    );
    expect(screen.queryByRole('button', { name: 'Pausa' })).toBeNull();
    await waitFor(() =>
      expect(source.list).toHaveBeenLastCalledWith('activity', 'other'),
    );
    expect(screen.getByRole('button', { name: 'Avvia' })).toBeTruthy();
  });

  it('retains the paused Session when a pre-pause read finishes late', async () => {
    let finish!: (rows: TemporalSessionView[]) => void;
    source.list
      .mockReturnValueOnce(
        new Promise<TemporalSessionView[]>((resolve) => {
          finish = resolve;
        }),
      )
      .mockResolvedValueOnce([session({ paused: true })]);
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
        compactRuntime
      />,
    );
    act(() => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: activityRef }),
      );
    });
    await screen.findByRole('button', { name: 'Riprendi' });
    await act(async () => {
      finish([session()]);
      await Promise.resolve();
    });
    expect(screen.getByRole('button', { name: 'Riprendi' })).toBeTruthy();
  });

  it('offers exactly a play/pause toggle and stop for Inspector sessions', async () => {
    source.list.mockResolvedValue([session()]);
    source.pause.mockResolvedValue(session({ paused: true }));
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
        compactRuntime
      />,
    );
    const pauseButton = await screen.findByRole('button', { name: 'Pausa' });
    expect(screen.getAllByRole('button')).toHaveLength(2);
    expect(screen.getByRole('button', { name: 'Termina' })).toBeTruthy();
    fireEvent.click(pauseButton);
    await waitFor(() => expect(source.pause).toHaveBeenCalledTimes(1));
  });

  it('shows one active clock line, freezes it on pause and replaces it with final active time on Stop', async () => {
    const running = session({
      startedAt: '2026-10-18T08:17:00Z',
      evaluatedAt: '2026-10-18T08:17:10Z',
      activeSeconds: 10,
    });
    const paused = session({
      ...running,
      paused: true,
      evaluatedAt: '2026-10-18T08:17:12Z',
      activeSeconds: 12,
      timingMaterialStateRef: 'timing-paused',
    });
    const stopped = session({
      ...paused,
      open: false,
      paused: false,
      endedAt: '2026-10-18T08:20:00Z',
      activeSeconds: 12,
    });
    let current = running;
    source.list.mockImplementation(() => Promise.resolve([current]));
    source.pause.mockImplementation(() => {
      current = paused;
      return Promise.resolve(paused);
    });
    source.end.mockImplementation(() => {
      current = stopped;
      return Promise.resolve(stopped);
    });
    const now = vi
      .spyOn(Date, 'now')
      .mockReturnValue(Date.parse(running.evaluatedAt));
    try {
      render(
        <SessionSubjectControls
          kind="activity"
          subjectRef={activityRef}
          label="Focus"
          compactRuntime
          inspectorSummary
          locale="it-IT"
          timeZone="Europe/Rome"
        />,
      );
      expect(
        await screen.findByText('Avviata alle 10:17 · In corso 00:00:10'),
      ).toBeTruthy();
      expect(screen.getAllByLabelText('Stato sessione')).toHaveLength(1);
      now.mockReturnValue(Date.parse(running.evaluatedAt) + 2000);
      expect(
        await screen.findByText(
          'Avviata alle 10:17 · In corso 00:00:12',
          undefined,
          { timeout: 2000 },
        ),
      ).toBeTruthy();
      fireEvent.click(screen.getByRole('button', { name: 'Pausa' }));
      expect(
        await screen.findByText('Avviata alle 10:17 · In pausa 00:00:12'),
      ).toBeTruthy();
      fireEvent.click(screen.getByRole('button', { name: 'Termina' }));
      expect(
        await screen.findByText('10:17–10:20 · Totale attivo 00:00:12'),
      ).toBeTruthy();
      expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    } finally {
      now.mockRestore();
    }
  });
  it('still closes a previously open live Session after switching to record mode', async () => {
    source.list.mockResolvedValue([session()]);
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
        allowLive={false}
        allowManual
      />,
    );
    expect(await screen.findByRole('button', { name: 'Termina' })).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
  });
  it('records a past Activity Session only with manual capture enabled', async () => {
    source.list.mockResolvedValue([]);
    source.recordManual.mockResolvedValue(
      session({ open: false, endedAt: '2026-09-24T10:30:00Z' }),
    );
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
        allowLive={false}
        allowManual
      />,
    );
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Registra sessione' }));
    const form = screen.getByRole('form', {
      name: 'Registra sessione · Focus',
    });
    const inputs = form.querySelectorAll('input');
    fireEvent.change(inputs[0]!, { target: { value: '2026-09-24T10:00' } });
    fireEvent.change(inputs[1]!, { target: { value: '2026-09-24T10:30' } });
    fireEvent.click(screen.getByRole('button', { name: 'Salva sessione' }));
    await waitFor(() => expect(source.recordManual).toHaveBeenCalledTimes(1));
    expect(source.start).not.toHaveBeenCalled();
  });
  it('rehydrates an unplaced Activity through pause, resume and final Stop', async () => {
    const dispatched = vi.spyOn(window, 'dispatchEvent');
    const started = session();
    const paused = session({
      timingMaterialStateRef: 'timing-paused',
      paused: true,
      elapsedSeconds: 70,
      pausedSeconds: 10,
      activeSeconds: 60,
    });
    const resumed = session({
      timingMaterialStateRef: 'timing-resumed',
      elapsedSeconds: 85,
      pausedSeconds: 25,
      activeSeconds: 60,
    });
    const ended = session({
      timingMaterialStateRef: 'timing-ended',
      open: false,
      endedAt: '2026-09-24T10:02:00Z',
      elapsedSeconds: 120,
      pausedSeconds: 25,
      activeSeconds: 95,
      durationEvaluations: [{ ...minimum, evaluation: 'violated' }],
    });
    let canonical: TemporalSessionView[] = [];
    source.list.mockImplementation(() => Promise.resolve(canonical));
    source.start.mockImplementation(() => {
      canonical = [started];
      return Promise.resolve(started);
    });
    source.pause.mockImplementation(() => {
      canonical = [paused];
      return Promise.resolve(paused);
    });
    source.resume.mockImplementation(() => {
      canonical = [resumed];
      return Promise.resolve(resumed);
    });
    source.end.mockImplementation(() => {
      canonical = [ended];
      return Promise.resolve(ended);
    });

    const mounted = render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
      />,
    );
    await waitFor(() =>
      expect(source.list).toHaveBeenCalledWith('activity', activityRef),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Avvia' }));
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Pausa' })).toBeTruthy(),
    );
    expect(source.start).toHaveBeenCalledWith(
      'activity',
      activityRef,
      'operation-id',
    );
    expect(
      dispatched.mock.calls.filter(
        ([event]) => event.type === 'dante:session-started',
      ),
    ).toHaveLength(1);
    expect(
      document.querySelector('[data-session-duration-evaluation="pending"]')
        ?.textContent,
    ).toContain('in corso');

    fireEvent.click(screen.getByRole('button', { name: 'Pausa' }));
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Riprendi' })).toBeTruthy(),
    );
    expect(source.pause).toHaveBeenCalledWith(
      sessionRef,
      'timing-start',
      'operation-id',
    );
    expect(
      screen.getByRole('button', { name: 'Termina' }).hasAttribute('disabled'),
    ).toBe(false);
    mounted.unmount();

    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
      />,
    );
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Riprendi' })).toBeTruthy(),
    );
    expect(screen.getByLabelText('Durata sessione').textContent).toContain(
      'Attiva 1:00 · Pausa 0:10 · Totale 1:10',
    );
    fireEvent.click(screen.getByRole('button', { name: 'Riprendi' }));
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Termina' })).toBeTruthy(),
    );
    expect(source.resume).toHaveBeenCalledWith(
      sessionRef,
      'timing-paused',
      'operation-id',
    );
    expect(
      dispatched.mock.calls.filter(
        ([event]) => event.type === 'dante:session-started',
      ),
    ).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Termina' }));
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Termina' })).toBeNull(),
    );
    expect(screen.queryByText('Sessione conclusa')).toBeNull();
    expect(screen.getByText('Registrata · 2:00')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    expect(source.end).toHaveBeenCalledWith(
      sessionRef,
      'timing-resumed',
      'operation-id',
    );
    expect(
      document.querySelector('[data-session-duration-evaluation="violated"]')
        ?.textContent,
    ).toContain('non raggiunto');

    expect(source.start).toHaveBeenCalledTimes(1);
  });

  it('reloads canonical state and exposes the conflict when this view is stale', async () => {
    const started = session();
    const paused = session({
      timingMaterialStateRef: 'timing-paused',
      paused: true,
      elapsedSeconds: 90,
      pausedSeconds: 30,
      activeSeconds: 60,
    });
    source.list.mockResolvedValueOnce([started]).mockResolvedValue([paused]);
    source.pause.mockRejectedValue(
      new Error('Session pause conflicts with current timing.'),
    );

    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef={activityRef}
        label="Focus"
      />,
    );
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Pausa' })).toBeTruthy(),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Pausa' }));

    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Riprendi' })).toBeTruthy(),
    );
    expect(screen.getByRole('status').textContent).toContain(
      'Session pause conflicts with current timing.',
    );
  });

  it('keeps an Occurrence Session free of the direct Activity TC-009 badge', async () => {
    source.list.mockResolvedValue([
      session({ subjectNativeRef: occurrenceRef, durationEvaluations: [] }),
    ]);
    render(
      <SessionSubjectControls
        kind="occurrence"
        subjectRef={occurrenceRef}
        label="Routine"
      />,
    );
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Pausa' })).toBeTruthy(),
    );
    expect(source.list).toHaveBeenCalledWith('occurrence', occurrenceRef);
    expect(
      document.querySelector('[data-session-duration-evaluation]'),
    ).toBeNull();
  });
});
