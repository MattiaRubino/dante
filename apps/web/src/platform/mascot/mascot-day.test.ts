import { describe, expect, it } from 'vitest';

import {
  createDaySequence,
  DAY_CLIPS,
  DAY_FPS,
  type DayActivity,
  type DayClip,
  type DaySequence,
} from './mascot-day';

const FRAME = 1 / DAY_FPS;
const ACTIVITIES: readonly DayActivity[] = [
  'walk',
  'stretch',
  'pounce',
  'look_around',
  'play',
  'watch_moon',
  'wash',
  'sleep',
];

function play(
  sequence: DaySequence,
  activity: DayActivity,
  seconds: number,
  listening = false,
): DayClip[] {
  const seen: DayClip[] = [sequence.pose().clip];
  for (let time = 0; time < seconds; time += FRAME) {
    sequence.advance(FRAME, { activity, listening });
    const { clip } = sequence.pose();
    if (seen.at(-1) !== clip) {
      seen.push(clip);
    }
  }
  return seen;
}

describe("Dante's day", () => {
  it('walks for as long as the hour says so', () => {
    expect(play(createDaySequence('walk'), 'walk', 30)).toEqual(['walk']);
  });

  it('greets once when the app is opened, then goes on with the hour', () => {
    const seen = play(createDaySequence('walk', 'greet'), 'walk', 60);
    expect(seen).toEqual([
      'walk',
      'stop',
      'turn_to_viewer',
      'greet',
      'turn_to_side',
      'start_walking',
      'walk',
    ]);
  });

  it('is already asleep or seated when the page is opened again', () => {
    expect(createDaySequence('sleep').pose().clip).toBe('sleep');
    expect(createDaySequence('wash').pose().clip).toBe('wash');
    expect(createDaySequence('pounce').pose().clip).toBe('walk');
  });

  it('sits down and curls up before sleeping, and wakes before walking', () => {
    const sequence = createDaySequence('walk');
    expect(play(sequence, 'sleep', 30)).toEqual([
      'walk',
      'stop',
      'sit_sideways',
      'lie_down',
      'sleep',
    ]);
    expect(play(sequence, 'walk', 30)).toEqual([
      'sleep',
      'wake_up',
      'stand_up_sideways',
      'start_walking_seated',
      'walk',
    ]);
  });

  it.each(['stretch', 'pounce'] as const)(
    'walks between one %s and the next',
    (activity) => {
      const seen = play(createDaySequence(activity), activity, 60);
      expect(seen.slice(0, 7)).toEqual([
        'walk',
        'stop',
        activity,
        'start_walking_stretched',
        'walk',
        'stop',
        activity,
      ]);
    },
  );

  it.each(ACTIVITIES)(
    'plays the approved music scene during %s',
    (activity) => {
      const sequence = createDaySequence(activity);
      play(sequence, activity, 25);
      const on = play(sequence, activity, 60, true);
      expect(on.slice(-5)).toEqual([
        'stop',
        'turn_to_viewer',
        'sit_facing',
        'headphones_on',
        'listen',
      ]);
      const off = play(sequence, activity, 90);
      expect(off.slice(0, 4)).toEqual([
        'listen',
        'headphones_off',
        'stand_up_facing',
        'turn_to_side',
      ]);
      expect(off).toContain(activity);
    },
  );

  it('takes the headphones off even when the button is pressed early', () => {
    const sequence = createDaySequence('walk');
    play(sequence, 'walk', 10.5, true);
    expect(sequence.pose().clip).toBe('headphones_on');
    const seen = play(sequence, 'walk', 40);
    expect(seen.slice(0, 2)).toEqual(['headphones_on', 'headphones_off']);
    expect(seen.at(-1)).toBe('walk');
  });

  it.each(ACTIVITIES)('is petted once per request during %s', (activity) => {
    const sequence = createDaySequence(activity);
    play(sequence, activity, 25);
    sequence.request('cuddle');
    const seen = play(sequence, activity, 90);
    expect(seen.filter((clip) => clip === 'cuddle')).toHaveLength(1);
    expect(seen.lastIndexOf(activity)).toBeGreaterThan(seen.indexOf('cuddle'));
  });

  it('does not interrupt the music to be petted', () => {
    const sequence = createDaySequence('walk');
    play(sequence, 'walk', 25, true);
    sequence.request('cuddle');
    expect(play(sequence, 'walk', 20, true)).toEqual(['listen']);
    expect(play(sequence, 'walk', 40)).not.toContain('cuddle');
  });

  it('never leaves a clip, cuts between two or jumps in size', () => {
    // A fixed pseudo-random run over every hour, request and frame length.
    let seed = 7;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const sequence = createDaySequence('sleep');
    let activity: DayActivity = 'sleep';
    let listening = false;
    let last = sequence.pose();
    const met = new Set<DayClip>();
    for (let index = 0; index < 40_000; index += 1) {
      if (random() < 0.004) {
        activity =
          ACTIVITIES[Math.floor(random() * ACTIVITIES.length)] ?? 'walk';
      }
      if (random() < 0.002) {
        listening = !listening;
      }
      if (random() < 0.002) {
        sequence.request(random() < 0.5 ? 'cuddle' : 'greet');
      }
      sequence.advance(0.02 + random() * 0.08, { activity, listening });
      const pose = sequence.pose();
      met.add(pose.clip);
      expect(pose.seconds).toBeGreaterThanOrEqual(0);
      expect(pose.seconds).toBeLessThanOrEqual(
        DAY_CLIPS[pose.clip].frames / DAY_FPS + 1e-9,
      );
      expect(pose.weight).toBeGreaterThanOrEqual(0);
      expect(pose.weight).toBeLessThanOrEqual(1);
      expect(Math.abs(pose.size - last.size)).toBeLessThan(0.04);
      if (pose.clip !== last.clip && !pose.from) {
        // Without a blend the previous clip must have reached its end.
        const left = DAY_CLIPS[last.clip].frames / DAY_FPS - last.seconds;
        expect(left).toBeLessThan(0.1 * 1.8 + 1e-9);
      }
      last = pose;
    }
    expect([...met].sort()).toEqual(Object.keys(DAY_CLIPS).sort());
  });
});
