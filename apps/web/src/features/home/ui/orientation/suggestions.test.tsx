import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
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
