import {
  createRemoteTemporalSessionCapabilityDataSource,
  type SessionCaptureMode,
} from './remote-session-capability-data-source';

export const defaultActivitySessionSource =
  createRemoteTemporalSessionCapabilityDataSource();
const capabilityReads = new Map<string, Promise<SessionCaptureMode>>();
const capabilityConsumers = new Map<string, number>();

/** A successful read is shared only while this Activity has mounted consumers. */
export function retainActivitySessionCardCapability(
  activityRef: string,
): () => void {
  capabilityConsumers.set(
    activityRef,
    (capabilityConsumers.get(activityRef) ?? 0) + 1,
  );
  let released = false;
  return () => {
    if (released) return;
    released = true;
    const remaining = (capabilityConsumers.get(activityRef) ?? 1) - 1;
    if (remaining === 0) {
      capabilityConsumers.delete(activityRef);
      capabilityReads.delete(activityRef);
    } else {
      capabilityConsumers.set(activityRef, remaining);
    }
  };
}

export function cachedActivitySessionCapability(
  activityRef: string,
): Promise<SessionCaptureMode> {
  // Reads outside a mounted consumer lifetime must not populate this cache.
  if (!capabilityConsumers.has(activityRef))
    return defaultActivitySessionSource.activityMode!(activityRef);
  const existing = capabilityReads.get(activityRef);
  if (existing) return existing;
  const pending: Promise<SessionCaptureMode> =
    defaultActivitySessionSource.activityMode!(activityRef).catch(
      (error: unknown) => {
        // A superseded failure must not evict its replacement.
        if (capabilityReads.get(activityRef) === pending)
          capabilityReads.delete(activityRef);
        throw error;
      },
    );
  capabilityReads.set(activityRef, pending);
  return pending;
}

export function invalidateActivitySessionCardCapability(
  activityRef?: string,
): void {
  if (activityRef === undefined) capabilityReads.clear();
  else capabilityReads.delete(activityRef);
}
