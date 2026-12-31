import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import {
  afterAll,
  afterEach,
  beforeAll,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { i18n } from '../../../bootstrap/i18n';
import { subscribeTemporalTimelineInvalidation } from '../../temporal/timeline-invalidation';
import {
  fetchRequestBody,
  fetchRequestUrl,
} from '../../../test-support/fetch-request';
import { MemorySettings } from '../../access/ui/memory-settings';
import { HomePage } from './home-page';

// jsdom has no layout or element scrolling. Real scrolling stays covered in Playwright.
const lacksScrollTo = typeof HTMLElement.prototype.scrollTo !== 'function';
beforeAll(async () => {
  if (lacksScrollTo)
    Object.defineProperty(HTMLElement.prototype, 'scrollTo', {
      value: vi.fn(),
      configurable: true,
    });
  vi.stubGlobal(
    'ResizeObserver',
    class ResizeObserverStub {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.stubGlobal(
    'matchMedia',
    vi.fn().mockImplementation((query: string) => ({
      matches: true,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  );
  vi.stubGlobal('innerWidth', 1440);
  await i18n.changeLanguage('it');
});

afterEach(() => {
  cleanup();
});

afterAll(() => {
  if (lacksScrollTo) Reflect.deleteProperty(HTMLElement.prototype, 'scrollTo');
  vi.unstubAllGlobals();
});

describe('HomePage M1 visual materialization', () => {
  it('keeps Home-owned regions in the real React tree without owning the global app bar', () => {
    const { container } = render(<HomePage />);

    expect(screen.getByRole('main', { name: 'Home DANTE' })).toBeTruthy();
    expect(
      screen.getByRole('region', { name: 'Contesto della giornata' }),
    ).toBeTruthy();

    const homeShell = container.querySelector('[data-home-region="shell"]');
    expect(homeShell?.getAttribute('data-home-visual-source')).toBe('b2-v27');
    expect(container.querySelector('[data-app-region="topbar"]')).toBeNull();
    expect(
      container.querySelector('[data-timeline-truth-inspector]'),
    ).toBeNull();
    expect(container.querySelector('.plan-work-panel')).toBeNull();

    for (const region of [
      'orientation',
      'ai-surface',
      'central-stage',
      'timeline',
      'context-rail',
    ]) {
      expect(
        container.querySelectorAll(`[data-home-region="${region}"]`),
      ).toHaveLength(1);
    }
  });

  it('preserves the frozen H0 whole-Home ownership tree', () => {
    const { container } = render(<HomePage />);

    const shell = container.querySelector('[data-home-region="shell"]');
    const hero = container.querySelector('[data-home-layout="hero"]');
    const heroBody = container.querySelector('.home-hero-body');
    const upperWorkspace = container.querySelector(
      '[data-home-layout="upper-workspace"]',
    );
    const todayWorkspace = container.querySelector(
      '[data-home-layout="today"]',
    );
    const dayContext = container.querySelector('.home-day-strip');
    const aiSurface = container.querySelector(
      '[data-home-region="ai-surface"]',
    );
    const orientation = container.querySelector(
      '[data-home-region="orientation"]',
    );
    const stage = container.querySelector('[data-home-region="central-stage"]');
    const timeline = container.querySelector('[data-home-region="timeline"]');
    const contextRail = container.querySelector(
      '[data-home-region="context-rail"]',
    );

    for (const node of [
      shell,
      hero,
      heroBody,
      upperWorkspace,
      todayWorkspace,
      dayContext,
      aiSurface,
      orientation,
      stage,
      timeline,
      contextRail,
    ]) {
      expect(node).not.toBeNull();
    }

    expect(shell?.contains(hero)).toBe(true);
    expect(shell?.contains(todayWorkspace)).toBe(true);
    expect(hero?.contains(dayContext)).toBe(true);
    expect(hero?.contains(heroBody)).toBe(true);
    expect(heroBody?.contains(aiSurface)).toBe(true);
    expect(heroBody?.contains(upperWorkspace)).toBe(true);
    expect(upperWorkspace?.contains(orientation)).toBe(true);
    expect(upperWorkspace?.contains(stage)).toBe(true);
    expect(todayWorkspace?.contains(timeline)).toBe(true);
    expect(todayWorkspace?.contains(contextRail)).toBe(true);

    expect(timeline?.contains(contextRail)).toBe(false);
    expect(contextRail?.contains(timeline)).toBe(false);
    expect(stage?.contains(orientation)).toBe(false);
    expect(orientation?.contains(stage)).toBe(false);
    expect(shell?.querySelector('[data-app-region="topbar"]')).toBeNull();

    expect(
      heroBody && aiSurface && upperWorkspace
        ? Array.from(heroBody.children).indexOf(aiSurface) <
            Array.from(heroBody.children).indexOf(upperWorkspace)
        : false,
    ).toBe(true);
    expect(
      todayWorkspace && timeline && contextRail
        ? Array.from(todayWorkspace.children).indexOf(timeline) <
            Array.from(todayWorkspace.children).indexOf(contextRail)
        : false,
    ).toBe(true);
  });

  it('materializes the accepted DANTE Home instead of an iframe bridge', () => {
    const { container } = render(<HomePage />);

    expect(container.querySelector('iframe')).toBeNull();
    expect(screen.getByText('Ora e prossimo')).toBeTruthy();
    expect(screen.getByText('In evidenza')).toBeTruthy();
    expect(screen.getByText('Per te')).toBeTruthy();
    expect(screen.queryByText('Uscita fotografica al tramonto')).toBeNull();
    expect(
      within(screen.getByRole('article', { name: 'In evidenza' })).queryByText(
        'Revisione concept',
      ),
    ).toBeNull();
    expect(screen.getByText('Nessuna novità per ora')).toBeTruthy();
    expect(screen.getByText('Nessuna proposta per ora')).toBeTruthy();
    expect(screen.getAllByText('Corpo').length).toBeGreaterThan(0);
    expect(
      screen.getByRole('button', { name: 'Apri Cattura rapida' }),
    ).toBeTruthy();
    expect(
      screen.queryByRole('complementary', { name: 'Cattura rapida' }),
    ).toBeNull();
    fireEvent.click(
      screen.getByRole('button', { name: 'Apri Cattura rapida' }),
    );
    expect(
      screen.getByRole('complementary', { name: 'Cattura rapida' }),
    ).toBeTruthy();
    expect(
      container.querySelector('.home-context-rail .home-capture-panel'),
    ).toBeNull();
    expect(screen.getByText('Da registrare')).toBeTruthy();
  });

  it('renders the preferred profile name only when an identity is supplied', () => {
    const { rerender } = render(
      <HomePage preferredName="  Mattia   Rubino  " />,
    );

    expect(screen.getByText('Mattia Rubino')).toBeTruthy();

    rerender(<HomePage />);
    expect(screen.queryByText('Mattia Rubino')).toBeNull();
  });

  it('keeps the day context anchored to local today when timeline navigation changes', () => {
    const { container } = render(<HomePage viewedDateIso="2000-01-01" />);
    const dayTitle = container.querySelector(
      '.day-context-trigger-copy > strong',
    );

    expect(dayTitle?.textContent?.startsWith('Oggi · ')).toBe(true);
  });

  it('keeps weekly weather selection local and restores trigger focus on Escape', () => {
    const onViewedDateChange = vi.fn();
    const { container } = render(
      <HomePage onViewedDateChange={onViewedDateChange} />,
    );
    const trigger = container.querySelector(
      '.day-context-trigger',
    ) as HTMLButtonElement;
    const triggerText = trigger.textContent;

    fireEvent.click(trigger);
    const forecast = screen.getByRole('list', {
      name: 'Previsioni per sette giorni',
    });
    const forecastButtons = within(forecast).getAllByRole('button');
    fireEvent.click(forecastButtons[1]!);

    expect(forecastButtons[1]?.getAttribute('aria-current')).toBe('date');
    expect(trigger.textContent).toBe(triggerText);
    expect(onViewedDateChange).not.toHaveBeenCalled();

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(
      screen.queryByRole('region', { name: 'Meteo della settimana' }),
    ).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });

  it('closes the weekly weather disclosure on outside pointer input', () => {
    const { container } = render(<HomePage />);
    const trigger = container.querySelector(
      '.day-context-trigger',
    ) as HTMLButtonElement;

    fireEvent.click(trigger);
    expect(
      screen.getByRole('region', { name: 'Meteo della settimana' }),
    ).toBeTruthy();

    fireEvent.pointerDown(document.body);
    expect(
      screen.queryByRole('region', { name: 'Meteo della settimana' }),
    ).toBeNull();
  });

  it('supports the contracted local AI, stage and timeline states', async () => {
    const { container } = render(<HomePage />);
    const shell = container.querySelector('[data-home-region="shell"]');

    expect(shell?.getAttribute('data-home-ai-state')).toBe('expanded');
    expect(shell?.getAttribute('data-home-timeline-state')).toBe('normal');

    const chat = within(
      container.querySelector('[data-home-region="ai-surface"]') as HTMLElement,
    );
    fireEvent.click(
      await chat.findByRole(
        'button',
        { name: 'Comprimi assistente' },
        { timeout: 4000 },
      ),
    );
    expect(shell?.getAttribute('data-home-ai-state')).toBe('collapsed');
    expect(document.activeElement).toBe(
      chat.getByRole('button', { name: 'Espandi assistente' }),
    );

    const stage = container.querySelector('[data-home-region="central-stage"]');
    const stageScope = within(stage as HTMLElement);
    fireEvent.click(
      stageScope.getByRole('button', { name: 'Proiezione successiva' }),
    );
    expect(stage?.getAttribute('data-home-stage-mode')).toBe('signals');
    expect(stageScope.getByRole('region', { name: 'Segnali' })).toBeTruthy();
    expect(stageScope.getByText('FOCUS')).toBeTruthy();
    expect(stageScope.getByText('SONNO')).toBeTruthy();
    expect(stageScope.getByText('SPESA')).toBeTruthy();

    const timeline = within(
      container.querySelector('[data-home-region="timeline"]') as HTMLElement,
    );
    fireEvent.click(timeline.getByRole('button', { name: 'Espandi timeline' }));
    expect(shell?.getAttribute('data-home-timeline-state')).toBe('expanded');
  });
});

describe('Home organization ownership', () => {
  it('starts one catalog for Timeline and Context Rail before the first window can materialize assignments', async () => {
    // Exercise both production consumers. Hold all replies so a post-window
    // refresh cannot be mistaken for a second initial load.
    vi.stubEnv('MODE', 'production');
    const requests = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(() => new Promise<Response>(() => {}));
    try {
      const view = render(<HomePage />);
      await waitFor(() =>
        expect(
          requests.mock.calls.some(([url]) =>
            fetchRequestUrl(url).startsWith(
              '/api/v1/temporal/timeline/window?',
            ),
          ),
        ).toBe(true),
      );
      const catalog = requests.mock.calls.filter(
        ([url]) => fetchRequestUrl(url) === '/api/v1/temporal/life-areas',
      );
      expect(catalog).toHaveLength(1);
      expect(catalog[0]?.[1]?.signal?.aborted).toBe(false);
      view.unmount();
      expect(catalog[0]?.[1]?.signal?.aborted).toBe(true);
    } finally {
      requests.mockRestore();
      vi.unstubAllEnvs();
    }
  });
});

describe('private Home session', () => {
  it('refreshes the open profile from Home and the current chat channel without replaying drafts', async () => {
    const session = {
      authenticated: true as const,
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      recent_auth_at: '2026-09-02T07:30:00Z',
      expires_at: '2026-10-02T07:30:00Z',
      csrf_token: 'synthetic',
    };
    const previous = window.BroadcastChannel;
    const posted = vi.fn();
    const key = 'dante.chat.' + session.auth_session_ref;
    const channels = new Set<Channel>();
    class Channel {
      onmessage?: (message: MessageEvent<unknown>) => void;
      constructor(readonly name: string) {
        if (name === key) channels.add(this);
      }
      postMessage(value: unknown) {
        if (this.name === key) posted(value);
      }
      close() {
        channels.delete(this);
      }
    }
    vi.stubGlobal('BroadcastChannel', Channel);
    let reads = 0;
    const calls = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(async (url, init) => {
        const path = fetchRequestUrl(url);
        if (path === '/api/v1/memory/list') {
          reads++;
          return Response.json({
            revision: crypto.randomUUID(),
            generation: reads,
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
                  minute: reads === 1 ? 720 : reads === 2 ? 840 : 900,
                  habit: 'lunch',
                  condition: 'office',
                  recorded: '2026-12-22T11:00:00Z',
                  source: 'Fonte privata',
                  corrected: reads > 1,
                },
              ],
            },
          });
        }
        if (path !== '/api/v1/chat/send')
          return new Promise<Response>(() => {});
        const { id } = JSON.parse(fetchRequestBody(init?.body)) as {
          id: string;
        };
        return Response.json(
          {
            id,
            turn: crypto.randomUUID(),
            state: 'completed',
            timeline_changed: false,
          },
          { headers: { 'X-Dante-Chat-Sync': 'memory' } },
        );
      });
    try {
      const client = new QueryClient();
      render(
        <QueryClientProvider client={client}>
          <HomePage chatSession={session} />
          <aside aria-label="Profilo personale">
            <MemorySettings
              scope="personal"
              session={session}
              onBusy={vi.fn()}
              onDirty={vi.fn()}
              onSaved={vi.fn()}
              cancel={vi.fn()}
            />
          </aside>
        </QueryClientProvider>,
      );
      fireEvent.click(
        await screen.findByRole('button', { name: 'Correggi orario' }),
      );
      fireEvent.change(screen.getByLabelText('Pranzo in ufficio'), {
        target: { value: '13:15' },
      });
      const question = await screen.findByLabelText(
        'Scrivi a DANTE',
        {},
        { timeout: 4000 },
      );
      fireEvent.change(question, {
        target: { value: 'In ufficio pranzo alle 14' },
      });
      fireEvent.click(screen.getByRole('button', { name: 'Invia' }));
      const reload = await screen.findByRole('button', {
        name: 'Ricarica memoria',
      });
      expect(screen.queryByDisplayValue('13:15')).toBeNull();
      expect(screen.queryByRole('button', { name: 'Salva' })).toBeNull();
      expect(screen.getByText('La tua modifica: 13:15')).toBeTruthy();
      expect(screen.getByText('Ora salvato: 14:00')).toBeTruthy();
      fireEvent.click(reload);
      const profile = within(screen.getByLabelText('Profilo personale'));
      expect(profile.queryByText(/13:15/)).toBeNull();
      expect(await profile.findByText(/14:00/)).toBeTruthy();
      expect(reads).toBe(2);
      expect(posted).toHaveBeenCalledWith('memory');
      expect(channels.size).toBe(1);
      const [active] = channels;
      expect(active?.name).toBe(key);
      act(() =>
        active?.onmessage?.(new MessageEvent('message', { data: 'memory' })),
      );
      expect(await profile.findByText(/15:00/)).toBeTruthy();
      expect(reads).toBe(3);
      expect(
        posted.mock.calls.filter(([value]) => value === 'memory'),
      ).toHaveLength(1);
      expect(
        calls.mock.calls.filter(
          ([url]) => fetchRequestUrl(url) === '/api/v1/memory/change',
        ),
      ).toHaveLength(0);
    } finally {
      calls.mockRestore();
      vi.stubGlobal('BroadcastChannel', previous);
    }
  });

  it('discards a delayed admission after changing accounts, including its invalidations', async () => {
    const identity = () => ({
      account_ref: crypto.randomUUID(),
      auth_session_ref: crypto.randomUUID(),
      csrf_token: 'synthetic',
    });
    const original = identity();
    const key = 'dante.chat.' + original.auth_session_ref;
    let release!: () => void;
    const pending = new Promise<void>((resolve) => {
      release = resolve;
    });
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const calls = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(async (url, init) => {
        if (fetchRequestUrl(url) !== '/api/v1/chat/send')
          return new Promise<Response>(() => {});
        const { id } = JSON.parse(fetchRequestBody(init?.body)) as {
          id: string;
        };
        await pending;
        return Response.json({
          id,
          turn: crypto.randomUUID(),
          state: 'completed',
          timeline_changed: true,
        });
      });
    try {
      const client = new QueryClient();
      const view = render(<HomePage chatSession={original} />, {
        wrapper: ({ children }) => (
          <QueryClientProvider client={client}>{children}</QueryClientProvider>
        ),
      });
      const draft = 'Domanda privata';
      const field = await screen.findByLabelText(
        'Scrivi a DANTE',
        {},
        { timeout: 4000 },
      );
      fireEvent.change(field, { target: { value: draft } });
      fireEvent.click(screen.getByRole('button', { name: 'Invia' }));
      await waitFor(() =>
        expect(sessionStorage.getItem(key)).toMatch(
          /^[a-f0-9-]{36}::[a-f0-9-]{36}$/,
        ),
      );
      expect(JSON.stringify(sessionStorage)).not.toContain(draft);
      const signal = calls.mock.calls.find(
        ([url]) => fetchRequestUrl(url) === '/api/v1/chat/send',
      )?.[1]?.signal;
      expect(signal?.aborted).toBe(false);
      view.rerender(<HomePage chatSession={identity()} />);
      expect(signal?.aborted).toBe(true);
      expect(sessionStorage.getItem(key)).toBeNull();
      const next = await screen.findByLabelText('Scrivi a DANTE');
      fireEvent.change(next, { target: { value: 'Altra persona' } });
      await act(async () => {
        release();
        await pending;
      });
      expect(invalidated).not.toHaveBeenCalled();
      expect(screen.queryByText(draft)).toBeNull();
      expect(screen.getByDisplayValue('Altra persona')).toBe(next);
      expect(sessionStorage.getItem(key)).toBeNull();
      expect(
        calls.mock.calls
          .filter(([url]) => fetchRequestUrl(url).startsWith('/api/v1/chat/'))
          .map(([url]) => fetchRequestUrl(url)),
      ).toEqual(['/api/v1/chat/send']);
    } finally {
      release();
      unsubscribe();
      calls.mockRestore();
    }
  });
});
