import { randomUUID } from 'node:crypto';

import { Temporal } from '@dante/time';
import {
  expect,
  type Browser,
  type Locator,
  type Page,
  type TestInfo,
} from '@playwright/test';

/**
 * Real-stack user journeys deliberately do not mock auth, authoring,
 * scheduling, recurrence, materialization or deletion.
 * Each scenario uses a dedicated seeded account; mutations are never shared.
 */
const ACCOUNT_BASE: Readonly<
  Record<
    string,
    {
      lifecycle: number;
      create: number;
      recording: number;
      dailySeries: number;
    }
  >
> = {
  chromium: { lifecycle: 80, create: 553, recording: 595, dailySeries: 616 },
  firefox: { lifecycle: 87, create: 557, recording: 602, dailySeries: 618 },
  webkit: { lifecycle: 94, create: 561, recording: 609, dailySeries: 620 },
};
const CREATE_SLOTS = {
  'area-single': 1,
  'area-recurring': 2,
  'agenda-names': 3,
  'session-names': 4,
} as const;
type BrowserSlot = 1 | 2 | 3 | 4 | 5 | 6 | 7;
type JourneySlot =
  | BrowserSlot
  | keyof typeof CREATE_SLOTS
  | { recording: BrowserSlot }
  | { worlds: 1 | 2 | 3 | 4 | 5 | 6 }
  | { dailySeries: Subject };
const PASSWORD = 'correct horse battery staple';
const REQUEST_TIMEOUT = 25_000;

export type Subject = 'activity' | 'event';
export type Cadence =
  'none' | 'daily' | 'weekly' | 'monthly' | 'yearly' | 'custom';

export type CreatedItem = Readonly<{
  kind: Subject;
  title: string;
  sourceRef: string;
  scheduleRef: string | null;
  firstRef: string | null;
  payload: Record<string, unknown>;
}>;

export type CreateOptions = Readonly<{
  kind: Subject;
  title: string;
  date: string;
  clock?: string;
  allDay?: boolean;
  recurrence?: Cadence;
  interval?: number;
  monthlyOrdinal?: boolean;
  repeatCount?: number;
  objective?: string;
  objectiveQuantity?: number;
  lifeArea?: string;
  plannedSession?: string;
  agenda?: string;
  placementProtected?: boolean;
}>;

export function scenarioEmail(info: TestInfo, slot: JourneySlot): string {
  const base = ACCOUNT_BASE[info.project.name];
  if (base === undefined) {
    throw new Error(
      'No isolated user for browser project ' + info.project.name,
    );
  }
  let account: number;
  if (typeof slot === 'number') account = base.lifecycle + slot;
  else if (typeof slot === 'string') account = base.create + CREATE_SLOTS[slot];
  else if ('worlds' in slot)
    account =
      640 +
      ['chromium', 'firefox', 'webkit'].indexOf(info.project.name) * 6 +
      slot.worlds;
  else if ('dailySeries' in slot)
    account = base.dailySeries + (slot.dailySeries === 'activity' ? 1 : 2);
  else account = base.recording + slot.recording;
  return 'synthetic.user+e2e-' + String(account) + '@example.com';
}

export function scenarioDate(daysAhead = 4): string {
  return Temporal.Now.plainDateISO('Europe/Rome')
    .add({ days: daysAhead })
    .toString();
}

export function dateAfter(date: string, days: number): string {
  return Temporal.PlainDate.from(date).add({ days }).toString();
}

export function uniqueTitle(label: string): string {
  return 'Journey ' + label + ' ' + randomUUID().slice(0, 8);
}

export async function signedInPage(
  browser: Browser,
  info: TestInfo,
  slot: JourneySlot,
): Promise<Readonly<{ page: Page; close: () => Promise<void> }>> {
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    timezoneId: 'Europe/Rome',
    locale: 'it-IT',
  });
  try {
    const page = await context.newPage();
    await page.addInitScript(() => {
      localStorage.setItem('dante.locale', 'it');
    });
    await page.goto('/');
    await expect(
      page.getByRole('heading', { level: 1, name: 'Accedi a DANTE' }),
    ).toBeVisible();
    await page.getByLabel('Email').fill(scenarioEmail(info, slot));
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
    const authentication = page.waitForResponse(
      (response) =>
        response.url().endsWith('/api/v1/auth/signin') &&
        response.request().method() === 'POST',
      { timeout: REQUEST_TIMEOUT },
    );
    await page.getByRole('button', { name: 'Accedi', exact: true }).click();
    expect((await authentication).status()).toBe(200);
    await expect(page).toHaveURL(/\/home(?:\?|$)/);
    await expect(page.locator('.home-shell')).toBeVisible();
    return { page, close: () => context.close() };
  } catch (error) {
    await context.close();
    throw error;
  }
}

export async function openHome(page: Page, date: string): Promise<void> {
  // The initial Timeline window spans seven days before the viewed day and
  // thirty-six days after it (exclusive). Ignore older navigation responses.
  const startDate = dateAfter(date, -7);
  const endDateExclusive = dateAfter(date, 36);
  const read = page.waitForResponse(
    (response) => {
      const url = new URL(response.url());
      return (
        response.request().method() === 'GET' &&
        url.pathname.endsWith('/api/v1/temporal/timeline/window') &&
        url.searchParams.get('start_date') === startDate &&
        url.searchParams.get('end_date_exclusive') === endDateExclusive
      );
    },
    { timeout: REQUEST_TIMEOUT },
  );
  // The network trace proves that HTML, scripts and Timeline APIs may have
  // completed while Playwright still waits indefinitely for DOMContentLoaded.
  // Navigation commit is the appropriate browser boundary for this SPA;
  // the canonical Timeline GET and "ready" assertion below remain mandatory.
  await page.goto('/home?date=' + date, {
    waitUntil: 'commit',
    timeout: 15_000,
  });
  const response = await read;
  expect(response.status(), 'canonical Timeline GET HTTP status').toBe(200);
  try {
    await expect(
      page.locator('[data-temporal-read-state="ready"]'),
    ).toBeVisible({
      timeout: 15_000,
    });
  } catch (reason) {
    // A 200 on the window request is not proof that the SPA successfully
    // rendered it. Distinguish an unavailable Timeline from a slow/absent
    // selector while retaining the original real-stack failure.
    const readState = await page
      .locator('[data-temporal-read-state]')
      .first()
      .getAttribute('data-temporal-read-state')
      .catch(() => null);
    const alerts = await page
      .getByRole('alert')
      .allTextContents()
      .catch(() => []);
    throw new Error(
      'Timeline did not become ready after HTTP ' +
        response.status() +
        ' for ' +
        date +
        '; readState=' +
        String(readState) +
        '; alerts=' +
        JSON.stringify(alerts),
      { cause: reason },
    );
  }
}

export async function reloadHome(page: Page, date: string): Promise<void> {
  await openHome(page, date);
}

export async function openCreate(page: Page, kind: Subject): Promise<Locator> {
  await page.getByRole('button', { name: 'Aggiungi alla timeline' }).click();
  const composer = page.locator('[data-temporal-create="composer"]');
  await expect(composer).toBeVisible();
  if (kind === 'event') {
    await composer.getByRole('radio', { name: 'Evento', exact: true }).click();
    await expect(
      composer.getByRole('radio', { name: 'Evento', exact: true }),
    ).toHaveAttribute('aria-checked', 'true');
  }
  return composer;
}

async function setStartDate(composer: Locator, date: string): Promise<void> {
  const trigger = composer.getByRole('button', { name: /^Data inizio:/ });
  const selected = await trigger.getAttribute('data-temporal-date');
  if (selected !== date) {
    await trigger.click();
    const picker = composer.getByRole('dialog', { name: 'Data inizio' });
    const day = picker.locator('button[data-temporal-date="' + date + '"]');
    // The Create panel inherits the viewed day. A subsequent creation can
    // target an earlier month; neighboring-month cells may be disabled.
    const direction =
      selected !== null &&
      Temporal.PlainDate.compare(
        Temporal.PlainDate.from(date),
        Temporal.PlainDate.from(selected),
      ) < 0
        ? 'Mese precedente'
        : 'Mese successivo';
    for (let offset = 0; offset < 12; offset += 1) {
      if ((await day.isVisible()) && (await day.isEnabled())) break;
      await picker.getByRole('button', { name: direction }).click();
    }
    await expect(day).toBeEnabled();
    await day.click();
  }
  await expect(trigger).toHaveAttribute('data-temporal-date', date);
}

async function setClock(
  composer: Locator,
  value: string,
  startDate: string,
): Promise<void> {
  const trigger = composer.getByRole('button', { name: /^Fuso orario:/ });
  if (!(await trigger.getAttribute('aria-label'))?.includes('Europe/Rome')) {
    await trigger.click();
    await composer
      .getByRole('button', { name: 'Europe/Rome', exact: true })
      .click();
  }
  const [hour, minute] = value.split(':');
  if (hour === undefined || minute === undefined) {
    throw new Error('Clock must be HH:MM: ' + value);
  }
  const end = Temporal.PlainTime.from(value).add({ minutes: 40 });
  await composer.getByRole('textbox', { name: 'Inizio: ore' }).fill(hour);
  await composer.getByRole('textbox', { name: 'Inizio: minuti' }).fill(minute);
  await composer
    .getByRole('textbox', { name: 'Fine: ore' })
    .fill(String(end.hour).padStart(2, '0'));
  await composer
    .getByRole('textbox', { name: 'Fine: minuti' })
    .fill(String(end.minute).padStart(2, '0'));
  // Time controls may roll an intermediate end clock into the next day
  // while their hours/minutes are entered separately. The journey requests
  // a 40-minute intraday placement: author its end *date* explicitly.
  const endDate = composer.getByRole('button', { name: /^Data fine:/ });
  if ((await endDate.getAttribute('data-temporal-date')) !== startDate) {
    await endDate.click();
    const picker = composer.getByRole('dialog', { name: 'Data fine' });
    const day = picker.locator(
      'button[data-temporal-date="' + startDate + '"]',
    );
    for (let offset = 0; offset < 12; offset += 1) {
      if ((await day.isVisible()) && (await day.isEnabled())) break;
      await picker.getByRole('button', { name: 'Mese precedente' }).click();
    }
    await expect(day).toBeEnabled();
    await day.click();
  }
  await expect(endDate).toHaveAttribute('data-temporal-date', startDate);
  await expect(
    composer.getByRole('textbox', { name: 'Fine: ore' }),
  ).toHaveValue(String(end.hour).padStart(2, '0'));
  await expect(
    composer.getByRole('textbox', { name: 'Fine: minuti' }),
  ).toHaveValue(String(end.minute).padStart(2, '0'));
}

export async function configureCreate(
  composer: Locator,
  options: CreateOptions,
): Promise<void> {
  await composer.getByRole('textbox', { name: 'Titolo' }).fill(options.title);
  if (options.lifeArea) {
    // The production Create field is labelled "Area (opzionale)" in both
    // quick and advanced layouts. Fail at this boundary instead of timing
    // out the entire five-minute recurring journey on an obsolete locator.
    const areaInput = composer.getByRole('textbox', {
      name: 'Area (opzionale)',
      exact: true,
    });
    await expect(areaInput).toBeVisible({ timeout: 10_000 });
    await areaInput.fill(options.lifeArea);
    await expect(areaInput).toHaveValue(options.lifeArea);
  }
  if (options.allDay) {
    await composer.getByRole('radio', { name: 'Tutto il giorno' }).click();
  }
  await setStartDate(composer, options.date);
  if (!options.allDay) {
    await setClock(composer, options.clock ?? '09:10', options.date);
  }
  const advanced =
    options.recurrence !== undefined ||
    options.objective !== undefined ||
    options.objectiveQuantity !== undefined ||
    options.plannedSession !== undefined ||
    options.agenda !== undefined ||
    options.placementProtected === true;
  if (advanced) {
    await composer.getByRole('button', { name: /Opzioni avanzate/ }).click();
    // The production data contract uses "advanced" for the expanded form.
    // "is-full" is a layout class, not a third surface state.
    await expect(composer).toHaveAttribute(
      'data-temporal-create-surface',
      'advanced',
    );
    await expect(composer).toHaveClass(/\bis-full\b/);
  }
  if (options.placementProtected) {
    await composer.getByRole('button', { name: 'Blocca spostamenti' }).click();
    await expect(
      composer.getByRole('button', { name: 'Sblocca spostamenti' }),
    ).toHaveAttribute('aria-pressed', 'true');
  }
  if (options.plannedSession) {
    await composer
      .locator('[aria-label="Aggiungi Sessione pianificata"]')
      .getByRole('button', { name: 'Sessione' })
      .click();
    await composer
      .getByRole('textbox', { name: 'Nome Sessione' })
      .fill(options.plannedSession);
  }
  if (options.agenda) {
    await composer
      .getByRole('button', { name: 'Aggiungi punto alla scaletta' })
      .click();
    await composer
      .getByRole('textbox', { name: 'Punto scaletta 1' })
      .fill(options.agenda);
  }
  if (options.objective) {
    const addObjective = composer.getByRole('button', {
      name: '+ Obiettivo',
      exact: true,
    });
    // This is the public Create control. Fail at this exact boundary if
    // product copy changes, instead of consuming the five-minute journey.
    await expect(addObjective).toBeVisible({ timeout: 10_000 });
    await addObjective.click();
    await composer
      .getByRole('textbox', { name: 'Obiettivo 1' })
      .fill(options.objective);
    if (options.objectiveQuantity !== undefined) {
      await composer
        .getByRole('combobox', {
          name: 'Tipo risultato obiettivo 1',
        })
        .selectOption('quantity');
      await composer
        .getByRole('spinbutton', { name: 'Target obiettivo' })
        .fill(String(options.objectiveQuantity));
      await composer
        .getByRole('textbox', { name: 'Unità obiettivo' })
        .fill('ore');
    }
  }
  if (options.recurrence && options.recurrence !== 'none') {
    const panel = composer.getByRole('region', {
      name: 'Ripetizione',
      exact: true,
    });
    await panel
      .getByRole('combobox', { name: 'Ripeti' })
      .selectOption(options.recurrence);
    await expect(panel).toHaveAttribute('data-recurrence-expanded', 'true');
    if (options.monthlyOrdinal) {
      if (options.recurrence !== 'monthly') {
        throw new Error('Ordinal weekdays require a monthly recurrence.');
      }
      await panel.getByRole('button', { name: 'Per posizione' }).click();
      // Choosing "By position" defaults to first Monday. The journey
      // explicitly selects the ordinal weekday of its requested start date;
      // otherwise the first valid occurrence could be weeks later and the
      // current-day card expectation would be logically invalid.
      const initialDate = Temporal.PlainDate.from(options.date);
      const weekday = (['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'] as const)[
        initialDate.dayOfWeek - 1
      ];
      const nth = Math.ceil(initialDate.day / 7);
      const ordinal = nth === 5 ? -1 : nth;
      if (!weekday) {
        throw new Error('Invalid ordinal weekday for ' + options.date);
      }
      await panel
        .getByRole('combobox', { name: 'Posizione nel mese' })
        .selectOption(String(ordinal));
      await panel
        .getByRole('combobox', { name: 'Giorno della settimana' })
        .selectOption(weekday);
      await expect(
        panel.getByRole('combobox', { name: 'Posizione nel mese' }),
      ).toHaveValue(String(ordinal));
      await expect(
        panel.getByRole('combobox', { name: 'Giorno della settimana' }),
      ).toHaveValue(weekday);
    }
    if (options.repeatCount) {
      await panel.getByRole('radio', { name: 'Dopo' }).click();
      await panel
        .getByRole('spinbutton', { name: 'Numero di occorrenze' })
        .fill(String(options.repeatCount));
    }
    if (options.interval && options.interval !== 1) {
      await panel
        .getByRole('spinbutton', { name: 'Intervallo di ripetizione' })
        .fill(String(options.interval));
    }
  }
}

export async function submitCreate(
  page: Page,
  composer: Locator,
  options: Readonly<{ kind: Subject; title: string; recurring: boolean }>,
): Promise<CreatedItem> {
  const path = options.recurring
    ? options.kind === 'activity'
      ? '/api/v1/temporal/recurring/routines'
      : '/api/v1/temporal/recurring/events'
    : '/api/v1/temporal/authoring/' +
      (options.kind === 'activity' ? 'activities' : 'events');
  const accepted = page.waitForResponse(
    (response) =>
      response.url().endsWith(path) && response.request().method() === 'POST',
    { timeout: REQUEST_TIMEOUT },
  );
  await composer.getByRole('button', { name: 'Aggiungi', exact: true }).click();
  let response: Awaited<typeof accepted>;
  try {
    response = await accepted;
  } catch (error) {
    const alerts = await composer.locator('[role="alert"]').allTextContents();
    const startDate = await composer
      .getByRole('button', { name: /^Data inizio:/ })
      .getAttribute('data-temporal-date')
      .catch(() => null);
    throw new Error(
      'Create POST absent for ' +
        options.title +
        '; start=' +
        startDate +
        '; validation=' +
        JSON.stringify(alerts),
      { cause: error },
    );
  }
  const payload = (await response.json()) as Record<string, unknown>;
  expect(response.ok(), JSON.stringify({ path, payload })).toBe(true);
  await expect(composer).toHaveCount(0);
  const sourceRef =
    payload[
      options.recurring
        ? 'source_ref'
        : options.kind === 'activity'
          ? 'activity_ref'
          : 'event_ref'
    ];
  expect(sourceRef).toEqual(expect.stringMatching(/^[\da-f-]{36}$/i));
  const schedule = payload.schedule as Record<string, unknown> | null;
  return {
    kind: options.kind,
    title: options.title,
    sourceRef: String(sourceRef),
    scheduleRef:
      typeof schedule?.schedule_ref === 'string' ? schedule.schedule_ref : null,
    firstRef:
      typeof payload.activity_ref === 'string'
        ? payload.activity_ref
        : typeof payload.event_ref === 'string'
          ? payload.event_ref
          : null,
    payload,
  };
}

export async function create(
  page: Page,
  options: CreateOptions,
): Promise<CreatedItem> {
  const composer = await openCreate(page, options.kind);
  await configureCreate(composer, options);
  return submitCreate(page, composer, {
    kind: options.kind,
    title: options.title,
    recurring:
      options.recurrence !== undefined && options.recurrence !== 'none',
  });
}

export async function openInspector(
  page: Page,
  item: CreatedItem,
): Promise<Locator> {
  if (!item.scheduleRef) {
    throw new Error('A physical Schedule is required to open this instance.');
  }
  const viewedDate = new URL(page.url()).searchParams.get('date');
  const timedSelector = '[data-timeline-event="' + item.scheduleRef + '"]';
  // Precise placements spanning midnight have one canonical projection ID
  // per date. Restrict its suffix to this viewed day, never a title match.
  const timedCard = page.locator(
    viewedDate
      ? timedSelector +
          ',[data-timeline-event="' +
          item.scheduleRef +
          '@' +
          viewedDate +
          '"]'
      : timedSelector,
  );
  const dateLane = viewedDate
    ? page.locator('[data-timeline-all-day-lane="' + viewedDate + '"]')
    : page.locator('[data-timeline-all-day-lane]');
  const dateCard = dateLane.locator(
    '[data-timeline-all-day-item="' + item.scheduleRef + '"]',
  );
  const card = timedCard.or(dateCard);
  await expect(
    card,
    'one physical placement for this Schedule in the current view',
  ).toHaveCount(1);
  await card.scrollIntoViewIfNeeded();
  // Date-only bars are themselves buttons; precise cards own a title button.
  if ((await card.getAttribute('data-timeline-all-day-item')) !== null) {
    await card.click();
  } else {
    await card.getByRole('button', { name: item.title, exact: true }).click();
  }
  const inspector = page.locator('.timeline-event-modal[role="dialog"]');
  await expect(inspector).toBeVisible();
  await expect(
    inspector.getByRole('heading', { name: item.title }),
  ).toBeVisible();
  // The dialog's accessible name changes during Edit. Use a stable owner
  // locator for the whole journey instead of a stale title-bound role query.
  return inspector;
}

export async function serverRead(page: Page, path: string): Promise<unknown> {
  const response = await page.request.get(path, {
    headers: { 'X-Dante-Time-Zone': 'Europe/Rome' },
  });
  expect(response.status(), path).toBe(200);
  return response.json() as Promise<unknown>;
}
