import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { InspectorSessionReads } from '../../../temporal/activity-card-reads';

import {
  createRemoteActivityInspector,
  type ActivityProfile,
  type ActivitySessionImpact,
} from '../../../temporal/remote-activity-inspector';
import { createRemoteActivityEditSettings } from '../../../temporal/remote-activity-edit-settings';
import { createRemoteRecurringProfileEdit } from '../../../temporal/remote-recurring-profile-edit';
import type {
  RecurringProfileEditPreview,
  RecurringProfileEditScope,
} from '../../../temporal/remote-recurring-profile-edit';
import {
  createRemoteTemporalHardDeletion,
  type TemporalHardDeletionPreview,
} from '../../../temporal/remote-temporal-hard-deletion';
import {
  holdTemporalOccurrenceInventoryReview,
  type TemporalOccurrenceInventoryReviewLease,
} from '../../../temporal/temporal-occurrence-inventory-fence';
import {
  createRemoteDraftVault,
  notifyDraftVaultUpdated,
} from '../../../temporal-create/application/remote-draft-vault';
import { draftVaultSnapshotFromDuplicate } from '../../../temporal-create/application/draft-vault-from-duplicate';
import {
  buildActivityDuplicateSeed,
  type ActivityDuplicateSeed,
} from '../../../temporal-create/application/activity-duplicate-seed';
import { TimelineInspectorIcon } from './timeline-inspector-icon';
import {
  activityHasSessionRecordings,
  ActivitySessionRecordingEditor,
} from './activity-session-recording-editor';
import { RecurringEditScopeDialog } from './recurring-edit-scope-dialog';
import { TemporalDeleteDialog } from './temporal-delete-dialog';
import { VaultMoveConfirmation } from './vault-move-confirmation';

export function ActivityInspectorActions({
  inspectorReads,
  activityRef,
  onProfileLoaded,
  subitemsCount = 0,
  recurringOccurrenceRef = null,
  itemTitle,
  scheduleLabel,
  onEdit,
  onDeleted,
  onDuplicate,
  onVaultMoved,
  onCancelScope,
  onVaultReviewChange,
  onSessionSaved,
  toolbarTarget = null,
  timeZone,
}: Readonly<{
  activityRef: string;
  inspectorReads?: InspectorSessionReads;
  onProfileLoaded?: (profile: ActivityProfile) => void;
  subitemsCount?: number;
  recurringOccurrenceRef?: string | null;
  itemTitle?: string;
  scheduleLabel?: string;
  onEdit: (profile: ActivityProfile, scope: RecurringProfileEditScope) => void;
  onDeleted: (deletedActivityRef?: string, scope?: 'series') => void;
  onVaultMoved?: (kind: 'activity' | 'event', nativeRef: string) => void;
  onDuplicate: (seed: ActivityDuplicateSeed) => void;
  onCancelScope?: () => void;
  onVaultReviewChange?: (active: boolean) => void;
  onSessionSaved?: () => void;
  toolbarTarget?: HTMLElement | null;
  timeZone?: string;
}>) {
  const [source] = useState(createRemoteActivityInspector);
  const [settingsSource] = useState(createRemoteActivityEditSettings);
  const [recurringSource] = useState(createRemoteRecurringProfileEdit);
  const [hardDelete] = useState(createRemoteTemporalHardDeletion);
  const [draftVault] = useState(createRemoteDraftVault);
  const [profile, setProfile] = useState<ActivityProfile | null>(null);
  const [verifiedOrigin, setVerifiedOrigin] = useState<{
    activityRef: string;
    profileRevision: number;
    occurrenceRef: string | null | undefined;
  } | null>(null);
  const vaultEligible =
    recurringOccurrenceRef === null &&
    profile !== null &&
    profile.activityRef === activityRef &&
    verifiedOrigin?.activityRef === activityRef &&
    verifiedOrigin.profileRevision === profile.revision &&
    verifiedOrigin.occurrenceRef === null;
  const [editChoice, setEditChoice] = useState<{
    profile: ActivityProfile;
    selectedProtection: RecurringProfileEditPreview['selectedProtection'];
  } | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [deleteImpact, setDeleteImpact] =
    useState<ActivitySessionImpact | null>(null);
  const [recurringDeletePreview, setRecurringDeletePreview] = useState<
    readonly [TemporalHardDeletionPreview, TemporalHardDeletionPreview] | null
  >(null);
  const [deleteReviewLease, setDeleteReviewLease] =
    useState<TemporalOccurrenceInventoryReviewLease | null>(null);
  useEffect(() => () => deleteReviewLease?.release(), [deleteReviewLease]);
  const inspectorAlive = useRef(true);
  useEffect(() => {
    inspectorAlive.current = true;
    return () => {
      inspectorAlive.current = false;
    };
  }, []);

  const [vaultMove, setVaultMove] = useState<{
    snapshot: ReturnType<typeof draftVaultSnapshotFromDuplicate>;
    fingerprint: string;
    profileRevision: number;
    attempts: number;
    recordedObjectives: number;
  } | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [sessionEditorEligible, setSessionEditorEligible] = useState(false);
  const [sessionEditorOpen, setSessionEditorOpen] = useState(false);
  const sessionEditorButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    void activityHasSessionRecordings(
      activityRef,
      inspectorReads,
      controller.signal,
    )
      .then((eligible) => {
        if (!controller.signal.aborted) setSessionEditorEligible(eligible);
      })
      .catch(() => {
        if (!controller.signal.aborted) setSessionEditorEligible(false);
      });
    return () => controller.abort();
  }, [activityRef, inspectorReads]);

  useEffect(() => {
    let active = true;
    void source
      .get(activityRef)
      .then((loaded) => {
        if (!active) return;
        setProfile(loaded);
        onProfileLoaded?.(loaded);
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : 'Dettagli non disponibili.',
          );
      });
    return () => {
      active = false;
    };
  }, [activityRef, source, onProfileLoaded]);

  useEffect(() => {
    if (
      recurringOccurrenceRef !== null ||
      profile?.activityRef !== activityRef
    ) {
      return;
    }
    const profileRevision = profile.revision;
    let active = true;
    // Vault visibility only needs membership. Edit and destructive actions
    // still load their own current revision and protection state.
    void recurringSource
      .loadActivityOrigin(activityRef)
      .then((occurrenceRef) => {
        if (active) {
          setVerifiedOrigin({
            activityRef,
            profileRevision,
            occurrenceRef,
          });
        }
      })
      .catch(() => {
        // Unknown ownership fails closed; a Vault action must not reappear.
        if (active) {
          setVerifiedOrigin({
            activityRef,
            profileRevision,
            occurrenceRef: undefined,
          });
        }
      });
    return () => {
      active = false;
    };
  }, [activityRef, profile, recurringOccurrenceRef, recurringSource]);

  async function action(task: () => Promise<void>) {
    setPending(true);
    setError('');
    try {
      await task();
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : 'Operazione non riuscita.',
      );
    } finally {
      setPending(false);
    }
  }

  const toolbar = (
    <div className="timeline-activity-inspector__toolbar">
      {sessionEditorEligible ? (
        <button
          ref={sessionEditorButton}
          type="button"
          aria-label="Registrazioni delle Sessioni"
          title="Registrazioni delle Sessioni"
          disabled={pending}
          onClick={() => setSessionEditorOpen(true)}
        >
          {toolbarTarget ? (
            <TimelineInspectorIcon name="sessions" />
          ) : (
            'Sessioni'
          )}
        </button>
      ) : null}
      <button
        type="button"
        aria-label="Modifica"
        title="Modifica"
        disabled={pending}
        onClick={() =>
          void action(async () => {
            const [loaded, recurring] = await Promise.all([
              source.get(activityRef),
              recurringSource.loadActivityChoice(
                activityRef,
                recurringOccurrenceRef ??
                  (verifiedOrigin?.activityRef === activityRef &&
                  verifiedOrigin.profileRevision === profile?.revision
                    ? verifiedOrigin.occurrenceRef
                    : null),
              ),
            ]);
            if (!recurring) {
              onEdit(loaded, 'only_this');
              return;
            }
            setEditChoice({
              profile: loaded,
              selectedProtection: recurring.selectedProtection,
            });
          })
        }
      >
        {toolbarTarget ? <TimelineInspectorIcon name="edit" /> : 'Modifica'}
      </button>
      <button
        type="button"
        aria-label="Duplica"
        title="Duplica"
        disabled={pending}
        onClick={() =>
          void action(async () => {
            if (subitemsCount > 0) {
              throw new Error(
                'Questa attività contiene sotto-attività: la duplicazione fedele della struttura non è ancora disponibile.',
              );
            }
            // activityRef is the selected materialized instance. Copy its
            // configuration, not the Routine source or any real attempts.
            const [savedProfile, settings, childCount] = await Promise.all([
              source.get(activityRef),
              settingsSource.load(activityRef),
              settingsSource.loadChildCount(activityRef),
            ]);
            if (childCount !== 0) {
              throw new Error(
                'Questa attività contiene sotto-attività: la duplicazione fedele della struttura non è ancora disponibile.',
              );
            }
            onDuplicate(buildActivityDuplicateSeed(savedProfile, settings));
          })
        }
      >
        {toolbarTarget ? <TimelineInspectorIcon name="copy" /> : 'Duplica'}
      </button>
      {vaultEligible ? (
        <button
          type="button"
          aria-label="Sposta in Bozze"
          title="Sposta in Bozze"
          disabled={pending}
          onClick={() =>
            void action(async () => {
              if (subitemsCount > 0) {
                throw new Error('Sposta prima o completa le sotto-attività.');
              }
              const [
                savedProfile,
                settings,
                childCount,
                recurring,
                choice,
                impact,
              ] = await Promise.all([
                source.get(activityRef),
                settingsSource.load(activityRef),
                settingsSource.loadChildCount(activityRef),
                recurringSource.loadActivityContext(activityRef),
                settingsSource.loadLifeAreaChoice(activityRef),
                source.sessionImpact(activityRef),
              ]);
              if (recurring !== null || childCount !== 0) {
                throw new Error(
                  'Una serie, un’istanza o un’attività con sotto-attività non può essere spostata nelle Bozze.',
                );
              }
              const selected =
                settings.lifeAreaRef === null
                  ? undefined
                  : choice.options.find(
                      (area) => area.ref === settings.lifeAreaRef,
                    );
              if (settings.lifeAreaRef !== null && !selected) {
                throw new Error(
                  'Area non più disponibile: ricarica la scheda.',
                );
              }
              const areaDraft = selected
                ? {
                    kind: 'existing' as const,
                    lifeAreaRef: selected.ref,
                    label: selected.name,
                    expectedRevision: selected.revision ?? 1,
                    colorCode: selected.colorCode ?? null,
                    colorChanged: false,
                  }
                : undefined;
              setVaultMove({
                snapshot: draftVaultSnapshotFromDuplicate(
                  buildActivityDuplicateSeed(savedProfile, settings),
                  areaDraft,
                ),
                fingerprint: impact.fingerprint,
                profileRevision: savedProfile.revision,
                attempts: impact.attempts.length,
                recordedObjectives: settings.objectives.filter((objective) =>
                  Boolean(objective.observationRef),
                ).length,
              });
              onVaultReviewChange?.(true);
            })
          }
        >
          {toolbarTarget ? (
            <TimelineInspectorIcon name="vault" />
          ) : (
            'Sposta in Bozze'
          )}
        </button>
      ) : null}
      <button
        type="button"
        aria-label="Elimina"
        title="Elimina"
        disabled={pending}
        onClick={() =>
          void action(async () => {
            const current = await source.sessionImpact(activityRef);
            const origin =
              await recurringSource.loadActivityContext(activityRef);
            if (origin === null) {
              setRecurringDeletePreview(null);
            } else {
              // Keep preview and acceptance on one inventory snapshot.
              const { value, lease } =
                await holdTemporalOccurrenceInventoryReview(() =>
                  Promise.all([
                    hardDelete.preview(activityRef, 'activity_instance'),
                    hardDelete.preview(activityRef, 'activity_series'),
                  ]),
                );
              // A preview may resolve after Inspector unmount; never leave
              // its queue reservation stranded in that case.
              if (!inspectorAlive.current) {
                lease.release();
                return;
              }
              setDeleteReviewLease(lease);
              setRecurringDeletePreview(value);
            }
            setDeleteImpact(current);
            setConfirming(true);
          })
        }
      >
        {toolbarTarget ? <TimelineInspectorIcon name="trash" /> : 'Elimina'}
      </button>
    </div>
  );

  return (
    <>
      {toolbarTarget ? createPortal(toolbar, toolbarTarget) : toolbar}
      {sessionEditorOpen ? (
        <ActivitySessionRecordingEditor
          activityRef={activityRef}
          activityTitle={itemTitle ?? profile?.title ?? 'Attività'}
          timeZone={
            timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone
          }
          onClose={() => {
            setSessionEditorOpen(false);
            requestAnimationFrame(() => sessionEditorButton.current?.focus());
          }}
          onSaved={() => {
            setSessionEditorOpen(false);
            onSessionSaved?.();
          }}
        />
      ) : null}
      {error && !confirming && !vaultMove ? <p role="alert">{error}</p> : null}
      {editChoice ? (
        <RecurringEditScopeDialog
          subjectLabel="attività"
          selectedProtection={editChoice.selectedProtection}
          busy={pending}
          onOnlyThis={() => {
            onEdit(editChoice.profile, 'only_this');
            setEditChoice(null);
          }}
          onFollowing={() => {
            onEdit(
              editChoice.profile,
              editChoice.selectedProtection
                ? 'from_next'
                : 'this_and_following',
            );
            setEditChoice(null);
          }}
          onCancel={() => {
            setEditChoice(null);
            onCancelScope?.();
          }}
        />
      ) : null}
      {vaultMove && vaultEligible ? (
        <VaultMoveConfirmation
          subject="attività"
          itemTitle={itemTitle ?? profile?.title ?? 'Attività'}
          scheduleLabel={scheduleLabel}
          recordedSessions={vaultMove.attempts}
          recordedObjectives={vaultMove.recordedObjectives}
          busy={pending}
          error={error}
          onCapacityDismiss={() => setError('')}
          onConfirm={() =>
            void action(async () => {
              await draftVault.move(
                vaultMove.snapshot,
                activityRef,
                vaultMove.fingerprint,
                vaultMove.profileRevision,
                () => {
                  // The server commit is confirmed: remove the Timeline card
                  // before remote invalidations can repaint stale colours.
                  setVaultMove(null);
                  onVaultReviewChange?.(false);
                  if (onVaultMoved) onVaultMoved('activity', activityRef);
                  else onDeleted();
                  notifyDraftVaultUpdated();
                },
              );
            })
          }
          onCancel={() => {
            setVaultMove(null);
            onVaultReviewChange?.(false);
            setError('');
          }}
        />
      ) : null}
      {confirming && deleteImpact ? (
        <TemporalDeleteDialog
          subject="attività"
          itemTitle={itemTitle ?? profile?.title ?? 'Attività'}
          scheduleLabel={scheduleLabel}
          busy={pending}
          error={error}
          note={
            deleteImpact.attempts.length > 0
              ? `${deleteImpact.attempts.length} ${deleteImpact.attempts.length === 1 ? 'Sessione registrata verrà eliminata' : 'Sessioni registrate verranno eliminate'}.`
              : undefined
          }
          choices={
            recurringDeletePreview
              ? [
                  {
                    key: 'instance',
                    label: 'Solo questa istanza',
                    onConfirm: () =>
                      void action(async () => {
                        try {
                          await hardDelete.deleteConfirmed(
                            recurringDeletePreview[0],
                            deleteReviewLease ?? undefined,
                          );
                          onDeleted(activityRef);
                        } finally {
                          deleteReviewLease?.release();
                          setDeleteReviewLease(null);
                        }
                      }),
                  },
                  {
                    key: 'series',
                    label: 'Tutta la serie',
                    onConfirm: () =>
                      void action(async () => {
                        try {
                          await hardDelete.deleteConfirmed(
                            recurringDeletePreview[1],
                            deleteReviewLease ?? undefined,
                          );
                          onDeleted(activityRef, 'series');
                        } finally {
                          deleteReviewLease?.release();
                          setDeleteReviewLease(null);
                        }
                      }),
                  },
                ]
              : [
                  {
                    key: 'once',
                    label: 'Elimina definitivamente',
                    onConfirm: () =>
                      void action(async () => {
                        await source.deleteHard(
                          activityRef,
                          deleteImpact.fingerprint,
                        );
                        onDeleted(activityRef);
                      }),
                  },
                ]
          }
          onCancel={() => {
            deleteReviewLease?.release();
            setDeleteReviewLease(null);
            setConfirming(false);
            setDeleteImpact(null);
            setRecurringDeletePreview(null);
            setError('');
          }}
        />
      ) : null}
    </>
  );
}
