# Editor delle registrazioni delle Sessioni

**Stato:** riferimento tecnico corrente della candidata Timeline.

## Contratto ufficiale unico

Le regole complete sono consolidate nel
[contratto operativo Activity e Session](../../domain/decisions/activity-session-operational-lifecycle-v2.md):
identità, disponibilità live, registrazione retroattiva, intervalli e pause,
gerarchia e ripresa, Non registrata/Non svolta, correzioni, eliminazioni,
Annulla/Salva, limiti, fusi e DST, protezioni del piano, ricorrenze e Da registrare.
Questo riferimento indica proprietari tecnici e API; non introduce una seconda
versione del comportamento né richiede di ricostruirlo da vecchi emendamenti.

## Entrate e componenti

| Superficie | Proprietario |
| --- | --- |
| Inspector Activity → Registrazioni delle Sessioni | `ActivitySessionRecordingEditor`. |
| Da registrare → Registra, titolo, card o tastiera | Il medesimo editor, intera Activity e fuso della Timeline. |
| Modifica Activity → Elimina registrazione | `ActivityEditPanel`, bozza della sua transazione atomic-edit. |
| Da registrare → Non svolta rapido | `ActivityReviewCard` e `recordSessionNotPerformed`; comando esplicito immediato con rilettura. |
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
| Da registrare | `GET /resolution-queue`; proiezione senza scritture. |

ScheduleRef identifica la configurazione; SessionRef il tentativo; MaterialStateRef
la revisione temporale. Il client converte orari locali in istanti prima del batch
e i vuoti tra parti attive in `pause_ranges`. Il server ordina le nuove scritture
main prima delle secondarie e controlla il contenimento finale; per cancellazioni
esplicite ordina secondarie prima delle principali. Il singolo Save è SERIALIZABLE
e atomico. Nessun popup nei due editor chiama la vecchia cancellazione immediata
o la riapertura standalone.

La ricevuta del batch/atomic-edit con eliminazioni conserva l’impronta dell’intera
richiesta e la risposta accettata. Retry identico restituisce quella risposta;
riutilizzo con un intento diverso viene rifiutato. Nell'editor delle
registrazioni, l'identificativo tecnico del batch e quelli derivati dei
comandi sono legati alla richiesta serializzata (Activity, riferimenti,
revisioni, istanti, pause, dichiarazioni, riaperture, cancellazioni). Il
retry della stessa richiesta mantiene la chiave; un payload diverso
ne riceve una nuova, anche annullando una scelta Non svolta. Non si
dipende da reset sparsi nei singoli handler. La chiave non autorizza un
nuovo intento e non rende una risposta HTTP persa una prova di rollback.
I controlli canonici rimangono invariati. Il token completo rileva anche
una dichiarazione Non svolta riscritta sullo stesso target. Il server protegge
owner, stato corrente, dipendenze Actual e gerarchia. La UI verifica ricevute,
esiti e rimozioni tramite rilettura prima di cancellare la bozza. La verifica
considera l’esito **finale**: eliminare una dichiarazione secondaria e dichiarare
Non svolta la principale nello stesso Save ricrea legittimamente la dichiarazione
della secondaria per cascata. La sua presenza finale non è un’eliminazione fallita;
restano obbligatori la scomparsa dei timing selezionati e la conferma della nuova
assenza principale. Senza una sostituzione richiesta, una dichiarazione ancora
presente dopo la rimozione continua a bloccare la chiusura del pannello.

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
| Browser autenticato → API → PostgreSQL → rilettura | Venti percorsi di `e2e/auth/temporal-session-recording-editor.spec.ts`; matrice sotto. |

Prova dell’owner su **c13c35e0e**, 13 dicembre 2026: **35 controlli PostgreSQL PASS**
nei quattro moduli richiesti, inclusi entrambi i cataloghi; **7/7 Chromium PASS in
1,4 min**, un worker e PostgreSQL temporaneo 18.6. Build 430 ms e budget bundle
PASS. Fonte: `Markdown incollato(20261213-110459).md`. Non è il gate completo,
una prova separata di upgrade produttivo con dati o accettazione visiva manuale.
La cronologia per SHA e gli errori intermedi restano nel
[ledger esistente](../../workstreams/timeline-temporal-operational-map.md).
Una successiva espansione dei test richiede nuove esecuzioni sul proprio sorgente.

## Matrice E2E dei percorsi di registrazione e verifica

Un unico proprietario eseguibile: `apps/web/e2e/auth/temporal-session-recording-editor.spec.ts`.
I **sei percorsi originali dell’editor e quello di Da registrare sono ampliati**;
si aggiungono tredici percorsi indipendenti, per **20 totali per browser**. Le
asserzioni precedenti restano attive. Il supporto condiviso è nel modulo
`temporal-session-recording-support.ts`, senza test o prodotto alternativi. I filtri
`has` per heading partono dal candidato, senza ripetere il dialogo esterno. Il
proprietario comune `temporal-user-journey-support.ts` apre sia il pulsante titolo
delle card precise sia il pulsante della barra data nella corsia selezionata.

Ogni percorso crea i propri soggetti dalla UI. Letture HTTP indipendenti verificano
SessionRef, ScheduleRef, revisione, pause, dichiarazioni, definizioni e soli target
`session_unstarted`; un Obiettivo ancora da verificare non viene scambiato per una
Sessione irrisolta. Il risultato degli Obiettivi non viene confermato dalle
registrazioni temporali. Le mutazioni provate attraversano Browser → API reale →
PostgreSQL temporaneo; Area e autenticazione dei nuovi account sono fixture HTTP
reali, non sostituzioni di risposte o dati condivisi del database personale.

| Percorso | Scenario e conseguenza verificata |
| --- | --- |
| 1 — ampliato | Secondaria indipendente: Registra, Correggi con pausa, stessa identità e rilettura dopo navigazione; nessuna verifica residua. |
| 2 — ampliato | Principale e secondaria in due tratti: Save atomico; eliminazione principale bloccata; rimozione figlia differita; Modifica Activity conferma/scarta/rinomina e salva la rimozione senza perdere la configurazione; coda riaperta. |
| 3 — ampliato | Una secondaria ripresa su due tratti della principale: una SessionRef, pausa reale di sette minuti dopo correzione, revisione nuova, attacco ai tratti e rilettura/coda. |
| 4 — ampliato | Bozza figlia temporaneamente invalida: input e attacco al padre conservati, popup data nel viewport, Save corretto e due registrazioni persistite. |
| 5 — ampliato | Aggiungi intervallo vicino a ora: fine inizialmente vuota, warning corretto, controlli originali e popup scorrevole, pausa salvata e assenza di verifiche residue. |
| 6 — ampliato | Non svolta della principale con cascata: scarto senza effetti, riapertura, registrazione, secondaria diretta, sostituzione con Non svolta e rimozione differita di entrambe le forme; coda e reload finali. |
| 7 — ampliato | Una card Da registrare per Activity; gerarchia e prerequisito principale; click card/riga; ricerca Sessione; risoluzioni parziali; riaprire una sola assenza e registrarla conserva fatti e assenza degli altri. |
| 8 — nuovo | Principale live nel piano corrente a più intervalli: timer reale cresce, Pausa lo ferma, Resume/Stop conserva identità; correzione retroattiva non disponibile mentre aperta; blocchi in Modifica e cambio del solo fuso di vista; Stop nasconde gli intervalli successivi nel DOM, mentre `/timeline/window` e `/children` mantengono i Schedule. |
| 9 — nuovo | Play di secondaria indipendente su piano passato usa l’ora reale; altra secondaria resta da verificare; preparare una cancellazione live e scartarla conserva il timer; Modifica bloccata durante il live; Stop, ingresso da tastiera sulla card, Non svolta rapida, eliminazione salvata e nuova registrazione. |
| 10 — nuovo | Principale e secondarie live su piano passato: prerequisito, Pause a cascata, Resume solo della principale, ripresa esplicita di una figlia, Stop a cascata, contenimento effettivo, sola figlia mai avviata in coda, rimozione principale ancora bloccata. |
| 11 — nuovo | Principale di oggi tutto il giorno: coda vuota prima/durante Play; Stop espone subito le due secondarie, prima della fine del piano; assenze rapide una alla volta, refresh e readback. |
| 12 — nuovo | Principale sola: registra → correggi → annulla popup → prepara/scarta rimozione → elimina al Save → Non svolta rapida → riapri → registra di nuovo. Metadata modificabili, tempo bloccato e nuova SessionRef solo dopo eliminazione reale. |
| 13 — nuovo | Secondarie indipendenti tutto il giorno nel cambio DST di Roma: scelta prima/seconda occorrenza 02:10–02:20 = 70 minuti; correzione a 75 minuti con la stessa SessionRef; proiezione New York/Roma; sostituzione timing con assenza, sorella ancora irrisolta. |
| 14 — nuovo | 100 secondarie reali, principale, Obiettivo, Area blu e altre 12 Activity: scroll esterno e interno con gutter, ricerca per nome figlia, una assenza e una registrazione lasciano 98 target; altre Activity intatte, colori e Cronologia scorrevole, Obiettivo non confermato. |
| 15 — nuovo | Fine prima dell’inizio: nessuna richiesta di scrittura. Correzione della bozza, POST reale accettato ma risposta persa, retry identico e una sola registrazione; sorella ancora da verificare. |
| 16 — nuovo | Due schede dello stesso utente: B salva una correzione, A obsoleta riceve 409 e conserva i propri input; nessuna sovrascrittura, scarto esplicito, riapertura legge B, sorella ancora irrisolta. |
| 17 — nuovo | Ricorrenza con Area e Obiettivo: tre Activity fisiche distinte; registra/corregge l’istanza selezionata, Non svolta rapida sulla card individuata anche per data, rimozioni figlia/assenza prima della principale, cascata e riapertura; nessuna propagazione alle istanze adiacenti. |
| 18 — nuovo | Modifica Activity con sola secondaria conclusa: date spostate al futuro e riportate nel passato senza riscrivere il fatto; coda coerente, capture bloccata, configurazione con fatto non rimovibile; elimina fatto e configurazione in un Save, preservando sorella e Obiettivo. |
| 19 — nuovo | Activity completa con principale, secondaria registrata, assenza, sorella in sospeso e Obiettivo: annulla hard delete conserva tutto; conferma pulisce fatti/esiti/figli/Obiettivo/coda, non ricompare navigando; Area e un’altra Activity sopravvivono. |
| 20 — nuovo | Hard delete della sola istanza registrata: skip persistente dopo checkpoint avanti/indietro; istanza vicina ancora distinta; Play principale+figlia, poi hard delete dell’intera serie pulisce anche il grafo live senza toccare un’Activity estranea. |

### Tempo, isolamento e limiti della prova

`scenarioDate`, `dateAfter` e `openHome` riusano la metodologia delle suite
esistenti: navigazione di date e checkpoint veri. **Navigare il calendario non
avanza l’orologio del server.** Play/Pausa/Stop usano il tempo server reale; il
percorso 8 osserva l’aumento del timer tramite polling, senza attese di ore, clock
finto o SQL che retrodata i fatti. Il percorso 13 sceglie l’ultima domenica di
ottobre già trascorsa e controlla gli istanti UTC, non una durata civile inventata.
Le soglie esatte prima/al/dopo il confine e il DST di scadenza restano anche nei
proprietari normali della proiezione e delle regole temporali.

I sette account originali rimangono invariati. I nuovi tredici percorsi usano gli
account **432–444 Chromium, 445–457 Firefox, 458–470 WebKit**, un account per
percorso/browser; il runner prepara 470 account solo nel database E2E temporaneo.
La seconda scheda del percorso 16 condivide deliberatamente soltanto l’account
del proprio caso. Nessuna suite vicina riutilizza questo nuovo intervallo.

La sola intercettazione di rete del percorso 15 inoltra davvero il POST tramite
`route.fetch()` e interrompe la risposta dopo l’accettazione: non inventa un 201,
una ricevuta o un risultato del database. Coda e fatti si leggono dal server prima
del retry. Gli altri percorsi non intercettano API di prodotto. Le letture negative dopo
hard delete inviano anch’esse `X-Dante-Time-Zone: Europe/Rome`: senza contesto
l’API rifiuta la lettura con 400 prima di poter provare il 404 del soggetto assente.
Nel percorso DST si porta il focus sulla select prima di `selectOption`, come
fa l’utente uscendo dal campo ora. Il blur deve confermare il valore civile prima
della scelta prima/seconda occorrenza; non dopo, al click su Salva.

La pressione reale del percorso 14 affianca i due casi di geometria in
`e2e/home-structure.spec.ts` (1856 e 1121px), che restano fixture browser esplicite.
`temporal-stateful-runtime.spec.ts` conserva i propri controlli live e Obiettivi;
le capability Session singole mantengono le prove di compatibilità. Nessun vecchio
caso è deprecato, saltato o sostituito soltanto per raggiungere il numero 20.

I percorsi hanno deadline esplicite 120–180 secondi; il caso con 100 configurazioni
e altre 12 Activity ha 300 secondi. Ogni azione mancante si ferma dopo 15 secondi;
non ci sono retry di suite o attese fisse per nascondere fallimenti. L’elenco statico
non è accettazione: esecuzione dei 20 percorsi, prove degli altri browser e gate
completo devono essere registrati sul proprio SHA nel ledger esistente.


### Lancio con diagnostica in temp

Per questo sottoinsieme usare il runner esistente con progetto esplicito; il
filtro sul nome file viene validato anche dall’inventario Playwright (**20 casi**):

```bash
python3 tooling/testing/run_real_stack_playwright.py \
  --workers 1 --project chromium \
  --grep temporal-session-recording-editor
```

Il progetto esplicito evita il ramo di compatibilità seriale diretto senza
raccolta. Il runner crea `temp/dante-realstack-…/`, salva build, inventario,
`chromium/playwright.log`, JUnit, riepilogo e diagnostica; stampa il percorso di
`E2E_DIAGNOSTICS.tar.gz` alla fine. Le trace originali rimangono nel rispettivo
output, anche quando il pacchetto compatto ne include soltanto una selezione.
Non cambiano i 20 scenari, i worker Playwright (uno), i timeout o il database
isolato. Il comando diretto `pnpm … playwright test …` esegue gli stessi casi ma
non attiva questa raccolta: scrive i risultati in `apps/web/test-results/`.
