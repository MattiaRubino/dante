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
  PresentationV1,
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
  subscribeTemporalTimelineInvalidation,
} from '../../../temporal/timeline-invalidation';
import { canQuote, ChatFault, nextRead, remote } from './remote';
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
  request?: string | undefined;
  branch?: string | undefined;
  before?: string | undefined;
  after?: string | undefined;
};
function blank(): Location {
  return { id: crypto.randomUUID(), stored: false };
}
function restore(key: string): Location {
  try {
    const [id, branch, request] = (sessionStorage.getItem(key) ?? '').split(
      ':',
    );
    if (id && /^[a-f0-9-]{36}$/.test(id))
      return {
        id,
        stored: true,
        request:
          !branch && request && /^[a-f0-9-]{36}$/.test(request)
            ? request
            : undefined,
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
function synchronize(
  sync: readonly string[],
  channel: BroadcastChannel | null,
) {
  if (sync.includes('timeline')) invalidateTemporalTimelineRead();
  if (sync.includes('plan')) invalidateTemporalPlanningRead();
  if (sync.includes('memory')) {
    window.dispatchEvent(new Event('dante:memory-changed'));
    // Only invalidate. Each open profile rereads under its own session.
    channel?.postMessage('memory');
  }
  if (sync.includes('watches'))
    window.dispatchEvent(new Event('dante:watches-changed'));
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
  const invalid = t(
    'Controlla i dati inseriti.',
    'Check the information you entered.',
  );
  const copy: Record<string, string> = {
    deadline: invalid,
    validation: invalid,
    health: t(
      'Messaggio non salvato. Puoi modificarlo o verificare le autorizzazioni nel profilo.',
      'Message not saved. You can edit it or check permissions in your profile.',
    ),
    healthContext: t(
      'Il contesto contiene informazioni che non posso inviare al modello esterno.',
      'The context includes information I cannot send to the external model.',
    ),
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
  return copy[code === 'stale' ? 'conflict' : code] ?? copy.network;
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
  // A session change remounts this workspace. Deletion also retires its
  // generation even if the request has already reached the server.
  const observation = useRef<AbortController | null>(null);
  // Collapsing the pane stops observation only. Retiring the session also
  // stops the transport, without assuming that a submitted write was undone.
  const commands = useRef<AbortController | null>(null);
  useLayoutEffect(() => {
    commands.current = new AbortController();
    return () => {
      commands.current?.abort();
      observation.current?.abort();
      remember(key);
    };
  }, [key, expired]);
  useLayoutEffect(() => {
    if (collapsed) {
      observation.current?.abort();
      void cache.cancelQueries({ queryKey: ['thread'] });
    } else observation.current = new AbortController();
  }, [collapsed, cache]);
  const [uncertain] = useState(() => new Map<string, ChatSend>());
  const readTurn = useRef<string | null>(null);
  const field = useRef<ComposerHandle>(null);
  const scroll = useRef<HTMLDivElement>(null);
  const title = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const channel = useRef<BroadcastChannel | null>(null);
  const open = sidebar ?? (wide && split);
  const onExpired = useCallback(() => {
    remember(key);
    expire(true);
    drafts.clear();
    positions.clear();
    uncertain.clear();
    cache.clear();
  }, [drafts, cache, uncertain, positions, key]);
  const [surface] = useState(() => crypto.randomUUID());
  const api = useMemo(
    () => remote(session, onExpired, surface),
    [session, onExpired, surface],
  );
  const displayed = useRef<{ ref: string; done: Promise<boolean> } | null>(
    null,
  );
  const presented = useCallback(
    (event: PresentationV1, signal: AbortSignal) => {
      const current = {
        ref: event.event_ref,
        done: api.presented(event, signal).then(
          () => !signal.aborted,
          () => false,
        ),
      };
      displayed.current = current;
      signal.addEventListener(
        'abort',
        () => {
          if (displayed.current === current) displayed.current = null;
        },
        { once: true },
      );
    },
    [api],
  );
  const result = useQuery({
    queryKey: ['thread', id, branch, before, after],
    enabled: stored && !expired && !collapsed && !loc.request,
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
  // Hard reload restores only opaque references. Never reconstruct a send.
  useEffect(() => {
    const request = loc.request;
    if (!request || expired || collapsed) return;
    const controller = new AbortController();
    const generation = commands.current!.signal;
    const signal = AbortSignal.any([
      controller.signal,
      generation,
      AbortSignal.timeout(6000),
    ]);
    void api
      .recover({ id, request }, signal)
      .catch(() => undefined)
      .then((found) => {
        if (controller.signal.aborted || generation.aborted) return;
        if (found) synchronize(found.sync, channel.current);
        else warn('network');
        go({ id, stored: true, branch: found?.branch });
      });
    return () => controller.abort();
  }, [api, id, loc.request, expired, collapsed]);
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
  // The head may project current recordings. Drop a superseded response,
  // including an in-flight read, before retrieving the corrected window.
  useEffect(
    () =>
      subscribeTemporalTimelineInvalidation(() => {
        void cache.resetQueries({ queryKey: ['thread'] });
      }),
    [cache],
  );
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
      if (removed === id) {
        commands.current?.abort();
        commands.current = new AbortController();
        observation.current?.abort();
        observation.current = new AbortController();
        lock.current = false;
        wait(false);
        setPending(undefined);
        remember(key);
      }
      for (const entries of [drafts, uncertain, positions]) {
        for (const k of entries.keys())
          if (k === removed || k.startsWith(removed + ':')) entries.delete(k);
      }
      cache.removeQueries({ queryKey: ['thread', removed] });
    },
    [cache, drafts, uncertain, positions, id, key],
  );
  useEffect(() => {
    if (!session || !window.BroadcastChannel) return;
    const c = new BroadcastChannel(key);
    channel.current = c;
    c.onmessage = ({ data }: MessageEvent<unknown>) => {
      if (c !== channel.current) return;
      if (data === 'memory') {
        window.dispatchEvent(new Event('dante:memory-changed'));
        return;
      }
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
      !expired && stored
        ? loc.request
          ? id + '::' + loc.request
          : draftKey
        : undefined,
    );
  }, [key, id, stored, expired, draftKey, loc.request]);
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
    const generation = commands.current!.signal;
    readTurn.current = page.head;
    void api
      .change({ id, action: 'read', turn: page.head }, generation)
      .then(() => {
        if (!generation.aborted) changed();
      })
      .catch(() => {
        if (!generation.aborted) readTurn.current = null;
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
    if (lock.current) return;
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
    const generation = commands.current!.signal;
    try {
      await api.change(
        {
          id,
          action,
          turn: page.head,
          revision: page.item.revision,
          title: name ?? null,
        },
        generation,
      );
      if (generation.aborted) return;
      if (action === 'delete') {
        channel.current?.postMessage({ deleted: id });
        forget(id);
        go(blank());
      }
      changed();
      title.current?.focus({ preventScroll: true });
    } catch (e) {
      if (generation.aborted) return;
      warn(reason(e));
      refresh();
      title.current?.focus({ preventScroll: true });
    } finally {
      if (!generation.aborted) {
        lock.current = false;
        wait(false);
      }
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
    const generation = commands.current!.signal;
    const current = () => !generation.aborted;
    const admitted = (sync: readonly string[], target?: string) => {
      if (!current()) return false;
      synchronize(sync, channel.current);
      if (sync.includes('timeline') && last?.instance_decision)
        window.dispatchEvent(new Event('dante:placement-committed'));
      uncertain.delete(draftKey);
      if (scratch.id === id) setScratch(blank());
      const destination = target ? id + ':' + target : id;
      remember(key, destination);
      if (draftKey !== destination) {
        const next = drafts.get(draftKey);
        const main = drafts.get(destination);
        if (next && (hasContent(next.current) || next.recovery)) {
          if (!main || !hasContent(main.current)) drafts.set(destination, next);
          else drafts.set(destination, { ...main, recovery: next.current });
          drafts.delete(draftKey);
        }
      }
      go({ id, stored: true, branch: target });
      changed();
      return true;
    };
    let submitted = false;
    try {
      const event = page?.presentation;
      if (
        event &&
        q.request !== old?.request &&
        !q.source &&
        !q.quote &&
        /^(?:confermo piano|confirm plan) [12][.!]*$/iu.test(q.question)
      ) {
        const proof = displayed.current;
        if (
          !proof ||
          proof.ref !== event.event_ref ||
          !(await proof.done) ||
          displayed.current !== proof ||
          !current()
        )
          throw new ChatFault('conflict');
        q.presentation_ref = proof.ref;
      }
      if (q.quote) {
        const source = await api.page(
          { id, branch: q.quote },
          AbortSignal.any([
            observation.current!.signal,
            AbortSignal.timeout(6000),
          ]),
        );
        if (!current()) return false;
        const text = source.turns.find((t) => t.id === q.quote)?.answer;
        if (!canQuote(text, q.excerpt)) throw new ChatFault('quote');
      }
      remember(key, id + '::' + q.request);
      setPending(q);
      submitted = true;
      const receipt = await api.send(q, generation);
      if (receipt.id !== id || !receipt.turn) throw new ChatFault('network');
      const sync = receipt.timeline_changed ? ['timeline', 'plan'] : [];
      if (receipt.memoryChanged) sync.push('memory');
      return admitted(sync);
    } catch (e) {
      if (!current()) return false;
      const code = reason(e);
      if (submitted && (code === 'network' || code === 'missing')) {
        uncertain.set(draftKey, q);
        try {
          const recovered = await api.recover(
            { id, request: q.request },
            AbortSignal.any([
              observation.current!.signal,
              AbortSignal.timeout(6000),
            ]),
          );
          if (recovered) return admitted(recovered.sync, recovered.branch);
        } catch {
          // A failed observation is not a rejection of the original request.
        }
      } else if (submitted) {
        uncertain.delete(draftKey);
        remember(key, stored ? draftKey : undefined);
      }
      if (!current()) return false;
      warn(code);
      refresh();
      if (q.quote && ['quote', 'missing'].includes(code))
        return 'withdrawn' as const;
      return false;
    } finally {
      if (current()) {
        lock.current = false;
        wait(false);
        setPending(undefined);
      }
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
    presented,
    edit,
    quote,
    again,
    decide: (ref: string, text: string) => {
      if (
        page?.head === ref &&
        page.tip === ref &&
        last?.id === ref &&
        (last.instance_decision || last.activity_options?.includes(text))
      )
        void send({ text });
    },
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
            !lock.current &&
            go({ ...loc, after: undefined, before: page?.turns[0]?.id })
          }
          newer={() =>
            !lock.current && go({ ...loc, before: undefined, after: last?.id })
          }
          local={
            pending &&
            !page?.turns.some((turn) => turn.request === pending.request)
              ? pending.question
              : undefined
          }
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
              {status === 'health' && (
                <button
                  className="link"
                  type="button"
                  onClick={() =>
                    window.dispatchEvent(
                      new Event('dante:open-health-permissions'),
                    )
                  }
                >
                  {t('Autorizzazioni salute', 'Health permissions')}
                </button>
              )}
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
                disabled={
                  (stored && !page) || (busy && !!last?.instance_decision)
                }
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
