import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type {
  SessionCaptureMode,
  TemporalSessionCapabilityDataSource,
} from './remote-session-capability-data-source';
import { invalidateActivitySessionCardCapability } from './activity-session-capability-cache';
import { ActivitySessionCardControls } from './activity-session-card-controls';
import {
  ActivityCardReadsContext,
  createActivityCardReads,
} from './activity-card-reads';

const { readCapability } = vi.hoisted(() => ({
  readCapability: vi.fn<(activityRef: string) => Promise<SessionCaptureMode>>(),
}));

vi.mock('./remote-session-capability-data-source', () => ({
  createRemoteTemporalSessionCapabilityDataSource: () => ({
    activityMode: readCapability,
    activityEnabled: async (activityRef: string) => {
      const mode = await readCapability(activityRef);
      return mode === 'live' || mode === 'record_and_live';
    },
  }),
}));

vi.mock('./session-subject-controls', () => ({
  SessionSubjectControls: (props: Record<string, unknown>) => (
    <div
      data-testid="session-runtime"
      data-kind={String(props.kind)}
      data-subject={String(props.subjectRef)}
      data-variant={String(props.variant)}
      data-interactive={String(props.interactive)}
      data-compact={String(props.compactRuntime)}
    />
  ),
}));

const ACTIVITY_REF = '0199a111-1111-7111-8111-111111111111';

afterEach(() => {
  cleanup();
  invalidateActivitySessionCardCapability();
  readCapability.mockReset();
  vi.unstubAllGlobals();
});

describe('Activity Session controls on Timeline cards', () => {
  it('shares absence reads only between siblings and renews them for every Session event', async () => {
    const fetchFn = vi.fn<typeof fetch>(() =>
      Promise.resolve(Response.json([])),
    );
    vi.stubGlobal('fetch', fetchFn);
    const source = { activityEnabled: () => Promise.resolve(true) };
    const pair = () => (
      <ActivityCardReadsContext.Provider value={createActivityCardReads()}>
        {['first', 'second'].map((label) => (
          <ActivitySessionCardControls
            key={label}
            activityRef={ACTIVITY_REF}
            label={label}
            showPlanned={false}
            source={source}
          />
        ))}
      </ActivityCardReadsContext.Provider>
    );
    render(
      <>
        {pair()}
        {pair()}
      </>,
    );
    expect(fetchFn).toHaveBeenCalledTimes(2);
    act(() => {
      for (let i = 0; i < 2; i++)
        window.dispatchEvent(
          new CustomEvent('dante:session-changed', { detail: ACTIVITY_REF }),
        );
    });
    expect(fetchFn).toHaveBeenCalledTimes(6);
    await waitFor(() =>
      expect(screen.getAllByTestId('session-runtime')).toHaveLength(4),
    );
  });

  it('shares a capability across mounted consumers but rereads after the last unmount', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json([]))),
    );
    readCapability.mockResolvedValueOnce('live').mockResolvedValue('disabled');
    const card = (
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Attività"
        showPlanned={false}
      />
    );
    const first = render(card);
    const second = render(card);
    await waitFor(() =>
      expect(screen.getAllByTestId('session-runtime')).toHaveLength(2),
    );
    expect(readCapability).toHaveBeenCalledTimes(1);

    first.unmount();
    const third = render(card);
    await waitFor(() =>
      expect(screen.getAllByTestId('session-runtime')).toHaveLength(2),
    );
    expect(readCapability).toHaveBeenCalledTimes(1);

    second.unmount();
    third.unmount();
    render(card);
    await waitFor(() => expect(readCapability).toHaveBeenCalledTimes(2));
    expect(screen.queryByTestId('session-runtime')).toBeNull();
  });

  it('ignores a late failure for B while two consumers share the replacement policy for A', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json([]))),
    );
    let rejectB!: (reason: Error) => void;
    let finishA!: (mode: SessionCaptureMode) => void;
    readCapability
      .mockResolvedValueOnce('live')
      .mockReturnValueOnce(
        new Promise((_, reject) => {
          rejectB = reject;
        }),
      )
      .mockReturnValueOnce(
        new Promise((resolve) => {
          finishA = resolve;
        }),
      );
    const card = (ref: string) => (
      <ActivitySessionCardControls
        activityRef={ref}
        label={ref}
        showPlanned={false}
      />
    );
    const first = render(card(ACTIVITY_REF));
    await screen.findByTestId('session-runtime');
    first.rerender(card('other'));
    first.rerender(card(ACTIVITY_REF));
    const second = render(card(ACTIVITY_REF));
    expect(readCapability).toHaveBeenCalledTimes(3);
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    await act(async () => {
      finishA('live');
      await Promise.resolve();
    });
    await act(async () => {
      rejectB(new Error('superseded'));
      await Promise.resolve();
    });
    expect(screen.getAllByTestId('session-runtime')).toHaveLength(2);
    second.unmount();
    expect(screen.getByTestId('session-runtime').dataset.subject).toBe(
      ACTIVITY_REF,
    );
  });

  it('does not evict the replacement capability when a superseded read rejects', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json([]))),
    );
    let rejectOld!: (error: Error) => void;
    const old = new Promise<SessionCaptureMode>((_, reject) => {
      rejectOld = reject;
    });
    readCapability.mockReturnValueOnce(old).mockResolvedValue('live');
    const card = (
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Attività"
        showPlanned={false}
      />
    );
    render(card);
    await waitFor(() => expect(readCapability).toHaveBeenCalledTimes(1));
    act(() => {
      invalidateActivitySessionCardCapability(ACTIVITY_REF);
      window.dispatchEvent(
        new CustomEvent('dante:activity-session-capability-changed', {
          detail: ACTIVITY_REF,
        }),
      );
    });
    await screen.findByTestId('session-runtime');
    await act(async () => {
      rejectOld(new Error('superseded'));
      await old.catch(() => {});
    });
    render(card);
    await waitFor(() =>
      expect(screen.getAllByTestId('session-runtime')).toHaveLength(2),
    );
    expect(readCapability).toHaveBeenCalledTimes(2);
  });

  it('hides the old live permission while an accepted capture-policy change is being read', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json([]))),
    );
    let finish!: (mode: SessionCaptureMode) => void;
    const next = new Promise<SessionCaptureMode>((resolve) => {
      finish = resolve;
    });
    readCapability.mockResolvedValueOnce('live').mockReturnValueOnce(next);
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Attività"
        showPlanned={false}
      />,
    );
    await screen.findByTestId('session-runtime');
    act(() => {
      invalidateActivitySessionCardCapability(ACTIVITY_REF);
      window.dispatchEvent(
        new CustomEvent('dante:activity-session-capability-changed', {
          detail: ACTIVITY_REF,
        }),
      );
    });
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    await act(async () => {
      finish('disabled');
      await next;
    });
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    expect(readCapability).toHaveBeenCalledTimes(2);
  });

  it('keeps Non svolta when an earlier empty response arrives after the change', async () => {
    let finish!: (response: Response) => void;
    const fetcher = vi
      .fn()
      .mockReturnValueOnce(
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
      )
      .mockResolvedValueOnce(
        Response.json([
          { activity_ref: ACTIVITY_REF, planned_schedule_ref: null },
        ]),
      );
    vi.stubGlobal('fetch', fetcher);
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Attività"
        showPlanned={false}
        source={{ activityEnabled: () => Promise.resolve(true) }}
      />,
    );
    await screen.findByTestId('session-runtime');
    act(() => {
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: ACTIVITY_REF }),
      );
    });
    await screen.findByText('Sessione attività: non svolta');
    await act(async () => {
      finish(Response.json([]));
      await Promise.resolve();
    });
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    expect(screen.getByText('Sessione attività: non svolta')).toBeTruthy();
  });

  it('mounts compact B08 runtime only when canonical Session capability is enabled', async () => {
    const source: TemporalSessionCapabilityDataSource = {
      activityEnabled: vi.fn(() => Promise.resolve(true)),
    };

    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Scrivere articolo"
        source={source}
      />,
    );

    const runtime = await screen.findByTestId('session-runtime');
    expect(runtime.dataset.kind).toBe('activity');
    expect(runtime.dataset.subject).toBe(ACTIVITY_REF);
    expect(runtime.dataset.variant).toBe('card');
    expect(runtime.dataset.interactive).toBe('true');
    expect(runtime.dataset.compact).toBe('true');
  });

  it('fails closed when Session capability is absent or unreadable', async () => {
    const disabled: TemporalSessionCapabilityDataSource = {
      activityEnabled: vi.fn(() => Promise.resolve(false)),
    };
    const first = render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Senza sessione"
        source={disabled}
      />,
    );
    await waitFor(() => expect(disabled.activityEnabled).toHaveBeenCalled());
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    first.unmount();

    const unavailable: TemporalSessionCapabilityDataSource = {
      activityEnabled: vi.fn(() => Promise.reject(new Error('offline'))),
    };
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Capability non leggibile"
        source={unavailable}
      />,
    );
    await waitFor(() => expect(unavailable.activityEnabled).toHaveBeenCalled());
    expect(screen.queryByTestId('session-runtime')).toBeNull();
  });

  it('refreshes a mounted card when Modifica enables the Activity Session policy', async () => {
    let enabled = false;
    const source: TemporalSessionCapabilityDataSource = {
      activityEnabled: vi.fn(() => Promise.resolve(enabled)),
    };
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Attività"
        source={source}
      />,
    );
    await waitFor(() =>
      expect(source.activityEnabled).toHaveBeenCalledTimes(1),
    );
    expect(screen.queryByTestId('session-runtime')).toBeNull();
    enabled = true;
    window.dispatchEvent(
      new CustomEvent('dante:activity-session-capability-changed', {
        detail: ACTIVITY_REF,
      }),
    );
    expect(await screen.findByTestId('session-runtime')).not.toBeNull();
  });

  it('never remounts runtime actions on a concluded Activity card', async () => {
    const source: TemporalSessionCapabilityDataSource = {
      activityEnabled: vi.fn(() => Promise.resolve(true)),
    };
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Conclusa"
        completed
        showPlanned={false}
        source={source}
      />,
    );
    await waitFor(() => expect(source.activityEnabled).toHaveBeenCalled());
    expect(screen.queryByTestId('session-runtime')).toBeNull();
  });
  it('shows explicit non-performance and removes live controls after canonical read', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          Response.json([
            {
              activity_ref: ACTIVITY_REF,
              planned_schedule_ref: null,
              recorded_at: '2026-12-09T08:00:00Z',
            },
          ]),
        ),
      ),
    );
    render(
      <ActivitySessionCardControls
        activityRef={ACTIVITY_REF}
        label="Non svolta"
        showPlanned={false}
        source={{ activityEnabled: () => Promise.resolve(true) }}
      />,
    );
    expect(
      await screen.findByText('Sessione attività: non svolta'),
    ).toBeTruthy();
    expect(screen.queryByTestId('session-runtime')).toBeNull();
  });
});
