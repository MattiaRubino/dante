type MusicToggleProps = Readonly<{
  listening: boolean;
  listenLabel: string;
  stopLabel: string;
  onToggle: () => void;
}>;

/** Both labels are laid out, so the button keeps its width when they swap. */
export function MusicToggle({
  listening,
  listenLabel,
  stopLabel,
  onToggle,
}: MusicToggleProps) {
  const label = listening ? stopLabel : listenLabel;

  return (
    <button
      type="button"
      className="day-context-music"
      data-listening={listening}
      aria-label={label}
      title={label}
      onClick={onToggle}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 15v-2a8 8 0 0 1 16 0v2" />
        <rect x="3" y="14" width="4.4" height="6.4" rx="1.9" />
        <rect x="16.6" y="14" width="4.4" height="6.4" rx="1.9" />
      </svg>
      <span className="day-context-music-labels" aria-hidden="true">
        <span data-shown={!listening}>{listenLabel}</span>
        <span data-shown={listening}>{stopLabel}</span>
      </span>
    </button>
  );
}
