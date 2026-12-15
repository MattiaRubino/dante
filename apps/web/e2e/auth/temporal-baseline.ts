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
    const sql = `SELECT queryid, sum(calls), round(sum(total_exec_time)::numeric,3),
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
    const result: Record<string, number[]> = {};
    for (const line of rows.split('\n')) {
      const [key, ...values] = line.split('|');
      if (key && values.length === 6) result[key] = values.map(Number);
    }
    return result;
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
  watch('timeline-ready', 0, () =>
    visible('[data-temporal-read-state="ready"]'),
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
      const card = event.target.closest('[data-timeline-event]');
      if (!card) return;
      const before = card.getAttribute('aria-label');
      watch(
        'move',
        event.timeStamp,
        () => card.isConnected && card.getAttribute('aria-label') !== before,
      );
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
      const goal = button.closest('[data-objective-ref]');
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
        watch('inspector', start, () =>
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
      } else if (label === 'Registrazioni delle Sessioni') {
        watch('recordings', start, () => visible('.timeline-session-editor'));
      } else if (button.matches('[data-confirm-objective]') && goal) {
        watch(
          'objective',
          start,
          () =>
            !!goal.querySelector('.timeline-objective-controls__observation'),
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
    samples.set(req, {
      document: documents.length,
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
    const report = {
      scenario,
      browser: page.context().browser()?.version(),
      viewport: page.viewportSize(),
      elapsedMs: Date.now() - start,
      documents,
      ui,
      initial,
      final,
      requests: [...samples.values()],
      dbStart,
      dbEnd: database(),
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
