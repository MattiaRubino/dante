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
});
