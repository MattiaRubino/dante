import {
  onlineManager,
  QueryClient,
  QueryClientProvider,
} from '@tanstack/react-query';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { i18n } from '../../../../bootstrap/i18n';
import { changeInterval } from '../../../../platform/api/web-suggestions-remote';
import { Suggestions } from './suggestions';

const session = {
  account_ref: crypto.randomUUID(),
  auth_session_ref: crypto.randomUUID(),
  csrf_token: 'synthetic',
};
const cards = ['Concerto', 'Fotografia'].map((title) => ({
  ref: crypto.randomUUID(),
  version: crypto.randomUUID(),
  title,
  detail: 'Idea',
  origin: 'discovery',
  zone: 'Europe/Rome',
  deadline: '2099-01-01T10:00:00Z',
  windows: [],
}));
const dialogPrototype = HTMLDialogElement.prototype;
const nativeDialog = Object.getOwnPropertyDescriptors(dialogPrototype);
let reduced = false;
let visible = cards;
beforeEach(async () => {
  await i18n.changeLanguage('it');
  reduced = false;
  visible = cards;
  vi.stubGlobal('matchMedia', () => ({
    matches: reduced,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  vi.stubGlobal(
    'fetch',
    vi.fn((input: string) =>
      Promise.resolve(
        Response.json({
          available: ['discovery'],
          origins: ['discovery'],
          version: null,
          policy_ref: null,
          cards: input.includes('interests') ? visible : [],
        }),
      ),
    ),
  );
  vi.useFakeTimers();
});
afterEach(() => {
  cleanup();
  onlineManager.setOnline(true);
  for (const key of ['showModal', 'close'] as const) {
    if (nativeDialog[key])
      Object.defineProperty(dialogPrototype, key, nativeDialog[key]);
    else Reflect.deleteProperty(dialogPrototype, key);
  }
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.removeItem('dante.suggestion-interval.' + session.account_ref);
});
async function advance(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
  await act(async () => {
    await vi.advanceTimersByTimeAsync(5);
  });
}
async function mount() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Suggestions session={session} />
    </QueryClientProvider>,
  );
  await advance(10);
  expect(screen.getByText('Concerto')).toBeTruthy();
}
it('rotates after ten seconds, pauses while reading and rechecks the next card', async () => {
  await mount();
  await advance(9500);
  expect(screen.getByText('Concerto')).toBeTruthy();
  await advance(500);
  expect(screen.getByText('Fotografia')).toBeTruthy();
  fireEvent.mouseEnter(screen.getByText('Fotografia'));
  await advance(21000);
  expect(screen.getByText('Fotografia')).toBeTruthy();
  visible = cards.slice(1);
  fireEvent.mouseLeave(screen.getByText('Fotografia'));
  await advance(10100);
  expect(screen.queryByLabelText('Suggerimento successivo')).toBeNull();
  expect(screen.getByText('Fotografia')).toBeTruthy();
});
it('keeps manual navigation with reduced motion or disabled rotation', async () => {
  reduced = true;
  await mount();
  await advance(10100);
  expect(screen.getByText('Concerto')).toBeTruthy();
  fireEvent.click(screen.getByLabelText('Suggerimento successivo'));
  await advance(10);
  expect(screen.getByText('Fotografia')).toBeTruthy();
  reduced = false;
  act(() => changeInterval(session.account_ref, 0));
  await advance(15000);
  expect(screen.getByText('Fotografia')).toBeTruthy();
});

it.each(['account_ref', 'auth_session_ref', 'reconnect'] as const)(
  'prevents stale suggestion commands on %s',
  async (field) => {
    Object.defineProperties(dialogPrototype, {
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
    const client = new QueryClient();
    const invalidate = vi.spyOn(client, 'invalidateQueries');
    const page = (current: typeof session) => (
      <QueryClientProvider client={client}>
        <Suggestions session={current} />
      </QueryClientProvider>
    );
    const mounted = render(page(session));
    await advance(10);
    fireEvent.click(screen.getByText('Concerto'));
    await advance(10);
    const dialog = screen.getByRole('dialog', {
      name: 'Concerto',
      hidden: true,
    });
    let release!: (response: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      release = resolve;
    });
    const fetcher = vi.mocked(fetch);
    if (field === 'reconnect') {
      onlineManager.setOnline(false);
      fetcher.mockRejectedValueOnce(new TypeError('offline'));
    } else fetcher.mockReturnValueOnce(pending);
    const discard = Array.from(dialog.querySelectorAll('button')).find(
      (b) => b.textContent === 'Scarta',
    );
    if (!discard) throw new Error('Missing discard action');
    fireEvent.click(discard);
    await advance(1);
    const sent = fetcher.mock.calls.find(
      ([url]) =>
        typeof url === 'string' && url.includes('/suggestions/respond'),
    )?.[1];
    expect(sent?.cache).toBe('no-store');
    expect(sent?.signal?.aborted).toBe(false);
    if (field === 'reconnect') {
      expect(client.isMutating()).toBe(0);
      onlineManager.setOnline(true);
      await client.resumePausedMutations();
      await advance(10);
      expect(
        fetcher.mock.calls.filter(
          ([url]) =>
            typeof url === 'string' && url.includes('/suggestions/respond'),
        ),
      ).toHaveLength(1);
      return;
    }
    visible = cards.slice(1);
    mounted.rerender(page({ ...session, [field]: crypto.randomUUID() }));
    expect(sent?.signal?.aborted).toBe(true);
    expect(screen.queryByText('Concerto')).toBeNull();
    release(new Response(null, { status: 204 }));
    await advance(10);
    expect(invalidate).not.toHaveBeenCalled();
    expect(screen.queryByText('Concerto')).toBeNull();
    expect(screen.getByText('Fotografia')).toBeTruthy();
  },
);

it('resumes rotation after a refreshed page retires the open revision', async () => {
  Object.defineProperties(dialogPrototype, {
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
  const first = cards[0]!;
  visible = [
    { ...first, deadline: new Date(Date.now() + 2000).toISOString() },
    cards[1]!,
  ];
  await mount();
  fireEvent.click(screen.getByText('Concerto'));
  await advance(20);
  expect(screen.getByRole('dialog', { hidden: true })).toBeTruthy();
  visible = [{ ...first, version: crypto.randomUUID() }, cards[1]!];
  await advance(2100);
  expect(screen.queryByRole('dialog', { hidden: true })).toBeNull();
  await advance(10100);
  expect(screen.getByText('Fotografia')).toBeTruthy();
});

it('does not advance an old timer after reading starts during a slow refresh', async () => {
  await mount();
  let resolve!: (value: Response) => void;
  vi.mocked(fetch).mockReturnValueOnce(
    new Promise<Response>((done) => {
      resolve = done;
    }),
  );
  await advance(10000);
  const title = screen.getByText('Concerto');
  fireEvent.mouseEnter(title);
  resolve(
    Response.json({
      available: ['discovery'],
      origins: ['discovery'],
      version: null,
      policy_ref: null,
      cards,
    }),
  );
  await advance(20);
  expect(screen.getByText('Concerto')).toBeTruthy();
  fireEvent.mouseLeave(title);
  await advance(10100);
  expect(screen.getByText('Fotografia')).toBeTruthy();
});
