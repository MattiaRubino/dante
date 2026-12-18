/** Optional observations of authenticated Chromium journeys. No request interception. */
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Page, Request, TestInfo } from '@playwright/test';

function database() {
  const id = process.env.DANTE_E2E_CONTROL_ID;
  if (!id) return null;
  const docker = (...args: string[]) =>
    execFileSync('docker', args, {
      encoding: 'utf8',
      timeout: 5000,
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
  try {
    const container = docker(
      'ps',
      '--filter',
      'label=dante.e2e.control_id=' + id,
      '--format',
      '{{.ID}}',
    );
    if (!/^[a-f0-9]{12}$/.test(container)) return null;
    // Classify locally in PostgreSQL. Never export statement text or parameters.
    const sql = `SELECT queryid, max(CASE
 WHEN query ILIKE '%list_self_expected_occurrences_in_window%' THEN 'window-expected'
 WHEN query ILIKE '%get_self_activity_schedule_roles%' AND query ILIKE '%get_self_event_recurring_seed%' THEN 'window-scheduled'
 WHEN query ILIKE '%list_self_session_panel_inputs%' AND query ILIKE '%list_self_subject_sessions%' THEN 'queue-unstarted'
 WHEN query ILIKE '%list_self_session_panel_inputs%' THEN 'session-inputs'
 WHEN query ILIKE '%list_self_activity_session_visuals%' THEN 'session-visuals'
 WHEN query ILIKE '%list_self_resolution_queue%' THEN 'resolution-queue'
 WHEN query ILIKE '%delete_self_temporal_hard%' THEN 'hard-deletion'
 WHEN query ILIKE '%list_self_subject_sessions%' THEN 'subject-sessions'
 ELSE 'other' END), sum(calls), round(sum(total_exec_time)::numeric,3),
 sum(rows), sum(shared_blks_read), sum(shared_blks_hit), sum(temp_blks_written)
 FROM pg_stat_statements
 WHERE dbid = (SELECT oid FROM pg_database WHERE datname=current_database())
 AND userid <> (SELECT oid FROM pg_roles WHERE rolname=current_user)
 AND queryid IS NOT NULL GROUP BY queryid`;
    const rows = docker(
      'exec',
      container,
      'psql',
      '-XAt',
      '-v',
      'ON_ERROR_STOP=1',
      '-U',
      'postgres',
      '-d',
      'dante_e2e',
      '-c',
      sql,
    );
    const counters: Record<string, number[]> = {};
    const families: Record<string, string> = {};
    for (const line of rows.split('\n')) {
      const [key, family, ...values] = line.split('|');
      if (key && family && values.length === 6) {
        counters[key] = values.map(Number);
        families[key] = family;
      }
    }
    return { counters, families };
  } catch {
    return null;
  }
}

// Runs inside each document. Keep input and completion times on its clock.
function observeDocument() {
  if (window !== window.top || location.pathname !== '/home') return;
  const emit = (name: string, value: number, start = 0) =>
    void (
      window as unknown as {
        reportTemporalTiming: (
          origin: number,
          name: string,
          value: number,
          start: number,
        ) => Promise<void>;
      }
    )
      .reportTemporalTiming(performance.timeOrigin, name, value, start)
      .catch(() => undefined);
  if (PerformanceObserver.supportedEntryTypes.includes('longtask'))
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries())
        emit('long-task', entry.duration, entry.startTime);
    }).observe({ type: 'longtask', buffered: true });
  if (PerformanceObserver.supportedEntryTypes.includes('paint'))
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries())
        if (entry.name === 'first-contentful-paint')
          emit('fcp', entry.startTime);
    }).observe({ type: 'paint', buffered: true });
  const watch = (name: string, start: number, done: () => boolean) => {
    if (start > 0) emit(name + '-input', 0, start);
    const observer = new MutationObserver(check);
    const timer = setTimeout(() => {
      observer.disconnect();
      emit(name + '-timeout', performance.now() - start, start);
    }, 15000);
    function check() {
      if (!done()) return;
      observer.disconnect();
      clearTimeout(timer);
      emit(name, performance.now() - start, start);
      requestAnimationFrame(() =>
        requestAnimationFrame(() =>
          emit(name + '-frame', performance.now() - start, start),
        ),
      );
    }
    observer.observe(document, {
      subtree: true,
      attributes: true,
      childList: true,
      characterData: true,
    });
    check();
  };
  const visible = (selector: string) =>
    !!document.querySelector(selector)?.getClientRects().length;
  emit('home-document', 0);
  // The runtime boundary is display: contents. Its Timeline owns the layout box.
  watch('timeline-ready', 0, () =>
    visible('[data-temporal-read-state="ready"] [data-home-region="timeline"]'),
  );
  document.addEventListener(
    'keydown',
    (event) => {
      if (
        !event.altKey ||
        event.key !== 'ArrowDown' ||
        !(event.target instanceof Element)
      )
        return;
      const ref = event.target
        .closest('[data-timeline-event]')
        ?.getAttribute('data-timeline-event');
      if (!ref) return;
      const moved =
        '[data-timeline-event="' + CSS.escape(ref) + '"][aria-label*="10:15"]';
      watch('move', event.timeStamp, () => visible(moved));
    },
    true,
  );
  document.addEventListener(
    'click',
    (event) => {
      if (!(event.target instanceof Element)) return;
      const button = event.target.closest('button');
      if (!button) return;
      const start = event.timeStamp;
      const label = button.getAttribute('aria-label');
      const control = button.closest(
        '.timeline-session-controls__runtime-actions',
      );
      const goal = button.getAttribute('data-confirm-objective');
      if (button.matches('.dante-timeline-week button')) {
        watch(
          'day-select',
          start,
          () => button.getAttribute('aria-current') === 'date',
        );
      } else if (
        button.matches(
          '.timeline-event-card__title,[data-timeline-all-day-item],.home-resolution-card button',
        ) &&
        !visible('.timeline-event-modal--inspector')
      ) {
        watch(
          button.matches('.home-resolution-card button')
            ? 'inspector-rail'
            : 'inspector',
          start,
          () =>
            visible(
              '.timeline-event-modal--inspector .timeline-event-modal__title',
            ),
        );
      } else if (
        button.matches('.home-resolution-tabs button') &&
        button.getAttribute('aria-selected') !== 'true'
      ) {
        watch(
          'tab-select',
          start,
          () => button.getAttribute('aria-selected') === 'true',
        );
      } else if (
        label === 'Modifica' &&
        button.closest('.timeline-event-modal--inspector')
      ) {
        watch('edit', start, () =>
          visible('.timeline-activity-editor,.timeline-event-profile-editor'),
        );
        // Keep the historical container marker. Separate scripted choice
        // time from the two application waits for a recurring edit.
        watch('edit-first-step', start, () =>
          visible(
            '.timeline-recurring-edit-scope-dialog button:enabled,.timeline-activity-editor,.timeline-event-profile-editor',
          ),
        );
      } else if (
        button.matches(
          '.timeline-recurring-edit-scope-dialog__choices > button:nth-child(-n+2)',
        )
      ) {
        const scope = button.previousElementSibling ? 'series' : 'instance';
        watch('edit-title-' + scope, start, () =>
          visible(
            ':is(.timeline-activity-editor,.timeline-event-profile-editor) input.temporal-create-title-input:enabled:not([readonly])',
          ),
        );
      } else if (label === 'Registrazioni delle Sessioni') {
        watch('recordings', start, () => visible('.timeline-session-editor'));
      } else if (goal) {
        // Confirmation changes the evaluation revision and remounts the row.
        const observed =
          '[data-objective-ref="' +
          CSS.escape(goal) +
          '"] .timeline-objective-controls__observation';
        watch(
          label?.startsWith('Salva correzione')
            ? 'objective-correction'
            : 'objective',
          start,
          () => visible(observed),
        );
      } else if (
        control &&
        (label === 'Avvia' || label === 'Pausa' || label === 'Riprendi')
      ) {
        const next = label === 'Pausa' ? 'Riprendi' : 'Pausa';
        const selector = 'button[aria-label="' + next + '"]';
        if (!control.querySelector(selector))
          watch(
            'session-' + label,
            start,
            () => !!control.querySelector(selector),
          );
      } else if (
        button.type === 'submit' &&
        button.closest('.temporal-create-composer')
      ) {
        watch(
          'create-close',
          start,
          () => !visible('.temporal-create-composer'),
        );
      }
    },
    true,
  );
}
type Sample = {
  document: number;
  resource: number;
  start: number;
  route: string;
  method: string;
  status: number | null;
  ms: number | null;
  bytes: number | null;
  failed: boolean;
};
export async function beginBaseline(page: Page, info: TestInfo) {
  const dir = process.env.DANTE_TIMELINE_BASELINE;
  if (!dir) return async () => {};
  const scenario =
    info.title.match(/^V2-(OBJ-\d+|P\d-[AE]\d+)/)?.[1] ??
    (info.title.startsWith('One hundred real') ? 'sessions-100' : 'move');
  const dbStart = database();
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Performance.enable');
  const counters = async () =>
    Object.fromEntries(
      (await cdp.send('Performance.getMetrics')).metrics
        .filter((m) =>
          [
            'TaskDuration',
            'ScriptDuration',
            'LayoutDuration',
            'RecalcStyleDuration',
            'JSHeapUsedSize',
            'Nodes',
            'LayoutCount',
          ].includes(m.name),
        )
        .map((m) => [m.name, m.value]),
    );
  const initial = await counters();
  const start = Date.now();
  const ui: { origin: number; name: string; ms: number; at: number }[] = [];
  await page.exposeFunction(
    'reportTemporalTiming',
    (origin: number, name: string, ms: number, at: number) => {
      if (
        [origin, ms, at].every(Number.isFinite) &&
        /^[A-Za-z-]{1,48}$/.test(name)
      )
        ui.push({ origin: origin - start, name, ms, at });
    },
  );
  await page.addInitScript(observeDocument);
  const documents: number[] = [];
  const resources = new Map<string, number>();
  const samples = new Map<Request, Sample>();
  const pending: Promise<void>[] = [];
  page.on('request', (req) => {
    const url = new URL(req.url());
    if (req.isNavigationRequest() && url.pathname === '/home')
      documents.push(Date.now() - start);
    if (!url.pathname.startsWith('/api/v1/temporal/')) return;
    const route = url.pathname
      .slice('/api/v1/temporal/'.length)
      .split('/')
      .map((s) => (/^[a-z][a-z-]{0,48}$/.test(s) ? s : ':id'))
      .join('/');
    // Per-journey ordinals distinguish repeat reads without recording raw URLs.
    const key = req.method() + ' ' + url.href;
    const resource = resources.get(key) ?? resources.size + 1;
    resources.set(key, resource);
    samples.set(req, {
      document: documents.length,
      resource,
      start: Date.now() - start,
      route,
      method: req.method(),
      status: null,
      ms: null,
      bytes: null,
      failed: false,
    });
  });
  page.on('response', (resp) => {
    const sample = samples.get(resp.request());
    if (sample) sample.status = resp.status();
  });
  page.on('requestfailed', (req) => {
    const sample = samples.get(req);
    if (sample) sample.failed = true;
  });
  page.on('requestfinished', (req) => {
    const sample = samples.get(req);
    if (!sample) return;
    const timing = req.timing();
    if (timing.responseEnd >= 0) sample.ms = timing.responseEnd;
    if (timing.startTime > 0) sample.start = timing.startTime - start;
    pending.push(
      req
        .sizes()
        .then((s) => {
          sample.bytes = s.responseBodySize;
        })
        .catch(() => undefined),
    );
  });
  return async () => {
    const final = await counters().catch(() => null);
    await Promise.all(pending);
    const elapsedMs = Date.now() - start;
    const dbEnd = database();
    const report = {
      scenario,
      browser: page.context().browser()?.version(),
      viewport: page.viewportSize(),
      elapsedMs,
      documents,
      ui,
      initial,
      final,
      requests: [...samples.values()],
      dbStart: dbStart?.counters ?? null,
      dbEnd: dbEnd?.counters ?? null,
      dbFamilies: dbEnd?.families ?? {},
    };
    writeFileSync(join(dir, scenario + '.json'), JSON.stringify(report));
  };
}

// Only after the existing move and reload assertions have succeeded.
export async function revisitDay(page: Page) {
  const days = page.locator('.dante-timeline-week button');
  const current = await days.evaluateAll((nodes) =>
    nodes.findIndex((n) => n.getAttribute('aria-current') === 'date'),
  );
  if (current < 0) throw new Error('Missing selected Timeline day');
  const adjacent = current === 0 ? 1 : current - 1;
  for (const index of [adjacent, current, adjacent, current]) {
    await days.nth(index).click();
    await page.waitForFunction(
      (i) =>
        document
          .querySelectorAll('.dante-timeline-week button')
          .item(i)
          ?.getAttribute('aria-current') === 'date',
      index,
      { timeout: 5000 },
    );
    await page.evaluate(
      () =>
        new Promise<void>((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
        ),
    );
  }
}
