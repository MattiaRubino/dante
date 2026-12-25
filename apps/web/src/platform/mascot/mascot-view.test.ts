import { describe, expect, it } from 'vitest';

import { draggedView, returningView, SIDE_VIEW } from './mascot-view';

describe('turning Dante by dragging', () => {
  it('follows the pointer both ways from where the drag began', () => {
    expect(draggedView(SIDE_VIEW, 100)).toBeCloseTo(50);
    expect(draggedView(SIDE_VIEW, -100)).toBeCloseTo(130);
    expect(draggedView(50, 0)).toBe(50);
  });

  it('returns to the profile and stays there', () => {
    let view = 20;
    for (let step = 0; step < 180; step += 1) {
      const next = returningView(view, 1 / 60);
      expect(Math.abs(next - SIDE_VIEW)).toBeLessThanOrEqual(
        Math.abs(view - SIDE_VIEW),
      );
      view = next;
    }
    expect(view).toBe(SIDE_VIEW);
    expect(returningView(view, 1)).toBe(SIDE_VIEW);
  });

  it('takes the shorter way back after more than half a turn', () => {
    // 200 degrees past the profile is 160 degrees short of it.
    expect(returningView(SIDE_VIEW + 200, 0)).toBeCloseTo(SIDE_VIEW - 160);
    expect(returningView(SIDE_VIEW - 740, 0)).toBeCloseTo(SIDE_VIEW - 20);
  });
});
