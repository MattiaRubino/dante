import { createContext } from 'react';
import type { DisplayPreferences } from '@dante/api-client';

export const DisplayContext = createContext<DisplayPreferences | undefined>(
  undefined,
);

// A device can have an older time zone catalog than the one used to save.
export function displayZone(zone: string | null | undefined) {
  if (!zone) return undefined;
  try {
    new Intl.DateTimeFormat('en', { timeZone: zone });
    return zone;
  } catch {
    return undefined;
  }
}
