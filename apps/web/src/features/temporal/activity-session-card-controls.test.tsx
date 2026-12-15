import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { TemporalSessionCapabilityDataSource } from './remote-session-capability-data-source';
import { ActivitySessionCardControls } from './activity-session-card-controls';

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
  vi.unstubAllGlobals();
});

describe('Activity Session controls on Timeline cards', () => {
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
