import {
  chatChange,
  chatSend,
  chatWindow,
  chatTurnOutcome,
  chatViewPresented,
  PresentationV1,
  ChatOutcomeV1,
  type ChatOutcomeQuery,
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
import { isPlacementWindow } from '../../../temporal/placement-window';
import type { ChatSession } from './surface-types';

export class ChatFault extends Error {}

// Match the server's literal citation check. The only safe repetition is
// the entire content repeated without any other surrounding text.
export function canQuote(
  text: string | null | undefined,
  excerpt: string | null | undefined,
) {
  if (!text || !excerpt || !text.includes(excerpt)) return false;
  return (
    text.indexOf(excerpt) === text.lastIndexOf(excerpt) ||
    !text.replaceAll(excerpt, '').trim()
  );
}

// Validate the full window before it enters the query cache. A syntactically
// valid payload can still target another thread or skip an ancestor.
function projectWindow(q: ChatWindow, page: ChatPage) {
  const { turns } = page;
  const requests = new Set<string>();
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
      (turn.activity_options &&
        (turn.instance_decision ||
          turn.activity_options.length !== 2 ||
          new Set(turn.activity_options).size !== 2 ||
          turn.activity_options.some(
            (value) =>
              !/^\d{4}-\d{2}-\d{2} · (?:[01]\d|2[0-3]):[0-5]\d$/.test(value),
          ))) ||
      ((turn.instance_decision || turn.activity_options) &&
        (page.item.archived ||
          page.item.pending ||
          turn.status !== 'completed' ||
          !turn.answer ||
          turn.id !== page.head ||
          turn.id !== page.tip ||
          page.newer)) ||
      seen.has(turn.id) ||
      requests.has(turn.request) ||
      !turn.variants.includes(turn.id) ||
      (index > 0 && turn.parent !== turns[index - 1]?.id)
    )
      throw new ChatFault('conflict');
    seen.add(turn.id);
    requests.add(turn.request);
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

type Operation =
  'send' | 'change' | 'library' | 'window' | 'outcome' | 'presented';
function problem(operation: Operation, status: number, body: unknown) {
  const code =
    body && typeof body === 'object' && 'code' in body ? body.code : undefined;
  const send = operation === 'send';
  if (status === 422) {
    if (send && code === 'chat.protected_content') return 'health';
    if (send && code === 'chat.protected_context') return 'healthContext';
    if (send && code === 'watch.invalid_deadline') return 'deadline';
    if (
      send &&
      (code === 'chat.length' ||
        (code === 'request.validation_failed' &&
          body &&
          typeof body === 'object' &&
          'errors' in body &&
          Array.isArray(body.errors) &&
          body.errors.some(
            (e: unknown) =>
              e &&
              typeof e === 'object' &&
              'pointer' in e &&
              e.pointer === '/question' &&
              'code' in e &&
              e.code === 'too_long',
          )))
    )
      return 'length';
    return 'validation';
  }
  if (status === 404) return 'missing';
  if (status === 409) {
    if (send && code === 'chat.quote') return 'quote';
    if (send && code === 'chat.busy') return 'busy';
    if (code === 'chat.conflict' || (send && code === 'watch.intent_conflict'))
      return 'conflict';
  }
  if (send && status === 412 && code === 'watch.stale_revision') return 'stale';
  if (send && status === 429) {
    if (code === 'chat.budget') return 'budget';
    if (code === 'chat.busy' || code === 'watch.busy') return 'busy';
  }
  if (send && status === 503 && code === 'chat.disabled') return 'disabled';
  return 'network';
}

// Generated objects strip unknown fields. Reject such a projection, including
// extra fields inside a part, before using even its synchronization hints.
function closed(raw: unknown, parsed: unknown): boolean {
  if (!parsed || typeof parsed !== 'object') return raw === parsed;
  if (
    !raw ||
    typeof raw !== 'object' ||
    Object.keys(raw).length !== Object.keys(parsed).length
  )
    return false;
  return Object.entries(parsed).every(
    ([key, value]) =>
      Object.hasOwn(raw, key) && closed(Reflect.get(raw, key), value),
  );
}
function projection(q: ChatOutcomeQuery, raw: unknown) {
  const result = ChatOutcomeV1.safeParse(raw);
  if (
    !result.success ||
    !closed(raw, result.data) ||
    result.data.id !== q.id ||
    result.data.request !== q.request
  )
    throw new ChatFault('conflict');
  const keys = new Set<string>();
  for (const part of result.data.parts) {
    const key = part.clause + ':' + part.kind;
    if (keys.has(key)) throw new ChatFault('conflict');
    keys.add(key);
    if (part.kind === 'availability') {
      const interval = part.window;
      if ((part.result === 'WINDOW') !== !!interval)
        throw new ChatFault('conflict');
      if (interval && !isPlacementWindow(interval))
        throw new ChatFault('conflict');
    }
    if (
      part.kind === 'move' &&
      part.current &&
      (part.result !== 'committed' || !isPlacementWindow(part.current))
    ) {
      throw new ChatFault('conflict');
    }
    if (
      part.kind === 'watch' &&
      part.current &&
      (part.admission !== 'ACCEPTED' ||
        (part.current.card_ref && part.current.state !== 'PUBLISHED'))
    )
      throw new ChatFault('conflict');
  }
  return result.data;
}

export function remote(
  session: ChatSession | undefined,
  onExpired: () => void,
  surface: string = crypto.randomUUID(),
) {
  const request = createWebFetch(globalThis.fetch);
  const transport =
    (operation: Operation): typeof fetch =>
    async (input, init) => {
      if (!session) throw new ChatFault('session');
      const deadline = AbortSignal.timeout(15000);
      const response = await request(input, {
        ...init,
        signal: init?.signal
          ? AbortSignal.any([init.signal, deadline])
          : deadline,
        cache: 'no-store',
        redirect: 'error',
        headers: {
          ...init?.headers,
          'X-Dante-CSRF': session.csrf_token,
          ...(operation === 'window' ||
          operation === 'presented' ||
          operation === 'send'
            ? { 'X-Dante-Chat-Surface': surface }
            : {}),
        },
      });
      init?.signal?.throwIfAborted();
      if (response.status === 401 || response.status === 403) {
        onExpired();
        throw new ChatFault('session');
      }
      if (!response.ok) {
        const body: unknown = await response.json().catch(() => null);
        throw new ChatFault(problem(operation, response.status, body));
      }
      return response;
    };
  async function windowRead(q: ChatWindow, signal: AbortSignal) {
    const response = await chatWindow(q, { signal }, transport('window'));
    const page = projectWindow(q, ChatPage.parse(response.data));
    const event = page.presentation;
    if (event) {
      const last = page.turns.at(-1);
      if (
        event.surface_ref !== surface ||
        event.id !== q.id ||
        event.turn !== page.head ||
        event.turn !== page.tip ||
        !last ||
        event.turn !== last.id ||
        !last.answer ||
        last.status !== 'completed' ||
        page.newer ||
        page.item.archived ||
        page.item.pending ||
        event.revision !== page.item.revision ||
        new Set(event.ordered_options).size !== event.ordered_options.length
      )
        throw new ChatFault('conflict');
    }
    return {
      page,
      enabled: response.headers.get('X-Dante-Chat-Outcome') === '1',
      includeCurrent: response.headers.get('X-Dante-Move-Current') === '1',
    };
  }
  return {
    library: async (q: ChatQuery, signal: AbortSignal) =>
      ChatLibrary.parse(
        (await chatLibrary(q, { signal }, transport('library'))).data,
      ),
    presented: async (event: PresentationV1, signal: AbortSignal) => {
      const proof = PresentationV1.parse(event);
      if (
        proof.surface_ref !== surface ||
        new Set(proof.ordered_options).size !== proof.ordered_options.length
      )
        throw new ChatFault('conflict');
      const response = await chatViewPresented(
        proof,
        { signal },
        transport('presented'),
      );
      if (response.status !== 204) throw new ChatFault('conflict');
    },
    page: async (q: ChatWindow, signal: AbortSignal) =>
      (await windowRead(q, signal)).page,
    recover: async ({ id, request }: ChatOutcomeQuery, signal: AbortSignal) => {
      const { page, enabled, includeCurrent } = await windowRead(
        { id },
        signal,
      );
      const match = page.turns.find((t) => t.request === request);
      const legacy = match
        ? { turn: match.id, branch: undefined, sync: ['timeline', 'plan'] }
        : undefined;
      if (!enabled) return legacy;
      let body: unknown;
      try {
        body = (
          await chatTurnOutcome(
            includeCurrent
              ? { id, request, include_current: true }
              : { id, request },
            { signal },
            transport('outcome'),
          )
        ).data;
      } catch (e) {
        if (
          signal.aborted ||
          (e instanceof ChatFault &&
            !['network', 'missing'].includes(e.message))
        )
          throw e;
        return legacy;
      }
      const { turn, sync, parts } = projection({ id, request }, body);
      const placements = parts.flatMap((part) =>
        part.kind === 'move' && part.current
          ? [{ clause: part.clause, current: part.current }]
          : [],
      );
      if (match && match.id !== turn) throw new ChatFault('conflict');
      if (!match) {
        const { page: anchored } = await windowRead(
          { id, branch: turn },
          signal,
        );
        if (!anchored.turns.some((t) => t.id === turn && t.request === request))
          throw new ChatFault('conflict');
      }
      return {
        turn,
        branch: match ? undefined : turn,
        sync,
        ...(placements.length ? { placements } : {}),
      };
    },
    change: async (q: ChatChange, signal?: AbortSignal) =>
      ChatReceipt.parse(
        (await chatChange(q, { signal: signal ?? null }, transport('change')))
          .data,
      ),
    send: async (q: ChatSend, signal?: AbortSignal) => {
      const response = await chatSend(
        q,
        { signal: signal ?? null },
        transport('send'),
      );
      const receipt = ChatReceipt.parse(response.data);
      return {
        ...receipt,
        memoryChanged:
          receipt.state === 'completed' &&
          response.headers.get('X-Dante-Chat-Sync') === 'memory',
      };
    },
  };
}
export type Api = ReturnType<typeof remote>;
