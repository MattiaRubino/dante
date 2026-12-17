import { useEffect, useState } from 'react';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';

type Snapshot<T> = Readonly<{ key: string; value: T | null; failed: boolean }>;

/** Keep the last accepted value only for the same subject. A superseded
 * read cannot publish either its value or its failure after invalidation. */
export function useTimelineSnapshot<T>(
  key: string,
  load: () => Promise<T>,
  // Occurrences keep distinct snapshots but share their source Event's
  // deletion notification filter while the Inspector is still mounted.
  parentKey?: string,
) {
  const [snapshot, setSnapshot] = useState<Snapshot<T> | null>(null);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let current = true;
    const unsubscribe = subscribeTemporalTimelineInvalidation(
      () => {
        // Discard a pending result immediately, but only issue a replacement
        // read if this subject survives the save's React commit.
        current = false;
        setRevision((value) => value + 1);
      },
      key,
      parentKey,
    );
    void load().then(
      (value) => {
        if (current) setSnapshot({ key, value, failed: false });
      },
      () => {
        if (!current) return;
        setSnapshot((previous) => ({
          key,
          value: previous?.key === key ? previous.value : null,
          failed: true,
        }));
      },
    );
    return () => {
      current = false;
      unsubscribe();
    };
  }, [key, load, parentKey, revision]);
  return snapshot?.key === key ? snapshot : null;
}
