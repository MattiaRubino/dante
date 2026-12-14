import { ObjectiveDurationInput } from './objective-duration-input';
import {
  timeUnit,
  sessionMeasure,
  formatSeconds,
  durationUnit,
} from './objective-measure';
import { SessionObjective, useSessionFacts } from './session-objective';
import { ObjectiveRecordingDeleteDialog } from './objective-recording-delete-dialog';
import {
  type FocusEvent,
  useCallback,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
} from 'react';

import {
  createRemoteRealityObjectiveDataSource,
  type ObjectiveAssessment,
  type ObjectiveInputDraftView,
  type ObjectiveInputPayload,
  type ObjectiveView,
  type RealitySubjectKind,
} from './remote-reality-objective-data-source';
import {
  subscribeTemporalTimelineInvalidation,
  invalidateTemporalTimelineRead,
} from './timeline-invalidation';

import './objective-controls.css';

const newOperation = () => crypto.randomUUID();

function assessmentLabel(value: ObjectiveAssessment | null): string {
  switch (value) {
    case 'satisfied':
      return 'Raggiunto';
    case 'partial':
      return 'Parziale';
    case 'not_satisfied':
      return 'Non raggiunto';
    case 'indeterminate':
      return 'Non valutabile';
    case 'unknown':
      return 'Sconosciuto';
    default:
      return 'Non registrato';
  }
}

function targetLabel(objective: ObjectiveView): string {
  const measure = sessionMeasure(objective.unitCode);
  const label = (n: number | null) =>
    n === null
      ? ''
      : timeUnit(objective.unitCode)
        ? formatSeconds(n)
        : String(n);
  const unit =
    measure || timeUnit(objective.unitCode)
      ? ''
      : objective.unitCode
        ? ` ${objective.unitCode}`
        : '';
  if (objective.resultKind === 'quantity') {
    const comparator =
      objective.comparatorCode === 'gte'
        ? '≥'
        : objective.comparatorCode === 'lte'
          ? '≤'
          : '=';
    return `${comparator} ${label(objective.targetValue)}${unit}`;
  }
  if (objective.resultKind === 'range') {
    return `${label(objective.targetMin)}–${label(objective.targetMax)}${unit}`;
  }
  return objective.resultKind === 'boolean' ? 'Sì / No' : 'Valutazione';
}

function fromDraft(
  objective: ObjectiveView,
  input?: ObjectiveInputDraftView,
): string {
  if (!input) return '';
  if (objective.resultKind === 'boolean') {
    return input.payload.observed_boolean === true
      ? 'true'
      : input.payload.observed_boolean === false
        ? 'false'
        : '';
  }
  if (objective.resultKind === 'qualitative')
    return input.payload.qualitative_code ?? '';
  return input.payload.observed_numeric == null
    ? ''
    : String(input.payload.observed_numeric);
}

function payloadFrom(
  objective: ObjectiveView,
  value: string,
): ObjectiveInputPayload | null {
  if (objective.resultKind === 'boolean') {
    return value === 'true' || value === 'false'
      ? { observed_boolean: value === 'true' }
      : null;
  }
  if (objective.resultKind === 'qualitative') {
    if (
      !['satisfied', 'partial', 'not_satisfied', 'indeterminate'].includes(
        value,
      )
    )
      return null;
    return {
      qualitative_code: value,
      assessment_code: value as ObjectiveAssessment,
    };
  }
  const n = Number(value);
  return value.trim() && Number.isFinite(n) ? { observed_numeric: n } : null;
}

function ObjectiveInputRow({
  objective,
  initialDraft,
  source,
  onConfirmed,
  validateOnConfirm,
}: Readonly<{
  objective: ObjectiveView;
  initialDraft: ObjectiveInputDraftView | undefined;
  source: ReturnType<typeof createRemoteRealityObjectiveDataSource>;
  onConfirmed: () => void;
  validateOnConfirm: boolean;
}>) {
  const [correcting, setCorrecting] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const starts = Date.parse(objective.inputOpensAt ?? '');
  const [now, setNow] = useState(Date.now);
  const future = starts > now;
  useEffect(() => {
    if (!future) return;
    const timer = setTimeout(
      () => setNow(Date.now()),
      Math.min(2147483647, Math.max(1, starts - Date.now())),
    );
    return () => clearTimeout(timer);
  }, [future, starts, now]);
  const [draft, setDraft] = useState(initialDraft);
  const [entry, setEntry] = useState(() => fromDraft(objective, initialDraft));
  const [busy, setBusy] = useState<'saving' | 'confirming' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [invalidAttempts, setInvalidAttempts] = useState(0);
  const inputErrorId = useId();
  const lock = useRef(false);
  const recorded =
    objective.observationRef !== null || draft?.confirmedAt != null;
  const confirmed = recorded && !correcting;
  const validPayload = useMemo(
    () => payloadFrom(objective, entry),
    [objective, entry],
  );
  const invalid =
    validateOnConfirm && invalidAttempts > 0 && validPayload === null;
  const shake = invalid ? (invalidAttempts % 2 ? 'odd' : 'even') : undefined;
  const invalidMessage =
    objective.resultKind === 'boolean' || objective.resultKind === 'qualitative'
      ? 'Seleziona un risultato.'
      : objective.unitCode === durationUnit
        ? 'Inserisci la durata in ore, minuti e secondi (hh:mm:ss).'
        : 'Inserisci un valore numerico valido.';
  const savedEntry = fromDraft(objective, draft);
  const dirty = !recorded && !future && !!validPayload && entry !== savedEntry;

  const persist = useCallback(
    async (payload: ObjectiveInputPayload) => {
      lock.current = true;
      setBusy('saving');
      setError(null);
      try {
        const next = await source.stageObjectiveInput(
          objective.objectiveRef,
          payload,
          draft?.revision ?? null,
          newOperation(),
        );
        setDraft(next);
        return next;
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : 'Bozza non salvata.');
        throw cause;
      } finally {
        lock.current = false;
        setBusy(null);
      }
    },
    [draft, objective.objectiveRef, source],
  );

  useEffect(() => {
    if (confirmed || !dirty || !validPayload || busy !== null) return;
    const timer = window.setTimeout(() => {
      if (lock.current) return;
      void persist(validPayload).catch(() => undefined);
    }, 650);
    return () => window.clearTimeout(timer);
  }, [dirty, validPayload, confirmed, busy, persist]);

  const saveOnBlur = (
    event: FocusEvent<HTMLInputElement | HTMLSelectElement | HTMLDivElement>,
  ) => {
    const nextFocus = event.relatedTarget as HTMLElement | null;
    if (
      nextFocus?.getAttribute('data-confirm-objective') ===
      objective.objectiveRef
    )
      return;
    if (validPayload && dirty && !lock.current) {
      void persist(validPayload).catch(() => undefined);
    }
  };

  const confirm = async () => {
    if (lock.current || future || confirmed || busy !== null) return;
    if (!validPayload) {
      if (validateOnConfirm) setInvalidAttempts((attempt) => attempt + 1);
      return;
    }
    setError(null);
    try {
      if (correcting && objective.evaluationStateRef) {
        lock.current = true;
        setBusy('confirming');
        await source.correctResult(objective.objectiveRef, {
          operationId: newOperation(),
          expectedEvaluationStateRef: objective.evaluationStateRef,
          observedBoolean: validPayload.observed_boolean ?? null,
          observedNumeric: validPayload.observed_numeric ?? null,
          assessmentCode: validPayload.assessment_code ?? null,
          qualitativeCode: validPayload.qualitative_code ?? null,
        });
        setCorrecting(false);
        onConfirmed();
        return;
      }
      const saved = dirty || !draft ? await persist(validPayload) : draft;
      lock.current = true;
      setBusy('confirming');
      await source.confirmObjectiveInput(
        objective.objectiveRef,
        saved.revision,
        newOperation(),
      );
      onConfirmed();
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : 'Conferma non riuscita.',
      );
    } finally {
      lock.current = false;
      setBusy(null);
    }
  };

  return (
    <div
      className="timeline-objective-controls__item"
      data-objective-ref={objective.objectiveRef}
      data-objective-invalid={invalid || undefined}
    >
      <div className="timeline-objective-controls__summary">
        <span
          className="timeline-objective-controls__name"
          title={objective.label}
        >
          {objective.label}
        </span>
        {objective.assessmentCode !== null ? (
          <em>{assessmentLabel(objective.assessmentCode)}</em>
        ) : null}
      </div>
      <div className="timeline-objective-controls__body">
        <div className="timeline-objective-controls__details">
          {objective.resultKind === 'quantity' ||
          objective.resultKind === 'range' ? (
            <small title={targetLabel(objective)}>
              Obiettivo {targetLabel(objective)}
            </small>
          ) : null}
          {confirmed ? (
            <small className="timeline-objective-controls__observation">
              Valore confermato ·{' '}
              {objective.observedNumeric !== null
                ? objective.unitCode === durationUnit
                  ? formatSeconds(objective.observedNumeric)
                  : `${objective.observedNumeric}${objective.unitCode ? ` ${objective.unitCode}` : ''}`
                : objective.observedBoolean !== null
                  ? objective.observedBoolean
                    ? 'Sì'
                    : 'No'
                  : objective.qualitativeCode
                    ? assessmentLabel(objective.assessmentCode)
                    : 'Registrato'}
            </small>
          ) : future ? (
            <small>Compilabile dall’inizio programmato.</small>
          ) : (
            <div className="timeline-objective-controls__value">
              {objective.resultKind === 'boolean' ? (
                <select
                  aria-label={`Valore per ${objective.label}`}
                  value={entry}
                  disabled={busy !== null}
                  aria-invalid={invalid || undefined}
                  aria-describedby={invalid ? inputErrorId : undefined}
                  data-invalid-shake={shake}
                  onBlur={saveOnBlur}
                  onChange={(event) => {
                    setInvalidAttempts(0);
                    setEntry(event.target.value);
                  }}
                >
                  <option value="">Scegli…</option>
                  <option value="true">Sì</option>
                  <option value="false">No</option>
                </select>
              ) : objective.resultKind === 'qualitative' ? (
                <select
                  aria-label={`Valutazione per ${objective.label}`}
                  value={entry}
                  disabled={busy !== null}
                  aria-invalid={invalid || undefined}
                  aria-describedby={invalid ? inputErrorId : undefined}
                  data-invalid-shake={shake}
                  onBlur={saveOnBlur}
                  onChange={(event) => {
                    setInvalidAttempts(0);
                    setEntry(event.target.value);
                  }}
                >
                  <option value="">Valuta…</option>
                  <option value="satisfied">Raggiunto</option>
                  <option value="partial">Parziale</option>
                  <option value="not_satisfied">Non raggiunto</option>
                  <option value="indeterminate">Non valutabile</option>
                </select>
              ) : objective.unitCode === durationUnit ? (
                <ObjectiveDurationInput
                  value={entry}
                  onValue={(value) => {
                    setInvalidAttempts(0);
                    setEntry(value);
                  }}
                  aria-label={'Durata per ' + objective.label}
                  aria-describedby={invalid ? inputErrorId : undefined}
                  data-invalid-shake={shake}
                  aria-invalid={invalid || undefined}
                  onBlur={saveOnBlur}
                  disabled={busy === 'confirming'}
                />
              ) : (
                <>
                  <input
                    type="number"
                    step="any"
                    value={entry}
                    disabled={busy !== null}
                    onBlur={saveOnBlur}
                    aria-label={`Valore reale per ${objective.label}`}
                    aria-invalid={invalid || undefined}
                    aria-describedby={invalid ? inputErrorId : undefined}
                    data-invalid-shake={shake}
                    onChange={(event) => {
                      setInvalidAttempts(0);
                      setEntry(event.target.value);
                    }}
                  />
                  {objective.unitCode ? (
                    <span>{objective.unitCode}</span>
                  ) : null}
                </>
              )}
            </div>
          )}
        </div>
        {confirmed
          ? objective.evaluationStateRef &&
            !future && (
              <div className="timeline-objective-controls__value">
                <button
                  type="button"
                  aria-label="Correggi risultato"
                  disabled={!!busy}
                  onClick={() => {
                    setEntry(
                      objective.resultKind === 'boolean'
                        ? String(objective.observedBoolean)
                        : objective.resultKind === 'qualitative'
                          ? (objective.assessmentCode ?? '')
                          : String(objective.observedNumeric ?? ''),
                    );
                    setInvalidAttempts(0);
                    setError(null);
                    setCorrecting(true);
                  }}
                >
                  Correggi
                </button>
                <button
                  type="button"
                  disabled={!!busy}
                  aria-label="Elimina registrazione"
                  onClick={() => setDeleting(true)}
                >
                  Elimina
                </button>
                {deleting && (
                  <ObjectiveRecordingDeleteDialog
                    objectiveLabel={objective.label}
                    busy={!!busy}
                    onCancel={() => setDeleting(false)}
                    onConfirm={() => {
                      if (lock.current || !objective.evaluationStateRef) return;
                      lock.current = true;
                      setBusy('confirming');
                      void source
                        .deleteRecordedResult(
                          objective.objectiveRef,
                          objective.evaluationStateRef,
                        )
                        .then(() => {
                          setDraft(undefined);
                          setEntry('');
                          onConfirmed();
                        })
                        .catch(() =>
                          setError(
                            'Eliminazione non riuscita. Aggiorna la scheda.',
                          ),
                        )
                        .finally(() => {
                          lock.current = false;
                          setDeleting(false);
                          setBusy(null);
                        });
                    }}
                  />
                )}
              </div>
            )
          : !future && (
              <div className="timeline-objective-controls__value">
                <button
                  type="button"
                  data-confirm-objective={objective.objectiveRef}
                  title="Conferma definitivamente questo valore"
                  aria-label={
                    (correcting ? 'Salva correzione ' : 'Conferma obiettivo ') +
                    objective.label
                  }
                  disabled={
                    busy !== null || (!validateOnConfirm && !validPayload)
                  }
                  onClick={() => void confirm()}
                >
                  {correcting ? 'Salva' : '✓ Conferma'}
                </button>
                {correcting && (
                  <button
                    type="button"
                    disabled={!!busy}
                    onClick={() => {
                      setCorrecting(false);
                      setInvalidAttempts(0);
                      setError(null);
                    }}
                  >
                    Annulla
                  </button>
                )}
              </div>
            )}
      </div>
      {invalid ? (
        <small
          id={inputErrorId}
          className="timeline-objective-controls__invalid"
          role="alert"
        >
          {invalidMessage}
        </small>
      ) : null}
      {!recorded && !future && draft && (busy || dirty) && (
        <small aria-live="polite">
          {busy === 'saving'
            ? 'Salvataggio bozza…'
            : busy === 'confirming'
              ? 'Conferma…'
              : 'Modifica non ancora salvata'}
        </small>
      )}
      {error && <small role="alert">{error}</small>}
    </div>
  );
}

export function ObjectiveControls({
  kind,
  subjectRef,
  onRecorded,
  validateOnConfirm = false,
}: Readonly<{
  kind: RealitySubjectKind;
  subjectRef: string;
  onRecorded?: () => void;
  validateOnConfirm?: boolean;
}>) {
  const source = useMemo(
    () => createRemoteRealityObjectiveDataSource(globalThis.fetch),
    [],
  );
  const [objectives, setObjectives] = useState<readonly ObjectiveView[]>([]);
  const [drafts, setDrafts] = useState<readonly ObjectiveInputDraftView[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const sessionState = useSessionFacts(
    kind === 'activity' && objectives.some((o) => sessionMeasure(o.unitCode))
      ? subjectRef
      : null,
  );
  const reload = useCallback(async () => {
    const [items, staged] = await Promise.all([
      source.listObjectives(kind, subjectRef),
      source.listObjectiveInputDrafts(),
    ]);
    setObjectives(items);
    setDrafts(staged);
    setMessage(null);
  }, [kind, source, subjectRef]);

  useEffect(
    () =>
      subscribeTemporalTimelineInvalidation(() => {
        void reload().catch(() => {
          setMessage('Obiettivi non disponibili.');
        });
      }),
    [reload],
  );

  useEffect(() => {
    let cancelled = false;
    void Promise.all([
      source.listObjectives(kind, subjectRef),
      source.listObjectiveInputDrafts(),
    ])
      .then(([items, staged]) => {
        if (cancelled) return;
        setObjectives(items);
        setDrafts(staged);
      })
      .catch(() => {
        if (!cancelled) setMessage('Obiettivi non disponibili.');
      });
    return () => {
      cancelled = true;
    };
  }, [kind, source, subjectRef]);

  const confirmed = () => {
    invalidateTemporalTimelineRead();
    onRecorded?.();
  };

  if (objectives.length === 0 && message === null) return null;

  return (
    <section
      className="timeline-objective-controls"
      data-timeline-objectives={subjectRef}
      aria-label="Obiettivi"
    >
      <strong>Obiettivi</strong>
      {objectives.length > 0 && (
        <div
          className="timeline-objective-controls__list"
          role="group"
          aria-label="Elenco obiettivi"
          tabIndex={validateOnConfirm && objectives.length > 2 ? 0 : undefined}
        >
          {objectives.map((objective) => {
            const sourceMeasure = sessionMeasure(objective.unitCode);
            if (sourceMeasure)
              return (
                <SessionObjective
                  key={objective.objectiveRef}
                  objective={objective}
                  source={sourceMeasure}
                  state={sessionState}
                  target={targetLabel(objective)}
                />
              );
            return (
              <ObjectiveInputRow
                key={
                  objective.objectiveRef +
                  '-' +
                  (objective.evaluationStateRef ?? 'new')
                }
                objective={objective}
                initialDraft={drafts.find(
                  (d) => d.objectiveRef === objective.objectiveRef,
                )}
                source={source}
                onConfirmed={confirmed}
                validateOnConfirm={validateOnConfirm}
              />
            );
          })}
        </div>
      )}
      {message ? <span role="alert">{message}</span> : null}
    </section>
  );
}
