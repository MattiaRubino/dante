import { useEffect, useId, useRef } from 'react';
import { createPortal } from 'react-dom';
import './session-attempt-delete-dialog.css';

type SessionAttemptDeleteDialogProps = Readonly<{
  sessionType: 'main' | 'named';
  inProgress: boolean;
  notPerformed?: boolean;
  busy: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}>;

/**
 * Confirmation stages a factual recording deletion; only editor Save persists it.
 * The portal is intentionally outside the scrolling Activity editor form.
 */
export function SessionAttemptDeleteDialog({
  sessionType,
  inProgress,
  notPerformed = false,
  busy,
  onConfirm,
  onCancel,
}: SessionAttemptDeleteDialogProps) {
  const titleId = useId();
  const detailsId = useId();
  const cancelRef = useRef<HTMLButtonElement | null>(null);
  const confirmRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    cancelRef.current?.focus();
    return () => {
      if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, []);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        // The underlying Inspector must never consume the same Escape.
        event.preventDefault();
        event.stopImmediatePropagation();
        if (!busy) onCancel();
      }
      if (event.key !== 'Tab') return;
      if (busy) {
        event.preventDefault();
        return;
      }
      const cancel = cancelRef.current;
      const confirm = confirmRef.current;
      if (!cancel || !confirm) return;
      if (event.shiftKey && document.activeElement === cancel) {
        event.preventDefault();
        confirm.focus();
      } else if (!event.shiftKey && document.activeElement === confirm) {
        event.preventDefault();
        cancel.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown, true);
    return () => window.removeEventListener('keydown', handleKeyDown, true);
  }, [busy, onCancel]);

  return createPortal(
    <div className="timeline-session-attempt-delete__backdrop">
      <section
        className="timeline-session-attempt-delete__dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={detailsId}
      >
        <h2 id={titleId}>Eliminare la registrazione?</h2>
        <p id={detailsId}>
          {sessionType === 'main'
            ? 'Sessione principale.'
            : 'Sessione interna.'}{' '}
          La registrazione verrà eliminata quando salvi le modifiche.{' '}
          {notPerformed
            ? 'La registrazione Non svolta sarà riaperta da verificare.' +
              (sessionType === 'main'
                ? ' Saranno riaperte anche le Sessioni interne.'
                : '')
            : 'Tempi e pause saranno cancellati definitivamente.'}
          {inProgress
            ? ' Il cronometro attivo o in pausa sarà interrotto.'
            : ''}
        </p>
        <div className="timeline-session-attempt-delete__actions">
          <button
            ref={cancelRef}
            type="button"
            disabled={busy}
            onClick={onCancel}
          >
            Annulla
          </button>
          <button
            ref={confirmRef}
            type="button"
            className="timeline-session-attempt-delete__danger"
            disabled={busy}
            onClick={onConfirm}
          >
            {busy ? 'Verifica…' : 'Sì, elimina'}
          </button>
        </div>
      </section>
    </div>,
    document.body,
  );
}
