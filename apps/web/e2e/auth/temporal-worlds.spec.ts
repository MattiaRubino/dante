import { test, expect, type Locator, type Page } from '@playwright/test';
import {
  configureCreate,
  openCreate,
  openHome,
  openInspector,
  reloadHome,
  scenarioDate,
  serverRead,
  signedInPage,
  submitCreate,
  uniqueTitle,
  type CreateOptions,
  type CreatedItem,
} from './temporal-user-journey-support';

test.describe.configure({ timeout: 240_000 });
const longName = 'Viaggio in Giappone e fotografia di paesaggio al tramonto';
const region = (surface: Locator) =>
  surface.getByRole('region', { name: 'Mondi', exact: true });
const tags = (surface: Locator) =>
  region(surface).locator('.tw-tags:not(.tw-measure) .tw-name');
const option = (page: Page, name: string) =>
  page.getByRole('option', { name, exact: true });

async function select(page: Page, surface: Locator, ...names: string[]) {
  const input = region(surface).getByRole('combobox');
  await input.click();
  for (const name of names) {
    await input.fill(name.slice(0, 8));
    await option(page, name).click();
    await expect(option(page, name)).toHaveAttribute('aria-selected', 'true');
  }
  await page.getByRole('button', { name: 'Fine', exact: true }).click();
}
async function createLinked(
  page: Page,
  options: CreateOptions,
  names: string[],
) {
  const composer = await openCreate(page, options.kind);
  await select(page, composer, ...names);
  await configureCreate(composer, options);
  await expect(tags(composer)).toHaveText(names);
  return submitCreate(page, composer, {
    kind: options.kind,
    title: options.title,
    recurring: options.recurrence === 'daily',
  });
}
async function checkSaved(page: Page, item: CreatedItem, names: string[]) {
  const data = (await serverRead(
    page,
    '/api/v1/temporal/worlds?subject_kind=' +
      item.kind +
      '&subject_ref=' +
      item.sourceRef,
  )) as { selected: string[]; items: { id: string; name: string }[] };
  const index = new Map(data.items.map((w) => [w.id, w.name]));
  expect(data.selected.map((id) => index.get(id))).toEqual(names);
}
async function edit(panel: Locator) {
  await panel.getByRole('button', { name: 'Modifica', exact: true }).click();
}
async function save(panel: Locator) {
  await panel.getByRole('button', { name: 'Salva modifiche' }).click();
  await expect(panel).toHaveCount(0);
}
async function openSeries(page: Page, date: string, title: string) {
  await openHome(page, date);
  await page
    .locator('[data-timeline-event][data-planned-date="' + date + '"]')
    .filter({ hasText: title })
    .getByRole('button', { name: title, exact: true })
    .click();
  return page.locator('.timeline-event-modal[role="dialog"]');
}

for (const kind of ['activity', 'event'] as const) {
  test(
    kind +
      ' · quick and advanced share membership, edits and inspector are independent',
    async ({ browser }, info) => {
      const { page, close } = await signedInPage(browser, info, {
        worlds: kind === 'activity' ? 1 : 2,
      });
      try {
        const date = scenarioDate(6);
        await openHome(page, date);
        const one = await createLinked(
          page,
          { kind, date, clock: '09:10', title: uniqueTitle('Rapido') },
          ['Corsa', 'Inglese'],
        );
        const two = await createLinked(
          page,
          {
            kind,
            date,
            clock: '14:30',
            title: uniqueTitle('Avanzato'),
            lifeArea: uniqueTitle('Studio'),
            ...(kind === 'activity'
              ? { plannedSession: 'Lettura' }
              : { agenda: 'Revisione' }),
          },
          ['Inglese', longName],
        );
        await checkSaved(page, one, ['Corsa', 'Inglese']);
        await checkSaved(page, two, ['Inglese', longName]);
        await reloadHome(page, date);
        const inspector = await openInspector(page, one);
        await expect(tags(inspector).first()).toHaveText('Corsa');
        await expect(region(inspector).getByRole('combobox')).toHaveCount(0);
        await edit(inspector);
        await region(inspector)
          .getByRole('button', { name: 'Scollega Corsa' })
          .click();
        await select(page, inspector, 'Palestra');
        await save(inspector);
        await checkSaved(page, one, ['Inglese', 'Palestra']);
        await checkSaved(page, two, ['Inglese', longName]);
        const other = await openInspector(page, two);
        await edit(other);
        await expect(tags(other)).toHaveText(['Inglese', longName]);
        await expect(tags(other).last()).toHaveAttribute('title', longName);
        for (const name of ['Inglese', longName])
          await region(other)
            .getByRole('button', { name: 'Scollega ' + name })
            .click();
        await save(other);
        await checkSaved(page, two, []);
        await reloadHome(page, date);
        const cleared = await openInspector(page, two);
        await expect(
          cleared.getByRole('region', { name: 'Area', exact: true }),
        ).toBeVisible();
        await expect(region(cleared)).toHaveCount(0);
      } finally {
        await close();
      }
    },
  );

  test(
    kind +
      ' · local empty override, unchanged sibling and versioned series replacement',
    async ({ browser }, info) => {
      const { page, close } = await signedInPage(browser, info, {
        worlds: kind === 'activity' ? 3 : 4,
      });
      try {
        const day = scenarioDate(8),
          title = uniqueTitle('Corso');
        await openHome(page, day);
        await createLinked(
          page,
          {
            kind,
            date: day,
            title,
            recurrence: 'daily',
            repeatCount: 6,
            clock: '11:20',
          },
          ['Corsa', 'Inglese'],
        );
        const first = await openSeries(page, day, title);
        await expect(tags(first).first()).toHaveText('Corsa');
        await edit(first);
        const scope = page.getByRole('dialog', { name: 'Modifica ricorrenza' });
        await scope
          .getByRole('button', { name: 'Solo questa istanza' })
          .click();
        await expect(tags(first)).toHaveText(['Corsa', 'Inglese']);
        for (const name of ['Corsa', 'Inglese'])
          await region(first)
            .getByRole('button', { name: 'Scollega ' + name })
            .click();
        await save(first);
        const third = await openSeries(page, scenarioDate(10), title);
        await expect(tags(third).first()).toHaveText('Corsa');
        await edit(third);
        await scope
          .getByRole('button', { name: 'Questa e le successive' })
          .click();
        await expect(tags(third)).toHaveText(['Corsa', 'Inglese']);
        await region(third)
          .getByRole('button', { name: 'Scollega Corsa' })
          .click();
        await select(page, third, 'Palestra');
        await third.getByRole('button', { name: 'Salva modifiche' }).click();
        const confirmation = page.getByRole('dialog', {
          name: 'Controlla prima di salvare',
        });
        const accepted = page.waitForResponse(
          (r) =>
            r.request().method() === 'POST' && r.url().endsWith('/series-edit'),
        );
        await confirmation
          .getByRole('button', { name: 'Conferma salvataggio' })
          .click();
        expect((await accepted).ok()).toBe(true);
        const later = await openSeries(page, scenarioDate(11), title);
        await expect(tags(later).first()).toHaveText('Inglese');
        await edit(later);
        await scope
          .getByRole('button', { name: 'Solo questa istanza' })
          .click();
        await expect(tags(later)).toHaveText(['Inglese', 'Palestra']);
        const earlier = await openSeries(page, scenarioDate(9), title);
        await expect(tags(earlier).first()).toHaveText('Corsa');
        const empty = await openSeries(page, day, title);
        await edit(empty);
        await scope
          .getByRole('button', { name: 'Solo questa istanza' })
          .click();
        await expect(region(empty).getByText('0 / 99')).toBeVisible();
        await select(page, empty, 'Palestra');
        await expect(tags(empty)).toHaveText(['Palestra']);
      } finally {
        await close();
      }
    },
  );
}

test('availability · unrelated items stay empty, cancellation discards unsaved links', async ({
  browser,
}, info) => {
  const { page, close } = await signedInPage(browser, info, { worlds: 5 });
  try {
    const date = scenarioDate(5);
    await openHome(page, date);
    const a = await createLinked(
      page,
      { kind: 'activity', date, title: uniqueTitle('Corsa') },
      ['Corsa'],
    );
    const composer = await openCreate(page, 'event');
    const title = uniqueTitle('Incontro');
    await configureCreate(composer, {
      kind: 'event',
      title,
      date,
      clock: '16:30',
    });
    const e = await submitCreate(page, composer, {
      kind: 'event',
      title,
      recurring: false,
    });
    await checkSaved(page, e, []);
    await reloadHome(page, date);
    const panel = await openInspector(page, e);
    await expect(region(panel)).toHaveCount(0);
    await edit(panel);
    await select(page, panel, 'Palestra', 'Inglese');
    page.once('dialog', (d) => void d.accept());
    await panel.getByRole('button', { name: 'Annulla', exact: true }).click();
    await expect(region(panel).getByRole('combobox')).toHaveCount(0);
    await checkSaved(page, e, []);
    await checkSaved(page, a, ['Corsa']);
  } finally {
    await close();
  }
});

test('capacity · 99 unique worlds, search, replacement, wrapping, overflow and reopening', async ({
  browser,
}, info) => {
  const { page, close } = await signedInPage(browser, info, { worlds: 6 });
  try {
    const date = scenarioDate(7),
      title = uniqueTitle('Allenamento');
    await openHome(page, date);
    const composer = await openCreate(page, 'activity');
    await configureCreate(composer, {
      kind: 'activity',
      date,
      title,
      recurrence: 'none',
    });
    await region(composer).getByRole('combobox').click();
    const options = page
      .getByRole('listbox', { name: 'Mondi disponibili' })
      .getByRole('option');
    await expect(options).toHaveCount(100);
    const names = await options.allTextContents();
    for (let i = 0; i < 99; i++) await options.nth(i).click();
    await expect(options.last()).toBeDisabled();
    await options.first().click();
    await options.last().click();
    await page.getByRole('button', { name: 'Selezionati (99)' }).click();
    await expect(options).toHaveCount(99);
    await page.getByRole('button', { name: 'Fine', exact: true }).click();
    await expect(tags(composer)).toHaveCount(99);
    expect(
      await region(composer)
        .locator('.tw-tags')
        .evaluate(
          (node) =>
            node.scrollHeight > node.clientHeight &&
            node.scrollWidth <= node.clientWidth,
        ),
    ).toBe(true);
    const saved = await submitCreate(page, composer, {
      kind: 'activity',
      title,
      recurring: false,
    });
    await checkSaved(page, saved, names.slice(1));
    await reloadHome(page, date);
    const panel = await openInspector(page, saved);
    await region(panel)
      .getByRole('button', { name: /^\+\d+$/ })
      .click();
    await expect(tags(panel)).toHaveCount(99);
    await region(panel).getByRole('button', { name: 'Mostra meno' }).click();
    await expect(tags(panel)).not.toHaveCount(99);
  } finally {
    await close();
  }
});
