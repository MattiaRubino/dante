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
// All three values belong to the same tab, account, conversation and branch.
// Only the current draft is eligible for explicit submission.
export type DraftSlot = {
  current: Draft;
  before?: Draft | undefined;
  recovery?: Draft | undefined;
};
export function hasContent(d: Draft | undefined) {
  return !!(d?.text || d?.source || d?.quote);
}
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
  drafts: Map<string, DraftSlot>;
  id: string;
  send: (d: Draft) => Promise<boolean | 'withdrawn'>;
  busy: boolean;
  pending: boolean;
  stop: () => void;
  controller: Ref<ComposerHandle>;
  disabled: boolean;
}) {
  const t = useLabels();
  const field = useRef<HTMLTextAreaElement>(null);
  const [slot, setSlot] = useState<DraftSlot>(
    () => drafts.get(id) ?? { current: { text: '' } },
  );
  const { current: draft, before, recovery } = slot;
  const [paste, setPaste] = useState(false);
  const composing = useRef(false);
  const submitting = useRef(false);
  const over = Array.from(draft.text).length > 8000;
  const lock = busy || pending || disabled || over || !draft.text.trim();
  function save(next: DraftSlot) {
    drafts.set(id, next);
    setSlot(next);
  }
  function update(current: Draft) {
    save({ ...slot, current });
  }
  function focus() {
    field.current?.focus({ preventScroll: true });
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
      save({
        ...slot,
        current: next,
        before: next.source && !draft.source ? draft : before,
      });
      field.current?.focus();
    },
    focus: () => field.current?.focus({ preventScroll: true }),
  }));
  async function submit() {
    if (lock || composing.current || submitting.current) return;
    submitting.current = true;
    const next = before ?? { text: '' };
    save({ current: next, recovery });
    let restore = slot;
    const sent = await send(draft);
    if (sent === 'withdrawn') {
      // The reference has been withdrawn. Preserve the editable question only.
      restore = {
        ...slot,
        current: {
          text: draft.text,
          ...(draft.source ? { source: draft.source } : {}),
        },
      };
    }
    submitting.current = false;
    if (sent !== true) {
      const current = drafts.get(id);
      // The slot can have been revoked or cleared with the session.
      if (!current) return;
      if (current.current === next && !hasContent(next)) save(restore);
      else save({ ...current, recovery: restore.current });
    }
    focus();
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
              save({
                current: recovery,
                recovery: hasContent(draft) ? draft : undefined,
                before: recovery.source && !draft.source ? draft : before,
              });
              focus();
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
              save({ current: before ?? { text: '' }, recovery });
              focus();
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
            run={() => {
              update(
                draft.source
                  ? { text: draft.text, source: draft.source }
                  : { text: draft.text },
              );
              focus();
            }}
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
          onCompositionStart={() => {
            composing.current = true;
          }}
          onCompositionEnd={() => {
            composing.current = false;
          }}
          onPaste={(e) => {
            if (e.clipboardData.files.length) setPaste(true);
          }}
          onChange={(e) => update({ ...draft, text: e.target.value })}
          onKeyDown={(e) => {
            if (
              e.key === 'Enter' &&
              !e.shiftKey &&
              !composing.current &&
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
