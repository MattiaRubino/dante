import { InspectorWorlds } from '../../../temporal/temporal-worlds';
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
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';

import { formatDateWithCapitalizedMonth } from '../../../../platform/format-localized-date';

import { createInspectorSessionReads } from '../../../temporal/activity-card-reads';
import { ResponsibilityControls } from '../../../temporal/responsibility-controls';
import { ActivitySessionCardControls } from '../../../temporal/activity-session-card-controls';
import {
  ActivityPlannedSessionsCardDetail,
  type ActivityScheduleInterval,
} from '../../../temporal/activity-planned-sessions-card-detail';
import { ScheduleReminderControls } from '../../../temporal/schedule-reminder-controls';
import { PlacementLockControls } from '../../../temporal/placement-lock-controls';
import type { ActivityProfile } from '../../../temporal/remote-activity-inspector';
import { createRemoteActivityInspector } from '../../../temporal/remote-activity-inspector';
import { createRemoteRecurringProfileEdit } from '../../../temporal/remote-recurring-profile-edit';
import type { RecurringProfileEditPreview } from '../../../temporal/remote-recurring-profile-edit';
import { ActivityEditPanel } from './activity-edit-panel';
import { RecurringActivitySeriesEditor } from './recurring-series-editor';
import { requestTemporalCreateDuplicate } from '../../../temporal-create/ui/temporal-create-duplicate-request';
import { TemporalPanelCloseButton } from '../../../temporal-create/ui/temporal-panel-close-button';
import { TemporalKindMarker } from '../../../temporal-create/ui/temporal-kind-marker';
import { timelineCardIdentity } from './model/timeline-card-identity';
import { ActivityInspectorActions } from './activity-inspector-actions';
import { EventInspectorActions } from './event-inspector-actions';
import { TimelineEventParticipation } from './timeline-event-participation';
import { TimelineInspectorReality } from './timeline-inspector-reality';
import {
  positionDateLaneInspector,
  type TimelineInspectorClickPoint,
} from './timeline-inspector-position';
import { TimelineInspectorOccurrenceSession } from './timeline-inspector-occurrence-session';
import { LEGACY_UNASSIGNED_GROUP } from './timeline-organization';

import {
  buildCalendarMonthGrid,
  buildCalendarYearPage,
  calendarCursorFromDate,
  calendarYearPageBase,
  moveCalendarDay,
  shiftCalendarCursorMonth,
  shiftCalendarCursorYear,
  type TimelineCalendarCursor,
  type TimelineCalendarLevel,
} from './model/timeline-calendar';
import {
  formatTimelineMinute,
  isSameTimelineDate,
  parseTimelineDate,
  timelineDateKey,
} from './model/timeline-temporal';
import type {
  TimelineEvent,
  TimelineGroup,
  TimelineCanonicalSchedulePlacement,
} from './model/timeline-types';
import { TimelineEventAgendaEditor } from './timeline-event-agenda-editor';
import { RecurringEditScopeDialog } from './recurring-edit-scope-dialog';

type PopoverPosition = Readonly<{
  left: number;
  top: number;
  placement: 'top' | 'bottom';
}>;

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

function isVisibleModalControl(
  element: HTMLElement,
  modal: HTMLElement,
): boolean {
  for (
    let node: HTMLElement | null = element;
    node;
    node = node.parentElement
  ) {
    if (node.hidden || node.hasAttribute('inert')) return false;
    const style = window.getComputedStyle(node);
    if (style.display === 'none' || style.visibility === 'hidden') return false;
    if (node === modal) break;
  }
  return true;
}

function positionNearAnchor(
  anchor: HTMLElement,
  width: number,
  height: number,
  bounds?: DOMRect,
): PopoverPosition {
  const anchorRect = anchor.getBoundingClientRect();
  const visibleLeft = Math.max(4, bounds?.left ?? 4);
  const visibleRight = Math.min(
    window.innerWidth - 4,
    bounds?.right ?? window.innerWidth - 4,
  );
  const visibleTop = Math.max(4, bounds?.top ?? 4);
  const visibleBottom = Math.min(
    window.innerHeight - 4,
    bounds?.bottom ?? window.innerHeight - 4,
  );
  const maxLeft = Math.max(visibleLeft, visibleRight - width);
  const left = clamp(anchorRect.left, visibleLeft, maxLeft);
  const below = anchorRect.bottom + 8;
  const above = anchorRect.top - height - 8;
  const useTop = below + height > visibleBottom && above >= visibleTop;
  const top = clamp(
    useTop ? above : below,
    visibleTop,
    Math.max(visibleTop, visibleBottom - height),
  );
  return { left, top, placement: useTop ? 'top' : 'bottom' };
}

function useDismissablePopover(
  open: boolean,
  popoverRef: RefObject<HTMLElement | null>,
  anchorRef: RefObject<HTMLElement | null>,
  onClose: (restoreFocus?: boolean) => void,
) {
  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target;
      if (!(target instanceof Node)) {
        return;
      }
      if (
        popoverRef.current?.contains(target) ||
        anchorRef.current?.contains(target)
      ) {
        return;
      }
      onClose(false);
    };
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onClose(true);
      }
    };
    document.addEventListener('pointerdown', onPointerDown, true);
    document.addEventListener('keydown', onKeyDown, true);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown, true);
      document.removeEventListener('keydown', onKeyDown, true);
    };
  }, [anchorRef, onClose, open, popoverRef]);
}

type CalendarPopoverProps = Readonly<{
  open: boolean;
  locale: string;
  today: PlainDate;
  viewDate: PlainDate;
  triggerRef: RefObject<HTMLButtonElement | null>;
  onClose: (restoreFocus?: boolean) => void;
  onDateSelect: (date: PlainDate) => void;
  onGoToday: () => void;
}>;

export function CalendarPopover({
  open,
  locale,
  today,
  viewDate,
  triggerRef,
  onClose,
  onDateSelect,
  onGoToday,
}: CalendarPopoverProps) {
  const { t } = useTranslation('common');
  const popoverRef = useRef<HTMLDivElement | null>(null);
  const [level, setLevel] = useState<TimelineCalendarLevel>('days');
  const [cursor, setCursor] = useState<TimelineCalendarCursor>(() =>
    calendarCursorFromDate(viewDate),
  );
  const [focusedDateKey, setFocusedDateKey] = useState<string | null>(null);
  const [position, setPosition] = useState<PopoverPosition>({
    left: 0,
    top: 0,
    placement: 'bottom',
  });

  useEffect(() => {
    if (!open) {
      return;
    }
    const frame = requestAnimationFrame(() => {
      setLevel('days');
      setCursor(calendarCursorFromDate(viewDate));
      setFocusedDateKey(timelineDateKey(viewDate));
    });
    return () => cancelAnimationFrame(frame);
  }, [open, viewDate]);

  useLayoutEffect(() => {
    if (!open || !triggerRef.current) {
      return;
    }
    const update = () => {
      if (triggerRef.current) {
        setPosition(
          positionNearAnchor(
            triggerRef.current,
            300,
            level === 'days' ? 356 : 272,
          ),
        );
      }
    };
    update();
    window.addEventListener('resize', update);
    window.addEventListener('scroll', update, true);
    return () => {
      window.removeEventListener('resize', update);
      window.removeEventListener('scroll', update, true);
    };
  }, [level, open, triggerRef]);

  useDismissablePopover(open, popoverRef, triggerRef, onClose);

  useLayoutEffect(() => {
    if (!open || !popoverRef.current) {
      return;
    }
    const escaped = focusedDateKey?.replaceAll('"', '\\"');
    const selected = escaped
      ? popoverRef.current.querySelector<HTMLButtonElement>(
          `[data-calendar-date="${escaped}"]`,
        )
      : null;
    const fallback = popoverRef.current.querySelector<HTMLButtonElement>(
      '.timeline-calendar-cell.is-selected, .timeline-calendar-cell',
    );
    (selected ?? fallback)?.focus();
  }, [focusedDateKey, level, open]);

  const monthGrid = useMemo(() => buildCalendarMonthGrid(cursor), [cursor]);
  const yearPage = useMemo(
    () => buildCalendarYearPage(cursor.year),
    [cursor.year],
  );

  if (!open) {
    return null;
  }

  const monthName = formatDateWithCapitalizedMonth(
    new Intl.DateTimeFormat(locale, { month: 'long', timeZone: 'UTC' }),
    new Date(Date.UTC(cursor.year, cursor.month - 1, 1, 12)),
  );
  const monthShort = new Intl.DateTimeFormat(locale, {
    month: 'short',
    timeZone: 'UTC',
  });
  const weekDays = Array.from({ length: 7 }, (_, index) => {
    const monday = new Date(Date.UTC(2026, 7, 3 + index, 12));
    return new Intl.DateTimeFormat(locale, {
      weekday: 'short',
      timeZone: 'UTC',
    })
      .format(monday)
      .replace('.', '')
      .slice(0, 2);
  });

  const step = (direction: -1 | 1) => {
    if (level === 'days') {
      setCursor((value) => shiftCalendarCursorMonth(value, direction));
    } else if (level === 'months') {
      setCursor((value) => shiftCalendarCursorYear(value, direction));
    } else {
      setCursor((value) => shiftCalendarCursorYear(value, direction * 12));
    }
    setFocusedDateKey(null);
  };

  const onDayKeyDown = (
    event: KeyboardEvent<HTMLButtonElement>,
    date: PlainDate,
  ) => {
    const deltaByKey: Partial<Record<string, number>> = {
      ArrowLeft: -1,
      ArrowRight: 1,
      ArrowUp: -7,
      ArrowDown: 7,
    };
    const delta = deltaByKey[event.key];
    if (delta === undefined) {
      return;
    }
    event.preventDefault();
    const next = moveCalendarDay(date, delta);
    setCursor(calendarCursorFromDate(next));
    setFocusedDateKey(timelineDateKey(next));
  };

  return createPortal(
    <div
      ref={popoverRef}
      className="timeline-calendar-popover"
      role="dialog"
      aria-label={t(($) => $.common.home.timeline.calendar.dialogLabel)}
      data-placement={position.placement}
      style={{ left: position.left, top: position.top }}
    >
      <div className="timeline-calendar-head">
        <button
          type="button"
          onClick={() => step(-1)}
          aria-label={t(($) =>
            level === 'days'
              ? $.common.home.timeline.calendar.previousMonth
              : level === 'months'
                ? $.common.home.timeline.calendar.previousYear
                : $.common.home.timeline.calendar.previousPeriod,
          )}
        >
          ‹
        </button>
        {level === 'days' ? (
          <button
            className="timeline-calendar-level"
            type="button"
            onClick={() => setLevel('months')}
            aria-label={t(($) => $.common.home.timeline.calendar.chooseMonth)}
          >
            {monthName} {cursor.year}
          </button>
        ) : level === 'months' ? (
          <button
            className="timeline-calendar-level"
            type="button"
            onClick={() => setLevel('years')}
            aria-label={t(($) => $.common.home.timeline.calendar.chooseYear)}
          >
            {cursor.year}
          </button>
        ) : (
          <span className="timeline-calendar-level is-static">
            {calendarYearPageBase(cursor.year)}–
            {calendarYearPageBase(cursor.year) + 11}
          </span>
        )}
        <button
          type="button"
          onClick={() => step(1)}
          aria-label={t(($) =>
            level === 'days'
              ? $.common.home.timeline.calendar.nextMonth
              : level === 'months'
                ? $.common.home.timeline.calendar.nextYear
                : $.common.home.timeline.calendar.nextPeriod,
          )}
        >
          ›
        </button>
      </div>

      {level === 'days' ? (
        <>
          <div className="timeline-calendar-weekdays" aria-hidden="true">
            {weekDays.map((label, index) => (
              <span key={`${label}-${index}`}>{label}</span>
            ))}
          </div>
          <div className="timeline-calendar-grid is-days">
            {monthGrid.map((date) => {
              const selected = isSameTimelineDate(date, viewDate);
              const current = isSameTimelineDate(date, today);
              const outside = date.month !== cursor.month;
              const key = timelineDateKey(date);
              return (
                <button
                  className={`timeline-calendar-cell${selected ? ' is-selected' : ''}${current ? ' is-today' : ''}${outside ? ' is-outside' : ''}`}
                  key={key}
                  type="button"
                  data-calendar-date={key}
                  onKeyDown={(event) => onDayKeyDown(event, date)}
                  onClick={() => {
                    onDateSelect(date);
                    onClose(false);
                  }}
                  aria-current={selected ? 'date' : undefined}
                  aria-label={formatDateWithCapitalizedMonth(
                    new Intl.DateTimeFormat(locale, {
                      weekday: 'long',
                      day: 'numeric',
                      month: 'long',
                      year: 'numeric',
                      timeZone: 'UTC',
                    }),
                    new Date(Date.UTC(date.year, date.month - 1, date.day, 12)),
                  )}
                >
                  {date.day}
                </button>
              );
            })}
          </div>
        </>
      ) : level === 'months' ? (
        <div className="timeline-calendar-grid is-blocks">
          {Array.from({ length: 12 }, (_, index) => index + 1).map((month) => {
            const selected =
              viewDate.year === cursor.year && viewDate.month === month;
            const current = today.year === cursor.year && today.month === month;
            const label = formatDateWithCapitalizedMonth(
              monthShort,
              new Date(Date.UTC(cursor.year, month - 1, 1, 12)),
            );
            return (
              <button
                className={`timeline-calendar-cell${selected ? ' is-selected' : ''}${current ? ' is-today' : ''}`}
                key={month}
                type="button"
                onClick={() => {
                  setCursor({ year: cursor.year, month });
                  setLevel('days');
                  setFocusedDateKey(null);
                }}
              >
                {label}
              </button>
            );
          })}
        </div>
      ) : (
        <div className="timeline-calendar-grid is-blocks">
          {yearPage.map((year) => {
            const selected = viewDate.year === year;
            const current = today.year === year;
            return (
              <button
                className={`timeline-calendar-cell${selected ? ' is-selected' : ''}${current ? ' is-today' : ''}`}
                key={year}
                type="button"
                onClick={() => {
                  setCursor({ year, month: cursor.month });
                  setLevel('months');
                  setFocusedDateKey(null);
                }}
              >
                {year}
              </button>
            );
          })}
        </div>
      )}

      <div className="timeline-calendar-foot">
        <button type="button" onClick={() => onClose(true)}>
          {t(($) => $.common.home.timeline.calendar.close)}
        </button>
        <button
          className="is-primary"
          type="button"
          onClick={() => {
            onGoToday();
            onClose(false);
          }}
        >
          {t(($) => $.common.home.timeline.calendar.today)}
        </button>
      </div>
    </div>,
    document.body,
  );
}

export type TimelineDetail = Readonly<{
  title: string;
  startMinute: number;
  endMinute: number;
  groupLabel: string;
  contextLabel?: string;
  dateKey?: string;
  accentColorCode?: string;
  ownerKind?: 'activity' | 'event';
  presentationKind?: 'activity' | 'event';
  eventRef?: string;
  occurrenceRef?: string;
  eventPlacement?: TimelineCanonicalSchedulePlacement;
  eventScheduleRef?: string;
  eventPlacementMaterialStateRef?: string;
  schedulePlacement?: TimelineCanonicalSchedulePlacement;
  realitySubject?: Readonly<{
    kind: 'activity' | 'event' | 'occurrence';
    ref: string;
  }>;
  subitemsCount?: number;
}>;

export type TimelineInspectorAppearance = Readonly<{
  groupLabel: string;
  accentColorCode: string | null;
}>;

type EventDetailDialogProps = Readonly<{
  detail: TimelineDetail | null;
  appearance?: TimelineInspectorAppearance;
  opener: HTMLElement | null;
  anchorPoint?: TimelineInspectorClickPoint;
  sessionSubject?: Readonly<{
    kind: 'activity' | 'occurrence';
    ref: string;
  }> | null;
  responsibilitySubject?: Readonly<{
    kind: 'activity' | 'event';
    ref: string;
  }> | null;
  reminderScheduleRef?: string | null;
  placementLockScheduleRef?: string | null;
  locale?: string;
  timeZone?: string;
  openActivityEdit?: boolean;
  initialActivityEditScope?: 'this_and_following' | undefined;
  onActivitySaved?: (profile: ActivityProfile) => void;
  onActivityDeleted?: (deletedActivityRef?: string, scope?: 'series') => void;
  /** Server-committed Vault move: remove presentation before read invalidation. */
  onVaultMoved?: (kind: 'activity' | 'event', nativeRef: string) => void;
  onClose: () => void;
}>;

function detailScheduleLabel(
  detail: TimelineDetail,
  locale: string,
  timeZone?: string,
): string {
  const dateLabel = (
    dateKey: string,
    options: Intl.DateTimeFormatOptions = {},
  ) =>
    formatDateWithCapitalizedMonth(
      new Intl.DateTimeFormat(locale, {
        day: 'numeric',
        month: 'short',
        timeZone: 'UTC',
        ...options,
      }),
      new Date(`${dateKey}T12:00:00Z`),
    );
  const placement = detail.schedulePlacement;
  if (placement?.kind === 'date-span') {
    return `${dateLabel(placement.startDate.toString())}–${dateLabel(placement.endDateExclusive.subtract({ days: 1 }).toString())} · ${locale.startsWith('it') ? 'Tutto il giorno' : 'All day'}`;
  }
  if (
    placement &&
    detail.startMinute === 0 &&
    detail.endMinute === 1440 &&
    placement.kind !== 'coarse-local-period'
  ) {
    const start =
      placement.kind === 'absolute'
        ? placement.startsAt
            .toZonedDateTimeISO(timeZone ?? 'UTC')
            .toPlainDateTime()
        : placement.startsLocalAt;
    const end =
      placement.kind === 'absolute'
        ? placement.endsAt
            .toZonedDateTimeISO(timeZone ?? 'UTC')
            .toPlainDateTime()
        : placement.endsLocalAt;
    const boundary = (value: Temporal.PlainDateTime) =>
      `${dateLabel(value.toPlainDate().toString())} ${value.toPlainTime().toString({ smallestUnit: 'minute' })}`;
    return `${boundary(start)} → ${boundary(end)}`;
  }
  const day = detail.dateKey
    ? `${formatDateWithCapitalizedMonth(
        new Intl.DateTimeFormat(locale, {
          weekday: 'long',
          day: 'numeric',
          month: 'long',
          ...(Number(detail.dateKey.slice(0, 4)) !== new Date().getFullYear()
            ? { year: 'numeric' }
            : {}),
          timeZone: 'UTC',
        }),
        new Date(`${detail.dateKey}T12:00:00Z`),
      ).replace(/^./, (letter) => letter.toLocaleUpperCase(locale))} · `
    : '';
  return `${day}${formatTimelineMinute(detail.startMinute)}–${formatTimelineMinute(detail.endMinute)}`;
}

/**
 * Inspector-only read projection: all accepted Activity interval Schedules,
 * never the technical envelope or planned child Sessions. No write semantics.
 */
function formatInspectorInterval(
  interval: ActivityScheduleInterval,
  locale: string,
  timeZone?: string,
): string | null {
  try {
    const zone = interval.instant
      ? (timeZone ?? interval.zoneId ?? 'UTC')
      : 'UTC';
    const display = (value: string) => {
      let instant: Date;
      if (interval.instant) {
        instant = new Date(value);
      } else {
        const local = Temporal.PlainDateTime.from(value);
        instant = new Date(
          Date.UTC(
            local.year,
            local.month - 1,
            local.day,
            local.hour,
            local.minute,
          ),
        );
      }
      if (!Number.isFinite(instant.getTime())) return null;
      return {
        day: formatDateWithCapitalizedMonth(
          new Intl.DateTimeFormat(locale, {
            day: 'numeric',
            month: 'short',
            year: 'numeric',
            timeZone: zone,
          }),
          instant,
        ),
        clock: new Intl.DateTimeFormat(locale, {
          hour: '2-digit',
          minute: '2-digit',
          hourCycle: 'h23',
          timeZone: zone,
        }).format(instant),
      };
    };
    const start = display(interval.start);
    const end = display(interval.end);
    if (!start || !end) return null;
    const ending =
      end.day === start.day ? end.clock : `${end.day} ${end.clock}`;
    return `${start.day} · ${start.clock}–${ending}`;
  } catch {
    return null;
  }
}

function inspectorIntervalRows(
  intervals: readonly ActivityScheduleInterval[],
  locale: string,
  timeZone?: string,
) {
  if (intervals.length < 2) return null;
  const labels = intervals.map((item) => ({
    ref: item.scheduleRef,
    order: item.order,
    label: formatInspectorInterval(item, locale, timeZone),
  }));
  // Refuse incomplete readback; do not claim an incomplete list is the plan.
  if (labels.some((item) => item.label === null)) return null;
  return (
    <ol
      className="timeline-inspector-intervals"
      aria-label="Intervalli dell’attività"
      tabIndex={labels.length > 4 ? 0 : undefined}
    >
      {labels.map((item) => (
        <li key={item.ref}>
          <span className="timeline-inspector-intervals__name">
            Intervallo {item.order}
          </span>
          <span className="timeline-inspector-intervals__time">
            {item.label}
          </span>
        </li>
      ))}
    </ol>
  );
}

export function EventDetailDialog(props: EventDetailDialogProps) {
  // Closing an Inspector ends its local editing session. Keep the mounted
  // dialog stable while it is open, but discard its state and pending effects
  // when the Timeline closes it (save, cancel, delete or move to Vault).
  return props.detail ? <OpenEventDetailDialog {...props} /> : null;
}

function OpenEventDetailDialog({
  detail,
  appearance,
  opener,
  anchorPoint,
  sessionSubject = null,
  responsibilitySubject = null,
  reminderScheduleRef = null,
  placementLockScheduleRef = null,
  locale = 'it-IT',
  timeZone,
  openActivityEdit = false,
  initialActivityEditScope,
  onActivitySaved,
  onActivityDeleted,
  onVaultMoved,
  onClose,
}: EventDetailDialogProps) {
  const { t } = useTranslation('common');
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);
  const editCloseRequestRef = useRef<(() => void) | null>(null);
  const eventEditCloseRequestRef = useRef<(() => void) | null>(null);
  const [inspectorReads] = useState(createInspectorSessionReads);
  const [editingProfile, setEditingProfile] = useState<ActivityProfile | null>(
    null,
  );
  const [eventEditorMode, setEventEditorMode] = useState<
    'profile' | 'series' | null
  >(null);
  const [activityEditScope, setActivityEditScope] = useState<
    'only_this' | 'this_and_following' | 'from_next'
  >('only_this');
  const [activityEditChoice, setActivityEditChoice] = useState<{
    profile: ActivityProfile;
    selectedProtection: RecurringProfileEditPreview['selectedProtection'];
  } | null>(null);
  const [inspectorPosition, setInspectorPosition] = useState({
    left: 12,
    top: 12,
  });
  const [toolbarTarget, setToolbarTarget] = useState<HTMLDivElement | null>(
    null,
  );
  // A Vault move is a replacement Inspector view, not a new section above
  // the current Session, Agenda, Objective and Timeline details.
  const reviewOwner = JSON.stringify([
    detail?.eventRef,
    detail?.occurrenceRef,
    sessionSubject?.ref,
    detail?.dateKey,
  ]);
  const [vaultReviewOwner, setVaultReviewOwner] = useState<string | null>(null);
  const vaultReviewActive = vaultReviewOwner === reviewOwner;
  if (vaultReviewOwner !== null && !vaultReviewActive)
    setVaultReviewOwner(null);
  const setVaultReviewActive = (active: boolean) =>
    setVaultReviewOwner(active ? reviewOwner : null);
  const [activityDetails, setActivityDetails] = useState<{
    ref: string;
    description: string | null;
    location: string | null;
  } | null>(null);
  const [eventDescriptionTarget, setEventDescriptionTarget] =
    useState<HTMLDivElement | null>(null);
  const activityRef =
    sessionSubject?.kind === 'activity' ? sessionSubject.ref : null;
  useEffect(() => {
    if (!activityRef || !openActivityEdit) return;
    let active = true;
    const activitySource = createRemoteActivityInspector();
    const recurringSource = createRemoteRecurringProfileEdit();
    void Promise.all([
      activitySource.get(activityRef),
      recurringSource.loadActivityContext(activityRef),
    ])
      .then(async ([profile, recurring]) => {
        if (!active) return;
        if (initialActivityEditScope) {
          setActivityEditScope(initialActivityEditScope);
          setEditingProfile(profile);
          return;
        }
        if (recurring === null) {
          setEditingProfile(profile);
          return;
        }
        const preview = await recurringSource.loadPreview(
          recurring,
          'only_this',
        );
        if (active) {
          setActivityEditChoice({
            profile,
            selectedProtection: preview.selectedProtection,
          });
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [activityRef, openActivityEdit, initialActivityEditScope]);
  const hasActivityActions = Boolean(onActivitySaved && onActivityDeleted);
  const showActivityProfile = useCallback((profile: ActivityProfile) => {
    setActivityDetails({
      ref: profile.activityRef,
      description: profile.description,
      location: profile.location,
    });
  }, []);
  useEffect(() => {
    // The toolbar already reads this profile. Read-only Inspectors have no toolbar.
    if (!activityRef || hasActivityActions) return;
    let active = true;
    void createRemoteActivityInspector()
      .get(activityRef)
      .then((profile) => {
        if (active) showActivityProfile(profile);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [activityRef, hasActivityActions, showActivityProfile]);
  const currentEditingProfile =
    editingProfile?.activityRef === sessionSubject?.ref ? editingProfile : null;

  const requestCloseCurrent = useCallback(() => {
    if (currentEditingProfile) editCloseRequestRef.current?.();
    else if (eventEditorMode) eventEditCloseRequestRef.current?.();
    else onClose();
  }, [currentEditingProfile, eventEditorMode, onClose]);

  useEffect(() => {
    if (!detail) return;
    const previousBody = document.body.style.overflow;
    const previousRoot = document.documentElement.style.overflow;
    document.body.style.overflow = 'hidden';
    document.documentElement.style.overflow = 'hidden';
    const siblings = Array.from(document.body.children).filter(
      (element) => !element.classList.contains('timeline-modal-backdrop'),
    );
    const previousInert = siblings.map((element) =>
      element.hasAttribute('inert'),
    );
    siblings.forEach((element) => element.setAttribute('inert', ''));
    return () => {
      document.body.style.overflow = previousBody;
      document.documentElement.style.overflow = previousRoot;
      siblings.forEach((element, index) => {
        if (!previousInert[index]) element.removeAttribute('inert');
      });
    };
  }, [detail]);

  useLayoutEffect(() => {
    if (!detail || currentEditingProfile || eventEditorMode || !opener) return;
    const updatePosition = () => {
      const anchor =
        opener.closest<HTMLElement>('[data-timeline-event]') ?? opener;
      const rect = anchor.getBoundingClientRect();
      const panel = dialogRef.current;
      const width = panel?.offsetWidth || Math.min(420, window.innerWidth - 24);
      const height = panel?.offsetHeight || 320;
      if (opener.closest('[data-timeline-all-day-item]')) {
        setInspectorPosition(
          positionDateLaneInspector(
            rect,
            { width: window.innerWidth, height: window.innerHeight },
            { width, height },
            anchorPoint,
          ),
        );
        return;
      }
      const gap = 12;
      const right = rect.right + gap;
      const left = rect.left - width - gap;
      const preferredLeft =
        right + width <= window.innerWidth - 12
          ? right
          : left >= 12
            ? left
            : right;
      setInspectorPosition({
        left: clamp(
          preferredLeft,
          12,
          Math.max(12, window.innerWidth - width - 12),
        ),
        top: clamp(
          rect.top,
          12,
          Math.max(12, window.innerHeight - height - 12),
        ),
      });
    };
    updatePosition();
    window.addEventListener('resize', updatePosition);
    const observer =
      typeof ResizeObserver === 'undefined' || !dialogRef.current
        ? null
        : new ResizeObserver(updatePosition);
    if (dialogRef.current) observer?.observe(dialogRef.current);
    return () => {
      window.removeEventListener('resize', updatePosition);
      observer?.disconnect();
    };
  }, [detail, opener, anchorPoint, currentEditingProfile, eventEditorMode]);

  // The parent supplies a new close callback on each refresh. Updating
  // keyboard handlers must not blur a field or trigger its draft write.
  useEffect(() => {
    closeButtonRef.current?.focus();
  }, [
    reviewOwner,
    detail?.realitySubject?.ref,
    currentEditingProfile?.activityRef,
    eventEditorMode,
  ]);

  useEffect(() => {
    if (!detail) {
      return;
    }
    const keydown = (event: globalThis.KeyboardEvent) => {
      if (
        event.target instanceof Element &&
        event.target.closest(
          '.timeline-recurring-edit-scope-dialog__backdrop, .timeline-delete-dialog__backdrop',
        )
      ) {
        return;
      }
      if (
        event.key === 'Escape' &&
        event.target instanceof Element &&
        event.target.closest(
          '.temporal-create-quick-reminder [aria-expanded="true"], .worlds [aria-expanded="true"]',
        )
      ) {
        return;
      }
      if (event.key === 'Escape') {
        event.preventDefault();
        requestCloseCurrent();
      } else if (event.key === 'Tab') {
        const activeReview = dialogRef.current?.querySelector(
          '.timeline-recurring-series-review__dialog',
        );
        const focusable = Array.from(
          (activeReview ?? dialogRef.current)?.querySelectorAll<HTMLElement>(
            'button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
          ) ?? [],
        ).filter((element) =>
          dialogRef.current
            ? isVisibleModalControl(element, dialogRef.current)
            : false,
        );
        if (focusable.length === 0) {
          return;
        }
        event.preventDefault();
        const activeIndex = focusable.indexOf(
          document.activeElement as HTMLElement,
        );
        const offset = event.shiftKey ? -1 : 1;
        const nextIndex =
          (activeIndex + offset + focusable.length) % focusable.length;
        focusable[nextIndex]?.focus();
      }
    };
    document.addEventListener('keydown', keydown, true);
    return () => {
      document.removeEventListener('keydown', keydown, true);
    };
  }, [detail, requestCloseCurrent]);

  const isOpen = detail !== null;
  useEffect(() => {
    if (!isOpen) return;
    return () => opener?.focus({ preventScroll: true });
  }, [isOpen, opener]);

  if (!detail) {
    return null;
  }

  const groupLabel = appearance?.groupLabel ?? detail.groupLabel;
  const accentColorCode = appearance
    ? appearance.accentColorCode
    : (detail.accentColorCode ?? null);
  const area =
    groupLabel &&
    groupLabel !== LEGACY_UNASSIGNED_GROUP &&
    groupLabel !== 'Senza Area' ? (
      <section className="timeline-event-modal__life-area" aria-label="Area">
        <h4>Area</h4>
        <p className="timeline-event-modal__group" title={groupLabel}>
          <span
            className="timeline-event-modal__life-area-dot"
            aria-hidden="true"
          />
          {groupLabel}
        </p>
      </section>
    ) : null;
  const worldSubject = detail.occurrenceRef ?? activityRef ?? detail.eventRef;
  const lifeAreaSection = (
    <>
      {area}
      {worldSubject && !currentEditingProfile && !eventEditorMode ? (
        <InspectorWorlds
          kind={
            detail.occurrenceRef
              ? 'occurrence'
              : activityRef
                ? 'activity'
                : 'event'
          }
          subject={worldSubject}
        />
      ) : null}
    </>
  );

  return createPortal(
    <div
      className={`timeline-modal-backdrop is-open${currentEditingProfile || eventEditorMode ? '' : ' timeline-modal-backdrop--inspector'}`}
      role="presentation"
      onPointerDown={(event: ReactPointerEvent<HTMLDivElement>) => {
        if (event.currentTarget === event.target) {
          requestCloseCurrent();
        }
      }}
    >
      <div
        ref={dialogRef}
        className={`timeline-event-modal${currentEditingProfile || eventEditorMode ? ' timeline-event-modal--edit' : ' timeline-event-modal--inspector'}${eventEditorMode ? ' timeline-event-modal--event-edit' : ''}${vaultReviewActive && !currentEditingProfile && !eventEditorMode ? ' timeline-event-modal--vault-review' : ''}`}
        style={
          currentEditingProfile || eventEditorMode
            ? undefined
            : {
                ...inspectorPosition,
                ...(accentColorCode
                  ? ({
                      '--timeline-inspector-accent': accentColorCode,
                    } as CSSProperties)
                  : {}),
              }
        }
        role="dialog"
        aria-modal="true"
        aria-labelledby="timeline-event-dialog-title"
      >
        <div className="timeline-event-modal__header">
          <div className="timeline-event-modal__header-actions">
            {currentEditingProfile ||
            eventEditorMode ? null : placementLockScheduleRef ===
              null ? null : (
              <PlacementLockControls
                key={placementLockScheduleRef}
                scheduleRef={placementLockScheduleRef}
                variant="icon"
              />
            )}
            {currentEditingProfile || eventEditorMode ? null : (
              <div
                ref={setToolbarTarget}
                className="timeline-event-modal__owner-actions"
              />
            )}
            <TemporalPanelCloseButton
              buttonRef={closeButtonRef}
              label={
                currentEditingProfile
                  ? 'Torna all’Inspector'
                  : 'Chiudi Inspector'
              }
              onClick={requestCloseCurrent}
            />
          </div>
        </div>
        <div className="timeline-event-modal__title-row">
          <h3
            id="timeline-event-dialog-title"
            className="timeline-event-modal__title"
            title={detail.title}
          >
            {!currentEditingProfile && !eventEditorMode ? (
              <TemporalKindMarker
                kind={detail.presentationKind ?? detail.ownerKind ?? 'event'}
              />
            ) : null}
            <span className="timeline-event-modal__title-text">
              {currentEditingProfile
                ? 'Modifica attività'
                : eventEditorMode
                  ? 'Modifica evento'
                  : detail.title}
            </span>
          </h3>
          {!currentEditingProfile &&
          !eventEditorMode &&
          sessionSubject?.kind === 'activity' ? (
            <ActivitySessionCardControls
              activityRef={sessionSubject.ref}
              label={detail.title}
              variant="inspector"
              showPlanned={false}
              locale={locale}
              {...(timeZone ? { timeZone } : {})}
            />
          ) : null}
        </div>
        {currentEditingProfile && activityEditScope !== 'only_this' ? (
          <RecurringActivitySeriesEditor
            activityRef={currentEditingProfile.activityRef}
            scope={activityEditScope}
            closeRequestRef={editCloseRequestRef}
            onSaved={() => {
              onActivitySaved?.(currentEditingProfile);
              onClose();
            }}
            onCancel={() => setEditingProfile(null)}
          />
        ) : currentEditingProfile ? (
          <ActivityEditPanel
            key={`${currentEditingProfile.activityRef}:${currentEditingProfile.revision}`}
            profile={currentEditingProfile}
            initialScope={activityEditScope}
            {...(timeZone ? { timeZone } : {})}
            closeRequestRef={editCloseRequestRef}
            onSaved={(saved) => {
              // Saving can move a date-lane entry into an hourly card (or
              // vice versa). Never return to an Inspector anchored to the
              // obsolete card; the refreshed Timeline is the destination.
              onActivitySaved?.(saved);
              onClose();
            }}
            onCancel={() => setEditingProfile(null)}
          />
        ) : (
          <>
            {sessionSubject?.kind === 'activity' &&
            onActivitySaved &&
            onActivityDeleted ? (
              <ActivityInspectorActions
                inspectorReads={inspectorReads}
                onProfileLoaded={showActivityProfile}
                toolbarTarget={toolbarTarget}
                onVaultReviewChange={setVaultReviewActive}
                activityRef={sessionSubject.ref}
                subitemsCount={detail.subitemsCount ?? 0}
                recurringOccurrenceRef={detail.occurrenceRef ?? null}
                itemTitle={detail.title}
                scheduleLabel={detailScheduleLabel(detail, locale, timeZone)}
                {...(timeZone ? { timeZone } : {})}
                onEdit={(profile, scope) => {
                  setActivityEditScope(scope);
                  setEditingProfile(profile);
                }}
                onCancelScope={onClose}
                onSessionSaved={onClose}
                onDeleted={onActivityDeleted}
                {...(onVaultMoved ? { onVaultMoved } : {})}
                onDuplicate={(seed) => {
                  onClose();
                  requestTemporalCreateDuplicate(seed);
                }}
              />
            ) : null}
            {sessionSubject?.kind === 'activity' ? (
              <ActivityPlannedSessionsCardDetail
                inspectorReads={inspectorReads}
                activityRef={sessionSubject.ref}
                visible
                locale={locale}
                {...(timeZone ? { timeZone } : {})}
                renderInspectorLeading={(intervals) => (
                  <>
                    <div className="timeline-event-modal__schedule-row">
                      {inspectorIntervalRows(intervals, locale, timeZone) ?? (
                        <p className="timeline-event-modal__time">
                          {detailScheduleLabel(detail, locale, timeZone)}
                        </p>
                      )}
                    </div>
                    {lifeAreaSection}
                  </>
                )}
              />
            ) : (
              <>
                <div className="timeline-event-modal__schedule-row">
                  <p className="timeline-event-modal__time">
                    {detailScheduleLabel(detail, locale, timeZone)}
                  </p>
                </div>
                {detail.ownerKind === 'event' && detail.eventRef ? (
                  <TimelineEventAgendaEditor
                    eventRef={detail.eventRef}
                    {...(detail.occurrenceRef
                      ? { occurrenceRef: detail.occurrenceRef }
                      : {})}
                    readOnly
                    hideWhenEmpty
                    showDescription
                    afterAgenda={lifeAreaSection}
                    descriptionTarget={eventDescriptionTarget}
                  />
                ) : (
                  lifeAreaSection
                )}
              </>
            )}
            {sessionSubject?.kind === 'occurrence' ? (
              <TimelineInspectorOccurrenceSession
                occurrenceRef={sessionSubject.ref}
                label={detail.title}
              />
            ) : null}
            {detail.ownerKind === 'event' && detail.eventRef ? (
              <>
                {detail.eventPlacement ? (
                  <EventInspectorActions
                    toolbarTarget={toolbarTarget}
                    onVaultReviewChange={setVaultReviewActive}
                    closeRequestRef={eventEditCloseRequestRef}
                    onEditorStateChange={setEventEditorMode}
                    eventRef={detail.eventRef}
                    itemTitle={detail.title}
                    scheduleLabel={detailScheduleLabel(
                      detail,
                      locale,
                      timeZone,
                    )}
                    occurrenceRef={detail.occurrenceRef ?? null}
                    scheduleRef={detail.eventScheduleRef ?? null}
                    placementMaterialStateRef={
                      detail.eventPlacementMaterialStateRef ?? null
                    }
                    placement={detail.eventPlacement}
                    onCancelScope={onClose}
                    onSaved={onClose}
                    {...(onVaultMoved ? { onVaultMoved } : {})}
                    onDuplicate={(seed) => {
                      onClose();
                      requestTemporalCreateDuplicate(seed);
                    }}
                  />
                ) : null}
              </>
            ) : null}
            {detail.ownerKind === undefined ? (
              <div className="timeline-event-ai-note">
                {t(($) => $.common.home.timeline.detail.aiNote)}
              </div>
            ) : null}
            {reminderScheduleRef === null ? null : (
              <ScheduleReminderControls
                key={reminderScheduleRef}
                scheduleRef={reminderScheduleRef}
                hideWhenAbsent
              />
            )}
            {detail.realitySubject === undefined ? null : (
              <TimelineInspectorReality
                kind={detail.realitySubject.kind}
                subjectRef={detail.realitySubject.ref}
                eventRef={detail.eventRef}
              />
            )}
            {detail.ownerKind === 'event' && detail.eventRef ? (
              <TimelineEventParticipation
                eventRef={detail.eventRef}
                occurrenceRef={detail.occurrenceRef ?? null}
              />
            ) : null}
            {responsibilitySubject === null ? null : (
              <div className="timeline-event-modal__actions">
                <ResponsibilityControls
                  kind={responsibilitySubject.kind}
                  subjectRef={responsibilitySubject.ref}
                  hideWhenEmpty
                />
              </div>
            )}
            {detail.contextLabel ? (
              <section
                className="timeline-event-modal__context"
                aria-label="Contesto"
              >
                <h4>Contesto</h4>
                <div className="timeline-event-modal__description-body">
                  <p>{detail.contextLabel}</p>
                </div>
              </section>
            ) : null}
            {activityRef &&
            activityDetails?.ref === activityRef &&
            activityDetails.location?.trim() ? (
              <section
                className="timeline-event-modal__location"
                aria-label="Località"
              >
                <h4>Località</h4>
                <div className="timeline-event-modal__description-body">
                  <p>{activityDetails.location}</p>
                </div>
              </section>
            ) : null}
            {activityRef &&
            activityDetails?.ref === activityRef &&
            activityDetails.description?.trim() ? (
              <section
                className="timeline-event-modal__description"
                aria-label="Descrizione"
              >
                <h4>Descrizione</h4>
                <div className="timeline-event-modal__description-body">
                  <p>{activityDetails.description}</p>
                </div>
              </section>
            ) : null}
            {detail.ownerKind === 'event' && detail.eventRef ? (
              <div ref={setEventDescriptionTarget} />
            ) : null}
          </>
        )}
        {activityEditChoice ? (
          <RecurringEditScopeDialog
            subjectLabel="attività"
            selectedProtection={activityEditChoice.selectedProtection}
            onOnlyThis={() => {
              setActivityEditScope('only_this');
              setEditingProfile(activityEditChoice.profile);
              setActivityEditChoice(null);
            }}
            onFollowing={() => {
              setActivityEditScope(
                activityEditChoice.selectedProtection
                  ? 'from_next'
                  : 'this_and_following',
              );
              setEditingProfile(activityEditChoice.profile);
              setActivityEditChoice(null);
            }}
            onCancel={() => {
              setActivityEditChoice(null);
              onClose();
            }}
          />
        ) : null}
      </div>
    </div>,
    document.body,
  );
}

type UndoToastProps = Readonly<{
  visible: boolean;
  message: string;
  onUndo: () => void;
}>;

export function UndoToast({ visible, message, onUndo }: UndoToastProps) {
  const { t } = useTranslation('common');
  return (
    <div
      className={`timeline-move-toast${visible ? ' is-on' : ''}`}
      role="status"
      aria-live="polite"
      aria-hidden={!visible}
    >
      <span>{message}</span>
      <button type="button" onClick={onUndo} tabIndex={visible ? 0 : -1}>
        {t(($) => $.common.home.timeline.undo)}
      </button>
    </div>
  );
}

/** Read the same effective Area/item appearance shown by the Timeline card. */
export function inspectorAppearanceForEvent(
  event: TimelineEvent,
  groups: readonly TimelineGroup[],
): TimelineInspectorAppearance {
  const group = groups.find((candidate) => candidate.id === event.groupId);
  const basis = event.canonicalBasis;
  const itemKey =
    basis?.kind === 'scheduled-activity'
      ? `activity:${basis.activityRef}`
      : basis?.kind === 'scheduled-event'
        ? `event:${basis.eventRef}`
        : basis?.kind === 'scheduled-occurrence'
          ? `${basis.sourceKind}:${basis.sourceNativeRef}`
          : null;
  const assignedArea =
    group &&
    group.id !== LEGACY_UNASSIGNED_GROUP &&
    group.label !== 'Senza Area';
  return {
    groupLabel: group?.label ?? event.groupId,
    accentColorCode: assignedArea
      ? (group.colorCode ?? event.appearanceColorCode ?? null)
      : (event.appearanceColorCode ??
        (itemKey ? group?.itemColorCodes?.[itemKey] : undefined) ??
        null),
  };
}

export function detailFromEvent(
  event: TimelineEvent,
  groups: readonly TimelineGroup[],
  dateKey?: string,
): TimelineDetail {
  const appearance = inspectorAppearanceForEvent(event, groups);
  const ownerKind =
    event.canonicalBasis?.kind === 'scheduled-event'
      ? ('event' as const)
      : event.canonicalBasis?.kind === 'scheduled-occurrence' &&
          event.canonicalBasis.sourceKind === 'event'
        ? ('event' as const)
        : event.canonicalBasis?.kind === 'scheduled-activity'
          ? ('activity' as const)
          : undefined;
  const eventRef =
    event.canonicalBasis?.kind === 'scheduled-event'
      ? event.canonicalBasis.eventRef
      : event.canonicalBasis?.kind === 'scheduled-occurrence' &&
          event.canonicalBasis.sourceKind === 'event'
        ? event.canonicalBasis.sourceNativeRef
        : undefined;
  const realitySubject =
    event.canonicalBasis?.kind === 'scheduled-activity'
      ? Object.freeze({
          kind: 'activity' as const,
          ref: event.canonicalBasis.activityRef,
        })
      : event.canonicalBasis?.kind === 'scheduled-event'
        ? Object.freeze({
            kind: 'event' as const,
            ref: event.canonicalBasis.eventRef,
          })
        : event.canonicalBasis?.kind === 'scheduled-occurrence'
          ? Object.freeze({
              kind: 'occurrence' as const,
              ref: event.canonicalBasis.occurrenceRef,
            })
          : undefined;
  const base: TimelineDetail = {
    title: event.title,
    startMinute: event.startMinute,
    endMinute: event.endMinute,
    groupLabel: appearance.groupLabel,
    ...(dateKey ? { dateKey } : {}),
    ...(appearance.accentColorCode
      ? { accentColorCode: appearance.accentColorCode }
      : {}),
    ...(ownerKind === undefined ? {} : { ownerKind }),
    ...(event.canonicalBasis
      ? { presentationKind: timelineCardIdentity(event.canonicalBasis).kind }
      : {}),
    ...(eventRef === undefined ? {} : { eventRef }),
    ...(ownerKind === 'event' &&
    (event.canonicalBasis?.kind === 'scheduled-event' ||
      (event.canonicalBasis?.kind === 'scheduled-occurrence' &&
        event.canonicalBasis.sourceKind === 'event'))
      ? {
          eventScheduleRef: event.canonicalBasis.scheduleRef,
          eventPlacementMaterialStateRef:
            event.canonicalBasis.placementMaterialStateRef,
        }
      : {}),
    ...(event.canonicalBasis?.kind === 'scheduled-occurrence'
      ? { occurrenceRef: event.canonicalBasis.occurrenceRef }
      : {}),
    ...(event.canonicalBasis?.kind === 'scheduled-event' ||
    (event.canonicalBasis?.kind === 'scheduled-occurrence' &&
      event.canonicalBasis.sourceKind === 'event')
      ? { eventPlacement: event.canonicalBasis.placement }
      : {}),
    ...(event.canonicalBasis
      ? { schedulePlacement: event.canonicalBasis.placement }
      : {}),
    ...(realitySubject === undefined ? {} : { realitySubject }),
  };
  return event.subitems?.length
    ? { ...base, subitemsCount: event.subitems.length }
    : base;
}

export function detailFromSubitem(
  event: TimelineEvent,
  subitem: string,
  groups: readonly TimelineGroup[],
  parentLabel: string,
  dateKey?: string,
): TimelineDetail {
  const appearance = inspectorAppearanceForEvent(event, groups);
  return {
    title: subitem,
    startMinute: event.startMinute,
    endMinute: event.endMinute,
    groupLabel: appearance.groupLabel,
    contextLabel: `${parentLabel} ${event.title}`,
    ...(dateKey ? { dateKey } : {}),
    ...(appearance.accentColorCode
      ? { accentColorCode: appearance.accentColorCode }
      : {}),
  };
}

export function parseCalendarDateKey(value: string): PlainDate {
  return parseTimelineDate(value);
}
