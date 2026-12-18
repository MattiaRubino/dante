# DANTE / LifeOS — Engineering Research & Performance Knowledge Base

**Versione 0.7 — 15 dicembre 2026**  
**Stato:** sei approfondimenti e audit trasversale completati nel perimetro §14; gap scan comparativo iniziale e verifica bibliografica puntuale ancora aperti. Documento tecnico di studio, non contratto di prodotto, non piano di implementazione approvato.  
**Repository esaminato:** `MattiaRubino/dante`, `feature/timeline-temporal-operational`, snapshot immutabile `0f2a156be88bf693781c655983fa530995ac6a52`.  
**Isolamento:** dossier esterno al repository. Nessuna modifica a branch, roadmap, sorgenti, migrazioni o test B15; la chat operativa può continuare indipendentemente. Nessuna seconda Deep Research consumata.

## Indice e punto di ripresa

1. [Metodo, vincoli e stato delle evidenze](#1-metodo-vincoli-e-stato-delle-evidenze)
2. [Fotografia tecnica di DANTE](#2-fotografia-tecnica-di-dante)
3. [Ricognizione dei percorsi critici](#3-ricognizione-dei-percorsi-critici)
4. [Audit del report Deep Research](#4-audit-del-report-deep-research)
5. [Studio 01 — Frontend, browser e algoritmi](#5-studio-01--frontend-browser-e-algoritmi)
6. [Studio 02 — Networking, API e stato applicativo](#6-studio-02--networking-api-e-stato-applicativo)
7. [Studio 03 — Backend Python, runtime e concorrenza](#7-studio-03--backend-python-runtime-concorrenza-e-capacità)
8. [Studio 04 — PostgreSQL, persistenza e SQL](#8-studio-04--postgresql-18-persistenza-sql-e-costo-delle-proiezioni)
9. [Studio 05 — Architetture avanzate, replica, sincronizzazione e offline](#9-studio-05--architetture-avanzate-replica-sincronizzazione-e-offline)
10. [Studio 06 — Infrastruttura, sicurezza, resilienza e qualità](#10-studio-06--infrastruttura-sicurezza-resilienza-e-qualità)
11. [Registro delle candidate e protocollo sperimentale](#11-registro-delle-candidate-e-protocollo-sperimentale)
12. [Fonti e bibliografia](#12-fonti-e-bibliografia)
13. [Checkpoint e prosecuzione](#13-checkpoint-e-prosecuzione)
14. [Studio 07 — Audit trasversale e lacune](#14-studio-07--audit-trasversale-lacune-e-aggiornamento-delle-evidenze)
15. [Appendice A — Deep Research originale](#appendice-a--deep-research-originale)

### Sintesi decisionale

DANTE possiede una base tecnologica moderna e invarianti di persistenza utili anche per un'architettura incrementale. La ricognizione identifica lavoro ripetuto a livello di richieste, letture SQL, proiezioni e algoritmi. Il primo obiettivo è ridurre quel lavoro preservando i comportamenti, non sostituire lo stack. Le tecniche strategiche (replica locale, delta sync, CDC, WebGPU, servizi separati) restano materia di studio, non requisiti per chiudere B15.

Il documento comprende sei approfondimenti: frontend/algoritmi (EXP-01), networking/stato (NET-01–10), backend Python/runtime/concorrenza (EXP-02a/b, PY-01–12), PostgreSQL/persistenza (EXP-03a/b, DB-01–15), architetture avanzate/sincronizzazione (EXP-04, SYNC-01–14) e infrastruttura/sicurezza/qualità (EXP-05, OPS-02–17, OBS-02–05). Aggiornamento v0.7: §14 contiene audit, nuove evidenze B15.0 dal ledger, consolidamento 84 candidate in 10 famiglie, 18 gap e EXP-06a/b. Il prossimo passaggio è la ricerca mirata delle lacune e delle fonti ancora aperte. Prima di ogni implementazione, incrociare il dossier con B15.0 e rileggere il codice al nuovo HEAD.

## 1. Metodo, vincoli e stato delle evidenze

### 1.1 Livelli di evidenza

| Sigla | Significato |
|---|---|
| CODE | Riscontro in un file allo SHA indicato; non prova di costo runtime |
| DOC | Contratto/documentazione del progetto, non necessariamente feature attiva |
| HIST | Dato storico riportato dall'utente o dalla chat operativa; non ricontrollato con traccia grezza |
| EXT | Fonte primaria esterna, specifica o studio di ingegneria |
| EXP | Esperimento sintetico riproducibile incluso nel pacchetto |
| HYP | Ipotesi o proposta; serve verifica |
| OPEN | Informazione non ancora accertata |

Non trasformare una presenza nel manifest in prova di utilizzo, una query numerosa in prova di lentezza, o una misura industriale in promessa di beneficio. Documentare separatamente primo accesso, riapertura, reload e cache calde/fredde. Tutti i riferimenti interni sono allo snapshot immutabile: non affermano di descrivere eventuali commit pubblicati dalla chat operativa dopo quel checkpoint.

### 1.2 Invarianti

- PostgreSQL è autorità canonica; cache, read model, suggerimenti AI e solver sono derivazioni o proposte, non autorità concorrenti.
- Identità stabili, revisioni, controllo di concorrenza, idempotenza, transazioni atomiche quando richieste, integrità referenziale, autorizzazioni e revoca delle sessioni.
- Attività, Eventi, Routine, Recurrence, Occurrence, Schedule, Session, Actual, Outcome e Confirmation rimangono concetti distinti. Non appiattire in un generico record calendario.
- Fusi IANA, data civile vs istante, DST gap/fold, all-day a fine esclusiva, multi-intervallo, sessioni figlie e principali, obiettivi derivati e manuali.
- Ricorrenze: limite autorizzato 730, rinnovo esplicito, protezioni delle istanze storiche, scope Solo questa/Questa e successive/Dalla successiva; niente resurrezioni dopo delete. Le eliminazioni di registrazioni preparate nell'editor diventano canoniche solo a Salva, con le altre modifiche ammesse.
- UI locale provvisoria distinta da conferma definitiva. Nessuna risposta positiva finale prima del commit richiesto. Rifiuti, risposte perse, retry, conflitti, focus e accessibilità devono avere test.

### 1.3 Coordinamento B15

B15.0 baseline; B15.1 audit/pulizia; B15.2 rinvii; B15.3 prestazioni; B15.4 sicurezza/DevOps; B15.5 rigenerazione API e suite completa su un'unica revisione; B15.6 PR e verifica main. Timer/Sveglia, offline avanzato, multi-device, collaborazione e provider esterni rinviati. Il dossier non modifica la sequenza. Non sommare prove verdi ottenute su SHA differenti. Misurazioni della chat operativa prevalgono su ipotesi e tracce storiche, a parità di definizione.

**Baseline storica (HIST):** tre tracce di Eventi ricorrenti, 14 aperture Home, 844 richieste API temporali, 516 organizzative (61,14%), mediane lettura Timeline 730–793 ms. Sono dati riferiti dall'altra chat, non ricostruiti qui. Non dividere automaticamente per 14 come se gli scenari fossero equivalenti; non identificare il 61% delle richieste col 61% del tempo. Il raccoglitore B15.0 è di competenza della chat operativa.

## 2. Fotografia tecnica di DANTE

Stack dichiarato nella ricognizione dei manifest: React 19.2.8, TypeScript 6.0.3, Vite 8.2.1, TanStack Query 5.101.4, Router 1.170.31, Node 24.19.0, pnpm 11.22.0, Turborepo; Expo 57, React Native 0.86.2, Reanimated 4.5.1; Python 3.14, FastAPI 0.141.x, Pydantic 2, SQLAlchemy 2.0 Async, Psycopg 3.3, PostgreSQL 18.6, Alembic, Orval/OpenAPI/Zod, OR-Tools 9.15. Test Playwright 1.62.1, Vitest 4.1.11, pytest. Osservabilità OpenTelemetry, Faro, Alloy, Grafana. Versioni dichiarate, non verifica del lockfile risolto o delle installazioni WSL.

Monolite modulare capability-first. Runtime HTTP e servizi di applicazione governano le transazioni; i contratti SQL preservano il modello canonico. Dictionary `docs/database/dictionary/scope.json`: 249 tabelle, 5 viste, 280 routine, 506 indici, 111 trigger, 450 FK, 621 CHECK (DOC, non interrogazione live). PostGIS 3.6.4, pgvector 0.8.6, pgBackRest 2.59.1 nell'immagine, pg_stat_statements nello stack diagnostico. Engine async condiviso per processo, `pool_pre_ping`, sessioni esplicite, `autobegin=False`. Default pool riportati dalla ricognizione: 5+10 overflow, timeout 30 s; verificare configurazione effettiva. Ogni richiesta protetta risolve sessione e contesto Account/Self Person/timezone, con lettura DB del contesto.

| Area | Capacità rilevate | Da distinguere |
|---|---|---|
| Web | QueryClient globale, router code splitting, hook temporali indipendenti, reducer, Temporal | Installato ≠ usato da ogni data source |
| Timeline | Windowing giorni, memo, rAF, geometria custom, proiezioni operative | Finestra dati ≠ render ≠ computazione |
| Sessioni | Polling adattivo, sospensione in tab nascosto, guardie versione, retry operation ID | Non uniformità dei percorsi card/Inspector/pannello |
| Search | Registry, eligibility, query port; scelta PG lessicale e pgvector | Shell/contratto ≠ ricerca completa attiva |
| AI | Adapter provider-neutral, route config, output non canonico | Composizione sviluppo ≠ deployment completo |
| Solver | OR-Tools; proposta separata da accettazione | Scalabilità del solver da misurare |
| Email | Outbox, worker, retry, adapter | Non estendere automaticamente a tutto il dominio |
| Mobile | Fondazioni Expo/RN e pacchetti condivisi | Non prova di parità funzionale col Web |
| Security/recovery | CSRF, passkey, provider, ruoli e routine, pgBackRest | Verifica B15.4 distinta |
| Observability | HTTP duration/outcome, SQL spans, pool idle/used, sampling, budget cardinalità | Diagnosi dei singoli hot path ancora da completare |

Budget build già esistenti in `tooling/observability/check-web-bundle.mjs`: entry 500 KiB, Faro lazy chunk 300 KiB, misure byte non compressi dei file specifici; non equivalgono a budget totale JS iniziale. Il classificatore SQL di `platform/observability/database.py` prende la prima keyword: `WITH` è OTHER. Valutare classificazione bounded migliore, senza inserire testo SQL o bind sensibili nella telemetria di produzione.

## 3. Ricognizione dei percorsi critici

### 3.1 Timeline: tre letture e due checkpoint (CODE)

`timeline-runtime-boundary.tsx`: finestra iniziale dichiarata 43 giorni (−7/+35 inclusivi), checkpoint prioritario 5 giorni (−1/+3). Il buffer di rendering continuo ha 5 giorni; la settimana ha 7. Il riuso della finestra dati evita rimaterializzazione a ogni navigazione interna. Il cambio di fuso solo di visualizzazione non lancia checkpoint, ma la lettura remote può ancora avvenire: non confondere assenza di checkpoint con assenza di GET.

```text
GET finestra completa #1 (in parallelo al checkpoint prioritario)
POST checkpoint prioritario → GET finestra completa #2
POST checkpoint esteso → GET finestra completa #3
```

Il primo GET presenta stato già accettato; la seconda lettura segue la materializzazione vicina; la terza stabilizza l'intera finestra. L'early result tardivo non può scavalcare la lettura dopo checkpoint. AbortController e flag active proteggono dai risultati obsoleti; abort client non prova annullamento della transazione server. I POST possono includere lettura sessione per CSRF. Ogni invalidazione generale cambia retryRevision e può ripetere il ciclo. Alternative: copertura validata per revisione, risposta change-set dopo checkpoint, GET stretto per finestra prioritaria, riutilizzo snapshot, merge delta. Non rimuovere i checkpoint senza prova di equivalenza.

`TemporalTimelineApplication.read_window` (`application.py` 541–1044): due statement principali, scheduled + expected; CTE, LATERAL, policy e stati correnti. Il filtro temporale finale non dimostra che il lavoro a monte sia limitato alla finestra. EXPLAIN con righe/loop/buffer/serialize e fixture a storico crescente. Misurare separatamente pool, SQL, conversione di row, Pydantic, rete, parse JS.

### 3.2 Organizzazione: doppio snapshot (CODE)

`remote-organization.ts:206–292`: sei GET in `Promise.all`: life-areas, life-area-assignments, life-area-assignments/unassigned, tags, tags/assignments, routines. Assegnazioni e tag delle routine sono unite allo snapshot. `useTimelineOrganization` mantiene `snapshot/error/revision` per istanza, `source` memoizzato per hook; Timeline e ContextRail consumano separatamente. La cleanup `cancelled=true` impedisce pubblicazione tardiva ma non abortisce le sei fetch. Timeline richiede refresh a ogni nuova finestra ready perché il checkpoint può materializzare assegnazioni. L'invalidazione globale aggiorna entrambi. Due mount possono generare 12 chiamate prima di ulteriori refresh. Soluzione candidate: query condivise per risorsa, snapshot coerente versionato se necessario, refresh solo per reale effetto sulle assegnazioni.

### 3.3 Card, Inspector, editor (CODE)

`timeline-card-details.ts`: per Activity carica `edit-snapshot`, utilizza area e numero obiettivi. Per Event/Occurrence carica profilo (fallback alla sorgente se l'istanza fallisce, tranne abort) e obiettivi; contatori possono essere momentaneamente incompleti se lettura fallisce. Non trattare fallback come conferma autorevole di assenza. `activity_edit_snapshot_api.py` costruisce JSONB con policy, schedule, obiettivi, non svolte, blocco e reminder. Un endpoint aggregato già esiste, ma adatto all'editor, non necessariamente a ogni card. `activity-planned-sessions-card-detail.tsx`: children, session list in varianti non indicator, refresh su invalidazioni e eventi di Session. `session-subject-controls.tsx`: list per subject; `changed()` emette evento che il proprio listener può ricevere e poi richiama reload direttamente: misurare coalescing potenziale. `timeline-surface.tsx` 691–754: list sessioni per ogni Activity nel set (all-day e timed), Promise.all, refresh al cambio Session. Gli effect con flag cancelled non cancellano necessariamente rete. `session-objective.tsx`: letture children + sessions/editor, timer locale. Queste sono topologie distinte, da contare per chiave semantica e non soltanto URL.

Proposta summary → details → edit: summary compatto di identità, titolo, orari, indicatori, capacità; Inspector carica dettagli; editor snapshot completo al bisogno. Determinare semantica dei contatori e revisione, includendo Activity multi-intervallo e override occurrence. Una stessa entità non deve fare N letture solo perché appare in N card, ma due occurrence distinte non sono la stessa identità.

### 3.4 Session panel, review, obiettivi

`use-session-panel.ts`: richiesta singola in corso per hook, refresh queued, timer fino a 30 s o `next_change_at` server-relative, stop tab nascosta, focus/online/visibility, commandVersion impedisce snapshot vecchio dopo comando. `session_panel_api.py` usa window fino a 31 giorni, `statement_timeout=8s`, legge record, visual, eventuale seconda finestra oggi e non svolte. Il desk segue server-now anche quando si osserva data lontana. Non sostituire con polling uniforme ad alta frequenza. `context-rail-work-data-source.ts`: finished limit 40, objective-work pagine 40 con offset fino a esaurimento e dedupe per objective_ref; controllare completezza mentre il set cambia. `resolution_queue_api.py`: keyset per Chronology (end_local_at, schedule_ref), offset per obiettivi. Paginazione non equivale a DOM virtualizzato, né a limite del lavoro totale se recupera tutte le pagine.

### 3.5 Checkpoint, materializzazione e concorrenza

`routine_occurrence_materialization.py` 1017–1108: enumera fonti; lock transazionale per sorgente, mantenuto mentre downstream usa transazioni separate; repair legacy first Event con guardie; poi applica policy Activity/Event. Protegge da delete/materializzazione concorrente. `occurrence.py` 1002–1205: begin operation/fingerprint, history, allowance, evaluator, materializzazione per candidato, result. Replay per stesso operation ID non prova che nuova apertura con nuovo ID sia a costo nullo. `expected_count` può partire dalla data effettiva; open allowance ricostruisce prefisso attraverso stati e cutover. Coverage da progettare con revisione completa (eccezioni, regole, policy, zone, rinnovo, cancellazione e repair); distinguere materializzato da completo. Studiare batch set-based e riduzione delle letture ripetute prima di aumentare concorrenza. Con lock che occupa connessione A e lavoro downstream che richiede B, k task simultanee potrebbero saturare pool con sole connessioni di gate. Nessun gather illimitato. TaskGroup non effettua rollback di commit già avvenuti.

## 4. Audit del report Deep Research

Originale conservato integralmente in appendice e nel file separato del pacchetto. Il report è utile come mappa; contiene dieci schede aggregate, catalogo di micro-ottimizzazioni, 12 esperimenti e confronto con Figma, GitHub Issues, Linear, Notion, Slack, Dropbox, Google Calendar, Microsoft Graph, Todoist, Apple EventKit, Discord, VS Code, Asana. I casi Trello/ClickUp/Obsidian non hanno benchmark comparabili sufficienti. Dati dei produttori non sono SLO di DANTE. Riferimenti originali esportati come token interni: non sostituirli con URL inventati; il registro in §8 ricostruisce una selezione di fonti verificabili, non l'intera bibliografia.

Correzioni obbligatorie prima di adottare proposte:

1. Il semaforo limita il lavoro attivo, non l'allocazione di tutti i task; TaskGroup gestisce cancellazione e fallimenti, non atomicità di transazioni indipendenti.
2. Una cache layout `(id, revision)` non copre zoom, viewport, gruppo e ordine, timezone, contenuti misurati, dipendenze overlap, posizione precedente, sessioni/reality, regole di densità e shared week mapper.
3. Un delta cursor basato soltanto sul massimo ID sequence rischia di saltare transazioni con ID inferiore ma commit posteriore; usare protocollo che garantisca copertura, non semplice timestamp. Logical decoding è candidato futuro, non obbligo.
4. Ack HTTP di successo sincrono deve seguire commit; presa in carico asincrona è semanticamente diversa. Nessun ottimismo sulle transazioni canoniche.
5. Cache HTTP, memoria di processo, query cache e storage persistente sono piani distinti. `no-store` è scelta esplicita da rispettare; non introdurre un Service Worker che aggira tale politica.
6. Algoritmo standard min-heap per interval partitioning non mantiene automaticamente il vincolo di ordinamento delle Life Area; inoltre densità locale e scala settimanale condivisa creano dipendenze non limitate al solo componente overlap.

Il documento originale non è una prova che le sue ipotesi siano già implementate. Le descrizioni dei sistemi proprietari sono limitate alle informazioni pubblicate.

## 5. Studio 01 — Frontend, browser e algoritmi

### 5.1 Figma: computazione e memoria proporzionali al lavoro utile

Studio 11 giugno 2026 [F1]. La virtualizzazione del Layers Panel riduceva le righe montate ma non tutte le computazioni a monte. Il team separa identità e arricchimento dei dettagli, introduce cache incrementale e una struttura rope-like per condividere sottosequenze invece di copiarle. Benefici dichiarati in alcune interazioni su file complessi 30–50%; il 99% di riduzione di memoria è rispetto al prototipo di caching problematico, non all'intera applicazione. DANTE deve misurare quante copie dello stesso dato vengono prodotte a livello API, store, proiezione, layout, card e pannello. Structural sharing può preservare oggetti invariati, ma non deve conservare dati obsoleti a fronte di nuove revisioni.

### 5.2 JavaScript/V8: costo runtime reale

Hidden classes/map interne e inline caches specializzano accesso proprietà; shapes coerenti possono favorire l'ottimizzazione, non è un contratto di TypeScript. Elements kinds distinguono array numerici/eterogenei, packed/holey; evitare array intermedi nei path per-frame solo dopo allocation sampling. Array tipizzati aiutano per buffer numerici, ma attenzione a precisione, range, conversioni e costo di riutilizzo. Garbage collector generazionale: churn temporaneo può produrre pause; heap trattenuto da listener/cache e promozioni è un problema separato. Non sostituire indiscriminatamente map/filter o applicare object pooling a oggetti piccoli: il GC del runtime può essere più efficace. V8 ha documentato miglioramenti di JSON.stringify (2025) su percorsi specializzati [F2–F4], non motivo per aspettarsi raddoppio di prestazioni su DANTE.

### 5.3 React: topologia prima della memoizzazione

Separare transient interaction (pointer, drag ghost), derived layout, server state e canonical state. `React.memo` dipende dalla stabilità di props; useMemo evita alcuni ricalcoli; useCallback preserva handler, non elimina esecuzione. React Compiler automatizza parte della memoizzazione, non elimina query, algoritmi o sottoscrizioni larghe. Vite al checkpoint usa react() e autoCodeSplitting TanStack Router, non risulta configurazione Compiler. Esperimento build identica con/senza Compiler, correctness gate e React commit, CPU, RSS, bundle.

`useSyncExternalStore` richiede snapshot cacheable/immutabile, può tornare a blocking se store cambia durante Transition [F5]. Selector granulari + structural sharing dei dati immutati; evitare provider con oggetto nuovo contenente stato globale. `startTransition` marca aggiornamenti non urgenti, non rende asincrona una funzione CPU-bound né la sposta su thread [F6]; `useDeferredValue` differisce valore derivato, non debounce della rete. Non usare per valori che controllano direttamente input. Conservare focus, selection, editing e Sessioni quando si separa il rendering.

### 5.4 Scheduling e frame budget

60 Hz = 16,67 ms; 90 = 11,11; 120 = 8,33; 144 = 6,94; 240 = 4,17. Tempo teorico dell'intero frame, non budget interamente disponibile a JS. Feedback 100 ms non equivale a drag fluido. rAF allinea lavoro al frame, non lo rende gratuito. Priorità: input/drag/focus, proiezioni visibili, riconciliazione, prefetch, lavoro opportunistico. `scheduler.postTask`/`yield` con feature detection e fallback; `requestIdleCallback` può ritardare indefinitamente se manca idle, quindi niente dipendenza indispensabile senza timeout; microtask `Promise.resolve` non garantisce rendering. Cancellare lavoro obsoleto; chunking con snapshot/version check e progress coerente. Worker solo dopo misure.

### 5.5 Density mapper: tecniche presenti

`timeline-density.ts` 68–232: difference arrays Int16Array per active/shortActive/nearbyStarts, somme prefisse per densità e smoothing, Float64Array, altezze minime e shoulder, cumulativa e inverse binary search. Fase density base O(n+m) con m=1440 posizioni/giorno, non l'algoritmo completo: ordinamento e scansione per durata, stretch frazionali e geometria dipendente. Verificare overflow Int16Array nei carichi patologici (non dimostrato raggiungibile nel prodotto). Non riscrivere motore perché complesso: conservare test su leggibilità di intervalli corti e fattuali, all-day e ancoraggio del viewport.

`createTimelineSharedWeekMapper` combina le pendenze massime dei sette giorni al minuto: cambiamento di un giorno può influire sulla scala di tutti. Possibile ottimizzazione low-risk da verificare: sostituire `dailyMappers.map` + spread in ogni minuto con loop e accumulatore; non cambiare ordine o precisione aritmetica senza test. Separare costi di base density, reserve height, inverse mapping, week mapping.

### 5.6 Corsie sovrapposte: esperimento riproducibile EXP-01

`timeline-layout.ts` 29–119: ordina, costruisce cluster connessi, riordina per gruppo, cerca corsia minima rispettando Life Area; ripete scansione `assigned.some` per ogni lane candidata. Caso denso, stesso gruppo: O(n³) visite al nucleo, trascurando costo ricerca group index. Variante: una scansione per occupate e limite inferiore di gruppo, poi primo slot libero. Conserva ordine e laneCount; usare anche preindice groupId→rank per evitare findIndex ripetuto. Non confondere con sweep line classico, che può cambiare ordine semantico.

```ts
const occupied = new Set<number>();
let lane = 0;
for (const previous of assigned) {
  if (!overlap(previous, event)) continue;
  const previousLane = laneByEvent.get(previous.id)!;
  occupied.add(previousLane);
  if (previous.groupIndex < event.groupIndex) {
    lane = Math.max(lane, previousLane + 1);
  }
}
while (occupied.has(lane)) lane++;
```

Rieseguito in questo turno su riproduzione Python con seed 20261215, 5.000 casi di 0–80 intervalli interi e sei gruppi, confronto map completa lane/laneCount. Tutti identici. I casi estremi seguenti contano le visite a elementi precedentemente assegnati, non lookup Set né tempo reale.

| Card totalmente sovrapposte | Visite originale | Visite variante | Rapporto |
|---:|---:|---:|---:|
| 10 | 255 | 45 | 5,67 |
| 50 | 23.275 | 1.225 | 19 |
| 100 | 176.550 | 4.950 | 35,67 |
| 250 | 2.666.375 | 31.125 | 85,67 |
| 500 | 21.082.750 | 124.750 | 169 |

Codice e JSON: `overlap_experiment.py`, `overlap_experiment_results.json` nel pacchetto. Questo non è test TypeScript reale, non rappresenta durata, non include rendering e non prova miglioramento dell'app. Prima di adottare: test differenziali con algoritmo TS originale e nuova variante su valori frazionari, gruppi assenti, tie ID, casi multipli, distribuzioni normali e dense, benchmark JS in build realistica, suite E2E per corsie e drag.

### 5.7 Session reality e indicizzazione

`timeline-session-reality.ts` 186–296: per visual principale filtra allEvents per Activity, ordina per distanza dal plannedAt con conversione Temporal nel comparatore e tie per ID. Possibile indicizzare Activity→eventi, precomputare plannedAt una sola volta, cercare min in O(k) se basta un candidato; indice ordinato + binary search se molte query ripetute e layout stabile. Conservare tie semantico, timezone, DST e trattamento delle sessioni su giorno diverso. `placements.filter` ripetuto per giorno, `days.find`, scansione layouts: raggruppare per giorno/ID può ridurre lavoro; valutare costo di Map su carico piccolo. Non correggere semantica del plannedAt durante una pura ottimizzazione senza decisione esplicita e test DST.

### 5.8 DOM, CSS e virtualizzazione

Pipeline JavaScript → style → layout → paint → compositing. Evitare alternanza lettura geometria/scrittura, ma `applyTimelineExpansion` già raccoglie attributi e calcola prima di scrivere coordinate. `onCardContentHeight` ignora valori uguali, preserva ancoraggio e copia Map a ogni misura utile. Candidata: batch delle misure per frame (una copia e commit), observer condiviso con cleanup puntuale, nessun loop di resize. Misurare forced layouts, observer callbacks, React commits. `contain:layout/paint`, `content-visibility:auto`, `contain-intrinsic-size` possono ridurre costi del browser ma non impediscono mount React o fetch degli hook; verificare overflow, overlay, posizionamento, focus e misure. Non promuovere indiscriminatamente layer GPU (`will-change` può aumentare memoria).

Tre finestre: data, computation, render. I metadati di una card offscreen possono influire su densità/corsie; non escluderli dal calcolo se hanno dipendenze. Riciclo giorni già presente, per-card virtualization da verificare; overscan adattivo per velocità/direzione di scroll e costo mount, pin focused/editing/dragged item. DOM pooling può creare bug identità e focus: non adottare se normale rendering è già economico. TanStack Virtual è da valutare, non scelta implicita. Worker con ArrayBuffer trasferibile (ownership spostata) e revisione del lavoro; structured clone può annullare beneficio. WASM, WebGPU/Canvas solo con hotspot e test accessibilità/fallback.

### 5.9 Misurazione frontend

React Performance Tracks e profiling build separata da prod normale (overhead esplicito). LoAF, long tasks, Performance marks, layout/paint, heap snapshot, allocation sampling, frame time, geometry compute. Correlare eventi input/paint con network/parse; non usare un rAF singolo come prova garantita di pixel già presentati. Screenshot/tracing e metriche sono strumenti complementari. App non eseguita qui. Metriche per carichi: 0/10/100/500 card, cluster densi e sparsi, multi-intervallo, 100 sessioni, settimana, all-day, drag e resize, reopen, device con CPU limitata e browser multipli.

## 6. Studio 02 — Networking, API e stato applicativo

**Stato:** primo approfondimento sostanziale, fonti [N1–N10] e riscontri al codice; esperimenti di rete ancora da eseguire nella baseline o in sandbox successiva. Nessun cambio nel prodotto.

### 6.1 La distinzione fondamentale: costo della richiesta e costo del dato

Il percorso end-to-end include queue browser, DNS/TCP/TLS (quando necessario), proxy, admission/auth/CSRF, context DB, pool wait, SQL, serialization DB/driver/Pydantic, rete, parse, normalizzazione, proiezioni e commit React. Una GET HTTP non equivale a una query SQL. `Promise.all` riduce la latenza rispetto a sequenza solo se risorse e dipendenze permettono parallelismo; molti request simultanei possono contendersi lo stesso pool. HTTP/2 e HTTP/3 multiplexano stream, non riducono autenticazione e query per request. Misurare protocollo effettivo (Resource Timing nextHopProtocol, proxy), connessione riusata, TTFB, encoded/decoded body size, CPU e queue. HTTPS Vite preview locale non prova protocollo del deployment.

Il wrapper `platform/api/web-fetch.ts` (48 righe) unisce header, imposta Accept, X-Dante-Client, X-Dante-Time-Zone e credentials same-origin. Non contiene dedupe, retry, cache policy o scheduler condiviso. I data source possono aggiungerli. `main.tsx` contiene QueryClient globale con mutations.retry=false; per query non configura default espliciti. TanStack Query ha politiche di freshness/refetch/gc/retry proprie: verificare versione installata e configurazione per query, non assumere cache = niente network.

### 6.2 Dedupe, coalescing, caching e batching sono diversi

| Meccanismo | Unità | Riduce | Non risolve |
|---|---|---|---|
| In-flight dedupe / single-flight | Stessa chiave semantica contemporanea | Richieste duplicate, carico server | Richieste dopo completamento |
| Cache fresh | Risultato già valido | Rete e calcolo ripetuto | Aggiornamenti tra device senza invalidazione |
| SWR | Snapshot non più fresh ma ancora mostrabile | Latenza percepita | Coerenza istantanea |
| Batching | Più chiavi distinte in richiesta unica | RTT, auth/context, parsing ripetuto | Lavoro per entità se server fa N query |
| Conditional GET | Validatore della rappresentazione | Payload e parse se 304 | RTT, auth, costo per calcolare ETag |
| Delta sync | Modifiche da cursore | Trasferimento e ricostruzione | Costo di protocollo/correttezza, offline conflitti |

Per DANTE cominciare con in-flight dedupe e cache RAM ben delimitata, non con una replica offline. Il pattern DataLoader [N8] mostra come batching/caching per richiesta possa eliminare N+1 senza migrare a GraphQL. Per `edit-snapshot` sulle card, confrontare (A) dedupe delle letture per subject (B) batch di summary (C) summary già nella window. Un BFF più grande può essere utile al bootstrap, ma evitare un mega endpoint con ogni dettaglio che ricrea tutto a ogni modifica.

### 6.3 Query-key taxonomy e confini di identità

TanStack Query condivide una fetch in corso per query key; chiavi diverse non vengono unite solo perché gli URL sono uguali. La chiave deve rappresentare le dipendenze semantiche, non includere render timestamp o token sensibili. Esempio progettuale, non API reale:

```ts
type ReadScope = Readonly<{
  authEpoch: string;          // identificativo locale non segreto, cambia con session/account
  selfRef: string;
  effectiveZone: string;
}>;
const temporalKeys = {
  org: (scope: ReadScope, resource: string) =>
    ['temporal', scope, 'organization', resource] as const,
  window: (scope: ReadScope, start: string, end: string, viewZone: string) =>
    ['temporal', scope, 'window', start, end, viewZone] as const,
  subject: (scope: ReadScope, kind: string, ref: string, projection: string) =>
    ['temporal', scope, kind, ref, projection] as const,
};
```

`scope` è concept: verificare quale identità/policy è disponibile in client, mai usare token CSRF o cookie come chiave/log. Aggiungere parametri di filtri/paginazione/schema quando cambiano il risultato; evitare fuso nella chiave di endpoint realmente zone-independent per non duplicare. Snapshot non canonico, dopo logout cancellare scope, annullare fetch e non pubblicare risposte vecchie. Valutare QueryClient per sessione oppure clear/remove selettivo su account transition, compreso reset delle Map globali. UI deve distinguere loading/refresh/error/stale; non trasformare un errore in lista vuota canonica.

`staleTime` determina freschezza, non durata RAM; `gcTime` riguarda query inattive. Sottoscrizioni selettive (`select`), structural sharing per JSON compatibile [N1–N3]; non forzare Infinity globalmente: policy dipendente dalla risorsa. Una query invalidata può diventare stale anche con staleTime lungo. Refetch focus/reconnect appropriato a certe risorse, dannoso se causa cascata indiscriminata. Test distinti per state fresh, stale, invalidated, refetch in corso, nuova sessione.

### 6.4 Single-flight e race conditions nel caso reale

`activity-session-capability-cache.ts` conserva Promise in Map keyed activityRef, le elimina al fallimento e supporta invalidazione per ID o totale. È già dedupe + retention del risultato. Nel percorso letto non c'è TTL, limite o auth scope esplicito. Non assumere leak cross-account; verificare chiamanti di clear e lifecycle. C'è una possibile race da testare: P1 avviata → invalidate → P2 inserita → P1 fallisce → catch di P1 cancella chiave P2. In tal caso la nuova richiesta può perdere la sua entry. Una cleanup identity-checked (`if (map.get(key) === pending) map.delete(key)`) evita di eliminare un altro valore. Non è stato osservato in produzione. L'invalidazione di una capability con richiesta in corso deve inoltre impedire al risultato precedente di essere applicato in modo non valido. Una cache shared deve essere bounded, registrare freshness/versione e pulire rejection; chi consuma una fetch condivisa non deve abortirla per gli altri consumer senza accordo. TanStack Query può fornire queste primitive se signal viene propagato al trasporto. `cancelled=true` locale ≠ abort della rete; abort rete ≠ rollback server. Per mutate non considerare interruzione come rifiuto definitivo: riconciliare tramite operation ID e lettura canonica.

### 6.5 Organizzazione: disegno incrementale e prova di coerenza

Alternativa 1: rendere `useTimelineOrganization` consumatore di un'unica query di snapshot per scope, stessa funzione loader; riduce duplicazione in-flight e preserva contratto di snapshot. Alternativa 2: sei query granulari, selector/merge derivato, invalidazione solo di risorse mutate; migliora riuso differenziato ma le sei risposte possono appartenere a revisioni diverse. Alternativa 3: endpoint aggregato server con snapshot in una transazione coerente; riduce HTTP, ma richiede garanzia di freschezza e non necessariamente una sola query SQL. Prima determinare se snapshot cross-resource deve essere atomicamente coerente o se UI già tollera letture a momenti diversi. PostgreSQL READ COMMITTED può vedere snapshot diversi anche in una stessa transazione con più statement, salvo contratto più forte. Non introdurre REPEATABLE READ ovunque per risolvere un problema di cache non provato.

Per il checkpoint, `new window ready` oggi provoca refresh anche se nessuna assegnazione è cambiata. Proposta: outcome conservativo `organization_changed` / change-set di riferimenti e revisioni, calcolato dall'autorità dopo commit; se non noto fallback a refresh. Distinguere "operation replayed", "nessuna nuova coordinate" e "nessun effetto su proiezioni": sono condizioni diverse. B15.0 conteggio richieste per apertura e per mutazione, separando strict-mode/dev, retry, tab, invalidazioni e stage. Esperimento A/B: identico fixture e azione; contare 6 vs 12 potenziali GET al mount, totale dopo checkpoint, tempo di primo contenuto, convergenza di colori/assegnazioni, query SQL/pool, race con modifica Area durante checkpoint. Non promettere riduzione 50% di latenza.

### 6.6 Read models e payload: summary → details → editor

Ridurre campi prima di cambiare formato. Un batch `activity-summary` dovrebbe restituire solo riferimenti autorizzati, revisioni, indicatori e metadati minimi; limite esplicito, dedupe ID, input validation, risposte mancanti o errore definiti senza rivelare risorse altrui. L'Inspector richiede dati operativi più completi; l'editor conserva CAS, policy, struttura e snapshot. Costo per card: bytes sul filo, decoded bytes, SQL calls, righe esaminate, serializzazione, parse, allocazioni. Raggruppare i ref di una finestra, evitare batch su perimetro di tutto lo storico. N+1 lato HTTP e N+1 dentro SQL sono diversi: una sola query aggregata può chiamare funzioni LATERAL molte volte. Valutare EXPLAIN ANALYZE. Cambiare endpoint, rigenerare OpenAPI/client secondo gate B15; non editare il generato a mano. GraphQL offre selection set, ma introduce resolver/cache/complexity governance: nulla dimostra necessità di migrazione da REST [N8]. RPC binario o MessagePack/CBOR/Protobuf: confrontare dimensioni dopo compressione, CPU encode/decode, schema evolution, debug, compatibilità, streaming e overhead tooling. JSON stretto + compressione resta baseline prima di protocollo nuovo.

### 6.7 Invalidazione descrittiva e commit

`timeline-invalidation.ts` contiene due Set di callback senza payload (Timeline/Planning). Emettere eventi di lettura non equivale a Domain Event o receipt canonica. Disegno candidate: change-set tipizzato generato o arricchito dopo commit; per ogni mutazione dominio, identificare entità, old/new coverage, dipendenze e revisioni. Conservare fallback invalidazione ampia se effetto ignoto. Esempio concettuale:

```ts
type ChangeSet = Readonly<{
  operationId: string;
  affected: readonly { kind: string; ref: string; revision?: string }[];
  temporalRanges: readonly { start: string; endExclusive: string; zoneBasis: string }[];
  organization: 'unchanged' | 'changed' | 'unknown';
  completeness: 'exact' | 'conservative';
}>;
```

Non introdurre fittizia revisione globale se il dominio non ne possiede una. `MaterialStateRef` non è ETag né MVCC token. Conservare old/new posizione per un move; anche Chronology, pending Objectives, Session panel e Life Area counts possono dipendere dalla modifica. Dopo stop si aggiorna realtà operativa senza riscrivere piano; `Non svolta` e cancellazioni differite mantengono semantica. Matrice per mutazioni e consumer da compilare sui contratti reali (non fissare mapping da questa ricerca). Coalescing durante una raffica: unire insiemi, non scartare eventi; se più versioni, impedire sovrascrittura da read precedente. Optimistic overlay isolato per operation ID, rollback mirato (non snapshot globale che cancella altre mutation), conflitto/readback canonico. Test lost response, duplicate retry, stale preview, logout, multi-tab, mutation concurrent.

### 6.8 HTTP cache e conditional requests: non confondere cache applicativa

RFC 9111 [N4]: `no-store` vieta conservazione nelle cache HTTP; `private` esclude shared cache ma non cache privata; `no-cache` richiede validazione prima di riuso. Non indebolire le risposte temporali oggi no-store senza decisione di sicurezza. La cache applicativa può mantenere stato UI per funzionare, ma persistenza durevole e riuso cross-session sono una politica esplicita, non aggiramento del contratto. RFC 9110 [N5]: `If-None-Match` per GET/HEAD può portare a 304 senza body; `If-Match` usa confronto forte e può produrre 412 per precondizione fallita. ETag deve rappresentare payload e contesto effettivi: scope, timezone, proiezione, schema/revisione, non token sensibile. Validare auth prima del 304; non lasciare a cache condivisa risposte personali. Il costo di un hash costruito serializzando il payload ogni volta può annullare il vantaggio; preferire validatore derivato da revisione completa se esiste. Non usare ETag come sostituto della revisione di dominio. Test login/logout, 304 con modifica realizzata in altro device, differenze zona e autorizzazione, 412, invalidazione e risposta intermediaria. SWR HTTP non identico a staleTime TanStack; decisione distinta per static assets immutabili vs dati personali.

### 6.9 Priorità, prefetch, pressione e retry

HTTP/2/3 multiplexing e RFC 9218 [N6] offrono priorità indicative (non garanzia del server). Separare code: user-blocking (Save/Play/Stop e readback), visibile, estensione finestra, prefetch speculative. Limitare concorrenza per scope e globalmente lato client; nel server backpressure/admission control; evitare starvation e non interrompere scritture già accettate. Preferire fetch adiacenti solo a intenzione alta (hover/focus/direzione scroll), budget byte/request, bassa priorità, abort quando utente naviga altrove, sospendere in tab nascosta o pressione. GitHub Issues [N7] è caso utile per RAM+IndexedDB, preheating rate-limited e fallback: studiare prima cache RAM, poi persistenza. Metriche: hit/miss, useful-prefetch ratio, wasted bytes, latency cold/warm, stale age, backend peak, p95/p99. Una cache che aumenta tutte le richieste per migliorare pochi click può essere negativa. Backoff esponenziale con jitter [N9] per errori transienti compatibili; retry a un livello, limite tentativi/tempo, rispetto Retry-After quando appropriato. 4xx/validazione/conflitti non retry cieco; stesso operation ID e fingerprint per tentativo logicamente identico, riconciliare esito ambiguo. Non autorizzare sulla base di cache locale. Nessun timeout unico per query e mutazioni con semantiche diverse.

### 6.10 CSRF, autenticazione e contesto: costo ripetuto ma non sacrificabile

Data source sessione e organizzazione leggono `/api/v1/auth/session` prima dei POST per CSRF; per le letture il server risolve admission + contesto. Verificare presenza di un provider già disponibile che possa offrire token corrente e refresh controllato; non introdurre persistenza token o eliminare controlli. Proposta eventuale: condivisione in-flight per acquisizione del token nel medesimo auth epoch, refresh su rifiuto secondo contratto, nessuna emissione al nuovo account. Non riutilizzare risposta sessione per autorizzare lato server. Context lookup per request può essere condiviso dentro lo stesso request; cross-request cache richiede freshness/revoca e decisione sicurezza distinta. Misurare auth e context spans prima di intervenire. Test sessione revocata, cambio timezone policy, token ruotato, mutazione in corso, accesso altro account. Questo filone è in collaborazione con B15.4, non modifica adesso.

### 6.11 Strategie di eviction e capacità

RAM cache con limite item/byte, gc di query inattive, invalidazione e clear su sessione. LRU favorisce recency, LFU frequenza ma richiede decay; TinyLFU ammette candidati sulla base di frequenza stimata, utile con scansioni che inquinano cache (es. navigare molti giorni una volta); ARC/2Q sono alternative da approfondire. Non introdurre algoritmi complessi se un TTL+LRU soddisfa workload. Negative caching di 404/errori solo se semantica autorizza e TTL piccolo: non mascherare nuova entità né conservare segnali di accesso non autorizzato. Misurare hit rate per resource, byte, eviction, costo di lookup, lavoro sprecato e stale. Dati sensibili e disconnessione devono avere politica propria; offline e multi-tab saranno Studio 05. Persistenza IndexedDB/SQLite e change feed non sono ancora decisi.

### 6.12 Esperimenti proposti (non eseguiti)

| ID | Comparazione | Criteri di successo e invalidazione |
|---|---|---|
| NET-01 | Due hook organization vs condiviso | Riduzione GET/SQL senza regressioni freshness, cambio account, colori e checkpoint |
| NET-02 | Global invalidation vs change-set | Equivalenza proiezioni e riduzione richieste/bytes; eventi concorrenti e fallback |
| NET-03 | Edit snapshot per card vs summary batch | Minore payload/parse/SQL e stessi indicatori, incl. occurrence override |
| NET-04 | Finestra completa vs prioritaria/delta | Miglior primo contenuto, nessuna omissione, scroll adiacente e DST |
| NET-05 | Session list per consumer vs query per subject | Stesso stato live/stop/pause e retry, no read obsolete |
| NET-06 | CSRF/context profiling | Breakdown autentico; ottimizzazione solo se rilevante e invarianti dimostrati |
| NET-07 | Conditional vs unconditional reads | Bytes/CPU/TTFB; no cross-user, 304 e invalidazione corretti |
| NET-08 | Prefetch off vs bounded intent | Hit utili, scarti, latenza p95 e carico sotto burst |
| NET-09 | Simulare P1 invalidate P2 reject P1 | Nessuna cancellazione indebita della nuova Promise o uso dato vecchio |
| NET-10 | JSON payload/codec/compression | End-to-end, bytes compressi, CPU/memoria, compatibilità; mantenere JSON se beneficio marginale |

## 7. Studio 03 — Backend Python, runtime, concorrenza e capacità

**Ambito:** CPython 3.14, FastAPI/ASGI, Uvicorn, SQLAlchemy 2.0 async e Psycopg 3.3; snapshot DANTE fissato a `0f2a156be88bf693781c655983fa530995ac6a52`. Studio in sola lettura. Le tecniche sono candidate, non decisioni di implementazione. EXP-02 è un modello isolato eseguito con CPython 3.13.5 del container di ricerca, non con l'interprete 3.14/WSL di DANTE. Nessuna baseline reale o nuova prova ufficiale di DANTE.

### 7.1 Anatomia della latenza server: CPU, attesa, ammissione

Un endpoint async non è necessariamente non bloccante. ASGI permette di intercalare richieste durante attese I/O; una coroutine esegue normalmente sul thread dell'event loop fino a un await che sospende effettivamente il lavoro. Una funzione sincrona invocata dentro `async def` non viene spostata automaticamente nel thread pool da FastAPI. Le funzioni route/dependency sincrone gestite dal framework possono invece essere offloadate (PY-S01). Una lunga espansione ricorrente, una conversione di migliaia di righe o una serializzazione possono quindi aumentare la latenza anche di richieste non correlate. Un `await` su una coroutine che termina immediatamente non è un punto di scheduling garantito.

Distinguere almeno questi segmenti, misurati con clock monotono nello stesso processo e correlati con trace ID tra processi:

```text
HTTP receive → admission/queue → auth admission → application context
  → pool acquisition/pre-ping → transaction/statement/lock waits
  → fetch/decode → Python projection → response validation/serialization
  → send/transport → browser parse → render/commit
```

Il tempo di uno span SQL può includere attesa I/O, lock e lavoro driver, non soltanto CPU PostgreSQL; più span paralleli non vanno sommati per ricavare il wall time. Non sottrarre timestamp browser/server senza sincronizzazione. Misurare il lag event loop con un timer periodico atteso vs effettivo, CPU thread/processo, RSS/PSS, pool acquisition, pending jobs, timeout, rifiuti e throughput. Un p95 HTTP elevato insieme a loop lag basso e pool wait elevato suggerisce una pista diversa da lag elevato e query veloci. Sono segnali, non prova causale.

### 7.2 Runtime reale e ammissione delle richieste

CODE: `pyproject.toml` richiede Python >=3.14,<3.15, Uvicorn `[standard]` >=0.52.1,<0.53, FastAPI, Pydantic, SQLAlchemy e Psycopg. `lifespan.py` usa `AsyncExitStack` per engine, Auth, Email (se abilitata), lifecycle e telemetria, con chiusura in ordine inverso. L'engine non viene creato per ogni richiesta. Non dedurre il loop o parser effettivi dall'extra `[standard]`: misurare `asyncio` vs `uvloop` e parser HTTP effettivo solo su runtime verificato; backend e proxy possono essere dominanti per carico reale (PY-S02).

Starlette offloada il lavoro sincrono tramite AnyIO, il cui limiter predefinito documentato è 40 token (PY-S03–04); non coincide con il default executor di asyncio, con il pool SQL o con quello Argon2 di DANTE. Sommare capacità realmente attive, non assumere un'unica risorsa. Più worker ASGI significano processi distinti, startup, memoria, pool DB, cache e limiti locali separati. Una cache locale non è automaticamente condivisa tra worker. Se il pool è 5+10, quattro processi possono arrivare teoricamente a 60 connessioni oltre agli altri servizi, non necessariamente occupate. Le impostazioni del deployment reale restano OPEN.

Uvicorn supporta limit-concurrency, backlog, timeout di keepalive e graceful shutdown. Il backlog socket è diverso dalla coda di lavoro applicativa. Non aumentare indiscriminatamente tutti i limiti: una coda più lunga può solo nascondere la saturazione e aumentare p99. Budget di ammissione per classe di lavoro, queue deadline, contatori di rejection e capacità riservata ai percorsi critici; preservare errori e retry documentati. Google SRE descrive degradazione controllata, load shedding e retry budget (PY-S05): non scartare silenziosamente una scrittura accettata, ma rifiutare prima dell'avvio o riconciliare in modo durevole. Un lavoro opzionale di prefetch non deve contendere indiscriminatamente risorse a Play/Stop/Save.

### 7.3 Un precedente interno: PasswordKdf

CODE: `auth/passwords.py:106–163,235–328` implementa un executor Argon2id dedicato, `BoundedSemaphore(max_concurrency)`, limite inflight = worker + queue, timeout di ammissione, misure active/inflight/rejection, dummy verifier inizializzato prima di servire signin, shutdown dei thread. `asyncio.shield(worker_future)` impedisce che la cancellazione dell'attesa marchi come annullato il Future sottostante; in caso di cancellation, callback di completamento rilascia slot e admission solo quando il worker finisce. Lo slot non rappresenta una richiesta HTTP, rappresenta una risorsa effettivamente occupata. Questo è un esempio interno di capacity isolation e backpressure già ben motivato.

Non generalizzare la KDF cambiandone i parametri di sicurezza; usare il principio, non il suo budget numerico. Un worker CPU, I/O remoto e transazione SQL hanno semantiche di cancellazione diverse. Per OR-Tools, indicizzazione e AI futuri valutare un admission controller separato, stato di lavoro, deadline e commit governato; un thread cancellato dal chiamante non termina necessariamente. L'executor KDF non va usato come pool generico. Non abbiamo profilato Argon2 né misurato pressione durante login; ciò è fuori dalla prova corrente.

### 7.4 Pool SQLAlchemy e materializzazione: il vincolo nascosto

CODE: `platform/config/database.py` default `pool_size=5`, `max_overflow=10`, `pool_timeout_seconds=30`, connect timeout 5 s, readiness timeout 2 s. `platform/database/runtime.py` engine asincrono `postgresql+psycopg`, `pool_pre_ping=True`, `hide_parameters=True`, session factory `expire_on_commit=False`, `autoflush=True`, `autobegin=False`. La factory produce sessioni indipendenti; `begin` esplicito, connessione lazily acquisita quando necessaria. `AsyncSession` non è una risorsa concorrente condivisibile da task indipendenti (PY-S06). Il pool tiene normalmente fino a pool_size connessioni idle; overflow aumenta capacità temporanea e viene chiuso al rilascio secondo il comportamento del pool. Pre-ping controlla connessioni stale prima dell'uso, non garantisce che una transazione non fallisca successivamente; non spegnerlo senza misurare/recovery test (PY-S07).

CODE: `routine_occurrence_materialization.py:1017–1108` enumera le sorgenti, ripara eventuale legacy first Event con guardia e poi, sequenzialmente, apre `gate.begin()` e advisory lock per source. Dentro il gate chiama `_occurrences.checkpoint` senza passare la sessione esterna; `occurrence.py:988–1001` apre una sessione propria se existing è None. Poi applica policy, ancora sotto il gate. La connessione del gate resta occupata mentre una seconda connessione viene acquisita; il lock protegge anche da hard delete concorrente. Non eliminare il gate né applicare `gather` illimitato. Questo non è un deadlock osservato: è un rischio di progettazione per la futura concorrenza (e un'ipotesi da stressare anche per più richieste concorrenti sul percorso attuale).

Modello di capacità: C = massimo di connessioni contemporanee per engine, R = riserva per altre richieste, g = connessioni esterne per unità, d = massimo di connessioni interne simultanee aggiuntive per unità. Un cap conservativo per unità di lavoro, sotto queste ipotesi, è floor((C−R)/(g+d)). Non costituisce garanzia se la riserva è soltanto nominale, se altri percorsi non rispettano l'ammissione o se le transazioni hanno ulteriori dipendenze/lock. C=15, R=3, g=d=1 → 6 unità in questo modello, NON raccomandazione di configurazione. Il limite deve essere globale per processo/risorsa e per classi di richieste, con capacità aggregata fra processi e utenti. Valutare anche riduzione della vita della connessione e composizione in-session, ma unificare transazioni può cambiare durata lock, isolamento, commit per fase, replay e visibilità; non è una semplice ottimizzazione.

**EXP-02a — pool starvation controllata.** `backend_concurrency_experiment.py` usa un semaforo da 15 slot, una barriera fa acquisire a tutte le sorgenti uno slot esterno prima che chiedano un secondo slot, uno snapshot osserva la prima ondata di acquisizioni. Le sorgenti che avanzano vengono liberate per permettere la conclusione; se nessuna avanza si cancella e si fa cleanup. Nessun PostgreSQL, timeout reale del pool o lock DB è simulato. Risultato:

| Sorgenti che trattengono il gate | Slot interni acquisiti prima ondata | In attesa | Completamento senza cancellazione |
|---:|---:|---:|---|
| 1 | 1 | 0 | sì |
| 4 | 4 | 0 | sì |
| 7 | 7 | 0 | sì |
| 8 | 7 | 1 | sì |
| 14 | 1 | 13 | sì |
| 15 | 0 | 15 | no |

Questo dimostra una possibilità strutturale di starvation, non una frequenza né una latenza reale. In DB un timeout può rompere lo stallo ma produrre errori, lavoro parzialmente committato e retry. Esperimento reale PY-01: 1/2/4/8 sorgenti per richiesta, più richieste indipendenti e sovrapposte, stesso/altro owner, pressione da letture normali, cancellazione e hard delete; log checkout/wait, lock, durata transazioni, esiti e readback; iniziare da cap molto piccolo, non dal massimo teorico.

### 7.5 TaskGroup, fan-out limitato e code

La scheda F del report originale usa TaskGroup + semaphore, ma crea una task per elemento. Limita la parte attiva, non i task pendenti. Distinguere (1) numero di unità ammesse, (2) task schedulate, (3) operazioni attive, (4) risorse fisiche trattenute. Per input batch finito già in memoria, un iteratore condiviso tra k coroutine sullo stesso event loop e `TaskGroup` con k worker può evitare N task. Se il produttore è asincrono usare una queue con maxsize positivo, producer che attende capacità, sentinel/completion e cleanup su errore; per traffico HTTP serve anche limite di admission globale, non un producer infinito che accumula richieste in attesa. Conservare output ordinato tramite indice se il contratto lo richiede; non trattenere tutti i risultati se il consumatore può ricevere uno stream e l'atomicità lo permette. Misurare tempo di attesa in coda, age/deadline, throughput, memory e fairness. TaskGroup cancella siblings su eccezione non-cancellation, non annulla commit precedenti (PY-S08).

**EXP-02b — task per item vs worker fissi.** 10.000 job sintetici (`await asyncio.sleep(0)`), massimo 8 attivi, 3 esecuzioni per modalità, CPython 3.13.5 Linux x86_64. `tracemalloc` attivo per ogni prova; gli input sono generatori/iteratore di range e non si conserva l'output, così il confronto isola principalmente il costo della topologia task. Entrambe le modalità completano 10.000 job con picco 8 attivi. Mediana peak traced allocations: task-per-item 14.865.116 byte (~14,18 MiB), fixed workers 13.528 byte (~13,21 KiB). Numero task create: 10.000 contro 8. Tempi sotto tracemalloc: task-per-item 265–430 ms, fixed workers 39–41 ms (3 prove, non benchmark statistico robusto). Il rapporto di memoria ~1.099× riguarda esclusivamente allocazioni Python tracciate in questo micro-workload; non è RSS, risparmio del backend o vantaggio atteso con 10.000 query. I tempi includono profiler, dipendono da macchina/versione, non usarli per scegliere un cap di produzione. Sorgente e JSON inclusi, ripetere su 3.14 WSL se utile. Il vantaggio trasferibile è la riduzione O(N)→O(k) dei task in-flight nell'implementazione a iteratore, non l'eliminazione della memoria per input e output applicativi.

### 7.6 Cancellazione, timeout e conferma delle operazioni

Distinguere timeout connect, checkout, lock, statement, totale transazione, HTTP/proxy/client e queue. `statement_timeout` non limita l'intero percorso composto da più statement; `lock_timeout` riguarda attese lock. Codice: session panel imposta 8 s per statement, Activity core edit SERIALIZABLE e SET LOCAL statement_timeout 15 s / lock_timeout 5 s (`activity_edit_snapshot_api.py:477–550`). Non sono un budget end-to-end. Prima di uniformare valori verificare finalità e contratto di errore; timeout interno più corto di quello esterno consente risposta utile ma i budget effettivi dipendono dal tempo già consumato. `asyncio.timeout` e TaskGroup usano cancellation; non ingoiare CancelledError; `wait_for` può attendere cleanup (PY-S08). Abort browser non significa rollback. Evitare shield indiscriminato di scritture e task orfane.

- Prima del commit: cancellation/errore devono chiudere transaction e rilasciare risorse; i risultati parziali non diventano successo.
- Dopo commit ma prima di ricevere risposta: esito incerto dal client. Replay con operation ID invariato e fingerprint; interrogazione ricevuta canonica, mai nuovo ID alla cieca.
- Multi-transaction checkpoint: una sorgente può aver committato anche se una successiva fallisce. TaskGroup non rende il batch atomico; mantenere replay/provenienza e contract di avanzamento, non promettere rollback retroattivo.
- SERIALIZABLE/serialization failure: eventuale retry di tutta la transazione, fresh snapshot e budget limitato, non singolo statement in transazione fallita. Non ritentare indiscriminatamente 409 di revisione/intent; non applicare retry a side effects esterni non idempotenti.

In particolare `revise_activity_core` ritorna il risultato all'interno di `async with session.begin()`: il context manager conclude prima che la funzione ritorni definitivamente. Conservare questo ordine quando si ottimizza la latenza. Separare ricevuta canonica da risposta UI, già discusso in §6.

### 7.7 Ridurre lavoro Python e driver nella materializzazione

CODE: `occurrence.py:1079–1219` crea fingerprint, apre transazione, chiama begin checkpoint SQL, carica history e allowance se non replay, valuta coordinate con funzioni sincrone, effettua un await execute per candidato, legge e ordina il risultato. Il costo CPU di valutazione è dentro la durata della transazione e sotto il gate esterno nel percorso materialization. Quindi una micro-ottimizzazione del calcolo può anche ridurre occupazione connessioni; spostare il calcolo fuori senza legarlo a revisioni e revalidare prima di scrivere può invece introdurre corse. Scomporre `history load`, evaluator CPU, candidate conversion, statement loop, result decode, policy application. Sorgente vuota, 730 coordinate, serie longeva/rare, più revisioni e DST sono casi diversi.

CODE: `_apply_event_policy` (239–337) usa già un unico scope sessione/transazione per leggere policy iniziale e first-occurrence link; conserva policy per recurrence state in una dict locale; salta prima istanza e skipped. Nota: un singolo transaction scope PostgreSQL READ COMMITTED non garantisce snapshot unico fra statement; verificare isolamento effettivo prima di basare ottimizzazione sulla consistenza delle due letture. Ogni occorrenza ammessa può comunque invocare establish schedule, reminder, reality, objectives; quando placement protected, schedule+lock sono atomici e replay conserva override locale. `_apply_routine_policy` (920–999) carica in batch binding Activity delle occorrenze e salta quelle già materializzate, mantenendo eccezioni locali. Queste sono ottimizzazioni già presenti, non da reinventare. Prima candidata è capire perché una policy già applicata viene ancora interrogata e quali write sono replay/no-op, non eliminare regole a caso. Coverage di source/revision, set-based SQL, batching, prepared statements e pipeline saranno trattati nel blocco 04; pipeline riduce turni di protocollo, non rende query sequenziali sulla stessa connessione parallele; la documentazione Psycopg la qualifica sperimentale, `executemany` usa già pipeline da 3.1 (PY-S09, docs consultate puntano al ramo dev, verificare versione installata 3.3.x prima dell'adozione). Non bypassare routine autorizzative per un bulk insert più rapido.

### 7.8 Auth/context: costi fissi moltiplicati

CODE: `auth/service.py:260–318`: `admit_session` decodifica bearer, costruisce verifier, SELECT join AuthSession+Account in transazione, verifica revoked, expiry, idle e account status, deriva CSRF. `context/service.py` esegue separatamente SELECT account_application_context e solo se assente ensure. In caso tipico di account esistente, sono due statement principali in due scope transazionali prima del lavoro dell'endpoint; eventuali pre-ping, middleware e altri statement non inclusi. Questo spiega perché eliminare 1 GET duplicata risparmia più del payload. Da misurare quanto costino queste ammissioni rispetto al dominio.

Alternative reversibili: evitare duplicate fetch, riusare dependency FastAPI nello stesso request scope quando semanticamente identica; disegnare bootstrap/read model ristretto, raggruppare query auth+context solo se garantisce gli stessi controlli e comportamento lazy/context integrity. Non usare cache cross-request di autorizzazione stale, non sopprimere CSRF/revoca, non trattare un token client come prova di ammissione corrente. Separare contesto immutabile/proiezione da decisioni security-sensitive; provare revoca tra richieste, cambio timezone, account status, doppio cookie, first-use concorrente. Unificare transazioni senza audit può alterare momento di verifica e isolamento. Priorità HYP dopo misurazione, non sostituzione delle guardie.

### 7.9 Serializzazione, validazione e oggetti Python

Pydantic 2 e pydantic-core offrono un percorso di validazione compilato e operazioni JSON. Per input raw JSON `model_validate_json` può evitare un passaggio `json.loads`+validate, ma validatori custom before/wrap e semantica dei tipi possono rendere il risultato diverso; TypeAdapter è da costruire una volta nei percorsi caldi invece di ricompilare schema per elemento (PY-S10). FastAPI response_model è parte del contratto e del filtraggio; un `Response` manuale può evitare il percorso normale ma richiede provare validazione, formato, errori, OpenAPI e assenza di campi privati. Non scambiare bytes più piccoli per sicurezza ridotta. Usare benchmark end-to-end con payload reale, campo opzionale, numeri decimali, UUID, timezone, stato storico, 100 Sessioni, 730 coordinate; analizzare decode driver → conversione Python → Pydantic → encode → compressione → parse frontend. Caching di oggetti validati possibile solo con key completa e immutabilità.

CODE: `occurrence.py` usa già dataclass `frozen=True, slots=True` per molte coordinate, history, candidate, view e receipt. Non proporre slots globalmente come novità. Python dataclass con slots riduce attributi dinamici e spesso footprint, ma eventuali riferimenti, contenitori interni e GC restano. Evitare conversioni RowMapping→dict→oggetto→dict quando inutili, però non passare oggetti raw non autorizzati al client. Iterator/generator riducono materializzazioni se non serve ordinare o riutilizzare l'insieme; streaming mantiene potenzialmente aperte connessioni più a lungo e non è gratuito. List comprehension, dict/set lookup, `min(..., key=...)` invece di sort quando serve un solo estremo, caching di risultati pure con bound/invalidation; non sostituire forme leggibili senza misurare hotspot. `ZoneInfo(key)` ha già una cache del costruttore (PY-S11): non aggiungere una seconda cache soltanto per istanziare ZoneInfo. Precomputare conversioni ripetute con chiave che comprende data, zona, fold/rule, revisione, tzdata quando pertinente.

**Ulteriore riscontro CODE:** `session_panel_api.py:120–224` costruisce Pydantic `ActivityScheduleResponse` per schedule, bounds indicizzati per ref (già buono), poi per owner scansiona stopped visuals per capire main stop e, quando main è aperta, cerca il massimo started_at fra visual compatibili. Possibile indice per activity_ref e planned_schedule_ref costruito una volta, con normalizzazione delle identità, preserving main/child, attempt corrente e `now`; eliminare conversioni str e scansioni ripetute solo con test equivalenza. Verificare anche la costruzione della lista changes (se serve soltanto il prossimo boundary, min incrementale riduce memoria; controllare l'intera funzione e tie/order prima di sostituire). Non è un hotspot misurato. PY-09 usa stessi record sintetici e real fixture, comprende child Stop di un tentativo precedente, main Pause/Stop, all-day, sessione fuori finestra, DST, no record. Misurare CPU/allocazioni e response equality.

### 7.10 CPython contemporaneo: GIL, processi, subinterpreters, JIT

| Modalità | Problema adatto | Limite principale |
|---|---|---|
| asyncio/event loop | molte attese I/O | CPU sincrona blocca il loop |
| ThreadPoolExecutor | I/O bloccante, estensioni native che liberano GIL | CPU Python GIL-bound, coda e cancellazione effettiva |
| ProcessPoolExecutor | CPU Python parallelizzabile | startup, IPC, pickle, memoria, import/risorse per processo |
| InterpreterPoolExecutor (3.14) | calcoli isolabili multi-core, per-interpreter GIL | stato isolato, serializzazione, compatibilità estensioni |
| CPython free-threaded | CPU multithread con dati e librerie compatibili | sincronizzazione esplicita, costi memoria, extension support |
| Native kernel/Rust | hotspot puro e stabile | boundary, build, portability, manutenzione |
| JIT/tail-call interpreter | runtime sperimentale da profilare | non equivalenti; dipendenza da build e piattaforma |

Fonti PY-S12–14: Python 3.14 rende disponibile InterpreterPoolExecutor, con interpreti isolati; non passare sessioni SQL, runtime async, lock o oggetti mutabili non serializzabili. `Executor.map(buffersize=...)` (3.14) limita il backlog dei risultati non ancora consumati; non sostituisce un limiter async o la gestione di priorità. Process pool richiede payload e funzione serializzabili e lifecycle esplicito; non ereditare connessioni DB aperte dopo fork. Per Python 3.14 free-threaded è una modalità supportata ma occorre verificare ABI/wheel e librerie (Psycopg, Pydantic-core, cryptography, OR-Tools, ecc.), presenza GIL effettiva dopo import, data race, RSS e prestazioni single-thread. Non affidarsi al GIL come lock applicativo. JIT sperimentale e tail-call interpreter sono distinti; il secondo dipende dalla toolchain compatibile e non implementa tail-call optimization del codice utente. Non installare runtime sperimentale in produzione per una promessa di benchmark generico. Prima misurare se CPU Python domina realmente e ridurre lavoro; poi isolare un kernel deterministico, confrontare default 3.14/3.14t, thread/process/interpreter e native, con test di equivalenza.

### 7.11 Memoria, GC e profiling: lezioni industriali

Instagram/Meta: in un'architettura web pre-fork, oggetti condivisi tra processi subivano copy-on-write anche quando il contenuto appariva immutabile, a causa di metadati come refcount e GC; il team ha studiato freeze del GC e immortal objects, contribuendo alla piattaforma Python (PY-S15–17). Questo è un caso di studio su memoria/CPU e data locality, non prova che disabilitare il GC sia opportuno in DANTE. Worker Uvicorn, modelli di avvio e workload non coincidono con pre-fork Instagram. Prima misurare memoria per processo, PSS oltre a RSS per pagine condivise, allocazioni Python, native allocations, leak e high-water mark. `tracemalloc` non misura tutta la memoria nativa o il database e modifica costo/tempi; cProfile conta chiamate ed execution time ma può perturbare il percorso; profiler statistico e `perf`/eBPF in ambiente diagnostico per CPU native/attese; non catturare credenziali/PII. `-X importtime` è utile per startup, separare import, creazione engine lazy, warmup KDF, migrazioni e dati. Misurare GC pause e retention prima di tuning threshold, `gc.freeze()` soltanto per modello con fork e verifica leak, non disabilitare GC globalmente. Meta ha inoltre documentato contributi CPython 3.12 a comprehensions e asyncio (PY-S17); le ottimizzazioni runtime possono rendere obsolete regole di micro-tuning vecchie. Le nostre versioni sono dichiarate, non ancora profilate su WSL.

### 7.12 Catalogo backend e prove successive

| ID | Tecnica/esperimento | Stato | Criteri e rischi |
|---|---|---|---|
| PY-01 | Concorrenza bounded su sorgenti e pool globale | CODE/HYP + EXP-02a | Avanzamento, pool wait, lock, throughput, replay/no-resurrection; cap per richiesta da solo insufficiente |
| PY-02 | Worker fissi, admission bounded, queue deadline | EXT/EXP-02b | Task count, RSS, p95/99, queue reject, fairness, nessuna perdita di risultato |
| PY-03 | Loop lag, span pool acquisition, CPU evaluator | HYP | Misura separata da SQL; overhead e privacy |
| PY-04 | Riduzione scope transazionali / composizione in-session | CODE/HYP | Conservare lock e atomicità previste; error injection e isolation |
| PY-05 | Runtime asyncio/uvloop, HTTP parser, worker count | EXT/HYP | Throughput e tail con DB realistico, startup/RSS e connection budget |
| PY-06 | Pydantic adapter reuse, payload decode/encode | EXT/HYP | CPU, payload, contratto e filtraggio identici |
| PY-07 | Isolare CPU-heavy kernel | EXT/HYP | Default vs thread/process/interpreter/free-threaded; transfer+queue overhead e precisione |
| PY-08 | Auth/context read cost | CODE/HYP | Trace 2 letture di base, revoca e bootstrap, no auth stale |
| PY-09 | Indicizzare Session panel e calcoli ripetuti | CODE/HYP | Differential test delle risposte, attempt boundaries, timezones, CPU/memoria |
| PY-10 | Cancellation/timeout e commit ambiguity | CODE/HYP | Fault injection: prima/durante/dopo commit, retry operation ID e cleanup slot |
| PY-11 | Valutazione ricorrenze e policy reuse | CODE/HYP | CPU vs statement+policy cost, serie con eccezioni e history; DB-02/03 |
| PY-12 | GC, object layout, startup/import | CODE/EXT/HYP | RSS/PSS e allocazioni a regime, startup p95, no leak; no tuning globale alla cieca |

Micro-candidate aggiuntive: costruire chiavi/UUID/zone normalizzate una sola volta per unità, evitare sort ripetuti, riusare compiled regex e validatori, bounded memoization di funzioni pure, `dataclass(slots=True)` già presente, ridurre `dict(row)` e doppie serializzazioni quando equivalenti, verificare lazy vs eager materialization, prepared statements già supportati dal driver, `contextvars` per tracing non come authorization cache, log formatting differito e bounded cardinality, evitare sync SDK sul loop, risorse HTTP client a lifespan con timeout, prewarm opzionale limitato. Tutte subordinare a profiling e correttezza; non sono difetti attestati per tutto DANTE.

### 7.13 Fonti primarie e riferimenti verificabili del blocco 03

PY-S01. [FastAPI — Concurrency and async/await](https://fastapi.tiangolo.com/async/).
PY-S02. [Uvicorn — Settings](https://uvicorn.dev/settings/), [Server Behavior](https://uvicorn.dev/server-behavior/).
PY-S03. [Starlette — Thread pool](https://www.starlette.io/threadpool/).
PY-S04. [AnyIO — Working with threads](https://anyio.readthedocs.io/en/stable/threads.html).
PY-S05. [Google SRE — Service best practices](https://sre.google/sre-book/service-best-practices/), [Addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/).
PY-S06. [SQLAlchemy 2.0 — Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html).
PY-S07. [SQLAlchemy 2.0 — Connection pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html).
PY-S08. [Python 3.14 — Coroutines and tasks](https://docs.python.org/3.14/library/asyncio-task.html), [Event loop](https://docs.python.org/3.14/library/asyncio-eventloop.html).
PY-S09. [Psycopg — Pipeline mode](https://www.psycopg.org/psycopg3/docs/advanced/pipeline.html), [Prepared statements](https://www.psycopg.org/psycopg3/docs/advanced/prepare.html), [Engineering article on pipeline](https://www.psycopg.org/articles/2024/05/08/psycopg3-pipeline-mode/) (2024). Docs online correnti non necessariamente versione 3.3 risolta nel progetto.
PY-S10. [Pydantic — Performance](https://pydantic.dev/docs/validation/latest/concepts/performance/), [Type adapter](https://pydantic.dev/docs/validation/latest/concepts/type_adapter/).
PY-S11. [Python 3.14 — zoneinfo](https://docs.python.org/3.14/library/zoneinfo.html).
PY-S12. [Python 3.14 — concurrent.futures](https://docs.python.org/3.14/library/concurrent.futures.html).
PY-S13. [Python 3.14 — Free threading](https://docs.python.org/3.14/howto/free-threading-python.html).
PY-S14. [Python 3.14 — What's new](https://docs.python.org/3.14/whatsnew/3.14.html), [Build configuration](https://docs.python.org/3.14/using/configure.html).
PY-S15. [Instagram Engineering — Copy-on-write friendly Python garbage collection](https://medium.com/instagram-engineering/copy-on-write-friendly-python-garbage-collection-ad6ed5233ddf) (2017).
PY-S16. [Meta — Immortal objects for Python](https://engineering.fb.com/2023/08/15/developer-tools/immortal-objects-for-python-instagram-meta/) (2023).
PY-S17. [Meta — New features in Python 3.12](https://engineering.fb.com/2023/10/05/developer-tools/python-312-meta-new-features/) (2023).
PY-S18. [Python 3.14 — tracemalloc](https://docs.python.org/3.14/library/tracemalloc.html), [gc](https://docs.python.org/3.14/library/gc.html), [profilers](https://docs.python.org/3.14/library/profile.html), [command-line options](https://docs.python.org/3.14/using/cmdline.html).

Riferimenti CODE aggiuntivi (link immutabili via base §12.1): `apps/backend/pyproject.toml`; `apps/backend/src/dante/bootstrap/lifespan.py`; `platform/config/database.py`; `platform/database/runtime.py`; `auth/passwords.py:106–163,235–328`; `auth/service.py:260–318`; `context/service.py`; `modules/temporal/occurrence.py:81–164,988–1001,1079–1219`; `modules/temporal/routine_occurrence_materialization.py:239–337,920–1108`; `modules/temporal/activity_edit_snapshot_api.py:477–550`; `modules/temporal/session_panel_api.py:120–224,304–397`. Scope di analisi non esaustivo; non certifica l'intera sicurezza/concorrenza backend né il nuovo HEAD.

## 8. Studio 04 — PostgreSQL 18, persistenza, SQL e costo delle proiezioni

**Ambito:** studio indipendente su checkpoint immutabile `0f2a156be88bf693781c655983fa530995ac6a52`. CODE = sorgente esaminato; DOC = Database Dictionary/migrazione storica; EXT = documentazione primaria; EXP = modello riproducibile; HYP = candidato da validare. Non è un audit completo del DB né un progetto di migrazione approvato. Non è disponibile PostgreSQL/psql/Docker in questo ambiente; nessun piano reale, statistica live o benchmark SQL è stato ottenuto qui. PostgreSQL 18.6 è la versione dell'immagine dichiarata, non misurata sul PC utente. Non toccare B15.0 né il suo raccoglitore.

### 8.1 Autorità, identità, storico e località dei dati

DANTE conserva identità native, stati materiali, storico degli episodi correnti e un puntatore corrente. La vista `schedule_current_placement` NON è una materialized view: Dictionary la descrive come vista aggiornabile su `dante.scoped_current_material_state` con predicato `facet_code='schedule.placement'` e `LOCAL CHECK OPTION`. La tabella sottostante ha PK `(scoped_owner_ref,facet_code)` e UNIQUE `(material_state_ref)`. Recuperare il corrente non richiede necessariamente attraversare tutta la cronologia. Il costo del join verso lo stato e i payload specifici è un problema distinto. Non confondere gli episodi di dominio immutabili con le versioni fisiche MVCC, né eliminare storico necessario per ridurre tuple morte.

Inventario mirato del Dictionary (DOC, dichiarato allo SHA, non `pg_catalog` live):

| Oggetto | Indici rilevanti già presenti | Implicazione |
|---|---|---|
| `schedule` | PK schedule_ref; B-tree subject_native_ref | Lookup per soggetto, non direttamente per data |
| `schedule_placement_state` | PK material_state_ref; schedule_ref | Stato per identità e percorso storico |
| `schedule_placement_current_history` | PK schedule_ref/current_from_at; unique parziale schedule_ref WHERE current_until_at IS NULL; material_state_ref | Un solo episodio aperto; storico indicizzato |
| `session_timing_current_history` | Schema analogo per session_ref | Stessa distinzione corrente/storico |
| `temporal_objective_evaluation_current_history` | PK objective_ref/current_from_at; unique parziale open | Lookup storico e vincolo di unicità corrente |
| Payload `date_state`, `floating_local_state`, `named_zone_state`, `absolute_state`, `coarse_local_period_state` | ciascuno PK material_state_ref, nessun altro indice nella scheda esaminata | Layout orientato al join per stato, non al range scan. Non conclude che serva un indice data |
| `activity_intention` e `event_expectation` | self_person_ref, created_at, identity | Lookup per utente e ordine stabile, non ordine temporale Schedule |
| `temporal_objective` | self_person_ref, subject_kind, subject_native_ref, presentation_order | Buona base per query batch soggetto |
| `auth_session` | UNIQUE secret_verifier, account_ref | Ammissione ha lookup selettivo già previsto |
| `account_application_context` | PK account_ref | Lookup contesto singolo indicizzato |
| `occurrence_checkpoint_operation` | PK self_person_ref/operation_id; source_native_ref/start_date/end_date_exclusive/accepted_at | Receipt/replay e ricerca per sorgente, non coverage di completezza |
| `occurrence_checkpoint_result` | PK self_person_ref/operation_id/occurrence_ref; indice occurrence_ref | Join e replay per receipt, possibile crescita tecnica separata dal dominio |

Il numero di indici non è un indicatore di qualità isolato. Gli indici univoci e per FK/controllo del dominio servono anche a write correctness. Non eliminare indici per `idx_scan=0`: statistiche resettate, pochi giorni di traffico, percorsi rari, replica o vincolo possono spiegarlo. Non riscrivere identità, FK, routine ACL o migrazioni applicate per vantaggi presunti. Un read model con dati denormalizzati è una derivazione ricostruibile, non un nuovo proprietario dello stato. Misurare località: ordine fisico, pagine heap/index, cache hit, dimensioni di relazione e skew per persona. UUIDv7 è già utilizzato nella materializzazione storica `_55` (DOC); non promette ordinamento totale dei commit, né autorizza il riuso come cursore di sincronizzazione. Identità e ordine di persistenza sono dimensioni separate.

### 8.2 MVCC, aggiornamenti fisici, VACUUM e TOAST

MVCC permette a snapshot differenti di osservare versioni differenti di una riga. UPDATE normalmente produce una nuova versione fisica; DELETE rende una versione non più visibile a transazioni future, ma reclamare spazio dipende dalla visibilità. Le versioni semantiche di DANTE sono invece righe intenzionalmente conservate. `n_dead_tup` (stima) non quantifica tutto lo storico di business; `VACUUM` non deve cancellare tale storico. Una transazione lunga o idle-in-transaction può mantenere snapshot/lock, ostacolare rimozione tuple, aumentare costi di manutenzione e saturare connessioni. Verificare anche slot di replica che trattengono WAL/xmin se introdotti in futuro.

HOT (Heap-Only Tuple): quando l'update non modifica colonne referenziate da indici non summarizing e c'è spazio sulla stessa pagina, PostgreSQL può evitare nuove voci negli indici. Questo è diverso dal ridurre i vincoli. Nel modello corrente, chiudere un episodio modifica `current_until_at`, che appartiene al predicato di un indice parziale; non assumere HOT per quella modifica. Aggiornare un current pointer il cui `material_state_ref` è indicizzato può richiedere manutenzione indice. Invece un attributo tecnico frequentemente aggiornato non indicizzato può beneficiare di HOT se resta spazio. Misurare `n_tup_hot_upd/n_tup_upd` con delta, `n_dead_tup`, dimensione e WAL; fillfactor inferiore può aiutare tabelle soggette a update, ma consuma pagine e riduce densità delle scansioni. B-tree fillfactor e heap fillfactor sono distinti; non modificare entrambi senza prova. Non confondere HOT con performance di insert append-heavy.

Visibility map: PostgreSQL può rispondere da un indice con payload incluso quando tutte le colonne richieste sono presenti e la pagina heap risulta all-visible, altrimenti serve heap fetch. Un covering index non garantisce zero I/O; una tabella con cambiamenti continui può vanificare buona parte del beneficio. Considerare su read model stabile o storico letto spesso, non includere grandi JSON/titoli arbitrariamente: ingombro, cache, limiti dimensione tuple indice e costi DML. Misurare `Heap Fetches` di `Index Only Scan` dopo sequenze realistiche, non soltanto dopo VACUUM manuale.

VACUUM ordinario favorisce riutilizzo interno dello spazio, mantiene visibility map e previene wraparound tramite freezing; non è `VACUUM FULL` (riscrittura/blocco invasivo). ANALYZE aggiorna le statistiche usate dal planner. Autovacuum per-tabella può servire quando una tabella piccola/molta churn o una molto grande non riceve manutenzione abbastanza spesso. Usare contatori e andamento temporale, non una formula globale. Non disabilitare autovacuum né alzare soglie per mascherarne il costo. Analisi per read/write burst, vacuum progress, age(xid), dead tuples, blocchi letti, WAL e durata; eventuale reindex/compaction richiede manutenzione/space budget e migrazioni governate.

TOAST: valori variabili di grandi dimensioni possono essere compressi e/o spostati in una relazione secondaria (pagine solitamente 8 KiB). Richiedere JSON/snapshot interi quando bastano due attributi può aumentare lavoro di recupero, decompressione, serializzazione DB, parsing Python e rete. Non tutti i valori TOAST vengono letti se non proiettati/usati. `pg_column_size`, table/index/toast sizes e `EXPLAIN SERIALIZE TEXT` aiutano a scomporre il costo, senza dump di contenuti privati. Non convertire tutti i JSONB in tabelle né usare un JSONB monolitico per evitare join. Sono trade-off di selettività, aggiornamento, validazione, tracciabilità e dimensione. [PG-S02–06].

### 8.3 Anatomia del percorso SQL Timeline

CODE `application.py:547–1044`: bounds data civile e istanti UTC calcolati prima delle query. Due statement: Schedule accettate e Occurrence attese. Entrambi nella stessa transazione, conversione di row mapping a oggetti dopo l'uscita dal contesto; non ottimizzare spostando quella conversione fuori dalla transazione perché lo è già. Una transazione READ COMMITTED normalmente usa snapshot per statement; perciò se il livello effettivo è READ COMMITTED, non garantisce che le due query vedano esattamente lo stesso snapshot durante una materializzazione concorrente. Non è un bug confermato; verificare configurazione e contract, dedup/merge e race riproducibile. Se serve consistenza comune, valutare query unica o REPEATABLE READ read-only con test dei costi e semantica, non cambiare isolamento globalmente.

- `scheduled_occurrence` parte da `schedule` e `schedule_current_placement`, chiama `get_self_occurrence(actor,schedule.subject_native_ref)` e `is_self_recurring_occurrence_superseded`, DISTINCT ON per soggetto. Il filtro window finale avviene più avanti. Sorgente testuale non equivale a ordine effettivo di esecuzione. Il piano può anticipare filtri o riordinare join; va verificato quante schedule/utenti vengano visitati e quante function scan scartino righe. `get_self_occurrence` ha controllo di proprietà: non è una dimostrazione di leakage. È una candidata ad anticipare il filtro autorizzato, non una licenza a bypassare la routine.
- `event_structure AS MATERIALIZED` deduplica coppie `(source_native_ref, governing_recurrence_state_ref)` e carica policy per revisione. È già una forma di late enrichment e riuso: preservarla o dimostrare variante equivalente. CTE materializzata può evitare calcolo ripetuto ma impedire pushdown e creare risultati intermedi. `NOT MATERIALIZED` non è una ricetta universale: può moltiplicare il lavoro di funzioni costose.
- La proiezione finale usa LATERAL `get_self_schedule_placement_lock` e `get_self_activity_schedule_roles(actor, ARRAY[subject])`, e un ulteriore NOT EXISTS sulle role per non mostrare l'envelope quando ci sono intervalli. Dictionary mostra una API già batch (`uuid[]`), ma invocata qui con array singleton. Studiare un'unica lettura batch per insieme di Activity selezionate e join su Schedule ref, mantenendo i fallback legacy, retired, envelope/planned/interval e owner scope. Verificare loop reali perché planner può già ottimizzare parte del percorso (Memoize possibile, non garantito).
- Cinque join payload (date_span, floating, named-zone, absolute, coarse), OR temporale e CASE di ordinamento proiettato. Queste forme non sono intercambiabili. Una query `UNION ALL` per forma potrebbe consentire piani/indici più specifici prima dei join di arricchimento. Rami devono essere mutuamente esclusivi (discriminatore e guardie), stessi NULL, range [), ordinamento, accesso, dedup; non sostituire con UNION DISTINCT che scarta identità legittime. Confrontare con `EXCEPT ALL` in entrambe le direzioni e ordinamento separato; confrontare output HTTP e invarianti, non solo righe SQL.
- `expected_occurrence AS MATERIALIZED`: legge attese già registrate, poi esclude superseded, prima Event già rappresentata e Activity derivata già materializzata. Non genera una occurrence nel browser. In origine `_57` introduce PL/pgSQL SECURITY DEFINER con window max 62 giorni e verifica zona. Leggere `pg_get_functiondef` della versione realmente migrata prima di intervenire: migrazioni successive potrebbero aver modificato il corpo.
- `activity_edit_snapshot_api.py:145–259`: singola query JSONB aggrega policy, schedule, obiettivi e lock. È già un batching SQL, non una N+1 HTTP nel suo interno. Tuttavia contiene funzioni LATERAL per ciascun objective e `list_self_life_area_assignments(actor)` con filtro per soggetto esterno. Va misurato se il filtro viene spinto o viene ricostruita l'intera lista di assegnazioni (a causa della barriera funzione). Una proiezione specifica per card può evitare sia tutto il JSON sia il lavoro sottostante.
- `resolution_queue_api.py:306–347`: `_OBJECTIVE_WORK` sceglie latest per kind/ref e fa LATERAL sugli obiettivi, poi filtri di pending e OFFSET. `_CHRONOLOGY_CANDIDATES` già keyset su `(end_key,schedule_ref)`. Poiché `end_key` è proiezione derivata da forme temporali, keyset non garantisce index scan; osservare sort/loops/buffer. Convertire obiettivi a keyset può migliorare deep pages ma non sostituisce ricerca completa e raggruppamento; cursor e consistenza se cambia il dataset vanno progettati (vedi NET e futuro SYNC). GitLab documenta necessità di misurare anche pagina successiva e compatibilità con ordine/indice [PG-S23].

**Candidata read model:** separare identificazione autorizzata dei candidati correnti in finestra dall'arricchimento; preaggregare ruolo/policy per soggetti superstiti. Primo esperimento è riscrittura query equivalente (no DDL), secondo indici coerenti, terzo eventualmente projection table indicizzata solo per corrente. Non costruire proiezione che mescoli timezone di visualizzazione, esecuzione fattuale e coordinate civili; non consentire ritorno di occurrence saltate o Schedule bloccate in modo incompatibile.

### 8.4 Planner/executor, stime e funzioni governate

Il planner confronta costi stimati di scan e join, non tempi misurati. Sequential scan è ragionevole per insiemi piccoli o larga frazione dei record; B-tree non sempre vince. Nested loop eccellente con outer piccolo e lookup selettivo, pessimo se outer cardinality/loops inattesi; hash join consuma memoria e può spillare in batch; merge join richiede ordine utile o sort. Bitmap scan può combinare indici con visita heap per pagina, ma può diventare lossy e richiedere recheck. `EXPLAIN ANALYZE` confronta actual/estimated, loops (tempo/righe per-loop sono medie), rows removed, buffers, sort method/disk, hash batches, parallel workers planned/launched. Non sommare tempi inclusivi di nodi parent e child. Shared buffer read non significa necessariamente disco fisico (OS page cache); tempi I/O richiedono `track_io_timing`, e costo di timing va stimato. Distinguere planning/parse da execution, trigger e commit, serialization client/DB e rete. `SERIALIZE TEXT` non invia il payload al client; anche EXPLAIN ANALYZE ha overhead, non sostituisce latency reale. Deferred constraint trigger possono eseguire al commit e non comparire nel piano del singolo statement.

`SECURITY DEFINER` e funzione con SET search_path sono necessarie per boundary di DANTE. Il Dictionary dichiara `get_self_occurrence` SQL STABLE PARALLEL RESTRICTED, `get_self_activity_schedule_roles` PL/pgSQL STABLE RESTRICTED, `list_self_expected_occurrences_in_window` PL/pgSQL STABLE RESTRICTED, `list_self_temporal_objectives` SQL STABLE RESTRICTED; materializzazione/begin VOLATILE UNSAFE. Funzioni SQL SECURITY DEFINER non vanno assunte inlineabili; PL/pgSQL può nascondere piano interno al piano esterno, e le stime `ROWS`/`COST` possono differire molto dal numero reale. PostgreSQL default tipico per set-returning function senza ROWS esplicito è 1000; non sappiamo i `prorows/procost` effettivi. Diagnostica pg_proc e nested EXPLAIN in ambiente separato. Per routine che restituisce al massimo una riga verificare vincolo e body attuale prima di ipotizzare ROWS 1; per batch dimensione dipendente dal parametro, non fissare una costante arbitraria per tutti i carichi. Non falsificare `IMMUTABLE`, `LEAKPROOF`, `PARALLEL SAFE` per indurre un piano: può creare errori semantici, sicurezza o risultati errati. Non spostare proprietà/filtri fuori dalla barriera privilegi per favorire pushdown.

Statistics: histogram, MCV e n_distinct aiutano stime singola colonna; extended stats su dipendenze/MCV/n-distinct utili quando predicati correlati su stessa relazione portano a misestimate. Esempio: owner molto skewed e stato/forma temporale, ma servono predicati realmente presenti. Non aspettarsi che risolvano automaticamente tutte le stime fra tabelle/func. `ALTER ... SET STATISTICS` per colonna da testare con ANALYZE; maggior sampling e planning cost. Prepared statement generic evita planning ripetuto; custom usa valori effettivi, può adattarsi a piccolo vs grande utente o finestra. Confrontare `plan_cache_mode` in singola sessione diagnostica e `EXPLAIN EXECUTE`, non disabilitare cache globale. Psycopg prepara automaticamente statement ripetuti in condizioni supportate, verifica config e interoperabilità con pool/proxy prima di cambiare. [PG-S07–13].

### 8.5 Filtri temporali indicizzabili e correttezza timezone (EXP-03b)

Nella migrazione `_57` il corpo originale applica `timezone(requested_effective_zone_id,c.resolved_at)::date >= start_date` e `< end_date`, analogo per elapsed. Un'espressione sul campo (zona parametro) rende difficile sfruttare direttamente un normale B-tree su timestamp. Verificare la definizione attuale: possibile usare bounds di istanti calcolati una volta per window. Per date civili D, E e zona Z, cercare equivalenza tra `D <= local_date(t,Z) < E` e `lo(Z,D) <= t < hi(Z,E)`, mantenendo esattamente trattamento di gap/fold e calendario. Non trasformare i predicati floating local, quota, cyclic o date_span nello stesso tipo di istante: semantiche diverse. Sargability significa che il predicato può diventare una condizione di accesso indice, non che il planner lo userà sempre. Per intervallo `[s,e)` vs `[lo,hi)`, predicati `s < hi AND e > lo`; evitare `BETWEEN` inclusivo su fine e `DATE()` indiscriminata. Per timestamp named-zone già risolti usare confronto assoluto solo quando previsto.

EXP-03b in `postgres_model_experiment.py`: 8 combinazioni data/zona (Rome, New York, Lord Howe, Kathmandu, UTC), seed 20261215; 10.000 campioni casuali e sei punti di confine per caso, 80.048 confronti; zero differenze nell'insieme selezionato. Giorni da 23, 25, 23.5, 24.5, 24 ore. È un modello Python zoneinfo, non test del database né prova universale. Transizioni a mezzanotte, giornate saltate, regressi della data locale, dati storici e versioni tzdata possono rendere insufficiente un semplice singolo intervallo UTC ottenuto da conversione della mezzanotte; PostgreSQL e Python possono scegliere offset diversi nei gap/fold. Richiedere test esaustivi sugli edge case ammessi da DANTE, incluso Pacific/Apia, America/Havana, cambi storici, DST fold/gap e zone policy. Se necessario mantenere recheck originale dopo prefilter conservativo oppure più intervalli. Il codice `local_day_utc_bounds` di DANTE e il database devono condividere l'interpretazione semantica verificata. Non aggiungere un expression index dinamico per ogni zona utente.

**Controesempio storico effettivamente riprodotto (EXP-03b, estensione):** `America/St_Johns`, 29 e 30 ottobre 1988, 4.320 campioni a distanza di un minuto per giorno. In entrambi i casi 119 divergenze: `1988-10-30T01:31:00+00:00` corrisponde a `1988-10-29T22:01:00-03:30`. La data locale ritorna al giorno precedente. Per il 30 ottobre l'intervallo ingenuo include istanti appartenenti al 29; per il 29 li esclude. Si tratta di 238 confronti divergenti, non 238 istanti distinti. Questo falsifica l'equivalenza universale del singolo intervallo UTC nel modello zoneinfo. Il filtro indicizzabile può essere candidato soltanto con un dominio temporale esplicitamente ammesso e dimostrato, o prefilter conservativo/multi-range più verifica esatta originale. Non si può usare come sostituzione diretta. Non è stato accertato se DANTE ammetta queste date storiche, né se la tzdata PG produca la stessa sequenza. I test positivi ordinari e il controesempio sono entrambi conservati.

### 8.6 Indici: scegliere in base a predicato e forma

B-tree per uguaglianza, range e sort (ordine colonne importante); skip scan PG18 consente alcuni casi senza uguaglianza sulle colonne iniziali, quando il planner ritiene conveniente ripetere ricerca per pochi valori di prefisso. Non sostituisce indici selettivi pensati per actor + intervallo. `INCLUDE` aggiunge payload non chiave (non migliora ricerca su quella colonna, può servire index-only). Partial index per subset corrente non ritirato se il predicato della query implica quello dell'indice; prepared statement con parametro generico può impedire il match. GiST/SP-GiST con range per overlap, containment, adjacency; `btree_gist` consente anche vincoli exclusion con identità scalar dove appropriato. Non rendere globalmente vietata la sovrapposizione fra Activity/Event: UI la ammette; le regole specifiche di sessione sono diverse. Per cinque payload separati, verificare costo di indice su tutto lo storico vs indice su una proiezione current-only. Esempio puramente illustrativo: relazione derivata per owner, current state, temporal_form e `tstzrange` per sole forme assolute. Range GiST + B-tree owner (bitmap o multicolonna con estensione se autorizzata) da confrontare con B-tree e filtro. Non introdurre btree_gist senza check estensioni, ACL/recovery, migrazione e misure. BRIN conserva riassunti per blocchi: molto piccolo su storico append-only correlato fisicamente alla chiave, lossy e scarso per dati disordinati; `pages_per_range` trade-off precisione/size. GIN ottimo per membership/full text/JSONB specifici, non un indice universale per sort/overlap; write cost, pending list e memory. SP-GiST utile quando partizionamento dello spazio dati supportato. Hash per uguaglianza, caso limitato rispetto a B-tree, non ordine/range. Expression index richiede espressioni immutabili ammesse; non fissare un fuso implicito o convertire colonne timezone-sensitive senza prova.

Valutare cardinalità e costo per read e write, size, WAL, vacuum, heap fetch, distribuzione p95/99 sotto concorrenza. Prima dimostrare query dominante, poi CREATE INDEX in disposable, ANALYZE coerente, confronto prima/dopo su cold/warm e write/mixed. `CREATE INDEX CONCURRENTLY` ha proprie condizioni (più passaggi, non in transaction block, possibili invalid index da recuperare), non è migration default senza revisione. Non suggerire `enable_seqscan=off` come fix: utile solo per diagnosi comparativa. Temporal constraints PG18 `WITHOUT OVERLAPS` e FK `PERIOD` sono interessanti ma non sostituiscono automaticamente invarianti di domain; verificarne forma/nullable/range/deferrability e copertura reale. [PG-S01,07–09,14–15].

### 8.7 Checkpoint, idempotenza e crescita delle ricevute (EXP-03a)

CODE `occurrence.py:1079–1219`: apre/riprende operazione; su non-replay legge history e allowance, calcola candidati, esegue funzione materialize per candidato, legge result. `routine_occurrence_materialization.py:1017–1108`: per-source lock durante checkpoint e policy, alcune transazioni indipendenti. La PK di checkpoint identifica operation id, non copertura corrente. Migrazione originale `_55:512–542,854–926` mostra due fatti: ogni operazione nuova registra una receipt; materialize cerca occorrenza esistente, se non la trova la crea e in ogni caso inserisce un link `occurrence_checkpoint_result` per operation/occurrence (`ON CONFLICT DO NOTHING`). Anche l'esistente può quindi costare scrittura tecnica nuova se operation id è nuovo. Frontend `timeline-runtime-boundary.tsx:286–409` genera nuovi operation ID per tentativo (priority/full), riusa ID nel contesto di attempt; l'idempotenza protegge il replay della stessa operazione, non rende automaticamente gratis un refresh distinto. Le migrazioni successive e la definizione reale possono cambiare comportamento, quindi verificare con catalogo, SQL counters e test. Non presumere che ogni riapertura corrisponda sempre a due checkpoint o che tutte le serie restituiscano tutti i candidati.

EXP-03a: modello deterministico, una candidata giornaliera per sorgente, stessa finestra (5 prioritaria inclusa in 43 completa), entrambe elaborate a ogni apertura, nessuna skip, nuovi ID, ogni candidata registra link. Calcola cardinalità, NON dimensioni su disco, latenza o contatori DANTE.

| Sorgenti | Aperture | Ricevute operazione | Link risultato | Occorrenze uniche |
|---:|---:|---:|---:|---:|
| 1 | 1 | 2 | 48 | 43 |
| 1 | 100 | 200 | 4.800 | 43 |
| 10 | 100 | 2.000 | 48.000 | 430 |
| 100 | 100 | 20.000 | 480.000 | 4.300 |

Formula per S sorgenti, R aperture e lunghezze P,F con P sottoinsieme F: operations = 2SR; result links = SR(P+F); distinct = SF. Esempio 10 serie/100 aperture: 111,63 link per occurrence unica. Non sono 48.000 occorrenze generate. Il tetto di 730 coordinate autorizzate per serie non è un limite matematico a queste ricevute di operazione. Questo è un nuovo filone da misurare: frequenza di checkpoint senza nuove occorrenze, write amplification, WAL per refresh, relation/index size, retention tecnica e recovery nel tempo. Non cancellare receipt vecchie: possono essere parte di idempotenza, replay e protezione dopo risposte perse; definire contract di retry/retention, prove e migrazione forward-only prima di compaction. L'idempotenza non equivale alla retention illimitata né alla possibilità di ridurla senza requisiti. Se una receipt è necessaria, ottimizzare l'inserimento, non eliminarla.

Coverage per revisione: non usare MIN/MAX date delle occorrenze come prova di completezza (gap, skip, nessun candidato, policy incompleta, modifiche). Metadati distinti: sorgente, base di regola/stati successivi, allowance epoch e revision, timezone e regole rilevanti, finestra, esito materiale e completamento policy. Copertura dei candidati non dimostra copertura di Schedule, Activity figlie e Obiettivi. Contratto deve impedire resurrezione e conservare eccezioni/extra/skip, limiti 730, DST, retry, scope e history. Possibile `datemultirange` per intervalli disgiunti, senza confondere date civili e UTC. Invalidation su revision/suffix, coverage gap differencing, atomico con stato o replay verificato; no-op check deve essere coerente con lock e commit. Un indice sulla receipt non fornisce tali garanzie da solo.

Batch/set-based: prima raggruppare lookups e policy per source/state (già parzialmente fatto). `VALUES`, `unnest` con cardinalità/ordinalità verificate, `INSERT ... SELECT`, `RETURNING`, eventualmente MERGE quando semantica appropriata. Evitare più input per stesso target non gestiti, race idempotency, collisioni quota coordinate e righe duplicate. Si può mantenere una funzione batch governata SECURITY DEFINER che valida intero input e ritorna mapping per coordinate, con un confine transazionale chiaramente definito. Avvolgere loop in PL/pgSQL toglie round trip ma non necessariamente riduce lavoro per riga; pipeline idem. Set-based può ridurre planning, lookup e CPU ma aumentare durata lock, memoria, WAL burst. Misurare cardinalità, tempo per source, statement count, inserted/reused/skipped, receipt row count, lock hold e failure injection. Non parallelizzare tutte le sorgenti o cambiare il confine atomico per velocità (vedi PY-01–04).

### 8.8 Lock, isolamento e gestione degli errori

READ COMMITTED snapshot per statement; REPEATABLE READ snapshot di transazione e possibili serialization failures; SERIALIZABLE via SSI protegge contro anomalie ma può abortire transazioni. `40001` richiede retry dell'intera unità con logica di lettura/decisione ricalcolata; `40P01` deadlock valutabile per retry bounded, ma analizzare ordine lock. `23505` non significa sempre serialization retry: può essere idempotency conflict, vincolo di dominio o duplicazione; non ripetere indistintamente. `55P03` lock not available e `57014` cancellazione/statement timeout: distinguere da conflitto revisionale e perdita risposta dopo commit. Non retry di mutation non idempotente; stesso operation ID/intent quando commit ambiguo, nuova decisione con revisione se conflitto reale. `statement_timeout` per statement, `lock_timeout` per lock, pool timeout e deadline end-to-end diversi. Endpoint Activity core già imposta SERIALIZABLE e timeout, `session-panel` statement_timeout 8s. Non ridurre questi valori solo per rendere un test veloce. `idle_in_transaction_session_timeout` può proteggere da transazioni abbandonate ma non sostituisce cleanup; impostazioni per ruolo/workload da qualificare.

Advisory lock transaction-level lega vita alla transazione (contratto DANTE); session-level lock ha altre conseguenze sotto pooling. Controllare ordine di acquisizione, wait_event e `pg_blocking_pids` in diagnosi, hold time e pool checkout; advisory non rende atomiche transazioni indipendenti. Non rimuovere lock hard-delete/materialization per aumentare throughput. Timeout cliente non garantisce che backend non abbia committato. Leggere transazioni attive e `pg_locks` su DB diagnostico, senza esportare PII o SQL sensibili. [PG-S16–17].

### 8.9 WAL, I/O, memoria, checkpoint, PG18

WAL rende durabili cambiamenti tramite log prima della scrittura dati. Molti piccoli commit possono pagare sincronizzazioni frequenti, ma group commit e hardware cambiano i costi reali; batch riduce overhead a prezzo di lock/rollback scope. `synchronous_commit=off` può perdere transazioni recentemente confermate dopo crash, inaccettabile come scorciatoia generica su scritture canoniche; `fsync=off` o `full_page_writes=off` non sono ottimizzazioni ammissibili per DANTE. Misurare WAL records/bytes/FPI per operazione, `pg_stat_wal`, checkpoint writes e attese I/O. Non confondere checkpoint PostgreSQL (durabilità/recovery) con checkpoint Occurrence (dominio). Autovacuum, backup e replica competono per I/O. max_wal_size, checkpoint_timeout e storage vanno valutati con RPO/RTO, crescita spazio, burst e restore test, non solo latenza a regime. pgBackRest nell'immagine non dimostra restore eseguito: seguire contratti recovery, non cambiare impostazioni durabilità in fase ricerca.

PG18 AIO aggiunge opzioni io_method worker/io_uring/sync per alcune scan/vacuum; io_uring dipende da build e supporto kernel/container. Verificare `SHOW io_method`, availability, `pg_stat_io`, benchmark cold/warm con stesso storage e sistema, non assumere WSL2/Docker equivalente a Linux bare metal o NVMe produzione. AIO non accelera indiscriminatamente lookup indicizzato o lock. `effective_cache_size` è stima del planner, non memoria riservata; `shared_buffers` e OS page cache cooperano. `work_mem` è budget per operazione sort/hash (anche per worker, più operazioni per query), hash può moltiplicarlo con `hash_mem_multiplier`; non moltiplicare globalmente per velocizzare un sort. Misurare temp blocks e spill, memory peak e parallel concurrency. `SET LOCAL work_mem` in esperimento può aiutare a delimitare causalità, ma in produzione configurazione per workload richiede capacity model. Parallel query può beneficiare scansioni/aggregate grandi ma ha startup/synchronization cost e worker availability; routine RESTRICTED/UNSAFE limitano parallelism. JIT può migliorare CPU query lunghe ma overhead di compilazione può dominare brevi API; misurare JIT generation/inlining/optimization/emission in EXPLAIN, test `SET LOCAL jit=off` solo diagnostico, non disabilitare senza dati. Aggiungere worker ASGI moltiplica pool per processo: capacità DB va dimensionata globalmente. [PG-S01,18–20].

### 8.10 Read model persistente, incremental view maintenance e partizionamento

Quattro gradi di ottimizzazione: (1) query batch e projection minima on-read; (2) cache RAM/HTTP con versione, sicurezza e freshness; (3) tabella di proiezione derivata mantenuta nella transazione canonica o asincrona con checkpoint di convergenza; (4) replica/indice esterno tramite CDC solo se scala lo giustifica. Materialized view PostgreSQL memorizza risultato, `REFRESH` ricalcola; `CONCURRENTLY` richiede indice UNIQUE idoneo e view popolata, non rende refresh incremental nativo né gratis, e freshness dipende da protocollo. Le tabelle projection possono aggiornare solo entità cambiate ma aggiungono write amplification, fan-out e failure/rebuild policy. Synchronous projection: atomic visibility e costo al write; async: minore coupling temporale ma staleness dichiarata, read-after-write e fallback a canonico. Shadow read confronta vecchio/nuovo su stesso snapshot e identità, report differenze, fallback immediato. Mai servire un read model senza owner/revocation scoping. Disegnare chiavi indipendenti da timezone quando possibile mantenendo coordinate native; non appiattire semantiche differenti. View per current state già presente, non duplicarla senza beneficio. [PG-S21].

Partition pruning aiuta quando predicati seguono partition key, non qualsiasi query data. Una tabella versionata con FK/unique globali può essere incompatibile con partizionamento ingenuo (unique constraint su partitioned table deve includere partition key secondo condizioni). Shard per tenant può semplificare accesso ma ostacolare integrità cross-entity; partizioni temporali possono tagliare intervalli lunghi e retention di storia. Troppi segmenti aumentano planning, catalog size, manutenzione, necessità di analyze parent. Valutare solo con crescita osservata, workload e restore/rollback. Read replica separa carico lettura ma lag, session consistency e auth freshness richiedono protocollo; nessuna replica autorevole alternativa a PG. PG19 ed estensioni sperimentali non entrano in scope solo per essere nuove; focus su PG18 fissato. [PG-S22].

### 8.11 Piano diagnostico e criteri di prova

`postgres-diagnostic-readonly.sql` è un draft psql per istanza usa e getta/autorizzata. Raccoglie configurazioni non sensibili selezionate, estensioni, dimensioni e statistiche tabelle/indici, procost/prorows/flags, function stats, wait aggregate, I/O/WAL e top queryid senza query text se pg_stat_statements presente e autorizzato. Non muta dati/config persistente, non resetta statistiche; `BEGIN READ ONLY`, timeout locale, rollback. Non eseguito qui, verifica sintassi/permessi sul DB di test prima di utilizzo; non sostituisce raccoglitore B15.0. Non usare indiscriminatamente su produzione. Contatori cumulativi: acquisire before/after su stesso reset e intervallo, distinguere noise, PG stats flush delay e snapshot; `pg_stat_statements.track=all` in sessione diagnostica può misurare nested SQL, non sommare top-level e nested come costi disgiunti; `track_planning`, `track_functions`, `auto_explain.log_nested_statements` hanno overhead e logging potenzialmente sensibile, solo controllato e senza payload/secret. Queryid non garantito stabile tra major version, confronto sullo stesso schema/server. `pg_stat_statements` mean/min/max/stddev non fornisce p95/p99 per-call; misurare distribuzione con trace/campionamento. `pg_stat_io` aggregato per backend/object/context, non attribuirlo a una query senza prova. Wait sampling non misura perfettamente ogni attesa.

Protocollo per query reali: catturare SQL esatto con bind sintetici e contesto runtime, stesso SHA/schema/role/search_path, locale e timezone; niente esecuzione come owner per ottenere piani non comparabili; catalogo da ruolo di monitor autorizzato. Test `EXPLAIN (ANALYZE, BUFFERS, WAL, SERIALIZE TEXT, SETTINGS, VERBOSE, FORMAT JSON)` per SELECT sicure in disposable, `TIMING OFF` per ridurre overhead quando utile (per-node time/serialization time limitati), piano stimato per confronto. EXPLAIN di funzione VOLATILE può scrivere anche se statement è SELECT; non eseguirlo su dati reali. Rollback non garantisce rollback di sequenze/side-effect esterni, e non misura commit reale. Test di scrittura con commit su fixture ripristinabile e autorizzata; misurare separatamente lock, trigger, commit, receipt, readback. Test differenziali exact rows (anche duplicate e ordine), DTO HTTP, mutation atomicity, revoca/tenant isolation, 730 cap/scope, DST, lock/delete concurrency, fault injection e retry. Casi normal/dense: 0/1/10/100 serie e 43 giorni, vecchi storici ampi, diversi utenti e timezone, molte schedule per Activity, 100 Sessioni, pending Objective. Ripetere first vs warm, server/DB/browser distinguendo. Candidate query-only prima di infrastrutture, e ogni nuovo indice deve avere cost-benefit write/memory/space. No regressioni di correttezza per millisecondi.

### 8.12 Registro DB delle candidate

| ID | Tecnica | Riscontro / ipotesi | Esperimento decisivo |
|---|---|---|---|
| DB-01 | Piani window e late enrichment | CODE | Loops function, rows, buffers, serializzazione; vecchio/nuovo identico |
| DB-02 | Batch materializzazione set-based | CODE/HYP | Statement count/WAL/lock per candidato, retry e atomicità |
| DB-03 | Coverage revision-aware | HYP | Materialization + policy completezza, gap/skip/extra, no resurrection |
| DB-04 | Receipt amplification e lifecycle | DOC/CODE/EXP-03a | Prima/dopo 100 aperture, nuovi vs riusati, table/index size e WAL; retention contract |
| DB-05 | Filtri temporali sargable | DOC/HYP/EXP-03b | Definizioni live, equivalenza PG su DST estremi, plan range access |
| DB-06 | Batch role/policy/organization | CODE | Eliminare singleton array e lookup ripetuti; stessa ACL/semantica |
| DB-07 | Stats/ROWS/COST/prepared plan | DOC/EXT/HYP | Estimated vs actual, custom/generic su utente small/dense |
| DB-08 | Index per forma e current-only read model | DOC/HYP | Range/owner access, costi storage e write, equivalenza |
| DB-09 | HOT, vacuum, fillfactor, TOAST | EXT/HYP | Delta HOT/dead tuples, heap fetch, bytes/IO, long tx |
| DB-10 | Projection consistency due SELECT | CODE/HYP | Concurrency trace tra query, dedup e same snapshot quando richiesto |
| DB-11 | Commit, lock, nested statement tracing | CODE/EXT | Pool wait/lock hold/SQL/commit; retry e fail closed |
| DB-12 | work_mem/JIT/AIO/parallelism | EXT/HYP | p95, temp spill, memory/IO e saturation; runtime config effettiva |
| DB-13 | Paginazione e query strette | CODE | Deep page, search complete, grouping, changes while scrolling |
| DB-14 | Materialized projection / shadow | HYP | Rebuild, freshness, comparison, revocation, fallback, write cost |
| DB-15 | Partitioning/replica/recovery | HYP | Solo con scala misurata e restore/RPO/RTO, integrità e read-after-write |

Ordine di studio consigliato (non attuazione): DB-01/04/06/11 con baseline; DB-02/05/07/13 con test differenziali; DB-03/08/14 soltanto con evidenza di necessità. Il volume di receipt potrebbe essere insignificante se la frequenza effettiva è bassa: criterio di falsificazione esplicito. Non confondere indice su payload storico con filtro autorizzato o projection correctness. Le due prove EXP-03 non sono benchmark del database, né sono sufficienti per concludere che le proposte siano migliori a runtime.

### 8.13 Bibliografia primaria e codice

PG-S01. [PostgreSQL 18 release notes](https://www.postgresql.org/docs/18/release-18.html), [announcement PG18](https://www.postgresql.org/about/news/postgresql-18-released-3142/).
PG-S02. [MVCC](https://www.postgresql.org/docs/18/mvcc.html), [HOT](https://www.postgresql.org/docs/18/storage-hot.html).
PG-S03. [Visibility map](https://www.postgresql.org/docs/18/storage-vm.html), [Index-only scans](https://www.postgresql.org/docs/18/indexes-index-only-scans.html).
PG-S04. [Routine vacuuming](https://www.postgresql.org/docs/18/routine-vacuuming.html), [vacuum config](https://www.postgresql.org/docs/18/runtime-config-vacuum.html), [VACUUM](https://www.postgresql.org/docs/18/sql-vacuum.html).
PG-S05. [TOAST](https://www.postgresql.org/docs/18/storage-toast.html).
PG-S06. [EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html), [Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html).
PG-S07. [Indexes](https://www.postgresql.org/docs/18/indexes.html), [multicolumn indexes](https://www.postgresql.org/docs/18/indexes-multicolumn.html).
PG-S08. [Range types](https://www.postgresql.org/docs/18/rangetypes.html).
PG-S09. [CREATE INDEX](https://www.postgresql.org/docs/18/sql-createindex.html).
PG-S10. [WITH queries](https://www.postgresql.org/docs/18/queries-with.html).
PG-S11. [CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html), [Function optimization information](https://www.postgresql.org/docs/18/xfunc-optimization.html), [parallel safety](https://www.postgresql.org/docs/18/parallel-safety.html).
PG-S12. [Planner statistics](https://www.postgresql.org/docs/18/planner-stats.html), [query planning config](https://www.postgresql.org/docs/18/runtime-config-query.html).
PG-S13. [PREPARE](https://www.postgresql.org/docs/18/sql-prepare.html), [Psycopg prepared statements](https://www.psycopg.org/psycopg3/docs/advanced/prepare.html).
PG-S14. [CREATE TABLE](https://www.postgresql.org/docs/18/sql-createtable.html) (temporal constraints, fillfactor).
PG-S15. [Index scanning](https://www.postgresql.org/docs/18/index-scanning.html).
PG-S16. [Transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html), [serialization failure handling](https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html).
PG-S17. [Explicit locking](https://www.postgresql.org/docs/18/explicit-locking.html).
PG-S18. [Resource consumption](https://www.postgresql.org/docs/18/runtime-config-resource.html).
PG-S19. [WAL configuration](https://www.postgresql.org/docs/18/wal-configuration.html), [runtime WAL](https://www.postgresql.org/docs/18/runtime-config-wal.html), [async commit](https://www.postgresql.org/docs/18/wal-async-commit.html).
PG-S20. [Monitoring statistics](https://www.postgresql.org/docs/18/monitoring-stats.html), [pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html), [auto_explain](https://www.postgresql.org/docs/18/auto-explain.html).
PG-S21. [Materialized views](https://www.postgresql.org/docs/18/rules-materializedviews.html), [REFRESH MATERIALIZED VIEW](https://www.postgresql.org/docs/18/sql-refreshmaterializedview.html).
PG-S22. [Partitioning](https://www.postgresql.org/docs/18/ddl-partitioning.html).
PG-S23. [GitLab development — keyset pagination](https://docs.gitlab.com/development/database/keyset_pagination/) (esempio industriale; non benchmark trasferibile).

Fonti interne base URL immutabile §fonti e bibliografia. Dictionary `tables/`: schedule, scoped_current_material_state, schedule_placement_state, schedule_placement_current_history, schedule_placement_*_state (cinque forme), session_timing_current_history, temporal_objective_evaluation_current_history, activity_intention, event_expectation, temporal_objective, auth_session, account_application_context, occurrence_checkpoint_operation, occurrence_checkpoint_result, occurrence (tutti `.json`). `views/schedule_current_placement.json`; `routines/`: get_self_activity_schedule_roles, get_self_occurrence, list_self_expected_occurrences_in_window, is_self_recurring_occurrence_superseded, list_self_temporal_objectives, list_self_life_area_assignments, begin_self_event_occurrence_checkpoint, materialize_self_event_occurrence_candidate. `apps/backend/migrations/versions/20260922_55_b06_occurrence_checkpoint.py:512–542,624–696,854–926`; `20260923_57_b06_occurrence_timeline_read.py`; `20261003_102_b14_u6_activity_schedule_role.py` (introduzione, non firma attuale). `apps/backend/src/dante/modules/temporal/application.py:547–615,765–880,886–1044`, `resolution_queue_api.py:300–347`, `activity_edit_snapshot_api.py:145–259,477–550`, `occurrence.py:1079–1219`, `routine_occurrence_materialization.py:1017–1108`; `platform/observability/database.py` (counter/operation timings, no SQL/binds; WITH classified OTHER; pool occupancy not checkout wait duration), `infra/local/postgres/Dockerfile`, `apps/web/src/features/temporal/timeline-runtime-boundary.tsx:286–423`. Funzioni originarie da rivalutare al HEAD effettivo tramite migration e catalogo del DB qualificato. Consultazione fonti pubbliche 15/12/2026, documentazione major 18; current non deve essere usato per dedurre funzionalità installate. Nessuna seconda Deep Research.

## 9. Studio 05 — Architetture avanzate, replica, sincronizzazione e offline

**Stato:** primo approfondimento, 15 dicembre 2026. **Snapshot interno:** `0f2a156be88bf693781c655983fa530995ac6a52`. **Evidenza:** CODE/DOC/EXT/HYP/EXP-04. Non è un'architettura approvata. Non sono stati aggiunti servizi, dipendenze, protocolli o API al repository. La roadmap rinvia esplicitamente offline avanzato, multi-device e provider; B15 rimane una qualificazione dell'attuale verticale. Alcune ottimizzazioni di cache e invalidazione sono applicabili indipendentemente da quei workstream.

### 9.1 Terminologia e confini: cinque modelli, non un'unica scelta

| Livello | Fonte canonica | Lettura | Scrittura | Costo e limite |
|---|---|---|---|---|
| L1 server-first + RAM | PostgreSQL | Cache per sessione e query, poi HTTP | Comando server, feedback pendente opzionale | Poca infrastruttura; reload perde RAM |
| L2 cache persistente | PostgreSQL | RAM → IndexedDB/SQLite → server | Comandi HTTP esistenti | Invalidation, quota, schema, sicurezza locale |
| L3 replica incrementale | PostgreSQL | Proiezioni sincronizzate con cursore | Comandi governati; ack e riconciliazione | Stream corretto, snapshot, tombstone, accesso, recovery |
| L4 offline-capable | PostgreSQL per effetti accettati | Snapshot completo per scope esplicitamente disponibile | Intenti durevoli locali, conferma al ritorno online | Outbox, dipendenze, conflitti, revoca, esiti ambigui |
| L5 local-first in senso forte | Copie primarie distribuite, server eventuale | Locale autonoma | Operazioni replica-aware, merge | Modello di autorità differente, non compatibile automaticamente con DANTE |

Il paper originario local-first [S01] pone al centro proprietà e indipendenza della copia locale; non basta una cache per usare quel termine senza qualificazioni. DANTE può restare server-authoritative con interazioni local-first-like. Non trattare L1–L5 come gradini obbligatori: una feature può richiedere L2, un'altra L4, altre restare online-only. Il valore per l'utente e le invarianti devono precedere la scelta tecnologica. Cache, replica e outbox sono tre responsabilità distinte: una cache sostituibile si può scartare; un intento non ancora confermato non deve essere eliminato silenziosamente insieme a essa. Una replica non è un backup; un backup non è un protocollo di replica; un cursore non è un idempotency key.

### 9.2 Riscontri interni e vincoli già esistenti

CODE: `apps/web/src/main.tsx` crea QueryClient; `features/temporal/timeline-runtime-boundary.tsx` conserva la finestra nella vita del runtime, possiede AbortController e operation ID per checkpoint, e notifica invalidazioni dopo mutazioni accettate. `timeline-invalidation.ts` commenta esplicitamente che l'invalidazione è frontend read-model, non Domain Event, receipt o storia Schedule. Non confondere tale bus in memoria con un log durevole. Nel percorso esaminato la riapertura di una finestra può richiedere checkpoint e riletture. Non è stato effettuato un grep esaustivo di tutto il monorepo per escludere qualsiasi uso di IndexedDB, Service Worker o WebSocket.

CODE: `apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py` (98, 228–236, 267–400, 477–550) mostra operation ID, fingerprint, expected revision, transazione SERIALIZABLE e `Cache-Control: no-store`; `session_recording_deletion.py` richiede expected fingerprint e applica cancellazioni tramite routine in sessione. Le API esistenti possiedono già molti elementi utili a un protocollo di replay. Non si presume che ogni endpoint abbia la stessa semantica o durata delle ricevute. Rileggere per comando e test prima di qualsiasi offline write.

DOC: `docs/architecture/governed-operation-effect-contract.md` GOP-06 (versione attesa), GOP-11 (idempotenza limitata), GOP-12 (causazione), GOP-14/15 (scadenza/cancellazione), §§310–432 (assi di esito separati). L'accettazione dell'intento non implica l'effetto canonico. `docs/architecture/durable-execution-benchmark.md` DEX-01–10 e §§179–221: DB+worker/outbox baseline per lavori delimitati, workflow engine riservato a processi durevoli che ne hanno bisogno. Non creare un secondo sistema di esecuzione che sostituisca questa governance. CODE: `auth/email_outbox.py` delega a `dante.platform.email.outbox.DurableEmailOutbox`, con idempotency key, lease e retry; è una capacità già esistente per email, NON un outbox universale delle mutazioni Temporal. DOC: `access-auth-security-contract.md` vieta token in localStorage/sessionStorage; cookie protetto e ammissione/revoca rimangono autorità server. `web-fetch.ts` usa credenziali same-origin. Non persistiamo risposte private no-store mediante un Service Worker che aggira il contratto. Una cache applicativa persistente va introdotta esplicitamente con un nuovo contratto di minimizzazione, accesso, expiry e purge.

### 9.3 Casi industriali: principi trasferibili e limiti della comparazione

**GitHub Issues (14/05/2026, S02).** Cache calda sincrona davanti a IndexedDB, fetch speculativi basati sull'intento, revalidazione all'apertura. La strategia preheating prepara dati utilizzabili senza trasformare ogni passaggio del mouse in obbligo di refresh. La rete è riservata prioritariamente alle azioni reali. DANTE: dettaglio Inspector e editor leggero, giorni adiacenti, liste; niente prefetch di checkpoint mutating, niente dati completi dell'editor se serve solo un titolo. Misurare precisione del prefetch, costo inutile, hit rate per scenario e latenza di coda delle richieste esplicite. Caso aziendale non benchmark trasferibile.

**Notion (S03, S04).** Evoluzione dalla cache SQLite a una rappresentazione offline con insieme esplicito di risorse necessarie. L'uso di WASM/OPFS in browser e la disponibilità offline di un'app non sono sinonimi. Per DANTE serve un manifest di copertura: rappresentazione Timeline, titoli, Aree, timezone, proiezioni operative e policy non tutte intercambiabili. Dati mancanti non devono apparire come giorno vuoto, Obiettivo non esistente o Sessione non svolta. Distinguere unavailable, partial, complete-at-version, stale. Una vista di 43 giorni non implica che tutti i dettagli siano presenti.

**Linear (18/08/2026, S05).** Seleziona modifiche tramite indice derivato dei metadati; recupera solo successivamente i payload necessari e verifica la porzione recente sul sistema autorevole. Il team ha verificato il nuovo read path in parallelo con il precedente. DANTE: stesso metodo di shadow comparison per read model o delta; non importare turbopuffer o 20 TB di architettura per un workload non misurato. Se l'indice ha watermark W e il server accetta una richiesta fino a H, si deve garantire copertura dell'intervallo fino a W e leggere la parte (W,H] dalla fonte autorevole, deduplicando e ordinando. W non è il massimo ID semplicemente visto dall'indice; deve rappresentare un prefisso coperto, inclusi filtri e transazioni. Richieste senza tale garanzia devono ripiegare sul path autorevole. Valutare mismatch e lag, non solo latenza.

**Google Calendar e Microsoft Graph (S06–07).** Token opachi, paginazione del ciclo di sincronizzazione e reset quando il token non è valido: lezioni per future integrazioni provider. Il provider ha un cursore diverso dal cursore interno DANTE, e le regole del provider determinano quali parametri si possono modificare. Non usare il token Google come revision della Schedule. Mapping external_id/provider/account/calendar → identità DANTE, mapping revision/etag, tracciamento origine, policy di conflitti e riconciliazione in caso di modifiche remote; loop prevention senza perdere aggiornamenti dell'utente. DANTE non deve scambiare eventi di sincronizzazione tecnici con Activity o Outcome.

### 9.4 Architettura della cache locale: data model, storage e costo

Proposta (HYP): UI → store normalizzato in memoria → repository locale autorizzato opzionale → data source HTTP. Lo store non è autorità: registra provenienza, versione, stato di freschezza e copertura. Gli editor possono osservare una snapshot provvisoria, ma la modifica deve essere preparata sullo stato ammesso e ri-validata. Una projection key deve comprendere almeno contesto Account/Self Person, generazione della sessione o autorizzazione, versione dello schema/contratto, tipo di read model, scope/date range/timezone/filtri pertinenti. Evitare key concatenate ambigue, includere chiavi di dipendenza e metadati per invalidazione. Mai usare nome o email come chiave di isolamento al posto dell'identità canonica. Non persistere token. Cache RAM può essere più piccola del dataset persistente; una finestra può riferire identità normalizzate senza clonare tutti i record. Non alterare una snapshot condivisa in place se i consumer richiedono structural sharing.

| Storage | Proprietà | Migliore uso | Limiti |
|---|---|---|---|
| Map/store RAM | accesso sincrono, reference sharing | stato caldissimo, selectors | perdita reload, heap e GC |
| IndexedDB | object store, indici, transazioni async | snapshot autorizzate e outbox separata | scheduling, clone, migrazioni multi-tab, quota |
| SQLite WASM + OPFS | schema relazionale, query e transazioni | query locali complesse e dataset più ampi | VFS, worker, locking, bootstrap, browser/device |
| SQLite nativo mobile | motore DB in app | storage mobile quando il requisito esiste | lifecycle app, migrazione, encryption/key management |
| Cache API | Request/Response | asset pubblici versionati | no cache generica di API private |
| localStorage | stringhe sincrone | preferenze non sensibili di piccola dimensione | blocca main thread, non è un DB multi-record |

S08–10 documentano quote, IndexedDB, VFS SQLite. Le quote sono browser/origin-specific, `persist()` non è backup né garanzia contro cancellazione dell'utente. OPFS non significa cifratura e non garantisce lock multi-tab identici a SQLite nativo. Verificare VFS scelta, cross-origin isolation se necessaria, Safari/Firefox/Chromium, private mode, eviction, startup e errore `QuotaExceededError`. Non memorizzare un DB vuoto come risultato valido di una migrazione fallita. Policy per invalidazione versione, copy/swap atomico e fallback online. Se cache pura, ricostruire; per outbox non ricostruibile, export/ripresa e avviso esplicito prima di perdere intenti. Una transazione locale non implica garanzia di persistenza a ogni guasto fisico; qualificare durability e filesystem.

### 9.5 Admission, eviction e micro-ottimizzazioni della cache

La freschezza (validità semantica), la permanenza in cache (retention) e l'admission (vale la pena immagazzinare?) sono indipendenti. LRU favorisce il recente; scansione sequenziale di molti giorni può espellere oggi e i giorni abituali (scan pollution). LFU favorisce il frequente ma senza decay conserva oggetti di un vecchio regime. W-TinyLFU usa una finestra recente e frequenze approssimate per decidere l'ammissione rispetto al victim; S11 documenta Caffeine come implementazione industriale, non libreria proposta per TypeScript. ARC, 2Q, S3-FIFO e segmentazione hot/cold sono ulteriori famiglie da confrontare su trace reali, non un ranking universale. Weight by bytes e costo di ricostruzione anziché numero di chiavi; pin limitato per editor attivo o lavoro pendente; TTL e stale-while-revalidate per viste ammesse, non per autorizzazioni. Negative cache solo per assenze provate con breve scadenza, mai per 401/403/timeout indistinguibili. Single-flight e jitter evitano stampede. Budget di preheating con quantità concorrente, bytes e tempo, cancellazione e backoff. Priority queue locale e coalescing quando utente entra in una vista già in prefetch. Non confondere garbage collection JS con eviction del dato persistente.

Esperimento futuro: riprodurre le stesse navigazioni reali con LRU a bytes, segmented hot/cold e admission frequency; confrontare hit rate RAM/persistente, miss latency, bytes/second, CPU e memoria, stale age e precisione del prefetch. Per prima cosa valutare quanto riutilizzo già produce L1 senza storage persistente. Obiettivo: diminuire costo totale e latenza utente, non massimizzare hit rate a qualsiasi prezzo.

### 9.6 Protocollo incrementale: snapshot, cursore, watermark e cancellazioni

Proposta astratta, non contratto API DANTE. Il bootstrap deve consegnare uno snapshot consistente con un confine H; qualsiasi modifica accettata dopo quel confine deve essere recuperabile. Opzioni: snapshot PostgreSQL esportato e stream coordinato, oppure log applicativo con transazione che rende compatibili fotografia e watermark; evitare `SELECT snapshot` e in altra transazione `SELECT max(id)` senza prova. Per pagine, il server conserva fence/upper bound o token coerente e il client non avanza alla fine prima che l'intero ciclo sia applicato. Un token opaco deve legare scope/owner, schema, permission epoch, protocol version, log epoch, filter hash e posizione, non essere un autorizzatore autonomo. Server rivalida accesso a ogni richiesta.

Modello di pagina: `(scope, epoch, from_cursor, to_cursor, changes[], next_page?, complete)`. Change envelope: `(entity_type, identity, generation/revision, op, canonical_projection, dependency_ids, group/transaction_id)`. Per log filtrati, ID globali possono saltare: è il server a certificare il prefisso scansionato. Non richiedere ID numericamente contigui per log globali; EXP-04 lo richiede soltanto nel suo stream sintetico a scope fisso. Un delta senza righe può comunque avanzare il watermark se certificato. Cursore/payload vanno applicati in una transazione locale; se la UI necessita di una vista atomicamente consistente fra pagine, usare staging e publish dopo il gruppo completo. Deduplicare replay, rifiutare regressioni e batch di epoch vecchia; epoch bump/reset se retention non copre il cursore. Limiti di righe/bytes e gruppi grandi; se una transazione tocca più pagine, non mostrarne un frammento come stato finale.

Distinguere delete canonica, archive, retire, uscita da filtro (es. spostamento fuori finestra), revoca dell'accesso. Tutti possono richiedere rimozione della proiezione, ma non hanno lo stesso significato dominio. Un elemento che entra nella finestra o nell'accesso deve essere aggiunto anche se il suo payload originario non è appena cambiato. Una tombstone identifica entità e revisione/generazione; deve impedire che una vecchia GET tardiva faccia risorgere il record. Retention bounded: device offline oltre durata ammessa ottiene snapshot reset; non potare prima di possedere una strategia per riconciliare intenti pendenti. Dopo restore del server da backup o failover incompatibile, cambiare epoch e verificare ricevute/stream per evitare conflitti con cursori futuri ormai inesistenti. Non fare GC delle receipt perché "il client non ha più bisogno del delta": cicli indipendenti.

### 9.7 Commit order, outbox, CDC e push: alternative e garanzie

**Controesempio (EXP-04a).** A alloca 100, B alloca 101, B committa prima. Un client legge B e avanza a 101; quando A committa, `WHERE id > 101` perde A. Sequence, UUIDv7, timestamp di inizio/statement e clock di dispositivo non dimostrano ordine di visibilità dei commit. Un outbox scritto atomicamente con il comando evita la perdita del segnale tra due commit separati, ma non rende automaticamente sicuro un cursor `max(sequence)`. Non risolvere con un ritardo arbitrario; una transazione può superarlo. Alternative: (a) progressione serializzata per stream assegnata sotto lock mantenuto fino al commit (misurare contesa e deadlock); (b) relay idempotente che assegna posizioni di pubblicazione durevoli solo a effetti committed e conserva ordine/causalità per aggregate; (c) logical decoding commit-aware, progettando snapshot, slot e restart; (d) versioned change-set per risorsa senza promettere log globale, con resync autorevole. Relay e slot richiedono dedup in caso di restart; la delivery exactly-once non si ottiene dal nome del broker. Acknowledgement della posizione upstream dopo salvataggio durevole downstream; no gap tra snapshot e stream.

PostgreSQL logical decoding [S12–13]: flusso WAL trasformato in modifiche, replica slot e snapshot esportabile. Slot in ritardo può trattenere WAL/catalog state; monitorare restart_lsn, confirmed_flush_lsn, byte lag, stato slot e disk pressure, limiti retention, policy di failover e rebuild; applicare solo gruppi committed; configurazione/privilegi di replica dedicati. DDL/schema evolution, replica identity e cancellazioni richiedono verifica; CDC raw su 249 tabelle non è automaticamente un event log semantico. Non inviare direttamente ai browser WAL, email/credential tables o history grezza. Proiezione autorizzata, minimizzazione, revoche e policy mapping rimangono responsabilità di DANTE. Un log applicativo può descrivere la conseguenza finale piuttosto che migliaia di mutazioni interne di uno stesso comando. Un client non deve inferire un'Activity esistente dal semplice inserimento della riga identity se la transazione non ha ancora prodotto uno stato utilizzabile.

LISTEN/NOTIFY [S14]: segnale post-commit utile a svegliare un worker o invalidare cache; non registro replayable; listener disconnesso perde eventi. Usare durable outbox/log come verità e notify come hint. Poll adattivo su focus/visibility è baseline semplice; SSE è server→client, supporta id e reconnect [S15], ma Last-Event-ID ricevuto in memoria non garantisce persistenza locale del cursore. WebSocket è bidirezionale, utile se traffico simmetrico e frequente; richiede heartbeat, backpressure, reconnect, auth e resume. Non trasmettere per ogni secondo del timer: client calcola valore proiettato da start/pause/stop canonici; server comunica mutamenti materiali. Push per mobile opportunistico, consegna non garantita; on-resume reconciliation. Per DB listener e gateway usare connessione dedicata per servizio/processo con fanout autorizzato, non connessione PostgreSQL per tab. Misurare connessioni, memoria, durata lag, retry e pressione degli utenti online.

### 9.8 Offline write, outbox e conflitti semantici

Non memorizzare semplicemente request JSON e ripeterla alla cieca. Ogni intento porta operation ID stabile, actor binding, base revision, schema version, payload immutabile/fingerprint, dependency/ordering keys, deadline e classificazione rischio. Stati distinti: draft, pending, sending, unknown (commit possibile), accepted, conflict/rejected, superseded. `sending` dopo restart non significa fallito. Se risposta persa, retry stesso operation ID e stesso intento oppure interrogazione receipt; mai nuova ID per la stessa mutazione solo perché è scaduto HTTP. Cambiare payload richiede una nuova operazione esplicita, non riuso chiave. Non riemettere automaticamente intento di un account dopo cambio utente. Gestire concorrenza per aggregate (Activity e figlie, o sorgente ricorrente), con bounded parallelism fra aggregati indipendenti. Coalescing di modifiche ancora locali se sicuro; non fondere/rimuovere comando già inviato con esito ignoto. Outbox locale separata dai record cache evictable, acknowledgement e applicazione snapshot canonica nello stesso commit locale dove possibile. Server può restituire receipt + change-set + revisione; overlay rimane finché la replica/base incorpora l'effetto, evitando flash e doppia applicazione.

| Oggetto | Possibile politica, non approvata |
|---|---|
| Titolo/descrizione | CAS o merge esplicito di campi indipendenti; conservare intento rifiutato |
| Rich text futuro | CRDT/OT per il testo, non per il resto dell'aggregate |
| Tag set | Valutare add/remove semantics e policy concorrenti; no assunzione add-wins |
| Schedule e intervalli | Comando atomico con expected revision; niente merge cieco degli endpoint |
| Sessione principale/figlie | Conferma server per operazioni operative; eventuale registrazione offline progettata separatamente |
| Obiettivi e osservazioni | Distinguere draft/confirm/derived; nessun LWW che cancelli un risultato accettato |
| Ricorrenze/renew/skip/delete | Fonte canonica, protezione istanze, causalità, revalidare scope; mai generare 731ª automaticamente |
| Bozze | Distinguere bozza server conteggiata dal limite da draft dispositivo non ancora salvato |
| AI e solver | Proposta su snapshot dichiarato, nuova validazione prima dell'effetto |

Merge causale, vector clock/dotted version vector, Lamport clock, HLC: utili per ordine parziale e relazione happens-before, non sostituti della revisione canonica o timestamp civile dell'evento. HLC dipende da clock e policy di merge; non assumere un totale ordinamento come prova di validità. CRDT convergono rispetto a un datatype e regole prescelte [S16]; non garantiscono invarianti trasversali. Controesempio EXP-04c: intervallo 09–12, A modifica start→11, B end→10. Entrambi validi sulla base; merge campo per campo produce 11–10. La soluzione è validazione aggregate, conflitto esplicito o datatype che impedisca semanticamente quello stato. Analogo per parent/child Session, cap 730 o 100 bozze, budget e autorizzazioni. Offline completo e revoca immediata remota sono in tensione: un dispositivo isolato non riceve revoca; definire scadenza locale, rischio e UX, non promettere garanzia impossibile. App server-authoritative può scegliere no offline editing per comandi ad alta materialità.

### 9.9 Multi-tab, lifecycle, security e anti-entropy

Web Locks [S17] coordinano contesti browser, BroadcastChannel [S18] diffonde messaggi fra contesti compatibili; nessuno è consenso distribuito fra dispositivi né prova di consegna durevole. Leader per account/epoch può detenere lock o lease; follower leggono storage e ricevono hint, verificando posizione durabile. Se lease usata, fencing monotono verificato dal writer/repository per impedire vecchio leader sospeso di scrivere dopo nuova elezione; nuova elezione non autorizza replay senza idempotenza server. Non assumere timer affidabili in tab background. Handle reload/multiple tab, bfcache, visibility, abort, offline↔online, clock skew, battery suspend, browser upgrade e token revoked. Service Worker deve distinguere versioni app e schema, evitare cache poisoning e servire solo asset ammessi, pulire scope. Worker non deve accedere a session secret; cookie HttpOnly rimane server-managed. Per mobile niente promessa di background sync continuo, qualificare lifecycle OS.

Security (S19): XSS può leggere dati accessibili allo script. Cifratura at-rest con chiave disponibile alla stessa pagina non protegge da script malevolo in sessione sbloccata. Key management, dispositivo condiviso, native secure storage, purge, rischio di copie OS/backup, retention e minimizzazione vanno definiti. Isolamento cache per identità e generazione; gating UI finché identity corrente non risolta; cambio account: abort I/O, increment epoch, chiudi worker/stream, revoca accesso locale, scarta risposte tardive e purge nei limiti del supporto. Cancellazione remota non cancella istantaneamente ogni copia offline. Non inviare dati sensibili o cursori contenenti PII nei log/telemetry. Migrare caches tramite validate→swap, non reinterpretare payload vecchio. Snapshot scaduto può essere visibile solo secondo una politica esplicita, nessun edit autorizzato da cache. Anti-entropy: refresh periodico/su resume, checksum per partizioni autorizzate, count e hash canonici (stabile ordinamento/serializzazione), mismatch → reconcile/reset; hash non è auth. Se split stream, coerenza fra scope e policy epoch. Garbage collection tombstone e log legata al checkpoint minimo supportato o obbligo reset, non al device più vecchio per sempre.

### 9.10 Ecosistema e alternative da tenere a confronto

| Soluzione | Modello documentato | Fit da investigare per DANTE | Gate |
|---|---|---|---|
| TanStack Query + IndexedDB custom | cache server-state con persistenza esplicita | L1/L2; reuse dello stack | scope, schema, expiry, no-store, mantenere pending separati |
| TanStack DB | collection/live query e optimistic overlay; integrazione Query/engine [S20] | L1/L2 o L3; confronto con selector e data source | API/compatibilità e maturità (ecosistema in evoluzione), replay custom, costo live queries |
| Electric Sync | read-path da PostgreSQL a subset/shape HTTP, write via API [S21] | L3 su proiezioni governate; non sostituire i comandi FastAPI | auth proxy, publication, multi-table atomicità, shape membership, retention |
| Zero | query-driven replica e mutator server/client [S22] | L3/L4 se motivato; adapter ai comandi e query autorizzate | costo servizio extra, semantiche di replay, compatibilità Python/SQL e schema |
| SQLite WASM/nativo + protocollo proprio | storage, non sync engine | L2/L4; grande controllo e lavoro operativo | quota, locking, durability, snapshot/delta/auth/cursor implementati e qualificati |
| Automerge / Yjs (Yjs da approfondire) | merge distribuito di strutture documentali | possibile rich text/collaborazione futura, non calendario canonico | tipi, history/compaction, autorizzazioni, invarianti e recovery |
| PowerSync/RxDB/Replicache/PGlite | candidati per futura comparazione | da verificare su requisiti e versione | non conclusione comparativa: fonti specifiche non esaminate a sufficienza in questa tranche |

Un sync engine non garantisce dominio, autorizzazioni o replay sicuro dei 280 contratti SQL. Non adottare una tecnologia solo perché espone una demo CRUD istantanea. Valutare release/versione/licenza, export dati, self-host/lock-in, migrazioni, costi e SLO con PoC su una proiezione derivata piccola, senza bypassare API o ACL. TanStack DB documenta optimistic overlay: utile separare pending e base, ma non risolve automaticamente il read model temporale. Electric usa shape immutabili e subset, con write path separato: confine interessante. Zero usa query autorizzate e mutator, richiede verificare dove passano i comandi DANTE. Il modello custom semplice è riferimento di confronto, non raccomandazione definitiva di riscrivere un engine. Non confondere tecnologia nuova con tecnologia necessaria.

### 9.11 EXP-04 — protocollo sintetico riproducibile, risultati positivi e negativi

File `sync_protocol_experiment.py` e `sync_protocol_experiment_results.json`. Eseguito Python 3.13.5, SQLite 3.46.1 in-memory, seed 20261215. Modello uno scope fisso e stream con cursori contigui assegnati in ordine di pubblicazione. Replica applica pagine e cursore nella stessa transazione SQLite, ignora replay e respinge gap. Fault injection tramite eccezione prima del commit, poi rollback/retry. Reference state costruito da tutti gli eventi ordinati. Risultato: 500 flussi, 29.745 modifiche, 5.657 rollback iniettati, 5.657 pagine ripetute, 500 gap rifiutati, 0 differenze sul risultato finale. Due controesempi: sequence allocata fuori ordine di commit perde A; merge dei due endpoint validi produce intervallo non valido. Non test di guasti fisici, concorrenza PostgreSQL, persistenza browser, authorization, rete, multi-tab, throughput o prestazioni del prodotto. I fault test sono circoscritti al modello, non implementazione generica del delta sync. Il test di gap usa una sola stream numericamente contigua, non cursori filtrati reali. In un protocollo reale occorre verificare autenticità, scope e contenuto del replay, non ignorare ciecamente un payload differente solo perché l'ID coincide. Il risultato negativo è parte del dossier.

### 9.12 Registro SYNC e protocollo di qualificazione

Manteniamo gli ID già esistenti SYNC-01 (cache persistente) e SYNC-02 (delta cursor/CDC/read model); aggiungiamo ID per le responsabilità distinte, non rinumerare. Tutti candidati HYP, con riscontri CODE/DOC/EXT e EXP dove esplicito. La priorità effettiva dipende da baseline e scelta dell'utente.

| ID | Tecnica | Prova di validazione | Gate/limite |
|---|---|---|---|
| SYNC-01 | RAM → snapshot persistente autorizzata | reopen/cold/warm, stale, quota, cross-account, no-store | L1 prima di L2; policy sicurezza |
| SYNC-02 | snapshot+delta/cursor+CDC | interleaving commit, snapshot race, gaps, duplicate, delete | EXP-04; serve PG reale |
| SYNC-03 | cache admission/eviction | replay trace, weighted LRU vs frequency | misurare hit utile e byte |
| SYNC-04 | preheating per intenzione | rate cap, user-first, abort, cache hit | zero speculative write |
| SYNC-05 | membership e coverage | entry/exit per range e ACL, DST, incomplete→ready | non confondere vuoto e mancante |
| SYNC-06 | outbox locale e receipts | lost response, retry, crash recovery, same ID | offline write rinviato, no auto replay critico |
| SYNC-07 | merge/CAS e conflitti | invarianti interval, parent/child, renewal, delete | no LWW globale, EXP-04c |
| SYNC-08 | multi-tab e leader fencing | suspend/kill leader, cambio utente, old response | guardia epoch + DB idempotenza |
| SYNC-09 | transport push/NOTIFY/SSE | disconnect/reconnect, log replay, backlog | hint non log, no DB conn per browser |
| SYNC-10 | retention, tombstone, reset | offline oltre TTL, restore/failover, resync | no perdita pending e no resurrect |
| SYNC-11 | sync engine PoC | shadow su read model, ACL, schema upgrades, costo | nessuna installazione automatica |
| SYNC-12 | provider delta | token invalid, page restart, mapping e loop | workstream provider rinviato |
| SYNC-13 | anti-entropy e lag | watermark coverage, divergence repair, checksums | canonical fallback |
| SYNC-14 | security data-at-rest | shared device, XSS threat model, revoked scope | scelta esplicita su retention/expiry |

Benchmark: confrontare primo contenuto utile, stale age, time-to-canonical, lag p50/p95/p99, sync bytes, costo bootstrap, write amplification, reconnect catch-up, RAM/disk/CPU/battery, queue length, invalidation rate, wasted prefetch, recovery time. Matrice test: 2 tab, 2 device, account switch, revoke mentre offline, storage evicted, browser update, rete intermittente, duplicate, out-of-order, gap e clock skew, delete contemporanea, scope move, server reset/restore. Misurare prove indipendenti, non confrontare cache calda con server cold senza indicarlo. Prima di architettura definitiva: B15.0 reale → L1/L2 prototipi isolati se autorizzati → compare rollback/behavior/shadow → eventuale L3/L4 dedicato. Non spendere Deep Research #2 per ora.

### 9.13 Fonti primarie recuperate e link stabili

S01. Ink & Switch, [Local-first software](https://www.inkandswitch.com/local-first/), 2019.
S02. GitHub Engineering, [Issues navigation performance](https://github.blog/engineering/architecture-optimization/from-latency-to-instant-modernizing-github-issues-navigation-performance/), 14/05/2026.
S03. Notion, [WASM SQLite](https://www.notion.com/blog/how-we-sped-up-notion-in-the-browser-with-wasm-sqlite).
S04. Notion, [Offline architecture](https://www.notion.com/blog/how-we-made-notion-available-offline).
S05. Linear, [Delta sync read path](https://linear.app/now/rebuilding-delta-sync-read-path), 18/08/2026.
S06. Google Calendar, [Incremental synchronization](https://developers.google.com/workspace/calendar/api/guides/sync).
S07. Microsoft Graph, [Delta query overview](https://learn.microsoft.com/en-us/graph/delta-query-overview).
S08. MDN, [Storage quotas and eviction](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria).
S09. MDN, [Using IndexedDB](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API/Using_IndexedDB).
S10. SQLite, [WASM persistent storage](https://www.sqlite.org/wasm/doc/trunk/persistence.md).
S11. Caffeine, [Efficiency / Window TinyLFU](https://github.com/ben-manes/caffeine/wiki/Efficiency).
S12. PostgreSQL 18, [Logical decoding concepts](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html).
S13. PostgreSQL 18, [Replication architecture](https://www.postgresql.org/docs/18/logical-replication-architecture.html), [streaming protocol](https://www.postgresql.org/docs/18/protocol-replication.html).
S14. PostgreSQL 18, [LISTEN](https://www.postgresql.org/docs/18/sql-listen.html), [NOTIFY](https://www.postgresql.org/docs/18/sql-notify.html).
S15. MDN, [Using SSE](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events).
S16. Automerge, [Conflicts](https://automerge.org/docs/reference/documents/conflicts/), [Merge rules](https://automerge.org/docs/reference/under-the-hood/merge-rules/).
S17. MDN, [Web Locks](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API).
S18. MDN, [BroadcastChannel](https://developer.mozilla.org/en-US/docs/Web/API/Broadcast_Channel_API).
S19. OWASP, [HTML5 Security](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html), [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
S20. TanStack DB, [Overview](https://tanstack.com/db/latest/docs/overview), [Query collection](https://tanstack.com/db/latest/docs/collections/query-collection), [Offline transactions](https://tanstack.com/db/latest/docs/guides/offline-transactions).
S21. Electric Sync, [Overview](https://electric.ax/docs/sync/), [Shapes](https://electric.ax/docs/sync/guides/shapes).
S22. Rocicorp Zero, [Introduction](https://zero.rocicorp.dev/docs/introduction), [Queries](https://zero.rocicorp.dev/docs/queries), [Mutators](https://zero.rocicorp.dev/docs/mutators).

Fonti interne aggiuntive, base URL al SHA indicato: `docs/ROADMAP.md` 30–31, 89; `docs/architecture/governed-operation-effect-contract.md` 94–310, 316–432; `docs/architecture/durable-execution-benchmark.md` 96–221; `docs/architecture/access-auth-security-contract.md` 38–207, 280–319; `apps/backend/src/dante/auth/email_outbox.py`; `apps/backend/src/dante/modules/temporal/session_recording_deletion.py`; `apps/backend/src/dante/modules/temporal/activity_edit_snapshot_api.py`; `apps/web/src/features/temporal/timeline-runtime-boundary.tsx`; `apps/web/src/features/temporal/timeline-invalidation.ts`; `apps/web/src/platform/api/web-fetch.ts`. I riscontri sono selettivi, non audit totale, e parte delle fonti esterne è stata esaminata per estratti/documentazione tecnica. Nessuna installazione o misura live delle soluzioni. PowerSync e altri candidati rinviati a verifica comparativa mirata.

## 10. Studio 06 — Infrastruttura, sicurezza, resilienza e qualità

**Versione di studio:** 15 dicembre 2026. **Perimetro:** repository immutabile `0f2a156be88bf693781c655983fa530995ac6a52`, fonti esterne consultate nella sessione e EXP-05. Nessuna modifica al prodotto. Le configurazioni locali non dimostrano l'effettiva topologia PROD, le policy GitHub lato servizio o l'esito di un restore recente. Nessun dimensionamento definitivo, costo commerciale o SLO approvato. Le candidate OPS-02–17 e OBS-02–05 ampliano il registro preesistente senza rinominare OPS-01/OBS-01.

### 10.1 Fondamenta realmente presenti

Il problema operativo va affrontato lungo quattro piani distinti: prodotto, esecuzione (processo/container), persistenza e control plane (CI, telemetria, recovery). Separare l'autorità dei dati dalla responsabilità dell'infrastruttura: un alert non modifica uno stato di dominio, un retry infrastrutturale non è autorizzazione a ripetere una conseguenza, e una replica sana non è prova di backup recuperabile.

| Evidenza | Riscontro nel candidato | Conseguenza |
|---|---|---|
| CODE | `infra/compose/local.yaml`: PostgreSQL 18.6, porta loopback, password da file secret, due volumi distinti per dati e repository backup; pg_stat_statements e compute_query_id | Buona separazione locale; due volumi sullo stesso host NON sono due failure domain |
| CODE | Alloy opzionale `observability`, digest fissato, UID:GID 473, read-only, cap_drop ALL, no-new-privileges, init, tmpfs con noexec/nosuid/nodev, bind loopback | Conservare hardening; distinguere limiti espliciti del collector dalla configurazione degli altri processi |
| CODE | Alloy cpus=1, mem_limit=512m, pids_limit=256; limite interno 256 MiB e spike 64 MiB | Controllare memory.current, pressure, cgroup OOM e backlog; non considerare il limite del processor un limite rigido di RSS |
| CODE | Pipeline OTLP: 128 richieste in coda, 2 consumer, non bloccante in overflow, gzip, 5 s timeout, retry massimo 2 min; batch 512 max 1024 | La perdita telemetrica può essere comportamento legittimo in overload, deve essere misurabile |
| CODE | Prometheus remote write: max 2 shard, sample age limit 10 min, WAL max 1 h; scrape 30 s; allowlist delle famiglie PG | Non esportare indiscriminatamente SQL, statistiche per tabella o identità; misurare anche salute dell'observer |
| CODE/DOC | `observability.py`: disabled di default, root trace ratio 0,10, health spans off, intervallo metriche 30 s, span queue 2048/batch 256, export timeout 3 s, shutdown 5 s | Dati dichiarati per default, non runtime WSL/PROD. Telemetria non deve compromettere prodotto |
| CODE | CI: actions pin full SHA, permessi default vuoti/job contents:read nei gate ispezionati, checkout senza persistenza delle credenziali, install locked, timeout, dependency review moderate | Conservare; controllare configurazione attuale dei branch/ruleset separatamente |
| CODE | Recovery override: porta 55432 loopback, archive_mode=on, archive_command pgBackRest | Base per prove PITR isolate, non prova del loro esito |
| CODE | Runner full gate calcola fingerprint prima/dopo; parallel gate bilancia moduli PG, verifica copertura e distingue interruzione Docker da assertion failure | Riprendere metodologia; non mescolare PASS di revisioni diverse |
| CODE | Runner E2E real stack con inventario Playwright, build, isolamento porta/database/SMTP/account/artefatti, conteggi JUnit, retries=0, raccolta diagnostica limitata | Ottimo punto di partenza funzionale; tempi degli step NON equivalgono a latenza prodotto |
| DOC | `physical-benchmark-specification.md`: hard gates non compensabili, recuperabilità dimostrata e parità semantica; prove di evoluzione schema e sicurezza | I benchmark di nuove tecnologie devono rispettare questi vincoli, non introdurne di paralleli |

Il sistema attuale è un monolite modulare e non esige un cluster di microservizi. Non è stato osservato un deployment pubblico completo da questa sessione. In particolare non dedurre cloud, replica attiva, load balancer o configurazioni WAF dalla presenza di adapter, documenti o Compose locale.

### 10.2 Code, ammissione, equità e controllo del sovraccarico

**Meccanismo.** Se il lavoro arriva più velocemente di quanto possa essere completato, il numero di richieste pendenti cresce. In regime stabile la legge di Little `L = λ W` collega numero medio di lavori nel sistema, tasso medio di arrivo/completamento e tempo medio di permanenza; non è una previsione istantanea durante un guasto. In un modello M/M/1 con arrivi Poisson, tempi di servizio esponenziali e una risorsa, `W = 1/(μ-λ)` per `λ < μ`. Il modello è illustrativo: le richieste DANTE sono eterogenee, il DB usa più risorse e ci sono lock. Spiega perché una CPU mediamente non satura non esclude picchi elevati di latenza.

Separare **rate limit** (velocità di ingresso), **concurrency limit** (lavori effettivamente in corso), **admission limit** (in corso + attesa), **deadline** (budget temporale end-to-end) e **work budget** (costo massimo di una singola richiesta, per es. finestre e cardinalità). Un token bucket consente burst entro una capacità esplicita, ma non limita automaticamente i lavori già accettati. Una coda FIFO illimitata non aumenta throughput quando la risorsa è satura. Usare limiti a misura di risorsa e una politica di equità tra utenti/capability. Per le ricorrenze: non far consumare a un singolo checkpoint tutti gli slot DB; considerare l'occupazione con lock + sessione sottostante (EXP-02). Per future AI/solver: quota CPU, RAM, richieste provider e costi per job, non soltanto numero chiamate.

**Priorità proposte, da verificare:** interazioni necessarie e commit canonici davanti a prefetch, warming, elaborazioni speculative e telemetria. Non è autorizzata una priorità che salti revisioni, lock o autorizzazione. Non affamare all'infinito i lavori differiti: aging/deadline e quota di capacità. Distinguere 429 per limite applicabile al chiamante e 503 per indisponibilità; Retry-After quando realmente conoscibile. Il client non deve mostrare successo su rifiuto. Esecuzione canonica iniziata può avere esito ambiguo se cade il trasporto: riconciliare ricevuta prima di generare una nuova operazione. La cancellazione del fetch non prova cancellazione del DB.

**Bulkhead.** Separare code e limiti di domini che consumano risorse diverse: auth KDF è il precedente interno documentato nel blocco 03. Per operazioni I/O, ridurre connessioni e lavoro duplicato prima di aggiungere pool; per CPU, misurare quota e capacità effettiva. Se processi multipli, ogni pool e semaforo locale è moltiplicato per processo; un tetto globale va calcolato sul deployment. Non utilizzare un lock distribuito quando è sufficiente un vincolo transazionale SQL, ma non sostituire i lock canonici con il semaforo di un processo.

**Adaptive concurrency:** stimare la saturazione usando rapporto tra latenza osservata e latenza a basso carico, backlog e rifiuti. Un controller può diminuire il limite quando cresce la coda e aumentarlo lentamente durante recupero. Necessari intervalli di controllo, isteresi, limiti min/max, validazione sotto mix e isolamento per classe di costo. Il RTT minimo non rappresenta una misura costante quando cambia dataset/query. Iniziare con limiti statici misurabili; adattività è evoluzione, non requisito B15.

**Retry:** un solo livello proprietario del retry ove possibile, budget di tentativi e tempo, backoff con randomizzazione, rispetto dell'idempotenza e cancellazione dei lavori ormai inutili. In una catena di tre livelli che effettuano ciascuno tre tentativi totali, il massimo teorico a valle diventa 27 tentativi per richiesta; con cinque livelli 243. Non è un conteggio DANTE. Separare timeout di connessione, pool checkout, lock, statement, provider, HTTP, deadline UI. Propagare budget residuo anziché ricominciare il timeout a ogni hop. Circuit breaker con soglia, stato open, half-open e probe limitati ha utilità per dipendenze esterne, non giustifica bypass della canonicalità. Monitorare work amplification `tentativi downstream / operazioni logiche` e old age of queue, non solo lunghezza. Fonti O1–O4, O14.

### 10.3 EXP-05 — Il rischio dei benchmark che nascondono l'attesa

Esperimento sintetico realmente eseguito in Python 3.13.5. File `operations_experiment.py` e `operations_experiment_results.json`. Una risorsa FCFS, tempo servizio 5 ms, blocco nell'intervallo [1000,2000) ms, orizzonte arrivi 3000 ms. Prima del blocco entrambi i generatori offrono 100 richieste/s: open una ogni 10 ms; closed un client che invia la successiva dopo completamento + 5 ms. Il modello non misura latenza CPU o browser. Quantili nearest rank (mediana usuale). Rifiuti esclusi dalla distribuzione delle latenze ammesse, inclusi nel denominatore di esiti utili. I job ammessi vengono contabilizzati anche se completano dopo l'orizzonte; qui tutti gli ammessi terminano entro 3000 ms.

| Misura | Open illimitato | Open capacità 20 | Closed seriale |
|---|---:|---:|---:|
| Arrivi offerti | 300 | 300 | 200 |
| Ammessi | 300 | 219 | 200 |
| Rifiutati | 0 | 81 | 0 |
| Mediana (ms) | 257,5 | 5 | 5 |
| p95 (ms) | 930 | 955 | 5 |
| p99 (ms) | 990 | 995 | 5 |
| Massimo (ms) | 1005 | 1005 | 1005 |
| Picco lavori pendenti | 101 | 20 | 1 |
| Ammessi entro 100 ms / offerti | 119/300 | 199/300 | 199/200 |

**Interpretazione:** il generatore closed riduce automaticamente gli arrivi durante lo stallo. Non rappresenta il carico indipendente degli utenti concorrenti. Il p95 pari a 5 ms non è un errore aritmetico, ma una risposta a una domanda diversa. Il closed è utile per simulare il percorso di un utente che attende realmente la precedente risposta. L'open è utile per scoprire accumulo di lavoro quando arrivano richieste indipendentemente dal tempo di risposta; se il generatore esaurisce VU, annotare le iterazioni non avviate e non trasformarle in successi. Il bounded riduce il picco di lavoro e rende 199 esiti rapidi su 300 offerti contro 119, ma rifiuta 81 richieste e il p95 degli ammessi è perfino maggiore. Non presentare la sola mediana come miglioramento totale; non adottare 20 come limite DANTE.

**EXP-05b:** 2000 client simulati programmano un singolo retry. Ritardo fisso 1000 ms: 2000 timer nello stesso bucket di 10 ms. Full jitter uniforme intero [0,999] ms con seed 20261215: tutti i 100 bucket occupati, media 20 e picco 29. È un confronto delle scadenze dei timer, non throughput o numero di successi del server. Il jitter può ridurre allineamento, ma non aumenta capacità, non elimina la necessità di retry budget e non stabilisce un tempo minimo adeguato al servizio. Nessun traffico inviato. Fonti O1, O5.

### 10.4 Osservabilità causale e SLO

RED (rate, errors, duration) per i servizi; USE (utilization, saturation, errors) per le risorse. Le metriche aggregate dicono dove osservare, i trace ricostruiscono una singola esecuzione, i log riportano eventi discreti, il profiling individua costo CPU/attese; nessuno sostituisce gli altri. Progettare per il percorso utente: input→feedback visivo→request→admission→contesto→pool→SQL→commit→ack→render→reconciliation. Le attività di browser e server hanno orologi differenti: correlare trace ID e causalità, misurare durate monotone locali, non sottrarre timestamp assoluti da macchine senza clock alignment. Una risposta HTTP non è prova del paint; un `requestAnimationFrame` prima del rendering è un marker approssimativo, non dimostrazione di pixel presentati.

**Riscontri CODE.** `ObservabilityMiddleware` crea span HTTP con context da traceparent/tracestate, metodo e route template finale, classifica cancellazione 499, marca errori 5xx, registra durata dell'ASGI app nel finally. Non cattura body/query/header arbitrari. `DatabaseTelemetry` registra conteggio/durata/operazione e pool usage; instrumentation prima/dopo cursor execute. Manca nel percorso esaminato la misura espressa dell'attesa precedente al checkout, e il tempo di commit non è necessariamente coperto dallo span SQL di un singolo execute. Il classificatore del primo token assegna WITH a OTHER. Evitare full SQL parser per tutte le query solo per metriche: introdurre identificatori operazione bounded ai confini applicativi, con taxonomy esplicita e test. Gli histogram bucket espliciti di backend hanno un significato diverso da latenza utente. Non attribuire una percentuale di tempo sommando span sovrapposti; usare critical path e self time.

**Rischio da verificare OBS-02:** il sampler è `ParentBased(TraceIdRatioBased(settings.trace_sample_ratio))`, che in configurazione standard rispetta la decisione sampled del parent remoto. Il middleware accetta Trace Context da ingresso HTTP. Se il confine effettivo non filtra o limita richieste di tracing esterne, il root ratio 10% non è un cap assoluto sul volume. Non è una vulnerabilità riprodotta né prova di esposizione pubblica. Verificare gateway/ingress, configurazione Faro, sampler e burst; preservare correlazione dei trace affidabili, gestire ingress non fidato, applicare limiti di ammissione e privacy. Non conservare gli header raw. Configurazioni di tail sampling possono salvare trace lenti/errati soltanto quando gli span sono arrivati al collector: non recuperano trace già scartati al root. Costano memoria/attesa e devono usare bounded buffers.

**Rischio da verificare OBS-03:** metriche HTTP derivano outcome dal codice (>=400 client_error, >=500 server_error), status 499 per cancellazione. È una tassonomia trasporto, non un SLI prodotto. Un 409 appropriato per revisione obsoleta è una risposta corretta; un 429 per saturazione che impedisce la funzione desiderata può rappresentare indisponibilità; un 200 privo di contenuto corretto è un fallimento funzionale. Separare denominator, esiti eligibili, timeout, esiti ignoti, rifiuti policy e errori. Non scartare tutto il 4xx per abbellire disponibilità.

**SLO e budget:** misurare prima di approvare soglie. Per un SLO ipotetico di 99,9% di operazioni eligibili buone, budget di errori 0,1%, pari a 100 operazioni cattive su 100.000. Burn rate = frazione di esiti cattivi osservata / frazione consentita; 1,44% → 14,4x. Se l'SLO è basato sul tempo, 0,1% di 30 giorni sono 43,2 minuti; non confondere con un SLO request-based. Usare finestre corte e lunghe con volume minimo, non alert per ogni singolo evento; verificare canary e burn rate su popolazioni omogenee. 100 ms feedback locale è obiettivo indicativo; misurare p50/p95 delle interazioni, p75 INP e latenze canoniche separatamente, distinguendo dati normali/densi e cold/warm. Per operazioni rare, riportare campione e failure count, non estrapolare p99.

**Cardinalità e costo:** una serie distinta per combinazione di label; un istogramma classico esporta serie per bucket e count/sum (modalità native differente). Esempio matematico non deployment: 100 route x 3 metodi x 5 status = fino a 1500 combinazioni possibili, 12 bucket finiti + Inf + sum/count = fino a 22.500 serie; combinazioni reali sparse. Aggiungere user id moltiplica il costo e divulga informazione. Con 1000 serie e scrape 30 s: 2,88 milioni di sample/giorno prima di dedup o compressione. Non equivale a euro né a quote Grafana correnti. Il contratto DANTE già vieta identità, SQL/testo utente; mantenere e verificare overflow del SDK supportato dalla versione reale, cardinalità, ingestion, retention, log volume e exemplars se compatibili. Non sommare percentili o fare media di p95 per calcolare il globale. Conservare distribuzione, bucket, conteggio. Le statistiche dettagliate PostgreSQL rimangono in diagnosi isolate, non esportazione permanente. Fonti O6–O10, O12, O15.

### 10.5 Profiling dei processi, Linux, container ed eBPF

La latenza backend è tempo on-CPU + tempo off-CPU (attese I/O, lock, scheduler, pool) + overhead e accodamento. Un flame graph CPU mostra dove il processore lavora; un off-CPU profile aiuta a capire perché non lavora. Tracciare prima ciò che discrimina il collo di bottiglia. Campionamento è un'approssimazione; controllare periodicità, lost samples, frequenza, simboli, privilegi, container PID namespace e overhead. Non installare profiler persistenti sul runtime senza review; nessuna raccolta di memoria o stack contenente dati personali fuori dalla macchina di test.

| Strumento/segnale | Risponde a | Uso proposto |
|---|---|---|
| CPU per processo/thread, load/run queue, context switches | C'è capacità CPU? | Prima distinzione on/off CPU |
| `perf stat/record` su processo di test | Cicli, istruzioni, cache miss, stack nativi | Microbenchmark o intervallo delimitato, verificare permessi |
| Python sampling profiler (es. py-spy) / cProfile | Hot path Python, chiamate e stack | Sampling per triage, deterministic profiling per funzione con overhead documentato |
| `tracemalloc`, RSS/PSS, GC stats | Allocazioni Python vs memoria nativa | Non confondere heap tracciato e memoria processo; confrontare dopo warmup e dopo rilascio |
| `pidstat`, `vmstat`, `iostat`, `ss` | I/O, switch, rete e code | Correlazione con eventi e DB |
| eBPF/BCC/bpftrace | Scheduler delay, latenza blocco I/O, off-CPU, socket, fsync | Solo kernel/WSL abilitati, ambiente autorizzato; aggregare invece di catturare payload |
| `pg_stat_activity`, waits/locks, `pg_stat_io`, delta `pg_stat_statements` | Dove PostgreSQL attende e lavora | Stessa finestra e connessione di diagnostica, contatori senza reset globale |
| cgroup v2 PSI, cpu.stat, memory.events, io.stat | Pressione effettiva del container | Verificare disponibilità e scope prima di interpretare |

**PSI** misura tempo in cui task subiscono stallo per CPU, memoria o I/O; `some` indica almeno un task interessato, `full` (dove significativo) tutti i task non idle bloccati per la risorsa. `avg10/60/300` e `total` consentono aggregazione temporale; verificare semantica CPU/cgroup/kernel. `cpu.stat` può mostrare periodi throttled anche se l'host non è saturo. `memory.events` distingue high/max/oom/oom_kill, non coincide con RSS istantanea. `io.stat` aggrega per dispositivo; layer WSL, Docker storage e disco fisico possono avere attese differenti. `memory.high` può indurre reclaim/throttling e `memory.max` può portare OOM; non ridurre RAM senza test di picco. Per DANTE esaminare le pressioni durante baseline singolo stack e gate parallelo separatamente: il secondo è un workload diverso che può contendere disco e CPU.

**eBPF** consente programmi verificati collegati a hook del kernel (tracepoint, kprobe, ecc.), aggregazione in mappe e profiling on/off CPU con granularità maggiore. Non è privo di overhead né automaticamente compatibile con WSL o tutti i kernel. Una diagnostica può essere disabilitata o campionata in modo controllato. Evitare di leggere payload, segreti, traffico di altri processi o installare privilegi eccessivi; non elevare i container prodotto per ottenere profiling. Prima di scegliere continuous profiling con agenti permanenti, dimostrare utilità rispetto ai profiler esistenti, costo di conservazione, rischio di stack sensibili e accesso. Fonti O11–O13, O16.

### 10.6 Topologia, deployment e cost engineering

**Configurazione locale non è produzione.** Per prima messa in esercizio valutare monolite modulare con reverse proxy TLS, asset statici con caching a chiave contenuto, backend stateless rispetto a dati durevoli e PostgreSQL con backup separato. Non introdurre Kubernetes, service mesh o un cluster Redis per risolvere query inefficienti. CDN per asset pubblici immutabili può ridurre RTT e byte; HTML/app shell richiede policy di rollout e version skew; API personali restano private/no-store secondo contratto. Non usare shared proxy cache per dati autenticati senza un progetto specifico di autorizzazione e invalidazione. Brotli/gzip valutare per JSON e asset con misurazioni byte/CPU; non comprimere insieme segreti e dati controllabili dal richiedente senza valutare side channel. Connessioni keepalive e pooling con dimensione limitata, handshake TLS, H2/H3, timeout proxy coerenti con backend; una connessione client può generare molte richieste simultanee, non è un limite di lavoro.

**Scale-up prima di scale-out quando giustificato:** misurare throughput a parità di SLO, CPU-ms/op, DB-ms/op, WAL/op, bytes/op, RAM per utente attivo, costo storage/backup. Dimensionare `pool_max * processi * repliche` più connessioni admin, observer, migrator e recovery, con margine per failure. Un aumento del numero di worker API moltiplica pool e KDF, non aumenta necessariamente la capacità DB. PgBouncer può ridurre connessioni server in alcuni pattern ma richiede compatibilità con prepared statements, transazioni, LISTEN e state session-level; non sostituire `SET LOCAL` o lock transazionali con state approssimativo. Read replica solo per letture con semantica freshness appropriata. CPU e memoria allocate, non solo consumate, influiscono sui costi di capacità. Non disabilitare fsync/WAL/synchronous_commit per dichiarare prestazioni migliori senza accettazione esplicita di garanzie diverse.

**Capacity envelope:** se un workload consuma 30 ms di CPU backend per operazione e sono disponibili 2 core, il limite aritmetico ideale a 100% CPU è 66,7 op/s per quella sola risorsa. Con 60% di utilizzo obiettivo circa 40 op/s, prima di contare altre risorse; esempio non misura di DANTE. Se una lettura ripetuta richiede 100 KiB e si serve 100.000 volte/giorno, traffico payload non compresso ~9,54 GiB/giorno; dedup, compressione e cache possono agire su leve differenti. Costo per operazione utile = costo attribuibile / operazioni canoniche o letture valide, non numero di API call. Raccogliere modello per utenti registrati/attivi, distribuzione della densità di dataset, utenti contemporanei, scenari di retention e crescita. TCO = compute, storage, backup, egress, telemetria, servizi, on-call e manutenzione. Nessun prezzo vendor attuale stimato senza piano/regione e misure; evitare deduzioni da Free tier non verificati. La scelta di servizi managed vs self-hosted va basata anche su RPO/RTO, competenze disponibili e rischio di fermo.

**Health e release:** liveness controlla capacità di esecuzione del processo, readiness controlla disponibilità a ricevere traffico e invarianti minimi; il readiness probe DANTE verifica anche identità runtime e search_path del DB. Un errore del collector non deve rendere il prodotto non-ready. Un test sintetico autorizzato e poco costoso può controllare journey reale; non fare login oneroso a ogni probe. Graceful shutdown: smettere di ammettere, attendere entro deadline lavori in corso, preservare esiti ambigui e idempotenza, chiudere pool e telemetry con bound. Rolling deploy richiede compatibilità N/N-1 di API, schema, asset e messaggi, migrazioni expand/backfill/contract separate quando serve, controllo migration lock e downtime. Non rollbackare migrazioni storiche già applicate; backup/restore non equivale a rollback senza perdita. Canary/shadow read eventuali solo autorizzati, con costo e dati sensibili sotto controllo. Feature flag scadenza, ownership, fallback, metriche; non deve creare due semantiche concorrenti del dominio. Fonti O1–O4, O11, O16–O18.

### 10.7 Sicurezza: proteggere dati e capacità, inclusa supply chain

Per un LifeOS i dati personali sono parte sostanziale del threat model. Oltre a accessi non autenticati, considerare utente autenticato che richiede identità non proprie, mutazioni con revisione vecchia, perdita di dispositivo, cache post-logout, concorrenza durante revoca e duplicazione di operazioni. Un UUID imprevedibile non sostituisce l'autorizzazione per oggetto. Una view/read model o sync stream deve applicare gli stessi filtri per owner/diritti delle API di origine; un filtro sul client non basta. Mantenere separazione runtime/migrator/owner/observer, ACL e SECURITY DEFINER con search_path governato. Non concedere SELECT indiscriminato sulle tabelle di provenienza per accelerare query.

**Resource abuse:** limiti su window range, paginazione, numero di figli, dimensione del JSON, nesting, costi delle richieste ricorrenti e future query solver/AI; applicarli prima del lavoro costoso e a ogni percorso equivalente, non soltanto nell'interfaccia. Testare con dati artificiali, due account e permessi reali, confini 730 occorrenze e 100 bozze/sessioni secondo il contratto di ogni tipo; non effettuare load/security test contro produzione o servizi di terzi. Confermare che rifiuto non modifica stato, replay coerente, errori privi di dettagli sensibili. Non ridurre parametri KDF, timeout di sicurezza o verifica di revoca soltanto per un benchmark. Restrizioni CORS/CSRF, cookie HttpOnly/Secure, Origin policy e reauthentication documentate vanno preservate. Possibile ottimizzazione auth/context misurata nella §7 non autorizza cache stale delle sessioni.

**CSP, XSS, egress:** configurare al vero ingress e testare pagine reali; CSP report-only iniziale con redazione dei report se necessario, policy applicata dopo review, niente script unsafe per comodità senza motivazione. Per import/AI/webhook futuri, egress allowlist e valida destinazione dopo redirect/risoluzione, limitare corpo e timeout, evitare richieste a reti interne/metadata non autorizzate. Nessun test di attacco eseguito. Telemetria e file di test possono contenere snapshot o credenziali: repository privato non è controllo sufficiente; minimizzare, segregare, cifrare, scadenzare; redigere prima dell'export e applicare restrizioni anche a trace Playwright e support bundle.

**Supply chain:** CODE i workflow backend/frontend ispezionati usano SHA completi, install locked, `persist-credentials:false`, concurrency cancellation, permessi minimi; dependency-review ha `fail-on-severity: moderate` per runtime/development/unknown, e tre advisory esplicitamente ammessi. Non stabilire se siano ancora giustificati senza advisory audit al momento di B15.4; registrare owner, motivo, reachability, compensazioni, scadenza e condizioni di riapertura. Pin + lockfile riducono drift ma non dimostrano assenza di vulnerabilità. Verificare digest artefatto distribuito uguale a quello qualificato, separare CI non fidata (PR) da release con privilegi; usare credenziali brevi OIDC vincolate a repo/ref/workflow quando serve un deploy, secret scanning e revisione del trust boundary dei runner. SBOM (CycloneDX/SPDX) per immagine, dipendenze frontend/backend e tool build, attestazione di provenienza, firma e verifica in fase di promozione. SLSA 1.2 distingue Source e Build track; non dichiarare livello senza tutte le prove richieste. Digest, provenance, attestazione e firma rispondono a domande diverse; non costituiscono garanzia di codice sicuro. Rivedere aggiornamenti pin periodicamente, non lasciare immobile un'immagine per evitare regressioni. Cache CI con chiave toolchain+lockfile+OS/arch, isolamento trust, invalidazione corretta; non riusare test result come artefatto di qualifica senza fingerprint. Multi-stage build per artefatti runtime minimi e riduzione superficie; BuildKit cache mount ottimizza tempi ma la build pulita deve restare possibile. Fonti O17–O22.

### 10.8 Recovery: RPO, RTO, backup e ripristino semantico

CODE: immagine PostgreSQL 18.6 con pgBackRest 2.59.1 e override separato per archiviazione WAL. Contratto fisico richiede prova effettiva di recovery. Non ho eseguito backup/restore; non dedurre schedulazione o offsite. **RPO** massimo data loss accettabile e **RTO** tempo obiettivo per ripristino del servizio utile. Backup base + archivio continuo WAL permettono PITR se catena completa e timeline coerenti; una replica propaga anche cancellazioni/errore, non sostituisce backup indipendente. Misurare archivio in ritardo, fallimenti archiver, spazio `pg_wal`, retention di backup+WAL, accesso chiavi, trasferimento, tempi restore/replay e verifica funzionale. pgBackRest può supportare strategie full/differential/incremental e restore; verificare versione installata e configurazione approvata. Non assumere compatibilità con funzionalità documentate per una versione successiva.

**Prova di recupero proposta (REC-01):** stack usa e getta isolato, nessun worker di produzione o provider attivo; generare fixture con Activity, Eventi, serie, Sessioni e obiettivi, operazioni con ricevute e cancellazioni, fingerprint semantico; registrare checkpoint/timestamp e risultato canonico, acquisire backup e verificare archiviazione; eseguire ulteriori modifiche controllate e restore a punto desiderato su volume diverso; verificare integrità referenziale, policy di accesso, storia, ricevute, idempotenza e no resurrezione rispetto allo stato previsto al target. Misurare time-to-reachable, time-to-canonical-integrity, time-to-UI-ready, totale RTO; verificare obiettivi RPO con operazioni marcate prima/dopo target. Restore di DB al passato non ripristina automaticamente effetti esterni già avvenuti, né rende validi cursori client creati dopo quel punto: cambiare generation/epoch di sync e imporre rebootstrap/riconciliazione secondo §9. Se job outbox ripristinati potrebbero reinviare email/provider action, bloccare emissioni e riconciliare prima di riattivare. Separare recovery credentials da app; provare indisponibilità di archivio, chiavi o storage; non mandare dati reali in un ambiente di ricerca.

Backup su stesso host protegge alcuni errori logici ma non perdita host, ransomware o errore amministrativo esteso. Valutare copia separata cifrata e accesso least privilege, immutabilità dove appropriato, retention coerente con eliminazioni dei dati e politiche di ripristino. Testare restore con versioni/digest e migrazioni previste, non aprire rete pubblica prima dei controlli. HA/failover richiedono fencing per evitare due primari, decisione su replica sincrona/asincrona e bilancio RPO/latency; non presumere necessità immediata di cluster. Fonti O23–O24.

### 10.9 Qualità avanzata: benchmark e gate separati ma complementari

**Casi industriali:** Dropbox Apogee utilizza prove ripetibili per rilevare regressioni del sync engine in sviluppo. Il corpus randomizzato del planner di Nucleus registra seed e revisione, rendendo riproducibili sequenze di operazioni. Le lezioni sono stabilità degli input e proprietà semantiche verificabili, non sostituzione di Playwright con lo strumento proprietario Dropbox. DANTE ha già un modello simile nei runner: test isolati, inventario, fingerprint, evidence retention, pesi storici utilizzati per pianificazione dei test e non come prova di copertura. Mantenere distinti:

| Livello | Scopo | Esempio |
|---|---|---|
| Unità e property-based | Invarianti algoritmiche | corsie, tie-break, DST, cardinalità, idempotenza |
| Differential/shadow | Equivalenza vecchio/nuovo | summary vs snapshot, piani SQL, proiezione incremental vs full |
| Integrazione PostgreSQL | Lock, vincoli e ACL | due transazioni concorrenti, rollback, retry, receipt |
| E2E browser | Journey reale e UX | inspector, drag, sessioni, serie, editor, focus |
| Microbenchmark | Kernel isolato e allocazioni | TypeScript layouts, Python recurrence evaluator |
| Load open/closed | Capacità e code | arrivi indipendenti vs utente in sequenza |
| Soak | Crescita lenta delle risorse | ripetizioni Home/bozze, leak, receipts, GC, long sessions |
| Fault injection | Recuperabilità/consistenza | risposta persa, lock timeout, disconnessione, collector guasto |
| Release qualification | Identità di build e prove | stesso SHA/fingerprint, generated check, suite completa |

**Metodo concreto per B15 (proposta non modifica).** Riutilizzare B15.0 della chat operativa come baseline ufficiale; non creare un secondo protocollo incompatibile. Per ogni candidato: descrivere semantic invariant, misure esistenti, scenario principale e avverso, control A/B, build produzione stessa configurazione, seed deterministico, macchina, browser, clock/timezone, dati, cache e percorso caldo/freddo, versioni lockfile/digest, I/O e background. Randomizzare o alternare A/B per ridurre drift; separare misure con profiler da quelle senza. Conservare raw samples e unità, contatori di workload completato/rifiutato, mediana, p95 e dispersione con n dichiarato. Per pochi campioni, massimi/valori grezzi sono più utili di un p99 di falsa precisione. Definire threshold pratico basato su rumore baseline e rilevanza; non fissare 5% perché Dropbox può misurarlo in ambiente differente. Non eseguire gate perf mentre il parallel gate satura WSL/host; misurare baseline singolo stack, poi un carico concorrente controllato. Separare startup di Docker/migrazioni/fixture, automazione locator/wait, build, HTTP, paint e operazioni DB. Preservare test funzionali e non indebolire assertion o aumentare timeout solo per rendere verde un miglioramento.

**Esempi di proprietà:** ogni corsia mantiene ordinamento e assenza di collisioni; la selezione del candidato più vicino usa lo stesso spareggio; window/read model restituisce gli stessi identificativi e revisioni, eventuali omissioni solo ammesse dal contratto; nessuna 731esima coordinata non autorizzata; eliminazione storica non resuscita dopo checkpoint; la richiesta retry non duplica effetti, il reset di account scarta cache; un errore di rete dopo commit non altera conferma canonica; le correzioni preparate in editor non persistono prima di Save. Differential test deve confrontare valori, identità, ordine dove semantico, timezone e revisioni, non soltanto numero elementi. Fault injection ripetibile: prima/nel/dopo commit, client abort, rete persa, reload, collector down, saturazione pool, lock contention, filesystem quasi pieno su volume disposable, processo interrotto; definire outcome atteso e verificare rilevazione e recupero. Non iniettare guasti nell'ambiente utente reale.

**Artefatti perf:** manifest con SHA/fingerprint, env/tool versions, scenario ID, seed, workload e clock; samples per iterazione, stato cache, request counts, latenza input-feedback/confirmed/stable, risorse, metriche SQL, output funzionale, errori, timeout, skips e dropped iterations; aggregazione script versionata; risultati negativi e criteri di invalidazione. Evitare payload, auth headers e identificativi personali. I test fixture di performance non sostituiscono controlli reali dello stack PostgreSQL. Per aggiungere test registry rispettare standard DANTE e decisione condivisa con la chat operativa. Fonti O5, O25–O27.

### 10.10 Micro-ottimizzazioni e opportunità operative da non perdere

| Tecnica | Quando ha senso | Rischio/test |
|---|---|---|
| Batching OTLP/log | Costo per export elevato | Batch bounded, non ritardare indefinitamente, monitorare drop |
| Ridurre log stringify su hot path | CPU o allocazioni misurate | lazy formatting, redazione, non perdere errori |
| Counter per operazione logica | Richieste multiple per azione | definire precisamente retry e outcome |
| Connection reuse TLS/HTTP | handshake ripetuti | verify keepalive, proxy timeout, no sensitive headers log |
| Budget di prefetch | navigazione ripetuta e cache warm | cancellazione, priorità, costo inutile |
| Bounded request parsing | payload grande/avverso | rifiuto prima di materializzare enormi strutture, invarianti |
| Separate I/O e CPU pressure | backend in cgroup o WSL | confrontare quota/PSI, no premature tuning |
| Cached build layers per lockfile | build lenta ripetuta | cache correctness e trust isolation |
| Module-duration scheduling | code test disomogenee | già presente nel gate, mantenere coverage |
| Stagger job ricorrenti | burst sincronizzati | jitter tecnico non altera orari canonici pianificati |
| Backfill a batch limitati | migrazione di grandi dataset | lock/WAL, pause/resume, idempotenza, verifica |
| Log retention/rotation | crescita spazio storage | conservare evidenza minima e privacy |
| Health check a basso costo | traffico probe e DB attese | readiness significativa senza costosa autenticazione |
| Shutdown drain | restart/redeploy | commit ambiguo, timeout e dispose |

### 10.11 Registro candidate operative e prove (non roadmap)

| ID | Tecnica/rischio | Stato | Costo indicativo | Verifica e condizione di adozione |
|---|---|---|---|---|
| OBS-02 | Trace parent non fidato / budget sampling | CODE/HYP | basso-medio | test confine ingress, parent flags, volume, correlazione; non dichiarato exploit |
| OBS-03 | SLI separato da status HTTP | CODE/HYP | medio | definire eligible outcomes, test 409/499/429, verifica denominatore |
| OBS-04 | Pool wait, commit e critical path | CODE/HYP | medio | segnali a bassa cardinalità e correlation; misurare overhead |
| OBS-05 | PSI/USE, profiling off-CPU, costi telemetria | EXT/HYP | medio | disponibilità WSL/kernel, fixture e confronto collector on/off |
| OPS-02 | Open load + dropped iteration | EXP-05/EXT | medio | same workload, baseline chiusa distinta, rifiuti inclusi |
| OPS-03 | Limiti lavoro/coda e fairness | CODE/HYP | medio | carico concorrente, no starvation, no violazione lock/idempotenza |
| OPS-04 | Retry budget, jitter, deadline | EXT/EXP-05 | medio | fault injection pre/post commit e recovery, bounded attempts |
| OPS-05 | Pressure/capacity budget processo | CODE/EXT/HYP | medio | quote, cgroup stats, RSS e throughput valido |
| OPS-06 | Gate regressione perf su fingerprint | CODE/HYP | medio | prova ripetibile A/B e soglie sopra rumore; gate funzionale invariato |
| OPS-07 | Property-based/differential/fault testing | CODE/EXT/HYP | medio-alto | nuovi corpus per candidate, seed e snapshot riproducibili |
| OPS-08 | Recovery/PITR e audit RPO/RTO | CODE/DOC/HYP | medio-alto | REC-01 in isolamento e prove di recovery, provider off |
| OPS-09 | Supply chain e SBOM/provenance | CODE/EXT/HYP | medio | artefatto immutabile, attestation verificata, trust boundary |
| OPS-10 | Dependency exceptions lifecycle | CODE/HYP | basso | rivalutare advisory effettivi al nuovo HEAD e owner/scadenza |
| OPS-11 | Security boundary matrix | DOC/HYP | medio | utenti sintetici, autorizzazioni, revoca, cache/payload redazione |
| OPS-12 | Reverse proxy, asset caching e keepalive | HYP | basso-medio | deployment reale da identificare, API private, costo rete |
| OPS-13 | Multi-stage build/cache CI | EXT/HYP | basso-medio | stesso artefatto qualificato e reproducibility |
| OPS-14 | Cost engineering per operazione | HYP | medio | consumo misurato e prezzi del piano/region reali |
| OPS-15 | Rolling deploy, readiness e drain | CODE/HYP | medio | version skew, compatibilità, no success falso |
| OPS-16 | Fair scheduling/degraded service | EXT/HYP | medio-alto | solo con overload dimostrato e policy approvata |
| OPS-17 | HA/replica/servizi isolati | OPEN/HYP | alto | necessità misurata, recovery e garanzie coerenza |

### 10.12 Fonti interne e fonti primarie esterne

**Codice e documenti interni, base URL immutabile:** `https://github.com/MattiaRubino/dante/blob/0f2a156be88bf693781c655983fa530995ac6a52/`.

- `infra/compose/local.yaml` (115 righe), `infra/compose/postgres-recovery.override.yaml`, `infra/local/postgres/Dockerfile`, `infra/observability/README.md`, `infra/observability/alloy/config.alloy` (20–110, 180–279).
- `apps/backend/src/dante/platform/config/observability.py` (100 righe); `platform/observability/middleware.py` (125), `metrics.py` (strumenti HTTP/Auth/DB), `database.py` (hook SQLAlchemy), `runtime.py` (35–140, 164–229), relativi a `apps/backend/src/dante/`.
- `docs/architecture/observability-runtime-contract.md` (206–312, fonti e prove nella sezione 11); `docs/architecture/access-auth-security-contract.md`; `docs/architecture/physical-benchmark-specification.md` (hard gates e evidence contract); `docs/architecture/durable-execution-benchmark.md`.
- `.github/workflows/backend-ci.yml`, `frontend-ci.yml`, `dependency-review.yml`; `tooling/verify-all-current-tests-local.sh`; `tooling/testing/run_parallel_gate.py` (275–527, coverage/scheduler/retry); `tooling/testing/run_real_stack_playwright.py` (inventory, JUnit, artefatti). I file lunghi sono stati consultati nei passaggi pertinenti, non riletti integralmente; verifica live e HEAD dopo questa revisione rimangono aperti.

**Bibliografia di studio 06:** URL consultati il 15/12/2026, documentazione delle versioni pertinenti, non confronto di costi commerciali. Non tutte le funzionalità citate sono già presenti in DANTE.

O1. Amazon Builders' Library, [Timeouts, retries and backoff with jitter](https://aws.amazon.com/it/builders-library/timeouts-retries-and-backoff-with-jitter/).  
O2. Amazon Builders' Library, [Avoiding insurmountable queue backlogs](https://aws.amazon.com/it/builders-library/avoiding-insurmountable-queue-backlogs/).  
O3. Google SRE, [Addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/).  
O4. Google SRE, [Handling overload](https://sre.google/sre-book/handling-overload/).  
O5. Grafana k6, [Open vs closed models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/), [Dropped iterations](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/dropped-iterations/), [Constant arrival rate](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/constant-arrival-rate/).  
O6. Google SRE Workbook, [Implementing SLOs](https://sre.google/workbook/implementing-slos/).  
O7. Google SRE Workbook, [Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/).  
O8. OpenTelemetry, [Sampling](https://opentelemetry.io/docs/concepts/sampling/), [Tracing SDK](https://opentelemetry.io/docs/specs/otel/trace/sdk/).  
O9. OpenTelemetry, [Metrics SDK](https://opentelemetry.io/docs/specs/otel/metrics/sdk/), [Cardinality limits practical guide 2026](https://opentelemetry.io/blog/2026/cardinality-limits-in-opentelemetry/).  
O10. OpenTelemetry, [Security](https://opentelemetry.io/docs/security/).  
O11. Linux kernel, [Pressure Stall Information](https://docs.kernel.org/7.3/accounting/psi.html), [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html). La versione kernel WSL deve essere verificata; non assumere supporto della versione documentata.  
O12. Brendan Gregg, [USE method](https://www.brendangregg.com/usemethod.html).  
O13. Linux kernel, [eBPF verifier](https://docs.kernel.org/bpf/verifier.html), [tracepoint analysis](https://docs.kernel.org/trace/tracepoint-analysis.html).  
O14. AWS Well-Architected, [REL05-BP03: control and limit retry calls](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html).  
O15. PostgreSQL 18, [Monitoring statistics](https://www.postgresql.org/docs/18/monitoring-stats.html), [pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html).  
O16. Docker, [Resource constraints](https://docs.docker.com/engine/containers/resource_constraints), [Engine security](https://docs.docker.com/engine/security/), [Rootless](https://docs.docker.com/engine/security/rootless/).  
O17. Docker, [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/), [Optimize build cache](https://docs.docker.com/build/cache/optimize/).  
O18. GitHub, [Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use?learn=getting_started&learnProduct=Actions), [OpenID Connect reference](https://docs.github.com/en/actions/reference/security/oidc).  
O19. GitHub, [Artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).  
O20. [SLSA specification 1.2](https://slsa.dev/spec/v1.2/) — approved, Source/Build track.  
O21. OWASP, [API Security Top 10](https://api-security.owasp.org/), [Unrestricted resource consumption](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/).  
O22. OWASP, [REST assessment cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Assessment_Cheat_Sheet.html).  
O23. PostgreSQL 18, [Continuous archiving and PITR](https://www.postgresql.org/docs/18/continuous-archiving.html).  
O24. [pgBackRest user guide](https://pgbackrest.org/user-guide.html).  
O25. Dropbox Engineering, [Keeping sync fast with automated performance regression detection](https://dropbox.tech/infrastructure/keeping-sync-fast-with-automated-performance-regression-detectio).  
O26. Dropbox Engineering, [Testing sync at Dropbox](https://dropbox.tech/infrastructure/-testing-our-new-sync-engine).  
O27. Playwright, [Trace viewer](https://playwright.dev/docs/trace-viewer).

**Limiti:** non è penetration test, audit completo delle CI/ruleset/deployment/segreti, profiling eBPF sul PC, benchmark load di DANTE, né recovery realmente eseguito. EXP-05 è un modello isolato; le soglie sono illustrative. Il prossimo passaggio è audit trasversale e mappa delle dipendenze candidate, incrociando i risultati effettivi B15.0 e verificando bibliografia e versione corrente del codice. Non usare Deep Research #2 automaticamente.

---

## 11. Registro delle candidate e protocollo sperimentale

**Non è una roadmap approvata.** Ogni ID è stabile; aggiornare stato/evidenza dopo B15.0. Per ciascuna tecnica conservare problema, prerequisiti, risultato, costo, rischi, fallback, test e decisione.

| ID | Candidata | Evidenza | Costo indicativo | Prova successiva |
|---|---|---|---|---|
| FE-01 | Scan occupate corsie + rank gruppo | CODE/EXP-01 | basso | TS differential + runtime |
| FE-02 | Indicizzare Activity/sessioni e nearest min | CODE | basso-medio | test tie/DST/benchmark |
| FE-03 | Batch misure card | CODE | medio | React commits/layout |
| FE-04 | Structural sharing e selectors | HYP | medio | referential stability e render |
| FE-05 | Timer isolati e scheduler | CODE/HYP | medio | clock/UI/LoAF |
| FE-06 | Virtualizzazione card + overscan | HYP | medio-alto | focus, overlay, drag, scroll anchor |
| FE-07 | Incremental geometry | HYP | alto | equivalenza su old/new overlap e week |
| FE-08 | React Compiler | CODE assente config | medio | build A/B |
| FE-09 | CSS containment/observer | HYP | basso-medio | layout/overlay/a11y |
| FE-10 | Formatter/typed buffers/minori | CODE/HYP | basso | allocation/CPU |
| FE-11 | Workers/WASM/GPU | HYP | alto | hotspot e costo crossing |
| NET-01–10 | Vedi §6.12 | CODE/HYP | variabile | esperimenti indicati |
| DB-01 | Piani SQL window | CODE | medio | EXPLAIN actual, buffers, loops |
| DB-02 | Set-based materializzazione | CODE/HYP | medio-alto | equivalenza/atomicità/idempotenza |
| DB-03 | Coverage per revisione | HYP | alto | no resurrezione, rinnovo e DST |
| DB-04–15 | Vedi §8.12: receipt, filtri temporali, batch, planner, indici, MVCC e projection | CODE/DOC/EXT/HYP/EXP-03 | variabile | Prove indicate; EXP-03 non è benchmark SQL |
| PY-01–12 | Vedi §7.12: pool, task, runtime, CPU, serializzazione, cancellation e auth | CODE/EXT/HYP/EXP-02 | variabile | prove indicate; EXP-02 solo sintetico |
| OBS-01 | Tracing causale e pool wait | CODE/HYP | medio | correlate interaction → SQL |
| SYNC-01 | Cache RAM/IndexedDB SWR | HYP | medio/alto | session isolation, stale/reopen |
| SYNC-02 | Delta cursor/CDC/read model | HYP/EXP-04 | alto | protocollo snapshot/tombstone |
| SYNC-03–14 | Vedi §9.12: eviction, preheat, coverage, outbox, conflitti, leader, trasporti, retention, PoC, provider, anti-entropy, sicurezza | CODE/DOC/EXT/HYP/EXP-04 | variabile | prove indicate; modello sintetico non benchmark |
| OPS-01 | Redis, servizi specializzati | OPEN | alto | solo con necessità dimostrata |
| OBS-02–05 | Sampling ingresso, SLI, pool wait e profiling | CODE/EXT/HYP | variabile | vedi §10.11 |
| OPS-02–17 | Carico, code, retry, risorse, gate, sicurezza, recovery, release e costi | CODE/DOC/EXT/HYP/EXP-05 | variabile | vedi §10.11; nessuna prova live DANTE |

Protocollo: una revisione per confronto; stesso fixture deterministico, macchina, browser, env e network; stratificare first access/cold/warm e normal/dense; campionamento e profiler overhead separati; test funzionale ed equivalenza prima del confronto prestazionale. Percentili con n sufficiente e intervalli/confidenza quando appropriato; non spacciare p99 di tre prove per statistica affidabile. Misure input→feedback, primo contenuto significativo, UI ready, server receive→commit, HTTP ack, reconciliation, projection stable, CPU/RSS/I/O/bytes/SQL count/locks/pool wait, DOM nodes/LoAF. 100 ms è obiettivo indicativo feedback locale, non SLO obbligatorio per ogni transazione. INP ≤200 ms al p75 è metrica web distinta. Per operazioni mutating, benchmark in DB usa e getta; `EXPLAIN ANALYZE` esegue davvero lo statement, non usarlo alla cieca su scritture reali. Confronti negativi vanno conservati.

## 12. Fonti e bibliografia

### 12.1 Codice interno (snapshot fissato)

Base URL per ogni percorso: `https://github.com/MattiaRubino/dante/blob/0f2a156be88bf693781c655983fa530995ac6a52/`.

- `apps/web/package.json`, `apps/backend/pyproject.toml`, `apps/mobile/package.json`, `apps/web/vite.config.ts`, `apps/web/src/main.tsx`, `packages/api-client/orval.config.ts`.
- `docs/architecture/system-overview.md`, `docs/architecture/observability-runtime-contract.md`, `docs/database/dictionary/scope.json`, `docs/ROADMAP.md`, `docs/workstreams/timeline-temporal-operational-roadmap.md`, `docs/workstreams/timeline-temporal-operational-map.md`, `docs/workstreams/timeline-temporal-operational-validation.md`.
- `apps/web/src/platform/api/web-fetch.ts`; `apps/web/src/features/temporal/` files `timeline-runtime-boundary.tsx` 189–423, `timeline-invalidation.ts`, `remote-organization.ts` 206–292, `activity-session-capability-cache.ts`, `remote-session-data-source.ts` 182–265, `remote-activity-edit-settings.ts` 704–707, `use-session-panel.ts` 88–196, `session-subject-controls.tsx` 125–192, `activity-planned-sessions-card-detail.tsx` 156–240, `session-objective.tsx`.
- `apps/web/src/features/home/ui/timeline/` files `timeline-organization.tsx` 130–168, `timeline-surface.tsx` 310–373, 428–469, 594–636, 691–878, `timeline-card-details.ts`, `timeline-day-stream.tsx` 189–280 e 576–730, `timeline-viewport-runtime.ts` 345–391 e 506–699, `timeline-session-reality.ts` 186–296, `model/timeline-density.ts` 68–232, `model/timeline-layout.ts` 12–120, `model/timeline-policy.ts`.
- `apps/web/src/features/home/ui/context-rail/context-rail.tsx`, `context-rail-work-data-source.ts`, `activity-review-card.tsx` (nella stessa cartella).
- `apps/backend/src/dante/modules/temporal/` files `application.py` 541–1044, `api.py` 1307–1372, `occurrence.py` 490–548, 721–841, 1002–1205, `routine_occurrence_materialization.py` 1017–1108, `occurrence_api.py` 675–700, `activity_edit_snapshot_api.py` 145–259, `session_panel_api.py` 301–397, `resolution_queue_api.py` 300–347.
- `apps/backend/src/dante/context/dependencies.py`, `context/service.py`, `platform/database/runtime.py`, `platform/observability/database.py`, `platform/observability/middleware.py`, `platform/observability/metrics.py`, `platform/observability/runtime.py` (percorsi relativi a `apps/backend/src/dante/`).
- `infra/local/postgres/Dockerfile`, `tooling/observability/check-web-bundle.mjs`, `packages/time/src/index.ts`.

### 12.2 Fonti esterne recuperate (selezione)

I capitoli 03–06 contengono inoltre i rispettivi registri di fonti con URL portabili; i riferimenti di studio 06 sono in §10.12.

F1. Figma, [Improving performance in the layers panel](https://www.figma.com/blog/improving-performance-in-the-layers-panel/) (11 giugno 2026).  
F2. V8, [Fast properties](https://v8.dev/blog/fast-properties).  
F3. V8, [Elements kinds](https://v8.dev/blog/elements-kinds).  
F4. V8, [JSON.stringify optimization](https://v8.dev/blog/json-stringify) (2025).  
F5. React, [useSyncExternalStore](https://react.dev/reference/react/useSyncExternalStore).  
F6. React, [startTransition](https://react.dev/reference/react/startTransition).  
F7. React, [Performance tracks](https://it.react.dev/reference/dev-tools/react-performance-tracks).  
N1. TanStack Query, [Important defaults](https://tanstack.com/query/latest/docs/framework/react/guides/important-defaults).  
N2. TanStack Query, [Render optimizations](https://tanstack.com/query/latest/docs/framework/react/guides/render-optimizations).  
N3. TanStack Query, [Query invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation?from=reactQueryV3), [Query keys](https://github.com/TanStack/query/blob/main/docs/framework/react/guides/query-keys.md), [Query cancellation](https://github.com/TanStack/query/blob/main/docs/framework/react/guides/query-cancellation.md), [Query reference](https://tanstack.com/query/latest/docs/framework/react/reference/classes/Query).  
N4. IETF, [RFC 9111 HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html) (2022).  
N5. IETF, [RFC 9110 HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) (2022).  
N6. IETF, [RFC 9218 HTTP Prioritization](https://www.rfc-editor.org/rfc/rfc9218.html), [RFC 9113 HTTP/2](https://www.rfc-editor.org/info/rfc9113/) (2022).  
N7. GitHub Engineering, [From latency to instant: modernizing GitHub Issues navigation performance](https://blog.github.com/engineering/architecture-optimization/from-latency-to-instant-modernizing-github-issues-navigation-performance/) (14 maggio 2026).  
N8. GraphQL, [Performance](https://graphql.org/learn/performance/), [Solving N+1 with DataLoader](https://www.graphql-js.org/docs/n1-dataloader/).  
N9. Amazon, [Timeouts, retries and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter?trk=public_post_comment-text).  
N10. Linear, [Rebuilding Linear’s delta sync read path](https://linear.app/now/rebuilding-delta-sync-read-path) (2026): metadata scan, late enrichment, indice derivato, CDC e fallback/head autorevole; da studiare nel blocco 05, non da replicare ora.  
N11. MDN, [Request.cache](https://developer.mozilla.org/en-US/docs/Web/API/Request/cache).

Altri riferimenti della ricognizione precedente e del report da recuperare puntualmente: Notion SQLite/OPFS e offline/rich-text, Slack client trace e cold/warm, Dropbox Nucleus e Apogee, Google Calendar sync, Microsoft Graph delta, Todoist Sync, MDN LoAF/ResizeObserver/containment/scheduler, PostgreSQL 18 EXPLAIN e release notes, SQLite OPFS, Automerge/Yjs, Expo/React Native e OR-Tools. Non dichiarare verificata integralmente la bibliografia dell'appendice: gli identificativi non sono URL portabili.

## 13. Checkpoint e prosecuzione

**Changelog v0.7:** audit integrità e riproducibilità, aggiornamento evidenze B15.0, 84 ID originali consolidati, 18 GAP, EXP-06a/b e crosswalk bibliografico. Il punto di ripresa corrente è §14.9; le versioni e istruzioni precedenti sono storico.

**Changelog v0.6:** aggiunto blocco 06 (27 gruppi di riferimenti primari, 20 candidate OPS/OBS, EXP-05: modello discreto open/closed, ammissione limitata e timer jitter). Conservati tutti gli studi e gli esperimenti precedenti, corretti indice e riferimento alla bibliografia. Nessuna modifica al repository; audit trasversale ancora aperto.

**Changelog v0.5:** aggiunto blocco 05, 22 gruppi di fonti, registro SYNC-01–14 e EXP-04 (modello SQLite transazionale con fault injection, controesempi commit order/merge). Nessun cambiamento del repository o nuova Deep Research.

**Changelog v0.4:** aggiunto blocco 04 con ricognizione mirata del Dictionary, SQL Timeline e migrazioni storiche; 23 gruppi di fonti PG, EXP-03a/b (receipt cardinality e timezone predicate), DB-01–15 e draft psql read-only non eseguito. Nessuna modifica GitHub, nessun DB live, Deep Research #2 non utilizzata.

**Changelog v0.3:** aggiunto blocco 03 con riscontri backend a SHA fissato, 18 gruppi di fonti primarie, EXP-02 (modello pool e fan-out), registro PY-01–12. Originale Deep Research invariato; nessun commit GitHub, nessuna nuova Deep Research, nessuna misura WSL.

| Blocco | Stato al 15/12/2026 |
|---|---|
| Ricognizione iniziale | Percorsi principali e stack esaminati; non audit totale monorepo |
| Deep Research #1 | Conservata, audit qualitativo e correzioni registrate |
| 01 Frontend/browser/algoritmi | Primo approfondimento completo; EXP-01 riproducibile; fonti e benchmark da estendere |
| 02 Networking/API/state/cache | Primo approfondimento completato; test NET-01–10 ancora proposte |
| 03 Backend Python e concorrenza | Primo approfondimento completato; EXP-02a/b riproducibile; PY-01–12 da verificare su DANTE |
| 04 PostgreSQL e persistenza | Primo approfondimento completato; EXP-03a/b sintetici, DB-01–15; piani SQL e diagnostica reale ancora da validare |
| 05 Sync e architetture avanzate | Primo approfondimento completato; EXP-04, SYNC-01–14; PoC reali non eseguiti |
| 06 Infrastruttura/sicurezza/qualità | Primo approfondimento completato; EXP-05, OPS-02–17/OBS-02–05; prove carico, recovery e sicurezza live non eseguite |
| Audit trasversale | Completato nel perimetro §14; bibliografia puntuale e ricerca gap ancora aperte |
| Deep Research #2 | Riserva, non usata |

**Ripresa per altra chat:** leggere questo dossier e il report originale; non ripartire da una panoramica. I sei blocchi hanno completato un primo approfondimento. Effettuare ora audit trasversale: controllare integrità e riferimenti del dossier, fonti esterne e condizioni delle evidenze, consolidare le candidate sovrapposte senza perdere ID e prerequisiti; mappa applicabilità con rischio/costo, dipendenze, test di equivalenza, B15.1/3/4 o rinvio strategico, metriche attese e criterio di arresto. Verificare gap bibliografici e aree ancora superficiali (compresi mobile, AI, ricerca e solver); espandere soltanto quando utile. Distinguere esperimenti sintetici da misure B15.0 e priorità ipotetiche da quelle confermate. Non dichiarare completo un audit del codice o della bibliografia senza prove. Non intervenire sul branch operativo; usare solo letture GitHub. Verificare HEAD e confrontare nuovi cambi prima di applicare qualsiasi proposta. Conservare esperimenti falsificati e decisioni. Quando l'utente fornisce il JSON B15.0, incrociarlo con la matrice senza assumere che le misure confermino tutte le ipotesi. La chat operativa rimane responsabile di codice, gate e roadmap. Non consumare seconda Deep Research senza decisione dell'utente.

---

## 14. Studio 07 — Audit trasversale, lacune e aggiornamento delle evidenze

**Data:** 15 dicembre 2026. **Stato:** audit documentale e riproducibilità completati nel perimetro descritto; gap scan comparativo iniziale, non certificazione esaustiva delle fonti o del repository. Nessuna Deep Research aggiuntiva. Nessun intervento GitHub. I capitoli 1–13 conservano il contesto storico e lo snapshot originario `0f2a156be`; questo capitolo aggiorna esplicitamente le evidenze senza trasformare le ipotesi precedenti in risultati. HEAD osservato durante l'audit: `ed69b12118f4742822682d07c1cda4bee274b95e` (14:23:41 UTC). B15.0 chiuso con limiti di campionamento; B15.1 in corso nell'altra chat. Per l'implementazione vale sempre il live handoff, non il presente studio.

### 14.1 Audit d'integrità e riproducibilità

Controllati gli archivi v0.2–v0.6: 4, 7, 11, 14, 17 file. Tutti `ZipFile.testzip()` senza errori. In ogni passaggio i file preesistenti sono byte-identici, salvo il documento cumulativo intenzionalmente aggiornato. L'originale ricevuto `deep-research-report.md` coincide con `deep-research-report-original.md` (SHA-256 `b26041bec25b298220d6f975cd135f13f5e9a739fb2b51641b8b0c9aacd966b3`), integralmente incluso nell'appendice. Il documento v0.6 ha 35.947 parole con conteggio per whitespace. Il capitolo backend autonomo differisce dalla versione incorporata soltanto per la correzione di un riferimento interno di sezione (§9.1 → §12.1); gli altri tre capitoli autonomi sono presenti senza modifiche. I primi due approfondimenti sono contenuti nel dossier, non file autonomi separati. Nessuna perdita rilevata nel confronto delle versioni; ciò non prova completezza rispetto a ogni messaggio storico.

Cinque script eseguiti di nuovo su copie isolate con CPython 3.13.5. EXP-01, EXP-03, EXP-04, EXP-05: JSON decodificati identici ai risultati archiviati. EXP-02: tutti gli assert passano e la tabella di acquisizione del pool coincide; allocazioni e tempi sono variabili. Nuove mediane tracemalloc: 14.865.116 byte contro 13.528 byte, non confronto RSS o runtime DANTE. Conservati i JSON del nuovo run separatamente; non sostituire i risultati storici. Nessun OR-Tools, PostgreSQL, Chromium o stack DANTE eseguito per questo audit. La prova su timezone conserva il controesempio storico e non autorizza modifica dei predicati SQL. EXP-05 è un modello di coda, non capacità produttiva; includere rifiuti, errori e campioni mancanti. Non dedurre speedup applicativo dal numero di visite o allocazioni.

Audit del mandato: i sei studi coprono profondamente i percorsi critici esaminati, con 84 ID univoci nel registro (FE 11, NET 10, PY 12, DB 15, SYNC 14, OPS 17, OBS 5). Non sono 84 tecnologie indipendenti né 84 modifiche da realizzare. Le schede complete a 17 campi nel report originale sono dieci famiglie, non schede individuali di ogni tecnica. Fonti portabili e prove sono molto migliorate, ma rimangono lacune: meccanismi di startup e ciclo di vita, moduli mobile/AI/Search/Solver, tecniche industriali di gestione della complessità e accessibilità, graph lifecycle deletion, confronto operativo con workload longitudinali. Niente valutazione quantitativa universale di beneficio/costi senza misure. Gli ID del dossier sono locali allo studio: non confondere OBS-02 ecc. con omonimi contratti del repository.

### 14.2 Aggiornamento B15 — evidenza riportata dal registro operativo, non audit del JSON grezzo

Fonti al nuovo HEAD: [live ledger](https://github.com/MattiaRubino/dante/blob/ed69b12118f4742822682d07c1cda4bee274b95e/docs/workstreams/timeline-temporal-operational-map.md#L1-L224), [handoff](https://github.com/MattiaRubino/dante/blob/ed69b12118f4742822682d07c1cda4bee274b95e/docs/workstreams/timeline-temporal-operational-handoff.md#L1-L21), [roadmap e procedura di misura](https://github.com/MattiaRubino/dante/blob/ed69b12118f4742822682d07c1cda4bee274b95e/docs/workstreams/timeline-temporal-operational-roadmap.md#L1-L100). Baseline schema 2: `TIMELINE_BASELINE(1).json`, SHA-256 dichiarato `ca0a9901fb8d3312d3a62c58c7295c6e8668097e3973a3673a07e8f5428e2c4d`; revisione `bd3515e9ff50e20d9e73feb0f40324f745f7f047`. Sei journeys Playwright PASS, collector exit 2 per gap della prima Home del move. JSON non disponibile in questo studio: hash e aggregazioni sono riportati dal ledger, non ricalcolati qui. Mediana Home DOM 1678 ms (82/85), p95 2491 ms; first 1613 ms (5/6), subsequent 1696 ms (77/79). FCP mediano 156 ms (83 visite), non readiness. Move 1533 ms (n=1), PUT 96 ms, letture successive fino a +1524 ms. Inspector Timeline 26 ms (n=17), rail 685 ms (n=3); Edit 231 ms (n=10), conferma obiettivi 136 ms (n=6), day header 27 ms (n=4). Play/Pause/Resume 71.5–75.1 ms DOM singoli campioni. Non è INP. Secondo frame stima rendering, non prova del paint. Host CPU e picco memoria non misurati; finestre interrotte escluse dalle durate, non zero. Creazioni prive di secondo frame non sostituibili con altri campioni. I due run sono sostanzialmente lo stesso prodotto con revisioni del collector, non A/B di ottimizzazione.

| Riscontro | Collegamento candidate | Conseguenza |
|---|---|---|
| 78/82 Home, due GET stesso window prima di ready; mediana 739 ms first-response→readiness in quel subset | NET-04, DB-01, DB-03, NET-02 | Misurare critical path e lavoro necessario; non eliminare checkpoint/proiezioni accettate |
| 2.468 GET organizzazione; ogni target duplicato entro 25 ms in 83 navigazioni | NET-01, DB-06 | Condivisione in-flight e snapshot prima di introdurre nuova infrastruttura |
| 2.889 GET Sessioni, 512 sovrapposizioni stesso URL/doc, A01 2.435 GET su 147 URL distinti | NET-05, NET-02, NET-09 | Separare coalescing, cambi revisioni e invalidazioni; stesso URL non significa stesso stato |
| 195/287 window GET con 2xx e timing; mediana 1076 ms, p95 2028 ms | DB-01, OBS-01, DB-06/07/08 | Profilare actual plan, funzione, buffer e pool; conservare denominatori |
| 134.255 chiamate DB; 443.12 s cumulativi, top 3 81%: window 228.56s/295, unstarted queue 67.89s/150, Session inputs 62.64s/135 | DB-01, DB-06, DB-13, PY-09, OBS-04 | Specificare i tre piani. Somma tempi concorrenti e setup ≠ wall time e ≠ costo click |
| Serie Activity DELETE 12.60 s (precedente 12.63 s), Event serie 286 ms; single 150/69 ms (n=1 per tipo) | GAP-01 | Analisi specifica lifecycle graph: l'ordine di grandezza non dimostra causalità |
| 48 long tasks (max 91ms); heap finale 14.4–72.5 MiB | FE/OBS | Non dedurre assenza di jank o leak; misurare frame/allocazioni indipendentemente |

B15.1 ha già riprodotto late responses su Inspector, Sessioni e planning; il commit `ed69b121` protegge reads superseded e identità. Il ledger registra 1.164 test Web/148 file, typecheck e controlli scoped; real browser, PG e full gate NON eseguiti per quel cambiamento. Non chiamare quei bug aperti indiscriminatamente né qualificare il branch. Handoff specifica audit prossimo su all-day/details e capability cache. Non duplicare il lavoro di quella chat. Il codice `activity-session-capability-cache.ts` al nuovo HEAD conserva ancora cleanup incondizionato sulla chiave; EXP-06b sotto riproduce il meccanismo isolato. `temporal-occurrence-inventory-fence.ts` conserva già una coda same-tab e una lease per l'intero review umano; non proporre parallelismo o prefetch con scritture che ne aggirino l'ordine. La lease non è DB lock e non sostituisce CAS server. DANTE ha già un piano di benchmark per B15.3: non creare un secondo runner concorrente. Tutti i cambiamenti di cache, batching e perf restano per B15.3, bug di ordering/lifecycle per B15.1, sicurezza per B15.4, e le evoluzioni rinviate fuori dal freeze.

### 14.3 Consolidamento delle candidate: famiglie di lavoro, dipendenze e criterio d'arresto

Il file `candidate-register-v0.7.csv` conserva le 84 righe canoniche, la famiglia assegnata e il testo delle prove originarie. La classificazione è una proposta di ricerca; ogni ID conserva il proprio significato. L'assegnazione singola serve a evitare doppio conteggio, non nega dipendenze incrociate. Non sommare benefici stimati di tecniche che eliminano lo stesso lavoro.

| Famiglia | Sequenza e prerequisiti | Gate e arresto |
|---|---|---|
| F01 Stato condiviso / lifecycle | NET-01/05/09, FE-04: chiavi e scope/epoch, ordering, dedupe, selector; prima correttezza, poi misure | Interleaving, logout, unmount, write in corso, failure retry; stop se perdita freshness o hit inutili |
| F02 Critical path / proiezioni UI | NET-02/03/04/07/08/10, SYNC-04: snapshot e change-set conservativo, route preload read-only, narrow payload | UI visibile, conferma e stabilizzazione separati; guardie complete; no speculative write |
| F03 SQL read path | DB-01/05/06/07/08/10/13/14: misura tre famiglie; pushdown/ruoli batch; poi indici/projection | Actual loops, shared/temp blocks, serializzazione, equivalenza temporale, ACL; non ottimizzare con costi scrittura sproporzionati |
| F04 Ricorrenze e lifecycle | DB-02/03/04, PY-11, GAP-01: coverage e receipts, materializzazione e graph deletion | Stessa semantica/fatti/receipt, lock order, no resurrezione; test storia/protezioni; niente retention arbitraria |
| F05 Frontend hot path | FE-01/02/03/05/06/07/08/09/10/11: algoritmi, index/measure, frame e JS; poi virtualizer/compiler/worker | TS differential, geometria/drag/keyboard/overlay, LoAF/CPU; stop su regressioni o beneficio sotto rumore |
| F06 Backend runtime e capacità | PY-01/02/04/05/06/07/08/09/10/12, OPS-03/04/05/16, NET-06: pool wait e deadline, riduzione lavoro, isolamento | Load e fault tests, no indebolimento Auth e commit, nessuna saturazione nascosta; k dal budget reale |
| F07 Osservabilità e benchmarking | PY-03, OBS-01/03/04/05, OPS-02/06/07/14: unificare critical path/pool metric, fingerprint, open load, cost | Correlazione sample, denominatore, overhead, ripetizioni, controlli qualità; non promuovere risultato sintetico |
| F08 Database/operations | DB-09/11/12/15, OPS-01/08/12/13/15/17: manutenzione, deployment, backup, topology | Prove recovery/scale, configurazione effettiva; evitare replica/Redis se non necessaria |
| F09 Sicurezza | OBS-02, OPS-09/10/11, SYNC-14: ingress e sampling, supply chain, revoca | Nessuna perdita ACL/segreti, test cross-account, audit eccezioni; gate B15.4 |
| F10 Strategico sync | SYNC-01/02/03/05/06/07/08/09/10/11/12/13: L1 prima di L2, cursori e membership, PoC offline | Convergenza e freshness, replica non canonica, scope/retention, nuova decisione fuori freeze |

Priorità provvisoria evidenziata dalla baseline: F01/F02/F03 e GAP-01, più F07 come prerequisito. F04 se checkpoint/WAL mostrano lavoro evitabile, F05 dopo misura del calcolo, F06 quando correlazioni pool/CPU lo richiedono. F08/F09 secondo B15.4, F10 strategico. I gruppi non equivalgono a tranche di implementazione autorizzate. Nessun p95 di prodotto viene promesso. Separare fix semantici da ottimizzazioni e conservare equivalenza, stato dell'esperimento, fallback e revisione.

### 14.4 Correzioni/qualificazioni trasversali

1. Il vecchio checkpoint §13 e l'introduzione v0.6 descrivono il punto di ripresa precedente; ora vale §14.2. Non riscrivere il contesto storico o sostituire l'appendice.
2. Il pool starvation non richiede necessariamente parallelismo interno a una sola richiesta: più richieste concorrenti sul percorso sequenziale possono trattenere connessioni esterne. Il rischio va provato, non dedotto come incidente di produzione. Il handoff storico documenta saturazione test harness 5+5, non prova della stessa causa. Concorrenza per risorsa, non semplicemente `Semaphore(8)`.
3. Cache condivisa non autorizza snapshot stale o riuso attraverso mutazioni, account o revoche; `no-store` è il contratto attuale, non rimuoverlo per benchmark. L'eventualità di bfcache non deve far riapparire dati privati dopo logout. La correzione NET-09 non certifica lifecycle.
4. Il costo di una query non si deduce dal numero di funzioni `LATERAL`, né il filtro tardi nel testo garantisce esecuzione tardi nel piano. Verificare DEFINER, CTE, scope e actual plan al DB migrato. SQL diagnostica read-only resta DRAFT, non eseguito; non elevare ACL, non esportare query/row/identity.
5. La proposta di L1 cache, delta e read model persistente non sono alternative equivalenti, sono livelli di complessità. Current-state pointer DANTE è già presente. Preservare i confini semantici e i contratti di autorizzazione. La sintassi di URL/ID non è un watermark dei commit.
6. Data del report non prova attualità di ogni libreria. Non proporre aggiornamenti soltanto perché esiste una versione più recente. Il confronto mobile di seguito aggiorna uno scenario in evoluzione; nessuna decisione di stack.
7. Audit fonti: 157 stringhe URL distinte estratte prima dell'appendice (inclusi link interni, non numero di paper); 77 ID originari in 116 gruppi di citazione, non URL. I due slug Dropbox apparentemente anomali sono stati aperti e corrispondono davvero ai rispettivi articoli: NON correggerli a intuito. `source-crosswalk-v0.7.md` collega le 24 famiglie bibliografiche ai registri esistenti o a fonti nuove; non ricostruisce artificiosamente il mapping esatto degli ID. Non tutti i singoli URL sono stati riaperti. È necessario mantenere un registro claim→fonte verificata prima di una pubblicazione definitiva.

### 14.5 Nuove evidenze industriali: ciò che era poco trattato

**Meta/Facebook, 2020 — code/data entrypoints e loading tiers (GAP-02).** Lo studio [Tech stack rebuild](https://engineering.fb.com/2020/05/08/web/facebook-redesign/) descrive tre livelli di caricamento: struttura iniziale, parte visibile/interattiva, lavoro successivo. Soprattutto, i piccoli entrypoint descrivono le dipendenze dati prima che venga caricato il componente lazy. Questo evita la cascata chunk→mount→GET. DANTE ha code splitting TanStack Router; `_app.home.tsx` al nuovo HEAD dichiara il componente e validateSearch, senza loader in quel file; i fetch Timeline sono legati al runtime. Non equivale a prova che ogni route abbia una waterfall. Misurare manifest import/dependency, network waterfall e paint; valutare anticipazione del fetch di soli dati accettati quando route/auth scope sono pronti, non dei POST checkpoint. Separare entrypoint UI, dati read-only, bootstrap canonico dopo navigazione reale. Le query REST possono seguire il principio senza adottare Relay/GraphQL. `@defer/@stream` è un esempio della specifica implementazione del 2020, non un requisito. Criterio: TTFB/waterfall e JS coverage a cache calda/fredda, stesso auth e zero write speculative.

**Browser lifecycle e hint (GAP-03/04/05).** [bfcache](https://web.dev/articles/bfcache) conserva un documento con memoria JS, non una cache HTTP; `pageshow.persisted` e `NotRestoredReasons` aiutano a misurare restore. DANTE non deve riprendere clock/scope/cached response obsoleti. Test back dopo logout, cambio account, freeze e ripresa, revoca, edit in corso; nessuna rimozione generalizzata di `no-store`. [Speculation Rules](https://developer.chrome.com/docs/web-platform/implementing-speculation-rules) permette prefetch/prerender documenti: beneficio su navigazioni reali, non automaticamente route SPA interne. Prerender può eseguire JS prima dell'attivazione, perciò checkpoint/mutazioni/autenticazione non vanno anticipati. [103 Early Hints](https://developer.chrome.com/docs/web-platform/early-hints/) anticipa risorse statiche prima dell'HTML; useful solo se attesa documentale o discovery asset è un collo; evitare prioritizzazione errata, dipende da proxy/CDN e browser. [Server-Timing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Server-Timing) può esporre durate bounded alla diagnostica browser senza sincronizzare orologi. Usare preferibilmente fixture locale, solo nomi fissi e durate consentite, no SQL/identity/lock keys; distinguere durata misurata e time-to-wire. Integrare con OBS-01/04 non nuova telemetria parallela. Testa l'overhead e leakage; non abilitare indiscriminatamente in prod.

**Discord mobile — recycling, prewarmed pools e lazy inflation (GAP-06).** [Supercharging Discord Mobile](https://discord.com/blog/supercharging-discord-mobile-our-journey-to-a-faster-app) documenta ottimizzazioni della lista chat nativa: recycling di tipi componenti, creazione differita, misura più efficiente, riscaldamento pool prima dell'apertura. Per la loro lista chat riporta fino al 60% di riduzione slow frames e ~12% meno memoria; non proiezioni DANTE. In liste diverse il team è tornato a FastList per evitare blanking su Android economici, pur mantenendo FlashList dove le altezze sono difficili da precalcolare. La lezione è scegliere per profilo dei dati, non per slogan. DANTE Web ricicla giorni; il mobile è fondazione Expo/RN, non si è dimostrata implementazione delle stesse liste. Per il futuro confrontare FlatList/FlashList v2/recycler nativo e componenti specializzati su sessioni/cronologia; test state reset, focus, accessibilità, altezze dinamiche, scroll anchoring, no contaminazione del precedente item, jank e memoria su device entry-level. Prewarming bounded solo se hit misurato e senza avviare effetti canonici.

**Google Calendar su Android — profili di compilazione (GAP-07).** Il [case study Android](https://developer.android.com/topic/performance/baselineprofiles/case-study-android-calendar) riporta circa 20% di miglioramento startup e 50% di riduzione frame lenti/congelati dopo Baseline Profiles. È un caso diretto di calendario, in cui il team ha ottimizzato i percorsi critici di apertura schedule/month, con Macrobenchmark e release controllate. [Baseline Profiles](https://developer.android.com/topic/performance/baselineprofiles/overview) precompilano codice ART dei percorsi registrati, non tutto JS Hermes o ogni richiesta di rete. Distinguere startup profiles DEX layout e Baseline Profiles. DANTE mobile dichiara Expo57/RN0.86.2; manifest da solo non prova integrazione Gradle/ART. Applicabilità futura: app installabile reale, release APK, cold/warm/hot, profilo delle journeys e device fisico; misurare jank/tempo e non forzare un nuovo stack.

**Shopify 2025→2026 e Discord 2026 — decisioni mobile non statiche (GAP-08).** [FlashList v2](https://shopify.engineering/flashlist-v2) è nata per sfruttare la New Architecture; [documentazione recycling](https://shopify.github.io/flash-list/docs/recycling/) esplicita necessità di gestire stato al riciclo. Ma il 10/09/2026 [Shopify ha annunciato ritorno a Swift/Kotlin](https://shopify.engineering/back-to-native), motivandolo con costi di sviluppo/parità cambiati dagli agenti e accesso nativo alle piattaforme. Non afferma RN intrinsecamente lento; mantiene transizione dei progetti OSS e dichiara ricerca di stewardship FlashList. [Discord 25/09/2026](https://discord.com/blog/discord-update-september-25-2026) invece dichiara upgrade RN0.81→0.86 con ~5% meno CPU media e ~5% avvio più veloce. Conclusione non binaria: RN rimane candidato corrente; valutare comparti nativi se profilati, costi build/QA e manutenzione reale con due piattaforme. iOS [MetricKit](https://developer.apple.com/documentation/MetricKit) e Android Macrobenchmark/Perfetto completano osservabilità mobile; energia/background/lifecycle OS sono vincoli, non timer continui. Nessuna prova per migrazione DANTE, né bisogno di consumare Deep Research.

**GitHub Blackbird e OpenSearch — indici specializzati e ranking (GAP-09/10/11).** [GitHub Engineering, 06/02/2023](https://github.blog/engineering/architecture-optimization/the-technology-behind-githubs-new-code-search/) spiega come esigenze specifiche di ricerca codice e scala giustifichino Rust e indici n-gram; i token da query sono usati per selezionare candidati, non si scandiscono tutti i file. Per LifeOS distinguere exact ID, prefix title, substring/fuzzy, testo naturale, semantico, storico e strutturato. PostgreSQL [text search](https://www.postgresql.org/docs/18/textsearch-indexes.html), [pg_trgm](https://www.postgresql.org/docs/18/pgtrgm.html), pgvector sono già scelti/compresi nei contratti. `SearchApplication` al vecchio SHA verifica registry, eligibility, owner scopes, bounds e query port: non è prova di tutte le implementazioni di ranking. GIN per termini, GiST/GIN trgm secondo pattern, normalizzazione lingua/accenti, aggiornamento per revisioni, late fetch dello snippet, query cancel e top-k, exact ground truth; non confondere un match fuzzy con identità. [OpenSearch RRF](https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/rrf/) combina ranking (somma di 1/(k+rank) per lista), non score eterogenei direttamente. Test RRF vs weighted calibrated score con recall@k, MRR, nDCG e latency, query IT/EN. Applicare ACL prima/attraverso candidate generation e ranking, non far emergere count, faccette, priorità o timing da entità non ammesse. pgvector [v0.8.6](https://github.com/pgvector/pgvector/tree/v0.8.6) supporta HNSW/IVFFlat e iterative scan con filtri; ANN può restituire meno di k dopo filtro. Confrontare exact eligible subset vs ANN, recall e limiti di scansione, storage, reindex, delete/correction propagation. Quantizzazione/half precision soltanto con eval. Non introdurre search engine esterno: il contratto `search-observability-calendar-solver-boundaries.md` ha già scelto posture e invarianti; allineare implementation baseline AI/Search prima di nuove decisioni.

**AI (GAP-12/13).** Esiste già nel repository un ampio studio dedicato `docs/architecture/ai-production-engineering-state-of-the-art-2026.md` (2.277 righe) e `dante-ai-implementation-baseline-final.md` (1.613). Ho consultato indici/passaggi pertinenti, non riletto integralmente tutti i lavori AI: fast deterministic path, retrieval budget, routing dopo eligibility, egress, eval, controlled fallback e non-streaming per primo Ask sono già disciplinati. Non duplicare né sovrascrivere. [OpenAI latency optimization](https://developers.openai.com/api/docs/guides/latency-optimization), [prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching): riuso di prefisso compatibile può ridurre prefill; distinguere TTFT, token generation, retrieval/queue, tool latency, output validation, costo e qualità. Non riutilizzare risposta o contesto privato solo perché il prefisso è uguale; modello/provider e retention policy, cache namespace, source/revision, egress e revocation devono rispettare contratto; nessun aumento retention automatico. Strategie da valutare nel workstream AI: context packing deterministico, tool batching indipendente, prefix stability, prompt/output budget per task, first-token vs canonical result, caching della retrieval autorizzata, late rerank, early stopping con quality floor. Streaming non è attivo solo perché provider lo supporta; non contraddire primo Ask non-streaming. Il dossier precedente sottocopre questi temi, il repository no necessariamente. Collegare i documenti owning, non creare terza fonte di verità.

### 14.6 Nuovo riscontro concreto: solver deterministico specializzato (GAP-14, EXP-06a)

Al nuovo HEAD [plan_candidate_solver.py](https://github.com/MattiaRubino/dante/blob/ed69b12118f4742822682d07c1cda4bee274b95e/apps/backend/src/dante/modules/temporal/plan_candidate_solver.py) ha GRID_SIZE=97, CENTER_INDEX=48, MAX_SECONDS_PER_SOLVE=0.5. Input `allowed` ordinato, unico, già verificato e limitato al grid; limite 1–3. Il CP-SAT crea una singola variabile `position`, consente solo `allowed`, impone distance=abs(position−48), minimizza `97*distance+position`. Ripete solve, escludendo il risultato precedente. `plan_candidate.py` allo snapshot iniziale filtra il grid dei candidati e usa `asyncio.to_thread` sul selector; read-only proposal e fingerprint includono model/solver version, stati e candidati. Non sostituire la parte di validazione né generalizzare ai futuri scheduling con più variabili.

Prova matematica: se d(a)<d(b), il massimo vantaggio di b su posizione è 96, minore di 97; dunque score(a)<score(b). Se distanze uguali, decide la posizione più piccola. Ordine totale equivalente a `(abs(i-48), i)`. L'argmin ripetuto e l'ordinamento dei soli consentiti producono lo stesso top-k ottimo, o una scansione `48,47,49,46,50,...,0,96` con membership set. Quest'ultima ha costruzione O(n) e al massimo 97 controlli. La funzione sorted è O(n log n) ed è più semplice, sul grid fisso entrambe limitate. Non significa che CP-SAT sia inutile in generale: risolve problemi combinatori con vincoli realmente interdipendenti. Il solver attuale può restituire FEASIBLE, UNKNOWN, MODEL_INVALID e risultati parziali; il ranking esatto non emula questi stati né provenance/versione. Timeout 0.5 per solve, non misurazione di tempo effettivo; no speedup inventato. Eventuale modifica richiede aggiornamento del contratto/engine identity e fingerprint, prove su input invalidi, tie, expected-state recheck, output cardinality, error/status e call paths, A/B con OR-Tools reale, scelta esplicita del workstream. Tenere OR-Tools per i casi generali, eventualmente fast path con certificato di equivalenza.

EXP-06a `solver_rank_experiment.py`: 4.656 confronti di ordine fra tutte le coppie di indici e 21.159 verifiche top-k (2.048 sottoinsiemi di 11 posizioni ×3, 5.000 sottoinsiemi casuali del grid ×3, cinque casi limite ×3), zero divergenze tra argmin matematico iterato, sorting e scansione. Non abbiamo OR-Tools nell'ambiente; esperimento non esegue CP-SAT, non misura performance o prova status contract. Fonti OR-Tools: [CP-SAT](https://developers.google.com/optimization/cp/cp_solver/), [solver limits](https://developers.google.com/optimization/cp/cp_tasks). Futuri solver: usare filtro cheap dei candidati, decomposizione di sottoproblemi indipendenti, bounds, warm start/hint, budget, soluzioni feasible vs optimal, validazione della base; non allentare hard constraints. Queste ultime sono direzioni di studio (GAP-15), non conferma di assenza o scelta già approvata.

### 14.7 EXP-06b — rivalutazione della race delle Promise

Al nuovo HEAD [activity-session-capability-cache.ts](https://github.com/MattiaRubino/dante/blob/ed69b12118f4742822682d07c1cda4bee274b95e/apps/web/src/features/temporal/activity-session-capability-cache.ts) conserva `Map<string, Promise<...>>`, cleanup `capabilityReads.delete(activityRef)` nel catch, invalidazione per ref/clear. Riprodotto il nucleo con Promise controllabili in Node 22.16.0 (non il modulo TypeScript reale). P1 creata → invalidate → P2 → P1 reject → P3: comportamento originale elimina P2 e causa 3 richieste; cleanup identity-guarded conserva P2 e ne riusa il risultato (2 richieste). Variante: `if (capabilityReads.get(activityRef) === pending) capabilityReads.delete(activityRef);`. Questo prova il meccanismo nel modello e riscontro nel codice, non impatto UI/runtime o exploit. La guardia non risolve ownership, generazioni, cancellation o cache growth. Non installata; coordinare con B15.1 (NET-09), test reale isolato dopo rilettura HEAD e consumer, non duplicare la fix operativa.

### 14.8 Altre tecniche da studiare e registro del gap scan

Questi 18 ID aggiuntivi estendono, non sostituiscono, gli 84 originali; molti sono aspetti più specifici di famiglie già censite. Distinguere `CODE` per riscontri, `LEDGER` per baseline riferita, `DOC` per design esistente, `OPEN` quando mancata rilevazione non significa assenza, `EXT` per tecnica esterna e `EXP` per modello. Nessun nuovo requisito B15.

| ID | Tecnica/ricerca | Stato e rischio | Verifica / destinazione |
|---|---|---|---|
| GAP-01 | Cancellazione graph lifecycle set-based, dependency ordering, batched traversal | LEDGER: 12.60 s; causa aperta. Pericolo: alterare ricevute, storico, vincoli e hard delete | B15.3: profilo nested SQL/WAL/lock, stesso grafo Activity vs Event e scala; atomico; no bulk cascade indiscriminato |
| GAP-02 | Code/data parallel loading tiers e route entrypoints | CODE/EXT: code splitting già; route Home senza loader; waterfall non ancora misurata | NET-04/08, misure import/fetch; read-only, nessun bypass auth/fence |
| GAP-03 | Back-forward cache e page lifecycle restore | OPEN/EXT: menzionato solo come lifecycle; non implementazione verificata | SYNC-08/14, browser test logout, pending mutation e clock |
| GAP-04 | Speculation Rules / 103 Early Hints | OPEN/EXT: non studiati prima | OPS-12, solo se top-level navigation/asset path significativo; no checkpoint speculative |
| GAP-05 | Server-Timing bounded | OPEN/EXT, possibile info leak | OBS-01/04; diagnostica locale, overhead e schema allowlist |
| GAP-06 | Recycling list/view pool, lazy inflation, prewarming | EXT, mobile non ancora verificato | Strategico mobile; state reset, anchor/focus, memory e jank |
| GAP-07 | Baseline/Startup Profiles Android e Macrobenchmark | EXT, manifest non prova assenza/presenza | Strategico mobile; build release, profile on/off, device fisico |
| GAP-08 | Native hot path, energy/lifecycle, MetricKit | EXT/DOC, non scelta stack | Strategico mobile; comparare Expo/RN vs native component, manutenzione e performance |
| GAP-09 | Exact/prefix/trigram/FTS, inverted index candidate pruning | DOC/EXT: PostgreSQL e search shell già esistono | Search owning workstream; test lingua, ACL e ranking |
| GAP-10 | RRF e cascata retrieval→rerank | DOC/EXT, AI già ha hybrid retrieval; implementazione specifica OPEN | Search/AI; ground truth, recall/nDCG, query cost e non-interference |
| GAP-11 | ANN filtered recall, iterative scan, compressione vettori | DOC/EXT: pgvector 0.8.6 incluso, configurazione effettiva OPEN | Search/AI; exact vs ANN scoped, latency, memoria, retention |
| GAP-12 | Prompt prefix/TTFT/costo e cache provider | DOC/EXT: non implica feature attiva | AI owning; eval/egress/retention, costo effettivo, model/provider support |
| GAP-13 | Context packing, budgeted reranking, deterministic fast paths | DOC/EXT: molto già documentato | AI owning; confrontare con baseline e eval, no duplicazione documentale |
| GAP-14 | Selettore top-k specializzato invece del solve generale | CODE/EXP-06a, cambia provenance/status | Solver fuori freeze; proof + actual CP-SAT A/B, contratto prima di cambio |
| GAP-15 | Constraint propagation/decomposizione/hints e bounded solving | EXT/DOC: CP-SAT già, nuove famiglie di scheduling | Solver futuro; exact small-case ground truth, revalidation, FEASIBLE≠OPTIMAL |
| GAP-16 | Costi di fan-out e tail tolerance: replica/hedged read | EXT/HYP: [Google Tail at Scale](https://research.google/pubs/the-tail-at-scale/) | Solo dopo code/carico; richieste ridondanti possono peggiorare DB, mai hedged write; test offered load e cancellation |
| GAP-17 | A11y/performance e stato di focus/scroll anchor come invarianti | DOC/EXT: non prova a11y completa | FE-06/09 e mobile; regression corpus keyboard, screen reader, reduced motion; [Meta a11y](https://engineering.fb.com/2020/07/30/web/facebook-com-accessibility/) |
| GAP-18 | Variabilità benchmark e regressione continua per segmento | EXT/DOC: Apogee già studiato, approfondire noise floor e platform/device strata | OPS-06/07; ripetere stesso SHA, randomize A/B order, isolate WSL, controllare CPU/thermal, tenere raw runs e failure |

**Altri gap da non spacciare per tecniche già esaminate:** accelerazione IO/protocollo specifica per mobile, view transitions e interazioni native, cache di autorizzazione con revocation rigorosa, data locality/compaction e bloom filter per volumi realmente grandi, query incremental/differential computation e librerie dedicate, resource budget per servizi esterni, integratori reali (calendar/task management) con fonti primarie e casi negativi. I sistemi Trello, Asana, ClickUp, Obsidian, Apple Calendar e Outlook sono ancora poco rappresentati come architetture interne pubblicamente documentate; non inventare tecniche proprietarie. La ricerca successiva può cercare per problema e prove anziché obbligare ogni app a fornire un caso. Non consumare Deep Research #2 per riempire un elenco.

### 14.9 Fonti, limiti e ripresa

Fonti primarie per le nuove tecniche sono incluse nel testo; i link originali restano nel dossier. `source-crosswalk-v0.7.md` è un ponte bibliografico, non un finto mapping 77 token→77 URL. Per bibliografia definitiva: recupero esportazione completa con riferimenti, controllare URL/titolo/versione/data/citazione puntuale, rileggere i passaggi citati, annotare claims e natura (doc, misura autore, inferenza). I conteggi per fonte non implicano verifica integrale. L'audit ha verificato l'integrità materiale e la riproducibilità dei cinque script e due nuovi modelli, non convalida ogni fatto né certifica DANTE. Nessuna esecuzione ufficiale WSL, PG, browser o load test; nessuna modifica dei file repo. Risultati B15.0 provengono dal ledger e non dal JSON grezzo; leggere quello se serve analisi causale più fine. L'altra chat sta intervenendo sui cache lifecycle: coordinare solo tramite lettura HEAD e handoff.

**Punto di ripresa v0.7:** integrità e deduplica 84 candidate completate, 18 gap registrati (in parte approfondimenti di candidate esistenti); continuare la ricerca esterna mirata, specialmente tecniche minori, alternative e failure cases. Usare il catalogo prima di proporre altre tecnologie; non far diventare tutti i gap attività B15. Se arriva un nuovo report WSL, aggiornare solo evidenza, SHA, coverage e confronto appropriato. Prima di ogni implementazione, B15.1/2/3/4 secondo roadmap e accordo con utente; non toccare branch da questa chat. Riserva Deep Research #2 ancora disponibile.

### 14.10 Mappa bibliografica portabile

Ponte fra i 24 gruppi bibliografici dell'appendice originale e i riferimenti portabili del dossier. Non identifica con certezza i singoli 77 token di citazione originali: la mappatura esatta richiede l'esportazione della ricerca con i metadati delle fonti. I riferimenti preesistenti sono recuperati per pertinenza tematica, non tutti ricontrollati live. La presenza di un URL non dimostra l'esattezza di ogni claim, data, versione o benchmark. I gruppi marcati parziali mantengono esplicitamente le lacune.

| Gruppo originale | Riferimenti portabili / aggiunte selettive | Stato |
|---|---|---|
| 1 React | F5–F7 (§12.2); documentazione useSyncExternalStore, startTransition, Performance Tracks | Parziale: versione più recente e Compiler da riconfermare |
| 2 TanStack Query | N1–N3 (§12.2) | Riferimenti presenti; verificare versione effettiva DANTE |
| 3 PostgreSQL 18 | PG-S01–23 (§8): release, EXPLAIN, statistiche, indici, vacuum e partitioning | Riferimenti presenti; non prova piani/config effettivi |
| 4 Python 3.14 | PY-S08, PY-S13, PY-S14 (§7) | Riferimenti presenti; build e GIL effettivi da verificare |
| 5 SQLAlchemy | PY-S06–07 (§7) | Parziale: puntuali implicazioni AsyncSession/implicit I/O da verificare |
| 6 Psycopg | PY-S09, PG-S13 (§7–8) | Parziale: pipeline e prepare; documentazione specifica psycopg_pool da recuperare |
| 7 Google Calendar | S06 (§9) | Parziale: ETag e recurring-instance docs originali da recuperare |
| 8 Microsoft Graph | S07 (§9), [delta events](https://learn.microsoft.com/en-us/graph/delta-query-events) | Nuovo riscontro selettivo su API, non architettura interna Outlook |
| 9 Apple EventKit | [EventKit](https://developer.apple.com/documentation/eventkit), [recurrence](https://developer.apple.com/documentation/eventkit/creating-a-recurring-event), [notifications](https://developer.apple.com/documentation/eventkit/updating-with-notifications?changes=_8) | Riferimenti SDK recuperati; non prova architettura interna Apple Calendar |
| 10 Todoist | Sync token e batch nel report originale | OPEN: fonte primaria esatta non ancora recuperata |
| 11 Linear | N10, S05 (§12.2, §9) | Riferimenti presenti; risultati del fornitore non trasferibili direttamente |
| 12 GitHub Issues | S02, N7 (§9, §12.2); preferire URL github.blog di S02 | Riferimenti presenti; redirect N7 non ricontrollato |
| 13 Figma | F1, [renderer WebGPU](https://www.figma.com/blog/figma-rendering-powered-by-webgpu/) | Parziale: renderer indicizzato dalla ricerca, pagina non riletta integralmente durante audit |
| 14 Notion | S03–04 (§9), [CRDT](https://www.notion.com/en-gb/blog/how-notion-handles-concurrent-editing-with-crdts) | Fonte CRDT ritrovata in ricerca; claims puntuali da verificare |
| 15 Slack | [Client tracing](https://slack.engineering/client-tracing-understanding-mobile-and-desktop-application-performance-at-scale/) | Riferimento recuperato; non equiparare milestone a durabilità |
| 16 Dropbox | O25–26 (§10.12) | Riferimenti ricontrollati selettivamente; fonte Nucleus specifica da recuperare |
| 17 Discord | Studio 07, fonti mobile e recycling (§14.5) | Nuove fonti; corrispondenza esatta con i token storici non accertata |
| 18 VS Code | [Extension Host](https://code.visualstudio.com/api/advanced-topics/extension-host), [activation events](https://code.visualstudio.com/api/references/activation-events) | Riferimenti ufficiali recuperati; isolamento non implica latenza nulla |
| 19 Automerge e Yjs | S16 (§9) | Parziale: documentazione Yjs state-vector/IndexedDB da recuperare |
| 20 SQLite WASM/OPFS | S10 (§9) | Riferimento presente; VFS/browser/versioni da qualificare |
| 21 Web platform | Studio 01 e nuovi riferimenti bfcache/Server-Timing/speculation (§14.5) | Parziale: fonti originali Temporal, LoAF e containment da riconnettere puntualmente |
| 22 OpenTelemetry | O8–10 (§10.12) | Parziale: instrumentation Python/browser specifica da recuperare |
| 23 RN/Expo | [RN architecture](https://reactnative.dev/architecture/landing-page), nuove fonti Android/Discord/Shopify (§14.5) | Parziale: versioni Expo e compatibilità esatta non ricontrollate |
| 24 OR-Tools | [CP-SAT](https://developers.google.com/optimization/cp/cp_solver/), [solver limits](https://developers.google.com/optimization/cp/cp_tasks) | Riferimenti recuperati, confronto runtime OR-Tools non eseguito |

## Regole di completamento

Conservare i token originali e l'appendice byte-identica. Recuperare i documenti mancanti, registrare titolo/autore/data/versione/URL, distinguere pagina aperta da risultato indicizzato, associare ogni claim alla sezione esatta e annotare i limiti di accesso. I 24 gruppi sono censiti; non dichiarare 24 gruppi o 77 citazioni integralmente verificati. Non usare il recupero bibliografico per attribuire a prodotti proprietari implementazioni non pubblicate.

---

## Appendice A — Deep Research originale

Segue il contenuto integrale del Markdown ricevuto, preservato come evidenza di origine. I suoi token di citazione appartengono alla conversazione di ricerca e non sono collegamenti esterni autonomi. Le correzioni nel dossier precedono e qualificano l'appendice, senza alterarne il testo originale.

# DANTE / LifeOS — Stato dell’arte dell’ingegneria software moderna per sistemi personali reattivi, temporali e sincronizzati

## Executive summary, criteri di evidenza e indice

Questo studio assume come riferimento il mandato integrale allegato, inclusi il checkpoint `0f2a156be88bf693781c655983fa530995ac6a52`, lo stack dichiarato, gli invarianti semantici, le macroaree A–I, la scheda tecnica in 17 punti e le osservazioni preliminari sulla Timeline. Le 14 aperture Home, le 844 richieste temporali, le 516 richieste organizzative e le mediane 730–793 ms sono quindi trattate esclusivamente come **segnali storici**, non come baseline controllate né come prove causali. fileciteturn0file0

La conclusione principale è che DANTE non presenta, sulla base delle sole informazioni disponibili, una ragione tecnica per abbandonare il monolite modulare o PostgreSQL come autorità canonica. Le architetture pubbliche più interessanti del 2024–2026 convergono invece su un insieme di principi meno spettacolari ma molto più trasferibili: **calcolo proporzionale a ciò che è visibile o modificato; cache persistente ma esplicitamente non canonica; sincronizzazione per delta; late materialization/enrichment; invalidazione descrittiva anziché globale; read model orientati ai percorsi critici; local feedback separato dalla convergenza server; osservabilità end-to-end; regressioni prestazionali testate come regressioni funzionali**. Figma ha ottenuto interazioni 30–50% più rapide nei file più complessi eliminando recomputation non visibile e introducendo computazione/caching incrementali; GitHub Issues nel 2026 ha combinato IndexedDB, cache in memoria, stale-while-revalidate, service worker e “preheating” controllato; Linear ha separato metadata scan da payload enrichment nel suo delta sync e mantiene PostgreSQL come fonte autorevole anche quando usa un indice secondario; Notion ha trasformato una cache SQLite best-effort in storage locale con garanzie esplicite per l’offline; Dropbox ha mostrato quanto identificatori stabili, invarianti e determinismo siano più importanti di micro-ottimizzazioni quando il modello di sync è errato. citeturn336928view4turn336928view1turn336928view0turn336928view2turn336928view6

La seconda conclusione è metodologica: la latenza della Timeline deve essere scomposta in almeno **feedback locale, primo frame significativo, UI utilizzabile, server acknowledgement, commit canonico, riconciliazione locale, stabilizzazione delle proiezioni e convergenza di eventuali repliche/read model**. Slack ha formalizzato una distinzione analoga tra `visible` e `up_to_date` nei suoi client trace: il primo misura quando il contenuto significativo è mostrato, il secondo quando i dati sono aggiornati rispetto al server. Questa distinzione è particolarmente adatta a DANTE perché evita di falsare l’ottimizzazione facendo passare per “persistita” una modifica che è soltanto stata applicata optimisticamente. citeturn446431view3

La terza conclusione riguarda la Timeline. L’ottimizzazione più promettente non è necessariamente “rendere più veloce la query da 43 giorni”, ma ridurre quante volte, per quali entità e con quale quantità di dati quella query o equivalenti devono essere eseguite. Google Calendar espone da anni sync token incrementali, Microsoft Graph usa delta token opachi per calendario e calendar view, e Todoist offre un endpoint Sync con token incrementale: sono prove pubbliche della validità del pattern “snapshot iniziale + delta successivi”, non prove delle rispettive architetture interne. citeturn463717search4turn463717search6turn463717search36

La quarta conclusione è che **ricorrenze, eccezioni, DST e storico non devono essere ottimizzati eliminando informazione semantica**. Google Calendar, ad esempio, distingue la serie ricorrente dalle singole istanze e mantiene le istanze cancellate in scenari di sincronizzazione; gli ETag supportano controllo condizionale delle versioni. DANTE dovrebbe conservare la stessa separazione concettuale tra regola, occurrence identity, exception/override, tombstone e materializzazione, indipendentemente dalla rappresentazione fisica scelta. citeturn463717search8turn463717search20turn463717search9

La quinta conclusione è che PostgreSQL 18 offre strumenti direttamente pertinenti senza introdurre nuova infrastruttura: asynchronous I/O per alcune classi di scan e vacuum, skip scan B-tree, miglioramenti alle hash join, `EXPLAIN ... SERIALIZE`, temporal constraints, `uuidv7()`, miglioramenti alla logical replication e nuove metriche I/O. Nessuna di queste caratteristiche è una giustificazione automatica per cambiare schema o indice; sono candidate da verificare con il workload reale. citeturn927556search0turn927556search1turn211504search7

La sesta conclusione è che Python free-threaded non è, al 15 dicembre 2026, una scorciatoia universalmente preferibile per il backend DANTE. Python 3.14 supporta build senza GIL, ma la documentazione ufficiale segnala overhead single-thread, maggiore memoria e il rischio che estensioni incompatibili riattivino il GIL. Per API principalmente I/O-bound rimangono prioritari event-loop non bloccato, structured concurrency, bounded concurrency, batching e riduzione dei round trip. citeturn211504search8turn211504search9turn627646search0

La settima conclusione riguarda il frontend: React 19.2 dispone di Performance Tracks e scheduling osservabile; React distingue update blocking da Transition, che possono essere interrotte da lavoro più urgente. TanStack Query applica structural sharing e deduplica i fetch concorrenti per query, ma la sua stessa documentazione privilegia invalidazioni mirate rispetto a invalidazioni indiscriminate. Questi meccanismi sono compatibili con DANTE, ma non sostituiscono una buona granularità delle query key e una topologia delle dipendenze esplicita. citeturn211504search2turn211504search3turn211504search4turn211504search5turn211504search6

**Indice navigabile**

1. [Executive summary, criteri di evidenza e indice](#executive-summary-criteri-di-evidenza-e-indice)  
2. [Lezioni dai sistemi di riferimento](#lezioni-dai-sistemi-di-riferimento)  
3. [Frontend, stato, rete e local-first](#frontend-stato-rete-e-local-first)  
4. [Backend Python, PostgreSQL e calcolo incrementale](#backend-python-postgresql-e-calcolo-incrementale)  
5. [Infrastruttura, osservabilità, mobile, ricerca, AI e solver](#infrastruttura-osservabilità-mobile-ricerca-ai-e-solver)  
6. [Schede tecniche, matrici e catalogo delle micro-ottimizzazioni](#schede-tecniche-matrici-e-catalogo-delle-micro-ottimizzazioni)  
7. [Programma sperimentale, roadmap, anti-pattern, glossario e bibliografia](#programma-sperimentale-roadmap-anti-pattern-glossario-e-bibliografia)

**Scala delle evidenze usata nel documento.** `FATTO` indica documentazione, specifiche o risultati pubblicati verificabili; `MISURA DEL PRODUTTORE` indica benchmark pubblicato dal team che controlla il sistema, utile ma non indipendente; `INFERENZA` indica trasferimento ragionato di un principio a DANTE; `IPOTESI DANTE` indica qualcosa da misurare nel repository reale. Nessuna percentuale misurata da un altro prodotto viene assunta come aspettativa per DANTE.

## Lezioni dai sistemi di riferimento

La comparazione più utile non è tra framework ma tra **forme del lavoro**. DANTE ha una UI temporale densa, dati altamente relazionali, sincronizzazione potenziale multi-device, ricorrenze e calcolo di proiezioni: perciò Figma è utile per la computazione incrementale della UI; Linear, Google Calendar, Microsoft 365, Todoist e Dropbox per sync e delta; GitHub e Slack per latenza percepita e client cache; Notion per offline e conflitti; Discord per React Native; VS Code per isolamento del lavoro non essenziale. citeturn336928view4turn336928view0turn463717search4turn463717search6turn463717search36turn336928view6turn336928view1turn446431view3turn336928view2turn956644search0turn956644search11

| Sistema | Evidenza pubblica verificata | Principio trasferibile a DANTE | Limite dell’inferenza |
|---|---|---|---|
| **Figma** | Nel 2026 ha ricostruito il Layers Panel perché calcolava dati per tutti i nodi espansi quando tipicamente solo 20–30 righe erano visibili; il nuovo disegno usa passaggi separati e caching incrementale, con 30–50% di miglioramento dichiarato sui file più complessi. citeturn336928view4turn446431view2 | Separare “quali elementi servono?” da “quali attributi completi servono?”, poi elaborare solo il viewport più overscan. | Non dimostra che la Timeline DANTE abbia lo stesso hotspot. |
| **Figma WebGPU** | Figma ha migrato il renderer verso WebGPU con fallback dinamico a WebGL; segnala esplicitamente differenze di sincronizzazione, readback asincrono, failure handling e overhead CPU delle submission GPU. citeturn336928view5 | Canvas/WebGPU sono opzioni per scene estremamente dense, non un sostituto gratuito del DOM. Il fallback e la telemetria hardware sono parte dell’architettura. | DANTE deve preservare accessibilità e input semantico; per una normale Timeline il DOM virtualizzato può restare preferibile. |
| **GitHub Issues** | Nel 2026 GitHub ha aggiunto cache IndexedDB persistente, livello RAM, SWR, service worker e preheating limitato/rate-limited; ha pubblicato circa 4,7% di divergenza cache/server nel rollout e fino a ~70% di navigazioni React “instant”, con cache hit ~96% dopo il preheating. citeturn956644search10turn336928view1 | Rendere da cache locale e riconciliare in background; prefetch solo quando l’intento è alto e con circuit breaker. | Metriche GitHub non sono target DANTE. Staleness accettabile per una pagina issue può non esserlo per comandi distruttivi o planner. |
| **Linear** | Il delta sync recente usa posting-list/inverted index per metadata, late enrichment del payload, CDC da PostgreSQL e sovrapposizione con una “authoritative head slice” servita da PostgreSQL; in shadow mode i risultati sono stati confrontati con il vecchio percorso. Il team riporta replica dell’indice nell’ordine di ~1 s p50 e pochi secondi p95. citeturn336928view0 | Autorità canonica separata da acceleratore derivato; filtrare ID/metadati prima del payload; shadow comparison prima del cutover. | Un indice esterno è prematuro se PostgreSQL soddisfa SLO con query/read model adeguati. |
| **Notion** | Notion ha trasformato SQLite da cache best-effort a storage offline garantito; scarica tutte le dipendenze necessarie per le pagine offline e ha introdotto CRDT per conflitti rich-text. citeturn336928view2turn336928view3 | Offline richiede definizione di completezza, ownership delle dipendenze e politica di conflitto; non basta “persistQueryClient”. | Non tutto DANTE necessita CRDT: scheduling, autorizzazioni e vincoli globali spesso richiedono arbitrato server. |
| **Dropbox** | Il nuovo motore Nucleus è nato dopo che il vecchio data model, privo di stable identity attraverso move e con poche garanzie, aveva reso inefficaci molti miglioramenti incrementali; il motore nuovo privilegia invarianti, determinismo e separazione del lavoro CPU/I/O. citeturn336928view6turn956644search7 | Gli stable ID e gli invarianti di DANTE sono asset da preservare; la performance non giustifica un modello più permissivo. | La riscrittura Dropbox fu una misura eccezionale dopo esaurimento delle alternative incrementali, non un precedente a favore di una rewrite DANTE. |
| **Slack** | Il tracing client distingue queue, HTTP e parsing e, per le viste, `visible` da `up_to_date`; collega client e server tramite trace context e ha usato i trace per scoprire retry troppo aggressivi durante errori 503. citeturn446431view3 | Modellare esplicitamente latenza percepita, rete, parsing, cache, DB e retry. | La forma esatta degli span deve corrispondere al dominio DANTE. |
| **Discord** | Discord documenta React/React Native; nel 2026 ha dichiarato quasi 20% di miglioramento tipico dell’inizializzazione iOS con Fabric/New Architecture. In lavori precedenti ha mostrato costi molto elevati da liste, store update e remount, migliorati tramite riciclo e riduzione del lavoro. citeturn446431view4turn956644search1turn956644search2 | Mobile: misurare JS thread, main/UI thread, mount count, memoria e startup separatamente; riciclo delle liste è critico. | Risultati su Discord non quantificano Expo/DANTE. |
| **VS Code** | Le estensioni sono eseguite in Extension Host separati e attivate lazy per impedire che lavoro opzionale degradi startup e UI. citeturn956644search11 | AI, indexing, plugin futuri e automazioni DANTE dovrebbero avere fault/performance isolation rispetto al core UI. | Non implica la necessità di processi separati per tutte le feature. |
| **Google Calendar** | L’API pubblica supporta initial full sync seguito da sync incrementali con token, ETag e istanze ricorrenti separate. citeturn463717search4turn463717search9turn463717search11 | Snapshot + cursor + tombstone + conditional mutation è un pattern maturo per calendari. | È API pubblica: non prova l’architettura interna di Calendar. |
| **Microsoft 365 / Outlook** | Graph espone delta query e change notification; calendar view delta mantiene un token opaco che include l’intervallo temporale della query. citeturn463717search2turn463717search6 | Delta temporale per finestra è direttamente rilevante per una Timeline a finestre. | Non documenta il database interno di Outlook. |
| **Apple Calendar/EventKit** | EventKit espone accesso a eventi, recurrence rule e notifiche di cambiamento del database locale. citeturn463717search13turn463717search22turn463717search30 | Sul mobile la piattaforma può fungere da sorgente esterna incrementale, ma va mantenuta separata dalla canonicalità DANTE. | La documentazione non fornisce benchmark dell’app Calendar. |
| **Todoist** | L’API Sync usa `sync_token` per ottenere solo i dati aggiornati e offre batch read/write. citeturn463717search36turn463717search37 | Coalescing e sync incrementale riducono round trip e payload. | L’API non descrive l’intero client. |
| **Asana** | Asana pubblica da anni lavori su page-load performance, riscritture client e, più recentemente, process warming per backend stateful. citeturn123482search0turn123482search5turn123482search7 | Performance come prodotto continuo, non progetto una tantum; warming e stateful services vanno misurati. | I dettagli pubblici sono insufficienti per assumere un’architettura replicabile 1:1. |
| **Trello / ClickUp / Obsidian** | Esistono descrizioni tecniche o di prodotto, ma nella ricognizione primaria non emerge un benchmark moderno comparabile per Timeline/sync sufficientemente dettagliato da usare come evidenza quantitativa. Il tech-stack Trello pubblicato è inoltre storico. citeturn123482search23turn123482search10turn123482search13 | Utili come esempi di prodotto, meno forti come benchmark quantitativi in questo studio. | Evitare di inferire meccanismi interni non documentati. |

Il pattern più forte che attraversa Figma, GitHub, Linear, Slack e Dropbox è la **riduzione del lavoro non necessario prima della micro-ottimizzazione del lavoro necessario**. Figma evita di costruire dati completi fuori viewport; GitHub evita il network nei percorsi caldi; Linear evita di decodificare payload destinati a essere scartati; Slack separa queue/network/parse per sapere quale lavoro eliminare; Dropbox sottolinea che un data model permissivo può rendere impossibile ottimizzare in sicurezza. citeturn336928view4turn956644search10turn336928view0turn446431view3turn336928view6

**Inferenza per DANTE:** le candidate più forti da verificare per prime sono dunque: eliminazione delle richieste duplicate; query key e invalidazione entity-aware; riduzione della finestra “eager”; distinzione ID/geometry/payload nella Timeline; materializzazione ricorrenze set-based o in batch; cache di contesto applicativo per-request; eliminazione delle letture per-card; read model minimali per indicatori; concurrency limitata ma non sequenziale per sorgenti indipendenti. Queste proposte derivano direttamente dalla ricognizione fornita e non assumono che ciascuna sia oggi un collo di bottiglia. fileciteturn0file0

## Frontend, stato, rete e local-first

**Rendering.** La Timeline dovrebbe essere considerata come tre finestre differenti: **data window**, **computation window** e **render window**. Non c’è motivo architetturale perché coincidano. Una vista può, ad esempio, conoscere identità e bounding temporal range per 43 giorni, mantenere payload completi per una finestra più piccola, calcolare geometry solo per giorni prossimi al viewport e montare DOM soltanto per viewport + overscan. Il principio corrisponde alla strategia Figma di calcolare prima gli ID e deferire i dati completi. citeturn446431view2

```text
Canonical store / Query cache
          │
          ▼
  [data window: ampio]
          │ IDs + revisioni + intervalli
          ▼
[computation window: medio]
          │ layout / overlap / occurrence expansion
          ▼
 [render window: stretto]
          │ DOM/native views
          ▼
       viewport
```

React 19.2 fornisce Performance Tracks nel Chrome Performance panel, inclusa la distinzione tra scheduling blocking e transition; `startTransition` permette di classificare aggiornamenti non urgenti e React può interromperne il rendering se arriva lavoro più prioritario. Per DANTE, scroll/drag/input/focus devono rimanere urgent; ricomputazioni di pannelli non immediatamente visibili, risultati secondari di filtri o layout remoto possono diventare transition solo se non controllano direttamente l’input. citeturn211504search2turn211504search3

React Compiler è oggi parte dell’ecosistema React 19 e può generare memoizzazione automatica, ma non elimina lavoro algoritmico, query duplicate o sottoscrizioni troppo larghe. Il suo utilizzo va valutato con React Profiler e Performance Tracks anziché tramite conteggio dei `memo()` rimossi. citeturn211504search0turn211504search1

**Granularità.** Lo stato UI ad alta frequenza — drag position, resize ghost, hover, current pointer, scroll — non dovrebbe invalidare l’intero albero React della Timeline. Il principio è separare **transient interaction state**, **derived viewport state**, **server state** e **canonical persisted state**. Structural sharing aiuta solo se i consumatori non sottoscrivono contenitori troppo ampi. TanStack Query mantiene le reference delle parti JSON immutate, ma una subscription su un oggetto enorme rimane concettualmente troppo larga se ogni update cambia il livello superiore. citeturn211504search4

Per geometry e overlap, una pipeline consigliata è:

```ts
type LayoutKey = `${string}:${number}`; // entityId:revision

interface GeometryCache {
  get(key: LayoutKey): Geometry | undefined;
  set(key: LayoutKey, value: Geometry): void;
  invalidate(entityIds: ReadonlySet<string>): void;
}

function recomputeAffected(
  changed: readonly Interval[],
  spatialIndex: IntervalIndex,
): Set<string> {
  const affected = new Set<string>();
  for (const interval of changed) {
    for (const neighbor of spatialIndex.overlap(interval)) {
      affected.add(neighbor.id);
    }
  }
  return affected;
}
```

Il punto non è il tipo TypeScript specifico ma la dipendenza **revision-aware**: cambiare una card dovrebbe invalidare se stessa e l’insieme minimo di vicini geometricamente dipendenti, non tutte le coordinate della finestra. Questa è un’inferenza architetturale da verificare con un benchmark di cardinalità degli insiemi `affected`.

**CSS e DOM.** `content-visibility: auto` permette al browser di evitare layout e paint di contenuto fuori schermo ed è ormai Baseline 2024 nei browser moderni, ma deve essere testato con la virtualizzazione esistente perché due meccanismi di skipping sovrapposti possono produrre maggiore complessità senza beneficio. `contain` può ridurre il raggio di invalidazione di layout/paint, ma size containment richiede particolare cautela sulle card con dimensione intrinseca. citeturn408200search1turn408200search5

Canvas/WebGL/WebGPU diventano razionali quando il numero di primitive e gli aggiornamenti per frame rendono il DOM realmente dominante. Figma mostra sia il potenziale di un renderer GPU sia i suoi costi: differenze di coordinate, readback asincrono, device loss, fallback e CPU submission overhead. Inoltre Figma documenta esplicitamente che una UI canvas perde automaticamente parte della semantica/accessibilità del DOM e deve ricostruirla. DANTE, che pone accessibilità e keyboard navigation tra gli invarianti, non dovrebbe migrare la Timeline a Canvas soltanto per intuizione. citeturn336928view5turn906114search11

**Temporal.** L’API JavaScript `Temporal` è progettata come sostituto di `Date`, con tipi espliciti per istanti, zoned date-time e calendari, ma al 15 dicembre 2026 non è ancora Baseline su tutti i browser principali. È quindi ragionevole modellare il dominio su semantica Temporal e isolare un adapter/polyfill, ma non presumere supporto nativo universale. citeturn216976search7

Per DANTE è essenziale non confondere:

```text
Instant            = punto assoluto sulla timeline UTC
PlainDate          = data civile, senza timezone
PlainDateTime      = data/ora civile, senza scelta dell'offset
ZonedDateTime      = data/ora civile + zona IANA + offset risolto
All-day            = intervallo di date civili, non "00:00 UTC"
Recurrence rule    = generatore nel calendario/zone context appropriato
Occurrence         = identità derivata della serie a una coordinata logica
Exception          = override/tombstone dell'occurrence identity
```

Questa separazione è coerente con il modello delle API calendario che distinguono serie, istanze ed eccezioni e usano timezone IANA. citeturn463717search8turn463717search20

**TanStack Query e networking.** TanStack Query deduplica fetch contemporanei sulla stessa query e usa structural sharing; l’invalidazione può essere limitata a prefissi o query specifiche. Un anti-pattern DANTE sarebbe far dipendere molti consumer da chiavi semanticamente differenti che chiamano endpoint equivalenti, perché il dedup funziona solo se le query rappresentano la stessa unità logica. citeturn211504search5turn211504search6

Un modello più robusto è far tornare da una mutation un `change-set` esplicito:

```json
{
  "accepted_revision": 8842,
  "changed": {
    "activities": ["a1"],
    "occurrences": ["o17", "o18"],
    "life_areas": [],
    "sessions": ["s9"]
  },
  "projection_checkpoints": {
    "timeline": 7712
  }
}
```

Il client può quindi aggiornare direttamente entità note, invalidare le sole query il cui coverage intersecta il change-set e mantenere distinte `accepted_revision` e `projection_checkpoint`. È una proposta per DANTE, non una descrizione del repository attuale.

**Local feedback.** Un’azione di drag dovrebbe idealmente produrre feedback nel frame corrente o successivo, senza aspettare server o database. La sequenza corretta non è “UI aggiornata = persistenza riuscita”, ma:

```text
pointer release
  ├─ t_visual       local provisional state
  ├─ t_request      mutation dispatched
  ├─ t_ack          server accepted/rejected
  ├─ t_commit       canonical transaction committed
  ├─ t_reconcile    local state reconciled
  └─ t_projection   dependent projections stable
```

L’impostazione trova un precedente concreto nella distinzione Slack tra vista `visible` e `up_to_date`. citeturn446431view3

**Cache persistente.** GitHub Issues dimostra che IndexedDB + RAM cache + SWR possono spostare molta navigazione ripetuta fuori dal percorso di rete; allo stesso tempo GitHub ha misurato e accettato esplicitamente una certa divergenza temporanea server/cache, controllandola con revalidation. Per DANTE questo pattern è adatto soprattutto a read model e riaperture; non autorizza a trattare un valore locale stantio come prova dell’attuale diritto di accesso o dello stato canonico di una mutation. citeturn956644search10

Per dati più strutturati, SQLite WASM su OPFS è oggi una possibilità reale. La documentazione SQLite indica OPFS come storage persistente browser-side, disponibile in worker, con vari VFS e trade-off tra performance e concorrenza multi-tab; la stessa documentazione avverte che i benchmark non mostrano un vincitore universale tra le varianti. citeturn216976search8

La scelta IndexedDB vs SQLite/OPFS è quindi:

| Criterio | IndexedDB | SQLite WASM + OPFS |
|---|---:|---:|
| Lookup key/value e cache query | eccellente | buono |
| Query relazionali locali | limitate | eccellenti |
| Complessità operativa | bassa-media | alta |
| Worker richiesto | no | sì per OPFS SQLite |
| Migrazione schema | applicativa | SQL |
| Multi-tab | naturale ma da coordinare | dipende dal VFS |
| Applicabilità iniziale DANTE | **alta** | **media, solo se il local store diventa relazionale** |

La tabella è una valutazione architetturale basata sulle capacità documentate di IndexedDB/OPFS; non è un benchmark. citeturn216976search8turn956644search10

**Sync.** Il modello consigliato per DANTE, mantenendo PostgreSQL canonico, è **server-authoritative local-first UX**, non necessariamente “peer-authoritative local-first data”:

```text
PostgreSQL canonical transaction log / revisions
                    │
                    ▼
          server delta/read models
             │              │
         WebSocket       pull cursor
             └──────┬───────┘
                    ▼
         local durable replica/cache
                    │
             optimistic overlay
                    │
                    ▼
                  UI
```

Google Calendar, Microsoft Graph e Todoist mostrano tre varianti mature di cursor/token sync. Linear dimostra un’evoluzione estrema del medesimo principio, con CDC e indice secondario ma fallback autorevole su PostgreSQL. citeturn463717search4turn463717search3turn463717search36turn336928view0

Per le mutation offline serve almeno una **outbox** con `operation_id`, base revision, auth/session epoch, entity IDs e payload; il server deve applicare idempotenza e controllo di revisione. Una revoca di sessione deve invalidare il diritto a sincronizzare l’outbox: “creata quando autorizzato” non equivale a “ancora autorizzata al momento del commit”. Questa è una conseguenza diretta degli invarianti di DANTE. fileciteturn0file0

**CRDT.** Automerge e Yjs dimostrano che CRDT maturi possono sincronizzare modifiche concorrenti tramite change set/state vector; Automerge fornisce protocollo di sync transport-agnostic e storage compatto, Yjs calcola delta rispetto allo state vector remoto. citeturn216976search0turn216976search2turn216976search6

Ma un calendario personale non è automaticamente un buon documento CRDT globale. Un CRDT è molto forte per rich-text, note o strutture collaborative nelle quali l’unione deterministica delle operazioni ha semantica accettabile. È meno naturale per vincoli come “questa sessione non può sovrapporsi”, revoche di permesso, transazioni tra più entità o solver che deve garantire una soluzione globalmente valida. Notion stesso ha introdotto CRDT miratamente per rich-text, non come sostituto universale del server. citeturn336928view3

## Backend Python, PostgreSQL e calcolo incrementale

**ASGI e bounded concurrency.** Il vantaggio di `asyncio` è sovrapporre attese I/O, non rendere automaticamente parallelo il lavoro CPU. Python 3.14 raccomanda TaskGroup come primitive di structured concurrency con cancellazione coordinata; per CPU-bound Python, la documentazione distingue il default build, dove processi/interpreters restano appropriati, dal free-threaded build. citeturn627646search0turn211504search9

Per una materializzazione che oggi processasse le sorgenti ricorrenti in serie, la trasformazione appropriata non è `gather()` illimitato ma concorrenza bounded:

```python
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def bounded_map(
    items: Iterable[T],
    worker: Callable[[T], Awaitable[R]],
    *,
    concurrency: int,
) -> list[R]:
    semaphore = asyncio.Semaphore(concurrency)
    results: list[R] = []

    async def run(item: T) -> R:
        async with semaphore:
            return await worker(item)

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(run(item)) for item in items]

    for task in tasks:
        results.append(task.result())
    return results
```

Il limite ottimale non può essere scelto astrattamente: deve rispettare pool PostgreSQL, lock contention, CPU e costo per source. Una TaskGroup può cancellare i sibling al primo errore non-cancellation, proprietà utile quando l’operazione deve fallire atomicamente; se invece le sorgenti sono indipendenti e parzialmente tolleranti occorre una semantica di errore differente. citeturn627646search0

**Free-threading.** Python 3.14 può eseguire build free-threaded, ma la documentazione ufficiale riporta in `pyperformance` overhead medio single-thread circa 1% su macOS ARM fino a 8% su Linux x86-64, oltre a maggiori costi di memoria e possibili estensioni che riabilitano il GIL. Per DANTE la decisione deve quindi dipendere da un profilo CPU reale, non dall’esistenza della feature. citeturn211504search8

**SQLAlchemy Async.** Un `AsyncSession` non è sicuro per l’uso concorrente da task differenti; la documentazione raccomanda inoltre di evitare implicit I/O/lazy-loading nel percorso async. Questo rende particolarmente sospette eventuali letture accessorie per card o relationship accidentalmente lazy in un percorso Timeline. citeturn627646search1

**Psycopg pipeline.** La pipeline consente di inviare query senza aspettare il risultato della precedente e riduce round trip soprattutto per molte operazioni piccole; `executemany()` la usa internamente da Psycopg 3.1. Non accelera una query CPU/I/O-bound già lunga e introduce semantica d’errore più complessa. La documentazione Psycopg corrente continua inoltre a qualificare l’interfaccia pipeline come sperimentale. citeturn927556search8

Applicabilità DANTE: alta per batch di piccole operazioni indipendenti già necessarie; bassa come sostituto di una trasformazione set-based. Se 100 materializzazioni possono diventare un singolo `INSERT ... SELECT`/`MERGE`, la soluzione set-based è normalmente da testare prima della pipeline.

**PostgreSQL 18.** La release 18 ha introdotto AIO per varie operazioni, B-tree skip scan, parallel GIN build, miglioramenti hash join/GROUP BY, virtual generated columns, temporal constraints e UUIDv7. Ciò significa che un tuning basato su comportamenti di PostgreSQL 15–17 può essere incompleto; serve `EXPLAIN` sul server realmente usato da DANTE. citeturn927556search0turn927556search1

Per ogni query Timeline candidata, il protocollo minimo dovrebbe essere:

```sql
EXPLAIN (
    ANALYZE,
    BUFFERS,
    WAL,
    SERIALIZE TEXT,
    SETTINGS,
    VERBOSE
)
SELECT ...;
```

`SERIALIZE` è importante perché misura il costo delle output functions e del detoasting, che un normale `EXPLAIN ANALYZE` senza serializzazione non cattura; non misura invece la trasmissione di rete. citeturn211504search7

Il breakdown da salvare per ogni run è:

```text
planning
execution nodes
buffer hits/reads
temp reads/writes
WAL
serialization
rows estimated vs actual
loops
payload bytes
wire duration lato client
deserialization lato Python
Pydantic serialization
```

Il confronto tra estimate e actual rows serve a identificare errori di cardinalità. PostgreSQL supporta extended statistics su colonne/espressioni correlate; la documentazione segnala però che le extended statistics non sono ancora usate per tutte le stime di join, quindi non vanno trattate come panacea. citeturn927556search5

**Indici.** Per la Timeline, le candidate naturali non sono “più indici” ma indici che riflettono predicati reali: `(user_id, start_at, id)` per keyset/time-range; partial index su record attivi/non tombstoned se il predicato è stabile; GiST su range quando si eseguono overlap query; covering index quando evita heap access su read model stretto; BRIN per tabelle append-heavy molto grandi con correlazione fisica temporale. La decisione richiede misure di write amplification, index size e hit ratio, non solo `EXPLAIN` della SELECT.

PostgreSQL 18 supporta inoltre temporal constraints con `WITHOUT OVERLAPS` e foreign key `PERIOD`; sono interessanti per alcuni modelli temporali, ma applicabilità e semantica rispetto a occorrenze ricorrenti e versioning DANTE devono essere studiate prima di migrare vincoli applicativi. citeturn927556search0

**Partitioning.** Il partition pruning può evitare l’accesso a partizioni incompatibili con il predicato, incluso in alcuni casi a execution time, ma troppe partizioni aumentano planning time e memoria. Inoltre PostgreSQL non auto-analizza il parent partitioned table nello stesso modo delle tabelle con tuple, richiedendo attenzione alle statistiche. Partizionare le tabelle Timeline “perché sono temporali” sarebbe quindi prematuro; serve dimostrare che table/index size o maintenance lo giustificano. citeturn927556search4turn927556search6

**Ricorrenze.** Il modello più robusto usa una stable occurrence identity derivata dalla serie e dalla coordinata logica, non dal solo timestamp UTC risultante. La ragione è che DST e modifiche della timezone possono alterare l’istante senza cambiare il concetto civile dell’occorrenza. La rappresentazione esatta deve essere coerente con le regole DANTE, ma la distinzione serie/istanza/eccezione è un pattern esplicito nelle API calendaring mature. citeturn463717search8turn463717search20

Un generatore di ricorrenze dovrebbe essere trattato come funzione:

```text
expand(
  recurrence_rule,
  zone_and_calendar_context,
  logical_window,
  exception_set,
  materialization_checkpoint
) -> ordered occurrence identities
```

La memoizzazione è sicura soltanto quando la cache key include tutte le dipendenze semantiche: revisione della rule, timezone/versione delle regole rilevante, window, eccezioni e policy. Una cache keyed soltanto su `series_id` rischia errori di DST o stale occurrence.

**Materializzazione incrementale.** Una strategia promettente è mantenere per ogni source un coverage:

```text
source S:
  materialized = [2026-11-01, 2027-01-31)
  revision = 18

request = [2026-12-01, 2027-02-15)

missing coverage = [2027-01-31, 2027-02-15)
```

Quando la rule cambia, il coverage deve essere invalidato a partire dalla prima coordinata logica potenzialmente influenzata; una modifica totale può invalidare tutto, un’aggiunta di eccezione può invalidare una sola occurrence. Questo trasforma il costo da “espandi l’intera finestra ad ogni apertura” a “espandi solo gap o revisioni modificate”. È un’ipotesi progettuale da validare sulla struttura corrente di DANTE.

**Overlap layout.** Per `n` intervalli di un giorno, ordinamento per start + min-heap per end implementa interval partitioning in `O(n log k)`, con `k` massimo numero di intervalli simultanei. Un interval tree è utile per query dinamiche `overlaps(range)`; una sweep line è preferibile per layout batch ordinato; segment tree è utile soprattutto quando servono molte aggregate range query su coordinate discrete. Non introdurre una struttura più sofisticata prima di misurare `n`, churn e tipo di query.

Pseudocodice per colonne di sovrapposizione:

```text
sort intervals by (start, end, stable_id)
free_columns = min_heap()
active = min_heap by end

for interval in intervals:
    while active.min.end <= interval.start:
        release active.min.column into free_columns

    column = free_columns.pop_or_allocate()
    assign interval -> column
    active.push(end, column, interval)
```

L’ottimizzazione incrementale consiste nel rifare il layout soltanto sul **connected overlap component** che contiene l’intervallo modificato, purché le regole visive non abbiano dipendenze globali. Questa condizione deve essere dimostrata con test property-based.

**Read model.** Se un pannello richiede soltanto `has_modifications`, recuperare “snapshot di modifica completi” viola il principio di late enrichment. Linear ha pubblicamente adottato metadata scan e fetch payload soltanto dopo il filtraggio. Per DANTE è quindi razionale sperimentare endpoint/read model che restituiscano ID, revisioni, bit/enum di stato e soli campi necessari al rendering iniziale. citeturn336928view0

## Infrastruttura, osservabilità, mobile, ricerca, AI e solver

**Monolite modulare prima dei microservizi.** Nessuna evidenza raccolta mostra che la decomposizione di processo risolverebbe i segnali attuali di DANTE. Anzi, Slack mostra quanto sia necessario strumentare queue, HTTP e parsing anche quando i servizi esistono già; Linear mantiene PostgreSQL nel percorso autorevole pur aggiungendo un indice specializzato; Dropbox ha riscritto un componente soltanto quando il data model impediva progressi incrementali. citeturn446431view3turn336928view0turn336928view6

Un modulo dovrebbe diventare servizio separato quando esiste una combinazione misurabile di: necessità di scaling indipendente, fault isolation, runtime differente, workload con resource profile incompatibile o ownership/deployment realmente autonomi. “La query Timeline è lenta” non soddisfa nessuno di questi criteri da sola.

**Connection management.** Un pool riduce il costo di apertura delle connessioni, ma il suo `max_size` è anche un limite di concorrenza verso PostgreSQL. SQLAlchemy Async usa un pool compatibile asyncio e Psycopg dispone di pool con coda dei richiedenti. Aumentare worker ASGI senza coordinare pool e capacità PostgreSQL può soltanto spostare la coda. citeturn627646search5turn927556search9

Un modello di capacità minimale è:

```text
concurrency_db ≈ throughput_db × mean_db_service_time
```

da trattare come applicazione operativa della legge di Little, con percentili e burst gestiti separatamente. In pratica va misurato anche il pool wait time: un endpoint con 50 ms di SQL ma 300 ms di attesa pool non è un problema del planner.

**Cache distribuita.** Redis/Valkey non dovrebbe essere aggiunto come risposta predefinita a letture lente. Una cache distribuita introduce invalidazione, serialization, rete, memory pressure e semantica di failover. Se lo stesso read model può essere reso efficiente in PostgreSQL o mantenuto client-side con revisioni, la nuova infrastruttura può essere un costo netto. Linear è istruttiva: il team ha aggiunto un indice esterno quando la scala e la forma della query di delta sync lo richiedevano e ha mantenuto una slice autorevole PostgreSQL più fallback. citeturn336928view0

**Observability.** DANTE ha già OpenTelemetry/Grafana; la priorità è completare la correlazione, non aumentare il numero di dashboard. OpenTelemetry supporta strumentazione Python manuale/automatica; sul web lo stack browser OTel è tuttora qualificato come sperimentale in parte della documentazione, quindi Faro + Performance API può rimanere il segnale RUM primario mentre OTel fornisce trace context dove affidabile. citeturn408200search10turn408200search26turn408200search27

Un trace Home/Timeline utile dovrebbe apparire così:

```text
home.open
├─ route.resolve
├─ cache.restore
├─ organization.load
│  ├─ query-key A [cache/network]
│  └─ parse
├─ timeline.visible
│  ├─ timeline.fetch.priority-window
│  │  ├─ auth-context
│  │  ├─ pool.wait
│  │  ├─ sql.execute
│  │  ├─ db.serialize
│  │  ├─ pydantic.serialize
│  │  └─ network
│  ├─ client.parse
│  ├─ recurrence.merge
│  ├─ geometry
│  └─ react.commit
└─ timeline.up_to_date
   ├─ extended-window
   ├─ projection-checkpoint
   └─ reconciliation
```

Questo schema adatta esplicitamente il modello Slack `visible`/`up_to_date`. citeturn446431view3

**Browser RUM.** Long Animation Frames identifica frame oltre 50 ms e fornisce timing di rendering e attribuzione degli script; è più diagnostico del solo Long Tasks quando più task piccoli concorrono allo stesso frame. Il target Core Web Vitals “good” per INP è ≤200 ms, mentre DANTE può fissare internamente un target più aggressivo per il feedback locale, per esempio ~100 ms, senza dichiararlo equivalente a un requisito web standard. citeturn408200search0turn408200search7

Metriche DANTE consigliate:

| Metrica | Inizio | Fine | Esempio SLO iniziale da validare |
|---|---|---|---|
| `input_to_local_feedback` | evento input | primo paint che mostra conseguenza | p95 ≤100 ms su hardware target |
| `view_to_meaningful` | navigazione | contenuto utile visibile | definire da baseline |
| `ui_ready` | navigazione | interazioni primarie abilitate | definire da baseline |
| `mutation_ack` | dispatch | risposta API | separato dal commit percepito |
| `canonical_commit` | server receive | commit transaction | server-side |
| `reconcile` | ack | stato locale allineato | deve distinguere rollback/conflict |
| `projection_stable` | commit | checkpoint derivato visibile | separato dal commit |
| `cold_open` | processo/document load | UI pronta | cold caches |
| `warm_reopen` | route action | UI pronta da cache | warm caches |

I numeri diversi da ~100 ms sono intenzionalmente non prefissati: vanno ricavati dalla baseline controllata.

**Benchmark harness.** Dropbox ha ottenuto riproducibilità separando il motore di sync dalla UI e costruendo performance regression tests eseguibili localmente; il suo sistema Apogee veniva usato per individuare regressioni prima del rollout. Questo supporta direttamente l’idea di una suite DANTE con database usa e getta, dataset deterministici e UI di produzione. citeturn336928view7

La suite deve avere almeno dataset `small`, `normal`, `dense`, `pathological` e combinazioni cold/warm. Non usare soltanto medie: salvare p50/p95/p99, CPU, RSS, allocazioni, bytes transferred, SQL count, rows read/returned, DOM nodes, React commit time, LoAF e pool wait.

**Mobile.** React Native New Architecture elimina il vecchio bridge asincrono in favore di JSI e supporta concurrent rendering; Expo SDK recenti la rendono obbligatoria. La documentazione React Native avverte però che abilitarla non garantisce automaticamente un’app più veloce: bisogna che il precedente collo di bottiglia fosse nella serializzazione/bridge o che l’app sfrutti le nuove capacità. citeturn445402search0turn446431view5

React Native continua a distinguere JS frame rate da UI frame rate; a 60 Hz ci sono circa 16,67 ms per frame. Liste grandi, lavoro JS e animazioni sul thread sbagliato rimangono fonti reali di jank. citeturn445402search1

Per DANTE mobile va quindi misurato anche:

```text
startup cold/warm
JS thread busy time
UI thread frame misses
list mount/recycle count
SQLite/local-store latency
sync bytes
background wakeups
battery/energy
memory/RSS
```

Discord offre un caso concreto di investimento continuo su startup, rendering e Fabric, ma i suoi numeri non devono diventare target DANTE. citeturn956644search0turn446431view4

**Ricerca.** Il primo livello dovrebbe distinguere exact lookup, prefix/autocomplete, full-text e semantic retrieval. PostgreSQL può coprire le prime tre classi con B-tree/full-text/`pg_trgm`; pgvector può coprire ricerca vettoriale. Un indice vettoriale non sostituisce full-text per query esatte, filtri di sicurezza o ordinamenti deterministici.

L’indicizzazione AI/search deve inoltre essere **incrementale per revisione**:

```text
canonical revision R
  → content fingerprint
      → if unchanged: skip embedding
      → if changed: chunk delta
          → embeddings
          → index revision R
```

La permission filter deve essere applicata prima che contenuti non autorizzati possano entrare nel prompt o essere restituiti; revoca e tombstone devono propagarsi anche agli indici derivati. Questa è una conseguenza degli invarianti DANTE, non un dettaglio opzionale. fileciteturn0file0

**AI.** Latenza e costo devono essere separati in: retrieval, prompt assembly, model queue, time-to-first-token, token generation, tool calls e post-processing. Streaming migliora la latenza percepita, non il tempo totale della risposta. Una risposta AI non deve diventare un write canonico senza una operazione deterministica validata e autorizzata.

**Solver.** OR-Tools CP-SAT è progettato per problemi interi di constraint programming e scheduling e restituisce stati `OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `UNKNOWN`. Per DANTE il solver deve produrre una **proposta revisionata**, non modificare direttamente il piano canonico. citeturn445402search4turn445402search5

Pipeline consigliata:

```text
canonical snapshot @ revision R
        │
        ▼
 deterministic model builder
        │
        ▼
      CP-SAT
        │
        ▼
candidate plan + solver status + objective metadata
        │
   user/system acceptance
        │ expected_revision = R
        ▼
canonical transaction
```

Se lo snapshot è obsoleto al momento dell’accettazione, la mutation deve fallire o essere rivalutata. In questo modo il solver non viola optimistic concurrency, revoche o modifiche intervenute durante il calcolo.

## Schede tecniche, matrici e catalogo delle micro-ottimizzazioni

Le schede seguenti coprono esplicitamente i 17 campi richiesti. Per contenere la dimensione del documento, le tecniche strettamente correlate sono aggregate in famiglie; la numerazione resta identica a quella della missione.

**Scheda A — Invalidazione entity-aware e change-set.** **1 Definizione:** la mutation dichiara entità/revisioni realmente modificate. **2 Problema:** refetch globale e duplicazione. **3 Meccanismo:** mapping change-set → query coverage. **4 Architettura:** identity map + query metadata + dependency graph. **5 Implementazione:** response come l’esempio `changed:{activities:[...]}` sopra. **6 Casi reali:** TanStack Query supporta invalidazione mirata; Linear filtra metadata prima di arricchire. citeturn211504search5turn336928view0 **7 Evidenza:** da misurare in DANTE tramite request count/bytes/CPU. **8 Favorevole:** molte query sovrapposte. **9 Sfavorevole:** dataset minuscolo o invalidazioni rarissime. **10 Complessità:** media. **11 Manutenzione:** richiede disciplina di schema. **12 Prerequisiti:** stable IDs/revisioni, già dichiarati in DANTE. **13 Consistenza:** conservativa: in dubbio si invalida più ampio. **14 Maturità:** alta. **15 Alternative:** normalized cache globale, refetch totale. **16 DANTE:** applicabilità molto alta. **17 Esperimento:** replay identico con invalidazione globale vs change-set; confrontare API count, staleness, bytes e tempo di stabilizzazione.

**Scheda B — Cache persistente SWR.** **1:** render locale seguito da revalidation. **2:** round-trip su riaperture. **3:** RAM → IndexedDB → network. **4:** versioned cache entries con TTL/revision. **5:** hydration della query cache/read model. **6:** GitHub Issues 2026. citeturn956644search10 **7:** GitHub pubblica forte crescita dell’instant-navigation e cache hit, ma non trasferibile quantitativamente. **8:** dati letti spesso e modificati relativamente poco. **9:** authorization-sensitive state senza verifica, dati distruttivi o segreti mal protetti. **10:** media. **11:** migrazioni/eviction. **12:** cache schema/version, quota policy. **13:** PostgreSQL resta canonical; cache non autorizza writes. **14:** alta con IndexedDB. **15:** memoria-only, SQLite/OPFS. **16:** alta per Home/Timeline reopening. **17:** A/B locale con cold/warm browser, misurando `view_to_meaningful` e staleness.

**Scheda C — Delta sync con cursor/checkpoint.** **1:** trasferire cambiamenti da una revisione nota. **2:** full refetch ripetuti. **3:** ordered change feed + cursor opaco/checkpoint. **4:** snapshot iniziale, delta, tombstone, resync fallback. **5:** `GET /timeline/delta?cursor=C`. **6:** Google Calendar, Microsoft Graph, Todoist. citeturn463717search4turn463717search3turn463717search36 **7:** pattern maturo; nessun beneficio DANTE può essere quantificato prima del test. **8:** dataset persistente e riaperture frequenti. **9:** query completamente ad hoc senza identità stabile. **10:** alta. **11:** cursor lifecycle e compaction. **12:** monotonic change identity o log equivalente. **13:** tombstone e auth sono obbligatori. **14:** alta. **15:** polling snapshot, WebSocket full state. **16:** strategica ma potenzialmente molto alta. **17:** workload di 24 h di modifiche simulato; confrontare full refresh vs delta per bytes, rows, CPU e convergence latency.

**Scheda D — Materializzazione ricorrenze per coverage.** **1:** memorizzare quali intervalli sono già espansi per una revisione. **2:** espansioni ripetute di finestre sovrapposte. **3:** interval difference su coverage. **4:** source revision + coverage ranges + occurrence identity. **5:** esempio `[Nov,Jan)` sopra. **6:** concetto analogo alla sincronizzazione a finestre di Microsoft Calendar View, non identico internamente. citeturn463717search6 **7:** ipotesi DANTE. **8:** finestre sovrapposte e ricorrenze longeve. **9:** dataset minuscolo o regole mutate continuamente. **10:** medio-alta. **11:** invalidazione complessa. **12:** stable occurrence identities. **13:** deve preservare exception/tombstone/DST. **14:** pattern algoritmico maturo, implementazione domain-specific. **15:** expansion on-read completa. **16:** molto alta da sperimentare. **17:** generare finestre con 0/10/100/1.000 series e mutation localizzate; misurare occurrence recalculated per request.

**Scheda E — Late enrichment/read model stretto.** **1:** filtrare su metadata prima di caricare payload. **2:** I/O, JSON e allocazioni sprecati. **3:** prima ID/revision/routing, poi batch payload. **4:** two-stage pipeline. **5:** `SELECT id, revision ...` seguito da fetch batch dei soli survivor. **6:** Linear usa esplicitamente metadata scan + late enrichment. citeturn336928view0 **7:** Linear riporta riduzione I/O/JSON/memoria e tail più stabile. **8:** alto rejection/filter ratio o payload grandi. **9:** quasi tutti i candidati sopravvivono e il secondo round trip domina. **10:** media. **11:** due fasi da osservare. **12:** stable IDs. **13:** access check deve precedere payload leakage. **14:** alta. **15:** join completo one-shot. **16:** alta per indicatori/snapshot pesanti. **17:** confrontare bytes heap, rows fetched, serialization e wall-time.

**Scheda F — Concorrenza bounded.** **1:** eseguire `N` lavori indipendenti con massimo `k` contemporanei. **2:** serializzazione accidentale o fan-out illimitato. **3:** semaphore/worker pool + structured cancellation. **4:** TaskGroup + capacity limit. **5:** Python sopra. **6:** primitive ufficiali Python. citeturn627646search0 **7:** beneficio workload-specific. **8:** I/O indipendente. **9:** una sola risorsa seriale/lock globale; CPU-bound sotto GIL. **10:** bassa-media. **11:** tuning di `k`. **12:** operazioni semantically parallel. **13:** error semantics esplicite. **14:** alta. **15:** sequential, unbounded `gather`. **16:** alta per sorgenti ricorrenti se indipendenti. **17:** sweep `k=1,2,4,8,16` con pool wait, DB CPU e p95.

**Scheda G — SQL set-based + pipeline.** **1:** ridurre round-trip aggregando operazioni. **2:** N+1. **3:** SQL set operations o Psycopg pipeline. **4:** `VALUES`, `UNNEST`, `INSERT … SELECT`, batch. **5:** materializzare più candidate in una transazione. **6:** Psycopg documenta pipeline e `executemany`. citeturn927556search8 **7:** pipeline massimizza il beneficio con RTT alto e molti statement piccoli. **8:** molte piccole operazioni. **9:** singola query lunga. **10:** set-based medio; pipeline bassa-media. **11:** error handling. **12:** statement batchable. **13:** transazione e idempotenza invariati. **14:** set-based alta; pipeline Psycopg documentata come sperimentale. **15:** loop statement-by-statement. **16:** alta. **17:** statement count, RTT, WAL, lock time, total latency.

**Scheda H — Incremental geometry.** **1:** ricalcolare solo la componente influenzata. **2:** layout dell’intero giorno/finestra ad ogni edit. **3:** interval index + dependency closure. **4:** sweep/heap per layout, interval tree per affected set. **5:** pseudocodice sopra. **6:** Figma dimostra il principio più generale “compute less, cache incrementally”. citeturn336928view4 **7:** nessun benchmark DANTE ancora. **8:** edit locali in scene dense. **9:** layout con dipendenze globali. **10:** alta. **11:** invalidation correctness. **12:** determinismo geometry. **13:** visual correctness property tests. **14:** algoritmi maturi. **15:** full recompute. **16:** potenzialmente alta. **17:** fuzz di intervalli e confronto incremental/full per identicità bit-for-bit + CPU.

**Scheda I — Client/server tracing causale.** **1:** un trace per azione utente che attraversa browser/API/DB. **2:** metriche isolate non spiegano latenza. **3:** trace context + spans. **4:** root span per interaction. **5:** diagramma sopra. **6:** Slack. citeturn446431view3 **7:** Slack riporta capacità di individuare parsing, queue e retry patologici. **8:** sistemi multi-layer. **9:** sampling troppo aggressivo o cardinalità non governata. **10:** media. **11:** costo telemetry. **12:** propagation ID. **13:** non loggare PII nei tag. **14:** alta server-side, browser OTel meno maturo. citeturn408200search27 **15:** metriche aggregate. **16:** altissima. **17:** verificare che ogni apertura Timeline produca breakdown completo su campione controllato.

**Scheda J — SQLite/OPFS local replica.** **1:** store relazionale locale in WASM. **2:** IndexedDB scomodo per query locali complesse. **3:** SQLite in Worker + OPFS VFS. **4:** replica/read model locale. **5:** query timeline local-first. **6:** SQLite ufficiale documenta vari VFS OPFS. citeturn216976search8 **7:** nessun VFS è universalmente più veloce secondo la documentazione. **8:** grande replica relazionale offline. **9:** semplice query cache. **10:** alta. **11:** schema migration/worker/multi-tab. **12:** browser support e COOP/COEP a seconda del VFS. **13:** cifratura e revoca locale da progettare. **14:** media-alta, ecosistema ancora più complesso di IndexedDB. **15:** IndexedDB. **16:** strategica, non prima scelta. **17:** benchmark cross-browser e recovery/crash tests.

### Matrice decisionale delle evoluzioni principali

| Tecnica | Latenza | CPU | Memoria | Rete | Consistenza | Complessità | Reversibilità | Priorità di studio DANTE |
|---|---|---|---|---|---|---|---|---|
| Dedupe query/query-key | ++ | + | + | ++ | invariata | bassa | alta | **molto alta** |
| Invalidazione entity-aware | ++ | ++ | + | ++ | invariata se conservativa | media | alta | **molto alta** |
| Read model stretto | ++ | ++ | ++ | ++ | invariata | media | alta | **molto alta** |
| Batching/set-based | ++ | ++ | + | ++ | migliora atomicità se ben progettato | media | alta | **molto alta** |
| Coverage ricorrenze | ++ | ++ | – | + | delicata | medio-alta | media | **alta** |
| IndexedDB SWR | +++ percepita | + | – | ++ | staleness esplicita | media | alta | **alta** |
| Delta sync | ++ | ++ | – | +++ | richiede tombstone/cursor | alta | media | **strategica** |
| SQLite/OPFS | +++ offline | ++ | –– | +++ | replica complessa | alta | media-bassa | **solo dopo bisogno provato** |
| Redis/Valkey | + | + | – | ± | invalidazione complessa | alta operativa | media | **bassa senza hotspot provato** |
| Microservizi | ± | ± | – | – | più difficile | molto alta | bassa | **non giustificati ora** |
| WebGPU Timeline | pot. +++ | ++ | dipende | 0 | invariata | molto alta | bassa | **solo con DOM realmente dominante** |
| Python free-threaded | workload-specific | pot. ++ | – | 0 | invariata | media-alta | media | **benchmark mirato** |

I simboli sono una valutazione qualitativa e non rappresentano misure.

### Catalogo autonomo delle micro-ottimizzazioni

| Area | Tecnica | Beneficio potenziale | Rischio/nota |
|---|---|---|---|
| React | spostare transient drag state fuori da subscription globali | meno render | rischio di stato duplicato |
| React | stable callbacks/props dove realmente impediscono child render | meno reconciliation | memo indiscriminata può costare più del render |
| React | selector granulari | meno fan-out | selector costoso da memoizzare |
| React | evitare object/array creation nei path per-frame | meno GC | solo dopo profiling |
| TanStack | query key canonicali | dedup reale | richiede taxonomy coerente |
| TanStack | `select` per consumer stretti | meno render | selector deve essere stabile |
| Cache | coalescing single-flight di endpoint equivalenti | meno richieste | error fan-out condiviso |
| Cache | jitter su refresh | meno stampede | può aumentare staleness |
| Network | ETag/If-Match | meno payload/concurrency safety | gestione 304/412 |
| Network | batch endpoint per bootstrap correlato | meno RTT | evitare mega-endpoint permanente |
| Network | compressione Brotli per JSON/static | meno bytes | CPU compression da misurare |
| JSON | omettere campi non necessari | meno serialization/parser/GC | versionare contract |
| Python | evitare creazione ripetuta di validator/adapter | meno CPU | misurare |
| Python | `slots`/strutture compatte su oggetti caldi | meno memoria | ergonomia |
| Python | cache locale di timezone formatter/parser deterministici | meno CPU | key completa |
| Async | eliminare `await` sequenziali indipendenti | minor latency | bounded concurrency |
| Async | non condividere `AsyncSession` tra task | correctness | documentato da SQLAlchemy. citeturn627646search1 |
| SQL | eliminare N+1 | meno RTT | spesso massimo ROI |
| SQL | `SELECT` colonne strette | meno heap/serialize/network | evitare entity hydration inutile |
| SQL | keyset pagination | latenza stabile su pagine profonde | ordine totale richiesto |
| SQL | partial index su subset caldo | meno index size | predicato stabile |
| SQL | extended statistics | stime migliori su colonne correlate | limitazioni sulle join. citeturn927556search5 |
| SQL | `EXPLAIN SERIALIZE` | diagnosi output cost | non misura network. citeturn211504search7 |
| SQL | `UNNEST`/VALUES per batch | meno statement | attenzione cardinalità |
| DOM | `contain` | minore propagazione layout | può cambiare sizing |
| DOM | `content-visibility` | skip offscreen | interazione con virtualizer. citeturn408200search1 |
| DOM | observer condivisi | meno callback/allocazioni | gestione lifecycle |
| DOM | passive listener per scroll quando applicabile | minor blocking | non se serve `preventDefault` |
| Timeline | precompute formatter `Intl.DateTimeFormat` | meno setup ripetuto | locale/timezone nella key |
| Timeline | coordinate numeriche intermedie compatte | meno oggetti | leggibilità |
| Timeline | cache `(entityId, revision) → geometry` | meno recompute | invalidazione neighbor |
| Timeline | bucket giornalieri/settimana | meno candidate overlap | DST/all-day semantica |
| Recurrence | batch expansion | meno call overhead | conservare ordering |
| Recurrence | coverage interval set | meno re-expansion | invalidazione complessa |
| PostgreSQL | prepared statement su query molto ripetute | meno parse/plan | generic vs custom plan da osservare |
| PostgreSQL | vacuum/analyze per-table tuning | stabilità | non copiare config globalmente |
| Bundle | lazy load Inspector/pannelli rari | minore startup JS | primo uso più lento |
| Bundle | prefetch su intent | anticipa load | capacità/network budget |
| Mobile | recycler list | meno view mount/memoria | layout assumptions |
| Mobile | animazioni UI/native thread | meno jank JS | debugging complesso |
| Telemetry | sampling tail/error-aware | meno costo | non perdere rare regressioni |
| Telemetry | top-N LoAF per sessione | diagnostica con volume limitato | feature detection. citeturn408200search3 |

Il catalogo non implica implementazione indiscriminata. Una micro-ottimizzazione entra solo se il percorso è sufficientemente caldo da giustificare il costo cognitivo.

## Programma sperimentale, roadmap, anti-pattern, glossario e bibliografia

La prima fase non dovrebbe modificare l’architettura. Deve rendere **causali** i dati. Il benchmark controllato già in corso — build produzione, Chromium, PostgreSQL disposable — è esattamente la direzione corretta secondo le pratiche osservate in Dropbox e Slack. citeturn336928view7turn446431view3

**Protocollo di baseline.** Generare database fixture con seed deterministico e almeno quattro densità. Ogni scenario deve essere eseguito cold process/cold browser cache, warm process/cold application cache, warm application cache e dopo una sequenza realistica di mutation. Il numero di run deve essere sufficiente a stimare distribuzioni, non soltanto una mediana. La telemetria sotto test deve essere identica o esplicitamente comparata con e senza instrumentation per quantificarne l’overhead.

**Esperimenti prioritari e falsificabili:**

| Esperimento | Variante A | Variante B | Metriche decisive | Esito che falsifica l’ipotesi |
|---|---|---|---|---|
| Duplicazione organizzazione | comportamento attuale | single-flight/query-key unificate | request count, wall time, bytes | nessuna riduzione sul critical path |
| Finestra Timeline | 43 giorni eager | 5 giorni eager + estensione idle | `visible`, up-to-date, navigation back | peggioramento percepibile in scroll normale |
| Snapshot indicatori | payload completi | read model minimale | DB serialize, bytes, parse, heap | payload non contribuisce materialmente |
| Ricorrenze | sequenziale | bounded `k` | materialization p95, pool wait, DB CPU | contention annulla il guadagno |
| Materializzazione | per-candidate | set-based batch | statement count, WAL, lock time | batch peggiore per lock/plan |
| Geometry | full recompute | affected component | JS CPU, LoAF, correctness | affected set ≈ full set |
| Invalidation | globale | entity-aware | refetch count, convergence | bug/staleness o beneficio trascurabile |
| Cache | network-first | IndexedDB SWR | warm reopen, staleness | low reuse / write rate troppo alto |
| SQL planner | piano attuale | indice/statistics candidate | buffers, rows, serialize | write cost > read gain |
| Pipeline | request-response | Psycopg pipeline | RTT fraction | query execution domina RTT |
| Free-threaded | CPython default | free-threaded | throughput/CPU/RSS | memoria/overhead supera throughput |
| Local replica | IndexedDB | SQLite/OPFS | local query p95, startup, storage | complessità senza vantaggio |

**Interventi incrementali.** I primi candidati sono quelli reversibili: tracing completo; SQL count e payload accounting; canonicalizzazione delle query key; eliminazione delle letture per-card; endpoint stretti; batching set-based; bounded concurrency; cache dei calcoli temporali deterministici; incremental geometry; tuning di indici/statistiche solo con plan reali. Nessuno richiede cambiare la canonicalità PostgreSQL.

**Interventi intermedi.** Dopo misure positive: persistent SWR per Home/Timeline; cursor per changed entities; occurrence coverage; push hint via WebSocket/SSE con pull delta autorevole; read model persistente specifico per Timeline; background prefetch limitato.

**Evoluzioni strategiche.** Solo dopo prova di necessità: replica locale SQLite; sync engine completo; CDC; indice secondario specializzato; componenti Rust per hot path CPU-bound; WebGPU; separazione di servizi. Linear è un buon modello di prudenza: il suo indice secondario è integrato tramite CDC, shadow comparison, authoritative overlap e fallback PostgreSQL, non introdotto come scorciatoia priva di meccanismi di sicurezza. citeturn336928view0

### Anti-pattern da escludere

1. **Ottimizzare la mediana storica senza trace causale.** Le mediane 730–793 ms non dicono se il costo è SQL, network, serialization, client parse, recurrence o render. fileciteturn0file0  
2. **Global invalidation by default.** TanStack Query consente invalidazione selettiva; il refetch totale deve essere fallback di correttezza, non semantica primaria. citeturn211504search5  
3. **`Promise.all` / `asyncio.gather` non bounded su workload DB.** Trasforma latenza in contention.  
4. **Cache senza revision/context key.** È particolarmente pericolosa con timezone, autorizzazioni e recurrence exception.  
5. **Optimistic UI che nasconde il rifiuto canonico.** Feedback locale e persistenza devono avere stati visibili distinti.  
6. **CRDT per ogni dato.** Notion mostra un uso mirato al rich-text, non l’eliminazione del server-authoritative model. citeturn336928view3  
7. **Redis prima di sistemare query, payload e duplicazioni.** Aggiunge un secondo problema di consistenza.  
8. **Partitioning per moda.** PostgreSQL documenta costi di planning/memoria quando le partizioni diventano eccessive. citeturn927556search4  
9. **WebGPU perché “GPU = veloce”.** Figma documenta CPU submission overhead, fallback e differenze semantiche significative. citeturn336928view5  
10. **Free-threaded Python come upgrade trasparente.** Python documenta overhead e compatibilità incompleta delle estensioni. citeturn211504search8  
11. **Microservizi come performance fix.** Aggiungono rete, failure modes e osservabilità prima di aver eliminato il lavoro inutile.  
12. **Materialized view senza strategia di freshness.** “Più veloce” non è sufficiente se `projection_stable` diventa imprevedibile.  
13. **Tombstone scaduti troppo presto.** Possono consentire la resurrezione da client offline.  
14. **Read replica usata per read-after-write senza session consistency.** La latenza di replica deve essere parte della semantica della UI.  
15. **Benchmark in development mode.** React Native segnala esplicitamente che il dev mode altera significativamente le prestazioni; lo stesso principio vale per bundler e instrumentation di sviluppo. citeturn445402search1

### Questioni aperte che il repository e le misure devono risolvere

La ricerca esterna non può stabilire: quale quota delle 730–793 ms sia server vs client; quante delle 844 richieste siano realmente duplicate; se la finestra 43 giorni sia necessaria all’interazione immediata; quante ricorrenze tipiche e patologiche esistano per utente; quale sia la cardinalità media della componente di overlap; se Pydantic serialization sia visibile nel profilo; quanto incida la risoluzione del contesto applicativo; quante query producano misestimate significative; quale sia il pool wait p95; se il browser effettui long frames durante layout o durante parsing; quanta informazione sia riutilizzabile al reopen; e quanto frequentemente proiezioni e materializzazioni cambino dopo il commit. Queste restano **IPOTESI DANTE**, non possono essere risolte mediante benchmark di prodotti terzi. fileciteturn0file0

### Glossario operativo

**Canonical state:** stato la cui versione è autorevole per la semantica del sistema; per DANTE è PostgreSQL. **Projection:** rappresentazione derivata e ricostruibile. **Read model:** vista derivata ottimizzata per una lettura. **Checkpoint/cursor:** riferimento alla posizione nota in uno stream di cambiamenti. **Tombstone:** informazione persistente che rappresenta una cancellazione e impedisce resurrezione. **SWR:** serve uno stato stale utilizzabile e aggiorna in background. **Single-flight:** richieste concorrenti equivalenti condividono una singola esecuzione. **Structural sharing:** mantenimento delle reference per le parti immutate di una struttura, come fa TanStack Query sui dati JSON compatibili. citeturn211504search4 **Late enrichment:** filtrare su metadati leggeri e caricare il payload completo soltanto dei survivor, come nel delta sync Linear. citeturn336928view0 **Coverage:** intervallo per cui una proiezione/materializzazione è nota completa a una determinata revisione. **LoAF:** Long Animation Frame, frame di rendering oltre la soglia di 50 ms osservabile tramite Performance API. citeturn408200search0 **Optimistic overlay:** modifica locale provvisoria sovrapposta allo stato confermato. **Reconciliation:** allineamento tra overlay locale e risultato canonico. **CRDT:** struttura replicata le cui operazioni concorrenti sono mergeable deterministicamente secondo il modello definito. citeturn216976search0turn216976search5

### Bibliografia primaria verificata e stato di maturità

1. **React 19 / React Compiler / Transitions / Performance Tracks.** Documentazione React; al 15 dicembre 2026 la pagina versioni indica React 19.3 come release più recente, mentre DANTE dichiara 19.2.8. citeturn211504search0turn211504search2turn211504search3  
2. **TanStack Query — render optimization, invalidation, polling/dedup.** Documentazione ufficiale. citeturn211504search4turn211504search5turn211504search6  
3. **PostgreSQL 18 release e documentazione.** AIO, skip scan, join/hash improvements, temporal constraints, EXPLAIN SERIALIZE/WAL, partitioning, extended statistics, autovacuum. citeturn927556search0turn927556search1turn211504search7turn927556search4turn927556search5turn927556search6  
4. **Python 3.14.** asyncio TaskGroup e free-threaded CPython. citeturn627646search0turn211504search8turn211504search9  
5. **SQLAlchemy 2.0 Async.** AsyncSession, pooling e implicit I/O. citeturn627646search1turn627646search5  
6. **Psycopg 3.** Pipeline mode e connection pools. citeturn927556search8turn927556search9  
7. **Google Calendar.** Incremental sync, ETag, recurring instances. citeturn463717search4turn463717search9turn463717search8  
8. **Microsoft Graph.** Delta query e calendar-view incremental sync. citeturn463717search2turn463717search6  
9. **Apple EventKit.** Eventi, recurrence e database-change notifications. citeturn463717search22turn463717search13turn463717search30  
10. **Todoist Sync API.** Batch read/write e sync token incrementale. citeturn463717search36turn463717search37  
11. **Linear Engineering 2026.** Delta-sync read path, PostgreSQL + CDC + indice metadata + late enrichment + authoritative overlap. citeturn336928view0  
12. **GitHub Engineering 2026.** IndexedDB cache, RAM cache, SWR, preheating e service worker per Issues. citeturn336928view1turn956644search10  
13. **Figma Engineering.** Incremental computation del Layers Panel e migrazione WebGPU con fallback. citeturn336928view4turn336928view5  
14. **Notion Engineering.** Offline storage SQLite e CRDT rich-text. citeturn336928view2turn336928view3  
15. **Slack Engineering.** Client tracing, separazione `visible`/`up_to_date`, queue/network/parse e retry diagnosis. citeturn446431view3  
16. **Dropbox Engineering.** Nucleus sync engine, invariant-driven data model e performance regression testing. citeturn336928view6turn956644search7turn336928view7  
17. **Discord Engineering.** React Native performance e Fabric rollout 2026. citeturn956644search0turn956644search1turn446431view4  
18. **VS Code.** Extension Host, lazy activation e performance isolation. citeturn956644search11  
19. **Automerge e Yjs.** CRDT, sync protocol, IndexedDB adapter e state-vector delta. citeturn216976search0turn216976search2turn216976search6  
20. **SQLite WASM/OPFS.** Storage persistente e trade-off dei VFS. citeturn216976search8  
21. **Web Platform.** `content-visibility`, containment, Temporal, Long Animation Frames e Performance API. citeturn408200search1turn408200search5turn216976search7turn408200search0turn408200search20  
22. **OpenTelemetry.** Python instrumentation e stato sperimentale di parte del browser instrumentation stack. citeturn408200search10turn408200search27  
23. **React Native / Expo.** New Architecture, JSI, concurrent rendering e stato dell’ecosistema 2026. citeturn445402search0turn446431view5  
24. **Google OR-Tools.** CP-SAT e constraint scheduling. citeturn445402search4turn445402search5

La direzione complessiva raccomandata è quindi **misurare → eliminare lavoro inutile → rendere incrementale il lavoro restante → separare feedback da canonicalità → spostare localmente le letture ripetute → introdurre nuovi sottosistemi solo quando il profilo dimostra che il livello precedente è insufficiente**. È una strategia coerente sia con gli invarianti DANTE sia con i casi più forti emersi dalla ricerca: Figma riduce il calcolo prima di cambiare renderer, GitHub usa cache e preheating prima di pretendere backend “istantanei”, Linear mantiene PostgreSQL autorevole anche dopo aver esternalizzato un indice, Dropbox ha reso invarianti e testabilità parte del data model, e Slack misura ciò che l’utente vede separatamente da ciò che il server ha già aggiornato. citeturn336928view4turn956644search10turn336928view0turn336928view6turn446431view3