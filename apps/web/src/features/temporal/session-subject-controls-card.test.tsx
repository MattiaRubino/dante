import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const source = vi.hoisted(() => ({
  list: vi.fn(),
  start: vi.fn(),
  startPlanned: vi.fn(),
  pause: vi.fn(),
  resume: vi.fn(),
  end: vi.fn(),
}));

vi.mock('./remote-session-data-source', () => ({
  createRemoteTemporalSessionDataSource: () => source,
}));

import { ActivitySessionCardControls } from './activity-session-card-controls';
import { SessionSubjectControls } from './session-subject-controls';

beforeEach(() => {
  Object.values(source).forEach((mock) => mock.mockReset());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('compact Session runtime on created cards', () => {
  it.each(['card', 'inspector'] as const)(
    'withholds Avvia in the %s on a rapid A → B → A switch until the new policy allows it',
    async (variant) => {
      vi.stubGlobal(
        'fetch',
        vi.fn(() => Promise.resolve(Response.json([]))),
      );
      source.list.mockResolvedValue([]);
      let finishB!: (enabled: boolean) => void;
      let finishA!: (enabled: boolean) => void;
      const activityEnabled = vi
        .fn<(ref: string) => Promise<boolean>>()
        .mockResolvedValueOnce(true)
        .mockReturnValueOnce(
          new Promise((resolve) => {
            finishB = resolve;
          }),
        )
        .mockReturnValueOnce(
          new Promise((resolve) => {
            finishA = resolve;
          }),
        )
        .mockResolvedValueOnce(true);
      const policy = { activityEnabled };
      const controls = (ref: string) => (
        <ActivitySessionCardControls
          activityRef={ref}
          label={ref}
          source={policy}
          variant={variant}
          showPlanned={false}
        />
      );
      const play = () => screen.queryByRole('button', { name: 'Avvia' });
      const view = render(controls('A'));
      await screen.findByRole('button', { name: 'Avvia' });
      view.rerender(controls('B'));
      expect(play()).toBeNull();
      view.rerender(controls('A'));
      expect(activityEnabled.mock.calls).toEqual([['A'], ['B'], ['A']]);
      expect(play()).toBeNull();
      await act(async () => {
        finishB(true);
        await Promise.resolve();
      });
      expect(play()).toBeNull();
      await act(async () => {
        finishA(false);
        await Promise.resolve();
      });
      expect(play()).toBeNull();
      expect(source.list).toHaveBeenCalledTimes(1);

      act(() => {
        window.dispatchEvent(
          new CustomEvent('dante:activity-session-capability-changed', {
            detail: 'A',
          }),
        );
      });
      await screen.findByRole('button', { name: 'Avvia' });
      expect(source.list).toHaveBeenCalledTimes(2);
      expect(source.start).not.toHaveBeenCalled();
    },
  );

  it('does not hide Play on another Activity interval when a different one ended', async () => {
    source.list.mockResolvedValue([
      {
        sessionRef: 'older-attempt',
        plannedScheduleRef: null,
        open: false,
        paused: false,
      },
    ]);
    render(
      <>
        <SessionSubjectControls
          kind="activity"
          subjectRef="same-activity"
          label="Intervallo passato"
          variant="card"
          visibleSessionRefs={['older-attempt']}
        />
        <SessionSubjectControls
          kind="activity"
          subjectRef="same-activity"
          label="Intervallo nuovo"
          variant="card"
          visibleSessionRefs={[]}
        />
      </>,
    );
    await waitFor(() => expect(source.list).toHaveBeenCalledTimes(2));
    expect(screen.queryByLabelText('Sessione · Intervallo passato')).toBeNull();
    expect(
      screen
        .getByLabelText('Sessione · Intervallo nuovo')
        .querySelector('button[aria-label="Avvia"]'),
    ).toBeTruthy();
  });
  it('starts a planned row through its own command, not the parent Activity command', async () => {
    source.list.mockResolvedValue([]);
    source.startPlanned.mockResolvedValue({});
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        plannedScheduleRef="planned-ref"
        label="Piano"
        variant="card"
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Avvia' }));
    await waitFor(() => expect(source.startPlanned).toHaveBeenCalledTimes(1));
    expect(source.startPlanned.mock.calls[0]?.slice(0, 2)).toEqual([
      'activity-ref',
      'planned-ref',
    ]);
    expect(source.start).not.toHaveBeenCalled();
  });

  it('keeps the parent and planned row controls independent', async () => {
    const plannedRef = 'planned-ref';
    source.list.mockResolvedValue([
      {
        sessionRef: 'planned-session',
        plannedScheduleRef: plannedRef,
        timingMaterialStateRef: 'planned-state',
        open: true,
        paused: false,
      },
    ]);
    source.start.mockResolvedValue({});
    source.startPlanned.mockResolvedValue({});
    render(
      <>
        <SessionSubjectControls
          kind="activity"
          subjectRef="activity-ref"
          label="Attività"
          variant="card"
        />
        <SessionSubjectControls
          kind="activity"
          subjectRef="activity-ref"
          plannedScheduleRef={plannedRef}
          label="Piano"
          variant="card"
        />
      </>,
    );
    await waitFor(() => expect(source.list).toHaveBeenCalledTimes(2));
    const parent = screen.getByLabelText('Sessione · Attività');
    const planned = screen.getByLabelText('Sessione · Piano');
    expect(parent.querySelector('button[aria-label="Avvia"]')).toBeTruthy();
    expect(
      planned
        .querySelector('button[aria-label="Pausa"]')
        ?.hasAttribute('disabled'),
    ).toBe(false);
    fireEvent.click(parent.querySelector('button[aria-label="Avvia"]')!);
    await waitFor(() => expect(source.start).toHaveBeenCalledTimes(1));
  });
  it('awaits one canonical read after each Pause, Resume and Stop and retries a refused command from fresh data', async () => {
    const running = {
      sessionRef: 'session-ref',
      timingMaterialStateRef: 'v1',
      plannedScheduleRef: null,
      open: true,
      paused: false,
    };
    source.list
      .mockResolvedValueOnce([running])
      .mockResolvedValueOnce([
        { ...running, paused: true, timingMaterialStateRef: 'v2' },
      ])
      .mockResolvedValueOnce([{ ...running, timingMaterialStateRef: 'v3' }])
      .mockResolvedValueOnce([{ ...running, timingMaterialStateRef: 'v4' }])
      .mockResolvedValueOnce([{ ...running, open: false }]);
    source.pause.mockResolvedValue({});
    source.resume.mockResolvedValue({});
    source.end
      .mockRejectedValueOnce(new Error('conflict'))
      .mockResolvedValueOnce({});
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
      />,
    );
    await act(async () => {});
    for (const [index, label] of [
      'Pausa',
      'Riprendi',
      'Termina',
      'Termina',
    ].entries()) {
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: label }));
        await Promise.resolve();
      });
      expect(source.list).toHaveBeenCalledTimes(index + 2);
    }
    expect(source.resume.mock.calls[0]?.[1]).toBe('v2');
    expect(source.end.mock.calls[0]?.[1]).toBe('v3');
    expect(source.end.mock.calls[1]?.[1]).toBe('v4');
    expect(screen.queryByRole('button', { name: 'Termina' })).toBeNull();
  });

  it('recovers a failed read after accepted Pause without submitting that command again', async () => {
    const running = {
      sessionRef: 'session-ref',
      timingMaterialStateRef: 'v1',
      plannedScheduleRef: null,
      open: true,
      paused: false,
    };
    source.list
      .mockResolvedValueOnce([running])
      .mockRejectedValueOnce(new Error('readback unavailable'))
      .mockResolvedValueOnce([
        { ...running, paused: true, timingMaterialStateRef: 'v2' },
      ]);
    source.pause.mockResolvedValue({});
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Pausa' }));
    expect(
      await screen.findByRole('button', { name: 'Riprendi' }),
    ).toBeTruthy();
    expect(source.pause).toHaveBeenCalledTimes(1);
    expect(source.list).toHaveBeenCalledTimes(3);
    expect(screen.queryByText(/rifiutata/)).toBeNull();
  });

  it('shows runtime buttons without detail duration/policy prose', async () => {
    source.list.mockResolvedValue([
      {
        sessionRef: 'session-ref',
        subjectNativeRef: 'activity-ref',
        timingMaterialStateRef: 'timing-ref',
        startedAt: '2026-10-01T20:00:00Z',
        endedAt: null,
        open: true,
        replayed: false,
        paused: false,
        evaluatedAt: '2026-10-01T20:05:00Z',
        elapsedSeconds: 300,
        pausedSeconds: 0,
        activeSeconds: 300,
        durationEvaluations: [
          {
            constraintRef: 'constraint-ref',
            materialStateRef: 'rule-state-ref',
            minimumDurationMicroseconds: 1_800_000_000,
            strength: 'soft',
            evaluation: 'pending',
          },
        ],
      },
    ]);

    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
      />,
    );

    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Pausa' })).toBeTruthy(),
    );
    expect(screen.getByRole('button', { name: 'Termina' })).toBeTruthy();
    expect(screen.queryByLabelText('Durata sessione')).toBeNull();
    expect(
      document.querySelector('[data-session-duration-evaluation]'),
    ).toBeNull();
  });

  it('makes card runtime inert when the Timeline card is not the active focus target', async () => {
    source.list.mockResolvedValue([]);

    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
        interactive={false}
      />,
    );

    const start = await screen.findByRole('button', { name: 'Avvia' });
    expect(start.hasAttribute('disabled')).toBe(true);
    expect(start.tabIndex).toBe(-1);
  });

  it('keeps a stopped planned card concluded after reloading its history', async () => {
    source.list.mockResolvedValue([
      {
        sessionRef: 'ended-ref',
        plannedScheduleRef: 'planned-ref',
        open: false,
        endedAt: '2026-10-10T09:51:00Z',
      },
    ]);
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        plannedScheduleRef="planned-ref"
        label="Piano"
        variant="card"
      />,
    );
    await waitFor(() => expect(source.list).toHaveBeenCalledOnce());
    expect(screen.queryByText('Sessione conclusa')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Termina' })).toBeNull();
    expect(source.startPlanned).not.toHaveBeenCalled();
  });
});
