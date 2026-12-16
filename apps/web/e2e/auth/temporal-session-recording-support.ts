/** Shared real-stack Session journeys. Subject creation and tested mutations use UI.
 * Canonical HTTP reads are independent oracles. No clock/DB/queue is mocked.
 */
import { Temporal } from '@dante/time';
import {
  expect,
  type Browser,
  type Locator,
  type Page,
  type TestInfo,
} from '@playwright/test';
import {
  WEB_CLIENT_HEADER_NAME,
  WEB_CLIENT_HEADER_VALUE,
} from '../../src/platform/api/web-fetch';
import {
  configureCreate,
  dateAfter,
  openCreate,
  openHome,
  openInspector,
  serverRead,
  submitCreate,
  uniqueTitle,
  type CreatedItem,
} from './temporal-user-journey-support';

export type Recording = {
  session_ref: string;
  planned_schedule_ref: string | null;
  timing_material_state_ref: string;
  started_at: string;
  ended_at: string | null;
  pause_ranges: { started_at: string; ended_at: string | null }[];
};
export type Definition = {
  schedule_ref: string;
  role_code: string;
  display_name: string | null;
};
export const editorOf = (page: Page) =>
  page.getByRole('dialog', {
    name: 'Registrazioni delle Sessioni',
    exact: true,
  });
export const mainOf = (editor: Locator) =>
  editor.locator('section.timeline-session-editor__group.has-main');
// Inner has locators start at the candidate, not at the outer editor dialog.
export const namedOf = (editor: Locator, name: string) =>
  editor
    .locator('article')
    .filter({ has: editor.page().getByRole('heading', { name, exact: true }) })
    .first();
export const batchPath = (ref: string) =>
  `/api/v1/temporal/activities/${ref}/sessions/editor/batch`;
export const recordings = (page: Page, ref: string) =>
  serverRead(
    page,
    `/api/v1/temporal/activities/${ref}/sessions/editor`,
  ) as Promise<Recording[]>;
export const declarations = (page: Page, ref: string) =>
  serverRead(
    page,
    `/api/v1/temporal/activities/${ref}/sessions/not-performed`,
  ) as Promise<{ planned_schedule_ref: string | null }[]>;
export const definitions = async (page: Page, ref: string) =>
  (
    (await serverRead(page, `/api/v1/temporal/activities/${ref}/children`)) as {
      schedules: Definition[];
    }
  ).schedules.filter((row) => row.role_code === 'planned');
export const runtimeRows = (page: Page, ref: string) =>
  serverRead(page, `/api/v1/temporal/activities/${ref}/sessions`) as Promise<
    (Omit<Recording, 'pause_ranges'> & {
      open: boolean;
      paused: boolean;
      active_seconds: number;
    })[]
  >;
export async function queueTargets(page: Page, ref: string) {
  const queue = (await serverRead(
    page,
    '/api/v1/temporal/resolution-queue',
  )) as {
    items: {
      subject_ref: string;
      reason_code: string;
      planned_schedule_ref: string | null;
    }[];
  };
  return queue.items
    .filter(
      (row) =>
        row.subject_ref === ref && row.reason_code === 'session_unstarted',
    )
    .map((row) => row.planned_schedule_ref);
}
const ordered = (refs: (string | null)[]) =>
  refs.map((ref) => ref ?? 'main').sort();
export async function expectQueue(
  page: Page,
  ref: string,
  refs: (string | null)[],
) {
  await expect
    .poll(async () => ordered(await queueTargets(page, ref)), {
      message: `canonical Session review targets for ${ref}`,
    })
    .toEqual(ordered(refs));
}
export async function reviewCard(page: Page, title: string) {
  await page.getByRole('tab', { name: 'Da registrare', exact: true }).click();
  await page
    .getByRole('searchbox', { name: 'Cerca in Da registrare' })
    .fill(title);
  await page.getByRole('button', { name: 'Aggiorna Da registrare' }).click();
  return page.getByRole('article', {
    name: `Da registrare: ${title}`,
    exact: true,
  });
}
export async function openRecording(
  page: Page,
  item: CreatedItem,
  date: string,
) {
  await openHome(page, date);
  const inspector = await openInspector(page, item);
  await inspector
    .getByRole('button', { name: 'Registrazioni delle Sessioni', exact: true })
    .click();
  const editor = editorOf(page);
  await expect(editor).toBeVisible();
  await expect(
    editor.getByText('Caricamento Sessioni…', { exact: true }),
  ).toHaveCount(0);
  return editor;
}
export async function saveRecording(page: Page, editor: Locator, ref: string) {
  const accepted = page.waitForResponse(
    (response) =>
      response.url().endsWith(batchPath(ref)) &&
      response.request().method() === 'POST',
  );
  await editor
    .getByRole('button', { name: 'Salva modifiche', exact: true })
    .click();
  const response = await accepted;
  expect([200, 201], await response.text()).toContain(response.status());
  await expect(editor).toBeHidden();
  return response;
}
export async function discardRecording(page: Page, editor: Locator) {
  await editor
    .locator('footer')
    .getByRole('button', { name: 'Annulla', exact: true })
    .click();
  await page
    .getByRole('alertdialog', { name: 'Modifiche non salvate' })
    .getByRole('button', { name: 'Scarta modifiche' })
    .click();
  await expect(editor).toBeHidden();
}
export async function leaveRecording(editor: Locator) {
  await editor
    .locator('footer')
    .getByRole('button', { name: 'Annulla', exact: true })
    .click();
  await expect(editor).toBeHidden();
}
export async function stageRemoval(page: Page, row: Locator) {
  await row
    .getByRole('button', { name: 'Elimina registrazione', exact: true })
    .first()
    .click();
  const dialog = page.getByRole('alertdialog', {
    name: 'Eliminare la registrazione?',
  });
  await expect(dialog).toContainText('quando salvi');
  await dialog
    .getByRole('button', { name: 'Sì, elimina', exact: true })
    .click();
  await expect(dialog).toBeHidden();
}
export async function setRecordingClock(
  row: Locator,
  interval: number,
  edge: 'Inizio' | 'Fine',
  date: string,
  time: string,
) {
  const label = `Intervallo ${interval}`;
  const dateLabel = `${label} · Data ${edge === 'Inizio' ? 'inizio' : 'fine'}`;
  const trigger = row.getByRole('button', {
    name: new RegExp(`^${dateLabel}:`),
  });
  const register = row.getByRole('button', { name: 'Registra', exact: true });
  await expect(register.or(trigger)).toBeVisible();
  if (await register.isVisible()) await register.click();
  const selected = await trigger.getAttribute('data-temporal-date');
  if (selected !== date) {
    await trigger.click();
    const picker = row.getByRole('dialog', { name: dateLabel });
    const day = picker.locator(`button[data-temporal-date="${date}"]`);
    const direction =
      selected !== null && selected > date
        ? 'Mese precedente'
        : 'Mese successivo';
    for (let month = 0; month < 24; month++) {
      if ((await day.isVisible()) && (await day.isEnabled())) break;
      await picker.getByRole('button', { name: direction }).click();
    }
    await expect(day).toBeEnabled();
    await day.click();
  }
  await row
    .getByRole('textbox', { name: `${label} · ${edge}: ore` })
    .fill(time.slice(0, 2));
  await row
    .getByRole('textbox', { name: `${label} · ${edge}: minuti` })
    .fill(time.slice(3));
}
export async function fillRecording(
  row: Locator,
  date: string,
  start = '09:00',
  end = '09:30',
) {
  await setRecordingClock(row, 1, 'Inizio', date, start);
  await setRecordingClock(row, 1, 'Fine', date, end);
}
export async function selectRecordingOccurrence(
  row: Locator,
  interval: number,
  edge: 'Inizio' | 'Fine',
  choice: 'earlier' | 'later',
) {
  const select = row.getByRole('combobox', {
    name: `Intervallo ${interval} · ${edge} · occorrenza dell’ora`,
  });
  // selectOption dispatches change without focusing the select. Actual users
  // first leave the clock input; its blur commits the civil value and resets
  // ambiguity. Commit that input before choosing the DST occurrence.
  await select.focus();
  await select.selectOption(choice);
  await expect(select).toHaveValue(choice);
}
export async function chooseViewZone(page: Page, zone: string) {
  const trigger = page.getByRole('button', {
    name: /^Fuso orario della Timeline:/,
  });
  await trigger.click();
  const picker = page.getByRole('dialog', {
    name: 'Fuso orario della Timeline',
  });
  await picker.getByRole('searchbox', { name: 'Cerca fuso o GMT' }).fill(zone);
  await picker
    .getByRole('option')
    .filter({ hasText: zone.replaceAll('_', ' ') })
    .click();
  await expect(trigger).toHaveAttribute('aria-label', new RegExp(zone));
}
export async function materializedItem(
  page: Page,
  title: string,
  date: string,
): Promise<CreatedItem> {
  // The early window can be ready before this day's occurrences exist.
  // Observe the new document's own priority checkpoint, then verify the
  // physical rows independently. Never issue a checkpoint from the test.
  await page.goto('about:blank');
  const [checkpoint] = await Promise.all([
    page.waitForResponse((response) => {
      const request = response.request();
      if (
        request.method() !== 'POST' ||
        !response.url().endsWith('/temporal/occurrences/checkpoint')
      )
        return false;
      const range = request.postDataJSON() as {
        start_date: string;
        end_date_exclusive: string;
      };
      return (
        range.start_date === dateAfter(date, -1) &&
        range.end_date_exclusive === dateAfter(date, 4)
      );
    }),
    openHome(page, date),
  ]);
  expect(checkpoint.ok(), 'priority checkpoint for the requested day').toBe(
    true,
  );
  const window = (await serverRead(
    page,
    `/api/v1/temporal/timeline/window?start_date=${date}&end_date_exclusive=${dateAfter(date, 1)}`,
  )) as { items: Record<string, unknown>[] };
  const rows = window.items.filter(
    (row) => row.kind === 'scheduled_activity' && row.title === title,
  );
  expect(
    rows,
    'one physical Activity interval for this recurrence day',
  ).toHaveLength(1);
  const row = rows[0]!;
  return {
    kind: 'activity',
    title,
    sourceRef: String(row.activity_ref),
    scheduleRef: String(row.schedule_ref),
    firstRef: String(row.activity_ref),
    payload: row,
  };
}
export async function hardDelete(
  page: Page,
  item: CreatedItem,
  scope: 'Elimina definitivamente' | 'Solo questa istanza' | 'Tutta la serie',
) {
  const inspector = await openInspector(page, item);
  await inspector.getByRole('button', { name: 'Elimina', exact: true }).click();
  const dialog = page.getByRole('alertdialog', { name: 'Elimina attività' });
  const accepted = page.waitForResponse(
    (response) =>
      response.request().method() === 'DELETE' &&
      (response.url().includes('/api/v1/temporal/hard-deletion/') ||
        response
          .url()
          .endsWith(`/api/v1/temporal/activities/${item.sourceRef}`)),
  );
  await dialog.getByRole('button', { name: scope, exact: true }).click();
  expect((await accepted).status()).toBe(200);
  await expect(dialog).toBeHidden();
  await expect(inspector).toBeHidden();
}
export async function expectGone(
  page: Page,
  item: CreatedItem,
  facts: Recording[],
) {
  expect(
    (
      await page.request.get(
        `/api/v1/temporal/activities/${item.sourceRef}/profile`,
        { headers: { 'X-Dante-Time-Zone': 'Europe/Rome' } },
      )
    ).status(),
  ).toBe(404);
  for (const fact of facts)
    expect(
      (
        await page.request.get(
          `/api/v1/temporal/sessions/${fact.session_ref}`,
          {
            headers: { 'X-Dante-Time-Zone': 'Europe/Rome' },
          },
        )
      ).status(),
    ).toBe(404);
  expect(await recordings(page, item.sourceRef)).toEqual([]);
  expect(await declarations(page, item.sourceRef)).toEqual([]);
  await expectQueue(page, item.sourceRef, []);
}
export async function recordingAccount(
  browser: Browser,
  info: TestInfo,
  ordinal: number,
) {
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0 || !Number.isInteger(ordinal) || ordinal < 1 || ordinal > 13)
    throw new Error('Invalid recording account partition');
  // 432..470: thirteen accounts per browser, disjoint from all existing suites.
  return isolatedTemporalAccount(browser, info, 431 + index * 13 + ordinal);
}

export async function isolatedTemporalAccount(
  browser: Browser,
  info: TestInfo,
  account: number,
) {
  const email = `synthetic.user+e2e-${account}@example.com`;
  const base = info.project.use.baseURL;
  if (!base) throw new Error('Real-stack baseURL is required');
  const context = await browser.newContext({
    baseURL: base,
    ignoreHTTPSErrors: true,
    timezoneId: 'Europe/Rome',
    locale: 'it-IT',
  });
  try {
    const auth = await context.request.post(
      new URL('/api/v1/auth/signin', base).toString(),
      {
        headers: {
          Origin: new URL(base).origin,
          'Sec-Fetch-Site': 'same-origin',
          [WEB_CLIENT_HEADER_NAME]: WEB_CLIENT_HEADER_VALUE,
        },
        data: { email, password: 'correct horse battery staple' },
      },
    );
    expect(auth.status(), 'authenticate isolated recording account').toBe(200);
    const page = await context.newPage();
    // Checkpoint journeys also visit about:blank, which has no storage origin.
    await page.addInitScript((origin) => {
      if (location.origin === origin)
        localStorage.setItem('dante.locale', 'it');
    }, new URL(base).origin);
    if (process.env.DANTE_TIMELINE_BASELINE) {
      const { beginBaseline } = await import('./temporal-baseline');
      const finish = await beginBaseline(page, info);
      return { page, close: () => finish().finally(() => context.close()) };
    }
    return { page, close: () => context.close() };
  } catch (error) {
    await context.close();
    throw error;
  }
}
export async function setMainSession(composer: Locator, enabled: boolean) {
  const session = composer.getByRole('checkbox', {
    name: 'Sessione',
    exact: true,
  });
  if ((await session.isChecked()) !== enabled) {
    // WebKit can expose the checkbox without a clickable input box.
    // Use the visible label and verify the actual control before linking goals.
    await composer.locator('label[data-session-capability="activity"]').click();
  }
  await expect(session).toBeChecked({ checked: enabled });
}

export async function authorRecording(
  page: Page,
  options: {
    date: string;
    main: boolean;
    names?: string[];
    clock?: string;
    title?: string;
    allDay?: boolean;
    recurrence?: boolean;
    objective?: string;
    lifeArea?: string;
    extraInterval?: boolean;
    configureObjectives?: (composer: Locator) => Promise<void>;
  },
) {
  const title = options.title ?? uniqueTitle('Sessioni reali');
  await openHome(page, options.date);
  const composer = await openCreate(page, 'activity');
  const clock = options.clock ?? '09:00';
  await configureCreate(composer, {
    kind: 'activity',
    title,
    date: options.date,
    clock,
    ...(options.allDay === undefined ? {} : { allDay: options.allDay }),
    recurrence: options.recurrence ? 'daily' : 'none',
    ...(options.recurrence ? { repeatCount: 4 } : {}),
    ...(options.names?.[0] === undefined
      ? {}
      : { plannedSession: options.names[0] }),
    ...(options.objective === undefined
      ? {}
      : { objective: options.objective }),
    ...(options.lifeArea === undefined ? {} : { lifeArea: options.lifeArea }),
  });
  if (
    !options.allDay &&
    Temporal.PlainTime.compare(
      Temporal.PlainTime.from(clock).add({ minutes: 40 }),
      Temporal.PlainTime.from(clock),
    ) < 0
  ) {
    await setPlanDate(composer, 'fine', dateAfter(options.date, 1));
  }
  if (options.extraInterval) {
    await composer
      .getByRole('button', { name: 'Aggiungi intervallo', exact: true })
      .click();
    const extra = composer.locator('.temporal-create-activity-interval').last();
    await setPlanDate(extra, 'inizio', dateAfter(options.date, 1));
    await setPlanDate(extra, 'fine', dateAfter(options.date, 1));
    await extra
      .getByRole('textbox', { name: 'Inizio: ore', exact: true })
      .fill('09');
    await extra
      .getByRole('textbox', { name: 'Inizio: minuti', exact: true })
      .fill('00');
    await extra
      .getByRole('textbox', { name: 'Fine: ore', exact: true })
      .fill('09');
    await extra
      .getByRole('textbox', { name: 'Fine: minuti', exact: true })
      .fill('30');
    // Create can preserve duration or roll the end date while individual
    // fields are edited. Assert the intended intraday coordinates explicitly.
    await setPlanDate(extra, 'fine', dateAfter(options.date, 1));
    await expect(
      extra.getByRole('button', { name: /^Data inizio:/ }),
    ).toHaveAttribute('data-temporal-date', dateAfter(options.date, 1));
    await expect(
      extra.getByRole('button', { name: /^Data fine:/ }),
    ).toHaveAttribute('data-temporal-date', dateAfter(options.date, 1));
  }
  for (const name of options.names?.slice(1) ?? []) {
    await composer
      .locator('[aria-label="Aggiungi Sessione pianificata"]')
      .getByRole('button', { name: 'Sessione' })
      .click();
    await composer
      .getByRole('textbox', { name: 'Nome Sessione' })
      .last()
      .fill(name);
  }
  await setMainSession(composer, options.main);
  await options.configureObjectives?.(composer);
  const item = await submitCreate(page, composer, {
    kind: 'activity',
    title,
    recurring: options.recurrence ?? false,
  });
  return options.recurrence || options.extraInterval
    ? materializedItem(page, title, options.date)
    : item;
}
export function currentPlan() {
  const start = Temporal.Now.zonedDateTimeISO('Europe/Rome').subtract({
    minutes: 5,
  });
  return {
    date: start.toPlainDate().toString(),
    clock: start.toPlainTime().toString({ smallestUnit: 'minute' }),
  };
}
export const liveButtons = (owner: Locator, name: string) =>
  owner.locator(`[aria-label="Sessione · ${name}"]`);
export async function clickLive(
  page: Page,
  owner: Locator,
  ref: string,
  name: string,
  action: 'Avvia' | 'Pausa' | 'Riprendi' | 'Termina',
) {
  const response = page.waitForResponse(
    (r) =>
      r.request().method() === 'POST' &&
      (r.url().includes('/api/v1/temporal/sessions/') ||
        r.url().endsWith(`/api/v1/temporal/activities/${ref}/sessions`) ||
        r
          .url()
          .includes(`/api/v1/temporal/activities/${ref}/planned-sessions/`)),
  );
  await liveButtons(owner, name)
    .getByRole('button', { name: action, exact: true })
    .click();
  expect((await response).ok(), `canonical ${action} acceptance`).toBe(true);
}

export const unresolvedRow = (editor: Locator, name: string) =>
  editor
    .getByRole('region', { name: 'Sessioni non registrate', exact: true })
    .getByRole('listitem')
    .filter({ has: editor.page().getByRole('heading', { name, exact: true }) });
export async function closeInspector(page: Page) {
  const inspector = page.locator('.timeline-event-modal[role="dialog"]');
  if (await inspector.isVisible())
    await inspector
      .getByRole('button', { name: 'Chiudi Inspector', exact: true })
      .click();
}
export async function activityEdit(
  page: Page,
  item: CreatedItem,
  date: string,
) {
  await openHome(page, date);
  const inspector = await openInspector(page, item);
  await inspector
    .getByRole('button', { name: 'Modifica', exact: true })
    .click();
  const form = inspector.locator('form.timeline-activity-editor');
  await expect(form).toBeVisible();
  return form;
}
export async function saveActivityEdit(page: Page, form: Locator, ref: string) {
  const response = page.waitForResponse(
    (r) =>
      r.url().endsWith(`/api/v1/temporal/activities/${ref}/atomic-edit`) &&
      r.request().method() === 'PUT',
  );
  await form
    .getByRole('button', { name: 'Salva modifiche', exact: true })
    .click();
  expect((await response).status()).toBe(200);
  await expect(form).toBeHidden();
}
export async function markQuick(
  page: Page,
  card: Locator,
  ref: string,
  name: string,
) {
  const response = page.waitForResponse(
    (r) => r.url().endsWith(batchPath(ref)) && r.request().method() === 'POST',
  );
  await card
    .getByRole('button', { name: `Non svolta: ${name}`, exact: true })
    .click();
  expect([200, 201]).toContain((await response).status());
}
export async function setPlanDate(
  form: Locator,
  edge: 'inizio' | 'fine',
  date: string,
) {
  const label = `Data ${edge}`;
  const trigger = form
    .getByRole('button', { name: new RegExp(`^${label}:`) })
    .first();
  const selected = await trigger.getAttribute('data-temporal-date');
  if (selected === date) return;
  await trigger.click();
  const picker = form.getByRole('dialog', { name: label, exact: true });
  const day = picker.locator(`button[data-temporal-date="${date}"]`);
  for (let month = 0; month < 24; month++) {
    if ((await day.isVisible()) && (await day.isEnabled())) break;
    await picker
      .getByRole('button', {
        name:
          selected !== null && selected > date
            ? 'Mese precedente'
            : 'Mese successivo',
      })
      .click();
  }
  await day.click();
  await expect(trigger).toHaveAttribute('data-temporal-date', date);
}
export async function expectScrollable(locator: Locator) {
  await expect
    .poll(() =>
      locator.evaluate((node) => {
        const style = getComputedStyle(node);
        return {
          scrolls: node.scrollHeight > node.clientHeight + 2,
          overflow: style.overflowY,
          gutter: style.scrollbarGutter,
        };
      }),
    )
    .toEqual({ scrolls: true, overflow: 'auto', gutter: 'stable' });
}
