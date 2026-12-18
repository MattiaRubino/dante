# Mappa bibliografica — audit v0.7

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
