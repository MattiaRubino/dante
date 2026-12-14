import { Fragment, useState, type ComponentProps } from 'react';
import { formatSeconds, parseDuration } from './objective-measure';
import { TimeSegment, TimeSeparator } from './time-segment';

type Props = Pick<
  ComponentProps<'div'>,
  'aria-invalid' | 'aria-describedby' | 'onBlur'
> & {
  'aria-label': string;
  value: string;
  disabled?: boolean;
  onValue: (value: string) => void;
};

const segments = [
  ['ore', 'ora', 3600],
  ['minuti', '1 minuto', 60],
  ['secondi', '1 secondo', 1],
] as const;

function display(value: string) {
  return value === '' ? ['', '', ''] : formatSeconds(Number(value)).split(':');
}

function secondsOf(parts: string[]) {
  if (parts.every((part) => !part)) return null;
  return parseDuration(parts.map((part) => part.padStart(2, '0')).join(':'));
}

export function ObjectiveDurationInput({
  value,
  onValue,
  disabled = false,
  onBlur,
  'aria-label': label,
  ...props
}: Props) {
  // Retain partial digits while editing. External resets and reseeds win.
  const [draft, setDraft] = useState<{ value: string; parts: string[] } | null>(
    null,
  );
  if (draft && draft.value !== value) setDraft(null);
  const parts = draft?.parts ?? display(value);
  const seconds = secondsOf(parts);
  const invalid = seconds === null && parts.some(Boolean);
  function change(index: number, digits: string) {
    if (!/^\d*$/.test(digits)) return;
    const updated = [...parts];
    updated[index] = digits;
    const next = secondsOf(updated)?.toString() ?? '';
    setDraft({ value: next, parts: updated });
    onValue(next);
  }
  function commit(total: number) {
    if (!Number.isSafeInteger(total)) return;
    setDraft(null);
    onValue(String(Math.max(0, total)));
  }
  return (
    <div
      {...props}
      className="temporal-duration"
      role="group"
      aria-label={label}
      aria-invalid={invalid || props['aria-invalid']}
      onBlur={(event) => {
        if (event.currentTarget.contains(event.relatedTarget)) return;
        if (!invalid) setDraft(null);
        onBlur?.(event);
      }}
    >
      <div className="temporal-create-inline-time-editor">
        {segments.map(([name, unit, step], i) => {
          function increment(direction: 1 | -1) {
            if (invalid || (seconds === null && direction < 0)) return;
            commit((seconds ?? 0) + direction * step);
          }
          return (
            <Fragment key={name}>
              {i > 0 && <TimeSeparator />}
              <TimeSegment
                label={label}
                unit={unit}
                disabled={disabled || invalid}
                onStep={increment}
              >
                <input
                  type="text"
                  inputMode="numeric"
                  autoComplete="off"
                  aria-label={label + ': ' + name}
                  aria-describedby={props['aria-describedby']}
                  maxLength={i === 0 ? undefined : 2}
                  value={parts[i]}
                  placeholder={seconds === null ? '--' : '00'}
                  disabled={disabled}
                  onFocus={(event) => event.currentTarget.select()}
                  onChange={(event) => change(i, event.currentTarget.value)}
                  onPaste={(event) => {
                    const pasted = parseDuration(
                      event.clipboardData.getData('text'),
                    );
                    if (pasted === null) return;
                    event.preventDefault();
                    commit(pasted);
                  }}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter') {
                      event.preventDefault();
                      event.currentTarget.blur();
                    } else if (
                      event.key === 'ArrowUp' ||
                      event.key === 'ArrowDown'
                    ) {
                      event.preventDefault();
                      increment(event.key === 'ArrowUp' ? 1 : -1);
                    }
                  }}
                />
              </TimeSegment>
            </Fragment>
          );
        })}
      </div>
    </div>
  );
}
