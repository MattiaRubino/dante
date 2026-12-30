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

function openPanel(transport: typeof fetch, language: 'it' | 'en') {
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
  return within(dialog);
}

async function submit(
  response: () => Promise<Response>,
  language: 'it' | 'en' = 'it',
  state: 'empty' | 'stopped' | 'revised' = 'empty',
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
    if (url.endsWith('/revise')) {
      return Response.json(
        { code: 'watch.capacity', status: 409 },
        { status: 409 },
      );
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
        body.section === 'history' && sent.length && state === 'stopped'
          ? [stopped]
          : body.section === 'monitoring' &&
              sent.length &&
              state === 'revised' &&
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
  const en = language === 'en';
  const panel = openPanel(transport, language);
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
  state: 'empty' | 'stopped' = 'empty',
) {
  const { panel, sent, calls, label } = await submit(response, language, state);
  const message = await panel.findByRole('alert');
  expect(sent).toEqual([command]);
  expect(calls.filter((s) => s === 'monitoring')).toHaveLength(2);
  expect(panel.queryByRole('button', { name: label })).toBeNull();
  return { panel, sent, message };
}

it('keeps lost confirmation uncertain and retrieves the stopped mandate without a second command', async () => {
  const { panel, sent, message } = await confirm(
    () => {
      return Promise.reject(new TypeError('connection lost after commit'));
    },
    'it',
    'stopped',
  );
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
    'revised',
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

it.each([
  [
    'it',
    'Monitoraggio non attivato. Non posso garantire il numero di controlli richiesto. Non riceverai avvisi per questa richiesta.',
  ],
  [
    'en',
    'Monitoring was not activated. I can’t guarantee the requested number of checks. You won’t receive alerts for this request.',
  ],
] as const)(
  'reports a definitive capacity refusal only after explicit confirmation (%s)',
  async (language, text) => {
    const { panel, sent, message } = await confirm(
      () =>
        Promise.resolve(
          Response.json(
            {
              code: 'watch.capacity',
              status: 409,
              detail: 'private diagnostic',
            },
            { status: 409 },
          ),
        ),
      language,
    );
    expect(message.textContent).toBe(text);
    expect(panel.queryByText(/private diagnostic/)).toBeNull();
    fireEvent.click(
      panel.getByRole('button', {
        name: language === 'it' ? 'Cronologia' : 'History',
      }),
    );
    await panel.findByText(
      language === 'it' ? 'Nessun monitoraggio concluso.' : 'No past checks.',
    );
    expect(sent).toEqual([command]);
  },
);

it.each([
  [503, 'watch.capacity'],
  [409, 'watch.revision_conflict'],
  [409, 'capacity'],
] as const)(
  'leaves other failures unresolved (%s, %s)',
  async (status, code) => {
    const { message } = await confirm(() =>
      Promise.resolve(Response.json({ code, status }, { status })),
    );
    expect(message.textContent).toBe(
      'Operazione non confermata. Verifica lo stato aggiornato prima di riprovare.',
    );
  },
);

it('does not describe an existing watch as inactive if an extension exceeds capacity', async () => {
  const { panel, sent } = await submit(
    () =>
      Promise.resolve(
        Response.json({
          watch: stopped.ref,
          revision: 1,
          original: 'ACCEPTED',
          current: 'ACTIVE',
        }),
      ),
    'it',
    'revised',
  );
  await panel.findByText('Attivo');
  const revise = panel.getByRole<HTMLButtonElement>('button', {
    name: 'Modifica termine',
  });
  await waitFor(() => expect(revise.disabled).toBe(false));
  fireEvent.change(panel.getByLabelText(/Nuovo termine/), {
    target: { value: '2027-01-14T14:00' },
  });
  fireEvent.click(revise);
  const alert = await panel.findByRole('alert');
  expect(alert.textContent).toBe(
    'Operazione non confermata. Verifica lo stato aggiornato prima di riprovare.',
  );
  expect(panel.getByText('Attivo')).toBeTruthy();
  expect(sent).toEqual([command]);
});

it.each(['it', 'en'] as const)(
  'renders and opens the retained move using the panel alone (%s)',
  async (language) => {
    await i18n.changeLanguage(language);
    const ref = crypto.randomUUID();
    const opens: unknown[] = [];
    const unexpected: string[] = [];
    const panel = openPanel((input, init) => {
      const url = input instanceof Request ? input.url : input.toString();
      if (url.endsWith('/badge'))
        return Promise.resolve(Response.json({ unread: opens.length ? 0 : 1 }));
      if (typeof init?.body === 'string') {
        const payload: unknown = JSON.parse(init.body);
        if (url.endsWith('/open-move')) {
          opens.push(payload);
          return Promise.resolve(Response.json({ unread: 0 }));
        }
        if (
          url.endsWith('/list') &&
          NotificationQuery.parse(payload).section === 'notifications'
        ) {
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
                  starts: span.start,
                  ends: span.end,
                  zone,
                  opened: opens.length ? deadline : null,
                },
              ],
            }),
          );
        }
      }
      unexpected.push(url);
      throw new Error('Unexpected request');
    }, language);
    const title =
      language === 'it' ? 'Spostamento confermato' : 'Move confirmed';
    const unread = language === 'it' ? 'Da leggere' : 'Unread';
    const article = within(await panel.findByRole('article'));
    const card = article.getByRole('button');
    expect(within(card).getByText(title)).toBeTruthy();
    expect(within(card).getByText(unread)).toBeTruthy();
    expect(opens).toEqual([]);
    expect(panel.queryByText(/Europe\/Rome/)).toBeNull();
    fireEvent.click(card);
    const dateTime = new Intl.DateTimeFormat(language, {
      timeZone: zone,
      dateStyle: 'medium',
      timeStyle: 'short',
    });
    const text =
      dateTime.format(new Date(span.start)) +
      ' – ' +
      dateTime.format(new Date(span.end)) +
      ' · ' +
      zone;
    expect(await panel.findByText(text.replace(/\s/g, ' '))).toBeTruthy();
    await waitFor(() => expect(panel.queryByText(unread)).toBeNull());
    const opened = panel.getByRole('button', { name: title });
    fireEvent.click(opened);
    fireEvent.click(opened);
    expect(opens).toEqual([{ ref }]);
    expect(unexpected).toEqual([]);
  },
);
