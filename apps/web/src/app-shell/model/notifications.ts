import {
  CheckResult,
  NotificationBadge,
  NotificationPage,
  Receipt,
  notificationBadge,
  notificationOpen,
  notificationMoveOpen,
  notificationList,
  notificationConfirm,
  notificationRefresh,
  notificationStop,
  notificationRevise,
  type Item,
  type Offer,
  type NotificationQuery,
} from '@dante/api-client';
import { createWebFetch } from '../../platform/api/web-fetch';

export type Action =
  | { kind: 'openMove'; ref: string }
  | { kind: 'confirm'; offer: Offer }
  | { kind: 'stop'; item: Item }
  | { kind: 'revise'; item: Item; deadline: string }
  | { kind: 'open'; item: Item; card: string }
  | { kind: 'refresh'; item: Item };

export type Cursor = {
  more: string | null;
  more_offers: string | null;
  more_moves: string | null;
} | null;

export class WatchCapacityError extends Error {}

export function notificationsApi(token: string, scope: AbortSignal) {
  const send = createWebFetch(globalThis.fetch);
  const transport: typeof globalThis.fetch = async (input, init) => {
    const headers = new Headers(init?.headers);
    headers.set('X-Dante-CSRF', token);
    scope.throwIfAborted();
    const signals = [scope, AbortSignal.timeout(15000)];
    if (init?.signal) signals.push(init.signal);
    const res = await send(input, {
      ...init,
      headers,
      cache: 'no-store',
      redirect: 'error',
      signal: AbortSignal.any(signals),
    });
    scope.throwIfAborted();
    if (!res.ok) {
      const problem: unknown = res.status === 409 ? await res.json() : null;
      if (res.status === 422) throw new Error('invalid');
      if (problem && typeof problem === 'object' && 'code' in problem) {
        if (problem.code === 'watch.invalid_deadline')
          throw new Error('invalid');
        if (
          problem.code === 'watch.capacity' &&
          'status' in problem &&
          problem.status === 409
        )
          throw new WatchCapacityError();
      }
      throw new Error('unavailable');
    }
    return res;
  };
  return {
    async badge(signal: AbortSignal) {
      return NotificationBadge.parse(
        (await notificationBadge({ signal }, transport)).data,
      ).unread;
    },
    async page(
      section: NotificationQuery['section'],
      cursor: Cursor,
      signal: AbortSignal,
    ) {
      const result = NotificationPage.parse(
        (
          await notificationList(
            {
              section,
              before: cursor?.more,
              offers_before: cursor?.more_offers,
              moves_before: cursor?.more_moves,
            },
            { signal },
            transport,
          )
        ).data,
      );
      // The collections can run out independently. Never append their first page twice.
      if (cursor && !cursor.more) {
        result.items = [];
        result.more = null;
      }
      if (cursor && !cursor.more_offers) {
        result.offers = [];
        result.more_offers = null;
      }
      if (cursor && !cursor.more_moves) {
        result.moves = [];
        result.more_moves = null;
      }
      return result;
    },
    async act(action: Action) {
      if (action.kind === 'confirm') {
        const { id, request, clause } = action.offer;
        return Receipt.parse(
          (await notificationConfirm({ id, request, clause }, {}, transport))
            .data,
        );
      }
      if (action.kind === 'openMove')
        return NotificationBadge.parse(
          (await notificationMoveOpen({ ref: action.ref }, {}, transport)).data,
        );
      const { ref, revision } = action.item;
      if (action.kind === 'open')
        return NotificationBadge.parse(
          (await notificationOpen({ ref, card: action.card }, {}, transport))
            .data,
        );
      if (action.kind === 'refresh')
        return CheckResult.parse(
          (await notificationRefresh({ ref }, {}, transport)).data,
        );
      const target = { ref, revision, request: crypto.randomUUID() };
      const response =
        action.kind === 'stop'
          ? await notificationStop(target, {}, transport)
          : await notificationRevise(
              { ...target, local_deadline: action.deadline },
              {},
              transport,
            );
      return Receipt.parse(response.data);
    },
  };
}
