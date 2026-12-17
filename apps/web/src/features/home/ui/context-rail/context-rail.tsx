import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
} from 'react';
import { useTranslation } from 'react-i18next';

import { Temporal } from '@dante/time';
import { TemporalKindMarker } from '../../../temporal-create/ui/temporal-kind-marker';
import { subscribeTemporalTimelineInvalidation } from '../../../temporal/timeline-invalidation';
import {
  canonicalItemPresentationColor,
  canonicalActivityPresentationColor,
  canonicalOrganizationGroups,
  useTimelineOrganization,
} from '../timeline/timeline-organization';
import {
  createContextRailWorkSource,
  type PendingObjectiveWork,
} from './context-rail-work-data-source';
import {
  loadPastWorkCursorPage,
  loadPastWorkPage,
  openPastWork,
  type PastWorkCursor,
  type PastWorkItem,
} from './past-work';
import {
  createResolutionQueueSource,
  type ResolutionItem,
  type ResolutionQueue,
} from './resolution-queue-data-source';
import { REVIEW_QUEUE_INVALIDATED } from './review-events';
import { ActivityReviewCard } from './activity-review-card';
import { ActivitySessionRecordingEditor } from '../timeline/activity-session-recording-editor';
import { detectDeviceTimeZone } from '@dante/time';
import { useOptionalTemporalTimelineRuntime } from '../../../temporal/timeline-runtime-boundary';

export function ContextRail() {
  const { t } = useTranslation('common');
  const runtime = useOptionalTemporalTimelineRuntime();
  const reviewZone =
    runtime?.viewZoneId ??
    (runtime?.state.status === 'ready'
      ? runtime.state.effectiveZoneId
      : null) ??
    detectDeviceTimeZone();
  const source = useMemo(() => createResolutionQueueSource(), []);
  const workSource = useMemo(() => createContextRailWorkSource(), []);
  const [tab, setTab] = useState<'finished' | 'review' | 'objectives'>(
    'review',
  );
  const tabs = ['finished', 'review', 'objectives'] as const;
  const touchStart = useRef<{ x: number; y: number } | null>(null);
  const [past, setPast] = useState<readonly PastWorkItem[] | null>(null);
  const [pastInput, setPastInput] = useState('');
  const [pastQuery, setPastQuery] = useState('');
  const [pastLoadMore, setPastLoadMore] = useState(0);
  const [pastHasMore, setPastHasMore] = useState(true);
  const [pastRevision, setPastRevision] = useState(0);
  const [pastError, setPastError] = useState<string | null>(null);
  const [pastLoading, setPastLoading] = useState(false);
  const visiblePast = useMemo(
    () =>
      past?.filter(({ item }) =>
        item.title.toLocaleLowerCase('it-IT').includes(pastQuery),
      ),
    [past, pastQuery],
  );
  const pastCursorRef = useRef<PastWorkCursor | null>(null);
  const pastLoadedRef = useRef<readonly PastWorkItem[]>([]);
  const pastKeyRef = useRef('');
  const pastPagingRef = useRef(false);
  const pastExhaustedRef = useRef(false);
  const pastListRef = useRef<HTMLDivElement>(null);
  const pastTailRef = useRef<HTMLDivElement>(null);
  const requestPastPage = useCallback(() => {
    if (pastPagingRef.current || pastExhaustedRef.current) return;
    pastPagingRef.current = true;
    setPastLoadMore((value) => value + 1);
  }, []);
  const organization = useTimelineOrganization(true);
  const areas = useMemo(
    () =>
      organization.snapshot
        ? canonicalOrganizationGroups(organization.snapshot)
        : [],
    [organization.snapshot],
  );
  const assignments = useMemo(
    () =>
      new Map(
        organization.snapshot?.assignments.map((item) => [
          `${item.kind}:${item.itemRef}`,
          item.areaRef,
        ]) ?? [],
      ),
    [organization.snapshot],
  );
  const [objectives, setObjectives] = useState<
    readonly PendingObjectiveWork[] | null
  >(null);
  const [workError, setWorkError] = useState<string | null>(null);
  const [objectiveQuery, setObjectiveQuery] = useState('');
  const workEpoch = useRef(0);
  const opening = useRef<AbortController | null>(null);
  useEffect(() => () => opening.current?.abort(), [tab]);
  const openObjective = async (
    work: PendingObjectiveWork,
    button: HTMLButtonElement,
  ) => {
    opening.current?.abort();
    const request = new AbortController();
    opening.current = request;
    setWorkError(null);
    try {
      // The server provides the final occupied date. Resolve just that
      // date first, retaining the original range for a moved placement.
      const date = Temporal.PlainDate.from(work.view_date);
      const matches = ({ item }: PastWorkItem) =>
        item.scheduleRef === work.schedule_ref &&
        (item.kind === 'scheduled_activity'
          ? work.subject_kind === 'activity' &&
            item.activityRef === work.subject_ref
          : item.kind === 'scheduled_event'
            ? work.subject_kind === 'event' &&
              item.eventRef === work.subject_ref
            : work.subject_kind === 'occurrence' &&
              item.occurrenceRef === work.subject_ref);
      let entry = (
        await loadPastWorkPage(
          date.add({ days: 1 }).toString(),
          request.signal,
          1,
        )
      ).find(matches);
      if (request.signal.aborted || !button.isConnected) return;
      if (!entry) {
        entry = (
          await loadPastWorkPage(
            date.add({ days: 2 }).toString(),
            request.signal,
          )
        ).find(matches);
        if (request.signal.aborted || !button.isConnected) return;
      }
      if (!entry) throw new Error();
      openPastWork(entry.item, button);
    } catch {
      if (!request.signal.aborted)
        setWorkError('Elemento non disponibile. Aggiorna gli Obiettivi.');
    }
  };
  const objectiveOwners = useMemo(() => {
    const owners = new Map<string, PendingObjectiveWork[]>();
    for (const objective of objectives ?? []) {
      const key = `${objective.subject_kind}:${objective.subject_ref}`;
      owners.set(key, [...(owners.get(key) ?? []), objective]);
    }
    const filter = objectiveQuery.trim().toLocaleLowerCase();
    return [...owners.entries()]
      .filter(([, items]) =>
        items.some((item) =>
          [item.subject_title, item.label].some((label) =>
            label.toLocaleLowerCase().includes(filter),
          ),
        ),
      )
      .map(([key, items]) => ({ key, items }));
  }, [objectives, objectiveQuery]);
  const [queue, setQueue] = useState<ResolutionQueue | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [reviewQuery, setReviewQuery] = useState('');
  const [reviewEditor, setReviewEditor] = useState<{
    ref: string;
    title: string;
    opener: HTMLElement;
  } | null>(null);
  const reviewSearch = useRef<HTMLInputElement>(null);
  const [reviewNames, setReviewNames] = useState<Record<string, string>>({});
  const rememberReviewNames = useCallback((ref: string, names: string) => {
    setReviewNames((current) =>
      current[ref] === names ? current : { ...current, [ref]: names },
    );
  }, []);
  const requestEpoch = useRef(0);
  const reviewGroups = useMemo(() => {
    const groups = new Map<string, ResolutionItem[]>();
    for (const item of queue?.items ?? []) {
      if (
        item.reasonCode !== 'session_unstarted' ||
        item.subjectKind !== 'activity'
      )
        continue;
      const key = item.subjectRef;
      groups.set(key, [...(groups.get(key) ?? []), item]);
    }
    return [...groups.entries()].map(([key, items]) => ({ key, items }));
  }, [queue]);
  const visibleReviewGroups = reviewGroups.filter(({ items }) =>
    items
      .map((item) => `${item.title} ${item.summary}`)
      .concat(reviewNames[items[0]!.subjectRef] ?? '')
      .join(' ')
      .toLocaleLowerCase('it-IT')
      .includes(reviewQuery.trim().toLocaleLowerCase('it-IT')),
  );
  const openReviewEditor = (ref: string, title: string, opener: HTMLElement) =>
    setReviewEditor({ ref, title, opener });
  const closeReviewEditor = () => {
    const opener = reviewEditor?.opener;
    setReviewEditor(null);
    requestAnimationFrame(() => {
      if (opener?.isConnected) opener.focus();
      else reviewSearch.current?.focus();
    });
  };

  const refresh = useCallback(
    (signal?: AbortSignal) => {
      const epoch = ++requestEpoch.current;
      void source
        .list(signal)
        .then((next) => {
          if (epoch !== requestEpoch.current || signal?.aborted) return;
          setQueue(next);
          setError(null);
        })
        .catch((reason: unknown) => {
          if (signal?.aborted || epoch !== requestEpoch.current) return;
          setError(
            reason instanceof Error
              ? reason.message
              : 'Da risolvere non disponibile.',
          );
        });
    },
    [source],
  );

  const refreshWork = useCallback(
    (signal?: AbortSignal) => {
      const current = ++workEpoch.current;
      void workSource
        .listObjectives(signal)
        .then((pending) => {
          if (signal?.aborted || workEpoch.current !== current) return;
          setObjectives(pending);
          setWorkError(null);
        })
        .catch((reason: unknown) => {
          if (signal?.aborted || workEpoch.current !== current) return;
          setWorkError(
            reason instanceof Error
              ? reason.message
              : 'Riepilogo non disponibile.',
          );
        });
    },
    [workSource],
  );

  // A single save can notify the Timeline and then the rail from the
  // Inspector's promise continuation. Invalidate old responses immediately
  // and start one fresh pair after those notifications have settled.
  const scheduledRead = useRef<number | null>(null);
  const ownerRecorded = useCallback(() => {
    if (scheduledRead.current !== null) return;
    ++requestEpoch.current;
    ++workEpoch.current;
    scheduledRead.current = window.setTimeout(() => {
      scheduledRead.current = null;
      refresh();
      refreshWork();
    }, 0);
  }, [refresh, refreshWork]);

  useEffect(() => {
    const controller = new AbortController();
    refresh(controller.signal);
    refreshWork(controller.signal);
    return () => {
      controller.abort();
      if (scheduledRead.current !== null) {
        window.clearTimeout(scheduledRead.current);
        scheduledRead.current = null;
      }
    };
  }, [refresh, refreshWork]);

  useEffect(
    () =>
      subscribeTemporalTimelineInvalidation(() => {
        setPastRevision((value) => value + 1);
        ownerRecorded();
      }),
    [ownerRecorded],
  );

  useEffect(() => {
    const timeout = window.setTimeout(
      () => setPastQuery(pastInput.trim().toLocaleLowerCase('it-IT')),
      180,
    );
    return () => window.clearTimeout(timeout);
  }, [pastInput]);

  useEffect(() => {
    if (tab !== 'finished') return;
    const controller = new AbortController();
    const key = `${pastRevision}:${pastQuery}`;
    const changed = pastKeyRef.current !== key;
    const oldQuery = pastKeyRef.current.split(':').slice(1).join(':');
    const previousMatches = pastLoadedRef.current.filter(({ item }) =>
      item.title.toLocaleLowerCase('it-IT').includes(pastQuery),
    ).length;
    const target = changed
      ? oldQuery === pastQuery
        ? Math.max(pastQuery ? 12 : 40, previousMatches)
        : pastQuery
          ? 12
          : 40
      : previousMatches + (pastQuery ? 12 : 40);
    if (changed) {
      pastPagingRef.current = false;
      pastExhaustedRef.current = false;
      pastKeyRef.current = key;
      pastCursorRef.current = null;
      pastLoadedRef.current = [];
    }
    void (async () => {
      await Promise.resolve();
      if (controller.signal.aborted) return;
      if (changed) {
        setPastHasMore(true);
        if (oldQuery !== pastQuery) setPast([]);
      }
      setPastLoading(true);
      let cursor = pastCursorRef.current;
      let loaded = [...pastLoadedRef.current];
      // A query keeps advancing the owner-scoped cursor until there are
      // matches to display. Empty matches never mean "no older history".
      do {
        const page = await loadPastWorkCursorPage(cursor, controller.signal);
        if (controller.signal.aborted) return;
        const unique = new Map(
          [...loaded, ...page.items].map((entry) => [
            entry.item.scheduleRef,
            entry,
          ]),
        );
        loaded = [...unique.values()].sort(
          (a, b) =>
            b.endedAt.localeCompare(a.endedAt) ||
            b.item.scheduleRef.localeCompare(a.item.scheduleRef),
        );
        cursor = page.next;
        pastCursorRef.current = cursor;
        pastExhaustedRef.current = cursor === null;
        pastLoadedRef.current = loaded;
        setPast(loaded);
        setPastHasMore(cursor !== null);
        setPastError(null);
      } while (
        cursor &&
        loaded.filter(({ item }) =>
          item.title.toLocaleLowerCase('it-IT').includes(pastQuery),
        ).length < target
      );
    })()
      .catch((reason: unknown) => {
        if (controller.signal.aborted) return;
        setPastError(
          reason instanceof Error
            ? reason.message
            : 'Cronologia non disponibile.',
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setPastLoading(false);
          pastPagingRef.current = false;
        }
      });
    return () => controller.abort();
  }, [pastLoadMore, pastQuery, pastRevision, tab]);

  useEffect(() => {
    const root = pastListRef.current;
    const tail = pastTailRef.current;
    if (
      tab !== 'finished' ||
      !root ||
      !tail ||
      !pastHasMore ||
      pastLoading ||
      typeof IntersectionObserver === 'undefined'
    )
      return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting && !pastError) requestPastPage();
      },
      { root, rootMargin: '180px' },
    );
    observer.observe(tail);
    return () => observer.disconnect();
  }, [tab, pastHasMore, pastLoading, past, pastError, requestPastPage]);

  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === 'visible') {
        ownerRecorded();
        setPastRevision((value) => value + 1);
      }
    };
    window.addEventListener('focus', onVisible);
    window.addEventListener('dante:session-changed', onVisible);
    window.addEventListener(REVIEW_QUEUE_INVALIDATED, onVisible);
    document.addEventListener('visibilitychange', onVisible);
    const interval = window.setInterval(onVisible, 60_000);
    return () => {
      window.removeEventListener('focus', onVisible);
      window.removeEventListener('dante:session-changed', onVisible);
      window.removeEventListener(REVIEW_QUEUE_INVALIDATED, onVisible);
      document.removeEventListener('visibilitychange', onVisible);
      window.clearInterval(interval);
    };
  }, [ownerRecorded]);
  return (
    <aside
      className="home-context-rail"
      data-home-region="context-rail"
      aria-label={t(($) => $.common.home.contextRail.label)}
    >
      <section className="home-resolution-panel" data-home-context="resolution">
        <header className="home-context-heading">
          <div>
            <h2>Attività e risultati</h2>
          </div>
          <span
            className="home-resolution-count"
            aria-label={
              tab === 'review'
                ? `${reviewGroups.length} elementi da registrare`
                : tab === 'finished'
                  ? `${past?.length ?? 0} elementi caricati in Cronologia`
                  : `${objectives?.length ?? 0} Obiettivi da compilare`
            }
          >
            {tab === 'review'
              ? queue
                ? reviewGroups.length
                : '…'
              : tab === 'finished'
                ? (past?.length ?? '…')
                : (objectives?.length ?? '…')}
          </span>
        </header>
        <div
          role="tablist"
          aria-label="Pagine attività e risultati"
          className="home-resolution-tabs"
        >
          {tabs.map((value) => (
            <button
              key={value}
              type="button"
              role="tab"
              id={`home-work-tab-${value}`}
              aria-selected={tab === value}
              aria-controls="home-work-tabpanel"
              className={tab === value ? 'is-active' : ''}
              onClick={() => {
                setTab(value);
              }}
              onKeyDown={(event) => {
                if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')
                  return;
                event.preventDefault();
                const offset = event.key === 'ArrowRight' ? 1 : -1;
                const target =
                  tabs[
                    (tabs.indexOf(tab) + offset + tabs.length) % tabs.length
                  ];
                setTab(target ?? tab);
                document.getElementById(`home-work-tab-${target}`)?.focus();
              }}
            >
              {value === 'finished'
                ? 'Cronologia'
                : value === 'review'
                  ? 'Da registrare'
                  : 'Obiettivi'}
            </button>
          ))}
        </div>

        <div className="home-past-toolbar">
          <input
            type="search"
            aria-label={
              tab === 'finished'
                ? 'Cerca nella Cronologia'
                : tab === 'objectives'
                  ? 'Cerca negli Obiettivi'
                  : 'Cerca in Da registrare'
            }
            ref={tab === 'review' ? reviewSearch : undefined}
            placeholder={
              tab === 'finished'
                ? 'Cerca nella Cronologia…'
                : tab === 'objectives'
                  ? 'Cerca negli Obiettivi'
                  : 'Cerca in Da registrare…'
            }
            value={
              tab === 'finished'
                ? pastInput
                : tab === 'objectives'
                  ? objectiveQuery
                  : reviewQuery
            }
            onChange={(event) =>
              tab === 'finished'
                ? setPastInput(event.target.value)
                : tab === 'objectives'
                  ? setObjectiveQuery(event.target.value)
                  : setReviewQuery(event.target.value)
            }
          />
          <button
            type="button"
            aria-label={
              tab === 'finished'
                ? 'Aggiorna Cronologia'
                : tab === 'objectives'
                  ? 'Aggiorna Obiettivi'
                  : 'Aggiorna Da registrare'
            }
            title={
              tab === 'finished'
                ? 'Aggiorna Cronologia'
                : tab === 'objectives'
                  ? 'Aggiorna Obiettivi'
                  : 'Aggiorna Da registrare'
            }
            aria-busy={
              tab === 'finished'
                ? pastLoading
                : tab === 'objectives'
                  ? objectives === null
                  : queue === null
            }
            onClick={() =>
              tab === 'finished'
                ? setPastRevision((value) => value + 1)
                : tab === 'objectives'
                  ? refreshWork()
                  : refresh()
            }
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path d="M20 11a8 8 0 1 1-2.3-5.7M20 4v5h-5" />
            </svg>
          </button>
        </div>
        <div
          className="home-resolution-list"
          ref={pastListRef}
          id="home-work-tabpanel"
          role="tabpanel"
          aria-labelledby={`home-work-tab-${tab}`}
          onScroll={(event) => {
            if (tab !== 'finished' || pastLoading || !pastHasMore || pastError)
              return;
            const node = event.currentTarget;
            if (node.scrollHeight - node.scrollTop - node.clientHeight < 180)
              requestPastPage();
          }}
          onTouchStart={(event) => {
            const touch = event.touches[0];
            if (touch)
              touchStart.current = { x: touch.clientX, y: touch.clientY };
          }}
          onTouchEnd={(event) => {
            const origin = touchStart.current;
            const touch = event.changedTouches[0];
            touchStart.current = null;
            if (!origin || !touch) return;
            const dx = touch.clientX - origin.x;
            const dy = touch.clientY - origin.y;
            if (Math.abs(dx) <= 65 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
            const offset = dx < 0 ? 1 : -1;
            setTab(
              tabs[(tabs.indexOf(tab) + offset + tabs.length) % tabs.length] ??
                tab,
            );
          }}
        >
          {tab === 'review' ? (
            <>
              {error ? (
                <p role="alert">
                  {error}{' '}
                  <button type="button" onClick={() => refresh()}>
                    Riprova
                  </button>
                </p>
              ) : null}
              {queue === null && error === null ? <p>Caricamento…</p> : null}
              {queue && reviewGroups.length === 0 ? (
                <p className="home-resolution-empty">
                  Niente da registrare per ora.
                </p>
              ) : null}
              {queue &&
              reviewGroups.length > 0 &&
              visibleReviewGroups.length === 0 ? (
                <p className="home-resolution-empty">
                  Nessun elemento trovato.
                </p>
              ) : null}
              {reviewGroups.map(({ key, items }) => (
                <ActivityReviewCard
                  key={key}
                  items={items}
                  hidden={
                    !visibleReviewGroups.some((group) => group.key === key)
                  }
                  onSessionNames={rememberReviewNames}
                  accent={canonicalActivityPresentationColor(
                    items[0]!.subjectRef,
                    areas,
                    assignments,
                  )}
                  timeZone={reviewZone}
                  onOpen={openReviewEditor}
                  onResolved={ownerRecorded}
                />
              ))}
            </>
          ) : tab === 'finished' ? (
            <>
              {pastError && (
                <p role="alert">
                  {pastError}{' '}
                  <button
                    type="button"
                    onClick={() => setPastRevision((value) => value + 1)}
                  >
                    Riprova
                  </button>
                </p>
              )}
              {visiblePast?.length === 0 && !pastLoading && !pastHasMore && (
                <p className="home-resolution-empty">
                  Nessun elemento trovato.
                </p>
              )}
              {visiblePast?.map(({ item, label }) => {
                const kind =
                  item.kind === 'scheduled_event' ||
                  (item.kind === 'scheduled_occurrence' &&
                    item.sourceKind === 'event')
                    ? 'event'
                    : 'activity';
                const color = canonicalItemPresentationColor(
                  item,
                  areas,
                  assignments,
                );
                return (
                  <article
                    key={item.scheduleRef}
                    className={`home-past-card home-past-card--${kind}`}
                    style={
                      {
                        '--home-past-accent': color ?? '#7F8B9D',
                      } as CSSProperties
                    }
                  >
                    <button
                      type="button"
                      aria-label={`Apri ${kind === 'event' ? 'Evento' : 'Attività'} ${item.title}`}
                      onClick={(event) =>
                        openPastWork(item, event.currentTarget)
                      }
                    >
                      <span className="home-past-card__title">
                        <TemporalKindMarker kind={kind} />
                        <strong>{item.title}</strong>
                      </span>
                      <span className="home-past-card__time">{label}</span>
                    </button>
                  </article>
                );
              })}
              <div
                ref={pastTailRef}
                className="home-past-tail"
                aria-hidden="true"
              />
              {pastLoading && (
                <span
                  className="home-past-progress"
                  role="status"
                  aria-label="Aggiornamento Cronologia in corso"
                />
              )}
            </>
          ) : (
            <>
              {workError && <p role="alert">{workError}</p>}
              {objectives === null && !workError && <p>Caricamento…</p>}
              {objectiveOwners.length === 0 && objectives !== null && (
                <p className="home-resolution-empty">
                  Nessun Obiettivo da compilare.
                </p>
              )}
              {objectiveOwners.map(({ key, items }) => (
                <article
                  className="home-resolution-card home-past-card"
                  key={key}
                >
                  <button
                    type="button"
                    aria-label={'Apri obiettivi di ' + items[0]?.subject_title}
                    onClick={(event) => {
                      if (items[0])
                        void openObjective(items[0], event.currentTarget);
                    }}
                  >
                    <span className="home-past-card__title">
                      <strong>{items[0]?.subject_title}</strong>
                    </span>
                    <span className="home-past-card__time">
                      {items[0]?.view_date} ·{' '}
                      {items.length === 1
                        ? '1 obiettivo'
                        : items.length + ' obiettivi'}
                    </span>
                    {items.map((item) => (
                      <span key={item.objective_ref}>
                        <span>{item.label}</span>
                        {item.draft_revision !== null && (
                          <>
                            {' '}
                            · <small>Bozza salvata</small>
                          </>
                        )}
                      </span>
                    ))}
                  </button>
                </article>
              ))}
            </>
          )}
        </div>
      </section>
      <div className="home-create-panel-host" data-home-context-create-host />
      {reviewEditor ? (
        <ActivitySessionRecordingEditor
          activityRef={reviewEditor.ref}
          activityTitle={reviewEditor.title}
          timeZone={reviewZone}
          onClose={closeReviewEditor}
          onSaved={() => {
            closeReviewEditor();
            ownerRecorded();
          }}
        />
      ) : null}
    </aside>
  );
}
