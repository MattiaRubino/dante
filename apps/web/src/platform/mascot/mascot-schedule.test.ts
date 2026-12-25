import { describe, expect, it } from 'vitest';

import { DAY_SCHEDULE, dayActivityAt } from './mascot-schedule';

const at = (hour: number, minute = 0) => dayActivityAt(hour * 60 + minute);

describe("Dante's day", () => {
  it('follows the approved hours, each one from its first minute', () => {
    expect([
      at(0),
      at(6, 30),
      at(7, 30),
      at(10),
      at(11, 30),
      at(13),
      at(14),
      at(16),
      at(17),
      at(18, 30),
      at(19, 30),
      at(21),
      at(22, 30),
    ]).toEqual([
      'sleep',
      'stretch',
      'walk',
      'look_around',
      'walk',
      'wash',
      'walk',
      'pounce',
      'play',
      'walk',
      'watch_moon',
      'walk',
      'sleep',
    ]);
  });

  it('keeps doing the same thing until the minute before the next hour', () => {
    expect(at(6, 29)).toBe('sleep');
    expect(at(7, 29)).toBe('stretch');
    expect(at(17, 59)).toBe('play');
    expect(at(22, 29)).toBe('walk');
    expect(at(23, 59)).toBe('sleep');
  });

  it('changes only at the listed hours over the whole day', () => {
    const activities = Array.from({ length: 1440 }, (_, m) => dayActivityAt(m));
    const changes = activities.filter(
      (a, m) => m > 0 && a !== activities[m - 1],
    );
    expect(changes).toHaveLength(DAY_SCHEDULE.length - 1);
  });
});
