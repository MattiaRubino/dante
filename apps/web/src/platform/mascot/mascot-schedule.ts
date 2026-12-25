import type { DayActivity } from './mascot-day';

/**
 * What Dante does through the day, as approved on 25 December 2026. Each entry
 * lasts from its time until the next one; the last runs until midnight.
 */
export const DAY_SCHEDULE: readonly Readonly<{
  from: `${number}:${number}`;
  activity: DayActivity;
}>[] = [
  { from: '00:00', activity: 'sleep' },
  { from: '06:30', activity: 'stretch' },
  { from: '07:30', activity: 'walk' },
  { from: '10:00', activity: 'look_around' },
  { from: '11:30', activity: 'walk' },
  { from: '13:00', activity: 'wash' },
  { from: '14:00', activity: 'walk' },
  { from: '16:00', activity: 'pounce' },
  { from: '17:00', activity: 'play' },
  { from: '18:30', activity: 'walk' },
  { from: '19:30', activity: 'watch_moon' },
  { from: '21:00', activity: 'walk' },
  { from: '22:30', activity: 'sleep' },
];

function minutes(time: string): number {
  const [hour = 0, minute = 0] = time.split(':').map(Number);
  return hour * 60 + minute;
}

export function dayActivityAt(minuteOfDay: number): DayActivity {
  const begun = DAY_SCHEDULE.filter(({ from }) => minutes(from) <= minuteOfDay);
  return begun.at(-1)?.activity ?? 'walk';
}
