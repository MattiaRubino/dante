import { NotificationQuery, StopWatch } from '@dante/api-client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

import { i18n } from '../../bootstrap/i18n';
import { NotificationCenter } from './notifications';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const span = { start: '2027-01-14T14:00:00Z', end: '2027-01-14T17:00:00Z' };
const deadline = '2027-01-14T13:00:00Z';
const zone = 'Europe/Rome';
const command = {
  id: crypto.randomUUID(),
  request: crypto.randomUUID(),
  clause: crypto.randomUUID(),
};
const offer = {
  ...command,
  terms: { cadence: 15, deadline, minutes: 45, span: { ...span, zone } },
};
const stopped = {
  ref: crypto.randomUUID(),
  state: 'STOPPED',
  revision: 2,
  span,
  zone,
  deadline,
  seconds: 2700,
  cadence: 900,
  card: null,
  failure: null,
  following: null,
  last_valid: '2027-01-14T11:00:00Z',
  missed: 0,
  unknown: 0,
  impaired: false,
};

async function submit(
  response: () => Promise<Response>,
  language: 'it' | 'en' = 'it',
  revised = false,
) {
  await i18n.changeLanguage(language);
  const sent: unknown[] = [];
  const stops: unknown[] = [];
  const calls: string[] = [];
  const transport: typeof fetch = async (input, init) => {
    const url = input instanceof Request ? input.url : input.toString();
    if (url.endsWith('/badge')) return Response.json({ unread: 0 });
    if (typeof init?.body !== 'string') throw new Error('Missing request body');
    const payload: unknown = JSON.parse(init.body);
    if (url.endsWith('/confirm')) {
      sent.push(payload);
      return await response();
    }
    if (url.endsWith('/stop')) {
      stops.push(payload);
      return Response.json({
        watch: stopped.ref,
        revision: 3,
        original: 'STOPPED',
        current: 'STOPPED',
      });
    }
    if (!url.endsWith('/list')) throw new Error('Unexpected request');
    const body = NotificationQuery.parse(payload);
    calls.push(body.section);
    return Response.json({
      items:
        body.section === 'history' && sent.length && !revised
          ? [stopped]
          : body.section === 'monitoring' &&
              sent.length &&
              revised &&
              !stops.length
            ? [
                {
                  ...stopped,
                  state: 'ACTIVE',
                  deadline: '2027-01-14T12:00:00Z',
                },
              ]
            : [],
      offers: body.section === 'monitoring' && sent.length === 0 ? [offer] : [],
      more: null,
      more_offers: null,
      more_moves: null,
      moves: [],
    });
  };
  vi.stubGlobal('fetch', transport);
  const session = {
    authenticated: true as const,
    account_ref: crypto.randomUUID(),
    auth_session_ref: crypto.randomUUID(),
    recent_auth_at: '2027-01-14T10:00:00Z',
    expires_at: '2027-01-15T10:00:00Z',
    csrf_token: 'test-session',
  };
  render(
    <QueryClientProvider client={new QueryClient()}>
      <NotificationCenter session={session} onOpen={() => {}} />
    </QueryClientProvider>,
  );
  const dialog = document.querySelector('dialog')!;
  dialog.showModal = () => {
    dialog.open = true;
  };
  const en = language === 'en';
  fireEvent.click(
    screen.getByRole('button', { name: en ? 'Notifications' : 'Notifiche' }),
  );
  const panel = within(dialog);
  fireEvent.click(
    panel.getByRole('button', { name: en ? 'Monitoring' : 'Monitoraggi' }),
  );
  const label = en ? 'Confirm monitoring' : 'Conferma monitoraggio';
  const button = await panel.findByRole<HTMLButtonElement>('button', {
    name: label,
  });
  expect(sent).toEqual([]);
  fireEvent.click(button);
  return { panel, sent, stops, calls, button, label };
}

async function confirm(
  response: () => Promise<Response>,
  language: 'it' | 'en' = 'it',
) {
  const { panel, sent, calls, label } = await submit(response, language);
  const message = await panel.findByRole('alert');
  expect(sent).toEqual([command]);
  expect(calls.filter((s) => s === 'monitoring')).toHaveLength(2);
  expect(panel.queryByRole('button', { name: label })).toBeNull();
  return { panel, sent, message };
}

it('keeps lost confirmation uncertain and retrieves the stopped mandate without a second command', async () => {
  const { panel, sent, message } = await confirm(() => {
    return Promise.reject(new TypeError('connection lost after commit'));
  });
  expect(message.textContent).toBe(
    'Operazione non confermata. Verifica lo stato aggiornato prima di riprovare.',
  );
  expect(panel.queryByText('Attivo')).toBeNull();
  fireEvent.click(panel.getByRole('button', { name: 'Cronologia' }));
  await panel.findByText('Interrotto');
  expect(panel.queryByRole('alert')).toBeNull();
  expect(panel.queryByRole('button', { name: 'Interrompi' })).toBeNull();
  expect(panel.getAllByText('45 minuti consecutivi')).toHaveLength(1);
  expect(sent).toEqual([command]);
});

it('rereads a corrected deadline before using a delayed confirmation and stops only the newer revision', async () => {
  let release!: (response: Response) => void;
  const delayed = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const { panel, sent, stops, calls, button } = await submit(
    () => delayed,
    'it',
    true,
  );
  await waitFor(() => expect(sent).toEqual([command]));
  await waitFor(() => expect(button.disabled).toBe(true));
  expect(panel.queryByText('Attivo')).toBeNull();
  release(
    Response.json({
      watch: stopped.ref,
      revision: 1,
      original: 'ACCEPTED',
      current: 'ACTIVE',
    }),
  );
  await panel.findByText('Attivo');
  const stop = panel.getByRole<HTMLButtonElement>('button', {
    name: 'Interrompi',
  });
  await waitFor(() => expect(stop.disabled).toBe(false));
  expect(calls.filter((s) => s === 'monitoring')).toHaveLength(2);
  expect(panel.getByText(/Prima di/).textContent).toContain('13:00');
  expect(panel.queryByText(/Prima di.*14:00/)).toBeNull();
  expect(stops).toEqual([]);
  fireEvent.click(stop);
  await panel.findByText('Nessun monitoraggio da confermare o in corso.');
  expect(stops).toHaveLength(1);
  const target = StopWatch.parse(stops[0]);
  expect(target.ref).toBe(stopped.ref);
  expect(target.revision).toBe(2);
  expect(target.request).not.toBe(command.request);
  expect(sent).toEqual([command]);
});
