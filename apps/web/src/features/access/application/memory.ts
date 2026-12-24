import { useEffect } from 'react';
import {
  useInfiniteQuery,
  useQueryClient,
  useQuery,
} from '@tanstack/react-query';
import {
  memoryApi,
  type MemoryPage,
} from '../../../platform/api/web-memory-remote';
import type { WebAuthenticatedSession } from './account-settings';

export type {
  MemoryPage,
  MemoryChange,
  MemoryEntry,
  MemoryField,
  FieldChange,
} from '../../../platform/api/web-memory-remote';

export function useMemory(
  session: WebAuthenticatedSession,
  scope: 'personal' | 'chat',
) {
  const api = memoryApi(session.csrf_token);
  const client = useQueryClient();
  useEffect(() => {
    const refresh = () =>
      void client.invalidateQueries({
        queryKey: [
          'auth',
          'memory',
          session.account_ref,
          session.auth_session_ref,
        ],
      });
    window.addEventListener('dante:memory-changed', refresh);
    return () => window.removeEventListener('dante:memory-changed', refresh);
  }, [client, session.account_ref, session.auth_session_ref]);
  const query = useInfiniteQuery({
    queryKey: [
      'auth',
      'memory',
      session.account_ref,
      session.auth_session_ref,
      scope,
    ],
    initialPageParam: null as MemoryPage['more'],
    queryFn: ({ signal, pageParam }) => api.list(scope, pageParam, signal),
    getNextPageParam: (page) => page.more,
    retry: false,
    gcTime: 0,
    staleTime: Infinity,
  });
  // A date can become effective without a new account revision. The
  // browser only requests a fresh projection, never promotes a local value.
  const { data, refetch } = query;
  useEffect(() => {
    if (scope !== 'personal' || !data) return;
    let boundary = Infinity;
    for (const page of data.pages)
      for (const entry of page.entries)
        for (const field of entry.fields) {
          const at = field.pending ? field.since : field.until;
          if (at) boundary = Math.min(boundary, Date.parse(at));
        }
    if (!Number.isFinite(boundary)) return;
    const remaining = boundary - Date.now();
    const id = window.setTimeout(
      () => void refetch(),
      remaining <= 0 ? 60_000 : Math.min(remaining, 2_147_483_647),
    );
    return () => window.clearTimeout(id);
  }, [scope, data, query.dataUpdatedAt, refetch]);
  return { query, apply: api.apply };
}

export function useHealthPermission(session: WebAuthenticatedSession) {
  const api = memoryApi(session.csrf_token);
  const query = useQuery({
    queryKey: [
      'auth',
      'health-permission',
      session.account_ref,
      session.auth_session_ref,
    ],
    queryFn: ({ signal }) => api.permission(signal),
    retry: false,
    gcTime: 0,
    staleTime: 0,
    refetchOnMount: 'always',
  });
  return { query, decide: api.decidePermission };
}
