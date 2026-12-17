import { createWebFetch } from '../../platform/api/web-fetch';
import {
  withTemporalOccurrenceInventoryFence,
  type TemporalOccurrenceInventoryReviewLease,
} from './temporal-occurrence-inventory-fence';
import {
  invalidateDeletedActivitySeries,
  invalidateDeletedTemporalSubject,
  invalidateTemporalPlanningRead,
  invalidateTemporalTimelineRead,
} from './timeline-invalidation';

export type TemporalHardDeletionScope =
  | 'activity_instance'
  | 'activity_series'
  | 'event_once'
  | 'event_instance'
  | 'event_series';

export type EventDeletionOccurrenceChoice = Readonly<{
  occurrenceRef: string;
  scheduleRef: string | null;
  displayLabel: string;
}>;

export type TemporalHardDeletionPreview = Readonly<{
  requestedRef: string;
  scope: TemporalHardDeletionScope;
  fingerprint: string;
}>;

function record(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('Risposta di eliminazione non valida.');
  }
  return value as Record<string, unknown>;
}

export function createRemoteTemporalHardDeletion(
  fetchFn: typeof globalThis.fetch = globalThis.fetch,
) {
  const request = createWebFetch(fetchFn);
  const url = (ref: string) =>
    `/api/v1/temporal/hard-deletion/${encodeURIComponent(ref)}`;

  return Object.freeze({
    async eventOccurrences(
      eventRef: string,
    ): Promise<readonly EventDeletionOccurrenceChoice[]> {
      const response = await request(
        `/api/v1/temporal/events/${encodeURIComponent(eventRef)}/deletion-occurrences`,
      );
      if (!response.ok) {
        throw new Error('Non è possibile verificare le istanze Event.');
      }
      const payload: unknown = await response.json();
      if (!Array.isArray(payload)) {
        throw new Error('Elenco Occurrence Event non valido.');
      }
      return payload.map((item: unknown) => {
        const data = record(item);
        if (
          typeof data.occurrence_ref !== 'string' ||
          typeof data.display_label !== 'string' ||
          (data.schedule_ref !== null && typeof data.schedule_ref !== 'string')
        ) {
          throw new Error('Identità Occurrence Event non valida.');
        }
        return {
          occurrenceRef: data.occurrence_ref,
          scheduleRef: data.schedule_ref,
          displayLabel: data.display_label,
        };
      });
    },
    async preview(
      ref: string,
      scope: TemporalHardDeletionScope,
    ): Promise<TemporalHardDeletionPreview> {
      const response = await request(
        `${url(ref)}/preview?scope=${encodeURIComponent(scope)}`,
      );
      if (!response.ok) {
        throw new Error(
          response.status === 404
            ? 'L’istanza o la serie non è più disponibile.'
            : 'Non è stato possibile verificare i dati collegati.',
        );
      }
      const value = record(await response.json());
      if (
        value.requested_ref !== ref ||
        value.scope !== scope ||
        typeof value.fingerprint !== 'string' ||
        !/^[a-f0-9]{64}$/.test(value.fingerprint)
      ) {
        throw new Error('Identità o versione della cancellazione non valida.');
      }
      return { requestedRef: ref, scope, fingerprint: value.fingerprint };
    },
    async deleteConfirmed(
      preview: TemporalHardDeletionPreview,
      lease?: TemporalOccurrenceInventoryReviewLease,
    ): Promise<void> {
      const operation = async () => {
        const authResponse = await request('/api/v1/auth/session');
        const auth = record(await authResponse.json());
        if (
          !authResponse.ok ||
          auth.authenticated !== true ||
          typeof auth.csrf_token !== 'string' ||
          !auth.csrf_token
        ) {
          throw new Error('Sessione non autenticata.');
        }
        const response = await request(url(preview.requestedRef), {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
            'X-Dante-CSRF': auth.csrf_token,
          },
          body: JSON.stringify({
            scope: preview.scope,
            expected_fingerprint: preview.fingerprint,
          }),
        });
        if (!response.ok) {
          throw new Error(
            response.status === 409
              ? 'La serie o le sue istanze sono cambiate. Ricarica prima di eliminare.'
              : response.status === 404
                ? 'L’elemento non esiste più o non è disponibile.'
                : 'Eliminazione non riuscita: nessuna cancellazione parziale accettata.',
          );
        }
        const accepted = record(await response.json());
        if (
          accepted.requested_ref !== preview.requestedRef ||
          accepted.scope !== preview.scope ||
          typeof accepted.deleted_rows !== 'number' ||
          !Number.isSafeInteger(accepted.deleted_rows) ||
          accepted.deleted_rows < 1
        ) {
          throw new Error(
            'Conferma eliminazione non coerente con la selezione.',
          );
        }
        // The Inspector targets the Event for a whole series. Removing
        // just one occurrence must still refresh the shared Event.
        if (
          preview.scope === 'event_once' ||
          preview.scope === 'event_series'
        ) {
          invalidateDeletedTemporalSubject('event', preview.requestedRef);
        } else if (preview.scope === 'activity_series') {
          invalidateDeletedActivitySeries();
        } else if (preview.scope === 'activity_instance') {
          // A materialized Activity has its own identity, unlike a shared Event.
          invalidateDeletedTemporalSubject('activity', preview.requestedRef);
        } else {
          invalidateTemporalTimelineRead();
          invalidateTemporalPlanningRead();
        }
      };
      return lease
        ? lease.run(operation)
        : withTemporalOccurrenceInventoryFence(operation);
    },
  });
}
