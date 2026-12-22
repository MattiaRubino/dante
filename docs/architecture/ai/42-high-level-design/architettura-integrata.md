# Dante AI · Architettura integrata e consegna

[Decisioni vincolanti](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [H01–H26](consolidamento.md#capitoli) · [Specifiche](../43-low-level-design/README.md) · [Piano 44](../../../workstreams/44-implementation-plan/README.md) · [Confronti e codice](riscontri-finali.md)

**22 dicembre 2026 · Edizione per la consegna alla progettazione esecutiva.** Il sistema comprende la chat generalista e l’assistente operativo personale sul server Dante. I capitoli H01–H26 rimangono la descrizione per responsabilità. Qui si decide come comporli nelle stesse superfici. Il 43 definisce le interfacce che attraversano più moduli. Il 44 stabilisce l’ordine in cui introdurle. Questa edizione non promuove il candidato in produzione.

## 1. Autorità documentale e riuso

| Domanda | Fonte da usare | Conflitto da evitare |
|---|---|---|
| Che cosa è stato concordato? | [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) e [sei rettifiche](convergenza.md#decisioni) | Le opzioni storiche non riaprono memoria B+C, livelli A–D, apprendimento, ibrido e qualità configurabile. |
| Che cosa fa la chat di partenza? | [Specifica Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/frontend/home/chat.md), codice e prove del candidato. La [baseline applicativa](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) distingue fasi, sperimentazioni ed estensioni. | Le descrizioni della 1.3 precedono azioni e piano della fase 2. Trattare le evidenze DEV/UAT come riferite alla loro versione. |
| Quale comportamento preservare? | Contratti di dominio, regole prodotto, autorizzazioni e specifiche UI effettive sulla base destinataria. | Non usare questa proposta per indebolire le conferme già imposte, alterare un dominio o introdurre controlli visivi non approvati. |
| Quale comportamento progettare? | HLD, profili operativi e integrazioni del 43, con versione esplicita. | Per compatibilità mantenere la via esistente finché la sostituta non copre gli stessi invarianti. Residuo di prodotto vero o conflitto autorevole blocca solo la parte interessata. |
| Come realizzarlo? | [44](../../../workstreams/44-implementation-plan/README.md), con verifica del ramo al momento della consegna. | Il ramo di ricerca è orfano. Non fonderlo alla cieca nel codice. |

## 2. Un messaggio, più responsabilità

```mermaid
flowchart TD
  A["Home e cronologia"] --> B["Ammissione del turno"]
  B --> C["Clausole e riferimenti"]
  C --> D["Letture autorizzate"]
  C --> E["Controlli e stop"]
  D --> F["Decisione e piano"]
  F --> G{"Conseguenza ammessa?"}
  G -->|Sì| H["Proprietario e ricevuta"]
  G -->|Serve una scelta| I["Proposta versionata"]
  D --> J["Composizione verificata"]
  E --> J
  I --> J
  H --> J
  H --> K["Incarico indipendente"]
  K --> L["Pannello e controllo"]
  J --> A
```

Il diagramma mostra il caso generale. Il dialogo puro può terminare dopo la composizione. La memoria riceve candidati ammessi per finalità e legami di origine anche da un turno privo di azioni. La contabilità interviene a ogni chiamata onerosa, incluse interpretazioni fallite. Il gateway non è un proprietario di dati personali. L’accesso si verifica a ogni confine, compresa la lettura del risultato.

**Punto di verità per la persona.** Un solo turno può avere testo concluso, una proposta in attesa, un incarico in corso e una spesa ancora da riconciliare. La Home legge una composizione per clausola. Un numero unico di avanzamento sarebbe fuorviante. Ogni esito mostra solo il fatto più forte sostenibile dal suo proprietario. La cancellazione della chat rimuove il percorso di accesso conversazionale. La gestione di incarichi autonomi validi passa dall’inventario autorizzato.

## 3. Decisioni di integrazione

**Passaggi fra automazioni.** Un fatto di dominio rimane utilizzabile per le letture ammesse e per gli incarichi esistenti. L’eventuale avvio di un altro lavoro automatico richiede una [causa dimostrabile e un passaggio esplicito](cicli-automazioni.md#passaggi). La regola attraversa le famiglie F03, F06–F11 e F13–F17, comprese le modifiche reinserite da un connettore. [Protocollo](../43-low-level-design/cicli-automazioni.md) · [Vincoli per blocco](../../../workstreams/44-implementation-plan/cicli-automazioni.md#sequenza).

| Area | Scelta esecutiva iniziale | Cosa si evita |
|---|---|---|
| Trasporto | Conservare invio HTTP autenticato, rilettura della finestra e messaggio concluso. Stato degli effetti separato, aggiornato da una lettura circoscritta. | Introdurre un secondo proprietario dell’esecuzione nel browser o una dipendenza dal flusso del provider. |
| Conversazione | Una struttura a rami, messaggi immutabili e riferimenti al percorso visto. Rigenerare crea una nuova generazione conversazionale senza nuova facoltà operativa. | Riapplicare un comando perché si vuole una spiegazione diversa. |
| Coordinamento | P1 per percorsi deterministici coperti, P2 per analisi delle relazioni, P3 per riaprire dipendenze precise. Solo l’applicazione pianifica gli effetti. | Un agente per modulo e un ciclo indefinito di autocorrezione. |
| Interfacce | Mantenere i quattro ingressi Home, aggiungere una lettura tipizzata di conseguenze e l’adattatore di controllo per incarichi. Backend FastAPI/Pydantic, client derivato dal contratto, React e TanStack Query nel candidato. | Rompere i client precedenti o introdurre parsing di frasi come prova di successo. |
| Memoria | Sostegni per campo, validità e conoscenza distinte, ritiro sincrono del riuso e pulizia tracciabile. Preferenze confermate importate con lo stesso ambito. | Copia automatica di tutta la chat nel profilo e ritiri affidati soltanto all’indice. |
| Piano e azioni | Disponibilità nativa, CP-SAT per i problemi vincolati pertinenti e verificatore indipendente. Comando del proprietario, conferma dove prescritta. | Trasformare una simulazione o una preferenza in permesso. |
| Esercizio | Monolite modulare, PostgreSQL, lavoro durevole per le sole promesse oltre turno, processo di controllo indipendente dalla generazione. | Secondo database di verità, broker o orchestratore distribuito introdotti per principio. |

## 4. Percorsi completi che determinano la qualità

**Conversazione e conoscenza.** «Oggi vorrei correre, mangio alle 12 e ho comprato una macchina fotografica». In modalità esempio o citazione analizzare solo il significato. Se è un racconto effettivo, conservare distinti intenzione giornaliera, indicazione ambigua sul pasto ed episodio di acquisto. L’acquisizione ammessa non impone un appuntamento o un possesso attuale. Se la persona aggiunge «trovami 45 minuti prima di pranzo» nasce una lettura con limite. Se precisa «era domenica scorsa» correggere il campo cui si riferisce o chiedere quale, senza spostare tutte le date per analogia. Il risultato deve rendere chiaro cosa è stato realmente salvato quando rilevante.

**Modifica e interruzione.** «Sposta solo la lezione di sabato, anzi fammi prima vedere». Il percorso produce un’anteprima. Una conferma successiva segue il contratto del servizio, con vista e stato correnti. Una risposta rigenerata, una frase citata e un altro ramo non riusano il potere precedente. Se uno stop arriva dopo la modifica confermata, conservare la ricevuta e distinguere l’eventuale seguito ancora fermabile. La persona che riapre la chat non deve indovinare se ripetere l’azione.

**Richiesta condizionale e cancellazione.** Una domanda di disponibilità può terminare con una finestra trovata, senza alcun lavoro futuro. Se ricorrono le condizioni H05 si registra l’incarico sul server. Dopo la rimozione della chat un incarico indipendente resta controllabile dal suo inventario. Se perde una fonte indispensabile sospendere il passo e distinguere incapacità temporanea, revoca e indisponibilità definitiva. La ricostruzione delle proiezioni non può far tornare la fonte eliminata.

**Consiglio e adattamento.** Una variazione di durata osservata porta a una stima con copertura. Una scelta obbligata non cambia E2. Un metodo alternativo con esito diverso richiede un confronto esplicito. Un suggerimento alla visita, una richiesta di monitoraggio e un’interruzione usano regole distinte. Cambiare profilo di qualità può aumentare le risorse ma lascia invariati i poteri.

## 5. Copertura delle 17 famiglie

F01–F17 sono indici di verifica trasversale. Non creano un’altra roadmap. La colonna finale collega ogni famiglia a un contratto di implementazione.

| Famiglia | Capitoli | Scelta o vincolo che deve arrivare nel codice |
|---|---|---|
| F01 Conversazione | H01, H05–08 | [Rami, citazioni, ripetizioni e rigenerazione](../43-low-level-design/chat-home.md#rami) |
| F02 Trasporto | H03, H05, H16, H21 | [Ripresa, polling e condizioni per eventi](../43-low-level-design/chat-home.md#recupero) |
| F03 Orchestrazione | H04–07, H12, H16 | [Sequenza, cancellazione e limiti](../43-low-level-design/regia-modelli.md#regia) |
| F04 Prompt e contratti | H07, H18, H20 | [Manifesto, istruzioni e parser](../43-low-level-design/regia-modelli.md#profili) |
| F05 Contesto | H08, H10, H18 | [Composizione, provenienza e riuso](../43-low-level-design/regia-modelli.md#contesto) |
| F06 Memoria | H09, H19, H24 | [Campi, origine e ritiro](../43-low-level-design/dati-personali.md#memoria) |
| F07 Ricerca | H08, H10, H17 | [Interrogazione e invalidazione](../43-low-level-design/dati-personali.md#ricerca) |
| F08 Apprendimento | H11, H12, H25 | [Coorti e neutralità](../43-low-level-design/dati-personali.md#scelta) |
| F09 Piani | H12, H13, H19 | [Decisione e controfattuale](../43-low-level-design/operazioni.md#piano) |
| F10 Proattività | H05, H14, H16 | [Griglia, occasioni e silenzio](../43-low-level-design/operazioni.md#contatto) |
| F11 Strumenti | H15–18 | [Registro operazioni e conferma](../43-low-level-design/operazioni.md#strumenti) |
| F12 Inferenza | H18, H21, H22 | [Scelta, tempo e costo](../43-low-level-design/regia-modelli.md#rotte) |
| F13 Database | H16, H19, H24, H26 | [Vincoli, proprietà e migrazione](../43-low-level-design/dati-personali.md#schema) |
| F14 Sicurezza | H03, H15, H20 | [Confini e rifiuti verificabili](../43-low-level-design/regia-modelli.md#confini) |
| F15 Esperienza utente | H01, H07, H08, H23 | [Composizione e interazione](../43-low-level-design/chat-home.md#vista) |
| F16 Esercizio | H21–26 | [Indicatori, diagnosi e rientro](../43-low-level-design/operazioni.md#esercizio) |
| F17 Compatibilità | Tutti | [Ordine e responsabilità di consegna](../../../workstreams/44-implementation-plan/README.md) e [tracciabilità](../../../workstreams/44-implementation-plan/copertura.md) |

## 6. Criterio di completamento

Per sviluppare si usa una porzione con ingresso, proprietario, dato, prova, rifiuto e rientro definiti. Per attivarla occorrono le evidenze sulla versione effettiva. Restano distinti i [tre confronti condizionali](consolidamento.md#confronti) e le verifiche di correttezza. Il trasporto a eventi resta fuori dal percorso iniziale. Non costituisce un quarto esperimento prioritario. Nessuna estensione automatica a Mondi, avatar, caricamento documentale completo, addestramento o piani commerciali.
