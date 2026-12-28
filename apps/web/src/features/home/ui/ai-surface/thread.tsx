import { lazy, memo, Suspense, useRef, useState, type RefObject } from 'react';
import {
  IconChevronLeft,
  IconChevronRight,
  IconCopy,
  IconQuote,
  IconRefresh,
  IconPencil,
  IconCheck,
} from '@tabler/icons-react';
import type { ChatExchange, ChatPage, PresentationV1 } from '@dante/api-client';
import symbol from '../../../../../../../assets/brand/logo/master/dante-symbol-master-v0.svg?url';
import { Icon, useLabels } from './controls';

import { useReading, type Positions } from './reading';
const Markdown = lazy(() => import('./markdown'));
type Operations = {
  presented: (event: PresentationV1, signal: AbortSignal) => void;
  edit: (turn: ChatExchange) => void;
  quote: (turn: ChatExchange, text: string) => void;
  again: (turn: ChatExchange) => void;
  branch: (id: string) => void;
  decide: (id: string, answer: string) => void;
};
function Copy({ text }: { text: string }) {
  const [state, set] = useState(0);
  const t = useLabels();
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      set(1);
    } catch {
      set(-1);
    }
    setTimeout(() => set(0), 2000);
  }
  return (
    <>
      <Icon label={t('Copia risposta', 'Copy answer')} run={() => void copy()}>
        {state === 1 ? <IconCheck /> : <IconCopy />}
      </Icon>
      {state === -1 && (
        <span role="alert">{t('Copia non riuscita', 'Copy failed')}</span>
      )}
    </>
  );
}
const Exchange = memo(function Exchange({
  turn,
  presentation,
  ops,
  locked,
  hit,
}: {
  turn: ChatExchange;
  presentation: ChatPage['presentation'] | undefined;
  ops: Operations;
  locked: boolean;
  hit: boolean;
}) {
  const t = useLabels();
  const idx = turn.variants.indexOf(turn.id);
  const prev = turn.variants[idx - 1],
    next = turn.variants[idx + 1];
  const article = useRef<HTMLDivElement>(null);
  function cite() {
    const selection = window.getSelection();
    const value =
      selection &&
      article.current?.contains(selection.anchorNode) &&
      article.current.contains(selection.focusNode)
        ? selection.toString().trim()
        : '';
    const source = turn.answer ?? '';
    ops.quote(
      turn,
      Array.from(value && source.includes(value) ? value : source)
        .slice(0, 1000)
        .join(''),
    );
  }
  const stamp = turn.finished ?? turn.created;
  return (
    <article className={'exchange' + (hit ? ' hit' : '')} data-turn={turn.id}>
      <div className="me">
        {turn.excerpt && <blockquote>{turn.excerpt}</blockquote>}
        {turn.question}
      </div>
      <div className="meta">
        {turn.variants.length > 1 && (
          <div className="version">
            <Icon
              label={t('Versione precedente', 'Previous version')}
              disabled={!prev}
              run={() => prev && ops.branch(prev)}
            >
              <IconChevronLeft />
            </Icon>
            {idx + 1} / {turn.variants.length}
            <Icon
              label={t('Versione successiva', 'Next version')}
              disabled={!next}
              run={() => next && ops.branch(next)}
            >
              <IconChevronRight />
            </Icon>
          </div>
        )}
        {!locked && (
          <Icon
            label={t('Modifica domanda', 'Edit question')}
            run={() => ops.edit(turn)}
          >
            <IconPencil />
          </Icon>
        )}
      </div>
      {!(turn.status === 'completed' && turn.answer === '') && (
        <div className="answer">
          <div className="by">
            <img className="brandimg" src={symbol} alt="" />
            DANTE
            <time dateTime={stamp}>
              {new Date(stamp).toLocaleTimeString(t('it', 'en'), {
                hour: '2-digit',
                minute: '2-digit',
              })}
            </time>
          </div>
          {turn.answer ? (
            <div ref={article}>
              <Suspense fallback={<p>{turn.answer}</p>}>
                <Markdown
                  text={turn.answer}
                  presentation={presentation}
                  presented={ops.presented}
                />
              </Suspense>
            </div>
          ) : (
            <p className="typing">
              {turn.status === 'running'
                ? t('Sto preparando la risposta…', 'Preparing a reply…')
                : turn.status === 'stopped'
                  ? t('Risposta interrotta', 'Reply stopped')
                  : turn.status === 'unknown'
                    ? t(
                        'Esito incerto. Un nuovo invio può comportare un altro costo.',
                        'Outcome uncertain. Another attempt may cost extra.',
                      )
                    : turn.status === 'refused'
                      ? t(
                          'Non ho potuto verificare la risposta.',
                          'I could not verify the reply.',
                        )
                      : t('Risposta incompleta.', 'Incomplete reply.')}
            </p>
          )}
          {turn.activity_options && turn.answer && (
            <div
              className="instance-decision"
              role="group"
              aria-label={t('Scegli attività', 'Choose activity')}
            >
              {turn.activity_options.map((option) => (
                <button
                  type="button"
                  disabled={locked}
                  key={option}
                  onClick={() => ops.decide(turn.id, option)}
                >
                  {option}
                </button>
              ))}
            </div>
          )}
          {turn.instance_decision && turn.answer && (
            <div
              className="instance-decision"
              role="group"
              aria-label={t('Spostamento', 'Move')}
            >
              <button
                type="button"
                disabled={locked}
                onClick={() => ops.decide(turn.id, t('Confermo', 'Confirm'))}
              >
                {t('Confermo', 'Confirm')}
              </button>
              <button
                type="button"
                disabled={locked}
                onClick={() => ops.decide(turn.id, 'No')}
              >
                No
              </button>
            </div>
          )}
          <div className="lastline">
            {turn.answer && <Copy text={turn.answer} />}
            {turn.answer && !locked && (
              <Icon label={t('Cita risposta', 'Quote reply')} run={cite}>
                <IconQuote />
              </Icon>
            )}
            {!locked && (
              <Icon
                label={t('Rigenera risposta', 'Regenerate reply')}
                run={() => ops.again(turn)}
              >
                <IconRefresh />
              </Icon>
            )}
          </div>
        </div>
      )}
    </article>
  );
});

export function Thread({
  page,
  ops,
  scroll,
  hit,
  older,
  newer,
  local,
  loading,
  locked,
  read,
  active,
  setAway,
  position,
  positions,
}: {
  position: string;
  positions: Positions;
  page: ChatPage | undefined;
  ops: Operations;
  scroll: RefObject<HTMLDivElement | null>;
  hit: string | undefined;
  older: () => void;
  newer: () => void;
  local: string | undefined;
  loading: boolean;
  locked: boolean;
  read: () => void;
  active: boolean;
  setAway: (v: boolean) => void;
}) {
  const t = useLabels();
  const inner = useRef<HTMLDivElement>(null);
  useReading({
    root: scroll,
    inner,
    page,
    active,
    position,
    positions,
    hit,
    local,
    setAway,
    read,
  });
  return (
    <div
      ref={scroll}
      role="region"
      aria-label={t('Conversazione', 'Conversation')}
      className="thread"
      tabIndex={0}
      aria-busy={loading || !!local}
    >
      <div className="inner" ref={inner}>
        {page?.older && (
          <button className="link" onClick={older}>
            {t('Messaggi precedenti', 'Previous messages')}
          </button>
        )}
        {page ? (
          page.turns.map((turn) => (
            <Exchange
              key={turn.id}
              turn={turn}
              presentation={
                active && page.presentation?.turn === turn.id
                  ? page.presentation
                  : null
              }
              ops={ops}
              locked={locked}
              hit={turn.id === hit}
            />
          ))
        ) : local ? null : loading ? (
          <span className="loading">…</span>
        ) : (
          <div className="welcome">
            <img src={symbol} alt="" />
            <b>{t('Da dove partiamo?', 'Where shall we start?')}</b>
            <p>
              {t(
                'Scrivi la tua prima domanda a DANTE.',
                'Ask DANTE your first question.',
              )}
            </p>
          </div>
        )}
        {local && <div className="me">{local}</div>}
        {page?.newer && (
          <button className="link newer" onClick={newer}>
            {t('Messaggi successivi', 'Next messages')}
          </button>
        )}
      </div>
    </div>
  );
}
