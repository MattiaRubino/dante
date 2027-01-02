import { sourceError, plannedSources } from '../../temporal/objective-measure';
import { Temporal, projectElapsedEndToZone } from '@dante/time';

import type {
  RecurringActivityTemplate,
  RecurringObjectiveTemplate,
} from './remote-recurring-authoring';
import type {
  TemporalAuthorActivityRequest,
  TemporalAuthorEventRequest,
  TemporalAuthoringLifeAreaInput,
} from '../../temporal/authoring-data-source';
import type { TemporalSchedulePlacementInput } from '../../temporal/schedule-data-source';
import type { TemporalValidationIssue } from '../../temporal';
import { namedEventAgendaParts } from '../../temporal/event-agenda-defaults';
import {
  buildTemporalCreatePlacement,
  createTemporalCreateFields,
  temporalCreateEffectiveDisambiguation,
  temporalCreateIntervalDisambiguation,
  validateTemporalCreateFields,
  type TemporalCreateFields,
} from '../model/temporal-create-session';
import type {
  TemporalCreateActivityChildDraft,
  TemporalCreatePlannedSliceDraft,
  TemporalCreateU2AuthoringDraft,
} from '../model/temporal-create-u2-authoring';
import { objectiveFieldIssue } from '../model/temporal-objective-validation';

export type TemporalCreateU2Request =
  | Readonly<{ kind: 'activity'; request: TemporalAuthorActivityRequest }>
  | Readonly<{ kind: 'event'; request: TemporalAuthorEventRequest }>;

export function buildTemporalCreateObjectiveTemplates(
  draft: TemporalCreateU2AuthoringDraft,
): readonly RecurringObjectiveTemplate[] {
  return Object.freeze(
    draft.objectives.map((objective, index) => {
      const structure = draft.activityStructure;
      const problem = sourceError(
        objective.unitCode,
        plannedSources(
          structure.captureMode !== 'disabled',
          structure.plannedSlices,
        ),
      );
      if (problem) throw new Error(problem);
      const issue = objectiveFieldIssue(objective);
      if (issue) {
        throw new Error(
          `Obiettivo ${index + 1}: ${issue.message ?? 'Completa il campo evidenziato.'}`,
        );
      }
      const label = objective.label.trim();
      if (!label) {
        throw new Error(`Obiettivo ${index + 1}: inserisci una descrizione.`);
      }
      const unit = objective.unitCode.trim() || null;
      if (unit !== null && unit.length > 40) {
        throw new Error(`Obiettivo ${index + 1}: l’unità è troppo lunga.`);
      }

      if (objective.resultKind === 'boolean') {
        return Object.freeze({
          label,
          result_kind: 'boolean' as const,
          comparator_code: null,
          target_value: null,
          target_min: null,
          target_max: null,
          unit_code: null,
          presentation_order: index,
          verification_mode: 'none' as const,
        });
      }

      if (objective.resultKind === 'qualitative') {
        return Object.freeze({
          label,
          result_kind: 'qualitative' as const,
          comparator_code: null,
          target_value: null,
          target_min: null,
          target_max: null,
          unit_code: null,
          presentation_order: index,
          verification_mode: 'none' as const,
        });
      }

      if (objective.resultKind === 'quantity') {
        const targetText = objective.targetValue.trim();
        const target = Number(targetText);
        if (!targetText || !Number.isFinite(target)) {
          throw new Error(
            `Obiettivo ${index + 1}: inserisci un target numerico valido.`,
          );
        }
        const comparator = objective.comparatorCode;
        if (
          comparator !== 'eq' &&
          comparator !== 'gte' &&
          comparator !== 'lte'
        ) {
          throw new Error(
            `Obiettivo ${index + 1}: seleziona una regola valida.`,
          );
        }
        return Object.freeze({
          label,
          result_kind: 'quantity' as const,
          comparator_code: comparator,
          target_value: target,
          target_min: null,
          target_max: null,
          unit_code: unit,
          presentation_order: index,
          verification_mode: 'none' as const,
        });
      }

      const minimumText = objective.targetMin.trim();
      const maximumText = objective.targetMax.trim();
      const minimum = Number(minimumText);
      const maximum = Number(maximumText);
      if (
        !minimumText ||
        !maximumText ||
        !Number.isFinite(minimum) ||
        !Number.isFinite(maximum) ||
        minimum >= maximum
      ) {
        throw new Error(
          `Obiettivo ${index + 1}: inserisci un intervallo numerico valido.`,
        );
      }
      return Object.freeze({
        label,
        result_kind: 'range' as const,
        comparator_code: 'between' as const,
        target_value: null,
        target_min: minimum,
        target_max: maximum,
        unit_code: unit,
        presentation_order: index,
        verification_mode: 'none' as const,
      });
    }),
  );
}

function optionalText(value: string): string | undefined {
  const normalized = value.trim();
  return normalized.length > 0 ? normalized : undefined;
}

/**
 * Draft Vault snapshots are persisted in PostgreSQL jsonb, which does NOT
 * preserve object-key insertion order. JSON.stringify equality therefore
 * rejects semantically identical scheduling/execution/confirmation settings
 * after Resume, diverting Create to the legacy runtime.
 *
 * Compare JSON values structurally: object key order is irrelevant, but
 * array order, keys and every meaningful value still matter.
 */
function sameJson(left: unknown, right: unknown): boolean {
  if (Object.is(left, right)) return true;
  if (Array.isArray(left) || Array.isArray(right)) {
    return (
      Array.isArray(left) &&
      Array.isArray(right) &&
      left.length === right.length &&
      left.every((value, index) => sameJson(value, right[index]))
    );
  }
  if (
    left === null ||
    right === null ||
    typeof left !== 'object' ||
    typeof right !== 'object'
  ) {
    return false;
  }
  const first = left as Record<string, unknown>;
  const second = right as Record<string, unknown>;
  const firstKeys = Object.keys(first).filter(
    (key) => first[key] !== undefined,
  );
  const secondKeys = Object.keys(second).filter(
    (key) => second[key] !== undefined,
  );
  return (
    firstKeys.length === secondKeys.length &&
    firstKeys.every(
      (key) =>
        Object.prototype.hasOwnProperty.call(second, key) &&
        sameJson(first[key], second[key]),
    )
  );
}

function defaultFieldsFor(fields: TemporalCreateFields): TemporalCreateFields {
  return createTemporalCreateFields({
    kind: fields.kind,
    date: fields.date,
    timeZoneId: fields.timeZoneId,
  });
}

/**
 * The inactive Scheduling editor caches the date that Create originally
 * opened on. Choosing another Start date does not represent a user-authored
 * scheduling constraint. Comparing those stale, inactive dates against the
 * new date previously diverted valid multi-day Event creation to the legacy
 * runtime, where the B03 compatibility gate rejected it before any POST.
 *
 * Keep checking every meaningful movement/fallback policy, execution
 * mode and explicit constraint. Ignore cached dates AND clock fields in
 * the inactive Scheduling form when constraintKind is 'none': those cannot
 * express a scheduling constraint and must not divert canonical authoring.
 */
function equivalentSchedulingForU2(fields: TemporalCreateFields): boolean {
  const defaults = defaultFieldsFor(fields).scheduling;
  const actual = fields.scheduling;
  if (actual.constraintKind !== 'none') return false;
  return sameJson(
    {
      ...actual,
      windowStartDate: defaults.windowStartDate,
      windowEndDate: defaults.windowEndDate,
      earliestStartDate: defaults.earliestStartDate,
      deadlineDate: defaults.deadlineDate,
      windowStartTime: defaults.windowStartTime,
      windowEndTime: defaults.windowEndTime,
      earliestStartTime: defaults.earliestStartTime,
      deadlineTime: defaults.deadlineTime,
      preferredStartTime: defaults.preferredStartTime,
      preferredEndTime: defaults.preferredEndTime,
    },
    defaults,
  );
}

/**
 * U2 owns the product Quick Create contract. Rich historical authoring remains
 * on the established runtime until each advanced capability is migrated to an
 * equivalent canonical endpoint; unsupported intent must never be silently
 * dropped by the U2 request mapper.
 */
export function temporalCreateU2QuickIntentSupported(
  fields: TemporalCreateFields,
): boolean {
  if (fields.timeSemantics === 'coarse') return false;
  if (fields.appearanceTone !== null) return false;
  if (fields.eventRecurrence.patternKind !== 'none') return false;

  const defaults = defaultFieldsFor(fields);
  if (!equivalentSchedulingForU2(fields)) return false;
  if (
    fields.execution.sessionMode === 'indivisible' &&
    fields.execution.minSessionMinutes !== defaults.execution.minSessionMinutes
  )
    return false;
  if (
    !sameJson(
      {
        ...fields.execution,
        sessionMode: defaults.execution.sessionMode,
        minSessionMinutes: defaults.execution.minSessionMinutes,
      },
      defaults.execution,
    )
  )
    return false;
  if (
    fields.execution.sessionMode === 'splittable' &&
    fields.kind !== 'activity'
  )
    return false;

  const confirmationWithoutReminder = {
    ...fields.confirmation,
    reminderLeadMinutes: defaults.confirmation.reminderLeadMinutes,
  };
  if (!sameJson(confirmationWithoutReminder, defaults.confirmation))
    return false;

  if (fields.kind === 'event') {
    const event = fields.event;
    const baseline = defaults.event;
    if (event.availability !== baseline.availability) return false;
    if (event.visibility !== baseline.visibility) return false;
    if (event.purpose !== baseline.purpose) return false;
    if (event.expectedOutcome !== baseline.expectedOutcome) return false;
    if (event.decisionRequired !== baseline.decisionRequired) return false;
    if (event.requiredParticipants !== baseline.requiredParticipants)
      return false;
    if (event.optionalParticipants !== baseline.optionalParticipants)
      return false;
    if (event.resources !== baseline.resources) return false;
    if (event.preRead !== baseline.preRead) return false;
    if (event.preparationMinutes !== baseline.preparationMinutes) return false;
    if (event.recoveryMinutes !== baseline.recoveryMinutes) return false;
    if (event.conferenceMode !== baseline.conferenceMode) return false;
  }

  return true;
}

/** Explain why a current one-off form cannot use canonical U2 authoring.
 * This is diagnostic only: never drop an unsupported user-authored field.
 */
export function temporalCreateU2QuickUnsupportedReason(
  fields: TemporalCreateFields,
): string {
  const defaults = defaultFieldsFor(fields);
  if (fields.timeSemantics === 'coarse')
    return 'Il periodo approssimativo non è supportato qui.';
  if (fields.appearanceTone !== null)
    return 'È ancora impostato un tema visivo della versione precedente.';
  if (fields.eventRecurrence.patternKind !== 'none')
    return 'La ripetizione richiede il percorso ricorrente.';
  if (!equivalentSchedulingForU2(fields))
    return 'Sono presenti vincoli di pianificazione o spostamento della versione precedente.';
  if (
    fields.execution.sessionMode === 'indivisible' &&
    fields.execution.minSessionMinutes !== defaults.execution.minSessionMinutes
  )
    return 'È presente una durata minima Sessione non compatibile con la modalità attuale.';
  if (
    !sameJson(
      {
        ...fields.execution,
        sessionMode: defaults.execution.sessionMode,
        minSessionMinutes: defaults.execution.minSessionMinutes,
      },
      defaults.execution,
    ) ||
    (fields.execution.sessionMode === 'splittable' &&
      fields.kind !== 'activity')
  )
    return 'Sono presenti regole di esecuzione Sessioni della versione precedente.';
  if (
    !sameJson(
      {
        ...fields.confirmation,
        reminderLeadMinutes: defaults.confirmation.reminderLeadMinutes,
      },
      defaults.confirmation,
    )
  )
    return 'È presente una regola di conferma precedente non compatibile.';
  if (fields.kind === 'event') {
    const event = fields.event;
    const baseline = defaults.event;
    if (
      event.availability !== baseline.availability ||
      event.visibility !== baseline.visibility ||
      event.purpose !== baseline.purpose ||
      event.expectedOutcome !== baseline.expectedOutcome ||
      event.decisionRequired !== baseline.decisionRequired ||
      event.requiredParticipants !== baseline.requiredParticipants ||
      event.optionalParticipants !== baseline.optionalParticipants ||
      event.resources !== baseline.resources ||
      event.preRead !== baseline.preRead ||
      event.preparationMinutes !== baseline.preparationMinutes ||
      event.recoveryMinutes !== baseline.recoveryMinutes ||
      event.conferenceMode !== baseline.conferenceMode
    ) {
      return 'Sono presenti opzioni Evento della versione precedente non supportate.';
    }
  }
  return 'Una configurazione avanzata non è supportata dal Create attuale.';
}

export function temporalCreateRecurringEventSharedIntentSupported(
  fields: TemporalCreateFields,
): boolean {
  if (fields.kind !== 'event') return false;
  if (fields.appearanceTone !== null) return false;

  const defaults = defaultFieldsFor(fields);
  if (!equivalentSchedulingForU2(fields)) return false;
  if (!sameJson(fields.execution, defaults.execution)) return false;

  const confirmationWithoutReminder = {
    ...fields.confirmation,
    reminderLeadMinutes: defaults.confirmation.reminderLeadMinutes,
  };
  if (!sameJson(confirmationWithoutReminder, defaults.confirmation))
    return false;

  const event = fields.event;
  const baseline = defaults.event;
  return (
    event.availability === baseline.availability &&
    event.visibility === baseline.visibility &&
    event.purpose === baseline.purpose &&
    event.expectedOutcome === baseline.expectedOutcome &&
    event.decisionRequired === baseline.decisionRequired &&
    event.requiredParticipants === baseline.requiredParticipants &&
    event.optionalParticipants === baseline.optionalParticipants &&
    event.resources === baseline.resources &&
    event.preRead === baseline.preRead &&
    event.preparationMinutes === baseline.preparationMinutes &&
    event.recoveryMinutes === baseline.recoveryMinutes &&
    event.conferenceMode === baseline.conferenceMode
  );
}

export function temporalCreateHasU6Structure(
  draft: TemporalCreateU2AuthoringDraft,
): boolean {
  const structure = draft.activityStructure;
  return (
    structure.captureMode !== 'disabled' ||
    structure.childGuardMode !== 'none' ||
    structure.children.length > 0 ||
    structure.plannedSlices.length > 0 ||
    structure.activityIntervals.length > 0
  );
}

function activityLocalWindow(fields: TemporalCreateFields): Readonly<{
  start: Temporal.PlainDateTime;
  end: Temporal.PlainDateTime;
}> | null {
  if (fields.timeSemantics !== 'timed') return null;
  try {
    const start = Temporal.PlainDateTime.from(
      `${fields.date}T${fields.startTime}`,
    );
    return Object.freeze({
      start,
      end: start.add({ minutes: fields.durationMinutes }),
    });
  } catch {
    return null;
  }
}

function activityBands(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
):
  | readonly Readonly<{
      start: Temporal.PlainDateTime;
      end: Temporal.PlainDateTime;
    }>[]
  | null {
  const first = activityLocalWindow(fields);
  if (first === null) return null;
  try {
    return [
      first,
      ...draft.activityStructure.activityIntervals.map((interval) => ({
        start: Temporal.PlainDateTime.from(
          `${interval.date}T${interval.startTime}`,
        ),
        end: Temporal.PlainDateTime.from(
          `${interval.endDate}T${interval.endTime}`,
        ),
      })),
    ].sort((left, right) =>
      Temporal.PlainDateTime.compare(left.start, right.start),
    );
  } catch {
    return null;
  }
}

function childLocalWindow(child: TemporalCreateActivityChildDraft): Readonly<{
  start: Temporal.PlainDateTime;
  end: Temporal.PlainDateTime;
}> | null {
  if (!child.scheduleEnabled) return null;
  try {
    return Object.freeze({
      start: Temporal.PlainDateTime.from(
        `${child.startDate}T${child.startTime}`,
      ),
      end: Temporal.PlainDateTime.from(`${child.endDate}T${child.endTime}`),
    });
  } catch {
    return null;
  }
}

function sliceLocalWindow(slice: TemporalCreatePlannedSliceDraft): Readonly<{
  start: Temporal.PlainDateTime;
  end: Temporal.PlainDateTime;
}> | null {
  try {
    return Object.freeze({
      start: Temporal.PlainDateTime.from(`${slice.date}T${slice.startTime}`),
      end: Temporal.PlainDateTime.from(`${slice.date}T${slice.endTime}`),
    });
  } catch {
    return null;
  }
}

function contained(
  inner: Readonly<{
    start: Temporal.PlainDateTime;
    end: Temporal.PlainDateTime;
  }>,
  outer: Readonly<{
    start: Temporal.PlainDateTime;
    end: Temporal.PlainDateTime;
  }>,
): boolean {
  return (
    Temporal.PlainDateTime.compare(inner.start, inner.end) < 0 &&
    Temporal.PlainDateTime.compare(inner.start, outer.start) >= 0 &&
    Temporal.PlainDateTime.compare(inner.end, outer.end) <= 0
  );
}

export function validateTemporalCreateU6Structure(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
): string | null {
  const structure = draft.activityStructure;
  if (fields.kind !== 'activity' && temporalCreateHasU6Structure(draft)) {
    return 'Only an Activity can own planned Sessions and internal decomposition.';
  }
  if (
    structure.children.length > 100 ||
    structure.plannedSlices.length > 100 ||
    structure.activityIntervals.length > 99
  ) {
    return 'Activity structure exceeds the supported planning limits.';
  }
  if (
    structure.children.some(
      (child) => !child.title.trim() || child.plannedSlices.length > 100,
    )
  ) {
    return 'Internal Activity decomposition is invalid.';
  }

  const bands = activityBands(fields, draft);
  if (
    structure.activityIntervals.length > 0 &&
    (fields.timeSemantics !== 'timed' || bands === null)
  ) {
    return 'Complete each Activity interval date, start and end time.';
  }
  if (
    bands !== null &&
    bands.some(
      (band, index) =>
        Temporal.PlainDateTime.compare(band.start, band.end) >= 0 ||
        (index > 0 &&
          Temporal.PlainDateTime.compare(band.start, bands[index - 1]!.end) <
            0),
    )
  ) {
    return 'Activity intervals must have a valid duration and must not overlap.';
  }
  const parent =
    bands === null
      ? null
      : { start: bands[0]!.start, end: bands[bands.length - 1]!.end };
  if (
    structure.children.some(
      (child) => child.scheduleEnabled || child.plannedSlices.length > 0,
    ) &&
    parent === null
  ) {
    return 'Place the Activity before assigning times to planned Sessions.';
  }

  for (const child of structure.children) {
    const childWindow = childLocalWindow(child);
    if (child.scheduleEnabled) {
      if (childWindow === null || parent === null) {
        return 'Internal Activity decomposition has an incomplete time range.';
      }
      if (!contained(childWindow, parent)) {
        return 'Internal Activity decomposition must stay inside the Activity time range.';
      }
    }
    for (const slice of child.plannedSlices) {
      const window = sliceLocalWindow(slice);
      if (window === null || parent === null) {
        return 'Complete each Session date, start and end time.';
      }
      const ownerWindow = childWindow ?? parent;
      if (!contained(window, ownerWindow)) {
        return child.scheduleEnabled
          ? 'An internal planned Session must stay inside its owner time range.'
          : 'An internal planned Session must stay inside the Activity time range.';
      }
    }
  }

  return null;
}

export type TemporalCreateStructureIssue = Readonly<{
  message: string;
  messageEn: string;
  messageIt: string;
  target: string;
}>;

/** Keep the domain check unchanged while locating its error in the Create form. */
export function validateTemporalCreateU6StructureIssue(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
): TemporalCreateStructureIssue | null {
  const message = validateTemporalCreateU6Structure(fields, draft);
  if (message === null) return null;

  const italian: Record<string, string> = {
    'Only an Activity can own planned Sessions and internal decomposition.':
      'Le Sessioni pianificate richiedono un’attività.',
    'Activity structure exceeds the supported planning limits.':
      'Hai raggiunto il limite di elementi pianificati.',
    'Internal Activity decomposition is invalid.':
      'Controlla le attività interne.',
    'Complete each Activity interval date, start and end time.':
      'Completa data e orari dell’intervallo.',
    'Activity intervals must have a valid duration and must not overlap.':
      'Gli intervalli devono avere durata e non sovrapporsi.',
    'Place the Activity before assigning times to planned Sessions.':
      'Colloca prima l’attività.',
    'Complete each Session date, start and end time.':
      'Completa data e orari della Sessione.',
    'Every Activity Session must stay inside the parent Activity time range.':
      'La Sessione deve rientrare nell’orario dell’attività.',
    'Internal Activity decomposition has an incomplete time range.':
      'Completa l’orario dell’attività interna.',
    'Internal Activity decomposition must stay inside the Activity time range.':
      'L’attività interna deve rientrare nell’orario dell’attività.',
    'An internal planned Session must stay inside its owner time range.':
      'La Sessione deve rientrare nell’orario della sua attività.',
    'An internal planned Session must stay inside the Activity time range.':
      'La Sessione deve rientrare nell’orario dell’attività.',
  };

  let target = 'activityStructure';
  let messageIt =
    italian[message] ?? 'Controlla la pianificazione dell’attività.';
  let messageEn =
    message ===
    'Every Activity Session must stay inside the parent Activity time range.'
      ? 'Session time must fit within the Activity.'
      : message;
  if (message.includes('Activity interval')) target = 'activityIntervals';
  if (
    message === 'Place the Activity before assigning times to planned Sessions.'
  ) {
    const first = draft.activityStructure.plannedSlices.find(
      (slice) => slice.timeEnabled === true,
    );
    if (first) target = `plannedSession:${first.id}`;
  } else if (
    message === 'Complete each Session date, start and end time.' ||
    message ===
      'Every Activity Session must stay inside the parent Activity time range.'
  ) {
    const bands = activityBands(fields, draft);
    const parent =
      bands === null
        ? null
        : {
            start: bands[0]!.start,
            end: bands[bands.length - 1]!.end,
          };
    const invalid = draft.activityStructure.plannedSlices.find((slice) => {
      if (slice.timeEnabled !== true) return false;
      const window = sliceLocalWindow(slice);
      return window === null || parent === null || !contained(window, parent);
    });
    if (invalid) {
      target = `plannedSession:${invalid.id}`;
      const window = sliceLocalWindow(invalid);
      if (
        window &&
        Temporal.PlainDateTime.compare(window.start, window.end) >= 0
      ) {
        messageIt = 'La Sessione deve avere una durata.';
        messageEn = 'Set a Session duration.';
      }
    }
  }
  return { message, messageEn, messageIt, target };
}

function localIntervalPlacement(
  fields: TemporalCreateFields,
  start: Temporal.PlainDateTime,
  end: Temporal.PlainDateTime,
): TemporalSchedulePlacementInput {
  if (fields.timeMode === 'zoned') {
    return Object.freeze({
      kind: 'named-zone-local-interval' as const,
      startsLocalAt: start,
      endsLocalAt: end,
      zoneId: fields.timeZoneId,
      disambiguation: temporalCreateIntervalDisambiguation(fields, start, end),
    });
  }
  return Object.freeze({
    kind: 'floating-local-interval' as const,
    startsLocalAt: start,
    endsLocalAt: end,
  });
}

function plannedSliceInput(
  fields: TemporalCreateFields,
  slice: TemporalCreatePlannedSliceDraft,
): TemporalSchedulePlacementInput {
  return localIntervalPlacement(
    fields,
    Temporal.PlainDateTime.from(`${slice.date}T${slice.startTime}`),
    Temporal.PlainDateTime.from(`${slice.date}T${slice.endTime}`),
  );
}

function childPlacementInput(
  fields: TemporalCreateFields,
  child: TemporalCreateActivityChildDraft,
): TemporalSchedulePlacementInput | undefined {
  if (!child.scheduleEnabled) return undefined;
  return localIntervalPlacement(
    fields,
    Temporal.PlainDateTime.from(`${child.startDate}T${child.startTime}`),
    Temporal.PlainDateTime.from(`${child.endDate}T${child.endTime}`),
  );
}

/** U2 deliberately supersedes the B05 requirement that contextId be non-empty. */
export function validateTemporalCreateU2QuickFields(
  fields: TemporalCreateFields,
): readonly TemporalValidationIssue[] {
  return Object.freeze(
    validateTemporalCreateFields(fields).filter(
      (issue) => issue.code !== 'temporal.create.context.required',
    ),
  );
}

export function buildTemporalCreateLifeAreaInput(
  draft: TemporalCreateU2AuthoringDraft,
): TemporalAuthoringLifeAreaInput | undefined {
  switch (draft.lifeArea.kind) {
    case 'none':
      return undefined;
    case 'new':
      return Object.freeze({
        newName: draft.lifeArea.name,
        ...(draft.lifeArea.colorCode
          ? { colorCode: draft.lifeArea.colorCode }
          : {}),
      });
    case 'existing':
      return Object.freeze({
        lifeAreaRef: draft.lifeArea.lifeAreaRef,
        ...(draft.lifeArea.colorChanged
          ? {
              expectedRevision: draft.lifeArea.expectedRevision,
              ...(draft.lifeArea.colorCode
                ? { colorCode: draft.lifeArea.colorCode }
                : {}),
            }
          : {}),
      });
  }
}

function placementInput(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
): TemporalSchedulePlacementInput | undefined {
  if (fields.timeSemantics === 'unscheduled') return undefined;

  if (fields.timeSemantics === 'all-day') {
    const startDate = Temporal.PlainDate.from(fields.date);
    const inclusiveEnd = Temporal.PlainDate.from(
      fields.kind === 'event' ? fields.event.allDayEndDate : draft.endDate,
    );
    return Object.freeze({
      kind: 'date-span' as const,
      startDate,
      endDateExclusive: inclusiveEnd.add({ days: 1 }),
    });
  }

  if (
    fields.timeSemantics === 'timed' &&
    fields.timeMode === 'zoned' &&
    fields.endTimeZoneId &&
    fields.endTimeZoneId !== fields.timeZoneId
  ) {
    if (
      fields.eventRecurrence.patternKind !== 'none' ||
      (fields.kind === 'activity' &&
        draft.activityStructure.activityIntervals.length > 0)
    ) {
      throw new Error(
        'Il doppio fuso richiede un elemento singolo e un solo intervallo.',
      );
    }
    const start = `${fields.date}T${fields.startTime}`;
    const end = projectElapsedEndToZone(
      start,
      fields.timeZoneId,
      fields.durationMinutes,
      fields.endTimeZoneId,
      temporalCreateEffectiveDisambiguation(fields),
    );
    return Object.freeze({
      kind: 'named-zone-local-interval' as const,
      startsLocalAt: Temporal.PlainDateTime.from(start),
      endsLocalAt: Temporal.PlainDateTime.from(end),
      zoneId: fields.timeZoneId,
      endZoneId: fields.endTimeZoneId,
      disambiguation: temporalCreateEffectiveDisambiguation(fields),
    });
  }

  const placement = buildTemporalCreatePlacement(fields);
  if (placement === null) return undefined;

  switch (placement.kind) {
    case 'date-span':
      return Object.freeze({
        kind: 'date-span' as const,
        startDate: placement.startDate,
        endDateExclusive: placement.endDateExclusive,
      });
    case 'floating-local':
      return Object.freeze({
        kind: 'floating-local-interval' as const,
        startsLocalAt: placement.start,
        endsLocalAt: placement.end,
      });
    case 'zoned':
      return Object.freeze({
        kind: 'named-zone-local-interval' as const,
        startsLocalAt:
          placement.sourceStartsLocalAt ?? placement.start.toPlainDateTime(),
        endsLocalAt:
          placement.sourceEndsLocalAt ?? placement.end.toPlainDateTime(),
        zoneId: fields.timeZoneId,
        disambiguation: temporalCreateEffectiveDisambiguation(fields),
      });
    case 'absolute':
      return Object.freeze({
        kind: 'absolute-interval' as const,
        startsAt: placement.start,
        endsAt: placement.end,
      });
    case 'coarse-local-period':
      return Object.freeze({
        kind: 'coarse-local-period' as const,
        localDate: placement.localDate,
        period: placement.period,
      });
  }
}

function localMinutesBetween(
  start: Temporal.PlainDateTime,
  end: Temporal.PlainDateTime,
): number {
  return Math.round(end.since(start).total({ unit: 'minutes' }));
}

export function buildTemporalCreateRecurringActivityTemplate(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
): Readonly<{ durationMinutes: number; template: RecurringActivityTemplate }> {
  if (fields.kind === 'activity' && fields.timeSemantics === 'all-day') {
    const start = Temporal.PlainDate.from(fields.date);
    const days = start.until(Temporal.PlainDate.from(draft.endDate)).days + 1;
    if (
      days < 1 ||
      days > 365 ||
      draft.activityStructure.activityIntervals.length > 0 ||
      draft.activityStructure.children.some(
        (child) => child.scheduleEnabled || child.plannedSlices.length > 0,
      )
    ) {
      throw new Error(
        'La ricorrenza Tutto il giorno richiede da 1 a 365 giorni e nessun intervallo o figlio con orario.',
      );
    }
    const structure = draft.activityStructure;
    return Object.freeze({
      durationMinutes: days * 1440,
      template: Object.freeze({
        version: 1 as const,
        placement_kind: 'all_day' as const,
        duration_days: days,
        root_window: null,
        description: optionalText(fields.notes) ?? null,
        location: optionalText(fields.event.location) ?? null,
        item_color_code:
          draft.lifeArea.kind === 'none' ? draft.itemColorCode : null,
        session_capture_mode: structure.captureMode,
        minimum_session_duration_microseconds:
          fields.execution.sessionMode === 'splittable'
            ? fields.execution.minSessionMinutes * 60 * 1_000_000
            : null,
        child_guard_mode: structure.childGuardMode,
        reality_mode: draft.realityMode,
        placement_protected: structure.placementProtected,
        objectives: buildTemporalCreateObjectiveTemplates(draft),
        activity_intervals: Object.freeze([]),
        planned_slices: Object.freeze(
          structure.plannedSlices.map((slice) =>
            Object.freeze({
              name: slice.title.trim(),
              time_enabled: false as const,
            }),
          ),
        ),
        children: Object.freeze(
          structure.children.map((child) =>
            Object.freeze({
              title: child.title.trim(),
              requirement_code: child.requirementCode,
              session_capture_mode: child.captureMode,
              reality_mode: child.realityMode ?? 'manual',
              placement: null,
              planned_slices: Object.freeze([]),
            }),
          ),
        ),
      }),
    });
  }
  const bands = activityBands(fields, draft);
  if (
    fields.kind !== 'activity' ||
    fields.timeSemantics !== 'timed' ||
    bands === null
  ) {
    throw new Error('Recurring Activity template requires a timed Activity.');
  }
  const recurrenceAnchor = Temporal.PlainDateTime.from(
    `${fields.date}T${fields.startTime}`,
  );
  const envelopeStart = bands[0]!.start;
  const envelopeEnd = bands[bands.length - 1]!.end;
  const window = (start: Temporal.PlainDateTime, end: Temporal.PlainDateTime) =>
    Object.freeze({
      start_offset_minutes: localMinutesBetween(recurrenceAnchor, start),
      duration_minutes: localMinutesBetween(start, end),
    });

  const structure = draft.activityStructure;
  const template: RecurringActivityTemplate = Object.freeze({
    version: 1 as const,
    root_window: window(envelopeStart, envelopeEnd),
    description: optionalText(fields.notes) ?? null,
    location: optionalText(fields.event.location) ?? null,
    item_color_code:
      draft.lifeArea.kind === 'none' ? draft.itemColorCode : null,
    session_capture_mode: structure.captureMode,
    minimum_session_duration_microseconds:
      fields.execution.sessionMode === 'splittable'
        ? fields.execution.minSessionMinutes * 60 * 1_000_000
        : null,
    child_guard_mode: structure.childGuardMode,
    reality_mode: draft.realityMode,
    placement_protected: structure.placementProtected,
    objectives: buildTemporalCreateObjectiveTemplates(draft),
    activity_intervals:
      structure.activityIntervals.length === 0
        ? Object.freeze([])
        : Object.freeze(bands.map((band) => window(band.start, band.end))),
    planned_slices: Object.freeze(
      structure.plannedSlices.map((slice) =>
        Object.freeze({
          name: slice.title.trim(),
          time_enabled: false as const,
        }),
      ),
    ),
    children: Object.freeze(
      structure.children.map((child) => {
        const placement = childLocalWindow(child);
        return Object.freeze({
          title: child.title.trim(),
          requirement_code: child.requirementCode,
          session_capture_mode: child.captureMode,
          reality_mode: child.realityMode ?? 'manual',
          placement:
            placement === null ? null : window(placement.start, placement.end),
          planned_slices: Object.freeze(
            child.plannedSlices.map((slice) => {
              const value = sliceLocalWindow(slice);
              if (value === null) {
                throw new Error(
                  'Recurring internal Activity Session has an invalid time.',
                );
              }
              return Object.freeze({
                ...window(value.start, value.end),
                name: slice.title.trim(),
              });
            }),
          ),
        });
      }),
    ),
  });

  return Object.freeze({
    durationMinutes: localMinutesBetween(envelopeStart, envelopeEnd),
    template,
  });
}

export function buildTemporalCreateU2Request(
  fields: TemporalCreateFields,
  draft: TemporalCreateU2AuthoringDraft,
  operationId: string,
): TemporalCreateU2Request {
  // Do not let the multi-interval envelope bypass placementInput and drop
  // a second end-zone silently. Only one-off single Schedule owns this option.
  if (
    fields.endTimeZoneId &&
    fields.endTimeZoneId !== fields.timeZoneId &&
    (fields.eventRecurrence.patternKind !== 'none' ||
      (fields.kind === 'activity' &&
        draft.activityStructure.activityIntervals.length > 0))
  ) {
    throw new RangeError(
      'Il doppio fuso è disponibile solo per elementi singoli con un intervallo.',
    );
  }
  const lifeArea = buildTemporalCreateLifeAreaInput(draft);
  const description = optionalText(fields.notes);
  const location = optionalText(fields.event.location);
  const bands = activityBands(fields, draft);
  const placement =
    fields.kind === 'activity' &&
    draft.activityStructure.activityIntervals.length > 0 &&
    bands !== null
      ? localIntervalPlacement(
          fields,
          bands[0]!.start,
          bands[bands.length - 1]!.end,
        )
      : placementInput(fields, draft);
  const base = {
    operationId,
    title: fields.title.trim(),
    ...(description ? { description } : {}),
    ...(location ? { location } : {}),
    ...(draft.lifeArea.kind === 'none' && draft.itemColorCode
      ? { itemColorCode: draft.itemColorCode }
      : {}),
    ...(draft.worldRefs?.length ? { worldRefs: draft.worldRefs } : {}),
    ...(lifeArea ? { lifeArea } : {}),
    ...(placement ? { placement } : {}),
  } as const;

  if (fields.kind === 'event') {
    return Object.freeze({
      kind: 'event' as const,
      request: Object.freeze({
        ...base,
        placementProtected: draft.eventPlacementProtected === true,
        agendaParts: Object.freeze(
          namedEventAgendaParts(fields.event.agendaParts),
        ),
      }),
    });
  }

  return Object.freeze({
    kind: 'activity' as const,
    request: Object.freeze({
      ...base,
      ...(fields.execution.sessionMode === 'splittable'
        ? {
            minimumSessionDurationMicroseconds:
              fields.execution.minSessionMinutes * 60 * 1_000_000,
          }
        : {}),
      ...(temporalCreateHasU6Structure(draft)
        ? {
            sessionCaptureMode: draft.activityStructure.captureMode,
            childGuardMode: draft.activityStructure.childGuardMode,
            plannedSlices: draft.activityStructure.plannedSlices.map(
              () => null,
            ),
            ...(draft.activityStructure.activityIntervals.length > 0 &&
            bands !== null
              ? {
                  activityIntervals: bands.map((band) =>
                    localIntervalPlacement(fields, band.start, band.end),
                  ),
                }
              : {}),
            plannedSliceNames: draft.activityStructure.plannedSlices.map(
              (slice) => slice.title.trim(),
            ),
            children: draft.activityStructure.children.map((child, index) => ({
              title: child.title.trim(),
              requirementCode: child.requirementCode,
              presentationOrder: index + 1,
              sessionCaptureMode: child.captureMode,
              ...(childPlacementInput(fields, child)
                ? { placement: childPlacementInput(fields, child) }
                : {}),
              plannedSlices: child.plannedSlices.map((slice) =>
                plannedSliceInput(fields, slice),
              ),
              plannedSliceNames: child.plannedSlices.map((slice) =>
                slice.title.trim(),
              ),
            })),
          }
        : {}),
    }),
  });
}
