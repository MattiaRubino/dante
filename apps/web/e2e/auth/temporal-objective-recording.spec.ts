import { Temporal } from '@dante/time';
import { expect, type Page } from '@playwright/test';
import {
  activity,
  answer,
  button,
  card,
  confirm,
  correct,
  eventItem,
  inspect,
  inspector,
  objectiveTest as test,
  linked,
  manual,
  metricStatus,
  objectives,
  outstanding,
  panel,
  pending,
  recorded,
  removeResult,
  requestFor,
  result,
  results,
  row,
  type Goal,
  type Owner,
} from './temporal-objective-support';
import {
  activityEdit,
  clickLive,
  closeInspector,
  currentPlan,
  declarations,
  definitions,
  discardRecording,
  expectGone,
  expectQueue,
  expectScrollable,
  fillRecording,
  hardDelete,
  mainOf,
  markQuick,
  materializedItem,
  namedOf,
  openRecording,
  recordings,
  reviewCard,
  runtimeRows,
  saveActivityEdit,
  saveRecording,
  setRecordingClock,
  stageRemoval,
} from './temporal-session-recording-support';
import { seedExistingArea } from './temporal-stateful-journey-support';
import {
  dateAfter,
  openHome,
  scenarioDate,
  serverRead,
  submitCreate,
  uniqueTitle,
} from './temporal-user-journey-support';

test.describe.configure({ timeout: 300_000 });
test.use({ actionTimeout: 15_000, navigationTimeout: 15_000 });

const labels = manual.map((g) => g.label);
const count = (page: Page) => panel(page).locator('.home-resolution-count');
async function numberIs(
  page: Page,
  item: Owner,
  label: string,
  expected: number,
) {
  const value = (await result(page, item, label)).observed_numeric;
  expect(value).not.toBeNull();
  expect(Number(value)).toBe(expected);
}
async function stageDelete(page: Page, label: string) {
  const group = recorded(page, label);
  await button(group, 'Elimina registrazione').click();
  const popup = page.getByRole('alertdialog', {
    name: 'Eliminare la registrazione?',
  });
  await button(popup, 'Sì, elimina').click();
  await expect(group.getByText('Eliminazione da salvare')).toBeVisible();
}
async function stagePages(page: Page, pages: number) {
  const group = recorded(page, 'Pagine');
  await button(group, 'Correggi risultato').click();
  await inspector(page)
    .getByRole('spinbutton', { name: 'Risultato corretto' })
    .fill(String(pages));
  await button(inspector(page), 'Applica rettifica').click();
  await expect(group.getByText('Rettifica da salvare')).toBeVisible();
}

test('V2-OBJ-01 Activity records five manual results independently from its planned Sessions and Life Area', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2),
    lifeArea = uniqueTitle('Lettura');
  const area = await seedExistingArea(page, lifeArea, '#A142F4');
  const item = await activity(page, day, manual, {
    names: ['Capitolo', 'Esercizi'],
    lifeArea,
  });
  const before = await results(page, item);
  expect(before.map((g) => g.label)).toEqual(labels);
  await outstanding(page, item, labels);
  await inspect(page, item, day);
  for (const [i, value] of [
    'true',
    '30',
    '90',
    'partial',
    '25:00:01',
  ].entries()) {
    await confirm(page, labels[i]!, value);
    await outstanding(page, item, labels.slice(i + 1));
  }
  await inspect(page, item, day);
  const after = await results(page, item);
  expect(after.map((g) => g.objective_ref)).toEqual(
    before.map((g) => g.objective_ref),
  );
  expect(new Set(after.map((g) => g.observation_ref)).size).toBe(5);
  for (const g of after) expect(g.observation_ref).toEqual(expect.any(String));
  expect(after[0]!.observed_boolean).toBe(true);
  expect(after[3]!.qualitative_code).toBe('partial');
  await numberIs(page, item, 'Studio', 90001);
  await numberIs(page, item, 'Pagine', 30);
  await numberIs(page, item, 'Frequenza', 90);
  await expect(row(page, 'Studio')).toContainText(
    'Valore confermato · 25:00:01',
  );
  expect(
    await serverRead(
      page,
      '/api/v1/temporal/activities/' + item.sourceRef + '/edit-snapshot',
    ),
  ).toMatchObject({ life_area_ref: area });
  const children = await definitions(page, item.sourceRef);
  expect(children.map((child) => child.display_name)).toEqual([
    'Capitolo',
    'Esercizi',
  ]);
  await expectQueue(
    page,
    item.sourceRef,
    children.map((child) => child.schedule_ref),
  );
});

test('V2-OBJ-02 Event saves a correction and a removal together without changing the agenda or area', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2),
    lifeArea = uniqueTitle('Corso');
  const area = await seedExistingArea(page, lifeArea, '#237BB1');
  const item = await eventItem(page, day, manual, { lifeArea });
  await inspect(page, item, day);
  await confirm(page, 'Completato', 'true');
  await confirm(page, 'Pagine', '42');
  await confirm(page, 'Qualità', 'satisfied');
  const before = await results(page, item);
  await button(inspector(page), 'Modifica').click();
  await stagePages(page, 28);
  await button(recorded(page, 'Pagine'), 'Ripristina').click();
  await expect(recorded(page, 'Pagine')).toContainText('Risultato: 42');
  await stagePages(page, 31);
  await stageDelete(page, 'Completato');
  expect(await results(page, item)).toEqual(before);
  const saved = page.waitForResponse(
    (r) =>
      r.request().method() === 'PUT' &&
      r.url().endsWith('/events/' + item.sourceRef + '/atomic-edit'),
  );
  await button(inspector(page), 'Salva modifiche').click();
  expect((await saved).status()).toBe(200);
  await inspect(page, item, day);
  await numberIs(page, item, 'Pagine', 31);
  await outstanding(page, item, ['Completato', 'Frequenza', 'Studio']);
  expect((await result(page, item, 'Completato')).observation_ref).toBeNull();
  expect((await result(page, item, 'Qualità')).observation_ref).toBe(
    before[3]!.observation_ref,
  );
  expect(
    await serverRead(page, '/api/v1/temporal/events/' + item.sourceRef),
  ).toMatchObject({
    agenda_parts: ['Introduzione', 'Discussione'],
    life_area_ref: area,
  });
  await confirm(page, 'Completato', 'false');
  expect((await result(page, item, 'Completato')).observed_boolean).toBe(false);
});

test('V2-OBJ-03 Blank, zero, negative outcome, range boundaries and duration seconds stay distinct through re-recording', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1),
    item = await activity(page, day, manual);
  await inspect(page, item, day);
  const pages = row(page, 'Pagine');
  await button(pages, 'Conferma obiettivo Pagine').click();
  await expect(pages).toHaveAttribute('data-objective-invalid', 'true');
  expect((await result(page, item, 'Pagine')).observation_ref).toBeNull();
  await confirm(page, 'Pagine', '0');
  await numberIs(page, item, 'Pagine', 0);
  await expect(pages.locator('em')).toHaveText('Non raggiunto');
  await confirm(page, 'Completato', 'false');
  await expect(row(page, 'Completato')).toContainText('Valore confermato · No');
  await confirm(page, 'Frequenza', '90');
  const bpm = row(page, 'Frequenza').locator('em');
  await expect(bpm).toHaveText('Raggiunto');
  await correct(page, 'Frequenza', '120');
  await expect(bpm).toHaveText('Raggiunto');
  await correct(page, 'Frequenza', '121');
  await expect(bpm).toHaveText('Non raggiunto');
  const prior = await result(page, item, 'Frequenza');
  await removeResult(page, 'Frequenza');
  await outstanding(page, item, ['Frequenza', 'Qualità', 'Studio']);
  await confirm(page, 'Frequenza', '105');
  const next = await result(page, item, 'Frequenza');
  expect(next.objective_ref).toBe(prior.objective_ref);
  expect(next.observation_ref).not.toBe(prior.observation_ref);
  const seconds = row(page, 'Studio').getByRole('textbox', {
    name: /secondi$/,
  });
  await seconds.fill('99');
  await expect(seconds).toHaveValue('');
  await confirm(page, 'Studio', '25:00:00');
  await expect(row(page, 'Studio').locator('em')).toHaveText('Non raggiunto');
  await correct(page, 'Studio', '25:00:01');
  await expect(row(page, 'Studio').locator('em')).toHaveText('Raggiunto');
  await confirm(page, 'Qualità', 'indeterminate');
  await outstanding(page, item, []);
});

test('V2-OBJ-04 Event draft survives reload and another confirmation, then disappears from Home only on explicit confirmation', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1),
    item = await eventItem(page, day, manual.slice(0, 2));
  await inspect(page, item, day);
  const pages = row(page, 'Pagine');
  const saved = (await requestFor(pages, 'input-draft', 'PUT')).wait();
  await answer(pages, '38');
  expect((await saved).ok()).toBe(true);
  await confirm(page, 'Completato', 'false');
  await openHome(page, day);
  await objectives(page);
  await expect(card(page, item.title)).toContainText('Bozza salvata');
  const drafts = await pending(page, item);
  expect(drafts).toEqual([
    expect.objectContaining({
      label: 'Pagine',
      draft_revision: expect.any(Number),
    }),
  ]);
  expect((await result(page, item, 'Pagine')).observation_ref).toBeNull();
  await card(page, item.title).click();
  await expect(pages.getByRole('spinbutton')).toHaveValue('38');
  await expect(inspector(page)).not.toContainText(
    'Bozza salvata · non confermata',
  );
  await confirm(page, 'Pagine');
  await numberIs(page, item, 'Pagine', 38);
  await outstanding(page, item, []);
  await closeInspector(page);
  await expect(card(page, item.title)).toHaveCount(0);
});

test('V2-OBJ-05 Future Activity unlocks at its real local start while still outside the completed-work list', async ({
  objectivePage: page,
}) => {
  // The server also enforces the start instant. Advance neither clock independently.
  const start = Temporal.Now.zonedDateTimeISO('Europe/Rome')
    .add({ minutes: 2 })
    .round({ smallestUnit: 'minute', roundingMode: 'floor' });
  const day = start.toPlainDate().toString();
  const item = await activity(page, day, manual.slice(0, 1), {
    clock: start.toPlainTime().toString({ smallestUnit: 'minute' }),
    main: true,
  });
  await inspect(page, item, day);
  const control = row(page, 'Completato');
  await expect(control).toContainText('Compilabile dall’inizio programmato.');
  await expect(control.getByRole('combobox')).toHaveCount(0);
  expect(
    Date.parse((await result(page, item, 'Completato')).input_opens_at!),
  ).toBe(start.epochMilliseconds);
  await outstanding(page, item, []);
  await expect(control.getByRole('combobox')).toBeVisible({
    timeout: 135_000,
  });
  expect(await recordings(page, item.sourceRef)).toEqual([]);
  await confirm(page, 'Completato', 'true');
  await outstanding(page, item, []);
  expect((await result(page, item, 'Completato')).observed_boolean).toBe(true);
});

test('V2-OBJ-06 Multi-interval Activity opens at the first start but Home uses only the last placement', async ({
  objectivePage: page,
}) => {
  const plan = currentPlan();
  const running = await activity(page, plan.date, manual.slice(0, 2), {
    clock: plan.clock,
    extraInterval: true,
  });
  await inspect(page, running, plan.date);
  await confirm(page, 'Pagine', '18');
  await outstanding(page, running, []);
  const day = scenarioDate(-4);
  const past = await activity(page, day, manual.slice(0, 2), {
    extraInterval: true,
  });
  const last = await materializedItem(page, past.title, dateAfter(day, 1));
  expect(last.sourceRef).toBe(past.sourceRef);
  expect(last.scheduleRef).not.toBe(past.scheduleRef);
  await outstanding(page, past, ['Completato', 'Pagine']);
  expect((await pending(page, past)).map((g) => g.schedule_ref)).toEqual([
    last.scheduleRef,
    last.scheduleRef,
  ]);
  await objectives(page);
  await expect(card(page, running.title)).toHaveCount(0);
  await expect(card(page, past.title)).toContainText(dateAfter(day, 1));
  await card(page, past.title).click();
  await confirm(page, 'Completato', 'true');
  await inspect(page, past, day);
  await expect(row(page, 'Completato')).toContainText('Valore confermato · Sì');
  await outstanding(page, past, ['Pagine']);
});

test('V2-OBJ-07 All-day Event and Activity use local midnight and never request future results', async ({
  objectivePage: page,
}) => {
  const yesterday = scenarioDate(-1),
    tomorrow = scenarioDate(1);
  const past = await activity(page, yesterday, manual.slice(0, 1), {
    allDay: true,
  });
  const event = await eventItem(page, yesterday, manual.slice(0, 1), {
    allDay: true,
  });
  const next = await eventItem(page, tomorrow, manual.slice(0, 1), {
    allDay: true,
  });
  for (const item of [past, event, next]) {
    const day = item === next ? tomorrow : yesterday;
    const opens = Temporal.PlainDate.from(day).toZonedDateTime('Europe/Rome');
    expect(
      Date.parse((await result(page, item, 'Completato')).input_opens_at!),
    ).toBe(opens.epochMilliseconds);
    await outstanding(page, item, item === next ? [] : ['Completato']);
  }
  await inspect(page, next, tomorrow);
  await expect(row(page, 'Completato')).toContainText(
    'Compilabile dall’inizio programmato.',
  );
  await closeInspector(page);
  await objectives(page);
  await expect(count(page)).toHaveText('2');
  await expect(card(page, next.title)).toHaveCount(0);
  for (const item of [past, event]) {
    await card(page, item.title).click();
    await confirm(page, 'Completato', 'true');
    await closeInspector(page);
    await expect(card(page, item.title)).toHaveCount(0);
  }
  await expect(count(page)).toHaveText('0');
});

test('V2-OBJ-08 Live main Session drives all six measures through play, pause, resume and stop', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1);
  const item = await activity(
    page,
    day,
    [
      linked('active', 0, '00:00:01'),
      linked('elapsed', 0, '00:00:01'),
      linked('paused', 0, '00:00:01'),
      linked('pauses', 0, '1', 'eq'),
      linked('continuous', 0, '01:00:00', 'lte'),
      linked('performed'),
    ],
    { main: true },
  );
  const owner = await inspect(page, item, day);
  const metrics = [
    'active',
    'elapsed',
    'paused',
    'pauses',
    'continuous',
    'performed',
  ] as const;
  for (const metric of metrics)
    await metricStatus(page, metric, 0, 'Non registrata');
  await outstanding(page, item, []);
  await clickLive(page, owner, item.sourceRef, item.title, 'Avvia');
  await metricStatus(page, 'active', 0, /00:00:[0-5][1-9] · In corso$/);
  await expectQueue(page, item.sourceRef, []);
  await clickLive(page, owner, item.sourceRef, item.title, 'Pausa');
  await metricStatus(page, 'performed', 0, 'In pausa');
  await metricStatus(page, 'paused', 0, /00:00:[0-5][1-9] · In pausa$/);
  await clickLive(page, owner, item.sourceRef, item.title, 'Riprendi');
  await metricStatus(page, 'performed', 0, 'In corso');
  await clickLive(page, owner, item.sourceRef, item.title, 'Termina');
  await inspect(page, item, day);
  for (const metric of metrics)
    await metricStatus(page, metric, 0, /Raggiunto$/);
  await metricStatus(page, 'pauses', 0, '1 · Raggiunto');
  const [fact] = await recordings(page, item.sourceRef);
  expect(fact!.pause_ranges).toHaveLength(1);
  // Reconstruct the four clocks from the accepted timestamps, independently of the UI formatter.
  const pause = fact!.pause_ranges[0]!;
  const elapsed = Date.parse(fact!.ended_at!) - Date.parse(fact!.started_at);
  const paused = Date.parse(pause.ended_at!) - Date.parse(pause.started_at);
  const longest = Math.max(
    Date.parse(pause.started_at) - Date.parse(fact!.started_at),
    Date.parse(fact!.ended_at!) - Date.parse(pause.ended_at!),
  );
  for (const [metric, ms] of [
    ['active', elapsed - paused],
    ['elapsed', elapsed],
    ['paused', paused],
    ['continuous', longest],
  ] as const) {
    await metricStatus(
      page,
      metric,
      0,
      new Date(ms).toISOString().slice(11, 19) + ' · Raggiunto',
    );
  }
  expect(fact!.pause_ranges[0]!.ended_at).toBeTruthy();
  expect(
    (await runtimeRows(page, item.sourceRef))[0]!.active_seconds,
  ).toBeGreaterThan(0);
  await outstanding(page, item, []);
  for (const goal of await results(page, item))
    expect(goal.observation_ref).toBeNull();
});

test('V2-OBJ-09 Independent Sessions resolve only their selected slot while an unrelated manual goal remains editable', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2);
  const item = await activity(
    page,
    day,
    [
      linked('active', 1),
      linked('active', 2, ['00:10:01', '00:30:00']),
      ...manual.slice(0, 1),
    ],
    { names: ['Teoria', 'Pratica'] },
  );
  const parts = await definitions(page, item.sourceRef);
  const theory = parts.find((p) => p.display_name === 'Teoria')!.schedule_ref;
  const practice = parts.find(
    (p) => p.display_name === 'Pratica',
  )!.schedule_ref;
  const editor = await openRecording(page, item, day);
  await fillRecording(namedOf(editor, 'Pratica'), day);
  await saveRecording(page, editor, item.sourceRef);
  expect(await recordings(page, item.sourceRef)).toEqual([
    expect.objectContaining({ planned_schedule_ref: practice }),
  ]);
  await expectQueue(page, item.sourceRef, [theory]);
  await inspect(page, item, day);
  await metricStatus(page, 'active', 1, 'Non registrata');
  await metricStatus(page, 'active', 2, '00:30:00 · Raggiunto');
  const form = await activityEdit(page, item, day);
  await expect(
    form
      .locator('[data-edit-planned-session="' + practice + '"]')
      .getByRole('button', { name: 'Rimuovi Sessione' }),
  ).toHaveCount(0);
  await openHome(page, day);
  await markQuick(
    page,
    await reviewCard(page, item.title),
    item.sourceRef,
    'Teoria',
  );
  await expectQueue(page, item.sourceRef, []);
  await inspect(page, item, day);
  await metricStatus(page, 'active', 1, 'Non svolta · Non raggiunto');
  await metricStatus(page, 'active', 2, '00:30:00 · Raggiunto');
  await outstanding(page, item, ['Completato']);
  await confirm(page, 'Completato', 'false');
  await outstanding(page, item, []);
});

test('V2-OBJ-10 Main non-performance cascades to children but leaves a manual result and an unanswered question untouched', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1);
  const item = await activity(
    page,
    day,
    [
      linked('performed'),
      linked('active', 1),
      linked('pauses', 2, '2', 'lte'),
      ...manual.slice(0, 2),
    ],
    { main: true, names: ['Bozza', 'Revisione'] },
  );
  await inspect(page, item, day);
  await confirm(page, 'Pagine', '35');
  const registered = await result(page, item, 'Pagine');
  await closeInspector(page);
  const review = await reviewCard(page, item.title);
  await expect(button(review, 'Non svolta: Bozza')).toBeDisabled();
  await expect(button(review, 'Registra: Revisione')).toBeDisabled();
  await markQuick(page, review, item.sourceRef, 'Sessione attività');
  await expectQueue(page, item.sourceRef, []);
  await inspect(page, item, day);
  for (const [metric, slot] of [
    ['performed', 0],
    ['active', 1],
    ['pauses', 2],
  ] as const)
    await metricStatus(page, metric, slot, 'Non svolta · Non raggiunto');
  expect(await recordings(page, item.sourceRef)).toHaveLength(0);
  expect((await result(page, item, 'Pagine')).observation_ref).toBe(
    registered.observation_ref,
  );
  await outstanding(page, item, ['Completato']);
  await closeInspector(page);
  await objectives(page);
  await expect(card(page, item.title)).toContainText('1 obiettivo');
  await expect(card(page, item.title)).not.toContainText('Misura');
});

test('V2-OBJ-11 Correct, discard deletion, delete, skip, reopen and replace the main recording with fresh measure evidence', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1);
  const item = await activity(
    page,
    day,
    [linked('active', 0, '00:30:00'), linked('performed')],
    { main: true },
  );
  const ref = item.sourceRef;
  async function check(active: string, performed: string) {
    await inspect(page, item, day);
    await metricStatus(page, 'active', 0, active);
    await metricStatus(page, 'performed', 0, performed);
    await outstanding(page, item, []);
  }
  let editor = await openRecording(page, item, day);
  await fillRecording(mainOf(editor), day);
  await saveRecording(page, editor, ref);
  const [first] = await recordings(page, ref);
  await check('00:30:00 · Raggiunto', 'Raggiunto');
  editor = await openRecording(page, item, day);
  await button(mainOf(editor), 'Correggi').click();
  await setRecordingClock(mainOf(editor), 1, 'Fine', day, '09:25');
  await saveRecording(page, editor, ref);
  expect((await recordings(page, ref))[0]!.session_ref).toBe(
    first!.session_ref,
  );
  await check('00:25:00 · Non raggiunto', 'Raggiunto');
  editor = await openRecording(page, item, day);
  await stageRemoval(page, mainOf(editor));
  await discardRecording(page, editor);
  await check('00:25:00 · Non raggiunto', 'Raggiunto');
  editor = await openRecording(page, item, day);
  await stageRemoval(page, mainOf(editor));
  await saveRecording(page, editor, ref);
  await check('Non registrata', 'Non registrata');
  await expectQueue(page, ref, [null]);
  await closeInspector(page);
  await markQuick(
    page,
    await reviewCard(page, item.title),
    ref,
    'Sessione attività',
  );
  await check('Non svolta · Non raggiunto', 'Non svolta · Non raggiunto');
  editor = await openRecording(page, item, day);
  await button(mainOf(editor), 'Correggi').click();
  await saveRecording(page, editor, ref);
  await check('Non registrata', 'Non registrata');
  editor = await openRecording(page, item, day);
  await fillRecording(mainOf(editor), day, '10:00', '10:35');
  await saveRecording(page, editor, ref);
  await check('00:35:00 · Raggiunto', 'Raggiunto');
  expect((await recordings(page, ref))[0]!.session_ref).not.toBe(
    first!.session_ref,
  );
  expect(await declarations(page, ref)).toEqual([]);
  await expectQueue(page, ref, []);
});

test('V2-OBJ-12 Home updates a single Activity card from five to three to zero, then back to one on deletion', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-3);
  const item = await activity(page, day, manual);
  await openHome(page, scenarioDate(0));
  await objectives(page);
  const tile = card(page, item.title);
  await expect(count(page)).toHaveText('5');
  await expect(tile).toHaveCount(1);
  await expect(tile).toContainText('5 obiettivi');
  await tile.click();
  await expect(
    inspector(page).locator('[data-timeline-objectives]'),
  ).toHaveAttribute('data-timeline-objectives', item.sourceRef);
  await confirm(page, 'Completato', 'true');
  await confirm(page, 'Studio', '01:12:34');
  await closeInspector(page);
  await expect(count(page)).toHaveText('3');
  await expect(tile).toContainText('3 obiettivi');
  await expect(tile).not.toContainText('Studio');
  await tile.click();
  await correct(page, 'Completato', 'false');
  // The correction button can return before the updated observation has
  // replaced the previous row. Verify readback before editing its sibling.
  await expect(row(page, 'Completato')).toContainText('Valore confermato · No');
  await confirm(page, 'Pagine', '40');
  await confirm(page, 'Frequenza', '103');
  await confirm(page, 'Qualità', 'partial');
  await expect(count(page)).toHaveText('0');
  await expect(tile).toHaveCount(0);
  await expect(panel(page)).toContainText('Nessun Obiettivo da compilare.');
  await removeResult(page, 'Studio');
  await closeInspector(page);
  await expect(count(page)).toHaveText('1');
  await expect(tile).toContainText('1 obiettivo');
  await expect(tile).toContainText('Studio');
  await tile.click();
  await confirm(page, 'Studio', '03:00:02');
  await closeInspector(page);
  await expect(count(page)).toHaveText('0');
  await outstanding(page, item, []);
  await numberIs(page, item, 'Studio', 10802);
});

test('V2-OBJ-13 Homonymous Activity and Event stay distinct under title and label searches and Session review', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2),
    title = uniqueTitle('Laboratorio comune');
  const task = await activity(
    page,
    day,
    [...manual.slice(0, 2), linked('active')],
    { title, main: true },
  );
  const event = await eventItem(page, day, [manual[0]!, manual[3]!], {
    title,
  });
  await openHome(page, day);
  const search = await objectives(page);
  const cards = card(page, title);
  await expect(count(page)).toHaveText('4');
  await search.fill('  LABORATORIO COMUNE  ');
  await expect(cards).toHaveCount(2);
  await search.fill('completato');
  await expect(cards).toHaveCount(2);
  await search.fill('non presente');
  await expect(cards).toHaveCount(0);
  await search.fill('QUALITÀ');
  await expect(cards).toHaveCount(1);
  await expect(cards).toContainText('Completato');
  await cards.click();
  const registered = await result(page, event, 'Completato');
  await expect(row(page, 'Completato')).toHaveAttribute(
    'data-objective-ref',
    registered.objective_ref,
  );
  await confirm(page, 'Completato', 'true');
  await closeInspector(page);
  await search.fill('pagine');
  await cards.click();
  await expect(row(page, 'Completato')).toHaveAttribute(
    'data-objective-ref',
    (await result(page, task, 'Completato')).objective_ref,
  );
  await confirm(page, 'Completato', 'false');
  await closeInspector(page);
  await outstanding(page, task, ['Pagine']);
  await outstanding(page, event, ['Qualità']);
  const review = await reviewCard(page, title);
  await expect(review).toHaveCount(1);
  await expect(review.getByRole('listitem')).toHaveCount(1);
  await expect(review).not.toContainText('Pagine');
  await markQuick(page, review, task.sourceRef, 'Sessione attività');
  await expect(review).toHaveCount(0);
  await objectives(page);
  await search.clear();
  await expect(count(page)).toHaveText('2');
  await expect(cards).toHaveCount(2);
});

test('V2-OBJ-14 Home paginates past forty results, keeps owners together and reaches the last Inspector control by scrolling', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-4);
  const goals = (prefix: string, n: number) =>
    Array.from({ length: n }, (_, i): Goal => ({
      label: prefix + ' prova ' + (i + 1),
      kind: 'boolean',
    }));
  const first = await activity(page, day, goals('Strategia', 22));
  const second = await eventItem(page, dateAfter(day, 1), goals('Analisi', 21));
  const lastPage = page.waitForResponse(
    (r) =>
      r.url().endsWith('/home/objective-work?limit=40&offset=40') &&
      r.request().method() === 'GET',
  );
  await openHome(page, scenarioDate(0));
  const search = await objectives(page);
  expect((await lastPage).status()).toBe(200);
  await expect(count(page)).toHaveText('43');
  await expect(panel(page).locator('.home-resolution-card')).toHaveCount(2);
  await expect(card(page, second.title)).toContainText('21 obiettivi');
  await expect(card(page, first.title)).toContainText('22 obiettivi');
  await expectScrollable(panel(page).locator('.home-resolution-list'));
  await search.fill('strategia prova 22');
  await expect(card(page, second.title)).toHaveCount(0);
  await card(page, first.title).click();
  const list = inspector(page).locator('.timeline-objective-controls__list');
  await expectScrollable(list);
  const label = 'Strategia prova 22';
  await row(page, label).scrollIntoViewIfNeeded();
  await expect(
    button(row(page, label), 'Conferma obiettivo ' + label),
  ).toBeInViewport({ ratio: 0.95 });
  await confirm(page, label, 'true');
  await closeInspector(page);
  await expect(count(page)).toHaveText('42');
  await expect(card(page, first.title)).toHaveCount(0);
  await search.clear();
  await expect(card(page, first.title)).toContainText('21 obiettivi');
  expect(await pending(page, first)).toHaveLength(21);
  expect(await pending(page, second)).toHaveLength(21);
});

async function prepareSeries(
  page: Page,
  scope: 'Dalla prossima istanza' | 'Questa e le successive',
  title: string,
  label: string,
) {
  await button(inspector(page), 'Modifica').click();
  await button(
    page.getByRole('dialog', { name: 'Modifica ricorrenza' }),
    scope,
  ).click();
  await inspector(page).getByRole('textbox', { name: 'Titolo' }).fill(title);
  await inspector(page)
    .locator('[data-create-objective]')
    .first()
    .getByRole('textbox', { name: 'Nome obiettivo' })
    .fill(label);
}

async function reviseSeries(
  page: Page,
  scope: 'Dalla prossima istanza' | 'Questa e le successive',
  title: string,
  label: string,
) {
  await prepareSeries(page, scope, title, label);
  const preview = page.waitForResponse(
    (r) =>
      r.url().endsWith('/series-edit-preview') &&
      r.request().method() === 'POST',
  );
  await button(inspector(page), 'Salva modifiche').click();
  const response = await preview;
  expect(response.status()).toBe(200);
  const plan = (await response.json()) as { target_occurrence_refs: string[] };
  expect(plan.target_occurrence_refs.length).toBeGreaterThan(0);
  const dialog = page.getByRole('dialog', {
    name: 'Controlla prima di salvare',
  });
  await expect(dialog).toBeVisible();
  const accepted = page.waitForResponse(
    (r) => r.url().endsWith('/series-edit') && r.request().method() === 'POST',
  );
  await button(dialog, 'Conferma salvataggio').click();
  expect((await accepted).status()).toBe(200);
  await expect(dialog).toHaveCount(0);
}

async function routineDays(
  page: Page,
  day: string,
  original: string,
  revised: string,
) {
  const window = (await serverRead(
    page,
    '/api/v1/temporal/timeline/window?start_date=' +
      day +
      '&end_date_exclusive=' +
      dateAfter(day, 5),
  )) as {
    items: {
      kind: string;
      title: string;
      starts_local_at: string;
      activity_ref: string;
    }[];
  };
  return window.items
    .filter(
      (item) =>
        item.kind === 'scheduled_activity' &&
        [original, revised].includes(item.title),
    )
    .sort((a, b) => a.starts_local_at.localeCompare(b.starts_local_at))
    .map((item) => [
      item.starts_local_at.slice(0, 10),
      item.title,
      item.activity_ref,
    ]);
}

test('V2-OBJ-15 Routine protects the recorded instance while changing the next Objective definitions and preserving siblings', async ({
  objectivePage: page,
}) => {
  // Keep the third start well away from the test run. The server clock
  // decides which siblings are historical and which may be replaced.
  const now = Temporal.Now.zonedDateTimeISO('Europe/Rome');
  const today = now.toPlainDate().toString();
  const day = dateAfter(today, -2),
    next = dateAfter(day, 1),
    last = dateAfter(day, 3);
  const todayIsFuture = now.hour < 12;
  const clock = todayIsFuture ? '18:00' : '06:00';
  const first = await activity(
    page,
    day,
    [...manual.slice(0, 2), linked('active', 1)],
    {
      recurrence: true,
      clock,
      names: ['Ripasso'],
    },
  );
  await inspect(page, first, day);
  await confirm(page, 'Completato', 'true');
  const snapshot = await results(page, first);
  const title = uniqueTitle('Ripasso aggiornato');
  const later = await materializedItem(page, first.title, next);
  await inspect(page, first, day);
  await reviseSeries(page, 'Dalla prossima istanza', title, 'Nuovo criterio');
  await openHome(page, last);
  // Check both titles and one extra day. Filtering only by the new title
  // would miss duplicates, or an accidental extension of the finite series.
  await expect
    .poll(() => routineDays(page, day, first.title, title), { timeout: 15000 })
    .toEqual([
      [day, first.title, first.sourceRef],
      [next, first.title, later.sourceRef],
      [today, todayIsFuture ? title : first.title, expect.any(String)],
      [last, title, expect.any(String)],
    ]);
  const final = await materializedItem(page, title, last);
  expect(
    new Set([first.sourceRef, later.sourceRef, final.sourceRef]).size,
  ).toBe(3);
  expect(await results(page, first)).toEqual(snapshot);
  await outstanding(page, first, ['Pagine']);
  await outstanding(page, later, ['Completato', 'Pagine']);
  const editor = await openRecording(page, later, next);
  await fillRecording(
    namedOf(editor, 'Ripasso'),
    next,
    clock,
    todayIsFuture ? '18:30' : '06:30',
  );
  await saveRecording(page, editor, later.sourceRef);
  await inspect(page, later, next);
  await metricStatus(page, 'active', 1, '00:30:00 · Raggiunto');
  await confirm(page, 'Completato', 'false');
  await inspect(page, final, last);
  await metricStatus(page, 'active', 1, 'Non registrata');
  await expect(row(page, 'Nuovo criterio')).toContainText(
    'Compilabile dall’inizio programmato.',
  );
  expect((await results(page, final)).map((x) => x.label).sort()).toEqual([
    'Misura active 1',
    'Nuovo criterio',
    'Pagine',
  ]);
  expect(await recordings(page, first.sourceRef)).toEqual([]);
  expect(await recordings(page, final.sourceRef)).toEqual([]);
  await outstanding(page, later, ['Pagine']);
  await outstanding(page, final, []);
  expect((await result(page, later, 'Completato')).observed_boolean).toBe(
    false,
  );
  expect((await result(page, first, 'Completato')).observed_boolean).toBe(true);

  // The original failure used a four-day series that had already ended.
  const past = dateAfter(today, -7);
  const expired = await activity(page, past, manual.slice(0, 2), {
    recurrence: true,
    names: ['Ripasso'],
  });
  await inspect(page, expired, past);
  await confirm(page, 'Completato', 'true');
  const before = await routineDays(page, past, expired.title, title);
  expect(before).toHaveLength(4);
  await inspect(page, expired, past);
  await prepareSeries(page, 'Dalla prossima istanza', title, 'Nuovo criterio');
  const refused = page.waitForResponse(
    (r) =>
      r.request().method() === 'POST' &&
      r.url().endsWith('/series-edit-preview'),
  );
  await button(inspector(page), 'Salva modifiche').click();
  expect((await refused).status()).toBe(422);
  await expect(inspector(page).getByRole('alert')).toContainText(
    'Non ci sono istanze future da modificare.',
  );
  await openHome(page, past);
  expect(await routineDays(page, past, expired.title, title)).toEqual(before);
  expect((await result(page, expired, 'Completato')).observed_boolean).toBe(
    true,
  );
});

async function openOccurrence(page: Page, day: string, title: string) {
  await openHome(page, day);
  const tile = page
    .locator('[data-timeline-event][data-planned-date="' + day + '"]')
    .filter({ hasText: title });
  await expect(tile).toHaveCount(1);
  await button(tile, title).click();
  const owner = inspector(page).locator('[data-timeline-objectives]');
  await expect(owner).toBeVisible();
  const ref = await owner.getAttribute('data-timeline-objectives');
  if (!ref) throw new Error('Missing recurring Event owner');
  const window = (await serverRead(
    page,
    '/api/v1/temporal/timeline/window?start_date=' +
      day +
      '&end_date_exclusive=' +
      dateAfter(day, 1),
  )) as { items: { occurrence_ref?: string }[] };
  expect(window.items.filter((x) => x.occurrence_ref === ref)).toHaveLength(1);
  return { kind: 'event' as const, occurrence: true, sourceRef: ref };
}

test('V2-OBJ-16 Recurring Event isolates a local agenda instance and a subsequent series revision from a prior recorded result', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-3),
    second = dateAfter(day, 1),
    future = dateAfter(day, 4);
  const series = await eventItem(page, day, manual.slice(0, 2), {
    repeatCount: 6,
  });
  const first = await openOccurrence(page, day, series.title);
  await confirm(page, 'Pagine', '33');
  const original = await result(page, first, 'Pagine');
  const selected = await openOccurrence(page, second, series.title);
  await button(inspector(page), 'Modifica').click();
  await button(
    page.getByRole('dialog', { name: 'Modifica ricorrenza' }),
    'Solo questa istanza',
  ).click();
  const localTitle = uniqueTitle('Seminario individuale');
  await inspector(page)
    .getByRole('textbox', { name: 'Titolo Event' })
    .fill(localTitle);
  await inspector(page)
    .getByRole('textbox', { name: 'Punto scaletta 2', exact: true })
    .fill('Colloquio');
  const saved = page.waitForResponse(
    (r) =>
      r.request().method() === 'POST' &&
      new URL(r.url()).pathname ===
        '/api/v1/temporal/occurrences/' +
          selected.sourceRef +
          '/event-local-edit',
  );
  await button(inspector(page), 'Salva modifiche').click();
  const response = await saved;
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({
    selected_occurrence_ref: selected.sourceRef,
    target_occurrence_refs: [selected.sourceRef],
  });
  await expect(inspector(page)).toBeHidden();
  const local = await openOccurrence(page, second, localTitle);
  expect(local.sourceRef).toBe(selected.sourceRef);
  await confirm(page, 'Completato', 'true');
  await openOccurrence(page, future, series.title);
  const revised = uniqueTitle('Seminario di gruppo');
  await reviseSeries(page, 'Questa e le successive', revised, 'Presenza');
  const following = await openOccurrence(page, dateAfter(day, 5), revised);
  await expect(row(page, 'Presenza')).toContainText(
    'Compilabile dall’inizio programmato.',
  );
  expect((await results(page, following)).map((x) => x.label).sort()).toEqual([
    'Pagine',
    'Presenza',
  ]);
  await outstanding(page, following, []);
  const agenda = (ref: string) =>
    serverRead(page, '/api/v1/temporal/occurrences/' + ref + '/event-detail');
  expect(await agenda(local.sourceRef)).toMatchObject({
    title: localTitle,
    agenda_parts: ['Introduzione', 'Colloquio'],
  });
  expect(await agenda(following.sourceRef)).toMatchObject({
    title: revised,
    agenda_parts: ['Introduzione', 'Discussione'],
  });
  expect(await agenda(first.sourceRef)).toMatchObject({
    title: series.title,
    agenda_parts: ['Introduzione', 'Discussione'],
  });
  await outstanding(page, local, ['Pagine']);
  await outstanding(page, first, ['Completato']);
  expect((await result(page, first, 'Pagine')).observation_ref).toBe(
    original.observation_ref,
  );
  expect((await result(page, local, 'Completato')).observed_boolean).toBe(true);
});

test('V2-OBJ-17 Duplicating a recorded Activity copies the criteria and Session linkage but no recorded facts', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2);
  const source = await activity(page, day, [manual[0]!, linked('active', 1)], {
    names: ['Disegno'],
  });
  const editor = await openRecording(page, source, day);
  await fillRecording(namedOf(editor, 'Disegno'), day);
  await saveRecording(page, editor, source.sourceRef);
  await inspect(page, source, day);
  await confirm(page, 'Completato', 'true');
  await metricStatus(page, 'active', 1, '00:30:00 · Raggiunto');
  const initial = await results(page, source);
  const facts = await recordings(page, source.sourceRef);
  await button(inspector(page), 'Duplica').click();
  const composer = page.locator('[data-temporal-create="composer"]');
  await expect(composer.locator('[data-create-objective]')).toHaveCount(2);
  await expect(composer.getByLabel('Sessione associata')).toHaveValue('1');
  const title = uniqueTitle('Copia indipendente');
  await composer.getByRole('textbox', { name: 'Titolo' }).fill(title);
  const copy = await submitCreate(page, composer, {
    kind: 'activity',
    title,
    recurring: false,
  });
  expect(copy.sourceRef).not.toBe(source.sourceRef);
  const copied = await results(page, copy);
  expect(copied.map((g) => [g.label, g.unit_code, g.target_value])).toEqual(
    initial.map((g) => [g.label, g.unit_code, g.target_value]),
  );
  for (const goal of copied) {
    expect(initial.map((g) => g.objective_ref)).not.toContain(
      goal.objective_ref,
    );
    expect(goal.observation_ref).toBeNull();
  }
  expect(await recordings(page, copy.sourceRef)).toEqual([]);
  await outstanding(page, copy, ['Completato']);
  await inspect(page, copy, day);
  await metricStatus(page, 'active', 1, 'Non registrata');
  await confirm(page, 'Completato', 'false');
  expect(await results(page, source)).toEqual(initial);
  expect(await recordings(page, source.sourceRef)).toEqual(facts);
});

test('V2-OBJ-18 Hard deletion clears Activity results, pending work and Session evidence while preserving another Event', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2);
  const keep = await eventItem(page, day, manual.slice(0, 2));
  const item = await activity(
    page,
    day,
    [...manual.slice(0, 2), linked('performed')],
    { main: true, names: ['Appendice'] },
  );
  const editor = await openRecording(page, item, day);
  await fillRecording(mainOf(editor), day);
  await saveRecording(page, editor, item.sourceRef);
  const facts = await recordings(page, item.sourceRef);
  expect(facts).toHaveLength(1);
  await inspect(page, item, day);
  await confirm(page, 'Completato', 'true');
  await outstanding(page, item, ['Pagine']);
  const [child] = await definitions(page, item.sourceRef);
  await expectQueue(page, item.sourceRef, [child!.schedule_ref]);
  await closeInspector(page);
  await objectives(page);
  await expect(count(page)).toHaveText('3');
  await hardDelete(page, item, 'Elimina definitivamente');
  await expectGone(page, item, facts);
  await outstanding(page, item, []);
  const response = await page.request.get(
    '/api/v1/temporal/activities/' + item.sourceRef + '/objectives',
    { headers: { 'X-Dante-Time-Zone': 'Europe/Rome' } },
  );
  if (response.ok()) expect(await response.json()).toEqual([]);
  else expect(response.status()).toBe(404);
  await openHome(page, day);
  await objectives(page);
  await expect(count(page)).toHaveText('2');
  await expect(card(page, item.title)).toHaveCount(0);
  await expect(card(page, keep.title)).toContainText('2 obiettivi');
  await outstanding(page, keep, ['Completato', 'Pagine']);
});

test('V2-OBJ-19 Stale Event deletion in another tab cannot erase a newly corrected result', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-1),
    item = await eventItem(page, day, manual.slice(0, 2));
  await inspect(page, item, day);
  await confirm(page, 'Pagine', '29');
  const prior = await result(page, item, 'Pagine');
  const other = await page.context().newPage();
  try {
    await inspect(other, item, day);
    await expect(row(other, 'Pagine')).toContainText('Valore confermato · 29');
    await button(row(other, 'Pagine'), 'Elimina registrazione').click();
    const popup = other.getByRole('alertdialog', {
      name: 'Eliminare la registrazione?',
    });
    await expect(popup).toBeVisible();
    await correct(page, 'Pagine', '32');
    const current = await result(page, item, 'Pagine');
    expect(current.evaluation_state_ref).not.toBe(prior.evaluation_state_ref);
    const conflict = (
      await requestFor(row(other, 'Pagine'), 'delete-recording')
    ).wait();
    await button(popup, 'Sì, elimina').click();
    expect((await conflict).status()).toBe(409);
    await expect(row(other, 'Pagine')).toContainText(
      'Eliminazione non riuscita. Aggiorna la scheda.',
    );
    await inspect(other, item, day);
    await expect(row(other, 'Pagine')).toContainText('Valore confermato · 32');
    expect(await result(other, item, 'Pagine')).toEqual(current);
    await outstanding(other, item, ['Completato']);
  } finally {
    await other.close();
  }
});

test('V2-OBJ-20 Activity Edit discards then atomically commits a title, correction and removal without rewriting Session timing', async ({
  objectivePage: page,
}) => {
  const day = scenarioDate(-2);
  const item = await activity(
    page,
    day,
    [...manual.slice(0, 2), linked('active')],
    { main: true },
  );
  const editor = await openRecording(page, item, day);
  await fillRecording(mainOf(editor), day);
  await saveRecording(page, editor, item.sourceRef);
  await inspect(page, item, day);
  await confirm(page, 'Completato', 'true');
  await confirm(page, 'Pagine', '24');
  const original = await results(page, item);
  const facts = await recordings(page, item.sourceRef);
  const title = uniqueTitle('Rettifica');
  async function edit() {
    const form = await activityEdit(page, item, day);
    await form
      .getByRole('textbox', { name: 'Titolo', exact: true })
      .fill(title);
    await stagePages(page, 36);
    await stageDelete(page, 'Completato');
    expect(await results(page, item)).toEqual(original);
    await outstanding(page, item, []);
    return form;
  }
  const discarded = await edit();
  await button(
    discarded.locator('.timeline-activity-editor__actions'),
    'Annulla',
  ).click();
  await button(page, 'Scarta modifiche').click();
  await expect(discarded).toHaveCount(0);
  expect(await results(page, item)).toEqual(original);
  await saveActivityEdit(page, await edit(), item.sourceRef);
  await inspect(page, { ...item, title }, day);
  await metricStatus(page, 'active', 0, '00:30:00 · Raggiunto');
  expect(await recordings(page, item.sourceRef)).toEqual(facts);
  await numberIs(page, item, 'Pagine', 36);
  await outstanding(page, item, ['Completato']);
  await closeInspector(page);
  await objectives(page);
  await expect(card(page, item.title)).toHaveCount(0);
  await card(page, title).click();
  await confirm(page, 'Completato', 'false');
  await outstanding(page, item, []);
});
