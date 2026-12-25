/** Dante walks in profile: any other angle is only held while dragging. */
export const SIDE_VIEW = 90;

const DEGREES_PER_PIXEL = 0.4;
const RETURN_SPEED = 4;

export function draggedView(startView: number, pixels: number): number {
  return startView - pixels * DEGREES_PER_PIXEL;
}

/** Eases back to the profile along the shorter way round. */
export function returningView(view: number, elapsedSeconds: number): number {
  const offset = ((((view - SIDE_VIEW + 180) % 360) + 360) % 360) - 180;
  const remaining = offset * Math.exp(-RETURN_SPEED * elapsedSeconds);
  return Math.abs(remaining) < 0.05 ? SIDE_VIEW : SIDE_VIEW + remaining;
}
