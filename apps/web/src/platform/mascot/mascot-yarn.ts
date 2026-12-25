/** Model units: the ball of yarn Dante plays with while the clip `play` runs. */
export const YARN_RADIUS = 0.34;
/** Where the ball waits under the paw, ahead of Dante. */
const HELD = 2.02;
/** Frame and distance ahead of Dante, in time with the paw. */
const TAPS: readonly (readonly [frame: number, ahead: number])[] = [
  [50, 2.02],
  [60, 2.02],
  [65, 2.1],
  [73, 2.0],
  [80, 2.02],
  [94, 2.02],
  [106, 1.9],
  [119, 2.02],
  [132, 1.9],
  [145, 2.01],
  [157, 2.02],
];

/** How far ahead of Dante the ball is; it comes from `edge` and leaves there. */
export function yarnAhead(frame: number, edge: number): number {
  if (frame <= 44) {
    return 2.06 + (edge - 2.06) * (1 - frame / 44) ** 2;
  }
  if (frame <= 50) {
    return 2.06 - 0.04 * ((frame - 44) / 6);
  }
  if (frame >= 157) {
    const x = Math.min(1, (frame - 157) / 47);
    return HELD + (edge - HELD) * (1 - (1 - x) ** 1.5);
  }
  const next = TAPS.findIndex(([at]) => at > frame);
  const [fromFrame, fromAhead] = TAPS[next - 1] ?? [50, HELD];
  const [toFrame, toAhead] = TAPS[next] ?? [157, HELD];
  const x = (frame - fromFrame) / (toFrame - fromFrame);
  return fromAhead + (toAhead - fromAhead) * x * x * (3 - 2 * x);
}

/** Radians: the ball rolls on the ground without slipping. */
export function yarnTurn(ahead: number): number {
  return (ahead - HELD) / YARN_RADIUS;
}
