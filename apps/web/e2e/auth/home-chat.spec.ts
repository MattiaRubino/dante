import { test, expect } from '@playwright/test';

// The no-tools boundary is deterministic and free even on CI. Every other
// layer, including the session cookie, CSRF, generated client and PostgreSQL, is real.
test('Home chat keeps a single private path across views, refresh and deletion', async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 1680, height: 1050 });
  await page.addInitScript(() => localStorage.setItem('dante.locale', 'it'));
  await page.goto('/');
  // Reserved by tooling/run-access-auth-stack.py, outside the auth and Timeline slots.
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unassigned browser account');
  await page
    .getByLabel('Email', { exact: true })
    .fill(`synthetic.user+e2e-${623 + index}@example.com`);
  await page
    .getByLabel('Password', { exact: true })
    .fill('correct horse battery staple');
  await page.getByRole('button', { name: 'Accedi', exact: true }).click();
  const chat = page.locator('#dante-chat');
  await expect(chat).toBeVisible();
  const onboarding = page.getByRole('dialog', { name: 'Completa il profilo' });
  // These fresh identities load their first-access dialog asynchronously.
  await expect(onboarding).toBeVisible();
  await onboarding.getByRole('button', { name: 'Chiudi' }).click();
  await expect(onboarding).toBeHidden();
  const button = (name: string) =>
    chat.getByRole('button', { name, exact: true });
  const field = chat.getByLabel('Scrivi a DANTE');
  const question = 'Sposta la riunione sintetica di venerdì';
  const send = async (text: string) => {
    await field.fill(text);
    await expect(field).toHaveValue(text);
    const admission = page.waitForResponse((r) =>
      r.url().endsWith('/api/v1/chat/send'),
    );
    await button('Invia').click();
    const res = await admission;
    expect(res.status()).toBe(200);
    expect(await res.headerValue('cache-control')).toContain('no-store');
  };
  await send(question);
  await expect(chat.locator('article')).toHaveCount(1);
  await expect(chat.locator('.answer')).toContainText('non posso');
  await field.fill('Bozza personale');
  const timeline = page.locator('[data-home-layout="today"]');
  const y = (await timeline.boundingBox())!.y;
  await button('Espandi chat').click();
  await expect(page.locator('.home-upper-workspace')).toBeHidden();
  expect((await timeline.boundingBox())!.y).toBeGreaterThan(y);
  await button('Comprimi assistente').click();
  await expect(field).toBeHidden();
  await button('Espandi assistente').click();
  await expect(field).toHaveValue('Bozza personale');
  await button('Riduci chat').click();
  // A new conversation stays a tab-local draft until admission.
  await button('Nuova chat').click();
  await field.fill('Altra bozza riservata');
  await button('Cronologia chat').click();
  await chat.locator('.items .it').first().click();
  await expect(field).toHaveValue('Bozza personale');
  await expect(chat.locator('article')).toHaveCount(1);
  await button('Nuova chat').click();
  await expect(field).toHaveValue('Altra bozza riservata');
  await field.fill('');
  await button('Cronologia chat').click();
  await chat.locator('.items .it').first().click();
  await button('Modifica domanda').click();
  await expect(field).toHaveValue(question);
  await button('Cronologia chat').click();
  await chat
    .getByRole('complementary')
    .getByRole('button', { name: 'Nuova chat' })
    .click();
  await button('Cronologia chat').click();
  await chat.locator('.items .it').first().click();
  await button('Annulla modifica').click();
  await expect(field).toHaveValue('Bozza personale');
  await expect(field).toBeFocused();
  await field.press('End');
  await field.press('Shift+Enter');
  await expect(field).toHaveValue('Bozza personale\n');
  await field.dispatchEvent('keydown', { key: 'Enter', isComposing: true });
  await expect(field).toHaveValue('Bozza personale\n');
  await field.fill('🙂'.repeat(8000));
  await expect(button('Invia')).toBeEnabled();
  await field.fill('🙂'.repeat(8001));
  await expect(button('Invia')).toBeDisabled();
  await field.fill('Bozza personale');
  await expect(chat.locator('article')).toHaveCount(1);
  await button('Cita risposta').click();
  await expect(chat.locator('.quoted')).toBeVisible();
  await send('Apri il calendario');
  await expect(chat.locator('article')).toHaveCount(2);
  await page.reload();
  await expect(chat.locator('article')).toHaveCount(2);
  await button('Rigenera risposta').first().click();
  await expect(chat.locator('.version')).toContainText('2 / 2');
  await button('Versione precedente').click();
  await expect(chat.locator('article')).toHaveCount(2);
  await chat.locator('.head .name').click();
  await button('Rinomina').click();
  await chat.getByLabel('Titolo').fill('Piano di venerdì');
  await button('Salva').click();
  await expect(chat.locator('.head .name')).toHaveText('Piano di venerdì');
  await chat.locator('.head .name').click();
  await button('Archivia').click();
  await expect(button('Ripristina chat')).toBeVisible();
  await button('Nuova chat').click();
  await button('Cronologia chat').click();
  await chat.getByPlaceholder('Cerca nelle chat').fill('sintetica');
  await chat.locator('.items .it').first().click();
  await button('Ripristina chat').click();
  await expect(field).toBeVisible();
  await chat.locator('.head .name').click();
  await button('Elimina').click();
  await button('Elimina definitivamente').click();
  await expect(chat.locator('article')).toHaveCount(0);
  await button('Cronologia chat').click();
  await expect(chat.getByText('Nessuna conversazione')).toBeVisible();
  await button('Nuova chat').click();
  await send('La seconda, per favore.');
  await expect(chat.locator('article')).toHaveCount(1);
  await expect(chat.locator('.answer')).toContainText(
    'A quale passaggio ti riferisci?',
  );
  await page.reload();
  await expect(chat.locator('.answer')).toContainText(
    'A quale passaggio ti riferisci?',
  );
  // Commit a genuine local response and withhold only its HTTP receipt.
  await button('Nuova chat').click();
  let confirm!: () => void;
  const committed = new Promise<void>((resolve) => {
    confirm = resolve;
  });
  let release!: () => void;
  const held = new Promise<void>((resolve) => {
    release = resolve;
  });
  let submissions = 0;
  await page.route('**/api/v1/chat/send', async (route) => {
    submissions++;
    const response = await route.fetch();
    expect(response.status()).toBe(200);
    confirm();
    await held;
    await route.abort().catch(() => undefined);
  });
  const marker = 'Sposta la riunione sintetica di mercoledì';
  await field.fill(marker);
  await button('Invia').click();
  await committed;
  await expect(chat.locator('.me')).toContainText(marker);
  await field.fill('Bozza non inviata');
  await button('Espandi chat').click();
  await button('Comprimi assistente').click();
  await button('Espandi assistente').click();
  await expect(field).toHaveValue('Bozza non inviata');
  expect(
    await page.evaluate(() => JSON.stringify(sessionStorage)),
  ).not.toContain('Bozza non inviata');
  expect(
    await page.evaluate(() => JSON.stringify(sessionStorage)),
  ).not.toContain(marker);
  try {
    await page.reload();
  } finally {
    release();
  }
  await expect(chat.locator('article')).toHaveCount(1);
  await expect(chat.locator('.me')).toContainText(marker);
  expect(submissions).toBe(1);
  await page.unroute('**/api/v1/chat/send');
});
