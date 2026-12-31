import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { i18n } from '../../../bootstrap/i18n';
import { memoryApi } from '../../../platform/api/web-memory-remote';
import { AccountSettingsDialog } from './account-settings';
import { MemorySettings } from './memory-settings';
import { SuggestionSettings } from './suggestion-settings';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it('searches only the current personal view and discards late results and private terms', async () => {
  await i18n.changeLanguage('it');
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'first',
  };
  const page = {
    revision: crypto.randomUUID(),
    generation: 1,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2090-03-12T23:00:00Z',
    more: null,
    entries: [],
    declarations: {
      purchases: false,
      blocked: false,
      restrictions: [],
      periods_blocked: false,
      periods_rejected: false,
      habits_blocked: false,
      rejected: false,
      common_minute: null,
      items: [
        {
          minute: 720,
          habit: 'lunch',
          condition: 'office',
          recorded: '2026-12-22T11:00:00Z',
          source: 'Privata Alfa',
          corrected: false,
        },
        ...(
          [
            'monday',
            'tuesday',
            'wednesday',
            'thursday',
            'friday',
            'saturday',
            'sunday',
          ] as const
        ).map((condition, index) => ({
          minute: 780 + index,
          habit: 'lunch' as const,
          condition,
          recorded: '2026-12-22T11:00:00Z',
          source: '',
          corrected: false,
        })),
      ],
    },
  };
  const empty = { ...page, declarations: { ...page.declarations, items: [] } };
  const found = {
    ...empty,
    entries: [
      {
        name: 'Inglese',
        target: crypto.randomUUID(),
        retired: false,
        fields: [],
        exclusions: [],
      },
    ],
  };
  let deliver!: (response: Response) => void;
  let previous!: (response: Response) => void;
  const late = new Promise<Response>((resolve) => {
    deliver = resolve;
  });
  const old = new Promise<Response>((resolve) => {
    previous = resolve;
  });
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(page))
    .mockReturnValueOnce(late)
    .mockResolvedValueOnce(Response.json(page))
    .mockResolvedValueOnce(Response.json(page))
    .mockReturnValueOnce(old)
    .mockResolvedValueOnce(Response.json(empty))
    .mockResolvedValueOnce(Response.json(empty));
  vi.stubGlobal('fetch', fetcher);
  const client = new QueryClient();
  const renderFor = (actor: typeof session) => (
    <QueryClientProvider client={client}>
      <MemorySettings
        scope="personal"
        session={actor}
        onSaved={vi.fn()}
        onBusy={vi.fn()}
        onDirty={vi.fn()}
        cancel={vi.fn()}
      />
    </QueryClientProvider>
  );
  const view = render(renderFor(session));
  expect(await screen.findByText(/Privata Alfa/)).toBeTruthy();
  for (const day of [
    'lunedì',
    'martedì',
    'mercoledì',
    'giovedì',
    'venerdì',
    'sabato',
    'domenica',
  ]) {
    expect(
      screen.getByText(new RegExp('Pranzo del(?:la)? ' + day)),
    ).toBeTruthy();
  }
  const input = screen.getByRole('searchbox', { name: 'Cerca' });
  input.focus();
  const enter = (value: string) =>
    fireEvent.change(input, { target: { value } });
  enter('Inglese');
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(screen.queryByText(/Privata Alfa/)).toBeNull();
  enter('  Pranzo  in ufficio  ');
  expect(await screen.findByText(/Pranzo in ufficio/)).toBeTruthy();
  expect(document.activeElement).toBe(input);
  await act(async () => {
    deliver(Response.json(found));
    await late;
  });
  expect(screen.queryByRole('region', { name: 'Inglese' })).toBeNull();
  expect(fetcher.mock.calls[1]?.[1]?.signal?.aborted).toBe(true);
  function requestBody(index: number) {
    const body = fetcher.mock.calls[index]?.[1]?.body;
    if (typeof body !== 'string')
      throw new Error('Expected private list request');
    return JSON.parse(body) as unknown;
  }
  expect(requestBody(2)).toEqual({
    scope: 'personal',
    cursor: null,
    search: 'Pranzo in ufficio',
  });
  expect(
    JSON.stringify(
      client
        .getQueryCache()
        .getAll()
        .map((q) => q.queryKey),
    ),
  ).not.toContain('Pranzo');
  enter('Privata Alfa');
  expect(await screen.findByText('Nessun risultato')).toBeTruthy();
  const firstResults = view.container.textContent;
  expect(screen.queryByText(/12:00/)).toBeNull();
  expect(
    fetcher.mock.calls.every(
      ([url]) =>
        !(
          typeof url === 'string'
            ? url
            : url instanceof URL
              ? url.href
              : url.url
        ).includes('Privata'),
    ),
  ).toBe(true);
  enter('Inglese');
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(5));
  view.rerender(
    renderFor({
      ...session,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      csrf_token: 'second',
    }),
  );
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(6));
  await act(async () => {
    previous(Response.json(found));
    await old;
  });
  expect(screen.queryByDisplayValue('Inglese')).toBeNull();
  expect(screen.queryByRole('region', { name: 'Inglese' })).toBeNull();
  expect(screen.queryByText(/Privata Alfa/)).toBeNull();
  expect(requestBody(5)).toEqual({
    scope: 'personal',
    cursor: null,
  });
  // The control account has no such source, even outside the search index.
  fireEvent.change(screen.getByRole('searchbox', { name: 'Cerca' }), {
    target: { value: 'Privata Alfa' },
  });
  expect(await screen.findByText('Nessun risultato')).toBeTruthy();
  expect(view.container.textContent).toEqual(firstResults);
  expect(requestBody(6)).toEqual(requestBody(3));
  expect(screen.queryByRole('alert')).toBeNull();
  expect(fetcher).toHaveBeenCalledTimes(7);
});

it('restarts an unfinished first read when Home reports a committed change', async () => {
  await i18n.changeLanguage('it');
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'current',
  };
  const page = (generation: number, name: string) => ({
    revision: crypto.randomUUID(),
    generation,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2090-03-12T23:00:00Z',
    more: null,
    entries: [
      {
        name,
        target: crypto.randomUUID(),
        retired: false,
        fields: [],
        exclusions: [],
      },
    ],
  });
  let resolveFirst!: (response: Response) => void;
  const first = new Promise<Response>((resolve) => {
    resolveFirst = resolve;
  });
  const fetcher = vi
    .fn<typeof fetch>()
    .mockReturnValueOnce(first)
    .mockResolvedValueOnce(Response.json(page(2, 'Corso attuale')))
    .mockResolvedValueOnce(Response.json(page(3, 'Corso al rientro')))
    .mockResolvedValueOnce(Response.json(page(4, 'Corso alla riconnessione')));
  vi.stubGlobal('fetch', fetcher);
  const client = new QueryClient();
  render(
    <QueryClientProvider client={client}>
      <MemorySettings
        scope="personal"
        session={session}
        onSaved={vi.fn()}
        onBusy={vi.fn()}
        onDirty={vi.fn()}
        cancel={vi.fn()}
      />
    </QueryClientProvider>,
  );
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
  act(() => {
    window.dispatchEvent(new Event('dante:memory-changed'));
  });
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(fetcher.mock.calls[0]?.[1]?.signal?.aborted).toBe(true);
  expect(await screen.findByText('Corso attuale')).toBeTruthy();
  await act(async () => {
    resolveFirst(Response.json(page(1, 'Corso ritirato')));
    await first;
  });
  expect(screen.queryByText('Corso ritirato')).toBeNull();
  expect(screen.getByText('Corso attuale')).toBeTruthy();
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(
    JSON.stringify(
      client
        .getQueryCache()
        .getAll()
        .map((q) => q.state.data),
    ),
  ).not.toContain('Corso ritirato');
  // Simulate a change on another device. No cross-tab hint arrives.
  act(() => {
    window.dispatchEvent(new Event('visibilitychange'));
  });
  expect(await screen.findByText('Corso al rientro')).toBeTruthy();
  act(() => {
    window.dispatchEvent(new Event('offline'));
    window.dispatchEvent(new Event('online'));
  });
  expect(await screen.findByText('Corso alla riconnessione')).toBeTruthy();
  expect(fetcher).toHaveBeenCalledTimes(4);
});

it.each([
  'account',
  'session',
  'revision',
  'withdrawal',
  'conflict',
  'read error',
  'other context',
  'removed later',
] as const)(
  'protects the editor and compares only authorized times on %s',
  async (change) => {
    await i18n.changeLanguage('it');
    const client = new QueryClient();
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'first',
    };
    const next = {
      ...session,
      account_ref:
        change === 'account' ? crypto.randomUUID() : session.account_ref,
      auth_session_ref: crypto.randomUUID(),
      csrf_token: 'second',
    };
    const page = {
      revision: crypto.randomUUID(),
      generation: 1,
      paused: false,
      zone: 'Europe/Rome',
      week_end: '2027-01-17T23:00:00Z',
      more: null,
      entries: [],
      declarations: {
        purchases: false,
        blocked: false,
        restrictions: [],
        periods_blocked: false,
        periods_rejected: false,
        habits_blocked: false,
        rejected: false,
        common_minute: null,
        items: [
          {
            minute: 720,
            habit: 'lunch',
            condition: 'office',
            recorded: '2026-12-22T11:00:00Z',
            source: 'Fonte privata A',
            corrected: false,
          },
        ],
      },
    };
    let deliver!: (response: Response) => void;
    const late = new Promise<Response>((resolve) => {
      deliver = resolve;
    });
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page));
    const rejected = change === 'conflict' || change === 'read error';
    if (rejected)
      fetcher.mockResolvedValueOnce(Response.json({}, { status: 409 }));
    fetcher.mockReturnValueOnce(late).mockResolvedValueOnce(
      Response.json({
        ...page,
        revision: crypto.randomUUID(),
        declarations: {
          ...page.declarations,
          items: [
            {
              ...page.declarations.items[0],
              source: 'Fonte privata B',
              minute: 840,
            },
          ],
        },
      }),
    );
    vi.stubGlobal('fetch', fetcher);
    const onSaved = vi.fn();
    const renderFor = (actor: typeof session) => (
      <QueryClientProvider client={client}>
        <MemorySettings
          scope="personal"
          session={actor}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>
    );
    const display = render(renderFor(session));
    fireEvent.click(
      await screen.findByRole('button', { name: 'Correggi orario' }),
    );
    const input = screen.getByLabelText('Pranzo in ufficio');
    fireEvent.change(input, { target: { value: '13:15' } });
    if (rejected)
      fireEvent.click(screen.getByRole('button', { name: 'Salva' }));
    else
      act(() => {
        window.dispatchEvent(new Event('dante:memory-changed'));
      });
    const requests = rejected ? 3 : 2;
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(requests));
    if (rejected) {
      expect(screen.queryByDisplayValue('13:15')).toBeNull();
      expect(screen.queryByText(/Fonte privata A/)).toBeNull();
      const paths = fetcher.mock.calls.map(([url]) =>
        url instanceof Request ? url.url : url.toString(),
      );
      expect(paths[1]).toContain('memory/change');
      expect(paths[2]).toContain('memory/list');
    }
    expect(screen.queryByText(/La tua modifica|Ora salvato/)).toBeNull();
    if (change !== 'account' && change !== 'session') {
      const updated = {
        ...page,
        revision: crypto.randomUUID(),
        generation: 2,
        declarations: {
          ...page.declarations,
          items:
            change === 'withdrawal'
              ? []
              : [
                  {
                    ...page.declarations.items[0],
                    minute: 840,
                    condition: change === 'other context' ? 'home' : 'office',
                    source: 'Fonte aggiornata',
                  },
                ],
        },
      };
      await act(async () => {
        deliver(
          change === 'read error'
            ? Response.json({}, { status: 503 })
            : Response.json(updated),
        );
        await late;
      });
      expect(await screen.findByRole('alert')).toBeTruthy();
      expect(screen.queryByDisplayValue('13:15')).toBeNull();
      expect(screen.queryByText(/Fonte privata A/)).toBeNull();
      expect(screen.queryByRole('button', { name: 'Salva' })).toBeNull();
      const compare = change === 'revision' || change === 'conflict';
      if (compare || change === 'removed later') {
        expect(screen.getByText('La tua modifica: 13:15')).toBeTruthy();
        expect(screen.getByText('Ora salvato: 14:00')).toBeTruthy();
      } else {
        expect(
          screen.queryByText(/13:15|12:00|14:00|La tua modifica|Ora salvato/),
        ).toBeNull();
      }
      if (change === 'removed later') {
        fetcher.mockReset().mockResolvedValueOnce(
          Response.json({
            ...updated,
            revision: crypto.randomUUID(),
            declarations: { ...updated.declarations, items: [] },
          }),
        );
        act(() => {
          window.dispatchEvent(new Event('dante:memory-changed'));
        });
        await waitFor(() =>
          expect(screen.queryByText(/13:15|14:00/)).toBeNull(),
        );
        await waitFor(() =>
          expect(
            screen
              .getByRole('button', { name: 'Ricarica memoria' })
              .hasAttribute('disabled'),
          ).toBe(false),
        );
        expect(
          screen.queryByText(/13:15|14:00|La tua modifica|Ora salvato/),
        ).toBeNull();
        expect(fetcher).toHaveBeenCalledTimes(1);
        return;
      }
      fireEvent.click(screen.getByRole('button', { name: 'Ricarica memoria' }));
      expect(screen.queryByText(/13:15/)).toBeNull();
      if (compare) {
        expect(await screen.findByText(/14:00/)).toBeTruthy();
        fireEvent.click(
          screen.getByRole('button', { name: 'Correggi orario' }),
        );
        expect(screen.getByDisplayValue('14:00')).toBeTruthy();
      } else if (change === 'withdrawal') {
        expect(
          screen.queryByRole('button', { name: 'Correggi orario' }),
        ).toBeNull();
      }
      expect(fetcher).toHaveBeenCalledTimes(requests);
      expect(onSaved).not.toHaveBeenCalled();
      return;
    }
    display.rerender(renderFor(next));
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(3));
    await act(async () => {
      deliver(Response.json(page));
      await late;
    });
    expect(await screen.findByText(/Fonte privata B/)).toBeTruthy();
    expect(screen.queryByText(/Fonte privata A/)).toBeNull();
    expect(screen.queryByDisplayValue('13:15')).toBeNull();
    expect(screen.queryByText(/13:15|La tua modifica|Ora salvato/)).toBeNull();
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(onSaved).not.toHaveBeenCalled();
  },
);

it.each(['same', 'changed', 'account', 'mixed'] as const)(
  'keeps the complete inventory on one revision when the second page is %s',
  async (version) => {
    await i18n.changeLanguage('it');
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    const revision = crypto.randomUUID();
    const cursor = 'a'.repeat(64);
    const entries = Array.from({ length: 26 }, (_, index) => ({
      name: 'Attività ' + String(index + 1),
      series: version === 'mixed' && index === 0 ? 'routine' : undefined,
      target: crypto.randomUUID(),
      retired: false,
      exclusions: [],
      fields: [false, true].flatMap((weekly) =>
        ['minutes', 'period'].map((dimension) => ({
          dimension,
          weekly,
          minutes: dimension === 'minutes' ? 45 : null,
          period: dimension === 'period' ? 'evening' : null,
          masked: false,
          zone: 'Europe/Rome',
          since: '2026-09-01T10:00:00Z',
          until: weekly ? '2090-03-12T23:00:00Z' : null,
          recorded: '2026-09-01T10:00:00Z',
          origin: 'CHAT',
          source_available: false,
          effective: weekly,
          pending: false,
        })),
      ),
    }));
    const first = {
      revision,
      generation: 26,
      paused: false,
      zone: 'Europe/Rome',
      week_end: '2090-03-12T23:00:00Z',
      more: cursor,
      entries: entries.slice(0, 25),
    };
    const second = {
      ...first,
      more: null,
      entries: entries.slice(25),
      ...(version === 'changed'
        ? { revision: crypto.randomUUID(), generation: 27 }
        : {}),
    };
    let deliver!: (response: Response) => void;
    const late = new Promise<Response>((resolve) => {
      deliver = resolve;
    });
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(first))
      .mockReturnValueOnce(
        version === 'account' ? late : Promise.resolve(Response.json(second)),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...first,
          revision: crypto.randomUUID(),
          more: null,
          entries: [
            { ...entries[0], target: crypto.randomUUID(), name: 'Corso B' },
          ],
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const client = new QueryClient();
    const renderFor = (actor: typeof session) => (
      <QueryClientProvider client={client}>
        <MemorySettings
          scope="personal"
          session={actor}
          onSaved={vi.fn()}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>
    );
    const display = render(renderFor(session));
    const more = await screen.findByRole('button', {
      name: version === 'mixed' ? 'Mostra altre voci' : 'Mostra altre attività',
    });
    expect(screen.getAllByRole('region')).toHaveLength(25);
    expect(screen.queryByText('Attività 26')).toBeNull();
    const card = screen.getAllByRole('region')[0];
    if (!card) throw new Error('Missing preference card');
    const fields = Array.from(card.querySelectorAll('.memory-field'));
    expect(
      fields.map(
        (f) => f.querySelector('strong')?.textContent?.split(' · ')[0],
      ),
    ).toEqual([
      'Durata in minuti',
      'Durata in minuti',
      'Fascia oraria',
      'Fascia oraria',
    ]);
    expect(
      fields.map((f) => f.textContent?.includes('Questa settimana · In uso')),
    ).toEqual([true, false, true, false]);
    fireEvent.click(more);
    if (version === 'account') {
      await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
      display.rerender(
        renderFor({
          ...session,
          account_ref: crypto.randomUUID(),
          auth_session_ref: crypto.randomUUID(),
          csrf_token: 'second',
        }),
      );
      expect(screen.queryByText(/^Attività /)).toBeNull();
      expect(
        await screen.findByRole('region', { name: 'Corso B' }),
      ).toBeTruthy();
      await act(async () => {
        deliver(Response.json(second));
        await late;
      });
      expect(screen.getAllByRole('region')).toHaveLength(1);
      expect(screen.getByText('Corso B')).toBeTruthy();
      expect(screen.queryByText(/^Attività /)).toBeNull();
      expect(screen.queryByRole('alert')).toBeNull();
      expect(
        screen.queryByRole('button', { name: 'Mostra altre attività' }),
      ).toBeNull();
      expect(fetcher.mock.calls[1]?.[1]?.signal?.aborted).toBe(true);
    } else if (version === 'changed') {
      expect(await screen.findByRole('alert')).toBeTruthy();
      expect(screen.queryAllByRole('region')).toHaveLength(0);
    } else {
      expect(await screen.findByText('Attività 26')).toBeTruthy();
      expect(screen.getAllByRole('region')).toHaveLength(26);
      expect(screen.getAllByText(/45 min/)).toHaveLength(52);
      expect(screen.getAllByText(/Indicata in chat/)).toHaveLength(104);
      expect(screen.queryByText(/Confermata in chat/)).toBeNull();
      expect(
        screen.queryByRole('button', { name: 'Mostra altre attività' }),
      ).toBeNull();
    }
    const body = fetcher.mock.calls[1]?.[1]?.body;
    if (typeof body !== 'string')
      throw new Error('Expected private list request');
    expect(JSON.parse(body)).toEqual({ scope: 'personal', cursor });
    expect(fetcher).toHaveBeenCalledTimes(version === 'account' ? 3 : 2);
    if (version === 'mixed') {
      expect(
        screen.getByRole('region', { name: 'Serie · Attività 1' }),
      ).toBeTruthy();
      fireEvent.click(
        screen.getByRole('button', {
          name: 'Dimentica preferenze della serie',
        }),
      );
      expect(screen.getByText(/La serie resta in calendario/)).toBeTruthy();
      expect(fetcher).toHaveBeenCalledTimes(2);
      fetcher
        .mockResolvedValueOnce(
          Response.json({
            applied: revision,
            current: revision,
            replay: false,
          }),
        )
        .mockResolvedValue(
          Response.json({ ...first, more: null, entries: entries.slice(1) }),
        );
      fireEvent.click(
        screen.getByRole('button', { name: 'Conferma eliminazione' }),
      );
      await waitFor(() => expect(fetcher.mock.calls[2]).toBeDefined());
      const sent = fetcher.mock.calls[2]?.[1]?.body;
      if (typeof sent !== 'string') throw new Error('Expected typed request');
      expect(JSON.parse(sent)).toMatchObject({
        action: 'FORGET',
        series: 'routine',
        target: entries[0]?.target,
        confirm_erasure: true,
      });
      await waitFor(() =>
        expect(
          screen.queryByRole('region', { name: 'Serie · Attività 1' }),
        ).toBeNull(),
      );
    }
  },
);

async function withSettingsDialog(run: () => Promise<void>) {
  const proto = HTMLDialogElement.prototype;
  const previous = Object.getOwnPropertyDescriptors(proto);
  Object.defineProperties(proto, {
    showModal: {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = true;
      },
    },
    close: {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = false;
      },
    },
  });
  try {
    await run();
  } finally {
    cleanup();
    for (const key of ['showModal', 'close'] as const) {
      if (previous[key]) Object.defineProperty(proto, key, previous[key]);
      else Reflect.deleteProperty(proto, key);
    }
  }
}

it.each(['account', 'session'] as const)(
  'leaves the new settings dialog usable after a delayed health decision on %s change',
  async (change) => {
    await i18n.changeLanguage('it');
    const client = new QueryClient();
    const first = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'one',
    };
    const second = {
      ...first,
      account_ref:
        change === 'account' ? crypto.randomUUID() : first.account_ref,
      auth_session_ref: crypto.randomUUID(),
      csrf_token: 'two',
    };
    const prime = (session: typeof first, display_name: string) => {
      client.setQueryData(['auth', 'session'], session);
      client.setQueryData(
        [
          'auth',
          'account-settings',
          session.account_ref,
          session.auth_session_ref,
        ],
        {
          account_ref: session.account_ref,
          display_name,
          preferences: {
            ui_locale: 'it',
            fixed_zone_id: null,
            hour_cycle: 'h23',
            date_style: 'long',
            revision: 0,
          },
        },
      );
    };
    const page = {
      revision: null,
      generation: 1,
      paused: false,
      zone: 'Europe/Rome',
      week_end: '2027-01-17T23:00:00Z',
      more: null,
      entries: [],
    };
    const permission = {
      revision: crypto.randomUUID(),
      granted: true,
      paused: false,
      changed_at: '2026-12-24T11:00:00Z',
    };
    let finish!: (r: Response) => void;
    const late = new Promise<Response>((resolve) => {
      finish = resolve;
    });
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page))
      .mockResolvedValueOnce(Response.json(permission))
      .mockReturnValueOnce(late)
      .mockResolvedValueOnce(Response.json(page))
      .mockResolvedValueOnce(
        Response.json({
          revision: null,
          granted: false,
          paused: false,
          changed_at: null,
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const close = vi.fn();
    const panel = (session: typeof first) => (
      <QueryClientProvider client={client}>
        <AccountSettingsDialog
          session={session}
          initial="profile"
          openHealth
          onClose={close}
        />
      </QueryClientProvider>
    );
    await withSettingsDialog(async () => {
      prime(first, 'Prima');
      const view = render(panel(first));
      fireEvent.click(
        await screen.findByRole('button', { name: 'Revoca consenso' }),
      );
      fireEvent.click(
        await screen.findByRole('button', { name: 'Elimina definitivamente' }),
      );
      await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(3));
      const dismiss = () =>
        screen
          .getByRole('dialog')
          .querySelector<HTMLButtonElement>('header button');
      expect(dismiss()?.disabled).toBe(true);
      prime(second, 'Seconda');
      view.rerender(panel(second));
      expect(
        await screen.findByRole('button', { name: /Acconsento a salvare/ }),
      ).toBeTruthy();
      await act(async () => {
        finish(
          Response.json({
            ...permission,
            revision: crypto.randomUUID(),
            granted: false,
          }),
        );
        await late;
      });
      expect(screen.queryByText('Prima')).toBeNull();
      expect(screen.getByText('Seconda')).toBeTruthy();
      expect(screen.queryByText('Elimina definitivamente')).toBeNull();
      expect(screen.queryByRole('alert')).toBeNull();
      expect(fetcher).toHaveBeenCalledTimes(5);
      expect(dismiss()?.disabled).toBe(false);
      const button = dismiss();
      if (!button) throw new Error('Missing close control');
      fireEvent.click(button);
      expect(close).toHaveBeenCalledTimes(1);
    });
  },
);

it('opens personal knowledge only from Profile and returns to a separate chat memory page', async () => {
  await i18n.changeLanguage('it');
  const client = new QueryClient();
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'synthetic',
  };
  const ref = [session.account_ref, session.auth_session_ref];
  client.setQueryData(['auth', 'session'], session);
  client.setQueryData(['auth', 'account-settings', ...ref], {
    account_ref: session.account_ref,
    display_name: 'Ada',
    preferences: {
      ui_locale: 'it',
      fixed_zone_id: null,
      hour_cycle: 'h23',
      date_style: 'long',
      revision: 0,
    },
  });
  client.setQueryData(['auth', 'editable-profile', ...ref], {
    show: true,
    given_name: 'Ada',
    family_name: null,
    revision: 0,
  });
  const page = {
    revision: null,
    generation: 1,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2027-01-17T23:00:00Z',
    more: null,
    entries: [],
  };
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(
      Response.json({
        ...page,
        declarations: {
          purchases: false,
          blocked: false,
          restrictions: [],
          periods_blocked: false,
          periods_rejected: false,
          habits_blocked: false,
          rejected: false,
          items: [],
          common_minute: null,
        },
      }),
    )
    .mockResolvedValueOnce(Response.json(page));
  vi.stubGlobal('fetch', fetcher);
  await withSettingsDialog(async () => {
    render(
      <QueryClientProvider client={client}>
        <AccountSettingsDialog
          session={session}
          initial="profile"
          onClose={vi.fn()}
        />
      </QueryClientProvider>,
    );
    const open = await screen.findByRole('button', {
      name: /Conoscenza personale/,
    });
    expect(fetcher).not.toHaveBeenCalled();
    fireEvent.click(open);
    expect(await screen.findByText('Dichiarazioni')).toBeTruthy();
    expect(screen.queryByText('Usa brevi sintesi delle altre chat')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Memoria' }));
    expect(
      await screen.findByText('Usa brevi sintesi delle altre chat'),
    ).toBeTruthy();
    expect(screen.queryByText('Dichiarazioni')).toBeNull();
    expect(
      fetcher.mock.calls.map(([, init]) => {
        if (typeof init?.body !== 'string')
          throw new Error('Expected request body');
        return (JSON.parse(init.body) as { scope: string }).scope;
      }),
    ).toEqual(['personal', 'chat']);
  });
});

it.each([
  'accept',
  'removed',
  'basis',
  'target',
  'name',
  'count',
  'period',
  'paused',
  'blocked',
  'rejected',
])(
  'requires a separate decision on the exact activity inference (%s)',
  async (change) => {
    await i18n.changeLanguage('it');
    const revision = crypto.randomUUID();
    const next = crypto.randomUUID();
    const target = crypto.randomUUID();
    const basis = crypto.randomUUID();
    const page = {
      revision,
      generation: 2,
      paused: false,
      zone: 'Europe/Rome',
      week_end: '2027-01-17T23:00:00Z',
      more: null,
      entries: [],
      declarations: {
        purchases: false,
        blocked: false,
        restrictions: [],
        periods_blocked: false,
        periods_rejected: false,
        habits_blocked: false,
        rejected: false,
        common_minute: null,
        items: [],
      },
      deductions: [
        { target, basis, name: 'Inglese', period: 'morning', count: 6 },
      ],
    };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page));
    const client = new QueryClient();
    vi.stubGlobal('fetch', fetcher);
    const onSaved = vi.fn();
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    render(
      <QueryClientProvider client={client}>
        <MemorySettings
          scope="personal"
          session={session}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>,
    );

    const review = { name: 'Usa come preferenza · Inglese' };
    fireEvent.click(await screen.findByRole('button', review));
    expect(screen.getByText(/Non sostituisce/)).toBeTruthy();
    const refresh = (data: typeof page) => {
      fetcher.mockResolvedValueOnce(Response.json(data));
      return act(async () => {
        await client.refetchQueries({ type: 'active' });
      });
    };
    if (change !== 'accept') {
      const original = page.deductions[0]!;
      const changed = {
        ...original,
        ...(change === 'basis' && { basis: crypto.randomUUID() }),
        ...(change === 'target' && { target: crypto.randomUUID() }),
        ...(change === 'name' && { name: 'Ceramica' }),
        ...(change === 'count' && { count: 7 }),
        ...(change === 'period' && { period: 'evening' }),
      };
      await refresh({
        ...page,
        paused: change === 'paused',
        declarations: {
          ...page.declarations,
          periods_rejected: change === 'rejected',
          periods_blocked: change === 'blocked',
        },
        deductions: change === 'removed' ? [] : [changed],
      });
      await screen.findByRole('alert');
      expect(screen.queryByText(/Inglese/)).toBeNull();
      expect(screen.queryByRole('button', { name: 'Conferma' })).toBeNull();
      await refresh(page);
      expect(screen.queryByRole('button', { name: 'Conferma' })).toBeNull();
      expect(onSaved).not.toHaveBeenCalled();
      expect(fetcher).toHaveBeenCalledTimes(3);
      return;
    }
    fetcher
      .mockResolvedValueOnce(
        Response.json({ applied: next, current: next, replay: false }),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...page,
          generation: 3,
          revision: next,
          deductions: [],
        }),
      );
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    expect(fetcher).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', review));
    fireEvent.click(screen.getByRole('button', { name: 'Conferma' }));
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    const body = fetcher.mock.calls[1]?.[1]?.body;
    if (typeof body !== 'string') throw new Error('Expected JSON body');
    expect(JSON.parse(body)).toMatchObject({
      action: 'EDIT',
      expected: revision,
      target,
      inference: basis,
      changes: [
        {
          weekly: false,
          dimension: 'period',
          operation: 'SET',
          period: 'morning',
        },
      ],
    });
    expect(screen.queryByRole('button', review)).toBeNull();
  },
);

it.each(['scheduled', 'week'])(
  'rereads the owner at the %s boundary without a revision change',
  async (kind) => {
    await i18n.changeLanguage('it');
    vi.useFakeTimers();
    try {
      const revision = crypto.randomUUID();
      const target = crypto.randomUUID();

      const since = new Date(Date.now() + 2000).toISOString();
      const base = {
        dimension: 'minutes',
        weekly: false,
        minutes: 45,
        period: null,
        masked: false,
        zone: 'Europe/Rome',
        since: '2027-01-10T12:00:00Z',
        until: null,
        recorded: '2027-01-10T12:00:00Z',
        origin: 'CHAT',
        source_available: true,
        effective: true,
        pending: false,
      };
      const pending = {
        ...base,
        minutes: 30,
        since,
        pending: true,
        effective: false,
      };
      const entry = {
        target,
        name: 'Inglese',
        retired: false,
        fields: kind === 'week' ? [base] : [base, pending],
        exclusions: [],
      };
      const page = {
        revision,
        generation: 2,
        paused: false,
        zone: 'Europe/Rome',
        week_end:
          kind === 'week' ? since : new Date(Date.now() + 60000).toISOString(),
        more: null,
        entries: [entry],
      };

      const fetcher = vi
        .fn<typeof fetch>()
        .mockResolvedValueOnce(Response.json(page))
        .mockResolvedValueOnce(
          Response.json({
            ...page,
            week_end: new Date(Date.now() + 60000).toISOString(),
            entries:
              kind === 'week'
                ? page.entries
                : [
                    {
                      ...entry,
                      fields: [{ ...pending, pending: false, effective: true }],
                    },
                  ],
          }),
        );
      vi.stubGlobal('fetch', fetcher);
      const onSaved = vi.fn();
      const session = {
        authenticated: true as const,
        account_ref: crypto.randomUUID(),
        auth_session_ref: crypto.randomUUID(),
        recent_auth_at: '2026-09-02T07:30:00Z',
        expires_at: '2026-10-02T07:30:00Z',
        csrf_token: 'synthetic',
      };
      render(
        <QueryClientProvider client={new QueryClient()}>
          <MemorySettings
            scope="personal"
            session={session}
            onSaved={onSaved}
            onBusy={vi.fn()}
            onDirty={vi.fn()}
            cancel={vi.fn()}
          />
        </QueryClientProvider>,
      );

      await act(async () => {
        await vi.advanceTimersByTimeAsync(500);
      });
      expect(screen.getByText(/45 min/)).toBeTruthy();
      expect(fetcher).toHaveBeenCalledTimes(1);
      await act(async () => {
        await vi.advanceTimersByTimeAsync(2000);
      });
      expect(fetcher).toHaveBeenCalledTimes(2);
      if (kind === 'week') {
        expect(screen.getByText(/45 min/)).toBeTruthy();
        expect(screen.queryByText(/30 min/)).toBeNull();
      } else {
        expect(screen.queryByText(/45 min/)).toBeNull();
        expect(screen.getByText(/30 min/)).toBeTruthy();
      }
      expect(onSaved).not.toHaveBeenCalled();
    } finally {
      vi.useRealTimers();
    }
  },
);

async function openScheduledEditor(
  period: boolean,
  cancel: boolean,
  series?: 'routine' | 'event',
) {
  await i18n.changeLanguage('it');
  const revision = crypto.randomUUID();
  const target = crypto.randomUUID();
  const next = crypto.randomUUID();
  const since = '2090-01-17T23:00:00Z';
  const base = {
    dimension: period ? 'period' : 'minutes',
    weekly: false,
    minutes: period ? null : 45,
    period: period ? 'morning' : null,
    masked: false,
    zone: 'Europe/Rome',
    since: '2027-01-10T12:00:00Z',
    until: null,
    recorded: '2027-01-10T12:00:00Z',
    origin: 'CHAT',
    source_available: true,
    effective: true,
    pending: false,
  };
  const pending = {
    ...base,
    minutes: period ? null : 30,
    period: period ? 'afternoon' : null,
    since,
    pending: true,
    effective: false,
  };
  const entry = {
    target,
    series,
    name: 'Inglese',
    retired: false,
    fields: [base, pending],
    exclusions: [],
  };
  const page = {
    revision,
    generation: 2,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2027-01-17T23:00:00Z',
    more: null,
    entries: [entry],
  };
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(page));
  vi.stubGlobal('fetch', fetcher);
  const onSaved = vi.fn();
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'synthetic',
  };
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemorySettings
        scope="personal"
        session={session}
        onSaved={onSaved}
        onBusy={vi.fn()}
        onDirty={vi.fn()}
        cancel={vi.fn()}
      />
    </QueryClientProvider>,
  );

  const button = await screen.findByRole('button', {
    name: cancel ? /^Rimuovi · .*Europe\/Rome/ : /^Modifica · .*Europe\/Rome/,
  });
  if (series) expect(screen.getByText('Serie · Inglese')).toBeTruthy();
  expect(screen.getByText(/^Dal .*Europe\/Rome/)).toBeTruthy();
  expect(screen.getByText(period ? /Mattina/ : /45 min/)).toBeTruthy();
  fireEvent.click(button);
  if (cancel)
    expect(screen.getByText(/Annullare solo questo cambio/)).toBeTruthy();
  else
    fireEvent.change(screen.getByRole(period ? 'combobox' : 'spinbutton'), {
      target: { value: period ? 'evening' : '25' },
    });
  expect(fetcher).toHaveBeenCalledTimes(1);
  return {
    page,
    base,
    pending,
    entry,
    next,
    fetcher,
    onSaved,
    revision,
    target,
    since,
  };
}

it.each([
  'same date',
  'different date',
  'same name',
  'removed',
  'period',
] as const)(
  'compares only a matching scheduled preference after a refresh with %s',
  async (change) => {
    const period = change === 'period';
    const { page, base, pending, entry, next, fetcher, onSaved } =
      await openScheduledEditor(period, false);
    const replacement = {
      ...pending,
      minutes: period ? null : 35,
      period: period ? 'morning' : null,
      since:
        change === 'different date' ? '2090-02-01T10:00:00Z' : pending.since,
    };
    fetcher.mockResolvedValueOnce(
      Response.json({
        ...page,
        generation: 3,
        revision: next,
        entries: [
          {
            ...entry,
            target: change === 'same name' ? crypto.randomUUID() : entry.target,
            fields: change === 'removed' ? [base] : [base, replacement],
          },
        ],
      }),
    );
    act(() => {
      window.dispatchEvent(new Event('dante:memory-changed'));
    });
    const alert = await screen.findByRole('alert');
    if (period || change === 'same date') {
      expect(alert.textContent).toContain(
        period ? 'La tua modifica: Sera' : 'La tua modifica: 25 min',
      );
      expect(alert.textContent).toContain(
        period ? 'Ora salvato: Mattina' : 'Ora salvato: 35 min',
      );
    } else {
      expect(alert.textContent).not.toMatch(/La tua modifica|Ora salvato| min/);
    }
    expect(fetcher).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole('button', { name: 'Salva' })).toBeNull();
    expect(onSaved).not.toHaveBeenCalled();
  },
);

it.each([
  ['SET', undefined],
  ['CANCEL_PENDING', undefined],
  ['SET', 'routine'],
  ['CANCEL_PENDING', 'routine'],
  ['SET', 'event'],
  ['CANCEL_PENDING', 'event'],
] as const)(
  'reviews a scheduled %s on %s without replacing the current value',
  async (operation, series) => {
    const cancel = operation === 'CANCEL_PENDING';
    const {
      page,
      base,
      pending,
      entry,
      next,
      fetcher,
      onSaved,
      revision,
      target,
      since,
    } = await openScheduledEditor(false, cancel, series);
    fetcher
      .mockResolvedValueOnce(
        Response.json({ applied: next, current: next, replay: false }),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...page,
          generation: 3,
          revision: next,
          entries: [
            {
              ...entry,
              fields:
                operation === 'SET'
                  ? [base, { ...pending, minutes: 25 }]
                  : [base],
            },
          ],
        }),
      );
    fireEvent.click(
      screen.getByRole('button', {
        name: cancel ? 'Conferma eliminazione' : 'Salva',
      }),
    );
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    const body = fetcher.mock.calls[1]?.[1]?.body;
    if (typeof body !== 'string') throw new Error('Expected JSON body');
    const sent: unknown = JSON.parse(body);
    expect(sent).toMatchObject({
      action: 'EDIT',
      target,
      expected: revision,
      scheduled_for: since,
      confirm_erasure: cancel,
      changes: [
        {
          dimension: 'minutes',
          weekly: false,
          operation,
          ...(cancel ? {} : { minutes: 25 }),
        },
      ],
    });
    if (series) expect(sent).toHaveProperty('series', series);
    else expect(sent).not.toHaveProperty('series');
    expect(sent).not.toHaveProperty('current_since');
    expect(screen.getByText(/45 min/)).toBeTruthy();
    expect(screen.queryByText(/30 min/)).toBeNull();
    if (!cancel) expect(screen.getByText(/25 min/)).toBeTruthy();
  },
);

it('removes only the selected activity restriction after review', async () => {
  await i18n.changeLanguage('it');
  const revision = crypto.randomUUID();
  const target = crypto.randomUUID();
  const next = crypto.randomUUID();
  const entry = {
    target,
    name: 'Inglese',
    retired: false,
    fields: [],
    exclusions: [
      { band: 'evening', origin: 'CHAT', recorded: '2027-01-10T12:00:00Z' },
    ],
  };
  const page = {
    revision,
    generation: 2,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2027-01-17T23:00:00Z',
    more: null,
    entries: [entry],
  };
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(page))
    .mockResolvedValueOnce(
      Response.json({ applied: next, current: next, replay: false }),
    )
    .mockResolvedValueOnce(
      Response.json({ ...page, generation: 3, revision: next, entries: [] }),
    );
  vi.stubGlobal('fetch', fetcher);
  const onSaved = vi.fn();
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'synthetic',
  };
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemorySettings
        scope="personal"
        session={session}
        onSaved={onSaved}
        onBusy={vi.fn()}
        onDirty={vi.fn()}
        cancel={vi.fn()}
      />
    </QueryClientProvider>,
  );

  fireEvent.click(
    await screen.findByRole('button', { name: 'Rimuovi · Sera' }),
  );
  expect(screen.getByText(/Rimuovere il divieto/)).toBeTruthy();
  expect(fetcher).toHaveBeenCalledTimes(1);
  fireEvent.click(
    screen.getByRole('button', { name: 'Conferma eliminazione' }),
  );
  await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
  const body = fetcher.mock.calls[1]?.[1]?.body;
  if (typeof body !== 'string') throw new Error('Expected JSON body');
  expect(JSON.parse(body)).toMatchObject({
    action: 'EDIT',
    target,
    expected: revision,
    release: 'evening',
    confirm_erasure: true,
  });
  await waitFor(() => expect(screen.queryByText(/Fascia esclusa/)).toBeNull());
});

it.each([
  { enabled: false, paused: false },
  { enabled: true, paused: false },
  { enabled: false, paused: true },
  { enabled: true, paused: true },
])(
  'persists summary permission using the current memory revision %o',
  async ({ enabled, paused }) => {
    await i18n.changeLanguage('it');
    const revision = crypto.randomUUID();
    const next = crypto.randomUUID();
    const page = {
      revision,
      generation: 2,
      paused,
      chat_summaries: enabled,
      zone: 'Europe/Rome',
      week_end: '2027-01-17T23:00:00Z',
      more: null,
      entries: [],
    };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page))
      .mockResolvedValueOnce(
        Response.json({ applied: next, current: next, replay: false }),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...page,
          generation: 3,
          revision: next,
          chat_summaries: !enabled,
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const onSaved = vi.fn();
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemorySettings
          scope="chat"
          session={session}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>,
    );
    const control = await screen.findByRole<HTMLInputElement>('checkbox', {
      name: 'Usa brevi sintesi delle altre chat',
    });
    expect(screen.queryByText('Dichiarazioni')).toBeNull();
    const chatRequest = fetcher.mock.calls[0]?.[1]?.body;
    if (typeof chatRequest !== 'string') throw new Error('Expected JSON body');
    expect(JSON.parse(chatRequest)).toMatchObject({ scope: 'chat' });
    expect(control.checked).toBe(enabled);
    expect(control.disabled).toBe(paused && !enabled);
    if (control.disabled) {
      expect(fetcher).toHaveBeenCalledTimes(1);
      return;
    }
    fireEvent.click(control);
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    expect(fetcher).toHaveBeenCalledTimes(3);
    const init = fetcher.mock.calls[1]?.[1];
    expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('synthetic');
    if (typeof init?.body !== 'string') throw new Error('Expected JSON body');
    expect(JSON.parse(init.body)).toMatchObject({
      action: enabled ? 'SUMMARIES_OFF' : 'SUMMARIES_ON',
      expected: revision,
      zone: page.zone,
    });
    await waitFor(() => expect(control.checked).toBe(!enabled));
  },
);

it.each([
  ['CORRECT', 'Correggi orario', 'lunch'],
  ['REMOVE', 'Rimuovi dichiarazione', 'lunch'],
  [
    'BLOCK_HABITS',
    'Orari abituali · Non memorizzare questo tipo di informazione',
    'lunch',
  ],
  [
    'BLOCK_PERIODS',
    'Preferenze di fascia oraria di attività e serie · Non memorizzare questo tipo di informazione',
    'lunch',
  ],
  [
    'REJECT_PERIODS',
    'Preferenze di fascia oraria di attività e serie · Non dedurlo più',
    'lunch',
  ],
  ['CORRECT', 'Correggi orario', 'wake'],
  ['REMOVE', 'Rimuovi dichiarazione', 'wake'],
  ['REJECT', 'Non dedurlo più', 'lunch'],
] as const)(
  'reviews the exact declaration scope for %s',
  async (operation, name, habit) => {
    await i18n.changeLanguage('it');
    const revision = crypto.randomUUID();
    const next = crypto.randomUUID();
    const page = {
      revision,
      generation: 1,
      paused: false,
      chat_summaries: true,
      zone: 'Europe/Rome',
      week_end: '2027-01-17T23:00:00Z',
      more: null,
      entries: [],
      declarations: {
        purchases: false,
        blocked: false,
        restrictions: [],
        periods_blocked: false,
        periods_rejected: false,
        habits_blocked: false,
        rejected: false,
        common_minute: null,
        items: [
          {
            minute: 720,
            habit,
            condition: 'office',
            recorded: '2026-12-22T11:00:00Z',
            source: habit === 'wake' ? '' : 'Agenda di dicembre',
            corrected: false,
          },
        ],
      },
    };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page))
      .mockResolvedValueOnce(
        Response.json({ applied: next, current: next, replay: false }),
      )
      .mockResolvedValueOnce(
        Response.json({ ...page, generation: 2, revision: next }),
      );
    vi.stubGlobal('fetch', fetcher);
    const onSaved = vi.fn();
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemorySettings
          scope="personal"
          session={session}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>,
    );

    const control = await screen.findByRole('button', { name });
    expect(screen.queryByRole('checkbox')).toBeNull();
    const requestBody = fetcher.mock.calls[0]?.[1]?.body;
    if (typeof requestBody !== 'string') throw new Error('Expected JSON body');
    expect(JSON.parse(requestBody)).toMatchObject({ scope: 'personal' });
    if (habit === 'wake') {
      expect(screen.getByText(/Chat di origine non disponibile/)).toBeTruthy();
      expect(screen.queryByText(/Agenda di dicembre/)).toBeNull();
    }
    fireEvent.click(control);
    if (habit === 'wake') {
      expect(
        screen.getByText(/Sveglia .*12:00 .*Chat di origine non disponibile/),
      ).toBeTruthy();
      expect(screen.queryByText(/Agenda di dicembre/)).toBeNull();
    }
    const erase =
      operation === 'REMOVE' ||
      operation === 'BLOCK_HABITS' ||
      operation === 'BLOCK_PERIODS';
    expect(fetcher).toHaveBeenCalledTimes(1);
    if (operation === 'CORRECT') {
      const input = screen.getByLabelText(
        habit === 'wake' ? 'Sveglia · in ufficio' : 'Pranzo in ufficio',
      );
      fireEvent.change(input, { target: { value: '13:15' } });
      fireEvent.submit(input.closest('form')!);
    } else {
      fireEvent.click(
        screen.getByRole('button', {
          name: erase ? 'Conferma eliminazione' : 'Conferma',
        }),
      );
    }
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    const body = fetcher.mock.calls[1]?.[1]?.body;
    if (typeof body !== 'string') throw new Error('Expected JSON body');
    const payload: unknown = JSON.parse(body);
    expect(payload).toMatchObject({
      expected: revision,
      action: 'DECLARATION',
      confirm_erasure: erase,
    });
    expect(payload).toMatchObject({
      control: {
        operation,
        ...(habit === 'wake' ? { habit } : {}),
        ...(operation === 'REMOVE' || operation === 'CORRECT'
          ? { situation: 'office' }
          : {}),
        ...(operation === 'CORRECT' ? { minute: 795 } : {}),
      },
    });
  },
);

it('binds a purpose-specific decision to the prior revision without sending draft or account data', async () => {
  const read = {
    granted: false,
    paused: false,
    revision: null,
    changed_at: null,
  };
  const consent = {
    granted: true,
    paused: false,
    revision: crypto.randomUUID(),
    changed_at: '2026-12-24T11:00:00Z',
  };
  const request = crypto.randomUUID();
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(read))
    .mockResolvedValueOnce(Response.json(consent))
    .mockResolvedValueOnce(Response.json({ ...read, granted: true }))
    .mockResolvedValueOnce(Response.json(consent))
    .mockResolvedValueOnce(Response.json({}, { status: 409 }));
  vi.stubGlobal('fetch', fetcher);
  const api = memoryApi('session-token');
  const controller = new AbortController();
  const previous = await api.permission(controller.signal);
  expect(previous).toEqual(read);
  expect(
    await api.decidePermission(previous.revision, 'grant', request),
  ).toEqual(consent);
  const [url, init] = fetcher.mock.calls[1]!;
  if (typeof init?.body !== 'string') throw new Error('Expected request body');
  expect(url instanceof Request ? url.url : url.toString()).toContain(
    '/api/v1/memory/health/permission/decide',
  );
  expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('session-token');
  expect(init?.cache).toBe('no-store');
  expect(init?.redirect).toBe('error');
  expect(JSON.parse(init.body)).toEqual({
    expected: null,
    request,
    decision: 'grant',
    confirm_erasure: false,
    purpose: 'health_proposals',
    notice_version: 1,
  });
  await expect(api.permission(controller.signal)).rejects.toThrow(
    'unavailable',
  );
  await expect(
    api.decidePermission(consent.revision, 'pause', crypto.randomUUID()),
  ).rejects.toThrow('unavailable');
  await expect(
    api.decidePermission(consent.revision, 'pause', crypto.randomUUID()),
  ).rejects.toThrow('conflict');
  expect(fetcher).toHaveBeenCalledTimes(5);
});

it('keeps retention on pause, permits resumption, and requires review before withdrawal', async () => {
  await i18n.changeLanguage('it');
  const page = {
    revision: null,
    generation: 1,
    paused: false,
    zone: 'Europe/Rome',
    week_end: '2027-01-17T23:00:00Z',
    more: null,
    entries: [],
  };
  const empty = {
    revision: null,
    granted: false,
    paused: false,
    changed_at: null,
  };
  const decisions = ['grant', 'pause', 'resume', 'revoke'];
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(page))
    .mockResolvedValueOnce(Response.json(empty));
  const revisions = decisions.map(() => crypto.randomUUID());
  decisions.forEach((op, index) => {
    const next = {
      revision: revisions[index],
      granted: op === 'grant' || op === 'resume',
      paused: op === 'pause',
      changed_at: '2026-12-24T11:00:00Z',
    };
    fetcher
      .mockResolvedValueOnce(Response.json(next))
      .mockResolvedValueOnce(Response.json(next));
  });
  vi.stubGlobal('fetch', fetcher);
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2026-09-02T07:30:00Z',
    expires_at: '2026-10-02T07:30:00Z',
    csrf_token: 'synthetic',
  };
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemorySettings
        scope="personal"
        openHealth
        session={session}
        onSaved={vi.fn()}
        onBusy={vi.fn()}
        onDirty={vi.fn()}
        cancel={vi.fn()}
      />
    </QueryClientProvider>,
  );
  const click = async (name: string | RegExp) =>
    fireEvent.click(await screen.findByRole('button', { name }));
  await click(/Acconsento a salvare/);
  await click('Disattiva l’uso');
  await click('Riattiva l’uso');
  await click('Revoca consenso');
  await click('Annulla');
  expect(fetcher).toHaveBeenCalledTimes(8);
  await click('Revoca consenso');
  await click('Elimina definitivamente');
  expect(
    await screen.findByRole('button', { name: /Acconsento a salvare/ }),
  ).toBeTruthy();
  expect(fetcher).toHaveBeenCalledTimes(10);
  decisions.forEach((decision, index) => {
    const body = fetcher.mock.calls[index * 2 + 2]?.[1]?.body;
    if (typeof body !== 'string') throw new Error('Expected request body');
    expect(JSON.parse(body)).toMatchObject({
      expected: revisions[index - 1] ?? null,
      decision,
      confirm_erasure: decision === 'revoke',
    });
  });
});

it.each(['network', 'timeout', 'upstream', 'truncated'])(
  'checks the same profile receipt exactly once after %s',
  async (failure) => {
    const apiKey = 'current-csrf';
    const cmd = {
      action: 'PAUSE' as const,
      request: crypto.randomUUID(),
      expected: null,
      zone: 'Europe/Rome',
    };
    const applied = crypto.randomUUID();
    const proof = { applied, current: applied, replay: true };
    const fetcher = vi.fn<typeof fetch>();
    if (failure === 'network')
      fetcher.mockRejectedValueOnce(new TypeError('network'));
    else if (failure === 'timeout')
      fetcher.mockRejectedValueOnce(
        new DOMException('timeout', 'TimeoutError'),
      );
    else if (failure === 'truncated')
      fetcher.mockResolvedValueOnce(
        new Response('{"applied":', { status: 200 }),
      );
    else fetcher.mockResolvedValueOnce(Response.json({}, { status: 503 }));
    fetcher.mockResolvedValueOnce(Response.json(proof));
    vi.stubGlobal('fetch', fetcher);
    await expect(memoryApi(apiKey).apply(cmd)).resolves.toEqual(proof);
    expect(fetcher).toHaveBeenCalledTimes(2);
    for (const [index, [url, init]] of fetcher.mock.calls.entries()) {
      expect(
        (url instanceof Request ? url.url : url.toString()).endsWith(
          index === 0 ? '/memory/change' : '/memory/change/receipt',
        ),
      ).toBe(true);
      expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe(apiKey);
      expect(init?.cache).toBe('no-store');
      expect(init?.body).toBe(JSON.stringify(cmd));
    }
  },
);

it.each([400, 401, 403, 409, 422, 429])(
  'never sends another request after a definitive %i response',
  async (status) => {
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json({}, { status }));
    vi.stubGlobal('fetch', fetcher);
    await expect(
      memoryApi('csrf').apply({
        action: 'PAUSE',
        request: crypto.randomUUID(),
        expected: null,
        zone: 'UTC',
      }),
    ).rejects.toThrow(status === 409 ? 'conflict' : 'unavailable');
    expect(fetcher).toHaveBeenCalledTimes(1);
  },
);

it.each(['missing', 'lost', 'invalid'])(
  'does not repeat a change when its receipt is %s',
  async (mode) => {
    const fetcher = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError('lost'));
    const id = crypto.randomUUID();
    if (mode === 'missing')
      fetcher.mockResolvedValueOnce(Response.json({}, { status: 409 }));
    if (mode === 'lost') fetcher.mockRejectedValueOnce(new TypeError('lost'));
    if (mode === 'invalid')
      fetcher.mockResolvedValueOnce(
        Response.json({ applied: id, current: id, replay: false }),
      );
    vi.stubGlobal('fetch', fetcher);
    await expect(
      memoryApi('csrf').apply({
        action: 'PAUSE',
        request: crypto.randomUUID(),
        expected: null,
        zone: 'UTC',
      }),
    ).rejects.toThrow('unavailable');
    expect(fetcher).toHaveBeenCalledTimes(2);
    expect(fetcher.mock.calls[1]?.[0]).toContain('/memory/change/receipt');
  },
);

it.each(['grant', 'pause', 'resume', 'revoke'] as const)(
  'checks only the current permission receipt after losing %s',
  async (decision) => {
    const request = crypto.randomUUID();
    const expected = decision === 'grant' ? null : crypto.randomUUID();
    const next = {
      revision: crypto.randomUUID(),
      granted: decision === 'grant' || decision === 'resume',
      paused: decision === 'pause',
      changed_at: '2026-12-24T11:00:00Z',
    };
    const fetcher = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError('lost'))
      .mockResolvedValueOnce(Response.json(next));
    vi.stubGlobal('fetch', fetcher);
    await expect(
      memoryApi('csrf').decidePermission(expected, decision, request),
    ).resolves.toEqual(next);
    expect(fetcher).toHaveBeenCalledTimes(2);
    expect(fetcher.mock.calls[1]?.[0]).toContain(
      '/memory/health/permission/receipt',
    );
    expect(fetcher.mock.calls[1]?.[1]?.body).toBe(
      fetcher.mock.calls[0]?.[1]?.body,
    );
  },
);

it('does not send a receipt query from a closed session', async () => {
  const fetcher = vi
    .fn<typeof fetch>()
    .mockRejectedValueOnce(new TypeError('lost'));
  vi.stubGlobal('fetch', fetcher);
  await expect(
    memoryApi('csrf').apply(
      {
        action: 'PAUSE',
        request: crypto.randomUUID(),
        expected: null,
        zone: 'UTC',
      },
      () => false,
    ),
  ).rejects.toThrow('unavailable');
  expect(fetcher).toHaveBeenCalledTimes(1);
});

it('keeps the original request snapshot and separates applied from current revision', async () => {
  const command = {
    action: 'PAUSE' as const,
    request: crypto.randomUUID(),
    expected: null,
    zone: 'UTC',
  };
  const proof = {
    applied: crypto.randomUUID(),
    current: crypto.randomUUID(),
    replay: true,
  };
  const fetcher = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({}, { status: 408 }))
    .mockResolvedValueOnce(Response.json(proof));
  vi.stubGlobal('fetch', fetcher);
  const result = memoryApi('csrf').apply(command);
  command.request = crypto.randomUUID();
  await expect(result).resolves.toEqual(proof);
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(fetcher.mock.calls[0]?.[1]?.body).toBe(
    fetcher.mock.calls[1]?.[1]?.body,
  );
});

it.each([
  ['SET', undefined],
  ['REMOVE_OVERRIDE', undefined],
  ['SET', 'routine'],
  ['REMOVE_OVERRIDE', 'routine'],
  ['SET', 'event'],
  ['REMOVE_OVERRIDE', 'event'],
] as const)(
  'sends the original weekly boundary on %s for %s after changing zone',
  async (operation, series) => {
    await i18n.changeLanguage('it');
    const cancel = operation === 'REMOVE_OVERRIDE';
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    const original = {
      dimension: 'minutes',
      weekly: true,
      minutes: 41,
      period: null,
      masked: false,
      zone: 'Europe/Rome',
      since: '2090-01-11T12:00:00Z',
      until: '2090-01-15T23:00:00Z',
      recorded: '2090-01-11T12:00:00Z',
      origin: 'CHAT',
      source_available: true,
      effective: true,
      pending: false,
    };
    const entry = {
      target: crypto.randomUUID(),
      series,
      name: 'Cammino',
      retired: false,
      fields: [original],
      exclusions: [],
    };
    const page = {
      revision: crypto.randomUUID(),
      generation: 2,
      paused: false,
      zone: 'America/New_York',
      week_end: '2090-01-16T05:00:00Z',
      entries: [entry],
      more: null,
    };
    const next = crypto.randomUUID();
    const fetcher = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(page))
      .mockResolvedValueOnce(
        Response.json({ applied: next, current: next, replay: false }),
      )
      .mockResolvedValueOnce(
        Response.json({
          ...page,
          generation: 3,
          revision: next,
          entries: cancel
            ? []
            : [{ ...entry, fields: [{ ...original, minutes: 29 }] }],
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const onSaved = vi.fn();
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemorySettings
          scope="personal"
          session={session}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>,
    );
    fireEvent.click(
      await screen.findByRole('button', {
        name: cancel ? 'Rimuovi' : 'Modifica',
      }),
    );
    expect(screen.getByText(/Europe\/Rome/)).toBeTruthy();
    if (!cancel)
      fireEvent.change(screen.getByRole('spinbutton'), {
        target: { value: '29' },
      });
    expect(fetcher).toHaveBeenCalledTimes(1);
    fireEvent.click(
      screen.getByRole('button', {
        name: cancel ? 'Conferma eliminazione' : 'Salva',
      }),
    );
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce());
    const body = fetcher.mock.calls[1]?.[1]?.body;
    if (typeof body !== 'string') throw new Error('Expected JSON body');
    const command: unknown = JSON.parse(body);
    expect(command).toMatchObject({
      target: entry.target,
      zone: page.zone,
      week_end: original.until,
      current_since: original.since,
      expected: page.revision,
      confirm_erasure: cancel,
      changes: [{ dimension: 'minutes', weekly: true, operation }],
    });
    if (series) expect(command).toHaveProperty('series', series);
    else expect(command).not.toHaveProperty('series');
  },
);

it.each(['account_ref', 'auth_session_ref'] as const)(
  'retires pending suggestion preferences on a change of %s',
  async (field) => {
    await i18n.changeLanguage('it');
    const client = new QueryClient();
    const invalidate = vi.spyOn(client, 'invalidateQueries');
    const first = {
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      csrf_token: 'synthetic',
    };
    let release!: (response: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      release = resolve;
    });
    const fetcher = vi.fn<typeof fetch>(async (url) => {
      if (typeof url === 'string' && url.includes('/suggestions/topic'))
        return pending;
      return Response.json({
        available: ['discovery'],
        origins: [],
        version: null,
        policy_ref: null,
        cards: [],
      });
    });
    vi.stubGlobal('fetch', fetcher);
    const saved = vi.fn();
    const busy = vi.fn();
    const view = (session: typeof first) => (
      <QueryClientProvider client={client}>
        <SuggestionSettings
          key={session.account_ref + ':' + session.auth_session_ref}
          session={session}
          onBusy={busy}
          onDirty={vi.fn()}
          onSaved={saved}
        />
      </QueryClientProvider>
    );
    const mounted = render(view(first));
    const option = await waitFor(() => {
      const input = screen
        .getAllByRole('checkbox')
        .find((item) => item.closest('fieldset')?.querySelector('legend'));
      if (!input) throw new Error('Missing suggestion topic');
      return input;
    });
    fireEvent.click(option);
    const sent = fetcher.mock.calls.find(
      ([url]) => typeof url === 'string' && url.includes('/suggestions/topic'),
    )?.[1];
    expect(sent?.cache).toBe('no-store');
    expect(sent?.signal?.aborted).toBe(false);
    expect(busy.mock.calls).toEqual([[true]]);
    mounted.rerender(view({ ...first, [field]: crypto.randomUUID() }));
    expect(sent?.signal?.aborted).toBe(true);
    await act(async () => {
      release(new Response(null, { status: 204 }));
      await pending;
    });
    expect(saved).not.toHaveBeenCalled();
    expect(busy.mock.calls).toEqual([[true]]);
    expect(invalidate).not.toHaveBeenCalled();
  },
);
