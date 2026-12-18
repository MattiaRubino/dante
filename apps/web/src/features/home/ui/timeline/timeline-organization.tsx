import { replaceEqualDeep } from '@tanstack/react-query';
import {
  createContext,
  type ReactNode,
  useContext,
  useRef,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from 'react';

import {
  createRemoteTemporalOrganizationDataSource,
  TemporalOrganizationError,
  type OrganizationSnapshot,
  type LifeArea,
} from '../../../temporal/remote-organization';
import { subscribeTemporalTimelineInvalidation } from '../../../temporal/timeline-invalidation';
import type { TemporalTimelineItem } from '../../../temporal/timeline-read';
import type { TimelineGroup } from './model/timeline-types';

export const LEGACY_UNASSIGNED_GROUP = 'legacy-unassigned';

/** An Event Occurrence's explicit local area beats the source assignment.
 * A local null is not absence: it removes the inherited Life Area.
 */
export function canonicalItemLifeAreaGroup(
  item: TemporalTimelineItem,
  assignments: ReadonlyMap<string, string | null>,
): string {
  if (
    ((item.kind === 'scheduled_occurrence' ||
      item.kind === 'expected_occurrence') &&
      item.sourceKind === 'event' &&
      item.lifeAreaOverridePresent) ||
    (item.kind === 'scheduled_event' && item.lifeAreaOverridePresent)
  ) {
    return item.lifeAreaOverrideRef ?? LEGACY_UNASSIGNED_GROUP;
  }
  if (
    (((item.kind === 'scheduled_occurrence' ||
      item.kind === 'expected_occurrence') &&
      item.sourceKind === 'event') ||
      item.kind === 'scheduled_event') &&
    item.seriesLifeAreaPresent
  ) {
    return item.seriesLifeAreaRef ?? LEGACY_UNASSIGNED_GROUP;
  }
  const key =
    item.kind === 'scheduled_activity'
      ? `activity:${item.activityRef}`
      : item.kind === 'scheduled_event'
        ? `event:${item.eventRef}`
        : `${item.sourceKind}:${item.sourceNativeRef}`;
  return assignments.get(key) ?? LEGACY_UNASSIGNED_GROUP;
}

export function canonicalOrganizationGroups(
  snapshot: OrganizationSnapshot,
): readonly TimelineGroup[] {
  const areas = [...snapshot.areas].sort((a, b) => a.sortOrder - b.sortOrder);
  const groups: TimelineGroup[] = areas.map((item) => ({
    id: item.ref,
    label: item.name,
    tone: 'personal',
    organizationRevision: item.revision,
    colorCode: item.colorCode,
    hidden: item.hidden,
    archived: item.archived,
  }));
  // U2 makes unassigned a legitimate actor-local organization state. The
  // group itself remains neutral; accepted item colors stay presentation-only.
  if (snapshot.unassigned.length || snapshot.assignments.length === 0) {
    const itemColorCodes = Object.freeze(
      Object.fromEntries(
        snapshot.unassigned.flatMap((item) =>
          item.colorCode === null
            ? []
            : [[`${item.kind}:${item.itemRef}`, item.colorCode]],
        ),
      ),
    );
    groups.push({
      id: LEGACY_UNASSIGNED_GROUP,
      label: 'Senza Area',
      tone: 'personal',
      itemColorCodes,
    });
  }
  return Object.freeze(groups);
}

/** Match the Activity card color without depending on the currently viewed day. */
export function canonicalActivityPresentationColor(
  activityRef: string,
  groups: readonly TimelineGroup[] | null,
  assignments: ReadonlyMap<string, string | null>,
): string | null {
  const key = `activity:${activityRef}`;
  const groupId = assignments.get(key) ?? LEGACY_UNASSIGNED_GROUP;
  const group = groups?.find((candidate) => candidate.id === groupId);
  if (!group) return null;
  return (
    (groupId === LEGACY_UNASSIGNED_GROUP
      ? group.itemColorCodes?.[key]
      : undefined) ??
    group.colorCode ??
    `var(--dante-timeline-tone-${group.tone})`
  );
}

/** The Timeline and History use one presentation rule for the same item. */
export function canonicalItemPresentationColor(
  item: TemporalTimelineItem,
  groups: readonly TimelineGroup[] | null,
  assignments: ReadonlyMap<string, string | null>,
): string | null {
  const groupId = canonicalItemLifeAreaGroup(item, assignments);
  const group = groups?.find((candidate) => candidate.id === groupId);
  if (!group) return null;
  if (groupId !== LEGACY_UNASSIGNED_GROUP) return group.colorCode ?? null;
  if (
    (item.kind === 'scheduled_event' ||
      ((item.kind === 'scheduled_occurrence' ||
        item.kind === 'expected_occurrence') &&
        item.sourceKind === 'event')) &&
    item.lifeAreaOverridePresent &&
    item.lifeAreaOverrideRef === null
  )
    return null;
  const key =
    item.kind === 'scheduled_activity'
      ? `activity:${item.activityRef}`
      : item.kind === 'scheduled_event'
        ? `event:${item.eventRef}`
        : `${item.sourceKind}:${item.sourceNativeRef}`;
  return group.itemColorCodes?.[key] ?? null;
}

function useOrganizationState(enabled: boolean) {
  const [snapshot, setSnapshot] = useState<OrganizationSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const source = useMemo(
    () => createRemoteTemporalOrganizationDataSource(),
    [],
  );
  const current = useRef<AbortController | null>(null);
  const refresh = useCallback(() => {
    // Invalidate immediately, including the gap before React runs effect cleanup.
    current.current?.abort();
    setRevision((value) => value + 1);
  }, []);

  useEffect(() => {
    if (!enabled) return;
    return subscribeTemporalTimelineInvalidation(refresh);
  }, [enabled, refresh]);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    current.current = controller;
    const { signal } = controller;
    void source.load(signal).then(
      (result) => {
        if (signal.aborted) return;
        // A checkpoint can refresh all six resources without changing any
        // value. Keep the existing projections in that case, and the full
        // decoded response (including revisions) for every actual change.
        setSnapshot((previous) =>
          replaceEqualDeep(previous, result) === previous ? previous : result,
        );
        setError(null);
      },
      (reason: unknown) => {
        if (signal.aborted) return;
        if (
          reason instanceof TemporalOrganizationError &&
          (reason.status === 401 || reason.status === 403)
        ) {
          setSnapshot(null);
        }
        setError(
          reason instanceof Error
            ? reason.message
            : 'Organizzazione non disponibile.',
        );
      },
    );
    return () => {
      controller.abort();
      current.current = null;
    };
  }, [enabled, revision, source]);

  // Project only an acknowledged color onto the exact Area edited here.
  // Never synthesize revisions. The canonical reload still replaces this view.
  const showSavedColor = useCallback(
    (
      previous: Pick<LifeArea, 'ref' | 'revision' | 'colorCode'>,
      colorCode: string,
    ) => {
      setSnapshot((value) => {
        if (!value) return value;
        const area = value.areas.find((item) => item.ref === previous.ref);
        if (
          !area ||
          area.revision !== previous.revision ||
          area.colorCode !== previous.colorCode
        )
          return value;
        return {
          ...value,
          areas: value.areas.map((item) =>
            item === area ? { ...item, colorCode } : item,
          ),
        };
      });
    },
    [],
  );

  return useMemo(
    () => ({ snapshot, error, source, refresh, showSavedColor }) as const,
    [snapshot, error, source, refresh, showSavedColor],
  );
}

const OrganizationContext = createContext<ReturnType<
  typeof useOrganizationState
> | null>(null);

export function TimelineOrganizationProvider({
  children,
}: Readonly<{ children: ReactNode }>) {
  const organization = useOrganizationState(true);
  return (
    <OrganizationContext.Provider value={organization}>
      {children}
    </OrganizationContext.Provider>
  );
}

export function useTimelineOrganization(enabled: boolean) {
  const shared = useContext(OrganizationContext);
  // A standalone surface retains its own lifetime. Prototype Timeline stays disabled.
  const standalone = useOrganizationState(enabled && shared === null);
  return enabled && shared !== null ? shared : standalone;
}

export function useSavedAreaColor() {
  return useContext(OrganizationContext)?.showSavedColor;
}
