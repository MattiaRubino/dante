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
  dateAfter,
  openHome,
  openInspector,
  scenarioDate,
  uniqueTitle,
} from './temporal-user-journey-support';

test.use({ actionTimeout: 15_000, navigationTimeout: 15_000 });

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
