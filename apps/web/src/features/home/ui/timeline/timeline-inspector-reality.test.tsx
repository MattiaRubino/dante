// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { TimelineInspectorReality } from './timeline-inspector-reality';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';

const policy = vi.hoisted(() => ({ getRealityMode: vi.fn() }));
vi.mock('../../../temporal/remote-reality-objective-data-source', () => ({
  createRemoteRealityObjectiveDataSource: () => policy,
}));
vi.mock('../../../temporal/actual-realization-controls', () => ({
  ActualRealizationControls: () => <div data-testid="review">Verifica</div>,
}));
vi.mock('../../../temporal/objective-controls', () => ({
  ObjectiveControls: () => <div data-testid="objectives">Obiettivi</div>,
}));

afterEach(() => {
  cleanup();
  policy.getRealityMode.mockReset();
});

describe('Inspector optional reality sections', () => {
  it('hides review when the latest policy fails and recovers on refresh', async () => {
    policy.getRealityMode
      .mockResolvedValueOnce('review_on_end')
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce('review_on_end');
    render(<TimelineInspectorReality kind="event" subjectRef="ref-2" />);
    await screen.findByTestId('review');
    act(() => invalidateTemporalTimelineRead());
    await screen.findByRole('alert');
    expect(screen.queryByTestId('review')).toBeNull();
    act(() => invalidateTemporalTimelineRead());
    await screen.findByTestId('review');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('ignores a late policy failure after a successful refresh', async () => {
    let fail!: (reason: Error) => void;
    policy.getRealityMode
      .mockReturnValueOnce(
        new Promise((_, reject) => {
          fail = reject;
        }),
      )
      .mockResolvedValueOnce('review_on_end');
    render(<TimelineInspectorReality kind="activity" subjectRef="ref-1" />);
    act(() => invalidateTemporalTimelineRead());
    await screen.findByTestId('review');
    await act(async () => {
      fail(new Error('old network failure'));
      await Promise.resolve();
    });
    expect(screen.queryByRole('alert')).toBeNull();
    expect(screen.getByTestId('review')).toBeTruthy();
  });

  it('shows review actions only when the canonical policy requests review', async () => {
    policy.getRealityMode.mockResolvedValue('review_on_end');
    render(<TimelineInspectorReality kind="activity" subjectRef="ref-1" />);
    expect(await screen.findByTestId('review')).toBeTruthy();
    expect(screen.getByTestId('objectives')).toBeTruthy();
  });

  it('does not show a fictional review for manual mode', async () => {
    policy.getRealityMode.mockResolvedValue('manual');
    render(<TimelineInspectorReality kind="event" subjectRef="ref-2" />);
    await waitFor(() =>
      expect(policy.getRealityMode).toHaveBeenCalledWith('event', 'ref-2'),
    );
    expect(screen.queryByTestId('review')).toBeNull();
  });
});
