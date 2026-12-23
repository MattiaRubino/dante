import {
  MemoryPage,
  MemoryResult,
  memoryList,
  memoryApply,
  type MemoryChange,
} from '@dante/api-client';
import { createWebFetch } from './web-fetch';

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
    async list(
      scope: 'personal' | 'chat',
      cursor: MemoryPage['more'],
      signal: AbortSignal,
    ) {
      return MemoryPage.parse(
        (await memoryList({ cursor, scope }, { signal }, transport)).data,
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
