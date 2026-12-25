import type { MascotHeading } from './mascot-scene';

const FPS = 30;
/** Distance covered by one sit → walk → sit sequence, in model units. */
const SEQUENCE_STRIDE = 8.714;
const SEQUENCE_SECONDS = 471 / FPS;
/** Standing still, before sitting down: the pose where the turn is joined. */
const TURN_JOIN_SECONDS = 339 / FPS;
const TURN_SECONDS = 4;
const TURN_PIVOT = 9.074;
const TURN_MARGIN = 9.434;

/** Narrowest stage, in model units, in which one crossing and its turn fit. */
export const CROSSING_MIN_WIDTH = 19.4;

type CrossingClip = 'sequence' | 'turn_to_left' | 'turn_to_right';

export type CrossingState = Readonly<{
  clip: CrossingClip;
  seconds: number;
  heading: MascotHeading;
  /** Horizontal position; zero is the middle of the stage. */
  x: number;
  repetitions: number;
  completed: number;
  turned: boolean;
}>;

export function crossingRepetitions(stageWidth: number): number {
  return Math.max(
    1,
    Math.floor((stageWidth - CROSSING_MIN_WIDTH) / SEQUENCE_STRIDE) + 1,
  );
}

export function startCrossing(repetitions: number): CrossingState {
  return {
    clip: 'sequence',
    seconds: 0,
    heading: 'right',
    x: -((repetitions - 1) * SEQUENCE_STRIDE + TURN_MARGIN) / 2,
    repetitions,
    completed: 0,
    turned: false,
  };
}

function nextSegment(state: CrossingState): CrossingState | null {
  const direction = state.heading === 'right' ? 1 : -1;

  if (state.clip !== 'sequence') {
    return state.seconds < TURN_SECONDS
      ? null
      : {
          ...state,
          clip: 'sequence',
          seconds: state.seconds - TURN_SECONDS + TURN_JOIN_SECONDS,
          heading: direction > 0 ? 'left' : 'right',
          x: state.x + 2 * TURN_PIVOT * direction,
          turned: true,
        };
  }

  const isLast = state.completed === state.repetitions - 1;
  if (isLast && !state.turned && state.seconds >= TURN_JOIN_SECONDS) {
    return {
      ...state,
      clip: direction > 0 ? 'turn_to_left' : 'turn_to_right',
      seconds: state.seconds - TURN_JOIN_SECONDS,
    };
  }

  return state.seconds < SEQUENCE_SECONDS
    ? null
    : {
        ...state,
        seconds: state.seconds - SEQUENCE_SECONDS,
        x: state.x + SEQUENCE_STRIDE * direction,
        completed: state.turned ? 0 : state.completed + 1,
        turned: false,
      };
}

export function advanceCrossing(
  state: CrossingState,
  elapsedSeconds: number,
): CrossingState {
  let current: CrossingState = {
    ...state,
    seconds: state.seconds + elapsedSeconds,
  };
  for (
    let next = nextSegment(current);
    next !== null;
    next = nextSegment(current)
  ) {
    current = next;
  }
  return current;
}
