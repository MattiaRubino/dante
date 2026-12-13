import { Temporal } from '@dante/time';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ContextRail } from './context-rail';
import { PAST_WORK_OPEN } from './past-work';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';
import { REVIEW_QUEUE_INVALIDATED } from './review-events';

const selectedReviewZone = vi.hoisted(() => ({ value: null as string | null }));
vi.mock(
  '../../../temporal/timeline-runtime-boundary',
  async (importOriginal) => ({
    ...(await importOriginal<
      typeof import('../../../temporal/timeline-runtime-boundary')
    >()),
    useOptionalTemporalTimelineRuntime: () =>
      selectedReviewZone.value
        ? { viewZoneId: selectedReviewZone.value, state: { status: 'loading' } }
        : null,
  }),
);

vi.mock('../../../temporal/objective-controls', () => ({
  ObjectiveControls: ({
    kind,
    subjectRef,
    onRecorded,
  }: {
    kind: string;
    subjectRef: string;
    onRecorded: () => void;
  }) => (
    <div data-testid="objective-owner">
      <span>{`${kind}:${subjectRef}`}</span>
      <button type="button" onClick={onRecorded}>
        Obiettivo valutato
      </button>
    </div>
  ),
}));

vi.mock('../../../temporal/reconciliation-controls', () => ({
  ReconciliationControls: ({ onRecorded }: { onRecorded: () => void }) => (
    <button type="button" onClick={onRecorded}>
      Decisione B10 registrata
    </button>
  ),
}));

vi.mock('../../../temporal/session-subject-controls', () => ({
  SessionSubjectControls: ({ onRecorded }: { onRecorded: () => void }) => (
    <button type="button" onClick={onRecorded}>
      Registra Sessione passata
    </button>
  ),
}));

vi.mock('../../../temporal/actual-realization-controls', () => ({
  ActualRealizationControls: ({
    kind,
    subjectRef,
    onRecorded,
    sessionBasis,
  }: {
    kind: string;
    subjectRef: string;
    onRecorded: () => void;
    sessionBasis?: {
      sessionRef: string;
      sessionTimingMaterialStateRef: string;
    };
  }) => (
    <div data-testid="actual-realization-owner">
      <span>{`${kind}:${subjectRef}`}</span>
      <span>{sessionBasis?.sessionRef ?? 'no-session'}</span>
      <button type="button" onClick={onRecorded}>
        Realtà B10 registrata
      </button>
    </div>
  ),
}));

afterEach(() => {
  cleanup();
  selectedReviewZone.value = null;
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const openItem = {
  reason_code: 'reconciliation_open',
  subject_kind: 'activity',
  subject_ref: '019a45a2-7180-7000-8000-000000000001',
  title: 'Preparare le slide',
  summary: 'An accepted Outcome has an open reconciliation decision.',
  effective_at: '2026-10-04T08:30:00Z',
  reconciliation_ref: '019a45a2-7180-7000-8000-000000000002',
  outcome_ref: '019a45a2-7180-7000-8000-000000000003',
  purpose_code: 'review.personal',
  session_ref: null,
  session_timing_material_state_ref: null,
  actions: ['open_reconciliation'],
};

const realizationReviewItem = {
  reason_code: 'realization_review',
  subject_kind: 'activity',
  subject_ref: '019a45a2-7180-7000-8000-000000000011',
  title: 'Allenamento forza',
  summary:
    'A real Session ended and this Activity asks you to record what happened.',
  effective_at: '2026-10-04T10:00:00Z',
  reconciliation_ref: null,
  outcome_ref: null,
  purpose_code: 'activity.policy.review',
  session_ref: '019a45a2-7180-7000-8000-000000000012',
  session_timing_material_state_ref: '019a45a2-7180-7000-8000-000000000013',
  actions: ['record_realization'],
};

function groupedReviewFixture(childCount = 1) {
  const ref = '019a45a2-7180-7000-8000-000000000041';
  const planned = '019a45a2-7180-7000-8000-000000000042';
  const children = Array.from({ length: childCount }, (_, index) => ({
    schedule_ref:
      index === 0
        ? planned
        : `019a45a2-7180-7000-8000-${String(43 + index).padStart(12, '0')}`,
    role_code: 'planned',
    display_name: index === 0 ? 'Ripasso' : `Sessione ${index + 1}`,
    presentation_order: index,
  }));
  const base = {
    reason_code: 'session_unstarted',
    subject_kind: 'activity',
    subject_ref: ref,
    title: 'Studio',
    summary: 'Sessione attività · non registrata',
    effective_at: '2026-10-04T10:00:00Z',
    reconciliation_ref: null,
    outcome_ref: null,
    purpose_code: 'activity.session.unstarted',
    session_ref: null,
    session_timing_material_state_ref: null,
    planned_schedule_ref: null as string | null,
    actions: [],
  };
  const model = {
    ref,
    planned,
    children,
    recorded: [] as (string | null)[],
    reverseQueue: false,
    envelope: {} as Record<string, unknown>,
    fail: false,
    confirm: true,
    marks: [] as (string | null)[],
    writes: [] as {
      commands: unknown[];
      not_performed: (string | null)[];
      outcome_operation_id: string;
    }[],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (path.endsWith('/resolution-queue')) {
        const items = [
          base,
          ...children.map((child) => ({
            ...base,
            summary: `${child.display_name} · non registrata`,
            planned_schedule_ref: child.schedule_ref,
          })),
        ].filter(
          (row) =>
            !model.marks.includes(row.planned_schedule_ref) &&
            !model.recorded.includes(row.planned_schedule_ref),
        );
        if (model.reverseQueue) items.reverse();
        return Promise.resolve(Response.json({ items, count: items.length }));
      }
      if (path.endsWith('/children'))
        return Promise.resolve(
          Response.json({
            parent_activity_ref: ref,
            session_capture_mode: 'record_and_live',
            not_performed: model.marks,
            schedules: [
              {
                schedule_ref: ref,
                role_code: 'envelope',
                temporal_form: 'floating_local',
                starts_local_at: '2026-10-04T09:00:00',
                ends_local_at: '2026-10-04T10:00:00',
                ...model.envelope,
              },
              ...children,
            ],
          }),
        );
      if (path.endsWith('/auth/session'))
        return Promise.resolve(
          Response.json({ authenticated: true, csrf_token: 'csrf-review' }),
        );
      if (path.endsWith('/sessions/editor/batch')) {
        const body = JSON.parse(
          typeof init?.body === 'string' ? init.body : '',
        ) as (typeof model.writes)[number];
        model.writes.push(body);
        if (model.fail)
          return Promise.resolve(
            Response.json({ detail: 'Changed' }, { status: 409 }),
          );
        if (model.confirm)
          model.marks = body.not_performed.includes(null)
            ? [null, ...children.map((child) => child.schedule_ref)]
            : [...new Set([...model.marks, ...body.not_performed])];
        return Promise.resolve(Response.json([], { status: 201 }));
      }
      if (path.endsWith('/sessions/not-performed'))
        return Promise.resolve(
          Response.json(
            model.marks.map((target) => ({
              activity_ref: ref,
              planned_schedule_ref: target,
              recorded_at: '2026-10-04T10:00:00Z',
            })),
          ),
        );
      return Promise.resolve(Response.json([]));
    }),
  );
  return model;
}

describe('Home resolution rail', () => {
  it('loads accepted Activity times before any viewport notification', async () => {
    const observed = vi.fn();
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe = observed;
        disconnect = vi.fn();
        unobserve = vi.fn();
      },
    );
    groupedReviewFixture();
    render(<ContextRail />);
    const card = await screen.findByRole('article', {
      name: 'Da verificare: Studio',
    });
    expect(
      await within(card).findByText('09:00–10:00 · 2026-10-04'),
    ).toBeTruthy();
    expect(within(card).queryByText(/Da verificare dal/)).toBeNull();
  });

  it('uses the Timeline viewing zone and resolved DST instants for the card and shared editor', async () => {
    selectedReviewZone.value = 'Asia/Tokyo';
    const model = groupedReviewFixture();
    model.envelope = {
      temporal_form: 'named_zone_local',
      zone_id: 'America/New_York',
      starts_local_at: '2026-11-01T01:15:00',
      ends_local_at: '2026-11-01T01:45:00',
      resolved_start_at: '2026-11-01T06:15:00Z',
      resolved_end_at: '2026-11-01T06:45:00Z',
    };
    vi.spyOn(Temporal.Now, 'instant').mockReturnValue(
      Temporal.Instant.from('2026-11-01T08:00:00Z'),
    );
    render(<ContextRail />);
    expect(await screen.findByText('15:15–15:45 · 2026-11-01')).toBeTruthy();
    fireEvent.click(
      screen.getByRole('button', { name: 'Registra: Sessione attività' }),
    );
    const editor = await screen.findByRole('dialog', {
      name: 'Registrazioni delle Sessioni',
    });
    fireEvent.click(
      await within(editor).findByRole('button', { name: 'Registra' }),
    );
    expect(
      within(editor).getByRole('textbox', {
        name: 'Intervallo 1 · Inizio: ore',
      }),
    ).toHaveProperty('value', '16');
    expect(
      within(editor).getByRole('textbox', { name: 'Intervallo 1 · Fine: ore' }),
    ).toHaveProperty('value', '17');
  });

  it('ignores a stale queue response after a newer refresh has resolved the card', async () => {
    let complete: ((value: Response) => void) | undefined;
    const first = new Promise<Response>((resolve) => {
      complete = resolve;
    });
    let calls = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url =
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url;
        if (url.endsWith('/resolution-queue')) {
          calls += 1;
          return calls === 1
            ? first
            : Promise.resolve(Response.json({ items: [], count: 0 }));
        }
        return Promise.resolve(Response.json([]));
      }),
    );
    render(<ContextRail />);
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiorna Da verificare' }),
    );
    await screen.findByText('Niente da verificare per ora.');
    await act(async () => {
      complete?.(Response.json({ items: [openItem], count: 1 }));
      await first;
    });
    expect(screen.queryByRole('article')).toBeNull();
    expect(screen.getByLabelText('0 elementi da verificare').textContent).toBe(
      '0',
    );
  });

  it('searches one Activity card by title or child name and preserves the search on refresh', async () => {
    groupedReviewFixture();
    render(<ContextRail />);
    const card = await screen.findByRole('article', {
      name: 'Da verificare: Studio',
    });
    expect(screen.getAllByRole('article')).toHaveLength(1);
    expect(within(card).getAllByRole('listitem')).toHaveLength(2);
    expect(
      await within(card).findByText('09:00–10:00 · 2026-10-04'),
    ).toBeTruthy();
    expect(screen.getByLabelText('1 elementi da verificare').textContent).toBe(
      '1',
    );
    const search = screen.getByRole('searchbox', {
      name: 'Cerca in Da verificare',
    });
    fireEvent.change(search, { target: { value: 'RIPASSO' } });
    expect(
      screen.getByRole('article', { name: 'Da verificare: Studio' }),
    ).toBeTruthy();
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiorna Da verificare' }),
    );
    expect(search).toHaveProperty('value', 'RIPASSO');
    fireEvent.change(search, { target: { value: 'inesistente' } });
    expect(screen.queryByRole('article')).toBeNull();
    expect(screen.getByText('Nessun elemento trovato.')).toBeTruthy();
  });

  it.each(['row', 'card', 'keyboard', 'title'] as const)(
    'opens the shared recording editor from %s',
    async (entry) => {
      const model = groupedReviewFixture();
      if (entry === 'row') model.recorded = [null];
      render(<ContextRail />);
      const card = await screen.findByRole('article', {
        name: 'Da verificare: Studio',
      });
      if (entry === 'row')
        fireEvent.click(
          within(card).getByRole('button', { name: 'Registra: Ripasso' }),
        );
      else if (entry === 'title')
        fireEvent.click(
          within(card).getByRole('button', {
            name: 'Registra Sessioni: Studio',
          }),
        );
      else if (entry === 'keyboard') fireEvent.keyDown(card, { key: 'Enter' });
      else fireEvent.click(card);
      const editor = await screen.findByRole('dialog', {
        name: 'Registrazioni delle Sessioni',
      });
      expect(editor.className).toContain('timeline-session-editor');
      expect(within(editor).getByText('Studio')).toBeTruthy();
      await within(editor).findByText('Sessione attività');
      fireEvent.click(within(editor).getByRole('button', { name: 'Annulla' }));
      expect(
        screen.queryByRole('dialog', { name: 'Registrazioni delle Sessioni' }),
      ).toBeNull();
      expect(model.writes).toEqual([]);
    },
  );

  it('records only the chosen absent child, prevents double submission and retains siblings and a Session-name search', async () => {
    const model = groupedReviewFixture(3);
    model.recorded = [null];
    render(<ContextRail />);
    const button = await screen.findByRole('button', {
      name: 'Non svolta: Ripasso',
    });
    fireEvent.change(
      screen.getByRole('searchbox', { name: 'Cerca in Da verificare' }),
      { target: { value: 'RIPASSO' } },
    );
    fireEvent.click(button);
    fireEvent.click(button);
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Non svolta: Ripasso' }),
      ).toBeNull(),
    );
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]?.not_performed).toEqual([model.planned]);
    expect(model.writes[0]?.commands).toEqual([]);
    expect(
      screen.getByRole('button', { name: 'Non svolta: Sessione 2' }),
    ).toBeTruthy();
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
    expect(
      screen
        .getByRole('button', { name: 'Registra: Sessione 3' })
        .hasAttribute('disabled'),
    ).toBe(false);
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(model.marks).toEqual([model.planned]);
  });

  it('finds an unresolved Activity by an already recorded Session name after initial load', async () => {
    const model = groupedReviewFixture(3);
    model.recorded = [null, model.planned];
    render(<ContextRail />);
    fireEvent.change(
      screen.getByRole('searchbox', { name: 'Cerca in Da verificare' }),
      { target: { value: 'RIPASSO' } },
    );
    const card = await screen.findByRole('article', {
      name: 'Da verificare: Studio',
    });
    expect(within(card).getAllByRole('listitem')).toHaveLength(2);
    expect(within(card).queryByText('Ripasso')).toBeNull();
    expect(
      within(card)
        .getByRole('button', { name: 'Registra: Sessione 2' })
        .hasAttribute('disabled'),
    ).toBe(false);
  });

  it('puts the pending main first and blocks child actions until the main is recorded', async () => {
    const model = groupedReviewFixture(3);
    model.reverseQueue = true;
    render(<ContextRail />);
    const card = await screen.findByRole('article', {
      name: 'Da verificare: Studio',
    });
    expect(within(card).getAllByRole('listitem')[0]?.textContent).toContain(
      'Sessione attività',
    );
    const child = within(card).getByRole('button', {
      name: 'Non svolta: Sessione 2',
    });
    expect(child.hasAttribute('disabled')).toBe(true);
    expect(
      within(card)
        .getByRole('button', { name: 'Registra: Sessione 2' })
        .hasAttribute('disabled'),
    ).toBe(true);
    fireEvent.click(child);
    expect(model.writes).toEqual([]);
    expect(
      within(card).getByText(/Registra prima la Sessione attività/),
    ).toBeTruthy();
    model.recorded = [null];
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiorna Da verificare' }),
    );
    await waitFor(() => expect(child.hasAttribute('disabled')).toBe(false));
    expect(within(card).getAllByRole('listitem')).toHaveLength(3);
  });

  it('keeps 99 unresolved siblings when one of 100 named Sessions is resolved from its searched Activity', async () => {
    const model = groupedReviewFixture(100);
    model.recorded = [null];
    render(<ContextRail />);
    const chosen = await screen.findByRole('button', {
      name: 'Non svolta: Sessione 100',
    });
    fireEvent.change(
      screen.getByRole('searchbox', { name: 'Cerca in Da verificare' }),
      { target: { value: 'SESSIONE 100' } },
    );
    fireEvent.click(chosen);
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Non svolta: Sessione 100' }),
      ).toBeNull(),
    );
    const card = screen.getByRole('article', { name: 'Da verificare: Studio' });
    expect(within(card).getAllByRole('listitem')).toHaveLength(99);
    expect(model.writes).toHaveLength(1);
    expect(model.writes[0]?.not_performed).toEqual([
      model.children[99]!.schedule_ref,
    ]);
    expect(model.marks).toEqual([model.children[99]!.schedule_ref]);
    expect(
      screen.getByRole('searchbox', { name: 'Cerca in Da verificare' }),
    ).toHaveProperty('value', 'SESSIONE 100');
    expect(
      within(card).getByRole('button', { name: 'Registra: Ripasso' }),
    ).toHaveProperty('disabled', false);
    fireEvent.click(
      screen.getByRole('button', { name: 'Aggiorna Da verificare' }),
    );
    await waitFor(() =>
      expect(within(card).getAllByRole('listitem')).toHaveLength(99),
    );
    expect(model.writes).toHaveLength(1);
  });

  it('records main non-performance with the canonical child cascade and removes the resolved card', async () => {
    const model = groupedReviewFixture();
    render(<ContextRail />);
    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Non svolta: Sessione attività',
      }),
    );
    await waitFor(() => expect(screen.queryByRole('article')).toBeNull());
    expect(model.marks).toEqual([null, model.planned]);
    expect(model.writes[0]?.not_performed).toEqual([null]);
    expect(model.writes[0]?.commands).toEqual([]);
  });

  it.each(['conflict', 'readback'] as const)(
    'keeps unresolved rows on %s and retries with the same operation id',
    async (failure) => {
      const model = groupedReviewFixture();
      model.recorded = [null];
      model.fail = failure === 'conflict';
      model.confirm = failure !== 'readback';
      render(<ContextRail />);
      fireEvent.click(
        await screen.findByRole('button', { name: 'Non svolta: Ripasso' }),
      );
      await screen.findByRole('alert');
      expect(
        screen.getByRole('button', { name: 'Non svolta: Ripasso' }),
      ).toBeTruthy();
      expect(screen.queryByRole('dialog')).toBeNull();
      model.fail = false;
      model.confirm = true;
      fireEvent.click(
        screen.getByRole('button', { name: 'Non svolta: Ripasso' }),
      );
      await waitFor(() =>
        expect(
          screen.queryByRole('button', { name: 'Non svolta: Ripasso' }),
        ).toBeNull(),
      );
      expect(model.writes).toHaveLength(2);
      expect(model.writes[1]?.outcome_operation_id).toBe(
        model.writes[0]?.outcome_operation_id,
      );
    },
  );

  it('groups unregistered Sessions by Activity and removes them when the current plan moves to the future', async () => {
    const main = {
      reason_code: 'session_unstarted',
      subject_kind: 'activity',
      subject_ref: '019a45a2-7180-7000-8000-000000000041',
      title: 'Studio',
      summary: 'Sessione attività · mai avviata',
      effective_at: '2026-10-04T10:00:00Z',
      reconciliation_ref: null,
      outcome_ref: null,
      purpose_code: 'activity.session.unstarted',
      session_ref: null,
      session_timing_material_state_ref: null,
      planned_schedule_ref: null,
      actions: [],
    };
    const named = {
      ...main,
      summary: 'Ripasso · mai avviata',
      planned_schedule_ref: '019a45a2-7180-7000-8000-000000000042',
    };
    let future = false;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        Promise.resolve(
          Response.json(
            (typeof input === 'string'
              ? input
              : input instanceof URL
                ? input.href
                : input.url
            ).includes('/resolution-queue')
              ? future
                ? { items: [], count: 0 }
                : { items: [main, named], count: 2 }
              : [],
          ),
        ),
      ),
    );
    const { container } = render(<ContextRail />);
    expect(screen.queryByText('DA DANTE A TE')).toBeNull();
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual([
      'Cronologia',
      'Da verificare',
      'Obiettivi',
    ]);
    const panel = container.querySelector<HTMLElement>(
      '[data-home-context="resolution"]',
    );
    if (!panel) throw new Error('Resolution panel absent.');
    await waitFor(() =>
      expect(within(panel).getByText('Ripasso')).toBeTruthy(),
    );
    expect(within(panel).getAllByText('Studio')).toHaveLength(1);
    expect(within(panel).queryByText('Registra Sessione passata')).toBeNull();
    future = true;
    // A real main Play publishes this existing event. "Mai avviata"
    // disappears without waiting for the 60-second rail polling cycle.
    fireEvent(
      window,
      new CustomEvent('dante:session-changed', {
        detail: main.subject_ref,
      }),
    );
    await waitFor(() =>
      expect(
        within(panel).getByText('Niente da verificare per ora.'),
      ).toBeTruthy(),
    );

    future = false;
    fireEvent(window, new Event(REVIEW_QUEUE_INVALIDATED));
    await waitFor(() =>
      expect(within(panel).getByText('Ripasso')).toBeTruthy(),
    );
    future = true;
    fireEvent(window, new Event(REVIEW_QUEUE_INVALIDATED));
    await waitFor(() =>
      expect(
        within(panel).getByText('Niente da verificare per ora.'),
      ).toBeTruthy(),
    );
  });

  it('derives reconciliation cards from the canonical queue and refreshes after the owner action', async () => {
    let open = true;
    const fetchFn = vi.fn((input: RequestInfo | URL) => {
      if (
        !(
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url
        ).includes('/resolution-queue')
      )
        return Promise.resolve(Response.json([]));
      return Promise.resolve(
        Response.json(
          open ? { items: [openItem], count: 1 } : { items: [], count: 0 },
        ),
      );
    });
    vi.stubGlobal('fetch', fetchFn);

    const { container } = render(<ContextRail />);
    const panel = container.querySelector<HTMLElement>(
      '[data-home-context="resolution"]',
    );
    expect(panel).not.toBeNull();
    if (!panel) throw new Error('Resolution panel absent.');
    await waitFor(() =>
      expect(within(panel).getByText('Preparare le slide')).toBeTruthy(),
    );
    expect(
      within(panel).getByLabelText('1 elementi da verificare').textContent,
    ).toBe('1');
    expect(within(panel).getByText('Decisione')).toBeTruthy();
    expect(within(panel).queryByText('Revisione concept')).toBeNull();

    fireEvent.click(
      within(panel).getByRole('button', {
        name: 'Apri decisione: Preparare le slide',
      }),
    );
    open = false;
    fireEvent.click(
      screen.getByRole('button', { name: 'Decisione B10 registrata' }),
    );
    await waitFor(() =>
      expect(within(panel).queryByText('Preparare le slide')).toBeNull(),
    );
    expect(
      within(panel).getByLabelText('0 elementi da verificare').textContent,
    ).toBe('0');
  });

  it('routes a real Session review to the Actual owner and removes it after reality is recorded', async () => {
    let open = true;
    const fetchFn = vi.fn((input: RequestInfo | URL) => {
      if (
        !(
          typeof input === 'string'
            ? input
            : input instanceof URL
              ? input.href
              : input.url
        ).includes('/resolution-queue')
      )
        return Promise.resolve(Response.json([]));
      return Promise.resolve(
        Response.json(
          open
            ? { items: [realizationReviewItem], count: 1 }
            : { items: [], count: 0 },
        ),
      );
    });
    vi.stubGlobal('fetch', fetchFn);

    const { container } = render(<ContextRail />);
    const panel = container.querySelector<HTMLElement>(
      '[data-home-context="resolution"]',
    );
    expect(panel).not.toBeNull();
    if (!panel) throw new Error('Resolution panel absent.');

    await waitFor(() =>
      expect(within(panel).getByText('Allenamento forza')).toBeTruthy(),
    );
    expect(within(panel).getByText('Realtà')).toBeTruthy();
    expect(
      within(panel).getByText('Sessione conclusa · registra cosa è successo.'),
    ).toBeTruthy();

    expect(
      screen.getByTestId('actual-realization-owner').textContent,
    ).toContain(`activity:${realizationReviewItem.subject_ref}`);
    expect(
      screen.getByTestId('actual-realization-owner').textContent,
    ).toContain(realizationReviewItem.session_ref);
    expect(
      screen.queryByRole('button', { name: 'Decisione B10 registrata' }),
    ).toBeNull();

    open = false;
    fireEvent.click(
      screen.getByRole('button', { name: 'Realtà B10 registrata' }),
    );
    await waitFor(() =>
      expect(within(panel).queryByText('Allenamento forza')).toBeNull(),
    );
    expect(
      within(panel).getByLabelText('0 elementi da verificare').textContent,
    ).toBe('0');
  });
  it('offers manual Session or a Reality decision for a past interval without Play', async () => {
    const past = {
      ...realizationReviewItem,
      purpose_code: 'activity.policy.past_unstarted',
      session_ref: null,
      session_timing_material_state_ref: null,
    };
    let open = true;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        Promise.resolve(
          Response.json(
            (typeof input === 'string'
              ? input
              : input instanceof URL
                ? input.href
                : input.url
            ).includes('/resolution-queue')
              ? open
                ? { items: [past], count: 1 }
                : { items: [], count: 0 }
              : [],
          ),
        ),
      ),
    );
    render(<ContextRail />);
    expect(await screen.findByText('Allenamento forza')).toBeTruthy();
    expect(
      screen.getByText(
        'Orario passato senza Sessione · verifica se è avvenuta.',
      ),
    ).toBeTruthy();
    expect(
      screen.getByRole('button', { name: 'Registra Sessione passata' }),
    ).toBeTruthy();
    expect(
      screen.getByTestId('actual-realization-owner').textContent,
    ).toContain('no-session');
    open = false;
    fireEvent.click(
      screen.getByRole('button', { name: 'Realtà B10 registrata' }),
    );
    await waitFor(() =>
      expect(screen.queryByText('Allenamento forza')).toBeNull(),
    );
  });
  it('opens pending Event Objectives through their canonical owner and refreshes after assessment', async () => {
    const objectiveReviewItem = {
      reason_code: 'objective_review',
      subject_kind: 'event',
      subject_ref: '019a45a2-7180-7000-8000-000000000021',
      title: 'Gara',
      summary: 'One or more Objectives are ready for assessment.',
      effective_at: '2026-10-04T12:00:00Z',
      reconciliation_ref: null,
      outcome_ref: null,
      purpose_code: 'objective.review',
      session_ref: null,
      session_timing_material_state_ref: null,
      actions: ['open_objectives'],
    };
    let open = true;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) =>
        Promise.resolve(
          Response.json(
            (typeof input === 'string'
              ? input
              : input instanceof URL
                ? input.href
                : input.url
            ).includes('/resolution-queue')
              ? open
                ? { items: [objectiveReviewItem], count: 1 }
                : { items: [], count: 0 }
              : [],
          ),
        ),
      ),
    );

    const { container } = render(<ContextRail />);
    const panel = container.querySelector<HTMLElement>(
      '[data-home-context="resolution"]',
    );
    if (!panel) throw new Error('Resolution panel absent.');
    await waitFor(() => expect(within(panel).getByText('Gara')).toBeTruthy());
    fireEvent.click(
      within(panel).getByRole('button', { name: 'Valuta obiettivi: Gara' }),
    );
    expect(screen.getByTestId('objective-owner').textContent).toContain(
      `event:${objectiveReviewItem.subject_ref}`,
    );
    open = false;
    fireEvent.click(screen.getByRole('button', { name: 'Obiettivo valutato' }));
    await waitFor(() => expect(within(panel).queryByText('Gara')).toBeNull());
  });
});

it('switches three views and only opens one selected Objective owner', async () => {
  const objectiveItem = {
    objective_ref: '019a45a2-7180-7000-8000-000000000031',
    subject_kind: 'activity',
    subject_ref: '019a45a2-7180-7000-8000-000000000032',
    subject_title: 'Studio inglese',
    label: 'Vocaboli',
    result_kind: 'quantity',
    presentation_order: 1,
    draft_revision: 1,
    draft_updated_at: '2026-10-10T17:00:00Z',
  };
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (uri.includes('/home/chronology-candidates')) {
        const date = new Date(Date.now() - 2 * 86_400_000)
          .toISOString()
          .slice(0, 10);
        return Promise.resolve(
          Response.json({
            items: [
              {
                schedule_ref: '019a45a2-7180-7000-8000-000000000033',
                end_local_at: `${date}T17:00:00`,
                view_date: date,
              },
            ],
            next_end_local_at: null,
            next_schedule_ref: null,
          }),
        );
      }
      if (uri.includes('/timeline/window')) {
        const params = new URL(uri, 'http://localhost').searchParams;
        const date = new Date(Date.now() - 2 * 86_400_000)
          .toISOString()
          .slice(0, 10);
        return Promise.resolve(
          Response.json({
            kind: 'window',
            start_date: params.get('start_date'),
            end_date_exclusive: params.get('end_date_exclusive'),
            effective_zone_id: 'Europe/Rome',
            items: [
              {
                kind: 'scheduled_activity',
                activity_ref: objectiveItem.subject_ref,
                schedule_ref: '019a45a2-7180-7000-8000-000000000033',
                placement_material_state_ref:
                  '019a45a2-7180-7000-8000-000000000034',
                title: 'Studio inglese',
                temporal_form: 'floating_local',
                starts_local_at: `${date}T16:00:00`,
                ends_local_at: `${date}T17:00:00`,
              },
            ],
          }),
        );
      }
      return Promise.resolve(
        Response.json(
          uri.includes('/resolution-queue')
            ? { items: [], count: 0 }
            : uri.includes('/objective-work')
              ? [objectiveItem]
              : [],
        ),
      );
    }),
  );
  render(<ContextRail />);
  fireEvent.click(screen.getByRole('tab', { name: 'Cronologia' }));
  const pastCard = await screen.findByRole('button', {
    name: 'Apri Attività Studio inglese',
  });
  const opened = vi.fn();
  window.addEventListener(PAST_WORK_OPEN, opened, { once: true });
  fireEvent.click(pastCard);
  expect(opened).toHaveBeenCalledOnce();
  expect(
    (
      opened.mock.calls[0]?.[0] as CustomEvent<{
        item: { scheduleRef: string };
      }>
    ).detail.item.scheduleRef,
  ).toBe('019a45a2-7180-7000-8000-000000000033');
  fireEvent.click(screen.getByRole('tab', { name: 'Obiettivi' }));
  await screen.findByText('Vocaboli');
  expect(screen.getByText('Bozza salvata')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Compila obiettivi' }));
  expect(screen.getByTestId('objective-owner').textContent).toContain(
    `activity:${objectiveItem.subject_ref}`,
  );
});

it('removes a past card when its accepted placement moves into the future', async () => {
  let moved = false;
  const date = (offset: number) =>
    new Date(Date.now() + offset * 86_400_000).toISOString().slice(0, 10);
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      if (uri.includes('/home/chronology-candidates')) {
        const placed = date(-2);
        return Promise.resolve(
          Response.json({
            items: moved
              ? []
              : [
                  {
                    schedule_ref: '019a45a2-7180-7000-8000-000000000052',
                    end_local_at: `${placed}T17:00:00`,
                    view_date: placed,
                  },
                ],
            next_end_local_at: null,
            next_schedule_ref: null,
          }),
        );
      }
      if (uri.includes('/timeline/window')) {
        const params = new URL(uri, 'http://localhost').searchParams;
        const placed = moved ? date(2) : date(-2);
        return Promise.resolve(
          Response.json({
            kind: 'window',
            start_date: params.get('start_date'),
            end_date_exclusive: params.get('end_date_exclusive'),
            effective_zone_id: 'Europe/Rome',
            items: [
              {
                kind: 'scheduled_event',
                event_ref: '019a45a2-7180-7000-8000-000000000051',
                schedule_ref: '019a45a2-7180-7000-8000-000000000052',
                placement_material_state_ref:
                  '019a45a2-7180-7000-8000-000000000053',
                title: 'Concerto',
                temporal_form: 'floating_local',
                starts_local_at: `${placed}T16:00:00`,
                ends_local_at: `${placed}T17:00:00`,
              },
            ],
          }),
        );
      }
      return Promise.resolve(
        Response.json(
          uri.includes('/resolution-queue') ? { items: [], count: 0 } : [],
        ),
      );
    }),
  );
  render(<ContextRail />);
  fireEvent.click(screen.getByRole('tab', { name: 'Cronologia' }));
  expect(
    await screen.findByRole('button', { name: 'Apri Evento Concerto' }),
  ).toBeTruthy();
  moved = true;
  invalidateTemporalTimelineRead();
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Apri Evento Concerto' }),
    ).toBeNull(),
  );
});

it('searches past placed cards across cursor pages and refreshes the fixed list', async () => {
  const day = new Date(Date.now() - 2 * 86_400_000).toISOString().slice(0, 10);
  const first = '019a45a2-7180-7000-8000-000000000061';
  const older = '019a45a2-7180-7000-8000-000000000062';
  let removed = false;
  const requests: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) => {
      const uri =
        typeof input === 'string'
          ? input
          : input instanceof URL
            ? input.href
            : input.url;
      requests.push(uri);
      if (uri.includes('/home/chronology-candidates')) {
        const cursor = new URL(uri, 'http://localhost').searchParams.get(
          'before_schedule_ref',
        );
        const items = removed
          ? []
          : [
              {
                schedule_ref: cursor ? older : first,
                end_local_at: `${day}T${cursor ? '10' : '17'}:00:00`,
                view_date: day,
              },
            ];
        return Promise.resolve(
          Response.json({
            items,
            next_end_local_at: !removed && !cursor ? `${day}T17:00:00` : null,
            next_schedule_ref: !removed && !cursor ? first : null,
          }),
        );
      }
      if (uri.includes('/timeline/window')) {
        const params = new URL(uri, 'http://localhost').searchParams;
        return Promise.resolve(
          Response.json({
            kind: 'window',
            start_date: params.get('start_date'),
            end_date_exclusive: params.get('end_date_exclusive'),
            effective_zone_id: 'Europe/Rome',
            items: [
              {
                kind: 'scheduled_event',
                event_ref: first,
                schedule_ref: first,
                placement_material_state_ref: first,
                title: 'Incontro',
                temporal_form: 'floating_local',
                starts_local_at: `${day}T16:00:00`,
                ends_local_at: `${day}T17:00:00`,
              },
              {
                kind: 'scheduled_event',
                event_ref: older,
                schedule_ref: older,
                placement_material_state_ref: older,
                title: 'Concerto speciale',
                temporal_form: 'floating_local',
                starts_local_at: `${day}T09:00:00`,
                ends_local_at: `${day}T10:00:00`,
              },
            ],
          }),
        );
      }
      return Promise.resolve(
        Response.json(
          uri.includes('/resolution-queue') ? { items: [], count: 0 } : [],
        ),
      );
    }),
  );
  render(<ContextRail />);
  fireEvent.click(screen.getByRole('tab', { name: 'Cronologia' }));
  fireEvent.change(
    screen.getByRole('searchbox', { name: 'Cerca nella Cronologia' }),
    {
      target: { value: 'speciale' },
    },
  );
  expect(
    await screen.findByRole('button', {
      name: 'Apri Evento Concerto speciale',
    }),
  ).toBeTruthy();
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Apri Evento Incontro' }),
    ).toBeNull(),
  );
  expect(
    requests.some((uri) => uri.includes(`before_schedule_ref=${first}`)),
  ).toBe(true);
  expect(
    screen.queryByRole('button', { name: 'Mostra precedenti' }),
  ).toBeNull();
  removed = true;
  fireEvent.click(screen.getByRole('button', { name: 'Aggiorna Cronologia' }));
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Apri Evento Concerto speciale' }),
    ).toBeNull(),
  );
  expect(
    screen.getByRole('searchbox', { name: 'Cerca nella Cronologia' }),
  ).toBeTruthy();
});
