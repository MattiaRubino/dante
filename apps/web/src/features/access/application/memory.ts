import { useInfiniteQuery } from '@tanstack/react-query';
import {
  memoryApi,
  type MemoryPage,
} from '../../../platform/api/web-memory-remote';
import type { WebAuthenticatedSession } from './account-settings';

export type {
  MemoryChange,
  MemoryEntry,
  MemoryField,
  FieldChange,
} from '../../../platform/api/web-memory-remote';

export function useMemory(session: WebAuthenticatedSession) {
  const api = memoryApi(session.csrf_token);
  const query = useInfiniteQuery({
    queryKey: ['auth', 'memory', session.account_ref, session.auth_session_ref],
    initialPageParam: null as MemoryPage['more'],
    queryFn: ({ signal, pageParam }) => api.list(pageParam, signal),
    getNextPageParam: (page) => page.more,
    retry: false,
    gcTime: 0,
    staleTime: Infinity,
  });
  return { query, apply: api.apply };
}
