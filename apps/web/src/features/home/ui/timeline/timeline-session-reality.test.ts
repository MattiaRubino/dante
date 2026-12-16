import { Temporal } from '@dante/time';
import { act, cleanup, renderHook } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { useTimelineSessionLists } from './use-timeline-session-lists';

import { createTimelineTimeMapper } from './model/timeline-density';
import { computeTimelineEventLayouts } from './model/timeline-layout';
import type {
  TimelineEvent,
  TimelineGroup,
  TimelineTimeMapper,
} from './model/timeline-types';
import { applyTimelineSessionReality } from './timeline-session-reality';
import {
  timelineCardPlannedIntervalLabel,
  type TimelineRenderedDay,
} from './timeline-day-stream';
import {
  buildTimelineDayProjectionDays,
  buildTimelineRenderedWeek,
  buildTimelineSessionSourceDays,
} from './timeline-viewport-runtime';

const groups: readonly TimelineGroup[] = [
  { id: 'area', label: 'Salute', tone: 'health' },
];
const zoom = 1;
const expanded = new Set<string>();
function activity(
  id: string,
  startMinute: number,
  endMinute: number,
): TimelineEvent {
  return {
    id,
    title: 'Allenamento',
    groupId: 'area',
    startMinute,
    endMinute,
    canonicalBasis: {
      kind: 'scheduled-activity',
      activityRef: 'activity-one',
      scheduleRef: id,
      placementMaterialStateRef: `state-${id}`,
      placement: {
        kind: 'absolute',
        startsAt: Temporal.Instant.from('2026-10-10T18:00:00Z'),
        endsAt: Temporal.Instant.from('2026-10-10T19:00:00Z'),
      },
    },
  };
}
function day(...events: TimelineEvent[]): TimelineRenderedDay {
  const mapper: TimelineTimeMapper = createTimelineTimeMapper(events, zoom);
  return {
    date: Temporal.PlainDate.from('2026-10-10'),
    dateKey: '2026-10-10',
    events,
    mapper,
    layouts: computeTimelineEventLayouts(events, groups, mapper),
    height: mapper.height,
    offsetTop: 0,
  };
}
const ended = {
  activity_ref: 'activity-one',
  session_ref: 's1',
  planned_schedule_ref: null,
  started_at: '2026-10-10T17:45:00Z',
  ended_at: '2026-10-10T18:30:00Z',
  pause_ranges: [
    {
      started_at: '2026-10-10T18:00:00Z',
      ended_at: '2026-10-10T18:05:00Z',
    },
  ],
} as const;

describe('one-card Activity actual Session projection', () => {
  it('keeps the planned interval label correct across midnight, locale and date changes', () => {
    expect(
      timelineCardPlannedIntervalLabel('2026-12-31', 1425, 1455, 'it'),
    ).toBe('23:45 (31 Dic) – 00:15 (1 Gen)');
    expect(
      timelineCardPlannedIntervalLabel('2027-01-01', 15, 60, 'en-GB'),
    ).toBe('00:15 – 01:00 (1 Jan)');
  });

  it('keeps one factual card across the repeated hour', () => {
    const planned = activity('autumn-slot', 150, 180);
    const fallDay = {
      ...day(planned),
      date: Temporal.PlainDate.from('2026-10-25'),
      dateKey: '2026-10-25',
    };
    const [projected] = applyTimelineSessionReality(
      [fallDay],
      [
        {
          ...ended,
          started_at: '2026-10-25T00:50:00Z',
          ended_at: '2026-10-25T01:10:00Z',
          pause_ranges: [],
        },
      ],
      'Europe/Rome',
      '2026-10-25T01:11:00Z',
      Date.parse('2026-10-25T01:11:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.events).toHaveLength(1);
    expect(projected?.events[0]?.id).toBe('autumn-slot');
    expect(projected?.events[0]?.startMinute).toBe(150);
    expect(
      timelineCardPlannedIntervalLabel(
        projected?.layouts[0]?.plannedDateKey ?? projected!.dateKey,
        projected?.layouts[0]?.event.startMinute ?? 0,
        projected?.layouts[0]?.event.endMinute ?? 0,
        'it',
      ),
    ).toBe('02:30 – 03:00 (25 Ott)');
    expect(projected?.layouts[0]?.top).toBeCloseTo(
      projected?.mapper.map(170) ?? 0,
      3,
    );
    expect(projected?.layouts[0]?.sessionReality).toMatchObject({
      startedAt: '2026-10-25T00:50:00.000Z',
      endedAt: '2026-10-25T01:10:00.000Z',
      actualLabel: '02:50–02:10',
    });
  });

  it('keeps a Session stopped after a few seconds above the exact now marker', () => {
    const planned = activity('short-session', 20 * 60 + 2, 20 * 60 + 32);
    const [projected] = applyTimelineSessionReality(
      [day(planned)],
      [
        {
          ...ended,
          started_at: '2026-10-10T19:31:20Z',
          ended_at: '2026-10-10T19:31:25Z',
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T19:31:30Z',
      Date.parse('2026-10-10T19:31:30Z'),
      groups,
      zoom,
      expanded,
    );
    const card = projected?.layouts[0];
    expect(card?.sessionReality?.state).toBe('ended');
    // Main Stop after five seconds must keep the title, planned/actual
    // timestamps and both Session/Objective badges readable on one card.
    expect(card?.height).toBeGreaterThanOrEqual(168);
    expect(card?.top).toBeCloseTo(
      projected?.mapper.map(19 * 60 + 31 + 20 / 60) ?? 0,
      3,
    );
    expect((card?.top ?? 0) + (card?.height ?? 0)).toBeLessThanOrEqual(
      (projected?.mapper.map(19 * 60 + 31 + 30 / 60) ?? 0) + 0.001,
    );
    // Five seconds must be mapped continuously between their actual second
    // coordinates. Stretching the entire minute would create a huge day,
    // while a discontinuity at Stop would misrepresent the midpoint.
    const start = 19 * 60 + 31 + 20 / 60;
    const stop = 19 * 60 + 31 + 25 / 60;
    const middle = (start + stop) / 2;
    const mapper = projected?.mapper;
    expect(mapper).toBeDefined();
    if (!mapper) return;
    expect(mapper.map(middle)).toBeCloseTo(
      (mapper.map(start) + mapper.map(stop)) / 2,
      3,
    );
    expect(mapper.inv(mapper.map(middle))).toBeCloseTo(middle, 3);
    expect(mapper.map(19 * 60 + 32) - mapper.map(19 * 60 + 31)).toBeLessThan(
      220,
    );
  });

  it('moves immediately on Play without resizing during Play or Pause', () => {
    const planned = activity('minute-aligned', 600, 630);
    const current = day(planned);
    const visual = {
      ...ended,
      started_at: '2026-10-10T09:08:50Z',
      ended_at: null,
      pause_ranges: [],
    };
    const [projected] = applyTimelineSessionReality(
      [current],
      [visual],
      'UTC',
      '2026-10-10T09:09:10Z',
      Date.parse('2026-10-10T09:09:10Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.layouts[0]?.top).toBeCloseTo(
      projected?.mapper.map(548 + 50 / 60) ?? 0,
      3,
    );
    expect(projected?.layouts[0]?.height).toBe(current.layouts[0]?.height);
    expect(projected?.layouts[0]?.sessionReality?.actualLabel).toBe(
      '09:08–ora',
    );
  });
  it('reassigns lanes from real painted positions and fits stopped time on the ruler', () => {
    const planned = activity('early-execution', 600, 630);
    const neighbor: TimelineEvent = {
      id: 'other',
      title: 'Vicino',
      groupId: 'area',
      startMinute: 600,
      endMinute: 630,
    };
    const early = {
      ...ended,
      started_at: '2026-10-10T09:49:00Z',
      ended_at: '2026-10-10T09:51:00Z',
      pause_ranges: [],
    };
    const current = day(planned, neighbor);
    const [projected] = applyTimelineSessionReality(
      [current],
      [early],
      'UTC',
      '2026-10-10T10:00:00Z',
      Date.parse('2026-10-10T10:00:00Z'),
      groups,
      zoom,
      expanded,
    );
    const [actual, adjacent] = projected?.layouts ?? [];
    expect(actual?.top).toBeCloseTo(projected?.mapper.map(589) ?? 0, 3);
    expect(actual?.height).toBeGreaterThanOrEqual(70);
    expect((actual?.top ?? 0) + (actual?.height ?? 0)).toBeLessThanOrEqual(
      (projected?.mapper.map(591) ?? 0) + 0.001,
    );
    expect(actual?.event).toBe(planned);
    expect(adjacent?.top).toBeCloseTo(projected?.mapper.map(600) ?? 0, 3);
  });
  it('keeps live Session visual height collision-free after a real-time move', () => {
    const planned = activity('moving', 600, 610);
    const neighbor: TimelineEvent = {
      id: 'neighbor',
      title: 'Appuntamento vicino',
      groupId: 'area',
      startMinute: 575,
      endMinute: 585,
    };
    // Under a denser planned scale the visible Activity was taller than
    // the default short-event minimum. Play moves its top, not its height.
    const basis = day(planned, neighbor);
    const original = basis.layouts.find(
      (layout) => layout.event.id === planned.id,
    )!;
    const crowded: TimelineRenderedDay = {
      ...basis,
      layouts: basis.layouts.map((layout) =>
        layout.event.id === planned.id ? { ...layout, height: 240 } : layout,
      ),
    };
    const [projected] = applyTimelineSessionReality(
      [crowded],
      [
        {
          ...ended,
          started_at: '2026-10-10T09:30:00Z',
          ended_at: null,
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T09:32:00Z',
      Date.parse('2026-10-10T09:32:00Z'),
      groups,
      zoom,
      expanded,
    );
    const moving = projected?.layouts.find(
      (layout) => layout.event.id === planned.id,
    );
    const adjacent = projected?.layouts.find(
      (layout) => layout.event.id === neighbor.id,
    );
    expect(original.height).toBeLessThan(240);
    expect(moving?.height).toBe(240);
    expect((moving?.top ?? 0) + (moving?.height ?? 0)).toBeGreaterThan(
      adjacent?.top ?? Infinity,
    );
    expect(moving?.compactLane).not.toBe(adjacent?.compactLane);
    expect(moving?.groupLane).not.toBe(adjacent?.groupLane);
    expect(
      (projected?.mapper.map(610) ?? 0) - (projected?.mapper.map(600) ?? 0),
    ).toBeLessThan(basis.mapper.map(610) - basis.mapper.map(600));
  });

  it.each([360, 945])(
    'moves elastic ruler density from the planned %i minute to the live clock',
    (plannedMinute) => {
      const planned = activity('moving', plannedMinute, plannedMinute + 30);
      const before = day(planned);
      const [live] = applyTimelineSessionReality(
        [before],
        [
          {
            ...ended,
            started_at: '2026-10-10T09:23:00Z',
            ended_at: null,
            pause_ranges: [],
          },
        ],
        'UTC',
        '2026-10-10T09:24:00Z',
        Date.parse('2026-10-10T09:24:00Z'),
        groups,
        zoom,
        expanded,
      );
      const baseline = createTimelineTimeMapper([], zoom);
      const span = (mapper: TimelineTimeMapper, minute: number) =>
        mapper.map(minute + 30) - mapper.map(minute);
      expect(span(before.mapper, plannedMinute)).toBeGreaterThan(
        span(baseline, plannedMinute),
      );
      expect(span(live!.mapper, plannedMinute)).toBeCloseTo(
        span(baseline, plannedMinute),
        3,
      );
      expect(span(live!.mapper, 9 * 60 + 23)).toBeGreaterThan(
        span(baseline, 9 * 60 + 23),
      );
      expect(live?.layouts[0]?.top).toBeCloseTo(
        live?.mapper.map(9 * 60 + 23) ?? 0,
        3,
      );
      expect(live?.layouts[0]?.event.startMinute).toBe(plannedMinute);
      const [paused] = applyTimelineSessionReality(
        [before],
        [
          {
            ...ended,
            started_at: '2026-10-10T09:23:00Z',
            ended_at: null,
            pause_ranges: [
              { started_at: '2026-10-10T09:24:00Z', ended_at: null },
            ],
          },
        ],
        'UTC',
        '2026-10-10T09:30:00Z',
        Date.parse('2026-10-10T09:30:00Z'),
        groups,
        zoom,
        expanded,
      );
      expect(paused?.layouts[0]?.sessionReality?.state).toBe('paused');
      expect(paused?.mapper.map(9 * 60 + 23 + 30)).toBeCloseTo(
        live?.mapper.map(9 * 60 + 23 + 30) ?? 0,
        3,
      );
    },
  );

  it('remodulates one Activity card without changing canonical schedule or identity', () => {
    const planned = activity('interval1', 1080, 1140);
    const current = day(planned);
    const [projected] = applyTimelineSessionReality(
      [current],
      [ended],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    const layout = projected?.layouts[0];
    expect(projected?.events).toEqual(current.events);
    expect(layout?.event).toBe(planned);
    expect(layout?.top).toBeCloseTo(projected?.mapper.map(1065) ?? 0, 3);
    // The ended 45-minute execution is shorter than the 60-minute plan,
    // but both intervals hit the new 116px content floor. No longer demand
    // a strict height decrease that would make the card unreadable.
    expect(layout?.height).toBeGreaterThanOrEqual(116);
    expect(layout?.height).toBeLessThanOrEqual(
      (current.layouts[0]?.height ?? Infinity) + 0.001,
    );
    expect((layout?.top ?? 0) + (layout?.height ?? 0)).toBeLessThanOrEqual(
      (projected?.mapper.map(1110) ?? 0) + 0.001,
    );
    expect(layout?.event.startMinute).toBe(1080); // Schedule not rewritten
    expect(layout?.sessionReality?.state).toBe('ended');
    expect(layout?.sessionReality?.fill).toContain('rgba(234, 92, 18, .12)');
    expect(layout?.sessionReality?.fill).toContain('rgba(234, 92, 18');
  });

  it('does not convert the gap between multiple Activity intervals into occupied time', () => {
    const earlier = activity('interval1', 840, 900);
    const later = activity('interval2', 1020, 1080);
    const current = day(earlier, later);
    const [projected] = applyTimelineSessionReality(
      [current],
      [ended],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.layouts[0]?.top).toBeCloseTo(
      projected?.mapper.map(840) ?? 0,
      3,
    );
    expect(projected?.layouts[1]?.top).toBeCloseTo(
      projected?.mapper.map(1065) ?? 0,
      3,
    );
    expect(projected?.layouts[0]?.sessionReality).toBeUndefined();
    expect(projected?.layouts[1]?.sessionReality?.state).toBe('ended');
  });

  it('retires later cards of the same Activity after the main Session stops, preserving its factual card', () => {
    const first = activity('first', 1080, 1110);
    const second = activity('second', 1140, 1200);
    const unrelated = {
      ...activity('unrelated', 1140, 1200),
      canonicalBasis: {
        ...activity('unrelated', 1140, 1200).canonicalBasis!,
        activityRef: 'activity-two',
      },
    } as TimelineEvent;
    const [projected] = applyTimelineSessionReality(
      [day(first, second, unrelated)],
      [
        {
          ...ended,
          started_at: '2026-10-10T18:00:00Z',
          ended_at: '2026-10-10T18:20:00Z',
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.layouts.map((layout) => layout.event.id)).toContain(
      'first',
    );
    expect(projected?.layouts.map((layout) => layout.event.id)).not.toContain(
      'second',
    );
    expect(projected?.layouts.map((layout) => layout.event.id)).toContain(
      'unrelated',
    );
    expect(
      projected?.layouts.find((layout) => layout.event.id === 'first')
        ?.sessionReality?.state,
    ).toBe('ended');
    expect(first.startMinute).toBe(1080);
    expect(second.startMinute).toBe(1140);
  });

  it('does not paint a named Session as the Activity main Session', () => {
    const planned = activity('interval1', 1080, 1140);
    const current = day(planned);
    const child = {
      ...ended,
      session_ref: 'child-session',
      planned_schedule_ref: 'named-plan',
    };
    const [projected] = applyTimelineSessionReality(
      [current],
      [child],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.layouts[0]?.sessionReality).toBeUndefined();
    expect(projected?.mapper).toBe(current.mapper);
    expect(projected?.height).toBe(current.height);
  });

  it('projects an early main execution into its real day without moving the Schedule', () => {
    const plan = activity('tomorrow-plan', 600, 630);
    const yesterday = {
      ...day(),
      dateKey: '2026-10-09',
      date: Temporal.PlainDate.from('2026-10-09'),
    };
    const tomorrow = {
      ...day(plan),
      offsetTop: yesterday.height,
    };
    const [actualDay, plannedDay] = applyTimelineSessionReality(
      [yesterday, tomorrow],
      [
        {
          ...ended,
          started_at: '2026-10-09T09:00:00Z',
          ended_at: '2026-10-09T09:20:00Z',
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T12:00:00Z',
      Date.parse('2026-10-10T12:00:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(actualDay?.layouts).toHaveLength(1);
    expect(actualDay?.layouts[0]?.top).toBeCloseTo(
      actualDay?.mapper.map(540) ?? 0,
      3,
    );
    expect(actualDay?.layouts[0]?.plannedDateKey).toBe('2026-10-10');
    expect(actualDay?.layouts[0]?.event).toBe(plan);
    expect(plannedDay?.layouts).toHaveLength(0);
    expect(plan.startMinute).toBe(600);
  });

  it('keeps a running Activity visible in day view when its plan starts after midnight', () => {
    const selected = Temporal.PlainDate.from('2026-11-03');
    const plan = activity('tomorrow-plan', 15, 45);
    const unrelated = activity('unrelated', 60, 90);
    const visual = {
      ...ended,
      started_at: '2026-11-03T19:39:00Z',
      ended_at: null,
      pause_ranges: [],
    };
    const sourceDays = buildTimelineDayProjectionDays(
      selected,
      {
        eventsByDate: {
          '2026-11-03': [],
          '2026-11-04': [plan, unrelated],
        },
        groups,
        zoom,
        expandedEventIds: expanded,
      },
      [visual],
      'Europe/Rome',
    );
    const visible = applyTimelineSessionReality(
      sourceDays,
      [visual],
      'Europe/Rome',
      '2026-11-03T19:43:00Z',
      Date.parse('2026-11-03T19:43:00Z'),
      groups,
      zoom,
      expanded,
    ).filter((day) => day.dateKey === selected.toString());

    expect(visible).toHaveLength(1);
    expect(visible[0]?.layouts).toHaveLength(1);
    expect(visible[0]?.layouts[0]?.event).toBe(plan);
    expect(visible[0]?.layouts[0]?.plannedDateKey).toBe('2026-11-04');
    expect(
      timelineCardPlannedIntervalLabel(
        visible[0]!.layouts[0]!.plannedDateKey!,
        plan.startMinute,
        plan.endMinute,
        'it',
      ),
    ).toBe('00:15 – 00:45 (4 Nov)');
    expect(visible[0]?.layouts[0]?.sessionReality?.state).toBe('running');
    expect(visible[0]?.layouts[0]?.top).toBeCloseTo(
      visible[0]?.mapper.map(20 * 60 + 39) ?? 0,
      3,
    );
  });

  it('scans unrelated plans at most once across main Sessions and skips empty source lookups', () => {
    let reads = 0;
    const plan = activity('offscreen', 15, 45);
    const unrelated = {
      ...plan,
      get canonicalBasis() {
        reads++;
        return plan.canonicalBasis!;
      },
    };
    const inputs = {
      eventsByDate: { '2026-10-11': [unrelated] },
      groups,
      zoom,
      expandedEventIds: expanded,
    };
    const visuals = Array.from({ length: 50 }, (_, i) => ({
      ...ended,
      activity_ref: `unrelated-${i}`,
      session_ref: `session-${i}`,
    }));
    const days = buildTimelineDayProjectionDays(
      day().date,
      inputs,
      [
        ...visuals,
        { ...ended, planned_schedule_ref: 'offscreen' },
        { ...ended, started_at: 'invalid' },
      ],
      'UTC',
    );
    expect(days.map((d) => d.dateKey)).toEqual(['2026-10-10']);
    expect(reads).toBeLessThanOrEqual(2);
    reads = 0;
    expect(buildTimelineSessionSourceDays(days, inputs, [], 'UTC')).toEqual([]);
    expect(reads).toBe(0);
  });

  it('does not leave the planned card in day view after execution moved to yesterday', () => {
    const selected = Temporal.PlainDate.from('2026-10-11');
    const plan = activity('tomorrow-plan', 15, 45);
    const visual = {
      ...ended,
      started_at: '2026-10-10T20:39:00Z',
      ended_at: null,
      pause_ranges: [],
    };
    const sourceDays = buildTimelineDayProjectionDays(
      selected,
      {
        eventsByDate: { '2026-10-11': [plan] },
        groups,
        zoom,
        expandedEventIds: expanded,
      },
      [visual],
      'UTC',
    );
    const visible = applyTimelineSessionReality(
      sourceDays,
      [visual],
      'UTC',
      '2026-10-10T20:43:00Z',
      Date.parse('2026-10-10T20:43:00Z'),
      groups,
      zoom,
      expanded,
    ).filter((day) => day.dateKey === selected.toString());
    expect(visible).toHaveLength(1);
    expect(visible[0]?.layouts).toHaveLength(0);
  });

  it('does not paint a second recurring instance card on its planned day after Stop two days early', () => {
    const first = {
      ...day(),
      dateKey: '2026-11-03',
      date: Temporal.PlainDate.from('2026-11-03'),
    };
    const planned = activity('recurring-instance', 15, 45);
    const future = {
      ...day(planned),
      dateKey: '2026-11-05',
      date: Temporal.PlainDate.from('2026-11-05'),
      offsetTop: first.height,
    };
    const visual = {
      ...ended,
      started_at: '2026-11-03T19:39:00Z',
      ended_at: '2026-11-03T19:47:00Z',
      pause_ranges: [],
    };
    const [actual, futureDay] = applyTimelineSessionReality(
      [first, future],
      [visual],
      'Europe/Rome',
      '2026-11-03T19:48:00Z',
      Date.parse('2026-11-03T19:48:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(actual?.layouts.map((layout) => layout.event.id)).toEqual([
      planned.id,
    ]);
    expect(actual?.layouts[0]?.sessionReality?.state).toBe('ended');
    expect(futureDay?.layouts).toHaveLength(0);
  });

  it('removes the planned card when a running Session starts outside the rendered window', () => {
    const planned = activity('future-instance', 15, 45);
    const future = {
      ...day(planned),
      dateKey: '2026-11-06',
      date: Temporal.PlainDate.from('2026-11-06'),
    };
    const [visible] = applyTimelineSessionReality(
      [future],
      [
        {
          ...ended,
          started_at: '2026-11-03T21:18:00Z',
          ended_at: null,
          pause_ranges: [],
        },
      ],
      'Europe/Rome',
      '2026-11-03T21:19:00Z',
      Date.parse('2026-11-03T21:19:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(visible?.layouts).toHaveLength(0);
  });

  it('paints the actual card at now when its planned source is outside the rendered window', () => {
    const planned = activity('future-instance', 15, 45);
    const inputs = {
      eventsByDate: { '2026-11-03': [], '2026-11-06': [planned] },
      groups,
      zoom,
      expandedEventIds: expanded,
    };
    const actual = buildTimelineDayProjectionDays(
      Temporal.PlainDate.from('2026-11-03'),
      inputs,
      [],
      'Europe/Rome',
    )[0]!;
    const visual = {
      ...ended,
      started_at: '2026-11-03T21:18:00Z',
      ended_at: null,
      pause_ranges: [],
    };
    const sourceDays = buildTimelineSessionSourceDays(
      [actual],
      inputs,
      [visual],
      'Europe/Rome',
    );
    expect(sourceDays.map((source) => source.dateKey)).toEqual(['2026-11-06']);
    const [visible] = applyTimelineSessionReality(
      [actual],
      [visual],
      'Europe/Rome',
      '2026-11-03T21:19:00Z',
      Date.parse('2026-11-03T21:19:00Z'),
      groups,
      zoom,
      expanded,
      new Map(),
      sourceDays,
    );
    expect(visible?.layouts).toHaveLength(1);
    expect(visible?.layouts[0]?.event).toBe(planned);
    expect(visible?.layouts[0]?.plannedDateKey).toBe('2026-11-06');
    expect(visible?.layouts[0]?.sessionReality?.state).toBe('running');
  });

  it('aligns every week column after a short cross-day Stop', () => {
    const plan = activity('week-plan', 600, 630);
    const week = buildTimelineRenderedWeek(
      Temporal.PlainDate.from('2026-10-10'),
      {
        eventsByDate: { '2026-10-10': [plan] },
        groups,
        zoom,
        expandedEventIds: expanded,
      },
    );
    const projected = applyTimelineSessionReality(
      week,
      [
        {
          ...ended,
          started_at: '2026-10-09T09:00:00Z',
          ended_at: '2026-10-09T09:01:00Z',
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T12:00:00Z',
      Date.parse('2026-10-10T12:00:00Z'),
      groups,
      zoom,
      expanded,
    );
    const actual = projected.find((day) => day.dateKey === '2026-10-09');
    const planned = projected.find((day) => day.dateKey === '2026-10-10');
    const relocated = actual?.layouts.find(
      (layout) => layout.event.id === plan.id,
    );
    expect(relocated?.plannedDateKey).toBe('2026-10-10');
    expect(planned?.layouts).toHaveLength(0);
    expect(projected.every((day) => day.mapper === actual?.mapper)).toBe(true);
    expect(projected.every((day) => day.offsetTop === 0)).toBe(true);
    expect(
      (relocated?.top ?? 0) + (relocated?.height ?? 0),
    ).toBeLessThanOrEqual((actual?.mapper.map(541) ?? 0) + 0.001);
  });

  it('shares the relocated live density across week columns', () => {
    const plan = activity('week-plan', 6 * 60, 6 * 60 + 30);
    const week = buildTimelineRenderedWeek(
      Temporal.PlainDate.from('2026-10-10'),
      {
        eventsByDate: { '2026-10-10': [plan] },
        groups,
        zoom,
        expandedEventIds: expanded,
      },
    );
    const projected = applyTimelineSessionReality(
      week,
      [
        {
          ...ended,
          started_at: '2026-10-10T09:23:00Z',
          ended_at: null,
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T09:24:00Z',
      Date.parse('2026-10-10T09:24:00Z'),
      groups,
      zoom,
      expanded,
    );
    const liveDay = projected.find((day) => day.dateKey === '2026-10-10');
    const emptyWeek = createTimelineTimeMapper([], zoom);
    expect(projected.every((day) => day.mapper === liveDay?.mapper)).toBe(true);
    expect(projected.every((day) => day.offsetTop === 0)).toBe(true);
    expect(
      (liveDay?.mapper.map(6 * 60 + 30) ?? 0) -
        (liveDay?.mapper.map(6 * 60) ?? 0),
    ).toBeCloseTo(emptyWeek.map(6 * 60 + 30) - emptyWeek.map(6 * 60), 3);
  });

  it('uses main timing over simultaneous internal execution without adding time twice', () => {
    const planned = activity('interval1', 1080, 1140);
    const child = {
      ...ended,
      session_ref: 's2',
      planned_schedule_ref: 'child-plan',
      started_at: '2026-10-10T18:00:00Z',
      ended_at: '2026-10-10T18:20:00Z',
      pause_ranges: [],
    };
    const current = day(planned);
    const [projected] = applyTimelineSessionReality(
      [current],
      [ended, child],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    const [mainOnly] = applyTimelineSessionReality(
      [current],
      [ended],
      'UTC',
      '2026-10-10T18:30:00Z',
      Date.parse('2026-10-10T18:30:00Z'),
      groups,
      zoom,
      expanded,
    );
    // A named internal Session never increases the outer card duration,
    // changes its true start/end or double-counts the execution.
    expect(projected?.layouts[0]?.top).toBeCloseTo(
      mainOnly?.layouts[0]?.top ?? 0,
      3,
    );
    expect(projected?.layouts[0]?.height).toBeCloseTo(
      mainOnly?.layouts[0]?.height ?? 0,
      3,
    );
    expect(projected?.layouts[0]?.sessionReality?.actualLabel).toBe(
      mainOnly?.layouts[0]?.sessionReality?.actualLabel,
    );
    expect(projected?.layouts[0]?.height).toBeGreaterThanOrEqual(116);
  });

  it('does not stretch a one-minute reality or shift later day offsets', () => {
    const short = activity('short', 600, 630);
    const later: TimelineEvent = {
      id: 'later',
      title: 'Dopo',
      groupId: 'area',
      startMinute: 631,
      endMinute: 660,
    };
    const first = day(short, later);
    const second = {
      ...day(activity('tomorrow', 800, 860)),
      dateKey: '2026-10-11',
      date: Temporal.PlainDate.from('2026-10-11'),
      offsetTop: first.height,
    };
    const [projected, next] = applyTimelineSessionReality(
      [first, second],
      [
        {
          ...ended,
          started_at: '2026-10-10T10:00:00Z',
          ended_at: '2026-10-10T10:01:00Z',
          pause_ranges: [],
        },
      ],
      'UTC',
      '2026-10-10T10:02:00Z',
      Date.parse('2026-10-10T10:02:00Z'),
      groups,
      zoom,
      expanded,
    );
    expect(projected?.layouts[0]?.height).toBeGreaterThanOrEqual(70);
    expect(projected?.layouts[0]?.event.startMinute).toBe(600);
    expect(projected?.layouts[0]?.sessionReality?.actualLabel).toBe(
      '10:00–10:01',
    );
    expect(
      (projected?.layouts[0]?.top ?? 0) + (projected?.layouts[0]?.height ?? 0),
    ).toBeLessThanOrEqual((projected?.mapper.map(601) ?? 0) + 0.001);
    expect(projected?.layouts[1]?.top).toBeCloseTo(
      projected?.mapper.map(631) ?? 0,
      3,
    );
    expect(next?.offsetTop).toBe(projected?.height);
  });

  it('reprojects an active Session without ending it or changing its factual start instant', () => {
    const visual = {
      ...ended,
      started_at: '2026-10-10T09:08:50Z',
      ended_at: null,
      pause_ranges: [],
    };
    const clockAt = Date.parse('2026-10-10T09:30:00Z');
    const [rome] = applyTimelineSessionReality(
      [day(activity('same-activity', 11 * 60, 11 * 60 + 30))],
      [visual],
      'Europe/Rome',
      '2026-10-10T09:30:00Z',
      clockAt,
      groups,
      zoom,
      expanded,
    );
    const [tokyo] = applyTimelineSessionReality(
      [day(activity('same-activity', 18 * 60, 18 * 60 + 30))],
      [visual],
      'Asia/Tokyo',
      '2026-10-10T09:30:00Z',
      clockAt,
      groups,
      zoom,
      expanded,
    );
    const first = rome?.layouts[0]?.sessionReality;
    const second = tokyo?.layouts[0]?.sessionReality;
    expect(first).toMatchObject({
      state: 'running',
      startedAt: '2026-10-10T09:08:50.000Z',
      endedAt: null,
      actualLabel: '11:08–ora',
    });
    expect(second).toMatchObject({
      state: 'running',
      startedAt: '2026-10-10T09:08:50.000Z',
      endedAt: null,
      actualLabel: '18:08–ora',
    });
    expect(second?.sessionRefs).toEqual(first?.sessionRefs);
    expect(visual.started_at).toBe('2026-10-10T09:08:50Z');
    expect(visual.ended_at).toBeNull();
  });
});

describe('Session lists for timed and all-day projections', () => {
  const snapshot = {
    kind: 'window',
    startDate: '2026-10-10',
    endDateExclusive: '2026-10-12',
    effectiveZoneId: 'Europe/Rome',
    items: [],
  } as const;

  function notify(detail?: string) {
    window.dispatchEvent(
      detail
        ? new CustomEvent('dante:session-changed', { detail })
        : new Event('dante:session-changed'),
    );
  }

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('keeps 100 stable subjects through recoloring and targets one live change, retaining broad and window refreshes', async () => {
    const fetcher = vi.fn<typeof fetch>(() =>
      Promise.resolve(Response.json([])),
    );
    vi.stubGlobal('fetch', fetcher);
    const refs = Array.from({ length: 100 }, (_, i) =>
      String(i).padStart(3, '0'),
    );
    const { result, rerender } = renderHook(
      (props) => useTimelineSessionLists(props.refs, props.snapshot),
      { initialProps: { refs, snapshot } },
    );
    await act(async () => {});
    expect(result.current.size).toBe(100);
    expect(fetcher).toHaveBeenCalledTimes(5);
    const groups = fetcher.mock.calls.map(([url]) => {
      const request = new URL(
        url instanceof Request ? url.url : url,
        'https://example.test',
      );
      expect(request.pathname).toBe('/api/v1/temporal/subject-session-lists');
      return request.searchParams.getAll('subject_ref');
    });
    expect(groups.map((group) => group.length)).toEqual([24, 24, 24, 24, 4]);
    expect(groups.flat()).toEqual(refs);
    const other = result.current.get('002');
    rerender({ refs: [...refs], snapshot });
    await act(async () => {
      notify('offscreen');
      await Promise.resolve();
    });
    expect(fetcher).toHaveBeenCalledTimes(5);
    await act(async () => {
      notify('001');
      await Promise.resolve();
    });
    expect(fetcher).toHaveBeenCalledTimes(6);
    expect(fetcher.mock.calls.at(-1)?.[0]).toBe(
      '/api/v1/temporal/activities/001/sessions',
    );
    expect(result.current.get('002')).toBe(other);
    await act(async () => {
      notify();
      await Promise.resolve();
    });
    expect(fetcher).toHaveBeenCalledTimes(11);
    rerender({ refs, snapshot: { ...snapshot } });
    await act(async () => {});
    expect(fetcher).toHaveBeenCalledTimes(16);
  });

  it('lets a newer result win while a slow sibling is pending and isolates a failed refresh', async () => {
    let finish!: (value: Response) => void;
    const fetcher = vi
      .fn<typeof fetch>(() => Promise.resolve(Response.json([])))
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            finish = resolve;
          }),
      );
    vi.stubGlobal('fetch', fetcher);
    const { result } = renderHook(() =>
      useTimelineSessionLists(['a', 'b'], snapshot),
    );
    await act(async () => {});
    await act(async () => {
      notify('a');
      await Promise.resolve();
    });
    const first = result.current.get('a');
    expect(first).toEqual([]);
    // The targeted refresh retires A without cancelling B's shared transport.
    expect(fetcher.mock.calls[0]?.[1]?.signal?.aborted).toBe(false);
    expect(fetcher.mock.calls[1]?.[0]).toBe(
      '/api/v1/temporal/activities/a/sessions',
    );
    await act(async () => {
      finish(Response.json([]));
      await Promise.resolve();
    });
    expect(result.current.get('a')).toBe(first);
    expect(result.current.has('b')).toBe(true);
    fetcher.mockRejectedValueOnce(new Error('offline'));
    await act(async () => {
      notify('a');
      await Promise.resolve();
    });
    expect([...result.current.keys()]).toEqual(['b']);
    await act(async () => {
      notify('a');
      await Promise.resolve();
    });
    expect(result.current.size).toBe(2);
  });

  it('isolates a vanished subject and never retries a refused identity or retired batch', async () => {
    const fetcher = vi
      .fn<typeof fetch>(() => Promise.resolve(Response.json([])))
      .mockResolvedValueOnce(Response.json({}, { status: 404 }))
      .mockResolvedValueOnce(Response.json({}, { status: 404 }));
    vi.stubGlobal('fetch', fetcher);
    const { result, unmount } = renderHook(() =>
      useTimelineSessionLists(['a', 'b'], snapshot),
    );
    await act(async () => {});
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect([...result.current.keys()]).toEqual(['b']);
    fetcher.mockResolvedValueOnce(Response.json({}, { status: 401 }));
    await act(async () => {
      notify();
      await Promise.resolve();
    });
    expect(fetcher).toHaveBeenCalledTimes(4);
    expect(result.current.size).toBe(0);
    fetcher.mockResolvedValueOnce(Response.json({}, { status: 404 }));
    notify();
    unmount();
    await act(async () => {});
    expect(fetcher.mock.calls.at(-1)?.[1]?.signal?.aborted).toBe(true);
    expect(fetcher).toHaveBeenCalledTimes(5);
  });

  it('retires old reads on empty coverage, return and unmount even when transport ignores abort', async () => {
    let fail!: (reason: Error) => void;
    const fetcher = vi
      .fn<typeof fetch>(() => Promise.resolve(Response.json([])))
      .mockImplementationOnce(
        () =>
          new Promise((_, reject) => {
            fail = reject;
          }),
      );
    vi.stubGlobal('fetch', fetcher);
    const { result, rerender, unmount } = renderHook(
      (refs) => useTimelineSessionLists(refs, snapshot),
      { initialProps: ['a'] },
    );
    await act(async () => {});
    rerender([]);
    expect(fetcher.mock.calls[0]?.[1]?.signal?.aborted).toBe(true);
    rerender(['a']);
    await act(async () => {});
    expect(result.current.size).toBe(1);
    await act(async () => {
      fail(new Error('late'));
      await Promise.resolve();
    });
    expect(result.current.size).toBe(1);
    rerender([]);
    expect(result.current.size).toBe(0);
    rerender(['a']);
    expect(result.current.size).toBe(0);
    await act(async () => {});
    notify('a');
    unmount();
    expect(fetcher.mock.calls.at(-1)?.[1]?.signal?.aborted).toBe(true);
    notify('a');
    expect(fetcher).toHaveBeenCalledTimes(4);
  });
});
