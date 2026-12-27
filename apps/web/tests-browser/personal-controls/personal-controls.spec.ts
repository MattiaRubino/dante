// Isolated browser component contract. Synthetic HTTP only, without an application stack.
import { writeFile } from 'node:fs/promises';
import { expect, test, type Page, type Route } from '@playwright/test';
// Preserve the synthetic accessibility tree at each review point for inspection.
async function inspectPanel(page: Page, step: string) {
  const panel = page.getByRole('dialog');
  await writeFile(
    test.info().outputPath(step + '.txt'),
    await panel.ariaSnapshot(),
  );
}

const url = '/tests-browser/personal-controls/';
const button = (page: Page, name: string) =>
  page.getByRole('button', { name, exact: true });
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

for (const mode of ['it', 'en', 'lost'] as const) {
  test('monitoring confirmation and history ' + mode, async ({ page }) => {
    const en = mode === 'en';
    const sent: unknown[] = [];
    let lists = 0;
    await page.route('**/api/v1/**', async (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path.endsWith('/badge'))
        return route.fulfill({ json: { unread: 0 } });
      if (path.endsWith('/confirm')) {
        sent.push(route.request().postDataJSON());
        if (mode === 'lost') return route.abort('failed');
        return route.fulfill({
          status: 409,
          json: {
            code: 'watch.capacity',
            status: 409,
            detail: 'private diagnostic',
          },
        });
      }
      expect(path.endsWith('/list')).toBe(true);
      const { section } = route.request().postDataJSON() as { section: string };
      if (section === 'monitoring') lists++;
      return route.fulfill({
        json: {
          items:
            section === 'history' && sent.length && mode === 'lost'
              ? [stopped]
              : [],
          offers: section === 'monitoring' && !sent.length ? [offer] : [],
          more: null,
          more_offers: null,
          more_moves: null,
          moves: [],
        },
      });
    });
    await page.goto(url + '?notifications' + (en ? '&en' : ''));
    await button(page, en ? 'Notifications' : 'Notifiche').press('Enter');
    const panel = page.getByRole('dialog');
    await expect(panel).toBeVisible();
    await button(page, en ? 'Monitoring' : 'Monitoraggi').press('Enter');
    const submit = button(
      page,
      en ? 'Confirm monitoring' : 'Conferma monitoraggio',
    );
    await expect(submit).toBeVisible();
    expect(sent).toEqual([]);
    await submit.press('Enter');
    const alert = panel.getByRole('alert');
    await expect(alert).toHaveText(
      mode === 'lost'
        ? 'Operazione non confermata. Verifica lo stato aggiornato prima di riprovare.'
        : en
          ? 'Monitoring was not activated. I can’t guarantee the requested number of checks. You won’t receive alerts for this request.'
          : 'Monitoraggio non attivato. Non posso garantire il numero di controlli richiesto. Non riceverai avvisi per questa richiesta.',
    );
    await expect(submit).toHaveCount(0);
    await expect.poll(() => lists).toBe(2);
    await button(page, en ? 'History' : 'Cronologia').press('Enter');
    await expect(
      panel.getByText(
        mode === 'lost'
          ? 'Interrotto'
          : en
            ? 'No past checks.'
            : 'Nessun monitoraggio concluso.',
      ),
    ).toBeVisible();
    await expect(alert).toHaveCount(0);
    if (mode === 'lost') {
      await expect(panel.getByText('45 minuti consecutivi')).toHaveCount(1);
      await expect(button(page, 'Interrompi')).toHaveCount(0);
    }
    await inspectPanel(page, 'history');
    expect(sent).toEqual([command]);
  });
}
const cursor = 'a'.repeat(64);
const entries = Array.from({ length: 26 }, (_, index) => ({
  name: 'Attività ' + String(index + 1),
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
  revision: crypto.randomUUID(),
  generation: 26,
  paused: false,
  zone: 'Europe/Rome',
  week_end: '2090-03-12T23:00:00Z',
  more: cursor,
  entries: entries.slice(0, 25),
};

const second = { ...first, more: null, entries: entries.slice(25) };
const empty = { ...first, more: null, entries: [] };
const office = (minute: number | null, source = 'Privata Alfa') => ({
  ...empty,
  revision: crypto.randomUUID(),
  declarations: {
    purchases: false,
    blocked: false,
    restrictions: [],
    periods_blocked: false,
    periods_rejected: false,
    habits_blocked: false,
    rejected: false,
    common_minute: null,
    items:
      minute === null
        ? []
        : [
            {
              minute,
              habit: 'lunch',
              condition: 'office',
              recorded: '2026-12-22T11:00:00Z',
              source,
              corrected: false,
            },
          ],
  },
});
type Body = { cursor: string | null; search?: string; action?: string };
async function profile(
  page: Page,
  respond: (body: Body, route: Route) => Promise<void>,
  delay = false,
) {
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/health/permission') && delay) return route.fallback();
    if (path.endsWith('/health/permission'))
      return route.fulfill({
        json: {
          revision: null,
          granted: false,
          paused: false,
          changed_at: null,
        },
      });
    if (path.endsWith('/settings'))
      return route.fulfill({
        headers: {
          'cache-control': 'no-store',
          'x-request-id': crypto.randomUUID(),
        },
        json: await page.evaluate(
          () => Reflect.get(window, 'fixtureSettings') as unknown,
        ),
      });
    if (!path.includes('/memory/')) return route.fulfill({ status: 503 });
    return respond(route.request().postDataJSON() as Body, route);
  });
  await page.goto(url);
  await expect(
    page.getByRole('searchbox', { name: 'Cerca', exact: true }),
  ).toBeVisible();
}
const more = (page: Page) => button(page, 'Mostra altre attività');
const sync = (page: Page) =>
  page.evaluate(() => {
    window.dispatchEvent(new Event('dante:memory-changed'));
  });

for (const stable of [true, false]) {
  test(
    'personal fields across pages, stable revision ' + String(stable),
    async ({ page }) => {
      const requests: Body[] = [];
      await profile(page, (body, route) => {
        requests.push(body);
        return route.fulfill({
          json: body.cursor
            ? stable
              ? second
              : { ...second, revision: crypto.randomUUID(), generation: 27 }
            : first,
        });
      });
      await expect(page.getByRole('region')).toHaveCount(25);
      await more(page).press('Enter');
      if (stable) {
        await expect(page.getByRole('region')).toHaveCount(26);
        await expect(page.getByText(/Indicata in chat/)).toHaveCount(104);
        await expect(
          page.getByRole('region', { name: 'Attività 26' }),
        ).toBeInViewport();
      } else {
        await expect(page.getByRole('alert')).toBeVisible();
        await expect(page.getByRole('region')).toHaveCount(0);
      }
      await inspectPanel(page, 'inventory');
      await expect(more(page)).toHaveCount(0);
      expect(requests).toEqual([
        { scope: 'personal', cursor: null },
        { scope: 'personal', cursor },
      ]);
    },
  );
}

test('a private source title cannot change the accessible search result', async ({
  page,
}) => {
  const views: string[] = [];
  for (const title of ['Segreto', 'Diverso']) {
    await profile(page, (body, route) =>
      route.fulfill({ json: office(720, title) }),
    );
    const search = page.getByRole('searchbox', { name: 'Cerca', exact: true });
    await expect(page.getByText(new RegExp(title))).toBeVisible();
    await search.fill('Segreto');
    await expect(page.getByText('Nessun risultato')).toBeVisible();
    await expect(search).toBeFocused();
    const view = await page.getByRole('dialog').ariaSnapshot();
    expect(view).not.toMatch(/12:00|Diverso|Privata|Indicata in chat/);
    await inspectPanel(page, 'search');
    views.push(view);
    await page.unroute('**/api/v1/**');
  }
  expect(views[0]).toBe(views[1]);
});

for (const signal of [true, false]) {
  test(
    'stale office editor before and after withdrawal, Home signal ' +
      String(signal),
    async ({ page }) => {
      let current = office(720);
      const commands: Body[] = [];
      await profile(page, (body, route) => {
        if (body.action) {
          commands.push(body);
          return route.fulfill({ status: 409, json: {} });
        }
        return route.fulfill({ json: current });
      });
      await button(page, 'Correggi orario').press('Enter');
      await page.locator('input[type=time]').fill('13:15');
      current = office(840);
      if (signal) await sync(page);
      else await button(page, 'Salva').press('Enter');
      const alert = page.getByRole('alert');
      await expect(alert).toContainText('La tua modifica: 13:15');
      await expect(alert).toContainText('Ora salvato: 14:00');
      await expect(button(page, 'Salva')).toHaveCount(0);
      await inspectPanel(page, 'conflict');
      current = office(null);
      await sync(page);
      await expect(alert).not.toContainText(/13:15|14:00/);
      await expect(button(page, 'Ricarica memoria')).toBeEnabled();
      await inspectPanel(page, 'withdrawn');
      await button(page, 'Ricarica memoria').press('Enter');
      await expect(
        page.getByRole('searchbox', { name: 'Cerca', exact: true }),
      ).toBeVisible();
      await expect(button(page, 'Correggi orario')).toHaveCount(0);
      expect(commands).toHaveLength(signal ? 0 : 1);
    },
  );
}

for (const pending of ['search', 'edit', 'permissions', 'page']) {
  test(
    'delayed ' + pending + ' cannot reach a second account',
    async ({ page }) => {
      const next = {
        ...empty,
        entries: [
          {
            name: 'Corso B',
            target: crypto.randomUUID(),
            fields: [],
            retired: false,
            exclusions: [],
          },
        ],
      };
      let switched = false;
      let release!: () => void;
      const hold = new Promise<void>((resolve) => {
        release = resolve;
      });
      // Simulate a non-cooperative transport. Even the old promise fulfills after the switch.
      await page.addInitScript(() => {
        const send = window.fetch.bind(window);
        window.fetch = (input, init) =>
          (input instanceof Request ? input.url : input.toString()).includes(
            '/memory/',
          )
            ? send(input, { ...init, signal: null })
            : send(input, init);
      });
      let waiting = false;
      const block = async (route: Route, json: unknown) => {
        waiting = true;
        await hold;
        await route.fulfill({ json });
      };
      if (pending === 'permissions')
        await page.route('**/api/v1/memory/health/permission', (route) =>
          switched
            ? route.fulfill({
                json: {
                  revision: null,
                  granted: false,
                  paused: false,
                  changed_at: null,
                },
              })
            : block(route, {
                revision: crypto.randomUUID(),
                granted: true,
                paused: false,
                changed_at: '2026-12-24T11:00:00Z',
              }),
        );
      let reads = 0;
      await profile(
        page,
        (body, route) => {
          if (switched) return route.fulfill({ json: next });
          if (++reads === 1)
            return route.fulfill({
              json: pending === 'page' ? first : office(720),
            });
          return block(route, body.cursor ? second : office(840));
        },
        pending === 'permissions',
      );
      if (pending === 'search')
        await page
          .getByRole('searchbox', { name: 'Cerca', exact: true })
          .fill('Privata');
      if (pending === 'page') await more(page).press('Enter');
      if (pending === 'edit') {
        await button(page, 'Correggi orario').press('Enter');
        await page.locator('input[type=time]').fill('13:15');
        await sync(page);
      }
      await expect.poll(() => waiting).toBe(true);
      switched = true;
      await page.evaluate(() => {
        window.dispatchEvent(new Event('fixture:account'));
      });
      await expect(page.getByText('Corso B')).toBeVisible();
      const late = page.waitForResponse((r) =>
        r
          .url()
          .endsWith(
            pending === 'permissions'
              ? '/memory/health/permission'
              : '/memory/list',
          ),
      );
      release();
      await (await late).finished();
      await page.evaluate(
        () =>
          new Promise<void>((done) =>
            requestAnimationFrame(() => requestAnimationFrame(() => done())),
          ),
      );
      await expect(
        page.getByRole('searchbox', { name: 'Cerca', exact: true }),
      ).toHaveValue('');
      await inspectPanel(page, 'switched');
      const tree = await page.getByRole('dialog').ariaSnapshot();
      expect(tree).toContain('Corso B');
      expect(tree).not.toMatch(
        /Privata|13:15|12:00|14:00|Attività [0-9]|Revoca consenso|Modifiche salvate/,
      );
    },
  );
}

test('keyboard cancellation, confirmed withdrawal and next page at narrow width', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  const commands: Body[] = [];
  const before = office(720);
  const after = { ...first, revision: crypto.randomUUID() };
  await profile(page, (body, route) => {
    if (body.action) {
      commands.push(body);
      return route.fulfill({
        json: {
          applied: after.revision,
          current: after.revision,
          replay: false,
        },
      });
    }
    return route.fulfill({
      json: !commands.length
        ? before
        : body.cursor
          ? { ...second, revision: after.revision }
          : after,
    });
  });
  const remove = button(page, 'Rimuovi dichiarazione');
  const cancel = button(page, 'Annulla');
  const confirm = button(page, 'Conferma eliminazione');
  const search = page.getByRole('searchbox', { name: 'Cerca', exact: true });
  await search.focus();
  for (
    let i = 0;
    i < 15 && !(await remove.evaluate((b) => b === document.activeElement));
    i++
  )
    await page.keyboard.press('Tab');
  await expect(remove).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(
    page.getByRole('form', { name: 'Rimuovi dichiarazione' }),
  ).toBeVisible();
  await expect(cancel).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  await expect(confirm).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(cancel).toBeFocused();
  await inspectPanel(page, 'cancel');
  await page.keyboard.press('Escape');
  await expect(remove).toBeFocused();
  expect(commands).toHaveLength(0);
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  await expect(confirm).toBeFocused();
  await expect(confirm).toBeInViewport();
  await page.keyboard.press('Enter');
  await expect(
    page.getByRole('status').filter({ hasText: 'Modifiche salvate' }),
  ).toBeVisible();
  await expect(search).toBeFocused();
  await inspectPanel(page, 'saved');
  await expect(remove).toHaveCount(0);
  await more(page).press('Enter');
  await expect(
    page.getByRole('region', { name: 'Attività 26' }),
  ).toBeInViewport();
  await expect(
    page.getByRole('heading', { name: 'Attività 26' }),
  ).toBeFocused();
  await expect(page.getByRole('alert')).toHaveCount(0);
  await inspectPanel(page, 'appended');
  expect(commands).toEqual([
    expect.objectContaining({
      action: 'DECLARATION',
      expected: before.revision,
      confirm_erasure: true,
      control: { operation: 'REMOVE', situation: 'office' },
    }),
  ]);
});

test('profile windows keep a stale edit separate from a concurrent save', async ({
  page,
  browser,
}) => {
  const other = await browser.newPage({
    viewport: { width: 360, height: 740 },
  });
  const account = crypto.randomUUID();
  const initial = office(720);
  let current = initial;
  const writes: Body[] = [];
  try {
    for (const win of [page, other]) {
      await win.addInitScript((id) => {
        Reflect.set(window, 'profileFixtureAccount', id);
      }, account);
      await profile(win, (body, route) => {
        if (!body.action) return route.fulfill({ json: current });
        writes.push(body);
        if ((body as { expected?: string }).expected !== current.revision)
          return route.fulfill({ status: 409, json: {} });
        current = office(840);
        return route.fulfill({
          json: {
            applied: current.revision,
            current: current.revision,
            replay: false,
          },
        });
      });
      await button(win, 'Correggi orario').press('Enter');
      await win
        .locator('input[type=time]')
        .fill(win === page ? '13:15' : '14:00');
    }
    await button(other, 'Salva').press('Enter');
    await expect(
      other.getByRole('status').filter({ hasText: 'Modifiche salvate' }),
    ).toBeVisible();
    await button(page, 'Salva').press('Enter');
    await expect(page.getByRole('alert')).toContainText(
      'La tua modifica: 13:15',
    );
    await expect(page.getByRole('alert')).toContainText('Ora salvato: 14:00');
    await expect(button(page, 'Ricarica memoria')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(button(page, 'Correggi orario')).toBeEnabled();
    expect(writes).toEqual([
      expect.objectContaining({ expected: initial.revision }),
      expect.objectContaining({ expected: initial.revision }),
    ]);
    await inspectPanel(page, 'concurrent-save');
  } finally {
    await other.close();
  }
});

test('profile discards an interrupted page and recovers from the first cursor', async ({
  page,
}) => {
  let failed = false;
  const reads: Body[] = [];
  await profile(page, (body, route) => {
    reads.push(body);
    if (body.cursor) {
      failed = true;
      return route.abort('failed');
    }
    return route.fulfill({ json: failed ? office(812) : first });
  });
  await more(page).press('Enter');
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.getByRole('region')).toHaveCount(0);
  await expect(button(page, 'Ricarica memoria')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(button(page, 'Correggi orario')).toBeEnabled();
  expect(reads.map((b) => b.cursor)).toEqual([null, cursor, null]);
  expect(reads.some((b) => b.action)).toBe(false);
  await inspectPanel(page, 'recovery');
});

test('a late initial response cannot overwrite a refreshed profile', async ({
  page,
}) => {
  await page.addInitScript(() => {
    const send = window.fetch.bind(window);
    window.fetch = (input, init) =>
      (input instanceof Request ? input.url : input.toString()).endsWith(
        '/memory/list',
      )
        ? send(input, { ...init, signal: null })
        : send(input, init);
  });
  let release!: () => void;
  let calls = 0;
  const gate = new Promise<void>((done) => {
    release = done;
  });
  await profile(page, async (body, route) => {
    expect(body.action).toBeUndefined();
    if (++calls === 1) {
      await gate;
      return route.fulfill({ json: office(720, 'Earlier') });
    }
    return route.fulfill({ json: office(840, 'Current') });
  });
  await expect.poll(() => calls).toBe(1);
  const search = page.getByRole('searchbox', { name: 'Cerca', exact: true });
  await search.focus();
  await sync(page);
  await expect(page.getByText(/Current/)).toBeVisible();
  const late = page.waitForResponse((r) => r.url().endsWith('/memory/list'));
  release();
  await (await late).finished();
  await page.evaluate(
    () =>
      new Promise<void>((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
      ),
  );
  await expect(search).toBeFocused();
  await expect(page.getByText(/Current/)).toBeVisible();
  await expect(page.getByText(/Earlier/)).toHaveCount(0);
  expect(calls).toBe(2);
  await inspectPanel(page, 'fresh');
});

test('a reconnect rereads the authorized profile and does not move search focus', async ({
  page,
}) => {
  let current = office(720, 'Initial source');
  const calls: Body[] = [];
  await profile(page, (body, route) => {
    calls.push(body);
    return route.fulfill({ json: current });
  });
  const search = page.getByRole('searchbox', { name: 'Cerca', exact: true });
  await expect(page.getByText(/Initial source/)).toBeVisible();
  await search.focus();
  await page.evaluate(() => {
    window.dispatchEvent(new Event('offline'));
  });
  current = office(null);
  await page.evaluate(() => {
    window.dispatchEvent(new Event('online'));
  });
  await expect(page.getByText(/Initial source/)).toHaveCount(0);
  await expect(search).toBeFocused();
  expect(calls).toEqual([
    { scope: 'personal', cursor: null },
    { scope: 'personal', cursor: null },
  ]);
  await inspectPanel(page, 'reconnected');
});

test('a lost edit response recovers the committed request without another write', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  let current = office(720);
  const writes: Body[] = [];
  const checks: Body[] = [];
  let refreshed = false;
  let release!: () => void;
  const pending = new Promise<void>((resolve) => {
    release = resolve;
  });
  await profile(page, async (body, route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/change/receipt')) {
      checks.push(body);
      await pending;
      return route.fulfill({
        json: {
          applied: current.revision,
          current: current.revision,
          replay: true,
        },
      });
    }
    if (path.endsWith('/change')) {
      writes.push(body);
      current = office(810);
      return route.abort('failed');
    }
    if (checks.length) refreshed = true;
    return route.fulfill({ json: current });
  });
  await button(page, 'Correggi orario').press('Enter');
  await page.locator('input[type=time]').fill('13:30');
  await button(page, 'Salva').press('Enter');
  try {
    await expect(
      page
        .getByRole('status')
        .filter({ hasText: 'Sto verificando se la modifica è stata salvata' }),
    ).toBeVisible();
    await expect(button(page, 'Salva')).toHaveCount(0);
  } finally {
    release();
  }
  await expect(
    page.getByRole('status').filter({ hasText: 'Modifiche salvate' }),
  ).toBeVisible();
  expect(writes).toHaveLength(1);
  expect(checks).toEqual(writes);
  expect(refreshed).toBe(true);
  await button(page, 'Correggi orario').press('Enter');
  await expect(page.locator('input[type=time]')).toHaveValue('13:30');
});
