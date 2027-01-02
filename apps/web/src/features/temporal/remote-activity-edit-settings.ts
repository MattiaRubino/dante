import { type WorldChange } from './temporal-worlds';
import {
  serializeRecordingDeletions,
  type SessionRecordingDeletions,
} from './session-recording-deletions';
import { createWebFetch } from '../../platform/api/web-fetch';
import {
  createRemoteActivityInspector,
  parseProfile,
  type ActivityProfile,
} from './remote-activity-inspector';
import {
  invalidateTemporalPlanningRead,
  invalidateTemporalTimelineRead,
} from './timeline-invalidation';
import { invalidateActivitySessionCardCapability } from './activity-session-capability-cache';
import {
  createRemoteRealityObjectiveDataSource,
  parseObjectiveView,
  serializeActivityObjectiveEdits,
  type ActivityObjectiveBatch,
  type ObjectiveComparator,
  type ObjectiveKind,
  type ObjectiveView,
  type RealityMode,
} from './remote-reality-objective-data-source';
import type { SessionCaptureMode } from './remote-session-capability-data-source';

export type ActivityEditPolicy<T extends string> = Readonly<{
  mode: T;
  stateRef: string | null;
}>;

export type ActivityEditSchedule = Readonly<{
  scheduleRef: string;
  role: 'envelope' | 'interval' | 'planned' | null;
  name: string | null;
  order: number | null;
  placementStateRef: string | null;
  temporalForm: string | null;
  start: string | null;
  end: string | null;
  zoneId: string | null;
  endZoneId?: string | null;
}>;

export type ActivityEditSettings = Readonly<{
  notPerformed?: readonly (string | null)[];
  capture: ActivityEditPolicy<SessionCaptureMode>;
  reality: ActivityEditPolicy<RealityMode>;
  schedules: readonly ActivityEditSchedule[];
  objectives: readonly ObjectiveView[];
  lifeAreaRef: string | null;
  placementProtected: boolean;
  placementLockRevision: number | null;
  placementLockScheduleRef: string | null;
  reminderLeadMinutes: number | null;
  reminderScheduleRef: string | null;
  reminderStateRef: string | null;
  childGuardMode: 'none' | 'confirm' | 'block';
}>;

export type ActivityLifeAreaChoice = Readonly<{
  options: readonly Readonly<{
    ref: string;
    name: string;
    revision?: number;
    iconCode?: string | null;
    colorCode?: string | null;
  }>[];
  currentRef: string | null;
  currentRevision: number;
}>;

export type ActivityReplanTime = Readonly<{ start: string; end: string }>;
export type ActivityNewPlanned = Readonly<{ clientRef: string; name: string }>;
export type ActivityNewInterval = Readonly<
  ActivityReplanTime & { clientRef: string }
>;

export type ActivityReplanDraft = Readonly<{
  times: Record<string, ActivityReplanTime>;
  dateSpan?: Readonly<{ startDate: string; endDateExclusive: string }>;
  targetZoneId?: string;
  /** undefined = retain, null = clear, string = distinct end zone */
  targetEndZoneId?: string | null;
  splitEnvelope?: boolean;
  removedIntervals: readonly string[];
  newIntervals: readonly ActivityNewInterval[];
  removedPlanned: readonly string[];
  deletedPlanned?: readonly string[];
  newPlanned: readonly ActivityNewPlanned[];
}>;
export type ActivityReplanChange = Readonly<{
  scheduleRef: string | null;
  clientRef: string | null;
  role: string;
  previousStart: string | null;
  previousEnd: string | null;
  proposedStart: string | null;
  proposedEnd: string | null;
}>;

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('Le impostazioni dell’attività non sono leggibili.');
  }
  return value as Record<string, unknown>;
}

function optionalText(value: unknown): string | null {
  if (value === null || value === undefined) return null;
  if (typeof value !== 'string') throw new Error('Valore attività non valido.');
  return value;
}

function state(value: unknown): string | null {
  return optionalText(value);
}

function capture(
  value: unknown,
  ref: string,
): ActivityEditPolicy<SessionCaptureMode> {
  const row = object(value);
  if (
    row.activity_ref !== ref ||
    !['disabled', 'record', 'live', 'record_and_live'].includes(
      String(row.mode_code),
    )
  ) {
    throw new Error('Modalità delle sessioni non valida.');
  }
  return {
    mode: row.mode_code as SessionCaptureMode,
    stateRef: state(row.state_ref),
  };
}

function reality(value: unknown, ref: string): ActivityEditPolicy<RealityMode> {
  const row = object(value);
  if (
    row.subject_kind !== 'activity' ||
    row.subject_native_ref !== ref ||
    !['manual', 'review_on_end', 'auto_confirm_outcome'].includes(
      String(row.mode_code),
    )
  ) {
    throw new Error('Verifica esito non valida.');
  }
  return { mode: row.mode_code as RealityMode, stateRef: state(row.state_ref) };
}

function schedules(
  value: unknown,
  ref: string,
): readonly ActivityEditSchedule[] {
  const payload = object(value);
  if (
    payload.parent_activity_ref !== ref ||
    !Array.isArray(payload.schedules)
  ) {
    throw new Error('Intervalli dell’attività non validi.');
  }
  return Object.freeze(
    payload.schedules.map((value: unknown) => {
      const row = object(value);
      if (
        typeof row.schedule_ref !== 'string' ||
        (typeof row.placement_material_state_ref !== 'string' &&
          !(
            row.role_code === 'planned' &&
            row.placement_material_state_ref === null
          )) ||
        (typeof row.temporal_form !== 'string' &&
          !(row.role_code === 'planned' && row.temporal_form === null)) ||
        ![null, 'envelope', 'interval', 'planned'].includes(
          row.role_code as string | null,
        )
      ) {
        throw new Error('Schedule dell’attività non valido.');
      }
      return Object.freeze({
        scheduleRef: row.schedule_ref,
        role: row.role_code as ActivityEditSchedule['role'],
        name: optionalText(row.display_name),
        order:
          typeof row.presentation_order === 'number'
            ? row.presentation_order
            : null,
        placementStateRef: row.placement_material_state_ref,
        temporalForm: row.temporal_form,
        start: optionalText(
          row.starts_local_at ??
            row.starts_at ??
            row.start_date ??
            row.local_date,
        ),
        end: optionalText(
          row.ends_local_at ?? row.ends_at ?? row.end_date_exclusive,
        ),
        zoneId: optionalText(row.zone_id),
        endZoneId: optionalText(row.end_zone_id),
      });
    }),
  );
}

export function createRemoteActivityEditSettings(
  fetchFn: typeof globalThis.fetch = globalThis.fetch,
) {
  const request = createWebFetch(fetchFn);
  const objectiveSource = createRemoteRealityObjectiveDataSource(fetchFn);
  const endpoint = (ref: string, suffix: string) =>
    `/api/v1/temporal/activities/${encodeURIComponent(ref)}/${suffix}`;

  async function read(path: string, signal?: AbortSignal): Promise<unknown> {
    const response = await request(path, signal ? { signal } : undefined);
    if (!response.ok)
      throw new Error('Impossibile caricare le impostazioni dell’attività.');
    return response.json();
  }

  async function csrf(signal?: AbortSignal): Promise<string> {
    const response = await request(
      '/api/v1/auth/session',
      signal ? { signal } : undefined,
    );
    const row = object(await response.json());
    if (
      !response.ok ||
      row.authenticated !== true ||
      typeof row.csrf_token !== 'string'
    ) {
      throw new Error('Sessione non autenticata.');
    }
    return row.csrf_token;
  }

  function parseSnapshot(ref: string, value: unknown): ActivityEditSettings {
    const snapshot = object(value);
    if (snapshot.activity_ref !== ref || !Array.isArray(snapshot.objectives)) {
      throw new Error('Identità dell’attività non valida.');
    }
    const acceptedSchedules = schedules(
      {
        parent_activity_ref: ref,
        schedules: snapshot.schedules,
      },
      ref,
    );
    if (
      !['none', 'confirm', 'block'].includes(String(snapshot.child_guard_mode))
    ) {
      throw new Error('Regola dell’attività non valida.');
    }
    const lock =
      snapshot.placement_lock === null ? null : object(snapshot.placement_lock);
    const reminder =
      snapshot.reminder === null ? null : object(snapshot.reminder);
    const primary =
      acceptedSchedules.find((item) => item.role === 'envelope') ??
      acceptedSchedules.find((item) => item.role === null);
    if (
      (lock !== null &&
        (lock.schedule_ref !== primary?.scheduleRef ||
          typeof lock.locked !== 'boolean')) ||
      (reminder !== null &&
        (reminder.schedule_ref !== primary?.scheduleRef ||
          typeof reminder.material_state_ref !== 'string' ||
          typeof reminder.enabled !== 'boolean' ||
          !Number.isInteger(reminder.lead_minutes)))
    ) {
      throw new Error('Blocco o promemoria dell’attività non valido.');
    }
    return Object.freeze({
      ...(Array.isArray(snapshot.not_performed)
        ? {
            notPerformed: snapshot.not_performed.filter(
              (value): value is string | null =>
                value === null || typeof value === 'string',
            ),
          }
        : {}),
      capture: capture(snapshot.execution_policy, ref),
      reality: reality(snapshot.reality_policy, ref),
      schedules: acceptedSchedules,
      objectives: Object.freeze(snapshot.objectives.map(parseObjectiveView)),
      lifeAreaRef: optionalText(snapshot.life_area_ref),
      placementProtected: lock?.locked === true,
      placementLockRevision: lock === null ? null : Number(lock.revision),
      placementLockScheduleRef:
        lock === null ? null : String(lock.schedule_ref),
      reminderLeadMinutes:
        reminder?.enabled === true ? Number(reminder.lead_minutes) : null,
      reminderScheduleRef:
        primary?.role === 'envelope' &&
        ['named_zone_local', 'absolute'].includes(primary.temporalForm ?? '')
          ? primary.scheduleRef
          : null,
      reminderStateRef: reminder ? state(reminder.material_state_ref) : null,
      childGuardMode:
        snapshot.child_guard_mode as ActivityEditSettings['childGuardMode'],
    });
  }

  function replanBody(
    settings: ActivityEditSettings,
    draft: ActivityReplanDraft,
    operationId: string,
  ) {
    const timedRow = (item: ActivityEditSchedule) => ({
      schedule_ref: item.scheduleRef,
      expected_material_state_ref: item.placementStateRef,
      starts_local_at: draft.times[item.scheduleRef]?.start,
      ends_local_at: draft.times[item.scheduleRef]?.end,
    });
    return {
      operation_id: operationId,
      ...(draft.dateSpan
        ? {
            date_span: {
              schedule_ref: settings.schedules.find(
                (item) => item.role === 'envelope',
              )?.scheduleRef,
              expected_material_state_ref: settings.schedules.find(
                (item) => item.role === 'envelope',
              )?.placementStateRef,
              start_date: draft.dateSpan.startDate,
              end_date_exclusive: draft.dateSpan.endDateExclusive,
            },
          }
        : {}),
      ...(draft.targetZoneId ? { target_zone_id: draft.targetZoneId } : {}),
      ...(draft.targetEndZoneId === undefined
        ? {}
        : { target_end_zone_id: draft.targetEndZoneId }),
      ...(draft.splitEnvelope ? { split_envelope: true } : {}),
      ...(settings.schedules.some((item) => item.role === 'interval')
        ? {}
        : draft.dateSpan
          ? {}
          : {
              envelope: settings.schedules
                .filter((item) => item.role === 'envelope')
                .map(timedRow)[0],
            }),
      intervals: settings.schedules
        .filter(
          (item) =>
            item.role === 'interval' &&
            !draft.removedIntervals.includes(item.scheduleRef),
        )
        .map(timedRow),
      remove_intervals: settings.schedules
        .filter(
          (item) =>
            item.role === 'interval' &&
            draft.removedIntervals.includes(item.scheduleRef),
        )
        .map(timedRow),
      new_intervals: draft.newIntervals.map((item) => ({
        client_ref: item.clientRef,
        starts_local_at: item.start,
        ends_local_at: item.end,
      })),
      // Named Sessions keep only identity and name. They deliberately never
      // send placement data, even when a legacy row still has it persisted.
      planned_sessions: settings.schedules
        .filter(
          (item) =>
            item.role === 'planned' &&
            !draft.deletedPlanned?.includes(item.scheduleRef),
        )
        .map((item) => ({
          schedule_ref: item.scheduleRef,
          expected_material_state_ref: item.placementStateRef,
        })),
      place_planned_sessions: [],
      remove_planned_sessions: [],
      delete_planned_sessions: settings.schedules
        .filter(
          (item) =>
            item.role === 'planned' &&
            draft.deletedPlanned?.includes(item.scheduleRef),
        )
        .map((item) => ({
          schedule_ref: item.scheduleRef,
          expected_material_state_ref: item.placementStateRef,
        })),
      new_planned_sessions: draft.newPlanned.map((item) => ({
        client_ref: item.clientRef,
        name: item.name.trim() || null,
      })),
    };
  }

  type CoreChanges = Readonly<{
    profile?: Pick<
      ActivityProfile,
      'title' | 'description' | 'location' | 'colorCode'
    >;
    capture?: SessionCaptureMode;
    reality?: RealityMode;
    reminderLeadMinutes?: number | null;
  }>;

  type AtomicExtras = Readonly<{
    sessionDeletions?: SessionRecordingDeletions;
    draft?: ActivityReplanDraft;
    objectives?: ActivityObjectiveBatch;
    changes?: CoreChanges;
    placementLock?: Readonly<{
      scheduleRef: string;
      expectedRevision: number | null;
      locked: boolean;
    }>;
    plannedNames?: readonly Readonly<{
      scheduleRef: string;
      expectedName: string | null;
      name: string | null;
    }>[];
    worlds?: WorldChange;
    lifeArea?: Readonly<{
      expectedAssignmentRevision: number;
      lifeAreaRef: string | null;
      assign: boolean;
      newArea?: Readonly<{ name: string; colorCode: string | null }>;
      expectedAreaRevision?: number;
      colorCode?: string;
      iconCode?: string | null;
    }>;
    occurrenceProfile?: Readonly<{
      occurrenceRef: string;
      expectedRevision: number;
      expectedRecurrenceStateRef: string | null;
      patch: Partial<
        Pick<
          ActivityProfile,
          'title' | 'description' | 'location' | 'colorCode'
        >
      >;
    }>;
  }>;

  function coreBody(
    profile: ActivityProfile,
    settings: ActivityEditSettings,
    changes: CoreChanges,
    operationId: string,
  ) {
    return {
      operation_id: operationId,
      ...(changes.profile
        ? {
            profile: {
              expected_revision: profile.revision,
              title: changes.profile.title,
              description: changes.profile.description,
              location: changes.profile.location,
              color_code: changes.profile.colorCode,
            },
          }
        : {}),
      ...(changes.capture
        ? {
            capture: {
              mode_code: changes.capture,
              expected_state_ref: settings.capture.stateRef,
            },
          }
        : {}),
      ...(changes.reality
        ? {
            reality: {
              mode_code: changes.reality,
              expected_state_ref: settings.reality.stateRef,
            },
          }
        : {}),
      ...('reminderLeadMinutes' in changes && settings.reminderScheduleRef
        ? {
            reminder: {
              schedule_ref: settings.reminderScheduleRef,
              expected_state_ref: settings.reminderStateRef,
              enabled: changes.reminderLeadMinutes !== null,
              lead_minutes: changes.reminderLeadMinutes ?? 0,
            },
          }
        : {}),
    };
  }
  return Object.freeze({
    async applyAtomicEdit(
      profile: ActivityProfile,
      settings: ActivityEditSettings,
      edit: AtomicExtras,
      operationId: string,
    ): Promise<{ profile: ActivityProfile; settings: ActivityEditSettings }> {
      if (Object.keys(edit).length === 0) {
        throw new Error('Nessuna modifica da salvare.');
      }
      const ref = profile.activityRef;
      const response = await request(endpoint(ref, 'atomic-edit'), {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'X-Dante-CSRF': await csrf(),
        },
        body: JSON.stringify({
          ...(edit.occurrenceProfile || edit.sessionDeletions
            ? { operation_id: operationId }
            : {}),
          ...(edit.sessionDeletions
            ? {
                session_deletions: serializeRecordingDeletions(
                  edit.sessionDeletions,
                ),
              }
            : {}),
          ...(edit.draft
            ? { replan: replanBody(settings, edit.draft, operationId) }
            : {}),
          ...(edit.objectives
            ? { objectives: serializeActivityObjectiveEdits(edit.objectives) }
            : {}),
          ...(edit.changes
            ? { core: coreBody(profile, settings, edit.changes, operationId) }
            : {}),
          ...(edit.placementLock
            ? {
                placement_lock: {
                  schedule_ref: edit.placementLock.scheduleRef,
                  expected_revision: edit.placementLock.expectedRevision,
                  locked: edit.placementLock.locked,
                },
              }
            : {}),
          ...(edit.plannedNames?.length
            ? {
                planned_names: edit.plannedNames.map((row) => ({
                  schedule_ref: row.scheduleRef,
                  expected_name: row.expectedName,
                  name: row.name,
                })),
              }
            : {}),
          ...(edit.worlds ? { worlds: edit.worlds } : {}),
          ...(edit.lifeArea
            ? {
                life_area: {
                  operation_id: operationId,
                  expected_assignment_revision:
                    edit.lifeArea.expectedAssignmentRevision,
                  life_area_ref: edit.lifeArea.lifeAreaRef,
                  assign: edit.lifeArea.assign,
                  ...(edit.lifeArea.newArea
                    ? {
                        new_area: {
                          name: edit.lifeArea.newArea.name,
                          color_code: edit.lifeArea.newArea.colorCode,
                        },
                      }
                    : {}),
                  ...(edit.lifeArea.colorCode
                    ? {
                        expected_area_revision:
                          edit.lifeArea.expectedAreaRevision,
                        color_code: edit.lifeArea.colorCode,
                        icon_code: edit.lifeArea.iconCode ?? null,
                      }
                    : {}),
                },
              }
            : {}),
          ...(edit.occurrenceProfile
            ? {
                occurrence_profile: {
                  occurrence_ref: edit.occurrenceProfile.occurrenceRef,
                  expected_revision: edit.occurrenceProfile.expectedRevision,
                  expected_recurrence_state_ref:
                    edit.occurrenceProfile.expectedRecurrenceStateRef,
                  profile_patch: {
                    ...('title' in edit.occurrenceProfile.patch
                      ? { title: edit.occurrenceProfile.patch.title }
                      : {}),
                    ...('description' in edit.occurrenceProfile.patch
                      ? {
                          description: edit.occurrenceProfile.patch.description,
                        }
                      : {}),
                    ...('location' in edit.occurrenceProfile.patch
                      ? { location: edit.occurrenceProfile.patch.location }
                      : {}),
                    ...('colorCode' in edit.occurrenceProfile.patch
                      ? { color_code: edit.occurrenceProfile.patch.colorCode }
                      : {}),
                  },
                },
              }
            : {}),
        }),
      });
      const raw: unknown = await response.json();
      if (!response.ok) {
        const problem = object(raw);
        // Pydantic's technical validation text belongs in developer
        // diagnostics, not in the user-facing Activity Edit.
        if (response.status === 422) {
          throw new Error(
            'Modifica non salvata: alcuni dati non sono validi. ' +
              'Controlla le modifiche e riprova.',
          );
        }
        throw new Error(
          typeof problem.detail === 'string'
            ? problem.detail
            : 'Impossibile salvare le modifiche.',
        );
      }
      const saved = object(raw);
      const next = parseSnapshot(ref, saved.snapshot);
      const core = saved.core === null ? null : object(saved.core);
      const savedProfile = edit.occurrenceProfile
        ? await createRemoteActivityInspector(fetchFn).get(ref)
        : core
          ? parseProfile(core.profile)
          : profile;
      if (savedProfile.activityRef !== ref) {
        throw new Error('Identità dell’attività non valida.');
      }
      invalidateTemporalTimelineRead();
      invalidateTemporalPlanningRead();
      if (edit.sessionDeletions && typeof window !== 'undefined') {
        window.dispatchEvent(
          new CustomEvent('dante:session-changed', { detail: ref }),
        );
      }
      if (edit.changes?.capture) {
        invalidateActivitySessionCardCapability(ref);
        if (typeof window !== 'undefined') {
          window.dispatchEvent(
            new CustomEvent('dante:activity-session-capability-changed', {
              detail: ref,
            }),
          );
        }
      }
      return { profile: savedProfile, settings: next };
    },
    async refreshObjectives(
      ref: string,
      settings: ActivityEditSettings,
    ): Promise<ActivityEditSettings> {
      const objectives = await objectiveSource.listObjectives('activity', ref);
      invalidateTemporalPlanningRead();
      invalidateTemporalTimelineRead();
      return Object.freeze({
        ...settings,
        objectives: Object.freeze([...objectives]),
      });
    },

    async addObjective(
      ref: string,
      settings: ActivityEditSettings,
      definition: Readonly<{
        label: string;
        resultKind: ObjectiveKind;
        comparatorCode: ObjectiveComparator | null;
        targetValue: number | null;
        targetMin: number | null;
        targetMax: number | null;
        unitCode: string | null;
      }>,
      operationId: string,
    ): Promise<ActivityEditSettings> {
      if (
        !definition.label.trim() ||
        definition.label !== definition.label.trim()
      ) {
        throw new Error('Inserisci un nome valido per l’obiettivo.');
      }
      const objective = await objectiveSource.createObjective('activity', ref, {
        ...definition,
        operationId,
        presentationOrder:
          Math.max(
            -1,
            ...settings.objectives.map((row) => row.presentationOrder),
          ) + 1,
      });
      if (
        settings.objectives.some(
          (row) => row.objectiveRef === objective.objectiveRef,
        )
      ) {
        return settings;
      }
      invalidateTemporalTimelineRead();
      invalidateTemporalPlanningRead();
      return Object.freeze({
        ...settings,
        objectives: Object.freeze([...settings.objectives, objective]),
      });
    },
    async load(
      ref: string,
      signal?: AbortSignal,
    ): Promise<ActivityEditSettings> {
      return parseSnapshot(
        ref,
        await read(endpoint(ref, 'edit-snapshot'), signal),
      );
    },
    async loadChildCount(ref: string): Promise<number> {
      const tree = object(await read(endpoint(ref, 'children')));
      if (
        tree.parent_activity_ref !== ref ||
        !Array.isArray(tree.children) ||
        !tree.children.every((child: unknown) => {
          if (
            typeof child !== 'object' ||
            child === null ||
            Array.isArray(child)
          )
            return false;
          const record = child as Record<string, unknown>;
          return (
            typeof record.child_activity_ref === 'string' &&
            typeof record.child_title === 'string'
          );
        })
      ) {
        throw new Error(
          'La struttura delle sotto-attività non è verificabile.',
        );
      }
      return tree.children.length;
    },
    async previewReplan(
      ref: string,
      settings: ActivityEditSettings,
      draft: ActivityReplanDraft,
      operationId: string,
    ): Promise<readonly ActivityReplanChange[]> {
      const response = await request(endpoint(ref, 'replan-preview'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Dante-CSRF': await csrf(),
        },
        body: JSON.stringify(replanBody(settings, draft, operationId)),
      });
      if (!response.ok)
        throw new Error(
          response.status === 409
            ? 'La programmazione è cambiata. Riapri Modifica e riprova.'
            : 'La proposta non è valida. Controlla gli intervalli e le sessioni.',
        );
      const result = object(await response.json());
      if (result.activity_ref !== ref || !Array.isArray(result.changes)) {
        throw new Error('Anteprima della programmazione non valida.');
      }
      return result.changes.map((value: unknown) => {
        const row = object(value);
        if (
          (row.schedule_ref != null && typeof row.schedule_ref !== 'string') ||
          (row.client_ref != null && typeof row.client_ref !== 'string') ||
          typeof row.role !== 'string' ||
          (row.previous_start != null &&
            typeof row.previous_start !== 'string') ||
          (row.previous_end != null && typeof row.previous_end !== 'string') ||
          (row.proposed_start != null &&
            typeof row.proposed_start !== 'string') ||
          (row.proposed_end != null && typeof row.proposed_end !== 'string')
        ) {
          throw new Error('Riga dell’anteprima non valida.');
        }
        return {
          scheduleRef: optionalText(row.schedule_ref),
          clientRef: optionalText(row.client_ref),
          role: row.role,
          previousStart: optionalText(row.previous_start),
          previousEnd: optionalText(row.previous_end),
          proposedStart: optionalText(row.proposed_start),
          proposedEnd: optionalText(row.proposed_end),
        };
      });
    },
    async applyReplan(
      ref: string,
      settings: ActivityEditSettings,
      draft: ActivityReplanDraft,
      operationId: string,
    ): Promise<ActivityEditSettings> {
      const controller = new AbortController();
      let timer: ReturnType<typeof setTimeout> | undefined;
      const timeout = new Promise<never>((_, reject) => {
        timer = setTimeout(() => {
          controller.abort();
          reject(
            new Error(
              'Salvataggio troppo lento. Controlla la connessione e riprova.',
            ),
          );
        }, 20_000);
      });
      try {
        return await Promise.race([
          timeout,
          (async () => {
            const response = await request(endpoint(ref, 'replan'), {
              method: 'PUT',
              signal: controller.signal,
              headers: {
                'Content-Type': 'application/json',
                'X-Dante-CSRF': await csrf(controller.signal),
              },
              body: JSON.stringify({
                ...replanBody(settings, draft, operationId),
              }),
            });
            if (!response.ok)
              throw new Error(
                response.status === 409
                  ? 'La programmazione è cambiata o è protetta. Riapri Modifica e riprova.'
                  : 'Impossibile salvare la programmazione.',
              );
            const saved = parseSnapshot(ref, await response.json());
            invalidateTemporalTimelineRead();
            invalidateTemporalPlanningRead();
            return saved;
          })(),
        ]);
      } finally {
        if (timer) clearTimeout(timer);
      }
    },
    async loadLifeAreaChoice(ref: string): Promise<ActivityLifeAreaChoice> {
      const [rawAreas, rawAssignments] = await Promise.all([
        read('/api/v1/temporal/life-areas'),
        read('/api/v1/temporal/life-area-assignments'),
      ]);
      if (!Array.isArray(rawAreas) || !Array.isArray(rawAssignments)) {
        throw new Error('Catalogo delle aree non valido.');
      }
      const options = rawAreas
        .map(object)
        .filter((item) => item.archived === false)
        .map((item) => {
          if (
            typeof item.life_area_ref !== 'string' ||
            typeof item.name !== 'string' ||
            !item.name.trim()
          ) {
            throw new Error('Area non valida.');
          }
          return Object.freeze({
            ref: item.life_area_ref,
            name: item.name,
            revision: typeof item.revision === 'number' ? item.revision : 1,
            iconCode:
              typeof item.icon_code === 'string' ? item.icon_code : null,
            colorCode:
              typeof item.color_code === 'string' ? item.color_code : null,
          });
        });
      const rows = rawAssignments
        .map(object)
        .filter(
          (item) =>
            item.subject_kind === 'activity' && item.subject_native_ref === ref,
        );
      if (rows.length > 1) {
        throw new Error('Assegnazioni delle aree incoerenti.');
      }
      const current = rows[0];
      if (
        current &&
        ((current.life_area_ref !== null &&
          typeof current.life_area_ref !== 'string') ||
          typeof current.assignment_revision !== 'number' ||
          !Number.isSafeInteger(current.assignment_revision) ||
          current.assignment_revision < 1)
      ) {
        throw new Error('Revisione dell’area non valida.');
      }
      return Object.freeze({
        options: Object.freeze(options),
        currentRef:
          current && typeof current.life_area_ref === 'string'
            ? current.life_area_ref
            : null,
        currentRevision: current ? Number(current.assignment_revision) : 0,
      });
    },
    async createLifeArea(
      name: string,
      operationId: string,
    ): Promise<
      Readonly<{
        ref: string;
        name: string;
        revision: number;
        iconCode: string | null;
        colorCode: string | null;
      }>
    > {
      const canonical = name.trim().replace(/\s+/g, ' ');
      if (!canonical || canonical.length > 100)
        throw new Error('Inserisci un nome valido per l’area.');
      const response = await request('/api/v1/temporal/life-areas', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Dante-CSRF': await csrf(),
        },
        body: JSON.stringify({ operation_id: operationId, name: canonical }),
      });
      if (!response.ok)
        throw new Error(
          response.status === 409
            ? 'Esiste già un’area con questo nome. Selezionala dall’elenco.'
            : 'Impossibile creare l’area.',
        );
      const created = object(await response.json());
      if (
        typeof created.life_area_ref !== 'string' ||
        created.name !== canonical
      ) {
        throw new Error('Risposta dell’area non valida.');
      }
      if (
        !Number.isSafeInteger(created.revision) ||
        Number(created.revision) < 1
      ) {
        throw new Error('Revisione della nuova area non valida.');
      }
      return Object.freeze({
        ref: created.life_area_ref,
        name: canonical,
        revision: Number(created.revision),
        iconCode:
          typeof created.icon_code === 'string' ? created.icon_code : null,
        colorCode:
          typeof created.color_code === 'string' ? created.color_code : null,
      });
    },
    async setLifeAreaAppearance(
      area: Readonly<{
        ref: string;
        name: string;
        revision?: number;
        colorCode?: string | null;
        iconCode?: string | null;
      }>,
      colorCode: string,
      operationId: string,
    ): Promise<
      Readonly<{
        ref: string;
        name: string;
        revision: number;
        colorCode: string;
        iconCode: string | null;
      }>
    > {
      if (
        !/^#[0-9a-f]{6}$/i.test(colorCode) ||
        !Number.isSafeInteger(area.revision) ||
        (area.revision ?? 0) < 1
      ) {
        throw new Error('Colore o revisione dell’area non validi.');
      }
      const canonical = colorCode.toUpperCase();
      const response = await request(
        `/api/v1/temporal/life-areas/${encodeURIComponent(area.ref)}/appearance`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'X-Dante-CSRF': await csrf(),
          },
          body: JSON.stringify({
            operation_id: operationId,
            expected_revision: area.revision,
            icon_code: area.iconCode ?? null,
            color_code: canonical,
          }),
        },
      );
      if (!response.ok)
        throw new Error(
          response.status === 409
            ? 'Il colore dell’area è cambiato. Riapri Modifica.'
            : 'Impossibile salvare il colore dell’area.',
        );
      const saved = object(await response.json());
      if (
        saved.life_area_ref !== area.ref ||
        !Number.isSafeInteger(saved.accepted_revision)
      ) {
        throw new Error('Risposta del colore dell’area non valida.');
      }
      invalidateTemporalTimelineRead();
      invalidateTemporalPlanningRead();
      return Object.freeze({
        ref: area.ref,
        name: area.name,
        revision: Number(saved.accepted_revision),
        colorCode: canonical,
        iconCode: area.iconCode ?? null,
      });
    },
    async assignLifeArea(
      ref: string,
      current: ActivityLifeAreaChoice,
      nextRef: string | null,
      operationId: string,
    ): Promise<ActivityLifeAreaChoice> {
      if (
        nextRef !== null &&
        !current.options.some((area) => area.ref === nextRef)
      ) {
        throw new Error('Seleziona un’area valida.');
      }
      const response = await request(
        `/api/v1/temporal/life-area-assignments/activities/${encodeURIComponent(ref)}`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'X-Dante-CSRF': await csrf(),
          },
          body: JSON.stringify({
            operation_id: operationId,
            life_area_ref: nextRef,
            expected_assignment_revision: current.currentRevision,
          }),
        },
      );
      if (!response.ok) {
        throw new Error(
          response.status === 409
            ? 'L’area è cambiata. Ricarica l’attività e riprova.'
            : 'Impossibile aggiornare l’area.',
        );
      }
      const saved = object(await response.json());
      if (
        saved.subject_kind !== 'activity' ||
        saved.subject_native_ref !== ref ||
        saved.life_area_ref !== nextRef ||
        !Number.isSafeInteger(saved.assignment_revision) ||
        Number(saved.assignment_revision) <= current.currentRevision
      ) {
        throw new Error('Assegnazione dell’area non valida.');
      }
      invalidateTemporalTimelineRead();
      invalidateTemporalPlanningRead();
      return Object.freeze({
        ...current,
        currentRef: nextRef,
        currentRevision: Number(saved.assignment_revision),
      });
    },
    async revisePlannedName(
      activityRef: string,
      scheduleRef: string,
      expectedName: string | null,
      newName: string | null,
    ): Promise<string | null> {
      if (
        newName !== null &&
        (!newName.trim() || newName !== newName.trim() || newName.length > 300)
      )
        throw new Error('Nome sessione non valido.');
      const response = await request(
        '/api/v1/temporal/activities/' +
          encodeURIComponent(activityRef) +
          '/planned-sessions/' +
          encodeURIComponent(scheduleRef) +
          '/name',
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'X-Dante-CSRF': await csrf(),
          },
          body: JSON.stringify({ expected_name: expectedName, name: newName }),
        },
      );
      if (!response.ok)
        throw new Error(
          response.status === 409
            ? 'Il nome della sessione è cambiato. Ricarica l’attività.'
            : 'Impossibile modificare il nome della sessione.',
        );
      const saved = object(await response.json());
      if (
        saved.schedule_ref !== scheduleRef ||
        saved.display_name !== newName
      ) {
        throw new Error('Risposta sessione non valida.');
      }
      invalidateTemporalTimelineRead();
      invalidateTemporalPlanningRead();
      return newName;
    },
    async setPlacementProtected(
      settings: ActivityEditSettings,
      locked: boolean,
    ): Promise<ActivityEditSettings> {
      if (
        !settings.placementLockScheduleRef ||
        settings.placementLockRevision === null
      ) {
        throw new Error('La protezione non è disponibile per questa attività.');
      }
      const scheduleRef = settings.placementLockScheduleRef;
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 12_000);
      try {
        const response = await request(
          `/api/v1/temporal/schedules/${encodeURIComponent(scheduleRef)}/placement-lock`,
          {
            method: 'PUT',
            signal: controller.signal,
            headers: {
              'Content-Type': 'application/json',
              'X-Dante-CSRF': await csrf(controller.signal),
            },
            body: JSON.stringify({
              locked,
              expected_revision:
                settings.placementLockRevision === 0
                  ? null
                  : settings.placementLockRevision,
            }),
          },
        );
        if (!response.ok) {
          throw new Error(
            response.status === 409
              ? 'La protezione è cambiata. Ricarica l’attività e riprova.'
              : 'Impossibile aggiornare la protezione della collocazione.',
          );
        }
        const saved = object(await response.json());
        if (
          saved.schedule_ref !== scheduleRef ||
          saved.locked !== locked ||
          !Number.isInteger(saved.revision)
        ) {
          throw new Error(
            'Risposta non valida per la protezione della collocazione.',
          );
        }
        invalidateTemporalTimelineRead();
        invalidateTemporalPlanningRead();
        return Object.freeze({
          ...settings,
          placementProtected: locked,
          placementLockRevision: Number(saved.revision),
        });
      } catch (error) {
        if (controller.signal.aborted) {
          throw new Error('Blocco non salvato. Riprova.', { cause: error });
        }
        throw error;
      } finally {
        clearTimeout(timer);
      }
    },
    async saveCore(
      profile: ActivityProfile,
      settings: ActivityEditSettings,
      changes: Readonly<{
        profile?: Pick<
          ActivityProfile,
          'title' | 'description' | 'location' | 'colorCode'
        >;
        capture?: SessionCaptureMode;
        reality?: RealityMode;
        reminderLeadMinutes?: number | null;
      }>,
      operationId: string,
    ): Promise<{ profile: ActivityProfile; settings: ActivityEditSettings }> {
      const controller = new AbortController();
      let timer: ReturnType<typeof setTimeout> | undefined;
      const timeout = new Promise<never>((_, reject) => {
        timer = setTimeout(() => {
          controller.abort();
          reject(
            new Error(
              'Salvataggio troppo lento. Controlla la connessione e riprova.',
            ),
          );
        }, 20_000);
      });
      const save = async () => {
        const response = await request(
          endpoint(profile.activityRef, 'core-edit'),
          {
            method: 'PUT',
            signal: controller.signal,
            headers: {
              'Content-Type': 'application/json',
              'X-Dante-CSRF': await csrf(controller.signal),
            },
            body: JSON.stringify(
              coreBody(profile, settings, changes, operationId),
            ),
          },
        );
        if (!response.ok)
          throw new Error(
            response.status === 409
              ? 'L’attività è cambiata. Riapri Modifica e riprova.'
              : 'Impossibile salvare le impostazioni dell’attività.',
          );
        const result = object(await response.json());
        const savedProfile = parseProfile(result.profile);
        if (savedProfile.activityRef !== profile.activityRef) {
          throw new Error('Identità dell’attività non valida.');
        }
        const savedSettings = Object.freeze({
          ...settings,
          capture: capture(result.capture, profile.activityRef),
          reality: reality(result.reality, profile.activityRef),
          ...('reminderLeadMinutes' in changes
            ? {
                reminderLeadMinutes: changes.reminderLeadMinutes ?? null,
                reminderStateRef: state(
                  object(result.reminder).material_state_ref,
                ),
              }
            : {}),
        });
        invalidateTemporalTimelineRead();
        invalidateTemporalPlanningRead();
        if (changes.capture) {
          invalidateActivitySessionCardCapability(profile.activityRef);
          if (typeof window !== 'undefined') {
            window.dispatchEvent(
              new CustomEvent('dante:activity-session-capability-changed', {
                detail: profile.activityRef,
              }),
            );
          }
        }
        return { profile: savedProfile, settings: savedSettings };
      };
      try {
        return await Promise.race([save(), timeout]);
      } finally {
        clearTimeout(timer);
      }
    },
  });
}
