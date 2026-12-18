import { describe, expect, it } from 'vitest';

import { createTimelineTimeMapper } from './timeline-density';
import {
  TIMELINE_GROUPS,
  TIMELINE_PROTOTYPE_EVENTS,
} from './timeline-fixtures';
import {
  computeTimelineEventLayouts,
  computeTimelineOverlapLayout,
} from './timeline-layout';
import { TIMELINE_POLICY } from './timeline-policy';
import type { TimelineEvent, TimelineGroup } from './timeline-types';

const events = TIMELINE_PROTOTYPE_EVENTS['2026-08-04'] ?? [];

describe('timeline layout engine', () => {
  it('reuses a touching lane within a dense cluster while respecting group boundaries', () => {
    const card = (
      id: string,
      groupId: string,
      startMinute: number,
      endMinute: number,
    ): TimelineEvent => ({ id, title: id, groupId, startMinute, endMinute });
    const dense = Array.from({ length: 150 }, (_, i) =>
      card('a' + String(i).padStart(3, '0'), 'focus', 30, 60),
    );
    const cards = [
      ...dense,
      card('bridge', 'focus', 45, 80),
      card('next', 'focus', 60, 90),
      card('later', 'personal', 50, 70),
      card('unknown', 'other', 65, 75),
      card('separate', 'other', 90, 100),
    ];
    const groups: TimelineGroup[] = [
      { id: 'focus', label: 'Focus', tone: 'focus' },
      { id: 'personal', label: 'Personal', tone: 'personal' },
    ];
    const slots = computeTimelineOverlapLayout(cards, groups);
    expect([
      ...computeTimelineOverlapLayout([...cards].reverse(), groups),
    ]).toEqual([...slots]);
    expect([...slots.values()].map(({ lane }) => lane)).toEqual([
      ...dense.map((_, i) => i),
      150,
      151,
      0,
      152,
      0,
    ]);
    expect(slots.get('next')?.laneCount).toBe(153);
    expect(slots.get('separate')?.laneCount).toBe(1);
  });

  it('assigns separate lanes to overlapping events and reuses lanes afterwards', () => {
    const overlap = computeTimelineOverlapLayout(events, TIMELINE_GROUPS);
    const study = overlap.get('7');
    const concept = overlap.get('8');
    const reminder = overlap.get('12');

    expect(study?.laneCount).toBeGreaterThanOrEqual(3);
    expect(concept?.laneCount).toBe(study?.laneCount);
    expect(reminder?.laneCount).toBe(study?.laneCount);
    expect(new Set([study?.lane, concept?.lane, reminder?.lane]).size).toBe(3);
  });

  it('keeps overlapping compact lanes in the same left-to-right order as reordered groups', () => {
    const overlapping: readonly TimelineEvent[] = [
      {
        id: 'focus-card',
        startMinute: 14 * 60,
        endMinute: 15 * 60 + 10,
        title: 'Focus',
        groupId: 'focus',
      },
      {
        id: 'creative-card',
        startMinute: 14 * 60 + 5,
        endMinute: 15 * 60 + 15,
        title: 'Creative',
        groupId: 'creativita',
      },
      {
        id: 'personal-card',
        startMinute: 14 * 60 + 10,
        endMinute: 15 * 60 + 20,
        title: 'Personal',
        groupId: 'personale',
      },
    ];
    const groups: readonly TimelineGroup[] = [
      { id: 'focus', label: 'Focus', tone: 'focus' },
      { id: 'personale', label: 'Personale', tone: 'personal' },
      { id: 'creativita', label: 'Creatività', tone: 'creative' },
    ];

    const first = computeTimelineOverlapLayout(overlapping, groups);
    expect(first.get('focus-card')?.lane).toBeLessThan(
      first.get('personal-card')?.lane ?? -1,
    );
    expect(first.get('personal-card')?.lane).toBeLessThan(
      first.get('creative-card')?.lane ?? -1,
    );

    const reordered = computeTimelineOverlapLayout(overlapping, [
      groups[2]!,
      groups[1]!,
      groups[0]!,
    ]);
    expect(reordered.get('creative-card')?.lane).toBeLessThan(
      reordered.get('personal-card')?.lane ?? -1,
    );
    expect(reordered.get('personal-card')?.lane).toBeLessThan(
      reordered.get('focus-card')?.lane ?? -1,
    );
  });

  it('leaves isolated width to the rendered-content runtime and keeps one compact axis', () => {
    const mapper = createTimelineTimeMapper(events, 1);
    const layouts = computeTimelineEventLayouts(
      events,
      TIMELINE_GROUPS,
      mapper,
    );
    const isolated = layouts.filter((layout) => layout.compactLaneCount === 1);

    expect(isolated.length).toBeGreaterThan(2);
    expect(
      new Set(isolated.map((layout) => layout.compactLeftPercent)).size,
    ).toBe(1);
    expect(isolated.every((layout) => layout.compactWidthPercent === 0)).toBe(
      true,
    );
  });

  it('packs small overlap clusters instead of spreading them across the whole timeline', () => {
    const mapper = createTimelineTimeMapper(events, 1);
    const layouts = computeTimelineEventLayouts(
      events,
      TIMELINE_GROUPS,
      mapper,
    );
    const cluster = layouts
      .filter((layout) => ['7', '8', '12'].includes(layout.event.id))
      .sort((left, right) => left.compactLane - right.compactLane);
    const first = cluster[0];
    const last = cluster.at(-1);

    expect(cluster).toHaveLength(3);
    expect(first).toBeDefined();
    expect(last).toBeDefined();
    if (!first || !last) {
      return;
    }

    const spread = last.compactLeftPercent - first.compactLeftPercent;
    expect(spread).toBeCloseTo(
      TIMELINE_POLICY.layout.compactTargetLaneWidthPercent * 2,
      6,
    );
    // Compact percentages are only the semantic lane hints now. The real
    // width is fixed in pixels and the track scrolls when those lanes need
    // more space; the legacy half-region cap would reject valid clusters.
    expect(last.compactLeftPercent).toBeGreaterThan(first.compactLeftPercent);
    expect(
      last.compactLeftPercent + last.compactWidthPercent,
    ).toBeLessThanOrEqual(TIMELINE_POLICY.layout.compactMaxRightPercent);
  });

  it('keeps overlap lane widths explicit because collisions constrain geometry', () => {
    const mapper = createTimelineTimeMapper(events, 1);
    const layouts = computeTimelineEventLayouts(
      events,
      TIMELINE_GROUPS,
      mapper,
    );
    const overlapping = layouts.filter((layout) => layout.compactLaneCount > 1);

    expect(overlapping.length).toBeGreaterThan(0);
    expect(overlapping.every((layout) => layout.compactWidthPercent > 0)).toBe(
      true,
    );
  });

  it.each([0.5, 1, 2])('separates painted short cards at zoom %s', (scale) => {
    const short: readonly TimelineEvent[] = [
      {
        id: 'early',
        title: 'Early',
        groupId: 'focus',
        startMinute: 589,
        endMinute: 591,
      },
      {
        id: 'planned',
        title: 'Planned',
        groupId: 'focus',
        startMinute: 600,
        endMinute: 630,
      },
      {
        id: 'later',
        title: 'Later',
        groupId: 'focus',
        startMinute: 620,
        endMinute: 622,
      },
    ];
    const group: readonly TimelineGroup[] = [
      { id: 'focus', label: 'Focus', tone: 'focus' },
    ];
    const layouts = computeTimelineEventLayouts(short, group, {
      height: 1440 * scale,
      pxPerMinute: scale,
      map: (minute) => minute * scale,
      inv: (pixel) => pixel / scale,
    });
    for (const left of layouts) {
      for (const right of layouts) {
        if (
          left === right ||
          left.top >= right.top + right.height ||
          right.top >= left.top + left.height
        )
          continue;
        expect(left.compactLane).not.toBe(right.compactLane);
        expect(left.groupLane).not.toBe(right.groupLane);
      }
    }
  });

  it('creates deterministic compact and grouped geometry from the semantic model', () => {
    const mapper = createTimelineTimeMapper(events, 1);
    const first = computeTimelineEventLayouts(events, TIMELINE_GROUPS, mapper);
    const second = computeTimelineEventLayouts(events, TIMELINE_GROUPS, mapper);

    expect(first).toEqual(second);
    expect(first).toHaveLength(events.length);

    for (const layout of first) {
      expect(layout.top).toBeGreaterThanOrEqual(0);
      expect(layout.height).toBeGreaterThan(0);
      expect(layout.compactLeftPercent).toBeGreaterThanOrEqual(0);
      expect(layout.compactWidthPercent).toBeGreaterThanOrEqual(0);
      expect(layout.groupIndex).toBeGreaterThanOrEqual(0);
      expect(layout.groupIndex).toBeLessThan(TIMELINE_GROUPS.length);
    }
  });
});
