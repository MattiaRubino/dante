/** Versioned measurement units travel with the numeric criterion, including
 * every definition revision and recurring template. Time is always in seconds.
 * Named sources use the planned role slot inside this Activity only. */
export const durationUnit = '@dante/v1/seconds';
const prefix = '@dante/v1/session/';
export const measures = {
  active: ['Tempo attivo', 'Active time'],
  elapsed: ['Durata complessiva', 'Elapsed time'],
  pauses: ['Numero di pause', 'Pause count'],
  paused: ['Durata delle pause', 'Pause duration'],
  continuous: ['Continuità', 'Longest active interval'],
  performed: ['Svolgimento', 'Performance'],
} as const;
export type Metric = keyof typeof measures;
export type SessionOption = Readonly<{ slot: number; name: string }>;
export function sessionUnit(metric: Metric, slot: number) {
  return prefix + metric + '/' + slot;
}
export function sessionMeasure(value?: string | null) {
  if (!value?.startsWith(prefix)) return null;
  const [key, source, ...extra] = value.slice(prefix.length).split('/');
  if (
    !key ||
    !Object.hasOwn(measures, key) ||
    !source ||
    !/^(?:0|[1-9]\d?|100)$/.test(source) ||
    extra.length
  )
    return null;
  return { metric: key as Metric, slot: Number(source) };
}
export function timeUnit(code?: string | null) {
  const source = sessionMeasure(code);
  return (
    code === durationUnit ||
    (!!source && source.metric !== 'pauses' && source.metric !== 'performed')
  );
}
export function formatSeconds(seconds: number) {
  if (!Number.isSafeInteger(seconds) || seconds < 0) return '—';
  return [
    Math.floor(seconds / 3600),
    Math.floor(seconds / 60) % 60,
    seconds % 60,
  ]
    .map((n) => String(n).padStart(2, '0'))
    .join(':');
}
export function parseDuration(value: string) {
  const match = /^(\d+):([0-5]\d):([0-5]\d)$/.exec(value.trim());
  if (!match) return null;
  const seconds =
    Number(match[1]) * 3600 + Number(match[2]) * 60 + Number(match[3]);
  return Number.isSafeInteger(seconds) ? seconds : null;
}
export function sourceOptions(
  enabled: boolean,
  names: readonly { name: string; slot: number }[],
): SessionOption[] {
  return [
    ...(enabled ? [{ slot: 0, name: 'Sessione attività' }] : []),
    ...names.map(({ slot, name }) => ({
      slot,
      name: name.trim() || 'Sessione ' + slot,
    })),
  ];
}
export function sourceError(unit: string, options: readonly SessionOption[]) {
  const source = sessionMeasure(unit);
  return source && !options.some((o) => o.slot === source.slot)
    ? 'Riassegna l’obiettivo prima di rimuovere la Sessione.'
    : null;
}
export type AttemptTiming = Readonly<{
  planned_schedule_ref: string | null;
  started_at: string;
  ended_at: string | null;
  pause_ranges: readonly { started_at: string; ended_at: string | null }[];
}>;
export function sessionValues(attempt: AttemptTiming, now: number) {
  const start = Date.parse(attempt.started_at);
  const end = attempt.ended_at === null ? now : Date.parse(attempt.ended_at);
  if (!Number.isFinite(start) || !Number.isFinite(end) || end < start)
    return null;
  let paused = 0,
    longest = 0,
    cursor = start;
  for (const pause of attempt.pause_ranges) {
    const from = Date.parse(pause.started_at);
    const to = pause.ended_at === null ? end : Date.parse(pause.ended_at);
    if (
      !Number.isFinite(from) ||
      !Number.isFinite(to) ||
      from < cursor ||
      to < from ||
      to > end
    )
      return null;
    longest = Math.max(longest, from - cursor);
    paused += to - from;
    cursor = to;
  }
  return {
    active: Math.floor((end - start - paused) / 1000),
    elapsed: Math.floor((end - start) / 1000),
    pauses: attempt.pause_ranges.length,
    paused: Math.floor(paused / 1000),
    continuous: Math.floor(Math.max(longest, end - cursor) / 1000),
    performed: attempt.ended_at === null ? 0 : 1,
  };
}
export function meetsCriterion(
  rule: string | null,
  value: number,
  target: number | null,
  min: number | null,
  max: number | null,
) {
  switch (rule) {
    case 'eq':
      return value === target;
    case 'gte':
      return target !== null && value >= target;
    case 'lte':
      return target !== null && value <= target;
    case 'between':
      return min !== null && max !== null && value >= min && value <= max;
    default:
      return false;
  }
}

export function plannedSources(
  enabled: boolean,
  slices: readonly { title: string }[],
) {
  return sourceOptions(
    enabled,
    slices.map(({ title }, i) => ({ slot: i + 1, name: title })),
  );
}
export function remapSource(unit: string, position: (slot: number) => number) {
  const source = sessionMeasure(unit);
  if (!source || source.slot === 0) return unit;
  const next = position(source.slot);
  if (next < 1)
    throw new Error('Riassegna prima gli obiettivi collegati alla Sessione.');
  return sessionUnit(source.metric, next);
}
