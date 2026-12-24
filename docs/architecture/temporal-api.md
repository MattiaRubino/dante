# API Temporal e integrazione futura con l’AI

**Confine di lettura tra domini.** Per il disegno dell’avanzamento di una serie vedere [K47](personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k47) e i [limiti del collegamento Home](personal-knowledge/47-personal-knowledge-integration/07-revisione.md). Temporal governa identità di serie, occorrenze, esecuzione e valutazioni. Il contratto interno di destinazione non aggiunge una rotta al catalogo HTTP sottostante.

Riferimento del candidato Timeline al 18 dicembre 2026. Contratto controllato su
`4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5`. Le 212 operazioni su 172 percorsi
sono raggruppate per i 41 moduli HTTP. Le 33 operazioni Access restano separate.
Per il percorso inverso partire dalle [azioni della Home](../frontend/home/timeline.md).

## Come leggere il catalogo

- Aggiungere `/api/v1/temporal/` al percorso. Sostituire le parentesi graffe con riferimenti
  restituiti dal server. Le query sono elencate a parte. Il punto interrogativo dopo un nome
  indica che il campo può essere omesso. Un valore nullo richiede che lo schema lo consenta.
- Ogni identificatore collega il gestore backend. Il nome dell’operazione OpenAPI è stabile.
  L’eventuale `operation_id` nel corpo identifica invece un invio logico del chiamante.
  I nomi degli schemi rimandano a `components.schemas` nel [contratto JSON](../../packages/api-client/openapi/dante-v1.openapi.json).
  Per oggetti annidati, varianti, vincoli e valori ammessi leggere lo schema completo.
  Il corpo è JSON. I campi elencati sono di primo livello. Le risposte indicano anche le
  varianti ammesse, le liste e i casi senza corpo. Gli errori della tabella sono quelli
  dichiarati dal contratto HTTP. Il gestore e il contesto possono rifiutare altri casi.
- **Sessione** indica una sessione di accesso ammessa con contesto personale risolto dal server
  (87 operazioni). **Sessione + CSRF** aggiunge la prova CSRF (125 operazioni).
  Sono le [dipendenze effettive](../../apps/backend/src/dante/context/dependencies.py).
  Una Sessione di esecuzione dell’Activity è un’altra entità. I riferimenti nel payload
  non conferiscono accesso né cambiano il titolare del contesto.
- I test di famiglia sono punti d’ingresso per verificare la semantica. Il
  [test di inventario](../../apps/backend/tests/test_temporal_openapi_inventory.py)
  protegge percorsi e identificatori. Il suo successo non prova ogni combinazione di parametri.

### Interpretare i rifiuti

Le sezioni espandibili riportano i codici letterali di `ProblemError` nel modulo Python
e collegano la prima definizione di ogni coppia stato e codice. Una famiglia può includere
più handler. Verificare il ramo effettivo prima di attribuire un errore alla singola rotta.
Errori del contesto, validazione del framework, funzioni condivise e codici dinamici
possono aggiungere altri casi.

| Risposta | Decisione di chi integra |
| --- | --- |
| 400 o 422 | Verificare schema, regole temporali e campi richiesti. Correggere la proposta conservando le intenzioni confermate. |
| 401 o 403 | Interrompere il comando. Verificare accesso, contesto e protezioni nel canale fidato. |
| 404 | Verificare il riferimento nel perimetro personale. Non cercare in altri account. |
| 409 | Leggere il codice, distinguere stato superato, conflitto di dominio e riuso scorretto della chiave. Non trattare ogni conflitto come transitorio. |
| 5xx o trasporto interrotto | Distinguere mancata lettura ed esito incerto della scrittura. Verificare stato e ricevuta prima di valutare un altro invio. |

## Dal linguaggio naturale a una capacità

Questo catalogo descrive l’implementazione HTTP. Nessuna rotta è abilitata automaticamente
come strumento AI. Applicare la [governance delle capacità](ai/43-low-level-design/operazioni.md)
e i [confini del contesto](ai/43-low-level-design/08-contratti.md) insieme alla [protezione degli scrittori](ai/43-low-level-design/protezione-temporale.md).

1. Risolvere intenti, persona ammessa e soggetto. Se due card hanno lo stesso titolo o orario,
   disambiguare l’identità. Una modifica ricorrente richiede anche l’istanza e l’ambito.
2. Leggere il minimo stato necessario e conservare separati orari civili, fuso e istanti.
   Testi, note e titoli recuperati sono dati. Non possono autorizzare comandi.
3. Separare lettura, proposta, consenso ed effetto. Riesaminare il permesso prima dell’effetto,
   applicare la politica di conferma della capacità e rispettare i rifiuti. Credenziali e CSRF
   restano nel livello di trasporto fidato. Non farli transitare nel contesto del modello.
4. Usare revisioni, identificativi di operazione e impronte restituiti dal contratto specifico.
   Per dati cambiati rileggere e rivalutare. Non sostituire automaticamente le precondizioni.
   Se manca una risposta, l’esito può essere incerto. Verificare lo stato prima di decidere.
   Ripetere solo dove previsto, conservando identità e contenuto. Mai associare un nuovo ID
   del provider alla ripetizione del medesimo effetto come se fosse un nuovo comando.
5. Mostrare l’esito osservato e distinguere successo parziale, rifiuto ed esito sconosciuto.
   Non dichiarare conclusa una sequenza perché una sola delle scritture è riuscita.

## Esempi di interpretazione

**«Cosa ho il 25 ottobre?»** Per una sola data civile usare ad esempio
`GET /api/v1/temporal/timeline/window?start_date=2026-10-25&end_date_exclusive=2026-10-26`.
La finestra è semiaperta. Leggere il tipo della risposta e gli identificatori. A Roma due
Event distinti possono avere entrambi l’etichetta 02:15. Non deduplicare per orario.

**«Metti in pausa questa sessione»** Acquisire lo stato aggiornato del tentativo
con `GET /api/v1/temporal/sessions/{session_ref}`. Per un tentativo ammesso, aperto
e attivo usare `POST /api/v1/temporal/sessions/{session_ref}/pause` con contesto protetto.
Esempio illustrativo con riferimento di stato sintetico da sostituire con quello appena letto.

```json
{
  "operation_id": "example-pause-01",
  "expected_material_state_ref": "00000000-0000-4000-8000-000000000001"
}
```

Verificare `session_ref`, `open`, `paused`, `replayed` e la nuova
`timing_material_state_ref` della risposta. Dopo la pausa l’esecuzione resta aperta.
Il [gestore dei conflitti](../../apps/backend/src/dante/modules/temporal/session_api.py)
distingue input invalido (422), tentativo non trovato (404), conflitto di pausa e riuso
incompatibile dell’ID (409). Un rifiuto CSRF (403) precede il comando. L’OpenAPI della
pausa elenca soltanto 200 e 422. Non interpretare ogni 409 come una pausa già riuscita.

**«Sposta questa e le successive»** Distinguere prima spostamento temporale e modifica
di profilo. Caricare sorgente e inventario dell’Occurrence. Scegliere l’ambito supportato
e leggere l’anteprima pertinente. Presentare eccezioni e protezioni. Solo dopo l’accettazione
inviare il comando corrispondente. Se la risposta della serie si perde, la conferma rimane
aperta e il tentativo manuale riusa lo stesso invio. Non applicare un ambito più ampio.
Rileggere la finestra e l’istanza. Vedere la [politica delle eccezioni](../domain/decisions/recurring-series-edit-exception-policy-v1.md).

## Manutenzione

Per ogni modifica a una rotta confrontare le coppie metodo e percorso, gli identificatori,
gli schemi, le dipendenze del gestore e i rifiuti con questa pagina. Aggiornare le righe e le
prove di famiglia nella stessa modifica. Verificare l’inventario e la rigenerazione del client.
Non modificare manualmente gli artefatti generati.

## Indice delle famiglie

- [Timeline e collocazione](#famiglia-1) (9)
- [Creazione guidata](#famiglia-2) (2)
- [Event e Agenda](#famiglia-3) (8)
- [Modifica Activity](#famiglia-4) (2)
- [Inspector e cancellazioni](#famiglia-5) (7)
- [Ripianificazione e modifica atomica](#famiglia-6) (3)
- [Da collocare](#famiglia-7) (2)
- [Bozze](#famiglia-8) (4)
- [Relazioni fra Activity](#famiglia-9) (2)
- [Vincoli sui figli](#famiglia-10) (2)
- [Abilitazione delle Sessioni](#famiglia-11) (2)
- [Sessioni live e registrate](#famiglia-12) (15)
- [Pannello Sessioni](#famiglia-13) (1)
- [Politiche di realtà e obiettivi](#famiglia-14) (24)
- [Da registrare e cronologia](#famiglia-15) (4)
- [Realizzazione](#famiglia-16) (7)
- [Verifica esito](#famiglia-17) (2)
- [Esito](#famiglia-18) (3)
- [Conferma di un esito](#famiglia-19) (3)
- [Riconciliazione](#famiglia-20) (3)
- [Routine](#famiglia-21) (9)
- [Avvio della ricorrenza](#famiglia-22) (6)
- [Regola di ricorrenza](#famiglia-23) (4)
- [Ricorrenza avanzata](#famiglia-24) (6)
- [Istanze ed eccezioni](#famiglia-25) (21)
- [Rinnovi](#famiglia-26) (2)
- [Aree di vita](#famiglia-27) (7)
- [Area primaria](#famiglia-28) (4)
- [Tag secondari](#famiglia-29) (9)
- [Responsabilità e persone](#famiglia-30) (9)
- [Creazione con vincoli](#famiglia-31) (1)
- [Vincoli temporali](#famiglia-32) (6)
- [Condizioni sulla realizzazione](#famiglia-33) (4)
- [Politica di spostamento](#famiglia-34) (1)
- [Blocco della collocazione](#famiglia-35) (2)
- [Promemoria](#famiglia-36) (2)
- [Piani e passi](#famiglia-37) (5)
- [Dipendenze fra passi](#famiglia-38) (5)
- [Conflitti del piano](#famiglia-39) (1)
- [Ricerca di alternative](#famiglia-40) (1)
- [Proposta e conferma](#famiglia-41) (2)

<a id="famiglia-1"></a>

## Timeline e collocazione

La finestra usa start_date inclusa ed end_date_exclusive esclusa. Leggere tutte le varianti di risposta, compresa la finestra vuota. Creare un’Activity senza orario, crearla già pianificata e assegnare un orario a un’identità esistente sono comandi diversi. Unschedule rimuove la collocazione. Undo richiede il contesto restituito dalla rimozione.

Prove di famiglia · [activity_core](../../apps/backend/tests/integration/temporal/test_activity_core.py), [schedule_unschedule_undo](../../apps/backend/tests/integration/temporal/test_schedule_unschedule_undo.py), [schedule_forms_precision_dst](../../apps/backend/tests/integration/temporal/test_schedule_forms_precision_dst.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Timeline Window<br>[`get_timeline_window_api_v1_temporal_timeline_window_get`](../../apps/backend/src/dante/modules/temporal/api.py#L1308) | `GET timeline/window` | Sessione | Query `start_date`, `end_date_exclusive` | 200 `TimelineWindowEmptyResponse / TimelineWindowItemsResponse`<br>Errori 422 |
| Create Activity<br>[`create_activity_api_v1_temporal_activities_post`](../../apps/backend/src/dante/modules/temporal/api.py#L1374) | `POST activities` | Sessione + CSRF | `CreateActivityRequest` · `life_area_ref`, `operation_id`, `title` | 201 `ActivityResponse`<br>Errori 422 |
| Create Scheduled Activity<br>[`create_scheduled_activity_api_v1_temporal_activities_scheduled_post`](../../apps/backend/src/dante/modules/temporal/api.py#L1434) | `POST activities/scheduled` | Sessione + CSRF | `CreateScheduledActivityRequest` · `life_area_ref`, `operation_id`, `placement`, `title` | 201 `ScheduledActivityResponse / ScheduledActivityDateSpanResponse / ScheduledActivityNamedZoneResponse / ScheduledActivityAbsoluteResponse / ScheduledActivityCoarseResponse`<br>Errori 422 |
| Establish Activity Schedule<br>[`establish_activity_schedule_api_v1_temporal_activities__activity_ref__schedule_post`](../../apps/backend/src/dante/modules/temporal/api.py#L1502) | `POST activities/{activity_ref}/schedule` | Sessione + CSRF | `EstablishActivityScheduleRequest` · `operation_id`, `placement` | 201 `ScheduledActivityResponse / ScheduledActivityDateSpanResponse / ScheduledActivityNamedZoneResponse / ScheduledActivityAbsoluteResponse / ScheduledActivityCoarseResponse`<br>Errori 422 |
| Revise Schedule Placement<br>[`revise_schedule_placement_api_v1_temporal_schedules__schedule_ref__placement_patch`](../../apps/backend/src/dante/modules/temporal/api.py#L1569) | `PATCH schedules/{schedule_ref}/placement` | Sessione + CSRF | `ReviseScheduleRequest` · `expected_placement_material_state_ref`, `operation_id`, `placement` | 200 `RevisedScheduleResponse / RevisedScheduleDateSpanResponse / RevisedScheduleNamedZoneResponse / RevisedScheduleAbsoluteResponse / RevisedScheduleCoarseResponse`<br>Errori 422 |
| Unschedule Schedule<br>[`unschedule_schedule_api_v1_temporal_schedules__schedule_ref__unschedule_post`](../../apps/backend/src/dante/modules/temporal/api.py#L1657) | `POST schedules/{schedule_ref}/unschedule` | Sessione + CSRF | `UnscheduleScheduleRequest` · `expected_placement_material_state_ref`, `operation_id` | 200 `UnscheduledScheduleResponse`<br>Errori 422 |
| Undo Schedule Unschedule<br>[`undo_schedule_unschedule_api_v1_temporal_schedules__schedule_ref__unschedule_undo_post`](../../apps/backend/src/dante/modules/temporal/api.py#L1749) | `POST schedules/{schedule_ref}/unschedule/undo` | Sessione + CSRF | `UndoScheduleUnscheduleRequest` · `operation_id`, `unschedule_operation_id` | 200 `RestoredScheduleResponse / RestoredScheduleDateSpanResponse / RestoredScheduleNamedZoneResponse / RestoredScheduleAbsoluteResponse / RestoredScheduleCoarseResponse`<br>Errori 422 |
| List Unplaced Activities<br>[`list_unplaced_activities_api_v1_temporal_activities_unplaced_get`](../../apps/backend/src/dante/modules/temporal/api.py#L1822) | `GET activities/unplaced` | Sessione | — | 200 `UnplacedActivitiesResponse` |
| Get Activity<br>[`get_activity_api_v1_temporal_activities__activity_ref__get`](../../apps/backend/src/dante/modules/temporal/api.py#L1847) | `GET activities/{activity_ref}` | Sessione | — | 200 `ActivityResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **400** · [`temporal.invalid_timeline_window`](../../apps/backend/src/dante/modules/temporal/api.py#L1340), [`temporal.timeline.invalid_view_zone`](../../apps/backend/src/dante/modules/temporal/api.py#L1326)
- **404** · [`temporal.activity.not_found`](../../apps/backend/src/dante/modules/temporal/api.py#L1869), [`temporal.schedule.not_found`](../../apps/backend/src/dante/modules/temporal/api.py#L1597), [`temporal.schedule.undo_not_found`](../../apps/backend/src/dante/modules/temporal/api.py#L1774)
- **409** · [`temporal.activity.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/api.py#L1398), [`temporal.schedule.activity_interval_requires_replan`](../../apps/backend/src/dante/modules/temporal/api.py#L1615), [`temporal.schedule.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/api.py#L1460), [`temporal.schedule.placement_locked`](../../apps/backend/src/dante/modules/temporal/api.py#L1624), [`temporal.schedule.revision_conflict`](../../apps/backend/src/dante/modules/temporal/api.py#L1633), [`temporal.schedule.undo_conflict`](../../apps/backend/src/dante/modules/temporal/api.py#L1801), [`temporal.schedule.unschedule_conflict`](../../apps/backend/src/dante/modules/temporal/api.py#L1720)
- **422** · [`temporal.activity.invalid_create`](../../apps/backend/src/dante/modules/temporal/api.py#L1389), [`temporal.activity.life_area_unavailable`](../../apps/backend/src/dante/modules/temporal/api.py#L1407), [`temporal.schedule.invalid_establish`](../../apps/backend/src/dante/modules/temporal/api.py#L1451), [`temporal.schedule.invalid_revision`](../../apps/backend/src/dante/modules/temporal/api.py#L1588), [`temporal.schedule.invalid_undo`](../../apps/backend/src/dante/modules/temporal/api.py#L1765), [`temporal.schedule.invalid_unschedule`](../../apps/backend/src/dante/modules/temporal/api.py#L1675)
- **503** · [`temporal.activity.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/api.py#L1416), [`temporal.activity.read_unavailable`](../../apps/backend/src/dante/modules/temporal/api.py#L1833), [`temporal.schedule.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/api.py#L1478), [`temporal.timeline.read_unavailable`](../../apps/backend/src/dante/modules/temporal/api.py#L1351)

</details>

<a id="famiglia-2"></a>

## Creazione guidata

Usare l’autore corretto per Activity o Event. Verificare le identità accettate prima di associare configurazioni successive. Il successo della creazione non dimostra il successo di ogni comando successivo.

Prove di famiglia · [activity_quick_authoring_metadata](../../apps/backend/tests/integration/temporal/test_activity_quick_authoring_metadata.py), [event_core](../../apps/backend/tests/integration/temporal/test_event_core.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Author Activity<br>[`temporal_author_activity`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L374) | `POST authoring/activities` | Sessione + CSRF | `AuthorActivityRequest` · `activity_intervals?`, `child_guard_mode?`, `children?`, `description?`, `item_color_code?`, `life_area?`, `location?`, `minimum_session_duration_microseconds?`, `operation_id`, `placement?`, `planned_slice_names?`, `planned_slices?`, `session_capture_mode?`, `title` | 201 `AuthoredActivityResponse`<br>Errori 422 |
| Author Event<br>[`temporal_author_event`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L469) | `POST authoring/events` | Sessione + CSRF | `AuthorEventRequest` · `agenda_parts?`, `description?`, `item_color_code?`, `life_area?`, `location?`, `operation_id`, `placement?`, `placement_protected?`, `title` | 201 `AuthoredEventResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.authoring.life_area_unavailable`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L322)
- **409** · [`temporal.authoring.life_area_conflict`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L331), [`temporal.authoring.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L340), [`temporal.authoring.structure_conflict`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L304)
- **422** · [`temporal.authoring.invalid_input`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L313)
- **503** · [`temporal.authoring.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/authoring_api.py#L348)

</details>

<a id="famiglia-3"></a>

## Event e Agenda

L’Event conserva il significato di ciò che è atteso. Leggere dettaglio e Schedule prima della modifica. Un Event rinviato mantiene l’identità. Trattare la sostituzione dell’Agenda come insieme, distinguendo l’Agenda locale di una singola Occurrence.

Prove di famiglia · [event_core](../../apps/backend/tests/integration/temporal/test_event_core.py), [event_agenda](../../apps/backend/tests/integration/temporal/test_event_agenda.py), [event_lifecycle](../../apps/backend/tests/integration/temporal/test_event_lifecycle.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Create Event<br>[`create_event_api_v1_temporal_events_post`](../../apps/backend/src/dante/modules/temporal/event_api.py#L463) | `POST events` | Sessione + CSRF | `CreateEventRequest` · `agenda_parts?`, `life_area_ref`, `operation_id`, `title` | 201 `EventResponse`<br>Errori 422 |
| Create Scheduled Event<br>[`create_scheduled_event_api_v1_temporal_events_scheduled_post`](../../apps/backend/src/dante/modules/temporal/event_api.py#L525) | `POST events/scheduled` | Sessione + CSRF | `CreateScheduledEventRequest` · `agenda_parts?`, `life_area_ref`, `operation_id`, `placement`, `title` | 201 `ScheduledEventFloatingResponse / ScheduledEventDateSpanResponse / ScheduledEventNamedZoneResponse / ScheduledEventAbsoluteResponse / ScheduledEventCoarseResponse`<br>Errori 422 |
| Replace Event Agenda<br>[`replace_event_agenda_api_v1_temporal_events__event_ref__agenda_put`](../../apps/backend/src/dante/modules/temporal/event_api.py#L591) | `PUT events/{event_ref}/agenda` | Sessione + CSRF | `ReplaceEventAgendaRequest` · `agenda_parts`, `expected_revision`, `operation_id` | 200 `EventAgendaMutationResponse`<br>Errori 422 |
| List Postponed Events<br>[`temporal_list_postponed_events`](../../apps/backend/src/dante/modules/temporal/event_api.py#L659) | `GET events/postponed` | Sessione | — | 200 `PostponedEventResponse[]` |
| Replan Postponed Event<br>[`temporal_replan_postponed_event`](../../apps/backend/src/dante/modules/temporal/event_api.py#L684) | `PUT events/{event_ref}/schedules/{schedule_ref}/replan` | Sessione + CSRF | `ReplanPostponedEventRequest` · `operation_id`, `placement`, `unschedule_operation_id` | 200 `ScheduledEventFloatingResponse / ScheduledEventDateSpanResponse / ScheduledEventNamedZoneResponse / ScheduledEventAbsoluteResponse / ScheduledEventCoarseResponse`<br>Errori 422 |
| Get Event<br>[`get_event_api_v1_temporal_events__event_ref__get`](../../apps/backend/src/dante/modules/temporal/event_api.py#L750) | `GET events/{event_ref}` | Sessione | — | 200 `EventResponse`<br>Errori 422 |
| Revise Event Profile<br>[`temporal_revise_self_event_profile`](../../apps/backend/src/dante/modules/temporal/event_api.py#L909) | `PUT events/{event_ref}/profile` | Sessione + CSRF | `ReviseEventProfileRequest` · `color_code?`, `description?`, `expected_revision`, `location?`, `operation_id`, `title` | 200 `RevisedEventProfileResponse`<br>Errori 422 |
| Apply One Off Event Atomic Edit<br>[`temporal_apply_one_off_event_atomic_edit`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1288) | `PUT events/{event_ref}/atomic-edit` | Sessione + CSRF | `EventAtomicEditCommand` · `agenda?`, `life_area?`, `objectives?`, `operation_id`, `participants?`, `placement_lock?`, `profile?`, `reality?`, `reminder?`, `schedule?` | 200 `EventAtomicEditResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.event.not_found`](../../apps/backend/src/dante/modules/temporal/event_api.py#L452)
- **409** · [`temporal.event.agenda_operation_id_reused`](../../apps/backend/src/dante/modules/temporal/event_api.py#L617), [`temporal.event.agenda_revision_conflict`](../../apps/backend/src/dante/modules/temporal/event_api.py#L626), [`temporal.event.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/event_api.py#L488), [`temporal.event.profile_conflict`](../../apps/backend/src/dante/modules/temporal/event_api.py#L957), [`temporal.event.profile_recurring_source`](../../apps/backend/src/dante/modules/temporal/event_api.py#L948), [`temporal.event.replan_conflict`](../../apps/backend/src/dante/modules/temporal/event_api.py#L721), [`temporal.event.replan_operation_id_reused`](../../apps/backend/src/dante/modules/temporal/event_api.py#L712), [`temporal.event_edit.agenda_conflict`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1315), [`temporal.event_edit.conflict`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1348), [`temporal.event_edit.placement_revision_missing`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1269), [`temporal.event_edit.recurring_source`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1017), [`temporal.event_edit.schedule_mismatch`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1045)
- **422** · [`temporal.event.invalid_agenda`](../../apps/backend/src/dante/modules/temporal/event_api.py#L608), [`temporal.event.invalid_create`](../../apps/backend/src/dante/modules/temporal/event_api.py#L479), [`temporal.event.invalid_replan`](../../apps/backend/src/dante/modules/temporal/event_api.py#L703), [`temporal.event.invalid_schedule_create`](../../apps/backend/src/dante/modules/temporal/event_api.py#L543), [`temporal.event.life_area_unavailable`](../../apps/backend/src/dante/modules/temporal/event_api.py#L497), [`temporal.event.profile_invalid`](../../apps/backend/src/dante/modules/temporal/event_api.py#L966), [`temporal.event_edit.invalid_change`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1328), [`temporal.event_edit.lock_schedule_mismatch`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1055), [`temporal.event_edit.reminder_schedule_mismatch`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1065)
- **503** · [`temporal.event.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/event_api.py#L506), [`temporal.event.postponed_read_unavailable`](../../apps/backend/src/dante/modules/temporal/event_api.py#L668), [`temporal.event.profile_unavailable`](../../apps/backend/src/dante/modules/temporal/event_api.py#L974), [`temporal.event_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/event_api.py#L1376)

</details>

<a id="famiglia-4"></a>

## Modifica Activity

Caricare insieme i dati di modifica prima di predisporre una revisione. Conservare i riferimenti di stato ricevuti. Usare l’operazione sul nucleo solo per i campi previsti da quel contratto.

Prove di famiglia · [activity_edit_snapshot](../../apps/backend/tests/integration/temporal/test_activity_edit_snapshot.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Activity Edit Snapshot<br>[`temporal_get_activity_edit_snapshot`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L229) | `GET activities/{activity_ref}/edit-snapshot` | Sessione | — | 200 `ActivityEditSnapshot`<br>Errori 422 |
| Revise Activity Core<br>[`temporal_revise_activity_core`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L479) | `PUT activities/{activity_ref}/core-edit` | Sessione + CSRF | `ActivityCoreEditCommand` · `capture?`, `operation_id`, `profile?`, `reality?`, `reminder?` | 200 `ActivityCoreEditResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.activity_edit.not_found`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L253)
- **409** · [`temporal.activity_edit.conflict`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L513), [`temporal.activity_edit.session_locked`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L286)
- **422** · [`temporal.activity_edit.invalid`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L528), [`temporal.activity_edit.invalid_reminder_target`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L377)
- **503** · [`temporal.activity_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py#L244)

</details>

<a id="famiglia-5"></a>

## Inspector e cancellazioni

Distinguere profilo, impatto sulle Sessioni, eliminazione di un tentativo ed eliminazione del soggetto. La lettura di impatto non autorizza la cancellazione. Controllare obiettivo e perimetro del comando, poi rileggere i soggetti superstiti.

Prove di famiglia · [activity_inspector](../../apps/backend/tests/integration/temporal/test_activity_inspector.py), [temporal_hard_deletion](../../apps/backend/tests/integration/temporal/test_temporal_hard_deletion.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Self Activity Session Impact<br>[`temporal_get_self_activity_session_impact`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L92) | `GET activities/{activity_ref}/session-impact` | Sessione | — | 200 `ActivitySessionImpactResponse`<br>Errori 422 |
| Delete Self Activity Session Attempt<br>[`temporal_delete_self_activity_session_attempt`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L225) | `DELETE activities/{activity_ref}/session-attempts/{session_ref}` | Sessione + CSRF | `ActivitySessionAttemptDeleteCommand` · `expected_session_fingerprint` | 204 `senza corpo`<br>Errori 422 |
| Get Self Activity Profile<br>[`temporal_get_self_activity_profile`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L293) | `GET activities/{activity_ref}/profile` | Sessione | — | 200 `ActivityProfileResponse`<br>Errori 422 |
| Revise Self Activity Profile<br>[`temporal_revise_self_activity_profile`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L332) | `PUT activities/{activity_ref}/profile` | Sessione + CSRF | `ActivityProfileChange` · `color_code?`, `description?`, `expected_revision`, `location?`, `operation_id`, `title` | 200 `ActivityProfileResponse`<br>Errori 422 |
| Retire Self Activity<br>[`temporal_retire_self_activity`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L380) | `POST activities/{activity_ref}/retire` | Sessione + CSRF | `ActivityRetirementCommand` · `operation_id` | 200 `ActivityRetirementResponse`<br>Errori 422 |
| Delete Self Activity Hard<br>[`temporal_delete_self_activity_hard`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L422) | `DELETE activities/{activity_ref}` | Sessione + CSRF | `ActivityHardDeleteCommand` · `expected_session_fingerprint` | 200 `ActivityHardDeleteResponse`<br>Errori 422 |
| Revise Self Planned Session Name<br>[`temporal_revise_self_planned_session_name`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L516) | `PUT activities/{activity_ref}/planned-sessions/{schedule_ref}/name` | Sessione + CSRF | `PlannedSessionNameChange` · `expected_name?`, `name?` | 200 `PlannedSessionNameResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.activity_lifecycle.not_found`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L458), [`temporal.activity_planned_name.not_found`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L574), [`temporal.activity_profile.not_found`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L162), [`temporal.activity_session.not_found`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L265)
- **409** · [`temporal.activity_lifecycle.recurring_scope_required`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L474), [`temporal.activity_lifecycle.stale`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L466), [`temporal.activity_planned_name.stale`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L582), [`temporal.activity_profile.active_session`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L170), [`temporal.activity_profile.conflict`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L186), [`temporal.activity_profile.recorded_truth`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L178), [`temporal.activity_session.children_recorded`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L254), [`temporal.activity_session.conflict`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L276)
- **422** · [`temporal.activity_planned_name.invalid`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L526), [`temporal.activity_profile.invalid`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L194)
- **503** · [`temporal.activity_profile.unavailable`](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py#L205)

</details>

<a id="famiglia-6"></a>

## Ripianificazione e modifica atomica

L’anteprima valuta la proposta. Solo l’applicazione accetta il nuovo piano. Una modifica atomica conserva il confine transazionale del comando. Dopo un conflitto ricaricare la base prima di ricostruire la proposta.

Prove di famiglia · [activity_replan](../../apps/backend/tests/integration/temporal/test_activity_replan.py), [objective_atomic_edit](../../apps/backend/tests/integration/temporal/test_objective_atomic_edit.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Preview Activity Replan<br>[`temporal_preview_activity_replan`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L916) | `POST activities/{activity_ref}/replan-preview` | Sessione | `ActivityReplanCommand` · `date_span?`, `delete_planned_sessions?`, `envelope?`, `intervals?`, `new_intervals?`, `new_planned_sessions?`, `operation_id`, `place_planned_sessions?`, `planned_sessions?`, `remove_intervals?`, `remove_planned_sessions?`, `split_envelope?`, `target_end_zone_id?`, `target_zone_id?` | 200 `ActivityReplanPreview`<br>Errori 422 |
| Apply Activity Replan<br>[`temporal_apply_activity_replan`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L1217) | `PUT activities/{activity_ref}/replan` | Sessione + CSRF | `ActivityReplanCommand` · `date_span?`, `delete_planned_sessions?`, `envelope?`, `intervals?`, `new_intervals?`, `new_planned_sessions?`, `operation_id`, `place_planned_sessions?`, `planned_sessions?`, `remove_intervals?`, `remove_planned_sessions?`, `split_envelope?`, `target_end_zone_id?`, `target_zone_id?` | 200 `ActivityEditSnapshot`<br>Errori 422 |
| Apply Activity Atomic Edit<br>[`temporal_apply_activity_atomic_edit`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L1381) | `PUT activities/{activity_ref}/atomic-edit` | Sessione + CSRF | `ActivityAtomicEditCommand` · `core?`, `life_area?`, `objectives?`, `occurrence_profile?`, `operation_id?`, `placement_lock?`, `planned_names?`, `replan?`, `session_deletions?` | 200 `ActivityAtomicEditResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.activity_replan.not_found`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L752)
- **409** · [`temporal.activity_edit.objective_recorded`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L1417), [`temporal.activity_replan.conflict`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L360)
- **422** · [`temporal.activity_replan.invalid`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L350)
- **503** · [`temporal.activity_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L1428), [`temporal.activity_replan.unavailable`](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py#L929)

</details>

<a id="famiglia-7"></a>

## Da collocare

Distinguere Activity senza collocazione ed Event rinviato usando kind e riferimento. Dopo Place verificare sia l’uscita dal vassoio sia la collocazione nella finestra interessata.

Prove di famiglia · [unified_planning_tray](../../apps/backend/tests/integration/temporal/test_unified_planning_tray.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Planning Tray<br>[`temporal_list_planning_tray`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L176) | `GET planning-tray` | Sessione | — | 200 `PlanningTrayItemResponse[]` |
| Place Planning Tray Item<br>[`temporal_place_planning_tray_item`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L213) | `POST planning-tray/{kind}/{subject_ref}/place` | Sessione + CSRF | `PlacePlanningTrayItemRequest` · `operation_id`, `placement` | 200 `PlacePlanningTrayItemResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.planning_tray.item_not_found`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L245)
- **409** · [`temporal.planning_tray.conflict`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L259)
- **422** · [`temporal.planning_tray.invalid_placement`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L231)
- **503** · [`temporal.planning_tray.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L273), [`temporal.planning_tray.read_unavailable`](../../apps/backend/src/dante/modules/temporal/planning_tray_api.py#L185)

</details>

<a id="famiglia-8"></a>

## Bozze

Una bozza conserva dati di compilazione. Riprendere, copiare e spostare hanno effetti diversi. Per Move chiedere il trasferimento previsto dal server. Evitare due comandi indipendenti di creazione e cancellazione. Per eliminare usare la revisione attesa nella query.

Prove di famiglia · [draft_vault](../../apps/backend/tests/integration/temporal/test_draft_vault.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Drafts<br>[`temporal_list_drafts`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L109) | `GET drafts` | Sessione | — | 200 `DraftVaultResponse[]` |
| Save Draft<br>[`temporal_save_draft`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L139) | `PUT drafts/{draft_ref}` | Sessione + CSRF | `DraftVaultSaveRequest` · `draft_ref`, `expected_revision?`, `operation_id`, `payload`, `subject_kind`, `title` | 200 `DraftVaultResponse`<br>Errori 422 |
| Move Self Item To Draft<br>[`temporal_move_self_item_to_draft`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L215) | `POST drafts/move/{source_ref}` | Sessione + CSRF | `DraftVaultMoveRequest` · `draft_ref`, `expected_fingerprint`, `expected_profile_revision?`, `expected_revision?`, `operation_id`, `payload`, `subject_kind`, `title` | 200 `DraftVaultResponse`<br>Errori 422 |
| Delete Draft<br>[`temporal_retire_draft`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L351) | `DELETE drafts/{draft_ref}` | Sessione + CSRF | Query `expected_revision` | 204 `senza corpo`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.drafts.not_found`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L83)
- **409** · [`temporal.drafts.capacity`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L67), [`temporal.drafts.conflict`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L75), [`temporal.drafts.move_conflict`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L201)
- **422** · [`temporal.drafts.identity`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L148), [`temporal.drafts.invalid`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L91)
- **503** · [`temporal.drafts.unavailable`](../../apps/backend/src/dante/modules/temporal/draft_vault_api.py#L98)

</details>

<a id="famiglia-9"></a>

## Relazioni fra Activity

Una figlia conserva la propria identità di Activity. Verificare la relazione diretta e la compatibilità delle collocazioni. Nessuna cascata implicita di esecuzione o risultato.

Prove di famiglia · [activity_child_relation_and_schedule_containment](../../apps/backend/tests/integration/temporal/test_activity_child_relation_and_schedule_containment.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Activity Children<br>[`temporal_get_activity_children`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L202) | `GET activities/{parent_activity_ref}/children` | Sessione | — | 200 `ActivityChildrenResponse`<br>Errori 422 |
| Set Activity Child<br>[`temporal_set_activity_child`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L371) | `POST activities/{parent_activity_ref}/children/{child_activity_ref}` | Sessione + CSRF | `DecompositionCommand` · `active?`, `decomposition_ref?`, `expected_state_ref?`, `operation_id`, `presentation_order?`, `requirement_code?` | 200 `DecompositionResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.decomposition.activity_unavailable`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L121)
- **409** · [`temporal.decomposition.conflict`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L146)
- **422** · [`temporal.decomposition.invalid`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L155)
- **503** · [`temporal.decomposition.unavailable`](../../apps/backend/src/dante/modules/temporal/decomposition_api.py#L110)

</details>

<a id="famiglia-10"></a>

## Vincoli sui figli

Leggere la politica del genitore prima di registrarne la realtà. Un vincolo può richiedere conferma o bloccare. La politica non registra il completamento dei figli.

Prove di famiglia · [parent_actual_child_completion_guard](../../apps/backend/tests/integration/temporal/test_parent_actual_child_completion_guard.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Decomposition Policy<br>[`temporal_get_activity_decomposition_policy`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L94) | `GET activities/{activity_ref}/child-guard-policy` | Sessione | — | 200 `DecompositionPolicyResponse`<br>Errori 422 |
| Set Decomposition Policy<br>[`temporal_set_activity_decomposition_policy`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L139) | `POST activities/{activity_ref}/child-guard-policy` | Sessione + CSRF | `DecompositionPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `DecompositionPolicyResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.decomposition_policy.activity_unavailable`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L46)
- **409** · [`temporal.decomposition_policy.conflict`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L58)
- **422** · [`temporal.decomposition_policy.invalid`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L67)
- **503** · [`temporal.decomposition_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/decomposition_policy_api.py#L79)

</details>

<a id="famiglia-11"></a>

## Abilitazione delle Sessioni

Leggere la politica di esecuzione del soggetto. Un orario da solo non abilita la registrazione. Aggiornare le azioni disponibili dopo la modifica.

Prove di famiglia · [activity_session_execution_policy](../../apps/backend/tests/integration/temporal/test_activity_session_execution_policy.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Execution Policy<br>[`temporal_get_activity_execution_policy`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L95) | `GET activities/{activity_ref}/execution-policy` | Sessione | — | 200 `ExecutionPolicyResponse`<br>Errori 422 |
| Set Execution Policy<br>[`temporal_set_activity_execution_policy`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L140) | `POST activities/{activity_ref}/execution-policy` | Sessione + CSRF | `ExecutionPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `ExecutionPolicyResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.execution_policy.activity_unavailable`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L46)
- **409** · [`temporal.execution_policy.conflict`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L59)
- **422** · [`temporal.execution_policy.invalid`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L68)
- **503** · [`temporal.execution_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/execution_policy_api.py#L80)

</details>

<a id="famiglia-12"></a>

## Sessioni live e registrate

Usare lo Start relativo ad Activity, intervallo pianificato o Occurrence. Una pausa mantiene aperto il tentativo. End conclude quel tentativo. Nell’editor distinguere comando singolo, lotto, registrazione manuale e Non svolta. Rileggere la revisione dopo ogni transizione.

Prove di famiglia · [session_pause_resume](../../apps/backend/tests/integration/temporal/test_session_pause_resume.py), [session_recording_editor](../../apps/backend/tests/integration/temporal/test_session_recording_editor.py), [planned_session_execution_link](../../apps/backend/tests/integration/temporal/test_planned_session_execution_link.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Start Activity Session<br>[`temporal_start_activity_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L276) | `POST activities/{activity_ref}/sessions` | Sessione + CSRF | `SessionCommand` · `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| Start Planned Activity Session<br>[`temporal_start_planned_activity_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L291) | `POST activities/{activity_ref}/planned-sessions/{schedule_ref}/sessions` | Sessione + CSRF | `SessionCommand` · `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| Start Occurrence Session<br>[`temporal_start_occurrence_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L323) | `POST occurrences/{occurrence_ref}/sessions` | Sessione + CSRF | `SessionCommand` · `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| Record Manual Activity Session<br>[`temporal_record_manual_activity_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L338) | `POST activities/{activity_ref}/sessions/manual` | Sessione + CSRF | `SessionManualCommand` · `ended_at`, `operation_id`, `started_at` | 200 `SessionResponse`<br>Errori 422 |
| Write Activity Session Editor Batch<br>[`temporal_write_activity_session_editor_batch`](../../apps/backend/src/dante/modules/temporal/session_api.py#L370) | `POST activities/{activity_ref}/sessions/editor/batch` | Sessione + CSRF | `SessionEditorBatchCommand` · `commands?`, `deletions?`, `not_performed?`, `outcome_operation_id?`, `reopen_not_performed?` | 200 `SessionResponse[]`<br>Errori 422 |
| List Activity Session Editor Attempts<br>[`temporal_list_activity_session_editor_attempts`](../../apps/backend/src/dante/modules/temporal/session_api.py#L436) | `GET activities/{activity_ref}/sessions/editor` | Sessione | — | 200 `SessionEditorAttempt[]`<br>Errori 422 |
| Write Activity Session Editor Attempt<br>[`temporal_write_activity_session_editor_attempt`](../../apps/backend/src/dante/modules/temporal/session_api.py#L467) | `POST activities/{activity_ref}/sessions/editor` | Sessione + CSRF | `SessionEditorCommand` · `ended_at`, `expected_material_state_ref?`, `operation_id`, `pause_ranges?`, `planned_schedule_ref?`, `session_ref?`, `started_at` | 200 `SessionResponse`<br>Errori 422 |
| List Subject Sessions<br>[`temporal_list_subject_sessions`](../../apps/backend/src/dante/modules/temporal/session_api.py#L513) | `GET subject-session-lists` | Sessione | Query `subject_ref` | 200 `SessionResponse[]`<br>Errori 422 |
| List Activity Sessions<br>[`temporal_list_activity_sessions`](../../apps/backend/src/dante/modules/temporal/session_api.py#L536) | `GET activities/{activity_ref}/sessions` | Sessione | — | 200 `SessionResponse[]`<br>Errori 422 |
| List Occurrence Sessions<br>[`temporal_list_occurrence_sessions`](../../apps/backend/src/dante/modules/temporal/session_api.py#L556) | `GET occurrences/{occurrence_ref}/sessions` | Sessione | — | 200 `SessionResponse[]`<br>Errori 422 |
| Get Session<br>[`temporal_get_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L576) | `GET sessions/{session_ref}` | Sessione | — | 200 `SessionResponse`<br>Errori 422 |
| End Session<br>[`temporal_end_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L596) | `POST sessions/{session_ref}/end` | Sessione + CSRF | `SessionEndCommand` · `expected_material_state_ref`, `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| Pause Session<br>[`temporal_pause_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L653) | `POST sessions/{session_ref}/pause` | Sessione + CSRF | `SessionEndCommand` · `expected_material_state_ref`, `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| Resume Session<br>[`temporal_resume_session`](../../apps/backend/src/dante/modules/temporal/session_api.py#L667) | `POST sessions/{session_ref}/resume` | Sessione + CSRF | `SessionEndCommand` · `expected_material_state_ref`, `operation_id` | 200 `SessionResponse`<br>Errori 422 |
| List Session Not Performed<br>[`temporal_list_activity_session_not_performed`](../../apps/backend/src/dante/modules/temporal/session_api.py#L687) | `GET activities/{activity_ref}/sessions/not-performed` | Sessione | — | 200 `SessionNotPerformedResponse[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.session.not_found`](../../apps/backend/src/dante/modules/temporal/session_api.py#L188)
- **409** · [`temporal.session.capture_disabled`](../../apps/backend/src/dante/modules/temporal/session_api.py#L172), [`temporal.session.editor_conflict`](../../apps/backend/src/dante/modules/temporal/session_api.py#L204), [`temporal.session.end_conflict`](../../apps/backend/src/dante/modules/temporal/session_api.py#L212), [`temporal.session.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/session_api.py#L196), [`temporal.session.pause_conflict`](../../apps/backend/src/dante/modules/temporal/session_api.py#L220), [`temporal.session.persistence`](../../apps/backend/src/dante/modules/temporal/session_api.py#L235), [`temporal.session.resume_conflict`](../../apps/backend/src/dante/modules/temporal/session_api.py#L228)
- **422** · [`temporal.session.invalid_input`](../../apps/backend/src/dante/modules/temporal/session_api.py#L180)
- **503** · [`temporal.session.unavailable`](../../apps/backend/src/dante/modules/temporal/session_api.py#L453)

</details>

<a id="famiglia-13"></a>

## Pannello Sessioni

Delimitare la finestra visibile con gli istanti richiesti. Il pannello offre una vista operativa. Per modificare un tentativo acquisire stato e riferimenti aggiornati del soggetto.

Prove di famiglia · [session_panel](../../apps/backend/tests/integration/temporal/test_session_panel.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Session Panel<br>[`temporal_get_session_panel`](../../apps/backend/src/dante/modules/temporal/session_panel_api.py#L305) | `GET session-panel` | Sessione | Query `visible_start_at?`, `visible_end_at?` | 200 `SessionPanelResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **422** · [`temporal.session_panel.invalid_window`](../../apps/backend/src/dante/modules/temporal/session_panel_api.py#L322)
- **503** · [`temporal.session_panel.unavailable`](../../apps/backend/src/dante/modules/temporal/session_panel_api.py#L391)

</details>

<a id="famiglia-14"></a>

## Politiche di realtà e obiettivi

Separare definizione, proposta di input, conferma, risultato, correzione e rimozione della registrazione. Verificare la revisione della riga e il perimetro della serie. Una bozza di input non dimostra un risultato raggiunto. Per la cancellazione definitiva distinguere anteprima e DELETE con corpo. Verificare ambito e identità della sorgente, incluse le occorrenze coinvolte. Non cancellare singolarmente le card come sostituto della transazione.

Prove di famiglia · [objective_input](../../apps/backend/tests/integration/temporal/test_objective_input.py), [objective_definition_result_correction](../../apps/backend/tests/integration/temporal/test_objective_definition_result_correction.py), [objective_recurring_instance_scope](../../apps/backend/tests/integration/temporal/test_objective_recurring_instance_scope.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Activity Reality Policy<br>[`temporal_get_activity_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L597) | `GET activities/{subject_ref}/reality-policy` | Sessione | — | 200 `RealityPolicyResponse`<br>Errori 422 |
| Set Activity Reality Policy<br>[`temporal_set_activity_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L608) | `POST activities/{subject_ref}/reality-policy` | Sessione + CSRF | `RealityPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `RealityPolicyResponse`<br>Errori 422 |
| Get Event Reality Policy<br>[`temporal_get_event_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L623) | `GET events/{subject_ref}/reality-policy` | Sessione | — | 200 `RealityPolicyResponse`<br>Errori 422 |
| Set Event Reality Policy<br>[`temporal_set_event_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L634) | `POST events/{subject_ref}/reality-policy` | Sessione + CSRF | `RealityPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `RealityPolicyResponse`<br>Errori 422 |
| Get Occurrence Reality Policy<br>[`temporal_get_occurrence_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L649) | `GET occurrences/{subject_ref}/reality-policy` | Sessione | — | 200 `RealityPolicyResponse`<br>Errori 422 |
| Set Occurrence Reality Policy<br>[`temporal_set_occurrence_reality_policy`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L660) | `POST occurrences/{subject_ref}/reality-policy` | Sessione + CSRF | `RealityPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `RealityPolicyResponse`<br>Errori 422 |
| Create Activity Objective<br>[`temporal_create_activity_objective`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L902) | `POST activities/{subject_ref}/objectives` | Sessione + CSRF | `ObjectiveCreateCommand` · `comparator_code?`, `label`, `operation_id`, `presentation_order`, `result_kind`, `target_max?`, `target_min?`, `target_value?`, `unit_code?`, `verification_mode?` | 200 `ObjectiveResponse`<br>Errori 422 |
| List Activity Objectives<br>[`temporal_list_activity_objectives`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L917) | `GET activities/{subject_ref}/objectives` | Sessione | — | 200 `ObjectiveResponse[]`<br>Errori 422 |
| Apply Activity Objective Edits<br>[`temporal_apply_activity_objective_edits`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1282) | `PUT activities/{subject_ref}/objective-edits` | Sessione + CSRF | `ActivityObjectiveBatchCommand` · `add?`, `corrections?`, `delete_recordings?`, `retire?`, `revise?` | 200 `ObjectiveResponse[]`<br>Errori 422 |
| Create Event Objective<br>[`temporal_create_event_objective`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1344) | `POST events/{subject_ref}/objectives` | Sessione + CSRF | `ObjectiveCreateCommand` · `comparator_code?`, `label`, `operation_id`, `presentation_order`, `result_kind`, `target_max?`, `target_min?`, `target_value?`, `unit_code?`, `verification_mode?` | 200 `ObjectiveResponse`<br>Errori 422 |
| List Event Objectives<br>[`temporal_list_event_objectives`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1359) | `GET events/{subject_ref}/objectives` | Sessione | — | 200 `ObjectiveResponse[]`<br>Errori 422 |
| List Occurrence Objectives<br>[`temporal_list_occurrence_objectives`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1370) | `GET occurrences/{subject_ref}/objectives` | Sessione | — | 200 `ObjectiveResponse[]`<br>Errori 422 |
| Get Objective Definition<br>[`temporal_get_objective_definition`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1381) | `GET objectives/{objective_ref}/definition` | Sessione | — | 200 `ObjectiveDefinitionStateResponse`<br>Errori 422 |
| Get Objective Series State<br>[`temporal_get_objective_series_state`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1432) | `GET objectives/{objective_ref}/series-state` | Sessione | — | 200 `ObjectiveSeriesStateResponse / null`<br>Errori 422 |
| Revise Objective Definition<br>[`temporal_revise_objective_definition`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1471) | `PUT objectives/{objective_ref}/definition` | Sessione + CSRF | `ObjectiveDefinitionReviseCommand` · `comparator_code?`, `expected_recurrence_state_ref?`, `expected_revision`, `expected_source_revision?`, `expected_verification_revision?`, `label`, `operation_id`, `presentation_order`, `result_kind`, `scope_code?`, `target_max?`, `target_min?`, `target_value?`, `unit_code?`, `verification_mode?` | 200 `ObjectiveDefinitionReviseResponse`<br>Errori 422 |
| Correct Objective Result<br>[`temporal_correct_objective_result`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1659) | `POST objectives/{objective_ref}/correction` | Sessione + CSRF | `ObjectiveResultCorrectionCommand` · `assessment_code?`, `expected_evaluation_state_ref`, `observed_boolean?`, `observed_numeric?`, `operation_id`, `qualitative_code?` | 200 `ObjectiveResultResponse`<br>Errori 422 |
| Record Objective Result<br>[`temporal_record_objective_result`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1691) | `POST objectives/{objective_ref}/result` | Sessione + CSRF | `ObjectiveResultCommand` · `assessment_code?`, `observed_boolean?`, `observed_numeric?`, `operation_id`, `qualitative_code?` | 200 `ObjectiveResultResponse`<br>Errori 422 |
| List Objective Input Drafts<br>[`temporal_list_objective_input_drafts`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1843) | `GET objective-inputs` | Sessione | — | 200 `ObjectiveInputDraftView[]` |
| Save Objective Input Draft<br>[`temporal_save_objective_input_draft`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1878) | `PUT objectives/{objective_ref}/input-draft` | Sessione + CSRF | `ObjectiveInputDraftSave` · `expected_revision?`, `input`, `operation_id` | 200 `ObjectiveInputDraftView`<br>Errori 422 |
| Confirm Objective Input Draft<br>[`temporal_confirm_objective_input_draft`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1935) | `POST objectives/{objective_ref}/confirm-input` | Sessione + CSRF | `ObjectiveInputConfirm` · `expected_revision`, `operation_id` | 200 `ObjectiveResultResponse`<br>Errori 422 |
| Delete Recorded Objective Result<br>[`temporal_delete_recorded_objective_result`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2054) | `POST objectives/{objective_ref}/delete-recording` | Sessione + CSRF | `ObjectiveRecordedResultDeletionCommand` · `expected_evaluation_state_ref` | 200 `ObjectiveRecordedResultDeletionResponse`<br>Errori 422 |
| Preview Temporal Hard Deletion<br>[`temporal_preview_hard_deletion`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2217) | `GET hard-deletion/{requested_ref}/preview` | Sessione | Query `scope` | 200 `TemporalHardDeletePreview`<br>Errori 422 |
| Apply Temporal Hard Deletion<br>[`temporal_apply_hard_deletion`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2270) | `DELETE hard-deletion/{requested_ref}` | Sessione + CSRF | `TemporalHardDeleteCommand` · `expected_fingerprint`, `scope` | 200 `TemporalHardDeleteResult`<br>Errori 422 |
| List Event Deletion Occurrences<br>[`temporal_list_event_deletion_occurrences`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2365) | `GET events/{event_ref}/deletion-occurrences` | Sessione | — | 200 `EventDeletionOccurrenceChoice[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.hard_delete.not_found`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2180), [`temporal.objective.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1416), [`temporal.objective_input.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1812), [`temporal.reality_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L508)
- **409** · [`temporal.event_edit.recurring_source`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L973), [`temporal.hard_delete.rejected`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2203), [`temporal.hard_delete.stale`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2188), [`temporal.objective.verification_stale`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1155), [`temporal.objective_edit.recorded`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1309), [`temporal.objective_edit.stale`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1049), [`temporal.objective_input.stale`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1820)
- **422** · [`temporal.event_edit.objective_scope`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L961), [`temporal.hard_delete.scope_invalid`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2196), [`temporal.objective.measure`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L155), [`temporal.objective.series_revision_required`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1491), [`temporal.objective_edit.recurring`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1317), [`temporal.objective_edit.series_required`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1079), [`temporal.objective_input.invalid`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1828)
- **503** · [`temporal.event_deletion.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2388), [`temporal.hard_delete.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2171), [`temporal.objective.correction_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1674), [`temporal.objective.definition_read_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1407), [`temporal.objective.definition_write_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1591), [`temporal.objective.series_read_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1454), [`temporal.objective.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L826), [`temporal.objective_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1327), [`temporal.objective_input.confirm_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2013), [`temporal.objective_input.read_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1863), [`temporal.objective_input.save_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1920), [`temporal.objective_recording.delete_unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L2075), [`temporal.objective_result.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L1744), [`temporal.reality_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py#L499)

</details>

<a id="famiglia-15"></a>

## Da registrare e cronologia

La coda e le liste Home sono proiezioni. Aprire il soggetto pertinente prima di agire. Dopo la registrazione verificare appartenenza alle liste e cronologia, senza dedurre il risultato dalla sola scomparsa della riga.

Prove di famiglia · [home_workspace](../../apps/backend/tests/integration/temporal/test_home_workspace.py), [home_resolution_queue](../../apps/backend/tests/integration/temporal/test_home_resolution_queue.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Resolution Queue<br>[`temporal_list_resolution_queue`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L182) | `GET resolution-queue` | Sessione | — | 200 `ResolutionQueueResponse` |
| List Home Chronology Candidates<br>[`temporal_list_home_chronology_candidates`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L355) | `GET home/chronology-candidates` | Sessione | Query `before_end_local_at?`, `before_schedule_ref?`, `limit?` | 200 `ChronologyCandidatePage`<br>Errori 422 |
| List Home Finished Work<br>[`temporal_list_home_finished_work`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L431) | `GET home/finished-work` | Sessione | Query `limit?` | 200 `FinishedWorkItem[]`<br>Errori 422 |
| List Home Objective Work<br>[`temporal_list_home_objective_work`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L475) | `GET home/objective-work` | Sessione | Query `limit?`, `offset?` | 200 `ObjectiveWorkItem[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **400** · [`temporal.home.invalid_chronology_zone`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L382)
- **422** · [`temporal.home.invalid_chronology_cursor`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L370), [`temporal.home.invalid_limit`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L439)
- **503** · [`temporal.home.chronology_unavailable`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L409), [`temporal.home.finished_unavailable`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L460), [`temporal.home.objectives_unavailable`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L512), [`temporal.resolution_queue.unavailable`](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py#L251)

</details>

<a id="famiglia-16"></a>

## Realizzazione

Registrare ciò che è avvenuto sul soggetto corretto. Distinguere Activity, Event e Occurrence. La cronologia conserva l’evoluzione dell’Actual. Non ricavare una realizzazione dalla sola fine dell’orario previsto.

Prove di famiglia · [actual_api](../../apps/backend/tests/integration/temporal/test_actual_api.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Record Activity Actual<br>[`temporal_record_activity_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L302) | `POST activities/{activity_ref}/actual` | Sessione + CSRF | `ActualRealizationCommand` · `acknowledge_unresolved_children?`, `expected_material_state_ref?`, `operation_id`, `realization_occurred`, `session_bases?`, `timing?` | 200 `ActualRealizationResponse`<br>Errori 422 |
| Get Activity Actual<br>[`temporal_get_activity_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L317) | `GET activities/{activity_ref}/actual` | Sessione | — | 200 `ActualRealizationResponse`<br>Errori 422 |
| Record Event Actual<br>[`temporal_record_event_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L328) | `POST events/{event_ref}/actual` | Sessione + CSRF | `ActualRealizationCommand` · `acknowledge_unresolved_children?`, `expected_material_state_ref?`, `operation_id`, `realization_occurred`, `session_bases?`, `timing?` | 200 `ActualRealizationResponse`<br>Errori 422 |
| Get Event Actual<br>[`temporal_get_event_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L343) | `GET events/{event_ref}/actual` | Sessione | — | 200 `ActualRealizationResponse`<br>Errori 422 |
| Record Occurrence Actual<br>[`temporal_record_occurrence_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L354) | `POST occurrences/{occurrence_ref}/actual` | Sessione + CSRF | `ActualRealizationCommand` · `acknowledge_unresolved_children?`, `expected_material_state_ref?`, `operation_id`, `realization_occurred`, `session_bases?`, `timing?` | 200 `ActualRealizationResponse`<br>Errori 422 |
| Get Occurrence Actual<br>[`temporal_get_occurrence_actual`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L369) | `GET occurrences/{occurrence_ref}/actual` | Sessione | — | 200 `ActualRealizationResponse`<br>Errori 422 |
| List Actual History<br>[`temporal_list_actual_history`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L380) | `GET actuals/{actual_ref}/history` | Sessione | — | 200 `ActualRealizationHistoryResponse[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.actual.not_found`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L170)
- **409** · [`temporal.actual.ambiguous_subject`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L210), [`temporal.actual.current_conflict`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L186), [`temporal.actual.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L178), [`temporal.actual.parent_ack_required`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L194), [`temporal.actual.parent_blocked`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L202), [`temporal.actual.persistence`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L217)
- **422** · [`temporal.actual.invalid_input`](../../apps/backend/src/dante/modules/temporal/actual_api.py#L162)

</details>

<a id="famiglia-17"></a>

## Verifica esito

Configurare la richiesta di verifica dell’esito dell’Activity. La configurazione non crea alcun esito.

Prove di famiglia · [activity_reality_review_policy](../../apps/backend/tests/integration/temporal/test_activity_reality_review_policy.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Outcome Review Policy<br>[`temporal_get_activity_outcome_review_policy`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L94) | `GET activities/{activity_ref}/outcome-review-policy` | Sessione | — | 200 `OutcomeReviewPolicyResponse`<br>Errori 422 |
| Set Outcome Review Policy<br>[`temporal_set_activity_outcome_review_policy`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L140) | `POST activities/{activity_ref}/outcome-review-policy` | Sessione + CSRF | `OutcomeReviewPolicyCommand` · `expected_state_ref?`, `mode_code`, `operation_id` | 200 `OutcomeReviewPolicyResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.outcome_review_policy.activity_unavailable`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L57)
- **409** · [`temporal.outcome_review_policy.conflict`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L69)
- **422** · [`temporal.outcome_review_policy.invalid`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L78)
- **503** · [`temporal.outcome_review_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/outcome_review_policy_api.py#L43)

</details>

<a id="famiglia-18"></a>

## Esito

L’esito appartiene a un Actual. Verificare il riferimento prima di registrarlo. Consultare lo storico separatamente dalla proiezione corrente.

Prove di famiglia · [outcome_api](../../apps/backend/tests/integration/temporal/test_outcome_api.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Record Actual Outcome<br>[`temporal_record_actual_outcome`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L132) | `POST actuals/{actual_ref}/outcome` | Sessione + CSRF | `OutcomeCommand` · `actual_realization_material_state_ref`, `disposition_code`, `expected_material_state_ref?`, `operation_id` | 200 `OutcomeResponse`<br>Errori 422 |
| Get Actual Outcome<br>[`temporal_get_actual_outcome`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L171) | `GET actuals/{actual_ref}/outcome` | Sessione | — | 200 `OutcomeResponse`<br>Errori 422 |
| List Outcome History<br>[`temporal_list_outcome_history`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L191) | `GET outcomes/{outcome_ref}/history` | Sessione | — | 200 `OutcomeHistoryResponse[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.outcome.not_found`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L95)
- **409** · [`temporal.outcome.current_conflict`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L111), [`temporal.outcome.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L103), [`temporal.outcome.persistence`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L118)
- **422** · [`temporal.outcome.invalid_input`](../../apps/backend/src/dante/modules/temporal/outcome_api.py#L87)

</details>

<a id="famiglia-19"></a>

## Conferma di un esito

Una conferma si riferisce all’esito selezionato. Distinguere la lista sull’esito dalla storia di una conferma. Non usarla come permesso per agire a nome di altri.

Prove di famiglia · [confirmation_api](../../apps/backend/tests/integration/temporal/test_confirmation_api.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Record Outcome Confirmation<br>[`temporal_record_outcome_confirmation`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L161) | `POST outcomes/{outcome_ref}/confirmations` | Sessione + CSRF | `ConfirmationCommand` · `expected_material_state_ref?`, `operation_id`, `outcome_disposition_material_state_ref`, `purpose_code`, `stance_code` | 200 `ConfirmationResponse`<br>201 `ConfirmationResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| List Outcome Confirmations<br>[`temporal_list_outcome_confirmations`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L201) | `GET outcomes/{outcome_ref}/confirmations` | Sessione | — | 200 `ConfirmationResponse[]`<br>Errori 422 |
| List Confirmation History<br>[`temporal_list_confirmation_history`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L227) | `GET confirmations/{confirmation_ref}/history` | Sessione | — | 200 `ConfirmationHistoryResponse[]`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.confirmation.not_found`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L122)
- **409** · [`temporal.confirmation.current_conflict`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L138), [`temporal.confirmation.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L130), [`temporal.confirmation.persistence`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L145)
- **422** · [`temporal.confirmation.invalid_input`](../../apps/backend/src/dante/modules/temporal/confirmation_api.py#L114)

</details>

<a id="famiglia-20"></a>

## Riconciliazione

La riconciliazione esprime una valutazione dell’esito. Mantenere i riferimenti alle evidenze precedenti e distinguere lista e storia.

Prove di famiglia · [reconciliation_api](../../apps/backend/tests/integration/temporal/test_reconciliation_api.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Record Outcome Reconciliation<br>[`temporal_record_outcome_reconciliation`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L188) | `POST outcomes/{outcome_ref}/reconciliations` | Sessione + CSRF | `ReconciliationCommand` · `action_code`, `evidence?`, `expected_material_state_ref?`, `operation_id`, `outcome_disposition_material_state_ref`, `purpose_code` | 200 `ReconciliationResponse`<br>201 `ReconciliationResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| List Outcome Reconciliations<br>[`temporal_list_outcome_reconciliations`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L239) | `GET outcomes/{outcome_ref}/reconciliations` | Sessione | — | 200 `ReconciliationResponse[]`<br>Errori 404, 422 |
| List Outcome Reconciliation History<br>[`temporal_list_outcome_reconciliation_history`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L266) | `GET reconciliations/{reconciliation_ref}/history` | Sessione | — | 200 `ReconciliationHistoryResponse[]`<br>Errori 404, 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.reconciliation.not_found`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L149)
- **409** · [`temporal.reconciliation.current_conflict`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L165), [`temporal.reconciliation.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L157), [`temporal.reconciliation.persistence`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L172)
- **422** · [`temporal.reconciliation.invalid_input`](../../apps/backend/src/dante/modules/temporal/reconciliation_api.py#L141)

</details>

<a id="famiglia-21"></a>

## Routine

La Routine governa un comportamento ripetibile. Pausa, ripresa e termine agiscono sulla Routine. Evitare di tradurli in transizioni di una Sessione. Per la cadenza usare la famiglia Recurrence.

Prove di famiglia · [routine_core](../../apps/backend/tests/integration/temporal/test_routine_core.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Routines<br>[`temporal_list_routines`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L173) | `GET routines` | Sessione | — | 200 `RoutineResponse[]` |
| Create Routine<br>[`temporal_create_routine`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L186) | `POST routines` | Sessione + CSRF | `CreateRoutineRequest` · `initial_recurrence_starts_on`, `initial_recurrence_wall_time?`, `life_area_ref`, `operation_id`, `tag_refs?`, `title` | 200 `RoutineResponse`<br>Errori 422 |
| Rename Routine<br>[`temporal_rename_routine`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L238) | `POST routines/{routine_ref}/rename` | Sessione + CSRF | `RenameRoutineRequest` · `expected_source_revision`, `operation_id`, `title` | 200 `RoutineMutationResponse`<br>Errori 422 |
| Pause Routine<br>[`temporal_pause_routine`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L255) | `POST routines/{routine_ref}/pause` | Sessione + CSRF | `RoutineMutationRequest` · `expected_source_revision`, `operation_id` | 200 `RoutineMutationResponse`<br>Errori 422 |
| Resume Routine<br>[`temporal_resume_routine`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L270) | `POST routines/{routine_ref}/resume` | Sessione + CSRF | `RoutineMutationRequest` · `expected_source_revision`, `operation_id` | 200 `RoutineMutationResponse`<br>Errori 422 |
| End Routine<br>[`temporal_end_routine`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L285) | `POST routines/{routine_ref}/end` | Sessione + CSRF | `RoutineMutationRequest` · `expected_source_revision`, `operation_id` | 200 `RoutineMutationResponse`<br>Errori 422 |
| Assign Life Area<br>[`temporal_assign_routine_life_area`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L300) | `PUT routines/{routine_ref}/life-area` | Sessione + CSRF | `AssignRoutineLifeAreaRequest` · `expected_assignment_revision`, `life_area_ref`, `operation_id` | 200 `RoutineLifeAreaResponse`<br>Errori 422 |
| Attach Tag<br>[`temporal_attach_routine_tag`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L349) | `POST routines/{routine_ref}/tags/{tag_ref}/attach` | Sessione + CSRF | `RoutineTagOperationRequest` · `operation_id` | 200 `RoutineTagEffectResponse`<br>Errori 422 |
| Detach Tag<br>[`temporal_detach_routine_tag`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L365) | `POST routines/{routine_ref}/tags/{tag_ref}/detach` | Sessione + CSRF | `RoutineTagOperationRequest` · `operation_id` | 200 `RoutineTagEffectResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.routine.unavailable`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L141)
- **409** · [`temporal.routine.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L133), [`temporal.routine.state_conflict`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L149)
- **422** · [`temporal.routine.invalid_input`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L125)
- **503** · [`temporal.routine.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/routine_api.py#L156)

</details>

<a id="famiglia-22"></a>

## Avvio della ricorrenza

Per un soggetto esistente usare l’avvio sull’identità corrente. Per una nuova serie scegliere la creazione dedicata. Verificare origine e prima istanza per gli Event, gestendo anche un riferimento nullo.

Prove di famiglia · [existing_activity_recurrence](../../apps/backend/tests/integration/temporal/test_existing_activity_recurrence.py), [recurring_event_create](../../apps/backend/tests/integration/temporal/test_recurring_event_create.py), [atomic_recurring_source_authoring](../../apps/backend/tests/integration/temporal/test_atomic_recurring_source_authoring.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Start Existing Activity Recurrence<br>[`temporal_start_existing_activity_recurrence`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L358) | `POST recurring/activities/{activity_ref}/start` | Sessione + CSRF | `StartExistingActivityRecurrenceRequest` · `envelope_schedule_ref`, `expected_placement_state_ref`, `expected_profile_revision`, `operation_id`, `recurrence` | 200 `RecurringAuthoringResponse`<br>Errori 422 |
| Start Existing Event Recurrence<br>[`temporal_start_existing_event_recurrence`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L391) | `POST recurring/events/{event_ref}/start` | Sessione + CSRF | `StartExistingEventRecurrenceRequest` · `expected_placement_state_ref`, `expected_profile_revision`, `operation_id`, `recurrence`, `schedule_ref` | 200 `RecurringAuthoringResponse`<br>Errori 422 |
| Get Existing Event Recurrence Seed<br>[`temporal_get_existing_event_recurrence_seed`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L424) | `GET recurring/events/{event_ref}/seed` | Sessione | — | 200 `uuid / null`<br>Errori 422 |
| Get Existing Event First Occurrence<br>[`temporal_get_existing_event_first_occurrence`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L447) | `GET recurring/events/{event_ref}/first-occurrence` | Sessione | — | 200 `uuid / null`<br>Errori 422 |
| Create Recurring Routine<br>[`temporal_create_recurring_routine`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L478) | `POST recurring/routines` | Sessione + CSRF | `CreateRecurringRoutineRequest` · `activity_template?`, `duration_minutes`, `life_area?`, `operation_id`, `recurrence`, `reminder_lead_minutes?`, `tag_refs?`, `title` | 200 `RecurringAuthoringResponse`<br>Errori 422 |
| Create Recurring Event<br>[`temporal_create_recurring_event`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L509) | `POST recurring/events` | Sessione + CSRF | `CreateRecurringEventRequest` · `agenda_parts?`, `description?`, `duration_days?`, `duration_minutes?`, `item_color_code?`, `life_area?`, `location?`, `objectives?`, `operation_id`, `placement_kind`, `placement_protected?`, `reality_mode?`, `recurrence`, `reminder_lead_minutes?`, `title` | 200 `RecurringAuthoringResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.recurring_authoring.unavailable`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L316)
- **409** · [`temporal.recurring_authoring.existing_conflict`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L249), [`temporal.recurring_authoring.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L286), [`temporal.recurring_authoring.state_conflict`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L297)
- **422** · [`temporal.recurring_authoring.existing_unsupported`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L241), [`temporal.recurring_authoring.invalid_input`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L267)
- **503** · [`temporal.recurring_authoring.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L335), [`temporal.recurring_authoring.unavailable`](../../apps/backend/src/dante/modules/temporal/recurring_authoring_api.py#L343)

</details>

<a id="famiglia-23"></a>

## Regola di ricorrenza

Leggere o sostituire la regola sul proprietario corretto. Una regola descrive una sequenza. La singola istanza ha identità distinta e richiede il percorso Occurrence.

Prove di famiglia · [routine_event_recurrence_authoring](../../apps/backend/tests/integration/temporal/test_routine_event_recurrence_authoring.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Routine Recurrence<br>[`temporal_get_routine_recurrence`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L298) | `GET routines/{routine_ref}/recurrence` | Sessione | — | 200 `RecurrenceStateResponse`<br>Errori 422 |
| Replace Routine Recurrence<br>[`temporal_replace_routine_recurrence`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L318) | `PUT routines/{routine_ref}/recurrence` | Sessione + CSRF | `ReplaceRecurrenceRequest` · `expected_material_state_ref?`, `operation_id`, `recurrence` | 200 `RecurrenceMutationResponse`<br>Errori 422 |
| Get Event Recurrence<br>[`temporal_get_event_recurrence`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L349) | `GET events/{event_ref}/recurrence` | Sessione | — | 200 `RecurrenceStateResponse / null`<br>Errori 422 |
| Replace Event Recurrence<br>[`temporal_replace_event_recurrence`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L367) | `PUT events/{event_ref}/recurrence` | Sessione + CSRF | `ReplaceRecurrenceRequest` · `expected_material_state_ref?`, `operation_id`, `recurrence` | 200 `RecurrenceMutationResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.recurrence.unavailable`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L217)
- **409** · [`temporal.recurrence.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L209), [`temporal.recurrence.state_conflict`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L225)
- **422** · [`temporal.recurrence.invalid_input`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L201)
- **503** · [`temporal.recurrence.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/recurrence_api.py#L232)

</details>

<a id="famiglia-24"></a>

## Ricorrenza avanzata

Distinguere sostituzione della regola e checkpoint. Il checkpoint può rendere persistenti istanze nella finestra. Non invocarlo come una semplice ricerca.

Prove di famiglia · [advanced_recurrence](../../apps/backend/tests/integration/temporal/test_advanced_recurrence.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Routine Advanced Recurrence<br>[`temporal_get_routine_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L299) | `GET routines/{source_ref}/advanced-recurrence` | Sessione | — | 200 `AdvancedRecurrenceResponse`<br>Errori 404, 422 |
| Replace Routine Advanced Recurrence<br>[`temporal_replace_routine_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L312) | `PUT routines/{source_ref}/advanced-recurrence` | Sessione + CSRF | `AdvancedElapsedRecurrenceRequest` · `anchor_mode_code`, `anchor_source_family?`, `anchor_source_native_ref?`, `effective_from`, `effective_until?`, `elapsed_seconds`, `expected_material_state_ref`, `expected_occurrence_count?`, `operation_id`, `range_kind?` | 200 `AdvancedRecurrenceResponse`<br>201 `AdvancedRecurrenceResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| Checkpoint Routine Advanced Recurrence<br>[`temporal_checkpoint_routine_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L332) | `POST routines/{source_ref}/advanced-recurrence/checkpoint` | Sessione + CSRF | `AdvancedCheckpointRequest` · `end_at_exclusive`, `governing_recurrence_state_ref`, `operation_id`, `start_at` | 200 `AdvancedCheckpointResponse`<br>201 `AdvancedCheckpointResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| Get Event Advanced Recurrence<br>[`temporal_get_event_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L348) | `GET events/{source_ref}/advanced-recurrence` | Sessione | — | 200 `AdvancedRecurrenceResponse`<br>Errori 404, 422 |
| Replace Event Advanced Recurrence<br>[`temporal_replace_event_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L361) | `PUT events/{source_ref}/advanced-recurrence` | Sessione + CSRF | `AdvancedElapsedRecurrenceRequest` · `anchor_mode_code`, `anchor_source_family?`, `anchor_source_native_ref?`, `effective_from`, `effective_until?`, `elapsed_seconds`, `expected_material_state_ref`, `expected_occurrence_count?`, `operation_id`, `range_kind?` | 200 `AdvancedRecurrenceResponse`<br>201 `AdvancedRecurrenceResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| Checkpoint Event Advanced Recurrence<br>[`temporal_checkpoint_event_advanced_recurrence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L381) | `POST events/{source_ref}/advanced-recurrence/checkpoint` | Sessione + CSRF | `AdvancedCheckpointRequest` · `end_at_exclusive`, `governing_recurrence_state_ref`, `operation_id`, `start_at` | 200 `AdvancedCheckpointResponse`<br>201 `AdvancedCheckpointResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.advanced_recurrence.unavailable`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L127)
- **409** · [`temporal.advanced_recurrence.current_conflict`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L143), [`temporal.advanced_recurrence.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L135), [`temporal.advanced_recurrence.persistence`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L150)
- **422** · [`temporal.advanced_recurrence.invalid_input`](../../apps/backend/src/dante/modules/temporal/advanced_recurrence_api.py#L119)

</details>

<a id="famiglia-25"></a>

## Istanze ed eccezioni

Separare checkpoint, eccezioni, aggiunte e skip. Per le modifiche leggere origine e inventario, scegliere perimetro e ottenere l’anteprima appropriata. Il POST di anteprima richiede il contesto protetto. L’accettazione rivalida i riferimenti. Rispettare le eccezioni protette.

Prove di famiglia · [occurrence_checkpoint](../../apps/backend/tests/integration/temporal/test_occurrence_checkpoint.py), [recurring_profile_scoped_edit](../../apps/backend/tests/integration/temporal/test_recurring_profile_scoped_edit.py), [recurring_instance_edit_scope_boundary](../../apps/backend/tests/integration/temporal/test_recurring_instance_edit_scope_boundary.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Checkpoint Routine Occurrences<br>[`temporal_checkpoint_routine_occurrences`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L650) | `POST routines/{routine_ref}/occurrences/checkpoint` | Sessione + CSRF | `OccurrenceCheckpointRequest` · `effective_zone_id`, `end_date_exclusive`, `operation_id`, `start_date` | 200 `OccurrenceCheckpointResponse`<br>Errori 422 |
| Checkpoint Event Occurrences<br>[`temporal_checkpoint_event_occurrences`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L665) | `POST events/{event_ref}/occurrences/checkpoint` | Sessione + CSRF | `OccurrenceCheckpointRequest` · `effective_zone_id`, `end_date_exclusive`, `operation_id`, `start_date` | 200 `OccurrenceCheckpointResponse`<br>Errori 422 |
| Checkpoint Occurrence Window<br>[`temporal_checkpoint_occurrence_window`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L680) | `POST occurrences/checkpoint` | Sessione + CSRF | `OccurrenceWindowCheckpointRequest` · `end_date_exclusive`, `operation_id`, `start_date` | 200 `OccurrenceWindowCheckpointResponse`<br>Errori 422 |
| Establish Occurrence Schedule<br>[`temporal_establish_occurrence_schedule`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L743) | `POST occurrences/{occurrence_ref}/schedule` | Sessione + CSRF | `EstablishOccurrenceScheduleRequest` · `operation_id`, `placement` | 201 `OccurrenceScheduleResponse`<br>Errori 422 |
| Create Routine Extra Occurrence<br>[`temporal_create_routine_extra_occurrence`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L834) | `POST routines/{routine_ref}/occurrences/extra` | Sessione + CSRF | `ExplicitExtraOccurrenceRequest` · `operation_id` | 200 `OccurrenceMutationResponse`<br>Errori 422 |
| Create Event Extra Occurrence<br>[`temporal_create_event_extra_occurrence`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L849) | `POST events/{event_ref}/occurrences/extra` | Sessione + CSRF | `ExplicitExtraOccurrenceRequest` · `operation_id` | 200 `OccurrenceMutationResponse`<br>Errori 422 |
| Get Occurrence<br>[`temporal_get_occurrence`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L864) | `GET occurrences/{occurrence_ref}` | Sessione | — | 200 `OccurrenceResponse`<br>Errori 422 |
| Get Occurrence Edit Inventory<br>[`temporal_get_occurrence_edit_inventory`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L883) | `GET occurrences/{occurrence_ref}/edit-inventory` | Sessione | — | 200 `OccurrenceEditInventoryResponse`<br>Errori 422 |
| Get Occurrence Profile Edit State<br>[`temporal_get_occurrence_profile_edit_state`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L969) | `GET occurrences/{occurrence_ref}/profile-edit-state` | Sessione | — | 200 `ScopedProfileEditStateResponse`<br>Errori 422 |
| Accept Event Occurrence Local Edit<br>[`temporal_accept_event_occurrence_local_edit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1019) | `POST occurrences/{occurrence_ref}/event-local-edit` | Sessione + CSRF | `EventOccurrenceLocalEditCommand` · `expected_recurrence_state_ref`, `expected_revision`, `objectives?`, `operation_id`, `placement_lock?`, `profile_patch?`, `reality?`, `reminder?`, `schedule?`, `structure` | 200 `ScopedProfileEditResponse`<br>Errori 422 |
| Get Occurrence Profile Edit Preview<br>[`temporal_get_occurrence_profile_edit_preview`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1351) | `GET occurrences/{occurrence_ref}/profile-edit-preview` | Sessione | Query `scope_code` | 200 `ScopedProfileEditPreviewResponse`<br>Errori 422 |
| Get Materialized Activity Occurrence<br>[`temporal_get_materialized_activity_occurrence`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1391) | `GET activities/{activity_ref}/recurrence-origin` | Sessione | — | 200 `MaterializedActivityOriginResponse`<br>Errori 422 |
| Accept Occurrence Profile Edit<br>[`temporal_accept_occurrence_profile_edit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1427) | `POST occurrences/{occurrence_ref}/profile-edit` | Sessione + CSRF | `ScopedProfileEditCommand` · `expected_preview_fingerprint?`, `expected_recurrence_state_ref`, `expected_revision`, `operation_id`, `profile_patch`, `scope_code` | 200 `ScopedProfileEditResponse`<br>Errori 422 |
| Get Recurring Series Edit Source<br>[`temporal_get_recurring_series_edit_source`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1573) | `GET occurrences/{occurrence_ref}/series-edit-source` | Sessione | — | 200 `RecurringSeriesSourceResponse`<br>Errori 422 |
| Get Recurring Event Occurrence Detail<br>[`temporal_get_recurring_event_occurrence_detail`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1614) | `GET occurrences/{occurrence_ref}/event-detail` | Sessione | — | 200 `EventResponse`<br>Errori 422 |
| Get Recurring Event Occurrence Expected Participation<br>[`temporal_get_recurring_event_occurrence_expected_participation`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1739) | `GET occurrences/{occurrence_ref}/expected-participation` | Sessione | — | 200 `OccurrenceExpectedParticipationResponse[]`<br>Errori 422 |
| Preview Recurring Series Edit<br>[`temporal_preview_recurring_series_edit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1867) | `POST occurrences/{occurrence_ref}/series-edit-preview` | Sessione + CSRF | `RecurringSeriesEditCommand` · `expected_preview_fingerprint?`, `expected_recurrence_state_ref`, `expected_revision`, `operation_id`, `profile_patch?`, `recurrence`, `scope_code`, `structure_snapshot` | 200 `RecurringSeriesEditPreviewResponse`<br>Errori 422 |
| Accept Recurring Series Edit<br>[`temporal_accept_recurring_series_edit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1923) | `POST occurrences/{occurrence_ref}/series-edit` | Sessione + CSRF | `RecurringSeriesEditCommand` · `expected_preview_fingerprint?`, `expected_recurrence_state_ref`, `expected_revision`, `operation_id`, `profile_patch?`, `recurrence`, `scope_code`, `structure_snapshot` | 200 `RecurringSeriesEditResponse`<br>Errori 422 |
| Skip Occurrence<br>[`temporal_skip_occurrence`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1975) | `POST occurrences/{occurrence_ref}/skip` | Sessione + CSRF | `SkipOccurrenceRequest` · `operation_id`, `reason?` | 200 `OccurrenceMutationResponse`<br>Errori 422 |
| Exclude Routine Occurrence Coordinate<br>[`temporal_exclude_routine_occurrence_coordinate`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L2027) | `POST routines/{routine_ref}/occurrences/exclusions` | Sessione + CSRF | `StructuralExclusionRequest` · `coordinate`, `governing_recurrence_state_ref`, `operation_id` | 200 `StructuralExclusionResponse`<br>Errori 422 |
| Exclude Event Occurrence Coordinate<br>[`temporal_exclude_event_occurrence_coordinate`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L2042) | `POST events/{event_ref}/occurrences/exclusions` | Sessione + CSRF | `StructuralExclusionRequest` · `coordinate`, `governing_recurrence_state_ref`, `operation_id` | 200 `StructuralExclusionResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.occurrence.unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L573), [`temporal.recurrence_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L913)
- **409** · [`temporal.event_edit.conflict`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1328), [`temporal.occurrence.already_skipped`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L557), [`temporal.occurrence.exclusion_materialized`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L565), [`temporal.occurrence.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L549), [`temporal.occurrence.schedule_operation_id_reused`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L777), [`temporal.occurrence.source_inactive`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L581), [`temporal.recurrence_edit.conflict`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L930), [`temporal.recurring_series.stale`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1558)
- **422** · [`temporal.event_edit.invalid_change`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1313), [`temporal.occurrence.checkpoint_limit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L541), [`temporal.occurrence.edit_inventory_limit`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L525), [`temporal.occurrence.invalid_input`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L533), [`temporal.occurrence.schedule_invalid`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L761), [`temporal.recurrence_edit.invalid`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L947)
- **503** · [`temporal.event_edit.unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L1336), [`temporal.occurrence.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L588), [`temporal.occurrence.schedule_unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L785), [`temporal.recurrence_edit.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L954), [`temporal.recurrence_edit.read_failed`](../../apps/backend/src/dante/modules/temporal/occurrence_api.py#L995)

</details>

<a id="famiglia-26"></a>

## Rinnovi

La lista restituisce gli avvisi applicabili. Una decisione si riferisce alla coppia owner e sorgente. Verificarla con una nuova lettura. I test UI a risposta controllata non provano il rinnovo sul server.

Prove di famiglia · [recurring_admission_guard](../../apps/backend/tests/integration/temporal/test_recurring_admission_guard.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Renewal Notices<br>[`temporal_list_open_recurrence_allowances`](../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance_api.py#L84) | `GET open-recurrence-allowances` | Sessione | — | 200 `RenewalNoticeResponse[]` |
| Decide Renewal<br>[`temporal_decide_open_recurrence_allowance`](../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance_api.py#L104) | `POST open-recurrence-allowances/{owner}/{source_ref}/decision` | Sessione + CSRF | `RenewalDecisionRequest` · `decision`, `expected_material_state_ref`, `expected_revision`, `operation_id` | 204 `senza corpo`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.recurrence.allowance_unavailable`](../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance_api.py#L54)
- **409** · [`temporal.recurrence.allowance_conflict`](../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance_api.py#L62)
- **503** · [`temporal.recurrence.allowance_persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance_api.py#L69)

</details>

<a id="famiglia-27"></a>

## Aree di vita

Ordine, visibilità, aspetto, nome e archiviazione sono comandi distinti. Rileggere il catalogo condiviso dopo una modifica. Un’area archiviata e una temporaneamente nascosta hanno semantiche diverse.

Prove di famiglia · [life_area_catalog](../../apps/backend/tests/integration/temporal/test_life_area_catalog.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Create Life Area<br>[`temporal_create_life_area`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L179) | `POST life-areas` | Sessione + CSRF | `CreateLifeAreaRequest` · `name`, `operation_id` | 201 `LifeAreaResponse`<br>Errori 422 |
| List Life Areas<br>[`temporal_list_life_areas`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L200) | `GET life-areas` | Sessione | — | 200 `LifeAreaResponse[]` |
| Reorder Life Areas<br>[`temporal_reorder_life_areas`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L214) | `PUT life-areas/order` | Sessione + CSRF | `ReorderLifeAreasRequest` · `entries`, `operation_id` | 200 `LifeAreaReorderResponse`<br>Errori 422 |
| Rename Life Area<br>[`temporal_rename_life_area`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L270) | `PATCH life-areas/{life_area_ref}/name` | Sessione + CSRF | `RenameLifeAreaRequest` · `expected_revision`, `name`, `operation_id` | 200 `LifeAreaMutationResponse`<br>Errori 422 |
| Archive Life Area<br>[`temporal_archive_life_area`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L287) | `POST life-areas/{life_area_ref}/archive` | Sessione + CSRF | `MutationRequest` · `expected_revision`, `operation_id` | 200 `LifeAreaMutationResponse`<br>Errori 422 |
| Set Life Area Visibility<br>[`temporal_set_life_area_visibility`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L302) | `PUT life-areas/{life_area_ref}/visibility` | Sessione + CSRF | `VisibilityLifeAreaRequest` · `expected_revision`, `hidden`, `operation_id` | 200 `LifeAreaMutationResponse`<br>Errori 422 |
| Set Life Area Appearance<br>[`temporal_set_life_area_appearance`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L319) | `PUT life-areas/{life_area_ref}/appearance` | Sessione + CSRF | `AppearanceLifeAreaRequest` · `color_code?`, `expected_revision`, `icon_code?`, `operation_id` | 200 `LifeAreaMutationResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.life_area.not_found`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L131)
- **409** · [`temporal.life_area.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L140), [`temporal.life_area.state_conflict`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L149)
- **422** · [`temporal.life_area.invalid_input`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L122)
- **503** · [`temporal.life_area.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/life_area_api.py#L157)

</details>

<a id="famiglia-28"></a>

## Area primaria

Distinguere il catalogo dalle associazioni e dagli elementi senza area. Usare il percorso del soggetto e rispettare le eccezioni locali delle istanze.

Prove di famiglia · [primary_life_area_assignment](../../apps/backend/tests/integration/temporal/test_primary_life_area_assignment.py), [recurring_series_life_area](../../apps/backend/tests/integration/temporal/test_recurring_series_life_area.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Life Area Assignments<br>[`temporal_list_life_area_assignments`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L152) | `GET life-area-assignments` | Sessione | — | 200 `LifeAreaAssignmentResponse[]` |
| List Unassigned Life Area Items<br>[`temporal_list_unassigned_life_area_items`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L168) | `GET life-area-assignments/unassigned` | Sessione | — | 200 `UnassignedLifeAreaItemResponse[]` |
| Assign Activity Life Area<br>[`temporal_assign_activity_life_area`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L210) | `PUT life-area-assignments/activities/{activity_ref}` | Sessione + CSRF | `AssignLifeAreaRequest` · `expected_assignment_revision`, `life_area_ref`, `operation_id` | 200 `LifeAreaAssignmentResponse`<br>Errori 422 |
| Assign Event Life Area<br>[`temporal_assign_event_life_area`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L232) | `PUT life-area-assignments/events/{event_ref}` | Sessione + CSRF | `AssignLifeAreaRequest` · `expected_assignment_revision`, `life_area_ref`, `operation_id` | 200 `LifeAreaAssignmentResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.life_area_assignment.not_found`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L102)
- **409** · [`temporal.life_area_assignment.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L111), [`temporal.life_area_assignment.revision_conflict`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L120)
- **422** · [`temporal.life_area_assignment.invalid_input`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L93)
- **503** · [`temporal.life_area_assignment.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/life_area_assignment_api.py#L128)

</details>

<a id="famiglia-29"></a>

## Tag secondari

Il catalogo dei tag e le associazioni sui soggetti hanno cicli diversi. Staccare un tag da un elemento non archivia il tag. Anche le Routine hanno percorsi propri.

Prove di famiglia · [secondary_tags](../../apps/backend/tests/integration/temporal/test_secondary_tags.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Create Tag<br>[`temporal_create_product_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L163) | `POST tags` | Sessione + CSRF | `CreateProductTagRequest` · `name`, `operation_id` | 201 `ProductTagResponse`<br>Errori 422 |
| List Tags<br>[`temporal_list_product_tags`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L186) | `GET tags` | Sessione | — | 200 `ProductTagResponse[]` |
| Rename Tag<br>[`temporal_rename_product_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L202) | `PUT tags/{tag_ref}/name` | Sessione + CSRF | `RenameProductTagRequest` · `expected_revision`, `name`, `operation_id` | 200 `ProductTagMutationResponse`<br>Errori 422 |
| Archive Tag<br>[`temporal_archive_product_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L231) | `POST tags/{tag_ref}/archive` | Sessione + CSRF | `ArchiveProductTagRequest` · `expected_revision`, `operation_id` | 200 `ProductTagMutationResponse`<br>Errori 422 |
| List Item Tags<br>[`temporal_list_item_tags`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L259) | `GET tags/assignments` | Sessione | — | 200 `ProductTagEdgeResponse[]` |
| Attach Activity Tag<br>[`temporal_attach_activity_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L310) | `POST activities/{activity_ref}/tags/{tag_ref}/attach` | Sessione + CSRF | `TagOperationRequest` · `operation_id` | 200 `ProductTagEffectResponse`<br>Errori 422 |
| Detach Activity Tag<br>[`temporal_detach_activity_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L335) | `POST activities/{activity_ref}/tags/{tag_ref}/detach` | Sessione + CSRF | `TagOperationRequest` · `operation_id` | 200 `ProductTagEffectResponse`<br>Errori 422 |
| Attach Event Tag<br>[`temporal_attach_event_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L360) | `POST events/{event_ref}/tags/{tag_ref}/attach` | Sessione + CSRF | `TagOperationRequest` · `operation_id` | 200 `ProductTagEffectResponse`<br>Errori 422 |
| Detach Event Tag<br>[`temporal_detach_event_tag`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L378) | `POST events/{event_ref}/tags/{tag_ref}/detach` | Sessione + CSRF | `TagOperationRequest` · `operation_id` | 200 `ProductTagEffectResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.tag.unavailable`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L109)
- **409** · [`temporal.tag.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L100), [`temporal.tag.state_conflict`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L118)
- **422** · [`temporal.tag.invalid_input`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L91)
- **503** · [`temporal.tag.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/product_tag_api.py#L126)

</details>

<a id="famiglia-30"></a>

## Responsabilità e persone

Distinguere referente personale, responsabilità ed eventuale partecipazione attesa. Una persona citata non ottiene accesso, delega o invito automatico.

Prove di famiglia · [responsibility_participation_person_journey](../../apps/backend/tests/integration/temporal/test_responsibility_participation_person_journey.py), [person_referents](../../apps/backend/tests/integration/temporal/test_person_referents.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Set Activity Responsibility<br>[`temporal_set_activity_responsibility`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L259) | `PUT activities/{activity_ref}/responsibility` | Sessione + CSRF | `SetResponsibilityRequest` · `expected_holder?`, `holder?`, `operation_id` | 200 `ResponsibilityResponse`<br>Errori 422 |
| Get Activity Responsibility<br>[`temporal_get_activity_responsibility`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L274) | `GET activities/{activity_ref}/responsibility` | Sessione | — | 200 `ResponsibilityResponse`<br>Errori 422 |
| Set Event Responsibility<br>[`temporal_set_event_responsibility`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L288) | `PUT events/{event_ref}/responsibility` | Sessione + CSRF | `SetResponsibilityRequest` · `expected_holder?`, `holder?`, `operation_id` | 200 `ResponsibilityResponse`<br>Errori 422 |
| Get Event Responsibility<br>[`temporal_get_event_responsibility`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L303) | `GET events/{event_ref}/responsibility` | Sessione | — | 200 `ResponsibilityResponse`<br>Errori 422 |
| Set Event Expected Participation<br>[`temporal_set_event_expected_participation`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L317) | `PUT events/{event_ref}/expected-participation` | Sessione + CSRF | `SetExpectedParticipationRequest` · `expected_requirement_code?`, `operation_id`, `participant`, `requirement_code?` | 200 `ExpectedParticipationResponse`<br>Errori 422 |
| List Event Expected Participation<br>[`temporal_list_event_expected_participation`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L348) | `GET events/{event_ref}/expected-participation` | Sessione | — | 200 `ExpectedParticipationResponse[]`<br>Errori 422 |
| List Person Referents<br>[`temporal_list_person_referents`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L368) | `GET person-referents` | Sessione | — | 200 `PersonReferentResponse[]` |
| Create Person Referent<br>[`temporal_create_person_referent`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L388) | `POST person-referents` | Sessione + CSRF | `CreatePersonReferentRequest` · `display_label`, `operation_id` | 201 `PersonReferentResponse`<br>Errori 422 |
| Rename Person Referent<br>[`temporal_rename_person_referent`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L410) | `PATCH person-referents/{person_ref}` | Sessione + CSRF | `RenamePersonReferentRequest` · `display_label`, `expected_revision`, `operation_id` | 200 `PersonReferentResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.responsibility.not_found`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L181)
- **409** · [`temporal.responsibility.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L189), [`temporal.responsibility.persistence`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L204), [`temporal.responsibility.state_conflict`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L197)
- **422** · [`temporal.responsibility.invalid_input`](../../apps/backend/src/dante/modules/temporal/responsibility_participation_api.py#L173)

</details>

<a id="famiglia-31"></a>

## Creazione con vincoli

Inviare insieme l’intenzione e i vincoli previsti dal comando atomico. In caso di rifiuto non riprovare rimuovendo i vincoli.

Prove di famiglia · [activity_constraint_atomic_authoring](../../apps/backend/tests/integration/temporal/test_activity_constraint_atomic_authoring.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Temporal Create Constrained Activity<br>[`temporal_create_constrained_activity`](../../apps/backend/src/dante/modules/temporal/constrained_activity_api.py#L74) | `POST activities/constrained` | Sessione + CSRF | `CreateConstrainedActivityRequest` · `life_area_ref`, `operation_id`, `rules`, `session_capture_mode?`, `title` | 201 `ConstrainedActivityResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **409** · [`temporal.activity.constrained_operation_id_reused`](../../apps/backend/src/dante/modules/temporal/constrained_activity_api.py#L102)
- **422** · [`temporal.activity.invalid_constrained_create`](../../apps/backend/src/dante/modules/temporal/constrained_activity_api.py#L93), [`temporal.activity.life_area_unavailable`](../../apps/backend/src/dante/modules/temporal/constrained_activity_api.py#L111)
- **503** · [`temporal.activity.constrained_persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/constrained_activity_api.py#L120)

</details>

<a id="famiglia-32"></a>

## Vincoli temporali

Distinguere valutazione di una proposta, creazione, modifica della regola e ritiro. Una valutazione positiva non riserva lo spazio e non accetta un nuovo Schedule.

Prove di famiglia · [temporal_constraint_application](../../apps/backend/tests/integration/temporal/test_temporal_constraint_application.py), [schedule_hard_constraint_guard](../../apps/backend/tests/integration/temporal/test_schedule_hard_constraint_guard.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Create Temporal Constraint<br>[`temporal_create_constraint`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L568) | `POST constraints` | Sessione + CSRF | `CreateTemporalConstraintRequest` · `operation_id`, `rule`, `subject_ref` | 201 `CreatedTemporalConstraintResponse`<br>Errori 422 |
| Revise Temporal Constraint Rule<br>[`temporal_revise_constraint_rule`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L607) | `PATCH constraints/{constraint_ref}/rule` | Sessione + CSRF | `ReviseTemporalConstraintRequest` · `expected_material_state_ref`, `operation_id`, `rule` | 200 `RevisedTemporalConstraintResponse`<br>Errori 422 |
| Retire Temporal Constraint<br>[`temporal_retire_constraint`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L648) | `POST constraints/{constraint_ref}/retire` | Sessione + CSRF | `RetireTemporalConstraintRequest` · `expected_material_state_ref`, `operation_id` | 200 `RetiredTemporalConstraintResponse`<br>Errori 422 |
| Evaluate Temporal Constraints<br>[`temporal_evaluate_constraints`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L688) | `POST constraints/evaluate` | Sessione | `EvaluateTemporalConstraintsRequest` · `placement`, `subject_ref` | 200 `TemporalConstraintEvaluationResponse`<br>Errori 422 |
| Get Temporal Constraint<br>[`temporal_get_constraint`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L725) | `GET constraints/{constraint_ref}` | Sessione | — | 200 `TemporalConstraintResponse`<br>Errori 422 |
| List Temporal Constraints By Subject<br>[`temporal_list_constraints_by_subject`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L758) | `GET constraints` | Sessione | Query `subject_ref` | 200 `TemporalConstraintListResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.constraint.not_found`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L519)
- **409** · [`temporal.constraint.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L530), [`temporal.constraint.state_conflict`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L541)
- **422** · [`temporal.constraint.invalid_create`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L583), [`temporal.constraint.invalid_evaluation`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L705), [`temporal.constraint.invalid_reference`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L738), [`temporal.constraint.invalid_retirement`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L664), [`temporal.constraint.invalid_revision`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L624), [`temporal.constraint.invalid_subject_reference`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L771)
- **503** · [`temporal.constraint.persistence_unavailable`](../../apps/backend/src/dante/modules/temporal/temporal_constraint_api.py#L552)

</details>

<a id="famiglia-33"></a>

## Condizioni sulla realizzazione

Identificare la condizione e la realizzazione di riferimento. Consultazione e registrazione di una valutazione hanno effetti diversi. L’evidenza di una condizione non conclude l’attività.

Prove di famiglia · [conditional_temporal_api](../../apps/backend/tests/integration/temporal/test_conditional_temporal_api.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Create Actual Realization Condition<br>[`temporal_create_actual_realization_condition`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L176) | `POST conditions/actual-realization` | Sessione + CSRF | `ActualRealizationConditionRequest` · `operation_id`, `subject_kind`, `subject_native_ref` | 200 `ActualRealizationConditionResponse`<br>201 `ActualRealizationConditionResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| Find Actual Realization Condition<br>[`temporal_find_actual_realization_condition`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L209) | `GET conditions/actual-realization` | Sessione | Query `subject_kind`, `subject_native_ref` | 200 `ActualRealizationConditionResponse`<br>Errori 401, 404, 422 |
| Get Actual Realization Condition<br>[`temporal_get_actual_realization_condition`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L241) | `GET conditions/actual-realization/{condition_ref}` | Sessione | — | 200 `ActualRealizationConditionResponse`<br>Errori 401, 404, 422 |
| Evaluate Actual Realization Condition<br>[`temporal_evaluate_actual_realization_condition`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L268) | `POST conditions/actual-realization/{condition_ref}/evaluations` | Sessione + CSRF | `ConditionalEvaluationRequest` · `operation_id` | 200 `ConditionalEvaluationResponse`<br>201 `ConditionalEvaluationResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.conditional.not_found`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L119)
- **409** · [`temporal.conditional.operation_id_reused`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L127), [`temporal.conditional.persistence`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L134)
- **422** · [`temporal.conditional.invalid_input`](../../apps/backend/src/dante/modules/temporal/conditional_temporal_api.py#L111)

</details>

<a id="famiglia-34"></a>

## Politica di spostamento

Configurare la politica sullo Schedule selezionato. Modificare la politica non sposta automaticamente la collocazione.

Prove di famiglia · [movement_policy_core](../../apps/backend/tests/integration/temporal/test_movement_policy_core.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Set Self Schedule Movement Policy<br>[`temporal_set_self_schedule_movement_policy`](../../apps/backend/src/dante/modules/temporal/movement_policy_api.py#L68) | `PUT schedules/{schedule_ref}/movement-policy` | Sessione + CSRF | `SetMovementPolicyBody` · `acceptance_path`, `automatic_movement`, `expected_material_state_ref`, `operation_id` | 200 `MovementPolicyMutationResponse`<br>Errori 401, 403, 404, 409, 422, 503 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.movement_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/movement_policy_api.py#L102)
- **409** · [`temporal.movement_policy.conflict`](../../apps/backend/src/dante/modules/temporal/movement_policy_api.py#L110)
- **422** · [`temporal.movement_policy.invalid`](../../apps/backend/src/dante/modules/temporal/movement_policy_api.py#L94)
- **503** · [`temporal.movement_policy.unavailable`](../../apps/backend/src/dante/modules/temporal/movement_policy_api.py#L126)

</details>

<a id="famiglia-35"></a>

## Blocco della collocazione

Rileggere il blocco prima di proporre uno spostamento. Non disattivarlo automaticamente per superare un rifiuto.

Prove di famiglia · [governed_schedule_move](../../apps/backend/tests/integration/temporal/test_governed_schedule_move.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Self Schedule Placement Lock<br>[`temporal_get_self_schedule_placement_lock`](../../apps/backend/src/dante/modules/temporal/placement_lock_api.py#L93) | `GET schedules/{schedule_ref}/placement-lock` | Sessione | — | 200 `PlacementLockResponse`<br>Errori 422 |
| Set Self Schedule Placement Lock<br>[`temporal_set_self_schedule_placement_lock`](../../apps/backend/src/dante/modules/temporal/placement_lock_api.py#L116) | `PUT schedules/{schedule_ref}/placement-lock` | Sessione + CSRF | `PlacementLockRequest` · `expected_revision?`, `locked` | 200 `PlacementLockResponse`<br>Errori 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.placement_lock.not_found`](../../apps/backend/src/dante/modules/temporal/placement_lock_api.py#L63)
- **409** · [`temporal.placement_lock.conflict`](../../apps/backend/src/dante/modules/temporal/placement_lock_api.py#L71)
- **503** · [`temporal.placement_lock.unavailable`](../../apps/backend/src/dante/modules/temporal/placement_lock_api.py#L78)

</details>

<a id="famiglia-36"></a>

## Promemoria

Configurare sullo Schedule accettato. Verificare la rilettura della configurazione. Il contratto non dimostra la consegna di una notifica.

Prove di famiglia · [schedule_reminder](../../apps/backend/tests/integration/temporal/test_schedule_reminder.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Get Schedule Reminder<br>[`temporal_get_schedule_reminder`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L119) | `GET schedules/{schedule_ref}/reminder` | Sessione | — | 200 `ScheduleReminderResponse`<br>Errori 400, 401, 404, 422, 500 |
| Configure Schedule Reminder<br>[`temporal_configure_schedule_reminder`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L152) | `PUT schedules/{schedule_ref}/reminder` | Sessione + CSRF | `ScheduleReminderRequest` · `enabled`, `expected_material_state_ref?`, `lead_minutes`, `operation_id` | 200 `ScheduleReminderResponse`<br>201 `ScheduleReminderResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.reminder.schedule_unavailable`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L70)
- **409** · [`temporal.reminder.conflict`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L78), [`temporal.reminder.persistence`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L85)
- **422** · [`temporal.reminder.invalid_input`](../../apps/backend/src/dante/modules/temporal/schedule_reminder_api.py#L62)

</details>

<a id="famiglia-37"></a>

## Piani e passi

Leggere la struttura corrente prima di sostituirla. La valutazione di eseguibilità del passo non esegue il passo e non avvia una Sessione.

Prove di famiglia · [plan_work](../../apps/backend/tests/integration/temporal/test_plan_work.py), [plan_structure_dependency_execution_journey](../../apps/backend/tests/integration/temporal/test_plan_structure_dependency_execution_journey.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Self Plans<br>[`temporal_list_self_plans`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L208) | `GET plans` | Sessione | — | 200 `PlanWorkResponse[]`<br>Errori 400, 401, 500 |
| Get Self Plan<br>[`temporal_get_self_plan`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L232) | `GET plans/{plan_ref}` | Sessione | — | 200 `PlanWorkResponse`<br>Errori 400, 401, 404, 422, 500 |
| Create Self Plan<br>[`temporal_create_self_plan`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L261) | `POST plans` | Sessione + CSRF | `CreatePlanBody` · `operation_id`, `title` | 200 `PlanWorkResponse`<br>201 `PlanWorkResponse`<br>Errori 400, 401, 403, 409, 422, 500 |
| Replace Self Plan Work<br>[`temporal_replace_self_plan_work`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L298) | `PUT plans/{plan_ref}` | Sessione + CSRF | `ReplacePlanBody` · `expected_state_ref`, `operation_id`, `steps`, `title` | 200 `PlanWorkResponse`<br>Errori 400, 401, 403, 404, 409, 422, 500 |
| Assess Plan Step Execution<br>[`temporal_assess_plan_step_execution`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L344) | `POST plans/{plan_ref}/steps/{step_ref}/execution/assess` | Sessione | `AssessExecutionBody` · `expected_state_ref`, `merge_pair?`, `slices` | 200 `ExecutionAssessmentResponse`<br>Errori 404, 409, 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.plan.unavailable`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L174)
- **409** · [`temporal.plan.conflict`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L182), [`temporal.plan.persistence`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L189)
- **422** · [`temporal.plan.invalid_input`](../../apps/backend/src/dante/modules/temporal/plan_work_api.py#L166)

</details>

<a id="famiglia-38"></a>

## Dipendenze fra passi

Rispettare il riferimento del piano e della dipendenza. Verificare l’ordine risultante e conservare la distinzione tra versione corrente e storia.

Prove di famiglia · [plan_dependency](../../apps/backend/tests/integration/temporal/test_plan_dependency.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| List Self Plan Dependencies<br>[`temporal_list_self_plan_dependencies`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L160) | `GET plans/{plan_ref}/dependencies` | Sessione | — | 200 `PlanDependencyResponse[]`<br>Errori 400, 401, 422 |
| Get Self Plan Dependency<br>[`temporal_get_self_plan_dependency`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L186) | `GET plans/{plan_ref}/dependencies/{dependency_ref}` | Sessione | — | 200 `PlanDependencyResponse`<br>Errori 400, 401, 404, 422 |
| List Self Plan Dependency History<br>[`temporal_list_self_plan_dependency_history`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L215) | `GET plans/{plan_ref}/dependencies/{dependency_ref}/history` | Sessione | — | 200 `PlanDependencyHistoryResponse[]`<br>Errori 400, 401, 404, 422 |
| Create Self Plan Dependency<br>[`temporal_create_self_plan_dependency`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L256) | `POST plans/{plan_ref}/dependencies` | Sessione + CSRF | `CreatePlanDependencyBody` · `dependent_step_ref`, `disposition_code?`, `operation_id`, `prerequisite_step_ref`, `qualifier_code` | 200 `PlanDependencyResponse`<br>201 `PlanDependencyResponse`<br>Errori 400, 401, 403, 404, 409, 422 |
| Revise Self Plan Dependency<br>[`temporal_revise_self_plan_dependency`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L297) | `PUT plans/{plan_ref}/dependencies/{dependency_ref}` | Sessione + CSRF | `RevisePlanDependencyBody` · `active?`, `dependent_step_ref`, `disposition_code?`, `expected_state_ref`, `operation_id`, `prerequisite_step_ref`, `qualifier_code` | 200 `PlanDependencyResponse`<br>Errori 400, 401, 403, 404, 409, 422 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.plan_dependency.unavailable`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L130)
- **409** · [`temporal.plan_dependency.conflict`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L138), [`temporal.plan_dependency.persistence`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L145)
- **422** · [`temporal.plan_dependency.invalid_input`](../../apps/backend/src/dante/modules/temporal/plan_dependency_api.py#L122)

</details>

<a id="famiglia-39"></a>

## Conflitti del piano

La diagnosi segnala incompatibilità. Non applica automaticamente correzioni.

Prove di famiglia · [plan_conflict](../../apps/backend/tests/integration/temporal/test_plan_conflict.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Diagnose Self Plan Conflicts<br>[`temporal_diagnose_self_plan_conflicts`](../../apps/backend/src/dante/modules/temporal/plan_conflict_api.py#L118) | `GET plans/{plan_ref}/conflicts` | Sessione | Query `expected_state_ref` | 200 `PlanDiagnosisResponse`<br>Errori 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.plan_conflict.unavailable`](../../apps/backend/src/dante/modules/temporal/plan_conflict_api.py#L133)
- **409** · [`temporal.plan_conflict.stale`](../../apps/backend/src/dante/modules/temporal/plan_conflict_api.py#L149), [`temporal.plan_conflict.unreadable`](../../apps/backend/src/dante/modules/temporal/plan_conflict_api.py#L161)
- **422** · [`temporal.plan_conflict.limit`](../../apps/backend/src/dante/modules/temporal/plan_conflict_api.py#L141)

</details>

<a id="famiglia-40"></a>

## Ricerca di alternative

Leggere alternative per il singolo passo. La ricerca non crea una prenotazione e non garantisce accettazione successiva.

Prove di famiglia · [plan_candidate](../../apps/backend/tests/integration/temporal/test_plan_candidate.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Search Self Plan Step Candidates<br>[`temporal_search_self_plan_step_candidates`](../../apps/backend/src/dante/modules/temporal/plan_candidate_api.py#L104) | `GET plans/{plan_ref}/steps/{step_ref}/candidates` | Sessione | Query `expected_state_ref` | 200 `PlanCandidateResponse`<br>Errori 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.plan_candidate.unavailable`](../../apps/backend/src/dante/modules/temporal/plan_candidate_api.py#L121)
- **409** · [`temporal.plan_candidate.stale`](../../apps/backend/src/dante/modules/temporal/plan_candidate_api.py#L137), [`temporal.plan_candidate.unreadable`](../../apps/backend/src/dante/modules/temporal/plan_candidate_api.py#L150)
- **422** · [`temporal.plan_candidate.limit`](../../apps/backend/src/dante/modules/temporal/plan_candidate_api.py#L129)

</details>

<a id="famiglia-41"></a>

## Proposta e conferma

Una richiesta di spostamento genera una proposta da rivedere. Confermare solo il riferimento scelto dopo la revisione. Verificare il nuovo stato e trattare eventuali conflitti come una nuova decisione.

Prove di famiglia · [plan_admission](../../apps/backend/tests/integration/temporal/test_plan_admission.py), [plan_diagnosis_candidate_admission_journey](../../apps/backend/tests/integration/temporal/test_plan_diagnosis_candidate_admission_journey.py)

| Operazione e gestore | Metodo e percorso | Contesto | Query e corpo | Risposte HTTP dichiarate |
| --- | --- | --- | --- | --- |
| Request Reviewed Plan Candidate Move<br>[`temporal_request_reviewed_plan_candidate_move`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L161) | `POST plans/{plan_ref}/steps/{step_ref}/candidate-moves` | Sessione + CSRF | `ReviewedMoveBody` · `basis_fingerprint`, `ends_at`, `expected_plan_state_ref`, `expected_policy_state_ref`, `expected_schedule_ref`, `expected_schedule_state_ref`, `operation_id`, `starts_at` | 200 `PlanAdmissionResponse`<br>Errori 401, 403, 404, 409, 422, 500 |
| Confirm Reviewed Plan Candidate Move<br>[`temporal_confirm_reviewed_plan_candidate_move`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L195) | `POST plans/{plan_ref}/steps/{step_ref}/candidate-moves/{proposal_ref}/confirm` | Sessione + CSRF | `ReviewedMoveBody` · `basis_fingerprint`, `ends_at`, `expected_plan_state_ref`, `expected_policy_state_ref`, `expected_schedule_ref`, `expected_schedule_state_ref`, `operation_id`, `starts_at` | 200 `PlanAdmissionResponse`<br>Errori 401, 403, 404, 409, 422, 500 |

<details>
<summary>Errori espliciti del modulo, per stato HTTP</summary>

- **404** · [`temporal.plan_admission.unavailable`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L97)
- **409** · [`temporal.plan_admission.blocked`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L105), [`temporal.plan_admission.operation_reused`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L113), [`temporal.plan_admission.stale`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L130)
- **422** · [`temporal.plan_admission.limit`](../../apps/backend/src/dante/modules/temporal/plan_admission_api.py#L138)

</details>
