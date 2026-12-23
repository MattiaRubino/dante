import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { i18n } from '../../../bootstrap/i18n';
import { MemorySettings } from './memory-settings';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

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
  ['ENABLE', 'Usa le mie dichiarazioni tra chat'],
  ['CORRECT', 'Correggi orario'],
  ['REMOVE', 'Rimuovi dichiarazione'],
  ['BLOCK', 'Non memorizzare questo tipo di informazione'],
  ['REJECT', 'Non dedurlo più'],
] as const)(
  'reviews the exact declaration scope for %s',
  async (operation, name) => {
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
        enabled: operation !== 'ENABLE',
        purchases: false,
        blocked: false,
        rejected: false,
        common_minute: null,
        items:
          operation === 'ENABLE'
            ? []
            : [
                {
                  minute: 720,
                  condition: 'office',
                  recorded: '2026-12-22T11:00:00Z',
                  source: 'Agenda di dicembre',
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
          session={session}
          onSaved={onSaved}
          onBusy={vi.fn()}
          onDirty={vi.fn()}
          cancel={vi.fn()}
        />
      </QueryClientProvider>,
    );

    const enable = operation === 'ENABLE';
    const control = await screen.findByRole(enable ? 'checkbox' : 'button', {
      name,
    });
    expect(
      screen.getByRole<HTMLInputElement>('checkbox', {
        name: 'Usa brevi sintesi delle altre chat',
      }).checked,
    ).toBe(true);
    fireEvent.click(control);
    const erase = operation === 'REMOVE' || operation === 'BLOCK';
    if (!enable) {
      expect(fetcher).toHaveBeenCalledTimes(1);
      if (operation === 'CORRECT') {
        const input = screen.getByLabelText('Pranzo in ufficio');
        fireEvent.change(input, { target: { value: '13:15' } });
        fireEvent.submit(input.closest('form')!);
      } else {
        fireEvent.click(
          screen.getByRole('button', {
            name: erase ? 'Conferma eliminazione' : 'Conferma',
          }),
        );
      }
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
        ...(operation === 'REMOVE' || operation === 'CORRECT'
          ? { situation: 'office' }
          : {}),
        ...(operation === 'CORRECT' ? { minute: 795 } : {}),
      },
    });
  },
);
