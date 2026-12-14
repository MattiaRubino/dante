import type { ComponentProps } from 'react';
import { formatSeconds, parseDuration } from './objective-measure';
import { TimeSegments } from './time-segment';

type Props = Pick<
  ComponentProps<'div'>,
  'aria-invalid' | 'aria-describedby' | 'onBlur'
> & {
  'aria-label': string;
  value: string;
  disabled?: boolean;
  onValue: (value: string) => void;
};

export function ObjectiveDurationInput({
  value,
  onValue,
  disabled = false,
  onBlur,
  'aria-label': label,
  ...props
}: Props) {
  return (
    <div
      {...props}
      className="temporal-duration"
      role="group"
      aria-label={label}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) onBlur?.(event);
      }}
    >
      <TimeSegments
        mode="duration"
        label={label}
        disabled={disabled}
        describedBy={props['aria-describedby']}
        value={value === '' ? '' : formatSeconds(Number(value))}
        onChange={(next) => onValue(parseDuration(next)?.toString() ?? '')}
      />
    </div>
  );
}
