import { afterEach, describe, it, expect, vi } from 'vitest';
import { nextRead, remote } from './remote';

const id = crypto.randomUUID();
const turn = crypto.randomUUID();
const head = crypto.randomUUID();
const session = {
  account_ref: crypto.randomUUID(),
  auth_session_ref: crypto.randomUUID(),
  csrf_token: 'synthetic',
};
const created = '2026-01-08T15:00:00Z';
function fixture() {
  const initial = {
    id: turn,
    variants: [turn],
    parent: null,
    request: crypto.randomUUID(),
    question: 'One',
    answer: 'First',
    status: 'completed',
    created,
    finished: created,
    quote: null,
    excerpt: null,
  };
  const next = {
    ...initial,
    id: head,
    variants: [head],
    parent: turn,
    request: crypto.randomUUID(),
    question: 'Two',
    answer: 'Second',
  };
  return {
    item: {
      id,
      title: 'Example',
      updated: created,
      revision: 2,
      pending: false,
      pinned: false,
      archived: false,
      unread: true,
      match: null,
      excerpt: null,
    },
    turns: [initial, next],
    head,
    tip: head,
    older: false,
    newer: false,
  };
}
function transport(body: unknown, status = 200) {
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValue(Response.json(body, { status }));
  vi.stubGlobal('fetch', fetcher);
  const expire = vi.fn();
  const api = remote(session, expire);
  return {
    fetcher,
    expire,
    read: (branch?: string) =>
      api.page({ id, branch: branch ?? null }, new AbortController().signal),
  };
}
afterEach(() => vi.unstubAllGlobals());

describe('authenticated chat windows', () => {
  it('only accelerates successful reads of a recently admitted active tip', async () => {
    const body = fixture();
    const now = Date.parse(created);
    expect(nextRead(undefined, null, now)).toBe(false);
    expect(nextRead(await transport(body).read(), null, now)).toBe(false);
    body.item.pending = true;
    body.turns[1]!.status = 'running';
    const page = await transport(body).read();
    expect(nextRead(page, null, now)).toBe(400);
    expect(nextRead(page, null, now + 3000)).toBe(1100);
    expect(nextRead(page, null, now - 1)).toBe(1100);
    expect(nextRead({ ...page, head: turn }, null, now)).toBe(1100);
    expect(nextRead(page, Error('offline'), now)).toBe(false);
  });
  it('uses the generated request with the session CSRF proof, no redirects and no cache', async () => {
    const page = fixture();
    const { read, fetcher, expire } = transport(page);
    expect(await read(turn)).toEqual(page);
    expect(fetcher).toHaveBeenCalledTimes(1);
    const init = fetcher.mock.calls[0]?.[1];
    expect(init).toMatchObject({
      credentials: 'same-origin',
      redirect: 'error',
      cache: 'no-store',
      method: 'POST',
    });
    expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('synthetic');
    expect(expire).not.toHaveBeenCalled();
  });
  it.each(['running', 'refused', 'unknown', 'stopped', 'deleted'])(
    'does not expose text from a %s result',
    async (status) => {
      const page = fixture();
      const row = page.turns[1]!;
      row.status = status;
      const { read } = transport(page);
      const parsed = await read();
      expect(parsed.turns[0]?.answer).toBe('First');
      expect(parsed.turns[1]?.answer).toBeNull();
    },
  );
  it.each(['destination', 'duplicate', 'chain', 'tip', 'variant', 'branch'])(
    'refuses invalid %s before cache publication',
    async (kind) => {
      const page = fixture();
      const last = page.turns[1]!;
      if (kind === 'destination') page.item.id = crypto.randomUUID();
      if (kind === 'duplicate') {
        page.turns.push(last);
      }
      if (kind === 'chain') last.parent = crypto.randomUUID();
      if (kind === 'tip') page.tip = crypto.randomUUID();
      if (kind === 'variant') last.variants = [turn];
      const { read } = transport(page);
      await expect(
        read(kind === 'branch' ? crypto.randomUUID() : undefined),
      ).rejects.toThrow('conflict');
    },
  );
  it.each([401, 403])(
    'expires the local workspace on HTTP %i',
    async (status) => {
      const { read, expire, fetcher } = transport({}, status);
      await expect(read()).rejects.toThrow('session');
      expect(expire).toHaveBeenCalledOnce();
      expect(fetcher).toHaveBeenCalledOnce();
    },
  );
});
