import { useState, type ComponentProps } from 'react';
import { formatSeconds, parseDuration } from './objective-measure';

type Props = Omit<ComponentProps<'input'>, 'value' | 'onChange' | 'type'> & {
  value: string;
  onValue: (value: string) => void;
};
export function ObjectiveDurationInput({ value, onValue, ...props }: Props) {
  const [raw, setRaw] = useState<string | null>(null);
  const invalid = raw !== null && raw !== '' && parseDuration(raw) === null;
  return (
    <input
      {...props}
      type="text"
      placeholder="hh:mm:ss"
      value={raw ?? (value === '' ? '' : formatSeconds(Number(value)))}
      onChange={(event) => {
        const next = event.currentTarget.value;
        setRaw(next);
        const seconds = parseDuration(next);
        onValue(seconds === null ? '' : String(seconds));
      }}
      onBlur={(event) => {
        if (!invalid) setRaw(null);
        props.onBlur?.(event);
      }}
    />
  );
}
