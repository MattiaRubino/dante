export type TemporalTimelineInvalidationListener = () => void;

type Listener = (removedKey?: string) => void;
const listeners = new Set<Listener>();

function subscribe(
  group: Set<Listener>,
  listener: () => void,
  subjectKey?: string,
) {
  const notify: Listener = (removedKey) => {
    if (!removedKey || subjectKey !== removedKey) listener();
  };
  group.add(notify);
  return () => {
    group.delete(notify);
  };
}

/**
 * Frontend read-model invalidation only. This is not a Domain Event, provider
 * event, Schedule history record or canonical mutation receipt.
 */
export function invalidateTemporalTimelineRead(): void {
  for (const listener of [...listeners]) {
    listener();
  }
}

export function subscribeTemporalTimelineInvalidation(
  listener: TemporalTimelineInvalidationListener,
  subjectKey?: string,
): () => void {
  return subscribe(listeners, listener, subjectKey);
}

export type TemporalPlanningInvalidationListener = () => void;

const planningListeners = new Set<Listener>();

export function invalidateTemporalPlanningRead(): void {
  for (const listener of [...planningListeners]) {
    listener();
  }
}

export function subscribeTemporalPlanningInvalidation(
  listener: TemporalPlanningInvalidationListener,
  subjectKey?: string,
): () => void {
  return subscribe(planningListeners, listener, subjectKey);
}

// A confirmed deletion can notify readers before React unmounts the card
// and Inspector. Skip only that subject for this notification, never cache it.
export function invalidateDeletedTemporalSubject(
  kind: 'activity' | 'event',
  ref: string,
): void {
  const key = `${kind}:${ref}`;
  for (const listener of [...listeners]) listener(key);
  for (const listener of [...planningListeners]) listener(key);
}
