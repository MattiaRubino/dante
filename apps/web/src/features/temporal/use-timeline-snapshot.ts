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
  useEffect(() => {
    let generation = 0;
    const read = () => {
      const current = ++generation;
      void load().then(
        (value) => {
          if (current === generation)
            setSnapshot({ key, value, failed: false });
        },
        () => {
          if (current !== generation) return;
          setSnapshot((previous) => ({
            key,
            value: previous?.key === key ? previous.value : null,
            failed: true,
          }));
        },
      );
    };
    const unsubscribe = subscribeTemporalTimelineInvalidation(
      read,
      key,
      parentKey,
    );
    read();
    return () => {
      ++generation;
      unsubscribe();
    };
  }, [key, load, parentKey]);
  return snapshot?.key === key ? snapshot : null;
}
