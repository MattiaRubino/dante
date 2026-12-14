import { useState, type Dispatch, type SetStateAction } from 'react';
import { ObjectiveDurationInput } from '../../../temporal/objective-duration-input';
import { durationUnit } from '../../../temporal/objective-measure';
import { ObjectiveRecordingDeleteDialog } from '../../../temporal/objective-recording-delete-dialog';
import type {
  ObjectiveAssessment,
  ObjectiveView,
} from '../../../temporal/remote-reality-objective-data-source';
import {
  stageRecording,
  type ActivityObjectiveDraft,
} from './activity-objective-row';

/** Edit owns the write. Only keep the proposed recording on its original row. */
export function useObjectiveRecordingEdit(
  setObjectiveRows: Dispatch<SetStateAction<ActivityObjectiveDraft[]>>,
  setObjectiveError: (message: string) => void,
  busy: boolean,
) {
  const [deletingObjective, setDeletingObjective] =
    useState<ObjectiveView | null>(null);
  const [correctingObjective, setCorrectingObjective] =
    useState<ObjectiveView | null>(null);
  const [correctedValue, setCorrectedValue] = useState('');
  const [correctedBoolean, setCorrectedBoolean] = useState('true');
  const [correctedAssessment, setCorrectedAssessment] =
    useState<ObjectiveAssessment>('unknown');
  const startResultCorrection = (objective: ObjectiveView) => {
    if (!objective.observationRef || !objective.evaluationStateRef) {
      setObjectiveError(
        'Rettifica non disponibile senza una valutazione corrente.',
      );
      return;
    }
    setCorrectingObjective(objective);
    setCorrectedValue(
      objective.resultKind === 'qualitative'
        ? (objective.qualitativeCode ?? '')
        : (objective.observedNumeric?.toString() ?? ''),
    );
    setCorrectedBoolean(objective.observedBoolean === false ? 'false' : 'true');
    setCorrectedAssessment(objective.assessmentCode ?? 'unknown');
    setObjectiveError('');
  };

  const applyResultCorrection = () => {
    if (!correctingObjective || busy) return;
    const objective = correctingObjective;
    if (!objective.evaluationStateRef) {
      setObjectiveError(
        'Manca la valutazione corrente: aggiorna la scheda prima di rettificare.',
      );
      return;
    }
    const numeric =
      objective.resultKind === 'quantity' || objective.resultKind === 'range'
        ? Number(correctedValue)
        : null;
    if (
      (numeric !== null &&
        (!correctedValue.trim() || !Number.isFinite(numeric))) ||
      (objective.resultKind === 'qualitative' && !correctedValue.trim())
    ) {
      setObjectiveError('Inserisci il risultato corretto.');
      return;
    }
    setObjectiveError('');
    const change = {
      operationId: crypto.randomUUID(),
      expectedEvaluationStateRef: objective.evaluationStateRef,
      observedBoolean:
        objective.resultKind === 'boolean' ? correctedBoolean === 'true' : null,
      observedNumeric: numeric,
      qualitativeCode:
        objective.resultKind === 'qualitative' ? correctedValue.trim() : null,
      assessmentCode:
        objective.resultKind === 'qualitative' ? correctedAssessment : null,
    };
    setObjectiveRows((rows) =>
      stageRecording(rows, {
        type: 'correct',
        objectiveRef: objective.objectiveRef,
        change,
      }),
    );
    setCorrectingObjective(null);
  };

  const requestRecordedObjectiveDeletion = (objective: ObjectiveView) => {
    if (!objective.observationRef || !objective.evaluationStateRef) return;
    setObjectiveError('');
    setDeletingObjective(objective);
  };

  const confirmRecordedObjectiveDeletion = () => {
    if (!deletingObjective?.evaluationStateRef) return;
    const { objectiveRef, evaluationStateRef } = deletingObjective;
    setObjectiveRows((rows) =>
      stageRecording(rows, {
        type: 'delete',
        objectiveRef,
        expectedEvaluationStateRef: evaluationStateRef,
      }),
    );
    if (correctingObjective?.objectiveRef === objectiveRef)
      setCorrectingObjective(null);
    setDeletingObjective(null);
  };

  return {
    isDeleting: !!deletingObjective,
    isCorrecting: !!correctingObjective,
    reset: () => {
      setCorrectingObjective(null);
      setDeletingObjective(null);
    },
    startResultCorrection,
    requestRecordedObjectiveDeletion,
    correction: correctingObjective ? (
      <fieldset disabled={busy}>
        <legend>Rettifica risultato — {correctingObjective.label}</legend>
        {correctingObjective.resultKind === 'boolean' ? (
          <label>
            Risultato corretto
            <select
              value={correctedBoolean}
              onChange={(event) => {
                setCorrectedBoolean(event.target.value);
              }}
            >
              <option value="true">Sì</option>
              <option value="false">No</option>
            </select>
          </label>
        ) : correctingObjective.unitCode === durationUnit ? (
          <div>
            Risultato corretto
            <ObjectiveDurationInput
              aria-label="Risultato corretto"
              value={correctedValue}
              onValue={(value) => {
                setCorrectedValue(value);
              }}
            />
          </div>
        ) : (
          <label>
            Risultato corretto
            <input
              type={
                correctingObjective.resultKind === 'qualitative'
                  ? 'text'
                  : 'number'
              }
              step="any"
              value={correctedValue}
              onChange={(event) => {
                setCorrectedValue(event.target.value);
              }}
            />
          </label>
        )}
        {correctingObjective.resultKind === 'qualitative' ? (
          <label>
            Valutazione corretta
            <select
              value={correctedAssessment}
              onChange={(event) => {
                setCorrectedAssessment(
                  event.target.value as ObjectiveAssessment,
                );
              }}
            >
              <option value="satisfied">Raggiunto</option>
              <option value="partial">Parziale</option>
              <option value="not_satisfied">Non raggiunto</option>
              <option value="unknown">Sconosciuto</option>
              <option value="indeterminate">Indeterminato</option>
            </select>
          </label>
        ) : null}
        <button type="button" onClick={applyResultCorrection}>
          Applica rettifica
        </button>
        <button
          type="button"
          onClick={() => {
            setCorrectingObjective(null);
          }}
        >
          Annulla rettifica
        </button>
        <p>
          La rettifica sarà applicata con «Salva modifiche». La cronologia
          precedente resterà disponibile.
        </p>
      </fieldset>
    ) : null,
    confirmation: deletingObjective ? (
      <ObjectiveRecordingDeleteDialog
        objectiveLabel={deletingObjective.label}
        staged
        busy={busy}
        onConfirm={confirmRecordedObjectiveDeletion}
        onCancel={() => setDeletingObjective(null)}
      />
    ) : null,
  };
}
