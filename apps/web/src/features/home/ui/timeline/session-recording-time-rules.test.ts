import { describe, expect, it } from 'vitest';

import {
  nextFactualInterval,
  normalizeSessionBoundary,
  SESSION_MINUTE_MS,
  sessionBounds,
  sessionSlot,
} from './session-recording-time-rules';

const m = SESSION_MINUTE_MS;

describe('Session recording temporal rules', () => {
  it('always creates a non-overlapping factual interval with a one-minute pause', () => {
    expect(nextFactualInterval({ previousEnd: 60 * m, now: 95 * m })).toEqual({
      start: 61 * m,
      end: 91 * m,
    });
  });

  it('does not invent a duplicate when the previous end is already near now', () => {
    expect(
      nextFactualInterval({ previousEnd: 94 * m, now: 95 * m }),
    ).toBeNull();
    expect(
      nextFactualInterval({ previousEnd: 95 * m, now: 95 * m }),
    ).toBeNull();
  });

  it('obeys parent maximum for a new named Session interval', () => {
    expect(
      nextFactualInterval({
        previousEnd: 12 * m,
        now: 100 * m,
        parentEnd: 16 * m,
      }),
    ).toEqual({ start: 13 * m, end: 16 * m });
    expect(
      nextFactualInterval({
        previousEnd: 15 * m,
        now: 100 * m,
        parentEnd: 16 * m,
      }),
    ).toBeNull();
  });

  it('normalizes only the changed start, using the previous end and current end', () => {
    const bounds = sessionBounds({
      boundary: 'start',
      current: { start: 15 * m, end: 27 * m },
      previous: { start: 0, end: 20 * m },
      now: 100 * m,
    });
    expect(bounds).toEqual({ min: 21 * m, max: 26 * m });
    expect(normalizeSessionBoundary(11 * m, bounds)).toBe(21 * m);
    expect(normalizeSessionBoundary(25 * m, bounds)).toBe(25 * m);
  });

  it('normalizes end against the next start even when edited bottom-to-top', () => {
    const bounds = sessionBounds({
      boundary: 'end',
      current: { start: 10 * m, end: 25 * m },
      next: { start: 20 * m, end: 29 * m },
      now: 100 * m,
    });
    expect(bounds).toEqual({ min: 11 * m, max: 19 * m });
    expect(normalizeSessionBoundary(25 * m, bounds)).toBe(19 * m);
  });

  it('caps a child to the main parent without affecting another child', () => {
    const bounds = sessionBounds({
      boundary: 'end',
      current: { start: 10 * m, end: 28 * m },
      parent: { start: 8 * m, end: 20 * m },
      now: 50 * m,
    });
    expect(normalizeSessionBoundary(28 * m, bounds)).toBe(20 * m);
  });

  it('reports no feasible value when a field has no minute of space', () => {
    expect(
      sessionBounds({
        boundary: 'start',
        current: { start: 10 * m, end: 11 * m },
        previous: { start: 1 * m, end: 10 * m },
        now: 20 * m,
      }),
    ).toBeNull();
  });

  it('keeps an absolute end cap even when the previous interval leaves no valid slot', () => {
    expect(
      sessionSlot({ previous: { start: 10 * m, end: 13 * m }, now: 14 * m }),
    ).toEqual({ min: 14 * m, max: 14 * m });
    expect(
      sessionSlot({ previous: { start: 10 * m, end: 13 * m }, now: 25 * m }),
    ).toEqual({ min: 14 * m, max: 25 * m });
  });

  it('creates only the available minute without modifying the previous interval', () => {
    expect(nextFactualInterval({ previousEnd: 10 * m, now: 12 * m })).toEqual({
      start: 11 * m,
      end: 12 * m,
    });
    expect(
      nextFactualInterval({ previousEnd: 10 * m, now: 11 * m }),
    ).toBeNull();
  });

  it.each([
    { now: 90 * m + 59_999, parentEnd: 100 * m, expected: 90 * m },
    { now: 100 * m, parentEnd: 89 * m, expected: 89 * m },
    { now: 90 * m, parentEnd: 90 * m, expected: 90 * m },
  ])(
    'uses the earliest absolute parent/now cap: $expected',
    ({ now, parentEnd, expected }) => {
      const previousEnd = 60 * m;
      const proposed = nextFactualInterval({ previousEnd, now, parentEnd });
      expect(proposed).toEqual({ start: 61 * m, end: expected });
      expect(previousEnd).toBe(60 * m);
    },
  );

  it('finds the only valid minute between neighbours and parent without mutating source spans', () => {
    const previous = Object.freeze({ start: 10 * m, end: 20 * m });
    const next = Object.freeze({ start: 23 * m, end: 30 * m });
    const parent = Object.freeze({ start: 15 * m, end: 25 * m });
    const current = Object.freeze({ start: 21 * m, end: 22 * m });
    expect(
      sessionBounds({
        boundary: 'start',
        current,
        previous,
        next,
        parent,
        now: 100 * m,
      }),
    ).toEqual({ min: 21 * m, max: 21 * m });
    expect(
      sessionBounds({
        boundary: 'end',
        current,
        previous,
        next,
        parent,
        now: 100 * m,
      }),
    ).toEqual({ min: 22 * m, max: 22 * m });
    expect([previous.end, next.start, parent.end, current.end]).toEqual([
      20 * m,
      23 * m,
      25 * m,
      22 * m,
    ]);
  });

  it('supports midnight rollover using absolute bounds without rewriting the previous day', () => {
    const previousEnd = Date.parse('2026-12-11T23:59:00Z');
    const now = Date.parse('2026-12-12T00:02:45Z');
    expect(nextFactualInterval({ previousEnd, now })).toEqual({
      start: Date.parse('2026-12-12T00:00:00Z'),
      end: Date.parse('2026-12-12T00:02:00Z'),
    });
  });

  it.each([Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY])(
    'does not turn a non-finite typed boundary %s into a valid clock',
    (value) => {
      expect(
        normalizeSessionBoundary(value, { min: 1 * m, max: 10 * m }),
      ).toBeNull();
    },
  );
});
