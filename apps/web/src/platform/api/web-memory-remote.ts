import {
  HealthPermissionState,
  type HealthPermissionChoice,
  healthPermissionRead,
  healthPermissionDecide,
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
    if (!response.ok)
      throw new Error(response.status === 409 ? 'conflict' : 'unavailable');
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
    ) {
      const result = await healthPermissionDecide(
        {
          expected,
          decision,
          confirm_erasure: decision === 'revoke',
          request,
          purpose: 'health_proposals',
          notice_version: 1,
        },
        {},
        transport,
      );
      const value = readPermission(result.data);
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
    async apply(this: void, command: MemoryChange) {
      return MemoryResult.parse(
        (await memoryApply(command, {}, transport)).data,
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
