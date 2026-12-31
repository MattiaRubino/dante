import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type {
  AuthenticatedSessionResponse,
  Item,
  MoveCard,
  NotificationQuery,
  Terms,
  Window,
} from '@dante/api-client';
import {
  notificationsApi,
  WatchCapacityError,
  type Action,
  type Cursor,
} from '../model/notifications';
import { BellIcon, CloseIcon } from './icons';
import './notifications.css';

const sections = ['notifications', 'monitoring', 'history'] as const;

function useLabels() {
  const { t, i18n } = useTranslation('common');
  const labels = t(($) => $.common.shell.notifications, {
    returnObjects: true,
  });
  function stamp(iso: string, zone: string) {
    return new Intl.DateTimeFormat(i18n.language, {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: zone,
    }).format(new Date(iso));
  }
  function range(span: Window, zone: string) {
    return stamp(span.start, zone) + ' – ' + stamp(span.end, zone);
  }
  return {
    labels,
    stamp,
    range,
    close: t(($) => $.common.shell.actions.close),
  };
}

function WatchTerms({ terms }: { terms: Terms }) {
  const { labels: l, stamp, range } = useLabels();
  const { span, minutes, cadence, deadline } = terms;
  return (
    <>
      <strong>
        {minutes} {l.minutes}
      </strong>
      <span>{range(span, span.zone)}</span>
      <span>
        {l.every} {cadence} {l.min} · {span.zone}
      </span>
      <span>
        {l.before} {stamp(deadline, span.zone)}
      </span>
    </>
  );
}

type Controls = { busy: boolean; run: (action: Action) => void };

function Mandate({ item, busy, run }: Controls & { item: Item }) {
  const { labels: l, stamp } = useLabels();
  const { zone, state } = item;
  const states = {
    ACTIVE: l.ACTIVE,
    PUBLISHED: l.PUBLISHED,
    EXPIRED: l.EXPIRED,
    STOPPED: l.STOPPED,
    FAILED: l.FAILED,
    REVOKED: l.REVOKED,
  };
  return (
    <article className="notice">
      <b>
        {Object.hasOwn(states, state)
          ? states[state as keyof typeof states]
          : l.UNKNOWN}
      </b>
      <WatchTerms
        terms={{
          span: { ...item.span, zone },
          minutes: item.seconds / 60,
          cadence: item.cadence / 60,
          deadline: item.deadline,
        }}
      />
      <div className="notice-log">
        <span>
          {l.latest} · {stamp(item.last_valid, zone)}
        </span>
        {state === 'ACTIVE' && item.following && (
          <span>
            {l.next} · {stamp(item.following, zone)}
          </span>
        )}
        <span>
          {l.missed} {item.missed} · {l.unknown} {item.unknown}
        </span>
        {item.impaired && <strong>{l.impaired}</strong>}
      </div>
      {state === 'ACTIVE' && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            const deadline = new FormData(event.currentTarget).get('deadline');
            if (typeof deadline === 'string')
              run({ kind: 'revise', item, deadline });
          }}
        >
          <label>
            {l.newDeadline} ({zone})
            <input
              name="deadline"
              type="datetime-local"
              required
              disabled={busy}
            />
          </label>
          <div>
            <button disabled={busy}>{l.revise}</button>
            <button
              type="button"
              disabled={busy}
              onClick={() => run({ kind: 'stop', item })}
            >
              {l.stop}
            </button>
          </div>
        </form>
      )}
    </article>
  );
}

function MoveNotice({ card, run, busy }: Controls & { card: MoveCard }) {
  const { labels: l, range } = useLabels();
  const [expanded, setExpanded] = useState(false);
  return (
    <article className="notice">
      <button
        type="button"
        className="notice-summary"
        disabled={busy}
        aria-expanded={expanded}
        onClick={() => {
          setExpanded(!expanded);
          if (!expanded && !card.opened)
            run({ kind: 'openMove', ref: card.ref });
        }}
      >
        <strong>{l.moveConfirmed}</strong>
        {!card.opened && <b>{l.unread}</b>}
      </button>
      {expanded && (
        <strong>
          {range({ start: card.starts, end: card.ends }, card.zone)} ·{' '}
          {card.zone}
        </strong>
      )}
    </article>
  );
}

function Notice({
  item,
  busy,
  run,
  check,
}: Controls & {
  item: Item;
  check: import('@dante/api-client').CheckResult | undefined;
}) {
  const { labels: l, stamp, range } = useLabels();
  const [expanded, setExpanded] = useState(false);
  const { zone, card } = item;
  if (!card) return null;
  return (
    <article className="notice">
      <button
        type="button"
        className="notice-summary"
        disabled={busy}
        aria-expanded={expanded}
        onClick={() => {
          setExpanded(!expanded);
          if (!expanded && !card.opened)
            run({ kind: 'open', item, card: card.ref });
        }}
      >
        <strong>{l.historical}</strong>
        {!card.opened && <b>{l.unread}</b>}
        <span>
          {l.published} {stamp(card.decided, zone)} · {zone}
        </span>
      </button>
      {expanded && (
        <>
          <strong>{range(card.window, zone)}</strong>
          <span>
            {l.observed} {stamp(card.observed, zone)}
          </span>
          <span>{l.note}</span>
          <button
            type="button"
            disabled={busy}
            onClick={() => run({ kind: 'refresh', item })}
          >
            {l.refresh}
          </button>
          {check && (
            <div role="status" className="notice-log">
              <strong>{l[check.status]}</strong>
              {check.first && <span>{range(check.first, zone)}</span>}
              <span>{stamp(check.observed, zone)}</span>
            </div>
          )}
        </>
      )}
    </article>
  );
}

type Props = { session: AuthenticatedSessionResponse; onOpen: () => void };

export function NotificationCenter({ session, onOpen }: Props) {
  const { labels: l, close } = useLabels();
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [section, select] =
    useState<NotificationQuery['section']>('notifications');
  const client = useQueryClient();
  const lifetime = useRef<AbortController | null>(null);
  useLayoutEffect(() => {
    const controller = new AbortController();
    lifetime.current = controller;
    return () => controller.abort();
  }, []);
  const api = () =>
    notificationsApi(session.csrf_token, lifetime.current!.signal);
  const key = ['notifications', session.account_ref, session.auth_session_ref];
  const badgeKey = [...key, 'badge'];
  useEffect(() => {
    const refresh = () =>
      void client.invalidateQueries({
        queryKey: [
          'notifications',
          session.account_ref,
          session.auth_session_ref,
        ],
      });
    window.addEventListener('dante:placement-committed', refresh);
    window.addEventListener('dante:watches-changed', refresh);
    return () => {
      window.removeEventListener('dante:placement-committed', refresh);
      window.removeEventListener('dante:watches-changed', refresh);
    };
  }, [client, session.account_ref, session.auth_session_ref]);
  const badge = useQuery({
    queryKey: badgeKey,
    queryFn: ({ signal }) => api().badge(signal),
    retry: false,
    gcTime: 0,
    refetchInterval: 60000,
  });
  const list = useInfiniteQuery({
    queryKey: [...key, 'pages', section],
    queryFn: ({ signal, pageParam }) => api().page(section, pageParam, signal),
    initialPageParam: null as Cursor,
    getNextPageParam: ({ more, more_offers, more_moves }) =>
      more || more_offers || more_moves
        ? { more, more_offers, more_moves: more_moves ?? null }
        : undefined,
    enabled: open,
    gcTime: 0,
    retry: false,
  });
  const command = useMutation({
    // Try once now. A reconnect may refresh the view, never replay a gesture.
    networkMode: 'always',
    mutationFn: (action: Action) => api().act(action),
    retry: false,
    gcTime: 0,
    onSettled: async (result, error, action) => {
      const signal = lifetime.current!.signal;
      if (signal.aborted) return;
      if (result && 'unread' in result) {
        await client.cancelQueries({ queryKey: badgeKey });
        if (signal.aborted) return;
        client.setQueryData(badgeKey, result.unread);
      }
      if (error || action.kind !== 'refresh')
        await client.invalidateQueries({ queryKey: key });
    },
  });
  const busy = command.isPending;
  const controls = { busy, run: (action: Action) => command.mutate(action) };
  const count = badge.isError ? 0 : (badge.data ?? 0);
  const pages = list.data?.pages ?? [];
  const items = pages.flatMap((page) => page.items);
  const moves = pages.flatMap((page) => page.moves ?? []);
  const offers = pages.flatMap((page) => page.offers);
  function clear() {
    command.reset();
    client.removeQueries({ queryKey: [...key, 'pages'] });
  }
  return (
    <>
      <button
        type="button"
        className="app-topbar-icon-button notice-bell"
        aria-label={l.notifications}
        aria-description={count ? l.unread + ' ' + count : undefined}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => {
          onOpen();
          select('notifications');
          setOpen(true);
          dialog.current?.showModal();
          void badge.refetch();
        }}
      >
        <BellIcon />
        {count > 0 && <span>{count}</span>}
      </button>
      <dialog
        className="notice-center"
        ref={dialog}
        aria-label={l.notifications}
        onClose={() => {
          setOpen(false);
          clear();
        }}
        onClick={(event) => {
          if (event.target === event.currentTarget) dialog.current?.close();
        }}
      >
        {open && (
          <div>
            <header>
              <h2>{l.notifications}</h2>
              <button
                type="button"
                aria-label={close}
                onClick={() => dialog.current?.close()}
              >
                <CloseIcon />
              </button>
            </header>
            <div className="notice-tabs">
              {sections.map((s) => (
                <button
                  type="button"
                  key={s}
                  disabled={busy}
                  aria-pressed={section === s}
                  onClick={() => {
                    if (section !== s) {
                      command.reset();
                      select(s);
                    }
                  }}
                >
                  {l[s]}
                </button>
              ))}
            </div>
            <div className="notice-list" aria-busy={list.isFetching || busy}>
              {command.isError && (
                <p role="alert">
                  {command.variables.kind === 'confirm' &&
                  command.error instanceof WatchCapacityError
                    ? l.capacityRefused
                    : command.error.message === 'invalid'
                      ? l.invalid
                      : l.uncertain}
                </p>
              )}
              {list.isError ? (
                <p role="alert">
                  {l.unavailable}{' '}
                  <button type="button" onClick={() => void list.refetch()}>
                    {l.retry}
                  </button>
                </p>
              ) : list.isPending ? (
                <p role="status">{l.loading}</p>
              ) : (
                <>
                  {offers.map((offer) => (
                    <article className="notice" key={offer.clause}>
                      <b>{l.pending}</b>
                      <WatchTerms terms={offer.terms} />
                      <span>{l.scope}</span>
                      <button
                        type="button"
                        className="notice-confirm"
                        disabled={busy}
                        onClick={() =>
                          command.mutate({ kind: 'confirm', offer })
                        }
                      >
                        {l.confirm}
                      </button>
                    </article>
                  ))}
                  {section === 'notifications' &&
                    moves.map((card) => (
                      <MoveNotice key={card.ref} card={card} {...controls} />
                    ))}
                  {items.map((item) =>
                    section === 'notifications' ? (
                      <Notice
                        key={item.ref}
                        item={item}
                        {...controls}
                        check={
                          command.variables?.kind === 'refresh' &&
                          command.variables.item.ref === item.ref &&
                          command.data &&
                          'status' in command.data
                            ? command.data
                            : undefined
                        }
                      />
                    ) : (
                      <Mandate
                        key={item.ref + item.revision}
                        item={item}
                        {...controls}
                      />
                    ),
                  )}
                  {!items.length &&
                    !offers.length &&
                    !moves.length &&
                    !list.hasNextPage && (
                      <p role="status">
                        {l[('empty_' + section) as `empty_${typeof section}`]}
                      </p>
                    )}
                  {list.hasNextPage && (
                    <button
                      type="button"
                      disabled={list.isFetching || busy}
                      onClick={() => void list.fetchNextPage()}
                    >
                      {l.more}
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        )}
      </dialog>
    </>
  );
}
