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
      const expectReadyPlay = () => {
        expect(
          screen.getByRole<HTMLButtonElement>('button', { name: 'Avvia' })
            .disabled,
        ).toBe(false);
      };
      const view = render(controls('A'));
      await act(async () => {});
      expectReadyPlay();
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

      await act(async () => {
        window.dispatchEvent(
          new CustomEvent('dante:activity-session-capability-changed', {
            detail: 'A',
          }),
        );
        await Promise.resolve();
      });
      expectReadyPlay();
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
    await act(async () => {});
    expect(source.list).toHaveBeenCalledTimes(2);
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
    await act(async () => {});
    const start = screen.getByRole<HTMLButtonElement>('button', {
      name: 'Avvia',
    });
    expect(start.disabled).toBe(false);
    fireEvent.click(start);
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
    await act(async () => {});
    expect(source.list).toHaveBeenCalledTimes(2);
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
  it('starts the initiating read before notifying other surfaces and refreshes each peer once', async () => {
    const active = {
      sessionRef: 'session-ref',
      timingMaterialStateRef: 'v1',
      open: true,
      paused: false,
    };
    const paused = { ...active, paused: true, timingMaterialStateRef: 'v2' };
    source.list
      .mockResolvedValueOnce([active])
      .mockResolvedValueOnce([active])
      .mockResolvedValue([paused]);
    source.pause.mockResolvedValue({});
    const callsAtNotification: number[] = [];
    const observe = () =>
      callsAtNotification.push(source.list.mock.calls.length);
    window.addEventListener('dante:session-changed', observe);
    try {
      render(
        <>
          <SessionSubjectControls
            kind="activity"
            subjectRef="activity-ref"
            label="First"
            variant="card"
          />
          <SessionSubjectControls
            kind="activity"
            subjectRef="activity-ref"
            label="Second"
            variant="card"
          />
        </>,
      );
      const buttons = await screen.findAllByRole('button', { name: 'Pausa' });
      expect(buttons).toHaveLength(2);
      await act(async () => {
        fireEvent.click(buttons[1]!);
        await Promise.resolve();
      });
      expect(callsAtNotification).toEqual([3]);
      expect(source.list).toHaveBeenCalledTimes(4);
      expect(screen.getAllByRole('button', { name: 'Riprendi' })).toHaveLength(
        2,
      );
    } finally {
      window.removeEventListener('dante:session-changed', observe);
    }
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

  it('shows an acknowledged Start before list readback and keeps a newer Pause when that list arrives late', async () => {
    const running = {
      sessionRef: 'new-attempt',
      replayed: false,
      subjectNativeRef: 'activity-ref',
      timingMaterialStateRef: 'running-token',
      plannedScheduleRef: null,
      open: true,
      paused: false,
    };
    let acceptStart!: (row: typeof running) => void;
    const receipt = new Promise<typeof running>((resolve) => {
      acceptStart = resolve;
    });
    let finishRead!: (rows: (typeof running)[]) => void;
    const slowList = new Promise<(typeof running)[]>((resolve) => {
      finishRead = resolve;
    });
    source.start.mockReturnValueOnce(receipt);
    source.pause.mockResolvedValueOnce({});
    source.list
      .mockResolvedValueOnce([])
      .mockReturnValueOnce(slowList)
      .mockResolvedValueOnce([
        { ...running, paused: true, timingMaterialStateRef: 'paused-token' },
      ]);
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
        compactRuntime
        visibleSessionRefs={[]}
      />,
    );
    await act(async () => {});
    fireEvent.click(screen.getByRole('button', { name: 'Avvia' }));
    expect(screen.queryByRole('button', { name: 'Pausa' })).toBeNull();
    await act(async () => {
      acceptStart(running);
      await receipt;
    });
    expect(source.list).toHaveBeenCalledTimes(2);
    const pause = screen.getByRole<HTMLButtonElement>('button', {
      name: 'Pausa',
    });
    expect(pause.disabled).toBe(false);
    await act(async () => {
      fireEvent.click(pause);
      await Promise.resolve();
    });
    expect(source.pause.mock.calls[0]?.slice(0, 2)).toEqual([
      'new-attempt',
      'running-token',
    ]);
    expect(source.list).toHaveBeenCalledTimes(3);
    await act(async () => {
      finishRead([running]);
      await slowList;
    });
    expect(screen.getByRole('button', { name: 'Riprendi' })).toBeTruthy();
    expect(source.start).toHaveBeenCalledTimes(1);
    expect(source.pause).toHaveBeenCalledTimes(1);
  });

  it('keeps Start disabled after a replay until the current attempt is known', async () => {
    const row = {
      sessionRef: 'prior-attempt',
      subjectNativeRef: 'activity-ref',
      timingMaterialStateRef: 'prior-token',
      open: true,
      paused: false,
      replayed: true,
    };
    let finish!: (rows: (typeof row)[]) => void;
    const readback = new Promise<(typeof row)[]>((resolve) => {
      finish = resolve;
    });
    source.list.mockResolvedValueOnce([]).mockReturnValueOnce(readback);
    source.start.mockResolvedValueOnce(row);
    render(
      <SessionSubjectControls
        kind="activity"
        subjectRef="activity-ref"
        label="Focus"
        variant="card"
        compactRuntime
      />,
    );
    await act(async () => {});
    const start = screen.getByRole<HTMLButtonElement>('button', {
      name: 'Avvia',
    });
    expect(start.disabled).toBe(false);
    await act(async () => {
      fireEvent.click(start);
      await Promise.resolve();
    });
    expect(source.list).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole('button', { name: 'Pausa' })).toBeNull();
    expect(start.disabled).toBe(true);
    fireEvent.click(start);
    expect(source.start).toHaveBeenCalledTimes(1);
    await act(async () => {
      finish([
        {
          ...row,
          replayed: false,
          paused: true,
          timingMaterialStateRef: 'current-token',
        },
      ]);
      await readback;
    });
    expect(
      screen.getByRole<HTMLButtonElement>('button', { name: 'Riprendi' })
        .disabled,
    ).toBe(false);
  });

  it('recovers a failed read after accepted Pause without submitting that command again', async () => {
    const running = {
      sessionRef: 'session-ref',
      timingMaterialStateRef: 'v1',
      plannedScheduleRef: null,
      open: true,
      paused: false,
    };
    let acceptInitial!: (rows: (typeof running)[]) => void;
    const initial = new Promise<(typeof running)[]>((resolve) => {
      acceptInitial = resolve;
    });
    source.list
      .mockReturnValueOnce(initial)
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
    // Pause exists even before the initial list can authorize it.
    const pause = screen.getByRole<HTMLButtonElement>('button', {
      name: 'Pausa',
    });
    expect(pause.disabled).toBe(true);
    await act(async () => {
      acceptInitial([running]);
      await initial;
    });
    expect(pause.disabled).toBe(false);
    await act(async () => {
      fireEvent.click(pause);
      await Promise.resolve();
    });
    expect(
      screen.getByRole<HTMLButtonElement>('button', { name: 'Riprendi' })
        .disabled,
    ).toBe(false);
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

    await act(async () => {});
    expect(
      screen.getByRole<HTMLButtonElement>('button', { name: 'Pausa' }).disabled,
    ).toBe(false);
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

    await act(async () => {});
    const start = screen.getByRole('button', { name: 'Avvia' });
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
    await act(async () => {});
    expect(source.list).toHaveBeenCalledOnce();
    expect(screen.queryByText('Sessione conclusa')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Avvia' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Termina' })).toBeNull();
    expect(source.startPlanned).not.toHaveBeenCalled();
  });
});
