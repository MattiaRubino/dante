import { PlacementWindow } from '@dante/api-client';

// One authoritative instant at each end. Never resolve a wall clock on this device.
export function isPlacementWindow(value: unknown): value is PlacementWindow {
  const parsed = PlacementWindow.safeParse(value);
  if (
    !parsed.success ||
    !value ||
    typeof value !== 'object' ||
    Object.keys(value).length !== 3
  )
    return false;
  const { start, end, zone } = parsed.data;
  if (!(Date.parse(start) < Date.parse(end)) || /^[+-]/.test(zone))
    return false;
  try {
    new Intl.DateTimeFormat('en', { timeZone: zone });
    return true;
  } catch {
    return false;
  }
}
