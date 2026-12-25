import { describe, expect, it } from 'vitest';

import {
  advanceCrossing,
  CROSSING_MIN_WIDTH,
  crossingRepetitions,
  startCrossing,
  type CrossingState,
} from './mascot-crossing';

const FRAME = 1 / 30;
const SEQUENCE = 471 / 30;
const TURN_JOIN = 339 / 30;
const TURN = 4;

/** Out and back: every sequence once each way, with the two joined turns. */
function roundTripSeconds(repetitions: number): number {
  return (
    2 *
    ((repetitions - 1) * SEQUENCE + TURN_JOIN + TURN + (SEQUENCE - TURN_JOIN))
  );
}

function walk(state: CrossingState, seconds: number): CrossingState[] {
  const states: CrossingState[] = [];
  let current = state;
  for (let elapsed = 0; elapsed < seconds; elapsed += FRAME) {
    current = advanceCrossing(current, FRAME);
    states.push(current);
  }
  return states;
}

describe('Dante crossing the stage', () => {
  it('fits one crossing in the narrowest stage and adds more when it widens', () => {
    expect(crossingRepetitions(5)).toBe(1);
    expect(crossingRepetitions(CROSSING_MIN_WIDTH)).toBe(1);
    expect(crossingRepetitions(CROSSING_MIN_WIDTH + 8.72)).toBe(2);
    expect(crossingRepetitions(60)).toBe(5);
  });

  it.each([1, 2, 5])(
    'turns once at each edge and keeps inside the stage with %i crossings',
    (repetitions) => {
      const halfStage = (CROSSING_MIN_WIDTH + (repetitions - 1) * 8.714) / 2;
      const states = walk(
        startCrossing(repetitions),
        roundTripSeconds(repetitions),
      );
      const turns = states
        .map((state) => state.clip)
        .filter((clip, index, all) => clip !== all[index - 1])
        .filter((clip) => clip !== 'sequence');

      expect(turns).toEqual(['turn_to_left', 'turn_to_right']);
      for (const state of states) {
        expect(Math.abs(state.x)).toBeLessThanOrEqual(halfStage + 4);
      }
    },
  );

  it('comes back to the same place without drifting after many round trips', () => {
    // Measured away from the restart, where rounding could fall on either side.
    const first = advanceCrossing(startCrossing(2), 5);
    let state = first;
    for (let trip = 0; trip < 20; trip += 1) {
      state = advanceCrossing(state, roundTripSeconds(2));
    }

    expect(state).toMatchObject({ clip: 'sequence', heading: 'right' });
    expect(state.x).toBeCloseTo(first.x, 6);
    expect(state.seconds).toBeCloseTo(first.seconds, 6);
  });

  it('reaches the same pose in one long step as in many short ones', () => {
    const start = startCrossing(1);
    const long = advanceCrossing(start, 25);
    let short = start;
    for (let step = 0; step < 250; step += 1) {
      short = advanceCrossing(short, 0.1);
    }

    expect(short.clip).toBe(long.clip);
    expect(short.heading).toBe('left');
    expect(short.seconds).toBeCloseTo(long.seconds, 6);
    expect(short.x).toBeCloseTo(long.x, 6);
  });
});
