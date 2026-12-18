import { expect } from '@playwright/test';

import { test } from './helpers/timeline-fixture';

test.use({ locale: 'it-IT' });

test('Timeline multi-zone ruler preserves 84px elastic geometry and stored preferences across reload', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/home');
  const trigger = page.getByRole('button', {
    name: /^Fuso orario della Timeline:/,
  });
  await expect(trigger).toBeVisible();
  await expect(page.locator('.timeline-ruler-column--secondary')).toHaveCount(
    0,
  );

  const openPanel = async () => {
    await trigger.click();
    const panel = page.getByRole('dialog', {
      name: 'Fuso orario della Timeline',
    });
    await expect(panel).toBeVisible();
    return panel;
  };
  const addSecondary = async (zone: string) => {
    const panel = await openPanel();
    await panel.getByRole('searchbox', { name: 'Cerca fuso o GMT' }).fill(zone);
    await panel
      .getByRole('button', {
        name: 'Aggiungi fuso secondario: ' + zone,
      })
      .click();
    await expect(panel).toBeVisible();
    await trigger.click();
  };
  await addSecondary('America/New_York');
  await addSecondary('Asia/Tokyo');
  const rulers = page.locator('.timeline-ruler-column');
  await expect(rulers).toHaveCount(3);
  await expect(page.locator('.timeline-ruler-column--secondary')).toHaveCount(
    2,
  );

  const geometry = await page
    .locator('.timeline-frame--production')
    .evaluate((frame) => {
      const columns = Array.from(
        frame.querySelectorAll<HTMLElement>('.timeline-ruler-column'),
      );
      return columns.map((column) => ({
        width: column.getBoundingClientRect().width,
        labelPositions: Array.from(
          column.querySelectorAll<HTMLElement>(
            '.timeline-ruler-day:first-child .timeline-ruler-label',
          ),
        )
          .slice(0, 8)
          .map((label) => label.style.top),
        labelFont: getComputedStyle(
          column.querySelector<HTMLElement>(
            '.timeline-ruler-label:not(.is-minor)',
          )!,
        ).fontSize,
      }));
    });
  expect(geometry).toHaveLength(3);
  for (const column of geometry) {
    expect(column.width).toBeCloseTo(84, 0);
    expect(column.labelPositions.length).toBeGreaterThan(2);
    expect(column.labelPositions).toEqual(geometry[2]!.labelPositions);
    expect(column.labelFont).toBe('14px');
  }

  const panel = await openPanel();
  await expect(panel).toContainText('3 di 3 fusi');
  await panel
    .getByRole('searchbox', { name: 'Cerca fuso o GMT' })
    .fill('Europe/London');
  await expect(
    panel.getByRole('button', {
      name: /^Aggiungi fuso secondario:/,
    }),
  ).toHaveCount(0);
  await trigger.click();
  await page.reload();
  await expect(page.locator('.timeline-ruler-column--secondary')).toHaveCount(
    2,
  );
  await expect(trigger).toBeVisible();

  const remove = await openPanel();
  await remove
    .getByRole('searchbox', { name: 'Cerca fuso o GMT' })
    .fill('Asia/Tokyo');
  await remove
    .getByRole('button', {
      name: 'Rimuovi fuso secondario: Asia/Tokyo',
    })
    .click();
  await expect(page.locator('.timeline-ruler-column--secondary')).toHaveCount(
    1,
  );
  await trigger.click();
});

test('group filters and reset preserve the accepted focus grammar', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/home');

  const focusChip = page.locator('[data-group-id="focus"]');
  const reset = page.getByRole('button', {
    name: 'Ripristina gruppi e focus',
  });
  const focusCard = page.locator('[data-timeline-event="7"]');
  const personalCard = page.locator('[data-timeline-event="12"]');

  await focusCard.scrollIntoViewIfNeeded();
  await expect(focusChip).toHaveAttribute('aria-pressed', 'false');
  await expect(focusCard).toHaveCount(1);
  await expect(personalCard).toHaveCount(1);

  const focusBox = await focusCard.boundingBox();
  expect(focusBox).not.toBeNull();
  if (!focusBox) {
    throw new Error('Expected Timeline focus-card geometry');
  }
  await page.mouse.click(
    focusBox.x + Math.max(12, focusBox.width - 16),
    focusBox.y +
      Math.min(focusBox.height - 12, Math.max(18, focusBox.height * 0.62)),
  );
  await expect(focusCard).toHaveClass(/is-focused/);

  await focusChip.click();
  await expect(focusChip).toHaveAttribute('aria-pressed', 'true');
  await expect(focusCard).toHaveCount(1);
  await expect(personalCard).toHaveCount(0);

  await reset.click();
  await expect(focusChip).toHaveAttribute('aria-pressed', 'false');
  await expect(page.locator('[data-timeline-event="7"]')).not.toHaveClass(
    /is-focused/,
  );
  await expect(page.locator('[data-timeline-event="12"]')).toHaveCount(1);
});

test('keyboard group reorder moves exactly one slot and remains reversible', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/home');

  const chips = page.locator('.dante-timeline-group-chip');
  const readOrder = () =>
    chips.evaluateAll((elements) =>
      elements.map((element) => element.getAttribute('data-group-id')),
    );

  await expect(chips).toHaveCount(6);
  const initialOrder = await readOrder();
  expect(initialOrder).toEqual([
    'focus',
    'riunioni',
    'salute',
    'creativita',
    'personale',
    'urgenze',
  ]);

  const creativity = page.locator('[data-group-id="creativita"]');
  await creativity.focus();
  await expect(creativity).toBeFocused();
  await creativity.press('Alt+ArrowRight');

  await expect
    .poll(readOrder)
    .toEqual([
      'focus',
      'riunioni',
      'salute',
      'personale',
      'creativita',
      'urgenze',
    ]);
  await expect(creativity).toBeFocused();

  await creativity.press('Alt+ArrowLeft');
  await expect.poll(readOrder).toEqual(initialOrder);
  await expect(creativity).toBeFocused();
});

test('header actions stay reachable at full size without covering the view controls', async ({
  page,
}) => {
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/home');

    await expect(page.locator('.timeline-now-line')).toHaveCount(1);
    await expect(
      page.getByRole('button', { name: 'Vista e legenda' }),
    ).toHaveCount(0);
    const group = page.getByRole('button', { name: 'Separa per gruppi' });
    const drafts = page.getByRole('button', { name: 'Apri Bozze' });
    // On narrow Home the Timeline follows the other sections vertically.
    // Bring the entire row into view once, never pan to individual buttons.
    const header = page.locator('.dante-timeline-header-row');
    await header.scrollIntoViewIfNeeded();
    for (const action of [group, drafts]) {
      await expect(action).toHaveCSS('width', '44px');
      await expect(action).toHaveCSS('height', '44px');
      await expect(action.locator('svg')).toHaveCSS('width', '21px');
      await expect(action).toBeInViewport({ ratio: 1 });
    }
    const controls = header.locator(
      '.dante-timeline-primary-actions button, .dante-timeline-actions button',
    );
    await expect(
      header.getByRole('button', { name: 'Apri attività da collocare' }),
    ).toBeVisible();
    await expect(
      header.getByRole('button', { name: 'Scegli vista Timeline' }),
    ).toBeVisible();
    await expect
      .poll(() =>
        controls.evaluateAll((buttons) =>
          buttons
            .filter((button) => {
              const rect = button.getBoundingClientRect();
              return (
                rect.left < 0 ||
                rect.right > window.innerWidth ||
                !button.contains(
                  document.elementFromPoint(
                    rect.x + rect.width / 2,
                    rect.y + rect.height / 2,
                  ),
                )
              );
            })
            .map((button) => button.getAttribute('aria-label')),
        ),
      )
      .toEqual([]);
  }
});

test('split and merge remain reversible without mutating group order', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('/home');

  const grid = page.locator('.timeline-grid');
  const chips = page.locator('.dante-timeline-group-chip');
  const readOrder = () =>
    chips.evaluateAll((elements) =>
      elements.map((element) => element.getAttribute('data-group-id')),
    );

  await expect(chips).toHaveCount(6);
  const initialOrder = await readOrder();

  const split = page.getByRole('button', { name: 'Separa per gruppi' });
  await split.click();
  await expect(grid).toHaveClass(/is-expanded/);
  await expect(
    page.getByRole('button', { name: 'Riunisci nella timeline' }),
  ).toHaveAttribute('aria-pressed', 'true');
  expect(await readOrder()).toEqual(initialOrder);

  await page.getByRole('button', { name: 'Riunisci nella timeline' }).click();
  await expect(grid).not.toHaveClass(/is-expanded/);
  await expect(
    page.getByRole('button', { name: 'Separa per gruppi' }),
  ).toHaveAttribute('aria-pressed', 'false');
  expect(await readOrder()).toEqual(initialOrder);
});
