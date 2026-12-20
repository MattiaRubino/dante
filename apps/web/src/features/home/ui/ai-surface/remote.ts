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
      ChatPage.parse((await chatWindow(q, { signal }, transport)).data),
    change: async (q: ChatChange) =>
      ChatReceipt.parse((await chatChange(q, {}, transport)).data),
    send: async (q: ChatSend) =>
      ChatReceipt.parse((await chatSend(q, {}, transport)).data),
  };
}
export type Api = ReturnType<typeof remote>;
