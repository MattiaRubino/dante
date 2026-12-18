/** Authenticated Home regressions. Delay delivery of real replies only in
 * the ordering cases. Keep these probes outside the six timed journeys. */
import { expect, test, type Page, type Request } from '@playwright/test';
import {
  activity,
  button,
  linked,
  metricStatus,
} from './temporal-objective-support';
import {
  authorRecording,
  clickLive,
  closeInspector,
  currentPlan,
  definitions,
  expectQueue,
  isolatedTemporalAccount,
  liveButtons,
  runtimeRows,
  saveActivityEdit,
} from './temporal-session-recording-support';
import { seedExistingArea } from './temporal-stateful-journey-support';
import {
  create,
  dateAfter,
  openHome,
  openInspector,
  scenarioDate,
  serverRead,
  uniqueTitle,
} from './temporal-user-journey-support';

test.use({ actionTimeout: 15_000, navigationTimeout: 15_000 });

// Keep errors from intermediate documents, including the about:blank hop
// used to separate checkpoint requests from an earlier Home navigation.
function watchSecurityErrors(page: Page) {
  const errors: Error[] = [];
  page.on('pageerror', (error) => {
    if (error.name === 'SecurityError') errors.push(error);
  });
  return errors;
}

test('Lost series confirmation replays once and rejects changed or competing intent', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unallocated series account');
  const user = await isolatedTemporalAccount(browser, info, 546 + index);
  const { page } = user;
  const securityErrors = watchSecurityErrors(page);
  try {
    const date = scenarioDate(6);
    const item = await authorRecording(page, {
      date,
      main: true,
      recurrence: true,
    });
    async function prepareReview(target: Page, title: string) {
      await openHome(target, date);
      const inspector = await openInspector(target, item);
      await button(inspector, 'Modifica').click();
      const scope = target.getByRole('dialog', { name: 'Modifica ricorrenza' });
      await button(scope, 'Questa e le successive').click();
      await inspector
        .getByRole('textbox', { name: 'Titolo', exact: true })
        .fill(title);
      await button(inspector, 'Salva modifiche').click();
      const review = target.getByRole('dialog', {
        name: 'Controlla prima di salvare',
      });
      await expect(review).toBeVisible();
      return { inspector, review };
    }
    const revised = uniqueTitle('Serie confermata');
    const { inspector, review } = await prepareReview(page, revised);
    const back = button(review, 'Torna alla modifica');
    await expect(back).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    await expect(button(review, 'Conferma salvataggio')).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(back).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(review).toHaveCount(0);
    await expect(button(inspector, 'Salva modifiche')).toBeFocused();
    await button(inspector, 'Salva modifiche').click();
    await expect(review).toBeVisible();
    const other = await page.context().newPage();
    const competing = await prepareReview(other, uniqueTitle('Altra scheda'));
    await page.bringToFront();

    // Only interrupt delivery after the real backend accepted the command.
    const endpoint = '**/api/v1/temporal/occurrences/*/series-edit';
    const failed = page.waitForEvent('requestfailed', {
      predicate: (r) => r.url().endsWith('/series-edit'),
    });
    let accepted: Record<string, unknown> | undefined;
    await page.route(
      endpoint,
      async (route) => {
        try {
          const response = await route.fetch();
          expect(response.status()).toBe(200);
          accepted = (await response.json()) as Record<string, unknown>;
        } finally {
          await route.abort('failed');
        }
      },
      { times: 1 },
    );
    await button(review, 'Conferma salvataggio').click();
    const request = await failed;
    expect(accepted).toMatchObject({ replayed: false });

    await expect(review.getByRole('alert')).toContainText(
      'La serie potrebbe essere già salvata',
    );
    await expect(back).toBeFocused();
    const retry = page.waitForResponse((r) => r.url() === request.url());
    await button(review, 'Riprova salvataggio').click();
    const replay = await retry;
    expect(replay.request().postData()).toBe(request.postData());
    expect(replay.status()).toBe(200);
    expect(await replay.json()).toEqual({ ...accepted, replayed: true });
    await expect(review).toHaveCount(0);
    const body = request.postDataJSON() as {
      profile_patch: Record<string, unknown>;
    };
    const changed = {
      ...body,
      profile_patch: { ...body.profile_patch, title: revised + ' diversa' },
    };
    const reused = await page.request.fetch(request, { data: changed });
    expect(reused.status()).toBe(409);
    expect(await reused.json()).toMatchObject({
      code: 'temporal.recurring_series.stale',
    });
    await other.bringToFront();
    const conflict = other.waitForResponse((r) => r.url() === request.url());
    await button(competing.review, 'Conferma salvataggio').click();
    const stale = await conflict;
    expect(stale.status()).toBe(409);
    expect(await stale.json()).toMatchObject({
      code: 'temporal.recurring_series.stale',
    });
    await expect(competing.review).toHaveCount(0);
    await expect(competing.inspector.getByRole('alert')).toContainText(
      'Riapri Modifica',
    );
    await other.close();
    await openHome(page, date);
    // The fixture is a four-day series. Require one card per day, then
    // check the physical schedule identities outside the rendered window.
    for (let offset = 0; offset < 4; offset++) {
      const day = dateAfter(date, offset);
      const cards = page.locator(
        `[data-timeline-event][data-planned-date="${day}"]`,
      );
      await expect(cards.filter({ hasText: revised })).toHaveCount(1);
      await expect(cards.filter({ hasText: item.title })).toHaveCount(0);
    }
    const window = (await serverRead(
      page,
      `/api/v1/temporal/timeline/window?start_date=${date}&end_date_exclusive=${dateAfter(date, 4)}`,
    )) as { items: { kind: string; title: string; schedule_ref: string }[] };
    const rows = window.items.filter(
      (row) => row.kind === 'scheduled_activity',
    );
    expect(rows.map((row) => row.title)).toEqual([
      revised,
      revised,
      revised,
      revised,
    ]);
    expect(new Set(rows.map((row) => row.schedule_ref)).size).toBe(4);
    expect(securityErrors).toEqual([]);
  } finally {
    await user.close();
  }
});

test('Logout in another tab clears mounted Home and its open Inspector', async ({
  browser,
}, info) => {
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unallocated logout account');
  const user = await isolatedTemporalAccount(browser, info, 543 + index);
  const { page } = user;
  try {
    const date = scenarioDate(1);
    const item = await authorRecording(page, { date, main: false });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await expect(inspector).toContainText(item.title);
    const access = await page.context().newPage();
    await access.goto('/');
    const logout = access.waitForResponse(
      (r) =>
        r.url().endsWith('/api/v1/auth/session') &&
        r.request().method() === 'DELETE',
    );
    await access.locator('.app-topbar-account').click();
    await access.getByRole('menuitem', { name: 'Esci' }).click();
    expect((await logout).status()).toBe(204);
    const denied = await page.request.get(
      '/api/v1/temporal/activities/' + item.sourceRef + '/edit-snapshot',
      { headers: { 'X-Dante-Client': 'web' } },
    );
    expect(denied.status()).toBe(401);
    await expect(
      page.getByRole('heading', { name: 'Accedi a DANTE' }),
    ).toBeVisible();
    await expect(page.locator('body')).not.toContainText(item.title);
    await expect(inspector).toHaveCount(0);
  } finally {
    await user.close();
  }
});

function journey(
  slot: 1 | 2 | 3 | 4,
  title: string,
  run: (page: Page) => Promise<void>,
) {
  test(title, async ({ browser }, info) => {
    test.setTimeout(120_000);
    const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
    if (index < 0) throw new Error('Unallocated Home account');
    const user = await isolatedTemporalAccount(
      browser,
      info,
      530 + index * 4 + slot,
    );
    try {
      await run(user.page);
    } finally {
      await user.close();
    }
  });
}

// Delay consumption after the real body has arrived. A newer command can
// abort an obsolete fetch, so holding a Playwright route until then would
// race cancellation and might never exercise delivery of the old rows.
async function holdRunningLists(page: Page, path: string) {
  return page.evaluateHandle((target) => {
    // eslint-disable-next-line @typescript-eslint/unbound-method -- Preserve the original for restoration and call it with the receiving Response.
    const read = Response.prototype.json;
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    const probe = {
      held: 0,
      delivered: 0,
      release() {
        Response.prototype.json = read;
        release();
      },
    };
    Response.prototype.json = async function (this: Response) {
      const body: unknown = await read.call(this);
      if (
        this.url.endsWith(target) &&
        Array.isArray(body) &&
        body.some(
          (row: { open: boolean; paused: boolean }) => row.open && !row.paused,
        )
      ) {
        probe.held++;
        await gate;
        probe.delivered++;
      }
      return body;
    };
    return probe;
  }, path);
}

journey(
  1,
  'Pause uses the accepted Start before list delivery and survives late running snapshots',
  async (page) => {
    const plan = currentPlan();
    const item = await activity(
      page,
      plan.date,
      [linked('pauses', 0, '1', 'eq')],
      { clock: plan.clock, main: true, names: ['Rilettura'] },
    );
    await openHome(page, plan.date);
    const owner = await openInspector(page, item);
    const controls = liveButtons(owner, item.title);
    await expect(button(controls, 'Avvia')).toBeEnabled();

    const path = '/api/v1/temporal/activities/' + item.sourceRef + '/sessions';
    const lists = await holdRunningLists(page, path);
    try {
      await clickLive(page, owner, item.sourceRef, item.title, 'Avvia');
      await expect
        .poll(() => lists.evaluate((probe) => probe.held))
        .toBeGreaterThan(0);
      await expect(button(controls, 'Pausa')).toBeEnabled();
      const [started] = await runtimeRows(page, item.sourceRef);
      const pause = page.waitForRequest(
        (request) =>
          request.method() === 'POST' &&
          request
            .url()
            .endsWith('/sessions/' + started!.session_ref + '/pause'),
      );
      await clickLive(page, owner, item.sourceRef, item.title, 'Pausa');
      expect((await pause).postDataJSON()).toMatchObject({
        expected_material_state_ref: started!.timing_material_state_ref,
      });
      await expect(button(controls, 'Riprendi')).toBeEnabled();
      expect(await lists.evaluate((probe) => probe.delivered)).toBe(0);
    } finally {
      await lists.evaluate((probe) => probe.release());
    }
    await expect
      .poll(() => lists.evaluate((probe) => probe.delivered === probe.held))
      .toBe(true);
    await lists.dispose();
    await expect(button(controls, 'Riprendi')).toBeEnabled();
    await clickLive(page, owner, item.sourceRef, item.title, 'Termina');
    await openHome(page, plan.date);
    await openInspector(page, item);
    await metricStatus(page, 'pauses', 0, '1 · Raggiunto');
    const parts = await definitions(page, item.sourceRef);
    expect(parts).toHaveLength(1);
    await expectQueue(page, item.sourceRef, [parts[0]!.schedule_ref]);
    expect(await runtimeRows(page, item.sourceRef)).toMatchObject([
      { open: false },
    ]);
  },
);

journey(
  2,
  'Home reuses the early window only without sources and always reconciles after both checkpoints',
  async (page) => {
    const securityErrors = watchSecurityErrors(page);
    const date = scenarioDate(1);
    const item = await authorRecording(page, { date, main: false });
    const firstCard = page.locator(
      `[data-timeline-event="${item.scheduleRef}"]`,
    );
    async function checkVisit(sourceCount: number) {
      const windows: Request[] = [];
      const checkpoints: Request[] = [];
      const stages: string[] = [];
      const observe = (request: Request) => {
        const url = new URL(request.url());
        if (url.pathname === '/api/v1/temporal/occurrences/checkpoint') {
          checkpoints.push(request);
          stages.push('checkpoint');
        }
        if (
          url.pathname === '/api/v1/temporal/timeline/window' &&
          url.searchParams.get('start_date') === dateAfter(date, -7) &&
          url.searchParams.get('end_date_exclusive') === dateAfter(date, 36)
        ) {
          windows.push(request);
          stages.push('window');
        }
      };
      await page.goto('about:blank');
      // Keep the full checkpoint pending until the early/priority card is usable.
      let release!: () => void;
      const gate = new Promise<void>((resolve) => {
        release = resolve;
      });
      await page.route('**/occurrences/checkpoint', async (route) => {
        const range = route.request().postDataJSON() as { start_date: string };
        if (range.start_date === dateAfter(date, -7)) await gate;
        await route.continue();
      });
      page.on('request', observe);
      try {
        await openHome(page, date);
        await expect(firstCard).toContainText(item.title);
        await expect.poll(() => checkpoints.length).toBe(2);
        expect(windows).toHaveLength(sourceCount ? 2 : 1);
        release();
        await expect.poll(() => windows.length).toBe(sourceCount ? 3 : 2);
        expect(stages).toEqual(
          sourceCount
            ? ['window', 'checkpoint', 'window', 'checkpoint', 'window']
            : ['window', 'checkpoint', 'checkpoint', 'window'],
        );
        for (const [index, checkpoint] of checkpoints.entries()) {
          const response = await checkpoint.response();
          expect(response?.ok()).toBe(true);
          const body: unknown = await response!.json();
          expect(body).toMatchObject({
            start_date: dateAfter(date, index === 0 ? -1 : -7),
            end_date_exclusive: dateAfter(date, index === 0 ? 4 : 36),
            source_count: sourceCount,
            replayed_source_count: 0,
            occurrence_count: index === 0 || !sourceCount ? 0 : 4,
          });
        }
        const final = await windows.at(-1)!.response();
        expect(final?.ok()).toBe(true);
        const window = (await final!.json()) as { items: unknown[] };
        expect(window.items).toContainEqual(
          expect.objectContaining({
            schedule_ref: item.scheduleRef,
            title: item.title,
          }),
        );
        await expect(firstCard).toBeVisible();
      } finally {
        release();
        page.off('request', observe);
        await page.unrouteAll({ behavior: 'wait' });
      }
    }
    await checkVisit(0);
    // All four recurring dates are beyond the priority range.
    const series = await authorRecording(page, {
      date: dateAfter(date, 10),
      main: true,
      recurrence: true,
    });
    await checkVisit(1);
    await openHome(page, dateAfter(date, 10));
    await expect(
      page.locator(`[data-timeline-event="${series.scheduleRef}"]`),
    ).toContainText(series.title);
    expect(securityErrors).toEqual([]);
  },
);

journey(
  3,
  'Activity Edit keeps Timeline and Cronologia colors aligned across cancellation, stale Save and reassignment',
  async (page) => {
    const date = scenarioDate(-2);
    const name = uniqueTitle('Lettura');
    const area = await seedExistingArea(page, name, '#A142F4');
    const item = await authorRecording(page, {
      date,
      main: false,
      lifeArea: name,
    });
    const card = page.locator(`[data-timeline-event="${item.scheduleRef}"]`);
    const history = page
      .locator('.home-past-card--activity')
      .filter({ hasText: item.title });
    const historyTab = page.getByRole('tab', {
      name: 'Cronologia',
      exact: true,
    });
    async function checkColor(color: string) {
      await expect(card).toHaveCSS('--timeline-group-color', color);
      await expect(history).toHaveCSS('--home-past-accent', color);
    }
    async function editColor(target: Page, color: string) {
      const owner = await openInspector(target, item);
      await button(owner, 'Modifica').click();
      const form = owner.locator('form.timeline-activity-editor');
      await button(form, 'Colore dell’area').click();
      await button(
        target.getByRole('dialog', { name: 'Scegli colore' }),
        color,
      ).click();
      return form;
    }
    await openHome(page, date);
    await historyTab.click();
    await checkColor('#A142F4');
    const draft = await editColor(page, 'Giallo');
    await button(
      draft.locator('.timeline-activity-editor__actions'),
      'Annulla',
    ).click();
    await button(page, 'Scarta modifiche').click();
    await closeInspector(page);
    await checkColor('#A142F4');

    const other = await page.context().newPage();
    await openHome(other, date);
    const stale = await editColor(other, 'Prugna');
    await saveActivityEdit(
      page,
      await editColor(page, 'Giallo'),
      item.sourceRef,
    );
    await closeInspector(page);
    await checkColor('#FFD600');
    const rejected = other.waitForResponse(
      (response) =>
        response
          .url()
          .endsWith('/activities/' + item.sourceRef + '/atomic-edit') &&
        response.request().method() === 'PUT',
    );
    await button(stale, 'Salva modifiche').click();
    expect((await rejected).status()).toBe(409);
    await expect(stale).toBeVisible();
    await other.close();
    await openHome(page, date);
    await historyTab.click();
    await checkColor('#FFD600');

    const clear = await openInspector(page, item);
    await button(clear, 'Modifica').click();
    await button(clear, 'Rimuovi area').click();
    await saveActivityEdit(
      page,
      clear.locator('form.timeline-activity-editor'),
      item.sourceRef,
    );
    await closeInspector(page);
    await expect(card).not.toContainText(name);
    await expect(history).not.toHaveCSS('--home-past-accent', '#FFD600');
    const newName = uniqueTitle('Scrittura');
    const owner = await openInspector(page, item);
    await button(owner, 'Modifica').click();
    const next = owner.locator('form.timeline-activity-editor');
    await next.getByRole('textbox', { name: 'Area assegnata' }).fill(newName);
    await button(next, 'Colore dell’area').click();
    await button(
      page.getByRole('dialog', { name: 'Scegli colore' }),
      'Prugna',
    ).click();
    await saveActivityEdit(page, next, item.sourceRef);
    await closeInspector(page);
    await checkColor('#8E24AA');
    await expect(card).toContainText(newName);
    const chips = page.locator('.dante-timeline-group-chip');
    const original = chips.filter({ hasText: name });
    await expect(original).toHaveAttribute('data-group-id', area);
    await expect(chips.first()).toContainText(name);
    const staleOrder = await page.context().newPage();
    await openHome(staleOrder, date);
    const oldChip = staleOrder.locator(`[data-group-id="${area}"]`);
    await expect(oldChip).toBeVisible();
    // Let both tabs submit the same revision. Hold only the second tab's
    // outgoing PUT so a late Home refresh cannot silently update its intent.
    const orderPath = '**/life-areas/order';
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    await staleOrder.route(
      orderPath,
      async (route) => {
        await gate;
        await route.continue();
      },
      { times: 1 },
    );
    const [pending] = await Promise.all([
      staleOrder.waitForRequest(orderPath),
      oldChip.press('Alt+ArrowRight'),
    ]);
    try {
      expect(pending.method()).toBe('PUT');
      const [accepted] = await Promise.all([
        page.waitForResponse(orderPath),
        original.press('Alt+ArrowRight'),
      ]);
      expect(accepted.ok()).toBe(true);
      await expect(chips.first()).toContainText(newName);
      await checkColor('#8E24AA');
    } finally {
      release();
    }
    expect((await pending.response())?.status()).toBe(409);
    await expect(
      staleOrder.locator('.dante-timeline-group-chip').first(),
    ).toContainText(newName);
    await staleOrder.close();
    await openHome(page, date);
    await historyTab.click();
    await expect(chips.first()).toContainText(newName);
    await checkColor('#8E24AA');
  },
);

journey(
  4,
  'Switching Inspector between timed and all-day Activities isolates pending policy and Session reads',
  async (page) => {
    const date = scenarioDate(0);
    const timed = await authorRecording(page, { date, main: true });
    const allDay = await authorRecording(page, {
      date,
      allDay: true,
      main: true,
    });
    const card = page.locator(`[data-timeline-event="${timed.scheduleRef}"]`);
    const bar = page.locator(
      `[data-timeline-all-day-item="${allDay.scheduleRef}"]`,
    );
    const barRow = page
      .locator('.timeline-all-day-item-row')
      .filter({ has: bar });
    const policy = '**/activities/' + allDay.sourceRef + '/execution-policy';
    const sessions = '**/activities/' + timed.sourceRef + '/sessions';
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let waiting = false;
    await page.route(policy, async (route) => {
      const response = await route.fetch();
      waiting = true;
      await gate;
      await route.fulfill({ response });
    });
    const start = (owner: typeof card, title: string) =>
      button(liveButtons(owner, title), 'Avvia');
    try {
      await openHome(page, date);
      await expect.poll(() => waiting).toBe(true);
      await expect(start(card, timed.title)).toBeEnabled();
      await expect(start(barRow, allDay.title)).toHaveCount(0);
      const first = await openInspector(page, timed);
      await expect(start(first, timed.title)).toBeEnabled();
      await closeInspector(page);
      await expect(first).toHaveCount(0);
      const second = await openInspector(page, allDay);
      await expect(button(second, 'Avvia')).toHaveCount(0);
      await closeInspector(page);
      // A, B and A again use separate Inspector mounts. Hold A's new list
      // across dismissal and check that B still waits for its own policy.
      let pending = false;
      await page.route(sessions, async (route) => {
        const response = await route.fetch();
        pending = true;
        await gate;
        await route.fulfill({ response });
      });
      const reopened = await openInspector(page, timed);
      await expect.poll(() => pending).toBe(true);
      await expect(start(reopened, timed.title)).toBeDisabled();
      await closeInspector(page);
      const last = await openInspector(page, allDay);
      await expect(button(last, 'Avvia')).toHaveCount(0);
    } finally {
      release();
      await page.unrouteAll({ behavior: 'wait' });
    }
    const owner = page.locator('.timeline-event-modal[role="dialog"]');
    await expect(start(owner, allDay.title)).toBeEnabled();
    await expect(start(barRow, allDay.title)).toBeEnabled();
    await expect(liveButtons(owner, timed.title)).toHaveCount(0);
    await clickLive(page, owner, allDay.sourceRef, allDay.title, 'Avvia');
    await clickLive(page, owner, allDay.sourceRef, allDay.title, 'Termina');
    await openHome(page, date);
    await expect(bar).toBeVisible();
    await expect(start(barRow, allDay.title)).toHaveCount(0);
    await expect(start(card, timed.title)).toBeEnabled();
    expect(await runtimeRows(page, timed.sourceRef)).toEqual([]);
    expect(await runtimeRows(page, allDay.sourceRef)).toMatchObject([
      { open: false },
    ]);
  },
);

test('Timeline and Giorno preserve calendar cards and colors through scrolling and date changes', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unallocated calendar account');
  const user = await isolatedTemporalAccount(browser, info, 549 + index);
  const { page } = user;
  try {
    const date = scenarioDate(0);
    const next = dateAfter(date, 1);
    const lifeArea = uniqueTitle('Colore');
    await seedExistingArea(page, lifeArea, '#A142F4');
    const activityItem = await authorRecording(page, {
      date,
      main: true,
      recurrence: true,
      lifeArea,
      clock: '09:00',
    });
    const eventItem = await create(page, {
      kind: 'event',
      date,
      title: uniqueTitle('Evento'),
      clock: '14:00',
      recurrence: 'daily',
      repeatCount: 4,
      lifeArea,
    });
    const goal = await authorRecording(page, {
      date,
      main: false,
      objective: uniqueTitle('Obiettivo'),
      clock: '11:00',
    });
    const seriesTitles = [activityItem.title, eventItem.title];
    // Keep eight series visible across the four populated days, including
    // both kinds at different hours. The single Objective stays on today.
    for (const [activityTime, eventTime] of [
      ['07:00', '08:00'],
      ['12:00', '13:00'],
      ['16:00', '17:00'],
    ] as const) {
      const live = await authorRecording(page, {
        date,
        main: true,
        recurrence: true,
        lifeArea,
        clock: activityTime,
      });
      const meeting = await create(page, {
        kind: 'event',
        date,
        title: uniqueTitle('Incontro'),
        clock: eventTime,
        recurrence: 'daily',
        repeatCount: 4,
        lifeArea,
      });
      seriesTitles.push(live.title, meeting.title);
    }
    await openHome(page, date);
    const grid = page.locator('.timeline-grid');
    const days = grid.locator('[data-timeline-date]');
    const day = (key: string) => grid.locator(`[data-timeline-date="${key}"]`);
    const card = (key: string, title: string) =>
      day(key).locator('[data-timeline-event]').filter({ hasText: title });
    const verify = async (key: string) => {
      for (const title of seriesTitles) {
        const item = card(key, title);
        await expect(item).toHaveCount(1);
        await expect(item).toHaveCSS('--timeline-group-color', '#A142F4');
      }
      await expect(
        button(
          liveButtons(card(key, activityItem.title), activityItem.title),
          'Avvia',
        ),
      ).toBeEnabled();
      await expect(card(key, goal.title)).toHaveCount(key === date ? 1 : 0);
      if (key === date)
        await expect(
          card(date, goal.title).locator(
            '[aria-label="1 obiettivi impostati"]',
          ),
        ).toHaveCount(1);
    };
    const mode = async (name: 'Timeline' | 'Giorno') => {
      await button(page, 'Scegli vista Timeline').click();
      await page.getByRole('menuitemradio', { name, exact: true }).click();
      await expect(days).toHaveCount(name === 'Giorno' ? 1 : 5);
      await verify(date);
    };
    const traffic: string[] = [];
    page.on('request', (req) => {
      const path = new URL(req.url()).pathname;
      if (req.method() === 'GET' && path.includes('/api/v1/temporal/'))
        traffic.push(path.split('/').at(-1)!);
    });
    // Drive the same number of animation frames in both views. Timings
    // are diagnostics only. Assert actual travel and the resulting cards.
    const scroll = async (label: string, endDay: string) => {
      // The Home header can leave the entire grid below the fold. Measure
      // the same visible surface after navigation and after each mode change.
      await grid.scrollIntoViewIfNeeded();
      await expect(grid).toBeInViewport({ ratio: 0.99 });
      const startRequests = traffic.length;
      const sample = await grid.evaluate(
        async (element, keys) => {
          const position = (key: string, fraction: number) => {
            const section = element.querySelector<HTMLElement>(
              `[data-timeline-date="${key}"]`,
            )!;
            return (
              section.getBoundingClientRect().top -
              element.getBoundingClientRect().top +
              element.scrollTop +
              fraction * (section.offsetHeight - element.clientHeight)
            );
          };
          const first = position(keys.start, 0.1);
          const last = position(keys.end, 0.85);
          const frame = () =>
            new Promise<number>((resolve) => requestAnimationFrame(resolve));
          element.scrollTop = first;
          await frame();
          let previous = await frame();
          const times: number[] = [];
          const origin = element.scrollTop;
          let traveled = 0;
          for (let i = 1; i <= 60; i++) {
            element.scrollTop =
              first + (last - first) * (1 - Math.abs(30 - i) / 30);
            const now = await frame();
            traveled = Math.max(traveled, element.scrollTop - origin);
            times.push(now - previous);
            previous = now;
          }
          times.sort((a, b) => a - b);
          return {
            traveled,
            p95: times[56],
            max: times[59],
            over50: times.filter((t) => t > 50).length,
          };
        },
        { start: date, end: endDay },
      );
      expect(sample.traveled).toBeGreaterThan(0);
      await expect(grid).toBeInViewport({ ratio: 0.99 });
      await verify(date);
      const paths = traffic.slice(startRequests);
      console.log(
        'CALENDAR_SCROLL',
        JSON.stringify({
          label,
          ...sample,
          gets: paths.length,
          sessionPanels: paths.filter((path) => path === 'session-panel')
            .length,
          snapshots: paths.filter((path) => path === 'edit-snapshot').length,
          objectives: paths.filter((path) => path === 'objectives').length,
        }),
      );
    };
    await verify(date);
    await verify(next);
    await expect(grid.locator('[data-timeline-event]')).toHaveCount(33);
    await scroll('timeline', next);
    await mode('Giorno');
    await scroll('day', date);
    const steps = page.locator('.dante-timeline-week-step');
    await steps.last().click();
    await verify(next);
    await expect(day(date)).toHaveCount(0);
    await steps.first().click();
    await verify(date);
    await mode('Timeline');
    await verify(next);
    await scroll('timeline-return', next);
  } finally {
    await user.close();
  }
});
