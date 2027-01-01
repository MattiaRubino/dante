import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect, type Page, type TestInfo } from '@playwright/test';
import { chooseViewZone } from './temporal-session-recording-support';
import { create, openHome, dateAfter } from './temporal-user-journey-support';

// The no-tools boundary is deterministic and free even on CI. Every other
// layer, including the session cookie, CSRF, generated client and PostgreSQL, is real.
test('Home chat keeps a single private path across views, refresh and deletion', async ({
  page,
}, info) => {
  test.setTimeout(120000);
  page.setDefaultTimeout(10000);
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
  await test.step('reads a real day and resolves the follow-up after reload', async () => {
    await send('Cosa ho il 2027-03-07?');
    await expect(chat.locator('.answer')).toContainText('07/03/2027');
    await page.reload();
    await expect(field).toBeVisible();
    await button('Espandi chat').click();
    await send('E dopo le 17?');
    await expect(chat.locator('.answer').last()).toContainText('07/03/2027');
    await send('Cosa ricordi?');
    await expect(chat.locator('.answer').last()).toContainText(
      'Non ho preferenze',
    );
    await send('Crea attività Inglese il 2090-03-07 alle 10 per 30 minuti');
    await expect(chat.locator('.answer').last()).toContainText('Anteprima');
    await page.reload();
    await expect(field).toBeVisible();
    await send('Confermo');
    await expect(chat.locator('.answer').last()).toContainText(
      'Timeline aggiornata',
    );
    await send('Sposta Inglese il 2090-03-07 alle 14');
    await expect(chat.locator('.answer').last()).toContainText('14:00-14:30');
    await send('Confermo');
    await expect(chat.locator('.answer').last()).toContainText(
      'Timeline aggiornata',
    );
    await send('Annulla spostamento');
    await expect(chat.locator('.answer').last()).toContainText(
      'Orario ripristinato',
    );
    await send('Cosa ho il 2090-03-07?');
    await expect(chat.locator('.answer').last()).toContainText('10:00-10:30');
    await send('Cambia durata Inglese il 2090-03-07 a 45 minuti');
    await expect(chat.locator('.answer').last()).toContainText('10:00-10:45');
    await send('Confermo');
    await expect(chat.locator('.answer').last()).toContainText(
      'Timeline aggiornata',
    );
    await send('Togli dal calendario attività Inglese il 2090-03-07');
    await expect(chat.locator('.answer').last()).toContainText(
      'Annulla rimozione',
    );
    await send('Confermo');
    await expect(chat.locator('.answer').last()).toContainText(
      'Timeline aggiornata',
    );
    await page.reload();
    await expect(field).toBeVisible();
    await send('Annulla rimozione');
    await expect(chat.locator('.answer').last()).toContainText(
      'Orario ripristinato',
    );
    await send('Cosa ho il 2090-03-07?');
    await expect(chat.locator('.answer').last()).toContainText('10:00-10:45');
    await send('Elimina attività Inglese il 2090-03-07');
    await expect(chat.locator('.answer').last()).toContainText(
      'Confermo eliminazione',
    );
    await send('No');
    await expect(chat.locator('.answer').last()).toContainText(
      'Proposta scartata',
    );
    await send(
      'Organizza dal 2090-03-08 per 2 giorni dalle 9 alle 11: Lettura 30 minuti, Corsa 45 minuti',
    );
    await expect(chat.locator('.answer').last()).toContainText(
      'Confermo piano 2',
    );
    await page.reload();
    await expect(field).toBeVisible();
    await send('Confermo piano 2');
    await expect(chat.locator('.answer').last()).toContainText(
      'Timeline aggiornata',
    );
    await send('Cosa ho il 2090-03-08?');
    await expect(chat.locator('.answer').last()).toContainText('Lettura');
    await expect(chat.locator('.answer').last()).toContainText('Corsa');
    if (await button('Riduci chat').isVisible())
      await button('Riduci chat').click();
    await chat.locator('.head .name').click();
    await button('Elimina').click();
    await button('Elimina definitivamente').click();
    await expect(chat.locator('article')).toHaveCount(0);
  });
  await send(question);
  await expect(chat.locator('article')).toHaveCount(1);
  await expect(chat.locator('.answer')).toContainText('non posso');
  await field.fill('Bozza personale');
  const composer = chat.locator('.compose');
  const normalWidth = (await composer.boundingBox())!.width;
  const timeline = page.locator('[data-home-layout="today"]');
  const y = (await timeline.boundingBox())!.y;
  await button('Espandi chat').click();
  await expect(page.locator('.home-upper-workspace')).toBeHidden();
  expect((await timeline.boundingBox())!.y).toBeGreaterThan(y);
  await expect(composer).toHaveCSS('width', '840px');
  await expect(chat.locator('.inner')).toHaveCSS('width', '760px');
  await button('Comprimi assistente').click();
  await expect(field).toBeHidden();
  await button('Espandi assistente').click();
  await expect(field).toHaveValue('Bozza personale');
  await button('Riduci chat').click();
  expect((await composer.boundingBox())!.width).toBe(normalWidth);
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
  await test.step('edit a middle question without its revoked quote, then return to the original branch', async () => {
    await send('Sposta la riunione di lunedì');
    await expect(chat.locator('article')).toHaveCount(3);
    await button('Modifica domanda').nth(1).click();
    await button('Rimuovi citazione').click();
    await send('Sposta la riunione del martedì');
    await expect(chat.locator('article')).toHaveCount(2);
    await expect(
      chat.locator('article').last().locator('blockquote'),
    ).toHaveCount(0);
    await button('Versione precedente').last().click();
    await expect(chat.locator('article')).toHaveCount(3);
    await expect(chat.locator('.me').last()).toHaveText(
      'Sposta la riunione di lunedì',
    );
    await expect(
      chat.locator('article').nth(1).locator('blockquote'),
    ).toHaveCount(1);
  });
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
  await page.evaluate(() => {
    const chat = document.querySelector('#dante-chat')!;
    const start = () => performance.mark('chat-send');
    const observer = new MutationObserver(() => {
      if (chat.querySelector('.me')) {
        performance.mark('chat-render');
        observer.disconnect();
      }
    });
    chat
      .querySelector('.send')!
      .addEventListener('click', start, { once: true });
    observer.observe(chat, { childList: true, subtree: true });
  });
  await button('Invia').click();
  await committed;
  await expect(chat.locator('.me')).toContainText(marker);
  console.log(
    'chat-local-dom-ms',
    await page.evaluate(
      () => performance.measure('local', 'chat-send', 'chat-render').duration,
    ),
  );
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
  await expect(chat.locator('article .response')).toBeVisible();
  await test.step('keyboard, controls and responsive breakpoints', async () => {
    await chat.locator('.head .name').focus();
    await page.keyboard.press('Enter');
    await expect(button('Cerca in questa chat')).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(chat.locator('.head .name')).toBeFocused();
    for (const [width, height] of [
      [320, 640],
      [844, 390],
      [900, 790],
      [901, 790],
      [1120, 700],
      [1121, 700],
      [3440, 1120],
    ] as const) {
      await page.setViewportSize({ width, height });
      for (const name of ['Espandi chat', 'Riduci chat']) {
        await expect(field).toBeVisible();
        const clipped = await chat.evaluate((node) => {
          const box = node.getBoundingClientRect();
          return [
            ...node.querySelectorAll('.head button, .entry button, textarea'),
          ]
            .filter((el) => {
              const b = el.getBoundingClientRect();
              return (
                b.width &&
                (b.left < box.left - 1 ||
                  b.right > box.right + 1 ||
                  b.top < box.top - 1 ||
                  b.bottom > box.bottom + 1)
              );
            })
            .map((el) => el.getAttribute('aria-label'));
        });
        expect(clipped, String(width) + ' ' + name).toEqual([]);
        await button(name).click();
      }
    }
    await page.setViewportSize({ width: 1680, height: 1050 });
  });
  await test.step('pending snapshots, stop race and switching conversations', async () => {
    // Fixture only for transport states: the real local turn is already
    // complete. No credentials, account contents or prompts enter timings.
    const windows = '**/api/v1/chat/window';
    let probes = 0;
    let pending = true;
    let starts = 0;
    let ready = 0;
    let final = 0;
    let reads = 0;
    const change = '**/api/v1/chat/change';
    await page.route(change, async (route) => {
      const body = route.request().postDataJSON() as { action: string };
      if (body.action === 'read') reads++;
      await route.continue();
    });
    await page.route(windows, async (route) => {
      const response = await route.fetch();
      const body = (await response.json()) as {
        item: { pending: boolean; unread: boolean };
        turns: { status: string; answer: string | null }[];
      };
      if (!pending) {
        final = Date.now();
        await route.fulfill({ response });
        return;
      }
      probes++;
      if (probes === 1) starts = Date.now();
      if (probes <= 2 || !ready) {
        body.item.pending = true;
        body.item.unread = true;
        for (const row of body.turns) {
          row.status = 'running';
          row.answer = 'UNPUBLISHED';
        }
        await route.fulfill({ response, json: body });
      } else {
        pending = false;
        final = Date.now();
        await route.fulfill({ response });
      }
    });
    try {
      await page.reload();
      await expect(button('Interrompi')).toBeVisible();
      await expect(chat.locator('.typing')).toContainText('Sto preparando');
      await expect(chat).not.toContainText('UNPUBLISHED');
      await field.fill('Bozza durante la risposta');
      await expect.poll(() => probes).toBeGreaterThanOrEqual(2);
      expect(reads).toBe(0);
      ready = Date.now();
      await expect(chat.locator('.response')).toHaveCount(1);
      expect(final).toBeGreaterThanOrEqual(ready);
      await expect(field).toHaveValue('Bozza durante la risposta');
      console.log(
        'chat-synthetic-poll-ms',
        final - starts,
        final - ready,
        probes,
      );
      pending = true;
      ready = 0;
      await page.reload();
      await expect(button('Interrompi')).toBeVisible();
      await field.fill('Bozza della prima chat');
      await button('Nuova chat').click();
      await field.fill('Bozza della seconda chat');
      pending = false;
      await expect(chat.locator('.response')).toHaveCount(0);
      await expect(field).toHaveValue('Bozza della seconda chat');
      await button('Cronologia chat').click();
      await chat.locator('.items .it').filter({ hasText: marker }).click();
      await expect(field).toHaveValue('Bozza della prima chat');
      await expect(chat.locator('.response')).toHaveCount(1);
      pending = true;
      await page.reload();
      await expect(button('Interrompi')).toBeVisible();
      pending = false;
      const stop = page.waitForResponse(
        (r) =>
          r.url().endsWith('/api/v1/chat/change') &&
          (r.request().postDataJSON() as { action: string }).action === 'stop',
      );
      await button('Interrompi').click();
      expect(await (await stop).json()).toMatchObject({ state: 'completed' });
      await expect(chat.locator('.response')).toHaveCount(1);
      await expect(chat.locator('.typing')).toHaveCount(0);
    } finally {
      await page.unroute(windows);
      await page.unroute(change);
    }
  });
  // This rendering probe substitutes a long, untrusted reply. The
  // admission, cookie, storage, version and revocation tests use real data.
  await test.step('reader retains a passage across reflow and never downloads Markdown images', async () => {
    let external = 0;
    await page.route('https://untrusted.invalid/**', async (route) => {
      external++;
      await route.abort();
    });
    const blocks = Array.from(
      { length: 80 },
      (_, i) => 'Passaggio ' + i + ' ' + 'testo di prova '.repeat(8),
    );
    const text = [
      '![alt](https://untrusted.invalid/tracker)',
      '<img src="https://untrusted.invalid/tracker">',
      '[bad](javascript:alert(1))',
      '[ok](https://example.org/help)',
      ...blocks,
    ].join('\n\n');
    await page.route('**/api/v1/chat/window', async (route) => {
      const response = await route.fetch();
      const body = (await response.json()) as { turns: { answer: string }[] };
      for (const row of body.turns) row.answer = text;
      await route.fulfill({ response, json: body });
    });
    try {
      await page.reload();
      const line = chat
        .locator('.response p')
        .filter({ hasText: 'Passaggio 40 ' });
      await expect(line).toHaveCount(1);
      const thread = chat.locator('.thread');
      // A late first ResizeObserver callback can otherwise undo the scroll
      // before Firefox delivers its event. Let the initial layout settle.
      await line.evaluate(async (p) => {
        await document.fonts.ready;
        await new Promise<void>((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
        );
        p.scrollIntoView({ block: 'start' });
      });
      await expect(button('Vai agli ultimi messaggi')).toBeVisible();
      const relative = () =>
        line.evaluate(
          (p) =>
            p.getBoundingClientRect().top -
            p.closest('.thread')!.getBoundingClientRect().top,
        );
      await expect.poll(relative).toBeLessThan(3);
      await button('Espandi chat').click();
      await expect.poll(async () => Math.abs(await relative())).toBeLessThan(6);
      await button('Riduci chat').click();
      await expect.poll(async () => Math.abs(await relative())).toBeLessThan(6);
      await thread.evaluate((el) => {
        el.style.fontSize = '20px';
      });
      await expect.poll(async () => Math.abs(await relative())).toBeLessThan(6);
      await button('Vai agli ultimi messaggi').click();
      await expect(button('Vai agli ultimi messaggi')).toBeHidden();
      await expect(chat.locator('.response img')).toHaveCount(0);
      await expect(chat.locator('.response a')).toHaveCount(1);
      await expect(chat.locator('.response a')).toHaveAttribute(
        'referrerpolicy',
        'no-referrer',
      );
      expect(external).toBe(0);
    } finally {
      await page.unroute('**/api/v1/chat/window');
      await page.unroute('https://untrusted.invalid/**');
    }
    await page.reload();
    await expect(chat.locator('.answer')).toContainText('non posso');
  });
  await test.step('failed delivery retains both drafts and never sends on reconnection', async () => {
    let fail!: () => void;
    const gate = new Promise<void>((resolve) => {
      fail = resolve;
    });
    const attempts: string[] = [];
    const sendUrl = '**/api/v1/chat/send';
    await page.route(sendUrl, async (route) => {
      const body = route.request().postDataJSON() as { request: string };
      attempts.push(body.request);
      await gate;
      await route.abort();
    });
    try {
      await field.fill('Sposta la riunione sintetica persa');
      await button('Invia').click();
      await field.fill('Promemoria successivo');
      fail();
      await expect(button('Recupera')).toBeVisible();
      await button('Recupera').click();
      await expect(field).toHaveValue('Sposta la riunione sintetica persa');
      await page.context().setOffline(true);
      await expect(button('Invia')).toBeDisabled();
      await page.context().setOffline(false);
      await expect(button('Invia')).toBeEnabled();
      expect(attempts).toHaveLength(1);
      await button('Invia').click();
      await expect.poll(() => attempts.length).toBe(2);
      expect(attempts[0]).toBeTruthy();
      expect(attempts[0]).toBe(attempts[1]);
      await expect(field).toHaveValue('Sposta la riunione sintetica persa');
      await button('Recupera').click();
      await expect(field).toHaveValue('Promemoria successivo');
    } finally {
      fail();
      await page.context().setOffline(false);
      await page.unroute(sendUrl);
    }
  });
  await test.step('page beyond the recent window and reopen a search hit', async () => {
    await page.reload();
    await expect(chat.locator('article')).toHaveCount(1);
    const start = Date.now();
    for (let i = 1; i <= 21; i++) {
      const message = 'Sposta la riunione sintetica di venerdì numero ' + i;
      await send(message);
      await expect(chat.locator('.me').last()).toHaveText(message);
    }
    await expect(chat.locator('article')).toHaveCount(20);
    const older = Date.now();
    await button('Messaggi precedenti').click();
    await expect(chat.locator('article')).toHaveCount(2);
    await expect(chat.locator('.me').first()).toHaveText(marker);
    await button('Messaggi successivi').click();
    await expect(chat.locator('article')).toHaveCount(20);
    const search = Date.now();
    await chat.locator('.head .name').click();
    await button('Cerca in questa chat').click();
    await chat.getByPlaceholder('Cerca in questa chat').fill('mercoledì');
    await chat.locator('.items .it').first().click();
    await expect(chat.locator('.hit .me')).toHaveText(marker);
    await button('Vai agli ultimi messaggi').click();
    await expect(chat.locator('.me').last()).toContainText('numero 21');
    console.log(
      'chat-history-ms',
      older - start,
      search - older,
      Date.now() - search,
    );
    await info.attach('history-timing.json', {
      body: JSON.stringify({
        turns: 22,
        sendMs: older - start,
        pagingMs: search - older,
        searchAndReturnMs: Date.now() - search,
      }),
      contentType: 'application/json',
    });
  });
  await test.step('an unavailable quotation and invalid deadline preserve editable text', async () => {
    await button('Cita risposta').last().click();
    const draft = 'Controlla questa riunione';
    await field.fill(draft);
    let writes = 0;
    const windows = '**/api/v1/chat/window';
    const sends = '**/api/v1/chat/send';
    await page.route(windows, async (route) => {
      const body = route.request().postDataJSON() as { branch?: string };
      if (body.branch)
        await route.fulfill({ status: 404, json: { code: 'chat.missing' } });
      else await route.continue();
    });
    await page.route(sends, async (route) => {
      writes++;
      await route.fulfill({
        status: 422,
        json: { code: 'watch.invalid_deadline' },
      });
    });
    try {
      await button('Invia').click();
      await expect(chat.locator('.quoted')).toHaveCount(0);
      await expect(field).toHaveValue(draft);
      expect(writes).toBe(0);
      await button('Invia').click();
      await expect(chat.getByRole('alert')).toContainText(
        'Controlla i dati inseriti.',
      );
      await expect(chat.getByRole('alert')).not.toContainText('troppo lungo');
      await expect(field).toHaveValue(draft);
      expect(writes).toBe(1);
    } finally {
      await page.unroute(windows);
      await page.unroute(sends);
    }
  });
  await test.step('a draft in a deleted chat does not survive in another tab', async () => {
    await field.fill('Questa bozza non deve ricomparire');
    const peer = await page.context().newPage();
    try {
      await peer.addInitScript(() =>
        localStorage.setItem('dante.locale', 'it'),
      );
      await peer.goto('/');
      const second = peer.locator('#dante-chat');
      await second
        .getByRole('button', { name: 'Cronologia chat', exact: true })
        .click();
      await second.locator('.items .it').filter({ hasText: marker }).click();
      await expect(second.locator('.me').last()).toContainText('numero 21');
      const sendPath = '**/api/v1/chat/send';
      const peerSend = async (text: string) => {
        await second.getByLabel('Scrivi a DANTE').fill(text);
        const done = peer.waitForResponse((r) =>
          r.url().endsWith('/api/v1/chat/send'),
        );
        await second
          .getByRole('button', { name: 'Invia', exact: true })
          .click();
        expect((await done).status()).toBe(200);
        await expect(second.locator('article .me').last()).toHaveText(text);
      };
      await test.step('the second writer cannot overwrite the same head', async () => {
        const stale = 'Sposta la riunione sintetica di martedì';
        const winner = 'Sposta la riunione sintetica di sabato';
        let unblock!: () => void;
        const gate = new Promise<void>((resolve) => {
          unblock = resolve;
        });
        let writes = 0;
        await page.route(sendPath, async (route) => {
          writes++;
          await gate;
          await route.continue();
        });
        try {
          await field.fill(stale);
          const denied = page.waitForResponse((r) =>
            r.url().endsWith('/api/v1/chat/send'),
          );
          await button('Invia').click();
          await expect.poll(() => writes).toBe(1);
          await peerSend(winner);
          unblock();
          expect((await denied).status()).toBe(409);
          await expect(chat.locator('article .me').last()).toHaveText(winner);
          await expect(field).toHaveValue(stale);
          expect(writes).toBe(1);
        } finally {
          unblock();
          await page.unroute(sendPath);
        }
      });
      await test.step('only the authorized anchored window restores a lost receipt beyond twenty newer turns', async () => {
        const lost = 'Sposta la riunione sintetica di domenica';
        const next = 'Altra bozza da non sovrascrivere';
        let releaseReceipt!: () => void;
        const heldReceipt = new Promise<void>((resolve) => {
          releaseReceipt = resolve;
        });
        let writes = 0;
        let reference: { id: string; request: string } | undefined;
        await page.route(sendPath, async (route) => {
          writes++;
          const { id, request } = route.request().postDataJSON() as {
            id: string;
            request: string;
          };
          const receipt = await route.fetch();
          expect(receipt.status()).toBe(200);
          reference = { id, request };
          await heldReceipt;
          await route.abort();
        });
        try {
          await field.fill(lost);
          await button('Invia').click();
          await expect.poll(() => !!reference).toBe(true);
          await field.fill(next);
          await peer.reload();
          await expect(second.locator('article .me').last()).toHaveText(lost);
          for (let n = 1; n <= 20; n++)
            await peerSend(question + ' successiva ' + n);
          await expect(
            second.locator('article .me').filter({ hasText: lost }),
          ).toHaveCount(0);
          const read = page.waitForResponse((r) =>
            r.url().endsWith('/api/v1/chat/outcome'),
          );
          releaseReceipt();
          const response = await read;
          expect(response.status()).toBe(200);
          expect(response.request().postDataJSON()).toEqual({
            ...reference,
            include_current: true,
          });
          await expect(chat.locator('.hit .me')).toHaveText(lost);
          await expect(field).toHaveValue(next);
          expect(writes).toBe(1);
          await button('Vai agli ultimi messaggi').click();
          await expect(chat.locator('article .me').last()).toContainText(
            'successiva 20',
          );
        } finally {
          releaseReceipt();
          await page.unroute(sendPath);
        }
      });
      await field.fill('Questa bozza non deve ricomparire');
      await second.locator('.head .name').click();
      await second
        .getByRole('button', { name: 'Elimina', exact: true })
        .click();
      await second
        .getByRole('button', { name: 'Elimina definitivamente' })
        .click();
      await expect(second.locator('article')).toHaveCount(0);
      await expect(chat.locator('article')).toHaveCount(0);
      await expect(
        chat.locator('.items .it').filter({ hasText: marker }),
      ).toHaveCount(0);
      await button('Chiudi elenco').click();
      await expect(field).toHaveValue('');
    } finally {
      await peer.close();
    }
  });
  await test.step('reads a continuous slot once and preserves the conditional result on reload', async () => {
    const prompt =
      'Controlla se domani tra le 15 e le 18 ho 45 minuti consecutivi. Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio pannello prima delle 14. Non spostare niente.';
    await send(prompt);
    const answer = chat.locator('.answer').last();
    await expect(answer).toContainText('15:00-15:45');
    await expect(answer).toContainText("L'avviso non è partito");
    const original = await answer.innerText();
    await page.reload();
    await expect(field).toBeVisible();
    await expect(answer).toHaveText(original, { useInnerText: true });
    await expect(chat.locator('article .me').last()).toHaveText(prompt);
  });
});

// The disposable host attests only these calendar owners. No production grant.
test('Global notifications keep confirmed monitoring outside chat', async ({
  page,
  browser,
}, info) => {
  test.setTimeout(100000);
  page.setDefaultTimeout(15000);
  await page.setViewportSize({ width: 1440, height: 940 });
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unassigned browser account');
  const login = async (client: typeof page) => {
    await client.addInitScript(() =>
      localStorage.setItem('dante.locale', 'it'),
    );
    await client.goto('/');
    await client
      .getByLabel('Email', { exact: true })
      .fill(`synthetic.user+e2e-${626 + index}@example.com`);
    await client
      .getByLabel('Password', { exact: true })
      .fill('correct horse battery staple');
    await client.getByRole('button', { name: 'Accedi', exact: true }).click();
    await expect(client.locator('#dante-chat')).toBeVisible();
  };
  await login(page);
  const chat = page.locator('#dante-chat');
  await expect(chat).toBeVisible();
  const send = async (text: string, response: string) => {
    await chat.getByLabel('Scrivi a DANTE').fill(text);
    await chat.getByRole('button', { name: 'Invia', exact: true }).click();
    await expect(chat.locator('.answer').last()).toContainText(response, {
      timeout: 15000,
    });
  };
  const tomorrow = await page.evaluate(() => {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return [
      d.getFullYear(),
      String(d.getMonth() + 1).padStart(2, '0'),
      String(d.getDate()).padStart(2, '0'),
    ].join('-');
  });
  await send(
    `Crea attività Inglese il ${tomorrow} alle 15 per 30 minuti`,
    'Anteprima',
  );
  await send('Confermo', 'Timeline aggiornata');
  await send(
    'Controlla se domani tra le 15 e le 16 ho 60 minuti consecutivi. Se ora non ci sono, ricontrolla e pubblica un solo avviso in Notifiche prima delle 14. Non spostare niente.',
    'Notifiche',
  );
  const bell = page.getByRole('button', { name: 'Notifiche', exact: true });
  const center = page.getByRole('dialog', { name: 'Notifiche' });
  const control = (name: string) =>
    center.getByRole('button', { name, exact: true });
  await expect(
    chat.getByRole('button', { name: 'Conferma monitoraggio' }),
  ).toHaveCount(0);
  const peer = await browser.newPage();
  try {
    await login(peer);
    const otherBell = peer.getByRole('button', {
      name: 'Notifiche',
      exact: true,
    });
    await expect(otherBell).toHaveText('1');
    await expect(bell).toHaveText('1');
    await bell.click();
    const notice = center.getByRole('button', {
      name: /Disponibilità rilevata/,
    });
    await expect(notice).toContainText('Da leggere');
    await control('Cronologia').click();
    await expect(center).toContainText('Avviso pubblicato');
    await expect(notice).toHaveCount(0);
    await control('Chiudi').click();
    await page.reload();
    await expect(bell).toHaveText('1');
    await bell.click();
    await notice.click();
    await expect(center).toContainText('Nessuna prenotazione');
    await expect(notice).not.toContainText('Da leggere');
    await control('Verifica ora').click();
    await expect(center).toContainText('Spazio disponibile alla verifica');
    await control('Chiudi').click();
    await expect(bell).toHaveText('');
    await otherBell.click();
    const second = peer.getByRole('dialog', { name: 'Notifiche' });
    const historical = second.getByRole('button', {
      name: /Disponibilità rilevata/,
    });
    await expect(historical).toHaveCount(1);
    await expect(historical).not.toContainText('Da leggere');
    await historical.click();
    await expect(second).toContainText('Nessuna prenotazione');
    await second.getByRole('button', { name: 'Chiudi' }).click();
    await expect(otherBell).toHaveText('');
  } finally {
    await peer.close();
  }
  await bell.click();
  await control('Monitoraggi').click();
  await expect(center).toContainText('Ogni 15 minuti');
  await expect(center).toContainText('14:00');
  await expect(center).toContainText('Da confermare');
  // Drop only the acknowledgement after the real server commits. Recover by listing.
  await page.route(
    '**/api/v1/notifications/confirm',
    async (route) => {
      const response = await route.fetch();
      expect(response.status()).toBe(200);
      await route.abort();
    },
    { times: 1 },
  );
  await control('Conferma monitoraggio').click();
  await expect(center).toContainText('Attivo');
  await expect(control('Interrompi')).toHaveCount(1);
  await expect(control('Conferma monitoraggio')).toHaveCount(0);
  await center.getByLabel(/Nuovo termine/).fill(tomorrow + 'T13:00');
  await control('Modifica termine').click();
  await expect(center).toContainText('13:00');
  await page.keyboard.press('Escape');
  await expect(center).toBeHidden();
  await chat.locator('.head .name').click();
  await chat.getByRole('button', { name: 'Elimina', exact: true }).click();
  await chat.getByRole('button', { name: 'Elimina definitivamente' }).click();
  await expect(chat.locator('article')).toHaveCount(0);
  await page.goto('/today');
  await page.setViewportSize({ width: 375, height: 760 });
  await bell.click();
  await control('Monitoraggi').click();
  await expect(center).toContainText('13:00');
  expect(await center.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(
    true,
  );
  await control('Interrompi').click();
  await expect(center).toContainText('Nessun monitoraggio');
  await control('Cronologia').click();
  await expect(center).toContainText('Interrotto');
  await control('Chiudi').click();
  await expect(center).toBeHidden();

  // A move receipt is independent of monitoring and contains no private title.
  await page.setViewportSize({ width: 1560, height: 940 });
  const day = dateAfter(tomorrow, 2);
  await openHome(page, day);
  await create(page, {
    kind: 'activity',
    title: 'Conversazione',
    date: day,
    clock: '10:00',
    recurrence: 'daily',
    repeatCount: 2,
  });
  // The initial GET can be ready before the full native materialization
  // cycle closes. A partial checkpoint is deliberately insufficient.
  const checkpoint = () =>
    page.waitForResponse(async (response) => {
      if (
        !response.url().endsWith('/api/v1/temporal/occurrences/checkpoint') ||
        !response.ok()
      )
        return false;
      const value = (await response.json().catch(() => null)) as {
        start_date: string;
        occurrence_count: number;
      } | null;
      return (
        value?.start_date === dateAfter(day, -7) && value.occurrence_count === 2
      );
    });
  await Promise.all([checkpoint(), openHome(page, day)]);
  const move = 'Sposta solo Conversazione del ' + day + ' alle 11:30';
  const yes = chat.getByRole('button', { name: 'Confermo', exact: true });
  await send(move, 'Anteprima');
  await chat.getByRole('button', { name: 'No', exact: true }).click();
  await expect(chat.locator('.answer').last()).toContainText(
    'Proposta scartata',
  );
  await expect(yes).toHaveCount(0);
  await send(
    move.replace('11:30', '09:00') + '. Avvisami quando hai fatto.',
    'Anteprima',
  );
  await expect(chat.locator('.answer').last()).not.toContainText('Notifiche');
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route(
    '**/api/v1/chat/send',
    async (route) => {
      await gate;
      await route.continue();
    },
    { times: 1 },
  );
  const refreshed = checkpoint();
  await yes.click();
  try {
    await expect(chat.getByLabel('Scrivi a DANTE')).toBeDisabled();
    await expect(yes).toBeDisabled();
  } finally {
    release();
  }
  await expect(chat.locator('.answer').last()).toContainText('Fatto');
  await expect(chat.getByLabel('Scrivi a DANTE')).toBeEnabled();
  await expect(bell).toHaveText('');
  await refreshed;
  await send(move + ', mandami una notifica', 'Notifiche');
  await yes.click();
  await expect(chat.locator('.answer').last()).toContainText('Fatto');
  await expect(yes).toHaveCount(0);
  await expect(bell).toHaveText('1');
  await bell.click();
  const moved = center.getByRole('button', { name: /Spostamento confermato/ });
  await expect(moved).toContainText('Da leggere');
  await control('Chiudi').click();
  await expect(bell).toHaveText('1');
  await bell.click();
  await moved.click();
  await expect(center).toContainText('11:30');
  await expect(center).not.toContainText('Conversazione');
  await expect(moved).not.toContainText('Da leggere');
  await control('Chiudi').click();
  await expect(bell).toHaveText('');
});

test('Personal memory shares one decision across chat and account settings', async ({
  page,
}, info) => {
  test.setTimeout(100000);
  page.setDefaultTimeout(15000);
  await page.setViewportSize({ width: 1440, height: 940 });
  const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
  if (index < 0) throw new Error('Unassigned browser account');
  const login = async (client: typeof page) => {
    await client.addInitScript(() =>
      localStorage.setItem('dante.locale', 'it'),
    );
    await client.goto('/');
    await client
      .getByLabel('Email', { exact: true })
      .fill(`synthetic.user+e2e-${629 + index}@example.com`);
    await client
      .getByLabel('Password', { exact: true })
      .fill('correct horse battery staple');
    await client.getByRole('button', { name: 'Accedi', exact: true }).click();
    await expect(client.locator('#dante-chat')).toBeVisible();
  };
  await login(page);
  const chat = page.locator('#dante-chat');
  await expect(chat).toBeVisible();
  const send = async (text: string, response: string) => {
    await chat.getByLabel('Scrivi a DANTE').fill(text);
    await chat.getByRole('button', { name: 'Invia', exact: true }).click();
    await expect(chat.locator('.answer').last()).toContainText(response, {
      timeout: 15000,
    });
  };

  await send(
    'Crea attività Inglese il 2090-03-07 alle 10 per 30 minuti',
    'Anteprima',
  );
  await send('Confermo', 'Timeline aggiornata');
  await send('Per Inglese preferisco 45 minuti la sera', '45 min · sera');
  await expect(chat.locator('.answer').last()).not.toContainText('Salvo');
  const panel = page.getByRole('dialog', { name: 'Impostazioni' });
  const button = (name: string) =>
    panel.getByRole('button', { name, exact: true });
  async function open() {
    await page.locator('.app-topbar-account').click();
    await page
      .getByRole('menuitem', { name: 'Modifica profilo', exact: true })
      .click();
    await panel.getByRole('button', { name: /Conoscenza personale/ }).click();
    await expect(panel.locator('.memory-list')).toBeVisible();
  }
  await open();
  const duration = panel
    .locator('.memory-field')
    .filter({ hasText: 'Durata in minuti' });
  const period = panel
    .locator('.memory-field')
    .filter({ hasText: 'Fascia oraria' });
  await expect(duration).toContainText('45 min');
  await duration.getByRole('button', { name: 'Modifica' }).click();
  await panel.getByLabel('Durata in minuti').fill('30');
  await button('Salva').click();
  await expect(duration).toContainText('30 min');
  await expect(period).toContainText('Sera');
  await button('Chiudi').click();
  await send('Preferenze per Inglese', '30 min');
  await send('Per Inglese preferisco 25 minuti', '25 min');
  await expect(chat.locator('.answer').last()).not.toContainText('Salvo');
  await chat.locator('.head .name').click();
  await chat.getByRole('button', { name: 'Elimina', exact: true }).click();
  await chat.getByRole('button', { name: 'Elimina definitivamente' }).click();
  await expect(chat.locator('.answer')).toHaveCount(0);
  await page.reload();
  await open();
  await expect(duration).toContainText('25 min');
  await expect(duration).toContainText('Chat di origine non disponibile');
  await expect(period).toContainText('Sera');
  await period
    .getByRole('button', { name: /Sospendi questa settimana/ })
    .click();
  await expect(period).toHaveCount(2);
  await period
    .filter({ hasText: 'Sospesa' })
    .getByRole('button', { name: 'Rimuovi' })
    .click();
  await button('Conferma eliminazione').click();
  await expect(period).toHaveCount(1);
  await button('Chiudi').click();
  await send('Sospendi la memoria', 'Memoria sospesa');
  await open();
  await expect(duration).toContainText('25 min');
  await expect(button('Modifica')).toHaveCount(0);
  await button('Memoria').click();
  await button('Riattiva memoria').click();
  await expect(button('Riattiva memoria')).toHaveCount(0);
  await button('Chiudi').click();
  await open();
  await period.getByRole('button', { name: 'Rimuovi' }).click();
  await button('Annulla').click();
  await expect(period).toContainText('Sera');
  await period.getByRole('button', { name: 'Rimuovi' }).click();
  await button('Conferma eliminazione').click();
  await expect(period).toHaveCount(0);
  await expect(duration).toContainText('25 min');
  await button('Dimentica attività').click();
  await button('Annulla').click();
  await button('Dimentica tutte le informazioni personali elencate').click();
  await expect(panel.getByText(/anche nelle altre pagine/)).toBeVisible();
  await button('Conferma eliminazione').click();
  await expect(panel.getByText('Nessuna preferenza salvata.')).toBeVisible();
  await button('Chiudi').click();
  await send('Cosa ricordi?', 'Non ho preferenze');
});

test.describe('Personal suggestions', () => {
  test.use({
    timezoneId: 'Europe/Rome',
    contextOptions: { reducedMotion: 'reduce' },
  });
  test('keep discoveries, proposals and requested alerts separate', async ({
    page,
  }, info) => {
    test.setTimeout(100000);
    page.setDefaultTimeout(15000);
    await page.setViewportSize({ width: 1440, height: 940 });
    const index = ['chromium', 'firefox', 'webkit'].indexOf(info.project.name);
    if (index < 0) throw new Error('Unassigned browser account');
    const login = async (client: typeof page) => {
      await client.addInitScript(() =>
        localStorage.setItem('dante.locale', 'it'),
      );
      await client.goto('/');
      await client
        .getByLabel('Email', { exact: true })
        .fill(`synthetic.user+e2e-${632 + index}@example.com`);
      await client
        .getByLabel('Password', { exact: true })
        .fill('correct horse battery staple');
      await client.getByRole('button', { name: 'Accedi', exact: true }).click();
      await expect(client.locator('#dante-chat')).toBeVisible();
    };
    await login(page);

    const panel = page.getByRole('dialog', { name: 'Impostazioni' });
    const ideas = page.locator('[data-home-orientation="for-you"]');
    const plans = page.locator('[data-home-orientation="highlight"]');
    const bell = page.getByRole('button', { name: 'Notifiche', exact: true });
    const settings = async () => {
      await page.locator('.app-topbar-account').click();
      await page
        .getByRole('menuitem', { name: 'Impostazioni', exact: true })
        .click();
      await panel
        .getByRole('button', { name: 'Suggerimenti', exact: true })
        .click();
    };
    const close = () =>
      panel.getByRole('button', { name: 'Chiudi', exact: true }).click();
    await expect(ideas).toContainText('Nessuna novità');
    await expect(plans).toContainText('Nessuna proposta');
    await settings();
    const discover = panel
      .getByRole('group', { name: 'Eventi e curiosità' })
      .getByLabel('Cerca opportunità nelle fonti consentite');
    const visit = panel
      .getByRole('group', { name: 'Corsi' })
      .getByLabel('Quando apro la Home');
    await discover.click();
    await expect(discover).toBeChecked();
    await visit.click();
    await expect(visit).toBeChecked();
    const seconds = panel.getByLabel('Intervallo in secondi');
    await expect(seconds).toHaveValue('10');
    await seconds.fill('2');
    await panel.getByRole('button', { name: 'Salva', exact: true }).click();
    await close();
    await expect(plans).toContainText('Puoi finire il corso');
    await expect(ideas).toContainText('Concerto in piazza');
    const next = ideas.getByRole('button', { name: 'Suggerimento successivo' });
    await next.focus();
    await next.press('Enter');
    await expect(ideas).toContainText('Mostra di fotografia');
    await ideas
      .getByRole('button', { name: 'Suggerimento precedente' })
      .click();
    await expect(ideas).toContainText('Concerto in piazza');
    await ideas.getByRole('button', { name: /Concerto/ }).click();
    const concert = page.getByRole('dialog', { name: 'Concerto in piazza' });
    await concert.getByRole('button', { name: 'Scarta' }).click();
    await expect(concert).toBeHidden();
    await expect(ideas).toContainText('Mostra di fotografia');
    await expect(next).toHaveCount(0);
    await plans.getByRole('button', { name: /Puoi finire/ }).click();
    const course = page.getByRole('dialog', { name: /Puoi finire/ });
    await expect(course).toContainText('60 minuti');
    await course.getByRole('button', { name: 'Più tardi' }).click();
    await course.getByLabel(/Rimanda fino/).fill('2000-01-01T10:00');
    await course.getByRole('button', { name: 'Salva' }).click();
    await expect(course.getByRole('alert')).toBeVisible();
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(course).toBeInViewport({ ratio: 0.99 });
    const later = await page.evaluate(() => {
      const now = new Date(Date.now() + 30 * 60000);
      return new Date(now.getTime() - now.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 16);
    });
    await course.getByLabel(/Rimanda fino/).fill(later);
    await course.getByRole('button', { name: 'Salva' }).click();
    await expect(course).toBeHidden();
    await page.setViewportSize({ width: 1440, height: 940 });
    await expect(plans).toContainText('Nessuna proposta');
    await ideas.getByRole('button', { name: /Mostra di fotografia/ }).click();
    await page
      .getByRole('button', { name: 'Non suggerire questo tema' })
      .click();
    await expect(ideas).toContainText('Nessuna novità');
    await settings();
    await expect(seconds).toHaveValue('2');
    await expect(discover).not.toBeChecked();
    await discover.click();
    await expect(discover).toBeChecked();
    await close();
    await page.reload();
    await expect(ideas).toContainText('Mostra di fotografia');
    await expect(ideas).not.toContainText('Concerto');
    await expect(plans).toContainText('Nessuna proposta');
    await expect(bell).toHaveText('');
    await bell.click();
    await expect(
      page.getByRole('dialog', { name: 'Notifiche' }),
    ).not.toContainText('Mostra di fotografia');
  });
});

test.describe('Cross-tab chat continuity', () => {
  test.use({
    timezoneId: 'Europe/Rome',
    viewport: { width: 1680, height: 1050 },
  });

  async function signIn(page: Page, info: TestInfo, base: number) {
    const browser = ['chromium', 'firefox', 'webkit'].indexOf(
      info.project.name,
    );
    if (browser < 0) throw new Error('Unassigned browser account');
    const slot = base + browser;
    await page
      .context()
      .addInitScript(() => localStorage.setItem('dante.locale', 'it'));
    await page.goto('/');
    await page
      .getByLabel('Email', { exact: true })
      .fill('synthetic.user+e2e-' + slot + '@example.com');
    await page
      .getByLabel('Password', { exact: true })
      .fill('correct horse battery staple');
    await page.getByRole('button', { name: 'Accedi', exact: true }).click();
    await expect(
      page.locator('#dante-chat').getByLabel('Scrivi a DANTE'),
    ).toBeVisible();
    const root = fileURLToPath(new URL('../../../..', import.meta.url));
    return () =>
      JSON.parse(
        execFileSync(
          resolve(
            root,
            'apps/backend/.venv',
            process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
          ),
          ['tooling/access-auth-e2e-control.py', 'chat-evidence', String(slot)],
          { cwd: root, encoding: 'utf8', timeout: 15000 },
        ),
      ) as Record<string, number>;
  }

  const chat = (page: Page) => page.locator('#dante-chat');
  const button = (page: Page, name: string) =>
    chat(page).getByRole('button', { name, exact: true });
  const editor = (page: Page) => chat(page).getByLabel('Scrivi a DANTE');
  const endpoint = (name: string) => '/api/v1/chat/' + name;

  async function send(page: Page, question: string) {
    await editor(page).fill(question);
    const sent = page.waitForResponse((r) =>
      r.url().endsWith(endpoint('send')),
    );
    await button(page, 'Invia').click();
    const response = await sent;
    expect(response.status()).toBe(200);
    await expect(chat(page).locator('article .me').last()).toHaveText(question);
    await expect(chat(page).locator('article .answer').last()).toBeVisible();
    return ((await response.json()) as { turn: string }).turn;
  }

  async function openPeer(page: Page, latest: string) {
    const peer = await page.context().newPage();
    await peer.goto('/');
    await button(peer, 'Cronologia chat').click();
    await chat(peer).locator('.items .it').first().click();
    await expect(chat(peer).locator('article .me').last()).toHaveText(latest);
    return peer;
  }

  async function removeChat(peer: Page) {
    await chat(peer).locator('.head .name').click();
    await button(peer, 'Elimina').click();
    const removed = peer.waitForResponse(
      (r) =>
        r.url().endsWith(endpoint('change')) &&
        (r.request().postDataJSON() as { action: string }).action === 'delete',
    );
    await button(peer, 'Elimina definitivamente').click();
    expect((await removed).status()).toBe(200);
    await expect(chat(peer).locator('article')).toHaveCount(0);
  }

  test('withdrawal during quotation recheck prevents publication on a reopened branch', async ({
    page,
  }, info) => {
    const evidence = await signIn(page, info, 635);
    const first = 'Cosa ho il 2027-03-07?';
    const other = 'Cosa ho il 2027-04-16?';
    const root = await send(page, first);
    await button(page, 'Modifica domanda').first().click();
    const next = await send(page, other);
    expect(next).not.toBe(root);
    const peer = await openPeer(page, other);
    let writes = 0;
    page.on('request', (req) => {
      if (req.url().endsWith(endpoint('send'))) writes++;
    });
    const before = evidence();
    expect(before).toEqual({
      chats: 1,
      turns: 2,
      deleted: 0,
      content: 2,
      charge: 0,
      attempts: 0,
    });
    const reading = page.waitForResponse(
      (r) =>
        r.url().endsWith(endpoint('window')) &&
        (r.request().postDataJSON() as { branch?: string }).branch === root,
    );
    await button(page, 'Versione precedente').click();
    const branch = (await (await reading).json()) as {
      turns: { id: string }[];
    };
    expect(branch.turns.map((t) => t.id)).toEqual([root]);
    await expect(chat(page).locator('article .me')).toHaveText([first]);
    await expect(chat(page).locator('article .answer')).toContainText(
      '07/03/2027',
    );
    await button(page, 'Cita risposta').click();
    await expect(chat(page).locator('.quoted')).toBeVisible();
    expect(evidence()).toEqual(before);
    const windows = '**' + endpoint('window');
    let release!: () => void;
    const gate = new Promise<void>((resolveGate) => {
      release = resolveGate;
    });
    let checking = false;
    let status = 0;
    await page.route(windows, async (route) => {
      if (
        (route.request().postDataJSON() as { branch?: string }).branch !== root
      )
        return route.continue();
      checking = true;
      await gate;
      const response = await route.fetch();
      status = response.status();
      // A cross-tab withdrawal can already have cancelled the original fetch.
      await route.fulfill({ response }).catch(() => undefined);
    });
    try {
      await editor(page).fill('Spiega il passaggio citato');
      await button(page, 'Invia').click();
      await expect.poll(() => checking).toBe(true);
      await removeChat(peer);
      release();
      await expect.poll(() => status).toBe(404);
      await expect(chat(page).locator('.quoted, article')).toHaveCount(0);
      await page.reload();
      await expect(button(page, 'Cronologia chat')).toBeVisible();
      await expect(chat(page).locator('article')).toHaveCount(0);
      expect(writes).toBe(0);
      expect(evidence()).toEqual({ ...before, deleted: 2, content: 0 });
    } finally {
      release();
      await page.unroute(windows);
      await peer.close();
    }
  });

  test('lost receipt beyond the window preserves one turn and rejects a different zone', async ({
    page,
  }, info) => {
    test.setTimeout(120000);
    const evidence = await signIn(page, info, 638);
    await chooseViewZone(page, 'America/New_York');
    const question = 'Cosa ho il 2027-03-07?';
    let release!: () => void;
    const gate = new Promise<void>((resolveGate) => {
      release = resolveGate;
    });
    type Envelope = {
      id: string;
      request: string;
      view_zone_id: string | null;
    };
    type Reply = {
      turn?: string;
      code?: string;
      head?: string;
      item?: { revision: number };
      turns?: { id: string }[];
    };
    let held:
      | {
          payload: Envelope;
          headers: Record<string, string>;
          turn: string;
        }
      | undefined;
    let writes = 0;
    const sends = '**' + endpoint('send');
    await page.route(sends, async (route) => {
      writes++;
      const response = await route.fetch();
      expect(response.status()).toBe(200);
      const headers = Object.fromEntries(
        Object.entries(route.request().headers()).filter(
          ([k]) => k.startsWith('x-') || k === 'content-type',
        ),
      );
      held = {
        payload: route.request().postDataJSON() as Envelope,
        headers,
        turn: ((await response.json()) as { turn: string }).turn,
      };
      await gate;
      await route.abort().catch(() => undefined);
    });
    try {
      await editor(page).fill(question);
      await button(page, 'Invia').click();
      await expect.poll(() => !!held).toBe(true);
      if (!held) throw new Error('Receipt not observed');
      const { payload, headers, turn } = held;
      expect(payload.view_zone_id).toBe('America/New_York');
      const peer = await openPeer(page, question);
      const post = (path: string, body: Record<string, unknown>) =>
        peer.evaluate(
          async (args) => {
            const reply = await fetch(args.url, {
              method: 'POST',
              headers: args.headers,
              body: JSON.stringify(args.body),
            });
            return {
              status: reply.status,
              body: (await reply.json()) as Reply,
            };
          },
          { url: endpoint(path), headers, body },
        );
      const query = { id: payload.id, request: payload.request };
      const committed = await post('outcome', query);
      expect(committed.status).toBe(200);
      expect(committed.body.turn).toBe(turn);
      for (let n = 1; n <= 20; n++)
        await send(
          peer,
          'Cosa ho il 2027-05-' + String(n).padStart(2, '0') + '?',
        );
      const current = await post('window', { id: payload.id });
      expect(current.status).toBe(200);
      expect(current.body.turns).toHaveLength(20);
      expect(current.body.turns?.map((t) => t.id)).not.toContain(turn);
      const read = page.waitForResponse((r) =>
        r.url().endsWith(endpoint('outcome')),
      );
      release();
      const recovered = await read;
      expect(recovered.request().postDataJSON()).toEqual({
        ...query,
        include_current: true,
      });
      expect(((await recovered.json()) as Reply).turn).toBe(turn);
      await expect(chat(page).locator('.hit .me')).toHaveText(question);
      expect(writes).toBe(1);
      const replay = await post('send', payload);
      expect(replay.status).toBe(200);
      expect(replay.body.turn).toBe(turn);
      await chooseViewZone(peer, 'Asia/Tokyo');
      const conflict = await post('send', {
        ...payload,
        view_zone_id: 'Asia/Tokyo',
      });
      expect(conflict.status).toBe(409);
      expect(conflict.body.code).toBe('chat.conflict');
      expect(await post('outcome', query)).toEqual(committed);
      const after = await post('window', { id: payload.id });
      expect(after.status).toBe(200);
      expect(current.body.head).toBeTruthy();
      expect(current.body.item?.revision).toEqual(expect.any(Number));
      expect(after.body.head).toBe(current.body.head);
      expect(after.body.item?.revision).toBe(current.body.item?.revision);
      const before = evidence();
      expect(before).toEqual({
        chats: 1,
        turns: 21,
        deleted: 0,
        content: 21,
        charge: 0,
        attempts: 0,
      });
      await removeChat(peer);
      for (const path of ['send', 'window', 'outcome']) {
        const response = await post(
          path,
          path === 'send'
            ? payload
            : path === 'window'
              ? { id: payload.id }
              : query,
        );
        expect(response.status).toBe(404);
        expect(JSON.stringify(response.body)).not.toContain(question);
        expect(JSON.stringify(response.body)).not.toContain(turn);
      }
      expect(evidence()).toEqual({ ...before, deleted: 21, content: 0 });
      await peer.close();
    } finally {
      release();
      await page.unroute(sends);
    }
  });
});
