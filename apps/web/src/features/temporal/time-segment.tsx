import { Fragment, useLayoutEffect, useRef, useState } from 'react';
import { formatSeconds, parseDuration } from './objective-measure';
import './time-segments.css';

type Mode = 'clock' | 'duration';
type Props = {
  mode: Mode;
  label: string;
  value: string;
  disabled?: boolean;
  describedBy?: string | undefined;
  clearable?: boolean;
  onFocus?: () => void;
  onChange: (value: string) => void;
  onCommit?: () => void;
};

const units = [
  ['ore', 'ora', 3600],
  ['minuti', '1 minuto', 60],
  ['secondi', '1 secondo', 1],
] as const;

export function clockMinutes(value: string) {
  const match = /^([01]?\d|2[0-3]):([0-5]\d)$/.exec(value.trim());
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}

function format(mode: Mode, seconds: number) {
  if (mode === 'duration') return formatSeconds(Math.max(0, seconds));
  return formatSeconds(((seconds % 86400) + 86400) % 86400).slice(0, 5);
}

function parse(mode: Mode, value: string) {
  if (mode === 'duration') return parseDuration(value);
  const minutes = clockMinutes(value);
  return minutes === null ? null : minutes * 60;
}

function fits(mode: Mode, index: number, digits: string) {
  if (!/^\d*$/.test(digits)) return false;
  if (index > 0) return digits.length <= 2 && Number(digits) < 60;
  if (mode === 'clock') return digits.length <= 2 && Number(digits) < 24;
  return Number.isSafeInteger(Number(digits) * 3600);
}

/** Keep an unfinished digit local. An out-of-range pair must never become
 * a visible value or silently commit the first digit as a different time. */
export function TimeSegments({
  mode,
  label,
  value,
  disabled = false,
  clearable = false,
  describedBy,
  onFocus,
  onChange,
  onCommit,
}: Props) {
  const count = mode === 'duration' ? 3 : 2;
  const inputs = useRef<(HTMLInputElement | null)[]>([]);
  const [draft, setDraft] = useState<{ base: string; parts: string[] } | null>(
    null,
  );
  if (draft && draft.base !== value) setDraft(null);
  // Reselect after React restores the previous digits. Selecting during the
  // input event loses the selection when the DOM value is overwritten.
  const rejected = useRef<HTMLInputElement | null>(null);
  useLayoutEffect(() => {
    const field = rejected.current;
    rejected.current = null;
    if (field && document.activeElement === field) field.select();
  }, [draft]);
  const committed = value
    ? value.split(':')
    : units.slice(0, count).map(() => '');
  const parts = draft?.parts ?? committed;
  const accept = (total: number) => {
    if (!Number.isSafeInteger(total)) return;
    setDraft(null);
    const next = format(mode, total);
    if (next !== value) onChange(next);
  };
  const finish = (next: string[]) => {
    if (mode === 'clock' && next.some((part) => !part)) {
      // A blank recording boundary needs both components before it exists.
      if (clearable && value) onChange('');
      setDraft(value && !clearable ? null : { base: '', parts: next });
      return;
    }
    if (next.every((part) => !part)) {
      setDraft(null);
      if (value) onChange('');
      return;
    }
    const seconds = parse(
      mode,
      next.map((part) => part.padStart(2, '0')).join(':'),
    );
    if (seconds !== null) accept(seconds);
    else setDraft(null);
  };
  const step = (delta: number) => {
    const pending =
      draft && parts.some(Boolean)
        ? parse(mode, parts.map((part) => part.padStart(2, '0')).join(':'))
        : null;
    if (mode === 'duration' && !value && pending === null && delta < 0) return;
    accept((pending ?? parse(mode, value) ?? 0) + delta);
    onCommit?.();
  };
  return (
    <div className="temporal-create-inline-time-editor">
      {units.slice(0, count).map(([name, unit, scale], i) => {
        const variable = i === 0 && mode === 'duration';
        const advance = (input: HTMLInputElement) => {
          if (variable || i + 1 === count) return;
          queueMicrotask(() => {
            if (document.activeElement !== input) return;
            inputs.current[i + 1]?.focus({ preventScroll: true });
          });
        };
        return (
          <Fragment key={name}>
            {i > 0 && (
              <span
                className="temporal-create-inline-time-editor__separator"
                aria-hidden="true"
              >
                :
              </span>
            )}
            <div className="temporal-create-time-segment">
              <button
                type="button"
                disabled={disabled}
                aria-label={label + ': aumenta ' + unit}
                onClick={() => step(scale)}
              >
                ▲
              </button>
              <input
                ref={(node) => {
                  inputs.current[i] = node;
                }}
                type="text"
                inputMode="numeric"
                maxLength={variable ? undefined : 2}
                autoComplete="off"
                spellCheck={false}
                aria-label={label + ': ' + name}
                aria-describedby={describedBy}
                value={parts[i]}
                placeholder="--"
                disabled={disabled}
                onFocus={(event) => {
                  onFocus?.();
                  event.currentTarget.select();
                }}
                onMouseDown={(event) => {
                  if (event.button !== 0) return;
                  // A second click on a full segment must still replace both
                  // digits, including after automatic focus advancement.
                  event.preventDefault();
                  event.currentTarget.focus({ preventScroll: true });
                  event.currentTarget.select();
                }}
                onChange={(event) => {
                  const input = event.currentTarget;
                  const digits = input.value;
                  if (!fits(mode, i, digits)) {
                    const restored = [...parts];
                    restored[i] = committed[i] ?? '';
                    setDraft({ base: value, parts: restored });
                    rejected.current = input;
                    return;
                  }
                  const next = [...parts];
                  next[i] = digits;
                  if (digits.length < 2) {
                    setDraft({ base: value, parts: next });
                    return;
                  }
                  finish(next);
                  advance(input);
                }}
                onBlur={() => {
                  if (draft) finish(parts);
                }}
                onPaste={(event) => {
                  const pasted = event.clipboardData.getData('text').trim();
                  if (pasted.includes(':')) {
                    event.preventDefault();
                    const seconds = parse(mode, pasted);
                    if (seconds !== null) accept(seconds);
                  } else if (!fits(mode, i, pasted)) event.preventDefault();
                }}
                onKeyDown={(event) => {
                  if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
                    event.preventDefault();
                    step(event.key === 'ArrowUp' ? scale : -scale);
                  } else if (event.key === 'Enter') {
                    event.preventDefault();
                    event.currentTarget.blur();
                  } else if (event.key === 'Escape') {
                    event.preventDefault();
                    event.stopPropagation();
                    setDraft(null);
                    const input = event.currentTarget;
                    queueMicrotask(() => input.blur());
                  }
                }}
              />
              <button
                type="button"
                disabled={disabled}
                aria-label={label + ': diminuisci ' + unit}
                onClick={() => step(-scale)}
              >
                ▼
              </button>
            </div>
          </Fragment>
        );
      })}
    </div>
  );
}
