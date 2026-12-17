import {
  serializeRecordingDeletions,
  type SessionRecordingDeletions,
} from '../../../temporal/session-recording-deletions';
import { UnsavedChangesDialog } from './unsaved-changes-dialog';
import { Temporal } from '@dante/time';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

import { createWebFetch } from '../../../../platform/api/web-fetch';
import { createInspectorSessionReads } from '../../../temporal/activity-card-reads';
import { createRemoteActivityInspector } from '../../../temporal/remote-activity-inspector';
import { SessionAttemptDeleteDialog } from './session-attempt-delete-dialog';
import { TimeControl } from '../../../temporal-create/ui/temporal-create-core-u2';
import { TemporalCreateDatePicker } from '../../../temporal-create/ui/temporal-create-date-picker';
import {
  nextFactualInterval,
  normalizeSessionBoundary,
  SESSION_MINUTE_MS,
  sessionSlot,
  type SessionBoundary,
  type SessionSpan,
} from './session-recording-time-rules';
import {
  parsePlannedSessions,
  type PlannedSessionStructure,
} from '../../../temporal/activity-planned-sessions-card-detail';
import './activity-session-recording-editor.css';
import '../../../temporal-create/ui/temporal-create-u1.css';
import '../../../temporal-create/ui/temporal-create-core-u2.css';
import '../../../temporal-create/ui/temporal-create-date-picker.css';

type Pause = { started_at: string; ended_at: string | null };
type Attempt = {
  session_ref: string;
  planned_schedule_ref: string | null;
  timing_material_state_ref: string;
  started_at: string;
  ended_at: string | null;
  pause_ranges: Pause[];
};
type Row = {
  key: string;
  plannedRef: string | null;
  name: string;
  attempt: Attempt | null;
};
type ActiveInterval = {
  id?: string;
  start: string;
  end: string;
  startChoice: ClockChoice;
  endChoice: ClockChoice;
};
type Draft = { intervals: ActiveInterval[] };
type ClockChoice = 'reject' | 'earlier' | 'later';
type Issue = Readonly<{
  field: string;
  message: string;
  boundary?: SessionBoundary;
}>;

function webFetch(path: string, init?: RequestInit): Promise<Response> {
  return createWebFetch(globalThis.fetch)(path, init);
}

function local(instant: string, zone: string): string {
  return Temporal.Instant.from(instant)
    .toZonedDateTimeISO(zone)
    .toPlainDateTime()
    .toString({ smallestUnit: 'second' });
}

function limitLabel(value: number, reference: number, zone: string): string {
  const clock = local(new Date(value).toISOString(), zone);
  const date = local(new Date(reference).toISOString(), zone);
  return clock.slice(0, 10) === date.slice(0, 10)
    ? clock.slice(11, 16)
    : clock.slice(0, 16).replace('T', ' ');
}

function noRoomAfterPrevious(
  index: number,
  maximum: number,
  previousEnd: number,
  zone: string,
): string {
  return (
    'Per l’intervallo ' +
    (index + 1) +
    ' servono 1 min di pausa e 1 min di durata: termina l’intervallo ' +
    index +
    ' entro le ' +
    limitLabel(maximum - 2 * SESSION_MINUTE_MS, previousEnd, zone) +
    '.'
  );
}

function futureRecordingIssue(
  index: number,
  interval: ActiveInterval,
  zone: string,
  now: number,
): Issue | null {
  const maximum = Math.floor(now / SESSION_MINUTE_MS) * SESSION_MINUTE_MS;
  for (const boundary of ['start', 'end'] as const) {
    if (!interval[boundary].slice(11, 16)) continue;
    try {
      const value = Temporal.Instant.from(
        instant(
          interval[boundary],
          zone,
          boundary === 'start' ? interval.startChoice : interval.endChoice,
        ),
      ).epochMilliseconds;
      if (value + (boundary === 'start' ? SESSION_MINUTE_MS : 0) > maximum)
        return {
          field: 'interval-' + index,
          boundary,
          message:
            'Non puoi registrare nel futuro. Fine massima: ' +
            limitLabel(maximum, value, zone) +
            '.',
        };
    } catch {
      /* Let the existing date/DST validation report malformed clocks. */
    }
  }
  return null;
}

function ambiguous(value: string, zone: string): boolean {
  if (!value) return false;
  try {
    const plain = Temporal.PlainDateTime.from(value);
    const earlier = plain.toZonedDateTime(zone, { disambiguation: 'earlier' });
    const later = plain.toZonedDateTime(zone, { disambiguation: 'later' });
    return (
      earlier.toPlainDateTime().equals(plain) &&
      later.toPlainDateTime().equals(plain) &&
      !earlier.toInstant().equals(later.toInstant())
    );
  } catch {
    return false;
  }
}

function choiceFor(value: string, zone: string): ClockChoice {
  const clock = local(value, zone);
  if (!ambiguous(clock, zone)) return 'reject';
  const first = Temporal.PlainDateTime.from(clock)
    .toZonedDateTime(zone, { disambiguation: 'earlier' })
    .toInstant();
  return first.equals(Temporal.Instant.from(value)) ? 'earlier' : 'later';
}

function instant(value: string, zone: string, choice: ClockChoice): string {
  if (ambiguous(value, zone) && choice === 'reject')
    throw new Error('Scegli prima/seconda ora.');
  return Temporal.PlainDateTime.from(value)
    .toZonedDateTime(zone, { disambiguation: choice })
    .toInstant()
    .toString();
}

function draftFrom(attempt: Attempt | null, zone: string): Draft {
  if (attempt?.ended_at) {
    const sessionRef = attempt.session_ref;
    return {
      intervals: activeSlices(
        attempt.started_at,
        attempt.ended_at,
        attempt.pause_ranges,
      ).map(({ start, end }, index) => {
        const startInstant = new Date(start).toISOString();
        const endInstant = new Date(end).toISOString();
        return {
          id: sessionRef + ':' + index,
          start: local(startInstant, zone),
          end: local(endInstant, zone),
          startChoice: choiceFor(startInstant, zone),
          endChoice: choiceFor(endInstant, zone),
        };
      }),
    };
  }
  return {
    intervals: [
      {
        id: 'initial',
        start: local(
          Temporal.Now.instant().subtract({ minutes: 30 }).toString(),
          zone,
        ).slice(0, 16),
        end: local(Temporal.Now.instant().toString(), zone).slice(0, 16),
        startChoice: 'reject',
        endChoice: 'reject',
      },
    ],
  };
}

function IntervalFields({
  interval,
  index,
  zone,
  fieldPath,
  issue,
  onChange,
  onRemove,
  onBoundaryCommit,
  actions,
}: Readonly<{
  interval: ActiveInterval;
  index: number;
  zone: string;
  fieldPath: string;
  issue: Issue | null;
  actions?: ReactNode;
  onChange: (interval: ActiveInterval) => void;
  onRemove?: (() => void) | undefined;
  onBoundaryCommit?:
    ((boundary: SessionBoundary) => string | undefined) | undefined;
}>) {
  const label = `Intervallo ${index + 1}`;
  const invalid = issue?.field === `interval-${index}`;
  const startInvalid = invalid && issue?.boundary === 'start';
  const endInvalid = invalid && issue?.boundary === 'end';
  const patch = (field: keyof ActiveInterval, value: string) =>
    onChange({ ...interval, [field]: value });
  return (
    <div
      className="timeline-session-editor__interval"
      data-invalid={invalid || undefined}
      onClickCapture={(event) => {
        if (
          !(event.target instanceof Element) ||
          !event.target.closest('.temporal-create-date-picker__trigger')
        )
          return;
        const intervalRoot = event.currentTarget;
        window.requestAnimationFrame?.(() => {
          // The picker lives inside our fixed-height scrolling region.
          // Scroll it into view rather than letting the footer clip it.
          const popover = intervalRoot.querySelector<HTMLElement>(
            '.temporal-create-date-picker__popover',
          );
          if (popover && typeof popover.scrollIntoView === 'function') {
            popover.scrollIntoView({ block: 'nearest', inline: 'nearest' });
          }
        });
      }}
    >
      <div className="timeline-session-editor__interval-heading">
        <span className="timeline-session-editor__interval-label">{label}</span>
        {actions}
      </div>
      <div className="timeline-session-editor__interval-fields temporal-schedule-time-grid">
        <TemporalCreateDatePicker
          label={`${label} · Data inizio`}
          locale="it"
          value={interval.start.slice(0, 10)}
          onChange={(date) => {
            onChange({
              ...interval,
              start: `${date}T${interval.start.slice(11)}`,
              startChoice: 'reject',
            });
            queueMicrotask(() => onBoundaryCommit?.('start'));
          }}
        />
        <TimeControl
          label={`${label} · Inizio`}
          value={interval.start.slice(11, 16)}
          allowEmpty={!interval.start.slice(11, 16)}
          onCommit={() => onBoundaryCommit?.('start')}
          dataPath={fieldPath + '.' + index + '.start'}
          invalid={startInvalid}
          zoneId={zone}
          onChange={(time) =>
            onChange({
              ...interval,
              start: `${interval.start.slice(0, 10)}T${time}:00`,
              startChoice: 'reject',
            })
          }
        />
        <span className="timeline-session-editor__arrow" aria-hidden="true">
          →
        </span>
        <TimeControl
          label={`${label} · Fine`}
          value={interval.end.slice(11, 16)}
          allowEmpty={!interval.end.slice(11, 16)}
          onCommit={() => onBoundaryCommit?.('end')}
          dataPath={fieldPath + '.' + index + '.end'}
          invalid={endInvalid}
          zoneId={zone}
          onChange={(time) =>
            onChange({
              ...interval,
              end: `${interval.end.slice(0, 10)}T${time}:00`,
              endChoice: 'reject',
            })
          }
        />
        <TemporalCreateDatePicker
          label={`${label} · Data fine`}
          align="end"
          locale="it"
          value={interval.end.slice(0, 10)}
          onChange={(date) => {
            onChange({
              ...interval,
              end: `${date}T${interval.end.slice(11)}`,
              endChoice: 'reject',
            });
            queueMicrotask(() => onBoundaryCommit?.('end'));
          }}
        />
        {onRemove ? (
          <button
            className="timeline-session-editor__remove"
            type="button"
            aria-label={`Rimuovi intervallo ${index + 1}`}
            onClick={onRemove}
          >
            ×
          </button>
        ) : null}
      </div>
      {ambiguous(interval.start, zone) ? (
        <label>
          {label} · Inizio nel cambio d’ora
          <select
            aria-label={`${label} · Inizio · occorrenza dell’ora`}
            required
            value={interval.startChoice}
            onChange={(event) => patch('startChoice', event.target.value)}
          >
            <option value="reject" disabled>
              Scegli quale ora
            </option>
            <option value="earlier">Prima volta</option>
            <option value="later">Seconda volta</option>
          </select>
        </label>
      ) : null}
      {ambiguous(interval.end, zone) ? (
        <label>
          {label} · Fine nel cambio d’ora
          <select
            aria-label={`${label} · Fine · occorrenza dell’ora`}
            required
            value={interval.endChoice}
            onChange={(event) => patch('endChoice', event.target.value)}
          >
            <option value="reject" disabled>
              Scegli quale ora
            </option>
            <option value="earlier">Prima volta</option>
            <option value="later">Seconda volta</option>
          </select>
        </label>
      ) : null}
    </div>
  );
}

type ResolvedInterval = { start: number; end: number };

function resolveIntervals(draft: Draft, zone: string): ResolvedInterval[] {
  return draft.intervals.map((interval) => ({
    start: Temporal.Instant.from(
      instant(interval.start, zone, interval.startChoice),
    ).epochMilliseconds,
    end: Temporal.Instant.from(instant(interval.end, zone, interval.endChoice))
      .epochMilliseconds,
  }));
}

function intervalFromMillis(
  start: number,
  end: number,
  zone: string,
  id: string = crypto.randomUUID(),
): ActiveInterval {
  const startInstant = new Date(start).toISOString();
  const endInstant = new Date(end).toISOString();
  return {
    id,
    start: local(startInstant, zone),
    end: local(endInstant, zone),
    startChoice: choiceFor(startInstant, zone),
    endChoice: choiceFor(endInstant, zone),
  };
}

function intervalUnconfigured(
  date: string,
  zone: string,
  earliest?: number,
): ActiveInterval {
  const day =
    date || local(Temporal.Now.instant().toString(), zone).slice(0, 10);
  return {
    id: crypto.randomUUID(),
    start:
      earliest === undefined
        ? day + 'T'
        : local(new Date(earliest).toISOString(), zone),
    end:
      (earliest === undefined
        ? day
        : local(new Date(earliest).toISOString(), zone).slice(0, 10)) + 'T',
    startChoice:
      earliest === undefined
        ? 'reject'
        : choiceFor(new Date(earliest).toISOString(), zone),
    endChoice: 'reject',
  };
}

function nextInterval(draft: Draft, zone: string): ActiveInterval {
  const last = draft.intervals.at(-1);
  const date = last?.end.slice(0, 10) ?? '';
  if (!last) return intervalUnconfigured(date, zone);
  try {
    const previousEnd = Temporal.Instant.from(
      instant(last.end, zone, last.endChoice),
    ).epochMilliseconds;
    const earliest = previousEnd + SESSION_MINUTE_MS;
    if (
      draft.intervals.some(
        (item) => !item.start.slice(11, 16) || !item.end.slice(11, 16),
      )
    )
      return intervalUnconfigured(date, zone, earliest);
    const previousStart = Temporal.Instant.from(
      instant(last.start, zone, last.startChoice),
    ).epochMilliseconds;
    if (previousEnd <= previousStart)
      return intervalUnconfigured(date, zone, earliest);
    const next = nextFactualInterval({
      previousEnd,
      now: Temporal.Now.instant().epochMilliseconds,
    });
    return next
      ? intervalFromMillis(next.start, next.end, zone)
      : intervalUnconfigured(date, zone, earliest);
  } catch {
    return intervalUnconfigured(date, zone);
  }
}

function SessionSegmentPreview({
  draft,
  zone,
}: Readonly<{ draft: Draft; zone: string }>) {
  if (
    draft.intervals.some(
      (item) => !item.start.slice(11, 16) || !item.end.slice(11, 16),
    )
  )
    return null;
  let ranges: ResolvedInterval[];
  try {
    ranges = resolveIntervals(draft, zone);
  } catch {
    return null;
  }
  if (
    !ranges.length ||
    ranges.some(
      (range, index) =>
        range.end <= range.start ||
        (index > 0 && range.start <= ranges[index - 1]!.end),
    )
  )
    return null;
  const start = ranges[0]!.start;
  const end = ranges.at(-1)!.end;
  const activeMinutes = Math.round(
    ranges.reduce((total, range) => total + range.end - range.start, 0) / 60000,
  );
  return (
    <div
      className="timeline-session-editor__preview"
      aria-label={`Tempo attivo ${activeMinutes} minuti; ${ranges.length - 1} pause`}
    >
      <div className="timeline-session-editor__track" aria-hidden="true">
        {ranges.map((range, index) => (
          <span
            key={index}
            className="is-active"
            style={{
              left: `${((range.start - start) / (end - start)) * 100}%`,
              width: `${((range.end - range.start) / (end - start)) * 100}%`,
            }}
          />
        ))}
      </div>
      <span>
        Tempo attivo {Math.floor(activeMinutes / 60)} h{' '}
        {String(activeMinutes % 60).padStart(2, '0')} min · {ranges.length - 1}{' '}
        {ranges.length === 2 ? 'pausa' : 'pause'}
      </span>
    </div>
  );
}

function activeSlices(
  start: string,
  end: string,
  pauses: readonly Pause[],
): Array<{ start: number; end: number }> {
  const result: Array<{ start: number; end: number }> = [];
  let cursor = Date.parse(start);
  for (const pause of pauses) {
    const pauseStart = Date.parse(pause.started_at);
    if (pauseStart > cursor) result.push({ start: cursor, end: pauseStart });
    cursor = Date.parse(pause.ended_at ?? end);
  }
  if (cursor < Date.parse(end))
    result.push({ start: cursor, end: Date.parse(end) });
  return result;
}

function validateDraft(
  row: Row,
  draft: Draft,
  zone: string,
  main: Pick<Attempt, 'started_at' | 'ended_at' | 'pause_ranges'> | null,
  children: readonly Pick<
    Attempt,
    'started_at' | 'ended_at' | 'pause_ranges'
  >[],
): Issue | null {
  if (!draft.intervals.length || draft.intervals.length > 100)
    return {
      field: 'interval-0',
      message: 'Sono ammessi da 1 a 100 intervalli.',
    };
  const ranges: ResolvedInterval[] = [];
  for (const [index, interval] of draft.intervals.entries()) {
    const field = `interval-${index}`;
    const future = futureRecordingIssue(
      index,
      interval,
      zone,
      Temporal.Now.instant().epochMilliseconds,
    );
    if (future) return future;
    if (!interval.start.slice(11, 16) || !interval.end.slice(11, 16))
      return {
        field,
        boundary: !interval.start.slice(11, 16) ? 'start' : 'end',
        message: !interval.start.slice(11, 16)
          ? 'Inizio mancante.'
          : 'Fine mancante.',
      };
    try {
      const [resolved] = resolveIntervals({ intervals: [interval] }, zone);
      if (!resolved) throw new Error('Orario non valido.');

      const now = Temporal.Now.instant().epochMilliseconds;
      const previous = ranges.at(-1) ?? null;
      const slot = sessionSlot({ previous, now });
      if (previous && slot.min + SESSION_MINUTE_MS > slot.max)
        return {
          field,
          boundary: 'start',
          message: noRoomAfterPrevious(index, slot.max, previous.end, zone),
        };
      if (resolved.end > now)
        return {
          field,
          boundary: 'end',
          message:
            'Fine massima: ' +
            local(
              new Date(
                Math.floor(
                  Temporal.Now.instant().epochMilliseconds / SESSION_MINUTE_MS,
                ) * SESSION_MINUTE_MS,
              ).toISOString(),
              zone,
            ).slice(11, 16),
        };
      if (
        ranges.length &&
        resolved.start < ranges.at(-1)!.end + SESSION_MINUTE_MS
      )
        return {
          field,
          boundary: 'start',
          message:
            'Inizio minimo: ' +
            local(
              new Date(ranges.at(-1)!.end + SESSION_MINUTE_MS).toISOString(),
              zone,
            )
              .slice(0, 16)
              .replace('T', ' '),
        };
      if (resolved.end - resolved.start < SESSION_MINUTE_MS)
        return {
          field,
          boundary: resolved.start >= resolved.end ? 'start' : 'end',
          message: 'Durata minima: 1 min.',
        };
      ranges.push(resolved);
    } catch (reason) {
      return {
        field,
        message:
          reason instanceof Error && reason.message.startsWith('Scegli')
            ? reason.message
            : 'Orario non valido.',
      };
    }
  }
  const candidate = attemptFromRanges(ranges);
  if (row.plannedRef !== null && main?.ended_at) {
    const slices = activeSlices(
      main.started_at,
      main.ended_at,
      main.pause_ranges,
    );
    for (const [index, range] of ranges.entries()) {
      if (
        !slices.some(
          (parent) => range.start >= parent.start && range.end <= parent.end,
        )
      ) {
        return {
          field: 'interval-' + index,
          message: 'Fuori orario della principale.',
        };
      }
    }
  }
  if (
    row.plannedRef === null &&
    children.some((child) => child.ended_at && !fitsMain(child, candidate))
  )
    return {
      field: 'interval-0',
      message: 'Correggi la secondaria registrata.',
    };
  return null;
}

function attemptFromRanges(ranges: readonly ResolvedInterval[]) {
  return {
    started_at: new Date(ranges[0]!.start).toISOString(),
    ended_at: new Date(ranges.at(-1)!.end).toISOString(),
    pause_ranges: ranges.slice(1).map((range, index) => ({
      started_at: new Date(ranges[index]!.end).toISOString(),
      ended_at: new Date(range.start).toISOString(),
    })),
  };
}

function fitsMain(
  child: Pick<Attempt, 'started_at' | 'ended_at' | 'pause_ranges'>,
  main: Pick<Attempt, 'started_at' | 'ended_at' | 'pause_ranges'>,
): boolean {
  if (
    !child.ended_at ||
    !main.ended_at ||
    Date.parse(child.started_at) < Date.parse(main.started_at) ||
    Date.parse(child.ended_at) > Date.parse(main.ended_at)
  )
    return false;
  return main.pause_ranges.every((pause) => {
    if (!pause.ended_at) return false;
    const from = Math.max(
      Date.parse(pause.started_at),
      Date.parse(child.started_at),
    );
    const to = Math.min(
      Date.parse(pause.ended_at),
      Date.parse(child.ended_at!),
    );
    return (
      from >= to ||
      child.pause_ranges.some(
        (own) =>
          own.ended_at &&
          Date.parse(own.started_at) <= from &&
          Date.parse(own.ended_at) >= to,
      )
    );
  });
}

function parseAttempts(value: unknown): Attempt[] {
  if (!Array.isArray(value)) throw new Error('Registrazioni non disponibili.');
  return value.map((row: unknown) => {
    if (
      typeof row !== 'object' ||
      row === null ||
      !('session_ref' in row) ||
      typeof row.session_ref !== 'string' ||
      !('started_at' in row) ||
      typeof row.started_at !== 'string' ||
      !('pause_ranges' in row) ||
      !Array.isArray(row.pause_ranges)
    ) {
      throw new Error('Registrazione non valida.');
    }
    return row as Attempt;
  });
}

async function readJson(path: string): Promise<unknown> {
  const response = await webFetch(path, { cache: 'no-store' });
  if (!response.ok)
    throw new Error('Impossibile caricare le Sessioni. Riprova.');
  return response.json();
}

export async function activityHasSessionRecordings(
  activityRef: string,
  reads = createInspectorSessionReads(),
  signal = new AbortController().signal,
): Promise<boolean> {
  const [structureResult, attemptsResult] = await Promise.allSettled([
    reads.structure(activityRef, signal),
    reads.sessions(activityRef, signal),
  ]);
  if (structureResult.status === 'fulfilled') {
    const structure = parsePlannedSessions(structureResult.value, activityRef);
    const raw = structureResult.value as { session_capture_mode?: string };
    if (
      structure.rows.length > 0 ||
      (raw.session_capture_mode !== undefined &&
        raw.session_capture_mode !== 'disabled')
    )
      return true;
  }
  return (
    attemptsResult.status === 'fulfilled' &&
    Array.isArray(attemptsResult.value) &&
    attemptsResult.value.length > 0
  );
}

type EditorPending = Record<string, Draft>;
type EditorIssues = Record<string, Issue>;

function safeRanges(
  draft: Draft | null | undefined,
  zone: string,
): ResolvedInterval[] {
  if (!draft) return [];
  try {
    const ranges = resolveIntervals(draft, zone);
    return ranges.every(
      (range, index) =>
        Number.isFinite(range.start) &&
        range.end > range.start &&
        (index === 0 || range.start > ranges[index - 1]!.end),
    )
      ? ranges
      : [];
  } catch {
    return [];
  }
}

async function saveEditorGroup(
  activityRef: string,
  updates: readonly { row: Row; draft: Draft }[],
  zone: string,
  operationFor: (requestKey: string) => string,
  notPerformed: readonly (string | null)[] = [],
  reopenNotPerformed: readonly (string | null)[] = [],
  deletions: SessionRecordingDeletions | null = null,
): Promise<Array<{ session_ref: string; timing_material_state_ref: string }>> {
  const auth = await webFetch('/api/v1/auth/session');
  if (!auth.ok) throw new Error('Sessione di accesso scaduta.');
  const session = (await auth.json()) as { csrf_token?: string };
  if (!session.csrf_token) throw new Error('Sessione di accesso scaduta.');
  const commands = updates.map(({ row, draft }) => ({
    planned_schedule_ref: row.plannedRef,
    session_ref: row.attempt?.session_ref ?? null,
    expected_material_state_ref: row.attempt?.timing_material_state_ref ?? null,
    ...attemptFromRanges(resolveIntervals(draft, zone)),
  }));
  const intent = {
    commands,
    ...(deletions ? { deletions: serializeRecordingDeletions(deletions) } : {}),
    not_performed: notPerformed,
    reopen_not_performed: reopenNotPerformed,
  };
  // Bind the retry identity to the actual request, not to individual UI
  // handlers. Canceling a drafted outcome also changes the intent.
  const operationId = operationFor(JSON.stringify({ activityRef, ...intent }));
  const response = await webFetch(
    '/api/v1/temporal/activities/' +
      encodeURIComponent(activityRef) +
      '/sessions/editor/batch',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Dante-CSRF': session.csrf_token,
      },
      body: JSON.stringify({
        ...intent,
        commands: commands.map((command, index) => ({
          operation_id: operationId + ':' + index,
          ...command,
        })),
        outcome_operation_id: operationId,
      }),
    },
  );
  if (!response.ok) {
    const problem = (await response.json().catch(() => ({}))) as {
      detail?: string;
    };
    throw new Error(problem.detail || 'Registrazioni non salvate. Riprova.');
  }
  const receipts = (await response.json()) as unknown;
  if (
    !Array.isArray(receipts) ||
    receipts.length !== updates.length ||
    receipts.some((receipt: unknown) => {
      if (!receipt || typeof receipt !== 'object') return true;
      const value = receipt as Record<string, unknown>;
      return (
        typeof value.session_ref !== 'string' ||
        typeof value.timing_material_state_ref !== 'string'
      );
    })
  ) {
    throw new Error(
      'Risposta incompleta: ricarica le registrazioni prima di riprovare.',
    );
  }
  return receipts as Array<{
    session_ref: string;
    timing_material_state_ref: string;
  }>;
}

export function ActivitySessionRecordingEditor({
  activityRef,
  activityTitle,
  timeZone,
  onClose,
  onSaved,
}: Readonly<{
  activityRef: string;
  activityTitle: string;
  timeZone: string;
  onClose: () => void;
  onSaved?: () => void;
}>) {
  const [structure, setStructure] = useState<PlannedSessionStructure | null>(
    null,
  );
  const [mainEnabled, setMainEnabled] = useState(false);
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [pending, setPending] = useState<EditorPending>({});
  const pendingRef = useRef<EditorPending>({});
  useEffect(() => {
    pendingRef.current = pending;
  }, [pending]);
  // The parent of an edited child slice is a UI identity, not something
  // recalculated on every keystroke from an incomplete clock value.
  const [assignments, setAssignments] = useState<Record<string, number[]>>({});
  const [issues, setIssues] = useState<EditorIssues>({});
  const [reopened, setReopened] = useState<(string | null)[]>([]);
  const [notPerformed, setNotPerformed] = useState<string[]>([]);
  const [sessionMenu, setSessionMenu] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [deletionSource] = useState(createRemoteActivityInspector);
  const [deleting, setDeleting] = useState<{
    row: Row;
    fingerprint: string | null;
  } | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [stagedDeletions, setStagedDeletions] =
    useState<SessionRecordingDeletions | null>(null);
  const [confirmingDiscard, setConfirmingDiscard] = useState(false);
  const operation = useRef<{ key: string; id: string } | null>(null);
  const closeButton = useRef<HTMLButtonElement>(null);

  async function reload(publish = true) {
    const base =
      '/api/v1/temporal/activities/' + encodeURIComponent(activityRef);
    const [structureValue, attemptsValue] = await Promise.all([
      readJson(base + '/children'),
      readJson(base + '/sessions/editor'),
    ]);
    const configured = parsePlannedSessions(structureValue, activityRef);
    const raw = structureValue as { session_capture_mode?: string };
    const enabled =
      raw.session_capture_mode === 'live' ||
      raw.session_capture_mode === 'record_and_live';
    const recorded = parseAttempts(attemptsValue);
    if (publish) {
      setStructure(configured);
      setMainEnabled(enabled);
      setAttempts(recorded);
    }
    return { configured, enabled, recorded };
  }

  useEffect(() => {
    closeButton.current?.focus();
    let active = true;
    const base =
      '/api/v1/temporal/activities/' + encodeURIComponent(activityRef);
    void Promise.all([
      readJson(base + '/children'),
      readJson(base + '/sessions/editor'),
    ])
      .then(([value, attemptsValue]) => {
        if (!active) return;
        const configured = parsePlannedSessions(value, activityRef);
        const raw = value as { session_capture_mode?: string };
        const enabled =
          raw.session_capture_mode === 'live' ||
          raw.session_capture_mode === 'record_and_live';
        const recorded = parseAttempts(attemptsValue);
        setStructure(configured);
        setMainEnabled(enabled);
        setAttempts(recorded);
        setPending({});
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : 'Caricamento non riuscito.',
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activityRef, timeZone]);

  const forConfigured = (plannedRef: string | null, name: string): Row[] => {
    const found = attempts.filter(
      (attempt) =>
        attempt.planned_schedule_ref === plannedRef &&
        !stagedDeletions?.sessionRefs.includes(attempt.session_ref),
    );
    return found.length
      ? found.map((attempt) => ({
          key: attempt.session_ref,
          plannedRef,
          name,
          attempt,
        }))
      : [{ key: plannedRef ?? 'main', plannedRef, name, attempt: null }];
  };
  const mainRows =
    mainEnabled ||
    attempts.some((attempt) => attempt.planned_schedule_ref === null)
      ? forConfigured(null, 'Sessione attività')
      : [];
  const mainRow = mainRows[0] ?? null;
  const children: Row[] =
    structure?.rows.flatMap((planned) =>
      forConfigured(planned.scheduleRef, planned.name),
    ) ?? [];
  const allRows = [...mainRows, ...children];
  const mainRecorded = mainRows.find((row) => row.attempt?.ended_at) ?? null;
  const mainDraft = mainRow
    ? (pending[mainRow.key] ??
      (mainRecorded?.attempt?.ended_at
        ? draftFrom(mainRecorded.attempt, timeZone)
        : null))
    : null;
  // Preserve the index of every parent row even while its date/time is
  // temporarily invalid. safeRanges() intentionally rejects incomplete
  // drafts, but must never be used to decide which editor stays mounted.
  const invalidParent: ResolvedInterval = {
    start: Number.NaN,
    end: Number.NaN,
  };
  const parentRanges: ResolvedInterval[] =
    mainDraft?.intervals.map((interval) => {
      try {
        return (
          resolveIntervals({ intervals: [interval] }, timeZone)[0] ??
          invalidParent
        );
      } catch {
        return invalidParent;
      }
    }) ?? [];
  const validParent = (index: number): boolean => {
    const range = parentRanges[index];
    return Boolean(
      range &&
      Number.isFinite(range.start) &&
      Number.isFinite(range.end) &&
      range.end > range.start,
    );
  };
  // A parent row can be temporarily invalid while its two clocks are edited.
  // Child drafting stays available; only Save needs a valid factual range.
  const mainCanAcceptChildren =
    !mainEnabled || Boolean(mainDraft?.intervals.length);
  const savedNotPerformed = (structure?.notPerformed ?? []).filter(
    (ref) =>
      !reopened.includes(null) &&
      !reopened.includes(ref) &&
      !stagedDeletions?.notPerformed.includes(null) &&
      !stagedDeletions?.notPerformed.includes(ref),
  );
  const mainNotPerformed = Boolean(
    mainRow &&
    (notPerformed.includes(mainRow.key) || savedNotPerformed.includes(null)),
  );
  const unrecordedChildren = children.filter(
    (row) => !row.attempt && !pending[row.key],
  );
  const childMarkedAbsent = (row: Row) =>
    mainNotPerformed ||
    notPerformed.includes(row.key) ||
    savedNotPerformed.includes(row.plannedRef);
  const unregisteredChildren = unrecordedChildren.filter(
    (row) => !childMarkedAbsent(row),
  );
  const hasEdits =
    Object.keys(pending).length > 0 ||
    notPerformed.length > 0 ||
    reopened.length > 0 ||
    stagedDeletions !== null;

  const childRecordingsExist =
    children.some(
      (child) =>
        Boolean(child.attempt) ||
        Boolean(pending[child.key]) ||
        notPerformed.includes(child.key),
    ) || savedNotPerformed.some((ref) => ref !== null);
  const mainDeletionBlocked = (row: Row) =>
    row.plannedRef === null && Boolean(row.attempt) && childRecordingsExist;
  const childDeletionHint =
    'Elimina prima le registrazioni delle Sessioni secondarie.';

  async function requestDeletion(row: Row) {
    if (mainDeletionBlocked(row)) {
      setError(childDeletionHint);
      return;
    }
    if (saving || deleteBusy || deleting) return;
    setError('');
    setDeleteBusy(true);
    try {
      const impact = await deletionSource.sessionImpact(activityRef);
      if (
        row.plannedRef === null &&
        impact.attempts.some(
          (attempt) =>
            attempt.plannedScheduleRef !== null &&
            !stagedDeletions?.sessionRefs.includes(attempt.sessionRef),
        )
      )
        throw new Error(childDeletionHint);
      if (
        row.attempt &&
        !impact.attempts.some(
          (attempt) =>
            attempt.sessionRef === row.attempt!.session_ref &&
            attempt.timingMaterialStateRef ===
              row.attempt!.timing_material_state_ref,
        )
      )
        throw new Error('La registrazione è cambiata. Riapri il pannello.');
      setDeleting({
        row,
        fingerprint: impact.recordingFingerprint ?? impact.fingerprint,
      });
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Registrazione non disponibile.',
      );
    } finally {
      setDeleteBusy(false);
    }
  }

  function confirmDeletion() {
    if (!deleting || saving || deleteBusy) return;
    const { row, fingerprint } = deleting;
    if (!fingerprint) return;
    if (
      stagedDeletions &&
      stagedDeletions.expectedFingerprint !== fingerprint
    ) {
      setError(
        'Le registrazioni sono cambiate. Riapri il pannello prima di eliminare.',
      );
      setDeleting(null);
      return;
    }
    setStagedDeletions({
      expectedFingerprint: fingerprint,
      sessionRefs: [
        ...new Set([
          ...(stagedDeletions?.sessionRefs ?? []),
          ...(row.attempt ? [row.attempt.session_ref] : []),
        ]),
      ],
      notPerformed: [
        ...new Set([
          ...(stagedDeletions?.notPerformed ?? []),
          ...(!row.attempt ? [row.plannedRef] : []),
        ]),
      ],
    });
    const next = { ...pendingRef.current };
    delete next[row.key];
    pendingRef.current = next;
    setPending(next);
    setNotPerformed((current) => current.filter((key) => key !== row.key));
    setIssues((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setAssignments((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setSessionMenu(null);
    setDeleting(null);
    setError('');
    requestAnimationFrame(() => closeButton.current?.focus());
  }

  function requestClose() {
    if (saving || deleteBusy || deleting) return;
    if (hasEdits) setConfirmingDiscard(true);
    else onClose();
  }

  function renderDelete(row: Row) {
    return (
      <button
        type="button"
        className="timeline-session-editor__delete"
        disabled={saving || deleteBusy || mainDeletionBlocked(row)}
        title={mainDeletionBlocked(row) ? childDeletionHint : undefined}
        onClick={() => void requestDeletion(row)}
      >
        Elimina registrazione
      </button>
    );
  }

  function renderRecordActions(row: Row, editing: boolean) {
    return (
      <div className="timeline-session-editor__actions">
        <button
          type="button"
          onClick={() =>
            editing ? cancelCorrection(row) : beginCorrection(row)
          }
        >
          {editing ? 'Annulla' : 'Correggi'}
        </button>
        {renderDelete(row)}
      </div>
    );
  }

  function chooseNotPerformed(row: Row) {
    setNotPerformed((current) => [...new Set([...current, row.key])]);
    if (row.plannedRef === null) {
      setPending({});
      pendingRef.current = {};
    }
    setError('');
  }

  function reopenOutcome(row: Row) {
    setReopened((current) => [...new Set([...current, row.plannedRef])]);
    setNotPerformed((current) => current.filter((key) => key !== row.key));
    setError('');
  }

  function renderChoice(row: Row) {
    const marked =
      mainNotPerformed ||
      notPerformed.includes(row.key) ||
      savedNotPerformed.includes(row.plannedRef);
    const Tag = row.plannedRef === null ? 'section' : 'article';
    return (
      <Tag
        className={
          row.plannedRef === null
            ? 'timeline-session-editor__group has-main is-choice'
            : 'timeline-session-editor__row'
        }
        key={row.plannedRef === null ? undefined : row.key}
      >
        <div className="timeline-session-editor__row-header">
          <div className="timeline-session-editor__row-copy">
            <h3>{row.name}</h3>
            {marked ? <span>Non svolta</span> : null}
          </div>
          {!marked && (
            <div className="timeline-session-editor__choices">
              <button
                type="button"
                disabled={
                  mainEnabled &&
                  row.plannedRef !== null &&
                  !mainCanAcceptChildren
                }
                onClick={() =>
                  mainEnabled && row.plannedRef !== null
                    ? assignChild(row, 0)
                    : changeDraft(row, draftFrom(null, timeZone))
                }
              >
                Registra
              </button>
              <button
                type="button"
                onClick={() => chooseNotPerformed(row)}
                disabled={
                  row.plannedRef === null &&
                  children.some((child) => Boolean(child.attempt))
                }
              >
                Non svolta
              </button>
            </div>
          )}
          {marked && savedNotPerformed.includes(row.plannedRef) ? (
            <div className="timeline-session-editor__actions">
              <button type="button" onClick={() => reopenOutcome(row)}>
                Correggi
              </button>
              {renderDelete(row)}
            </div>
          ) : marked && notPerformed.includes(row.key) ? (
            <button
              type="button"
              onClick={() =>
                setNotPerformed((current) =>
                  current.filter((key) => key !== row.key),
                )
              }
            >
              Annulla
            </button>
          ) : null}
        </div>
      </Tag>
    );
  }

  function renderUnregistered() {
    if (
      (mainEnabled && !mainDraft && !mainRow?.attempt) ||
      unregisteredChildren.length === 0
    )
      return null;
    return (
      <section
        role="region"
        aria-label="Sessioni non registrate"
        className="timeline-session-editor__unregistered"
      >
        <h3>Sessioni non registrate</h3>
        <ul className="timeline-session-editor__not-performed-list">
          {unregisteredChildren.map((row) => (
            <li key={row.key}>{renderChoice(row)}</li>
          ))}
        </ul>
      </section>
    );
  }

  function renderNotPerformed() {
    const remaining = mainNotPerformed
      ? children
      : unrecordedChildren.filter(childMarkedAbsent);
    if (remaining.length === 0) return null;
    return (
      <section
        role="region"
        className="timeline-session-editor__not-performed"
        aria-label="Sessioni non svolte"
      >
        <h3>Sessioni non svolte</h3>
        <ul className="timeline-session-editor__not-performed-list">
          {remaining.map((row) => (
            <li key={row.key}>
              <div className="timeline-session-editor__row-header">
                <p>{row.name}</p>
                {!mainNotPerformed ? (
                  <div className="timeline-session-editor__actions">
                    {savedNotPerformed.includes(row.plannedRef) ? (
                      <>
                        <button
                          type="button"
                          onClick={() => reopenOutcome(row)}
                        >
                          Correggi
                        </button>
                        {renderDelete(row)}
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() =>
                          setNotPerformed((current) =>
                            current.filter((key) => key !== row.key),
                          )
                        }
                      >
                        Annulla
                      </button>
                    )}
                  </div>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      </section>
    );
  }

  function changeDraft(row: Row, updated: Draft) {
    if (saving) return;
    if (JSON.stringify(pendingRef.current[row.key]) === JSON.stringify(updated))
      return;
    // Do not snap edited start/end values to a parent's boundary here.
    // TimeControl commits hours/minutes separately; changing a parent or
    // child clock may briefly invert or overlap ranges. Both inputs must
    // remain writable until the user finishes, then Save validates all.
    pendingRef.current = { ...pendingRef.current, [row.key]: updated };
    setPending((current) => ({ ...current, [row.key]: updated }));
    setIssues((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setError('');
  }

  function inferParent(interval: ActiveInterval): number {
    if (!parentRanges.length) return 0;
    try {
      const resolved = resolveIntervals({ intervals: [interval] }, timeZone)[0];
      if (resolved) {
        const index = parentRanges.findIndex(
          (parent, position) =>
            validParent(position) &&
            resolved.start >= parent.start &&
            resolved.start < parent.end,
        );
        if (index >= 0) return index;
      }
    } catch {
      // Use the previous UI assignment while the clock is incomplete.
    }
    return 0;
  }

  function ownersFor(row: Row, draft: Draft): number[] {
    return (
      assignments[row.key] ??
      draft.intervals.map((interval) => inferParent(interval))
    );
  }

  function bindChildOwners(row: Row, draft: Draft) {
    if (!mainEnabled || row.plannedRef === null) return;
    if (!assignments[row.key]) {
      setAssignments((current) => ({
        ...current,
        [row.key]: draft.intervals.map((interval) => inferParent(interval)),
      }));
    }
  }

  function beginCorrection(row: Row) {
    if (!row.attempt?.ended_at) return;
    const existing = draftFrom(row.attempt, timeZone);
    if (row.plannedRef === null && mainEnabled) {
      // The main's boundaries can become temporarily invalid during typing.
      // Pin every already visible child before its parent values move.
      setAssignments((current) => {
        const next = { ...current };
        for (const child of children) {
          if (next[child.key]) continue;
          const childExisting = childDraft(child);
          if (!childExisting) continue;
          next[child.key] = childExisting.intervals.map((interval) =>
            inferParent(interval),
          );
        }
        return next;
      });
    } else {
      bindChildOwners(row, existing);
    }
    changeDraft(row, existing);
    setSessionMenu(null);
  }

  function cancelCorrection(row: Row) {
    if (!row.attempt) return;
    if (row.plannedRef === null && mainEnabled && row.attempt.ended_at) {
      // Removing a main slice remaps child UI owners. Undoing that
      // correction must also restore the original parent mapping.
      const original = resolveIntervals(
        draftFrom(row.attempt, timeZone),
        timeZone,
      );
      setAssignments((current) => {
        const next = { ...current };
        for (const child of children) {
          const draft = childDraft(child);
          if (!draft) continue;
          next[child.key] = draft.intervals.map((interval, intervalIndex) => {
            try {
              const range = resolveIntervals(
                { intervals: [interval] },
                timeZone,
              )[0];
              if (range) {
                const index = original.findIndex(
                  (parent) =>
                    range.start >= parent.start && range.start < parent.end,
                );
                if (index >= 0) return index;
              }
            } catch {
              // Still editable on its previous parent if locally incomplete.
            }
            return current[child.key]?.[intervalIndex] ?? 0;
          });
        }
        delete next[row.key];
        return next;
      });
    } else {
      setAssignments((current) => {
        const copy = { ...current };
        delete copy[row.key];
        return copy;
      });
    }
    setPending((current) => {
      const copy = { ...current };
      delete copy[row.key];
      return copy;
    });
    setIssues((current) => {
      const copy = { ...current };
      delete copy[row.key];
      return copy;
    });
  }

  function intervalWithinParent(parentIndex: number): ActiveInterval | null {
    const range = parentRanges[parentIndex];
    if (!range) return null;
    // The main may be mid-edit. Give a new child a provisional clock
    // anchored to its parent start instead of blocking the entire card.
    const startMillis = Number.isFinite(range.start)
      ? range.start
      : Temporal.Now.instant().subtract({ minutes: 30 }).epochMilliseconds;
    const endMillis = validParent(parentIndex)
      ? range.end
      : startMillis + 30 * 60_000;
    const start = new Date(startMillis).toISOString();
    const end = new Date(endMillis).toISOString();
    return {
      start: local(start, timeZone),
      end: local(end, timeZone),
      startChoice: choiceFor(start, timeZone),
      endChoice: choiceFor(end, timeZone),
    };
  }

  function insertChildInterval(
    row: Row,
    existing: Draft | null,
    parentIndex: number,
    added: ActiveInterval,
  ) {
    const intervals = [...(existing?.intervals ?? [])];
    const owners = existing ? [...ownersFor(row, existing)] : [];
    // Keep chronological/parent order without sorting controlled fields
    // while the user edits an individual hour or minute.
    const firstLater = owners.findIndex((owner) => owner > parentIndex);
    const at = firstLater < 0 ? intervals.length : firstLater;
    intervals.splice(at, 0, added);
    owners.splice(at, 0, parentIndex);
    setAssignments((current) => ({ ...current, [row.key]: owners }));
    changeDraft(row, { intervals });
  }

  function assignChild(row: Row, parentIndex: number) {
    const added = intervalWithinParent(parentIndex);
    if (!mainCanAcceptChildren || !added) return;
    const existing =
      pending[row.key] ??
      (row.attempt?.ended_at ? draftFrom(row.attempt, timeZone) : null);
    if ((existing?.intervals.length ?? 0) >= 100) {
      setError('Sono ammessi al massimo 100 intervalli per Sessione.');
      return;
    }
    insertChildInterval(row, existing, parentIndex, added);
    setSessionMenu(null);
  }

  function removeChildFromParent(row: Row, parentIndex: number) {
    const existing = pending[row.key];
    if (!existing || row.attempt) return;
    const owners = ownersFor(row, existing);
    const intervals = existing.intervals.filter(
      (_, index) => owners[index] !== parentIndex,
    );
    if (!intervals.length) {
      unassignChild(row);
      return;
    }
    setAssignments((current) => ({
      ...current,
      [row.key]: owners.filter((owner) => owner !== parentIndex),
    }));
    changeDraft(row, { intervals });
  }

  function unassignChild(row: Row) {
    if (row.attempt) return;
    setPending((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setAssignments((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setIssues((current) => {
      const next = { ...current };
      delete next[row.key];
      return next;
    });
    setError('');
  }

  function updateInterval(row: Row, index: number, updated: ActiveInterval) {
    const existing = pendingRef.current[row.key] ?? pending[row.key];
    if (!existing) return;
    changeDraft(row, {
      intervals: existing.intervals.map((item, position) =>
        position === index ? updated : item,
      ),
    });
  }

  function addInterval(row: Row, parentIndex?: number) {
    const existing = pendingRef.current[row.key] ?? pending[row.key];
    if (!existing || existing.intervals.length >= 100) return;
    try {
      if (
        parentIndex === undefined ||
        row.plannedRef === null ||
        !mainEnabled
      ) {
        changeDraft(row, {
          intervals: [...existing.intervals, nextInterval(existing, timeZone)],
        });
        return;
      }
      const parent = parentSlice(parentIndex);
      if (!parent) {
        const date =
          mainDraft?.intervals[parentIndex]?.start.slice(0, 10) ?? '';
        insertChildInterval(
          row,
          existing,
          parentIndex,
          intervalUnconfigured(date, timeZone),
        );
        return;
      }
      const owners = ownersFor(row, existing);
      const date = local(new Date(parent.start).toISOString(), timeZone).slice(
        0,
        10,
      );
      const assigned = existing.intervals.filter(
        (_, index) => owners[index] === parentIndex,
      );
      const used = assigned.map(parseSlice);
      if (used.some((slice) => !slice || slice.end <= slice.start)) {
        const last = assigned.at(-1);
        let earliest: number | undefined;
        try {
          if (last)
            earliest = Math.max(
              parent.start,
              Temporal.Instant.from(instant(last.end, timeZone, last.endChoice))
                .epochMilliseconds + SESSION_MINUTE_MS,
            );
        } catch {
          // No known previous end: do not invent a start.
        }
        insertChildInterval(
          row,
          existing,
          parentIndex,
          intervalUnconfigured(date, timeZone, earliest),
        );
        return;
      }
      const lastEnd = used.length
        ? Math.max(...used.map((slice) => slice!.end))
        : parent.start - SESSION_MINUTE_MS;
      const candidate = nextFactualInterval({
        previousEnd: lastEnd,
        now: Temporal.Now.instant().epochMilliseconds,
        parentEnd: parent.end,
      });
      insertChildInterval(
        row,
        existing,
        parentIndex,
        candidate
          ? intervalFromMillis(candidate.start, candidate.end, timeZone)
          : intervalUnconfigured(date, timeZone, lastEnd + SESSION_MINUTE_MS),
      );
    } catch {
      setError('Controlla gli intervalli.');
    }
  }

  function removeInterval(row: Row, index: number) {
    const existing = pending[row.key];
    if (!existing || existing.intervals.length <= 1) return;
    if (mainEnabled && row.plannedRef === null) {
      // Removing a main slice cannot silently detach its children.
      // Reattach their UI rows to the nearest remaining parent; Save
      // will reject any actual out-of-bounds values.
      setAssignments((current) => {
        const next = { ...current };
        for (const child of children) {
          const draft = childDraft(child);
          if (!draft) continue;
          const original =
            current[child.key] ??
            draft.intervals.map((item) => inferParent(item));
          next[child.key] = original.map((owner) =>
            owner > index
              ? owner - 1
              : owner === index
                ? Math.min(index, existing.intervals.length - 2)
                : owner,
          );
        }
        return next;
      });
    } else if (mainEnabled && row.plannedRef !== null) {
      const owners = ownersFor(row, existing);
      setAssignments((current) => ({
        ...current,
        [row.key]: owners.filter((_, position) => position !== index),
      }));
    }
    changeDraft(row, {
      intervals: existing.intervals.filter((_, position) => index !== position),
    });
  }

  function parseSlice(item: ActiveInterval | undefined): SessionSpan | null {
    if (!item || !item.start || !item.end) return null;
    try {
      const slice = resolveIntervals({ intervals: [item] }, timeZone)[0];
      return slice &&
        Number.isFinite(slice.start) &&
        Number.isFinite(slice.end) &&
        slice.end > slice.start
        ? slice
        : null;
    } catch {
      return null;
    }
  }

  function parentSlice(parentIndex?: number): SessionSpan | null {
    if (!mainEnabled || parentIndex === undefined) return null;
    const mainItem =
      mainRow && pendingRef.current[mainRow.key]
        ? pendingRef.current[mainRow.key]?.intervals[parentIndex]
        : mainDraft?.intervals[parentIndex];
    const span = parseSlice(mainItem);
    return span && span.end > span.start ? span : null;
  }

  function clockLabel(value: number, reference: number): string {
    return limitLabel(value, reference, timeZone);
  }

  function commitBoundary(
    row: Row,
    index: number,
    boundary: SessionBoundary,
    parentIndex?: number,
  ) {
    const draft = pendingRef.current[row.key];
    const interval = draft?.intervals[index];
    if (!draft || !interval) return;
    const valueOf = (edge: SessionBoundary): number | null => {
      try {
        return Temporal.Instant.from(
          instant(
            interval[edge],
            timeZone,
            edge === 'start' ? interval.startChoice : interval.endChoice,
          ),
        ).epochMilliseconds;
      } catch {
        return null;
      }
    };
    const value = valueOf(boundary);
    if (value === null) return;
    const previous = parseSlice(draft.intervals[index - 1]);
    const following = parseSlice(draft.intervals[index + 1]);
    const parent = row.plannedRef === null ? null : parentSlice(parentIndex);
    const slot = sessionSlot({
      previous,
      next: following,
      parent,
      now: Temporal.Now.instant().epochMilliseconds,
    });
    const opposite = valueOf(boundary === 'start' ? 'end' : 'start');
    const outer =
      boundary === 'start'
        ? { min: slot.min, max: slot.max - SESSION_MINUTE_MS }
        : { min: slot.min + SESSION_MINUTE_MS, max: slot.max };
    const inner =
      boundary === 'start'
        ? {
            ...outer,
            max: Math.min(
              outer.max,
              opposite === null ? outer.max : opposite - SESSION_MINUTE_MS,
            ),
          }
        : {
            ...outer,
            min: Math.max(
              outer.min,
              opposite === null ? outer.min : opposite + SESSION_MINUTE_MS,
            ),
          };

    // Absolute limits are independent of whether the other clock is valid.
    // A future end must never survive merely because Start cannot yet fit.
    const feasible = slot.min + SESSION_MINUTE_MS <= slot.max;
    const bounds =
      inner.min <= inner.max ? inner : outer.min <= outer.max ? outer : null;
    // When the current/parent cap leaves no minute for this interval, keep
    // the end unconfigured while the user adjusts the neighboring ranges.
    const endHasNoRoom =
      boundary === 'end' &&
      opposite !== null &&
      slot.max < opposite + SESSION_MINUTE_MS;
    // A spinner step may cross the opposite clock while the user moves the
    // entire range. Keep that intermediate value and let the next field be
    // edited; Save still rejects an inverted or too-short factual interval.
    const crossingOpposite =
      !endHasNoRoom &&
      opposite !== null &&
      (boundary === 'start'
        ? value > opposite - SESSION_MINUTE_MS
        : value < opposite + SESSION_MINUTE_MS);
    const adjusted = crossingOpposite
      ? value
      : bounds
        ? normalizeSessionBoundary(value, bounds)!
        : boundary === 'end'
          ? Math.min(value, slot.max)
          : value;
    if (endHasNoRoom) {
      updateInterval(row, index, {
        ...interval,
        end: interval.end.slice(0, 10) + 'T',
        endChoice: 'reject',
      });
    } else if (adjusted !== value) {
      const iso = new Date(adjusted).toISOString();
      updateInterval(row, index, {
        ...interval,
        [boundary]: local(iso, timeZone),
        [boundary === 'start' ? 'startChoice' : 'endChoice']: choiceFor(
          iso,
          timeZone,
        ),
      });
    }
    const start = boundary === 'start' ? adjusted : opposite;
    const end =
      boundary === 'end' ? (endHasNoRoom ? null : adjusted) : opposite;
    let issue: Issue | null = futureRecordingIssue(
      index,
      interval,
      timeZone,
      Temporal.Now.instant().epochMilliseconds,
    );
    if (issue) {
      // Preserve the actual cause even if normalization leaves the end empty.
    } else if (!feasible) {
      const message =
        previous &&
        previous.end + SESSION_MINUTE_MS >=
          (parent?.start ?? Number.NEGATIVE_INFINITY)
          ? noRoomAfterPrevious(index, slot.max, previous.end, timeZone)
          : 'Spazio insufficiente: fine max ' +
            clockLabel(slot.max, value) +
            '.';
      issue = { field: 'interval-' + index, boundary: 'start', message };
    } else if (crossingOpposite) {
      issue = {
        field: 'interval-' + index,
        boundary,
        message: 'Durata minima: 1 min.',
      };
    } else if (start !== null && end !== null) {
      if (start < slot.min || start > slot.max - SESSION_MINUTE_MS) {
        issue = {
          field: 'interval-' + index,
          boundary: 'start',
          message:
            start < slot.min
              ? 'Inizio minimo: ' + clockLabel(slot.min, start)
              : 'Inizio massimo: ' +
                clockLabel(slot.max - SESSION_MINUTE_MS, start),
        };
      } else if (end > slot.max) {
        issue = {
          field: 'interval-' + index,
          boundary: 'end',
          message: 'Fine massima: ' + clockLabel(slot.max, end),
        };
      } else if (end < start + SESSION_MINUTE_MS) {
        issue = {
          field: 'interval-' + index,
          boundary: 'end',
          message: 'Fine minima: ' + clockLabel(start + SESSION_MINUTE_MS, end),
        };
      }
    }
    setIssues((old) => {
      if (issue) return { ...old, [row.key]: issue };
      if (old[row.key]?.field !== 'interval-' + index) return old;
      const next = { ...old };
      delete next[row.key];
      return next;
    });
    return endHasNoRoom
      ? ''
      : local(new Date(adjusted).toISOString(), timeZone).slice(11, 16);
  }

  function renderRange(
    row: Row,
    index: number,
    interval: ActiveInterval,
    readonly: boolean,
    parentIndex?: number,
  ) {
    const issue = issues[row.key] ?? null;
    let outsideParent = false;
    let parentIssue: Issue | null = null;
    if (
      !readonly &&
      row.plannedRef !== null &&
      mainEnabled &&
      parentIndex !== undefined &&
      validParent(parentIndex)
    ) {
      try {
        const actual = resolveIntervals({ intervals: [interval] }, timeZone)[0];
        const parent = parentRanges[parentIndex]!;
        outsideParent = Boolean(
          actual && (actual.start < parent.start || actual.end > parent.end),
        );
        if (outsideParent && actual) {
          const isEarly = actual.start < parent.start;
          const bound = isEarly ? parent.start : parent.end;
          const date = local(new Date(bound).toISOString(), timeZone);
          const relative =
            date.slice(0, 10) ===
            interval[isEarly ? 'start' : 'end'].slice(0, 10);
          parentIssue = {
            field: 'interval-' + index,
            boundary: isEarly ? 'start' : 'end',
            message:
              (isEarly ? 'Inizio minimo: ' : 'Fine massima: ') +
              (relative
                ? date.slice(11, 16)
                : date.slice(0, 16).replace('T', ' ')),
          };
        }
      } catch {
        // An incomplete local-time value is validated when saved.
      }
    }
    const localIssue =
      issue?.field === 'interval-' + index ? issue : parentIssue;
    return (
      <div
        key={interval.id ?? index}
        className="timeline-session-editor__interval-block"
        data-invalid={
          issue?.field === 'interval-' + index || outsideParent || undefined
        }
      >
        {readonly ? (
          <div className="timeline-session-editor__recorded-interval">
            <div className="timeline-session-editor__recorded-copy">
              <strong>Intervallo {index + 1}</strong>
              <span>
                {interval.start.replace('T', ' ').slice(0, 16)}
                {' → '}
                {interval.end.replace('T', ' ').slice(0, 16)}
              </span>
            </div>
            {renderRecordActions(row, false)}
          </div>
        ) : (
          <IntervalFields
            interval={interval}
            index={index}
            zone={timeZone}
            fieldPath={'session-recording.' + row.key}
            issue={localIssue}
            onChange={(updated) => updateInterval(row, index, updated)}
            actions={
              row.attempt?.ended_at ? renderRecordActions(row, true) : null
            }
            onBoundaryCommit={(boundary) =>
              commitBoundary(row, index, boundary, parentIndex)
            }
            onRemove={
              pending[row.key]?.intervals.length &&
              pending[row.key]!.intervals.length > 1
                ? () => removeInterval(row, index)
                : undefined
            }
          />
        )}
        {localIssue ? (
          <p
            className="timeline-session-editor__error"
            role={issue === localIssue ? 'alert' : 'status'}
          >
            {localIssue.message}
          </p>
        ) : null}
      </div>
    );
  }

  function childDraft(row: Row): Draft | null {
    return (
      pending[row.key] ??
      (row.attempt?.ended_at ? draftFrom(row.attempt, timeZone) : null)
    );
  }

  function parentOfChildInterval(
    row: Row,
    interval: ActiveInterval,
    intervalIndex: number,
  ): number {
    const fixed = assignments[row.key]?.[intervalIndex];
    if (fixed !== undefined) {
      return Math.min(fixed, Math.max(0, parentRanges.length - 1));
    }
    return inferParent(interval);
  }

  function childIndicesForParent(row: Row, parentIndex: number): number[] {
    const draft = childDraft(row);
    if (!draft) {
      if (!row.attempt || row.attempt.ended_at) return [];
      const started = Date.parse(row.attempt.started_at);
      const within = parentRanges.findIndex(
        (parent) => started >= parent.start && started < parent.end,
      );
      return within === parentIndex ? [0] : [];
    }
    return draft.intervals.flatMap((interval, index) =>
      parentOfChildInterval(row, interval, index) === parentIndex
        ? [index]
        : [],
    );
  }

  function renderChild(row: Row, parentIndex?: number) {
    const draft = pending[row.key];
    const readOnly = !draft && Boolean(row.attempt?.ended_at);
    const visible = childDraft(row);
    const indices =
      visible?.intervals.flatMap((interval, index) =>
        parentIndex === undefined ||
        parentOfChildInterval(row, interval, index) === parentIndex
          ? [index]
          : [],
      ) ?? [];
    const localDraft = visible
      ? { intervals: indices.map((index) => visible.intervals[index]!) }
      : null;
    return (
      <article
        key={row.key}
        className="timeline-session-editor__row is-child"
        data-recorded={readOnly || undefined}
      >
        <div className="timeline-session-editor__row-header">
          <div>
            <h3>{row.name}</h3>
          </div>
          {row.attempt && !row.attempt.ended_at ? renderDelete(row) : null}
          {!row.attempt && draft && !mainEnabled ? (
            <button type="button" onClick={() => unassignChild(row)}>
              Annulla
            </button>
          ) : !row.attempt &&
            draft &&
            mainEnabled &&
            parentIndex !== undefined ? (
            <button
              type="button"
              onClick={() => removeChildFromParent(row, parentIndex)}
              aria-label={
                'Rimuovi ' + row.name + ' da intervallo ' + (parentIndex + 1)
              }
            >
              ×
            </button>
          ) : null}
          {row.attempt && !row.attempt.ended_at ? (
            <small>In corso · usa i controlli live</small>
          ) : null}
        </div>
        {localDraft && localDraft.intervals.length > 0 ? (
          <div className="timeline-session-editor__intervals">
            {indices.map((index) =>
              renderRange(
                row,
                index,
                visible!.intervals[index]!,
                readOnly,
                parentIndex,
              ),
            )}
          </div>
        ) : null}
        {draft ? (
          <button
            type="button"
            className="timeline-session-editor__add-interval"
            disabled={draft.intervals.length >= 100}
            onClick={() => addInterval(row, parentIndex)}
          >
            ＋ Aggiungi intervallo
          </button>
        ) : null}
        {localDraft && localDraft.intervals.length > 0 ? (
          <SessionSegmentPreview draft={localDraft} zone={timeZone} />
        ) : null}
      </article>
    );
  }

  function renderChildSlot(index: number) {
    const allocated = children.filter(
      (row) => childIndicesForParent(row, index).length > 0,
    );
    const available = children.filter(
      (row) =>
        !childMarkedAbsent(row) &&
        (!row.attempt || row.attempt.ended_at) &&
        childIndicesForParent(row, index).length === 0,
    );
    return (
      <div className="timeline-session-editor__child-slot">
        {allocated.map((row) => renderChild(row, index))}
        {available.length > 0 ? (
          <div className="timeline-session-editor__add-session">
            <button
              type="button"
              aria-expanded={sessionMenu === index}
              disabled={!mainCanAcceptChildren || !parentRanges[index]}
              onMouseDown={(event) => {
                // Confirming the clock may insert feedback above this button.
                // Transfer focus after click, so that feedback cannot move
                // the target between the native mousedown and mouseup.
                if (event.button === 0) event.preventDefault();
              }}
              onClick={(event) => {
                event.currentTarget.focus();
                setSessionMenu((current) => (current === index ? null : index));
              }}
            >
              ＋ Registra sessione
            </button>
            {sessionMenu === index ? (
              <div
                className="timeline-session-editor__session-options"
                role="group"
                aria-label={'Scegli Sessione per intervallo ' + (index + 1)}
              >
                {available.map((row) => (
                  <button
                    key={row.key}
                    type="button"
                    onClick={() => assignChild(row, index)}
                  >
                    {row.name}
                    {pending[row.key] || row.attempt ? ' · Riprendi' : ''}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    );
  }

  function renderMain() {
    if (!mainRow) return null;
    // The ref is read by this click handler, never while rendering.
    // eslint-disable-next-line react-hooks/refs
    const addMainInterval = () => addInterval(mainRow);
    if (!mainRow.attempt && !pending[mainRow.key]) return renderChoice(mainRow);
    const editing = pending[mainRow.key];
    const display =
      editing ??
      (mainRecorded?.attempt?.ended_at
        ? draftFrom(mainRecorded.attempt, timeZone)
        : null);
    const readonly = !editing && Boolean(mainRecorded?.attempt?.ended_at);
    return (
      <section className="timeline-session-editor__group has-main">
        <div className="timeline-session-editor__row-header">
          <h3>Sessione attività</h3>
          {mainRow.attempt && !mainRow.attempt.ended_at
            ? renderDelete(mainRow)
            : null}
          {editing && !mainRow.attempt ? (
            <button
              type="button"
              onClick={() => {
                pendingRef.current = {};
                setPending({});
                setAssignments({});
                setIssues({});
                setError('');
              }}
            >
              Annulla
            </button>
          ) : null}
          {mainRow.attempt && !mainRow.attempt.ended_at ? (
            <small>In corso · usa i controlli live</small>
          ) : null}
        </div>
        {mainDeletionBlocked(mainRow) ? (
          <p className="timeline-session-editor__deletion-note" role="status">
            {childDeletionHint}
          </p>
        ) : null}
        {display?.intervals.map((interval, index) => (
          <section
            className="timeline-session-editor__parent-interval"
            key={interval.id ?? index}
          >
            {renderRange(mainRow, index, interval, readonly)}
            {renderChildSlot(index)}
          </section>
        ))}
        {editing ? (
          <button
            type="button"
            className="timeline-session-editor__add-interval"
            disabled={editing.intervals.length >= 100}
            onClick={addMainInterval}
          >
            ＋ Aggiungi intervallo
          </button>
        ) : null}
        {display ? (
          <SessionSegmentPreview draft={display} zone={timeZone} />
        ) : null}
        {!display && !mainRow.attempt ? (
          <button
            type="button"
            onClick={() => changeDraft(mainRow, draftFrom(null, timeZone))}
          >
            Registra
          </button>
        ) : null}
      </section>
    );
  }

  async function commitAll() {
    if (saving || deleteBusy || deleting || !hasEdits) return;
    const notPerformedRefs =
      mainNotPerformed && !savedNotPerformed.includes(null)
        ? [null]
        : [
            ...new Set(
              allRows
                .filter((row) => notPerformed.includes(row.key))
                .map((row) => row.plannedRef),
            ),
          ];
    const drafts = pendingRef.current;
    const changes = allRows
      .filter((row) => Boolean(drafts[row.key]))
      .map((row) => ({ row, draft: drafts[row.key]! }));
    const currentMainRanges =
      mainRow && drafts[mainRow.key]
        ? safeRanges(drafts[mainRow.key], timeZone)
        : [];
    const main = mainRow
      ? drafts[mainRow.key]
        ? currentMainRanges.length
          ? attemptFromRanges(currentMainRanges)
          : null
        : (mainRecorded?.attempt ?? null)
      : null;
    const factualChildren: Array<
      Pick<Attempt, 'started_at' | 'ended_at' | 'pause_ranges'>
    > = [];
    for (const row of children) {
      if (drafts[row.key]) {
        const ranges = safeRanges(drafts[row.key], timeZone);
        if (ranges.length) factualChildren.push(attemptFromRanges(ranges));
      } else if (row.attempt?.ended_at) {
        factualChildren.push(row.attempt);
      }
    }
    const errors: EditorIssues = {};
    for (const { row, draft } of changes) {
      const issue = validateDraft(
        row,
        draft,
        timeZone,
        mainEnabled ? main : null,
        factualChildren,
      );
      if (issue) errors[row.key] = issue;
    }
    if (mainEnabled && mainRow && main) {
      const bounds = activeSlices(
        main.started_at,
        main.ended_at!,
        main.pause_ranges,
      );
      for (const row of children) {
        const draft = drafts[row.key];
        if (!draft || errors[row.key]) continue;
        const owners = ownersFor(row, draft);
        for (const [index, interval] of draft.intervals.entries()) {
          const resolved = parseSlice(interval);
          const parent = bounds[owners[index] ?? 0];
          if (
            !resolved ||
            !parent ||
            resolved.start < parent.start ||
            resolved.end > parent.end
          ) {
            errors[row.key] = {
              field: 'interval-' + index,
              message: 'Fuori dall’intervallo padre.',
            };
            break;
          }
        }
      }
    }
    if (Object.keys(errors).length > 0) {
      setIssues(errors);
      setError('Correggi i campi rossi.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      const receipts = await saveEditorGroup(
        activityRef,
        changes,
        timeZone,
        (key) => {
          const previous = operation.current;
          if (previous?.key === key) return previous.id;
          const id = crypto.randomUUID();
          operation.current = { key, id };
          return id;
        },
        notPerformedRefs,
        reopened,
        stagedDeletions,
      );
      const { configured, enabled, recorded } = await reload(false);
      if (
        stagedDeletions?.sessionRefs.some((ref) =>
          recorded.some((attempt) => attempt.session_ref === ref),
        )
      ) {
        throw new Error(
          'Eliminazioni non confermate dalla rilettura. Riprova.',
        );
      }
      // A new main absence intentionally recreates named absences by cascade.
      // Verify the final outcome rather than requiring those old targets to
      // remain absent after their selected declarations have been replaced.
      if (
        stagedDeletions?.notPerformed.some(
          (ref) =>
            !notPerformedRefs.includes(null) &&
            !notPerformedRefs.includes(ref) &&
            configured.notPerformed?.includes(ref),
        )
      ) {
        throw new Error(
          'Eliminazione Non svolta non confermata dalla rilettura. Riprova.',
        );
      }
      if (
        notPerformedRefs.some((ref) => !configured.notPerformed?.includes(ref))
      ) {
        throw new Error('Esito non confermato dalla rilettura. Riprova.');
      }
      if (
        reopened.some(
          (ref) =>
            !notPerformedRefs.includes(null) &&
            !notPerformedRefs.includes(ref) &&
            configured.notPerformed?.includes(ref),
        )
      ) {
        throw new Error('Riapertura non confermata dalla rilettura. Riprova.');
      }
      if (
        receipts.some(
          (receipt) =>
            !recorded.some(
              (attempt) =>
                attempt.session_ref === receipt.session_ref &&
                attempt.timing_material_state_ref ===
                  receipt.timing_material_state_ref,
            ),
        )
      ) {
        throw new Error(
          'Registrazione non confermata dalla rilettura: aggiorna il pannello.',
        );
      }
      setStructure(configured);
      setMainEnabled(enabled);
      setAttempts(recorded);
      setPending({});
      setNotPerformed([]);
      setReopened([]);
      setStagedDeletions(null);
      setIssues({});
      setAssignments({});
      setSessionMenu(null);
      operation.current = null;
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail: activityRef }),
      );
      if (onSaved) onSaved();
      else onClose();
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : 'Registrazioni non salvate.',
      );
    } finally {
      setSaving(false);
    }
  }

  return createPortal(
    <div
      className="timeline-session-editor__backdrop"
      onKeyDown={(event) => {
        if (deleting || deleteBusy) return;
        if (confirmingDiscard) {
          if (event.key === 'Escape') {
            event.preventDefault();
            event.stopPropagation();
            setConfirmingDiscard(false);
          }
          return;
        }
        if (event.key === 'Escape' && !saving) {
          event.preventDefault();
          event.stopPropagation();
          requestClose();
        }
        if (event.key !== 'Tab') return;
        const dialog =
          event.currentTarget.querySelector<HTMLElement>('[role="dialog"]');
        const controls = Array.from(
          dialog?.querySelectorAll<HTMLElement>(
            'button:not(:disabled), input:not(:disabled), select:not(:disabled), [tabindex]:not([tabindex="-1"])',
          ) ?? [],
        );
        const first = controls[0];
        const last = controls.at(-1);
        if (event.shiftKey && document.activeElement === first && last) {
          event.preventDefault();
          last.focus();
        } else if (
          !event.shiftKey &&
          document.activeElement === last &&
          first
        ) {
          event.preventDefault();
          first.focus();
        }
      }}
    >
      <section
        className="timeline-session-editor"
        inert={deleting !== null || deleteBusy || confirmingDiscard}
        role="dialog"
        aria-modal="true"
        aria-labelledby="session-editor-title"
      >
        <header className="timeline-session-editor__header">
          <h2 id="session-editor-title">Registrazioni delle Sessioni</h2>
          <button
            type="button"
            ref={closeButton}
            aria-label="Chiudi registrazioni"
            onClick={requestClose}
            disabled={saving}
          >
            ×
          </button>
        </header>
        <div className="timeline-session-editor__content">
          <h3 className="timeline-session-editor__activity-name">
            {activityTitle}
          </h3>
          <div
            className="timeline-session-editor__scroll-area"
            role="region"
            aria-label="Intervalli e Sessioni"
            tabIndex={0}
          >
            {loading ? <p>Caricamento Sessioni…</p> : null}
            {!loading && allRows.length === 0 ? (
              <p>Nessuna Sessione configurata.</p>
            ) : null}
            {!loading && mainRow ? renderMain() : null}
            {!loading && (!mainRow || !mainDraft) ? (
              <div className="timeline-session-editor__independent">
                {children
                  .filter((row) => row.attempt || pending[row.key])
                  .map((row) => renderChild(row))}
              </div>
            ) : null}
            {!loading ? renderUnregistered() : null}
            {!loading ? renderNotPerformed() : null}
          </div>
        </div>
        <footer className="timeline-session-editor__footer">
          {error ? (
            <p className="timeline-session-editor__error" role="alert">
              {error}
            </p>
          ) : (
            <span />
          )}
          {stagedDeletions ? (
            <p role="status">
              Eliminazioni da salvare:{' '}
              {stagedDeletions.sessionRefs.length +
                stagedDeletions.notPerformed.length}
              .
            </p>
          ) : null}
          <div className="timeline-session-editor__save">
            <button type="button" onClick={requestClose} disabled={saving}>
              Annulla
            </button>
            <button
              className="timeline-session-editor__submit"
              type="button"
              disabled={saving || loading || !hasEdits}
              onClick={() => void commitAll()}
            >
              {saving ? 'Salvataggio…' : 'Salva modifiche'}
            </button>
          </div>
        </footer>
      </section>
      {confirmingDiscard ? (
        <UnsavedChangesDialog
          onDiscard={onClose}
          onContinue={() => setConfirmingDiscard(false)}
        />
      ) : null}
      {deleting ? (
        <SessionAttemptDeleteDialog
          sessionType={deleting.row.plannedRef === null ? 'main' : 'named'}
          notPerformed={!deleting.row.attempt}
          inProgress={Boolean(
            deleting.row.attempt && !deleting.row.attempt.ended_at,
          )}
          busy={deleteBusy}
          onCancel={() => setDeleting(null)}
          onConfirm={() => void confirmDeletion()}
        />
      ) : null}
    </div>,
    document.body,
  );
}
