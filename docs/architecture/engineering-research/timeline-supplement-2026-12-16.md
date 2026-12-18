# Timeline · Cosa misurare dopo B15.3

**Ricerca integrativa del 16 dicembre 2026 · Evidenza locale, proposte da valutare.**
Il primo esperimento consigliato riguarda la coda di operazioni sulla stessa
serie. Il secondo riguarda il momento in cui Modifica diventa utilizzabile.
Per ridurre il lavoro complessivo del server, indagare anche le letture comuni
a Sessioni e Da registrare. La priorità dipende dall'effetto misurato sui
percorsi reali. Il [piano operativo](../../workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan)
resta invariato.

## Cosa cambia rispetto alle ricerche precedenti

La [baseline B15.0](../../workstreams/timeline-temporal-operational-map.md#2026-12-15--b150-closed-with-sampling-limits)
descrive il prodotto su `bd3515e9f`. Il [dossier v0.7](DANTE-Engineering-Research.md)
include già l'[export originale](deep-research-report-original.md). Il
[registro](candidate-register-v0.7.csv) comprende 102 voci con sovrapposizioni.
Qui si verificano le ipotesi pertinenti alla Timeline dopo gli interventi
successivi. Le fonti esterne specificano i meccanismi da provare. I numeri
sotto provengono da Dante.

| Percorso | Prima | Ultimo confronto pulito | Implicazione |
| --- | ---: | ---: | --- |
| Home pronta, mediana | 1.678 ms su 82/85 | 231,5 ms su 83/85 | Mantenere separati primo contenuto e completamento delle ricorrenze |
| Inspector da Obiettivi, mediana | 685 ms | 40 ms | Tre aperture per prova, conservare il percorso stretto |
| GET Sessioni delle Attività | 2.889 | 937 | Rimangono carichi concentrati su alcune aperture |
| Spostamento da tastiera | 1.533 ms | 453 ms | Una misura per prova, separare controlli, scrittura e posizione confermata |
| DELETE serie Attività | 12.625 ms sul controllo B15.3.3 | 2.399 ms | Separare anteprima, attesa del blocco e cancellazione effettiva |

Riferimenti per [confronto e limiti](../../workstreams/timeline-temporal-operational-map.md#b153-bounded-closure)
e [cancellazione](../../workstreams/timeline-temporal-operational-map.md#b1533-activity-series-deletion).
Mantenere le protezioni della [B15.4 locale](../../workstreams/timeline-temporal-operational-map.md#b154-timeline-reliability),
in particolare ricevute, conflitto 409 e ripetizione manuale dello stesso invio.

## 1. Ricorrenze · Attese sulla stessa serie

**Riscontro nuovo, DB-11, DB-02, DB-03, PY-10 e OBS-04.** Nei quattro
tracciati una singola voce classificata `other` occupa fra 20,61 e 26,01
secondi SQL cumulativi. Nell'ultimo vale 24,86 su 126,29 secondi (19,7%),
di cui 20,43 nel percorso Attività e 4,43 nel percorso Eventi. Nelle altre
quattro prove della stessa esecuzione la voce è assente.

Ho ripetuto i due percorsi in Chromium su due database temporanei distinti.
La classificazione interna di PostgreSQL ha riconosciuto
`pg_advisory_xact_lock` per il medesimo `queryid` locale
`5293927807625851446`. È stata osservata anche l'attesa `Lock/advisory`.

| Nuova prova | Esito percorsi | Chiamate osservate | Esecuzione cumulativa | Massimo singola chiamata |
| --- | --- | ---: | ---: | ---: |
| Prima | PASS 2/2 | 97 | 27,06 s | 3,28 s |
| Ripetizione | PASS 2/2 | 100 | 25,51 s | 3,03 s |

Nella seconda prova sono comparsi sia un processo bloccante in transazione
in attesa del client, sia processi davanti in coda a loro volta in attesa.
La [documentazione di pg_blocking_pids](https://www.postgresql.org/docs/18/functions-info.html)
spiega entrambi i casi. Il [materializzatore](../../../apps/backend/src/dante/modules/temporal/routine_occurrence_materialization.py)
mantiene intenzionalmente una transazione aperta durante il checkpoint e
l'applicazione delle regole in altre transazioni. Anche la
[modifica della serie](../../../apps/backend/src/dante/modules/temporal/recurring_series_edit.py)
acquisisce la protezione sulla sorgente. Questo rende plausibile la coda.
L'attribuzione a un comando specifico richiede ancora una misura diretta.
I contatori includono lavoro concorrente e attese sovrapposte. Non si può
dedurre che una persona abbia atteso 27 secondi o che si possano recuperare
tutti quei secondi.

**Prima prova proposta.** Su dati sintetici identici confrontare una serie
con una scheda, due schede sulla stessa serie e due serie indipendenti.
Ripetere per Attività ed Eventi mentre si cambia giorno, si modifica una
singola istanza o la serie e si annulla o conferma la cancellazione.
Separare attesa di connessione, attesa del blocco, durata del possesso,
generazione, applicazione delle regole e nuova lettura. Correlare con il
clic e la prima risposta utile usando identificativi effimeri di prova.
Confrontare navigazione normale e rapida per distinguere il carico creato
dallo script. Controllare anche il caso con due proprietari.

**Intervento condizionato ai risultati.** Se domina il lavoro dentro il
blocco, misurare i passaggi ripetuti per istanza e provare a raggruppare
solo letture equivalenti. Se domina l'accodamento, verificare quali richieste
di aggiornamento ancora da avviare siano già coperte, mantenendo la lettura
finale e la verifica delle revisioni. Una navigazione interrotta non prova
l'annullamento del lavoro sul server. Conservare il blocco, l'ordine,
l'isolamento, le eccezioni registrate e le ricevute. Scartare la variante
se riappare un'istanza eliminata o cambia un dato protetto. La semantica dei
[blocchi transazionali](https://www.postgresql.org/docs/18/explicit-locking.html)
e quella di [AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController/abort)
riguardano due confini distinti.

## 2. Modifica · Quando si può davvero scrivere

**Riscontro nuovo, NET-03, NET-09, OBS-03 e GAP-17.** Nelle 20 aperture
di Modifica Attività ricorrente dei quattro tracciati, partono sempre tre
GET dello stesso indirizzo `recurrence-origin`. Solo in 5 aperture si
sovrappongono le prime due, una volta per meno di 1 ms. La terza parte
sempre dopo la fine della seconda. Condividere solo richieste in corso
lascerebbe quindi gran parte del lavoro invariato.

In 8 aperture su 20 la terza risposta arriva dopo il segnale di editor
visibile. Nelle stesse 8 è partito anche un `edit-snapshot` che termina
circa 26–36 ms dopo il segnale. La [sonda](../../../apps/web/e2e/auth/temporal-baseline.ts)
vede il contenitore. Questi tempi da soli non dicono quali campi fossero
già utilizzabili. Nell'ultima prova l'apertura mediana è 359,4 ms per
Attività e 166,1 ms per Eventi, cinque osservazioni ciascuna.

**Prova proposta.** Distinguere clic → scelta ambito, scelta → titolo
modificabile, disponibilità di orari e Sessioni, salvataggio ammesso per
una modifica valida. Escludere il tempo di scelta umana dal confronto.
Verificare che un carattere inserito appena possibile sopravviva a una
risposta tardiva. Separare istanza e serie, poi ripetere su Evento.
Usare [User Timing](https://developer.mozilla.org/en-US/docs/Web/API/Performance_API/User_timing)
per gli intervalli e [asserzioni Playwright](https://playwright.dev/docs/test-assertions)
per il comportamento osservabile.

L'[Inspector](../../../apps/web/src/features/home/ui/timeline/activity-inspector-actions.tsx)
controlla anche se l'Attività può tornare nelle Bozze. Il
[client](../../../apps/web/src/features/temporal/remote-recurring-profile-edit.ts)
può leggere sia origine sia stato di modifica anche per un controllo
booleano. Provare una lettura della sola origine per quel controllo, con
rifiuto in caso di stato ignoto. Verificare chi avvia ciascuna GET prima
di cambiare il codice. Conservare le riletture di versione dopo la scelta
dell'ambito e la protezione contro una modifica da un'altra scheda.

## 3. Sessioni e Da registrare · Lavoro comune, regole distinte

**Riscontro nuovo, DB-06, DB-10 e PY-09.** Nell'ultima prova, 134 delle
155 GET di `session-panel` hanno una GET di `resolution-queue` nello stesso
documento entro 25 ms. In 100 coppie entrambe hanno un 200 con tempo
misurato. Le due famiglie SQL contano rispettivamente 19,81 e 20,80 secondi
cumulativi, circa il 32% del totale. La quota effettivamente comune resta
da misurare.

Il [pannello](../../../apps/backend/src/dante/modules/temporal/session_panel_api.py)
e la [coda](../../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py)
leggono entrambi gli [input delle Sessioni](../../database/dictionary/routines/list_self_session_panel_inputs.json).
La coda aggiunge la storia dei tentativi. Il pannello segue anche l'ora
corrente quando si guarda una data lontana. Confrontare prima il costo
della lettura condivisa con quello della composizione dei singoli risultati.
Provare su una copia dei dati una sola lettura di base nello stesso comando SQL
con proiezioni separate. Verificare anche la chiamata a un solo pannello.
Una cache per richiesta come [DataLoader](https://github.com/graphql/dataloader)
da sola non riunisce due richieste HTTP. Valutare il costo della
[materializzazione SQL](https://www.postgresql.org/docs/18/queries-with.html)
e la [visibilità delle modifiche concorrenti](https://www.postgresql.org/docs/18/transaction-iso.html)
prima di proporre cambiamenti alle API.

**Criterio di arresto.** Conservare il [ciclo di vita delle Sessioni](../../domain/decisions/activity-session-operational-lifecycle-v2.md).
Pausa mantiene aperta la Sessione principale. Stop può rendere verificabili
le parti residue prima della fine pianificata. L'assenza di un tentativo
non equivale a una dichiarazione di mancato svolgimento. Verificare anche
correzione, rimozione, riapertura, figlia indipendente, 100 parti, obiettivi
collegati e scadenza con scheda aperta. Evitare che la lettura più lenta
ritardi l'altra o che un errore renda indisponibili entrambe.

## 4. Altri esperimenti mirati

| Candidato | Evidenza e prossima prova | Vincolo |
| --- | --- | --- |
| Aree, tag, routine · NET-02 | 2.204 GET su 5.900 GET totali. 344 gruppi completi, 260 successivi al primo nel documento. 97 coppie successive iniziano a meno di 100 ms di distanza. Attribuire l'avvio a montaggio, invalidazione o nuova finestra. | Una nuova istanza può cambiare Area. Conservare il rinnovo dopo il checkpoint e verificare colore concorde fra scheda, Inspector e Cronologia. |
| Spostamento e Annulla · DB-13 | Le quattro letture di impatto dello spostamento durano 94, 86, 87 e 243 ms. Il percorso usa soprattutto la presenza di tentativi. Confrontare una verifica di esistenza con il calcolo completo. | Stessi proprietari, esclusioni, rifiuti e controlli nella scrittura. Mantenere il dettaglio per i flussi che lo mostrano. |
| Calendari densi · DB-01/05/06 | Su 1.000 Attività il confronto precedente riporta 1.000 cicli sia per un giorno sia per 62. Provare filtro temporale anticipato e ruoli raggruppati separatamente. | Confrontare tutte le righe per proprietario, intervalli, eccezioni, eventi a cavallo di mezzanotte, cambi di fuso e giorni da 23/25 ore. |
| Creazione, registrazione e correzione · OPS-07 | Solo 2/13 secondi fotogrammi rilevati nel percorso Crea con 100 parti. Aggiungere una prova che attenda l'esito prima di navigare. Generare sequenze brevi con annullamento, errore e ripetizione. | Misurare chiusura, nuova scheda e persistenza separatamente. Conservare la singola ricevuta e l'identità delle Sessioni. |

Punti di intervento e fonti tecniche consultate il 16 dicembre 2026

- [Aggiornamento dopo la finestra](../../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
  e [stato condiviso](../../../apps/web/src/features/home/ui/timeline/timeline-organization.tsx).
  [Invalidazione mirata](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation)
  e [chiavi dipendenti dai dati](https://tanstack.com/query/latest/docs/framework/react/guides/query-keys)
  sono modelli da confrontare con gli strumenti esistenti. Escludere il riuso fra utenti.
- [Impatto Sessioni](../../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py)
  e [EXISTS](https://www.postgresql.org/docs/18/functions-subquery.html).
  Una funzione che ha già costruito tutto il risultato può azzerare il beneficio.
- [Piani misurati](../../workstreams/timeline-temporal-operational-map.md#attribution-and-decision),
  [ruoli](../../database/dictionary/routines/get_self_activity_schedule_roles.json)
  e [EXPLAIN su PostgreSQL 18](https://www.postgresql.org/docs/18/sql-explain.html).
  Distinguere cicli, buffer e conversione dei risultati dal trasporto HTTP.
- [Test a stati](https://hypothesis.readthedocs.io/en/latest/stateful.html)
  per le sequenze e [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)
  per le ripetizioni. Mantenere manuale il nuovo invio della serie quando
  l'esito è incerto. Nessuna nuova dipendenza necessaria per la prima prova.

## Riproducibilità e limiti

Quattro file locali `temp/timeline-baseline.<suffisso>/TIMELINE_BASELINE.json`
di schema 2, sei percorsi, esito 0, albero pulito prima e dopo. Sono confronti
storici su tre revisioni. I dati mostrano ricorrenze dei fenomeni, senza
isolare l'effetto di una singola modifica.

| Revisione | Suffisso | SHA-256 iniziale | Coppie pannello/coda entro 25 ms | GET organizzazione | SQL del blocco, s |
| --- | --- | --- | ---: | ---: | ---: |
| 4df4af835 | d_c50c5g | 19867dba78 | 133/155 | 2.222 | 22,53 |
| 4df4af835 | kfs9315b | cf1574608a | 133/156 | 2.192 | 26,01 |
| 4cb74dbeb | 8z1xg4sh | 4cdfa6a71d | 133/156 | 2.222 | 20,61 |
| 104bbfcb9 | 8btr7fgq | 49e1607672 | 134/155 | 2.204 | 24,86 |

- Per ogni `edit` in P2-A01 usare il documento con navigazione più vicina
  a `origin` (scarto sotto 35 ms). Selezionare GET iniziate fra
  `origin + at` e `origin + at + ms`. Verificare lo stesso ordinale
  `resource` nel singolo percorso e confrontare `start + ms` con il segnale.
  [Playwright](https://playwright.dev/docs/api/class-request) distingue
  ricezione della risposta e fine trasferimento. Le differenze minime
  fra orologi vanno trattate con cautela.
- Ordinare le GET del pannello per avvio e associare ciascuna alla GET
  della coda più vicina ancora libera nello stesso documento. A 10 e 50 ms
  l'ultimo conteggio è 134 e 136. Per l'organizzazione raggruppare i sei
  percorsi `life-areas`, `life-area-assignments`,
  `life-area-assignments/unassigned`, `tags`, `tags/assignments` e `routines` entro 25 ms dal primo avvio del gruppo e contare solo gruppi
  con tutti e sei i percorsi. Includere gli avvii senza esito. Su 260
  ripetizioni, 50 non mostrano sovrapposizione con richieste Temporal
  diverse da GET nell'intervallo tra gli avvii dei due gruppi. Considerare
  ancora aperte quelle senza durata. Altre schede e processi restano invisibili.
- Per SQL sommare i delta per percorso di `postgres.byQueryId`.
  [pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html)
  non garantisce identità universale del numero di query. Riconfermare la
  classificazione localmente dopo ogni cambio di catalogo o versione.
- Nuove prove sul ramo `feature/timeline-temporal-operational` a
  `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6` con modifiche locali B15.4.
  Impronta `localDelta` rilevata dopo le prove prima di scrivere questa nota
  `78ee70efa7ea25275d7aa19de29d9e8f3d6630241254ec30c75d8001837b518a`.
  Per ripetere, usare un ID di controllo e una porta liberi per ogni stack
  isolato. Eseguire in serie dalla radice con Docker disponibile.

```sh
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts \
  --workers 1 --retries 0 --project chromium \
  e2e/auth/temporal-stateful-personas.spec.ts --grep 'V2-P2-A01 |V2-P2-E01 '
```

Durante le prove campionare solo sul database usa e getta identificato
dall'ID di controllo. Filtrare per database ed escludere il ruolo
dell'osservatore. Restituire contatori e categoria calcolata nel database
con il predicato `query ILIKE '%pg_advisory_xact_lock%'` sul numero
osservato. Controllare [tipo e nome dell'attesa](https://www.postgresql.org/docs/18/monitoring-stats.html)
e nella ripetizione aggregare anche lo stato dei processi bloccanti.
Nessuna esportazione di testo SQL o parametri. Pause tra campioni
di 650 e 350 ms oltre al costo di raccolta. Sono gli ultimi contatori
disponibili prima dello spegnimento, senza sottrazione dell'avvio.
Verificata l'assenza di contenitori residui per entrambi gli ID.
La misura può interferire col carico. Controllare i tempi anche senza sonda.

## Decisione proposta

Prima isolare attesa e durata del blocco e completare le misure di Modifica.
Poi scegliere tra riduzione del lavoro sulle serie, lettura più stretta
per l'Inspector e ottimizzazione degli input delle Sessioni. Confrontare
una variante per volta sugli stessi dati in ordine alternato. Ripetere i
sei percorsi, riportando campioni mancanti, massimo e mediana per azione.
Conservare soltanto miglioramenti ripetibili oltre la variabilità del
controllo, senza peggiorare correttezza, altre azioni o carico concorrente.
Rimandare cache persistenti, nuovi servizi e riscritture del rendering
finché una misura specifica ne dimostri l'utilità.
