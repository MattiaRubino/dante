import {
  chatChange,
  chatSend,
  chatWindow,
  chatLibrary,
  ChatLibrary,
  ChatPage,
  ChatReceipt,
  type ChatSend,
  type ChatWindow,
  type ChatChange,
  type ChatQuery,
} from '@dante/api-client';
import { createWebFetch } from '../../../../platform/api/web-fetch';
import type { ChatSession } from './surface-types';

export class ChatFault extends Error {}
// Validate the full window before it enters the query cache. A syntactically
// valid payload can still target another thread or skip an ancestor.
function projectWindow(q: ChatWindow, page: ChatPage) {
  const { turns } = page;
  const seen = new Set<string>();
  if (
    page.item.id !== q.id ||
    !turns.length ||
    (!q.branch && page.tip !== page.head) ||
    (!page.newer && turns.at(-1)?.id !== page.tip) ||
    (q.after && turns[0]?.parent !== q.after) ||
    (q.branch && !q.before && !q.after && !turns.some((t) => t.id === q.branch))
  )
    throw new ChatFault('conflict');
  for (const [index, turn] of turns.entries()) {
    if (
      seen.has(turn.id) ||
      !turn.variants.includes(turn.id) ||
      (index > 0 && turn.parent !== turns[index - 1]?.id)
    )
      throw new ChatFault('conflict');
    seen.add(turn.id);
  }
  return {
    ...page,
    turns: turns.map((turn) =>
      turn.status === 'completed' ? turn : { ...turn, answer: null },
    ),
  };
}
// Only re-read an admitted turn. Use the existing cadence for a historical
// page, clock skew or a slow provider. Never schedule a retry after an error.
export function nextRead(
  page: ChatPage | undefined,
  error: unknown,
  now: number,
) {
  if (error || !page?.item.pending) return false;
  const last = page.turns.at(-1);
  if (!last || last.id !== page.head || last.status !== 'running') return 1100;
  const age = now - Date.parse(last.created);
  return age >= 0 && age < 3000 ? 400 : 1100;
}

export function remote(
  session: ChatSession | undefined,
  onExpired: () => void,
) {
  const request = createWebFetch(globalThis.fetch);
  const transport: typeof fetch = async (input, init) => {
    if (!session) throw new ChatFault('session');
    const deadline = AbortSignal.timeout(15000);
    const response = await request(input, {
      ...init,
      signal: init?.signal
        ? AbortSignal.any([init.signal, deadline])
        : deadline,
      cache: 'no-store',
      redirect: 'error',
      headers: { ...init?.headers, 'X-Dante-CSRF': session.csrf_token },
    });
    if (response.status === 401 || response.status === 403) {
      onExpired();
      throw new ChatFault('session');
    }
    if (!response.ok) {
      const result = (await response.json().catch(() => null)) as {
        code?: unknown;
      } | null;
      throw new ChatFault(
        typeof result?.code === 'string' && result.code.startsWith('chat.')
          ? result.code.slice(5)
          : response.status === 422
            ? 'length'
            : 'network',
      );
    }
    return response;
  };
  return {
    library: async (q: ChatQuery, signal: AbortSignal) =>
      ChatLibrary.parse((await chatLibrary(q, { signal }, transport)).data),
    page: async (q: ChatWindow, signal: AbortSignal) =>
      projectWindow(
        q,
        ChatPage.parse((await chatWindow(q, { signal }, transport)).data),
      ),
    change: async (q: ChatChange) =>
      ChatReceipt.parse((await chatChange(q, {}, transport)).data),
    send: async (q: ChatSend) =>
      ChatReceipt.parse((await chatSend(q, {}, transport)).data),
  };
}
export type Api = ReturnType<typeof remote>;
