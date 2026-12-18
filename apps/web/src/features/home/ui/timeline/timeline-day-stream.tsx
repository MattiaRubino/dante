import { Temporal, type PlainDate } from '@dante/time';
import {
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent as ReactPointerEvent,
  type RefObject,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import { useTranslation } from 'react-i18next';

import { formatDateWithCapitalizedMonth } from '../../../../platform/format-localized-date';

import { ActivitySessionCardControls } from '../../../temporal/activity-session-card-controls';
import {
  ActivityCardReadsContext,
  createActivityCardReads,
} from '../../../temporal/activity-card-reads';
import { TemporalKindMarker } from '../../../temporal-create/ui/temporal-kind-marker';
import { ActivityPlannedSessionsCardDetail } from '../../../temporal/activity-planned-sessions-card-detail';
import { timelineSecondaryRulerTick } from '../../../temporal/timeline-view-zone';
import { timelineCardIdentity } from './model/timeline-card-identity';
import {
  TIMELINE_MINUTES_PER_DAY,
  TIMELINE_POLICY,
  timelineCardTitlePreview,
  timelineDragSnapMinutes,
  timelineStableCardWidth,
} from './model/timeline-policy';
import { timelineRulerLabels } from './model/timeline-density';
import { findTimelineEvent, type TimelineState } from './model/timeline-state';
import {
  addTimelineDays,
  formatTimelineMinute,
  parseTimelineDate,
  timelineDateKey,
} from './model/timeline-temporal';
import type {
  TimelineEvent,
  TimelineEventLayout,
  TimelineAllDayItem,
  TimelineGroup,
  TimelineTimeMapper,
} from './model/timeline-types';
import { TimelineAllDayLane } from './timeline-all-day-layer';
import { useTimelineCardDetails } from './timeline-card-details';
import { LEGACY_UNASSIGNED_GROUP } from './timeline-organization';

export type TimelineRenderedDay = Readonly<{
  date: PlainDate;
  dateKey: string;
  events: readonly TimelineEvent[];
  mapper: TimelineTimeMapper;
  layouts: readonly TimelineEventLayout[];
  offsetTop: number;
  height: number;
}>;

type TimelineEventMove = Readonly<{
  fromDateKey: string;
  toDateKey: string;
  eventId: string;
  startMinute: number;
  undoGroup?: 'keyboard-nudge';
}>;

type TimelineDayStreamProps = Readonly<{
  days: readonly TimelineRenderedDay[];
  view?: 'timeline' | 'day' | 'week';
  /** View-only comparison rulers. The original drag and Session geometry is unchanged. */
  primaryZoneId?: string;
  secondaryZoneIds?: readonly string[];
  today: PlainDate;
  nowMinute: number;
  state: TimelineState;
  expanded: boolean;
  gridRef: RefObject<HTMLDivElement | null>;
  onScroll: (scrollTop: number, scrollLeft: number) => void;
  onZoomAt: (clientY: number, factor: number) => void;
  onFocusEvent: (eventId: string) => void;
  onToggleSubitems: (eventId: string) => void;
  onOpenEventDetail: (event: TimelineEvent, opener: HTMLElement) => void;
  onOpenDateLaneDetail?: (
    item: TimelineAllDayItem,
    opener: HTMLElement,
    point?: Readonly<{ clientX: number; clientY: number }>,
  ) => void;
  expandedDateLaneKeys?: ReadonlySet<string>;
  onExpandedDateLaneChange?: (dateKey: string, expanded: boolean) => void;
  onOpenSubitemDetail: (
    event: TimelineEvent,
    subitem: string,
    opener: HTMLElement,
  ) => void;
  onMoveEvent: (move: TimelineEventMove) => void;
  onMoveFeedback: (message: string) => void;
  onCardContentHeight?: (eventId: string, height: number) => void;
  /** Freeze the parent ruler, scroll anchoring and day recycling during drag. */
  onDragActiveChange?: (active: boolean) => void;
}>;

type DragRuntime = {
  card: HTMLElement;
  event: TimelineEvent;
  fromDateKey: string;
  pointerId: number;
  startX: number;
  startY: number;
  clientX: number;
  clientY: number;
  anchorX: number;
  anchorY: number;
  overlay: HTMLElement | null;
  rulerMarker: HTMLElement | null;
  dragging: boolean;
  lastAutoFrame: number;
};

type DragPreview = Readonly<{
  day: TimelineRenderedDay;
  startMinute: number;
  viewportTop: number;
}>;

type TemporalScrubberRuntime = {
  pointerId: number;
  offsetPx: number;
  travelPx: number;
  lastFrame: number;
};

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

function groupForEvent(
  event: TimelineEvent,
  groups: readonly TimelineGroup[],
): TimelineGroup | undefined {
  return groups.find((group) => group.id === event.groupId);
}

function eventOrganizationKey(event: TimelineEvent): string | null {
  const basis = event.canonicalBasis;
  if (!basis) return null;
  if (basis.kind === 'scheduled-activity') {
    return `activity:${basis.activityRef}`;
  }
  if (basis.kind === 'scheduled-event') {
    return `event:${basis.eventRef}`;
  }
  return `${basis.sourceKind}:${basis.sourceNativeRef}`;
}

export function timelineCardPlannedIntervalLabel(
  dateKey: string,
  startMinute: number,
  endMinute: number,
  locale: string,
): string {
  const day = Temporal.PlainDate.from(dateKey);
  const formatter = new Intl.DateTimeFormat(locale, {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  });
  const endpoint = (minute: number) => {
    const rounded = Math.round(minute);
    const endpointDay = day.add({
      days: Math.floor(rounded / TIMELINE_MINUTES_PER_DAY),
    });
    const clock = rounded % TIMELINE_MINUTES_PER_DAY;
    const date = new Date(
      Date.UTC(endpointDay.year, endpointDay.month - 1, endpointDay.day, 12),
    );
    return {
      date: formatDateWithCapitalizedMonth(formatter, date),
      clock: formatTimelineMinute(clock),
      dayKey: endpointDay.toString(),
    };
  };
  const start = endpoint(startMinute);
  const end = endpoint(endMinute);
  return start.dayKey === end.dayKey
    ? `${start.clock} – ${end.clock} (${start.date})`
    : `${start.clock} (${start.date}) – ${end.clock} (${end.date})`;
}

function TimelineEventCard({
  dateKey,
  layout,
  groups,
  focusedEvent,
  expandedSubitems,
  filtered,
  onFocusEvent,
  onToggleSubitems,
  onOpenEventDetail,
  onOpenSubitemDetail,
  onPointerPress,
  onKeyboardMove,
  suppressClickRef,
  openActivityRefs,
  onCardContentHeight,
}: Readonly<{
  dateKey: string;
  layout: TimelineEventLayout;
  groups: readonly TimelineGroup[];
  focusedEvent: TimelineEvent | null;
  expandedSubitems: boolean;
  filtered: boolean;
  onFocusEvent: (eventId: string) => void;
  onToggleSubitems: (eventId: string) => void;
  onOpenEventDetail: (event: TimelineEvent, opener: HTMLElement) => void;
  onOpenSubitemDetail: (
    event: TimelineEvent,
    subitem: string,
    opener: HTMLElement,
  ) => void;
  onPointerPress: (
    pointerEvent: ReactPointerEvent<HTMLElement>,
    dateKey: string,
    event: TimelineEvent,
  ) => void;
  onKeyboardMove: (
    event: TimelineEvent,
    dateKey: string,
    direction: 'earlier' | 'later' | 'previous-day' | 'next-day',
  ) => void;
  suppressClickRef: RefObject<string | null>;
  openActivityRefs: ReadonlySet<string>;
  onCardContentHeight?: (eventId: string, height: number) => void;
}>) {
  const { t, i18n } = useTranslation('common');
  const event = layout.event;
  const [mainNotPerformed, setMainNotPerformed] = useState(false);
  const details = useTimelineCardDetails(event);
  const cardRef = useRef<HTMLElement>(null);

  useLayoutEffect(() => {
    if (!onCardContentHeight) return;
    const card = cardRef.current;
    const top = card?.querySelector<HTMLElement>('.timeline-event-card__top');
    const indicators = card?.querySelector<HTMLElement>(
      '.timeline-event-card__indicators',
    );
    if (!top || !indicators) return;
    const measure = () => {
      // The drag zone is elastic; only the real copy and footer need a floor.
      const contentHeight = Math.ceil(
        top.getBoundingClientRect().height +
          indicators.getBoundingClientRect().height +
          8,
      );
      if (contentHeight > 0) onCardContentHeight(event.id, contentHeight);
    };
    measure();
    if (typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(measure);
    observer.observe(top);
    observer.observe(indicators);
    return () => observer.disconnect();
  }, [event.id, onCardContentHeight, details]);
  const plannedDateKey = layout.plannedDateKey ?? dateKey;
  const group = groupForEvent(event, groups);
  const tone = event.appearanceTone ?? group?.tone ?? 'personal';
  const organizationKey = eventOrganizationKey(event);
  const itemColorCode =
    event.appearanceColorCode ??
    (organizationKey === null
      ? undefined
      : group?.itemColorCodes?.[organizationKey]) ??
    group?.colorCode;
  const areaRef = details?.lifeAreaRef;
  const groupLabel =
    details !== null
      ? areaRef === null
        ? null
        : (groups.find((entry) => entry.id === areaRef)?.label ?? null)
      : event.groupId === LEGACY_UNASSIGNED_GROUP
        ? null
        : (group?.label ?? null);
  const cardMeta = [groupLabel, event.canonicalBasis ? null : event.meta]
    .filter(Boolean)
    .join(' · ');
  const agendaCount = details?.agendaCount ?? event.subitems?.length ?? 0;
  const isFocused = focusedEvent?.id === event.id;
  const isGroupmate =
    focusedEvent !== null &&
    !isFocused &&
    focusedEvent.groupId === event.groupId;
  const isDim = focusedEvent !== null && !isFocused && !isGroupmate;
  const inlineActionsEnabled = focusedEvent === null || isFocused;
  const sessionActivityRef =
    event.canonicalBasis?.kind === 'scheduled-activity'
      ? event.canonicalBasis.activityRef
      : null;

  const identity = timelineCardIdentity(event.canonicalBasis);
  const isActivity = identity.kind === 'activity';
  const recurringInstance = identity.recurringInstance;
  const locale = i18n.resolvedLanguage ?? i18n.language ?? 'it';
  const english = locale.toLowerCase().startsWith('en');
  const kindLabel = isActivity
    ? english
      ? 'Activity'
      : 'Attività'
    : english
      ? 'Event'
      : 'Evento';
  const recurringLabel = english ? 'Recurring instance' : 'Istanza ricorrente';
  const plannedIntervalLabel = useMemo(
    () =>
      timelineCardPlannedIntervalLabel(
        plannedDateKey,
        event.startMinute,
        event.endMinute,
        locale,
      ),
    [plannedDateKey, event.startMinute, event.endMinute, locale],
  );
  const siblingSessionOpen =
    sessionActivityRef !== null &&
    layout.sessionReality === undefined &&
    openActivityRefs.has(sessionActivityRef);
  // The immutable title/category determines card width. Running Session state,
  // planned/actual time, move and overlap cluster may only change position.
  const stableWidth = timelineStableCardWidth(event.title, isActivity);
  const titlePreview = timelineCardTitlePreview(event.title);

  if (filtered) {
    return null;
  }

  const style: CSSProperties & { '--timeline-group-color'?: string } = {
    top: layout.top,
    height: layout.height,
    // Usable even before the layout effect runs: never render 0%-wide cards.
    left:
      layout.compactLane *
      (TIMELINE_POLICY.layout.cardMaximumWidthPx +
        TIMELINE_POLICY.layout.cardLaneGapPx),
    width: stableWidth,
    ...(itemColorCode ? { '--timeline-group-color': itemColorCode } : {}),
  };

  const keyboardMove = (keyboardEvent: KeyboardEvent<HTMLElement>) => {
    if (!keyboardEvent.altKey) {
      if (
        keyboardEvent.currentTarget === keyboardEvent.target &&
        (keyboardEvent.key === 'Enter' || keyboardEvent.key === ' ')
      ) {
        keyboardEvent.preventDefault();
        onFocusEvent(event.id);
      }
      return;
    }

    const directions: Partial<
      Record<string, 'earlier' | 'later' | 'previous-day' | 'next-day'>
    > = {
      ArrowUp: 'earlier',
      ArrowDown: 'later',
      ArrowLeft: 'previous-day',
      ArrowRight: 'next-day',
    };
    const direction = directions[keyboardEvent.key];
    if (!direction) {
      return;
    }
    keyboardEvent.preventDefault();
    onKeyboardMove(event, plannedDateKey, direction);
  };

  return (
    <article
      ref={cardRef}
      className={`timeline-event-card${isActivity ? ' timeline-event-card--activity' : ' timeline-event-card--event'}${sessionActivityRef ? ' timeline-event-card--has-session-controls' : ''}${expandedSubitems ? ' is-expanded' : ''}${isFocused ? ' is-focused' : ''}${isGroupmate ? ' is-groupmate' : ''}${isDim ? ' is-dim' : ''}`}
      data-timeline-event={event.id}
      data-timeline-tone={tone}
      data-compact-left={layout.compactLeftPercent}
      data-compact-width={layout.compactWidthPercent}
      data-compact-lane={layout.compactLane}
      data-compact-lanes={layout.compactLaneCount}
      data-stable-width={stableWidth}
      data-group-index={layout.groupIndex}
      data-group-lane={layout.groupLane}
      data-group-lanes={layout.groupLaneCount}
      data-session-reality={layout.sessionReality?.state}
      data-timeline-kind={isActivity ? 'activity' : 'event'}
      data-recurring-instance={recurringInstance ? 'true' : 'false'}
      data-planned-date={plannedDateKey}
      style={style}
      draggable={false}
      tabIndex={0}
      aria-label={`${kindLabel}${recurringInstance ? `, ${recurringLabel}` : ''}: ${event.title}, ${layout.sessionReality ? `${english ? 'actual' : 'reale'} ${layout.sessionReality.actualLabel}, ${english ? 'planned' : 'previsto'} ` : ''}${plannedIntervalLabel}`}
      aria-keyshortcuts="Alt+ArrowUp Alt+ArrowDown Alt+ArrowLeft Alt+ArrowRight"
      onDragStart={(dragEvent) => dragEvent.preventDefault()}
      onKeyDown={keyboardMove}
      onPointerDown={(pointerEvent) =>
        onPointerPress(pointerEvent, plannedDateKey, event)
      }
      onClick={(clickEvent) => {
        if ((clickEvent.target as Element).closest('button')) {
          return;
        }
        if (suppressClickRef.current === event.id) {
          suppressClickRef.current = null;
          return;
        }
        onFocusEvent(event.id);
      }}
      onDoubleClick={(clickEvent) => {
        if ((clickEvent.target as Element).closest('button')) return;
        clickEvent.stopPropagation();
        onOpenEventDetail(event, clickEvent.currentTarget);
      }}
    >
      {layout.sessionReality && layout.sessionReality.state !== 'ended' ? (
        <div
          className="timeline-event-card__reality-fill"
          aria-hidden="true"
          style={{ backgroundImage: layout.sessionReality.fill }}
        />
      ) : null}
      <div className="timeline-event-card__top">
        <div className="timeline-event-card__heading">
          <div className="timeline-event-card__identity">
            <button
              className="timeline-event-card__title"
              type="button"
              aria-label={event.title}
              title={event.title}
              onClick={(clickEvent) => {
                clickEvent.stopPropagation();
                if (suppressClickRef.current === event.id) {
                  suppressClickRef.current = null;
                  return;
                }
                onOpenEventDetail(event, clickEvent.currentTarget);
              }}
            >
              <TemporalKindMarker kind={identity.kind} />
              <span className="timeline-event-card__title-text">
                {titlePreview}
              </span>
            </button>
          </div>
          {sessionActivityRef === null ? null : (
            <ActivitySessionCardControls
              activityRef={sessionActivityRef}
              onNotPerformedChange={setMainNotPerformed}
              label={event.title}
              interactive={inlineActionsEnabled}
              showPlanned={false}
              shareCardSnapshot
              completed={
                layout.sessionReality?.state === 'ended' || siblingSessionOpen
              }
              visibleSessionRefs={layout.sessionReality?.sessionRefs ?? []}
            />
          )}
        </div>
        <div className="timeline-event-card__time" title={plannedIntervalLabel}>
          {layout.sessionReality
            ? english
              ? 'Planned '
              : 'Pianificata '
            : null}
          {plannedIntervalLabel}
        </div>
        {mainNotPerformed ? (
          <div className="timeline-event-card__reality-status">
            Sessione attività: non svolta
          </div>
        ) : null}
        {layout.sessionReality ? (
          <div
            className="timeline-event-card__reality-status"
            title={`Sessione dell'attività: ${layout.sessionReality.actualLabel}`}
          >
            Sessione attività · {layout.sessionReality.actualLabel}
          </div>
        ) : null}
        {siblingSessionOpen ? (
          <div className="timeline-event-card__reality-status">
            Sessione attività già in corso
          </div>
        ) : null}
        {cardMeta ? (
          <div className="timeline-event-card__meta">{cardMeta}</div>
        ) : null}
      </div>

      {event.subitems?.length && expandedSubitems ? (
        <div className="timeline-event-card__subitems">
          {event.subitems.map((subitem, index) => (
            <button
              className="timeline-event-card__subitem"
              key={`${event.id}-${index}`}
              type="button"
              tabIndex={inlineActionsEnabled ? 0 : -1}
              onClick={(clickEvent) => {
                clickEvent.stopPropagation();
                if (!inlineActionsEnabled) {
                  onFocusEvent(event.id);
                  return;
                }
                onOpenSubitemDetail(event, subitem, clickEvent.currentTarget);
              }}
            >
              <span>• {subitem}</span>
            </button>
          ))}
        </div>
      ) : null}

      <div className="timeline-event-card__drag-zone" aria-hidden="true" />

      <div
        className={`timeline-event-card__indicators${event.subitems?.length ? ' has-subitems' : ''}`}
      >
        {sessionActivityRef === null ? null : (
          <ActivityPlannedSessionsCardDetail
            activityRef={sessionActivityRef}
            visible
            variant="indicator"
          />
        )}
        {details && details.objectiveCount > 0 ? (
          <div
            className="timeline-event-card__indicator"
            aria-label={`${details.objectiveCount} obiettivi impostati`}
          >
            <span>Obiettivi</span>
            <strong>{details.objectiveCount}</strong>
          </div>
        ) : null}
        {!isActivity && agendaCount > 0 ? (
          <div
            className="timeline-event-card__indicator"
            aria-label={`${agendaCount} voci in scaletta`}
          >
            <span>Scaletta</span>
            <strong>{agendaCount}</strong>
          </div>
        ) : null}
      </div>

      {event.subitems?.length ? (
        <button
          className="timeline-event-card__expander"
          type="button"
          tabIndex={inlineActionsEnabled ? 0 : -1}
          onClick={(clickEvent) => {
            clickEvent.stopPropagation();
            if (!inlineActionsEnabled) {
              onFocusEvent(event.id);
              return;
            }
            onToggleSubitems(event.id);
          }}
          aria-expanded={expandedSubitems}
        >
          <span>
            {expandedSubitems
              ? t(($) => $.common.home.timeline.event.hideSubitems)
              : t(($) => $.common.home.timeline.event.showSubitems, {
                  count: event.subitems?.length ?? 0,
                })}
          </span>
          <span className="timeline-event-card__chevron" aria-hidden="true">
            ⌄
          </span>
        </button>
      ) : null}
    </article>
  );
}

function TimelineDay({
  day,
  today,
  nowMinute,
  state,
  focusedEvent,
  onFocusEvent,
  onToggleSubitems,
  onOpenEventDetail,
  onOpenDateLaneDetail,
  expandedDateLaneKeys,
  onExpandedDateLaneChange,
  onOpenSubitemDetail,
  onPointerPress,
  onKeyboardMove,
  suppressClickRef,
  openActivityRefs,
  onCardContentHeight,
}: Readonly<{
  day: TimelineRenderedDay;
  today: PlainDate;
  nowMinute: number;
  state: TimelineState;
  focusedEvent: TimelineEvent | null;
  onFocusEvent: (eventId: string) => void;
  onToggleSubitems: (eventId: string) => void;
  onOpenEventDetail: (event: TimelineEvent, opener: HTMLElement) => void;
  onOpenDateLaneDetail?: (
    item: TimelineAllDayItem,
    opener: HTMLElement,
    point?: Readonly<{ clientX: number; clientY: number }>,
  ) => void;
  expandedDateLaneKeys?: ReadonlySet<string>;
  onExpandedDateLaneChange?: (dateKey: string, expanded: boolean) => void;
  onOpenSubitemDetail: (
    event: TimelineEvent,
    subitem: string,
    opener: HTMLElement,
  ) => void;
  onPointerPress: (
    pointerEvent: ReactPointerEvent<HTMLElement>,
    dateKey: string,
    event: TimelineEvent,
  ) => void;
  onKeyboardMove: (
    event: TimelineEvent,
    dateKey: string,
    direction: 'earlier' | 'later' | 'previous-day' | 'next-day',
  ) => void;
  suppressClickRef: RefObject<string | null>;
  openActivityRefs: ReadonlySet<string>;
  onCardContentHeight?: (eventId: string, height: number) => void;
}>) {
  const { t, i18n } = useTranslation('common');
  const isToday = day.date.equals(today);
  const label = useMemo(
    () =>
      formatDateWithCapitalizedMonth(
        new Intl.DateTimeFormat(i18n.language, {
          weekday: 'short',
          day: 'numeric',
          month: 'long',
          timeZone: 'UTC',
        }),
        new Date(Date.UTC(day.date.year, day.date.month - 1, day.date.day, 12)),
      ),
    [day.date.year, day.date.month, day.date.day, i18n.language],
  );
  const fullLabel = isToday
    ? `${t(($) => $.common.home.timeline.todayPrefix)} · ${label}`
    : label;
  const gridPolicy = TIMELINE_POLICY.grid;

  return (
    <section
      className="timeline-day-section"
      data-timeline-date={day.dateKey}
      style={{ height: day.height }}
      aria-label={fullLabel}
    >
      <div className="timeline-day-section__label">{fullLabel}</div>

      <TimelineAllDayLane
        dateKey={day.dateKey}
        todayKey={today.toString()}
        items={state.allDayItems}
        groups={state.groups}
        filters={state.filters}
        {...(expandedDateLaneKeys
          ? { expanded: expandedDateLaneKeys.has(day.dateKey) }
          : {})}
        {...(onExpandedDateLaneChange
          ? {
              onExpandedChange: (isExpanded: boolean) =>
                onExpandedDateLaneChange(day.dateKey, isExpanded),
            }
          : {})}
        {...(onOpenDateLaneDetail
          ? { onOpenItemDetail: onOpenDateLaneDetail }
          : {})}
      />

      {Array.from(
        {
          length:
            TIMELINE_MINUTES_PER_DAY / gridPolicy.minorLineIntervalMinutes + 1,
        },
        (_, index) => index * gridPolicy.minorLineIntervalMinutes,
      ).map((minute) => (
        <span
          className={`timeline-hour-line${minute % gridPolicy.majorLineIntervalMinutes ? ' is-minor' : ''}`}
          key={minute}
          style={{ top: day.mapper.map(minute) }}
          aria-hidden="true"
        />
      ))}

      {isToday ? (
        <div
          className="timeline-now-line"
          style={{ top: day.mapper.map(nowMinute) }}
          aria-hidden="true"
        >
          <span>{formatTimelineMinute(Math.floor(nowMinute))}</span>
        </div>
      ) : null}

      <div className="timeline-split-columns" aria-hidden="true">
        {state.groups.map((group) => (
          <span data-timeline-tone={group.tone} key={group.id} />
        ))}
      </div>

      <div className="timeline-events-layer">
        {day.layouts.map((layout) => (
          <TimelineEventCard
            dateKey={day.dateKey}
            layout={layout}
            groups={state.groups}
            focusedEvent={focusedEvent}
            expandedSubitems={state.expandedEventIds.has(layout.event.id)}
            filtered={
              state.filters.size > 0 && !state.filters.has(layout.event.groupId)
            }
            key={layout.event.id}
            onFocusEvent={onFocusEvent}
            onToggleSubitems={onToggleSubitems}
            onOpenEventDetail={onOpenEventDetail}
            onOpenSubitemDetail={onOpenSubitemDetail}
            onPointerPress={onPointerPress}
            onKeyboardMove={onKeyboardMove}
            suppressClickRef={suppressClickRef}
            openActivityRefs={openActivityRefs}
            {...(onCardContentHeight ? { onCardContentHeight } : {})}
          />
        ))}
      </div>
    </section>
  );
}

function formatRulerLocalDate(dateKey: string, locale: string): string {
  const date = Temporal.PlainDate.from(dateKey);
  const month = formatDateWithCapitalizedMonth(
    new Intl.DateTimeFormat(locale, { month: 'short', timeZone: 'UTC' }),
    new Date(Date.UTC(date.year, date.month - 1, date.day)),
  ).replace(/\.$/, '');
  return `${month}-${date.day}`;
}

export function TimelineDayStream({
  days,
  view = 'timeline',
  primaryZoneId = 'Europe/Rome',
  secondaryZoneIds = [],
  today,
  nowMinute,
  state,
  expanded,
  gridRef,
  onScroll,
  onZoomAt,
  onFocusEvent,
  onToggleSubitems,
  onOpenEventDetail,
  onOpenDateLaneDetail,
  expandedDateLaneKeys,
  onExpandedDateLaneChange,
  onOpenSubitemDetail,
  onMoveEvent,
  onMoveFeedback,
  onDragActiveChange,
  onCardContentHeight,
}: TimelineDayStreamProps) {
  const { t, i18n } = useTranslation('common');
  const rulerLocale = i18n.resolvedLanguage ?? i18n.language;
  const [cardReads] = useState(createActivityCardReads);
  const rulerStreamRef = useRef<HTMLDivElement | null>(null);
  const runtimeRef = useRef<DragRuntime | null>(null);
  // Counter reads can resize a different card and move the pressed title
  // before the browser delivers click. Keep the last measurement per card
  // and let the existing drag snapshot own the geometry once dragging.
  const heldHeights = useRef(new Map<string, number>());
  const heightFrame = useRef<number | null>(null);
  const measureHeight = useCallback(
    (id: string, height: number) => {
      if (
        (runtimeRef.current && !runtimeRef.current.dragging) ||
        heightFrame.current !== null
      ) {
        heldHeights.current.set(id, height);
        return;
      }
      onCardContentHeight?.(id, height);
    },
    [onCardContentHeight],
  );

  const releaseHeights = () => {
    if (!heldHeights.current.size || heightFrame.current !== null) return;
    heightFrame.current = requestAnimationFrame(() => {
      heightFrame.current = null;
      if (runtimeRef.current && !runtimeRef.current.dragging) return;
      const measurements = heldHeights.current;
      heldHeights.current = new Map();
      for (const [id, height] of measurements)
        onCardContentHeight?.(id, height);
    });
  };
  const scrubberRef = useRef<HTMLDivElement | null>(null);
  const scrubberThumbRef = useRef<HTMLSpanElement | null>(null);
  const scrubberRuntimeRef = useRef<TemporalScrubberRuntime | null>(null);
  const scrubberFrameRef = useRef<number | null>(null);
  const daysRef = useRef(days);
  // Keep a stable immutable map and rendered heights for one pointer gesture.
  // Live Session reality / the current-time tick may otherwise rebuild the
  // nonlinear mapper during drag and cause a sudden target-minute jump.
  const [dragGeometry, setDragGeometry] = useState<{
    days: readonly TimelineRenderedDay[];
    nowMinute: number;
  } | null>(null);
  const dragGeometryRef = useRef<readonly TimelineRenderedDay[] | null>(null);
  const displayedDays = dragGeometry?.days ?? days;
  const rulerDays = useMemo(() => {
    const visibleDays =
      view === 'week' ? displayedDays.slice(0, 1) : displayedDays;
    return visibleDays.map((day) => {
      // Timeline midnight belongs to the following day's 00:00. A standalone
      // Day ends after 23:00 without a terminal clock label. Keep Week as is.
      const ticks = timelineRulerLabels(day.mapper, state.zoom).filter(
        ({ minute }) => view === 'week' || minute < TIMELINE_MINUTES_PER_DAY,
      );
      return { day, ticks };
    });
  }, [displayedDays, view, state.zoom]);
  const secondaryRulers = useMemo(
    () =>
      secondaryZoneIds.map((zone) => ({
        zone,
        days: rulerDays.map(({ day, ticks: primaryTicks }) => {
          const ticks = primaryTicks.map(({ minute, minor }) => {
            const tick = timelineSecondaryRulerTick(
              day.dateKey,
              minute,
              primaryZoneId,
              zone,
            );
            return { minute, minor, ...tick, showDate: tick.time === '00:00' };
          });
          return {
            dateKey: day.dateKey,
            height: day.height,
            mapper: day.mapper,
            ticks,
          };
        }),
      })),
    [secondaryZoneIds, rulerDays, primaryZoneId],
  );
  const openActivityRefs = useMemo(
    () =>
      new Set(
        displayedDays.flatMap((day) =>
          day.layouts.flatMap((layout) => {
            const basis = layout.event.canonicalBasis;
            return basis?.kind === 'scheduled-activity' &&
              layout.sessionReality &&
              layout.sessionReality.state !== 'ended'
              ? [basis.activityRef]
              : [];
          }),
        ),
      ),
    [displayedDays],
  );
  const displayedNowMinute = dragGeometry?.nowMinute ?? nowMinute;
  const stateRef = useRef(state);
  const autoScrollFrameRef = useRef<number | null>(null);
  const revealFrameRef = useRef<number | null>(null);
  const dragCleanupRef = useRef<(() => void) | null>(null);
  const suppressClickRef = useRef<string | null>(null);
  const previousUndoEventIdRef = useRef(state.undo?.eventId ?? null);

  const scheduleEventReveal = useCallback(
    (eventId: string, restoreFocus = false) => {
      if (revealFrameRef.current !== null) {
        cancelAnimationFrame(revealFrameRef.current);
      }
      revealFrameRef.current = requestAnimationFrame(() => {
        revealFrameRef.current = null;
        const grid = gridRef.current;
        if (!grid) {
          return;
        }
        const card = Array.from(
          grid.querySelectorAll<HTMLElement>('[data-timeline-event]'),
        ).find((candidate) => candidate.dataset.timelineEvent === eventId);
        if (!card) {
          return;
        }

        if (restoreFocus) {
          card.focus({ preventScroll: true, focusVisible: true });
        }

        const gridRect = grid.getBoundingClientRect();
        const cardRect = card.getBoundingClientRect();
        const inset = TIMELINE_POLICY.viewport.eventRevealInsetPx;
        const visibleTop = gridRect.top + inset;
        const visibleBottom = gridRect.bottom - inset;
        const maxScrollTop = Math.max(0, grid.scrollHeight - grid.clientHeight);

        if (cardRect.top < visibleTop) {
          grid.scrollTop = clamp(
            grid.scrollTop - (visibleTop - cardRect.top),
            0,
            maxScrollTop,
          );
        } else if (cardRect.bottom > visibleBottom) {
          grid.scrollTop = clamp(
            grid.scrollTop + (cardRect.bottom - visibleBottom),
            0,
            maxScrollTop,
          );
        }
      });
    },
    [gridRef],
  );

  useLayoutEffect(() => {
    // The React view and inverse mapping must agree while a drag is active.
    // The fresh data is rendered again immediately after the gesture ends.
    if (dragGeometryRef.current === null) daysRef.current = days;
    stateRef.current = state;
  }, [days, state]);

  useLayoutEffect(() => {
    const previousUndoEventId = previousUndoEventIdRef.current;
    const currentUndoEventId = state.undo?.eventId ?? null;
    if (previousUndoEventId !== null && currentUndoEventId === null) {
      scheduleEventReveal(previousUndoEventId);
    }
    previousUndoEventIdRef.current = currentUndoEventId;
  }, [scheduleEventReveal, state.undo]);

  const focusedEvent = state.focusedEventId
    ? (findTimelineEvent(state, state.focusedEventId)?.event ?? null)
    : null;

  const stopAutoScroll = () => {
    if (autoScrollFrameRef.current !== null) {
      cancelAnimationFrame(autoScrollFrameRef.current);
      autoScrollFrameRef.current = null;
    }
    if (runtimeRef.current) {
      runtimeRef.current.lastAutoFrame = 0;
    }
  };

  /* Preview and final drop use the same elastic inverse map and 15m snap. */
  const resolveDragPreview = (
    clientX: number,
    clientY: number,
  ): DragPreview | null => {
    const runtime = runtimeRef.current;
    const grid = gridRef.current;
    if (!runtime || !grid) return null;
    const gridRect = grid.getBoundingClientRect();
    const contentTop =
      grid.scrollTop + (clientY - runtime.anchorY - gridRect.top);
    const overlayHeight = runtime.overlay?.getBoundingClientRect().height ?? 0;
    const week =
      daysRef.current.length === 7 &&
      daysRef.current.every((day) => day.offsetTop === 0);
    const day = week
      ? (daysRef.current.find((candidate) => {
          const section = Array.from(
            grid.querySelectorAll<HTMLElement>('[data-timeline-date]'),
          ).find(
            (element) => element.dataset.timelineDate === candidate.dateKey,
          );
          const rect = section?.getBoundingClientRect();
          return Boolean(rect && clientX >= rect.left && clientX < rect.right);
        }) ?? null)
      : (daysRef.current.find(
          (candidate) =>
            contentTop >= candidate.offsetTop &&
            contentTop < candidate.offsetTop + candidate.height,
        ) ?? null);
    if (!day) return null;
    const rawLocalY = contentTop - day.offsetTop;
    const timedCanvasTop = day.mapper.map(0);
    if (rawLocalY < timedCanvasTop) return null;
    const localY = clamp(
      rawLocalY,
      timedCanvasTop,
      Math.max(timedCanvasTop, day.height - overlayHeight),
    );
    const minute = day.mapper.inv(localY);
    const snap = timelineDragSnapMinutes(stateRef.current.zoom);
    const duration = runtime.event.endMinute - runtime.event.startMinute;
    const latestSlot =
      Math.floor(Math.max(0, TIMELINE_MINUTES_PER_DAY - duration) / snap) *
      snap;
    const startMinute = clamp(Math.round(minute / snap) * snap, 0, latestSlot);
    return {
      day,
      startMinute,
      viewportTop:
        gridRect.top +
        day.offsetTop +
        day.mapper.map(startMinute) -
        grid.scrollTop,
    };
  };

  const updateOverlay = () => {
    const runtime = runtimeRef.current;
    if (!runtime?.dragging || !runtime.overlay) return;
    runtime.overlay.style.left = `${runtime.clientX - runtime.anchorX}px`;
    runtime.overlay.style.top = `${runtime.clientY - runtime.anchorY}px`;

    const preview = resolveDragPreview(runtime.clientX, runtime.clientY);
    if (!preview) {
      if (runtime.rulerMarker) runtime.rulerMarker.style.display = 'none';
      return;
    }
    const duration = runtime.event.endMinute - runtime.event.startMinute;
    const label = `${formatTimelineMinute(preview.startMinute)}–${formatTimelineMinute(preview.startMinute + duration)}`;
    const overlayTime = runtime.overlay.querySelector<HTMLElement>(
      '.timeline-event-card__time',
    );
    if (overlayTime) overlayTime.textContent = label;
    runtime.overlay.setAttribute('data-drag-preview-time', label);
    runtime.overlay.setAttribute('data-drag-preview-date', preview.day.dateKey);
    if (runtime.rulerMarker) {
      // Anchor the preview to the primary clock, not the outermost
      // comparison ruler; dragging still uses the original grid geometry.
      const ruler =
        gridRef.current?.parentElement?.querySelector<HTMLElement>(
          '.timeline-ruler-column--primary',
        ) ??
        gridRef.current?.parentElement?.querySelector<HTMLElement>(
          '.timeline-ruler',
        );
      if (ruler) {
        runtime.rulerMarker.textContent = formatTimelineMinute(
          preview.startMinute,
        );
        runtime.rulerMarker.style.top = `${preview.viewportTop}px`;
        runtime.rulerMarker.style.left = `${ruler.getBoundingClientRect().left + 4}px`;
        runtime.rulerMarker.style.display = 'block';
      } else {
        runtime.rulerMarker.style.display = 'none';
      }
    }
  };

  const autoScrollTick = (time: number) => {
    const runtime = runtimeRef.current;
    const grid = gridRef.current;
    if (!runtime?.dragging || !grid) {
      stopAutoScroll();
      return;
    }

    const rect = grid.getBoundingClientRect();
    const edge = TIMELINE_POLICY.drag.autoScrollEdgePx;
    let direction = 0;
    let ratio = 0;
    if (runtime.clientY < rect.top + edge) {
      direction = -1;
      ratio = clamp((rect.top + edge - runtime.clientY) / edge, 0, 1);
    } else if (runtime.clientY > rect.bottom - edge) {
      direction = 1;
      ratio = clamp((runtime.clientY - (rect.bottom - edge)) / edge, 0, 1);
    }

    const previousTime = runtime.lastAutoFrame || time;
    const elapsedSeconds = Math.min(
      TIMELINE_POLICY.drag.autoScrollMaxFrameSeconds,
      Math.max(0, time - previousTime) / 1000,
    );
    runtime.lastAutoFrame = time;

    if (direction !== 0) {
      const minSpeed = TIMELINE_POLICY.drag.autoScrollMinPxPerSecond;
      const maxSpeed = TIMELINE_POLICY.drag.autoScrollMaxPxPerSecond;
      const speed = minSpeed + ratio * (maxSpeed - minSpeed);
      grid.scrollTop = clamp(
        grid.scrollTop + direction * speed * elapsedSeconds,
        0,
        Math.max(0, grid.scrollHeight - grid.clientHeight),
      );
      updateOverlay();
    }

    autoScrollFrameRef.current = requestAnimationFrame(autoScrollTick);
  };

  const beginDragVisual = () => {
    const runtime = runtimeRef.current;
    if (!runtime || runtime.dragging) {
      return;
    }
    const rect = runtime.card.getBoundingClientRect();
    const overlay = runtime.card.cloneNode(true) as HTMLElement;
    overlay.classList.remove('is-focused', 'is-groupmate', 'is-dim');
    overlay.classList.add('timeline-event-drag-overlay');
    overlay.removeAttribute('data-timeline-event');
    overlay.querySelectorAll<HTMLElement>('button').forEach((button) => {
      button.tabIndex = -1;
    });
    overlay.style.width = `${rect.width}px`;
    overlay.style.height = `${rect.height}px`;
    overlay.style.position = 'fixed';
    document.body.appendChild(overlay);
    const rulerMarker = document.createElement('span');
    rulerMarker.className = 'timeline-drag-ruler-marker';
    rulerMarker.setAttribute('data-timeline-drag-ruler-marker', '');
    rulerMarker.setAttribute('aria-hidden', 'true');
    rulerMarker.style.display = 'none';
    document.body.appendChild(rulerMarker);

    runtime.overlay = overlay;
    runtime.rulerMarker = rulerMarker;
    dragGeometryRef.current = daysRef.current;
    onDragActiveChange?.(true);
    setDragGeometry({ days: daysRef.current, nowMinute });
    runtime.dragging = true;
    releaseHeights();
    runtime.lastAutoFrame = performance.now();
    runtime.card.classList.add('is-drag-source');
    updateOverlay();
    autoScrollFrameRef.current = requestAnimationFrame(autoScrollTick);
  };

  const finishDragVisual = () => {
    const runtime = runtimeRef.current;
    runtime?.overlay?.remove();
    runtime?.rulerMarker?.remove();
    runtime?.card.classList.remove('is-drag-source');
    if (runtime) {
      runtime.overlay = null;
      runtime.rulerMarker = null;
    }
    stopAutoScroll();
    if (dragGeometryRef.current !== null) onDragActiveChange?.(false);
    dragGeometryRef.current = null;
    setDragGeometry(null);
  };

  const cancelDrag = () => {
    if (!runtimeRef.current) {
      return;
    }
    finishDragVisual();
    dragCleanupRef.current?.();
    dragCleanupRef.current = null;
    runtimeRef.current = null;
    releaseHeights();
  };

  const commitDrag = (clientX: number, clientY: number) => {
    const runtime = runtimeRef.current;
    if (!runtime?.dragging) {
      finishDragVisual();
      return;
    }
    const preview = resolveDragPreview(clientX, clientY);
    suppressClickRef.current = runtime.event.id;
    if (!preview) {
      finishDragVisual();
      return;
    }
    const unchangedPlacement =
      preview.day.dateKey === runtime.fromDateKey &&
      preview.startMinute === runtime.event.startMinute;
    if (
      unchangedPlacement &&
      runtime.event.canonicalBasis?.kind !== 'scheduled-activity'
    ) {
      finishDragVisual();
      return;
    }
    const duration = runtime.event.endMinute - runtime.event.startMinute;
    onMoveEvent({
      fromDateKey: runtime.fromDateKey,
      toDateKey: preview.day.dateKey,
      eventId: runtime.event.id,
      startMinute: preview.startMinute,
    });
    if (runtime.event.canonicalBasis === undefined) {
      onMoveFeedback(
        `${t(($) => $.common.home.timeline.feedback.moved)} ${formatTimelineMinute(preview.startMinute)}–${formatTimelineMinute(preview.startMinute + duration)}`,
      );
    }
    finishDragVisual();
  };

  const startPointerPress = (
    pointerEvent: ReactPointerEvent<HTMLElement>,
    dateKey: string,
    event: TimelineEvent,
  ) => {
    if (
      pointerEvent.button !== 0 ||
      (pointerEvent.pointerType !== 'mouse' && !pointerEvent.isPrimary)
    ) {
      return;
    }
    const target = pointerEvent.target;
    if (
      target instanceof Element &&
      target.closest(
        'button:not(.timeline-event-card__title),input,textarea,select,a',
      )
    ) {
      return;
    }
    if (runtimeRef.current?.pointerId === pointerEvent.pointerId) {
      return;
    }

    const card =
      target instanceof Element
        ? target.closest<HTMLElement>('[data-timeline-event]')
        : null;
    if (!card) {
      return;
    }

    cancelDrag();
    const rect = card.getBoundingClientRect();
    const pointerId = pointerEvent.pointerId;
    runtimeRef.current = {
      card,
      event,
      fromDateKey: dateKey,
      pointerId,
      startX: pointerEvent.clientX,
      startY: pointerEvent.clientY,
      clientX: pointerEvent.clientX,
      clientY: pointerEvent.clientY,
      anchorX: pointerEvent.clientX - rect.left,
      anchorY: pointerEvent.clientY - rect.top,
      overlay: null,
      rulerMarker: null,
      dragging: false,
      lastAutoFrame: 0,
    };

    const move = (eventMove: PointerEvent) => {
      const runtime = runtimeRef.current;
      if (!runtime || eventMove.pointerId !== runtime.pointerId) {
        return;
      }
      runtime.clientX = eventMove.clientX;
      runtime.clientY = eventMove.clientY;
      if (
        !runtime.dragging &&
        Math.hypot(
          eventMove.clientX - runtime.startX,
          eventMove.clientY - runtime.startY,
        ) >= TIMELINE_POLICY.drag.activationDistancePx
      ) {
        beginDragVisual();
      }
      if (runtime.dragging) {
        eventMove.preventDefault();
      }
      updateOverlay();
    };
    const finish = (eventUp: PointerEvent) => {
      const runtime = runtimeRef.current;
      if (!runtime || eventUp.pointerId !== runtime.pointerId) {
        return;
      }
      if (runtime.dragging) {
        commitDrag(eventUp.clientX, eventUp.clientY);
        // Native click (if emitted after pointerup) must be suppressed, but a
        // future independent title click must still open the Inspector.
        const draggedEventId = runtime.event.id;
        window.setTimeout(() => {
          if (suppressClickRef.current === draggedEventId) {
            suppressClickRef.current = null;
          }
        }, 0);
      }
      dragCleanupRef.current?.();
      dragCleanupRef.current = null;
      runtimeRef.current = null;
      releaseHeights();
    };
    const cancel = (eventCancel: PointerEvent) => {
      if (runtimeRef.current?.pointerId === eventCancel.pointerId) {
        cancelDrag();
      }
    };
    const keyCancel = (keyEvent: globalThis.KeyboardEvent) => {
      if (keyEvent.key === 'Escape' && runtimeRef.current) {
        keyEvent.preventDefault();
        cancelDrag();
      }
    };
    const windowCancel = () => cancelDrag();
    const visibilityCancel = () => {
      if (document.visibilityState === 'hidden') {
        cancelDrag();
      }
    };
    const cleanup = () => {
      document.removeEventListener('pointermove', move, true);
      document.removeEventListener('pointerup', finish, true);
      document.removeEventListener('pointercancel', cancel, true);
      document.removeEventListener('keydown', keyCancel, true);
      document.removeEventListener('visibilitychange', visibilityCancel, true);
      window.removeEventListener('blur', windowCancel);
    };
    dragCleanupRef.current = cleanup;
    document.addEventListener('pointermove', move, true);
    document.addEventListener('pointerup', finish, true);
    document.addEventListener('pointercancel', cancel, true);
    document.addEventListener('keydown', keyCancel, true);
    document.addEventListener('visibilitychange', visibilityCancel, true);
    window.addEventListener('blur', windowCancel);
  };

  const keyboardMove = (
    event: TimelineEvent,
    dateKey: string,
    direction: 'earlier' | 'later' | 'previous-day' | 'next-day',
  ) => {
    const commitKeyboardMove = (
      toDateKey: string,
      startMinute: number,
      feedback: string,
    ) => {
      onMoveEvent({
        fromDateKey: dateKey,
        toDateKey,
        eventId: event.id,
        startMinute,
        undoGroup: 'keyboard-nudge',
      });
      if (event.canonicalBasis === undefined) {
        onMoveFeedback(feedback);
        scheduleEventReveal(event.id, true);
      }
    };

    const snap = timelineDragSnapMinutes(state.zoom);
    if (direction === 'previous-day' || direction === 'next-day') {
      const delta = direction === 'next-day' ? 1 : -1;
      const toDateKey = timelineDateKey(
        addTimelineDays(parseTimelineDate(dateKey), delta),
      );
      commitKeyboardMove(
        toDateKey,
        event.startMinute,
        t(($) => $.common.home.timeline.feedback.movedDay),
      );
      return;
    }

    const duration = event.endMinute - event.startMinute;
    const delta = direction === 'later' ? snap : -snap;
    const candidateStart = event.startMinute + delta;

    if (candidateStart < 0) {
      const lastSlot =
        Math.floor(Math.max(0, TIMELINE_MINUTES_PER_DAY - duration) / snap) *
        snap;
      commitKeyboardMove(
        timelineDateKey(addTimelineDays(parseTimelineDate(dateKey), -1)),
        lastSlot,
        t(($) => $.common.home.timeline.feedback.movedDay),
      );
      return;
    }

    if (candidateStart + duration > TIMELINE_MINUTES_PER_DAY) {
      commitKeyboardMove(
        timelineDateKey(addTimelineDays(parseTimelineDate(dateKey), 1)),
        0,
        t(($) => $.common.home.timeline.feedback.movedDay),
      );
      return;
    }

    commitKeyboardMove(
      dateKey,
      candidateStart,
      t(($) => $.common.home.timeline.feedback.movedTime),
    );
  };

  useEffect(() => {
    return () => {
      dragCleanupRef.current?.();
      if (heightFrame.current !== null)
        cancelAnimationFrame(heightFrame.current);
      if (autoScrollFrameRef.current !== null) {
        cancelAnimationFrame(autoScrollFrameRef.current);
      }
      if (revealFrameRef.current !== null) {
        cancelAnimationFrame(revealFrameRef.current);
      }
      if (scrubberFrameRef.current !== null) {
        cancelAnimationFrame(scrubberFrameRef.current);
      }
      runtimeRef.current?.overlay?.remove();
      runtimeRef.current?.rulerMarker?.remove();
      runtimeRef.current?.card.classList.remove('is-drag-source');
    };
  }, []);

  const updateTemporalScrubberOffset = (clientY: number) => {
    const scrubber = scrubberRef.current;
    const thumb = scrubberThumbRef.current;
    const runtime = scrubberRuntimeRef.current;
    if (!scrubber || !thumb || !runtime) {
      return;
    }

    const rect = scrubber.getBoundingClientRect();
    const neutralY =
      rect.top + rect.height * TIMELINE_POLICY.viewport.contextProbeRatio;
    const edgeInset = TIMELINE_POLICY.scrubber.edgeInsetPx;
    const maximumUp = Math.max(1, neutralY - rect.top - edgeInset);
    const maximumDown = Math.max(1, rect.bottom - neutralY - edgeInset);
    const rawOffset = clientY - neutralY;
    const offset = clamp(rawOffset, -maximumUp, maximumDown);

    runtime.offsetPx = offset;
    runtime.travelPx = offset < 0 ? maximumUp : maximumDown;
    thumb.style.transform = `translate(-50%, -50%) translateY(${offset}px)`;
  };

  const temporalScrubberTick = (time: number) => {
    const runtime = scrubberRuntimeRef.current;
    const grid = gridRef.current;
    if (!runtime || !grid) {
      scrubberFrameRef.current = null;
      return;
    }

    const elapsedSeconds = Math.min(
      TIMELINE_POLICY.scrubber.maxFrameSeconds,
      Math.max(0, time - runtime.lastFrame) / 1000,
    );
    runtime.lastFrame = time;

    const normalized = clamp(
      Math.abs(runtime.offsetPx) / Math.max(1, runtime.travelPx),
      0,
      1,
    );
    const deadZone = TIMELINE_POLICY.scrubber.deadZoneRatio;
    const intensity = clamp(
      (normalized - deadZone) / Math.max(0.001, 1 - deadZone),
      0,
      1,
    );

    if (intensity > 0) {
      const easedIntensity = Math.pow(
        intensity,
        TIMELINE_POLICY.scrubber.velocityExponent,
      );
      const speed =
        TIMELINE_POLICY.scrubber.minPxPerSecond +
        easedIntensity *
          (TIMELINE_POLICY.scrubber.maxPxPerSecond -
            TIMELINE_POLICY.scrubber.minPxPerSecond);
      const direction = runtime.offsetPx < 0 ? -1 : 1;
      const maximumScrollTop = Math.max(
        0,
        grid.scrollHeight - grid.clientHeight,
      );
      grid.scrollTop = clamp(
        grid.scrollTop + direction * speed * elapsedSeconds,
        0,
        maximumScrollTop,
      );
    }

    scrubberFrameRef.current = requestAnimationFrame(temporalScrubberTick);
  };

  const finishTemporalScrub = (pointerId?: number) => {
    const runtime = scrubberRuntimeRef.current;
    if (runtime && pointerId !== undefined && runtime.pointerId !== pointerId) {
      return;
    }

    if (scrubberFrameRef.current !== null) {
      cancelAnimationFrame(scrubberFrameRef.current);
      scrubberFrameRef.current = null;
    }
    scrubberRuntimeRef.current = null;
    scrubberRef.current?.removeAttribute('data-active');
    scrubberThumbRef.current?.style.removeProperty('transform');
  };

  const beginTemporalScrub = (
    pointerEvent: ReactPointerEvent<HTMLDivElement>,
  ) => {
    if (
      pointerEvent.button !== 0 ||
      (pointerEvent.pointerType !== 'mouse' && !pointerEvent.isPrimary)
    ) {
      return;
    }

    pointerEvent.preventDefault();
    finishTemporalScrub();
    scrubberRuntimeRef.current = {
      pointerId: pointerEvent.pointerId,
      offsetPx: 0,
      travelPx: 1,
      lastFrame: performance.now(),
    };
    pointerEvent.currentTarget.setPointerCapture(pointerEvent.pointerId);
    pointerEvent.currentTarget.setAttribute('data-active', 'true');
    updateTemporalScrubberOffset(pointerEvent.clientY);
    scrubberFrameRef.current = requestAnimationFrame(temporalScrubberTick);
  };

  const moveTemporalScrub = (
    pointerEvent: ReactPointerEvent<HTMLDivElement>,
  ) => {
    if (scrubberRuntimeRef.current?.pointerId !== pointerEvent.pointerId) {
      return;
    }
    pointerEvent.preventDefault();
    updateTemporalScrubberOffset(pointerEvent.clientY);
  };

  const endTemporalScrub = (
    pointerEvent: ReactPointerEvent<HTMLDivElement>,
  ) => {
    if (scrubberRuntimeRef.current?.pointerId !== pointerEvent.pointerId) {
      return;
    }
    finishTemporalScrub(pointerEvent.pointerId);
    if (pointerEvent.currentTarget.hasPointerCapture(pointerEvent.pointerId)) {
      pointerEvent.currentTarget.releasePointerCapture(pointerEvent.pointerId);
    }
  };

  const keyboardScrollTimeline = (
    keyboardEvent: KeyboardEvent<HTMLDivElement>,
  ) => {
    if (
      keyboardEvent.currentTarget !== keyboardEvent.target ||
      keyboardEvent.altKey ||
      keyboardEvent.ctrlKey ||
      keyboardEvent.metaKey
    ) {
      return;
    }

    const grid = keyboardEvent.currentTarget;
    let delta: number | null = null;
    if (keyboardEvent.key === 'ArrowUp') {
      delta = -TIMELINE_POLICY.scrubber.keyboardStepPx;
    } else if (keyboardEvent.key === 'ArrowDown') {
      delta = TIMELINE_POLICY.scrubber.keyboardStepPx;
    } else if (keyboardEvent.key === 'PageUp') {
      delta = -grid.clientHeight * TIMELINE_POLICY.scrubber.keyboardPageRatio;
    } else if (keyboardEvent.key === 'PageDown') {
      delta = grid.clientHeight * TIMELINE_POLICY.scrubber.keyboardPageRatio;
    }

    if (delta === null) {
      return;
    }

    keyboardEvent.preventDefault();
    grid.scrollTop = clamp(
      grid.scrollTop + delta,
      0,
      Math.max(0, grid.scrollHeight - grid.clientHeight),
    );
  };

  const handleGridScroll = () => {
    const grid = gridRef.current;
    if (!grid) {
      return;
    }
    if (rulerStreamRef.current) {
      rulerStreamRef.current.style.transform = `translateY(${-grid.scrollTop}px)`;
    }
    onScroll(grid.scrollTop, grid.scrollLeft);
  };

  const pointerIsInsideFocusedCard = (target: EventTarget | null) =>
    target instanceof Element &&
    target.closest('.timeline-event-card.is-focused') !== null;

  const frameStyle = {
    '--timeline-context-probe-ratio':
      TIMELINE_POLICY.viewport.contextProbeRatio,
  } as CSSProperties;

  return (
    <div
      className="timeline-frame timeline-frame--production"
      style={frameStyle}
    >
      <div className="timeline-ruler" aria-hidden="true">
        <div ref={rulerStreamRef} className="timeline-ruler-stream">
          {secondaryRulers.map(({ zone, days: rulerDays }) => (
            <div
              className="timeline-ruler-column timeline-ruler-column--secondary"
              data-secondary-time-zone={zone}
              key={zone}
            >
              {rulerDays.map((day) => (
                <div
                  className="timeline-ruler-day"
                  key={day.dateKey}
                  style={{ height: day.height }}
                >
                  {day.ticks.map((tick) => (
                    <span
                      className={`timeline-ruler-label${tick.minor ? ' is-minor' : ''}`}
                      key={tick.minute}
                      title={zone + ' · ' + tick.date + ' ' + tick.time}
                      style={{ top: day.mapper.map(tick.minute) }}
                    >
                      {tick.time}
                      {tick.showDate ? (
                        <small className="timeline-ruler-label__day-shift">
                          {formatRulerLocalDate(tick.date, rulerLocale)}
                        </small>
                      ) : null}
                    </span>
                  ))}
                </div>
              ))}
            </div>
          ))}
          <div className="timeline-ruler-column timeline-ruler-column--primary">
            {rulerDays.map(({ day, ticks }) => (
              <div
                className="timeline-ruler-day"
                key={day.dateKey}
                style={{ height: day.height }}
              >
                {ticks.map(({ minute, minor }) => (
                  <span
                    className={`timeline-ruler-label${minor ? ' is-minor' : ''}`}
                    key={minute}
                    style={{ top: day.mapper.map(minute) }}
                  >
                    {formatTimelineMinute(minute)}
                  </span>
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div
        ref={gridRef}
        className={`timeline-grid${expanded ? ' is-expanded' : ''}`}
        data-temporal-scroll="relative"
        tabIndex={0}
        role="region"
        aria-label={t(($) => $.common.home.timeline.label)}
        onKeyDown={keyboardScrollTimeline}
        onPointerDownCapture={(pointerEvent) => {
          const target = pointerEvent.target;
          const card =
            target instanceof Element
              ? target.closest<HTMLElement>('[data-timeline-event]')
              : null;
          const dateSection = card?.closest<HTMLElement>(
            '[data-timeline-date]',
          );
          const eventId = card?.dataset.timelineEvent ?? null;
          const dateKey = dateSection?.dataset.timelineDate ?? null;
          if (!eventId || !dateKey) {
            return;
          }

          const day = daysRef.current.find(
            (candidate) => candidate.dateKey === dateKey,
          );
          const event = day?.events.find(
            (candidate) => candidate.id === eventId,
          );
          if (!event) {
            return;
          }

          const planDateKey =
            day?.layouts.find((layout) => layout.event.id === eventId)
              ?.plannedDateKey ?? dateKey;
          startPointerPress(pointerEvent, planDateKey, event);
        }}
        onClickCapture={(clickEvent) => {
          const target = clickEvent.target;
          const targetCard =
            target instanceof Element
              ? target.closest<HTMLElement>('[data-timeline-event]')
              : null;
          const targetEventId = targetCard?.dataset.timelineEvent ?? null;

          if (
            targetEventId !== null &&
            suppressClickRef.current === targetEventId
          ) {
            clickEvent.stopPropagation();
            suppressClickRef.current = null;
            return;
          }

          if (
            !focusedEvent ||
            targetCard !== null ||
            pointerIsInsideFocusedCard(target)
          ) {
            return;
          }
          clickEvent.stopPropagation();
          onFocusEvent(focusedEvent.id);
        }}
        onScroll={handleGridScroll}
        onWheel={(wheelEvent) => {
          if (wheelEvent.ctrlKey) {
            wheelEvent.preventDefault();
            const factor = TIMELINE_POLICY.zoom.wheelStepFactor;
            onZoomAt(
              wheelEvent.clientY,
              wheelEvent.deltaY < 0 ? factor : 1 / factor,
            );
            return;
          }
          if (
            expanded &&
            wheelEvent.shiftKey &&
            Math.abs(wheelEvent.deltaY) > Math.abs(wheelEvent.deltaX)
          ) {
            wheelEvent.preventDefault();
            wheelEvent.currentTarget.scrollLeft += wheelEvent.deltaY;
          }
        }}
      >
        <div
          className={`timeline-day-stream${view === 'week' ? ' is-week' : ''}`}
        >
          <ActivityCardReadsContext.Provider value={cardReads}>
            {displayedDays.map((day) => (
              <TimelineDay
                day={day}
                today={today}
                nowMinute={displayedNowMinute}
                state={state}
                focusedEvent={focusedEvent}
                key={day.dateKey}
                onFocusEvent={onFocusEvent}
                onToggleSubitems={onToggleSubitems}
                onOpenEventDetail={onOpenEventDetail}
                {...(onOpenDateLaneDetail ? { onOpenDateLaneDetail } : {})}
                {...(expandedDateLaneKeys ? { expandedDateLaneKeys } : {})}
                {...(onExpandedDateLaneChange
                  ? { onExpandedDateLaneChange }
                  : {})}
                onOpenSubitemDetail={onOpenSubitemDetail}
                onPointerPress={startPointerPress}
                onKeyboardMove={keyboardMove}
                suppressClickRef={suppressClickRef}
                openActivityRefs={openActivityRefs}
                {...(view === 'week' || !onCardContentHeight
                  ? {}
                  : { onCardContentHeight: measureHeight })}
              />
            ))}
          </ActivityCardReadsContext.Provider>
          {view === 'timeline' ? (
            <div className="timeline-stream-loading">
              {t(($) => $.common.home.timeline.streamHint)}
            </div>
          ) : null}
        </div>
      </div>

      <div
        ref={scrubberRef}
        className="timeline-temporal-scrubber"
        data-temporal-scrubber="relative"
        aria-hidden="true"
        onPointerDown={beginTemporalScrub}
        onPointerMove={moveTemporalScrub}
        onPointerUp={endTemporalScrub}
        onPointerCancel={endTemporalScrub}
        onLostPointerCapture={(pointerEvent) =>
          finishTemporalScrub(pointerEvent.pointerId)
        }
        onWheel={(wheelEvent) => {
          const grid = gridRef.current;
          if (!grid) {
            return;
          }
          wheelEvent.preventDefault();
          if (wheelEvent.ctrlKey) {
            const factor = TIMELINE_POLICY.zoom.wheelStepFactor;
            onZoomAt(
              wheelEvent.clientY,
              wheelEvent.deltaY < 0 ? factor : 1 / factor,
            );
            return;
          }
          grid.scrollTop = clamp(
            grid.scrollTop + wheelEvent.deltaY,
            0,
            Math.max(0, grid.scrollHeight - grid.clientHeight),
          );
        }}
      >
        <span
          ref={scrubberThumbRef}
          className="timeline-temporal-scrubber__thumb"
        />
      </div>

      <div
        className="timeline-zoom-float"
        aria-label={t(($) => $.common.home.timeline.zoom.label)}
      >
        <button
          type="button"
          disabled={state.zoom <= TIMELINE_POLICY.zoom.min}
          onClick={() => {
            const grid = gridRef.current;
            if (grid) {
              const rect = grid.getBoundingClientRect();
              onZoomAt(
                rect.top + grid.clientHeight / 2,
                1 / TIMELINE_POLICY.zoom.controlStepFactor,
              );
            }
          }}
          aria-label={t(($) => $.common.home.timeline.zoom.out)}
        >
          −
        </button>
        <button
          type="button"
          disabled={state.zoom >= TIMELINE_POLICY.zoom.max}
          onClick={() => {
            const grid = gridRef.current;
            if (grid) {
              const rect = grid.getBoundingClientRect();
              onZoomAt(
                rect.top + grid.clientHeight / 2,
                TIMELINE_POLICY.zoom.controlStepFactor,
              );
            }
          }}
          aria-label={t(($) => $.common.home.timeline.zoom.in)}
        >
          +
        </button>
      </div>
    </div>
  );
}
