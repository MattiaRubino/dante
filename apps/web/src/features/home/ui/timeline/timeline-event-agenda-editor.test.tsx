import { Temporal } from '@dante/time';
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';

import { i18n } from '../../../../bootstrap/i18n';
import { TemporalCreateEventAgenda } from '../../../temporal-create/ui/temporal-create-event-agenda';
import type { TemporalEventAgendaDataSource } from '../../../temporal/event-data-source';
import { createDeterministicTemporalIdFactory } from '../../../temporal/model';
import { TemporalEventAgendaRemoteError } from '../../../temporal/remote-event-agenda-data-source';
import { TimelineEventAgendaEditor } from './timeline-event-agenda-editor';
import { invalidateTemporalTimelineRead } from '../../../temporal/timeline-invalidation';

const EVENT_REF = '0199a8c0-7e71-7bc0-8ad0-a2f403f5617d';

beforeAll(async () => {
  await i18n.changeLanguage('it');
});

afterEach(() => {
  cleanup();
});

function record(revision: number, agendaParts: readonly string[]) {
  return Object.freeze({
    eventRef: EVENT_REF,
    title: 'Riunione B03-D',
    agendaRevision: revision,
    agendaParts: Object.freeze([...agendaParts]),
    createdAt: Temporal.Instant.from('2026-09-17T18:00:00Z'),
  });
}

describe('B03-D canonical Event Agenda editor', () => {
  it('keeps the refreshed agenda when the initial read resolves afterwards', async () => {
    let finish!: (value: ReturnType<typeof record>) => void;
    const first = new Promise<ReturnType<typeof record>>((resolve) => {
      finish = resolve;
    });
    const loadEvent = vi
      .fn<TemporalEventAgendaDataSource['loadEvent']>()
      .mockReturnValueOnce(first)
      .mockResolvedValueOnce(record(2, ['Punto aggiornato']));
    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{ loadEvent, replaceAgenda: vi.fn() }}
        readOnly
      />,
    );
    await waitFor(() => expect(loadEvent).toHaveBeenCalledOnce());
    act(() => invalidateTemporalTimelineRead());
    await screen.findByText('Punto aggiornato');
    await act(async () => {
      finish(record(1, ['Superato']));
      await first;
    });
    expect(screen.queryByText('Superato')).toBeNull();
    expect(screen.getByText('Punto aggiornato')).toBeTruthy();
  });

  it('hides the add control at capacity and restores it after removing a row', () => {
    const parts = Array.from(
      { length: 100 },
      (_, index) => `Voce ${index + 1}`,
    );
    const onChange = vi.fn();
    render(
      <TemporalCreateEventAgenda parts={parts} onChange={onChange} editStyle />,
    );
    expect(
      screen.queryByRole('button', { name: 'Aggiungi punto alla scaletta' }),
    ).toBeNull();
    fireEvent.click(
      screen.getAllByRole('button', { name: 'Rimuovi punto' })[0]!,
    );
    expect(onChange).toHaveBeenCalledWith(expect.arrayContaining(['Voce 2']));
    cleanup();
    render(
      <TemporalCreateEventAgenda
        parts={parts.slice(1)}
        onChange={onChange}
        editStyle
      />,
    );
    expect(
      screen.getByRole('button', { name: 'Aggiungi punto alla scaletta' }),
    ).toBeTruthy();
  });

  it('presents numbered Scaletta rows without explanatory copy in the Inspector', async () => {
    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{
          loadEvent: () => Promise.resolve(record(0, ['Apertura', 'Domande'])),
          replaceAgenda: vi.fn(),
        }}
        readOnly
      />,
    );
    const section = (await screen.findByText('Apertura')).closest('section');
    expect(section?.classList.contains('is-read-only')).toBe(true);
    expect(
      section?.querySelectorAll('.timeline-event-agenda__position'),
    ).toHaveLength(2);
    expect(
      section?.querySelector('.timeline-event-agenda__list')?.textContent,
    ).toContain('1Apertura');
    expect(
      section?.querySelector('.timeline-event-agenda__list')?.textContent,
    ).toContain('2Domande');
    expect(section?.querySelectorAll('p')).toHaveLength(0);
  });

  it('keeps many long Event agenda points read-only, focusable and fully accessible', async () => {
    const longPart =
      'Presentazione molto lunga del progetto e delle sue decisioni '.repeat(3);
    const parts = Array.from({ length: 8 }, (_, index) =>
      index === 0 ? longPart : `Punto ${index + 1}`,
    );
    const replaceAgenda = vi.fn();
    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{
          loadEvent: () => Promise.resolve(record(1, parts)),
          replaceAgenda,
        }}
        readOnly
      />,
    );
    const name = await screen.findByText(
      (_, element) => element?.getAttribute('title') === longPart,
    );
    expect(name.textContent).toBe(longPart);
    expect(name.getAttribute('title')).toBe(longPart);
    const list = name.closest('ol');
    expect(list?.getAttribute('tabindex')).toBe('0');
    expect(list?.querySelectorAll('li')).toHaveLength(8);
    expect(list?.querySelectorAll('button')).toHaveLength(0);
    expect(replaceAgenda).not.toHaveBeenCalled();
  });

  it('uses the existing Event read to show a description after an empty agenda', async () => {
    const loadEvent = vi.fn<TemporalEventAgendaDataSource['loadEvent']>(() =>
      Promise.resolve({
        ...record(0, []),
        description: 'Preparare il materiale.',
      }),
    );
    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{ loadEvent, replaceAgenda: vi.fn() }}
        hideWhenEmpty
        showDescription
      />,
    );
    expect(
      (await screen.findByRole('region', { name: 'Descrizione' })).textContent,
    ).toContain('Preparare il materiale.');
    expect(screen.queryByText('Scaletta')).toBeNull();
    expect(loadEvent).toHaveBeenCalledOnce();
  });

  it.each([{ parts: ['Apertura'] }, { parts: [] as string[] }])(
    'places the Inspector Area between an agenda with $parts and its description',
    async ({ parts }) => {
      const loadEvent = vi.fn<TemporalEventAgendaDataSource['loadEvent']>(() =>
        Promise.resolve({ ...record(0, parts), description: 'Materiale.' }),
      );
      render(
        <TimelineEventAgendaEditor
          eventRef={EVENT_REF}
          dataSource={{ loadEvent, replaceAgenda: vi.fn() }}
          readOnly
          hideWhenEmpty
          showDescription
          afterAgenda={<section aria-label="Area">Lavoro</section>}
        />,
      );
      const description = await screen.findByRole('region', {
        name: 'Descrizione',
      });
      const area = screen.getByRole('region', { name: 'Area' });
      const agenda = screen.queryByText('Apertura')?.closest('section') ?? null;
      if (parts.length) {
        expect(agenda).toBeTruthy();
        expect(
          agenda!.compareDocumentPosition(area) &
            Node.DOCUMENT_POSITION_FOLLOWING,
        ).toBeTruthy();
      } else {
        expect(agenda).toBeNull();
      }
      expect(
        area.compareDocumentPosition(description) &
          Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
      expect(loadEvent).toHaveBeenCalledOnce();
    },
  );

  it('renders the Event description in the final Inspector slot without rereading the Event', async () => {
    const descriptionTarget = document.createElement('div');
    document.body.append(descriptionTarget);
    const loadEvent = vi.fn<TemporalEventAgendaDataSource['loadEvent']>(() =>
      Promise.resolve({
        ...record(0, ['Apertura']),
        description: 'Preparare il materiale.',
      }),
    );
    try {
      render(
        <TimelineEventAgendaEditor
          eventRef={EVENT_REF}
          dataSource={{ loadEvent, replaceAgenda: vi.fn() }}
          readOnly
          showDescription
          descriptionTarget={descriptionTarget}
        />,
      );
      const description = await screen.findByRole('region', {
        name: 'Descrizione',
      });
      expect(description.parentElement).toBe(descriptionTarget);
      expect(description.textContent).toContain('Preparare il materiale.');
      expect(description.firstElementChild?.textContent).toBe('Descrizione');
      expect(
        description.querySelector('.timeline-event-modal__description-body')
          ?.textContent,
      ).toBe('Preparare il materiale.');
      expect(loadEvent).toHaveBeenCalledOnce();
    } finally {
      descriptionTarget.remove();
    }
  });

  it('reads backend truth and persists add, explicit edit, reorder and remove through CAS', async () => {
    let serverRevision = 0;
    let serverParts: readonly string[] = ['Apertura', 'Decisione'];
    const loadEvent = vi.fn<TemporalEventAgendaDataSource['loadEvent']>(() =>
      Promise.resolve(record(serverRevision, serverParts)),
    );
    const replaceAgenda = vi.fn<TemporalEventAgendaDataSource['replaceAgenda']>(
      (request) => {
        expect(request.eventRef).toBe(EVENT_REF);
        expect(request.expectedRevision).toBe(serverRevision);
        serverRevision += 1;
        serverParts = [...request.agendaParts];
        return Promise.resolve({
          eventRef: EVENT_REF,
          agendaRevision: serverRevision,
          agendaParts: serverParts,
          replayed: false,
        });
      },
    );

    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{ loadEvent, replaceAgenda }}
        ids={createDeterministicTemporalIdFactory('b03-d-agenda')}
      />,
    );

    expect(
      await screen.findByRole('button', { name: 'Apertura' }),
    ).toBeTruthy();
    expect(loadEvent).toHaveBeenCalledTimes(1);

    const newItem = screen.getByRole('textbox', {
      name: /^Nuov[ao] (?:punto scaletta|voce agenda)$/i,
    });
    fireEvent.change(newItem, { target: { value: 'Chiusura' } });
    fireEvent.click(
      screen.getByRole('button', { name: /^Aggiungi (?:punto|voce)$/ }),
    );
    await waitFor(() => expect(replaceAgenda).toHaveBeenCalledTimes(1));
    expect(replaceAgenda.mock.calls[0]?.[0]).toMatchObject({
      operationId: 'b03-d-agenda:operation:1',
      expectedRevision: 0,
      agendaParts: ['Apertura', 'Decisione', 'Chiusura'],
    });
    expect(
      await screen.findByRole('button', { name: 'Chiusura' }),
    ).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Decisione' }));
    let editor = screen.getByRole('textbox', {
      name: /^(?:Punto scaletta|Voce agenda) 2$/i,
    });
    fireEvent.change(editor, { target: { value: 'Da annullare' } });
    fireEvent.click(screen.getByRole('button', { name: 'Annulla' }));
    expect(replaceAgenda).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Decisione' })).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Decisione' }));
    editor = screen.getByRole('textbox', {
      name: /^(?:Punto scaletta|Voce agenda) 2$/i,
    });
    fireEvent.change(editor, { target: { value: 'Decisione finale' } });
    fireEvent.click(screen.getByRole('button', { name: 'Salva' }));
    await waitFor(() => expect(replaceAgenda).toHaveBeenCalledTimes(2));
    expect(replaceAgenda.mock.calls[1]?.[0]).toMatchObject({
      operationId: 'b03-d-agenda:operation:2',
      expectedRevision: 1,
      agendaParts: ['Apertura', 'Decisione finale', 'Chiusura'],
    });

    fireEvent.click(
      screen.getByRole('button', { name: /^Sposta (?:punto|voce) 3 su$/ }),
    );
    await waitFor(() => expect(replaceAgenda).toHaveBeenCalledTimes(3));
    expect(replaceAgenda.mock.calls[2]?.[0]).toMatchObject({
      expectedRevision: 2,
      agendaParts: ['Apertura', 'Chiusura', 'Decisione finale'],
    });

    fireEvent.click(
      screen.getByRole('button', { name: /^Rimuovi (?:punto|voce) 2$/ }),
    );
    await waitFor(() => expect(replaceAgenda).toHaveBeenCalledTimes(4));
    expect(replaceAgenda.mock.calls[3]?.[0]).toMatchObject({
      expectedRevision: 3,
      agendaParts: ['Apertura', 'Decisione finale'],
    });
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Chiusura' })).toBeNull(),
    );
  });

  it('fails closed on stale revision and reloads authoritative Agenda truth', async () => {
    const loadEvent = vi
      .fn<TemporalEventAgendaDataSource['loadEvent']>()
      .mockResolvedValueOnce(record(2, ['Locale']))
      .mockResolvedValueOnce(record(3, ['Remoto']));
    const replaceAgenda = vi.fn<TemporalEventAgendaDataSource['replaceAgenda']>(
      () =>
        Promise.reject(
          new TemporalEventAgendaRemoteError(
            'http',
            'conflict',
            409,
            'temporal.event.agenda_revision_conflict',
          ),
        ),
    );

    render(
      <TimelineEventAgendaEditor
        eventRef={EVENT_REF}
        dataSource={{ loadEvent, replaceAgenda }}
        ids={createDeterministicTemporalIdFactory('b03-d-conflict')}
      />,
    );

    expect(await screen.findByRole('button', { name: 'Locale' })).toBeTruthy();
    fireEvent.click(
      screen.getByRole('button', { name: /^Rimuovi (?:punto|voce) 1$/ }),
    );

    await waitFor(() => expect(loadEvent).toHaveBeenCalledTimes(2));
    expect(await screen.findByRole('button', { name: 'Remoto' })).toBeTruthy();
    expect(screen.getByRole('status').textContent).toMatch(
      /è cambiata altrove\. È stata ricaricata la versione corrente senza sovrascrivere nulla\./,
    );
  });
});
