import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import {
  IconLayoutSidebar,
  IconChevronDown,
  IconChevronLeft,
  IconEdit,
  IconMaximize,
  IconMinimize,
  IconArrowDown,
  IconX,
} from '@tabler/icons-react';
import { useTranslation } from 'react-i18next';
import type {
  ChatWindow,
  ChatExchange,
  ChatChange,
  ChatSend,
  ChatItem,
} from '@dante/api-client';
import type { SurfaceProps } from './surface-types';
import { useOptionalTemporalTimelineRuntime } from '../../../temporal/timeline-runtime-boundary';
import {
  invalidateTemporalPlanningRead,
  invalidateTemporalTimelineRead,
} from '../../../temporal/timeline-invalidation';
import { ChatFault, nextRead, remote } from './remote';
import { Icon, Library, Options, useLabels } from './controls';
import type { Positions } from './reading';
import { Thread } from './thread';
import {
  Composer,
  type Draft,
  type DraftSlot,
  type ComposerHandle,
  hasContent,
} from './composer';

type Location = {
  id: string;
  stored: boolean;
  branch?: string | undefined;
  before?: string | undefined;
  after?: string | undefined;
};
function blank(): Location {
  return { id: crypto.randomUUID(), stored: false };
}
function restore(key: string): Location {
  try {
    const [id, branch] = (sessionStorage.getItem(key) ?? '').split(':');
    if (id && /^[a-f0-9-]{36}$/.test(id))
      return {
        id,
        stored: true,
        branch: branch && /^[a-f0-9-]{36}$/.test(branch) ? branch : undefined,
      };
  } catch {
    /* Storage is optional. */
  }
  return blank();
}
function remember(key: string, value?: string) {
  try {
    if (value) sessionStorage.setItem(key, value);
    else sessionStorage.removeItem(key);
  } catch {
    // A disabled session store only affects hard reload.
  }
}
function watchNetwork(update: () => void) {
  window.addEventListener('online', update);
  window.addEventListener('offline', update);
  return () => {
    window.removeEventListener('online', update);
    window.removeEventListener('offline', update);
  };
}
function isOnline() {
  return navigator.onLine !== false;
}
function reason(e: unknown) {
  return e instanceof ChatFault ? e.message : 'network';
}
function useProblem(code: string) {
  const t = useLabels();
  const copy: Record<string, string> = {
    disabled: t(
      'Risposte AI non disponibili per questo account.',
      'AI replies are unavailable for this account.',
    ),
    session: t('Accedi di nuovo per continuare.', 'Sign in again to continue.'),
    length: t(
      'Messaggio troppo lungo. Dividilo e riprova.',
      'Message too long. Split it and try again.',
    ),
    budget: t('Limite di spesa raggiunto.', 'Spending limit reached.'),
    busy: t('Una risposta è già in corso.', 'A reply is already in progress.'),
    conflict: t(
      'La chat è cambiata. Verifica gli ultimi messaggi.',
      'This chat changed. Check the latest messages.',
    ),
    missing: t('Conversazione non disponibile.', 'Conversation unavailable.'),
    quote: t('Seleziona di nuovo la citazione.', 'Select the quote again.'),
    network: t(
      'Connessione interrotta. Verifica lo stato prima di riprovare.',
      'Lost connection. Check the status before retrying.',
    ),
  };
  return copy[code] ?? copy.network;
}
export default function Conversation(props: SurfaceProps) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { retry: false, gcTime: 0, refetchOnWindowFocus: true },
        },
      }),
  );
  useEffect(() => () => client.clear(), [client]);
  return (
    <QueryClientProvider client={client}>
      <Workspace {...props} />
    </QueryClientProvider>
  );
}
function Workspace({
  session,
  collapsed,
  wide,
  onToggleCollapsed,
  onResize,
}: SurfaceProps) {
  const t = useLabels();
  const { t: common } = useTranslation('common');
  const key = 'dante.chat.' + session?.auth_session_ref;
  const cache = useQueryClient();
  const online = useSyncExternalStore(watchNetwork, isOnline, isOnline);
  const [positions] = useState<Positions>(() => new Map());
  const [drafts] = useState(() => new Map<string, DraftSlot>());
  const [loc, go] = useState(() => restore(key));
  const [scratch, setScratch] = useState(() => (loc.stored ? blank() : loc));
  const { id, stored, branch, before, after } = loc;
  const draftKey = branch ? id + ':' + branch : id;
  const [sidebar, show] = useState<boolean | null>(null);
  const [within, inside] = useState(false);
  const [menu, toggle] = useState(false);
  const [split, dual] = useState(false);
  const [expired, expire] = useState(false);
  const [busy, wait] = useState(false);
  const [error, warn] = useState('');
  const [away, setAway] = useState(false);
  const [pending, setPending] = useState<ChatSend>();
  const timeline = useOptionalTemporalTimelineRuntime();
  const lock = useRef(false);
  const [uncertain] = useState(() => new Map<string, ChatSend>());
  const readTurn = useRef<string | null>(null);
  const field = useRef<ComposerHandle>(null);
  const scroll = useRef<HTMLDivElement>(null);
  const title = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const channel = useRef<BroadcastChannel | null>(null);
  const open = sidebar ?? (wide && split);
  const api = useMemo(
    () =>
      remote(session, () => {
        expire(true);
        drafts.clear();
        positions.clear();
        uncertain.clear();
        cache.clear();
      }),
    [session, drafts, cache, uncertain, positions],
  );
  const result = useQuery({
    queryKey: ['thread', id, branch, before, after],
    enabled: stored && !expired,
    queryFn: ({ signal }) =>
      api.page(
        {
          id,
          branch: branch ?? null,
          before: before ?? null,
          after: after ?? null,
        } satisfies ChatWindow,
        signal,
      ),
    refetchInterval: (q) => nextRead(q.state.data, q.state.error, Date.now()),
  });
  const page =
    result.isError &&
    ['missing', 'conflict', 'session'].includes(reason(result.error))
      ? undefined
      : result.data;
  const item = page?.item;
  const last = page?.turns.at(-1);
  const status = expired
    ? 'session'
    : !online
      ? 'network'
      : error || (result.isError ? reason(result.error) : '');
  const problem = useProblem(status);
  const refresh = useCallback(() => {
    void cache.invalidateQueries();
  }, [cache]);
  const changed = useCallback(() => {
    refresh();
    channel.current?.postMessage({ id });
  }, [refresh, id]);
  const closeMenu = useCallback(() => {
    toggle(false);
    if (
      panel.current?.querySelector('.popup')?.contains(document.activeElement)
    )
      title.current?.focus({ preventScroll: true });
  }, []);
  useLayoutEffect(() => {
    const root = panel.current?.parentElement;
    if (!root) return;
    const resize = new ResizeObserver(([entry]) => {
      if (entry && entry.contentRect.width > 0)
        dual(entry.contentRect.width >= 950);
    });
    resize.observe(root);
    return () => resize.disconnect();
  }, []);
  const forget = useCallback(
    (removed: string) => {
      for (const entries of [drafts, uncertain, positions]) {
        for (const k of entries.keys())
          if (k === removed || k.startsWith(removed + ':')) entries.delete(k);
      }
      cache.removeQueries({ queryKey: ['thread', removed] });
    },
    [cache, drafts, uncertain, positions],
  );
  useEffect(() => {
    if (!session || !window.BroadcastChannel) return;
    const c = new BroadcastChannel(key);
    channel.current = c;
    c.onmessage = ({ data }: MessageEvent<unknown>) => {
      if (
        typeof data === 'object' &&
        data !== null &&
        'deleted' in data &&
        typeof data.deleted === 'string'
      ) {
        const removed: string = data.deleted;
        forget(removed);
        if (removed === id) {
          go(blank());
          warn('missing');
          toggle(false);
          inside(false);
          show(true);
        }
      }
      refresh();
    };
    return () => {
      c.close();
      channel.current = null;
    };
  }, [session, key, id, refresh, forget]);
  useEffect(() => {
    remember(
      key,
      !expired && stored ? (branch ? id + ':' + branch : id) : undefined,
    );
  }, [key, id, stored, expired, branch]);
  useEffect(() => {
    if (reason(result.error) === 'missing') {
      const task = setTimeout(() => {
        forget(id);
        go(blank());
        warn('missing');
        show(true);
      }, 0);
      return () => clearTimeout(task);
    }
  }, [result.error, id, forget]);
  useEffect(() => {
    if (item && !item.pending)
      void cache.invalidateQueries({ queryKey: ['library'] });
  }, [cache, item]);
  const active = !collapsed && (!open || split);
  const read = useCallback(() => {
    if (!page || readTurn.current === page.head || document.hidden || !active)
      return;
    readTurn.current = page.head;
    void api
      .change({ id, action: 'read', turn: page.head })
      .then(changed)
      .catch(() => {
        readTurn.current = null;
      });
  }, [page, api, id, changed, active]);
  const focusOnOpen = useRef(false);
  useLayoutEffect(() => {
    if (!active || !focusOnOpen.current || (stored && !page)) return;
    focusOnOpen.current = false;
    if (item?.archived) title.current?.focus({ preventScroll: true });
    else field.current?.focus();
  }, [active, id, branch, stored, page, item?.archived]);
  function select(next: Location) {
    if (busy) return;
    if (!stored && scratch.id !== id && hasContent(drafts.get(id)?.current))
      setScratch(loc);
    focusOnOpen.current = true;
    go(next);
    toggle(false);
    warn('');
    inside(false);
    setAway(false);
    if (!split) show(false);
    if (next.id === id && next.branch === branch && active) {
      focusOnOpen.current = false;
      field.current?.focus();
    }
  }
  function pick(row: ChatItem) {
    select({ id: row.id, stored: true, branch: row.match ?? undefined });
  }
  function fresh() {
    if (!stored) {
      if (!active) focusOnOpen.current = true;
      field.current?.focus();
      show(false);
      return;
    }
    select(scratch);
  }
  function view() {
    show(null);
    inside(false);
    toggle(false);
    onResize();
  }
  async function change(action: ChatChange['action'], name?: string) {
    if (!page || lock.current) return;
    lock.current = true;
    wait(true);
    toggle(false);
    warn('');
    try {
      await api.change({
        id,
        action,
        turn: page.head,
        revision: page.item.revision,
        title: name ?? null,
      });
      if (action === 'delete') {
        channel.current?.postMessage({ deleted: id });
        forget(id);
        go(blank());
      }
      changed();
      title.current?.focus({ preventScroll: true });
    } catch (e) {
      warn(reason(e));
      refresh();
      title.current?.focus({ preventScroll: true });
    } finally {
      lock.current = false;
      wait(false);
    }
  }
  async function send(d: Draft) {
    if (
      lock.current ||
      !online ||
      item?.pending ||
      expired ||
      item?.archived ||
      (stored && !page)
    )
      return false;
    lock.current = true;
    wait(true);
    warn('');
    const old = uncertain.get(draftKey);
    const q: ChatSend = {
      id,
      request: crypto.randomUUID(),
      view_zone_id: timeline?.viewZoneId ?? null,
      question: d.text.trim(),
      head: page?.head ?? null,
      source: d.source?.id ?? null,
      parent: d.source ? d.source.parent : (page?.tip ?? null),
      quote: d.quote ?? null,
      excerpt: d.excerpt ?? null,
      language: t('it', 'en') as 'it' | 'en',
    };
    if (
      old &&
      old.question === q.question &&
      old.source === q.source &&
      (old.parent === q.parent || old.head !== page?.head) &&
      old.quote === q.quote &&
      old.excerpt === q.excerpt
    )
      Object.assign(q, old);
    // A reload between admission and the receipt can only read this opaque
    // location. It never restores the text or triggers a second submission.
    remember(key, id);
    setPending(q);
    const admitted = (refresh: boolean) => {
      if (refresh) {
        invalidateTemporalTimelineRead();
        invalidateTemporalPlanningRead();
      }
      uncertain.delete(draftKey);
      if (scratch.id === id) setScratch(blank());
      if (draftKey !== id) {
        const next = drafts.get(draftKey);
        const main = drafts.get(id);
        if (next && (hasContent(next.current) || next.recovery)) {
          if (!main || !hasContent(main.current)) drafts.set(id, next);
          else drafts.set(id, { ...main, recovery: next.current });
          drafts.delete(draftKey);
        }
      }
      go({ id, stored: true });
      changed();
      return true;
    };
    try {
      const receipt = await api.send(q);
      if (receipt.id !== id || !receipt.turn) throw new ChatFault('network');
      return admitted(receipt.timeline_changed);
    } catch (e) {
      const code = reason(e);
      if (code === 'network') {
        uncertain.set(draftKey, q);
        try {
          const recovered = await api.page({ id }, AbortSignal.timeout(6000));
          if (recovered.turns.some((turn) => turn.request === q.request)) {
            return admitted(true);
          }
        } catch {
          /* An uncertain admission must only be retried explicitly with the original key. */
        }
      }
      if (code !== 'network' && code !== 'session') uncertain.delete(draftKey);
      if (code !== 'network')
        remember(
          key,
          stored && code !== 'session'
            ? branch
              ? id + ':' + branch
              : id
            : undefined,
        );
      warn(code);
      refresh();
      return false;
    } finally {
      lock.current = false;
      wait(false);
      setPending(undefined);
    }
  }
  function again(turn: ChatExchange) {
    void send({
      text: turn.question,
      source: turn,
      ...(turn.quote && turn.excerpt
        ? { quote: turn.quote, excerpt: turn.excerpt }
        : {}),
    });
  }
  const position = [id, branch, before, after].join(':');
  function bottom() {
    positions.delete(position);
    if (page?.newer) {
      const target = page.tip === page.head ? undefined : page.tip;
      positions.delete([id, target, undefined, undefined].join(':'));
      select({ id, stored: true, branch: target });
    }
    const el = scroll.current;
    if (el) el.scrollTop = el.scrollHeight;
  }

  const edit = (turn: ChatExchange) =>
    field.current?.update(() => ({
      text: turn.question,
      source: turn,
      ...(turn.quote && turn.excerpt
        ? { quote: turn.quote, excerpt: turn.excerpt }
        : {}),
    }));
  const quote = (turn: ChatExchange, text: string) =>
    field.current?.update((d) => ({ ...d, quote: turn.id, excerpt: text }));
  const ops = {
    edit,
    quote,
    again,
    branch: (target: string) => select({ id, stored: true, branch: target }),
  };
  const libraryLabel = t('Cronologia chat', 'Chat history');
  const waiting = !!item?.pending;
  const showList = open && !collapsed && !expired;
  function closeList() {
    show(false);
    inside(false);
    requestAnimationFrame(() => title.current?.focus({ preventScroll: true }));
  }
  if (expired)
    return collapsed ? null : (
      <div role="alert" className="notice">
        {problem}
      </div>
    );
  return (
    <>
      {showList && (
        <div
          className="library-wrap"
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              e.stopPropagation();
              closeList();
            }
          }}
        >
          <Library
            key={within ? id : 'all'}
            api={api}
            current={id}
            overlay={!split}
            within={within}
            close={closeList}
            pick={pick}
            create={fresh}
          />
        </div>
      )}
      <div
        className="col"
        ref={panel}
        hidden={!active}
        onKeyDown={(e) => {
          if (e.key === 'Escape') {
            if (menu) {
              toggle(false);
              title.current?.focus();
            } else if (open) closeList();
            else if (wide) view();
            else return;
            e.stopPropagation();
          }
        }}
      >
        <div className="head">
          <Icon
            label={libraryLabel}
            run={() => {
              show(!open);
              inside(false);
              toggle(false);
            }}
          >
            <IconLayoutSidebar />
          </Icon>
          <button
            className="name"
            type="button"
            ref={title}
            aria-label={
              item
                ? undefined
                : t('Nuova chat', 'New chat') + ' · ' + libraryLabel
            }
            aria-expanded={item ? menu : open}
            title={t('Opzioni della chat', 'Chat options')}
            onClick={() => (item ? toggle(!menu) : show(true))}
          >
            <span>{item?.title ?? t('Nuova chat', 'New chat')}</span>
            <IconChevronDown />
          </button>
          <div className="grow" />
          {(!split || !open) && (
            <Icon label={t('Nuova chat', 'New chat')} run={fresh}>
              <IconEdit />
            </Icon>
          )}
          <button
            type="button"
            data-ac="size"
            className="ic"
            aria-label={
              wide
                ? t('Riduci chat', 'Shrink chat')
                : t('Espandi chat', 'Expand chat')
            }
            onClick={view}
          >
            {wide ? <IconMinimize /> : <IconMaximize />}
          </button>
          <span className="split" />
          <button
            type="button"
            className="ic home-ai-collapse"
            aria-label={common(($) => $.common.home.ai.collapse)}
            aria-expanded={true}
            onClick={() => {
              toggle(false);
              onToggleCollapsed();
            }}
          >
            <IconChevronLeft />
          </button>
        </div>
        {menu && item && (
          <Options
            item={item}
            change={(action, name) => void change(action, name)}
            close={closeMenu}
            search={() => {
              toggle(false);
              inside(true);
              show(true);
            }}
          />
        )}
        <Thread
          key={position}
          position={position}
          positions={positions}
          page={expired ? undefined : page}
          ops={ops}
          scroll={scroll}
          hit={branch}
          older={() =>
            go({ ...loc, after: undefined, before: page?.turns[0]?.id })
          }
          newer={() => go({ ...loc, before: undefined, after: last?.id })}
          local={pending?.question}
          loading={stored && !page}
          locked={waiting || busy || !!item?.archived}
          read={read}
          active={active}
          setAway={setAway}
        />
        <div className="foot">
          <span className="sr-chat" role="status">
            {waiting
              ? t('In attesa', 'Waiting')
              : last?.status === 'completed'
                ? t('Risposta disponibile', 'Reply available')
                : ''}
          </span>
          {away && (
            <Icon
              label={t('Vai agli ultimi messaggi', 'Latest messages')}
              extra="backbottom"
              run={bottom}
            >
              <IconArrowDown />
            </Icon>
          )}
          {status && (
            <div role="alert" className="notice">
              {problem}
              {result.isError && (
                <button onClick={refresh}>{t('Riprova', 'Retry')}</button>
              )}
              <Icon label={t('Chiudi', 'Dismiss')} run={() => warn('')}>
                <IconX />
              </Icon>
            </div>
          )}
          {pending && (
            <div role="status" className="notice">
              {t('Invio in corso…', 'Sending…')}
            </div>
          )}
          {item?.archived ? (
            <button className="link" onClick={() => void change('restore')}>
              {t('Ripristina chat', 'Restore chat')}
            </button>
          ) : (
            !expired && (
              <Composer
                key={draftKey}
                drafts={drafts}
                id={draftKey}
                controller={field}
                disabled={stored && !page}
                send={send}
                busy={busy || !online || waiting}
                pending={
                  waiting &&
                  last?.id === page?.head &&
                  last?.status === 'running'
                }
                stop={() => void change('stop')}
              />
            )
          )}
        </div>
      </div>
    </>
  );
}
