import { timelineEventReadableHeight } from './timeline-density';
import { TIMELINE_POLICY } from './timeline-policy';
import type {
  TimelineEvent,
  TimelineEventId,
  TimelineEventLayout,
  TimelineGroup,
  TimelineOverlapSlot,
  TimelineTimeMapper,
} from './timeline-types';

function groupOrderIndex(groups: readonly TimelineGroup[]) {
  const ranks = new Map<string, number>();
  groups.forEach(({ id }, index) => {
    if (!ranks.has(id)) ranks.set(id, index);
  });
  return (id: string) => ranks.get(id) ?? groups.length;
}

function timelineEventsOverlap(
  left: TimelineEvent,
  right: TimelineEvent,
): boolean {
  return (
    left.startMinute < right.endMinute && right.startMinute < left.endMinute
  );
}

export function computeTimelineOverlapLayout(
  events: readonly TimelineEvent[],
  groups: readonly TimelineGroup[] = [],
): ReadonlyMap<TimelineEventId, TimelineOverlapSlot> {
  const rank = groupOrderIndex(groups);
  const chronological = [...events].sort((left, right) => {
    return (
      left.startMinute - right.startMinute ||
      left.endMinute - right.endMinute ||
      rank(left.groupId) - rank(right.groupId) ||
      left.id.localeCompare(right.id)
    );
  });

  const clusters: TimelineEvent[][] = [];
  let current: { events: TimelineEvent[]; endMinute: number } | undefined;

  for (const event of chronological) {
    if (!current || event.startMinute >= current.endMinute) {
      current = { events: [event], endMinute: event.endMinute };
      clusters.push(current.events);
      continue;
    }

    current.events.push(event);
    current.endMinute = Math.max(current.endMinute, event.endMinute);
  }

  const result = new Map<TimelineEventId, TimelineOverlapSlot>();
  for (const cluster of clusters) {
    /*
     * Compact mode is not a rigid grouped grid, but overlapping cards still
     * need a truthful left-to-right relationship with the visible group row.
     * Assigning lanes only by event start time made reordered group chips and
     * their cards drift apart. Within each temporal collision cluster we keep
     * the minimum number of practical lanes while guaranteeing this invariant:
     * when two cards overlap, a card from an earlier visible group can never be
     * placed to the right of a card from a later visible group.
     */
    const semanticOrder = [...cluster].sort((left, right) => {
      return (
        rank(left.groupId) - rank(right.groupId) ||
        left.startMinute - right.startMinute ||
        left.endMinute - right.endMinute ||
        left.id.localeCompare(right.id)
      );
    });
    const laneByEvent = new Map<TimelineEventId, number>();
    const assigned: { event: TimelineEvent; rank: number; lane: number }[] = [];
    // Stamp occupied lanes for this card during the same overlap scan that
    // finds its group boundary. No per-lane rescan or clearing between cards.
    const occupiedBy: number[] = [];
    let maxLane = 0;

    for (const event of semanticOrder) {
      const eventGroupIndex = rank(event.groupId);
      const stamp = assigned.length + 1;
      let lane = 0;

      for (const previous of assigned) {
        if (!timelineEventsOverlap(previous.event, event)) continue;
        occupiedBy[previous.lane] = stamp;
        if (previous.rank < eventGroupIndex) {
          lane = Math.max(lane, previous.lane + 1);
        }
      }

      while (occupiedBy[lane] === stamp) lane += 1;

      laneByEvent.set(event.id, lane);
      assigned.push({ event, rank: eventGroupIndex, lane });
      maxLane = Math.max(maxLane, lane);
    }

    const laneCount = Math.max(1, maxLane + 1);
    for (const event of cluster) {
      result.set(event.id, {
        lane: laneByEvent.get(event.id) ?? 0,
        laneCount,
      });
    }
  }

  return result;
}

export function computeTimelineEventLayouts(
  events: readonly TimelineEvent[],
  groups: readonly TimelineGroup[],
  mapper: TimelineTimeMapper,
): readonly TimelineEventLayout[] {
  // Collision lanes are assigned to the rectangles that will actually be
  // painted. A short event can occupy more pixels than its clock duration.
  const painted = events.map((event) => {
    const top = mapper.map(event.startMinute);
    return {
      ...event,
      startMinute: top,
      endMinute:
        top +
        Math.max(
          mapper.map(event.endMinute) - top,
          timelineEventReadableHeight(event),
        ),
    };
  });
  const compactLayout = computeTimelineOverlapLayout(painted, groups);
  const groupLayouts = new Map<
    TimelineEventId,
    Readonly<{ groupIndex: number; groupLane: number; groupLaneCount: number }>
  >();

  groups.forEach((group, groupIndex) => {
    const groupEvents = painted.filter((event) => event.groupId === group.id);
    const overlap = computeTimelineOverlapLayout(groupEvents, groups);
    for (const event of groupEvents) {
      const slot = overlap.get(event.id) ?? { lane: 0, laneCount: 1 };
      groupLayouts.set(event.id, {
        groupIndex,
        groupLane: slot.lane,
        groupLaneCount: slot.laneCount,
      });
    }
  });

  const layoutPolicy = TIMELINE_POLICY.layout;

  return events.map((event) => {
    const compact = compactLayout.get(event.id) ?? { lane: 0, laneCount: 1 };
    const group = groupLayouts.get(event.id) ?? {
      groupIndex: 0,
      groupLane: 0,
      groupLaneCount: 1,
    };
    const top = mapper.map(event.startMinute);
    const naturalHeight = mapper.map(event.endMinute) - top;
    const height = Math.max(naturalHeight, timelineEventReadableHeight(event));

    let compactLeftPercent: number = layoutPolicy.compactLeftInsetPercent;
    let compactWidthPercent = 0;
    if (compact.laneCount > 1) {
      /*
       * Overlap lanes are a compact collision cluster, not full-width calendar
       * columns. Keep a target lane width until concurrency genuinely needs
       * more horizontal room; this prevents a two-card overlap from throwing
       * the second card halfway across a wide desktop timeline.
       */
      const clusterRegionPercent = Math.min(
        layoutPolicy.compactLaneRegionPercent,
        compact.laneCount * layoutPolicy.compactTargetLaneWidthPercent,
      );
      const laneSpan = clusterRegionPercent / compact.laneCount;
      compactLeftPercent += compact.lane * laneSpan;
      compactWidthPercent = Math.max(
        0,
        laneSpan - layoutPolicy.compactMultiLaneGapPercent,
      );
      compactWidthPercent = Math.min(
        compactWidthPercent,
        layoutPolicy.compactMaxRightPercent - compactLeftPercent,
      );
    }

    compactLeftPercent = Math.max(
      layoutPolicy.compactLeftInsetPercent,
      Math.min(layoutPolicy.compactMaxLeftPercent, compactLeftPercent),
    );

    return {
      event,
      top,
      height,
      compactLane: compact.lane,
      compactLaneCount: compact.laneCount,
      compactLeftPercent,
      compactWidthPercent,
      ...group,
    };
  });
}
