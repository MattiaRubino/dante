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