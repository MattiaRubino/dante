import { useLayoutEffect, useRef, type RefObject } from 'react';
import type { ChatPage } from '@dante/api-client';

// Only opaque positions live here, never a DOM node or a copy of the message.
type Anchor = { turn: string; block: number; top: number; fraction: number };
export type Positions = Map<string, Anchor>;
const blocks = '.me, .by, .response > *, .typing, .lastline';
function capture(root: HTMLElement): Anchor | undefined {
  const edge = root.getBoundingClientRect().top;
  for (const article of root.querySelectorAll<HTMLElement>('[data-turn]')) {
    if (article.getBoundingClientRect().bottom <= edge) continue;
    const turn = article.dataset.turn;
    if (!turn) continue;
    const parts = article.querySelectorAll<HTMLElement>(blocks);
    for (let i = 0; i < parts.length; i++) {
      const rect = parts[i]!.getBoundingClientRect();
      if (rect.bottom > edge && rect.height > 0)
        return {
          turn,
          block: i,
          top: rect.top - edge,
          fraction: (edge - rect.top) / rect.height,
        };
    }
  }
}
function offset(root: HTMLElement, node: Element) {
  return (
    root.scrollTop +
    node.getBoundingClientRect().top -
    root.getBoundingClientRect().top
  );
}
function restore(root: HTMLElement, anchor: Anchor) {
  const item = root.querySelector(
    '[data-turn="' + CSS.escape(anchor.turn) + '"]',
  );
  if (!item) return false;
  const node = item.querySelectorAll(blocks)[anchor.block] ?? item;
  const y =
    anchor.top >= 0
      ? anchor.top
      : -anchor.fraction * node.getBoundingClientRect().height;
  root.scrollTo(0, offset(root, node) - y);
  return true;
}
type Reading = {
  root: RefObject<HTMLDivElement | null>;
  inner: RefObject<HTMLDivElement | null>;
  page: ChatPage | undefined;
  position: string;
  positions: Positions;
  active: boolean;
  hit: string | undefined;
  local: string | undefined;
  setAway: (value: boolean) => void;
  read: () => void;
};
export function useReading({
  root,
  inner,
  page,
  active,
  position,
  positions,
  hit,
  local,
  setAway,
  read,
}: Reading) {
  const initialized = useRef(false);
  const following = useRef(true);
  const last = page?.turns.at(-1);
  const previous = useRef<string | undefined>(undefined);
  useLayoutEffect(() => {
    const el = root.current,
      content = inner.current;
    if (!el || !content || !active || (!page && !local)) return;
    const selectionActive = () => {
      const sel = window.getSelection();
      return !!sel && !sel.isCollapsed && el.contains(sel.anchorNode);
    };
    const focusInside = () =>
      el !== document.activeElement && el.contains(document.activeElement);
    const paused = () => selectionActive() || focusInside();
    function remember() {
      const anchor = capture(el!);
      if (!anchor) return;
      positions.delete(position);
      if (positions.size >= 48)
        positions.delete(positions.keys().next().value!);
      positions.set(position, anchor);
    }
    // A reflow can emit scroll or selectionchange before ResizeObserver.
    // Keep the last measured passage until layout has been reconciled.
    let width = content.offsetWidth;
    let height = content.offsetHeight;
    const measure = () => {
      if (!el.clientHeight) return;
      following.current =
        el.scrollHeight - el.scrollTop - el.clientHeight < 16 && !paused();
      if (following.current) positions.delete(position);
      else remember();
      setAway(!following.current || !!page?.newer);
    };
    const bottom = () => {
      el.scrollTo(0, el.scrollHeight);
    };
    const current = last?.id + ':' + last?.status;
    const arrived =
      previous.current !== undefined &&
      previous.current !== current &&
      last?.status === 'completed';
    previous.current = current;
    const old = positions.get(position);
    const target =
      hit && el.querySelector('[data-turn="' + CSS.escape(hit) + '"]');
    if (!initialized.current && target) {
      el.scrollTo(0, offset(el, target));
    } else if (old && !paused() && !local) {
      if (!restore(el, old)) bottom();
    } else if (!paused() && (following.current || local)) {
      bottom();
      if (arrived) {
        const answer = el.querySelector(
          '[data-turn="' + CSS.escape(last.id) + '"] .answer',
        );
        if (answer) el.scrollTo(0, Math.min(el.scrollTop, offset(el, answer)));
      }
    }
    initialized.current = true;
    measure();
    const reconcile = () => {
      if (!el.clientHeight) return;
      width = content.offsetWidth;
      height = content.offsetHeight;
      if (paused()) return;
      const anchor = positions.get(position);
      if (following.current) bottom();
      else if (anchor) restore(el, anchor);
      measure();
    };
    const onScroll = () => {
      if (width !== content.offsetWidth || height !== content.offsetHeight)
        return;
      measure();
    };
    const resize = new ResizeObserver(reconcile);
    resize.observe(content);
    resize.observe(el);
    el.addEventListener('scroll', onScroll, { passive: true });
    document.addEventListener('selectionchange', onScroll);
    return () => {
      resize.disconnect();
      el.removeEventListener('scroll', onScroll);
      document.removeEventListener('selectionchange', onScroll);
    };
  }, [
    active,
    root,
    inner,
    hit,
    last?.id,
    last?.status,
    local,
    page,
    position,
    positions,
    setAway,
  ]);

  // Being at the bottom of a scroller is insufficient when the whole chat
  // is above the viewport, e.g. while the user is working on the Timeline.
  useLayoutEffect(() => {
    const el = root.current;
    if (
      !active ||
      !el ||
      !page?.item.unread ||
      page.newer ||
      last?.id !== page.head ||
      last.status !== 'completed'
    )
      return;
    const reply = el.querySelector(
      '[data-turn="' + CSS.escape(last.id) + '"] .answer',
    );
    if (!reply || typeof IntersectionObserver === 'undefined') return;
    const observer = new IntersectionObserver((entries) => {
      if (
        !document.hidden &&
        entries.some((e) => e.isIntersecting && e.intersectionRect.height > 0)
      )
        read();
    });
    const observe = () => {
      observer.disconnect();
      if (!document.hidden) observer.observe(reply);
    };
    observe();
    document.addEventListener('visibilitychange', observe);
    return () => {
      observer.disconnect();
      document.removeEventListener('visibilitychange', observe);
    };
  }, [root, page, active, last?.id, last?.status, read]);
}
