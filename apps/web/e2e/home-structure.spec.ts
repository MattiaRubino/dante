import { expect, test, type Locator, type Page } from '@playwright/test';

test.use({ locale: 'it-IT' });

const PRESSURE_WIDTHS = [
  1856, 1600, 1366, 1200, 1121, 1120, 1024, 901, 900, 760, 390,
] as const;

const AI_ROUND_TRIP_WIDTHS = [1856, 1366, 1024, 901] as const;
const STAGE_MODE_WIDTHS = [1366, 901, 900] as const;
const TIMELINE_EXPANSION_WIDTHS = [1856, 1366, 1121] as const;

const REQUIRED_HOME_REGIONS = [
  'shell',
  'ai-surface',
  'orientation',
  'central-stage',
  'timeline',
  'context-rail',
] as const;

type Box = NonNullable<Awaited<ReturnType<Locator['boundingBox']>>>;

async function visibleBox(locator: Locator): Promise<Box> {
  await expect(locator).toBeVisible();
  const box = await locator.boundingBox();
  expect(box).not.toBeNull();
  if (!box) {
    throw new Error('Expected visible structural geometry');
  }
  return box;
}

async function documentBox(locator: Locator): Promise<Box> {
  await expect(locator).toBeVisible();
  return locator.evaluate((element) => {
    const rect = element.getBoundingClientRect();
    return {
      x: rect.left + window.scrollX,
      y: rect.top + window.scrollY,
      width: rect.width,
      height: rect.height,
    };
  });
}

function expectClose(actual: number, expected: number, tolerance = 1.5) {
  expect(Math.abs(actual - expected)).toBeLessThanOrEqual(tolerance);
}

function expectSameBox(actual: Box, expected: Box, tolerance = 1.5) {
  expectClose(actual.x, expected.x, tolerance);
  expectClose(actual.y, expected.y, tolerance);
  expectClose(actual.width, expected.width, tolerance);
  expectClose(actual.height, expected.height, tolerance);
}

async function expectNoHorizontalPageOverflow(page: Page) {
  const overflow = await page.evaluate(() => {
    const root = document.documentElement;
    const body = document.body;
    return Math.max(root.scrollWidth, body.scrollWidth) - window.innerWidth;
  });
  expect(overflow).toBeLessThanOrEqual(1);
}

async function openHomeAt(page: Page, width: number) {
  await page.setViewportSize({ width, height: 1000 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/home');
  await expect(page.getByRole('main', { name: 'Home DANTE' })).toBeVisible();
}

for (const width of PRESSURE_WIDTHS) {
  test(`H0 structural composition remains bounded at ${width}px`, async ({
    page,
  }) => {
    await openHomeAt(page, width);

    const shell = page.locator('[data-home-region="shell"]');
    const topbar = page.locator('[data-app-region="topbar"]');
    const ai = page.locator('[data-home-region="ai-surface"]');
    const upper = page.locator('[data-home-layout="upper-workspace"]');
    const orientation = page.locator('[data-home-region="orientation"]');
    const stage = page.locator('[data-home-region="central-stage"]');
    const timeline = page.locator('[data-home-region="timeline"]');
    const rail = page.locator('[data-home-region="context-rail"]');

    await expect(shell).toHaveCount(1);
    await expect(topbar).toHaveCount(1);
    await expect(shell.locator('[data-app-region="topbar"]')).toHaveCount(0);

    for (const region of REQUIRED_HOME_REGIONS) {
      await expect(page.locator(`[data-home-region="${region}"]`)).toHaveCount(
        1,
      );
    }

    await expectNoHorizontalPageOverflow(page);

    const aiBox = await visibleBox(ai);
    const upperBox = await visibleBox(upper);
    const timelineBox = await visibleBox(timeline);

    if (width >= 1121) {
      await expect(
        rail.getByText('DA DANTE A TE', { exact: true }),
      ).toHaveCount(0);
      for (const label of ['Cronologia', 'Da registrare', 'Obiettivi']) {
        const tab = rail.getByRole('tab', { name: label, exact: true });
        await expect(tab).toHaveCSS('font-size', '14px');
        await expect(tab).toHaveCSS('font-weight', '600');
        const fits = await tab.evaluate(
          (element) => element.scrollWidth <= element.clientWidth,
        );
        expect(fits).toBe(true);
      }
      const railBox = await visibleBox(rail);
      expect(aiBox.x + aiBox.width).toBeLessThanOrEqual(upperBox.x + 2);
      expect(timelineBox.x + timelineBox.width).toBeLessThanOrEqual(
        railBox.x + 2,
      );
      expect(railBox.x).toBeGreaterThan(timelineBox.x);
      return;
    }

    await expect(rail).toBeHidden();
    expect(timelineBox.x + timelineBox.width).toBeGreaterThanOrEqual(width - 2);

    if (width >= 901) {
      expect(aiBox.x + aiBox.width).toBeLessThanOrEqual(upperBox.x + 2);
      return;
    }

    expect(aiBox.y + aiBox.height).toBeLessThanOrEqual(upperBox.y + 2);
    const orientationBox = await visibleBox(orientation);
    const stageBox = await visibleBox(stage);
    expect(orientationBox.y).toBeLessThan(stageBox.y);
  });
}

for (const width of AI_ROUND_TRIP_WIDTHS) {
  test(`H0 AI collapse round-trip restores macro geometry at ${width}px`, async ({
    page,
  }) => {
    await openHomeAt(page, width);

    const shell = page.locator('[data-home-region="shell"]');
    const upper = page.locator('[data-home-layout="upper-workspace"]');
    const today = page.locator('[data-home-layout="today"]');
    const beforeUpper = await visibleBox(upper);
    const beforeToday = await visibleBox(today);

    await page.getByRole('button', { name: 'Comprimi assistente' }).click();
    await expect(shell).toHaveAttribute('data-home-ai-state', 'collapsed');

    await page.getByRole('button', { name: 'Espandi assistente' }).click();
    await expect(shell).toHaveAttribute('data-home-ai-state', 'expanded');

    const afterUpper = await visibleBox(upper);
    const afterToday = await visibleBox(today);
    expectSameBox(afterUpper, beforeUpper);
    expectSameBox(afterToday, beforeToday);
    await expectNoHorizontalPageOverflow(page);
  });
}

for (const width of STAGE_MODE_WIDTHS) {
  test(`H0 Stage mode switch cannot reauthor Home macro geometry at ${width}px`, async ({
    page,
  }) => {
    await openHomeAt(page, width);

    const hero = page.locator('[data-home-layout="hero"]');
    const today = page.locator('[data-home-layout="today"]');
    const stage = page.locator('[data-home-region="central-stage"]');
    // A click below the fold may scroll the viewport at 900px.
    // Compare document coordinates so displacement still fails the test.
    const beforeHero = await documentBox(hero);
    const beforeToday = await documentBox(today);
    const beforeStage = await documentBox(stage);

    await stage.getByRole('button', { name: 'Proiezione successiva' }).click();
    await expect(stage).toHaveAttribute('data-home-stage-mode', 'signals');

    const afterHero = await documentBox(hero);
    const afterToday = await documentBox(today);
    const afterStage = await documentBox(stage);
    expectSameBox(afterHero, beforeHero);
    expectSameBox(afterToday, beforeToday);
    expectSameBox(afterStage, beforeStage);
    await expectNoHorizontalPageOverflow(page);
  });
}

for (const width of TIMELINE_EXPANSION_WIDTHS) {
  test(`H0 Timeline expansion only consumes Today rail space at ${width}px`, async ({
    page,
  }) => {
    await openHomeAt(page, width);

    const shell = page.locator('[data-home-region="shell"]');
    const hero = page.locator('[data-home-layout="hero"]');
    const timeline = page.locator('[data-home-region="timeline"]');
    const beforeHero = await documentBox(hero);
    const beforeTimeline = await documentBox(timeline);

    await page.getByRole('button', { name: 'Espandi timeline' }).click();
    await expect(shell).toHaveAttribute('data-home-timeline-state', 'expanded');

    const expandedHero = await documentBox(hero);
    const expandedTimeline = await documentBox(timeline);
    expectSameBox(expandedHero, beforeHero);
    expect(expandedTimeline.width).toBeGreaterThan(beforeTimeline.width + 100);
    await expectNoHorizontalPageOverflow(page);

    await page.getByRole('button', { name: 'Riduci timeline' }).click();
    await expect(shell).toHaveAttribute('data-home-timeline-state', 'normal');

    const restoredHero = await documentBox(hero);
    const restoredTimeline = await documentBox(timeline);
    expectSameBox(restoredHero, beforeHero);
    expectSameBox(restoredTimeline, beforeTimeline, 2);
  });
}

// Browser geometry only: deterministic HTTP read fixtures, no persistence claim.
for (const width of [1856, 1121]) {
  test(`Review and History keep independent bounded scrolls at ${width}px`, async ({
    page,
  }) => {
    const uuid = (value: number) =>
      `019a45a2-7180-7000-8000-${String(value).padStart(12, '0')}`;
    const owners = Array.from({ length: 12 }, (_, index) => uuid(index + 1));
    const children = Array.from({ length: 100 }, (_, index) => ({
      schedule_ref: uuid(index + 100),
      role_code: 'planned',
      display_name: `Sessione ${index + 1}`,
      presentation_order: index,
    }));
    const queue = owners.flatMap((ref, index) =>
      [null, ...children.map((child) => child.schedule_ref)].map((planned) => ({
        reason_code: 'session_unstarted',
        subject_kind: 'activity',
        subject_ref: ref,
        title: `Attività ${index + 1}`,
        summary:
          planned === null
            ? 'Sessione attività · non registrata'
            : `${children.find((child) => child.schedule_ref === planned)!.display_name} · non registrata`,
        effective_at: '2000-10-04T10:00:00Z',
        reconciliation_ref: null,
        outcome_ref: null,
        purpose_code: 'activity.session.unstarted',
        session_ref: null,
        session_timing_material_state_ref: null,
        planned_schedule_ref: planned,
        actions: [],
      })),
    );
    const history = Array.from({ length: 25 }, (_, index) => ({
      kind: 'scheduled_event',
      event_ref: uuid(index + 300),
      schedule_ref: uuid(index + 400),
      placement_material_state_ref: uuid(index + 500),
      title: `Evento passato ${index + 1}`,
      temporal_form: 'floating_local',
      starts_local_at: '2000-10-04T09:00:00',
      ends_local_at: '2000-10-04T10:00:00',
    }));
    await page.route('**/api/v1/temporal/resolution-queue', (route) =>
      route.fulfill({ json: { items: queue, count: queue.length } }),
    );
    await page.route('**/api/v1/temporal/activities/*/children', (route) =>
      route.fulfill({
        json: {
          parent_activity_ref: route.request().url().split('/').at(-2),
          session_capture_mode: 'record_and_live',
          schedules: [
            ...children,
            {
              schedule_ref: uuid(999),
              role_code: 'envelope',
              temporal_form: 'floating_local',
              starts_local_at: '2000-10-04T09:00:00',
              ends_local_at: '2000-10-04T10:00:00',
            },
          ],
        },
      }),
    );
    await page.route(
      '**/api/v1/temporal/home/chronology-candidates?*',
      (route) =>
        route.fulfill({
          json: {
            items: history.map((item) => ({
              schedule_ref: item.schedule_ref,
              end_local_at: item.ends_local_at,
              view_date: '2000-10-04',
            })),
            next_end_local_at: null,
            next_schedule_ref: null,
          },
        }),
    );
    await page.route('**/api/v1/temporal/timeline/window?*', (route) => {
      const params = new URL(route.request().url()).searchParams;
      return route.fulfill({
        json: {
          kind: 'window',
          start_date: params.get('start_date'),
          end_date_exclusive: params.get('end_date_exclusive'),
          effective_zone_id: 'Europe/Rome',
          items: history,
        },
      });
    });
    await openHomeAt(page, width);
    const rail = page.locator('.home-context-rail');
    const list = rail.locator('.home-resolution-list');
    await expect(rail.getByRole('article')).toHaveCount(12);
    await expect(
      rail.getByText(
        'Realtà, verifiche e decisioni che aspettano una risposta.',
      ),
    ).toHaveCount(0);
    // Home has page content above Today. Put the whole rail in the viewport
    // before testing its internal scrolls; scrolling the list cannot move Home.
    await rail.scrollIntoViewIfNeeded();
    await expect(rail).toBeInViewport({ ratio: 1 });
    const pageScrollBefore = await page.evaluate(() => window.scrollY);
    const railBefore = await documentBox(rail);
    const timeline = await documentBox(
      page.locator('[data-home-region="timeline"]'),
    );
    expect(railBefore.height).toBeLessThanOrEqual(timeline.height + 2);
    const inner = rail.getByRole('list', {
      name: 'Sessioni da registrare: Attività 1',
      exact: true,
    });
    await expect(inner.getByRole('listitem')).toHaveCount(101);
    const measurements = await inner.evaluate((element) => {
      const rows = [...element.children].map((row) =>
        row.getBoundingClientRect(),
      );
      const box = element.getBoundingClientRect();
      const buttons = [...element.querySelectorAll('button')];
      return {
        overflow: element.scrollHeight > element.clientHeight,
        height: box.height,
        rowsVisible: rows.filter(
          (row) => row.top >= box.top && row.bottom <= box.bottom + 1,
        ).length,
        buttonsInside: buttons.every(
          (button) =>
            button.getBoundingClientRect().right <=
            box.left + element.clientWidth,
        ),
        gutter: getComputedStyle(element).scrollbarGutter,
      };
    });
    expect(measurements.overflow).toBe(true);
    expect(measurements.rowsVisible).toBe(3);
    expect(measurements.buttonsInside).toBe(true);
    expect(measurements.gutter).toBe('stable');
    await inner.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    expect(await list.evaluate((element) => element.scrollTop)).toBe(0);
    await list.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    expect(await list.evaluate((element) => element.scrollTop)).toBeGreaterThan(
      0,
    );
    await expect(rail.getByRole('article').last()).toBeInViewport();
    expect(await page.evaluate(() => window.scrollY)).toBe(pageScrollBefore);
    expectSameBox(await documentBox(rail), railBefore);
    const assertAccent = async () => {
      const matches = await rail
        .locator('article.home-past-card')
        .first()
        .evaluate((element) => {
          const probe = document.createElement('span');
          probe.style.color = 'var(--home-past-accent)';
          element.append(probe);
          const equal =
            getComputedStyle(element).borderLeftColor ===
            getComputedStyle(probe).color;
          probe.remove();
          return equal;
        });
      expect(matches).toBe(true);
    };
    await assertAccent();
    await rail.getByRole('tab', { name: 'Cronologia', exact: true }).click();
    await expect(rail.getByRole('article')).toHaveCount(25);
    expect(
      await list.evaluate(
        (element) => element.scrollHeight > element.clientHeight,
      ),
    ).toBe(true);
    await list.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    await expect(rail.getByRole('article').last()).toBeInViewport();
    expect(await page.evaluate(() => window.scrollY)).toBe(pageScrollBefore);
    expectSameBox(await documentBox(rail), railBefore);
    await assertAccent();
    await expectNoHorizontalPageOverflow(page);
  });
}
