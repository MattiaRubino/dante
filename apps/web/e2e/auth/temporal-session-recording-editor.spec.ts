import { expect, test } from '@playwright/test';
import type { Locator } from '@playwright/test';

import {
  configureCreate,
  openCreate,
  openHome,
  openInspector,
  scenarioDate,
  serverRead,
  signedInPage,
  submitCreate,
  uniqueTitle,
} from './temporal-user-journey-support';

async function setClock(
  row: Locator,
  interval: number,
  edge: 'Inizio' | 'Fine',
  date: string,
  time: string,
) {
  const register = row.getByRole('button', { name: 'Registra', exact: true });
  const label = `Intervallo ${interval}`;
  const dateLabel = `${label} · Data ${edge === 'Inizio' ? 'inizio' : 'fine'}`;
  const dateTrigger = row.getByRole('button', {
    name: new RegExp(`^${dateLabel}:`),
  });
  // /children and /sessions/editor load asynchronously after the dialog opens.
  // count() does not wait: it can miss Registra and leave the clocks collapsed.
  await expect(register.or(dateTrigger)).toBeVisible();
  if (await register.isVisible()) await register.click();
  await expect(dateTrigger).toBeVisible();
  if ((await dateTrigger.getAttribute('data-temporal-date')) !== date) {
    await dateTrigger.click();
    await row
      .getByRole('dialog', { name: dateLabel })
      .locator(`button[data-temporal-date="${date}"]`)
      .click();
  }
  await row
    .getByRole('textbox', { name: `${label} · ${edge}: ore` })
    .fill(time.slice(0, 2));
  await row
    .getByRole('textbox', { name: `${label} · ${edge}: minuti` })
    .fill(time.slice(3));
}

test('Inspector records and corrects a concluded named Session without offering Registra again', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 8);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    await openHome(page, date);
    const title = uniqueTitle('Registrazione Sessione');
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    await expect(editor).toBeVisible();
    const row = editor.locator('article').filter({ hasText: 'Lettura' });
    await setClock(row, 1, 'Inizio', date, '09:05');
    await setClock(row, 1, 'Fine', date, '09:25');
    const firstWrite = page.waitForResponse(
      (response) =>
        response
          .url()
          .endsWith(
            `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor/batch`,
          ) && response.request().method() === 'POST',
      { timeout: 15_000 },
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    const firstResponse = await firstWrite;
    expect(firstResponse.status()).toBe(201);
    await expect(editor).toBeHidden();
    await expect(inspector).toBeHidden();
    await openHome(page, date);
    const reopened = await openInspector(page, item);
    await reopened
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    await expect(row.getByRole('button', { name: 'Correggi' })).toBeVisible();
    await expect(
      row.getByRole('button', { name: 'Elimina registrazione', exact: true }),
    ).toBeVisible();
    await expect(
      row.getByRole('button', { name: 'Registra', exact: true }),
    ).toHaveCount(0);

    const read = () =>
      serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
      ) as Promise<
        Array<{
          session_ref: string;
          ended_at: string;
          pause_ranges: unknown[];
        }>
      >;
    const [recorded] = await read();
    expect(recorded?.ended_at).toBeTruthy();
    await row.getByRole('button', { name: 'Correggi' }).click();
    await row.getByRole('button', { name: /Aggiungi intervallo/ }).click();
    await setClock(row, 1, 'Fine', date, '09:15');
    await setClock(row, 2, 'Inizio', date, '09:20');
    await setClock(row, 2, 'Fine', date, '09:25');
    const correction = page.waitForResponse(
      (response) =>
        response
          .url()
          .endsWith(
            `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor/batch`,
          ) && response.request().method() === 'POST',
      { timeout: 15_000 },
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    const correctionResponse = await correction;
    expect(correctionResponse.status()).toBe(200);
    await expect(editor).toBeHidden();
    await expect(reopened).toBeHidden();
    const [corrected] = await read();
    expect(corrected?.session_ref).toBe(recorded?.session_ref);
    expect(corrected?.pause_ranges).toHaveLength(1);
  } finally {
    // A test timeout can close the browser before cleanup. Preserve the
    // original assertion/timeout instead of replacing it with a close error.
    await user.close().catch(() => {});
  }
});

test('Inspector configures main and named child together with one atomic save and canonical readback', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 7);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    await openHome(page, date);
    const title = uniqueTitle('Intervalli Sessione attività');
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    await composer
      .getByRole('checkbox', { name: 'Sessione', exact: true })
      .check();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await setClock(main, 1, 'Inizio', date, '09:05');
    await setClock(main, 1, 'Fine', date, '09:15');
    await main.getByRole('button', { name: /Aggiungi intervallo/ }).click();
    await setClock(main, 2, 'Inizio', date, '09:20');
    await setClock(main, 2, 'Fine', date, '09:30');
    const intervals = editor.locator(
      '.timeline-session-editor__parent-interval',
    );
    await expect(intervals).toHaveCount(2);
    await intervals
      .nth(1)
      .getByRole('button', { name: /Registra sessione/ })
      .click();
    await intervals.nth(1).getByRole('button', { name: 'Lettura' }).click();
    const child = intervals.nth(1).locator('article.is-child');
    await expect(child).toBeVisible();
    await setClock(child, 1, 'Inizio', date, '09:22');
    await setClock(child, 1, 'Fine', date, '09:27');
    await expect(
      editor.getByRole('region', { name: 'Sessioni non svolte' }),
    ).toHaveCount(0);

    await expect(
      editor.getByRole('region', { name: 'Sessioni non registrate' }),
    ).toHaveCount(0);
    const target =
      '/api/v1/temporal/activities/' +
      item.sourceRef +
      '/sessions/editor/batch';
    const groupWrite = page.waitForResponse(
      (response) =>
        response.url().endsWith(target) &&
        response.request().method() === 'POST',
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    const groupReceipt = await groupWrite;
    expect(groupReceipt.status()).toBe(201);
    const submitted = groupReceipt.request().postDataJSON() as {
      commands: Array<{ planned_schedule_ref: string | null }>;
    };
    expect(submitted.commands).toHaveLength(2);
    expect(submitted.commands[0]?.planned_schedule_ref).toBeNull();
    expect(submitted.commands[1]?.planned_schedule_ref).not.toBeNull();
    await expect(editor).toBeHidden();
    await expect(inspector).toBeHidden();
    await openHome(page, date);
    const reopened = await openInspector(page, item);
    await reopened
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    await expect(
      editor
        .locator('article.is-child')
        .getByRole('button', { name: 'Correggi' }),
    ).toBeVisible();
    await expect(
      editor.getByRole('region', { name: 'Sessioni non svolte' }),
    ).toHaveCount(0);
    const summaries = editor.locator('.timeline-session-editor__recorded-copy');
    await expect(summaries).toHaveCount(3);
    for (const summary of await summaries.all()) {
      const label = await summary.locator('strong').boundingBox();
      const timing = await summary.locator('span').boundingBox();
      if (!label || !timing)
        throw new Error('Recorded interval summary is not visible');
      expect(timing.y).toBeGreaterThanOrEqual(label.y + label.height);
      expect(Math.abs(timing.x - label.x)).toBeLessThanOrEqual(1);
    }
    const recordings = (await serverRead(
      page,
      '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
    )) as Array<{
      session_ref: string;
      planned_schedule_ref: string | null;
      pause_ranges: unknown[];
      ended_at: string | null;
    }>;
    expect(recordings).toHaveLength(2);
    expect(
      recordings.find((row) => row.planned_schedule_ref === null)?.pause_ranges,
    ).toHaveLength(1);
    expect(
      recordings.filter((row) => row.planned_schedule_ref !== null),
    ).toHaveLength(1);
    expect(recordings.every((row) => Boolean(row.ended_at))).toBe(true);

    // Both entry surfaces use the same child-first deletion rule. In this
    // editor correction and deletion stay in the interval's action group.
    const mainActions = main
      .locator(
        ':scope > .timeline-session-editor__parent-interval > .timeline-session-editor__interval-block .timeline-session-editor__actions',
      )
      .first();
    await expect(
      mainActions.getByRole('button', {
        name: 'Elimina registrazione',
        exact: true,
      }),
    ).toBeDisabled();
    await mainActions
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    const correctionActions = main
      .locator(
        ':scope > .timeline-session-editor__parent-interval > .timeline-session-editor__interval-block .timeline-session-editor__actions',
      )
      .first();
    await expect(
      correctionActions.getByRole('button', { name: 'Annulla', exact: true }),
    ).toBeVisible();
    await expect(
      correctionActions.getByRole('button', {
        name: 'Elimina registrazione',
        exact: true,
      }),
    ).toBeDisabled();
    await correctionActions
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await editor
      .locator('article.is-child')
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    const confirmation = page.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await confirmation
      .getByRole('button', { name: 'Sì, elimina', exact: true })
      .click();
    await expect(confirmation).toBeHidden();
    await expect(
      mainActions.getByRole('button', {
        name: 'Elimina registrazione',
        exact: true,
      }),
    ).toBeEnabled();
    expect(
      await serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
      ),
    ).toHaveLength(2);
    await editor
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    await expect(editor).toBeHidden();
    const remaining = (await serverRead(
      page,
      '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
    )) as Array<{ session_ref: string; planned_schedule_ref: string | null }>;
    expect(remaining).toHaveLength(1);
    expect(remaining[0]?.session_ref).toBe(
      recordings.find((row) => row.planned_schedule_ref === null)?.session_ref,
    );
    const editInspector = await openInspector(page, item);
    await editInspector
      .getByRole('button', { name: 'Modifica', exact: true })
      .click();
    const editForm = editInspector.locator('form.timeline-activity-editor');
    await editForm
      .getByRole('button', { name: /^Elimina registrazione/ })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Eliminare la registrazione?' })
      .getByRole('button', { name: 'Sì, elimina' })
      .click();
    expect(
      await serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
      ),
    ).toHaveLength(1);
    await editForm
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Modifiche non salvate' })
      .getByRole('button', { name: 'Scarta modifiche' })
      .click();
    await expect(editForm).toBeHidden();
    expect(
      await serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
      ),
    ).toHaveLength(1);
    await editInspector
      .getByRole('button', { name: 'Modifica', exact: true })
      .click();
    await editForm
      .getByRole('button', { name: /^Elimina registrazione/ })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Eliminare la registrazione?' })
      .getByRole('button', { name: 'Sì, elimina' })
      .click();
    const revisedTitle = title + ' corretto';
    await editForm
      .getByRole('textbox', { name: 'Titolo', exact: true })
      .fill(revisedTitle);
    await editForm
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    await expect(editForm).toBeHidden();
    expect(
      await serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
      ),
    ).toEqual([]);
    expect(
      await serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/profile',
      ),
    ).toMatchObject({ title: revisedTitle });
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector distributes one child Session across two main intervals, pauses it, corrects it, and closes to Home', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 6);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    await openHome(page, date);
    const title = uniqueTitle('Sessione secondaria ripresa');
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    await composer
      .getByRole('checkbox', { name: 'Sessione', exact: true })
      .check();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await setClock(main, 1, 'Inizio', date, '09:05');
    await setClock(main, 1, 'Fine', date, '09:15');
    await main.getByRole('button', { name: /Aggiungi intervallo/ }).click();
    await setClock(main, 2, 'Inizio', date, '09:20');
    await setClock(main, 2, 'Fine', date, '09:30');
    const intervals = editor.locator(
      '.timeline-session-editor__parent-interval',
    );
    await expect(intervals).toHaveCount(2);

    await intervals
      .nth(0)
      .getByRole('button', { name: /Registra sessione/ })
      .click();
    await intervals.nth(0).getByRole('button', { name: 'Lettura' }).click();
    const first = intervals.nth(0).locator('article.is-child');
    await setClock(first, 1, 'Inizio', date, '09:06');
    await setClock(first, 1, 'Fine', date, '09:14');

    await intervals
      .nth(1)
      .getByRole('button', { name: /Registra sessione/ })
      .click();
    await intervals
      .nth(1)
      .getByRole('button', { name: 'Lettura · Riprendi' })
      .click();
    const second = intervals.nth(1).locator('article.is-child');
    await expect(first).toBeVisible();
    await expect(second).toBeVisible();
    await setClock(second, 2, 'Inizio', date, '09:21');
    await setClock(second, 2, 'Fine', date, '09:29');

    // Only the middle section scrolls: title/header and Save stay fixed.
    const scrolling = editor.getByRole('region', {
      name: 'Intervalli e Sessioni',
    });
    await expect(scrolling).toHaveCSS('overflow-y', 'auto');
    expect(
      await scrolling.evaluate(
        (element) => element.scrollHeight > element.clientHeight,
      ),
    ).toBe(true);
    await scrolling.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    await expect(
      editor.locator('.timeline-session-editor__footer'),
    ).toBeVisible();
    await expect(
      editor.getByRole('button', { name: 'Salva modifiche' }),
    ).toBeVisible();

    const target =
      '/api/v1/temporal/activities/' +
      item.sourceRef +
      '/sessions/editor/batch';
    const write = page.waitForResponse(
      (response) =>
        response.url().endsWith(target) &&
        response.request().method() === 'POST',
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    const receipt = await write;
    expect(receipt.status()).toBe(201);
    const submitted = receipt.request().postDataJSON() as {
      commands: Array<{
        planned_schedule_ref: string | null;
        pause_ranges: Array<{ started_at: string; ended_at: string }>;
      }>;
    };
    expect(submitted.commands).toHaveLength(2);
    expect(submitted.commands[0]?.planned_schedule_ref).toBeNull();
    expect(submitted.commands[1]?.planned_schedule_ref).not.toBeNull();
    expect(submitted.commands[1]?.pause_ranges).toHaveLength(1);
    await expect(editor).toBeHidden();
    await expect(inspector).toBeHidden();

    const read = () =>
      serverRead(
        page,
        '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
      ) as Promise<
        Array<{
          session_ref: string;
          planned_schedule_ref: string | null;
          timing_material_state_ref: string;
          pause_ranges: unknown[];
        }>
      >;
    const stored = await read();
    expect(stored).toHaveLength(2);
    const child = stored.find((record) => record.planned_schedule_ref !== null);
    expect(child?.pause_ranges).toHaveLength(1);

    await openHome(page, date);
    const inspectedAgain = await openInspector(page, item);
    await inspectedAgain
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    await expect(intervals).toHaveCount(2);
    await expect(intervals.nth(0).locator('article.is-child')).toHaveCount(1);
    await expect(intervals.nth(1).locator('article.is-child')).toHaveCount(1);
    await intervals
      .nth(0)
      .locator('article.is-child')
      .getByRole('button', { name: 'Correggi' })
      .click();
    const correctionRow = intervals.nth(0).locator('article.is-child');
    await setClock(correctionRow, 1, 'Inizio', date, '09:07');
    const correction = page.waitForResponse(
      (response) =>
        response.url().endsWith(target) &&
        response.request().method() === 'POST',
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    expect((await correction).status()).toBe(200);
    await expect(editor).toBeHidden();
    await expect(inspectedAgain).toBeHidden();
    const after = await read();
    expect(after).toHaveLength(2);
    const corrected = after.find(
      (record) => record.planned_schedule_ref !== null,
    );
    expect(corrected?.session_ref).toBe(child?.session_ref);
    expect(corrected?.timing_material_state_ref).not.toBe(
      child?.timing_material_state_ref,
    );
    expect(corrected?.pause_ranges).toHaveLength(1);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector preserves editable child clock and parent placement across invalid drafts and a date popup', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 5);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    await openHome(page, date);
    const title = uniqueTitle('Registrazioni editabili');
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    await composer
      .getByRole('checkbox', { name: 'Sessione', exact: true })
      .check();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await setClock(main, 1, 'Inizio', date, '09:00');
    await setClock(main, 1, 'Fine', date, '08:50');
    const parent = editor
      .locator('.timeline-session-editor__parent-interval')
      .first();
    // Preparing a child must remain possible while the main's end time is
    // temporarily earlier than its start.
    await expect(
      parent.getByRole('button', { name: /Registra sessione/ }),
    ).toBeEnabled();
    await parent.getByRole('button', { name: /Registra sessione/ }).click();
    await expect(
      parent.getByRole('group', { name: 'Scegli Sessione per intervallo 1' }),
    ).toBeVisible();
    await parent.getByRole('button', { name: 'Lettura' }).click();
    const child = parent.locator('article.is-child');
    await expect(child).toBeVisible();
    const mainFieldsBefore = parent.locator(
      ':scope > .timeline-session-editor__interval-block',
    );
    await setClock(mainFieldsBefore, 1, 'Fine', date, '09:30');

    // Typed values outside the main are not immediately clamped or unmounted.
    await setClock(child, 1, 'Inizio', date, '08:10');
    await expect(
      child.getByRole('textbox', { name: 'Intervallo 1 · Inizio: ore' }),
    ).toHaveValue('08');
    await expect(child).toHaveCount(1);
    // No silent correction mid-typing; confirming the clock applies the
    // parent's earliest allowed start automatically.
    await child
      .getByRole('textbox', { name: 'Intervallo 1 · Inizio: minuti' })
      .blur();
    await expect(
      child.getByRole('textbox', { name: 'Intervallo 1 · Inizio: ore' }),
    ).toHaveValue('09');
    await expect(child.getByText(/Inizio minimo|Fine massima/)).toHaveCount(0);
    await setClock(child, 1, 'Fine', date, '09:20');

    // Inverting a main interval is allowed temporarily while editing.
    const mainFields = parent.locator(
      ':scope > .timeline-session-editor__interval-block',
    );
    await setClock(mainFields, 1, 'Fine', date, '08:50');
    await expect(child).toHaveCount(1);
    await expect(
      child.getByRole('textbox', { name: 'Intervallo 1 · Fine: minuti' }),
    ).toHaveValue('20');
    await setClock(mainFields, 1, 'Fine', date, '09:30');
    await expect(child).toHaveCount(1);

    // The last inline calendar must be usable inside the scrolling body.
    const scrolling = editor.getByRole('region', {
      name: 'Intervalli e Sessioni',
    });
    await scrolling.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    await child
      .getByRole('button', { name: /^Intervallo 1 · Data fine:/ })
      .click();
    const picker = child.getByRole('dialog', {
      name: 'Intervallo 1 · Data fine',
    });
    await expect(picker).toBeVisible();
    const [pickerBox, scrollBox] = await Promise.all([
      picker.boundingBox(),
      scrolling.boundingBox(),
    ]);
    expect(pickerBox).not.toBeNull();
    expect(scrollBox).not.toBeNull();
    expect(pickerBox!.y + pickerBox!.height).toBeLessThanOrEqual(
      scrollBox!.y + scrollBox!.height + 3,
    );
    await picker.locator('button[data-temporal-date="' + date + '"]').click();
    await expect(picker).toBeHidden();

    const target =
      '/api/v1/temporal/activities/' +
      item.sourceRef +
      '/sessions/editor/batch';
    const writing = page.waitForResponse(
      (response) =>
        response.url().endsWith(target) &&
        response.request().method() === 'POST',
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    expect((await writing).status()).toBe(201);
    await expect(editor).toBeHidden();
    await expect(inspector).toBeHidden();
    const records = (await serverRead(
      page,
      '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
    )) as Array<{
      session_ref: string;
      planned_schedule_ref: string | null;
      pause_ranges: unknown[];
    }>;
    expect(records).toHaveLength(2);
    expect(
      records.filter((record) => record.planned_schedule_ref !== null),
    ).toHaveLength(1);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector adds an unconfigured interval near now, uses the original controls and saves real pauses', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 4);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    await openHome(page, date);
    const title = uniqueTitle('Registrazioni senza duplicati');
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
    });
    // With no named Session, configureCreate leaves the quick form open.
    // The main Session toggle is available in the advanced form.
    await composer.getByRole('button', { name: /Opzioni avanzate/ }).click();
    await expect(composer).toHaveAttribute(
      'data-temporal-create-surface',
      'advanced',
    );
    const mainSession = composer.getByRole('checkbox', {
      name: 'Sessione',
      exact: true,
    });
    await expect(mainSession).toBeVisible({ timeout: 10_000 });
    await mainSession.check();
    await expect(mainSession).toBeChecked();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await openHome(page, date);
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Registrazioni delle Sessioni' })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await main.getByRole('button', { name: 'Registra', exact: true }).click();
    await main.getByRole('button', { name: /Aggiungi intervallo/ }).click();
    const previousEnd = await main
      .getByRole('group', { name: 'Intervallo 1 · Fine', exact: true })
      .locator('.temporal-create-time-raw-input')
      .inputValue();
    const [hour, minute] = previousEnd.split(':').map(Number);
    const nextMinute = (hour! * 60 + minute! + 1) % 1440;
    await expect(
      main.getByRole('textbox', { name: 'Intervallo 2 · Inizio: ore' }),
    ).toHaveValue(String(Math.floor(nextMinute / 60)).padStart(2, '0'));
    await expect(
      main.getByRole('textbox', { name: 'Intervallo 2 · Inizio: minuti' }),
    ).toHaveValue(String(nextMinute % 60).padStart(2, '0'));
    await expect(
      main.getByRole('textbox', { name: 'Intervallo 2 · Fine: minuti' }),
    ).toHaveValue('');
    await expect(
      main.getByRole('button', { name: 'Rimuovi intervallo 2' }),
    ).toBeVisible();
    await expect(
      main.getByRole('button', { name: /Crea spazio|Applica orari/ }),
    ).toHaveCount(0);
    await expect(
      main.locator('input[type="time"], input[type="date"]'),
    ).toHaveCount(0);
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(
      main.getByText(/Non puoi registrare nel futuro\. Fine massima:/),
    ).toBeVisible();
    await expect(main.getByText(/servono 1 min di pausa/)).toHaveCount(0);
    await setClock(main, 1, 'Inizio', date, '09:00');
    await setClock(main, 1, 'Fine', date, '09:10');
    await setClock(main, 2, 'Inizio', date, '09:11');
    await setClock(main, 2, 'Fine', date, '09:20');
    await main
      .getByRole('textbox', { name: 'Intervallo 2 · Fine: minuti' })
      .blur();
    await expect(main.getByText('Fine mancante.')).toHaveCount(0);
    await expect(main.getByText(/Non puoi registrare nel futuro/)).toHaveCount(
      0,
    );
    await expect(
      main.getByRole('textbox', { name: 'Intervallo 1 · Fine: minuti' }),
    ).toHaveValue('10');
    await main
      .getByRole('button', { name: 'Intervallo 1 · Fine: scegli orario' })
      .click();
    const clock = main.getByRole('dialog', {
      name: 'Intervallo 1 · Fine',
      exact: true,
    });
    const clockList = clock.locator('.temporal-create-time-list');
    await expect
      .poll(() => clockList.evaluate((node) => node.scrollTop))
      .toBeGreaterThan(0);
    await expect(
      clock.getByRole('button', { name: '09:10', exact: true }),
    ).toBeVisible();
    await main
      .getByRole('button', { name: 'Intervallo 1 · Fine: scegli orario' })
      .click();
    await expect(
      main.locator('.timeline-session-editor__parent-interval'),
    ).toHaveCount(2);

    const endpoint =
      '/api/v1/temporal/activities/' +
      item.sourceRef +
      '/sessions/editor/batch';
    const writing = page.waitForResponse(
      (response) =>
        response.url().endsWith(endpoint) &&
        response.request().method() === 'POST',
    );
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    expect((await writing).status()).toBe(201);
    await expect(editor).toBeHidden();
    await expect(inspector).toBeHidden();
    const records = (await serverRead(
      page,
      '/api/v1/temporal/activities/' + item.sourceRef + '/sessions/editor',
    )) as Array<{
      session_ref: string;
      planned_schedule_ref: string | null;
      pause_ranges: unknown[];
    }>;
    expect(records).toHaveLength(1);
    expect(records[0]?.planned_schedule_ref).toBeNull();
    expect(records[0]?.pause_ranges).toHaveLength(1);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector reopens a saved non-performed main and later records it without losing review state', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 3);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const title = uniqueTitle('Correzione non svolta');
    await openHome(page, date);
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    await composer
      .getByRole('checkbox', { name: 'Sessione', exact: true })
      .check();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    const openEditor = async () => {
      await openHome(page, date);
      const inspector = await openInspector(page, item);
      await inspector
        .getByRole('button', { name: 'Registrazioni delle Sessioni' })
        .click();
      return page.getByRole('dialog', { name: 'Registrazioni delle Sessioni' });
    };
    let editor = await openEditor();
    const mainHeader = editor.locator(
      'section.timeline-session-editor__group.has-main > .timeline-session-editor__row-header',
    );
    await expect(
      editor.getByRole('button', { name: 'Registra', exact: true }),
    ).toBeVisible();
    await expect(mainHeader).toHaveCSS('border-bottom-width', '0px');
    await editor
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await expect(mainHeader).toHaveCSS('border-bottom-width', '0px');
    const headingBox = await mainHeader
      .getByRole('heading', { name: 'Sessione attività' })
      .boundingBox();
    const statusBox = await mainHeader
      .getByText('Non svolta', { exact: true })
      .boundingBox();
    if (!headingBox || !statusBox)
      throw new Error('Session status is not visible');
    expect(statusBox.y).toBeGreaterThanOrEqual(
      headingBox.y + headingBox.height,
    );
    expect(Math.abs(statusBox.x - headingBox.x)).toBeLessThanOrEqual(1);
    const absent = editor.getByRole('region', { name: 'Sessioni non svolte' });
    await expect(absent.getByRole('listitem')).toHaveText(['Lettura']);
    await editor
      .locator('footer')
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Modifiche non salvate' })
      .getByRole('button', { name: 'Scarta modifiche' })
      .click();
    await expect(editor).toBeHidden();
    const outcomePath = `/api/v1/temporal/activities/${item.sourceRef}/sessions/not-performed`;
    expect(await serverRead(page, outcomePath)).toEqual([]);
    editor = await openEditor();
    await editor
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    expect(await serverRead(page, outcomePath)).toHaveLength(2);
    editor = await openEditor();
    await editor.getByRole('button', { name: 'Correggi', exact: true }).click();
    await expect(
      editor.getByRole('button', { name: 'Registra', exact: true }),
    ).toBeVisible();
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    expect(await serverRead(page, outcomePath)).toEqual([]);
    editor = await openEditor();
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await setClock(main, 1, 'Inizio', date, '09:00');
    await setClock(main, 1, 'Fine', date, '09:30');
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
      ),
    ).toHaveLength(1);
    expect(await serverRead(page, outcomePath)).toEqual([]);
    editor = await openEditor();
    const missing = editor.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    await expect(
      missing.getByRole('heading', { name: 'Lettura', exact: true }),
    ).toBeVisible();
    await expect(missing).toHaveCSS('border-left-color', 'rgb(240, 191, 90)');
    await expect(
      editor.getByRole('region', { name: 'Sessioni non svolte' }),
    ).toHaveCount(0);
    // The lower row opens child timing without correcting the saved main.
    const savedMainSummary = await main
      .locator(
        ':scope > .timeline-session-editor__parent-interval > .timeline-session-editor__interval-block .timeline-session-editor__recorded-copy',
      )
      .textContent();
    await missing
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    const directChild = main.locator('article.is-child');
    await expect(
      directChild.getByRole('heading', { name: 'Lettura', exact: true }),
    ).toBeVisible();
    await expect(
      directChild.getByRole('textbox', { name: 'Intervallo 1 · Inizio: ore' }),
    ).toHaveValue('09');
    await expect(
      main.locator(
        ':scope > .timeline-session-editor__parent-interval > .timeline-session-editor__interval-block input',
      ),
    ).toHaveCount(0);
    await expect(
      main.locator(
        ':scope > .timeline-session-editor__parent-interval > .timeline-session-editor__interval-block .timeline-session-editor__recorded-copy',
      ),
    ).toHaveText(savedMainSummary!);
    await expect(missing).toHaveCount(0);
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    const afterDirectRegistration = (await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
    )) as Array<{ session_ref: string; planned_schedule_ref: string | null }>;
    expect(afterDirectRegistration).toHaveLength(2);
    expect(
      afterDirectRegistration.filter(
        (row) => row.planned_schedule_ref !== null,
      ),
    ).toHaveLength(1);
    expect(await serverRead(page, outcomePath)).toEqual([]);
    editor = await openEditor();
    await editor
      .locator('article.is-child')
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    const directDelete = page.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await directDelete
      .getByRole('button', { name: 'Sì, elimina', exact: true })
      .click();
    await expect(directDelete).toBeHidden();
    await expect(missing).toBeVisible();
    await missing
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await expect(missing).toHaveCount(0);
    await expect(
      editor
        .getByRole('region', { name: 'Sessioni non svolte' })
        .getByText('Lettura', { exact: true }),
    ).toBeVisible();
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    expect(await serverRead(page, outcomePath)).toHaveLength(1);
    editor = await openEditor();
    await editor
      .getByRole('region', { name: 'Sessioni non svolte' })
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    let confirmation = page.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await expect(confirmation).toContainText('Non svolta');
    await confirmation.getByRole('button', { name: 'Sì, elimina' }).click();
    await expect(confirmation).toBeHidden();
    await expect(
      editor.getByRole('region', { name: 'Sessioni non registrate' }),
    ).toBeVisible();
    expect(await serverRead(page, outcomePath)).toHaveLength(1);
    await editor
      .locator('footer')
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Modifiche non salvate' })
      .getByRole('button', { name: 'Scarta modifiche' })
      .click();
    await expect(editor).toBeHidden();
    expect(await serverRead(page, outcomePath)).toHaveLength(1);
    editor = await openEditor();
    await editor
      .getByRole('region', { name: 'Sessioni non svolte' })
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Eliminare la registrazione?' })
      .getByRole('button', { name: 'Sì, elimina' })
      .click();
    await editor
      .locator('section.timeline-session-editor__group.has-main')
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    confirmation = page.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await expect(confirmation).toContainText('Tempi e pause');
    await confirmation
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await expect(
      editor.getByRole('button', { name: 'Correggi', exact: true }),
    ).toBeVisible();
    await editor
      .locator('section.timeline-session-editor__group.has-main')
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    confirmation = page.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await confirmation.getByRole('button', { name: 'Sì, elimina' }).click();
    await expect(confirmation).toBeHidden();
    await expect(
      editor.getByRole('button', { name: 'Registra', exact: true }),
    ).toBeVisible();
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
      ),
    ).toHaveLength(1);
    expect(await serverRead(page, outcomePath)).toHaveLength(1);
    await editor
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    await expect(editor).toBeHidden();
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
      ),
    ).toEqual([]);
    expect(await serverRead(page, outcomePath)).toEqual([]);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Review groups unresolved Sessions, opens the shared editor from card and row, then records quick non-performance', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, 2);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const title = uniqueTitle('Da verificare raggruppato');
    await openHome(page, date);
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      title,
      date,
      clock: '09:00',
      plannedSession: 'Lettura',
    });
    for (const name of ['Scrittura', 'Ripasso']) {
      await composer
        .locator('[aria-label="Aggiungi Sessione pianificata"]')
        .getByRole('button', { name: 'Sessione' })
        .click();
      await composer
        .getByRole('textbox', { name: 'Nome Sessione' })
        .last()
        .fill(name);
    }
    await composer
      .getByRole('checkbox', { name: 'Sessione', exact: true })
      .check();
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await page.getByRole('tab', { name: 'Da verificare', exact: true }).click();
    const search = page.getByRole('searchbox', {
      name: 'Cerca in Da verificare',
    });
    await search.fill(title);
    const card = page.getByRole('article', {
      name: `Da verificare: ${title}`,
      exact: true,
    });
    await expect(card).toHaveCount(1);
    await expect(card.getByRole('listitem')).toHaveCount(4);
    await card.scrollIntoViewIfNeeded();
    await expect(card).toBeVisible();
    await expect(card.locator('.home-past-card__time')).toContainText('09:00');
    await expect(
      card.getByRole('button', { name: 'Registra: Lettura', exact: true }),
    ).toBeDisabled();
    await expect(
      card.getByRole('button', { name: 'Non svolta: Lettura', exact: true }),
    ).toBeDisabled();
    await card
      .getByRole('button', { name: 'Registra: Sessione attività', exact: true })
      .click();
    const editor = page.getByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
      exact: true,
    });
    await expect(editor).toBeVisible();
    await expect(editor.getByText(title, { exact: true })).toBeVisible();
    await editor
      .locator('footer')
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await expect(editor).toBeHidden();
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
      ),
    ).toEqual([]);
    await card.locator('.home-review-card__label').click();
    await expect(editor).toBeVisible();
    const main = editor.locator(
      'section.timeline-session-editor__group.has-main',
    );
    await setClock(main, 1, 'Inizio', date, '09:00');
    await setClock(main, 1, 'Fine', date, '09:30');
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    await expect(card.getByRole('listitem')).toHaveCount(3);
    await expect(
      card.getByRole('button', { name: 'Registra: Lettura', exact: true }),
    ).toBeVisible();
    await search.fill('Lettura');
    await card
      .getByRole('button', { name: 'Non svolta: Lettura', exact: true })
      .click();
    await expect(card.getByRole('listitem')).toHaveCount(2);
    await expect(
      card.getByRole('button', { name: 'Non svolta: Ripasso', exact: true }),
    ).toBeEnabled();
    await card
      .getByRole('button', { name: 'Registra: Scrittura', exact: true })
      .click();
    const missing = editor.getByRole('region', {
      name: 'Sessioni non registrate',
    });
    await missing
      .getByRole('listitem')
      .filter({
        has: page.getByRole('heading', { name: 'Scrittura', exact: true }),
      })
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await editor.getByRole('button', { name: 'Salva modifiche' }).click();
    await expect(editor).toBeHidden();
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await expect(
      card.getByRole('button', { name: 'Non svolta: Ripasso', exact: true }),
    ).toBeEnabled();
    await card
      .getByRole('button', { name: 'Non svolta: Ripasso', exact: true })
      .click();
    await expect(card).toHaveCount(0);
    await expect(editor).toBeHidden();
    const facts = (await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/sessions/editor`,
    )) as Array<{ planned_schedule_ref: string | null }>;
    expect(facts).toHaveLength(2);
    expect(
      facts.filter((fact) => fact.planned_schedule_ref === null),
    ).toHaveLength(1);
    const marks = (await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/sessions/not-performed`,
    )) as Array<{ planned_schedule_ref: string | null }>;
    expect(marks).toHaveLength(2);
    expect(marks[0]?.planned_schedule_ref).not.toBeNull();
    const queue = (await serverRead(
      page,
      '/api/v1/temporal/resolution-queue',
    )) as { items: Array<{ subject_ref: string }> };
    expect(queue.items.some((row) => row.subject_ref === item.sourceRef)).toBe(
      false,
    );
    await page.getByRole('button', { name: 'Aggiorna Da verificare' }).click();
    await expect(search).toHaveValue('Lettura');
    await expect(card).toHaveCount(0);
  } finally {
    await user.close().catch(() => {});
  }
});
