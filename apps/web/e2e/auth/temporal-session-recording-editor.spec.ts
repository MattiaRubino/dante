import { expect, test } from '@playwright/test';
import { Temporal } from '@dante/time';

import { trackDeletedSubjectReads } from '../helpers/deleted-subject-reads';
import { seedExistingArea } from './temporal-stateful-journey-support';
import {
  authorRecording,
  batchPath,
  chooseViewZone,
  clickLive,
  currentPlan,
  declarations,
  definitions,
  discardRecording,
  editorOf,
  expectGone,
  expectQueue,
  fillRecording,
  hardDelete,
  leaveRecording,
  liveButtons,
  mainOf,
  materializedItem,
  namedOf,
  openRecording,
  recordingAccount,
  recordings as readRecordings,
  reviewCard,
  runtimeRows,
  saveRecording,
  selectRecordingOccurrence,
  setMainSession,
  setRecordingClock as setClock,
  stageRemoval,
  activityEdit,
  closeInspector,
  saveActivityEdit,
  unresolvedRow,
  markQuick,
  setPlanDate,
  expectScrollable,
} from './temporal-session-recording-support';

import {
  configureCreate,
  dateAfter,
  openCreate,
  openHome,
  openInspector,
  scenarioDate,
  serverRead,
  signedInPage,
  submitCreate,
  uniqueTitle,
} from './temporal-user-journey-support';

// Bound individual missing controls without weakening the explicit journey deadlines.
test.use({ actionTimeout: 15_000, navigationTimeout: 15_000 });

test('Inspector records and corrects a concluded named Session without offering Registra again', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 1 });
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
    await expectQueue(page, item.sourceRef, []);
    const persisted = await readRecordings(page, item.sourceRef);
    await openHome(page, date);
    expect(await readRecordings(page, item.sourceRef)).toEqual(persisted);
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
  const user = await signedInPage(browser, info, { recording: 2 });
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
    await setMainSession(composer, true);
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
    const parts = await definitions(page, item.sourceRef);
    expect(parts).toHaveLength(1);
    await expectQueue(page, item.sourceRef, [null, parts[0]!.schedule_ref]);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector distributes one child Session across two main intervals, pauses it, corrects it, and closes to Home', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 3 });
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
    await setMainSession(composer, true);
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
    await expectQueue(page, item.sourceRef, []);
    const persisted = await readRecordings(page, item.sourceRef);
    const childFact = persisted.find(
      (record) => record.planned_schedule_ref !== null,
    )!;
    expect(childFact.pause_ranges).toHaveLength(1);
    expect(
      Date.parse(childFact.pause_ranges[0]!.ended_at!) -
        Date.parse(childFact.pause_ranges[0]!.started_at),
    ).toBe(7 * 60_000);
    await openHome(page, date);
    expect(await readRecordings(page, item.sourceRef)).toEqual(persisted);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector preserves editable child clock and parent placement across invalid drafts and a date popup', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 4 });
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
    await setMainSession(composer, true);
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
    await expectQueue(page, item.sourceRef, []);
    await openHome(page, date);
    expect(await readRecordings(page, item.sourceRef)).toEqual(records);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector adds an unconfigured interval near now, uses the original controls and saves real pauses', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 5 });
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
    await expect(
      composer.locator('label[data-session-capability="activity"]'),
    ).toBeVisible({ timeout: 10_000 });
    await setMainSession(composer, true);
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
    await expectQueue(page, item.sourceRef, []);
    await openHome(page, date);
    expect(await readRecordings(page, item.sourceRef)).toEqual(records);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Inspector reopens a saved non-performed main and later records it without losing review state', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 6 });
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
    await setMainSession(composer, true);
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
    const parts = await definitions(page, item.sourceRef);
    await expectQueue(page, item.sourceRef, [
      null,
      ...parts.map((part) => part.schedule_ref),
    ]);
    await openHome(page, date);
    expect(await readRecordings(page, item.sourceRef)).toEqual([]);
    expect(await declarations(page, item.sourceRef)).toEqual([]);
  } finally {
    await user.close().catch(() => {});
  }
});

test('Review groups unresolved Sessions, opens the shared editor from card and row, then records quick non-performance', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await signedInPage(browser, info, { recording: 7 });
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const title = uniqueTitle('Da registrare raggruppato');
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
    await setMainSession(composer, true);
    const item = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await page.getByRole('tab', { name: 'Da registrare', exact: true }).click();
    const search = page.getByRole('searchbox', {
      name: 'Cerca in Da registrare',
    });
    await search.fill(title);
    const card = page.getByRole('article', {
      name: `Da registrare: ${title}`,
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
    await page.getByRole('button', { name: 'Aggiorna Da registrare' }).click();
    await expect(search).toHaveValue('Lettura');
    await expect(card).toHaveCount(0);
    const before = await readRecordings(page, item.sourceRef);
    const parts = await definitions(page, item.sourceRef);
    const reading = parts.find((part) => part.display_name === 'Lettura')!;
    await openRecording(page, item, date);
    await editor
      .getByRole('region', { name: 'Sessioni non svolte' })
      .getByRole('listitem')
      .filter({ hasText: 'Lettura' })
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    await expectQueue(page, item.sourceRef, [reading.schedule_ref]);
    const restored = await reviewCard(page, title);
    await expect(restored.getByRole('listitem')).toHaveCount(1);
    await restored
      .getByRole('button', { name: 'Registra: Lettura', exact: true })
      .click();
    await unresolvedRow(editor, 'Lettura')
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    const all = await readRecordings(page, item.sourceRef);
    expect(all).toHaveLength(3);
    for (const fact of before)
      expect(all.find((row) => row.session_ref === fact.session_ref)).toEqual(
        fact,
      );
    expect(await declarations(page, item.sourceRef)).toHaveLength(1);
    await expectQueue(page, item.sourceRef, []);
  } finally {
    await user.close().catch(() => {});
  }
});

// The calendar is navigated through the existing real checkpoint mechanism.
// Live timers below use server time; no page clock or persistence is replaced.
test('Live main keeps Review empty, advances only while running and preserves planning locks after Stop', async ({
  browser,
}, info) => {
  test.setTimeout(150_000);
  const user = await recordingAccount(browser, info, 1);
  const { page } = user;
  try {
    const plan = currentPlan();
    const item = await authorRecording(page, {
      ...plan,
      main: true,
      extraInterval: true,
    });
    const planBefore = (await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/children`,
    )) as {
      schedules: {
        schedule_ref: string;
        role_code: string;
        starts_local_at?: string;
        ends_local_at?: string;
      }[];
    };
    const bands = planBefore.schedules.filter(
      (row) => row.role_code === 'interval',
    );
    expect(bands).toHaveLength(2);
    const later = bands.find((row) => row.schedule_ref !== item.scheduleRef)!;
    const tomorrow = dateAfter(plan.date, 1);
    expect(later).toMatchObject({
      starts_local_at: tomorrow + 'T09:00:00',
      ends_local_at: tomorrow + 'T09:30:00',
    });
    await openHome(page, tomorrow);
    await expect(
      page.locator(`[data-timeline-event="${later.schedule_ref}"]`),
    ).toHaveCount(1);
    await openHome(page, plan.date);
    let inspector = await openInspector(page, item);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Avvia');
    const [started] = await runtimeRows(page, item.sourceRef);
    expect(started).toMatchObject({
      open: true,
      paused: false,
      ended_at: null,
    });
    await expectQueue(page, item.sourceRef, []);
    await expect
      .poll(
        async () =>
          (await runtimeRows(page, item.sourceRef))[0]!.active_seconds,
        {
          message: 'real server elapsed time advances without a fake clock',
          timeout: 10_000,
        },
      )
      .toBeGreaterThan(started!.active_seconds);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Pausa');
    const [paused] = await runtimeRows(page, item.sourceRef);
    expect(paused!.paused).toBe(true);
    expect((await runtimeRows(page, item.sourceRef))[0]!.active_seconds).toBe(
      paused!.active_seconds,
    );
    await inspector
      .getByRole('button', {
        name: 'Registrazioni delle Sessioni',
        exact: true,
      })
      .click();
    const editor = editorOf(page);
    await expect(mainOf(editor)).toContainText('In corso');
    await expect(
      mainOf(editor).getByRole('button', { name: 'Correggi', exact: true }),
    ).toHaveCount(0);
    await expect(mainOf(editor).getByRole('textbox')).toHaveCount(0);
    await leaveRecording(editor);
    const form = await activityEdit(page, item, plan.date);
    await expect(
      form.getByRole('button', { name: /^Fuso orario:/ }),
    ).toBeDisabled();
    await expect(
      form.getByRole('button', { name: 'Aggiungi intervallo', exact: true }),
    ).toBeDisabled();
    await expect(
      form.getByRole('checkbox', { name: 'Sessione', exact: true }),
    ).toBeDisabled();
    await form.getByRole('button', { name: 'Annulla', exact: true }).click();
    await closeInspector(page);
    await chooseViewZone(page, 'America/New_York');
    expect((await runtimeRows(page, item.sourceRef))[0]!.started_at).toBe(
      started!.started_at,
    );
    expect((await runtimeRows(page, item.sourceRef))[0]!.paused).toBe(true);
    await chooseViewZone(page, 'Europe/Rome');
    await openHome(page, plan.date);
    inspector = await openInspector(page, item);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Riprendi');
    await clickLive(page, inspector, item.sourceRef, item.title, 'Termina');
    const [ended] = await runtimeRows(page, item.sourceRef);
    expect(ended).toMatchObject({
      session_ref: started!.session_ref,
      open: false,
      paused: false,
    });
    expect(ended!.ended_at).toEqual(expect.any(String));
    expect(
      (await readRecordings(page, item.sourceRef))[0]!.pause_ranges,
    ).toHaveLength(1);
    await expectQueue(page, item.sourceRef, []);
    await openHome(page, plan.date);
    const persisted = await runtimeRows(page, item.sourceRef);
    expect(persisted[0]!.active_seconds).toBe(ended!.active_seconds);
    expect(persisted[0]!.started_at).toBe(started!.started_at);
    await openHome(page, tomorrow);
    const projected = (await serverRead(
      page,
      `/api/v1/temporal/timeline/window?start_date=${tomorrow}&end_date_exclusive=${dateAfter(tomorrow, 1)}`,
    )) as { items: { schedule_ref?: string }[] };
    // /timeline/window is the accepted Schedule read. It must keep the
    // plan; client execution projection retires the later rendered card.
    expect(
      projected.items.filter((row) => row.schedule_ref === later.schedule_ref),
    ).toHaveLength(1);
    await expect(
      page.locator(`[data-timeline-event="${later.schedule_ref}"]`),
    ).toHaveCount(0);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/children`,
      ),
    ).toEqual(planBefore);
    const completed = await activityEdit(page, item, plan.date);
    await expect(
      completed.getByRole('button', { name: /^Fuso orario:/ }),
    ).toBeDisabled();
    await completed
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
  } finally {
    await user.close();
  }
});

test('Live independent part played on a past plan starts now and cancellation of deletion retains its live identity and pending sibling', async ({
  browser,
}, info) => {
  test.setTimeout(150_000);
  const user = await recordingAccount(browser, info, 2);
  const { page } = user;
  try {
    const date = scenarioDate(-2);
    const item = await authorRecording(page, {
      date,
      main: false,
      names: ['Lettura', 'Esercizi'],
    });
    const parts = await definitions(page, item.sourceRef);
    const reading = parts.find(
      (row) => row.display_name === 'Lettura',
    )!.schedule_ref;
    const exercises = parts.find(
      (row) => row.display_name === 'Esercizi',
    )!.schedule_ref;
    await expectQueue(page, item.sourceRef, [reading, exercises]);
    const inspector = await openInspector(page, item);
    const before = Date.now();
    await clickLive(page, inspector, item.sourceRef, 'Lettura', 'Avvia');
    const [fact] = await runtimeRows(page, item.sourceRef);
    expect(Date.parse(fact!.started_at)).toBeGreaterThanOrEqual(before - 2_000);
    expect(fact!.planned_schedule_ref).toBe(reading);
    await expectQueue(page, item.sourceRef, [exercises]);
    await inspector
      .getByRole('button', {
        name: 'Registrazioni delle Sessioni',
        exact: true,
      })
      .click();
    const editor = editorOf(page);
    const row = namedOf(editor, 'Lettura');
    await expect(
      row.getByRole('button', { name: 'Correggi', exact: true }),
    ).toHaveCount(0);
    await stageRemoval(page, row);
    expect((await runtimeRows(page, item.sourceRef))[0]).toMatchObject({
      session_ref: fact!.session_ref,
      open: true,
    });
    await editor
      .getByRole('button', { name: 'Chiudi registrazioni', exact: true })
      .click();
    const discard = page.getByRole('alertdialog', {
      name: 'Modifiche non salvate',
    });
    await discard
      .getByRole('button', { name: 'Continua a modificare', exact: true })
      .click();
    await expect(editor).toBeVisible();
    await discardRecording(page, editor);
    expect((await runtimeRows(page, item.sourceRef))[0]!.open).toBe(true);
    const editingLive = await activityEdit(page, item, date);
    await expect(
      editingLive.getByRole('button', { name: /^Fuso orario:/ }),
    ).toBeDisabled();
    await expect(
      editingLive.getByRole('button', {
        name: 'Aggiungi intervallo',
        exact: true,
      }),
    ).toBeDisabled();
    await expect(
      editingLive.getByRole('checkbox', { name: 'Sessione', exact: true }),
    ).toBeDisabled();
    await editingLive
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    await openHome(page, date);
    const running = await openInspector(page, item);
    await clickLive(page, running, item.sourceRef, 'Lettura', 'Termina');
    await closeInspector(page);
    const card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await card.focus();
    await card.press('Enter');
    await expect(editorOf(page)).toBeVisible();
    await expect(namedOf(editorOf(page), 'Lettura')).toContainText('Lettura');
    await leaveRecording(editorOf(page));
    await markQuick(page, card, item.sourceRef, 'Esercizi');
    await expectQueue(page, item.sourceRef, []);
    const editor2 = await openRecording(page, item, date);
    await stageRemoval(page, namedOf(editor2, 'Lettura'));
    await saveRecording(page, editor2, item.sourceRef);
    await expectQueue(page, item.sourceRef, [reading]);
    expect(await declarations(page, item.sourceRef)).toEqual([
      expect.objectContaining({ planned_schedule_ref: exercises }),
    ]);
    const card2 = await reviewCard(page, item.title);
    await card2
      .getByRole('button', { name: 'Registra: Lettura', exact: true })
      .click();
    await fillRecording(
      namedOf(editorOf(page), 'Lettura'),
      date,
      '09:05',
      '09:20',
    );
    await saveRecording(page, editorOf(page), item.sourceRef);
    const [replacement] = await readRecordings(page, item.sourceRef);
    expect(replacement!.session_ref).not.toBe(fact!.session_ref);
    expect(replacement!.planned_schedule_ref).toBe(reading);
    await expectQueue(page, item.sourceRef, []);
  } finally {
    await user.close();
  }
});

test('Live main on a past plan cascades Pause and Stop but Resume leaves children paused and Review retains only untouched parts', async ({
  browser,
}, info) => {
  test.setTimeout(150_000);
  const user = await recordingAccount(browser, info, 3);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const item = await authorRecording(page, {
      date,
      main: true,
      names: ['Studio', 'Scrittura', 'Ripasso'],
    });
    const parts = await definitions(page, item.sourceRef);
    await expectQueue(page, item.sourceRef, [
      null,
      ...parts.map((row) => row.schedule_ref),
    ]);
    const blocked = await reviewCard(page, item.title);
    for (const name of ['Studio', 'Scrittura', 'Ripasso']) {
      await expect(
        blocked.getByRole('button', { name: `Registra: ${name}`, exact: true }),
      ).toBeDisabled();
      await expect(
        blocked.getByRole('button', {
          name: `Non svolta: ${name}`,
          exact: true,
        }),
      ).toBeDisabled();
    }
    const inspector = await openInspector(page, item);
    await expect(
      liveButtons(inspector, 'Studio').getByRole('button', { name: 'Avvia' }),
    ).toHaveCount(0);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Avvia');
    await clickLive(page, inspector, item.sourceRef, 'Studio', 'Avvia');
    await clickLive(page, inspector, item.sourceRef, 'Scrittura', 'Avvia');
    const initial = await runtimeRows(page, item.sourceRef);
    expect(initial.filter((row) => row.open)).toHaveLength(3);
    // While an enclosing main is open its named siblings are not overdue.
    await expectQueue(page, item.sourceRef, []);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Pausa');
    expect(
      (await runtimeRows(page, item.sourceRef)).every((row) => row.paused),
    ).toBe(true);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Riprendi');
    const resumed = await runtimeRows(page, item.sourceRef);
    expect(
      resumed.find((row) => row.planned_schedule_ref === null)!.paused,
    ).toBe(false);
    expect(
      resumed
        .filter((row) => row.planned_schedule_ref !== null)
        .every((row) => row.paused),
    ).toBe(true);
    await clickLive(page, inspector, item.sourceRef, 'Studio', 'Riprendi');
    await clickLive(page, inspector, item.sourceRef, item.title, 'Termina');
    const finished = await runtimeRows(page, item.sourceRef);
    expect(finished).toHaveLength(3);
    expect(finished.every((row) => !row.open && row.ended_at !== null)).toBe(
      true,
    );
    const parent = finished.find((row) => row.planned_schedule_ref === null)!;
    for (const child of finished.filter(
      (row) => row.planned_schedule_ref !== null,
    )) {
      expect(Date.parse(child.started_at)).toBeGreaterThanOrEqual(
        Date.parse(parent.started_at),
      );
      expect(Date.parse(child.ended_at!)).toBeLessThanOrEqual(
        Date.parse(parent.ended_at!),
      );
      expect(initial.some((row) => row.session_ref === child.session_ref)).toBe(
        true,
      );
    }
    const pending = parts.find((row) => row.display_name === 'Ripasso')!;
    await expectQueue(page, item.sourceRef, [pending.schedule_ref]);
    await closeInspector(page);
    const card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await markQuick(page, card, item.sourceRef, 'Ripasso');
    await expectQueue(page, item.sourceRef, []);
    expect(await readRecordings(page, item.sourceRef)).toHaveLength(3);
    const editor = await openRecording(page, item, date);
    // Use the owning action group; never allow orphaning the two real children.
    await expect(
      mainOf(editor)
        .locator('.timeline-session-editor__actions')
        .first()
        .getByRole('button', { name: 'Elimina registrazione', exact: true }),
    ).toBeDisabled();
    await leaveRecording(editor);
  } finally {
    await user.close();
  }
});

test('Stopping a current all-day main exposes untouched children immediately without waiting for the plan end', async ({
  browser,
}, info) => {
  test.setTimeout(120_000);
  const user = await recordingAccount(browser, info, 4);
  const { page } = user;
  try {
    const date = scenarioDate(0);
    const item = await authorRecording(page, {
      date,
      allDay: true,
      main: true,
      names: ['Da compilare', 'Da leggere'],
    });
    const parts = await definitions(page, item.sourceRef);
    await expectQueue(page, item.sourceRef, []);
    const inspector = await openInspector(page, item);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Avvia');
    await expectQueue(page, item.sourceRef, []);
    await clickLive(page, inspector, item.sourceRef, item.title, 'Termina');
    await expectQueue(
      page,
      item.sourceRef,
      parts.map((row) => row.schedule_ref),
    );
    await closeInspector(page);
    const card = await reviewCard(page, item.title);
    await expect(card.locator('.home-past-card__time')).toContainText(
      'Tutto il giorno',
    );
    await markQuick(page, card, item.sourceRef, 'Da compilare');
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await expectQueue(page, item.sourceRef, [
      parts.find((row) => row.display_name === 'Da leggere')!.schedule_ref,
    ]);
    await page.reload();
    const remaining = await reviewCard(page, item.title);
    await expect(remaining.getByRole('listitem')).toHaveCount(1);
    await markQuick(page, remaining, item.sourceRef, 'Da leggere');
    await expectQueue(page, item.sourceRef, []);
    expect(await readRecordings(page, item.sourceRef)).toHaveLength(1);
    expect(await declarations(page, item.sourceRef)).toHaveLength(2);
  } finally {
    await user.close();
  }
});

test('Main recording survives correction and cancelled removal, then cycles through deletion, non-performance, reopening and re-recording', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 5);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const item = await authorRecording(page, { date, main: true });
    await expectQueue(page, item.sourceRef, [null]);
    let editor = await openRecording(page, item, date);
    await fillRecording(mainOf(editor), date);
    await saveRecording(page, editor, item.sourceRef);
    const [original] = await readRecordings(page, item.sourceRef);
    await expectQueue(page, item.sourceRef, []);
    editor = await openRecording(page, item, date);
    await mainOf(editor)
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await setClock(mainOf(editor), 1, 'Fine', date, '09:25');
    await saveRecording(page, editor, item.sourceRef);
    const [corrected] = await readRecordings(page, item.sourceRef);
    expect(corrected!.session_ref).toBe(original!.session_ref);
    expect(corrected!.timing_material_state_ref).not.toBe(
      original!.timing_material_state_ref,
    );
    editor = await openRecording(page, item, date);
    await mainOf(editor)
      .getByRole('button', { name: 'Elimina registrazione', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Eliminare la registrazione?' })
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    expect(await readRecordings(page, item.sourceRef)).toEqual([corrected]);
    await stageRemoval(page, mainOf(editor));
    await discardRecording(page, editor);
    expect(await readRecordings(page, item.sourceRef)).toEqual([corrected]);
    editor = await openRecording(page, item, date);
    await stageRemoval(page, mainOf(editor));
    await saveRecording(page, editor, item.sourceRef);
    expect(await readRecordings(page, item.sourceRef)).toEqual([]);
    await expectQueue(page, item.sourceRef, [null]);
    const card = await reviewCard(page, item.title);
    await markQuick(page, card, item.sourceRef, 'Sessione attività');
    await expectQueue(page, item.sourceRef, []);
    expect(await declarations(page, item.sourceRef)).toEqual([
      expect.objectContaining({ planned_schedule_ref: null }),
    ]);
    editor = await openRecording(page, item, date);
    await mainOf(editor)
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    await expectQueue(page, item.sourceRef, [null]);
    editor = await openRecording(page, item, date);
    await fillRecording(mainOf(editor), date, '10:00', '10:30');
    await saveRecording(page, editor, item.sourceRef);
    const [replacement] = await readRecordings(page, item.sourceRef);
    expect(replacement!.session_ref).not.toBe(original!.session_ref);
    expect(await declarations(page, item.sourceRef)).toEqual([]);
    const form = await activityEdit(page, item, date);
    await expect(
      form.getByRole('button', { name: /^Fuso orario:/ }),
    ).toBeDisabled();
    const renamed = item.title + ' rinominata';
    await form
      .getByRole('textbox', { name: 'Titolo', exact: true })
      .fill(renamed);
    await saveActivityEdit(page, form, item.sourceRef);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/profile`,
      ),
    ).toMatchObject({ title: renamed });
    expect(await readRecordings(page, item.sourceRef)).toEqual([replacement]);
    await expectQueue(page, item.sourceRef, []);
  } finally {
    await user.close();
  }
});

test('All-day independent recordings disambiguate the repeated Rome hour, survive viewing-zone changes and retain an unresolved sibling', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 6);
  const { page } = user;
  try {
    const today = Temporal.Now.plainDateISO('Europe/Rome');
    let fallback = Temporal.PlainDate.from({
      year: today.year,
      month: 10,
      day: 31,
    });
    fallback = fallback.subtract({ days: fallback.dayOfWeek % 7 });
    if (Temporal.PlainDate.compare(fallback, today) >= 0) {
      fallback = Temporal.PlainDate.from({
        year: today.year - 1,
        month: 10,
        day: 31,
      });
      fallback = fallback.subtract({ days: fallback.dayOfWeek % 7 });
    }
    const date = fallback.toString();
    const item = await authorRecording(page, {
      date,
      allDay: true,
      main: false,
      names: ['Ora ripetuta', 'Resta aperta'],
    });
    const parts = await definitions(page, item.sourceRef);
    const first = parts.find(
      (row) => row.display_name === 'Ora ripetuta',
    )!.schedule_ref;
    const other = parts.find(
      (row) => row.display_name === 'Resta aperta',
    )!.schedule_ref;
    let editor = await openRecording(page, item, date);
    const row = namedOf(editor, 'Ora ripetuta');
    await fillRecording(row, date, '02:10', '02:20');
    await selectRecordingOccurrence(row, 1, 'Inizio', 'earlier');
    await selectRecordingOccurrence(row, 1, 'Fine', 'later');
    await saveRecording(page, editor, item.sourceRef);
    const [fact] = await readRecordings(page, item.sourceRef);
    expect(fact!.planned_schedule_ref).toBe(first);
    expect(Date.parse(fact!.ended_at!) - Date.parse(fact!.started_at)).toBe(
      70 * 60_000,
    );
    await expectQueue(page, item.sourceRef, [other]);
    await chooseViewZone(page, 'America/New_York');
    expect(await readRecordings(page, item.sourceRef)).toEqual([fact]);
    await chooseViewZone(page, 'Europe/Rome');
    editor = await openRecording(page, item, date);
    await namedOf(editor, 'Ora ripetuta')
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await expect(
      namedOf(editor, 'Ora ripetuta').getByRole('combobox', {
        name: 'Intervallo 1 · Fine · occorrenza dell’ora',
      }),
    ).toHaveValue('later');
    await setClock(namedOf(editor, 'Ora ripetuta'), 1, 'Fine', date, '02:25');
    // Editing a civil clock deliberately clears its DST choice: choose the
    // second occurrence again rather than relying on an obsolete selection.
    await selectRecordingOccurrence(
      namedOf(editor, 'Ora ripetuta'),
      1,
      'Fine',
      'later',
    );
    await saveRecording(page, editor, item.sourceRef);
    const [corrected] = await readRecordings(page, item.sourceRef);
    expect(corrected!.session_ref).toBe(fact!.session_ref);
    expect(
      Date.parse(corrected!.ended_at!) - Date.parse(corrected!.started_at),
    ).toBe(75 * 60_000);
    editor = await openRecording(page, item, date);
    await stageRemoval(page, namedOf(editor, 'Ora ripetuta'));
    await unresolvedRow(editor, 'Ora ripetuta')
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    await expectQueue(page, item.sourceRef, [other]);
    expect(await readRecordings(page, item.sourceRef)).toEqual([]);
    expect(await declarations(page, item.sourceRef)).toEqual([
      expect.objectContaining({ planned_schedule_ref: first }),
    ]);
    const card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await markQuick(page, card, item.sourceRef, 'Resta aperta');
    await expectQueue(page, item.sourceRef, []);
    expect(await definitions(page, item.sourceRef)).toEqual(parts);
  } finally {
    await user.close();
  }
});

test('One hundred real configured parts retain 98 pending siblings, Activity colors, Objectives, search and independent bounded scrolls', async ({
  browser,
}, info) => {
  // 100 actual controls and their persisted definitions, rather than a mocked queue.
  test.setTimeout(300_000);
  const user = await recordingAccount(browser, info, 7);
  const { page } = user;
  try {
    await page.setViewportSize({ width: 1440, height: 800 });
    const date = scenarioDate(-1);
    const areaName = uniqueTitle('Area registrazioni');
    const areaRef = await seedExistingArea(page, areaName, '#3B82F6');
    const names = Array.from(
      { length: 100 },
      (_, index) => `Parte ${String(index + 1).padStart(3, '0')}`,
    );
    const item = await authorRecording(page, {
      date,
      main: true,
      names,
      lifeArea: areaName,
      objective: 'Risultato da confermare',
    });
    const parts = await definitions(page, item.sourceRef);
    expect(parts).toHaveLength(100);
    const objectives = await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
    );
    let editor = await openRecording(page, item, date);
    await fillRecording(mainOf(editor), date);
    await saveRecording(page, editor, item.sourceRef);
    const others = [];
    for (let index = 0; index < 12; index++) {
      others.push(
        await authorRecording(page, {
          date,
          main: false,
          names: ['Da leggere'],
          lifeArea: areaName,
        }),
      );
    }
    let card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(100);
    const outer = page.locator('.home-resolution-list');
    const inner = card.locator('.home-review-card__sessions ul');
    await expectScrollable(inner);
    await expect(card).toHaveCSS('--home-past-accent', '#3B82F6');
    const search = page.getByRole('searchbox', {
      name: 'Cerca in Da registrare',
    });
    await search.fill('');
    await expect(
      page.getByRole('article', { name: /^Da registrare:/ }),
    ).toHaveCount(13);
    await expectScrollable(outer);
    const outerTop = await outer.evaluate((node) => node.scrollTop);
    await inner.evaluate((node) => {
      node.scrollTop = node.scrollHeight;
    });
    expect(await outer.evaluate((node) => node.scrollTop)).toBe(outerTop);
    await search.fill('Parte 100');
    await expect(card).toBeVisible();
    await expect(
      page.getByRole('article', { name: /^Da registrare:/ }),
    ).toHaveCount(1);
    await markQuick(page, card, item.sourceRef, 'Parte 100');
    const absent = parts.find(
      (row) => row.display_name === 'Parte 100',
    )!.schedule_ref;
    await expectQueue(
      page,
      item.sourceRef,
      parts
        .filter((row) => row.schedule_ref !== absent)
        .map((row) => row.schedule_ref),
    );
    await search.fill('Parte 001');
    await card
      .getByRole('button', { name: 'Registra: Parte 001', exact: true })
      .click();
    editor = editorOf(page);
    await unresolvedRow(editor, 'Parte 001')
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    const recorded = parts.find(
      (row) => row.display_name === 'Parte 001',
    )!.schedule_ref;
    await expectQueue(
      page,
      item.sourceRef,
      parts
        .filter((row) => ![absent, recorded].includes(row.schedule_ref))
        .map((row) => row.schedule_ref),
    );
    expect(await readRecordings(page, item.sourceRef)).toHaveLength(2);
    expect(await declarations(page, item.sourceRef)).toHaveLength(1);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
      ),
    ).toEqual(objectives);
    await openHome(page, date);
    card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(98);
    await expect(card).toHaveCSS('--home-past-accent', '#3B82F6');
    for (const other of others) {
      const [part] = await definitions(page, other.sourceRef);
      await expectQueue(page, other.sourceRef, [part!.schedule_ref]);
    }
    expect(
      (
        (await serverRead(page, '/api/v1/temporal/life-areas')) as {
          life_area_ref: string;
        }[]
      ).some((row) => row.life_area_ref === areaRef),
    ).toBe(true);
    await page.getByRole('tab', { name: 'Cronologia', exact: true }).click();
    await page
      .getByRole('searchbox', { name: 'Cerca nella Cronologia' })
      .fill('');
    await expect(page.locator('.home-past-card--activity')).toHaveCount(13);
    await expectScrollable(page.locator('.home-resolution-list'));
    await expect(
      page.locator('.home-past-card--activity').filter({ hasText: item.title }),
    ).toHaveCSS('--home-past-accent', '#3B82F6');
  } finally {
    await user.close();
  }
});

test('Invalid recording never writes and a lost successful response retries the same operation without duplicate facts or collateral resolution', async ({
  browser,
}, info) => {
  test.setTimeout(150_000);
  const user = await recordingAccount(browser, info, 8);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const item = await authorRecording(page, {
      date,
      main: false,
      names: ['Bozza', 'In sospeso'],
    });
    const parts = await definitions(page, item.sourceRef);
    const first = parts.find(
      (row) => row.display_name === 'Bozza',
    )!.schedule_ref;
    const pending = parts.find(
      (row) => row.display_name === 'In sospeso',
    )!.schedule_ref;
    const editor = await openRecording(page, item, date);
    const row = namedOf(editor, 'Bozza');
    await fillRecording(row, date, '09:25', '09:10');
    const requests: string[] = [];
    page.on('request', (request) => {
      if (
        request.method() === 'POST' &&
        request.url().endsWith(batchPath(item.sourceRef))
      )
        requests.push(request.postData()!);
    });
    await editor
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    await expect(editor).toContainText('Correggi i campi rossi.');
    expect(requests).toEqual([]);
    expect(await readRecordings(page, item.sourceRef)).toEqual([]);
    await expectQueue(page, item.sourceRef, [first, pending]);
    await setClock(row, 1, 'Fine', date, '09:40');
    // Deliver the POST to the real backend and lose only its response. The
    // oracle reads the committed row before the browser retries its draft.
    let acceptedStatus = 0;
    await page.route(
      '**' + batchPath(item.sourceRef),
      async (route) => {
        const accepted = await route.fetch();
        acceptedStatus = accepted.status();
        await route.abort('failed');
      },
      { times: 1 },
    );
    await editor
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    await expect(
      editor.getByRole('button', { name: 'Salva modifiche', exact: true }),
    ).toBeEnabled();
    await expect.poll(() => acceptedStatus).toBe(201);
    await expect(editor).toBeVisible();
    const committed = await readRecordings(page, item.sourceRef);
    expect(committed).toHaveLength(1);
    await expect(
      row.getByRole('textbox', { name: 'Intervallo 1 · Fine: minuti' }),
    ).toHaveValue('40');
    await saveRecording(page, editor, item.sourceRef);
    expect(requests).toHaveLength(2);
    expect(JSON.parse(requests[1]!)).toEqual(JSON.parse(requests[0]!));
    expect(await readRecordings(page, item.sourceRef)).toEqual(committed);
    await expectQueue(page, item.sourceRef, [pending]);
    await openHome(page, date);
    const card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await expect(card).toContainText('In sospeso');
  } finally {
    await user.close();
  }
});

test('Two tabs cannot overwrite a newer accepted correction and stale Save preserves the unsaved clocks until explicit discard', async ({
  browser,
}, info) => {
  test.setTimeout(150_000);
  const user = await recordingAccount(browser, info, 9);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const item = await authorRecording(page, {
      date,
      main: false,
      names: ['Lettura', 'Da rivedere'],
    });
    let editor = await openRecording(page, item, date);
    await fillRecording(namedOf(editor, 'Lettura'), date);
    await saveRecording(page, editor, item.sourceRef);
    const [original] = await readRecordings(page, item.sourceRef);
    editor = await openRecording(page, item, date);
    await namedOf(editor, 'Lettura')
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await setClock(namedOf(editor, 'Lettura'), 1, 'Fine', date, '09:35');
    const otherPage = await page.context().newPage();
    const otherEditor = await openRecording(otherPage, item, date);
    await namedOf(otherEditor, 'Lettura')
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await setClock(namedOf(otherEditor, 'Lettura'), 1, 'Fine', date, '09:40');
    await saveRecording(otherPage, otherEditor, item.sourceRef);
    const accepted = await readRecordings(otherPage, item.sourceRef);
    expect(accepted[0]!.session_ref).toBe(original!.session_ref);
    expect(accepted[0]!.timing_material_state_ref).not.toBe(
      original!.timing_material_state_ref,
    );
    const refusal = page.waitForResponse(
      (response) =>
        response.url().endsWith(batchPath(item.sourceRef)) &&
        response.request().method() === 'POST',
    );
    await editor
      .getByRole('button', { name: 'Salva modifiche', exact: true })
      .click();
    expect((await refusal).status()).toBe(409);
    await expect(editor).toBeVisible();
    await expect(
      namedOf(editor, 'Lettura').getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveValue('35');
    expect(await readRecordings(page, item.sourceRef)).toEqual(accepted);
    await discardRecording(page, editor);
    editor = await openRecording(page, item, date);
    await namedOf(editor, 'Lettura')
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await expect(
      namedOf(editor, 'Lettura').getByRole('textbox', {
        name: 'Intervallo 1 · Fine: minuti',
      }),
    ).toHaveValue('40');
    await discardRecording(page, editor);
    const parts = await definitions(page, item.sourceRef);
    await expectQueue(page, item.sourceRef, [
      parts.find((row) => row.display_name === 'Da rivedere')!.schedule_ref,
    ]);
    await otherPage.close();
  } finally {
    await user.close();
  }
});

test('Recurring instance recording, correction and main non-performance never rewrite neighboring occurrences or their Review targets', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 10);
  const { page } = user;
  try {
    const date = scenarioDate(-4);
    const areaName = uniqueTitle('Area ricorrenza');
    await seedExistingArea(page, areaName, '#A142F4');
    const first = await authorRecording(page, {
      date,
      main: true,
      names: ['Studio', 'Appunti'],
      recurrence: true,
      lifeArea: areaName,
      objective: 'Risultato ricorrente',
    });
    const selectedDate = dateAfter(date, 1);
    const selected = await materializedItem(page, first.title, selectedDate);
    const following = await materializedItem(
      page,
      first.title,
      dateAfter(date, 2),
    );
    expect(
      new Set([first.sourceRef, selected.sourceRef, following.sourceRef]).size,
    ).toBe(3);
    const firstParts = await definitions(page, first.sourceRef);
    const followingParts = await definitions(page, following.sourceRef);
    const parts = await definitions(page, selected.sourceRef);
    const objectives = await serverRead(
      page,
      `/api/v1/temporal/activities/${selected.sourceRef}/objectives`,
    );
    let editor = await openRecording(page, selected, selectedDate);
    await fillRecording(mainOf(editor), selectedDate);
    await unresolvedRow(editor, 'Studio')
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await saveRecording(page, editor, selected.sourceRef);
    const original = await readRecordings(page, selected.sourceRef);
    await expectQueue(page, selected.sourceRef, [
      parts.find((row) => row.display_name === 'Appunti')!.schedule_ref,
    ]);
    await expectQueue(page, first.sourceRef, [
      null,
      ...firstParts.map((row) => row.schedule_ref),
    ]);
    await expectQueue(page, following.sourceRef, [
      null,
      ...followingParts.map((row) => row.schedule_ref),
    ]);
    editor = await openRecording(page, selected, selectedDate);
    await namedOf(editor, 'Studio')
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await setClock(namedOf(editor, 'Studio'), 1, 'Fine', selectedDate, '09:25');
    await saveRecording(page, editor, selected.sourceRef);
    const corrected = await readRecordings(page, selected.sourceRef);
    expect(corrected.map((row) => row.session_ref).sort()).toEqual(
      original.map((row) => row.session_ref).sort(),
    );
    const card = (await reviewCard(page, selected.title)).filter({
      has: page
        .locator('.home-past-card__time')
        .filter({ hasText: selectedDate }),
    });
    await expect(card).toHaveCount(1);
    await markQuick(page, card, selected.sourceRef, 'Appunti');
    await expectQueue(page, selected.sourceRef, []);
    expect(await readRecordings(page, first.sourceRef)).toEqual([]);
    expect(await readRecordings(page, following.sourceRef)).toEqual([]);
    editor = await openRecording(page, selected, selectedDate);
    await stageRemoval(page, namedOf(editor, 'Studio'));
    await expect(
      mainOf(editor).getByRole('button', {
        name: 'Elimina registrazione',
        exact: true,
      }),
    ).toBeDisabled();
    await stageRemoval(
      page,
      editor
        .getByRole('region', { name: 'Sessioni non svolte' })
        .getByRole('listitem')
        .filter({ hasText: 'Appunti' }),
    );
    await stageRemoval(page, mainOf(editor));
    await mainOf(editor)
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await saveRecording(page, editor, selected.sourceRef);
    expect(await readRecordings(page, selected.sourceRef)).toEqual([]);
    expect(await declarations(page, selected.sourceRef)).toHaveLength(3);
    await expectQueue(page, selected.sourceRef, []);
    editor = await openRecording(page, selected, selectedDate);
    await mainOf(editor)
      .getByRole('button', { name: 'Correggi', exact: true })
      .click();
    await saveRecording(page, editor, selected.sourceRef);
    await expectQueue(page, selected.sourceRef, [
      null,
      ...parts.map((row) => row.schedule_ref),
    ]);
    for (const day of [dateAfter(date, 3), date, selectedDate])
      await openHome(page, day);
    expect(await declarations(page, selected.sourceRef)).toEqual([]);
    expect(await readRecordings(page, first.sourceRef)).toEqual([]);
    expect(await readRecordings(page, following.sourceRef)).toEqual([]);
    expect(await declarations(page, first.sourceRef)).toEqual([]);
    expect(await definitions(page, selected.sourceRef)).toEqual(parts);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${selected.sourceRef}/objectives`,
      ),
    ).toEqual(objectives);
    await expectQueue(page, first.sourceRef, [
      null,
      ...firstParts.map((row) => row.schedule_ref),
    ]);
    await expectQueue(page, following.sourceRef, [
      null,
      ...followingParts.map((row) => row.schedule_ref),
    ]);
  } finally {
    await user.close();
  }
});

test('Activity Edit replans concluded independent facts without rewriting them, then removes only a deliberately cleared Session definition', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 11);
  const { page } = user;
  try {
    const date = scenarioDate(-2);
    const future = scenarioDate(3);
    const areaName = uniqueTitle('Area ripianificazione');
    await seedExistingArea(page, areaName, '#0F9D58');
    const item = await authorRecording(page, {
      date,
      main: false,
      names: ['Lettura', 'Esercizi'],
      lifeArea: areaName,
      objective: 'Non confermare implicitamente',
    });
    const parts = await definitions(page, item.sourceRef);
    const reading = parts.find(
      (row) => row.display_name === 'Lettura',
    )!.schedule_ref;
    const other = parts.find(
      (row) => row.display_name === 'Esercizi',
    )!.schedule_ref;
    const objectives = await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
    );
    const editor = await openRecording(page, item, date);
    await fillRecording(namedOf(editor, 'Lettura'), date);
    await saveRecording(page, editor, item.sourceRef);
    const accepted = await readRecordings(page, item.sourceRef);
    let form = await activityEdit(page, item, date);
    await expect(
      form
        .locator(`[data-edit-planned-session="${reading}"]`)
        .getByRole('button', { name: 'Rimuovi Sessione' }),
    ).toHaveCount(0);
    await expect(
      form.getByRole('checkbox', { name: 'Sessione', exact: true }),
    ).toBeDisabled();
    await expect(
      form.getByRole('button', { name: /^Fuso orario:/ }),
    ).toBeEnabled();
    await setPlanDate(form, 'inizio', future);
    await setPlanDate(form, 'fine', future);
    await saveActivityEdit(page, form, item.sourceRef);
    expect(await readRecordings(page, item.sourceRef)).toEqual(accepted);
    await expectQueue(page, item.sourceRef, []);
    await openHome(page, future);
    const moved = await materializedItem(page, item.title, future);
    expect(moved.sourceRef).toBe(item.sourceRef);
    form = await activityEdit(page, moved, future);
    await setPlanDate(form, 'inizio', date);
    await setPlanDate(form, 'fine', date);
    await saveActivityEdit(page, form, item.sourceRef);
    await expectQueue(page, item.sourceRef, [other]);
    expect(await readRecordings(page, item.sourceRef)).toEqual(accepted);
    form = await activityEdit(page, item, date);
    await form.getByRole('button', { name: /^Elimina registrazione/ }).click();
    await page
      .getByRole('alertdialog', { name: 'Eliminare la registrazione?' })
      .getByRole('button', { name: 'Sì, elimina', exact: true })
      .click();
    const config = form.locator(`[data-edit-planned-session="${reading}"]`);
    await expect(
      config.getByRole('button', { name: 'Rimuovi Sessione', exact: true }),
    ).toBeEnabled();
    await config
      .getByRole('button', { name: 'Rimuovi Sessione', exact: true })
      .click();
    expect(await readRecordings(page, item.sourceRef)).toEqual(accepted);
    expect(await definitions(page, item.sourceRef)).toEqual(parts);
    await saveActivityEdit(page, form, item.sourceRef);
    expect(await readRecordings(page, item.sourceRef)).toEqual([]);
    expect(
      (await definitions(page, item.sourceRef)).map((row) => row.schedule_ref),
    ).toEqual([other]);
    await expectQueue(page, item.sourceRef, [other]);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
      ),
    ).toEqual(objectives);
    const card = await reviewCard(page, item.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await expect(card).toContainText('Esercizi');
    await expect(
      card.getByRole('button', { name: 'Registra: Lettura', exact: true }),
    ).toHaveCount(0);
  } finally {
    await user.close();
  }
});

test('Cancelling Activity hard deletion preserves the graph and confirming removes recordings, outcomes and Review while retaining shared Area and another Activity', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 12);
  const { page } = user;
  try {
    const date = scenarioDate(-1);
    const areaName = uniqueTitle('Area condivisa');
    const areaRef = await seedExistingArea(page, areaName, '#DB4437');
    const survivor = await authorRecording(page, {
      date,
      main: false,
      names: ['Da leggere'],
      lifeArea: areaName,
    });
    const item = await authorRecording(page, {
      date,
      main: true,
      names: ['Studio', 'Assente', 'In sospeso'],
      lifeArea: areaName,
      objective: 'Obiettivo eliminato col proprietario',
    });
    const editor = await openRecording(page, item, date);
    await fillRecording(mainOf(editor), date);
    await unresolvedRow(editor, 'Studio')
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await unresolvedRow(editor, 'Assente')
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await saveRecording(page, editor, item.sourceRef);
    const facts = await readRecordings(page, item.sourceRef);
    const marks = await declarations(page, item.sourceRef);
    const parts = await definitions(page, item.sourceRef);
    const objectives = await serverRead(
      page,
      `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
    );
    const inspector = await openInspector(page, item);
    await inspector
      .getByRole('button', { name: 'Elimina', exact: true })
      .click();
    await page
      .getByRole('alertdialog', { name: 'Elimina attività' })
      .getByRole('button', { name: 'Annulla', exact: true })
      .click();
    expect(await readRecordings(page, item.sourceRef)).toEqual(facts);
    expect(await declarations(page, item.sourceRef)).toEqual(marks);
    expect(
      await serverRead(
        page,
        `/api/v1/temporal/activities/${item.sourceRef}/objectives`,
      ),
    ).toEqual(objectives);
    await expectQueue(page, item.sourceRef, [
      parts.find((row) => row.display_name === 'In sospeso')!.schedule_ref,
    ]);
    await closeInspector(page);
    await hardDelete(page, item, 'Elimina definitivamente');
    await expectGone(page, item, facts);
    for (const suffix of ['children', 'objectives']) {
      const response = await page.request.get(
        `/api/v1/temporal/activities/${item.sourceRef}/${suffix}`,
        { headers: { 'X-Dante-Time-Zone': 'Europe/Rome' } },
      );
      // Collection owners can return an empty collection after root deletion.
      if (response.status() === 200) {
        const body = (await response.json()) as
          { schedules: unknown[] } | unknown[];
        if (suffix === 'children')
          expect((body as { schedules: unknown[] }).schedules).toEqual([]);
        else expect(body).toEqual([]);
      } else expect(response.status()).toBe(404);
    }
    await openHome(page, dateAfter(date, 3));
    await openHome(page, date);
    await expect(
      page.locator(`[data-timeline-event="${item.scheduleRef}"]`),
    ).toHaveCount(0);
    await expectQueue(page, item.sourceRef, []);
    const [survivingPart] = await definitions(page, survivor.sourceRef);
    await expectQueue(page, survivor.sourceRef, [survivingPart!.schedule_ref]);
    expect(
      (
        (await serverRead(page, '/api/v1/temporal/life-areas')) as {
          life_area_ref: string;
        }[]
      ).some((row) => row.life_area_ref === areaRef),
    ).toBe(true);
    const card = await reviewCard(page, survivor.title);
    await expect(card.getByRole('listitem')).toHaveCount(1);
    await page
      .getByRole('searchbox', { name: 'Cerca in Da registrare' })
      .fill(item.title);
    await expect(
      page.getByRole('article', {
        name: `Da registrare: ${item.title}`,
        exact: true,
      }),
    ).toHaveCount(0);
  } finally {
    await user.close();
  }
});

test('Deleting a recorded recurrence occurrence never resurrects it and whole-series deletion cleans a live neighboring graph without touching another Activity', async ({
  browser,
}, info) => {
  test.setTimeout(180_000);
  const user = await recordingAccount(browser, info, 13);
  const { page } = user;
  try {
    const date = scenarioDate(-3);
    const survivor = await authorRecording(page, {
      date,
      main: false,
      names: ['Indipendente'],
    });
    const first = await authorRecording(page, {
      date,
      main: true,
      names: ['Studio', 'Appunti'],
      recurrence: true,
      objective: 'Risultato della serie',
    });
    const selectedDate = dateAfter(date, 1);
    const selected = await materializedItem(page, first.title, selectedDate);
    const followingDate = dateAfter(date, 2);
    const following = await materializedItem(page, first.title, followingDate);
    const editor = await openRecording(page, selected, selectedDate);
    await fillRecording(mainOf(editor), selectedDate);
    await unresolvedRow(editor, 'Studio')
      .getByRole('button', { name: 'Registra', exact: true })
      .click();
    await unresolvedRow(editor, 'Appunti')
      .getByRole('button', { name: 'Non svolta', exact: true })
      .click();
    await saveRecording(page, editor, selected.sourceRef);
    const selectedFacts = await readRecordings(page, selected.sourceRef);
    // The series can contain more mounted Activities than the two selected
    // below. Include batched Session reads, but not the API absence probes.
    const missingActivities: string[] = [];
    page.on('response', (response) => {
      if (response.status() !== 404 || response.request().method() !== 'GET')
        return;
      const path = new URL(response.url()).pathname;
      if (
        path.startsWith('/api/v1/temporal/activities/') ||
        path === '/api/v1/temporal/subject-session-lists'
      )
        missingActivities.push(path);
    });
    const instanceReads = trackDeletedSubjectReads(
      page,
      'activities',
      selected.sourceRef,
      'recurring-delete',
    );
    await hardDelete(page, selected, 'Solo questa istanza');
    await expectGone(page, selected, selectedFacts);
    for (const day of [followingDate, dateAfter(date, 3), selectedDate])
      await openHome(page, day);
    await expect(
      page.locator(`[data-timeline-event="${selected.scheduleRef}"]`),
    ).toHaveCount(0);
    const retained = await materializedItem(
      page,
      following.title,
      followingDate,
    );
    expect(retained.sourceRef).toBe(following.sourceRef);
    const inspector = await openInspector(page, retained);
    await clickLive(
      page,
      inspector,
      retained.sourceRef,
      retained.title,
      'Avvia',
    );
    await clickLive(page, inspector, retained.sourceRef, 'Studio', 'Avvia');
    const live = await readRecordings(page, retained.sourceRef);
    expect(live).toHaveLength(2);
    expect(live.every((row) => row.ended_at === null)).toBe(true);
    await closeInspector(page);
    const seriesReads = trackDeletedSubjectReads(
      page,
      'activities',
      retained.sourceRef,
      'recurring-delete',
    );
    await hardDelete(page, retained, 'Tutta la serie');
    await expectGone(page, retained, live);
    await expectGone(page, first, []);
    await expectGone(page, selected, selectedFacts);
    for (const day of [date, selectedDate, followingDate, dateAfter(date, 3)]) {
      await openHome(page, day);
      await expect(
        page.locator('[data-timeline-event]').filter({
          has: page.getByRole('button', { name: first.title, exact: true }),
        }),
      ).toHaveCount(0);
    }
    const [surviving] = await definitions(page, survivor.sourceRef);
    await expectQueue(page, survivor.sourceRef, [surviving!.schedule_ref]);
    expect(await readRecordings(page, survivor.sourceRef)).toEqual([]);
    const card = await reviewCard(page, first.title);
    await expect(card).toHaveCount(0);
    expect({ instance: instanceReads(), series: seriesReads() }).toEqual({
      instance: { confirmed: true, reads: [] },
      series: { confirmed: true, reads: [] },
    });
    expect(missingActivities).toEqual([]);
  } finally {
    await user.close();
  }
});
