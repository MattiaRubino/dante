/**
 * Dante's day: every movement of `assets/dante-day.glb` and the order in which
 * one may follow another. Each clip ends in the pose where the next begins.
 */

/** Length of each clip in frames, and the posture it leaves Dante in. */
export const DAY_CLIPS = {
  walk: { frames: 160, endsIn: 'walking' },
  stop: { frames: 100, endsIn: 'standing' },
  turn_to_viewer: { frames: 72, endsIn: 'facing' },
  sit_facing: { frames: 96, endsIn: 'seated_facing' },
  headphones_on: { frames: 100, endsIn: 'with_headphones' },
  listen: { frames: 160, endsIn: 'with_headphones' },
  headphones_off: { frames: 92, endsIn: 'seated_facing' },
  stand_up_facing: { frames: 85, endsIn: 'leaving_viewer' },
  turn_to_side: { frames: 72, endsIn: 'standing' },
  start_walking: { frames: 67, endsIn: 'walking' },
  sit_sideways: { frames: 96, endsIn: 'seated_sideways' },
  stand_up_sideways: { frames: 85, endsIn: 'risen' },
  start_walking_seated: { frames: 67, endsIn: 'walking' },
  lie_down: { frames: 204, endsIn: 'lying' },
  sleep: { frames: 220, endsIn: 'lying' },
  wake_up: { frames: 150, endsIn: 'seated_sideways' },
  stretch: { frames: 204, endsIn: 'stretched' },
  pounce: { frames: 212, endsIn: 'stretched' },
  start_walking_stretched: { frames: 67, endsIn: 'walking' },
  look_around: { frames: 160, endsIn: 'seated_sideways' },
  play: { frames: 210, endsIn: 'seated_sideways' },
  watch_moon: { frames: 240, endsIn: 'seated_sideways' },
  wash: { frames: 250, endsIn: 'seated_sideways' },
  greet: { frames: 286, endsIn: 'leaving_viewer' },
  cuddle: { frames: 150, endsIn: 'seated_facing' },
} as const;

export type DayClip = keyof typeof DAY_CLIPS;
type Posture = (typeof DAY_CLIPS)[DayClip]['endsIn'];

/** Movements Dante is sent to do, with the posture each one starts from. */
const ACTIONS = {
  walk: 'walking',
  stretch: 'standing',
  pounce: 'standing',
  look_around: 'seated_sideways',
  play: 'seated_sideways',
  watch_moon: 'seated_sideways',
  wash: 'seated_sideways',
  sleep: 'lying',
  greet: 'facing',
  cuddle: 'seated_facing',
  listen: 'with_headphones',
} as const satisfies Partial<Record<DayClip, Posture>>;

type Action = keyof typeof ACTIONS;
/** What a time of day can ask for. The others answer the user. */
export type DayActivity = Exclude<Action, 'greet' | 'cuddle' | 'listen'>;
export type DayRequest = 'greet' | 'cuddle';

export type DayPose = Readonly<{
  clip: DayClip;
  seconds: number;
  /** The pose being left behind, while the two are still blended. */
  from: Readonly<{ clip: DayClip; seconds: number }> | null;
  /** How much of `clip` shows over `from`, between 0 and 1. */
  weight: number;
  /** Seated, Dante would reach the hour label: he shrinks to stay under it. */
  size: number;
}>;

export type DaySequence = Readonly<{
  advance: (
    elapsedSeconds: number,
    wish: Readonly<{ activity: DayActivity; listening: boolean }>,
  ) => void;
  /** Done once, as soon as the current movement allows it. */
  request: (request: DayRequest) => void;
  pose: () => DayPose;
}>;

export const DAY_FPS = 30;
/** A step of the walk, and two beats of the music, last this many frames. */
const STEP_FRAMES = 40;
const BLEND_FRAMES = 12;
/** From here the sleeping pose can be left for waking up. */
const WAKE_FRAME = 110;
/** Stretching and pouncing are single gestures: Dante walks between two. */
const REST_FRAMES = 240;
const SMALL_SIZE = 0.82;
/** Someone is waiting: the way to what they asked for is covered faster. */
const HURRIED = 1.8;
/** The music scene keeps the pace it was approved with. */
const MUSIC_SCENE: ReadonlySet<DayClip> = new Set<DayClip>([
  'stop',
  'turn_to_viewer',
  'sit_facing',
  'headphones_on',
  'headphones_off',
  'stand_up_facing',
  'turn_to_side',
  'start_walking',
]);
const SMALL_POSTURES: ReadonlySet<Posture> = new Set<Posture>([
  'seated_sideways',
  'seated_facing',
  'with_headphones',
  'lying',
]);

function smooth(value: number): number {
  const x = Math.max(0, Math.min(1, value));
  return x * x * (3 - 2 * x);
}

function smallAmount(clip: DayClip, frame: number): number {
  switch (clip) {
    case 'sit_facing':
    case 'sit_sideways':
      return smooth((frame - 6) / 60);
    case 'stand_up_facing':
    case 'stand_up_sideways':
      return 1 - smooth((frame - 20) / 60);
    case 'pounce':
      return smooth(frame / 26) * (1 - smooth((frame - 174) / 30));
    default:
      return SMALL_POSTURES.has(DAY_CLIPS[clip].endsIn) ? 1 : 0;
  }
}

/** The clip that leads from a posture towards an action, or the action itself. */
export function nextDayClip(posture: Posture, action: Action): DayClip {
  const wanted = ACTIONS[action];
  if (posture === wanted) {
    return action;
  }
  switch (posture) {
    case 'walking':
      return 'stop';
    case 'standing':
      if (wanted === 'walking') {
        return 'start_walking';
      }
      return wanted === 'seated_sideways' || wanted === 'lying'
        ? 'sit_sideways'
        : 'turn_to_viewer';
    case 'facing':
      return 'sit_facing';
    case 'leaving_viewer':
      return 'turn_to_side';
    case 'risen':
      return 'start_walking_seated';
    case 'stretched':
      return 'start_walking_stretched';
    case 'seated_facing':
      return wanted === 'with_headphones' ? 'headphones_on' : 'stand_up_facing';
    case 'seated_sideways':
      return wanted === 'lying' ? 'lie_down' : 'stand_up_sideways';
    case 'lying':
      return 'wake_up';
    case 'with_headphones':
      return 'headphones_off';
  }
}

function isAction(clip: DayClip): clip is Action {
  return clip in ACTIONS;
}

/**
 * Starts already seated or asleep when the hour asks for it, so that coming
 * back to the page does not replay the way there. Otherwise he is walking.
 */
export function createDaySequence(
  activity: DayActivity,
  opening: DayRequest | null = null,
): DaySequence {
  const startsInPlace =
    !opening &&
    (ACTIONS[activity] === 'lying' || ACTIONS[activity] === 'seated_sideways');
  let clip: DayClip = startsInPlace ? activity : 'walk';
  let frame = 0;
  let from: { clip: DayClip; frame: number } | null = null;
  let blended = 0;
  let requested: DayRequest | null = opening;
  let rest = 0;
  let wish: { activity: DayActivity; listening: boolean } = {
    activity,
    listening: false,
  };

  const goal = (): Action => {
    if (wish.listening) {
      return 'listen';
    }
    if (requested) {
      return requested;
    }
    return ACTIONS[wish.activity] === 'standing' && rest > 0
      ? 'walk'
      : wish.activity;
  };

  const enter = (next: DayClip, startFrame: number, blend = false) => {
    from = blend ? { clip, frame } : null;
    blended = 0;
    clip = next;
    frame = startFrame;
  };

  const finish = (extra: number) => {
    if (clip === requested) {
      requested = null;
    }
    if (ACTIONS[clip as Action] === 'standing') {
      rest = REST_FRAMES;
    }
    const next = nextDayClip(DAY_CLIPS[clip].endsIn, goal());
    // Taking the headphones off ends a little away from the seated pose.
    if (next === 'headphones_on') {
      enter(next, BLEND_FRAMES + extra, true);
    } else {
      enter(next, extra, clip === 'headphones_off');
    }
  };

  const step = (frames: number) => {
    const before = frame;
    frame += frames;
    rest = Math.max(0, rest - frames);
    if (from) {
      from.frame = Math.min(DAY_CLIPS[from.clip].frames, from.frame + frames);
      blended += frames;
      if (blended >= BLEND_FRAMES) {
        from = null;
      }
    }

    const length = DAY_CLIPS[clip].frames;
    const towards = goal();
    if ((clip === 'walk' || clip === 'listen') && towards !== clip) {
      const boundary = (Math.floor(before / STEP_FRAMES) + 1) * STEP_FRAMES;
      if (frame >= boundary) {
        enter(
          clip === 'walk' ? 'stop' : 'headphones_off',
          frame - boundary,
          boundary < length,
        );
      }
      return;
    }
    if (
      clip === 'sleep' &&
      towards !== clip &&
      before < WAKE_FRAME &&
      frame >= WAKE_FRAME
    ) {
      enter('wake_up', frame - WAKE_FRAME, true);
      return;
    }
    if (frame >= length) {
      finish(frame - length);
    }
  };

  const pace = () => {
    if (isAction(clip)) {
      return 1;
    }
    if (requested === 'cuddle' && !wish.listening) {
      return HURRIED;
    }
    return wish.listening && !MUSIC_SCENE.has(clip) ? HURRIED : 1;
  };

  return {
    advance(elapsedSeconds, nextWish) {
      wish = nextWish;
      if (wish.listening) {
        requested = null;
      }
      // Short steps: a slow device must not jump over a boundary or a blend.
      let left = elapsedSeconds * DAY_FPS * pace();
      for (; left > 0; left -= STEP_FRAMES / 8) {
        step(Math.min(STEP_FRAMES / 8, left));
      }
    },
    request(next) {
      requested = next;
    },
    pose() {
      return {
        clip,
        seconds: frame / DAY_FPS,
        from: from && { clip: from.clip, seconds: from.frame / DAY_FPS },
        weight: from ? smooth(blended / BLEND_FRAMES) : 1,
        size: 1 - (1 - SMALL_SIZE) * smallAmount(clip, frame),
      };
    },
  };
}
