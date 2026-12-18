// @vitest-environment jsdom
import { durationUnit } from '../../../temporal/objective-measure';
import { createRef } from 'react';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ActivityInspectorActions } from './activity-inspector-actions';
import { useTimelineCardDetails } from './timeline-card-details';
import { ActivitySessionCardControls } from '../../../temporal/activity-session-card-controls';
import type { TimelineEvent } from './model/timeline-types';
import {
  ActivityCardReadsContext,
  createActivityCardReads,
} from '../../../temporal/activity-card-reads';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';
import {
  TimelineOrganizationProvider,
  useTimelineOrganization,
} from './timeline-organization';
import { ActivityEditPanel } from './activity-edit-panel';
import { withTemporalOccurrenceInventoryFence } from '../../../temporal/temporal-occurrence-inventory-fence';
import { SessionAttemptDeleteDialog } from './session-attempt-delete-dialog';
import type { ActivityDuplicateSeed } from '../../../temporal-create/application/activity-duplicate-seed';
import type { DraftVaultSnapshot } from '../../../temporal-create/application/remote-draft-vault';

/** Vitest asymmetric matchers are typed as any; preserve their runtime
 * matching semantics without propagating any into the expected payload. */
function containing(expected: unknown): unknown {
  return expect.objectContaining(expected) as unknown;
}

function anyInstance(ctor: typeof String): unknown {
  return expect.any(ctor) as unknown;
}

function functionMatcher(): unknown {
  return expect.any(Function) as unknown;
}

function requiredRecord(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error('Expected an object in the mutation call.');
  }
  return value as Record<string, unknown>;
}

function requiredItems(value: unknown): readonly unknown[] {
  if (!Array.isArray(value)) {
    throw new Error('Expected a list in the mutation call.');
  }
  return value as unknown[];
}

const get = vi.fn();
const revise = vi.fn();
const retire = vi.fn();
const sessionImpact = vi.fn().mockResolvedValue({
  fingerprint: 'a'.repeat(64),
  attempts: [],
});
const reopenSessionOutcome = vi.fn().mockResolvedValue(undefined);
const deleteSessionAttempt = vi.fn();
const deleteHard = vi.fn();
// Match the remote Vault boundary: after the backend succeeds it invokes
// the local removal callback before notifying Timeline subscribers.
const moveDraft = vi.fn(
  (
    _snapshot: DraftVaultSnapshot,
    _ref: string,
    _fingerprint: string,
    _revision: number | null,
    onCommitted?: () => void,
  ): Promise<object> => {
    onCommitted?.();
    return Promise.resolve({});
  },
);
vi.mock('../../../temporal-create/application/remote-draft-vault', () => ({
  DRAFT_VAULT_CAPACITY_MESSAGE: 'Spazio Bozze esaurito',
  createRemoteDraftVault: () => ({ move: moveDraft }),
  notifyDraftVaultUpdated: vi.fn(),
}));
const loadSettings = vi.fn();
const listActivitySessions = vi.fn().mockResolvedValue([]);
const loadChildCount = vi.fn().mockResolvedValue(0);
const saveCore = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const previewReplan = vi.fn();
const applyReplan = vi
  .fn()
  .mockImplementation((_ref: unknown, settings: unknown) =>
    Promise.resolve(settings),
  );
const loadLifeAreaChoice = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const createLifeArea = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const setLifeAreaAppearance = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const assignLifeArea = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const revisePlannedName = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const setPlacementProtected = vi.fn<(...args: unknown[]) => Promise<unknown>>();
// Keep the component fixtures focused on form state while the remote-contract
// suite verifies that the real implementation sends exactly one HTTP request.
const applyAtomicEdit = vi.fn(
  async (
    activity: unknown,
    initial: unknown,
    payload: unknown,
    operationId: unknown,
  ) => {
    const edit = requiredRecord(payload);
    let settings = initial;
    let savedProfile = activity;
    const lock = edit.placementLock;
    if (lock && requiredRecord(lock).locked === false) {
      settings = (await setPlacementProtected(settings, false)) ?? settings;
    }
    if (edit.draft) {
      settings =
        (await applyReplan(ref, settings, edit.draft, operationId)) ?? settings;
    }
    for (const name of requiredItems(edit.plannedNames ?? [])) {
      const row = requiredRecord(name);
      await revisePlannedName(ref, row.scheduleRef, row.expectedName, row.name);
    }
    if (edit.lifeArea) {
      const area = requiredRecord(edit.lifeArea);
      let choice: unknown = await (loadLifeAreaChoice.mock.results.at(-1)
        ?.value as Promise<unknown> | undefined);
      let target = area.lifeAreaRef;
      if (area.newArea) {
        const created = await createLifeArea(
          requiredRecord(area.newArea).name,
          operationId,
        );
        target = created ? (requiredRecord(created).ref ?? target) : target;
        let accepted = created;
        if (created && requiredRecord(area.newArea).colorCode) {
          accepted =
            (await setLifeAreaAppearance(
              created,
              requiredRecord(area.newArea).colorCode,
              operationId,
            )) ?? created;
        }
        if (accepted)
          choice = {
            ...requiredRecord(choice),
            options: [
              ...requiredItems(requiredRecord(choice).options),
              accepted,
            ],
          };
      } else if (area.colorCode) {
        const existing = requiredItems(requiredRecord(choice).options).find(
          (item) => requiredRecord(item).ref === target,
        );
        if (existing)
          await setLifeAreaAppearance(existing, area.colorCode, operationId);
      }
      if (area.assign) {
        await assignLifeArea(ref, choice, target, operationId);
      }
    }
    if (lock && requiredRecord(lock).locked === true) {
      settings = (await setPlacementProtected(settings, true)) ?? settings;
    }
    if (edit.objectives) {
      const objectives = await applyActivityEdits(ref, edit.objectives);
      if (objectives) settings = { ...requiredRecord(settings), objectives };
    }
    if (edit.changes) {
      const saved = await saveCore(
        activity,
        settings,
        edit.changes,
        operationId,
      );
      if (saved) {
        settings = requiredRecord(saved).settings;
        savedProfile = requiredRecord(saved).profile;
      }
    }
    return { profile: savedProfile, settings };
  },
);
const addObjective = vi.fn();
const refreshObjectives = vi.fn();
const getDefinition = vi.fn();
const getSeriesState = vi.fn().mockResolvedValue(null);
const reviseDefinition = vi.fn();
const applyActivityEdits = vi.fn<(...args: unknown[]) => Promise<unknown>>();
const correctResult = vi.fn();
const deleteRecordedResult = vi.fn();
const previewHardDeletion = vi.fn();
const confirmHardDeletion = vi.fn();

vi.mock('../../../temporal/remote-temporal-hard-deletion', () => ({
  createRemoteTemporalHardDeletion: () => ({
    preview: previewHardDeletion,
    deleteConfirmed: confirmHardDeletion,
  }),
}));

vi.mock('../../../temporal/remote-reality-objective-data-source', () => ({
  createRemoteRealityObjectiveDataSource: () => ({
    getDefinition,
    getSeriesState,
    reviseDefinition,
    applyActivityEdits,
    correctResult,
    deleteRecordedResult,
  }),
}));
const loadRecurringContext = vi.fn().mockResolvedValue(null);
const loadActivityOrigin = vi.fn().mockResolvedValue(null);
const startExistingActivity = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../temporal/remote-existing-recurrence', () => ({
  createRemoteExistingRecurrence: () => ({
    startActivity: startExistingActivity,
  }),
}));
const loadRecurringPreview = vi.fn().mockResolvedValue({
  fingerprint: 'a'.repeat(32),
  selectedProtection: null,
  targetOccurrenceRefs: [],
  protectedOccurrences: [],
});
const saveRecurringProfile = vi.fn();
vi.mock('../../../temporal/remote-recurring-profile-edit', () => ({
  createRemoteRecurringProfileEdit: () => ({
    loadActivityOrigin,
    loadActivityChoice: async (ref: string) => {
      const context: unknown = await loadRecurringContext(ref);
      if (!context) return null;
      const preview = (await loadRecurringPreview(context, 'only_this')) as {
        selectedProtection: string | null;
      };
      return { context, selectedProtection: preview.selectedProtection };
    },
    loadActivityContext: loadRecurringContext,
    loadPreview: loadRecurringPreview,
    saveActivityProfile: saveRecurringProfile,
  }),
}));
vi.mock('../../../temporal/remote-activity-inspector', () => ({
  createRemoteActivityInspector: () => ({
    get,
    revise,
    retire,
    sessionImpact,
    deleteSessionAttempt,
    reopenSessionOutcome,
    deleteHard,
  }),
}));
vi.mock('../../../temporal/remote-session-data-source', () => ({
  createRemoteTemporalSessionDataSource: () => ({
    list: listActivitySessions,
  }),
}));
vi.mock('../../../temporal/remote-activity-edit-settings', () => ({
  createRemoteActivityEditSettings: () => ({
    load: loadSettings,
    loadChildCount,
    saveCore,
    applyAtomicEdit,
    previewReplan,
    applyReplan,
    loadLifeAreaChoice,
    createLifeArea,
    setLifeAreaAppearance,
    assignLifeArea,
    revisePlannedName,
    setPlacementProtected,
    addObjective,
    refreshObjectives,
  }),
}));

const ref = '0199a111-1111-7111-8111-111111111111';
const profile = {
  activityRef: ref,
  title: 'Prima',
  description: 'Nota',
  location: 'Casa',
  colorCode: '#EA5C12',
  revision: 0,
};

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.unstubAllGlobals();
});

async function submitEditor() {
  await waitFor(() =>
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', false),
  );
  fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
}

function newIntervalRow(): HTMLElement {
  const row = document.querySelector<HTMLElement>(
    '.timeline-activity-editor__intervals .temporal-create-activity-interval',
  );
  if (!row) throw new Error('Expected the new interval controls.');
  return row;
}

function setNewIntervalTime(label: 'Inizio' | 'Fine', hour: string) {
  const row = within(newIntervalRow());
  fireEvent.change(row.getByRole('textbox', { name: `${label}: ore` }), {
    target: { value: hour },
  });
  fireEvent.change(row.getByRole('textbox', { name: `${label}: minuti` }), {
    target: { value: '00' },
  });
}

const currentSettings = {
  capture: { mode: 'disabled', stateRef: null },
  reality: { mode: 'manual', stateRef: null },
  schedules: [],
  objectives: [],
  lifeAreaRef: null,
  placementProtected: false,
  placementLockScheduleRef: null,
  placementLockRevision: null,
  reminderLeadMinutes: null,
  childGuardMode: 'none',
};

loadSettings.mockResolvedValue(currentSettings);
loadLifeAreaChoice.mockResolvedValue({
  options: [],
  currentRef: null,
  currentRevision: 0,
});

describe('Activity Inspector actions', () => {
  it('shares initial non-performance with the card snapshot and refreshes the main mark independently', async () => {
    const fallback = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json([{ planned_schedule_ref: 'part' }]));
    vi.stubGlobal('fetch', fallback);
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      notPerformed: [null],
    });
    const onChange = vi.fn();
    const source = { activityEnabled: () => Promise.resolve(false) };
    function Card() {
      const details = useTimelineCardDetails({
        canonicalBasis: { kind: 'scheduled-activity', activityRef: ref },
      } as TimelineEvent);
      return (
        <>
          <output>{details?.objectiveCount ?? 'pending'}</output>
          <ActivitySessionCardControls
            activityRef={ref}
            label="Card"
            source={source}
            shareCardSnapshot
            showPlanned={false}
            onNotPerformedChange={onChange}
          />
        </>
      );
    }
    try {
      render(
        <ActivityCardReadsContext.Provider value={createActivityCardReads()}>
          <Card />
        </ActivityCardReadsContext.Provider>,
      );
      await screen.findByText('0');
      expect(loadSettings).toHaveBeenCalledOnce();
      expect(fallback).not.toHaveBeenCalled();
      expect(onChange).toHaveBeenCalledWith(true);
      act(() => {
        window.dispatchEvent(
          new CustomEvent('dante:session-changed', { detail: ref }),
        );
      });
      await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(false));
      expect(fallback).toHaveBeenCalledOnce();
      expect(loadSettings).toHaveBeenCalledOnce();
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('falls back to the main mark if the shared snapshot is unavailable', async () => {
    const fallback = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json([{ planned_schedule_ref: null }]));
    vi.stubGlobal('fetch', fallback);
    loadSettings.mockRejectedValueOnce(new Error('snapshot unavailable'));
    try {
      render(
        <ActivityCardReadsContext.Provider value={createActivityCardReads()}>
          <ActivitySessionCardControls
            activityRef={ref}
            label="Card"
            source={{ activityEnabled: () => Promise.resolve(false) }}
            shareCardSnapshot
            showPlanned={false}
          />
        </ActivityCardReadsContext.Provider>,
      );
      await screen.findByText('Sessione attività: non svolta');
      expect(fallback.mock.calls[0]?.[0]).toBe(
        `/api/v1/temporal/activities/${ref}/sessions/not-performed`,
      );
      expect(fallback.mock.calls[0]?.[1]?.signal).toBeInstanceOf(AbortSignal);
      expect(loadSettings).toHaveBeenCalledOnce();
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('shares concurrent interval snapshots by Activity and refreshes after failure and invalidation', async () => {
    function Card({ id }: { id: string }) {
      const details = useTimelineCardDetails({
        canonicalBasis: { kind: 'scheduled-activity', activityRef: id },
      } as TimelineEvent);
      return <output>{details?.objectiveCount ?? 'pending'}</output>;
    }
    loadSettings.mockRejectedValueOnce(new Error('unavailable'));
    render(
      <ActivityCardReadsContext.Provider value={createActivityCardReads()}>
        <Card id={ref} />
        <Card id={ref} />
        <Card id="another" />
      </ActivityCardReadsContext.Provider>,
    );
    await screen.findByText('0');
    expect(screen.getAllByText('pending')).toHaveLength(2);
    expect(loadSettings).toHaveBeenCalledTimes(2);
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() => expect(screen.getAllByText('0')).toHaveLength(3));
    expect(loadSettings).toHaveBeenCalledTimes(4);
  });

  it('shares the displayed Activity profile but reads a fresh revision for Edit', async () => {
    const display = vi.fn();
    const edit = vi.fn();
    get
      .mockResolvedValueOnce(profile)
      .mockResolvedValueOnce({ ...profile, revision: 1 });
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onProfileLoaded={display}
        onEdit={edit}
        onDeleted={vi.fn()}
        onDuplicate={vi.fn()}
      />,
    );
    await waitFor(() => expect(display).toHaveBeenCalledWith(profile));
    expect(get).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole('button', { name: 'Modifica' }));
    await waitFor(() =>
      expect(edit).toHaveBeenCalledWith(
        { ...profile, revision: 1 },
        'only_this',
      ),
    );
    expect(get).toHaveBeenCalledTimes(2);
  });

  it('starts repetition with the saved Activity as the first instance', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          role: 'envelope',
          scheduleRef: '0199a777-7777-7777-8777-777777777777',
          placementStateRef: '0199a888-8888-7888-8888-888888888888',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
          name: null,
          order: null,
        },
      ],
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const recurrenceSelect = await screen.findByRole('combobox', {
      name: 'Ripeti',
    });
    expect(recurrenceSelect).toHaveProperty('value', 'none');
    expect(recurrenceSelect.closest('.temporal-create-u2-repeat')).toBeTruthy();
    fireEvent.change(recurrenceSelect, { target: { value: 'weekly' } });
    const details = screen.getByRole('region', { name: 'Ripetizione' });
    expect(details.classList.contains('temporal-recurrence-panel')).toBe(true);
    expect(details.classList.contains('timeline-existing-recurrence')).toBe(
      true,
    );
    expect(details.contains(recurrenceSelect)).toBe(true);
    expect(
      screen.getByRole('group', { name: 'Giorni della settimana' }),
    ).toBeTruthy();
    fireEvent.change(recurrenceSelect, { target: { value: 'daily' } });
    // Conversion is staged in Edit and accepted by the single Save action.
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() => expect(startExistingActivity).toHaveBeenCalledOnce());
    expect(startExistingActivity).toHaveBeenCalledWith(
      expect.objectContaining({ activityRef: ref, expectedProfileRevision: 0 }),
      expect.objectContaining({
        effective_from: '2026-10-09',
        wall_times: ['09:00'],
        zone_id: 'Europe/Rome',
      }),
      expect.any(String),
    );
    expect(onSaved).toHaveBeenCalledWith(profile);
    expect(applyAtomicEdit).not.toHaveBeenCalled();
  });

  it('offers Bozze without exposing a second unplaced workflow', async () => {
    get.mockResolvedValue(profile);
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    expect(
      await screen.findByRole('button', { name: 'Sposta in Bozze' }),
    ).toBeTruthy();
    expect(
      screen.queryByRole('button', { name: /Rimuovi dalla Timeline/ }),
    ).toBeNull();
    expect(
      screen.queryByRole('button', { name: /Annulla rimozione Timeline/ }),
    ).toBeNull();
  });
});

describe('Activity move to inert Draft Vault', () => {
  it('reviews in Inspector, then confirms recorded Session loss before moving atomically', async () => {
    get.mockResolvedValue(profile);
    // Cancel does not modify facts: both reads must see the SAME paused/
    // recorded Sessions. Keep responses one-shot so this test cannot leak
    // its mocked active Sessions into unrelated tests (vi.clearAllMocks).
    const impact = {
      fingerprint: 'a'.repeat(64),
      attempts: [
        { sessionRef: 'live', status: 'in pausa', plannedScheduleRef: null },
        { sessionRef: 'ended', status: 'conclusa', plannedScheduleRef: null },
      ],
    };
    sessionImpact.mockResolvedValueOnce(impact).mockResolvedValueOnce(impact);
    const onDeleted = vi.fn();
    const onVaultMoved = vi.fn();
    const onReviewChange = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={onDeleted}
        onVaultMoved={onVaultMoved}
        onVaultReviewChange={onReviewChange}
        onDuplicate={() => undefined}
      />,
    );
    const trigger = await screen.findByRole('button', {
      name: 'Sposta in Bozze',
    });
    fireEvent.click(trigger);
    const dialog = await screen.findByRole('region', {
      name: 'Sposta attività in Bozze',
    });
    expect(dialog.textContent).toContain('2 Sessioni');
    expect(onReviewChange).toHaveBeenCalledWith(true);
    expect(
      screen.queryByRole('alertdialog', { name: 'Sposta attività in Bozze' }),
    ).toBeNull();
    expect(moveDraft).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Annulla' }));
    expect(onReviewChange).toHaveBeenLastCalledWith(false);
    expect(moveDraft).not.toHaveBeenCalled();
    fireEvent.click(trigger);
    const confirm = await screen.findByRole('button', {
      name: 'Conferma spostamento in Bozze',
    });
    fireEvent.click(confirm);
    expect(moveDraft).not.toHaveBeenCalled();
    const loss = await screen.findByRole('alertdialog', {
      name: 'Conferma perdita registrazioni',
    });
    expect(loss.textContent).toContain('2 Sessioni');
    fireEvent.click(
      within(loss).getByRole('button', {
        name: 'Elimina registrazioni e sposta',
      }),
    );
    await waitFor(() => expect(moveDraft).toHaveBeenCalledOnce());
    const [snapshot, subjectRef, fingerprint, revision] =
      moveDraft.mock.calls[0]!;
    expect(snapshot.fields.kind).toBe('activity');
    expect(snapshot.fields.title).toBe(profile.title);
    expect(subjectRef).toBe(ref);
    expect(fingerprint).toBe('a'.repeat(64));
    expect(revision).toBe(profile.revision);
    expect(deleteHard).not.toHaveBeenCalled();
    expect(retire).not.toHaveBeenCalled();
    await waitFor(() =>
      expect(onVaultMoved).toHaveBeenCalledWith('activity', ref),
    );
    expect(onDeleted).not.toHaveBeenCalled();
  });

  it('keeps the original open when the atomic move is rejected by the backend', async () => {
    get.mockResolvedValue(profile);
    moveDraft.mockRejectedValueOnce(new Error('Conflitto: Sessione cambiata'));
    const onDeleted = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={onDeleted}
        onDuplicate={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Sposta in Bozze' }),
    );
    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Conferma spostamento in Bozze',
      }),
    );
    expect((await screen.findByRole('alert')).textContent).toContain(
      'Sessione cambiata',
    );
    expect(onDeleted).not.toHaveBeenCalled();
    expect(retire).not.toHaveBeenCalled();
  });
});

describe('Recurring Activity Vault suppression', () => {
  it('hides Bozze for a materialized Routine even when the Timeline card omits its Occurrence ref', async () => {
    get.mockResolvedValue(profile);
    loadActivityOrigin.mockResolvedValueOnce(
      '0199a222-2222-7222-8222-222222222222',
    );
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    await waitFor(() => expect(loadActivityOrigin).toHaveBeenCalledWith(ref));
    expect(loadRecurringContext).not.toHaveBeenCalled();
    expect(
      screen.queryByRole('button', { name: 'Sposta in Bozze' }),
    ).toBeNull();
    expect(screen.getByRole('button', { name: 'Duplica' })).toBeTruthy();
  });
});

describe('Recurring Activity profile scope', () => {
  it('saves instance profile and Life Area together through one owner command', async () => {
    const context = {
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      lifeAreaRef: 'area-1',
    });
    loadLifeAreaChoice.mockResolvedValueOnce({
      currentRef: 'area-1',
      currentRevision: 2,
      options: [{ ref: 'area-1', name: 'Lavoro' }],
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(screen.getByRole('textbox', { name: 'Titolo' }), {
      target: { value: 'Dopo' },
    });
    fireEvent.click(
      await screen.findByRole('button', { name: 'Rimuovi area' }),
    );
    await submitEditor();
    await waitFor(() => expect(applyAtomicEdit).toHaveBeenCalledTimes(1));
    expect(applyAtomicEdit).toHaveBeenCalledWith(
      profile,
      containing({ lifeAreaRef: 'area-1' }),
      containing({
        occurrenceProfile: {
          occurrenceRef: context.occurrenceRef,
          expectedRevision: context.editRevision,
          expectedRecurrenceStateRef: null,
          patch: { title: 'Dopo' },
        },
        lifeArea: containing({
          lifeAreaRef: null,
          expectedAssignmentRevision: 2,
          assign: true,
        }),
      }),
      expect.any(String),
    );
    expect(saveRecurringProfile).not.toHaveBeenCalled();
    expect(onSaved).toHaveBeenCalledOnce();
  });

  it('renders the persisted Life Area colors in edit choices', async () => {
    loadLifeAreaChoice.mockResolvedValueOnce({
      currentRef: null,
      currentRevision: 0,
      options: [
        { ref: 'area-blue', name: 'test4', revision: 1, colorCode: '#4759CD' },
        { ref: 'area-green', name: 'test2', revision: 1, colorCode: '#2AB783' },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const select = await screen.findByRole('textbox', {
      name: 'Area assegnata',
    });
    const areaSection = screen.getByRole('region', { name: 'Area' });
    expect(areaSection.classList.contains('temporal-editor-area-section')).toBe(
      true,
    );
    expect(within(areaSection).getByText('Area')).toBeTruthy();
    expect(
      within(areaSection).getByRole('textbox', { name: 'Area assegnata' }),
    ).toBe(select);
    fireEvent.focus(select);
    const blue = await screen.findByRole('option', { name: 'test4' });
    const green = await screen.findByRole('option', { name: 'test2' });
    const swatch = (option: HTMLElement) =>
      option.querySelector<HTMLElement>(
        '.temporal-create-life-area-field__swatch',
      )?.style.backgroundColor;
    expect(swatch(blue)).toBe('rgb(71, 89, 205)');
    expect(swatch(green)).toBe('rgb(42, 183, 131)');
  });

  it('labels retained named and generic attempts with their factual lifecycle state', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'named-schedule',
          role: 'planned',
          name: 'Ripasso',
          order: 1,
          placementStateRef: null,
          temporalForm: null,
          start: null,
          end: null,
          zoneId: null,
        },
      ],
    });
    listActivitySessions.mockResolvedValueOnce([
      {
        sessionRef: 'main',
        plannedScheduleRef: null,
        open: true,
        paused: false,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: null,
        activeSeconds: 180,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
      {
        sessionRef: 'named1',
        plannedScheduleRef: 'named-schedule',
        open: true,
        paused: true,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: null,
        activeSeconds: 120,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
      {
        sessionRef: 'named2',
        plannedScheduleRef: 'named-schedule',
        open: false,
        paused: false,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: '2026-10-09T08:28:00Z',
        activeSeconds: 180,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
    ]);
    const { container } = render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const mainStatus = await screen.findByRole('region', {
      name: 'Registrazioni Sessione attività',
    });
    expect(mainStatus.textContent).toContain('In corso');
    const namedRow = container.querySelector(
      '[data-edit-planned-session="named-schedule"]',
    );
    expect(namedRow).not.toBeNull();
    await waitFor(() => {
      expect(namedRow?.textContent).toContain('In pausa');
      expect(namedRow?.textContent).toContain('Totale attivo');
    });
    expect(listActivitySessions).toHaveBeenCalledWith(
      'activity',
      ref,
      expect.any(AbortSignal),
    );
  });

  it('locks timing and capture until the only recorded attempt is explicitly deleted', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      capture: { mode: 'live', stateRef: null },
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          order: 0,
          name: null,
          placementStateRef: 'state',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    listActivitySessions.mockResolvedValueOnce([
      {
        sessionRef: 'attempt',
        plannedScheduleRef: null,
        open: true,
        paused: true,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: null,
        activeSeconds: 180,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
    ]);
    sessionImpact.mockResolvedValueOnce({
      fingerprint: 'b'.repeat(64),
      attempts: [{ sessionRef: 'attempt' }],
    });
    deleteSessionAttempt.mockResolvedValueOnce(undefined);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const record = await screen.findByRole('region', {
      name: 'Registrazioni Sessione attività',
    });
    expect(record.textContent).toContain('In pausa 00:03:00');
    expect(screen.getByRole('button', { name: 'Orario' })).toHaveProperty(
      'disabled',
      true,
    );
    expect(
      screen.getByRole('button', { name: 'Tutto il giorno' }),
    ).toHaveProperty('disabled', true);
    expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
      'disabled',
      true,
    );
    fireEvent.click(
      within(record).getByRole('button', {
        name: 'Elimina registrazione attempt',
      }),
    );
    const confirmation = await screen.findByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    expect(confirmation.closest('form')).toBeNull();
    expect(confirmation.textContent).toContain('Sessione principale.');
    expect(deleteSessionAttempt).not.toHaveBeenCalled();
    fireEvent.click(
      within(confirmation).getByRole('button', { name: 'Sì, elimina' }),
    );
    expect(deleteSessionAttempt).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
    await waitFor(() =>
      expect(applyAtomicEdit).toHaveBeenCalledWith(
        profile,
        expect.anything(),
        expect.objectContaining({
          sessionDeletions: {
            expectedFingerprint: 'b'.repeat(64),
            sessionRefs: ['attempt'],
            notPerformed: [],
          },
        }),
        expect.any(String),
      ),
    );
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Orario' })).toHaveProperty(
        'disabled',
        false,
      ),
    );
    expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
      'disabled',
      false,
    );
  });

  it.each(['running', 'ended', 'absent'] as const)(
    'blocks main deletion in Edit while a secondary registration remains, child=%s',
    async (childState) => {
      loadSettings.mockResolvedValueOnce({
        ...currentSettings,
        capture: { mode: 'live', stateRef: null },
        notPerformed: childState === 'absent' ? ['named-schedule'] : [],
        schedules: [
          {
            scheduleRef: 'named-schedule',
            role: 'planned',
            order: 0,
            name: 'Lettura',
            placementStateRef: 'state',
            temporalForm: 'untimed',
          },
        ],
      });
      const main = {
        sessionRef: 'main-attempt',
        plannedScheduleRef: null,
        open: false,
        paused: false,
        startedAt: '2026-10-09T08:00:00Z',
        endedAt: '2026-10-09T09:00:00Z',
        activeSeconds: 3600,
        evaluatedAt: '2026-10-09T09:00:00Z',
      };
      listActivitySessions.mockResolvedValueOnce([
        main,
        ...(childState === 'absent'
          ? []
          : [
              {
                ...main,
                sessionRef: 'child-attempt',
                plannedScheduleRef: 'named-schedule',
                open: childState === 'running',
                endedAt: childState === 'running' ? null : main.endedAt,
              },
            ]),
      ]);
      render(
        <ActivityEditPanel
          profile={profile}
          closeRequestRef={createRef()}
          onSaved={() => undefined}
          onCancel={() => undefined}
        />,
      );
      const record = await screen.findByRole('region', {
        name: 'Registrazioni Sessione attività',
      });
      const removeMain = within(record).getByRole('button', {
        name: 'Elimina registrazione main-attempt',
      });
      expect(removeMain).toHaveProperty('disabled', true);
      expect(removeMain).toHaveProperty(
        'title',
        'Elimina prima le registrazioni delle Sessioni secondarie.',
      );
      expect(
        within(record).getByText(
          'Elimina prima le registrazioni delle Sessioni secondarie.',
        ),
      ).toBeTruthy();
      fireEvent.click(removeMain);
      expect(screen.queryByRole('alertdialog')).toBeNull();
      expect(deleteSessionAttempt).not.toHaveBeenCalled();
      const removeChild =
        childState === 'absent'
          ? screen.getByRole('button', {
              name: 'Elimina registrazione',
            })
          : screen.getByRole('button', {
              name: 'Elimina registrazione child-attempt',
            });
      expect(removeChild).toHaveProperty('disabled', false);
    },
  );

  it('confirms main and named Session deletion in a centered dialog', () => {
    const confirm = vi.fn();
    const cancel = vi.fn();
    const { rerender } = render(
      <SessionAttemptDeleteDialog
        sessionType="named"
        inProgress={false}
        busy={false}
        onConfirm={confirm}
        onCancel={cancel}
      />,
    );
    const dialog = screen.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    expect(dialog.textContent).toContain('Sessione interna.');
    expect(dialog.closest('form')).toBeNull();
    expect(dialog.parentElement?.className).toBe(
      'timeline-session-attempt-delete__backdrop',
    );
    expect(document.activeElement).toBe(
      within(dialog).getByRole('button', { name: 'Annulla' }),
    );
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(cancel).toHaveBeenCalledTimes(1);
    expect(confirm).not.toHaveBeenCalled();
    rerender(
      <SessionAttemptDeleteDialog
        sessionType="main"
        inProgress
        busy={false}
        onConfirm={confirm}
        onCancel={cancel}
      />,
    );
    expect(dialog.textContent).toContain('Sessione principale.');
    expect(dialog.textContent).toContain('cronometro');
    fireEvent.click(
      within(dialog).getByRole('button', { name: 'Sì, elimina' }),
    );
    expect(confirm).toHaveBeenCalledTimes(1);
    rerender(
      <SessionAttemptDeleteDialog
        sessionType="main"
        inProgress
        busy
        onConfirm={confirm}
        onCancel={cancel}
      />,
    );
    expect(
      within(dialog).getByRole('button', { name: 'Annulla' }),
    ).toHaveProperty('disabled', true);
    expect(
      within(dialog).getByRole('button', { name: 'Verifica…' }),
    ).toHaveProperty('disabled', true);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(cancel).toHaveBeenCalledTimes(1);
  });

  it('allows replanning after only named Sessions have concluded but keeps capture locked', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          order: 0,
          name: null,
          placementStateRef: 'state',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'named',
          role: 'planned',
          order: 1,
          name: 'Ripasso',
          placementStateRef: null,
          temporalForm: null,
          start: null,
          end: null,
          zoneId: null,
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    listActivitySessions.mockResolvedValueOnce([
      {
        sessionRef: 'finished-child',
        plannedScheduleRef: 'named',
        open: false,
        paused: false,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: '2026-10-09T08:28:00Z',
        activeSeconds: 180,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
    ]);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const named = await screen.findByRole('textbox', { name: 'Nome Sessione' });
    expect(named.closest('[data-edit-planned-session]')?.textContent).toContain(
      'conclusa',
    );
    expect(
      screen.getByText(/registrazioni concluse restano svolte/),
    ).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Orario' })).toHaveProperty(
      'disabled',
      false,
    );
    expect(
      screen.getByRole('button', { name: 'Tutto il giorno' }),
    ).toHaveProperty('disabled', false);
    expect(
      screen.getByRole('button', { name: 'Aggiungi intervallo' }),
    ).toHaveProperty('disabled', false);
    expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
      'disabled',
      true,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Tutto il giorno' }));
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    expect(saveCore).not.toHaveBeenCalled();
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it.each([
    [
      'paused child',
      {
        sessionRef: 'paused',
        plannedScheduleRef: 'named',
        open: true,
        paused: true,
      },
    ],
    [
      'completed main',
      {
        sessionRef: 'main',
        plannedScheduleRef: null,
        open: false,
        paused: false,
      },
    ],
  ])('keeps the plan locked with a %s attempt', async (_label, partial) => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          order: 0,
          name: null,
          placementStateRef: 'state',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    listActivitySessions.mockResolvedValueOnce([
      {
        ...partial,
        startedAt: '2026-10-09T08:25:00Z',
        endedAt: partial.open ? null : '2026-10-09T08:28:00Z',
        activeSeconds: 180,
        evaluatedAt: '2026-10-09T08:28:00Z',
      },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    await screen.findByRole('group', { name: 'Collocazione attuale' });
    await waitFor(() =>
      expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
        'disabled',
        true,
      ),
    );
    expect(screen.getByRole('button', { name: 'Orario' })).toHaveProperty(
      'disabled',
      true,
    );
    expect(
      screen.getByRole('button', { name: 'Tutto il giorno' }),
    ).toHaveProperty('disabled', true);
  });

  it('keeps the Advanced create order in the edit surface', async () => {
    const { container } = render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    await screen.findByRole('group', { name: 'Collocazione attuale' });
    const body = container.querySelector('.timeline-activity-editor__body');
    expect(body).not.toBeNull();
    const sections = [
      '.timeline-activity-editor__title-row',
      '[aria-label="Programmazione attuale"]',
      '.timeline-activity-editor__area-color',
      '[aria-label="Configurazione obiettivi"]',
      '.timeline-activity-editor__location',
      '.timeline-activity-editor__description',
    ].map((selector) => body?.querySelector(selector));
    expect(sections.every(Boolean)).toBe(true);
    for (let index = 1; index < sections.length; index += 1) {
      expect(
        sections[index - 1]?.compareDocumentPosition(sections[index]!),
      ).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    }
  });

  it('previews the selected and future clean instances before a series metadata save', async () => {
    const occurrenceRef = '0199a222-2222-7222-8222-222222222222';
    const recurrenceStateRef = '0199a333-3333-7333-8333-333333333333';
    const context = {
      occurrenceRef,
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    const preview = {
      fingerprint: 'a'.repeat(32),
      selectedProtection: null,
      targetOccurrenceRefs: [occurrenceRef],
      protectedOccurrences: [],
    };
    loadRecurringPreview.mockResolvedValueOnce(preview);
    saveRecurringProfile.mockResolvedValue({ ...profile, title: 'Dopo' });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        initialScope="this_and_following"
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(await screen.findByRole('textbox', { name: 'Titolo' }), {
      target: { value: 'Dopo' },
    });
    expect(await screen.findByText('Questa e le successive')).toBeTruthy();
    await waitFor(() =>
      expect(loadRecurringPreview).toHaveBeenCalledWith(
        context,
        'this_and_following',
      ),
    );
    await submitEditor();
    await waitFor(() =>
      expect(saveRecurringProfile).toHaveBeenCalledWith(
        ref,
        context,
        'this_and_following',
        { title: 'Dopo' },
        expect.any(String),
        preview,
      ),
    );
    expect(saveCore).not.toHaveBeenCalled();
    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith(containing({ title: 'Dopo' })),
    );
  });
});

const objective = {
  objectiveRef: '0199a567-8888-7888-8888-012345678901',
  label: 'Corsa 10 km',
  resultKind: 'quantity',
  comparatorCode: 'gte',
  targetValue: 10,
  targetMin: null,
  targetMax: null,
  unitCode: 'km',
  presentationOrder: 0,
  observationRef: '0199a567-8888-7888-8888-012345678902',
  observedBoolean: null,
  observedNumeric: 8,
  qualitativeCode: null,
  evaluationStateRef: '0199a567-8888-7888-8888-012345678903',
  assessmentCode: 'not_satisfied',
} as const;

const unrecordedObjective = {
  ...objective,
  observationRef: null,
  observedNumeric: null,
  evaluationStateRef: null,
  assessmentCode: null,
} as const;

describe('Objective correction in Activity Editor', () => {
  it('shows Objective errors only after Save and clears them on a draft change', async () => {
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const add = await screen.findByRole('button', { name: '+ Obiettivo' });
    fireEvent.click(add);
    const name = screen.getByRole('textbox', { name: 'Nome obiettivo' });
    expect(name.getAttribute('aria-invalid')).toBeNull();
    fireEvent.change(screen.getByRole('combobox', { name: 'Tipo obiettivo' }), {
      target: { value: 'quantity' },
    });
    const target = screen.getByRole('spinbutton', { name: 'Valore obiettivo' });
    expect(target.getAttribute('aria-invalid')).toBeNull();
    expect(
      document.querySelector('[data-objective-invalid="true"]'),
    ).toBeNull();

    await submitEditor();
    expect(name.getAttribute('aria-invalid')).toBe('true');
    expect(target.getAttribute('aria-invalid')).toBe('true');
    fireEvent.change(target, { target: { value: '3' } });
    expect(
      document.querySelector('[data-objective-invalid="true"]'),
    ).toBeNull();
    fireEvent.click(add);
    expect(
      document.querySelector('[data-objective-invalid="true"]'),
    ).toBeNull();
  });

  it('modifies an expanded Objective directly with one final Save', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [unrecordedObjective],
    });
    getDefinition.mockResolvedValueOnce({
      ...unrecordedObjective,
      definitionRevision: 0,
    });
    applyActivityEdits.mockResolvedValueOnce([
      { ...unrecordedObjective, label: 'Corsa 7 km' },
    ]);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.focus(
      await screen.findByRole('textbox', { name: 'Nome obiettivo' }),
    );
    fireEvent.change(screen.getByRole('textbox', { name: 'Nome obiettivo' }), {
      target: { value: 'Corsa 7 km' },
    });
    expect(applyActivityEdits).not.toHaveBeenCalled();
    expect(
      screen.queryByRole('button', { name: 'Salva obiettivo' }),
    ).toBeNull();
    expect(
      screen.getAllByRole('textbox', { name: 'Nome obiettivo' }),
    ).toHaveLength(1);
    expect(screen.queryByRole('button', { name: /^Corsa 10 km/ })).toBeNull();
    await submitEditor();
    await waitFor(() =>
      expect(applyActivityEdits).toHaveBeenCalledWith(ref, {
        add: [],
        revise: [
          containing({
            objectiveRef: objective.objectiveRef,
            change: containing({
              label: 'Corsa 7 km',
              resultKind: 'quantity',
              targetValue: 10,
              expectedRevision: 0,
              scopeCode: 'only_this',
            }),
          }),
        ],
        retire: [],
      }),
    );
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
    expect(reviseDefinition).not.toHaveBeenCalled();
    expect(addObjective).not.toHaveBeenCalled();
  });

  it('keeps following-series scope only for authoritative generated lineage', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [unrecordedObjective],
    });
    loadRecurringContext.mockResolvedValueOnce({ active: true });
    getDefinition.mockResolvedValueOnce({
      ...unrecordedObjective,
      definitionRevision: 1,
    });
    const seriesState = {
      sourceNativeRef: '0199a566-6666-7666-8666-666666666666',
      occurrenceRef: '0199a577-7777-7777-8777-777777777777',
      templateSlot: 0,
      sourceRevision: 2,
      recurrenceStateRef: '0199a588-8888-7888-8888-888888888888',
    };
    getSeriesState.mockResolvedValueOnce(seriesState);
    applyActivityEdits.mockResolvedValueOnce([
      { ...unrecordedObjective, label: 'Corsa 7 km' },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.focus(
      await screen.findByRole('textbox', { name: 'Nome obiettivo' }),
    );
    fireEvent.click(await screen.findByLabelText('Questa e le prossime'));
    fireEvent.change(screen.getByRole('textbox', { name: 'Nome obiettivo' }), {
      target: { value: 'Corsa 7 km' },
    });
    await submitEditor();
    await waitFor(() =>
      expect(applyActivityEdits).toHaveBeenCalledWith(
        ref,
        containing({
          revise: [
            containing({
              objectiveRef: objective.objectiveRef,
              change: containing({
                scopeCode: 'this_and_following',
                seriesState,
                label: 'Corsa 7 km',
              }),
            }),
          ],
        }),
      ),
    );
    expect(addObjective).not.toHaveBeenCalled();
  });

  it('saves the Objective title without re-enabling verification for selected and following Activity instances', async () => {
    const context = {
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: '0199a333-3333-7333-8333-333333333333',
    };
    const seriesState = {
      sourceNativeRef: context.sourceRef,
      occurrenceRef: context.occurrenceRef,
      templateSlot: 0,
      sourceRevision: 2,
      recurrenceStateRef: context.recurrenceStateRef,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    loadRecurringPreview.mockResolvedValueOnce({
      fingerprint: 'a'.repeat(32),
      selectedProtection: null,
      targetOccurrenceRefs: [context.occurrenceRef],
      protectedOccurrences: [],
    });
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [unrecordedObjective],
    });
    getDefinition.mockResolvedValueOnce({
      ...unrecordedObjective,
      definitionRevision: 0,
      verificationMode: 'none',
      verificationRevision: 0,
    });
    getSeriesState.mockResolvedValueOnce(seriesState);
    applyActivityEdits.mockResolvedValueOnce([
      { ...objective, label: 'Lettura' },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        initialScope="this_and_following"
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(
      await screen.findByRole('textbox', { name: 'Nome obiettivo' }),
      { target: { value: 'Lettura' } },
    );
    await waitFor(() =>
      expect(loadRecurringPreview).toHaveBeenCalledWith(
        context,
        'this_and_following',
      ),
    );
    await submitEditor();
    await waitFor(() =>
      expect(applyActivityEdits).toHaveBeenCalledWith(
        ref,
        containing({
          revise: [
            containing({
              objectiveRef: objective.objectiveRef,
              change: containing({
                label: 'Lettura',
                scopeCode: 'this_and_following',
                seriesState,
              }),
            }),
          ],
        }),
      ),
    );
    expect(saveRecurringProfile).not.toHaveBeenCalled();
  });

  it('closes an unchanged Activity with no Objective without touching the atomic API', async () => {
    loadSettings.mockResolvedValueOnce(currentSettings);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    await submitEditor();
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    expect(saveCore).not.toHaveBeenCalled();
  });

  const recordedExamples = [
    {
      ...objective,
      objectiveRef: 'b1',
      label: 'Sì o no',
      resultKind: 'boolean',
      comparatorCode: null,
      targetValue: null,
      targetMin: null,
      targetMax: null,
      unitCode: null,
      observedBoolean: true,
      observedNumeric: null,
      presentationOrder: 0,
    },
    {
      ...objective,
      objectiveRef: 'q1',
      label: 'Mele',
      targetValue: 12,
      observedNumeric: 123,
      unitCode: null,
      presentationOrder: 1,
    },
    {
      ...objective,
      objectiveRef: 'v1',
      label: 'Valutazione',
      resultKind: 'qualitative',
      comparatorCode: null,
      targetValue: null,
      targetMin: null,
      targetMax: null,
      unitCode: null,
      observedNumeric: null,
      qualitativeCode: 'satisfied',
      presentationOrder: 2,
    },
    {
      ...objective,
      objectiveRef: 'r1',
      label: 'Intervallo',
      resultKind: 'range',
      comparatorCode: 'between',
      targetValue: null,
      targetMin: 12,
      targetMax: 123,
      observedNumeric: 1333,
      unitCode: null,
      presentationOrder: 3,
    },
    {
      ...objective,
      objectiveRef: 'd1',
      label: 'Durata',
      unitCode: durationUnit,
      observedNumeric: 3600,
      targetValue: 4200,
      presentationOrder: 4,
    },
  ];

  it('stages all manual result kinds and saves only the retained deletion choices', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: recordedExamples,
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={vi.fn()}
        onCancel={vi.fn()}
      />,
    );
    const records = await screen.findAllByRole('group', {
      name: /^Obiettivo registrato /,
    });
    expect(records).toHaveLength(5);
    for (const row of records) {
      fireEvent.click(
        within(row).getByRole('button', { name: 'Elimina registrazione' }),
      );
      const popup = screen.getByRole('alertdialog', {
        name: 'Eliminare la registrazione?',
      });
      expect(popup.textContent).toContain('solo con «Salva modifiche»');
      fireEvent.click(
        within(popup).getByRole('button', { name: 'Sì, elimina' }),
      );
    }
    expect(screen.getAllByText('Eliminazione da salvare')).toHaveLength(5);
    fireEvent.click(
      within(records[1]!).getByRole('button', { name: 'Ripristina' }),
    );
    expect(deleteRecordedResult).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    await submitEditor();
    await waitFor(() => expect(applyAtomicEdit).toHaveBeenCalledOnce());
    expect(applyAtomicEdit.mock.calls[0]?.[2]).toMatchObject({
      objectives: {
        recordings: ['b1', 'v1', 'r1', 'd1'].map((objectiveRef) => ({
          type: 'delete',
          objectiveRef,
          expectedEvaluationStateRef: objective.evaluationStateRef,
        })),
        retire: [],
        revise: [],
        add: [],
      },
    });
  });

  it('closes an unchanged Activity with all manual Objective types without HTTP mutation', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: recordedExamples,
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    await screen.findByRole('group', {
      name: 'Obiettivo registrato Sì o no',
    });
    expect(
      screen.getAllByRole('group', {
        name: /^Obiettivo registrato /,
      }),
    ).toHaveLength(5);
    await submitEditor();
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    expect(saveCore).not.toHaveBeenCalled();
    expect(
      screen.queryByText('One or more request fields are invalid.'),
    ).toBeNull();
  });

  it('preserves other Activity drafts and keeps a stale Objective deletion pending until atomic Save', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [objective],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const recorded = await screen.findByRole('group', {
      name: 'Obiettivo registrato Corsa 10 km',
    });
    expect(within(recorded).getByText('Risultato: 8 km')).toBeTruthy();
    expect(
      screen.queryByRole('textbox', { name: 'Nome obiettivo' }),
    ).toBeNull();
    // Confirming the popup must not submit or discard an unrelated draft.
    fireEvent.click(screen.getByRole('button', { name: '+ Obiettivo' }));
    const unfinished = screen.getByRole('textbox', { name: 'Nome obiettivo' });
    expect(unfinished).toHaveProperty('value', '');
    fireEvent.click(
      within(recorded).getByRole('button', {
        name: 'Elimina registrazione',
      }),
    );
    const dialog = await screen.findByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Annulla' }));
    expect(deleteRecordedResult).not.toHaveBeenCalled();
    fireEvent.click(
      within(recorded).getByRole('button', {
        name: 'Elimina registrazione',
      }),
    );
    fireEvent.click(
      within(
        screen.getByRole('alertdialog', {
          name: 'Eliminare la registrazione?',
        }),
      ).getByRole('button', { name: 'Sì, elimina' }),
    );
    expect(within(recorded).getByText('Eliminazione da salvare')).toBeTruthy();
    expect(deleteRecordedResult).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    expect(unfinished).toHaveProperty('value', '');
    await submitEditor();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    fireEvent.change(unfinished, { target: { value: 'Idratazione' } });
    applyActivityEdits.mockRejectedValueOnce(
      new Error('Registrazione cambiata.'),
    );
    await submitEditor();
    await screen.findByText(/Registrazione cambiata/);
    expect(within(recorded).getByText('Eliminazione da salvare')).toBeTruthy();
    expect(applyAtomicEdit.mock.calls.at(-1)?.[2]).toMatchObject({
      objectives: {
        add: [{ label: 'Idratazione' }],
        recordings: [
          {
            type: 'delete',
            objectiveRef: objective.objectiveRef,
            expectedEvaluationStateRef: objective.evaluationStateRef,
          },
        ],
      },
    });
    fireEvent.click(
      within(recorded).getByRole('button', { name: 'Ripristina' }),
    );
    expect(within(recorded).getByText('Risultato: 8 km')).toBeTruthy();
    expect(unfinished).toHaveProperty('value', 'Idratazione');
    expect(deleteRecordedResult).not.toHaveBeenCalled();
  });

  it('discards a staged recording deletion without writing any Activity or Objective data', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [objective],
    });
    const onCancel = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={vi.fn()}
        onCancel={onCancel}
      />,
    );
    const recorded = await screen.findByRole('group', {
      name: 'Obiettivo registrato Corsa 10 km',
    });
    fireEvent.click(
      within(recorded).getByRole('button', { name: 'Elimina registrazione' }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Sì, elimina' }));
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    fireEvent.click(screen.getByRole('button', { name: 'Scarta modifiche' }));
    expect(onCancel).toHaveBeenCalledOnce();
    expect(deleteRecordedResult).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
  });

  it('corrects a measured result while keeping the same Objective identity', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [objective],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Correggi risultato' }),
    );
    fireEvent.change(
      screen.getByRole('spinbutton', { name: 'Risultato corretto' }),
      {
        target: { value: '6' },
      },
    );
    fireEvent.click(screen.getByRole('button', { name: 'Applica rettifica' }));
    expect(screen.getByText('Risultato: 6 km')).toBeTruthy();
    expect(correctResult).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    await submitEditor();
    await waitFor(() => expect(applyAtomicEdit).toHaveBeenCalledOnce());
    expect(applyAtomicEdit.mock.calls[0]?.[2]).toMatchObject({
      objectives: {
        recordings: [
          {
            type: 'correct',
            objectiveRef: objective.objectiveRef,
            change: {
              operationId: anyInstance(String),
              expectedEvaluationStateRef: objective.evaluationStateRef,
              observedBoolean: null,
              observedNumeric: 6,
              qualitativeCode: null,
              assessmentCode: null,
            },
          },
        ],
      },
    });
    expect(reviseDefinition).not.toHaveBeenCalled();
  });
});

describe('Activity Inspector', () => {
  it('shows the recording action beside Edit for planned Sessions even when the editor read fails', async () => {
    get.mockResolvedValue(profile);
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const path = input instanceof Request ? input.url : input.toString();
        if (path.endsWith('/children'))
          return Promise.resolve(
            Response.json({
              parent_activity_ref: ref,
              session_capture_mode: 'disabled',
              schedules: [
                {
                  schedule_ref: '0199a222-2222-7222-8222-222222222222',
                  role_code: 'planned',
                  display_name: 'Sessione 1',
                },
              ],
            }),
          );
        if (path.endsWith('/sessions'))
          return Promise.resolve(Response.json([]));
        return Promise.resolve(
          Response.json({ detail: 'Unavailable' }, { status: 503 }),
        );
      }),
    );
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    const action = await screen.findByRole('button', {
      name: 'Registrazioni delle Sessioni',
    });
    expect(
      action.parentElement?.contains(
        screen.getByRole('button', { name: 'Modifica' }),
      ),
    ).toBe(true);
    fireEvent.click(action);
    expect(
      await screen.findByRole('dialog', {
        name: 'Registrazioni delle Sessioni',
      }),
    ).toBeTruthy();
  });

  it('keeps profile description and location out of the header actions', async () => {
    get.mockResolvedValue(profile);
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    await screen.findByRole('button', { name: 'Sposta in Bozze' });
    expect(screen.queryByText('Nota')).toBeNull();
    expect(screen.queryByText('Località: Casa')).toBeNull();
  });

  it('offers the next instance when the selected recurring Activity has a registration', async () => {
    get.mockResolvedValue(profile);
    const context = {
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    loadRecurringPreview.mockResolvedValueOnce({
      fingerprint: 'a'.repeat(32),
      selectedProtection: 'registration',
      targetOccurrenceRefs: [context.occurrenceRef],
      protectedOccurrences: [],
    });
    const onEdit = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        recurringOccurrenceRef={context.occurrenceRef}
        onEdit={onEdit}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Modifica' }));
    expect(
      await screen.findByRole('dialog', { name: 'Modifica ricorrenza' }),
    ).toBeTruthy();
    fireEvent.click(
      await screen.findByRole('button', { name: 'Dalla prossima istanza' }),
    );
    expect(onEdit).toHaveBeenCalledWith(profile, 'from_next');
  });
  it('keeps a locally edited occurrence protected when editing the following series', async () => {
    get.mockResolvedValue(profile);
    const context = {
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    loadRecurringPreview.mockResolvedValueOnce({
      fingerprint: 'a'.repeat(32),
      selectedProtection: 'local_change',
      targetOccurrenceRefs: [],
      protectedOccurrences: [
        {
          occurrenceRef: context.occurrenceRef,
          expectedAt: '2026-11-04T21:15:00Z',
          reason: 'local_change',
        },
      ],
    });
    const onEdit = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        recurringOccurrenceRef={context.occurrenceRef}
        onEdit={onEdit}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Modifica' }));
    expect(
      await screen.findByText(/modifiche locali non vengono copiate/),
    ).toBeTruthy();
    expect(
      screen.queryByRole('button', { name: 'Questa e le successive' }),
    ).toBeNull();
    fireEvent.click(
      screen.getByRole('button', { name: 'Dalla prossima istanza' }),
    );
    expect(onEdit).toHaveBeenCalledWith(profile, 'from_next');
  });
  it('opens the separate editor with the persisted profile', async () => {
    get.mockResolvedValue(profile);
    const onEdit = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={onEdit}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    expect(screen.queryByText('Nota')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Modifica' }));
    await waitFor(() =>
      expect(onEdit).toHaveBeenCalledWith(profile, 'only_this'),
    );
    expect(screen.queryByRole('textbox', { name: 'Titolo' })).toBeNull();
  });

  it('shows the same attempted-submit title error without Activity writes, then clears it', async () => {
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={vi.fn()}
        onCancel={vi.fn()}
      />,
    );
    const title = await screen.findByRole('textbox', { name: 'Titolo' });
    fireEvent.change(title, { target: { value: '   ' } });
    const save = screen.getByRole('button', { name: 'Salva modifiche' });
    await waitFor(() => expect(save.hasAttribute('disabled')).toBe(false));
    const row = title.closest('.temporal-authoring-title-row');
    expect(row?.getAttribute('data-title-invalid')).toBeNull();
    fireEvent.click(save);
    expect(row?.getAttribute('data-title-invalid')).toBe('true');
    expect(title.getAttribute('aria-invalid')).toBe('true');
    expect(title).toBe(document.activeElement);
    expect(screen.getByText('Inserisci un titolo.')).toBeTruthy();
    expect(saveCore).not.toHaveBeenCalled();
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    fireEvent.change(title, { target: { value: 'Titolo valido' } });
    expect(row?.getAttribute('data-title-invalid')).toBeNull();
    expect(screen.queryByText('Inserisci un titolo.')).toBeNull();
  });

  it('saves changes in the editor and returns to the Inspector', async () => {
    saveCore.mockResolvedValue({
      profile: { ...profile, title: 'Dopo', revision: 1 },
      settings: currentSettings,
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const title = await screen.findByRole('textbox', { name: 'Titolo' });
    fireEvent.change(title, { target: { value: 'Dopo' } });
    await screen.findByRole('checkbox', { name: 'Sessione' });
    await submitEditor();
    await waitFor(() =>
      expect(saveCore).toHaveBeenCalledWith(
        profile,
        currentSettings,
        {
          profile: {
            title: 'Dopo',
            description: 'Nota',
            location: 'Casa',
            colorCode: '#EA5C12',
          },
        },
        expect.any(String),
      ),
    );
    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith(
        containing({ title: 'Dopo', revision: 1 }),
      ),
    );
  });

  it('retries a Session capture change with the same operation ID', async () => {
    saveCore
      .mockRejectedValueOnce(new Error('Connessione interrotta'))
      .mockResolvedValueOnce({ profile, settings: currentSettings });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Sessione' }));
    expect(
      screen.queryByRole('radiogroup', { name: 'Verifica dello svolgimento' }),
    ).toBeNull();
    await submitEditor();
    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      expect.stringContaining('Connessione interrotta'),
    );
    expect(saveCore).toHaveBeenCalledWith(
      profile,
      currentSettings,
      { capture: 'live' },
      expect.any(String),
    );
    expect(onSaved).not.toHaveBeenCalled();

    await submitEditor();
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
    expect(saveCore).toHaveBeenCalledTimes(2);
    expect(saveCore.mock.calls[1]?.[3]).toBe(saveCore.mock.calls[0]?.[3]);
    expect(revise).not.toHaveBeenCalled();
  });

  it('keeps early typing and the latest Session read when an old response arrives last', async () => {
    let finish!: (rows: readonly unknown[]) => void;
    listActivitySessions.mockReturnValueOnce(
      new Promise((resolve) => {
        finish = resolve;
      }),
    );
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const title = await screen.findByRole('textbox', { name: 'Titolo' });
    const save = await screen.findByRole('button', { name: 'Salva modifiche' });
    fireEvent.change(title, { target: { value: 'Prima lettera' } });
    const count = listActivitySessions.mock.calls.length;
    const notify = (detail?: string) =>
      window.dispatchEvent(
        new CustomEvent('dante:session-changed', { detail }),
      );
    await act(async () => {
      notify('unrelated');
      await Promise.resolve();
    });
    expect(listActivitySessions).toHaveBeenCalledTimes(count);
    expect(save).toHaveProperty('disabled', true);
    listActivitySessions.mockRejectedValueOnce(
      new Error('Sessioni non disponibili'),
    );
    await act(async () => {
      notify(profile.activityRef);
      await Promise.resolve();
    });
    await screen.findByText('Sessioni non disponibili');
    await act(async () => {
      finish([]);
      await Promise.resolve();
    });
    expect(save).toHaveProperty('disabled', true);
    expect(screen.getByText('Sessioni non disponibili')).toBeTruthy();
    await act(async () => {
      notify();
      await Promise.resolve();
    });
    await waitFor(() => expect(save).toHaveProperty('disabled', false));
    expect(title).toHaveProperty('value', 'Prima lettera');
    expect(listActivitySessions).toHaveBeenCalledTimes(count + 2);
  });

  it('keeps Save disabled until registered Sessions are safely loaded', async () => {
    let completeLoad: ((sessions: readonly unknown[]) => void) | undefined;
    listActivitySessions.mockReturnValueOnce(
      new Promise<readonly unknown[]>((resolve) => {
        completeLoad = resolve;
      }),
    );
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const save = await screen.findByRole('button', {
      name: 'Salva modifiche',
    });
    expect(save).toHaveProperty('disabled', true);
    expect(applyAtomicEdit).not.toHaveBeenCalled();
    act(() => {
      completeLoad?.([]);
    });
    await waitFor(() => expect(save).toHaveProperty('disabled', false));
  });

  it('stages Objective additions and preserves retry identity after one Save error', async () => {
    applyActivityEdits
      .mockRejectedValueOnce(new Error('Errore temporaneo'))
      .mockResolvedValueOnce([
        {
          objectiveRef: 'new-objective',
          label: 'Percorrere 10 km',
          resultKind: 'quantity',
          comparatorCode: 'gte',
          targetValue: 10,
          targetMin: null,
          targetMax: null,
          unitCode: 'km',
          presentationOrder: 0,
          observationRef: null,
          observedBoolean: null,
          observedNumeric: null,
          qualitativeCode: null,
          evaluationStateRef: null,
          assessmentCode: null,
        },
      ]);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: '+ Obiettivo' }));
    fireEvent.change(screen.getByRole('textbox', { name: 'Nome obiettivo' }), {
      target: { value: 'Percorrere 10 km' },
    });
    fireEvent.change(screen.getByRole('combobox', { name: 'Tipo obiettivo' }), {
      target: { value: 'quantity' },
    });
    expect(
      screen
        .getByRole('textbox', { name: 'Unità di misura' })
        .closest('.temporal-create-objective')
        ?.classList.contains('is-edit'),
    ).toBe(true);
    fireEvent.change(
      screen.getByRole('spinbutton', { name: 'Valore obiettivo' }),
      { target: { value: '10' } },
    );
    fireEvent.change(screen.getByRole('textbox', { name: 'Unità di misura' }), {
      target: { value: 'km' },
    });
    expect(applyActivityEdits).not.toHaveBeenCalled();
    await submitEditor();
    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      expect.stringContaining('Errore temporaneo'),
    );
    expect(onSaved).not.toHaveBeenCalled();
    await submitEditor();
    await waitFor(() => expect(applyActivityEdits).toHaveBeenCalledTimes(2));
    const firstAdds = requiredItems(
      requiredRecord(applyActivityEdits.mock.calls[0]?.[1]).add,
    );
    const secondAdds = requiredItems(
      requiredRecord(applyActivityEdits.mock.calls[1]?.[1]).add,
    );
    const firstAdded = requiredRecord(firstAdds[0]);
    const secondAdded = requiredRecord(secondAdds[0]);
    expect(firstAdded.operationId).toEqual(secondAdded.operationId);
    expect(firstAdded).toMatchObject({
      label: 'Percorrere 10 km',
      resultKind: 'quantity',
      comparatorCode: 'gte',
      targetValue: 10,
      unitCode: 'km',
    });
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
  });

  it('removes a staged Objective via X and defers persisted retirement until Save', async () => {
    const unobserved = {
      ...objective,
      observationRef: null,
      evaluationStateRef: null,
      observedNumeric: null,
      assessmentCode: null,
    };
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [unobserved],
    });
    getDefinition.mockResolvedValueOnce({
      ...unobserved,
      definitionRevision: 3,
    });
    applyActivityEdits.mockResolvedValueOnce([]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Rimuovi obiettivo Corsa 10 km',
      }),
    );
    expect(applyActivityEdits).not.toHaveBeenCalled();
    expect(
      screen.queryByRole('button', { name: 'Rimuovi obiettivo Corsa 10 km' }),
    ).toBeNull();
    await submitEditor();
    await waitFor(() =>
      expect(applyActivityEdits).toHaveBeenCalledWith(ref, {
        add: [],
        revise: [],
        retire: [
          containing({
            objectiveRef: objective.objectiveRef,
            expectedRevision: 3,
          }),
        ],
      }),
    );
  });

  it('allows undo of a pending unrecorded Objective retirement before saving', async () => {
    const unrecorded = {
      ...objective,
      observationRef: null,
      evaluationStateRef: null,
      observedNumeric: null,
      assessmentCode: null,
    };
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      objectives: [unrecorded],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Rimuovi obiettivo Corsa 10 km',
      }),
    );
    fireEvent.click(
      screen.getByRole('button', { name: 'Ripristina obiettivi rimossi' }),
    );
    expect(
      screen.getByRole('button', { name: 'Rimuovi obiettivo Corsa 10 km' }),
    ).toBeTruthy();
    expect(applyActivityEdits).not.toHaveBeenCalled();
  });

  it('adds a named Session without a separate time while preserving the protected Activity', async () => {
    const settings = {
      ...currentSettings,
      placementProtected: true,
      placementLockScheduleRef: 'envelope',
      placementLockRevision: 1,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope' as const,
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    applyReplan.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Sessione' }));
    const input = await screen.findByRole('textbox', {
      name: 'Nome Sessione',
    });
    fireEvent.change(input, { target: { value: 'Nuova Sessione' } });
    expect(
      screen
        .getByRole('button', { name: 'Orario' })
        .getAttribute('aria-pressed'),
    ).toBe('true');
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          newPlanned: [
            containing({
              name: 'Nuova Sessione',
            }),
          ],
        }),
        expect.any(String),
      ),
    );
    expect(setPlacementProtected).not.toHaveBeenCalled();
  });

  it('saves a planning change directly from Salva modifiche', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval',
          role: 'interval',
          name: null,
          order: 1,
          placementStateRef: 'state-1',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    previewReplan.mockResolvedValueOnce([
      {
        scheduleRef: 'interval',
        role: 'interval',
        previousStart: '2026-10-09T09:00:00',
        previousEnd: '2026-10-09T10:00:00',
        proposedStart: '2026-10-09T10:00:00',
        proposedEnd: '2026-10-09T11:00:00',
      },
    ]);
    applyReplan.mockResolvedValueOnce(settings);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      (
        await screen.findAllByRole('button', { name: 'Inizio: aumenta ora' })
      )[0]!,
    );
    expect(
      screen
        .getAllByRole('group', { name: 'Fine' })[0]!
        .querySelector('.temporal-create-time-raw-input'),
    ).toHaveProperty('value', '11:00');
    // The start change alone moves the end to 11:00: no second edit needed.
    expect(
      screen.queryByRole('button', { name: 'Verifica spostamento' }),
    ).toBeNull();
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    const placementTimes = requiredRecord(
      requiredRecord(applyReplan.mock.calls[0]?.[2]).times,
    );
    expect(placementTimes.interval).toEqual({
      start: '2026-10-09T10:00',
      end: '2026-10-09T11:00',
    });
    expect(previewReplan).not.toHaveBeenCalled();
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it('saves an Activity time-zone change with the existing local hours', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const zone = await screen.findByRole('button', {
      name: 'Fuso orario: Europe/Rome',
    });
    const toolbar = zone.closest('.temporal-time-mode-toolbar');
    expect(toolbar).toBeTruthy();
    const timingSection = toolbar?.closest(
      '.timeline-activity-editor__readback',
    );
    expect(
      timingSection?.classList.contains('temporal-create-timing-section'),
    ).toBe(true);
    const timeGrid = timingSection?.querySelector(
      '.timeline-activity-editor__interval-fields',
    );
    expect(timeGrid?.classList.contains('temporal-schedule-time-grid')).toBe(
      true,
    );
    expect(timeGrid?.classList.contains('has-remove-track')).toBe(false);
    expect(
      zone.querySelector('svg.temporal-create-timezone-globe'),
    ).toBeTruthy();
    expect(zone.textContent).not.toContain('Fuso orario');
    expect(screen.queryByText('Intervallo 1')).toBeNull();
    fireEvent.click(zone);
    const timezoneDialog = screen.getByRole('dialog', {
      name: 'Imposta fuso orario',
    });
    fireEvent.click(
      within(timezoneDialog).getByRole('button', { name: /GMT.*Europe\/Rome/ }),
    );
    fireEvent.change(
      within(timezoneDialog).getByRole('searchbox', {
        name: 'Cerca fuso orario',
      }),
      { target: { value: 'Europe/London' } },
    );
    fireEvent.click(
      within(timezoneDialog).getByRole('option', {
        name: /Europe\/London/,
      }),
    );
    fireEvent.click(within(timezoneDialog).getByRole('button', { name: 'OK' }));
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    const draft = requiredRecord(applyReplan.mock.calls[0]?.[2]);
    expect(draft.targetZoneId).toBe('Europe/London');
    expect(requiredRecord(draft.times).envelope).toEqual({
      start: '2026-10-09T09:00:00',
      end: '2026-10-09T12:00:00',
    });
  });

  it('saves Activity start/end timezones together from the shared dialog', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const zone = await screen.findByRole('button', {
      name: 'Fuso orario: Europe/Rome',
    });
    fireEvent.click(zone);
    const panel = screen.getByRole('dialog', { name: 'Imposta fuso orario' });
    fireEvent.click(
      within(panel).getByRole('checkbox', {
        name: 'Utilizza fusi orari diversi per inizio e fine',
      }),
    );
    const endPicker = within(panel)
      .getByText('Fuso orario di fine')
      .closest('.temporal-zone-dialog__picker');
    if (!endPicker) throw new Error('Expected Activity end timezone field');
    fireEvent.click(within(endPicker as HTMLElement).getByRole('button'));
    fireEvent.change(
      within(endPicker as HTMLElement).getByRole('searchbox', {
        name: 'Cerca fuso orario',
      }),
      { target: { value: 'Asia/Tokyo' } },
    );
    fireEvent.click(
      within(endPicker as HTMLElement).getByRole('option', {
        name: /Asia\/Tokyo/,
      }),
    );
    expect(applyReplan).not.toHaveBeenCalled();
    fireEvent.click(within(panel).getByRole('button', { name: 'OK' }));
    expect(
      screen.getByRole('button', {
        name: 'Fuso orario: Personalizzato',
      }),
    ).toBeTruthy();

    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    const draft = requiredRecord(applyReplan.mock.calls[0]?.[2]);
    expect(draft.targetEndZoneId).toBe('Asia/Tokyo');
    expect(requiredRecord(draft.times).envelope).toMatchObject({
      start: '2026-10-09T09:00:00',
      // 2026-10-09: Rome is UTC+02 while Tokyo is UTC+09.
      // Retaining the original three-hour elapsed duration ends at 19:00.
      end: '2026-10-09T19:00',
    });
  });

  it('saves additions and removals of planned Sessions in one action', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval',
          role: 'interval',
          name: null,
          order: 1,
          placementStateRef: 'state-1',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'planned',
          role: 'planned',
          name: 'Prima',
          order: 1,
          placementStateRef: 'state-2',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    previewReplan.mockResolvedValueOnce([
      {
        scheduleRef: 'planned',
        clientRef: null,
        role: 'planned_removed',
        previousStart: '2026-10-09T09:00:00',
        previousEnd: '2026-10-09T10:00:00',
        proposedStart: null,
        proposedEnd: null,
      },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      (await screen.findByRole('textbox', { name: 'Nome Sessione' }))
        .closest('[data-edit-planned-session]')!
        .querySelector('button[aria-label="Rimuovi Sessione"]')!,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Sessione' }));
    const newSession = document.querySelector('[data-edit-new-session]')!;
    fireEvent.change(
      newSession.querySelector('[aria-label="Nome Sessione"]')!,
      { target: { value: 'Seconda' } },
    );
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          deletedPlanned: ['planned'],
          newPlanned: [
            containing({
              name: 'Seconda',
            }),
          ],
        }),
        expect.any(String),
      ),
    );
    expect(previewReplan).not.toHaveBeenCalled();
  });

  it('retires an existing planned Session separately from clearing its time', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'planned',
          role: 'planned',
          name: 'Prima',
          order: 1,
          placementStateRef: 'state-2',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    applyReplan.mockResolvedValueOnce({
      ...settings,
      schedules: settings.schedules.filter((row) => row.role !== 'planned'),
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const remove = await screen.findByRole('button', {
      name: 'Rimuovi Sessione',
    });
    fireEvent.click(remove);
    expect(screen.queryByRole('textbox', { name: 'Nome Sessione' })).toBeNull();
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          deletedPlanned: ['planned'],
          removedPlanned: [],
        }),
        expect.any(String),
      ),
    );
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it('cancels a named Session removal without sending any mutation', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'named',
          role: 'planned',
          name: 'Studio',
          order: 1,
          placementStateRef: null,
          temporalForm: null,
          start: null,
          end: null,
          zoneId: null,
        },
      ],
    });
    const onCancel = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={onCancel}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Rimuovi Sessione' }),
    );
    expect(screen.queryByRole('textbox', { name: 'Nome Sessione' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    fireEvent.click(screen.getByRole('button', { name: 'Scarta modifiche' }));
    expect(onCancel).toHaveBeenCalledOnce();
    expect(applyReplan).not.toHaveBeenCalled();
    expect(revisePlannedName).not.toHaveBeenCalled();
  });

  it('edits the single overall interval of an Activity without role intervals', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    previewReplan.mockResolvedValueOnce([
      {
        scheduleRef: 'envelope',
        role: 'envelope',
        previousStart: '2026-10-09T09:00:00',
        previousEnd: '2026-10-09T12:00:00',
        proposedStart: '2026-10-09T10:00:00',
        proposedEnd: '2026-10-09T13:00:00',
      },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Inizio: aumenta ora' }),
    );
    // Start movement keeps the original three-hour duration.
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          times: containing({
            envelope: { start: '2026-10-09T10:00', end: '2026-10-09T13:00' },
          }),
        }),
        expect.any(String),
      ),
    );
    expect(
      screen.getByRole('button', { name: 'Aggiungi intervallo' }),
    ).toBeTruthy();
  });

  it('converts one timed period to an inclusive all-day date range', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Tutto il giorno' }),
    );
    expect(screen.queryByText('Da collocare')).toBeNull();
    expect(
      screen
        .getByRole('button', { name: 'Tutto il giorno' })
        .getAttribute('aria-pressed'),
    ).toBe('true');
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          dateSpan: { startDate: '2026-10-09', endDateExclusive: '2026-10-10' },
        }),
        expect.any(String),
      ),
    );
  });

  it.each([
    ['ordinary', false],
    ['recurring single instance', true],
  ] as const)(
    'keeps Activity Edit intervals compact and promotes interval 2 after removing interval 1 (%s)',
    async (_label, recurring) => {
      const settings = {
        ...currentSettings,
        schedules: [
          {
            scheduleRef: 'envelope',
            role: 'envelope' as const,
            name: null,
            order: 0,
            placementStateRef: 'state-0',
            temporalForm: 'named_zone_local' as const,
            start: '2026-10-09T09:00:00',
            end: '2026-10-09T12:00:00',
            zoneId: 'Europe/Rome',
          },
        ],
      };
      loadSettings.mockResolvedValueOnce(settings);
      if (recurring) {
        loadRecurringContext.mockResolvedValueOnce({
          occurrenceRef: '0199a222-2222-7222-8222-222222222222',
          sourceRef: '0199a444-4444-7444-8444-444444444444',
          editRevision: 3,
          recurrenceStateRef: null,
        });
      }
      render(
        <ActivityEditPanel
          profile={profile}
          closeRequestRef={createRef()}
          onSaved={() => undefined}
          onCancel={() => undefined}
        />,
      );
      expect(
        screen.queryByRole('button', { name: 'Rimuovi intervallo 1' }),
      ).toBeNull();
      fireEvent.click(
        await screen.findByRole('button', { name: 'Aggiungi intervallo' }),
      );
      const first = document.querySelector<HTMLElement>(
        '.timeline-activity-editor__readback > ul .temporal-create-activity-interval',
      );
      const second = newIntervalRow();
      expect(
        first?.querySelector(
          '.timeline-activity-editor__interval-fields.has-remove-track',
        ),
      ).toBeTruthy();
      expect(
        second.querySelector(
          '.timeline-activity-editor__interval-fields.has-remove-track',
        ),
      ).toBeTruthy();
      const firstAfterAdding = screen.getByRole('button', {
        name: 'Rimuovi intervallo 1',
      });
      expect(firstAfterAdding).toBeTruthy();
      const replacementStart = (
        within(second)
          .getByRole('group', { name: 'Inizio' })
          .querySelector('.temporal-create-time-raw-input') as HTMLInputElement
      ).value;
      const replacementEnd = (
        within(second)
          .getByRole('group', { name: 'Fine' })
          .querySelector('.temporal-create-time-raw-input') as HTMLInputElement
      ).value;
      fireEvent.click(firstAfterAdding);
      expect(
        document.querySelectorAll(
          '.timeline-activity-editor__intervals .temporal-create-activity-interval',
        ),
      ).toHaveLength(0);
      expect(screen.queryByText('Intervallo 1')).toBeNull();
      expect(
        screen.queryByRole('button', { name: /Rimuovi intervallo/ }),
      ).toBeNull();
      const primary = document.querySelector<HTMLElement>(
        '.timeline-activity-editor__readback > ul .temporal-create-activity-interval',
      );
      expect(
        (
          within(primary!)
            .getByRole('group', { name: 'Inizio' })
            .querySelector(
              '.temporal-create-time-raw-input',
            ) as HTMLInputElement
        ).value,
      ).toBe(replacementStart);
      expect(
        (
          within(primary!)
            .getByRole('group', { name: 'Fine' })
            .querySelector(
              '.temporal-create-time-raw-input',
            ) as HTMLInputElement
        ).value,
      ).toBe(replacementEnd);
      expect(settings.schedules[0]!.start).toBe('2026-10-09T09:00:00');
    },
  );

  it('removes the first persisted interval with immediate renumbering, never leaving an empty Activity', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope' as const,
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local' as const,
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval-a',
          role: 'interval' as const,
          name: null,
          order: 1,
          placementStateRef: 'state-a',
          temporalForm: 'named_zone_local' as const,
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval-b',
          role: 'interval' as const,
          name: null,
          order: 2,
          placementStateRef: 'state-b',
          temporalForm: 'named_zone_local' as const,
          start: '2026-10-09T10:30:00',
          end: '2026-10-09T11:30:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    applyReplan.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Rimuovi intervallo 1',
      }),
    );
    expect(
      screen.queryByRole('button', { name: /Rimuovi intervallo/ }),
    ).toBeNull();
    expect(screen.queryByText('Intervallo 1')).toBeNull();
    expect(screen.queryByText('Intervallo 2')).toBeNull();
    expect(screen.queryByText(/Mantieni intervallo/)).toBeNull();
    expect(
      document.querySelectorAll(
        '.timeline-activity-editor__readback > ul .temporal-create-activity-interval',
      ),
    ).toHaveLength(1);
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({ removedIntervals: ['interval-a'], newIntervals: [] }),
        expect.any(String),
      ),
    );
  });

  it('splits an existing single period when adding a second interval', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Aggiungi intervallo' }),
    );
    const row = newIntervalRow();
    expect(
      row.querySelector('.temporal-create-activity-interval__fields'),
    ).toBeTruthy();
    expect(
      within(row).getByRole('button', { name: 'Rimuovi intervallo 2' }),
    ).toBeTruthy();
    for (const label of ['Data inizio', 'Data fine']) {
      fireEvent.click(
        within(row).getByRole('button', { name: new RegExp(`^${label}:`) }),
      );
      fireEvent.click(
        within(screen.getByRole('dialog', { name: label })).getByRole(
          'button',
          { name: '10' },
        ),
      );
    }
    setNewIntervalTime('Inizio', '09');
    setNewIntervalTime('Fine', '10');
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          splitEnvelope: true,
          newIntervals: [
            containing({ start: '2026-10-10T09:00', end: '2026-10-10T10:00' }),
          ],
        }),
        expect.any(String),
      ),
    );
  });

  it('converts an existing all-day period back to a timed period', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'date_span',
          start: '2026-10-09',
          end: '2026-10-11',
          zoneId: null,
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        timeZone="Europe/Rome"
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    expect(
      (
        await screen.findByRole('button', { name: 'Tutto il giorno' })
      ).getAttribute('aria-pressed'),
    ).toBe('true');
    expect(
      screen.queryByRole('button', { name: 'Aggiungi intervallo' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Orario' }));
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          targetZoneId: 'Europe/Rome',
          times: containing({
            envelope: { start: '2026-10-09T09:00', end: '2026-10-09T10:00' },
          }),
        }),
        expect.any(String),
      ),
    );
  });

  it('edits the inclusive final date of an existing all-day period', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'date_span',
          start: '2026-10-09',
          end: '2026-10-11',
          zoneId: null,
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    const { container } = render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(await screen.findByRole('button', { name: /^Data fine:/ }));
    const selected = container.querySelector<HTMLButtonElement>(
      'button[data-temporal-date="2026-10-12"]',
    );
    expect(selected).toBeTruthy();
    fireEvent.click(selected!);
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          dateSpan: { startDate: '2026-10-09', endDateExclusive: '2026-10-13' },
        }),
        expect.any(String),
      ),
    );
  });

  it('marks an invalid interval and disables Save until the time is corrected', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T21:30:00',
          end: '2026-10-09T22:30:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Fine: diminuisci ora' }),
    );
    fireEvent.click(
      screen.getByRole('button', { name: 'Fine: diminuisci ora' }),
    );
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', true);
    const time = document.querySelector(
      '.timeline-activity-editor__interval-fields',
    )!;
    expect(time.getAttribute('data-edit-invalid')).toBe('true');
    expect(applyReplan).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Fine: aumenta ora' }));
    fireEvent.click(screen.getByRole('button', { name: 'Fine: aumenta ora' }));
    fireEvent.click(screen.getByRole('button', { name: 'Fine: aumenta ora' }));
    expect(time.getAttribute('data-edit-invalid')).toBe('false');
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', false);
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
  });

  it('keeps invalid Activity timing editable when changing start after an invalid end', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T21:30:00',
          end: '2026-10-09T22:30:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Fine: diminuisci ora' }),
    );
    fireEvent.click(
      screen.getByRole('button', { name: 'Fine: diminuisci ora' }),
    );
    const save = screen.getByRole('button', { name: 'Salva modifiche' });
    expect(save).toHaveProperty('disabled', true);

    // A second edit must not throw just because the prior end was invalid.
    fireEvent.click(
      screen.getByRole('button', { name: 'Inizio: diminuisci ora' }),
    );
    expect(save).toHaveProperty('disabled', true);
    fireEvent.click(
      screen.getByRole('button', { name: 'Inizio: diminuisci ora' }),
    );
    expect(save).toHaveProperty('disabled', false);
    expect(
      document.querySelector<HTMLInputElement>(
        '.timeline-activity-editor__interval-fields .temporal-create-time-raw-input[data-create-path="editInterval.startTime"]',
      )?.value,
    ).toBe('19:30');
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
  });

  it('keeps a legacy named Session free from its old time when editing the Activity', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'planned',
          role: 'planned',
          name: 'Studio',
          order: 1,
          placementStateRef: 'state-1',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T10:00:00',
          end: '2026-10-09T11:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    await screen.findByRole('textbox', { name: 'Nome Sessione' });
    expect(
      document.querySelector(
        '[data-edit-planned-session] .temporal-create-tree-time-editor',
      ),
    ).toBeNull();
    expect(
      screen.queryByRole('button', { name: 'Fine Sessione: aumenta ora' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Fine: aumenta ora' }));
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    expect(
      requiredRecord(applyReplan.mock.calls[0]?.[2]).deletedPlanned,
    ).toEqual([]);
  });

  it('retries a failed time save without losing the edited time', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    applyReplan
      .mockRejectedValueOnce(new Error('Connessione interrotta'))
      .mockResolvedValueOnce(settings);
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Fine: aumenta ora' }),
    );
    await submitEditor();
    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      'Connessione interrotta',
    );
    expect(onSaved).not.toHaveBeenCalled();
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', false);
    await submitEditor();
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
    expect(applyReplan.mock.calls[1]?.[3]).toBe(applyReplan.mock.calls[0]?.[3]);
  });

  it('persists protection from Salva modifiche', async () => {
    const settings = {
      ...currentSettings,
      placementLockScheduleRef: 'envelope',
      placementLockRevision: 2,
    };
    loadSettings.mockResolvedValueOnce(settings);
    setPlacementProtected.mockResolvedValueOnce({
      ...settings,
      placementProtected: true,
      placementLockRevision: 3,
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const toggle = await screen.findByRole('button', {
      name: 'Blocca spostamenti',
    });
    fireEvent.click(toggle);
    await submitEditor();
    await waitFor(() =>
      expect(setPlacementProtected).toHaveBeenCalledWith(settings, true),
    );
    await waitFor(() =>
      expect(
        screen
          .getByRole('button', { name: 'Sblocca spostamenti' })
          .getAttribute('aria-pressed'),
      ).toBe('true'),
    );
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it('changes Life Area with the accepted assignment revision', async () => {
    const catalog = {
      currentRef: null,
      currentRevision: 0,
      options: [{ ref: 'new-area', name: 'Lavoro' }],
    };
    loadLifeAreaChoice.mockResolvedValueOnce(catalog);
    assignLifeArea.mockResolvedValueOnce({
      ...catalog,
      currentRef: 'new-area',
      currentRevision: 1,
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const area = await screen.findByRole('textbox', { name: 'Area assegnata' });
    fireEvent.change(area, { target: { value: 'Lavoro' } });
    fireEvent.click(screen.getByRole('option', { name: 'Lavoro' }));
    await submitEditor();
    await waitFor(() =>
      expect(assignLifeArea).toHaveBeenCalledWith(
        ref,
        catalog,
        'new-area',
        expect.any(String),
      ),
    );
  });

  it('saves a replacement Activity interval without deleting historical rows', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-0',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval',
          role: 'interval',
          name: null,
          order: 1,
          placementStateRef: 'state-1',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    previewReplan.mockResolvedValueOnce([
      {
        scheduleRef: 'interval',
        clientRef: null,
        role: 'interval_removed',
        previousStart: '2026-10-09T09:00:00',
        previousEnd: '2026-10-09T12:00:00',
        proposedStart: null,
        proposedEnd: null,
      },
      {
        scheduleRef: null,
        clientRef: 'new',
        role: 'interval_added',
        previousStart: null,
        previousEnd: null,
        proposedStart: '2026-10-09T10:00:00',
        proposedEnd: '2026-10-09T11:00:00',
      },
    ]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    // Removing the only existing interval is unsafe until a replacement
    // has been added. Once two rows exist, either may be removed.
    expect(
      screen.queryByRole('button', { name: 'Rimuovi intervallo 1' }),
    ).toBeNull();
    fireEvent.click(
      await screen.findByRole('button', { name: 'Aggiungi intervallo' }),
    );
    fireEvent.click(
      screen.getByRole('button', { name: 'Rimuovi intervallo 1' }),
    );
    setNewIntervalTime('Inizio', '10');
    setNewIntervalTime('Fine', '11');
    await submitEditor();
    await waitFor(() =>
      expect(applyReplan).toHaveBeenCalledWith(
        ref,
        settings,
        containing({
          removedIntervals: ['interval'],
          newIntervals: [
            containing({
              start: '2026-10-09T10:00',
              end: '2026-10-09T11:00',
            }),
          ],
        }),
        expect.any(String),
      ),
    );
  });

  it('guards unsaved changes for external close requests', () => {
    const onCancel = vi.fn();
    const closeRequestRef = createRef<(() => void) | null>();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={closeRequestRef}
        onSaved={() => undefined}
        onCancel={onCancel}
      />,
    );
    fireEvent.change(screen.getByRole('textbox', { name: 'Titolo' }), {
      target: { value: 'Bozza' },
    });
    act(() => closeRequestRef.current?.());
    const discardDialog = screen.getByRole('alertdialog', {
      name: 'Modifiche non salvate',
    });
    expect(discardDialog.className).toBe('timeline-activity-editor__discard');
    expect(
      within(discardDialog).getByText('Scartare le modifiche non salvate?'),
    ).toBeTruthy();
    const discardButton = within(discardDialog).getByRole('button', {
      name: 'Scarta modifiche',
    });
    const continueButton = within(discardDialog).getByRole('button', {
      name: 'Continua a modificare',
    });
    expect(discardButton).toHaveProperty('type', 'button');
    expect(document.activeElement).toBe(discardButton);
    fireEvent.keyDown(discardButton, { key: 'Tab', shiftKey: true });
    expect(document.activeElement).toBe(continueButton);
    fireEvent.keyDown(continueButton, { key: 'Tab' });
    expect(document.activeElement).toBe(discardButton);
    expect(onCancel).not.toHaveBeenCalled();
    fireEvent.click(
      screen.getByRole('button', { name: 'Continua a modificare' }),
    );
    expect(screen.getByRole('textbox', { name: 'Titolo' })).toHaveProperty(
      'value',
      'Bozza',
    );
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    fireEvent.click(screen.getByRole('button', { name: 'Scarta modifiche' }));
    expect(onCancel).toHaveBeenCalledOnce();
  });

  it('hard-deletes an Activity only after showing real attempts and confirming its fingerprint', async () => {
    const fingerprint = 'b'.repeat(64);
    sessionImpact.mockResolvedValueOnce({
      fingerprint,
      attempts: [
        { sessionRef: 'attempt', status: 'in pausa', plannedScheduleRef: null },
      ],
    });
    deleteHard.mockResolvedValueOnce(undefined);
    const onDeleted = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={onDeleted}
        onDuplicate={() => undefined}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Elimina' }));
    expect(retire).not.toHaveBeenCalled();
    expect(deleteHard).not.toHaveBeenCalled();
    expect(
      await screen.findByRole('alertdialog', {
        name: 'Elimina attività',
      }),
    ).toBeTruthy();
    expect(
      screen.getByText(/1 Sessione registrata verrà eliminata/),
    ).toBeTruthy();
    fireEvent.click(
      screen.getByRole('button', { name: 'Elimina definitivamente' }),
    );
    await waitFor(() =>
      expect(deleteHard).toHaveBeenCalledWith(ref, fingerprint),
    );
    expect(retire).not.toHaveBeenCalled();
    expect(onDeleted).toHaveBeenCalledOnce();
  });

  it('cancelling Activity deletion leaves recorded Sessions untouched', async () => {
    sessionImpact.mockResolvedValueOnce({
      fingerprint: 'c'.repeat(64),
      attempts: [
        { sessionRef: 'live', status: 'in corso', plannedScheduleRef: null },
      ],
    });
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={() => undefined}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Elimina' }));
    await screen.findByRole('button', {
      name: 'Elimina definitivamente',
    });
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    expect(deleteHard).not.toHaveBeenCalled();
    expect(retire).not.toHaveBeenCalled();
  });

  it('requires an explicit recurring Activity scope and never routes it through one-off deletion', async () => {
    get.mockResolvedValueOnce(profile);
    loadRecurringContext.mockResolvedValueOnce({
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    });
    const instance = {
      requestedRef: ref,
      scope: 'activity_instance',
      fingerprint: '1'.repeat(64),
    };
    const series = {
      requestedRef: ref,
      scope: 'activity_series',
      fingerprint: '2'.repeat(64),
    };
    previewHardDeletion.mockImplementation((_ref: string, scope: string) =>
      Promise.resolve(scope === 'activity_instance' ? instance : series),
    );
    confirmHardDeletion.mockResolvedValue(undefined);
    const onDeleted = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        recurringOccurrenceRef="0199a222-2222-7222-8222-222222222222"
        onEdit={() => undefined}
        onDeleted={onDeleted}
        onDuplicate={() => undefined}
      />,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Elimina' }));
    const deletionDialog = await screen.findByRole('alertdialog', {
      name: 'Elimina attività',
    });
    expect(deletionDialog.parentElement?.className).toBe(
      'timeline-delete-dialog__backdrop',
    );
    await screen.findByRole('button', { name: 'Solo questa istanza' });
    expect(screen.getByRole('button', { name: 'Tutta la serie' })).toBeTruthy();
    expect(previewHardDeletion).toHaveBeenCalledWith(ref, 'activity_instance');
    expect(previewHardDeletion).toHaveBeenCalledWith(ref, 'activity_series');
    expect(deleteHard).not.toHaveBeenCalled();
    expect(confirmHardDeletion).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    expect(confirmHardDeletion).not.toHaveBeenCalled();
    expect(onDeleted).not.toHaveBeenCalled();
    await expect(
      withTemporalOccurrenceInventoryFence(() =>
        Promise.resolve('checkpoint can resume'),
      ),
    ).resolves.toBe('checkpoint can resume');

    loadRecurringContext.mockResolvedValueOnce({
      sourceRef: series.requestedRef,
    });
    fireEvent.click(screen.getByRole('button', { name: 'Elimina' }));
    await screen.findByRole('button', { name: 'Tutta la serie' });
    fireEvent.click(screen.getByRole('button', { name: 'Tutta la serie' }));
    await waitFor(() =>
      expect(confirmHardDeletion).toHaveBeenCalledWith(
        series,
        expect.objectContaining({
          release: functionMatcher(),
          run: functionMatcher(),
        }),
      ),
    );
    expect(confirmHardDeletion).toHaveBeenCalledTimes(1);
    expect(deleteHard).not.toHaveBeenCalled();
    expect(onDeleted).toHaveBeenCalledOnce();
    expect(onDeleted).toHaveBeenCalledWith(ref, 'series');
  });

  it('prefills Advanced Create from the selected recurring Activity without copying facts', async () => {
    const occurrenceRef = '0199a222-2222-7222-8222-222222222222';
    get.mockResolvedValue(profile);
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'version',
          temporalForm: 'named_zone_local',
          start: '2026-11-08T12:45:00',
          end: '2026-11-08T13:15:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'named-session',
          role: 'planned',
          name: 'Lettura',
          order: 1,
          placementStateRef: null,
          temporalForm: null,
          start: null,
          end: null,
          zoneId: null,
        },
      ],
      objectives: [
        {
          objectiveRef: 'saved-goal',
          label: 'Terminare',
          resultKind: 'boolean',
          comparatorCode: null,
          targetValue: null,
          targetMin: null,
          targetMax: null,
          unitCode: null,
          verificationMode: 'review_on_end',
          observationRef: 'old-observation',
          assessmentCode: 'satisfied',
          presentationOrder: 0,
        },
      ],
    });
    const onDuplicate = vi.fn<(seed: ActivityDuplicateSeed) => void>();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        recurringOccurrenceRef={occurrenceRef}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={onDuplicate}
      />,
    );
    expect(
      screen.queryByRole('button', { name: 'Sposta in Bozze' }),
    ).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Duplica' }));
    await waitFor(() => expect(onDuplicate).toHaveBeenCalledOnce());
    const seed = onDuplicate.mock.calls[0]![0];
    expect(seed.fields).toMatchObject({
      kind: 'activity',
      title: 'Prima',
      date: '2026-11-08',
      startTime: '12:45',
      durationMinutes: 30,
    });
    expect(seed.advanced.activityStructure?.plannedSlices).toMatchObject([
      { title: 'Lettura', timeEnabled: false },
    ]);
    expect(seed.advanced.objectives).toMatchObject([
      { label: 'Terminare', verificationMode: 'none' },
    ]);
    expect(seed.advanced.objectives?.[0]).not.toHaveProperty('observationRef');
    expect(seed.advanced.objectives?.[0]).not.toHaveProperty('assessmentCode');
    expect(seed.advanced).not.toHaveProperty('recurrence');
    expect(loadRecurringContext).not.toHaveBeenCalled();
    expect(retire).not.toHaveBeenCalled();
  });

  it('refuses hidden Activity children even when the Timeline has no subitems', async () => {
    loadChildCount.mockResolvedValueOnce(1);
    const onDuplicate = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={onDuplicate}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Duplica' }));
    expect((await screen.findByRole('alert')).textContent).toContain(
      'contiene sotto-attività',
    );
    expect(loadChildCount).toHaveBeenCalledWith(ref);
    expect(onDuplicate).not.toHaveBeenCalled();
  });

  it('refuses a deceptively incomplete duplicate when an Activity contains children', async () => {
    const onDuplicate = vi.fn();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        subitemsCount={2}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={onDuplicate}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Duplica' }));
    expect((await screen.findByRole('alert')).textContent).toContain(
      'duplicazione fedele della struttura',
    );
    expect(onDuplicate).not.toHaveBeenCalled();
    expect(loadSettings).not.toHaveBeenCalled();
  });

  it('opens a new Advanced Create draft from persisted Activity settings', async () => {
    get.mockResolvedValue(profile);
    const onDuplicate = vi.fn<(seed: ActivityDuplicateSeed) => void>();
    render(
      <ActivityInspectorActions
        activityRef={ref}
        onEdit={() => undefined}
        onDeleted={() => undefined}
        onDuplicate={onDuplicate}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Duplica' }));
    await waitFor(() => expect(onDuplicate).toHaveBeenCalledOnce());
    expect(onDuplicate.mock.calls[0]?.[0].fields).toMatchObject({
      kind: 'activity',
      title: 'Prima',
      notes: 'Nota',
    });
    expect(loadSettings).toHaveBeenCalledWith(ref);
  });

  it('saves a planned Session name from the main button', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'planned-m3b',
          role: 'planned',
          name: 'Preparazione',
          order: 0,
          placementStateRef: 'placement-1',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    const name = await screen.findByRole('textbox', { name: 'Nome Sessione' });
    const sessions = document.querySelector(
      '.timeline-activity-editor__sessions',
    )!;
    const title = document.querySelector(
      '.timeline-activity-editor__title-row',
    )!;
    const schedule = document.querySelector(
      '[aria-label="Programmazione attuale"]',
    )!;
    expect(
      title.compareDocumentPosition(sessions) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      sessions.compareDocumentPosition(schedule) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(schedule.querySelector('[data-edit-planned-session]')).toBeNull();
    expect(
      sessions.querySelectorAll('[data-edit-planned-session]'),
    ).toHaveLength(1);
    expect(
      sessions.querySelector('.temporal-create-tree-time-editor'),
    ).toBeNull();
    expect(
      sessions.querySelector(
        'button[aria-controls="edit-session:planned-m3b:time"]',
      ),
    ).toBeNull();
    fireEvent.change(name, { target: { value: 'Preparazione approfondita' } });
    revisePlannedName.mockResolvedValueOnce('Preparazione approfondita');
    await submitEditor();
    await waitFor(() =>
      expect(revisePlannedName).toHaveBeenCalledWith(
        ref,
        'planned-m3b',
        'Preparazione',
        'Preparazione approfondita',
      ),
    );
    expect(saveCore).not.toHaveBeenCalled();
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it('renames an untimed named Session without changing its identity or Activity time', async () => {
    const settings = {
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'envelope-state',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T12:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'untimed',
          role: 'planned',
          name: 'Studio',
          order: 1,
          placementStateRef: null,
          temporalForm: null,
          start: null,
          end: null,
          zoneId: null,
        },
      ],
    };
    loadSettings.mockResolvedValueOnce(settings);
    previewReplan.mockResolvedValueOnce([]);
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const name = await screen.findByRole('textbox', { name: 'Nome Sessione' });
    expect(
      name
        .closest('[data-edit-planned-session]')
        ?.getAttribute('data-edit-planned-session'),
    ).toBe('untimed');
    expect(
      name
        .closest('[data-edit-planned-session]')
        ?.querySelector('button[aria-controls]'),
    ).toBeNull();
    fireEvent.change(name, { target: { value: 'Studio intenso' } });
    revisePlannedName.mockResolvedValueOnce('Studio intenso');
    await submitEditor();
    await waitFor(() =>
      expect(revisePlannedName).toHaveBeenCalledWith(
        ref,
        'untimed',
        'Studio',
        'Studio intenso',
      ),
    );
    expect(applyReplan).not.toHaveBeenCalled();
  });

  it('does not turn a nonlocal temporal form into a local Schedule during edit', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'absolute-schedule',
          role: 'interval',
          name: null,
          order: 0,
          placementStateRef: 'state-absolute',
          temporalForm: 'absolute_instant',
          start: '2026-10-09T09:00:00Z',
          end: '2026-10-09T10:00:00Z',
          zoneId: null,
        },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    expect(
      await screen.findByText(/DANTE non le converte automaticamente/),
    ).toBeTruthy();
    expect(
      screen.queryByRole('button', { name: 'Verifica spostamento' }),
    ).toBeNull();
    expect(screen.queryByRole('button', { name: 'Sessione' })).toBeNull();
    expect(applyReplan).not.toHaveBeenCalled();
  });

  it('saves the planned name and time in the same submission', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'envelope-replan',
          role: 'envelope',
          name: null,
          order: 0,
          placementStateRef: 'state-envelope',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T08:00:00',
          end: '2026-10-09T11:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'interval-replan',
          role: 'interval',
          name: null,
          order: 0,
          placementStateRef: 'state-interval',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T08:00:00',
          end: '2026-10-09T11:00:00',
          zoneId: 'Europe/Rome',
        },
        {
          scheduleRef: 'planned-replan',
          role: 'planned',
          name: 'Allenamento',
          order: 1,
          placementStateRef: 'state-3',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const name = await screen.findByRole('textbox', { name: 'Nome Sessione' });
    fireEvent.change(name, { target: { value: 'Allenamento lungo' } });
    fireEvent.click(
      screen.getAllByRole('button', { name: 'Inizio: diminuisci ora' })[0]!,
    );
    revisePlannedName.mockResolvedValueOnce('Allenamento lungo');
    await submitEditor();
    await waitFor(() => expect(applyReplan).toHaveBeenCalledOnce());
    await waitFor(() =>
      expect(revisePlannedName).toHaveBeenCalledWith(
        ref,
        'planned-replan',
        'Allenamento',
        'Allenamento lungo',
      ),
    );
    expect(previewReplan).not.toHaveBeenCalled();
  });

  it('discloses selected-only owner-domain editing even with no metadata change', async () => {
    loadRecurringContext.mockResolvedValueOnce({
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    });
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'planned-recurring',
          role: 'planned',
          name: 'Preparazione',
          order: 0,
          placementStateRef: 'placement-2',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(
      await screen.findByRole('textbox', { name: 'Nome Sessione' }),
      {
        target: { value: 'Ripasso' },
      },
    );
    expect(
      screen.queryByRole('group', { name: 'Ambito della modifica' }),
    ).toBeNull();
    expect(screen.queryByText('Questa e le successive')).toBeNull();
    expect(
      screen.getByRole('button', { name: 'Salva modifiche' }),
    ).toHaveProperty('disabled', false);
    expect(saveRecurringProfile).not.toHaveBeenCalled();
  });

  it('never offers a following-series Life Area edit without a source-policy capability', async () => {
    loadRecurringContext.mockResolvedValueOnce({
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    });
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      lifeAreaRef: 'area-1',
    });
    loadLifeAreaChoice.mockResolvedValueOnce({
      currentRef: 'area-1',
      currentRevision: 2,
      options: [{ ref: 'area-1', name: 'Lavoro' }],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Rimuovi area' }),
    );
    expect(
      screen.queryByRole('group', { name: 'Ambito della modifica' }),
    ).toBeNull();
    expect(screen.queryByText('Questa e le successive')).toBeNull();
    expect(assignLifeArea).not.toHaveBeenCalled();
    expect(saveRecurringProfile).not.toHaveBeenCalled();
  });

  it('refuses a mixed series title and Life Area save before any instance write', async () => {
    const context = {
      occurrenceRef: '0199a222-2222-7222-8222-222222222222',
      sourceRef: '0199a444-4444-7444-8444-444444444444',
      editRevision: 3,
      recurrenceStateRef: null,
    };
    loadRecurringContext.mockResolvedValueOnce(context);
    loadRecurringPreview.mockResolvedValueOnce({
      fingerprint: 'a'.repeat(32),
      selectedProtection: null,
      targetOccurrenceRefs: [context.occurrenceRef],
      protectedOccurrences: [],
    });
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      lifeAreaRef: 'area-1',
    });
    loadLifeAreaChoice.mockResolvedValueOnce({
      currentRef: 'area-1',
      currentRevision: 2,
      options: [{ ref: 'area-1', name: 'Lavoro' }],
    });
    render(
      <ActivityEditPanel
        profile={profile}
        initialScope="this_and_following"
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(await screen.findByRole('textbox', { name: 'Titolo' }), {
      target: { value: 'Nuovo titolo' },
    });
    fireEvent.click(
      await screen.findByRole('button', { name: 'Rimuovi area' }),
    );
    await submitEditor();
    expect((await screen.findByRole('alert')).textContent).toContain(
      'non è ancora disponibile',
    );
    expect(assignLifeArea).not.toHaveBeenCalled();
    expect(saveRecurringProfile).not.toHaveBeenCalled();
  });

  it('unassigns an existing Life Area using an explicit null target', async () => {
    const catalog = {
      currentRef: 'area-1',
      currentRevision: 4,
      options: [{ ref: 'area-1', name: 'Personale' }],
    };
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      lifeAreaRef: 'area-1',
    });
    loadLifeAreaChoice.mockResolvedValueOnce(catalog);
    assignLifeArea.mockResolvedValueOnce({
      ...catalog,
      currentRef: null,
      currentRevision: 5,
    });
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    await screen.findByRole('textbox', { name: 'Area assegnata' });
    fireEvent.click(screen.getByRole('button', { name: 'Rimuovi area' }));
    await submitEditor();
    await waitFor(() =>
      expect(assignLifeArea).toHaveBeenCalledWith(
        ref,
        catalog,
        null,
        expect.any(String),
      ),
    );
  });

  it('creates and assigns a new Life Area while saving the Activity', async () => {
    const catalog = { currentRef: null, currentRevision: 0, options: [] };
    loadLifeAreaChoice.mockResolvedValueOnce(catalog);
    createLifeArea.mockResolvedValueOnce({
      ref: 'area-new',
      name: 'Studio',
      revision: 1,
      iconCode: null,
      colorCode: null,
    });
    setLifeAreaAppearance.mockResolvedValueOnce({
      ref: 'area-new',
      name: 'Studio',
      revision: 2,
      colorCode: '#EA5C12',
      iconCode: null,
    });
    assignLifeArea.mockResolvedValueOnce({
      currentRef: 'area-new',
      currentRevision: 1,
      options: [
        {
          ref: 'area-new',
          name: 'Studio',
          revision: 2,
          iconCode: null,
          colorCode: '#EA5C12',
        },
      ],
    });
    const onSaved = vi.fn();
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={onSaved}
        onCancel={() => undefined}
      />,
    );
    fireEvent.change(
      await screen.findByRole('textbox', { name: 'Area assegnata' }),
      { target: { value: 'Studio' } },
    );
    expect(screen.getByText(/La nuova area verrà creata/)).toBeTruthy();
    await submitEditor();
    await waitFor(() =>
      expect(createLifeArea).toHaveBeenCalledWith('Studio', expect.any(String)),
    );
    expect(setLifeAreaAppearance).toHaveBeenCalledWith(
      containing({ ref: 'area-new', revision: 1 }),
      '#EA5C12',
      expect.any(String),
    );
    expect(assignLifeArea).toHaveBeenCalledWith(
      ref,
      containing({
        currentRevision: 0,
        options: [
          containing({
            ref: 'area-new',
            revision: 2,
            colorCode: '#EA5C12',
          }),
        ],
      }),
      'area-new',
      expect.any(String),
    );
    expect(applyAtomicEdit).toHaveBeenCalledTimes(1);
    expect(applyAtomicEdit).toHaveBeenCalledWith(
      profile,
      currentSettings,
      containing({
        lifeArea: containing({
          expectedAssignmentRevision: 0,
          assign: true,
          newArea: { name: 'Studio', colorCode: '#EA5C12' },
        }),
      }),
      expect.any(String),
    );
    expect(onSaved).toHaveBeenCalledWith(profile);
  });

  it('changes the persisted Life Area color without rewriting its assignment', async () => {
    const area = {
      ref: '0199a8c0-6e71-7bc0-8ad0-a2f403f5617d',
      name: 'Lavoro',
      revision: 1,
      iconCode: null,
      colorCode: null,
    };
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      lifeAreaRef: area.ref,
    });
    loadLifeAreaChoice.mockResolvedValueOnce({
      currentRef: area.ref,
      currentRevision: 1,
      options: [area],
    });
    setLifeAreaAppearance.mockResolvedValueOnce({
      ...area,
      revision: 2,
      colorCode: '#33B679',
    });
    const onSaved = vi.fn();
    // The edit mock acknowledges the command without reloading the catalog.
    // Both mounted readers should see that color only after acceptance.
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((url) =>
        Promise.resolve(
          Response.json(
            url === '/api/v1/temporal/life-areas'
              ? [
                  {
                    life_area_ref: area.ref,
                    name: area.name,
                    revision: area.revision,
                    sort_order: 0,
                    archived: false,
                    hidden: false,
                    icon_code: null,
                    color_code: area.colorCode,
                  },
                ]
              : [],
          ),
        ),
      ),
    );
    function AreaColor() {
      const { snapshot } = useTimelineOrganization(true);
      return (
        <output>
          {snapshot && (snapshot.areas[0]?.colorCode ?? 'No area color')}
        </output>
      );
    }
    render(
      <TimelineOrganizationProvider>
        <AreaColor />
        <AreaColor />
        <ActivityEditPanel
          profile={profile}
          closeRequestRef={createRef()}
          onSaved={onSaved}
          onCancel={() => undefined}
        />
      </TimelineOrganizationProvider>,
    );
    fireEvent.click(
      await screen.findByRole('button', { name: 'Colore dell’area' }),
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Verde menta' }));
    expect(await screen.findAllByText('No area color')).toHaveLength(2);
    await submitEditor();
    await waitFor(() =>
      expect(setLifeAreaAppearance).toHaveBeenCalledWith(
        area,
        '#33B679',
        expect.any(String),
      ),
    );
    expect(await screen.findAllByText('#33B679')).toHaveLength(2);
    expect(assignLifeArea).not.toHaveBeenCalled();
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(profile));
  });

  it('renames an existing planned Session without rescheduling it', async () => {
    loadSettings.mockResolvedValueOnce({
      ...currentSettings,
      schedules: [
        {
          scheduleRef: 'planned',
          role: 'planned',
          name: 'Lettura',
          order: 1,
          placementStateRef: 'state-planned',
          temporalForm: 'named_zone_local',
          start: '2026-10-09T09:00:00',
          end: '2026-10-09T10:00:00',
          zoneId: 'Europe/Rome',
        },
      ],
    });
    revisePlannedName.mockResolvedValueOnce('Ripasso');
    render(
      <ActivityEditPanel
        profile={profile}
        closeRequestRef={createRef()}
        onSaved={() => undefined}
        onCancel={() => undefined}
      />,
    );
    const field = await screen.findByRole('textbox', { name: 'Nome Sessione' });
    fireEvent.change(field, { target: { value: 'Ripasso' } });
    await submitEditor();
    await waitFor(() =>
      expect(revisePlannedName).toHaveBeenCalledWith(
        ref,
        'planned',
        'Lettura',
        'Ripasso',
      ),
    );
    expect(applyReplan).not.toHaveBeenCalled();
  });
  it.each([null, 'named'])(
    'treats a non-performed outcome as a saved record in Edit, target=%s',
    async (target) => {
      const settings = {
        ...currentSettings,
        notPerformed: [target],
        schedules: [
          {
            scheduleRef: 'envelope',
            role: 'envelope',
            order: 0,
            name: null,
            placementStateRef: 'state',
            temporalForm: 'named_zone_local',
            start: '2026-10-09T09:00:00',
            end: '2026-10-09T10:00:00',
            zoneId: 'Europe/Rome',
          },
          {
            scheduleRef: 'named',
            role: 'planned',
            order: 1,
            name: 'Focus',
            placementStateRef: null,
            temporalForm: null,
            start: null,
            end: null,
            zoneId: null,
          },
        ],
      };
      loadSettings.mockResolvedValueOnce(settings);
      listActivitySessions.mockResolvedValueOnce([]);
      render(
        <ActivityEditPanel
          profile={profile}
          closeRequestRef={createRef()}
          onSaved={vi.fn()}
          onCancel={vi.fn()}
        />,
      );
      await screen.findByText('Non svolta');
      expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
        'disabled',
        true,
      );
      expect(screen.getByRole('button', { name: 'Orario' })).toHaveProperty(
        'disabled',
        target === null,
      );
      fireEvent.click(
        screen.getByRole('button', { name: /^Elimina registrazione$/ }),
      );
      const dialog = await screen.findByRole('alertdialog', {
        name: 'Eliminare la registrazione?',
      });
      expect(within(dialog).getByText(/Non svolta sarà riaperta/)).toBeTruthy();
      fireEvent.click(
        within(dialog).getByRole('button', { name: 'Sì, elimina' }),
      );
      expect(reopenSessionOutcome).not.toHaveBeenCalled();
      expect(applyAtomicEdit).not.toHaveBeenCalled();
      fireEvent.click(screen.getByRole('button', { name: 'Salva modifiche' }));
      await waitFor(() =>
        expect(applyAtomicEdit).toHaveBeenCalledWith(
          profile,
          expect.anything(),
          expect.objectContaining({
            sessionDeletions: {
              expectedFingerprint: 'a'.repeat(64),
              sessionRefs: [],
              notPerformed: [target],
            },
          }),
          expect.any(String),
        ),
      );
      await waitFor(() => expect(screen.queryByText('Non svolta')).toBeNull());
      expect(screen.getByRole('checkbox', { name: 'Sessione' })).toHaveProperty(
        'disabled',
        false,
      );
    },
  );
});
