import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  useId,
  type CSSProperties,
  type KeyboardEvent,
} from 'react';
import { createPortal } from 'react-dom';
import {
  IconRun,
  IconBarbell,
  IconHeart,
  IconTarget,
  IconMountain,
  IconPlane,
  IconBook2,
  IconLanguage,
  IconLeaf,
  IconCamera,
  IconMusic,
  IconWorld,
  IconPlant2,
  IconCoin,
  IconBike,
  IconBrush,
  IconCode,
  IconSchool,
  IconPaw,
  IconBriefcase,
  IconCompass,
  IconRocket,
  IconToolsKitchen2,
  IconHome,
  IconChevronDown,
  IconCheck,
  IconX,
} from '@tabler/icons-react';
import { createWebFetch } from '../../platform/api/web-fetch';
import './temporal-worlds.css';

const icons: Record<string, typeof IconWorld> = {
  run: IconRun,
  'book-2': IconBook2,
  music: IconMusic,
  plane: IconPlane,
  'plant-2': IconPlant2,
  heart: IconHeart,
  camera: IconCamera,
  coin: IconCoin,
  bike: IconBike,
  mountain: IconMountain,
  brush: IconBrush,
  language: IconLanguage,
  dumbbell: IconBarbell,
  code: IconCode,
  school: IconSchool,
  paw: IconPaw,
  briefcase: IconBriefcase,
  world: IconWorld,
  compass: IconCompass,
  rocket: IconRocket,
  'tools-kitchen-2': IconToolsKitchen2,
  leaf: IconLeaf,
  home: IconHome,
  target: IconTarget,
};

type Kind = 'activity' | 'event' | 'series' | 'occurrence' | 'create';
type World = { id: string; name: string; color: string; icon: string };
type Catalog = { items: World[]; selected: string[] };
export type WorldChange = Readonly<{
  expected: readonly string[];
  refs: readonly string[];
}>;
const limit = 99;
const empty: readonly string[] = [];

export function useWorldLinks(kind: Kind, ref: string | null, enabled = true) {
  const [attempt, retry] = useState(0);
  const key =
    enabled && (ref || kind === 'create')
      ? kind + '/' + ref + '/' + attempt
      : null;
  const [result, load] = useState<{ key: string; data: Catalog | null } | null>(
    null,
  );
  const [pending, choose] = useState<{
    key: string;
    ids: readonly string[];
  } | null>(null);
  useEffect(() => {
    if (!key) {
      load(null);
      choose(null);
      return;
    }
    const controller = new AbortController();
    const query = ref
      ? '?' +
        new URLSearchParams({ subject_kind: kind, subject_ref: ref }).toString()
      : '';
    async function read() {
      try {
        const response = await createWebFetch(globalThis.fetch)(
          '/api/v1/temporal/worlds' + query,
          { signal: controller.signal, cache: 'no-store' },
        );
        if (!response.ok) throw new Error('World catalog unavailable');
        const data: Catalog = await response.json();
        if (!Array.isArray(data.items) || !Array.isArray(data.selected))
          throw new Error('Invalid catalog');
        if (!controller.signal.aborted) load({ key: key!, data });
      } catch {
        if (!controller.signal.aborted) load({ key: key!, data: null });
      }
    }
    void read();
    return () => controller.abort();
  }, [key, kind, ref]);
  const data = result?.key === key ? result?.data : undefined;
  const expected = data?.selected ?? empty;
  const ids = pending?.key === key ? pending.ids : expected;
  const dirty =
    ids.length !== expected.length || ids.some((id, i) => expected[i] !== id);
  return {
    items: data?.items ?? [],
    ids,
    status: data === undefined ? 'loading' : data === null ? 'failed' : 'ready',
    retry: () => retry((v) => v + 1),
    setIds: (ids: readonly string[]) => {
      if (key && data) choose({ key, ids });
    },
    change: dirty && data ? { expected, refs: ids } : null,
  };
}

export function InspectorWorlds({
  kind,
  subject,
}: {
  kind: Kind;
  subject: string;
}) {
  const links = useWorldLinks(kind, subject);
  return <TemporalWorlds links={links} inspect />;
}

export function CreateWorlds({
  ids,
  onChange,
}: {
  ids: readonly string[] | undefined;
  onChange: (ids: readonly string[]) => void;
}) {
  const links = useWorldLinks('create', null);
  return (
    <TemporalWorlds links={{ ...links, ids: ids ?? empty, setIds: onChange }} />
  );
}

function WorldIcon({ world }: { world: World }) {
  const Icon = icons[world.icon] ?? IconWorld;
  return <Icon size={18} stroke={1.85} color={world.color} aria-hidden />;
}

export function TemporalWorlds({
  links,
  inspect = false,
  onEdit,
}: {
  links: ReturnType<typeof useWorldLinks>;
  inspect?: boolean;
  onEdit?: () => void;
}) {
  const { items, ids, setIds, status } = links;
  const listId = useId();
  const [open, setOpen] = useState(false),
    [q, setQ] = useState(''),
    [expanded, expand] = useState(false),
    [active, act] = useState(0),
    [fit, setFit] = useState(1),
    [pos, move] = useState<CSSProperties>({}),
    [selectedOnly, filter] = useState(false);
  const input = useRef<HTMLInputElement>(null),
    root = useRef<HTMLElement>(null),
    pop = useRef<HTMLDivElement>(null),
    measure = useRef<HTMLDivElement>(null),
    box = useRef<HTMLDivElement>(null),
    list = useRef<HTMLDivElement>(null);
  const atMax = ids.length >= limit;
  const byId = new Map(items.map((w) => [w.id, w]));
  const allowed = items.filter(
    (w) =>
      (!selectedOnly || ids.includes(w.id)) &&
      w.name.toLocaleLowerCase().includes(q.trim().toLocaleLowerCase()),
  );
  const index = Math.max(0, Math.min(active, allowed.length - 1));
  function close() {
    setOpen(false);
    setQ('');
    filter(false);
    act(0);
  }
  function toggle(id: string) {
    if (ids.includes(id)) setIds(ids.filter((n) => n !== id));
    else if (!atMax) {
      setIds([...ids, id]);
      requestAnimationFrame(() => {
        if (box.current) box.current.scrollTop = box.current.scrollHeight;
      });
    } else return;
    onEdit?.();
    if (open) input.current?.focus({ preventScroll: true });
  }
  useLayoutEffect(() => {
    const node = measure.current;
    if (!inspect || !node) return;
    function calc() {
      if (!node) return;
      const width = node.clientWidth;
      let used = 0,
        n = 0;
      for (const item of node.children) {
        const next = used + (item as HTMLElement).offsetWidth + (n ? 6 : 0);
        if (next + (n + 1 < ids.length ? 62 : 0) > width) break;
        used = next;
        n++;
      }
      setFit(Math.max(1, n));
    }
    calc();
    if (typeof ResizeObserver === 'undefined') return;
    const obs = new ResizeObserver(calc);
    obs.observe(node);
    void document.fonts?.ready.then(calc);
    return () => obs.disconnect();
  }, [ids, inspect]);
  useLayoutEffect(() => {
    if (!open) return;
    function place() {
      const r = input.current?.parentElement?.getBoundingClientRect();
      if (!r) return;
      const below = innerHeight - r.bottom - 14,
        over = r.top - 14,
        up = below < 245 && over > below;
      move({
        left: r.left,
        width: r.width,
        maxHeight: Math.max(108, Math.min(302, up ? over : below)),
        ...(up ? { bottom: innerHeight - r.top + 6 } : { top: r.bottom + 6 }),
      });
    }
    function outside(e: PointerEvent) {
      if (
        e.target instanceof Node &&
        !root.current?.contains(e.target) &&
        !pop.current?.contains(e.target)
      )
        close();
    }
    place();
    window.addEventListener('pointerdown', outside);
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    return () => {
      window.removeEventListener('pointerdown', outside);
      window.removeEventListener('resize', place);
      window.removeEventListener('scroll', place, true);
    };
  }, [open, ids]);
  function key(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Escape' && open) {
      e.preventDefault();
      e.stopPropagation();
      close();
      return;
    }
    if (e.key === 'Tab') {
      close();
      return;
    }
    if (['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key)) {
      e.preventDefault();
      e.stopPropagation();
      if (!open) {
        setOpen(true);
        return;
      }
      if (e.key === 'Enter') {
        const selected = allowed[index];
        if (selected) toggle(selected.id);
        return;
      }
      const n = Math.max(
        0,
        Math.min(allowed.length - 1, index + (e.key === 'ArrowDown' ? 1 : -1)),
      );
      act(n);
      list.current?.children[n]?.scrollIntoView?.({ block: 'nearest' });
    }
  }
  if (inspect && !ids.length) return null;
  function chip(id: string) {
    const w = byId.get(id) ?? {
      id,
      name: 'Mondo non disponibile',
      color: '#b8c5d6',
      icon: 'world',
    };
    return (
      <span
        key={id}
        className="tw-chip"
        style={{ '--tone': w.color } as CSSProperties}
      >
        <span className="tw-name" tabIndex={0} title={w.name}>
          <WorldIcon world={w} />
          <span>{w.name}</span>
        </span>
        {!inspect && (
          <button
            type="button"
            className="tw-x"
            aria-label={'Scollega ' + w.name}
            onClick={() => toggle(id)}
          >
            <IconX size={14} />
          </button>
        )}
      </span>
    );
  }
  return (
    <section
      ref={root}
      className={
        'worlds ' +
        (inspect ? 'tw-insp' : 'tw-form temporal-editor-area-section')
      }
      aria-label="Mondi"
    >
      {inspect ? (
        <h4>Mondi</h4>
      ) : (
        <div className="tw-label">
          <strong className="temporal-editor-section-heading">Mondi</strong>
          <small aria-live="polite">
            {ids.length} / {limit}
          </small>
        </div>
      )}
      {status === 'failed' ? (
        <button type="button" onClick={links.retry}>
          Mondi non disponibili. Riprova
        </button>
      ) : (
        !inspect && (
          <div className={'tw-field ' + (open ? 'opened' : '')}>
            <IconWorld size={19} />
            <input
              ref={input}
              placeholder={
                atMax
                  ? 'Cerca nei Mondi'
                  : ids.length
                    ? 'Aggiungi un Mondo'
                    : 'Seleziona Mondi'
              }
              aria-label="Cerca Mondi"
              role="combobox"
              aria-expanded={open}
              aria-controls={open ? listId : undefined}
              aria-activedescendant={
                open && allowed.length ? listId + index : undefined
              }
              value={q}
              autoComplete="off"
              onFocus={() => {
                setOpen(true);
                act(0);
              }}
              onClick={() => setOpen(true)}
              onChange={(e) => {
                setQ(e.target.value);
                act(0);
                setOpen(true);
                if (list.current) list.current.scrollTop = 0;
              }}
              onKeyDown={key}
            />
            <button
              type="button"
              aria-label="Mostra Mondi"
              onClick={() => {
                if (open) close();
                else {
                  input.current?.focus({ preventScroll: true });
                  setOpen(true);
                }
              }}
            >
              <IconChevronDown size={18} />
            </button>
          </div>
        )
      )}
      {!inspect && atMax && (
        <div className="tw-limit">
          Limite raggiunto. Rimuovi un Mondo per aggiungerne un altro.
        </div>
      )}
      {status === 'ready' && ids.some((id) => !byId.has(id)) && (
        <small role="alert">
          Scollega i Mondi non più disponibili prima di salvare.
        </small>
      )}
      {inspect && (
        <div
          className="tw-tags tw-measure"
          aria-hidden="true"
          inert
          ref={measure}
        >
          {ids.map(chip)}
        </div>
      )}
      {status === 'ready' && ids.length > 0 && (
        <div className="tw-tags" ref={box}>
          {(inspect && !expanded ? ids.slice(0, fit) : ids).map(chip)}
          {inspect && ids.length > fit && !expanded && (
            <button
              type="button"
              className="tw-more"
              onClick={() => expand(true)}
            >
              +{ids.length - fit}
            </button>
          )}
        </div>
      )}
      {inspect && expanded && (
        <button type="button" className="tw-less" onClick={() => expand(false)}>
          Mostra meno
        </button>
      )}
      {open &&
        status !== 'failed' &&
        !inspect &&
        createPortal(
          <div
            className="temporal-worlds-popup"
            ref={pop}
            style={pos}
            onMouseDown={(e) => e.preventDefault()}
          >
            <div className="tw-head">
              <button
                type="button"
                aria-pressed={!selectedOnly}
                onClick={() => {
                  filter(false);
                  act(0);
                }}
              >
                Tutti
              </button>
              <button
                type="button"
                aria-pressed={selectedOnly}
                onClick={() => {
                  filter(true);
                  act(0);
                }}
              >
                Selezionati ({ids.length})
              </button>
              <button type="button" onClick={close}>
                Fine
              </button>
            </div>
            <div
              role="listbox"
              id={listId}
              aria-label="Mondi disponibili"
              aria-multiselectable="true"
              ref={list}
            >
              {allowed.map((w, i) => {
                const has = ids.includes(w.id);
                return (
                  <button
                    id={listId + i}
                    type="button"
                    role="option"
                    aria-selected={has}
                    disabled={!has && atMax}
                    title={w.name}
                    key={w.id}
                    className={index === i ? 'hovered' : ''}
                    onClick={() => toggle(w.id)}
                    onMouseMove={() => act(i)}
                  >
                    <WorldIcon world={w} />
                    <span>{w.name}</span>
                    <b>{has && <IconCheck size={14} stroke={3} />}</b>
                  </button>
                );
              })}
              {!allowed.length && (
                <p>
                  {status === 'loading'
                    ? 'Caricamento…'
                    : !items.length
                      ? 'Non hai ancora creato Mondi'
                      : selectedOnly && !ids.length
                        ? 'Nessun Mondo selezionato'
                        : 'Nessun risultato'}
                </p>
              )}
            </div>
          </div>,
          document.body,
        )}
    </section>
  );
}
