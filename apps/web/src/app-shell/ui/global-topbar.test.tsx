import {
  onlineManager,
  QueryClient,
  QueryClientProvider,
} from '@tanstack/react-query';
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import {
  RouterProvider,
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
} from '@tanstack/react-router';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';

import { i18n } from '../../bootstrap/i18n';
import { AppShell } from './app-shell';

beforeAll(async () => {
  await i18n.changeLanguage('it');
});

afterEach(() => {
  cleanup();
  onlineManager.setOnline(true);
  vi.unstubAllGlobals();
});

async function renderTopbar(
  initialPath = '/home',
  authenticated = false,
  client = new QueryClient({
    defaultOptions: { queries: { enabled: false } },
  }),
) {
  const rootRoute = createRootRoute({ component: AppShell });

  const routes = [
    createRoute({
      getParentRoute: () => rootRoute,
      path: '/home',
      component: () => <div>Home route</div>,
    }),
    createRoute({
      getParentRoute: () => rootRoute,
      path: '/worlds',
      component: () => <div>Worlds route</div>,
    }),
    createRoute({
      getParentRoute: () => rootRoute,
      path: '/today',
      component: () => <div>Today route</div>,
    }),
    createRoute({
      getParentRoute: () => rootRoute,
      path: '/profile',
      component: () => <div>Profile route</div>,
    }),
    createRoute({
      getParentRoute: () => rootRoute,
      path: '/settings',
      component: () => <div>Settings route</div>,
    }),
  ];

  const router = createRouter({
    routeTree: rootRoute.addChildren(routes),
    history: createMemoryHistory({ initialEntries: [initialPath] }),
  });

  await router.load();
  if (authenticated) {
    client.setQueryData(['auth', 'session'], {
      authenticated: true,
      account_ref: 'personal',
      auth_session_ref: 'session',
    });
    client.setQueryData(['auth', 'account-settings', 'personal', 'session'], {
      account_ref: 'personal',
      display_name: 'Ada',
      email: 'ada@example.com',
      picture_url: 'https://lh3.googleusercontent.com/avatar',
      preferences: {
        ui_locale: 'it',
        fixed_zone_id: null,
        hour_cycle: 'h23',
        date_style: 'long',
        revision: 0,
      },
    });
  }
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return router;
}

describe('GlobalTopbar', () => {
  it('navigates through real application destinations', async () => {
    const router = await renderTopbar();

    fireEvent.click(screen.getByRole('link', { name: 'Mondi' }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/worlds'));

    fireEvent.click(screen.getByRole('link', { name: 'Oggi' }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/today'));
  });

  it('replaces navigation with keyboard-first inline search and routes the selected result', async () => {
    const router = await renderTopbar();

    fireEvent.keyDown(document, { key: 'k', ctrlKey: true });

    expect(
      await screen.findByRole('search', { name: 'Cerca in DANTE' }),
    ).toBeTruthy();
    expect(
      screen.queryByRole('navigation', { name: 'Navigazione principale' }),
    ).toBeNull();
    expect(screen.queryByRole('dialog')).toBeNull();

    const input = screen.getByRole('combobox', { name: 'Cerca in DANTE' });
    await waitFor(() => expect(document.activeElement).toBe(input));
    fireEvent.change(input, { target: { value: 'oggi' } });
    fireEvent.keyDown(input, { key: 'Enter' });

    await waitFor(() => expect(router.state.location.pathname).toBe('/today'));
    expect(screen.queryByRole('search', { name: 'Cerca in DANTE' })).toBeNull();
    expect(
      screen.getByRole('navigation', { name: 'Navigazione principale' }),
    ).toBeTruthy();
  });

  it('supports slash search without hijacking editable controls', async () => {
    await renderTopbar();

    const editor = document.createElement('input');
    document.body.append(editor);
    editor.focus();

    fireEvent.keyDown(editor, { key: '/' });
    expect(screen.queryByRole('search', { name: 'Cerca in DANTE' })).toBeNull();

    editor.remove();
    fireEvent.keyDown(document, { key: '/' });
    expect(
      await screen.findByRole('search', { name: 'Cerca in DANTE' }),
    ).toBeTruthy();
  });

  it('restores search focus and starts each inline search session clean', async () => {
    await renderTopbar();

    const trigger = screen.getByRole('button', { name: 'Cerca in DANTE' });
    trigger.focus();
    fireEvent.click(trigger);

    const input = await screen.findByRole('combobox', {
      name: 'Cerca in DANTE',
    });
    fireEvent.change(input, { target: { value: 'mondi' } });
    expect((input as HTMLInputElement).value).toBe('mondi');

    fireEvent.keyDown(input, { key: 'Escape' });
    await waitFor(() => expect(document.activeElement).toBe(trigger));
    expect(screen.queryByRole('search', { name: 'Cerca in DANTE' })).toBeNull();

    fireEvent.click(trigger);
    const reopenedInput = await screen.findByRole('combobox', {
      name: 'Cerca in DANTE',
    });
    expect((reopenedInput as HTMLInputElement).value).toBe('');
  });

  it('keeps create truthful and exposes launcher/account shells without fake writes', async () => {
    await renderTopbar();

    expect(screen.queryByRole('button', { name: 'Review' })).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: 'Crea' }));
    expect(screen.getByRole('menu', { name: 'Crea' })).toBeTruthy();
    expect(
      screen
        .getByRole('menuitem', { name: /Evento/ })
        .getAttribute('aria-disabled'),
    ).toBe('true');

    fireEvent.click(screen.getByRole('button', { name: 'Apri launcher' }));
    expect(screen.getByRole('menu', { name: 'Launcher DANTE' })).toBeTruthy();

    expect(screen.queryByRole('button', { name: 'Notifiche' })).toBeNull();
    const accountTrigger = screen.getByRole('button', { name: 'Account' });
    expect(accountTrigger.querySelector('svg')).not.toBeNull();
    expect(accountTrigger.textContent).not.toContain('MR');

    fireEvent.click(accountTrigger);
    expect(screen.getByRole('menu', { name: 'Menu account' })).toBeTruthy();
    expect(
      screen
        .getByRole('menuitem', { name: /Esci/ })
        .getAttribute('aria-disabled'),
    ).toBe('true');
  });

  it('shows the signed-in identity in the avatar and menu even before manual editing', async () => {
    await renderTopbar('/home', true);
    const bell = screen.getByRole('button', { name: 'Notifiche' });
    expect(bell.getAttribute('aria-haspopup')).toBe('dialog');
    expect(
      bell.previousElementSibling?.contains(
        screen.getByRole('button', { name: 'Apri launcher' }),
      ),
    ).toBe(true);
    expect(
      bell.nextElementSibling?.nextElementSibling?.contains(
        screen.getByRole('button', { name: 'Account' }),
      ),
    ).toBe(true);
    const trigger = screen.getByRole('button', { name: 'Account' });
    expect(trigger.querySelector('img')?.src).toBe(
      'https://lh3.googleusercontent.com/avatar',
    );
    fireEvent.click(trigger);
    const menu = screen.getByRole('menu', { name: 'Menu account' });
    expect(menu.textContent).toContain('Ada');
    expect(menu.textContent).toContain('ada@example.com');
    const picture = menu.querySelector('img');
    if (!picture) throw new Error('Missing account photo');
    expect(picture.getAttribute('referrerpolicy')).toBe('no-referrer');
    fireEvent.error(picture);
    expect(menu.querySelector('img')).toBeNull();
    expect(menu.textContent).toContain('Ada');
  });

  it('closes a menu with Escape and restores focus to its trigger', async () => {
    await renderTopbar();

    const trigger = screen.getByRole('button', { name: 'Account' });
    fireEvent.click(trigger);
    expect(screen.getByRole('menu', { name: 'Menu account' })).toBeTruthy();

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('menu', { name: 'Menu account' })).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });
});

it.each([
  { authenticated: true, account_ref: 'second', auth_session_ref: 'session' },
  { authenticated: true, account_ref: 'personal', auth_session_ref: 'fresh' },
  { authenticated: true, account_ref: 'second', auth_session_ref: 'fresh' },
  { authenticated: false },
])(
  'retires the search text when the authenticated scope changes to %j',
  async (next) => {
    const client = new QueryClient({
      defaultOptions: { queries: { enabled: false } },
    });
    await renderTopbar('/home', true, client);
    const trigger = screen.getByRole('button', { name: 'Cerca in DANTE' });
    fireEvent.click(trigger);
    const input = screen.getByRole('combobox');
    fireEvent.change(input, { target: { value: 'Private lookup' } });
    client.setQueryData(['auth', 'session'], next);
    await waitFor(() => expect(screen.queryByRole('combobox')).toBeNull());
    fireEvent.click(screen.getByRole('button', { name: 'Cerca in DANTE' }));
    expect(screen.getByRole<HTMLInputElement>('combobox').value).toBe('');
  },
);

it.each(['replacement', 'reconnect'] as const)(
  'does not replay a pending card opening after session %s',
  async (mode) => {
    let openings = 0;
    const client = new QueryClient({
      defaultOptions: { queries: { enabled: false } },
    });
    const ref = crypto.randomUUID();
    let signal: AbortSignal | null | undefined;
    let resolve!: (response: Response) => void;
    const delayed = new Promise<Response>((done) => {
      resolve = done;
    });
    const transport: typeof fetch = (input, init) => {
      const url = input instanceof Request ? input.url : input.toString();
      if (url.endsWith('/open-move')) {
        openings++;
        if (mode === 'reconnect')
          return Promise.reject(new TypeError('offline'));
        signal = init?.signal;
        return delayed;
      }
      if (url.endsWith('/list'))
        return Promise.resolve(
          Response.json({
            items: [],
            offers: [],
            more: null,
            more_offers: null,
            more_moves: null,
            moves: [
              {
                ref,
                starts: '2027-01-14T14:00:00Z',
                ends: '2027-01-14T16:00:00Z',
                zone: 'UTC',
                opened: null,
              },
            ],
          }),
        );
      return Promise.resolve(Response.json({ unread: 0 }));
    };
    vi.stubGlobal('fetch', transport);
    await renderTopbar('/home', true, client);
    const dialog = document.querySelector('dialog')!;
    dialog.showModal = () => {
      dialog.open = true;
    };
    fireEvent.click(screen.getByRole('button', { name: 'Notifiche' }));
    const card = await screen.findByText('Spostamento confermato');
    if (mode === 'reconnect') onlineManager.setOnline(false);
    fireEvent.click(card);
    if (mode === 'reconnect') {
      await waitFor(() => expect(client.isMutating()).toBe(0));
      expect(openings).toBe(1);
      onlineManager.setOnline(true);
      await client.resumePausedMutations();
      expect(openings).toBe(1);
      return;
    }
    await waitFor(() => expect(signal?.aborted).toBe(false));
    client.setQueryData(['auth', 'session'], {
      authenticated: true,
      account_ref: 'second',
      auth_session_ref: 'session',
    });
    await waitFor(() => expect(dialog.isConnected).toBe(false));
    expect(signal?.aborted).toBe(true);
    resolve(Response.json({ unread: 17 }));
    await waitFor(() => expect(client.isMutating()).toBe(0));
    await waitFor(() =>
      expect(
        client.getQueriesData({
          queryKey: ['notifications', 'personal', 'session'],
        }),
      ).toEqual([]),
    );
    expect(screen.queryByText('Spostamento confermato')).toBeNull();
  },
);
