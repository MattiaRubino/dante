export type TemporalTimelineInvalidationListener = () => void;

type IncludeReader = (key?: string) => boolean;
type Listener = (include?: IncludeReader) => void;
const listeners = new Set<Listener>();

function subscribe(
  group: Set<Listener>,
  listener: () => void,
  subjectKey?: string,
  parentKey?: string,
) {
  const notify: Listener = (include) => {
    // A series and an individual occurrence have different deletion receipts.
    if (!include || (include(subjectKey) && (!parentKey || include(parentKey))))
      listener();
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
  parentKey?: string,
): () => void {
  return subscribe(listeners, listener, subjectKey, parentKey);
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
  kind: 'activity' | 'event' | 'occurrence',
  ref: string,
): void {
  const key = `${kind}:${ref}`;
  notifyReaders((candidate) => candidate !== key);
}

function notifyReaders(include: IncludeReader): void {
  for (const listener of [...listeners]) listener(include);
  for (const listener of [...planningListeners]) listener(include);
}

// The receipt identifies only the selected Activity, not its deleted peers.
// Refresh the window and global panels first. The surface can then notify
// the Activity readers whose identities survived in the accepted window.
export function invalidateDeletedActivitySeries(): void {
  notifyReaders((key) => !key?.startsWith('activity:'));
}

export function refreshRetainedActivityReaders(
  refs: ReadonlySet<string>,
): void {
  notifyReaders(
    (key) =>
      !!key?.startsWith('activity:') && refs.has(key.slice('activity:'.length)),
  );
}
