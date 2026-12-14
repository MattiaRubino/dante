import type { ReactElement } from 'react';
import './time-segments.css';

type Props = {
  label: string;
  unit: string;
  disabled?: boolean;
  onStep: (direction: 1 | -1) => void;
  children: ReactElement;
};

/** The owner supplies the input and decides whether steps wrap at midnight. */
export function TimeSegment({
  label,
  unit,
  disabled = false,
  onStep,
  children,
}: Props) {
  return (
    <div className="temporal-create-time-segment">
      <button
        type="button"
        disabled={disabled}
        aria-label={label + ': aumenta ' + unit}
        onClick={() => onStep(1)}
      >
        ▲
      </button>
      {children}
      <button
        type="button"
        disabled={disabled}
        aria-label={label + ': diminuisci ' + unit}
        onClick={() => onStep(-1)}
      >
        ▼
      </button>
    </div>
  );
}

export function TimeSeparator() {
  return (
    <span
      className="temporal-create-inline-time-editor__separator"
      aria-hidden="true"
    >
      :
    </span>
  );
}
