import { createContext } from 'react';
import { createWebFetch } from '../../platform/api/web-fetch';

import type { ActivityEditSettings } from './remote-activity-edit-settings';

type Read<T> = (
  ref: string,
  generation: string | number | Event,
  signal: AbortSignal,
  load: (signal: AbortSignal) => Promise<T>,
) => Promise<T>;

type CardReads = {
  snapshot: Read<ActivityEditSettings>;
  structure: Read<unknown>;
  marks: Read<boolean | null>;
};

// Only sibling interval cards in the same Timeline commit share work.
// Drop the lookup before the next task, even if the request is still in
// flight. A later mount or invalidation must start a fresh read.
function siblingRead<T>(): Read<T> {
  type Entry = {
    generation: string | number | Event;
    controller: AbortController;
    result: Promise<T>;
    readers: number;
  };
  const pending = new Map<string, Entry>();
  return (ref, generation, signal, load) => {
    const existing = pending.get(ref);
    const start = () => {
      const controller = new AbortController();
      const entry = {
        generation,
        controller,
        result: load(controller.signal),
        readers: 0,
      };
      pending.set(ref, entry);
      queueMicrotask(() => {
        if (pending.get(ref) === entry) pending.delete(ref);
      });
      return entry;
    };
    const entry =
      existing?.generation === generation && !existing.controller.signal.aborted
        ? existing
        : start();
    entry.readers++;
    const release = () => {
      if (--entry.readers === 0) entry.controller.abort();
    };
    signal.addEventListener('abort', release, { once: true });
    return entry.result.finally(() =>
      signal.removeEventListener('abort', release),
    );
  };
}

// A single open Inspector owns these two lookups. Share only raw JSON
// during sibling mount effects. Eligibility and display parse independently.
export function createInspectorSessionReads() {
  const resource = (suffix: 'children' | 'sessions') => {
    const share = siblingRead<unknown>();
    return (ref: string, signal: AbortSignal) =>
      share(ref, 'mount', signal, async (sharedSignal) => {
        const response = await createWebFetch(globalThis.fetch)(
          `/api/v1/temporal/activities/${encodeURIComponent(ref)}/${suffix}`,
          { signal: sharedSignal, cache: 'no-store' },
        );
        if (!response.ok)
          throw new Error(`Activity read rejected (${response.status}).`);
        return response.json() as Promise<unknown>;
      });
  };
  return { structure: resource('children'), sessions: resource('sessions') };
}

export type InspectorSessionReads = ReturnType<
  typeof createInspectorSessionReads
>;

export function createActivityCardReads(): CardReads {
  return {
    snapshot: siblingRead(),
    structure: siblingRead(),
    marks: siblingRead(),
  };
}

function direct<T>(
  _ref: string,
  _generation: string | number | Event,
  signal: AbortSignal,
  load: (signal: AbortSignal) => Promise<T>,
) {
  return load(signal);
}
export const ActivityCardReadsContext = createContext<CardReads>({
  snapshot: direct,
  structure: direct,
  marks: direct,
});
