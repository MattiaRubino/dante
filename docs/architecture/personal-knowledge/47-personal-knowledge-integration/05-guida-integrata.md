# 47.5 · Come innestare i cinque approfondimenti nel lavoro AI

[Mandato e D1–D5](03-consegna.md) · [Percorso verticale e codice da ispezionare](04-guida-codex.md) · [Casi proposti](06-prove.md) · [Lettura di prodotto](../45-personal-knowledge-hld/00-come-funziona.md)

**Stato del 23 dicembre 2026.** Studio sul candidato [e03d12949](https://github.com/MattiaRubino/dante/tree/e03d12949aaef80755d2a86aa3c13a04ca23af1e). Le regole osservate qui sono riferite a quel commit. Le estensioni proposte richiedono approvazione e qualificazione. Il registro 44 rimane l’unico piano esecutivo. Leggere questo complemento con 47.4 prima di tradurre un caso in codice.

Per la collocazione dei contratti nel candidato, le letture per serie e i casi PK120–135 consultare [47.7](07-revisione.md).

## 1. Tracciabilità ed effetto delle decisioni

| Questione | HLD e contratto | Riutilizzare | Estendere solo se necessario | Casi |
|---|---|---|---|---|
| Un contenuto nuovo in uno strumento | [45.6](../45-personal-knowledge-hld/06-rappresentazione.md) · [K23–26](../46-personal-knowledge-lld/07-schema.md) | K13–18, produttore, tipi e unità | Versioni e mappature per uso. Senza D2 niente nuova famiglia durevole | PK70–79 |
| Una stessa cosa in più fonti | [45.7](../45-personal-knowledge-hld/07-identita.md) · [K27–30](../46-personal-knowledge-lld/08-identita.md) | Riferimenti nativi e modello di identità | Risoluzione reversibile quando serve un legame durevole. D4 prima di conservare storia nuova | PK80–89 |
| Valore in una data e prova disponibile allora | [45.8](../45-personal-knowledge-hld/08-tempo.md) · [K31–34](../46-personal-knowledge-lld/09-tempo.md) | K05, livelli di Memory, validità di Temporal | Storia separata per nuove relazioni rettificabili. D1 governa autonomia e D4 la durata | PK90–99 |
| Osservazione, ipotesi o preferenza | [45.9](../45-personal-knowledge-hld/09-apprendimento.md) · [K35–38](../46-personal-knowledge-lld/10-apprendimento.md) | H09–12, C09, C11, E0–E2 | Qualificare ogni famiglia. Senza D3 resta il rifiuto globale esistente | PK100–109 |
| Verifica e controllo dell’interessato | [45.10](../45-personal-knowledge-hld/10-gestione.md) · [K39–42](../46-personal-knowledge-lld/11-gestione.md) | Profilo, memoria delle chat, K07–12, controlli correnti | Inventario filtrato, effetti visibili, operazioni estese solo se sicure | PK110–119 |

D5 è trasversale. Verificare anche la combinazione tra due campi innocui, il nome di una categoria, un filtro e una spiegazione. Una configurazione libera non costituisce un’autorizzazione implicita. [47.2](02-raccordo.md) mantiene la corrispondenza con gli scenari AC09. Le nuove specifiche non elevano lo stato di alcuna prova precedente.

## 2. Un solo flusso con tre produttori

```mermaid
flowchart TD
  A["Mondi · strumento futuro"] --> D["Verifica del produttore e dello scopo"]
  B["Chat · atto del turno"] --> D
  C["Temporal · stato nativo"] --> D
  D --> E{"Significato sufficiente per questo uso?"}
  E -->|No| F["Resta alla fonte o richiede chiarimento"]
  E -->|Sì| G["Soggetto, referente e radice"]
  G --> H["Validità, revisione e diritti attuali"]
  H --> I{"Quale uso è ammesso?"}
  I --> J["Resoconto circoscritto"]
  I --> K["Ipotesi da valutare"]
  I --> L["Regola già ammessa"]
  K --> M["Decisione esplicita"]
  M --> N["Controlli del proprietario"]
  L --> N
  N --> O["Lettura o comando autorizzato"]
  J --> P["Dettaglio e rettifica"]
  O --> P
```

Le frecce indicano dipendenze logiche. Non richiedono un servizio, una scrittura o un messaggio per nodo. Una fonte che non ha diritto alla raccolta deve fermarsi prima dell’acquisizione. Il ramo locale vale solo per un dato già lecito alla fonte. Il controllo finale è richiesto anche per resoconti e ipotesi. La rettifica invoca il produttore competente e invalida le proiezioni secondo K22 e K34. Nessuna correzione innesca una nuova osservazione indipendente.

## 3. Estendere lo stesso caso di Inglese di 47.4

| Momento | Evento | Stato atteso e osservazione da ottenere |
|---|---|---|
| T0 | Attività A e B entrambe chiamate Inglese. Un Percorso futuro indica A con un riferimento esplicito | Selezionare A. Una richiesta generica sul titolo rimane ambigua dove la distinzione serve. Un secondo account omonimo è invisibile |
| T1 | Sessione S su A di 45 minuti con pausa di 10. Il Percorso ne visualizza l’esito e la chat parla di S | Una radice per la durata attiva di 35. Nessuna preferenza di durata e nessuna attestazione di competenza |
| T2 | Una checklist registra tre esercizi assistiti della stessa sessione. Una nuova versione separa ascolto e lettura | Tre tentativi solo se identificati come tali. Nessuna ripartizione retroattiva. Il loro tempo non si aggiunge ai 35 |
| T3 | Il produttore rettifica la pausa a 5 | La lettura corrente rende 40. Il valore 35 è ricostruibile per la lettura di allora se ancora lecito. Una vecchia risposta asincrona non sovrascrive i 40 |
| T4 | La persona dichiara «questa settimana ho studiato un’ora» con copertura parziale | Riportare 40 registrati e 60 dichiarati. Non sommare, non creare una sessione da 20 e non correggere la fonte automaticamente |
| T5 | Sei decisioni successive per A soddisfano K36 | È ammessa una proposta di fascia. Mostrare perché e il perimetro del rifiuto. E2 resta indipendente |
| T6 | Con la proposta aperta viene ripristinata una decisione che sosteneva il sesto voto, lasciandone cinque | Rilettura obbligatoria. La vecchia proposta non può essere confermata. Durata di S invariata |
| T7 | Si elimina la chat del racconto di S e poi la registrazione S | Prima restano i 40 nativi. Dopo non compaiono più tramite la vista. Le prove autonome ammesse seguono il proprio ciclo. L’assenza di registrazioni non dimostra zero studio |
| T8 | Correzione del collegamento fra A e una riga di B erroneamente aggregata e ripristino di un indice precedente | Separare gli insiemi, sospendere attribuzioni irrisolvibili, rispettare il ritiro di S e confrontare con ricostruzione dalla base lecita |

Questa è una traccia di progetto. Non attribuisce al ramo candidato uno strumento Mondi o una gestione completa delle nuove famiglie.

## 4. Decisioni tecniche che evitano lavoro prematuro

| Parti dal minimo | Quando riaprire il confronto | Cosa deve restare equivalente |
|---|---|---|
| Letture dei produttori e riferimenti PostgreSQL | Letture ripetute troppo costose a volumi rappresentativi. Confrontare vista derivata e indice mirato | Isolamento, tempo, revoca, contabilità per radice e ricostruzione |
| Risoluzione per ID e scelta umana contestuale | Importazioni numerose con duplicati reali etichettabili. Confrontare recupero lessicale e probabilistico | Nessuna fusione per sola somiglianza. Separazione e veto funzionanti |
| Intervalli e revisioni dei domini | Latenza o costo di ricostruzione storica incompatibili con l’uso richiesto | Risposta a T e K, distinzione tra ricostruzione e uso effettivo, nessuna resurrezione |
| Descrizione semplice e proposta separata | Evidenza di errore persistente su popolazione qualificata. Confrontare variante su insieme temporale successivo | Neutralità su pochi dati, nessun peggioramento nascosto dietro minore copertura |
| Elenco paginato e dettaglio | Persone incapaci di trovare o correggere voci oppure costo elevato delle ricerche | Comandi raggiungibili, navigazione da tastiera, nessuna fuga da conteggi o suggerimenti |

## 5. Consegna a Codex dopo il via

Per ogni incremento aggiornare nel 44 un’unica riga verificabile con commit effettivo, produttore, identificativi K/PK e AC pertinenti, decisioni dipendenti, comportamento prima e dopo, prova ripetibile, esito e prima lacuna. Prima di introdurre persistenza aggiornare il Dictionary e il piano di ritiro per la struttura autorizzata. Prima di cambiare il client allineare contratto di lettura, errori, pagina, sincronizzazione e azioni native. Prima di abilitare l’adattamento separare riferimento neutro, popolazione e condizione di ritorno.

L’ordine operativo resta quello di 47.4. Inserire K23–34 nel primo percorso per i soli campi utili, esporre subito la forma minima di K39–42 necessaria a correggere e ritirare, qualificare K35–38 prima di qualsiasi uso appreso. Non serve implementare un catalogo universale, tutti i nove strumenti, una nuova coda o un grafo prima di verificare i minuti di Inglese. Se una decisione manca, lasciare disattivata solo la capacità dipendente e proseguire con le altre.
