import { useCallback } from 'react';

import { createRemoteTemporalResponsibilityDataSource } from '../../../temporal/remote-responsibility-data-source';
import { useTimelineSnapshot } from '../../../temporal/use-timeline-snapshot';

type Participant = Readonly<{
  personRef: string;
  label: string;
  requirement: 'required' | 'optional';
}>;

export function TimelineEventParticipation({
  eventRef,
  occurrenceRef = null,
}: Readonly<{ eventRef: string; occurrenceRef?: string | null }>) {
  const load = useCallback(async (): Promise<readonly Participant[]> => {
    const source = createRemoteTemporalResponsibilityDataSource(
      globalThis.fetch,
    );
    const [participation, people] = await Promise.all([
      occurrenceRef
        ? source.listOccurrenceExpectedParticipation(occurrenceRef)
        : source.listExpectedParticipation(eventRef),
      source.listPersonReferents(),
    ]);
    const labels = new Map(
      people.map((person) => [person.personRef, person.displayLabel]),
    );
    return participation.flatMap((row) => {
      if (row.requirementCode === null) return [];
      return [
        {
          personRef: row.participantPersonRef,
          label: row.participantIsSelf
            ? 'Io'
            : (labels.get(row.participantPersonRef) ??
              'Persona non disponibile'),
          requirement: row.requirementCode,
        },
      ];
    });
  }, [eventRef, occurrenceRef]);
  const snapshot = useTimelineSnapshot(
    occurrenceRef ? `occurrence:${occurrenceRef}` : `event:${eventRef}`,
    load,
    occurrenceRef ? `event:${eventRef}` : undefined,
  );
  const participants = snapshot?.value ?? [];
  const failed = snapshot?.failed ?? false;
  if (!failed && participants.length === 0) return null;
  return (
    <section
      className="timeline-event-modal__participation"
      aria-label="Partecipanti"
    >
      <h4>Partecipanti</h4>
      {failed ? <p role="alert">Partecipanti non disponibili.</p> : null}
      {participants.map((row) => (
        <div key={row.personRef} className="timeline-event-modal__participant">
          <span>{row.label}</span>
          <span>
            {row.requirement === 'required' ? 'Richiesto' : 'Opzionale'}
          </span>
        </div>
      ))}
    </section>
  );
}
