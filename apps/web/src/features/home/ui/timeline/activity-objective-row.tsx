import {
  timeUnit,
  formatSeconds,
  type SessionOption,
} from '../../../temporal/objective-measure';
import type {
  ObjectiveRecordingEdit,
  ObjectiveComparator,
  ObjectiveKind,
  ObjectiveSeriesEditState,
  ObjectiveView,
} from '../../../temporal/remote-reality-objective-data-source';
import { TemporalObjectiveEditorRow } from '../../../temporal-create/ui/temporal-objective-editor-row';
import {
  objectiveFieldIssues,
  type ObjectiveFieldIssue,
} from '../../../temporal-create/model/temporal-objective-validation';

export type ActivityObjectiveDraft = Readonly<{
  id: string;
  objectiveRef: string | null;
  operationId: string;
  revisionBasis: number | null;
  label: string;
  resultKind: ObjectiveKind;
  comparatorCode: ObjectiveComparator | null;
  targetValue: string;
  targetMin: string;
  targetMax: string;
  unitCode: string;
  presentationOrder: number;
  scope: 'only_this' | 'this_and_following';
  seriesState: ObjectiveSeriesEditState | null;
  original: ObjectiveView | null;
  recording?: ObjectiveRecordingEdit | undefined;
  verificationMode?: 'none' | 'review_on_end' | undefined;
}>;

export function existingObjectiveDraft(
  view: ObjectiveView,
): ActivityObjectiveDraft {
  return {
    id: view.objectiveRef,
    objectiveRef: view.objectiveRef,
    operationId: crypto.randomUUID(),
    revisionBasis: null,
    label: view.label,
    resultKind: view.resultKind,
    comparatorCode: view.comparatorCode,
    targetValue: view.targetValue?.toString() ?? '',
    targetMin: view.targetMin?.toString() ?? '',
    targetMax: view.targetMax?.toString() ?? '',
    unitCode: view.unitCode ?? '',
    presentationOrder: view.presentationOrder,
    scope: 'only_this',
    seriesState: null,
    original: view,
    verificationMode: view.verificationMode ?? 'none',
  };
}

export function newObjectiveDraft(order: number): ActivityObjectiveDraft {
  return {
    id: crypto.randomUUID(),
    objectiveRef: null,
    operationId: crypto.randomUUID(),
    revisionBasis: null,
    label: '',
    resultKind: 'boolean',
    comparatorCode: null,
    targetValue: '',
    targetMin: '',
    targetMax: '',
    unitCode: '',
    presentationOrder: order,
    scope: 'only_this',
    seriesState: null,
    original: null,
    verificationMode: 'none',
  };
}

export function objectiveData(draft: ActivityObjectiveDraft) {
  const numeric = (value: string) =>
    value.trim() && Number.isFinite(Number(value)) ? Number(value) : null;
  const kind = draft.resultKind;
  return {
    label: draft.label.trim(),
    resultKind: kind,
    comparatorCode:
      kind === 'quantity'
        ? (draft.comparatorCode ?? 'gte')
        : kind === 'range'
          ? ('between' as const)
          : null,
    targetValue: kind === 'quantity' ? numeric(draft.targetValue) : null,
    targetMin: kind === 'range' ? numeric(draft.targetMin) : null,
    targetMax: kind === 'range' ? numeric(draft.targetMax) : null,
    unitCode: ['quantity', 'range'].includes(kind)
      ? draft.unitCode.trim() || null
      : null,
    presentationOrder: draft.presentationOrder,
    verificationMode: draft.verificationMode ?? 'none',
  };
}

export function stagedRecordings(rows: readonly ActivityObjectiveDraft[]) {
  const recordings = rows.flatMap((row) =>
    row.recording ? [row.recording] : [],
  );
  return recordings.length ? { recordings } : {};
}

export function stageRecording(
  rows: ActivityObjectiveDraft[],
  recording: ObjectiveRecordingEdit,
) {
  return rows.map((row) =>
    row.objectiveRef === recording.objectiveRef ? { ...row, recording } : row,
  );
}

export function objectiveChanged(draft: ActivityObjectiveDraft): boolean {
  if (!draft.original) return true;
  const definition = objectiveData(draft);
  const original = draft.original;
  return (
    definition.label !== original.label ||
    definition.resultKind !== original.resultKind ||
    definition.comparatorCode !== original.comparatorCode ||
    definition.targetValue !== original.targetValue ||
    definition.targetMin !== original.targetMin ||
    definition.targetMax !== original.targetMax ||
    definition.unitCode !== original.unitCode ||
    definition.presentationOrder !== original.presentationOrder ||
    definition.verificationMode !== (original.verificationMode ?? 'none')
  );
}

export function objectiveDraftError(
  draft: ActivityObjectiveDraft,
): string | null {
  const issue = editableObjectiveFieldIssues(draft)[0];
  return issue ? (issue.message ?? 'Completa il campo evidenziato.') : null;
}

/** Accepted legacy definitions remain readable and do not block unrelated edits. */
export function editableObjectiveFieldIssues(
  draft: ActivityObjectiveDraft,
): readonly ObjectiveFieldIssue[] {
  return draft.original && !objectiveChanged(draft)
    ? []
    : objectiveFieldIssues(draft);
}

export function recordedObjectiveSummary(objective: ObjectiveView): Readonly<{
  criterion: string;
  result: string;
}> {
  const unit = timeUnit(objective.unitCode)
    ? ''
    : objective.unitCode
      ? ' ' + objective.unitCode
      : '';
  const number = (value: number | null) =>
    value === null
      ? '—'
      : timeUnit(objective.unitCode)
        ? formatSeconds(value)
        : new Intl.NumberFormat('it-IT').format(value);
  if (objective.resultKind === 'boolean') {
    return {
      criterion: 'Risultato atteso: Sì / No',
      result:
        objective.observedBoolean === null
          ? '—'
          : objective.observedBoolean
            ? 'Sì'
            : 'No',
    };
  }
  if (objective.resultKind === 'qualitative') {
    return {
      criterion: 'Risultato atteso: qualitativo',
      result: objective.qualitativeCode ?? '—',
    };
  }
  if (objective.resultKind === 'range') {
    return {
      criterion:
        'Intervallo: ' +
        number(objective.targetMin) +
        ' – ' +
        number(objective.targetMax) +
        unit,
      result: number(objective.observedNumeric) + unit,
    };
  }
  const comparator = {
    eq: '=',
    gte: '≥',
    lte: '≤',
    between: 'tra',
  }[objective.comparatorCode ?? 'eq'];
  return {
    criterion:
      'Obiettivo: ' + comparator + ' ' + number(objective.targetValue) + unit,
    result: number(objective.observedNumeric) + unit,
  };
}

export function ActivityObjectiveRow({
  sessions = [],
  row,
  index,
  total,
  disabled,
  onInspect,
  onChange,
  onRemove,
  onMove,
  onDeleteRecorded,
  onCorrectRecorded,
  issue,
  issues,
}: Readonly<{
  sessions?: readonly SessionOption[];
  row: ActivityObjectiveDraft;
  index: number;
  total: number;
  disabled: boolean;
  onInspect?: () => void;
  onChange: (patch: Partial<ActivityObjectiveDraft>) => void;
  onRemove: () => void;
  onMove: (direction: -1 | 1) => void;
  onDeleteRecorded?: () => void;
  onCorrectRecorded?: () => void;
  issue?: ObjectiveFieldIssue | null;
  issues?: readonly ObjectiveFieldIssue[] | undefined;
}>) {
  if (row.original?.observationRef) {
    const summary = recordedObjectiveSummary(
      row.recording?.type === 'correct'
        ? { ...row.original, ...row.recording.change }
        : row.original,
    );
    return (
      <div
        className="timeline-activity-editor__record"
        data-objective-recorded={row.original.objectiveRef}
        role="group"
        aria-label={'Obiettivo registrato ' + row.original.label}
      >
        <div className="timeline-activity-editor__record-content">
          <strong>{row.original.label}</strong>
          <span className="timeline-activity-editor__record-state">
            {row.recording?.type === 'delete'
              ? 'Eliminazione da salvare'
              : row.recording
                ? 'Rettifica da salvare'
                : 'Registrato'}
          </span>
          <span>{summary.criterion}</span>
          <span>Risultato: {summary.result}</span>
        </div>
        <div className="timeline-activity-editor__record-actions">
          {row.recording ? (
            <button
              type="button"
              disabled={disabled}
              onClick={() => onChange({ recording: undefined })}
            >
              Ripristina
            </button>
          ) : (
            <>
              {onCorrectRecorded ? (
                <button
                  type="button"
                  disabled={disabled || !row.original.evaluationStateRef}
                  onClick={onCorrectRecorded}
                >
                  Correggi risultato
                </button>
              ) : null}
              <button
                type="button"
                className="timeline-activity-editor__delete-trigger"
                disabled={
                  disabled ||
                  !onDeleteRecorded ||
                  !row.original.evaluationStateRef
                }
                onClick={onDeleteRecorded}
              >
                Elimina registrazione
              </button>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <TemporalObjectiveEditorRow
      sessions={sessions}
      objective={row}
      index={index}
      total={total}
      variant="edit"
      italian
      disabled={disabled}
      issue={issue}
      issues={issues}
      {...(onInspect ? { onInspect } : {})}
      update={(_id, patch) => onChange(patch)}
      changeKind={(_id, kind) =>
        onChange({
          resultKind: kind,
          comparatorCode:
            kind === 'quantity' ? 'gte' : kind === 'range' ? 'between' : null,
          targetValue: '',
          targetMin: '',
          targetMax: '',
          unitCode: '',
        })
      }
      move={(_index, direction) => onMove(direction)}
      remove={onRemove}
      extras={
        <>
          {row.seriesState ? (
            <fieldset>
              <legend>Ambito modifica obiettivo</legend>
              <label>
                <input
                  type="radio"
                  name={'objective-scope-' + row.id}
                  checked={row.scope === 'only_this'}
                  onChange={() => onChange({ scope: 'only_this' })}
                  disabled={disabled}
                />
                Solo questa
              </label>
              <label>
                <input
                  type="radio"
                  name={'objective-scope-' + row.id}
                  checked={row.scope === 'this_and_following'}
                  onChange={() => onChange({ scope: 'this_and_following' })}
                  disabled={disabled}
                />
                Questa e le prossime
              </label>
            </fieldset>
          ) : null}
        </>
      }
    />
  );
}
