# Timeline · comportamento e componenti

Riferimento funzionale del candidato al 18 dicembre 2026. Per ciascuna azione seguire
il componente, la famiglia nel [catalogo delle API](../../architecture/temporal-api.md)
e la relativa prova. Le decisioni di dominio collegate prevalgono sui resoconti datati.
Il [registro delle verifiche](../../workstreams/timeline-temporal-operational-map.md)
distingue il comportamento previsto dalle prove effettivamente svolte.

## Dalla vista alla modifica

| Superficie | Comportamento e fonte | API da seguire |
| --- | --- | --- |
| [Home](../../../apps/web/src/features/home/ui/home-page.tsx) e [Timeline](../../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx) | La vista continua mantiene la finestra di scorrimento. Giorno lavora sulla data selezionata. La data osservata alimenta le letture delle Sessioni. La vista settimanale resta rinviata. | [Finestra e Schedule](../../architecture/temporal-api.md#famiglia-1) |
| [Giorni](../../../apps/web/src/features/home/ui/timeline/timeline-day-stream.tsx) e [barre](../../../apps/web/src/features/home/ui/timeline/timeline-all-day-layer.tsx) | La scala elastica lascia spazio alle card corte. I periodi a date e gli intervalli precisi oltre 24 ore usano la fascia superiore. Le prime due barre restano visibili, le altre si espandono. La posizione in pixel non determina la durata reale. | [Date e fusi](../../product/temporal/timezone-and-time-editing.md) |
| [Card](../../../apps/web/src/features/home/ui/timeline/timeline-card-details.ts) e [Inspector](../../product/temporal/inspector-presentation.md) | La card identifica il soggetto e la collocazione. Un’apertura dal pannello destro usa lo stesso Inspector. L’Activity mostra piano, esecuzione e registrazioni. L’Event presenta Agenda e partecipazione prevista. Usare l’identità effettiva dell’istanza per le serie. | [Activity](../../architecture/temporal-api.md#famiglia-5), [Event](../../architecture/temporal-api.md#famiglia-3), [persone](../../architecture/temporal-api.md#famiglia-30) |
| [Modifica Activity](../../../apps/web/src/features/home/ui/timeline/activity-edit-panel.tsx) e [azioni Event](../../../apps/web/src/features/home/ui/timeline/event-inspector-actions.tsx) | Aprire con una lettura fresca, preservare la revisione e le regole del soggetto. La scelta dell’ambito ricorrente precede la modifica. Un rifiuto non equivale a un salvataggio. Verificare card e dati persistiti dopo la conferma. | [Snapshot](../../architecture/temporal-api.md#famiglia-4), [modifica atomica](../../architecture/temporal-api.md#famiglia-6), [istanze](../../architecture/temporal-api.md#famiglia-25) |
| [Aree e tag](../../../apps/web/src/features/home/ui/timeline/timeline-organization.tsx) | L’Area primaria è facoltativa. Il catalogo è condiviso con il pannello destro. Conservare il colore scelto nella creazione di una nuova Area. Rileggere assegnazioni e revisioni dei colori quando cambiano, comprese le eccezioni locali delle serie. I tag sono associazioni separate. | [Catalogo](../../architecture/temporal-api.md#famiglia-27), [assegnazioni](../../architecture/temporal-api.md#famiglia-28), [tag](../../architecture/temporal-api.md#famiglia-29) |

Nella notte del ritorno all’ora solare, due istanti possono produrre la stessa etichetta.
Nella verifica su Roma del 25 ottobre 2026 un Event ha prodotto una card per vista.
Due Event distinti alle 02:15 locali hanno aperto due Inspector distinti. Non accorpare
per titolo e ora. Non è stato approvato un nuovo formato delle etichette.

## Creazione, bozze e pianificazione

1. Il [compositore](../../../apps/web/src/features/temporal-create/ui/temporal-create-composer.tsx)
   mantiene i dati passando da Quick ad Avanzata. Per un orario preciso Quick presenta
   il controllo compatto del fuso e Avanzata esplicita riferimento temporale e zona.
   Tutto il giorno usa inizio e fine a date. Da collocare esclude ripetizione e promemoria.
   Distinguere il compositore dalla **Cattura rapida** della testata, ancora dimostrativa.
2. [Aggiungi](../../architecture/temporal-api.md#famiglia-2) crea il soggetto.
   La scelta di Ricorda può precedere l’invio. Il salvataggio del promemoria usa
   lo Schedule accettato. Verifica esito è indipendente dalla ricorrenza e dal
   [promemoria](../../architecture/temporal-api.md#famiglia-36). La consegna delle notifiche
   resta fuori dall’attuale configurazione. Se fallisce un comando successivo, verificare
   cosa esiste già prima di proporre un nuovo invio.
3. [Da collocare](../../../apps/web/src/features/home/ui/timeline/timeline-planning-tray.tsx)
   distingue Activity senza collocazione, Event mai collocato ed Event rinviato che
   conserva lo Schedule. Collocare richiede l’identità corretta. Dopo la risposta controllare
   il vassoio e il calendario. Togliere una collocazione e annullare la rimozione sono
   operazioni diverse dalla cancellazione definitiva.
4. [Duplica](../../domain/concepts/temporal-duplicate.md) precompila Avanzata. La scelta
   successiva determina se creare una nuova identità o salvare una bozza. Non copia i
   tentativi di esecuzione. [Bozze](../../../apps/web/src/features/home/ui/timeline/timeline-draft-vault.tsx)
   permette di cercare, riprendere, duplicare o eliminare con conferma. Sposta in Bozze
   trasferisce il soggetto ammesso con un [comando dedicato](../../architecture/temporal-api.md#famiglia-8).
   Una lettura vecchia non deve far riapparire l’originale dopo il trasferimento.

## Serie e cancellazione

Una [Routine](../../domain/concepts/routine.md) rappresenta un comportamento ripetibile.
La [Recurrence](../../domain/concepts/recurrence.md) ne descrive la ripetizione o quella
di un Event. L’[Occurrence](../../domain/concepts/occurrence.md) identifica la singola
istanza. La sua collocazione può cambiare senza sostituire l’identità dell’istanza.

- [Scelta dell’ambito](../../../apps/web/src/features/home/ui/timeline/recurring-edit-scope-dialog.tsx)
  e [modifica](../../../apps/web/src/features/home/ui/timeline/recurring-series-editor.tsx)
  usano l’origine verificata e l’inventario corrente. Distinguere istanza, seguenti
  e altri ambiti effettivamente offerti. Rispettare [eccezioni e protezioni](../../domain/decisions/recurring-series-edit-exception-policy-v1.md).
  Se la risposta all’invio è incerta, tenere aperta la conferma con l’avviso.
  Il nuovo tentativo è manuale e mantiene identità e contenuto dell’invio.
- [Rinnovi](../../../apps/web/src/features/home/ui/timeline/timeline-recurrence-renewals.tsx)
  presenta le occorrenze residue e la decisione sulla prosecuzione.
  Tenere separati rinnovo, checkpoint, eccezione ed eliminazione.
- [Cancellazione](../../../apps/web/src/features/home/ui/timeline/temporal-delete-dialog.tsx)
  richiede di verificare soggetto e perimetro. La rimozione di un tentativo segue
  [un flusso separato](../../../apps/web/src/features/home/ui/timeline/session-attempt-delete-dialog.tsx).
  Dopo la conferma aggiornare pannelli globali e soggetti superstiti. Evitare nuove letture
  dei riferimenti appena eliminati. Una serie grande può richiedere più di due secondi.

## Sessioni e realtà

Il [contratto operativo](../../domain/decisions/activity-session-operational-lifecycle-v2.md)
definisce disponibilità, intervalli, pause, gerarchia e correzioni. Un’Activity radice
può avere figlie dirette, ciascuna con identità propria. Una sottoattività non è
un passo di piano. Politica di esecuzione e vincoli temporali sono indipendenti.
I vincoli sui figli possono limitare la registrazione sul genitore. Nessuna propagazione
automatica della realtà tra genitore e figli.

| Interazione | Cosa cambia | Cosa preservare |
| --- | --- | --- |
| Avvia la Sessione principale | La card visibile segue l’inizio reale anche in un altro giorno. | Gli intervalli pianificati restano registrati. Play e Pausa mantengono l’altezza pianificata. |
| Pausa e ripresa | Il tentativo resta aperto. Il tempo attivo si ferma durante la pausa e riparte alla ripresa. | La durata trascorsa include le pause. Usare lo stato confermato dal server per il comando successivo. |
| Stop | La card si colloca e si dimensiona in base agli estremi reali della principale. | Il termine del tentativo non completa da solo l’Activity e non assegna risultati. |
| Sessione interna con nome | I dettagli e i comandi vivono nel pannello e nell’Inspector. | Nessuna card autonoma e nessuno spostamento della card principale per effetto della sola Sessione interna. |
| [Pannello Sessioni](timeline-session-panel.md) | Lettura aggregata, raggruppata per Activity. La chiusura restituisce il focus. | Chiudere non ferma il timer. Se fallisce il riallineamento, conservare i dati disponibili con comandi disabilitati e Riprova. |
| [Registrazioni](timeline-session-recording-editor.md) | Inspector e Da registrare condividono l’editor. Conservare i tentativi e le pause nel perimetro del salvataggio. | Distinguere Non registrata e Non svolta. L’azione rapida Non svolta è immediata. Annulla nell’editor abbandona le modifiche locali. |

Il [pannello destro](timeline-context-rail.md) parte da **Da registrare** e raggruppa
le Sessioni con motivo `session_unstarted`. **Cronologia** mostra il piano nel passato
e non attesta l’esecuzione. **Obiettivi** mostra risultati manuali mancanti dopo l’ultimo
intervallo, incluse le indicazioni di bozza. Una riga salvata resta protetta fino alla
nuova revisione mentre gli altri input vengono preservati. Consultare le [regole degli obiettivi](../../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md).

Un [Actual](../../domain/concepts/actual.md) registra la realizzazione, un
[Outcome](../../domain/concepts/outcome.md) il relativo esito. Conferma e riconciliazione
hanno identità ed evidenze proprie. Una Sessione di due ore può soddisfare un criterio
di durata. Da sola non dimostra l’acquisizione di una competenza né il progresso su
un obiettivo diverso. Vedere la [North Star](../../product/product-identity-and-north-star.md#8-effort-execution-outcome-and-progress).

## Coerenza e verifiche

Il [pannello laterale](../../../apps/web/src/features/home/ui/context-rail/context-rail.tsx)
accorpa le notifiche dello stesso salvataggio. Le [letture dell’Inspector](../../../apps/web/src/features/temporal/use-timeline-snapshot.ts)
scartano gli esiti superati e aggiornano i lettori ancora montati. La chiusura durante
il salvataggio non deve causare una lettura inutile. Verificare dati e revisioni dopo
una modifica da un altro pannello. Non riutilizzare dati personali tra utenti.

Per riprodurre le verifiche partire dalla [matrice funzionale](../../development/temporal-user-lifecycle-journey-matrix.md),
dalle [regressioni](../../development/temporal-regression-testing.md) e dai
[14 blocchi browser](../../workstreams/timeline-temporal-operational-map.md#b155-timeline-browser-progress).
Le misure Firefox in WSLg non stabiliscono le prestazioni native. Su WebKit gli errori
Fetch osservati erano vicini alla navigazione. Non è stata isolata una causa certa.
