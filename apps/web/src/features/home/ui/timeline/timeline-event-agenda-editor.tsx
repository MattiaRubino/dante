import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { useTranslation } from 'react-i18next';
import { createPortal } from 'react-dom';

import type {
  TemporalEventAgendaDataSource,
  TemporalEventDetailRecord,
} from '../../../temporal/event-data-source';
import {
  systemTemporalIdFactory,
  type TemporalIdFactory,
} from '../../../temporal/model';
import {
  createRemoteTemporalEventAgendaDataSource,
  TemporalEventAgendaRemoteError,
} from '../../../temporal/remote-event-agenda-data-source';
import { subscribeTemporalTimelineInvalidation } from '../../../temporal/timeline-invalidation';

import './timeline-event-agenda-editor.css';

type AgendaState =
  | Readonly<{ status: 'loading' }>
  | Readonly<{ status: 'error' }>
  | Readonly<{ status: 'ready'; record: TemporalEventDetailRecord }>;

type TimelineEventAgendaEditorProps = Readonly<{
  eventRef: string;
  occurrenceRef?: string;
  dataSource?: TemporalEventAgendaDataSource;
  ids?: TemporalIdFactory;
  hideWhenEmpty?: boolean;
  showDescription?: boolean;
  readOnly?: boolean;
  afterAgenda?: ReactNode;
  descriptionTarget?: HTMLElement | null;
}>;

export function TimelineEventAgendaEditor(
  props: TimelineEventAgendaEditorProps,
) {
  // The editor is scoped to one Event: switching identity must discard
  // pending draft edits and stale async read state together.
  return (
    <TimelineEventAgendaEditorInstance
      key={props.occurrenceRef ?? props.eventRef}
      {...props}
    />
  );
}

function TimelineEventAgendaEditorInstance({
  eventRef,
  occurrenceRef,
  dataSource,
  ids = systemTemporalIdFactory,
  hideWhenEmpty = false,
  showDescription = false,
  readOnly = false,
  afterAgenda,
  descriptionTarget,
}: TimelineEventAgendaEditorProps) {
  const { t } = useTranslation('common');
  const source = useMemo(
    () => dataSource ?? createRemoteTemporalEventAgendaDataSource(),
    [dataSource],
  );
  const [state, setState] = useState<AgendaState>({ status: 'loading' });
  const [draft, setDraft] = useState('');
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [editingValue, setEditingValue] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<'conflict' | 'error' | null>(null);
  const pendingRead = useRef<AbortController | null>(null);

  const load = useCallback(
    async (clearNotice = true) => {
      pendingRead.current?.abort();
      const controller = new AbortController();
      pendingRead.current = controller;
      const { signal } = controller;
      try {
        const record =
          occurrenceRef && source.loadOccurrenceEvent
            ? await source.loadOccurrenceEvent(occurrenceRef, signal)
            : await source.loadEvent(eventRef, signal);
        if (signal.aborted) return;
        setState({ status: 'ready', record });
        if (clearNotice) {
          setNotice(null);
        }
      } catch {
        if (signal.aborted) {
          return;
        }
        setState({ status: 'error' });
        setNotice('error');
      }
    },
    [eventRef, occurrenceRef, source],
  );

  useEffect(() => {
    let active = true;
    const unsubscribe = subscribeTemporalTimelineInvalidation(
      () => void load(),
      `event:${eventRef}`,
      occurrenceRef ? `occurrence:${occurrenceRef}` : undefined,
    );
    void Promise.resolve().then(() => {
      if (active) return load();
    });
    return () => {
      active = false;
      pendingRead.current?.abort();
      unsubscribe();
    };
  }, [eventRef, load, occurrenceRef]);

  const replace = useCallback(
    async (agendaParts: readonly string[]): Promise<boolean> => {
      if (state.status !== 'ready' || busy) {
        return false;
      }
      setBusy(true);
      setNotice(null);
      try {
        const result = await source.replaceAgenda({
          eventRef,
          operationId: ids.operationId(),
          expectedRevision: state.record.agendaRevision,
          agendaParts,
        });
        pendingRead.current?.abort();
        setState({
          status: 'ready',
          record: Object.freeze({
            ...state.record,
            agendaRevision: result.agendaRevision,
            agendaParts: result.agendaParts,
          }),
        });
        setEditingIndex(null);
        setEditingValue('');
        return true;
      } catch (error) {
        const conflict =
          error instanceof TemporalEventAgendaRemoteError &&
          error.status === 409 &&
          error.code === 'temporal.event.agenda_revision_conflict';
        setNotice(conflict ? 'conflict' : 'error');
        setEditingIndex(null);
        setEditingValue('');
        await load(false);
        return false;
      } finally {
        setBusy(false);
      }
    },
    [busy, eventRef, ids, load, source, state],
  );

  if (state.status === 'loading') {
    if (hideWhenEmpty) return <>{afterAgenda}</>;
    return (
      <section className="timeline-event-agenda" aria-busy="true">
        <strong>
          {t(($) => $.common.home.timeline.create.eventDetails.agenda)}
        </strong>
        <p>{t(($) => $.common.temporalRuntime.timeline.loading)}</p>
      </section>
    );
  }

  if (state.status === 'error') {
    return (
      <>
        <section className="timeline-event-agenda">
          <strong>
            {t(($) => $.common.home.timeline.create.eventDetails.agenda)}
          </strong>
          <div role="alert">
            {t(($) => $.common.temporalRuntime.timeline.errorDescription)}
          </div>
          <button type="button" onClick={() => void load()}>
            {t(($) => $.common.temporalRuntime.timeline.retry)}
          </button>
        </section>
        {afterAgenda}
      </>
    );
  }

  const parts = state.record.agendaParts;
  const description = state.record.description?.trim();
  const descriptionSection =
    showDescription && description ? (
      <section
        className="timeline-event-modal__description"
        aria-label="Descrizione"
      >
        <h4>Descrizione</h4>
        <div className="timeline-event-modal__description-body">
          <p>{description}</p>
        </div>
      </section>
    ) : null;
  const renderedDescription =
    descriptionTarget === undefined
      ? descriptionSection
      : descriptionTarget && descriptionSection
        ? createPortal(descriptionSection, descriptionTarget)
        : null;
  if (hideWhenEmpty && parts.length === 0) {
    return (
      <>
        {afterAgenda}
        {renderedDescription}
      </>
    );
  }
  const cancelEditing = () => {
    setEditingIndex(null);
    setEditingValue('');
  };
  const add = async () => {
    if (busy || parts.length >= 100) {
      return;
    }
    const accepted = await replace([...parts, draft]);
    if (accepted) {
      setDraft('');
    }
  };

  return (
    <>
      <section
        className={`timeline-event-agenda${readOnly ? ' is-read-only' : ''}`}
        aria-busy={busy}
        data-agenda-revision={state.record.agendaRevision}
      >
        <div className="timeline-event-agenda__heading">
          <strong>
            {t(($) => $.common.home.timeline.create.eventDetails.agenda)}
          </strong>
        </div>
        {!readOnly && parts.length < 100 ? (
          <p>
            {t(
              ($) =>
                $.common.home.timeline.create.eventDetails.agendaDescription,
            )}
          </p>
        ) : null}

        {notice !== null ? (
          <div
            role={notice === 'error' ? 'alert' : 'status'}
            className="timeline-event-agenda__notice"
          >
            {notice === 'conflict'
              ? t(($) => $.common.home.timeline.feedback.eventAgendaConflict)
              : t(
                  ($) => $.common.home.timeline.feedback.eventAgendaUnavailable,
                )}
          </div>
        ) : null}

        {parts.length === 0 ? (
          <p>
            {t(($) => $.common.home.timeline.create.eventDetails.agendaEmpty)}
          </p>
        ) : (
          <ol
            className="timeline-event-agenda__list"
            tabIndex={readOnly && parts.length > 4 ? 0 : undefined}
          >
            {parts.map((part, index) => {
              const position = index + 1;
              const editing = editingIndex === index;
              const normalizedEditingValue = editingValue.trim();
              const saveEditedPart = () => {
                if (!editing || busy) {
                  return;
                }
                if (normalizedEditingValue === part) {
                  cancelEditing();
                  return;
                }
                void replace(
                  parts.map((candidate, candidateIndex) =>
                    candidateIndex === index
                      ? normalizedEditingValue
                      : candidate,
                  ),
                );
              };
              return (
                <li key={`${position}:${part}`}>
                  {readOnly ? (
                    <>
                      <span
                        className="timeline-event-agenda__position"
                        aria-hidden="true"
                      >
                        {position}
                      </span>
                      <span
                        className="timeline-event-agenda__divider"
                        aria-hidden="true"
                      />
                    </>
                  ) : null}
                  {readOnly ? (
                    <span className="timeline-event-agenda__value" title={part}>
                      {part}
                    </span>
                  ) : editing ? (
                    <input
                      value={editingValue}
                      maxLength={1000}
                      disabled={busy}
                      aria-label={t(
                        ($) =>
                          $.common.home.timeline.create.eventDetails.agendaEdit,
                        { position },
                      )}
                      onChange={(event) =>
                        setEditingValue(event.currentTarget.value)
                      }
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault();
                          saveEditedPart();
                        } else if (event.key === 'Escape') {
                          cancelEditing();
                        }
                      }}
                    />
                  ) : (
                    <button
                      type="button"
                      className="timeline-event-agenda__value"
                      disabled={busy}
                      onClick={() => {
                        setEditingIndex(index);
                        setEditingValue(part);
                      }}
                    >
                      {part}
                    </button>
                  )}
                  {!readOnly ? (
                    <div className="timeline-event-agenda__actions">
                      {editing ? (
                        <>
                          <button
                            type="button"
                            disabled={busy || normalizedEditingValue === part}
                            onClick={saveEditedPart}
                          >
                            {t(
                              ($) =>
                                $.common.home.timeline.create.eventDetails
                                  .agendaSave,
                            )}
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={cancelEditing}
                          >
                            {t(
                              ($) =>
                                $.common.home.timeline.create.eventDetails
                                  .agendaCancel,
                            )}
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            type="button"
                            disabled={busy || index === 0}
                            aria-label={t(
                              ($) =>
                                $.common.home.timeline.create.eventDetails
                                  .agendaMoveUp,
                              { position },
                            )}
                            onClick={() => {
                              if (index === 0) return;
                              const next = [...parts];
                              [next[index - 1], next[index]] = [
                                next[index]!,
                                next[index - 1]!,
                              ];
                              void replace(next);
                            }}
                          >
                            ↑
                          </button>
                          <button
                            type="button"
                            disabled={busy || index === parts.length - 1}
                            aria-label={t(
                              ($) =>
                                $.common.home.timeline.create.eventDetails
                                  .agendaMoveDown,
                              { position },
                            )}
                            onClick={() => {
                              if (index >= parts.length - 1) return;
                              const next = [...parts];
                              [next[index], next[index + 1]] = [
                                next[index + 1]!,
                                next[index]!,
                              ];
                              void replace(next);
                            }}
                          >
                            ↓
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            aria-label={t(
                              ($) =>
                                $.common.home.timeline.create.eventDetails
                                  .agendaRemove,
                              { position },
                            )}
                            onClick={() =>
                              void replace(
                                parts.filter(
                                  (_, candidateIndex) =>
                                    candidateIndex !== index,
                                ),
                              )
                            }
                          >
                            ×
                          </button>
                        </>
                      )}
                    </div>
                  ) : null}
                </li>
              );
            })}
          </ol>
        )}

        {!readOnly && parts.length < 100 ? (
          <div className="timeline-event-agenda__add">
            <input
              value={draft}
              maxLength={1000}
              disabled={busy}
              aria-label={t(
                ($) => $.common.home.timeline.create.eventDetails.agendaNewItem,
              )}
              placeholder={t(
                ($) =>
                  $.common.home.timeline.create.eventDetails
                    .agendaNewItemPlaceholder,
              )}
              onChange={(event) => setDraft(event.currentTarget.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault();
                  void add();
                }
              }}
            />
            <button type="button" disabled={busy} onClick={() => void add()}>
              {t(($) => $.common.home.timeline.create.eventDetails.agendaAdd)}
            </button>
          </div>
        ) : null}
      </section>
      {afterAgenda}
      {renderedDescription}
    </>
  );
}
