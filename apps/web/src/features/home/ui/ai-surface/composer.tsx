import {
  useImperativeHandle,
  useLayoutEffect,
  useRef,
  useState,
  type Ref,
} from 'react';
import { IconX, IconArrowUp, IconPlayerStopFilled } from '@tabler/icons-react';
import type { ChatExchange } from '@dante/api-client';
import { Icon, useLabels } from './controls';

export type Draft = {
  text: string;
  source?: ChatExchange;
  quote?: string;
  excerpt?: string;
};
export type ComposerHandle = {
  update: (op: (draft: Draft) => Draft) => void;
  focus: () => void;
};

export function Composer({
  drafts,
  id,
  send,
  busy,
  pending,
  stop,
  controller,
  disabled,
}: {
  drafts: Map<string, Draft>;
  id: string;
  send: (d: Draft) => Promise<boolean>;
  busy: boolean;
  pending: boolean;
  stop: () => void;
  controller: Ref<ComposerHandle>;
  disabled: boolean;
}) {
  const t = useLabels();
  const field = useRef<HTMLTextAreaElement>(null);
  const [draft, setDraft] = useState<Draft>(
    () => drafts.get(id) ?? { text: '' },
  );
  const [recovery, recover] = useState<Draft>();
  const [paste, setPaste] = useState(false);
  const [before, setBefore] = useState<Draft>();
  const over = Array.from(draft.text).length > 8000;
  const lock = busy || pending || disabled || over || !draft.text.trim();
  function update(d: Draft) {
    drafts.set(id, d);
    setDraft(d);
  }
  useLayoutEffect(() => {
    const ref = field.current;
    if (ref) {
      ref.style.height = 'auto';
      ref.style.height = Math.min(ref.scrollHeight, 120) + 'px';
    }
  }, [draft.text]);
  useImperativeHandle(controller, () => ({
    update: (op: (d: Draft) => Draft) => {
      const next = op(draft);
      if (next.source && !draft.source) setBefore(draft);
      update(next);
      field.current?.focus();
    },
    focus: () => field.current?.focus({ preventScroll: true }),
  }));
  async function submit() {
    if (lock) return;
    const next = before ?? { text: '' };
    update(next);
    setBefore(undefined);
    if (!(await send(draft))) {
      if (drafts.get(id) === next && !next.text) update(draft);
      else recover(draft);
    }
  }
  const label = t('Scrivi a DANTE', 'Write to DANTE');
  return (
    <div className="compose">
      {recovery && (
        <div className="quoted">
          <span>{recovery.text}</span>
          <button
            type="button"
            className="link"
            onClick={() => {
              const saved = draft;
              update(recovery);
              recover(saved.text ? saved : undefined);
            }}
          >
            {t('Recupera', 'Recover')}
          </button>
        </div>
      )}
      {paste && (
        <div role="status" className="notice">
          {t(
            'Incollato solo il testo. Gli allegati non sono supportati.',
            'Text only. Attachments are not supported.',
          )}
          <Icon label={t('Chiudi', 'Dismiss')} run={() => setPaste(false)}>
            <IconX />
          </Icon>
        </div>
      )}
      {draft.source && (
        <div className="quoted">
          <span>{t('Modifica domanda', 'Edit question')}</span>
          <Icon
            label={t('Annulla modifica', 'Cancel edit')}
            run={() => {
              update(before ?? { text: '' });
              setBefore(undefined);
            }}
          >
            <IconX />
          </Icon>
        </div>
      )}
      {draft.excerpt && (
        <div className="quoted">
          <span>{draft.excerpt}</span>
          <Icon
            label={t('Rimuovi citazione', 'Remove quote')}
            run={() =>
              update(
                draft.source
                  ? { text: draft.text, source: draft.source }
                  : { text: draft.text },
              )
            }
          >
            <IconX />
          </Icon>
        </div>
      )}
      {over && (
        <div role="alert" className="notice">
          {t(
            'Superati 8.000 caratteri. Dividi il messaggio.',
            'Over 8,000 characters. Split the message.',
          )}
        </div>
      )}
      <div className="entry">
        <textarea
          ref={field}
          disabled={disabled}
          rows={1}
          placeholder={label + '…'}
          aria-label={label}
          value={draft.text}
          onPaste={(e) => {
            if (e.clipboardData.files.length) setPaste(true);
          }}
          onChange={(e) => update({ ...draft, text: e.target.value })}
          onKeyDown={(e) => {
            if (
              e.key === 'Enter' &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing &&
              e.nativeEvent.keyCode !== 229 &&
              window.matchMedia('(pointer: fine)').matches
            ) {
              e.preventDefault();
              if (!e.repeat) void submit();
            }
          }}
        />
        {pending ? (
          <button
            className="send"
            type="button"
            onClick={stop}
            aria-label={t('Interrompi', 'Stop')}
          >
            <IconPlayerStopFilled />
          </button>
        ) : (
          <button
            className="send"
            type="button"
            disabled={lock}
            onClick={() => void submit()}
            aria-label={t('Invia', 'Send')}
          >
            <IconArrowUp />
          </button>
        )}
      </div>
    </div>
  );
}
