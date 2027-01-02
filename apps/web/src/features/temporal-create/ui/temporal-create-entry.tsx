import type { PlainDate } from '@dante/time';
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';

import {
  createRemoteTemporalAuthoringDataSource,
  systemTemporalIdFactory,
  type TemporalAuthoringDataSource,
  type TemporalAuthoredActivityResult,
  type TemporalAuthoredEventResult,
  type TemporalValidationIssue,
} from '../../temporal';
import { createRemoteScheduleReminderDataSource } from '../../temporal/remote-schedule-reminder-data-source';
import { createRemoteTemporalResponsibilityDataSource } from '../../temporal/remote-responsibility-data-source';
import { invalidateTemporalTimelineRead } from '../../temporal/timeline-invalidation';
import { createRemoteRecurringAuthoringDataSource } from '../application/remote-recurring-authoring';
import {
  createRemoteDraftVault,
  DraftVaultCapacityError,
  notifyDraftVaultUpdated,
  type DraftVaultItem,
  type DraftVaultSnapshot,
} from '../application/remote-draft-vault';
import {
  buildTemporalCreateActivityRecurrence,
  buildTemporalCreateEventRecurrence,
  buildTemporalCreateRecurringEventPolicy,
} from '../application/temporal-create-b14-runtime';
import {
  createLocalTemporalCreateRuntime,
  type TemporalCreateAppliedEffect,
  type TemporalCreatePreparedOperation,
  type TemporalCreateRuntime,
} from '../application/temporal-create-runtime';
import {
  applyTemporalCreateFieldSeed,
  type TemporalCreateFieldSeed,
} from '../application/temporal-create-seed';
import {
  temporalCreateTimelinePreviewFromFields,
  type TemporalCreateTimelineProjection,
} from '../application/temporal-create-projection';
import {
  createTemporalCreateEventRealityFinalizer,
  createTemporalCreateRealityFinalizer,
} from '../application/temporal-create-reality-finalizer';
import {
  buildTemporalCreateLifeAreaInput,
  buildTemporalCreateObjectiveTemplates,
  buildTemporalCreateRecurringActivityTemplate,
  buildTemporalCreateU2Request,
  temporalCreateHasU6Structure,
  temporalCreateRecurringEventSharedIntentSupported,
  temporalCreateU2QuickIntentSupported,
  temporalCreateU2QuickUnsupportedReason,
  validateTemporalCreateU2QuickFields,
  validateTemporalCreateU6StructureIssue,
} from '../application/temporal-create-u2-submit';
import {
  continueTemporalCreateEditing,
  createTemporalCreateFields,
  createTemporalCreateSession,
  discardTemporalCreateSession,
  requestTemporalCreateClose,
  setTemporalCreateSurface,
  updateTemporalCreateFields,
  type TemporalCreateSession,
  type TemporalCreateSurface,
} from '../model/temporal-create-session';
import {
  createTemporalCreateU2AuthoringDraft,
  type TemporalCreateU2AuthoringDraft,
} from '../model/temporal-create-u2-authoring';
import type { ActivityDuplicateSeed } from '../application/activity-duplicate-seed';
import {
  TemporalCreateComposer,
  type TemporalCreateContextOption,
} from './temporal-create-composer';

import { DraftVaultCapacityDialog } from './draft-vault-capacity-dialog';

import './temporal-create.css';
import './temporal-create-u1.css';
import './temporal-create-u1-polish.css';

type InvocationAnchor = Readonly<{
  left: number;
  top: number;
  bottom: number;
}>;

const COMPACT_HOME_QUERY = '(max-width: 1120px)';

function subscribeCompactHome(onChange: () => void): () => void {
  if (
    typeof window === 'undefined' ||
    typeof window.matchMedia !== 'function'
  ) {
    return () => undefined;
  }
  const media = window.matchMedia(COMPACT_HOME_QUERY);
  media.addEventListener('change', onChange);
  return () => media.removeEventListener('change', onChange);
}

function isCompactHome(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia(COMPACT_HOME_QUERY).matches
  );
}

export type TemporalCreateInvocation = Readonly<{
  id: number;
  date: PlainDate;
  startMinute?: number;
  durationMinutes?: number;
  seed?: TemporalCreateFieldSeed;
  duplicate?: ActivityDuplicateSeed;
  anchor?: InvocationAnchor;
}>;

export type TemporalCreateEntryProps = Readonly<{
  defaultDate: PlainDate;
  contexts: readonly TemporalCreateContextOption[];
  request?: TemporalCreateInvocation | null;
  runtime?: TemporalCreateRuntime;
  authoringDataSource?: TemporalAuthoringDataSource;
  onPreview: (projection: TemporalCreateTimelineProjection | null) => void;
  onApplied: (effect: TemporalCreateAppliedEffect) => boolean;
  onAuthoredDateSpan?: (
    kind: 'activity' | 'event',
    authored: TemporalAuthoredActivityResult | TemporalAuthoredEventResult,
  ) => void;
  onBeforeOpen?: (() => void) | undefined;
  creationEnabled?: boolean | undefined;
  draftRequest?: Readonly<{
    id: number;
    item: DraftVaultItem;
    duplicate: boolean;
  }> | null;
}>;

function minuteToInput(minute: number): string {
  const safe = Math.max(0, Math.min(1435, Math.round(minute / 5) * 5));
  return `${String(Math.floor(safe / 60)).padStart(2, '0')}:${String(
    safe % 60,
  ).padStart(2, '0')}`;
}

export function TemporalCreateEntry({
  defaultDate,
  contexts,
  request,
  runtime: runtimeOverride,
  authoringDataSource: authoringDataSourceOverride,
  onPreview,
  onApplied,
  onAuthoredDateSpan,
  onBeforeOpen,
  creationEnabled = true,
  draftRequest,
}: TemporalCreateEntryProps) {
  const { t, i18n } = useTranslation('common');
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const focusReturnRef = useRef<HTMLElement | null>(null);
  const [runtime] = useState(
    () => runtimeOverride ?? createLocalTemporalCreateRuntime(),
  );
  const [authoringDataSource] = useState(
    () =>
      authoringDataSourceOverride ?? createRemoteTemporalAuthoringDataSource(),
  );
  const [reminderDataSource] = useState(() =>
    createRemoteScheduleReminderDataSource(),
  );
  const [draftVault] = useState(createRemoteDraftVault);
  const currentVaultDraft = useRef<DraftVaultItem | null>(null);
  const pendingVaultSave = useRef<{
    draftRef: string;
    revision: number | null;
    operationId: string;
  } | null>(null);
  const draftRequestSeen = useRef<number | null>(null);
  const [recurringAuthoringDataSource] = useState(() =>
    createRemoteRecurringAuthoringDataSource(),
  );
  const [responsibilityDataSource] = useState(() =>
    createRemoteTemporalResponsibilityDataSource(),
  );
  const requestSeenRef = useRef<number | null>(null);
  const preparedRef = useRef<TemporalCreatePreparedOperation | null>(null);
  const partialPostCreateRef = useRef<(() => Promise<void>) | null>(null);
  const [u2Draft, setU2Draft] = useState<TemporalCreateU2AuthoringDraft>(() =>
    createTemporalCreateU2AuthoringDraft(createTemporalCreateFields()),
  );
  const u2DraftRef = useRef(u2Draft);
  const [postCreateRetry, setPostCreateRetry] = useState(false);
  const commitInFlightRef = useRef(false);
  const [open, setOpen] = useState(false);
  const [session, setSession] = useState<TemporalCreateSession>(() =>
    createTemporalCreateSession(),
  );
  const [issues, setIssues] = useState<readonly TemporalValidationIssue[]>([]);
  const [lifecycle, setLifecycle] = useState<'idle' | 'pending' | 'failed'>(
    'idle',
  );
  const [failureMessage, setFailureMessage] = useState('');
  const [vaultCapacityOpen, setVaultCapacityOpen] = useState(false);
  const [failureTarget, setFailureTarget] = useState<string | null>(null);

  const freshFields = useCallback(
    (
      date: PlainDate,
      startMinute?: number,
      durationMinutes?: number,
      seed?: TemporalCreateFieldSeed,
    ) => {
      const zone = runtime.clock.timeZoneId();
      const targetDate = seed?.date ?? date.toString();
      let minute = startMinute;
      if (minute === undefined) {
        if (targetDate === runtime.clock.today(zone).toString()) {
          const now = runtime.clock.now().toZonedDateTimeISO(zone);
          minute = Math.ceil((now.hour * 60 + now.minute) / 15) * 15;
        } else {
          minute = 9 * 60;
        }
      }
      const base = createTemporalCreateFields({
        date: targetDate,
        timeSemantics: 'timed',
        startTime: seed?.startTime ?? minuteToInput(minute),
        durationMinutes: seed?.durationMinutes ?? durationMinutes ?? 30,
        timeMode: 'zoned',
        timeZoneId: seed?.timeZoneId ?? zone,
        contextId: seed?.contextId ?? '',
      });
      return seed ? applyTemporalCreateFieldSeed(base, seed) : base;
    },
    [runtime],
  );

  const restoreComposerFocus = useCallback(() => {
    const target = focusReturnRef.current ?? triggerRef.current;
    requestAnimationFrame(() => {
      if (target?.isConnected) {
        target.focus({ preventScroll: true });
      } else {
        triggerRef.current?.focus({ preventScroll: true });
      }
    });
  }, []);

  const closeComposer = useCallback(
    (restoreFocus = true) => {
      setOpen(false);
      setIssues([]);
      setFailureMessage('');
      setVaultCapacityOpen(false);
      setLifecycle('idle');
      preparedRef.current = null;
      partialPostCreateRef.current = null;
      setPostCreateRetry(false);
      commitInFlightRef.current = false;
      pendingVaultSave.current = null;
      currentVaultDraft.current = null;
      onPreview(null);
      if (restoreFocus) restoreComposerFocus();
    },
    [onPreview, restoreComposerFocus],
  );

  const openComposer = useCallback(
    (
      date: PlainDate,
      startMinute?: number,
      durationMinutes?: number,
      seed?: TemporalCreateFieldSeed,
      duplicate?: ActivityDuplicateSeed,
      externalAnchor?: InvocationAnchor,
      focusReturnTarget?: HTMLElement | null,
    ) => {
      onBeforeOpen?.();
      currentVaultDraft.current = null;
      pendingVaultSave.current = null;
      const fields = freshFields(date, startMinute, durationMinutes, seed);
      const initialDraft = createTemporalCreateU2AuthoringDraft(fields);
      const seededArea = contexts.find(
        (context) => context.id === fields.contextId,
      );
      const areaDraft = seededArea
        ? Object.freeze({
            ...initialDraft,
            lifeArea: Object.freeze({
              kind: 'existing' as const,
              lifeAreaRef: seededArea.id,
              label: seededArea.label,
              expectedRevision: seededArea.revision ?? 1,
              colorCode: seededArea.colorCode ?? null,
              colorChanged: false,
            }),
          })
        : initialDraft;
      u2DraftRef.current = duplicate
        ? Object.freeze({ ...areaDraft, ...duplicate.advanced })
        : areaDraft;
      setU2Draft(u2DraftRef.current);
      setSession(
        duplicate
          ? setTemporalCreateSurface(
              createTemporalCreateSession(fields),
              'full',
            )
          : createTemporalCreateSession(fields),
      );
      setIssues([]);
      setFailureMessage('');
      setLifecycle('idle');
      preparedRef.current = null;
      partialPostCreateRef.current = null;
      setPostCreateRetry(false);
      focusReturnRef.current = focusReturnTarget ?? triggerRef.current;
      void externalAnchor;
      setOpen(true);
    },
    [contexts, freshFields, onBeforeOpen],
  );

  useEffect(() => {
    if (!request || requestSeenRef.current === request.id || open) return;
    const frame = requestAnimationFrame(() => {
      // A context refresh can change openComposer and cancel a pending frame.
      // A cancelled request must remain eligible for the next effect; only
      // acknowledge it once the composer has actually been opened.
      openComposer(
        request.date,
        request.startMinute,
        request.durationMinutes,
        request.seed,
        request.duplicate,
        request.anchor,
        document.querySelector<HTMLElement>('.timeline-grid'),
      );
      requestSeenRef.current = request.id;
    });
    return () => cancelAnimationFrame(frame);
  }, [open, openComposer, request]);

  useEffect(() => {
    if (!draftRequest || draftRequestSeen.current === draftRequest.id || open)
      return;
    draftRequestSeen.current = draftRequest.id;
    const selected = draftRequest.item;
    const snapshot = selected.payload;
    const restored = createTemporalCreateSession(snapshot.fields);
    // Vault items are inert snapshots, never a separate editor: Resume and
    // Duplicate always reopen the real advanced Create form, even when the
    // snapshot was originally saved from Quick Create.
    const nextSession = setTemporalCreateSurface(restored, 'full');
    onBeforeOpen?.();
    currentVaultDraft.current = draftRequest.duplicate ? null : selected;
    pendingVaultSave.current = null;
    u2DraftRef.current = snapshot.advanced;
    setU2Draft(snapshot.advanced);
    setSession(nextSession);
    setIssues([]);
    setFailureMessage('');
    setFailureTarget(null);
    setLifecycle('idle');
    preparedRef.current = null;
    partialPostCreateRef.current = null;
    setPostCreateRetry(false);
    focusReturnRef.current = document.querySelector<HTMLElement>(
      '.dante-timeline-actions',
    );
    setOpen(true);
  }, [draftRequest, onBeforeOpen, open]);

  useEffect(() => {
    if (!open || session.closeDecision === 'confirm-discard') {
      onPreview(null);
      return;
    }
    onPreview(temporalCreateTimelinePreviewFromFields(session.draft.current));
    return () => onPreview(null);
  }, [onPreview, open, session.closeDecision, session.draft]);

  const requestClose = () => {
    if (lifecycle === 'pending') return;
    if (session.draft.current.title.trim().length === 0) {
      closeComposer();
      return;
    }
    const requestResult = requestTemporalCreateClose(session);
    if (requestResult.shouldClose) {
      closeComposer();
      return;
    }
    setSession(requestResult.session);
  };

  const currentDraft = session.draft.current;
  const patch = useCallback(
    (next: Partial<TemporalCreateSession['draft']['current']>) => {
      if (partialPostCreateRef.current !== null) return;
      const merged = { ...currentDraft, ...next };
      const eligibleReminder =
        merged.timeSemantics === 'timed' && merged.timeMode === 'zoned';
      const boundedNext = eligibleReminder
        ? next
        : {
            ...next,
            confirmation: { ...merged.confirmation, reminderLeadMinutes: null },
          };
      preparedRef.current = null;
      pendingVaultSave.current = null;
      setIssues([]);
      setFailureMessage('');
      setFailureTarget(null);
      setLifecycle('idle');
      setSession((current) => updateTemporalCreateFields(current, boundedNext));
    },
    [currentDraft],
  );

  useEffect(() => {
    if (!open) {
      return;
    }
    // Home's Timeline gestures may reseed an already-open composer.
    // Update the real React draft: the visible date is no longer an input.
    const reseed = (event: Event) => {
      if (!(event instanceof CustomEvent)) {
        return;
      }
      const detail: unknown = event.detail;
      if (
        typeof detail !== 'object' ||
        detail === null ||
        !('date' in detail) ||
        !('startTime' in detail) ||
        typeof detail.date !== 'string' ||
        typeof detail.startTime !== 'string' ||
        !/^\d{4}-\d{2}-\d{2}$/.test(detail.date) ||
        !/^([01]\d|2[0-3]):[0-5]\d$/.test(detail.startTime)
      ) {
        return;
      }
      patch({
        date: detail.date,
        startTime: detail.startTime,
        timeSemantics: 'timed',
      });
    };
    document.addEventListener('dante:temporal-create-reseed', reseed);
    return () => {
      document.removeEventListener('dante:temporal-create-reseed', reseed);
    };
  }, [open, patch]);

  const changeSurface = (surface: TemporalCreateSurface) => {
    setSession((current) => setTemporalCreateSurface(current, surface));
  };

  const continueEditing = () => {
    setSession((current) => continueTemporalCreateEditing(current));
    // The discard confirmation is portaled to document.body, outside the
    // composer keydown boundary. Restore focus when that portal unmounts.
    requestAnimationFrame(() => {
      document
        .querySelector<HTMLInputElement>(
          '[data-temporal-create="composer"] [data-create-path="title"]',
        )
        ?.focus({ preventScroll: true });
    });
  };

  const saveDraft = async () => {
    if (commitInFlightRef.current || partialPostCreateRef.current !== null)
      return;
    const existing = currentVaultDraft.current;
    const operation = pendingVaultSave.current ?? {
      draftRef: existing?.draftRef ?? crypto.randomUUID(),
      revision: existing?.revision ?? null,
      operationId: crypto.randomUUID(),
    };
    pendingVaultSave.current = operation;
    const payload: DraftVaultSnapshot = {
      version: 1,
      fields: session.draft.current,
      advanced: u2DraftRef.current,
      surface: session.surface,
    };
    commitInFlightRef.current = true;
    setLifecycle('pending');
    setFailureMessage('');
    setFailureTarget(null);
    try {
      const saved = await draftVault.save(payload, operation);
      currentVaultDraft.current = saved;
      notifyDraftVaultUpdated();
      closeComposer();
    } catch (reason) {
      if (reason instanceof DraftVaultCapacityError) {
        setLifecycle('idle');
        // Never discard or close Create because the Vault reached capacity.
        pendingVaultSave.current = null;
        setFailureMessage('');
        setVaultCapacityOpen(true);
      } else {
        setLifecycle('failed');
        setFailureMessage(
          reason instanceof Error
            ? reason.message
            : 'Impossibile salvare la bozza.',
        );
      }
    } finally {
      commitInFlightRef.current = false;
    }
  };

  const consumeDraftAfterCreate = async (): Promise<boolean> => {
    const item = currentVaultDraft.current;
    if (!item) return true;
    try {
      await draftVault.remove(item);
      notifyDraftVaultUpdated();
      currentVaultDraft.current = null;
      return true;
    } catch {
      // Creation already committed. Retry removal only; never create again.
      partialPostCreateRef.current = async () => {
        await draftVault.remove(item);
        notifyDraftVaultUpdated();
        currentVaultDraft.current = null;
      };
      setPostCreateRetry(true);
      setLifecycle('failed');
      setFailureMessage(
        'Elemento creato, ma la bozza non è stata rimossa. ' +
          'Riprova la pulizia senza creare un duplicato.',
      );
      return false;
    }
  };

  const rejectInvalidLifeAreaName = (): boolean => {
    const area = u2DraftRef.current.lifeArea;
    if (area.kind !== 'new' || area.name.length <= 100) return false;
    setFailureTarget('contextId');
    setFailureMessage(
      i18n.language.toLowerCase().startsWith('it')
        ? 'Il nome dell’area può contenere al massimo 100 caratteri.'
        : 'An Area name can contain at most 100 characters.',
    );
    setLifecycle('failed');
    return true;
  };

  const executeU2Quick = async (
    fields: TemporalCreateSession['draft']['current'],
  ): Promise<boolean> => {
    if (rejectInvalidLifeAreaName()) return false;
    const structureIssue = validateTemporalCreateU6StructureIssue(
      fields,
      u2DraftRef.current,
    );
    if (structureIssue !== null) {
      setFailureTarget(structureIssue.target);
      setFailureMessage(
        i18n.language.toLowerCase().startsWith('it')
          ? structureIssue.messageIt
          : structureIssue.messageEn,
      );
      setLifecycle('failed');
      return false;
    }
    const validation = validateTemporalCreateU2QuickFields(fields);
    if (validation.length > 0) {
      setIssues(validation);
      return false;
    }

    try {
      buildTemporalCreateObjectiveTemplates(u2DraftRef.current);
    } catch (reason) {
      setFailureTarget('objectives');
      setFailureMessage(
        reason instanceof Error ? reason.message : 'Obiettivi non validi.',
      );
      setLifecycle('failed');
      return false;
    }

    const mapped = buildTemporalCreateU2Request(
      fields,
      u2DraftRef.current,
      systemTemporalIdFactory.operationId(),
    );
    commitInFlightRef.current = true;
    setLifecycle('pending');
    setIssues([]);
    setFailureMessage('');
    try {
      const activityAuthored =
        mapped.kind === 'activity'
          ? await authoringDataSource.authorActivity(mapped.request)
          : null;
      const eventAuthored =
        mapped.kind === 'event'
          ? await authoringDataSource.authorEvent(mapped.request)
          : null;
      const authored = activityAuthored ?? eventAuthored;
      if (!authored) throw new Error('Temporal authoring returned no result.');

      const finalizeReality = activityAuthored
        ? createTemporalCreateRealityFinalizer(
            activityAuthored,
            u2DraftRef.current,
          )
        : eventAuthored
          ? createTemporalCreateEventRealityFinalizer(
              eventAuthored,
              u2DraftRef.current,
            )
          : null;
      const reminderLeadMinutes = fields.confirmation.reminderLeadMinutes;
      const scheduleRef = authored.schedule?.scheduleRef ?? null;
      const eventRef = eventAuthored?.item.subjectRef ?? null;
      const participantCommands =
        eventRef === null
          ? Object.freeze([])
          : Object.freeze(
              u2DraftRef.current.eventParticipants.map((participant) =>
                Object.freeze({
                  participant,
                  operationId: systemTemporalIdFactory.operationId(),
                }),
              ),
            );
      if (reminderLeadMinutes !== null && scheduleRef === null) {
        throw new Error(
          i18n.language.toLowerCase().startsWith('en')
            ? 'The item was created, but no Schedule is available for its reminder.'
            : 'La creazione è riuscita, ma non esiste uno Schedule a cui collegare il promemoria.',
        );
      }
      const reminderOperationId =
        reminderLeadMinutes === null
          ? null
          : systemTemporalIdFactory.operationId();
      const finalizePostCreate = async () => {
        await finalizeReality?.();
        if (
          reminderLeadMinutes !== null &&
          scheduleRef !== null &&
          reminderOperationId !== null
        ) {
          await reminderDataSource.configure(scheduleRef, {
            operationId: reminderOperationId,
            expectedMaterialStateRef: null,
            enabled: true,
            leadMinutes: reminderLeadMinutes,
          });
        }
        if (eventRef !== null) {
          for (const command of participantCommands) {
            await responsibilityDataSource.setExpectedParticipation(eventRef, {
              operationId: command.operationId,
              ...(command.participant.personRef === 'self'
                ? {}
                : { participant: command.participant.personRef }),
              requirementCode: command.participant.requirementCode,
              expectedRequirementCode: null,
            });
          }
        }
      };
      try {
        await finalizePostCreate();
      } catch {
        partialPostCreateRef.current = finalizePostCreate;
        setPostCreateRetry(true);
        setLifecycle('failed');
        setFailureMessage(
          i18n.language.toLowerCase().startsWith('en')
            ? 'The item was created, but a follow-up configuration was not saved. Retry safely without creating a duplicate.'
            : 'La creazione è riuscita, ma una configurazione successiva non è stata salvata. Riprova in sicurezza senza creare un duplicato.',
        );
        return false;
      }

      // U2 has no local undo effect. Show the accepted Schedule as soon as
      // its post-create writes finish, before the canonical read catches up.
      if (authored.schedule?.placement.kind === 'date-span') {
        onAuthoredDateSpan?.(mapped.kind, authored);
      }

      invalidateTemporalTimelineRead();
      if (!(await consumeDraftAfterCreate())) return false;
      setSession(discardTemporalCreateSession(freshFields(defaultDate)));
      closeComposer();
      return true;
    } catch (reason) {
      setLifecycle('failed');
      setFailureMessage(
        reason instanceof Error
          ? reason.message
          : t(($) => $.common.home.timeline.create.failure),
      );
      return false;
    } finally {
      commitInFlightRef.current = false;
    }
  };

  const executeRecurringActivity = async (
    fields: TemporalCreateSession['draft']['current'],
  ): Promise<boolean> => {
    if (rejectInvalidLifeAreaName()) return false;
    const structureIssue = validateTemporalCreateU6StructureIssue(
      fields,
      u2DraftRef.current,
    );
    if (structureIssue !== null) {
      setFailureTarget(structureIssue.target);
      setFailureMessage(
        i18n.language.toLowerCase().startsWith('it')
          ? structureIssue.messageIt
          : structureIssue.messageEn,
      );
      setLifecycle('failed');
      return false;
    }
    const validation = validateTemporalCreateU2QuickFields(fields);
    if (validation.length > 0) {
      setIssues(validation);
      return false;
    }
    try {
      buildTemporalCreateObjectiveTemplates(u2DraftRef.current);
    } catch (reason) {
      setFailureTarget('objectives');
      setFailureMessage(
        reason instanceof Error ? reason.message : 'Obiettivi non validi.',
      );
      setLifecycle('failed');
      return false;
    }

    commitInFlightRef.current = true;
    setLifecycle('pending');
    setIssues([]);
    setFailureMessage('');
    try {
      const recurring = buildTemporalCreateRecurringActivityTemplate(
        fields,
        u2DraftRef.current,
      );
      const lifeArea = buildTemporalCreateLifeAreaInput(u2DraftRef.current);
      await recurringAuthoringDataSource.createRoutine({
        operationId: systemTemporalIdFactory.operationId(),
        title: fields.title.trim(),
        ...(u2DraftRef.current.worldRefs?.length
          ? { worldRefs: u2DraftRef.current.worldRefs }
          : {}),
        ...(lifeArea ? { lifeArea } : {}),
        tagRefs: Object.freeze([]),
        recurrence: buildTemporalCreateActivityRecurrence(fields),
        durationMinutes: recurring.durationMinutes,
        reminderLeadMinutes: fields.confirmation.reminderLeadMinutes,
        activityTemplate: recurring.template,
      });
      invalidateTemporalTimelineRead();
      if (!(await consumeDraftAfterCreate())) return false;
      setSession(discardTemporalCreateSession(freshFields(defaultDate)));
      closeComposer();
      return true;
    } catch (reason) {
      setLifecycle('failed');
      setFailureMessage(
        reason instanceof Error
          ? reason.message
          : t(($) => $.common.home.timeline.create.failure),
      );
      return false;
    } finally {
      commitInFlightRef.current = false;
    }
  };

  const executeRecurringEvent = async (
    fields: TemporalCreateSession['draft']['current'],
  ): Promise<boolean> => {
    if (rejectInvalidLifeAreaName()) return false;
    const validation = validateTemporalCreateU2QuickFields(fields);
    if (validation.length > 0) {
      setIssues(validation);
      return false;
    }
    try {
      buildTemporalCreateObjectiveTemplates(u2DraftRef.current);
    } catch (reason) {
      setFailureTarget('objectives');
      setFailureMessage(
        reason instanceof Error ? reason.message : 'Obiettivi non validi.',
      );
      setLifecycle('failed');
      return false;
    }
    if (!temporalCreateRecurringEventSharedIntentSupported(fields)) {
      setLifecycle('failed');
      setFailureMessage(
        i18n.language.toLowerCase().startsWith('en')
          ? 'These legacy Event-specific options are no longer part of recurring Event Create. Recurrence, Area, color, location, description, run of show, participants and Reminder are supported.'
          : 'Queste vecchie opzioni specifiche dell’Evento non fanno più parte del Create ricorrente. Ricorrenza, Area, colore, località, descrizione, Scaletta, partecipanti e promemoria sono supportati.',
      );
      return false;
    }

    commitInFlightRef.current = true;
    setLifecycle('pending');
    setIssues([]);
    setFailureMessage('');
    try {
      const lifeArea = buildTemporalCreateLifeAreaInput(u2DraftRef.current);
      const policy = buildTemporalCreateRecurringEventPolicy(fields);
      const description = fields.notes.trim();
      const location = fields.event.location.trim();
      const created = await recurringAuthoringDataSource.createEvent({
        operationId: systemTemporalIdFactory.operationId(),
        title: fields.title.trim(),
        ...(u2DraftRef.current.worldRefs?.length
          ? { worldRefs: u2DraftRef.current.worldRefs }
          : {}),
        ...(lifeArea ? { lifeArea } : {}),
        ...(description ? { description } : {}),
        ...(location ? { location } : {}),
        ...(u2DraftRef.current.lifeArea.kind === 'none' &&
        u2DraftRef.current.itemColorCode
          ? { itemColorCode: u2DraftRef.current.itemColorCode }
          : {}),
        agendaParts: Object.freeze(
          fields.event.agendaParts
            .map((part) => part.trim())
            .filter((part) => part.length > 0),
        ),
        recurrence: buildTemporalCreateEventRecurrence(fields),
        placementKind: policy.placementKind,
        durationMinutes: policy.durationMinutes,
        durationDays: policy.durationDays,
        reminderLeadMinutes: fields.confirmation.reminderLeadMinutes,
        realityMode: u2DraftRef.current.realityMode,
        objectives: buildTemporalCreateObjectiveTemplates(u2DraftRef.current),
        placementProtected: u2DraftRef.current.eventPlacementProtected === true,
      });
      const participantCommands = Object.freeze(
        u2DraftRef.current.eventParticipants.map((participant) =>
          Object.freeze({
            participant,
            operationId: systemTemporalIdFactory.operationId(),
          }),
        ),
      );
      const finalizeParticipants = async () => {
        for (const command of participantCommands) {
          await responsibilityDataSource.setExpectedParticipation(
            created.sourceRef,
            {
              operationId: command.operationId,
              ...(command.participant.personRef === 'self'
                ? {}
                : { participant: command.participant.personRef }),
              requirementCode: command.participant.requirementCode,
              expectedRequirementCode: null,
            },
          );
        }
      };
      try {
        await finalizeParticipants();
      } catch {
        partialPostCreateRef.current = finalizeParticipants;
        setPostCreateRetry(true);
        setLifecycle('failed');
        setFailureMessage(
          i18n.language.toLowerCase().startsWith('en')
            ? 'The Event was created, but its expected participants were not fully saved. Retry safely without creating the Event again.'
            : 'L’Evento è stato creato, ma i partecipanti attesi non sono stati salvati completamente. Riprova in sicurezza senza creare di nuovo l’Evento.',
        );
        return false;
      }
      invalidateTemporalTimelineRead();
      if (!(await consumeDraftAfterCreate())) return false;
      setSession(discardTemporalCreateSession(freshFields(defaultDate)));
      closeComposer();
      return true;
    } catch (reason) {
      setLifecycle('failed');
      setFailureMessage(
        reason instanceof Error
          ? reason.message
          : t(($) => $.common.home.timeline.create.failure),
      );
      return false;
    } finally {
      commitInFlightRef.current = false;
    }
  };

  const submit = async (
    fieldsOverride?: Partial<TemporalCreateSession['draft']['current']>,
  ) => {
    if (commitInFlightRef.current) return;
    if (partialPostCreateRef.current !== null) {
      commitInFlightRef.current = true;
      setLifecycle('pending');
      try {
        await partialPostCreateRef.current();
        partialPostCreateRef.current = null;
        setPostCreateRetry(false);
        setSession(discardTemporalCreateSession(freshFields(defaultDate)));
        closeComposer();
      } catch {
        setLifecycle('failed');
        setFailureMessage(
          i18n.language.toLowerCase().startsWith('en')
            ? 'The follow-up configuration still could not be saved. Retry the configuration; the item will not be created again.'
            : 'La configurazione successiva non è ancora stata salvata. Riprova: l’elemento non verrà creato di nuovo.',
        );
      } finally {
        commitInFlightRef.current = false;
      }
      return;
    }

    const fields = fieldsOverride
      ? { ...session.draft.current, ...fieldsOverride }
      : session.draft.current;
    if (fields.timeSemantics === 'unscheduled') {
      setLifecycle('failed');
      setFailureMessage(
        'Per conservare un elemento non ancora confermato usa «Salva bozza»; ' +
          'Aggiungi richiede una collocazione accettata.',
      );
      return;
    }
    setFailureTarget(null);
    if (
      fields.endTimeZoneId &&
      fields.endTimeZoneId !== fields.timeZoneId &&
      (fields.eventRecurrence.patternKind !== 'none' ||
        (fields.kind === 'activity' &&
          u2DraftRef.current.activityStructure.activityIntervals.length > 0))
    ) {
      setFailureTarget('timeZoneId');
      setFailureMessage(
        'Per attivare Ripeti o più intervalli, torna esplicitamente a un fuso unico.',
      );
      setLifecycle('failed');
      return;
    }
    if (
      fields.kind === 'activity' &&
      fields.eventRecurrence.patternKind !== 'none'
    ) {
      await executeRecurringActivity(fields);
      return;
    }
    if (
      fields.kind === 'event' &&
      fields.eventRecurrence.patternKind !== 'none'
    ) {
      await executeRecurringEvent(fields);
      return;
    }

    const u2IntentSupported = temporalCreateU2QuickIntentSupported(fields);
    // Test injections must not bypass the real compatibility gate: doing so
    // hid precisely the Create failure reproduced by real browser users.
    const useU2Quick =
      u2IntentSupported &&
      (authoringDataSourceOverride !== undefined ||
        import.meta.env.MODE !== 'test');
    if (!u2IntentSupported && fields.kind === 'event') {
      // TimelineCreateBridge ALWAYS passes a B14 runtime override. That is
      // not a capability grant: non-recurring Events must NEVER fall through
      // to the historical Activity-only runtime (including during tests).
      // A meaningful unsupported option must be corrected explicitly.
      setLifecycle('failed');
      setFailureTarget(null);
      setFailureMessage(
        `L’Evento non può essere creato: ${temporalCreateU2QuickUnsupportedReason(fields)} Nessuna modifica salvata.`,
      );
      return;
    }
    if (!useU2Quick && temporalCreateHasU6Structure(u2DraftRef.current)) {
      // The incompatible field can be an invisible legacy Scheduling /
      // execution option, not the user's valid named Sessions or intervals.
      // Do not paint the Session row red when it is not actually invalid.
      setFailureTarget(null);
      setLifecycle('failed');
      setFailureMessage(
        `Impostazioni non compatibili: ${temporalCreateU2QuickUnsupportedReason(fields)} La bozza resta invariata.`,
      );
      return;
    }
    if (
      !useU2Quick &&
      fields.kind === 'event' &&
      u2DraftRef.current.eventPlacementProtected === true
    ) {
      setLifecycle('failed');
      setFailureMessage(
        'Questa configurazione Event non supporta ancora il blocco della collocazione. Nessuna modifica è stata salvata.',
      );
      return;
    }
    if (useU2Quick) {
      await executeU2Quick(fields);
      return;
    }

    const preparation =
      preparedRef.current && !fieldsOverride
        ? ({ status: 'ready', prepared: preparedRef.current } as const)
        : runtime.prepare(fields);
    if (preparation.status === 'invalid') {
      setIssues(preparation.issues);
      const hasAdvancedIssue = preparation.issues.some(
        (issue) => issue.path[0]?.includes('.') ?? false,
      );
      if (session.surface === 'quick' && hasAdvancedIssue) {
        changeSurface('expanded');
      }
      return;
    }

    preparedRef.current = preparation.prepared;
    commitInFlightRef.current = true;
    setLifecycle('pending');
    setIssues([]);
    setFailureMessage('');
    try {
      const execution = await runtime.execute(preparation.prepared);
      if (execution.result.status === 'applied' && execution.effect) {
        if (
          preparation.prepared.metadata.recurrenceOwner === null &&
          preparation.prepared.command.payload.placement !== null &&
          execution.effect.projection.placement === null
        ) {
          preparedRef.current = null;
          setSession(discardTemporalCreateSession(freshFields(defaultDate)));
          setLifecycle('failed');
          setFailureMessage(
            i18n.language.toLowerCase().startsWith('en')
              ? 'Activity created, but its Schedule was not confirmed. Check Timeline and To place.'
              : 'Attività già creata, ma lo Schedule non è confermato. Controlla Timeline e gli elementi preesistenti senza orario.',
          );
          return;
        }
        const focusHandled = execution.effect.undoAvailable
          ? onApplied(execution.effect)
          : false;
        if (execution.reminderRetry) {
          partialPostCreateRef.current = execution.reminderRetry;
          setPostCreateRetry(true);
          setLifecycle('failed');
          setFailureMessage(
            t(($) => $.common.home.timeline.create.reminderPartial),
          );
          return;
        }
        if (!(await consumeDraftAfterCreate())) return;
        setSession(discardTemporalCreateSession(freshFields(defaultDate)));
        closeComposer(!focusHandled);
        return;
      }
      if (execution.result.status === 'rejected') {
        setIssues(execution.result.issues);
        setLifecycle('idle');
      } else {
        setLifecycle('failed');
        setFailureMessage(
          (execution.result.status === 'failed'
            ? execution.result.failure.message
            : null) ?? t(($) => $.common.home.timeline.create.failure),
        );
      }
    } catch (reason) {
      setLifecycle('failed');
      setFailureMessage(
        reason instanceof Error
          ? reason.message
          : t(($) => $.common.home.timeline.create.failure),
      );
    } finally {
      commitInFlightRef.current = false;
    }
  };

  const discardPending = open && session.closeDecision === 'confirm-discard';
  const composerSession = discardPending
    ? continueTemporalCreateEditing(session)
    : session;
  const advancedComposer = composerSession.surface !== 'quick';
  // The U2 provider notifies the parent in an effect. Keep the callback
  // identity stable across validation-only renders: otherwise its effect
  // fires again and clears the just-produced field error.
  const handleU2DraftChange = useCallback(
    (draft: TemporalCreateU2AuthoringDraft, source: 'user' | 'sync') => {
      if (u2DraftRef.current === draft) return;
      pendingVaultSave.current = null;
      u2DraftRef.current = draft;
      setU2Draft(draft);
      if (source === 'user') {
        // A genuine draft edit invalidates an older validation result.
        // Initial provider sync and date normalization must not erase errors
        // produced by the Submit the user has just requested.
        setFailureMessage('');
        setFailureTarget(null);
      }
    },
    [],
  );
  const composer = open ? (
    <TemporalCreateComposer
      session={composerSession}
      contexts={contexts}
      issues={issues}
      lifecycle={lifecycle}
      failureMessage={failureMessage}
      failureTarget={failureTarget}
      postCreateRetry={postCreateRetry}
      u2Draft={u2Draft}
      onPatch={patch}
      onSurfaceChange={changeSurface}
      onRequestClose={requestClose}
      onContinueEditing={continueEditing}
      onDiscard={() => closeComposer()}
      onMoveToUnplaced={() => void saveDraft()}
      onSaveDraft={() => void saveDraft()}
      onSubmit={() => void submit()}
      onU2DraftChange={handleU2DraftChange}
    />
  ) : null;
  const createHost =
    typeof document === 'undefined'
      ? null
      : document.querySelector<HTMLElement>('[data-home-context-create-host]');
  // The Context Rail is display:none below this breakpoint. A portal into it
  // would exist in the DOM but make the entire quick composer invisible.
  const compactHome = useSyncExternalStore(
    subscribeCompactHome,
    isCompactHome,
    () => false,
  );
  const discardModal =
    discardPending && typeof document !== 'undefined'
      ? createPortal(
          <div
            className="temporal-create-discard-viewport"
            data-temporal-create="discard-modal"
            onKeyDown={(event) => {
              if (event.key !== 'Escape') return;
              event.preventDefault();
              event.stopPropagation();
              continueEditing();
            }}
          >
            <div
              className="temporal-create-discard"
              role="alertdialog"
              aria-modal="true"
              aria-label={t(($) => $.common.home.timeline.create.discardTitle)}
            >
              <div>
                <strong>
                  {t(($) => $.common.home.timeline.create.discardTitle)}
                </strong>
                <p>{t(($) => $.common.home.timeline.create.discardBody)}</p>
              </div>
              <div className="temporal-create-discard__actions">
                <button type="button" autoFocus onClick={continueEditing}>
                  Annulla
                </button>
                <button
                  type="button"
                  disabled={
                    lifecycle === 'pending' ||
                    session.draft.current.title.trim().length === 0
                  }
                  onClick={() => void saveDraft()}
                >
                  Salva bozza
                </button>
                <button
                  className="temporal-create-discard__destructive"
                  type="button"
                  onClick={() => closeComposer()}
                >
                  {t(($) => $.common.home.timeline.create.discard)}
                </button>
              </div>
            </div>
          </div>,
          document.body,
        )
      : null;

  return (
    <>
      <button
        ref={triggerRef}
        className="dante-timeline-quick-add"
        type="button"
        onClick={() =>
          openComposer(
            defaultDate,
            undefined,
            undefined,
            undefined,
            undefined,
            undefined,
            triggerRef.current,
          )
        }
        aria-label={t(($) => $.common.home.timeline.quickAdd)}
        aria-haspopup="dialog"
        aria-expanded={open}
        data-create-ready={creationEnabled ? 'true' : 'false'}
        title={t(($) => $.common.home.timeline.quickAdd)}
      >
        +
      </button>
      {composer && typeof document !== 'undefined'
        ? createPortal(
            composer,
            advancedComposer || compactHome
              ? document.body
              : (createHost ?? document.body),
          )
        : null}
      {discardModal}
      {vaultCapacityOpen ? (
        <DraftVaultCapacityDialog
          onDismiss={() => setVaultCapacityOpen(false)}
        />
      ) : null}
    </>
  );
}
