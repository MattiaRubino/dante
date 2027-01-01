import { afterEach, describe, it, expect, vi } from 'vitest';
import { createElement, type ComponentProps } from 'react';
import {
  cleanup,
  fireEvent,
  render,
  waitFor,
  act,
} from '@testing-library/react';
import { i18n } from '../../../../bootstrap/i18n';
import Conversation from './conversation';
import * as timelineRuntime from '../../../temporal/timeline-runtime-boundary';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';
import { Thread } from './thread';
import { Options } from './controls';
import ResponseText from './markdown';
import { canQuote, nextRead, remote } from './remote';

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
    instance_decision: false,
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
      isolated: false,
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
    api,
    read: (branch?: string) =>
      api.page({ id, branch: branch ?? null }, new AbortController().signal),
  };
}
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('private chat presentation', () => {
  it('switches isolation in both directions without invoking delete', async () => {
    await i18n.changeLanguage('it');
    const change = vi.fn();
    for (const isolated of [false, true]) {
      const item = { ...fixture().item, isolated };
      const menu = render(
        createElement(Options, {
          item,
          change,
          close: vi.fn(),
          search: vi.fn(),
        }),
      );
      const button = menu.getByRole('button', {
        name: isolated ? 'Rimuovi isolamento' : 'Isola chat',
      });
      fireEvent.click(button);
      expect(change).toHaveBeenLastCalledWith(
        isolated ? 'unisolate' : 'isolate',
      );
      menu.unmount();
    }
    expect(change).toHaveBeenCalledTimes(2);
  });

  it.each([
    [1, 2, 1],
    [2, 1, 0],
    [1, 1, 0],
    [1, 0, 0],
  ])(
    'reports only the displayed order of courses %i and %i',
    (first, second, count) => {
      const presented = vi.fn();
      const presentation = {
        id,
        turn: head,
        view: crypto.randomUUID(),
        revision: 2,
        surface_ref: crypto.randomUUID(),
        page_ref: crypto.randomUUID(),
        ordered_options: [crypto.randomUUID(), crypto.randomUUID()],
        event_ref: crypto.randomUUID(),
      };
      let show = () => {};
      vi.stubGlobal(
        'IntersectionObserver',
        class {
          constructor(
            callback: (
              entries: { isIntersecting: boolean; intersectionRatio: number }[],
            ) => void,
          ) {
            show = () =>
              callback([{ isIntersecting: true, intersectionRatio: 1 }]);
          }
          observe() {}
          disconnect() {}
        },
      );
      const text =
        '**Corso ' +
        first +
        '** · Musica' +
        (second ? '\n\n**Corso ' + second + '** · Pittura' : '');
      const page = render(
        createElement(ResponseText, { text, presentation, presented }),
      );
      expect(presented).not.toHaveBeenCalled();
      show();
      show();
      expect(presented).toHaveBeenCalledTimes(count);
      page.unmount();
      show();
      expect(presented).toHaveBeenCalledTimes(count);
    },
  );
});

describe('authenticated chat windows', () => {
  it('distinguishes a repeated answer from the same words in different instructions', () => {
    expect(canQuote('Sì. Sì.', 'Sì.')).toBe(true);
    expect(canQuote('Sposta A. Non spostare B.', 'spostare B')).toBe(true);
    expect(canQuote('Oggi alle 9, domani alle 9', 'alle 9')).toBe(false);
    expect(canQuote(null, 'alle 9')).toBe(false);
  });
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
  const display = (
    page: NonNullable<ComponentProps<typeof Thread>['page']>,
    locked: boolean,
    decide = vi.fn(),
  ) =>
    createElement(Thread, {
      page,
      locked,
      active: false,
      position: id,
      positions: new Map(),
      scroll: { current: null },
      hit: undefined,
      older: vi.fn(),
      newer: vi.fn(),
      local: undefined,
      loading: false,
      read: vi.fn(),
      setAway: vi.fn(),
      ops: {
        presented: vi.fn(),
        edit: vi.fn(),
        quote: vi.fn(),
        again: vi.fn(),
        branch: vi.fn(),
        decide,
      },
    });

  it('keeps the question of a silent completed turn without a failed answer or retry', async () => {
    const body = fixture();
    Object.assign(body.turns[1]!, {
      question: 'Do not remember my next message',
      answer: '',
    });
    const page = await transport(body).read();
    const view = render(display(page, false));
    const turn = view
      .getByText('Do not remember my next message')
      .closest('article');
    expect(turn).toBeTruthy();
    expect(turn?.querySelector('.answer')).toBeNull();
    expect(view.container.querySelectorAll('.answer')).toHaveLength(1);
    view.unmount();
    Object.assign(body.turns[1]!, { status: 'failed', answer: null });
    const failed = render(display(await transport(body).read(), false));
    expect(failed.container.querySelectorAll('.answer')).toHaveLength(2);
  });
  it('offers the two verified times only on the current reply and sends the selected label', async () => {
    const body = fixture();
    const labels = ['2026-01-07 · 10:00', '2026-01-08 · 10:00'];
    Object.assign(body.turns[1]!, { activity_options: labels });
    const page = await transport(body).read();
    const decide = vi.fn();
    const view = render(display(page, false, decide));
    for (const name of labels) {
      fireEvent.click(view.getByRole('button', { name }));
      expect(decide).toHaveBeenLastCalledWith(head, name);
    }
    view.rerender(display(page, true, decide));
    fireEvent.click(view.getByRole('button', { name: labels[0]! }));
    expect(decide).toHaveBeenCalledTimes(2);
    for (const options of [
      [labels[0], labels[0]],
      [labels[0], 'Confirm'],
      [labels[0]],
      [...labels, 'other'],
    ]) {
      Object.assign(body.turns[1]!, { activity_options: options });
      await expect(transport(body).read()).rejects.toThrow();
    }
    Object.assign(body.turns[1]!, {
      activity_options: labels,
      instance_decision: true,
    });
    await expect(transport(body).read()).rejects.toThrow('conflict');
    Object.assign(body.turns[1]!, { instance_decision: false });
    Object.assign(body.turns[0]!, { activity_options: labels });
    await expect(transport(body).read()).rejects.toThrow('conflict');
  });
  it.each(['2026-01-08 · 10:00', 'quella del 7 gennaio alle 10'])(
    'keeps the composer available for %s and invalidates a retired projection',
    async (answer) => {
      const storage = 'dante.chat.' + session.auth_session_ref;
      const previous = Object.getOwnPropertyDescriptor(
        HTMLElement.prototype,
        'scrollTo',
      );
      sessionStorage.setItem(storage, id);
      HTMLElement.prototype.scrollTo = vi.fn();
      vi.stubGlobal(
        'ResizeObserver',
        class {
          observe() {}
          disconnect() {}
        },
      );
      vi.stubGlobal('matchMedia', () => ({ matches: true }));
      try {
        const body = fixture();
        body.item.unread = false;
        const labels = ['2026-01-07 · 10:00', '2026-01-08 · 10:00'];
        Object.assign(body.turns[1]!, { activity_options: labels });
        const { fetcher } = transport(body);
        const view = render(
          createElement(Conversation, {
            session,
            collapsed: false,
            wide: true,
            onResize: vi.fn(),
            onToggleCollapsed: vi.fn(),
          }),
        );
        const button = await view.findByRole('button', { name: labels[1]! });
        const field = view.getByRole('textbox');
        expect(field.hasAttribute('disabled')).toBe(false);
        fetcher.mockResolvedValueOnce(
          Response.json({
            id,
            turn: crypto.randomUUID(),
            state: 'completed',
            timeline_changed: false,
          }),
        );
        const projected = fixture();
        projected.turns[1]!.answer = '35 min';
        fetcher.mockResolvedValueOnce(Response.json(projected));
        if (labels.includes(answer)) fireEvent.click(button);
        else {
          fireEvent.change(field, { target: { value: answer } });
          fireEvent.keyDown(field, { key: 'Enter' });
        }
        await waitFor(() =>
          expect(fetcher.mock.calls.length).toBeGreaterThan(1),
        );
        const payload = fetcher.mock.calls[1]?.[1]?.body;
        if (typeof payload !== 'string') throw new Error('Expected JSON body');
        expect(JSON.parse(payload)).toMatchObject({
          id,
          head,
          parent: head,
          question: answer,
        });
        await view.findByText('35 min');
        projected.turns[1]!.answer = '40 min';
        fetcher.mockResolvedValueOnce(Response.json(projected));
        act(() => invalidateTemporalTimelineRead());
        await view.findByText('40 min');
        expect(view.queryByText('35 min')).toBeNull();
        expect(view.queryByRole('button', { name: labels[1]! })).toBeNull();
      } finally {
        cleanup();
        sessionStorage.removeItem(storage);
        if (previous)
          Object.defineProperty(HTMLElement.prototype, 'scrollTo', previous);
        else Reflect.deleteProperty(HTMLElement.prototype, 'scrollTo');
      }
    },
  );
  it('allows a decision only on the active completed head', async () => {
    const page = fixture();
    page.turns[1]!.instance_decision = true;
    expect((await transport(page).read()).turns[1]?.instance_decision).toBe(
      true,
    );
    page.turns[0]!.instance_decision = true;
    await expect(transport(page).read()).rejects.toThrow('conflict');
    page.turns[0]!.instance_decision = false;
    page.item.archived = true;
    await expect(transport(page).read()).rejects.toThrow('conflict');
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

describe('chat problem details', () => {
  it.each([
    ['watch.invalid_deadline', 422, 'deadline'],
    ['chat.zone', 422, 'validation'],
    ['chat.protected_content', 422, 'health'],
    ['chat.protected_context', 422, 'healthContext'],
    ['request.validation_failed', 422, 'validation'],
    ['chat.length', 422, 'length'],
    ['chat.budget', 429, 'budget'],
    ['watch.busy', 429, 'busy'],
    ['watch.stale_revision', 412, 'stale'],
    ['watch.intent_conflict', 409, 'conflict'],
    ['watch.missing', 404, 'missing'],
    ['chat.temporary', 503, 'network'],
  ] as const)(
    'maps %s only to its own problem',
    async (code, status, expected) => {
      const { api, fetcher } = transport({ code }, status);
      await expect(
        api.send({
          id,
          request: crypto.randomUUID(),
          question: 'Quando?',
          language: 'it',
        }),
      ).rejects.toThrow(expected);
      expect(fetcher).toHaveBeenCalledOnce();
    },
  );
  it('only treats a confirmed question overflow on send as message length', async () => {
    const details = {
      code: 'request.validation_failed',
      errors: [{ pointer: '/question', code: 'too_long' }],
    };
    await expect(transport(details, 422).read()).rejects.toThrow('validation');
    await expect(
      transport(details, 422).api.send({
        id,
        request: crypto.randomUUID(),
        question: 'test',
        language: 'it',
      }),
    ).rejects.toThrow('length');
  });
});

describe('private receipt recovery', () => {
  const signal = new AbortController().signal;
  const request = crypto.randomUUID();
  const outcome = {
    version: 1,
    id,
    request,
    turn,
    turn_state: 'completed',
    parts: [],
    sync: ['timeline'],
  };
  function offered(body: unknown, status = 200, moves = false) {
    const first = fixture();
    first.turns.shift();
    first.older = true;
    const { api, fetcher, expire } = transport({});
    fetcher
      .mockResolvedValueOnce(
        Response.json(first, {
          headers: {
            'X-Dante-Chat-Outcome': '1',
            ...(moves ? { 'X-Dante-Move-Current': '1' } : {}),
          },
        }),
      )
      .mockResolvedValueOnce(Response.json(body, { status }));
    return { api, fetcher, expire };
  }
  it('separates a rendered page receipt from window reads and send retries', async () => {
    const surface = crypto.randomUUID();
    const event = {
      id,
      turn: head,
      view: crypto.randomUUID(),
      revision: 2,
      surface_ref: surface,
      page_ref: crypto.randomUUID(),
      ordered_options: [crypto.randomUUID(), crypto.randomUUID()],
      event_ref: crypto.randomUUID(),
    };
    const source = { ...fixture(), presentation: event };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(source))
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(
        Response.json({ code: 'chat.conflict' }, { status: 409 }),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...source,
          presentation: { ...event, surface_ref: crypto.randomUUID() },
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const api = remote(session, vi.fn(), surface);
    const signal = new AbortController().signal;
    expect((await api.page({ id }, signal)).presentation).toEqual(event);
    expect(fetcher).toHaveBeenCalledTimes(1);
    await api.presented(event, signal);
    const [url, init] = fetcher.mock.calls[1]!;
    expect(url instanceof Request ? url.url : url.toString()).toMatch(
      /\/chat\/presented$/,
    );
    expect(new Headers(init?.headers).get('X-Dante-Chat-Surface')).toBe(
      surface,
    );
    expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('synthetic');
    if (typeof init?.body !== 'string') throw new Error('Expected JSON body');
    expect(JSON.parse(init.body)).toEqual(event);
    await expect(api.presented(event, signal)).rejects.toThrow('conflict');
    await expect(api.page({ id }, signal)).rejects.toThrow('conflict');
    const duplicate = { ...event, ordered_options: [head, head] };
    await expect(api.presented(duplicate, signal)).rejects.toThrow('conflict');
    expect(fetcher).toHaveBeenCalledTimes(4);
  });

  it('uses only the explicit memory hint on a completed send', async () => {
    const { api, fetcher } = transport({});
    for (const [state, hint, expected] of [
      ['completed', 'memory', true],
      ['running', 'memory', false],
      ['completed', 'unknown', false],
    ] as const) {
      fetcher.mockResolvedValueOnce(
        Response.json(
          { id, turn, state, timeline_changed: false },
          { headers: { 'X-Dante-Chat-Sync': hint } },
        ),
      );
      const sent = await api.send({
        id,
        request,
        question: 'Sì',
        language: 'it',
      });
      expect(sent.memoryChanged).toBe(expected);
    }
  });
  it('recovers memory sync outside the first page without resending', async () => {
    const { api, fetcher } = offered({
      ...outcome,
      parts: [
        {
          clause: turn,
          as_of: created,
          kind: 'memory',
          result: 'corrected',
          controlled_ref: null,
        },
      ],
      sync: ['memory'],
    });
    const anchor = fixture();
    anchor.turns[0]!.request = request;
    fetcher.mockResolvedValueOnce(Response.json(anchor));
    expect(await api.recover({ id, request }, signal)).toEqual({
      turn,
      branch: turn,
      sync: ['memory'],
    });
    expect(fetcher).toHaveBeenCalledTimes(3);
  });
  it('only posts opaque references and verifies the anchored text separately', async () => {
    const { api, fetcher } = offered(outcome);
    const anchor = fixture();
    anchor.turns[0]!.request = request;
    fetcher.mockResolvedValueOnce(Response.json(anchor));
    const q = { id, request, question: 'private' };
    expect(await api.recover(q, signal)).toEqual({
      turn,
      branch: turn,
      sync: ['timeline'],
    });
    expect(
      fetcher.mock.calls.map(([url]) =>
        (url instanceof Request ? url.url : url.toString()).split('/').at(-1),
      ),
    ).toEqual(['window', 'outcome', 'window']);
    expect(
      fetcher.mock.calls.map(
        ([, init]) =>
          JSON.parse(
            typeof init?.body === 'string' ? init.body : '',
          ) as unknown,
      ),
    ).toEqual([{ id }, { id, request }, { id, branch: turn }]);
    expect(
      fetcher.mock.calls.every(
        ([, init]) =>
          init?.cache === 'no-store' &&
          new Headers(init.headers).get('X-Dante-CSRF') === 'synthetic',
      ),
    ).toBe(true);
  });
  it('keeps absence inconclusive on old servers and verifies positive legacy matches', async () => {
    const page = fixture();
    const { api, fetcher } = transport(page);
    expect(await api.recover({ id, request }, signal)).toBeUndefined();
    expect(fetcher).toHaveBeenCalledOnce();
    expect(
      await transport(page).api.recover(
        { id, request: page.turns[0]!.request },
        signal,
      ),
    ).toMatchObject({ turn });
    expect(
      await offered({}, 503).api.recover({ id, request }, signal),
    ).toBeUndefined();
  });
  it('does not use a previous page after revocation or a mismatched anchor', async () => {
    const denied = offered({}, 403);
    await expect(denied.api.recover({ id, request }, signal)).rejects.toThrow(
      'session',
    );
    expect(denied.expire).toHaveBeenCalledOnce();
    const { api, fetcher } = offered(outcome);
    fetcher.mockResolvedValueOnce(Response.json(fixture()));
    await expect(api.recover({ id, request }, signal)).rejects.toThrow(
      'conflict',
    );
  });
  const limit = {
    clause: turn,
    kind: 'limit',
    as_of: created,
    reason: 'incomplete',
  };
  const current = {
    start: created,
    end: '2026-01-08T16:00:00Z',
    zone: 'Europe/Rome',
  };
  const committed = {
    kind: 'move',
    result: 'committed',
    evidence_ref: null,
    clause: turn,
    as_of: created,
    current,
  };
  it('negotiates the current placement separately from a committed move', async () => {
    const { api, fetcher } = offered(
      { ...outcome, parts: [committed] },
      200,
      true,
    );
    const anchor = fixture();
    anchor.turns[0]!.request = request;
    fetcher.mockResolvedValueOnce(Response.json(anchor));
    expect(await api.recover({ id, request }, signal)).toMatchObject({
      turn,
      placements: [{ clause: turn, current }],
    });
    const body = fetcher.mock.calls[1]?.[1]?.body;
    expect(JSON.parse(typeof body === 'string' ? body : '')).toEqual({
      id,
      request,
      include_current: true,
    });
  });
  it.each([
    { parts: [{ ...committed, result: 'uncertain' }] },
    { parts: [{ ...committed, current: { ...current, zone: 'not/a-zone' } }] },
    { parts: [{ ...committed, current: { ...current, end: created } }] },
    { version: 2 },
    { id: head },
    { request: head },
    { answer: 'private' },
    { sync: ['unknown'] },
    { parts: [limit, limit] },
    { parts: [{ ...limit, extra: true }] },
    {
      parts: [
        {
          kind: 'availability',
          clause: turn,
          as_of: created,
          result: 'WINDOW',
          window: null,
        },
      ],
    },
    {
      parts: [
        {
          kind: 'watch',
          clause: turn,
          as_of: created,
          admission: 'ACCEPTED',
          current: {
            ref: head,
            revision: 1,
            state: 'ACTIVE',
            deadline: created,
            card_ref: turn,
          },
        },
      ],
    },
  ])(
    'rejects invalid projections before selecting a branch %#',
    async (delta) => {
      const { api, fetcher } = offered({ ...outcome, ...delta });
      await expect(api.recover({ id, request }, signal)).rejects.toThrow(
        'conflict',
      );
      expect(fetcher).toHaveBeenCalledTimes(2);
    },
  );
});

it('leaves protected text editable and opens permissions without forwarding the draft or resending', async () => {
  await i18n.changeLanguage('it');
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  );
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
  const { fetcher } = transport({ code: 'chat.protected_content' }, 422);
  const open = vi.fn();
  const key = 'dante.chat.' + session.auth_session_ref;
  const previous = Object.getOwnPropertyDescriptor(
    HTMLElement.prototype,
    'scrollTo',
  );
  HTMLElement.prototype.scrollTo = vi.fn();
  window.addEventListener('dante:open-health-permissions', open);
  try {
    const view = render(
      createElement(Conversation, {
        session,
        collapsed: false,
        wide: true,
        onResize: vi.fn(),
        onToggleCollapsed: vi.fn(),
      }),
    );
    const input = view.getByRole('textbox');
    const question = 'Sono celiaco';
    fireEvent.change(input, { target: { value: question } });
    fireEvent.keyDown(input, { key: 'Enter' });
    const go = await view.findByRole('button', {
      name: 'Autorizzazioni salute',
    });
    expect(view.getByDisplayValue(question)).toBe(input);
    expect(input.hasAttribute('disabled')).toBe(false);
    fireEvent.click(go);
    expect(open).toHaveBeenCalledTimes(1);
    expect(open.mock.calls[0]?.[0]).not.toHaveProperty('detail');
    expect(sessionStorage.getItem(key) ?? '').not.toContain(question);
    expect(fetcher).toHaveBeenCalledOnce();
    fireEvent.change(input, { target: { value: 'Altra domanda' } });
    expect(view.getByDisplayValue('Altra domanda')).toBe(input);
  } finally {
    cleanup();
    if (previous)
      Object.defineProperty(HTMLElement.prototype, 'scrollTo', previous);
    else Reflect.deleteProperty(HTMLElement.prototype, 'scrollTo');
    window.removeEventListener('dante:open-health-permissions', open);
    sessionStorage.removeItem(key);
  }
});

describe('Home conversation continuity', () => {
  const key = 'dante.chat.' + session.auth_session_ref;
  const props = {
    session,
    collapsed: false,
    wide: true,
    onResize: vi.fn(),
    onToggleCollapsed: vi.fn(),
  };
  async function prepare() {
    await i18n.changeLanguage('en');
    vi.stubGlobal(
      'ResizeObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    vi.stubGlobal('matchMedia', () => ({ matches: true }));
    const original = Object.getOwnPropertyDescriptor(
      HTMLElement.prototype,
      'scrollTo',
    );
    HTMLElement.prototype.scrollTo = vi.fn();
    return () => {
      cleanup();
      if (original)
        Object.defineProperty(HTMLElement.prototype, 'scrollTo', original);
      else Reflect.deleteProperty(HTMLElement.prototype, 'scrollTo');
      sessionStorage.removeItem(key);
      vi.restoreAllMocks();
    };
  }
  it('discards the pending quote and draft on branch withdrawal before a late read', async () => {
    const dispose = await prepare();
    try {
      sessionStorage.setItem(key, id + ':' + turn);
      let notify: ((event: MessageEvent<unknown>) => void) | null = null;
      vi.stubGlobal(
        'BroadcastChannel',
        class {
          constructor(name: string) {
            expect(name).toBe(key);
          }
          set onmessage(handler: (event: MessageEvent<unknown>) => void) {
            notify = handler;
          }
          close() {}
          postMessage() {}
        },
      );
      const branch = fixture();
      branch.turns.pop();
      branch.tip = turn;
      let release!: (response: Response) => void;
      const response = new Promise<Response>((resolve) => {
        release = resolve;
      });
      let quoteSignal: AbortSignal | null | undefined;
      const sent = vi.fn();
      let reads = 0;
      const { fetcher } = transport({});
      fetcher.mockImplementation((url, init) => {
        const path = url instanceof Request ? url.url : url.toString();
        if (path.endsWith('/library'))
          return Promise.resolve(Response.json({ items: [], more: false }));
        if (path.endsWith('/window')) {
          if (++reads === 1) return Promise.resolve(Response.json(branch));
          quoteSignal = init?.signal;
          return response;
        }
        sent(path);
        return Promise.resolve(Response.json({}, { status: 409 }));
      });
      const view = render(createElement(Conversation, props));
      fireEvent.click(await view.findByRole('button', { name: 'Quote reply' }));
      const field = view.getByRole('textbox');
      fireEvent.change(field, { target: { value: 'Reconsider this' } });
      fireEvent.keyDown(field, { key: 'Enter' });
      await waitFor(() => expect(quoteSignal?.aborted).toBe(false));
      await act(async () => {
        notify?.(new MessageEvent('message', { data: { deleted: id } }));
        release(Response.json(branch));
        await response;
      });
      expect(quoteSignal?.aborted).toBe(true);
      expect(sent).not.toHaveBeenCalled();
      expect(sessionStorage.getItem(key)).toBeNull();
      expect(view.queryByDisplayValue('Reconsider this')).toBeNull();
      expect(view.queryAllByText('First')).toHaveLength(0);
    } finally {
      dispose();
    }
  });

  it.each([true, false])(
    'keeps the original send zone only on an identical retry (edited=%s)',
    async (edited) => {
      const dispose = await prepare();
      try {
        const runtime = {
          state: { status: 'loading' as const },
          refresh: vi.fn(),
          viewZoneId: 'Asia/Kathmandu',
          setViewZoneId: vi.fn(),
          reviseSchedule: vi.fn(),
          unscheduleSchedule: vi.fn(),
          undoScheduleUnschedule: vi.fn(),
        };
        vi.spyOn(
          timelineRuntime,
          'useOptionalTemporalTimelineRuntime',
        ).mockReturnValue(runtime);
        const { fetcher } = transport({});
        const sends: Record<string, unknown>[] = [];
        fetcher.mockImplementation((url, init) => {
          const path = url instanceof Request ? url.url : url.toString();
          if (path.endsWith('/send') && typeof init?.body === 'string')
            sends.push(JSON.parse(init.body) as Record<string, unknown>);
          return Promise.reject(new TypeError('offline'));
        });
        const view = render(createElement(Conversation, props));
        const field = view.getByRole('textbox');
        fireEvent.change(field, { target: { value: 'My agenda tomorrow' } });
        fireEvent.keyDown(field, { key: 'Enter' });
        await view.findByDisplayValue('My agenda tomorrow');
        expect(sends).toHaveLength(1);
        expect(sends[0]).toMatchObject({ view_zone_id: runtime.viewZoneId });
        vi.mocked(
          timelineRuntime.useOptionalTemporalTimelineRuntime,
        ).mockReturnValue({ ...runtime, viewZoneId: 'America/St_Johns' });
        view.rerender(createElement(Conversation, props));
        if (edited)
          fireEvent.change(field, { target: { value: 'My agenda today' } });
        fireEvent.keyDown(field, { key: 'Enter' });
        await view.findByDisplayValue(
          edited ? 'My agenda today' : 'My agenda tomorrow',
        );
        expect(sends).toHaveLength(2);
        if (edited) {
          expect(sends[1]).toMatchObject({
            view_zone_id: 'America/St_Johns',
            question: 'My agenda today',
          });
          expect(sends[1]?.request).not.toBe(sends[0]?.request);
        } else expect(sends[1]).toEqual(sends[0]);
      } finally {
        dispose();
      }
    },
  );
});
