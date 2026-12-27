import {
  HealthPermissionState,
  type HealthPermissionChoice,
  healthPermissionRead,
  healthPermissionDecide,
  healthPermissionReceipt,
  memoryChangeReceipt,
  MemoryPage,
  MemoryResult,
  memoryList,
  memoryApply,
  type MemoryChange,
} from '@dante/api-client';
import { createWebFetch } from './web-fetch';

function readPermission(data: unknown) {
  const value = HealthPermissionState.parse(data);
  if (
    (value.revision === null) !== (value.changed_at === null) ||
    ((value.granted || value.paused) && !value.revision) ||
    (value.granted && value.paused)
  )
    throw new Error('unavailable');
  return value;
}

// Only a definite refusal rules out a lost acknowledgement. In particular,
// a gateway timeout can follow a committed transaction.
class Refusal extends Error {}

async function acknowledged<T>(
  write: () => Promise<T>,
  lookup: () => Promise<T>,
  beginLookup: () => boolean,
): Promise<T> {
  try {
    return await write();
  } catch (reason) {
    if (reason instanceof Refusal) throw reason;
  }
  if (!beginLookup()) throw new Error('unavailable');
  try {
    // This operation can only inspect a receipt. A missing proof is
    // inconclusive, never permission to submit a second command.
    return await lookup();
  } catch {
    throw new Error('unavailable');
  }
}

export function memoryApi(token: string) {
  const send = createWebFetch(globalThis.fetch);
  const transport: typeof globalThis.fetch = async (input, init) => {
    const headers = new Headers(init?.headers);
    headers.set('X-Dante-CSRF', token);
    const timeout = AbortSignal.timeout(15000);
    const response = await send(input, {
      ...init,
      headers,
      cache: 'no-store',
      redirect: 'error',
      signal: init?.signal ? AbortSignal.any([init.signal, timeout]) : timeout,
    });
    if (
      response.status >= 400 &&
      response.status < 500 &&
      response.status !== 408
    )
      throw new Refusal(response.status === 409 ? 'conflict' : 'unavailable');
    if (!response.ok) throw new Error('unavailable');
    return response;
  };
  return {
    async permission(this: void, signal: AbortSignal) {
      const result = await healthPermissionRead(
        { purpose: 'health_proposals' },
        { signal },
        transport,
      );
      return readPermission(result.data);
    },
    async decidePermission(
      this: void,
      expected: HealthPermissionState['revision'],
      decision: HealthPermissionChoice['decision'],
      request: string,
      beginLookup: () => boolean = () => true,
    ) {
      const command: HealthPermissionChoice = {
        expected,
        decision,
        confirm_erasure: decision === 'revoke',
        request,
        purpose: 'health_proposals',
        notice_version: 1,
      };
      const value = await acknowledged(
        async () =>
          readPermission(
            (await healthPermissionDecide(command, {}, transport)).data,
          ),
        async () =>
          readPermission(
            (await healthPermissionReceipt(command, {}, transport)).data,
          ),
        beginLookup,
      );
      if (
        !value.revision ||
        value.revision === expected ||
        value.granted !== (decision === 'grant' || decision === 'resume') ||
        value.paused !== (decision === 'pause')
      )
        throw new Error('unavailable');
      return value;
    },
    async list(
      scope: 'personal' | 'chat',
      cursor: MemoryPage['more'],
      signal: AbortSignal,
      search = '',
    ) {
      return MemoryPage.parse(
        (
          await memoryList(
            { cursor, scope, ...(search ? { search } : {}) },
            { signal },
            transport,
          )
        ).data,
      );
    },
    async apply(
      this: void,
      command: MemoryChange,
      beginLookup: () => boolean = () => true,
    ) {
      const original = structuredClone(command);
      return acknowledged(
        async () =>
          MemoryResult.parse((await memoryApply(original, {}, transport)).data),
        async () => {
          const receipt = MemoryResult.parse(
            (await memoryChangeReceipt(original, {}, transport)).data,
          );
          if (!receipt.replay) throw new Error('unavailable');
          return receipt;
        },
        beginLookup,
      );
    },
  };
}

export type {
  MemoryChange,
  MemoryEntry,
  MemoryField,
  MemoryPage,
  FieldChange,
} from '@dante/api-client';
