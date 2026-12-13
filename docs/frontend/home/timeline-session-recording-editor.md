# Editor delle registrazioni delle Sessioni

**Stato:** riferimento tecnico corrente della candidata Timeline.

## Contratto ufficiale unico

Le regole complete sono consolidate nel
[contratto operativo Activity e Session](../../domain/decisions/activity-session-operational-lifecycle-v2.md):
identità, disponibilità live, registrazione retroattiva, intervalli e pause,
gerarchia e ripresa, Non registrata/Non svolta, correzioni, eliminazioni,
Annulla/Salva, limiti, fusi e DST, protezioni del piano, ricorrenze e Da verificare.
Questo riferimento indica proprietari tecnici e API; non introduce una seconda
versione del comportamento né richiede di ricostruirlo da vecchi emendamenti.

## Entrate e componenti

| Superficie | Proprietario |
| --- | --- |
| Inspector Activity → Registrazioni delle Sessioni | `ActivitySessionRecordingEditor`. |
| Da verificare → Registra, titolo, card o tastiera | Il medesimo editor, intera Activity e fuso della Timeline. |
| Modifica Activity → Elimina registrazione | `ActivityEditPanel`, bozza della sua transazione atomic-edit. |
| Da verificare → Non svolta rapido | `ActivityReviewCard` e `recordSessionNotPerformed`; comando esplicito immediato con rilettura. |
| Sessioni live | `TimelineSessionPanel`, `useSessionPanel` e capability runtime esistenti. |

Il trigger dell’Inspector usa struttura e tentativi anche se una lettura non è
disponibile. Il fetch specifico dell’editor parte solo all’apertura. Una lettura
fallita mostra l’errore dentro il pannello e non autorizza timing inventato.
L’editor conserva la propria identità di montaggio se la card viene filtrata o risolta.

## Contratto HTTP e persistenza

Rotte relative a `/api/v1/temporal`. Letture self-scoped; scritture con
l’autenticazione, CSRF e i rifiuti canonici esistenti.

| Operazione | Rotta / contenuto |
| --- | --- |
| Configurazione e assenze correnti | `GET /activities/{ref}/children`. Definizioni main/named, piano accettato, Non svolta. |
| Tentativi correnti | `GET /activities/{ref}/sessions`; dettaglio temporale con pause in `GET /activities/{ref}/sessions/editor`. |
| Anteprima eliminazione | `GET /activities/{ref}/session-impact`; fingerprint legacy dei tentativi e `recording_fingerprint` completo, inclusi esiti e timestamp. |
| Save registrazioni | `POST /activities/{ref}/sessions/editor/batch`: comandi timing, `not_performed`, `reopen_not_performed`, `outcome_operation_id`, eventuali `deletions`. |
| Save Modifica Activity | `PUT /activities/{ref}/atomic-edit`: modifiche Activity e `session_deletions`, con `operation_id` stabile. |
| Conferma azione rapida | `GET /activities/{ref}/sessions/not-performed` prima del refresh della coda. |
| Da verificare | `GET /resolution-queue`; proiezione senza scritture. |

ScheduleRef identifica la configurazione; SessionRef il tentativo; MaterialStateRef
la revisione temporale. Il client converte orari locali in istanti prima del batch
e i vuoti tra parti attive in `pause_ranges`. Il server ordina le nuove scritture
main prima delle secondarie e controlla il contenimento finale; per cancellazioni
esplicite ordina secondarie prima delle principali. Il singolo Save è SERIALIZABLE
e atomico. Nessun popup nei due editor chiama la vecchia cancellazione immediata
o la riapertura standalone.

La ricevuta del batch/atomic-edit con eliminazioni conserva l’impronta dell’intera
richiesta e la risposta accettata. Retry identico restituisce quella risposta;
riutilizzo con un intento diverso viene rifiutato. Il token completo rileva anche
una dichiarazione Non svolta riscritta sullo stesso target. Il server protegge
owner, stato corrente, dipendenze Actual e gerarchia. La UI verifica ricevute,
esiti e rimozioni tramite rilettura prima di cancellare la bozza.

Le capability singole restano disponibili per compatibilità e hanno test propri;
non sono residui da eliminare perché l’editor usa un batch. Il client API/OpenAPI
è generato e non si modifica a mano. Le revisioni applicate 193–196 restano
immutabili; la descrizione fisica è nel
[riferimento database](../../database/timeline-temporal-operational.md) e nel Dictionary.
La conversione a una nuova ricorrenza è una capability distinta: non si combina
con eliminazioni pendenti. Gli ambiti di serie non propagano rimozioni fattuali
della singola istanza. Questo limite corrente è esplicito nel contratto.

## Proprietari di test e stato della prova

| Confine | Test esistente |
| --- | --- |
| Limiti e parti attive | `session-recording-time-rules.test.ts`. |
| Bozze, input, gerarchia, stati, scarto e rilettura | `activity-session-recording-editor.test.tsx`. |
| Modifica, protezioni e popup | `activity-inspector-actions.test.tsx`. |
| Trasporto e comandi condivisi | `remote-activity-inspector.test.ts`, `remote-activity-edit-settings.test.ts`. |
| Ricerca, gerarchia e risoluzione parziale della coda | `context-rail.test.tsx`; geometria in `e2e/home-structure.spec.ts`. |
| Ammissione temporale senza fatti inventati | Backend `test_session_panel.py`, `unit/temporal/test_unstarted_session_review.py`. |
| PostgreSQL atomico, rollback, replay, owner e pause | Integrazione `test_session_recording_editor.py`, `test_activity_replan.py`, `test_session_hierarchy.py` e `test_session_panel.py`. |
| Browser autenticato → API → PostgreSQL → rilettura | Sette percorsi di `e2e/auth/temporal-session-recording-editor.spec.ts`. |

Prova dell’owner su **c13c35e0e**, 13 dicembre 2026: **35 controlli PostgreSQL PASS**
nei quattro moduli richiesti, inclusi entrambi i cataloghi; **7/7 Chromium PASS in
1,4 min**, un worker e PostgreSQL temporaneo 18.6. Build 430 ms e budget bundle
PASS. Fonte: `Markdown incollato(20261213-110459).md`. Non è il gate completo,
una prova separata di upgrade produttivo con dati o accettazione visiva manuale.
La cronologia per SHA e gli errori intermedi restano nel
[ledger esistente](../../workstreams/timeline-temporal-operational-map.md).
Una successiva espansione dei test richiede nuove esecuzioni sul proprio sorgente.
