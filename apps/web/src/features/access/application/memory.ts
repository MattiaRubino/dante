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

type Continuation = Pick<
  MemoryPage,
  'revision' | 'generation' | 'zone' | 'week_end' | 'paused'
> & { cursor: string };

export function useMemory(
  session: WebAuthenticatedSession,
  scope: 'personal' | 'chat',
  search: { term: string; key: string },
) {
  const api = memoryApi(session.csrf_token);
  const client = useQueryClient();
  useEffect(() => {
    const refresh = () => {
      const queryKey = [
        'auth',
        'memory',
        session.account_ref,
        session.auth_session_ref,
      ];
      // Invalidating a pending first page alone reuses its pre-commit promise.
      // Abort that read too. Refetching later pages already restarts at page one.
      void client
        .cancelQueries({
          queryKey,
          predicate: (q) => q.state.data === undefined,
        })
        .then(() => client.invalidateQueries({ queryKey }));
    };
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
      // Do not put personal search text in the shared query key.
      search.key,
    ],
    initialPageParam: null as Continuation | null,
    queryFn: async ({ signal, pageParam }) => {
      const page = await api.list(
        scope,
        pageParam?.cursor ?? null,
        signal,
        search.term,
      );
      // The server authenticates every cursor. Check the returned cut too:
      // never append fields from a different owner revision or civil week.
      if (
        pageParam &&
        (page.revision !== pageParam.revision ||
          page.generation !== pageParam.generation ||
          page.zone !== pageParam.zone ||
          page.week_end !== pageParam.week_end ||
          page.paused !== pageParam.paused)
      )
        throw new Error('conflict');
      return page;
    },
    getNextPageParam: ({
      more,
      revision,
      generation,
      zone,
      week_end,
      paused,
    }) =>
      more
        ? { cursor: more, revision, generation, zone, week_end, paused }
        : null,
    retry: false,
    gcTime: 0,
    staleTime: Infinity,
    // A different device or a tab without the Home channel can commit too.
    refetchOnWindowFocus: 'always',
    refetchOnReconnect: 'always',
  });
  // A date can become effective without a new account revision. The
  // browser only requests a fresh projection, never promotes a local value.
  const { data, refetch } = query;
  useEffect(() => {
    if (scope !== 'personal' || !data) return;
    let boundary = Infinity;
    for (const page of data.pages) {
      // Even a base-only page offers suspension until its displayed week ends.
      boundary = Math.min(boundary, Date.parse(page.week_end));
      for (const entry of page.entries)
        for (const field of entry.fields) {
          const at = field.pending ? field.since : field.until;
          if (at) boundary = Math.min(boundary, Date.parse(at));
        }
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
