# 01 · Ricognizione del candidato

[Indice V00](README.md) · [Fonti fissate](fonti.md) · [Rischi di V01](03-primo-percorso.md)

## 1. Il percorso effettivo

| Punto verificato | Comportamento letto nel codice | Conseguenza per il primo verticale |
|---|---|---|
| [Bootstrap Web](../../../../apps/web/src/main.tsx), [route protetta](../../../../apps/web/src/routes/_app.tsx) | TanStack Router e Query sono già montati. La route smonta gli editor quando osserva il logout | Usare il ciclo della shell e isolare le letture per contesto autenticato |
| [Pagina globale](../../../../apps/web/src/routes/_app.worlds.tsx) | Rende AppPlaceholderPage se non è attivo il figlio. Altrimenti restituisce Outlet | Sostituire il contenuto globale mantenendo il figlio raggiungibile anche per URL diretto |
| [Dettaglio](../../../../apps/web/src/routes/_app.worlds.$worldId.tsx) | Normalizza il token e lo cerca nel catalogo deterministico. Un ID non risolto riporta a /worlds | Inserire il risolutore autorizzato prima di montare il dettaglio reale. Un token normalizzato da solo non autorizza nulla |
| [Ingresso Home](../../../../apps/web/src/routes/_app.home.tsx) | Risolve il nome della tessera con resolveWorldFocusWorldByLabel, prepara la transizione e naviga per ID | I nomi personalizzati non possono usare questa risoluzione. Lasciare intatto il percorso dimostrativo finché non se ne decide la sostituzione |
| [Catalogo dimostrativo](../../../../apps/web/src/features/world-focus/model/world-focus-fixtures.ts) | Dieci identità finite, tra cui body, music e travel | Non sono record dell'account. Non importarli automaticamente al primo accesso |
| [Descrittore](../../../../apps/web/src/features/world-focus/model/world-focus-identity.ts) | Richiede ID, etichetta e descrizione non vuoti | Il modulo con solo nome ha bisogno di un tipo distinto o dell'evoluzione documentata del descrittore |
| [Transizione](../../../../apps/web/src/features/world-focus/model/world-focus-transition.ts) | Origine Home o Worlds e rettangolo temporaneo con validità di 5 secondi | Alla scadenza aprire senza dipendere dall'animazione. Il ritorno non può dipendere solo dal rettangolo |
| [Pagina Focus](../../../../apps/web/src/features/world-focus/ui/world-focus-page.tsx) e [host](../../../../apps/web/src/features/world-focus/ui/world-focus-workspace-host.tsx) | La pagina usa un tipo legato alle fixture e monta più provider. L'host gestisce il cursore di interazione | Isolare l'adattamento dei dati, non forzare un nuovo ID nel tipo chiuso. Ricontrollare ogni provider prima di riutilizzarlo |
| [Configurazione](../../../../apps/web/src/features/world-focus/model/world-focus-composition-config.ts) e [compositore](../../../../apps/web/src/features/world-focus/model/world-focus-composition-plan.ts) | Configurazione v1 con visibilità, blocco e prominenza. Il compositore gestisce ampiezze discrete e priorità | Una preferenza locale non è una pagina persistita. Nessuna conversione generica senza prova del significato |
| [Chat Home](../../../../apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) e [tipi](../../../../apps/web/src/features/home/ui/ai-surface/surface-types.ts) | AISurface ha ID dante-chat, gestione del focus, caricamento differito della conversazione e sessione con dati autenticati | Riutilizzare la presentazione tramite un confine pubblico. Evitare copie di sessione e invii involontari nel mock |
| [Dipendenze](../../../../dependency-cruiser.config.mjs) e [API pubblica](../../../../apps/web/src/features/world-focus/index.ts) | Le route attraversano gli export pubblici. World Focus non può dipendere dagli interni Home | Un import diretto di AISurface dentro world-focus/ui violerebbe la regola del progetto |
| [API client](../../../../packages/api-client/src/index.ts), [runtime](../../../../packages/api-client/src/runtime/client.ts), [script](../../../../package.json) | Il progetto offre un runtime e una generazione del client da contratto | Verificare le esportazioni effettive prima dell'uso. Non modificare a mano il codice generato |

### Il perimetro di riuso

Il [checkpoint World Focus](../../../../docs/frontend/home/world-focus-current-checkpoint.md) documenta un percorso frontend locale e distingue decisione locale, ricevuta ed effetto. La [specifica prodotto](../../../../docs/frontend/home/world-focus-product-contract.md) consente un primo accesso utile senza completamento AI. La [piattaforma](../../../../docs/frontend/home/world-focus-platform-contract.md) distingue composizione stabile, adattiva ed effimera. Questi principi restano utili. I componenti di conversazione e personalizzazione esistenti richiedono una verifica di compatibilità con il contesto reale. Non è stato dimostrato un ciclo persistente di creazione e rimozione dei nuovi Mondi in questa ricognizione.

## 2. Struttura protetta e margine di modifica

[WF0](../../../../docs/frontend/home/world-focus-structural-contract.md) assegna la Topbar ad AppShell e preserva dettaglio dedicato, regioni, geometria e responsabilità. Sono verificabili il [contratto macchina](../../../../prototypes/frontend/shared/contracts/world-focus-structure.contract.json), la [matrice](../../../../prototypes/frontend/shared/contracts/world-focus-shell-responsive.matrix.json) e le difese [Q0](../../../../tests/prototypes/world-focus-preprod-contracts.py), [Q1](../../../../apps/web/src/features/world-focus/ui/world-focus-page.test.tsx) e [Q2](../../../../apps/web/e2e/world-focus.spec.ts). Il dettaglio protetto e la panoramica ancora vuota sono due superfici diverse.

- **Panoramica.** Progettare la nuova esperienza entro l'outlet della shell. Non spostare Topbar, cambiare l'apertura Home o montare il dettaglio come secondo overlay.
- **Dettaglio.** Prima opzione proposta, far convivere barra, chat e contenuti entro il workspace già proprietario dello spazio. Conservare visualFrame e shellControls nei ruoli attuali.
- **Se l'area risulta insufficiente.** Mostrare l'alternativa con misure e impatto. Una modifica intenzionale delle regioni o della geometria congelata richiede la decisione esplicita prevista da WF0, aggiornamento sincronizzato di specifica e contratti macchina, implementazione, prove e verifica visiva. Nessun indebolimento preventivo dei test.
- **Adattamento grafico.** L'attuale cornice ellittica è un vincolo strutturale da esaminare, non una scelta automatica per la nuova panoramica. Prima della decisione non estendere il congelamento a regioni che WF0 non governa.

## 3. Concorrenza con lo sviluppo AI

Istantanea precedente alla consegna V00. [Confronto remoto](https://github.com/MattiaRubino/dante/compare/e0930b613abbd7753483e08765b9ebd4521e812c...a48b20902ebabd379af374c37a9d0812b62b9095) dal branch Mondi verso il candidato AI. Rispetto alla base comune `988804ba38`, il candidato AI ha 28 commit propri e il branch Mondi uno. Il confronto ha restituito 135 file, senza percorsi sotto `apps/web/`. Questo riscontro non certifica un merge pulito né compatibilità semantica. Il componente chat letto nelle due istantanee è uguale. La mappa applicativa e i documenti sulla conoscenza personale si sono invece evoluti.

| Area coinvolta | Prima di iniziare un verticale | Prima di integrarlo |
|---|---|---|
| Frontend | Confrontare route, API pubbliche, shell, CSS globali, i18n e sessione | Eseguire i percorsi Home, pagina diretta e ritorno. Controllare le dipendenze vietate |
| Backend | Leggere [handoff](../../../../docs/workstreams/44-implementation-plan/b00.md), [mappa](../../../../docs/workstreams/44-implementation-plan/componenti.md), [piano 44](../../../../docs/workstreams/44-implementation-plan/README.md) e produttori presenti | Confrontare autorizzazione, operazioni idempotenti e semantica di revoca con i nuovi contratti AI |
| Database e client | Controllare testa reale delle migrazioni, [Dictionary](../../../../docs/database/dictionary/scope.json), contratto OpenAPI e client | Gestire eventuali teste concorrenti secondo il processo Dante, rigenerare e rieseguire verifiche |
| Documentazione | Distinguere il piano Mondi dalle attività AI e dagli studi storici | Aggiornare solo i riferimenti impattati e mantenere il collegamento al commit delle prove |

Durante la revisione il ramo AI ha aggiunto modifiche al controllo del budget della chat e al Dictionary. Prima di V01 verificare la testa delle migrazioni sul ramo scelto e non prenotare adesso un numero. La simulazione della chat non deve invocare il gateway reale né produrre addebiti. Per V08 rivalutare il percorso di ammissione e contabilizzazione attraverso il titolare AI.

Usare i riferimenti correnti per lo sviluppo e quelli fissati in [fonti](fonti.md) per riprodurre questo audit. Ripetere il confronto all'apertura e alla chiusura del verticale e prima di toccare un confine condiviso. Il confronto è una lettura. Non esegue un merge.

## 4. Cosa non possiamo ancora concludere

Questa è una lettura dei file e dei contratti del repository. Non attesta la revisione installata su PostgreSQL, l'esistenza di dati persistenti nel browser dell'utente, il tempo di rendering o l'aspetto reale su una macchina specifica. In V01 rilevare la baseline visiva, eseguire le prove esistenti e censire chiamanti esterni e stato locale prima della prima sostituzione.
