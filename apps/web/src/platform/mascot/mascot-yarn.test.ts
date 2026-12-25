import { describe, expect, it } from 'vitest';

import { YARN_RADIUS, yarnAhead, yarnTurn } from './mascot-yarn';

describe('Ball of yarn', () => {
  it.each([4, 12, 90])(
    'rolls in from %d units ahead, is held, and rolls out again',
    (edge) => {
      expect(yarnAhead(0, edge)).toBeCloseTo(edge);
      for (let frame = 50; frame <= 157; frame += 1) {
        expect(yarnAhead(frame, edge)).toBeGreaterThan(1.85);
        expect(yarnAhead(frame, edge)).toBeLessThan(2.15);
      }
      expect(yarnAhead(210, edge)).toBeCloseTo(edge);
    },
  );

  it('never jumps between two frames', () => {
    for (let frame = 0; frame < 210; frame += 0.25) {
      const step = yarnAhead(frame + 0.25, 12) - yarnAhead(frame, 12);
      expect(Math.abs(step)).toBeLessThan(0.2);
    }
  });

  it('turns by exactly the ground it covers', () => {
    expect((yarnTurn(5) - yarnTurn(3)) * YARN_RADIUS).toBeCloseTo(2);
  });
});
