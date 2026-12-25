import { expect, test, type Page } from '@playwright/test';

// Browser fixture boundary: real layout and WebGL, no backend. Session and
// data requests fail as they do offline.

const MODEL = /dante-(crossing|day)[^/]*\.glb/;

function watchModels(page: Page): string[] {
  const models: string[] = [];
  page.on('request', (request) => {
    if (MODEL.test(request.url())) {
      models.push(request.url());
    }
  });
  return models;
}

async function box(page: Page, selector: string) {
  const bounds = await page.locator(selector).boundingBox();
  if (!bounds) {
    throw new Error(`${selector} is not on screen`);
  }
  return bounds;
}

/** The real clock keeps running: only the place changes. */
function zoneWhereItIs(hour: number): string {
  const ahead = ((hour - new Date().getUTCHours() + 36) % 24) - 12;
  // POSIX names count the other way round: Etc/GMT-3 is three hours ahead.
  return ahead === 0
    ? 'Etc/GMT'
    : `Etc/GMT${ahead > 0 ? '-' : '+'}${ahead < 0 ? -ahead : ahead}`;
}

test.describe('Dante on the access page', () => {
  test('walks between the text and the note without moving either', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    await expect(
      page.locator('.access-brand-stage .dante-mascot canvas'),
    ).toBeVisible({ timeout: 20_000 });

    const body = await box(page, '.access-brand-body');
    const track = await box(page, '.access-brand-mascot-track');
    const note = await box(page, '.access-brand-foot');
    const stage = await box(page, '.access-brand-stage');
    expect(track.y).toBeGreaterThan(body.y + body.height);
    expect(track.y + track.height).toBeLessThan(note.y);
    expect(track.x).toBeCloseTo(stage.x, 0);
    expect(track.width).toBeCloseTo(stage.width, 0);
    // The panel is still the only thing the keyboard and readers meet there.
    await expect(page.locator('.dante-crossing')).toHaveAttribute(
      'aria-hidden',
      'true',
    );
  });

  test('accepts a drag without affecting the sign-in form', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    const dante = page.locator('.dante-mascot[data-live="true"]');
    await expect(dante).toBeVisible({ timeout: 20_000 });
    const bounds = await box(page, '.dante-mascot');
    const y = bounds.y + bounds.height / 2;

    await page.mouse.move(bounds.x + 200, y);
    await expect(dante).toHaveCSS('cursor', 'grab');
    await page.mouse.down();
    await page.mouse.move(bounds.x + 425, y, { steps: 5 });
    await expect(dante).toHaveCSS('cursor', 'grabbing');
    await page.mouse.up();
    await expect(dante).toHaveCSS('cursor', 'grab');
    // Dragging the mascot never reaches the form beside it.
    await expect(page.getByLabel('Password', { exact: true })).toHaveValue('');
  });

  test('is left out when there is no room under the text', async ({ page }) => {
    const models = watchModels(page);
    await page.setViewportSize({ width: 1280, height: 600 });
    // Enlarged text takes the space Dante would walk in.
    await page.addInitScript(() => {
      document.addEventListener('DOMContentLoaded', () => {
        const style = document.createElement('style');
        style.textContent =
          '.access-brand-stage .access-brand-body { font-size: 40px; }';
        document.head.append(style);
      });
    });
    await page.goto('/');
    await expect(page.locator('.access-brand-stage')).toBeVisible();
    await expect(page.locator('.dante-crossing')).toBeAttached();
    await expect(page.locator('.dante-mascot')).toHaveCount(0);
    expect(models).toEqual([]);
  });

  test('does not download the model on a phone', async ({ page }) => {
    const models = watchModels(page);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await expect(page.locator('.access-panel')).toBeVisible();
    await expect(page.locator('.access-brand-stage')).toBeHidden();
    expect(models).toEqual([]);
  });

  test('sits still without the 3D model when motion is reduced', async ({
    page,
  }) => {
    const models = watchModels(page);
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    await expect(page.locator('.dante-mascot img')).toBeVisible();
    await expect(page.locator('.dante-mascot canvas')).toHaveCount(0);
    expect(models).toEqual([]);
  });
});

test.describe('Dante on the day ribbon', () => {
  test.use({ locale: 'it-IT' });

  for (const { place, timezoneId } of [
    { place: 'Rome', timezoneId: 'Europe/Rome' },
    { place: 'Auckland', timezoneId: 'Pacific/Auckland' },
  ]) {
    test(`stands under the hour label in ${place}`, async ({ browser }) => {
      const context = await browser.newContext({ timezoneId });
      const page = await context.newPage();
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto('/home');
      await expect(
        page.locator('.day-context-route .dante-mascot canvas'),
      ).toBeVisible({ timeout: 20_000 });

      const dante = await box(page, '.dante-mascot');
      const label = await box(page, '.day-context-now');
      const route = await box(page, '.day-context-route');
      const wanted = Math.min(
        route.x + route.width - 34,
        Math.max(route.x + 34, label.x + label.width / 2),
      );
      expect(Math.abs(dante.x + dante.width / 2 - wanted)).toBeLessThan(1.5);
      await context.close();
    });
  }

  test('rolls the yarn on the ground ahead of Dante at play time', async ({
    browser,
  }) => {
    // Greeting comes first, then he sits down: the ball arrives after that.
    test.setTimeout(70_000);
    const context = await browser.newContext({
      timezoneId: zoneWhereItIs(17),
    });
    const page = await context.newPage();
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/home');
    const yarn = page.locator('.dante-mascot-yarn');
    await expect(yarn).toHaveCSS('visibility', 'visible', { timeout: 60_000 });

    const dante = await box(page, '.day-context-route .dante-mascot');
    const route = await box(page, '.day-context-route');
    const ground = dante.y + dante.height * (1 - 1.4 / 8);
    for (let sample = 0; sample < 5; sample += 1) {
      const middle = await yarn.evaluate((ball) => {
        const { x, y, width, height } = ball.getBoundingClientRect();
        return { x: x + width / 2, y: y + height / 2, width: ball.clientWidth };
      });
      expect(middle.width).toBeLessThan(8);
      expect(middle.x).toBeGreaterThan(dante.x + dante.width / 2);
      expect(middle.x).toBeLessThan(route.x + route.width + 20);
      expect(Math.abs(middle.y + middle.width / 2 - ground)).toBeLessThan(1.5);
      await page.waitForTimeout(400);
    }
    await context.close();
  });

  test('keeps the ribbon still while the music button changes label', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/home');
    const route = await box(page, '.day-context-route');
    const button = await box(page, '.day-context-music');
    await page.getByRole('button', { name: 'Ascolta musica' }).click();
    await expect(
      page.getByRole('button', { name: 'Ferma musica' }),
    ).toBeVisible();
    expect(await box(page, '.day-context-route')).toEqual(route);
    expect(await box(page, '.day-context-music')).toEqual(button);
  });

  test('shows only the music icon on a phone, inside the screen', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/home');
    await expect(
      page.getByRole('button', { name: 'Ascolta musica' }),
    ).toBeVisible();
    await expect(page.locator('.day-context-music-labels')).toBeHidden();
    const button = await box(page, '.day-context-music');
    expect(button.x).toBeGreaterThanOrEqual(0);
    expect(button.x + button.width).toBeLessThanOrEqual(390);
    expect(button.width).toBeGreaterThanOrEqual(44);
    expect(button.height).toBeGreaterThanOrEqual(44);
  });

  test('changes the still picture for the music when motion is reduced', async ({
    page,
  }) => {
    const models = watchModels(page);
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/home');
    const picture = page.locator('.day-context-route .dante-mascot img');
    await expect(picture).toHaveAttribute('src', /dante-ribbon-still/);
    await page.getByRole('button', { name: 'Ascolta musica' }).click();
    // The build may inline this small picture, so its name is not always there.
    await expect(picture).not.toHaveAttribute('src', /dante-ribbon-still/);
    await expect(picture).toBeVisible();
    expect(
      await picture.evaluate((image: HTMLImageElement) => image.naturalWidth),
    ).toBeGreaterThan(0);
    expect(models).toEqual([]);
  });
});
