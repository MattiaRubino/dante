import { Temporal } from '@dante/time';
import { act, cleanup, renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';
import type { TemporalTimelineItem } from '../../../temporal/timeline-read';

import type { OrganizationSnapshot } from '../../../temporal/remote-organization';
import {
  canonicalActivityPresentationColor,
  canonicalOrganizationGroups,
  canonicalItemLifeAreaGroup,
  canonicalItemPresentationColor,
  LEGACY_UNASSIGNED_GROUP,
  TimelineOrganizationProvider,
  useTimelineOrganization,
} from './timeline-organization';

const AREA_REF = '0199a8c0-6e71-7bc0-8ad0-a2f403f5617d';
const UNASSIGNED_REF = '0199a8c0-6e73-7bc0-8ad0-a2f403f5617d';

function snapshot(
  overrides: Partial<OrganizationSnapshot> = {},
): OrganizationSnapshot {
  return {
    areas: [
      {
        ref: AREA_REF,
        name: 'Lavoro',
        revision: 1,
        sortOrder: 0,
        archived: false,
        hidden: true,
        iconCode: null,
        colorCode: '#F4C95D',
      },
    ],
    assignments: [
      {
        kind: 'event',
        itemRef: '0199a8c0-6e72-7bc0-8ad0-a2f403f5617d',
        areaRef: AREA_REF,
        revision: 1,
      },
    ],
    unassigned: [],
    tags: [],
    tagEdges: [],
    ...overrides,
  };
}

describe('Timeline organization groups', () => {
  it('shares the exact Event/Activity border color with the chronology, respecting an explicit removed Area', () => {
    const eventRef = snapshot().assignments[0]!.itemRef;
    const assignments = new Map([[`event:${eventRef}`, AREA_REF]]);
    const groups = canonicalOrganizationGroups(snapshot());
    const item = {
      kind: 'scheduled_event',
      eventRef,
    } as TemporalTimelineItem;
    expect(canonicalItemPresentationColor(item, groups, assignments)).toBe(
      '#F4C95D',
    );
    expect(
      canonicalItemPresentationColor(
        {
          ...item,
          lifeAreaOverridePresent: true,
          lifeAreaOverrideRef: null,
        } as TemporalTimelineItem,
        groups,
        assignments,
      ),
    ).toBeNull();
  });
  it('retains canonical Life Area revision/color metadata without manufacturing Personal', () => {
    expect(canonicalOrganizationGroups(snapshot())).toEqual([
      {
        id: AREA_REF,
        label: 'Lavoro',
        tone: 'personal',
        organizationRevision: 1,
        colorCode: '#F4C95D',
        hidden: true,
        archived: false,
      },
    ]);
  });

  it('recolors the shared Life Area group for Activity and Event cards', () => {
    const current = snapshot({
      areas: [{ ...snapshot().areas[0]!, revision: 2, colorCode: '#33B679' }],
      assignments: [
        ...snapshot().assignments,
        {
          kind: 'activity',
          itemRef: UNASSIGNED_REF,
          areaRef: AREA_REF,
          revision: 1,
        },
      ],
    });
    const groups = canonicalOrganizationGroups(current);
    expect(groups.find((group) => group.id === AREA_REF)?.colorCode).toBe(
      '#33B679',
    );
    expect(
      current.assignments.map(
        (assignment) =>
          groups.find((group) => group.id === assignment.areaRef)?.colorCode,
      ),
    ).toEqual(['#33B679', '#33B679']);
  });

  it('gives the Session card the Activity color from its assigned Area or its own unassigned color', () => {
    const assigned = snapshot({
      assignments: [
        {
          kind: 'activity',
          itemRef: UNASSIGNED_REF,
          areaRef: AREA_REF,
          revision: 1,
        },
      ],
    });
    const assignments = new Map(
      assigned.assignments.map((entry) => [
        `${entry.kind}:${entry.itemRef}`,
        entry.areaRef,
      ]),
    );
    expect(
      canonicalActivityPresentationColor(
        UNASSIGNED_REF,
        canonicalOrganizationGroups(assigned),
        assignments,
      ),
    ).toBe('#F4C95D');

    const unassigned = snapshot({
      assignments: [],
      unassigned: [
        {
          kind: 'activity',
          itemRef: UNASSIGNED_REF,
          title: 'Studio',
          colorCode: '#EA5C12',
        },
      ],
    });
    expect(
      canonicalActivityPresentationColor(
        UNASSIGNED_REF,
        canonicalOrganizationGroups(unassigned),
        new Map(),
      ),
    ).toBe('#EA5C12');
    expect(
      canonicalActivityPresentationColor(UNASSIGNED_REF, null, new Map()),
    ).toBeNull();
  });

  // Regression 2026-11-09: "Solo questa istanza" was saved correctly in
  // the Event occurrence but its card still used the recurring source's
  // assigned Life Area (and therefore its old color). These three variants
  // distinguish inheritance, replacement, and explicit removal.
  it('projects an Event occurrence local Life Area instead of the source assignment', () => {
    const eventRef = '0199a8c0-6e72-7bc0-8ad0-a2f403f5617d';
    const areaNew = '0199a8c0-6e74-7bc0-8ad0-a2f403f5617d';
    const assignments = new Map([[`event:${eventRef}`, AREA_REF]]);
    const item = {
      kind: 'scheduled_occurrence',
      occurrenceRef: '0199a8c0-6e75-7bc0-8ad0-a2f403f5617d',
      sourceKind: 'event',
      sourceNativeRef: eventRef,
      title: 'Event solo questa',
      coordinate: null,
      scheduleRef: '0199a8c0-6e76-7bc0-8ad0-a2f403f5617d',
      placementMaterialStateRef: '0199a8c0-6e77-7bc0-8ad0-a2f403f5617d',
      temporalForm: 'date-span',
      startDate: Temporal.PlainDate.from('2026-11-10'),
      endDateExclusive: Temporal.PlainDate.from('2026-11-11'),
    } as const satisfies TemporalTimelineItem;

    expect(canonicalItemLifeAreaGroup(item, assignments)).toBe(AREA_REF);
    expect(
      canonicalItemLifeAreaGroup(
        {
          ...item,
          lifeAreaOverridePresent: true,
          lifeAreaOverrideRef: areaNew,
        },
        assignments,
      ),
    ).toBe(areaNew);
    expect(
      canonicalItemLifeAreaGroup(
        { ...item, lifeAreaOverridePresent: true, lifeAreaOverrideRef: null },
        assignments,
      ),
    ).toBe(LEGACY_UNASSIGNED_GROUP);
  });

  // Regression 2026-11-09: the converted Event's first physical Schedule
  // is represented as "scheduled_event", not "scheduled_occurrence".
  // It must obey the identical local override when "Solo questa" edits it.
  it('projects the converted recurring Event physical-first Schedule override', () => {
    const eventRef = '0199a8c0-6e72-7bc0-8ad0-a2f403f5617d';
    const assignments = new Map([[`event:${eventRef}`, AREA_REF]]);
    const item = {
      kind: 'scheduled_event',
      eventRef,
      scheduleRef: '0199a8c0-6e76-7bc0-8ad0-a2f403f5617d',
      placementMaterialStateRef: '0199a8c0-6e77-7bc0-8ad0-a2f403f5617d',
      title: 'Event prima istanza',
      temporalForm: 'date-span',
      startDate: Temporal.PlainDate.from('2026-11-10'),
      endDateExclusive: Temporal.PlainDate.from('2026-11-11'),
    } as const satisfies TemporalTimelineItem;

    expect(canonicalItemLifeAreaGroup(item, assignments)).toBe(AREA_REF);
    expect(
      canonicalItemLifeAreaGroup(
        { ...item, lifeAreaOverridePresent: true, lifeAreaOverrideRef: null },
        assignments,
      ),
    ).toBe(LEGACY_UNASSIGNED_GROUP);
  });

  it('uses a recurrence segment area for all cards and lets a local exception win', () => {
    const previousArea = '0199a8c0-6e72-7bc0-8ad0-a2f403f5617d';
    const segmentArea = '0199a8c0-6e73-7bc0-8ad0-a2f403f5617d';
    const localArea = '0199a8c0-6e74-7bc0-8ad0-a2f403f5617d';
    const sourceNativeRef = '0199a8c0-6e75-7bc0-8ad0-a2f403f5617d';
    const assignments = new Map([[`event:${sourceNativeRef}`, previousArea]]);
    const item = {
      kind: 'expected_occurrence',
      occurrenceRef: '0199a8c0-6e76-7bc0-8ad0-a2f403f5617d',
      sourceKind: 'event',
      sourceNativeRef,
      title: 'Istanza futura',
      coordinate: {
        familyCode: 'calendar-wall-clock',
        generatedDate: Temporal.PlainDate.from('2026-11-22'),
        generatedWallTime: null,
        clockBasis: 'named-zone',
        zoneId: 'Europe/Rome',
        resolvedAt: null,
      },
      seriesLifeAreaPresent: true,
      seriesLifeAreaRef: segmentArea,
    } as const satisfies TemporalTimelineItem;

    expect(canonicalItemLifeAreaGroup(item, assignments)).toBe(segmentArea);
    expect(
      canonicalItemLifeAreaGroup(
        {
          ...item,
          lifeAreaOverridePresent: true,
          lifeAreaOverrideRef: localArea,
        },
        assignments,
      ),
    ).toBe(localArea);
    expect(
      canonicalItemLifeAreaGroup(
        { ...item, lifeAreaOverridePresent: true, lifeAreaOverrideRef: null },
        assignments,
      ),
    ).toBe(LEGACY_UNASSIGNED_GROUP);
    expect(
      canonicalItemLifeAreaGroup(
        { ...item, seriesLifeAreaRef: null },
        assignments,
      ),
    ).toBe(LEGACY_UNASSIGNED_GROUP);
    expect(
      canonicalItemLifeAreaGroup(
        { ...item, seriesLifeAreaPresent: false, seriesLifeAreaRef: null },
        assignments,
      ),
    ).toBe(previousArea);
  });

  it('keeps unassigned grouping neutral while retaining each item color', () => {
    const groups = canonicalOrganizationGroups(
      snapshot({
        assignments: [],
        unassigned: [
          {
            kind: 'event',
            itemRef: UNASSIGNED_REF,
            title: 'Storico',
            colorCode: '#EA5C12',
          },
        ],
      }),
    );
    expect(groups.at(-1)).toMatchObject({
      id: LEGACY_UNASSIGNED_GROUP,
      label: 'Senza Area',
      itemColorCodes: {
        [`event:${UNASSIGNED_REF}`]: '#EA5C12',
      },
    });
    expect(groups.at(-1)?.colorCode).toBeUndefined();
    expect(groups.some((group) => group.label === 'Personale')).toBe(false);
  });
});

describe('Home organization reads', () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  function useReaders() {
    return [
      useTimelineOrganization(true),
      useTimelineOrganization(true),
    ] as const;
  }

  function catalog() {
    let color = '#F4C95D';
    const fetcher = vi.fn<typeof fetch>((input) =>
      Promise.resolve(
        Response.json(
          input === '/api/v1/temporal/life-areas'
            ? [
                {
                  life_area_ref: AREA_REF,
                  name: 'Lavoro',
                  revision: 1,
                  sort_order: 0,
                  archived: false,
                  hidden: false,
                  icon_code: null,
                  color_code: color,
                },
              ]
            : [],
        ),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    return {
      fetcher,
      changeColor: (value: string) => {
        color = value;
      },
    };
  }

  it('publishes the same six-resource snapshot after mount, invalidation and a Timeline-only refresh', async () => {
    const { fetcher, changeColor } = catalog();
    const view = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    async function check(color: string, count: number) {
      await waitFor(() =>
        expect(
          view.result.current.map(
            (reader) => reader.snapshot?.areas[0]?.colorCode,
          ),
        ).toEqual([color, color]),
      );
      expect(view.result.current[0].snapshot).toBe(
        view.result.current[1].snapshot,
      );
      expect(fetcher).toHaveBeenCalledTimes(count);
      expect(
        fetcher.mock.calls
          .slice(-6)
          .map(([url]) => url)
          .sort(),
      ).toEqual(
        [
          'life-area-assignments',
          'life-area-assignments/unassigned',
          'life-areas',
          'routines',
          'tags',
          'tags/assignments',
        ].map((path) => '/api/v1/temporal/' + path),
      );
    }
    await check('#F4C95D', 6);
    changeColor('#112233');
    act(() => invalidateTemporalTimelineRead());
    await check('#112233', 12);
    changeColor('#ABCDEF');
    act(() => view.result.current[0].refresh());
    await check('#ABCDEF', 18);
  });

  it.each(['success', 'failure'])(
    'ignores a late %s after invalidation even if fetch ignores cancellation',
    async (outcome) => {
      const { fetcher } = catalog();
      let finish!: (response: Response) => void;
      const pending = new Promise<Response>((resolve) => {
        finish = resolve;
      });
      fetcher.mockReturnValueOnce(pending);
      const view = renderHook(useReaders, {
        wrapper: TimelineOrganizationProvider,
      });
      act(() => invalidateTemporalTimelineRead());
      await waitFor(() =>
        expect(view.result.current[0].snapshot?.areas).toHaveLength(1),
      );
      const accepted = view.result.current[0].snapshot;
      await act(async () => {
        finish(
          outcome === 'success'
            ? Response.json([])
            : Response.json({ detail: 'obsolete' }, { status: 503 }),
        );
        await pending;
      });
      for (const reader of view.result.current) {
        expect(reader.snapshot).toBe(accepted);
        expect(reader.error).toBeNull();
      }
      expect(
        fetcher.mock.calls
          .slice(0, 6)
          .every(([, init]) => init?.signal?.aborted),
      ).toBe(true);
      expect(fetcher).toHaveBeenCalledTimes(12);
    },
  );

  it('keeps an identical catalog stable after a fresh read but publishes a revision-only change', async () => {
    const { fetcher } = catalog();
    const view = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    await waitFor(() => expect(view.result.current[0].snapshot).not.toBeNull());
    const original = view.result.current[0].snapshot;
    // Error recovery proves the identical read has finished.
    fetcher.mockResolvedValueOnce(
      Response.json({ detail: 'retry' }, { status: 503 }),
    );
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() => expect(view.result.current[0].error).toBe('retry'));
    act(() => view.result.current[1].refresh());
    await waitFor(() => expect(view.result.current[0].error).toBeNull());
    expect(fetcher).toHaveBeenCalledTimes(18);
    expect(view.result.current[0].snapshot).toBe(original);
    fetcher.mockResolvedValueOnce(
      Response.json([
        {
          life_area_ref: AREA_REF,
          name: 'Lavoro',
          revision: 2,
          sort_order: 0,
          archived: false,
          hidden: false,
          icon_code: null,
          color_code: '#F4C95D',
        },
      ]),
    );
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() =>
      expect(view.result.current[1].snapshot?.areas[0]?.revision).toBe(2),
    );
    expect(view.result.current[0].snapshot).not.toBe(original);
    expect(fetcher).toHaveBeenCalledTimes(24);
  });

  it('retries a failed generation, retains colors on transient failure and drops them on access denial', async () => {
    const { fetcher } = catalog();
    function fail(status: number) {
      fetcher.mockResolvedValueOnce(
        Response.json({ detail: 'error ' + status }, { status }),
      );
    }
    fail(503);
    const view = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    await waitFor(() => expect(view.result.current[0].error).toBe('error 503'));
    act(() => view.result.current[1].refresh());
    await waitFor(() => expect(view.result.current[0].error).toBeNull());
    const loaded = view.result.current[0].snapshot;
    expect(loaded?.areas).toHaveLength(1);
    fail(500);
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() => expect(view.result.current[1].error).toBe('error 500'));
    expect(view.result.current[1].snapshot).toBe(loaded);
    fail(403);
    act(() => invalidateTemporalTimelineRead());
    await waitFor(() => expect(view.result.current[0].error).toBe('error 403'));
    expect(view.result.current[1].snapshot).toBeNull();
  });

  it('keeps the pending read for the remaining reader and releases it with its Home', async () => {
    const { fetcher } = catalog();
    const view = renderHook(
      (enabled: boolean) =>
        [
          useTimelineOrganization(enabled),
          useTimelineOrganization(true),
        ] as const,
      { wrapper: TimelineOrganizationProvider, initialProps: true },
    );
    view.rerender(false);
    await waitFor(() => expect(view.result.current[1].snapshot).not.toBeNull());
    expect(view.result.current[0].snapshot).toBeNull();
    expect(fetcher).toHaveBeenCalledTimes(6);
    view.unmount();
    expect(fetcher.mock.calls.every(([, init]) => init?.signal?.aborted)).toBe(
      true,
    );
    act(() => invalidateTemporalTimelineRead());
    expect(fetcher).toHaveBeenCalledTimes(6);
    const next = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    expect(next.result.current[0].snapshot).toBeNull();
    await waitFor(() => expect(next.result.current[0].snapshot).not.toBeNull());
    expect(fetcher).toHaveBeenCalledTimes(12);
  });

  it('does not repaint a newer or unrelated Area and reconciles the accepted color with the next read', async () => {
    const { changeColor } = catalog();
    const view = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    await waitFor(() =>
      expect(view.result.current[0].snapshot?.areas).toHaveLength(1),
    );
    const area = view.result.current[0].snapshot!.areas[0]!;
    const show = view.result.current[0].showSavedColor;
    act(() => {
      show({ ...area, revision: area.revision - 1 }, '#DEAD00');
      show({ ...area, ref: UNASSIGNED_REF }, '#DEAD00');
    });
    expect(view.result.current[1].snapshot?.areas[0]).toBe(area);
    act(() => show(area, '#ABCDEF'));
    act(() => show(area, '#DEAD00'));
    expect(view.result.current[1].snapshot?.areas[0]).toEqual({
      ...area,
      colorCode: '#ABCDEF',
    });
    changeColor('#112233');
    act(() => view.result.current[1].refresh());
    await waitFor(() =>
      expect(view.result.current[0].snapshot?.areas[0]?.colorCode).toBe(
        '#112233',
      ),
    );
  });

  it('isolates concurrent Homes and keeps standalone prototype reads disabled', async () => {
    const { fetcher, changeColor } = catalog();
    renderHook(() => useTimelineOrganization(false));
    expect(fetcher).not.toHaveBeenCalled();
    const first = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    changeColor('#CCDDEE');
    const second = renderHook(useReaders, {
      wrapper: TimelineOrganizationProvider,
    });
    await waitFor(() =>
      expect(second.result.current[0].snapshot?.areas[0]?.colorCode).toBe(
        '#CCDDEE',
      ),
    );
    expect(first.result.current[1].snapshot?.areas[0]?.colorCode).toBe(
      '#F4C95D',
    );
    expect(fetcher).toHaveBeenCalledTimes(12);
  });
});
