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
