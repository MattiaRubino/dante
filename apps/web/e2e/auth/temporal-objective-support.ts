/** Real authenticated Objective journeys. UI writes, independent canonical reads.
 * Each scenario owns its entire account, including both Home queues.
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  authorRecording,
  isolatedTemporalAccount,
} from './temporal-session-recording-support';
import {
  configureCreate,
  openCreate,
  openHome,
  openInspector,
  serverRead,
  submitCreate,
  uniqueTitle,
  type CreatedItem,
} from './temporal-user-journey-support';

export const objectiveTest = test.extend<{ objectivePage: Page }>({
  objectivePage: async ({ browser }, use, info) => {
    const n = Number(/^V2-OBJ-(\d{2}) /.exec(info.title)?.[1]);
    const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
    if (index < 0 || !Number.isInteger(n) || n < 1 || n > 20)
      throw new Error('Unallocated Objective account');
    const user = await isolatedTemporalAccount(
      browser,
      info,
      470 + index * 20 + n,
    );
    try {
      await use(user.page);
    } finally {
      await user.close();
    }
  },
});
type Metric =
  'active' | 'elapsed' | 'paused' | 'pauses' | 'continuous' | 'performed';
export type Goal =
  | { label: string; kind: 'boolean' | 'qualitative' }
  | { label: string; kind: 'quantity'; target: number; unit: string }
  | { label: string; kind: 'range'; min: number; max: number; unit: string }
  | { label: string; kind: 'duration'; time: string }
  | {
      label: string;
      kind: 'session';
      metric: Metric;
      slot: number;
      target: string | readonly [string, string];
      rule: 'gte' | 'lte' | 'eq';
    };

export const manual: readonly Goal[] = [
  { label: 'Completato', kind: 'boolean' },
  { label: 'Pagine', kind: 'quantity', target: 30, unit: 'pagine' },
  { label: 'Frequenza', kind: 'range', min: 90, max: 120, unit: 'bpm' },
  { label: 'Qualità', kind: 'qualitative' },
  { label: 'Studio', kind: 'duration', time: '25:00:01' },
];
export const linked = (
  metric: Metric,
  slot = 0,
  target: string | readonly [string, string] = '00:15:00',
  rule: 'gte' | 'lte' | 'eq' = 'gte',
): Goal => ({
  kind: 'session',
  label: 'Misura ' + metric + ' ' + slot,
  metric,
  slot,
  target,
  rule,
});
export const button = (owner: Locator | Page, name: string) =>
  owner.getByRole('button', { name, exact: true });
export const inspector = (page: Page) =>
  page.locator('.timeline-event-modal[role="dialog"]');
export const row = (page: Page, label: string) =>
  inspector(page)
    .locator('[data-objective-ref]')
    .filter({ has: page.getByText(label, { exact: true }) });
export const recorded = (page: Page, label: string) =>
  inspector(page).getByRole('group', {
    name: 'Obiettivo registrato ' + label,
    exact: true,
  });
export async function duration(owner: Locator, value: string) {
  const parts = value.split(':');
  for (const [index, name] of ['ore', 'minuti', 'secondi'].entries()) {
    const input = owner.getByRole('textbox', {
      name: new RegExp(': ' + name + '$'),
    });
    await input.fill(parts[index]!);
    await expect(input).toHaveValue(parts[index]!);
  }
}

export async function addGoals(
  composer: Locator,
  goals: readonly Goal[],
  event = false,
) {
  for (const [i, goal] of goals.entries()) {
    await button(composer, '+ Obiettivo').click();
    const field = composer.locator('[data-create-objective]').nth(i);
    await field
      .getByRole('textbox', { name: 'Obiettivo ' + (i + 1), exact: true })
      .fill(goal.label);
    const kind = field.getByRole('combobox', {
      name: 'Tipo risultato obiettivo ' + (i + 1),
      exact: true,
    });
    if (event)
      await expect(kind.locator('option[value="session"]')).toHaveCount(0);
    if (goal.kind !== 'boolean') await kind.selectOption(goal.kind);
    await expect(field.getByText('Verifica dell’obiettivo')).toHaveCount(0);
    if (goal.kind !== 'session')
      await expect(field.getByLabel('Sessione associata')).toHaveCount(0);
    switch (goal.kind) {
      case 'quantity':
        await field
          .getByRole('spinbutton', { name: 'Target obiettivo' })
          .fill(String(goal.target));
        await field
          .getByRole('textbox', { name: 'Unità obiettivo' })
          .fill(goal.unit);
        break;
      case 'range':
        await field
          .getByRole('spinbutton', { name: 'Minimo obiettivo' })
          .fill(String(goal.min));
        await field
          .getByRole('spinbutton', { name: 'Massimo obiettivo' })
          .fill(String(goal.max));
        await field
          .getByRole('textbox', { name: 'Unità obiettivo' })
          .fill(goal.unit);
        break;
      case 'duration':
        await duration(
          field.getByRole('group', { name: 'Target', exact: true }),
          goal.time,
        );
        break;
      case 'session':
        await field
          .getByLabel('Sessione associata')
          .selectOption(String(goal.slot));
        await field.getByLabel('Misura').selectOption(goal.metric);
        await expect(field.getByLabel('Sessione associata')).toHaveValue(
          String(goal.slot),
        );
        if (goal.metric === 'performed') {
          await expect(field.getByLabel('Regola')).toHaveCount(0);
        } else {
          if (typeof goal.target === 'string') {
            await field.getByLabel('Regola').selectOption(goal.rule);
            if (goal.metric === 'pauses')
              await field
                .getByRole('spinbutton', { name: 'Target' })
                .fill(goal.target);
            else
              await duration(
                field.getByRole('group', { name: 'Target', exact: true }),
                goal.target,
              );
          } else {
            await field.getByLabel('Regola').selectOption('between');
            for (const [i, name] of ['Min', 'Max'].entries()) {
              const segment = field.getByRole('group', { name, exact: true });
              await duration(segment, goal.target[i]!);
              const seconds = segment.getByRole('textbox', {
                name: /secondi$/,
              });
              await seconds.fill('99');
              await expect(seconds).toHaveValue(goal.target[i]!.split(':')[2]!);
            }
          }
        }
        break;
    }
  }
}
export async function activity(
  page: Page,
  date: string,
  goals: readonly Goal[],
  options: Partial<Parameters<typeof authorRecording>[1]> = {},
) {
  return authorRecording(page, {
    date,
    main: false,
    ...options,
    configureObjectives: (composer) => addGoals(composer, goals),
  });
}
export async function eventItem(
  page: Page,
  date: string,
  goals: readonly Goal[],
  options: {
    title?: string;
    allDay?: boolean;
    repeatCount?: number;
    lifeArea?: string;
  } = {},
) {
  const title = options.title ?? uniqueTitle('Laboratorio');
  await openHome(page, date);
  const composer = await openCreate(page, 'event');
  await configureCreate(composer, {
    kind: 'event',
    title,
    date,
    clock: '11:00',
    agenda: 'Introduzione',
    allDay: !!options.allDay,
    ...(options.repeatCount
      ? { recurrence: 'daily', repeatCount: options.repeatCount }
      : {}),
    ...(options.lifeArea ? { lifeArea: options.lifeArea } : {}),
  });
  await button(composer, 'Aggiungi punto alla scaletta').click();
  await composer
    .getByRole('textbox', { name: 'Punto scaletta 2' })
    .fill('Discussione');
  await addGoals(composer, goals, true);
  return submitCreate(page, composer, {
    kind: 'event',
    title,
    recurring: !!options.repeatCount,
  });
}
export type Result = {
  objective_ref: string;
  label: string;
  observation_ref: string | null;
  evaluation_state_ref: string | null;
  observed_boolean: boolean | null;
  observed_numeric: string | number | null;
  qualitative_code: string | null;
  assessment_code: string | null;
  unit_code: string | null;
  target_value: string | number | null;
  input_opens_at: string | null;
  verification_mode: string;
};
export type Owner = Pick<CreatedItem, 'kind' | 'sourceRef'> & {
  occurrence?: boolean;
};
export const results = (page: Page, item: Owner) =>
  serverRead(
    page,
    '/api/v1/temporal/' +
      (item.occurrence
        ? 'occurrences'
        : item.kind === 'activity'
          ? 'activities'
          : 'events') +
      '/' +
      item.sourceRef +
      '/objectives',
  ) as Promise<Result[]>;
export async function result(page: Page, item: Owner, label: string) {
  const match = (await results(page, item)).filter((x) => x.label === label);
  expect(match, label).toHaveLength(1);
  return match[0]!;
}
export async function inspect(page: Page, item: CreatedItem, date: string) {
  await openHome(page, date);
  return openInspector(page, item);
}
export const panel = (page: Page) =>
  page.locator('[data-home-context="resolution"]');
export const card = (page: Page, title: string) =>
  button(panel(page), 'Apri obiettivi di ' + title);
export async function objectives(page: Page) {
  await expect(
    panel(page).getByRole('heading', { name: 'Attività e risultati' }),
  ).toBeVisible();
  await panel(page)
    .getByRole('tab', { name: 'Obiettivi', exact: true })
    .click();
  await expect(panel(page).locator('.home-resolution-count')).toHaveText(
    /^\d+$/,
  );
  return panel(page).getByRole('searchbox', { name: 'Cerca negli Obiettivi' });
}
type Pending = {
  subject_ref: string;
  objective_ref: string;
  label: string;
  schedule_ref: string;
  draft_revision: number | null;
};
export const pending = async (page: Page, item: Owner) =>
  (
    (await serverRead(
      page,
      '/api/v1/temporal/home/objective-work?limit=100',
    )) as Pending[]
  ).filter((x) => x.subject_ref === item.sourceRef);
export async function outstanding(page: Page, item: Owner, labels: string[]) {
  await expect
    .poll(async () => (await pending(page, item)).map((x) => x.label).sort())
    .toEqual([...labels].sort());
}
export async function answer(control: Locator, value: string) {
  if (value.includes(':'))
    await duration(control.getByRole('group', { name: /^Durata per/ }), value);
  else if (
    [
      'true',
      'false',
      'partial',
      'satisfied',
      'indeterminate',
      'not_satisfied',
    ].includes(value)
  )
    await control.getByRole('combobox').selectOption(value);
  else await control.getByRole('spinbutton').fill(value);
}
export async function requestFor(
  control: Locator,
  suffix: string,
  method = 'POST',
) {
  const id = await control.getAttribute('data-objective-ref');
  if (!id) throw new Error('Missing Objective identity');
  const path = '/api/v1/temporal/objectives/' + id + '/' + suffix;
  return {
    wait: () =>
      control
        .page()
        .waitForResponse(
          (r) =>
            new URL(r.url()).pathname === path &&
            r.request().method() === method,
          { timeout: 15000 },
        ),
  };
}
export async function confirm(page: Page, label: string, value?: string) {
  const control = row(page, label);
  const endpoint = await requestFor(control, 'confirm-input');
  if (value !== undefined) await answer(control, value);
  const accepted = endpoint.wait();
  await button(control, 'Conferma obiettivo ' + label).click();
  const response = await accepted;
  expect(response.status(), await response.text()).toBe(200);
  await expect(
    control.locator('.timeline-objective-controls__observation'),
  ).toBeVisible();
  await expect(button(control, 'Correggi risultato')).toBeEnabled();
}
export async function correct(page: Page, label: string, value: string) {
  const control = row(page, label);
  await button(control, 'Correggi risultato').click();
  await answer(control, value);
  const accepted = (await requestFor(control, 'correction')).wait();
  await button(control, 'Salva correzione ' + label).click();
  const response = await accepted;
  expect(response.ok(), await response.text()).toBe(true);
  await expect(button(control, 'Correggi risultato')).toBeEnabled();
}
export async function removeResult(page: Page, label: string) {
  const control = row(page, label);
  await button(control, 'Elimina registrazione').click();
  const dialog = page.getByRole('alertdialog', {
    name: 'Eliminare la registrazione?',
  });
  await expect(dialog).toContainText(label);
  const accepted = (await requestFor(control, 'delete-recording')).wait();
  await button(dialog, 'Sì, elimina').click();
  const response = await accepted;
  expect(response.ok(), await response.text()).toBe(true);
  await expect(button(control, 'Conferma obiettivo ' + label)).toBeVisible();
}
export async function metricStatus(
  page: Page,
  metric: Metric,
  slot: number,
  expected: string | RegExp,
) {
  const control = row(page, linked(metric, slot).label);
  await expect(control.locator('em')).toHaveText(expected, { timeout: 12000 });
  await expect(control.locator('input,button,select')).toHaveCount(0);
}
