import { randomUUID } from 'node:crypto';

import { Temporal } from '@dante/time';
import {
  expect,
  test,
  type Locator,
  type Page,
  type TestInfo,
} from '@playwright/test';

import { setTimedDuration } from '../helpers/create-time';
import { trackDeletedSubjectReads } from '../helpers/deleted-subject-reads';

const password = 'correct horse battery staple';
const E2E_RESPONSE_TIMEOUT_MS = 10_000;
// Separate scenarios and browsers without relaxing the sign-in rate limit.
const projectEmailOffset: Readonly<Record<string, number>> = {
  chromium: 76,
  firefox: 78,
  webkit: 551,
};

function emailFor(testInfo: TestInfo, slot: 1 | 2): string {
  const offset = projectEmailOffset[testInfo.project.name];
  if (offset === undefined) {
    throw new Error(
      `Unsupported Event closure browser project: ${testInfo.project.name}`,
    );
  }
  return `synthetic.user+e2e-${offset + slot}@example.com`;
}

async function useItalianLocale(page: Page): Promise<void> {
  await page.addInitScript(() => {
    window.localStorage.setItem('dante.locale', 'it');
  });
}

async function signIn(page: Page, email: string): Promise<void> {
  await page.goto('/');
  await expect(
    page.getByRole('heading', { level: 1, name: 'Accedi a DANTE' }),
  ).toBeVisible();
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);

  // Finish the initial Home request before opening a specific date. Otherwise
  // the next response listener can capture the document that is unloading.
  const initialWindow = waitForTimelineRead(page);
  const responsePromise = page.waitForResponse(
    (response) =>
      response.url().endsWith('/api/v1/auth/signin') &&
      response.request().method() === 'POST',
    { timeout: E2E_RESPONSE_TIMEOUT_MS },
  );
  await page.getByRole('button', { name: 'Accedi', exact: true }).click();
  expect((await responsePromise).status()).toBe(200);
  await expect(page).toHaveURL(/\/home(?:\?|$)/);
  expect((await initialWindow).status()).toBe(200);
  await expect(page.locator('.home-shell')).toBeVisible();
}

function waitForTimelineRead(page: Page) {
  return page
    .waitForResponse(
      (response) =>
        response.url().includes('/api/v1/temporal/timeline/window') &&
        response.request().method() === 'GET',
      { timeout: E2E_RESPONSE_TIMEOUT_MS },
    )
    .then(async (response) => {
      const status = response.status();
      const payload = (await response.json()) as unknown;
      return {
        status: () => status,
        json: () => Promise.resolve(payload),
      };
    });
}

function readUnplaced(page: Page) {
  // Legacy canonical activity inventory is no longer fetched automatically
  // by Home. Exercise the authenticated endpoint explicitly after navigation.
  return page.request.get('/api/v1/temporal/activities/unplaced', {
    headers: { 'X-Dante-Time-Zone': 'Europe/Rome' },
  });
}
async function openHome(page: Page, target = '/home'): Promise<void> {
  const timeline = waitForTimelineRead(page);
  await page.goto(target);
  expect((await timeline).status()).toBe(200);
  expect((await readUnplaced(page)).status()).toBe(200);
  await expect(
    page.locator('[data-temporal-read-state="ready"]'),
  ).toBeVisible();
}

async function openCreate(page: Page): Promise<Locator> {
  await page.getByRole('button', { name: 'Aggiungi alla timeline' }).click();
  const dialog = page.locator('[data-temporal-create="composer"]');
  await expect(dialog).toBeVisible();
  await dialog.getByRole('radio', { name: 'Evento' }).click();
  await expect(dialog.getByRole('radio', { name: 'Evento' })).toHaveAttribute(
    'aria-checked',
    'true',
  );
  return dialog;
}

function uuidField(payload: Record<string, unknown>, field: string): string {
  const value = payload[field];
  expect(typeof value).toBe('string');
  if (typeof value !== 'string') {
    throw new Error(`${field} was not a string.`);
  }
  return value;
}

async function createScheduledEvent(
  page: Page,
  title: string,
  configure: (dialog: Locator) => Promise<void>,
): Promise<Record<string, unknown>> {
  const dialog = await openCreate(page);
  await dialog.getByRole('textbox', { name: 'Titolo' }).fill(title);
  await configure(dialog);

  const responsePromise = page.waitForResponse(
    (response) =>
      response.url().endsWith('/api/v1/temporal/authoring/events') &&
      response.request().method() === 'POST',
    { timeout: E2E_RESPONSE_TIMEOUT_MS },
  );
  await dialog.getByRole('button', { name: 'Aggiungi', exact: true }).click();
  let response: Awaited<typeof responsePromise>;
  try {
    response = await responsePromise;
  } catch (error) {
    const alerts = await dialog.locator('[role="alert"]').allTextContents();
    const start = await dialog
      .getByRole('button', { name: /^Data inizio:/ })
      .getAttribute('data-temporal-date')
      .catch(() => null);
    const end = await dialog
      .getByRole('button', { name: /^Data fine:/ })
      .getAttribute('data-temporal-date')
      .catch(() => null);
    throw new Error(
      `Event U2 POST never fired for "${title}". Start=${start}, end=${end}; validation/errors=${JSON.stringify(alerts)}`,
      { cause: error },
    );
  }
  expect(response.status()).toBe(201);
  await expect(dialog).toHaveCount(0);
  const accepted = (await response.json()) as Record<string, unknown>;
  const schedule = accepted.schedule as Record<string, unknown> | null;
  if (
    !schedule ||
    typeof schedule.schedule_ref !== 'string' ||
    typeof schedule.placement_material_state_ref !== 'string'
  ) {
    throw new Error('Event U2 authoring did not persist a canonical Schedule.');
  }
  // Require authoritative server readback before proceeding to placement
  // revisions: an earlier in-flight Timeline GET can resolve first and
  // temporarily replace the just-created card in the client.
  const freshWindow = waitForTimelineRead(page);
  await page.reload();
  const freshResponse = await freshWindow;
  expect(freshResponse.status()).toBe(200);
  const readback = (await freshResponse.json()) as {
    items?: Array<{ schedule_ref?: string }>;
  };
  expect(
    readback.items?.some((item) => item.schedule_ref === schedule.schedule_ref),
  ).toBe(true);
  const placement = schedule.placement as Record<string, unknown>;
  if (
    !placement ||
    (placement.kind !== 'floating_local_interval' &&
      placement.kind !== 'date_span')
  ) {
    throw new Error(
      'Event U2 authoring returned an unexpected placement form.',
    );
  }
  // Adapt U2's nested canonical Schedule to the historical full-stack
  // projection comparison below. No reference or placement is invented.
  return {
    ...accepted,
    schedule_ref: schedule.schedule_ref,
    placement_material_state_ref: schedule.placement_material_state_ref,
    temporal_form:
      placement.kind === 'date_span' ? 'date_span' : 'floating_local',
    ...(placement.kind === 'date_span'
      ? {
          start_date: placement.start_date,
          end_date_exclusive: placement.end_date_exclusive,
        }
      : {}),
  };
}

async function chooseDate(
  dialog: Locator,
  label: 'Data inizio' | 'Data fine',
  date: string,
) {
  const trigger = dialog.getByRole('button', {
    name: new RegExp(`^${label}:`),
  });
  await trigger.click();
  const picker = dialog.getByRole('dialog', { name: label });
  const day = picker.locator(`button[data-temporal-date="${date}"]`);
  await expect(day).toBeVisible();
  await day.click();
  await expect(trigger).toHaveAttribute('data-temporal-date', date);
}

async function chooseFloatingLocalTime(dialog: Locator) {
  await dialog.getByRole('button', { name: /^Fuso orario:/ }).click();
  const zone = dialog
    .page()
    .getByRole('dialog', { name: 'Imposta fuso orario' });
  await zone.getByRole('button', { name: /GMT/ }).click();
  await zone.getByRole('option', { name: /Ora locale/ }).click();
  await zone.getByRole('button', { name: 'OK', exact: true }).click();
  await expect(zone).toHaveCount(0);
  await dialog.getByRole('textbox', { name: 'Inizio: ore' }).fill('10');
  await dialog.getByRole('textbox', { name: 'Inizio: minuti' }).fill('00');
  await setTimedDuration(dialog, 30);
}

function addDays(date: string, days: number): string {
  return Temporal.PlainDate.from(date).add({ days }).toString();
}

test.describe('Timeline B03-E real-stack Event closure', () => {
  test('one-off Event deletion removes its source and Schedule only after confirmation', async ({
    browser,
  }, testInfo) => {
    const context = await browser.newContext({
      ignoreHTTPSErrors: true,
      timezoneId: 'Europe/Rome',
    });
    try {
      const page = await context.newPage();
      await useItalianLocale(page);
      await signIn(page, emailFor(testInfo, 1));
      const day = Temporal.Now.plainDateISO('Europe/Rome')
        .add({ days: 1 })
        .toString();
      await openHome(page, `/home?date=${day}`);
      const title = `Event delete ${randomUUID()}`;
      const created = await createScheduledEvent(
        page,
        title,
        async (dialog) => {
          await chooseDate(dialog, 'Data inizio', day);
          await chooseFloatingLocalTime(dialog);
        },
      );
      const eventRef = uuidField(created, 'event_ref');
      expect(created.temporal_form).toBe('floating_local');
      const scheduleRef = uuidField(created, 'schedule_ref');
      const card = page.locator(`[data-timeline-event="${scheduleRef}"]`);
      await expect(card).toHaveCount(1);
      await card.getByRole('button', { name: title, exact: true }).click();
      const inspector = page.getByRole('dialog', { name: title });
      await expect(
        inspector.getByRole('button', {
          name: 'Elimina Event non disponibile',
          includeHidden: true,
        }),
      ).toHaveCount(0);
      await inspector.getByRole('button', { name: 'Elimina Event' }).click();
      const deleteDialog = page.getByRole('alertdialog', {
        name: 'Elimina evento',
      });
      await expect(
        deleteDialog.getByRole('button', { name: 'Elimina definitivamente' }),
      ).toBeVisible();
      await deleteDialog.getByRole('button', { name: 'Annulla' }).click();
      await expect(deleteDialog).toHaveCount(0);
      await expect(card).toHaveCount(1);

      await inspector.getByRole('button', { name: 'Elimina Event' }).click();
      const afterDelete = trackDeletedSubjectReads(page, 'events', eventRef);
      const deletedResponse = page.waitForResponse(
        (response) =>
          response
            .url()
            .endsWith(`/api/v1/temporal/hard-deletion/${eventRef}`) &&
          response.request().method() === 'DELETE',
        { timeout: E2E_RESPONSE_TIMEOUT_MS },
      );
      // The confirmed Event command reloads Home itself. Start observing
      // before the click and read the window from the new document only.
      const persistedRead = page
        .waitForEvent('framenavigated', {
          predicate: (frame) => frame === page.mainFrame(),
          timeout: 15_000,
        })
        .then(() => waitForTimelineRead(page));
      const [deleted, persisted] = await Promise.all([
        deletedResponse,
        persistedRead,
        deleteDialog
          .getByRole('button', { name: 'Elimina definitivamente' })
          .click(),
      ]);
      expect(deleted.status()).toBe(200);
      expect(deleted.request().postDataJSON()).toMatchObject({
        scope: 'event_once',
        expected_fingerprint: expect.stringMatching(/^[a-f0-9]{64}$/),
      });
      await expect(inspector).toHaveCount(0);
      expect(persisted.status()).toBe(200);
      expect(new URL(page.url()).searchParams.get('date')).toBe(day);
      const window = (await persisted.json()) as
        | { kind: 'empty' }
        | { kind: 'window'; items: Array<{ schedule_ref?: string }> };
      expect(window.kind).toMatch(/^(empty|window)$/);
      if (window.kind === 'window') {
        expect(
          window.items.some((item) => item.schedule_ref === scheduleRef),
        ).toBe(false);
      }
      await expect(
        page.locator('[data-temporal-read-state="ready"]'),
      ).toBeVisible();
      await expect(card).toHaveCount(0);
      expect(afterDelete()).toEqual({ confirmed: true, reads: [] });
    } finally {
      await context.close();
    }
  });

  test('create, reschedule, all-day, multi-day and reload preserve canonical Event truth', async ({
    browser,
  }, testInfo) => {
    const context = await browser.newContext({
      ignoreHTTPSErrors: true,
      timezoneId: 'Europe/Rome',
    });

    try {
      const page = await context.newPage();
      await useItalianLocale(page);
      await signIn(page, emailFor(testInfo, 2));
      // A future date keeps the accepted Schedule outside the historical
      // past-authoring policies while testing the same real DB contracts.
      const today = Temporal.Now.plainDateISO('Europe/Rome')
        .add({ days: 1 })
        .toString();
      await openHome(page, `/home?date=${today}`);
      const browserTag = testInfo.project.name;

      const timedTitle = `B03 E timed ${browserTag}`;
      const timed = await createScheduledEvent(
        page,
        timedTitle,
        async (dialog) => {
          await chooseDate(dialog, 'Data inizio', today);
          await chooseFloatingLocalTime(dialog);
        },
      );
      expect(timed.temporal_form).toBe('floating_local');
      const timedEventRef = uuidField(timed, 'event_ref');
      const timedScheduleRef = uuidField(timed, 'schedule_ref');
      const initialStateRef = uuidField(timed, 'placement_material_state_ref');

      const timedCard = page.locator(
        `[data-timeline-event="${timedScheduleRef}"]`,
      );
      await expect(timedCard).toHaveCount(1);
      await timedCard.scrollIntoViewIfNeeded();
      await expect(timedCard).toBeVisible();

      const revisionTimelineRefresh = waitForTimelineRead(page);
      const revisionResponsePromise = page.waitForResponse(
        (response) =>
          response
            .url()
            .endsWith(
              `/api/v1/temporal/schedules/${timedScheduleRef}/placement`,
            ) && response.request().method() === 'PATCH',
        { timeout: E2E_RESPONSE_TIMEOUT_MS },
      );
      await timedCard.press('Alt+ArrowDown');
      const revisionResponse = await revisionResponsePromise;
      expect(revisionResponse.status()).toBe(200);
      expect((await revisionTimelineRefresh).status()).toBe(200);
      const revised = (await revisionResponse.json()) as Record<
        string,
        unknown
      >;
      expect(revised.schedule_ref).toBe(timedScheduleRef);
      expect(revised.previous_placement_material_state_ref).toBe(
        initialStateRef,
      );
      const revisedStateRef = uuidField(
        revised,
        'placement_material_state_ref',
      );
      expect(revisedStateRef).not.toBe(initialStateRef);
      await expect(timedCard).toHaveAttribute('aria-label', /10:15/);

      const singleDayTitle = `B03 E all-day ${browserTag}`;
      const singleDay = await createScheduledEvent(
        page,
        singleDayTitle,
        async (dialog) => {
          await dialog.getByRole('radio', { name: 'Tutto il giorno' }).click();
          await chooseDate(dialog, 'Data inizio', today);
          await chooseDate(dialog, 'Data fine', today);
        },
      );
      expect(singleDay.temporal_form).toBe('date_span');
      expect(singleDay.start_date).toBe(today);
      expect(singleDay.end_date_exclusive).toBe(addDays(today, 1));
      const singleDayEventRef = uuidField(singleDay, 'event_ref');
      const singleDayScheduleRef = uuidField(singleDay, 'schedule_ref');

      const multiStart = addDays(today, 1);
      const multiEndInclusive = addDays(today, 3);
      const multiDayTitle = `B03 E multi-day ${browserTag}`;
      const multiDay = await createScheduledEvent(
        page,
        multiDayTitle,
        async (dialog) => {
          await dialog.getByRole('radio', { name: 'Tutto il giorno' }).click();
          await chooseDate(dialog, 'Data inizio', multiStart);
          await chooseDate(dialog, 'Data fine', multiEndInclusive);
        },
      );
      expect(multiDay.temporal_form).toBe('date_span');
      expect(multiDay.start_date).toBe(multiStart);
      expect(multiDay.end_date_exclusive).toBe(addDays(multiEndInclusive, 1));
      const multiDayEventRef = uuidField(multiDay, 'event_ref');
      const multiDayScheduleRef = uuidField(multiDay, 'schedule_ref');

      await page.waitForLoadState('networkidle');
      const reloadTimeline = waitForTimelineRead(page);
      await page.reload({
        waitUntil: 'domcontentloaded',
        timeout: E2E_RESPONSE_TIMEOUT_MS,
      });
      const timelineResponse = await reloadTimeline;
      expect(timelineResponse.status()).toBe(200);
      expect((await readUnplaced(page)).status()).toBe(200);
      const timeline = (await timelineResponse.json()) as {
        items?: Array<Record<string, unknown>>;
      };

      const expected = [
        {
          eventRef: timedEventRef,
          scheduleRef: timedScheduleRef,
          stateRef: revisedStateRef,
          form: 'floating_local',
        },
        {
          eventRef: singleDayEventRef,
          scheduleRef: singleDayScheduleRef,
          stateRef: uuidField(singleDay, 'placement_material_state_ref'),
          form: 'date_span',
        },
        {
          eventRef: multiDayEventRef,
          scheduleRef: multiDayScheduleRef,
          stateRef: uuidField(multiDay, 'placement_material_state_ref'),
          form: 'date_span',
        },
      ] as const;

      for (const witness of expected) {
        const item = timeline.items?.find(
          (candidate) => candidate.schedule_ref === witness.scheduleRef,
        );
        expect(item).toBeDefined();
        expect(item?.kind).toBe('scheduled_event');
        expect(item?.event_ref).toBe(witness.eventRef);
        expect(item?.placement_material_state_ref).toBe(witness.stateRef);
        expect(item?.temporal_form).toBe(witness.form);
        expect('activity_ref' in (item ?? {})).toBe(false);
      }

      await expect(
        page.locator(`[data-timeline-event="${timedScheduleRef}"]`),
      ).toHaveCount(1);
      await expect(
        page
          .locator('.timeline-all-day-item')
          .filter({ hasText: singleDayTitle }),
      ).toHaveCount(1);
      await expect(
        page
          .locator('.timeline-all-day-item')
          .filter({ hasText: multiDayTitle }),
      ).toHaveCount(3);
    } finally {
      await context.close();
    }
  });
});
