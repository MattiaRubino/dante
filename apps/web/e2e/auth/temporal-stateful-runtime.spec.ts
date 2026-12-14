/**
 * Two independent real-stack regressions for the non-trivial facts that an
 * ordinary CRUD suite cannot verify: confirmed Objective results, and active
 * Session/Edit protection. Neither test is xfailed or skipped for known bugs.
 */
import { Temporal } from '@dante/time';
import { expect, test, type Locator, type Page } from '@playwright/test';

import {
  dateAfter,
  openHome,
  scenarioDate,
  serverRead,
  uniqueTitle,
} from './temporal-user-journey-support';
import { ACTIVITY_CASES, EVENT_CASES } from './temporal-stateful-case-matrix';
import {
  authorPersona,
  signedInPersona,
} from './temporal-stateful-journey-support';

function cardOn(page: Page, date: string, title: string): Locator {
  return page
    .locator('[data-timeline-event][data-planned-date="' + date + '"]')
    .filter({ hasText: title });
}

// Fail a missing or disabled UI action promptly with the exact locator.
// The 300-second journey deadline still covers legitimate multi-step work.
test.use({ actionTimeout: 15_000, navigationTimeout: 15_000 });

test.describe('Temporal v2 — recorded facts survive Edit', () => {
  test.describe.configure({ timeout: 300_000 });

  test('V2-RT-01 Event: confirmed Objective remains a registered result in Edit', async ({
    browser,
  }, info) => {
    const user = await signedInPersona(browser, info, 100);
    const { page } = user;
    const day = scenarioDate(-2);
    const title = uniqueTitle('v2 obiettivo confermato');
    try {
      await openHome(page, day);
      const authored = await authorPersona(page, EVENT_CASES[0]!, title, day);
      const goal = authored.truth.objectives[0]!;
      expect(goal.kind).toBe('boolean');
      const before = (await serverRead(
        page,
        '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
      )) as Record<string, unknown>[];
      expect(before).toHaveLength(1);
      expect(before[0]!.observation_ref).toBeNull();
      await openHome(page, day);

      // The actual user confirmation is through the Inspector opened from Obiettivi.
      await page.getByRole('tab', { name: 'Obiettivi' }).click();
      const pending = page
        .locator('.home-resolution-card')
        .filter({ hasText: title });
      await expect(pending).toHaveCount(1);
      await pending
        .getByRole('button', { name: 'Apri obiettivi di ' + title })
        .click();
      const control = page
        .locator('.timeline-event-modal [data-objective-ref]')
        .filter({ hasText: goal.label });
      await expect(control).toBeVisible();
      await control
        .getByRole('combobox', {
          name: 'Valore per ' + goal.label,
        })
        .selectOption('true');
      const accepted = page.waitForResponse(
        (response) =>
          response.request().method() === 'POST' &&
          response.url().endsWith('/confirm-input'),
      );
      await control
        .getByRole('button', {
          name: 'Conferma obiettivo ' + goal.label,
        })
        .click();
      expect((await accepted).status()).toBe(200);

      const after = (await serverRead(
        page,
        '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
      )) as Record<string, unknown>[];
      expect(after).toHaveLength(1);
      expect(after[0]!.objective_ref).toBe(before[0]!.objective_ref);
      expect(after[0]!.observation_ref).toEqual(expect.any(String));
      expect(after[0]!.observed_boolean).toBe(true);
      await expect(pending).toHaveCount(0);

      await openHome(page, day);
      const card = cardOn(page, day, title);
      await card.getByRole('button', { name: title, exact: true }).click();
      const inspector = page.locator('.timeline-event-modal[role="dialog"]');
      await inspector.getByRole('button', { name: 'Modifica' }).click();
      const recorded = inspector.getByRole('group', {
        name: 'Obiettivo registrato ' + goal.label,
      });
      await expect(recorded).toBeVisible();
      await expect(recorded.getByText('Risultato: Sì')).toBeVisible();
      await expect(
        recorded.getByRole('button', {
          name: 'Correggi risultato',
        }),
      ).toBeVisible();
      // The confirmed Objective is not a disabled editable form.
      // It is an independent read-only row with an explicit deletion path.
      await expect(
        recorded.getByRole('textbox', {
          name: 'Nome obiettivo',
        }),
      ).toHaveCount(0);
      // Independent unsaved draft: reproduces the real visual-test report.
      // Confirming removal stays local, including when another draft is incomplete.
      await inspector
        .getByRole('button', {
          name: '+ Obiettivo',
        })
        .click();
      await expect(
        inspector.getByRole('textbox', {
          name: 'Nome obiettivo',
        }),
      ).toHaveValue('');
      await recorded
        .getByRole('button', {
          name: 'Elimina registrazione',
        })
        .click();
      const confirmation = page.getByRole('alertdialog', {
        name: 'Eliminare la registrazione?',
      });
      await expect(confirmation).toBeVisible();
      await confirmation.getByRole('button', { name: 'Annulla' }).click();
      await expect(confirmation).toHaveCount(0);
      const stillRecorded = (await serverRead(
        page,
        '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
      )) as Record<string, unknown>[];
      expect(stillRecorded[0]!.observation_ref).toBe(after[0]!.observation_ref);
      await recorded
        .getByRole('button', {
          name: 'Elimina registrazione',
        })
        .click();
      const stage = confirmation.getByRole('button', { name: 'Sì, elimina' });
      await stage.click();
      await expect(recorded.getByText('Eliminazione da salvare')).toBeVisible();
      await expect(
        inspector.getByRole('textbox', { name: 'Nome obiettivo' }),
      ).toHaveValue('');
      const readResults = async () =>
        (await serverRead(
          page,
          '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
        )) as Record<string, unknown>[];
      expect((await readResults())[0]!.observation_ref).toBe(
        after[0]!.observation_ref,
      );
      await inspector
        .locator('.timeline-event-profile-editor__actions')
        .getByRole('button', { name: 'Annulla' })
        .click();
      await page.getByRole('button', { name: 'Scarta modifiche' }).click();
      await expect(recorded).toHaveCount(0);
      expect((await readResults())[0]!.observation_ref).toBe(
        after[0]!.observation_ref,
      );
      await inspector.getByRole('button', { name: 'Modifica' }).click();
      await expect(recorded.getByText('Risultato: Sì')).toBeVisible();
      await recorded
        .getByRole('button', { name: 'Elimina registrazione' })
        .click();
      await stage.click();
      await expect(recorded.getByText('Eliminazione da salvare')).toBeVisible();
      const saved = page.waitForResponse(
        (response) =>
          response.request().method() === 'PUT' &&
          response
            .url()
            .endsWith('/events/' + authored.item.sourceRef + '/atomic-edit'),
      );
      await inspector.getByRole('button', { name: 'Salva modifiche' }).click();
      expect((await saved).status()).toBe(200);
      const restored = (await serverRead(
        page,
        '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
      )) as Record<string, unknown>[];
      expect(restored).toHaveLength(1);
      expect(restored[0]!.objective_ref).toBe(before[0]!.objective_ref);
      expect(restored[0]!.observation_ref).toBeNull();
      expect(restored[0]!.evaluation_state_ref).toBeNull();
      await openHome(page, day);
      const persisted = (await serverRead(
        page,
        '/api/v1/temporal/events/' + authored.item.sourceRef + '/objectives',
      )) as Record<string, unknown>[];
      expect(persisted[0]!.observation_ref).toBeNull();
      await page.getByRole('tab', { name: 'Obiettivi', exact: true }).click();
      await expect(pending).toHaveCount(1);
      await expect(pending).toContainText(goal.label);
      await expect(pending).toContainText('1 obiettivo');
    } finally {
      await user.close();
    }
  });

  test('V2-RT-02 Activity: live Session blocks replan and persists pause/end', async ({
    browser,
  }, info) => {
    const user = await signedInPersona(browser, info, 101);
    const { page } = user;
    // Run during a genuinely current, in-progress Activity. A future
    // planned Activity cannot be started by Play merely to satisfy a test.
    const start = Temporal.Now.zonedDateTimeISO('Europe/Rome').subtract({
      minutes: 15,
    });
    const day = start.toPlainDate().toString();
    const clock = start.toPlainTime().toString({ smallestUnit: 'minute' });
    const title = uniqueTitle('v2 sessione in esecuzione');
    try {
      await openHome(page, day);
      const authored = await authorPersona(
        page,
        ACTIVITY_CASES[0]!,
        title,
        day,
        undefined,
        true,
        clock,
      );
      await openHome(page, day);
      // This live test runs at wall clock NOW. Near midnight the second
      // interval starts on the following local date, so counting only
      // [data-planned-date=day] discards one legitimate Schedule card.
      // The visible Home window contains both days; check both physical
      // placements, regardless of the current hour.
      const cards = page
        .locator('[data-timeline-event]')
        .filter({ hasText: title });
      await expect(cards).toHaveCount(ACTIVITY_CASES[0]!.intervalCount);
      const scheduleRefs = await cards.evaluateAll((elements) =>
        elements.map((element) => element.getAttribute('data-timeline-event')),
      );
      expect(scheduleRefs.every((ref) => typeof ref === 'string')).toBe(true);
      expect(
        new Set(scheduleRefs).size,
        'two distinct physical Schedule cards',
      ).toBe(ACTIVITY_CASES[0]!.intervalCount);
      const window = (await serverRead(
        page,
        '/api/v1/temporal/timeline/window?start_date=' +
          day +
          '&end_date_exclusive=' +
          dateAfter(day, 2),
      )) as Record<string, unknown>;
      const physical = (window.items as Record<string, unknown>[]).filter(
        (row) =>
          row.kind === 'scheduled_activity' &&
          row.activity_ref === authored.item.sourceRef &&
          row.title === title,
      );
      expect(
        physical,
        'both cards refer to the same Activity source',
      ).toHaveLength(ACTIVITY_CASES[0]!.intervalCount);
      expect(
        new Set(physical.map((row) => String(row.schedule_ref))).size,
        'canonical Session Activity has distinct interval Schedules',
      ).toBe(ACTIVITY_CASES[0]!.intervalCount);
      expect(
        new Set(scheduleRefs),
        'both physical Timeline cards match their canonical Schedule identities',
      ).toEqual(new Set(physical.map((row) => String(row.schedule_ref))));
      const placementDates = physical.map((row) =>
        String(row.display_starts_local_at ?? row.starts_local_at).slice(0, 10),
      );
      expect(
        placementDates.every(
          (date) => date === day || date === dateAfter(day, 1),
        ),
        'both live Activity intervals are within the current or following day',
      ).toBe(true);
      const card = cardOn(page, day, title).first();
      await expect(card).toBeVisible();
      const controls = card.locator(
        '[data-timeline-session-subject="' + authored.item.sourceRef + '"]',
      );
      await expect(
        controls.getByRole('button', { name: 'Avvia' }),
      ).toBeEnabled();
      await controls.getByRole('button', { name: 'Avvia' }).click();
      await expect(
        controls.getByRole('button', { name: 'Termina' }),
      ).toBeEnabled();

      const list = async (): Promise<Record<string, unknown>[]> =>
        (await serverRead(
          page,
          '/api/v1/temporal/activities/' +
            authored.item.sourceRef +
            '/sessions',
        )) as Record<string, unknown>[];
      const started = await list();
      const open = started.filter((session) => session.open === true);
      expect(open).toHaveLength(1);
      const sessionRef = open[0]!.session_ref;
      expect(sessionRef).toEqual(expect.any(String));
      expect(open[0]!.ended_at).toBeNull();

      await card.getByRole('button', { name: title, exact: true }).click();
      const inspector = page.locator('.timeline-event-modal[role="dialog"]');
      await inspector.getByRole('button', { name: 'Modifica' }).click();
      await expect(
        inspector.getByText(
          /Orari e intervalli restano bloccati finché esistono registrazioni/,
        ),
      ).toBeVisible();
      await expect(
        inspector.getByRole('button', { name: 'Aggiungi intervallo' }),
      ).toBeDisabled();
      await expect(
        inspector.getByRole('button', { name: /^Fuso orario:/ }),
        'an open main Session must also lock Schedule timezone edits',
      ).toBeDisabled();
      await inspector.getByRole('button', { name: 'Annulla' }).click();
      await inspector.getByRole('button', { name: 'Chiudi Inspector' }).click();

      // View-only timezone switching must remain usable during active work.
      // It must not interrupt this real Session, rewrite its canonical start,
      // or create a duplicate record. Switch back before continuing Play/Pause.
      const chooseViewZone = async (zone: string) => {
        const trigger = page.getByRole('button', {
          name: /^Fuso orario della Timeline:/,
        });
        await trigger.click();
        const panel = page.getByRole('dialog', {
          name: 'Fuso orario della Timeline',
        });
        await panel
          .getByRole('searchbox', { name: 'Cerca fuso o GMT' })
          .fill(zone);
        await panel
          .getByRole('option')
          .filter({ hasText: zone.replaceAll('_', ' ') })
          .click();
        await expect(trigger).toHaveAttribute('aria-label', new RegExp(zone));
      };
      await chooseViewZone('America/New_York');
      const afterProjection = await list();
      expect(
        afterProjection.filter((row) => row.session_ref === sessionRef),
      ).toHaveLength(1);
      expect(
        afterProjection.find((row) => row.session_ref === sessionRef)?.open,
      ).toBe(true);
      expect(
        afterProjection.find((row) => row.session_ref === sessionRef)
          ?.started_at,
      ).toEqual(open[0]!.started_at);
      await chooseViewZone('Europe/Rome');
      await openHome(page, day);
      const resumedCard = cardOn(page, day, title).first();
      const resumedControls = resumedCard.locator(
        '[data-timeline-session-subject="' + authored.item.sourceRef + '"]',
      );
      await expect(
        resumedControls.getByRole('button', { name: 'Pausa' }),
      ).toBeEnabled();

      await resumedControls.getByRole('button', { name: 'Pausa' }).click();
      await expect
        .poll(async () => {
          const rows = await list();
          return rows.find((session) => session.session_ref === sessionRef)
            ?.paused;
        })
        .toBe(true);
      await resumedControls.getByRole('button', { name: 'Riprendi' }).click();
      await expect
        .poll(async () => {
          const rows = await list();
          return rows.find((session) => session.session_ref === sessionRef)
            ?.paused;
        })
        .toBe(false);
      // The click only dispatches an asynchronous POST. Reading immediately
      // may overtake its commit; assert HTTP acceptance, then canonical truth.
      const ending = page.waitForResponse(
        (response) =>
          response.request().method() === 'POST' &&
          response
            .url()
            .endsWith(
              '/api/v1/temporal/sessions/' + String(sessionRef) + '/end',
            ),
      );
      await resumedControls.getByRole('button', { name: 'Termina' }).click();
      const endedResponse = await ending;
      expect(
        endedResponse.ok(),
        'Session end must be accepted by the API',
      ).toBe(true);
      await expect
        .poll(
          async () => {
            const rows = await list();
            const current = rows.find(
              (session) => session.session_ref === sessionRef,
            );
            return {
              open: current?.open,
              hasEnd: typeof current?.ended_at === 'string',
            };
          },
          { message: 'Session end must be persisted before the next read' },
        )
        .toEqual({
          open: false,
          hasEnd: true,
        });
      const finished = await list();
      const recorded = finished.find(
        (session) => session.session_ref === sessionRef,
      );
      expect(recorded?.open).toBe(false);
      expect(recorded?.ended_at).toEqual(expect.any(String));
      expect(recorded?.session_ref).toBe(sessionRef);

      await openHome(page, day);
      const persisted = await list();
      expect(
        persisted.filter((session) => session.session_ref === sessionRef),
      ).toHaveLength(1);
      const completedCard = cardOn(page, day, title).first();
      await completedCard
        .getByRole('button', { name: title, exact: true })
        .click();
      const completedInspector = page.locator(
        '.timeline-event-modal[role="dialog"]',
      );
      await completedInspector
        .getByRole('button', { name: 'Modifica' })
        .click();
      await expect(
        completedInspector.getByRole('button', {
          name: /^Fuso orario:/,
        }),
        'completed main Session recording still locks Schedule timezone',
      ).toBeDisabled();
      await expect(
        completedInspector.getByRole('button', {
          name: 'Aggiungi intervallo',
        }),
      ).toBeDisabled();
      await completedInspector.getByRole('button', { name: 'Annulla' }).click();
    } finally {
      await user.close();
    }
  });
});
