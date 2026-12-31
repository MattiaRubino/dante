# H21 · Server, concorrenza e capacità

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-locale) · [Contratti](../43-low-level-design/21-capacita.md) · [Fonti](19-22-evidenze.md#h21) · [Scenari](../43-low-level-design/19-22-accettazione.md#ac21) · [Revisione](../43-low-level-design/19-22-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** La destinazione è un server Dante. Il PC attuale è un ambiente di sviluppo. Le misure locali sono utili per confrontare configurazioni, mentre acquisto, concorrenza sostenibile e obiettivi di servizio dipenderanno dai carichi effettivi. Proposta iniziale di monolite modulare con ruoli di processo separabili e un servizio di inferenza privato quando disponibile.

## Che cosa deve continuare a funzionare quando la GPU è piena

La persona sta usando la Timeline, un'altra conversazione prepara una settimana di studio, il worker deve verificare un avviso e un processo ricalcola suggerimenti. Il caso pericoloso è permettere alla parte facoltativa di occupare ogni connessione e ogni esecutore. Riservare capacità di controllo e distinguere i percorsi fin dall'ammissione.

```mermaid
flowchart TD
    UI["Client autenticato"] --> API["API Dante"]
    API --> OWN["Servizi proprietari"]
    OWN --> DB[("PostgreSQL")]
    API --> ADM["Ammissione e scadenze"]
    ADM --> DB
    DB --> WAKE["Lavori pronti"]
    WAKE --> W["Esecutori Dante"]
    W --> OWN
    W --> GW["Gateway H18"]
    API --> GW
    GW --> CAP["Controllo capacità e costo"]
    CAP --> GPU["Inferenza privata"]
    CAP --> EXT["Provider ammessi"]
    W --> CON["Connettori H17"]
```

Le frecce indicano dipendenze logiche. API e worker condividono contratti, regole e servizi, anche se girano in processi diversi. Il database rende reperibile il lavoro al risveglio. Nessun trigger del database effettua chiamate AI. L’accesso al gateway da API presuppone già l’ammissione del lavoro e nessuna transazione di dominio aperta. Il controllo finale sulle risorse si applica anche alle richieste avviate direttamente dalla chat.

## Topologia proposta per il primo server

| Ruolo | Collocazione iniziale e responsabilità | Isolamento o condizione di crescita |
|---|---|---|
| Ingresso e backend | Terminazione protetta, applicazione ASGI, sessioni e servizi nativi. Risposte brevi, comandi e osservazione lavori. | Nessun solver CPU sincrono, modello o ciclo di manutenzione nell’event loop di richiesta. Separare processi se aumenta la coda interattiva a risorse ancora disponibili. |
| PostgreSQL 18 | Un’autorità di scrittura. Stato, occupazioni, outbox, ammissioni e prove durevoli. | Proteggere memoria, spazio, latenza disco e connessioni dalla pressione dei modelli. Una copia di recupero deve sopravvivere al guasto che distrugge il primario. |
| Scheduler ed esecutori | Risveglio da stato durevole, priorità logiche per controlli, interazione, promesse e lavori differibili. | Iniziare con pochi processi separabili dal web. Più istanze richiedono coordinamento delle prese, limiti condivisi e protezione dai duplicati. |
| Calcolo CPU | Espansioni pesanti, solver ed elaborazioni autorizzate con scadenze e limiti di memoria, thread e parallelismo. | Processo distinto per calcolo bloccante. Limitare sia lavori concorrenti sia thread interni per lavoro. |
| Inferenza privata | Servizio dedicato, un profilo residente iniziale se utile, ingresso solo dal gateway. | Non caricare una copia per processo API. Separare GPU e host quando la contesa compromette il servizio o serve un perimetro di sicurezza diverso. |
| Integrazioni e provider | Uscite per destinazione ammessa, pool HTTP e limiti indipendenti. | Un provider lento non deve saturare l’altro né bloccare l’accesso al calendario. |
| Osservabilità e recupero | Controlli di salute, metriche aggregate, backup e ripristino isolato. | Limitare anche questi consumi. I dettagli operativi sono di H23–24. |

**Compromesso esplicito.** La prima distribuzione può risiedere su una macchina se la pressione è sostenibile. Può recuperare lavoro dopo un riavvio soltanto quando lo stato necessario sopravvive. Una macchina sola non garantisce continuità durante un guasto dell’host o la perdita del disco. Prima di promettere avvisi a tempo anche durante manutenzione occorrono obiettivi di continuità, capacità alternativa e prova del passaggio H24. Nessuna dipendenza dal PC personale in produzione.

**Composizione del candidato.** Il gestore può consegnare alla [fabbrica ASGI](../../../../apps/backend/src/dante/bootstrap/app.py) un inventario versionato dell'host e del gruppo PostgreSQL. Il [controllo di avvio](../43-low-level-design/21-capacita.md#c21-01) confronta identità, versioni, limiti e risorse della composizione, inclusa la sovrapposizione durante un aggiornamento. Negli ambienti che eseguono i lavori privati il profilo esplicito separa le connessioni di sottofondo da quelle del percorso interattivo. Per l'avvio senza inventario si conserva il pool condiviso e manca l'attestazione di capienza complessiva. La scelta del server richiede ancora misure di esercizio.

## Quale lavoro viene prima

Per le [ramificazioni automatiche](cicli-automazioni.md#passaggi) applicare limiti condivisi fra i worker e contenimento per sorgente. Una raffica di notifiche non deve togliere capacità a stop, revoca e verifica degli effetti incerti.

La priorità appartiene al risultato richiesto, non alla dimensione del modello o al piano acquistato. Una cancellazione deve trovare posto anche se il lavoro che vuole fermare ha saturato la coda. La pubblicazione di un avviso verificato richiede un percorso breve indipendente dalla generazione di una frase elegante.

| Classe proposta | Esempi | Trattamento |
|---|---|---|
| Controllo e integrità | Stop, revoca, esito di una modifica, riconciliazione necessaria | Capacità protetta, accesso autorizzato, richieste limitate e nessuna dipendenza obbligatoria dall’inferenza. |
| Interazione nativa | Temporal, lettura dello stato, conferma puntuale | Proteggere reattività e disponibilità. Isolare i calcoli pesanti dalla breve decisione di commit. |
| Impegno a termine | Rivalutazione di una condizione, consegna ammessa entro scadenza | Riservare il tratto finale utile. Ordinare entro la classe per ultima partenza utile e applicare equità fra titolari. |
| Conversazione e calcolo interattivo | Interpretazione complessa, confronto richiesto adesso | Limiti a persona, profilo, modello e destinazione. Tempo fino al primo contenuto utile e al risultato verificato. |
| Differibile | Consolidamento, riallineamento di indici e suggerimenti facoltativi | Lotti interrompibili con checkpoint. Rinvio o accorpamento solo se la semantica permette di perdere passaggi intermedi. |

Un incarico può attraversare più classi. Lo spostamento e1 usa un percorso nativo dopo l’eventuale interpretazione. e2 ha una scadenza sua. Una riconciliazione dopo timeout usa una capacità limitata riservata alla verifica, senza acquisire per questo il permesso di inviare di nuovo.

Le [misure locali del 43](../43-low-level-design/21-capacita.md#c21-06) distinguono il caricamento del processo dal primo gruppo, dalle richieste a caldo e dalla saturazione. Le sequenze condividono i pesi, mentre ogni richiesta deve entrare nel proprio slot. In caso di interruzione verificare la cessazione sul dispositivo prima di considerare disponibile la capacità. Il risultato del laboratorio vale per la configurazione osservata.

## Percorso tecnologico

**Prima configurazione.** Riutilizzare ASGI, processi Python e SQLAlchemy con PostgreSQL, ciclo di risveglio durevole e limiti espliciti. Per GGUF e profilo singolo mantenere llama.cpp come riferimento da qualificare. Confrontare vLLM solo se la combinazione di hardware, formato, modello e richieste concorrenti giustifica batching continuo, gestione dei token residenti e costo operativo. Un runtime differente richiede riconvalida di template, output strutturato, arresto, qualità e contabilizzazione. Tenere il gateway indipendente da entrambi.

**Cambiamenti da subordinare a misure.**

| Segnale osservato | Prima correzione | Tecnologia da riesaminare se persiste |
|---|---|---|
| Attesa frequente di connessioni con DB scarico | Accorciare transazioni, correggere pool per processo e concorrenza. | PgBouncer dopo verifica della modalità di pool e delle assunzioni della connessione. |
| DB rallentato da scansioni della coda | Indici selettivi, lotti piccoli, ridurre polling, separare stati terminali secondo policy. | Coda specializzata lasciando al proprietario l’identità dell’effetto. |
| GPU piena, ritardi e ricomputazioni | Limitare sequenze, lunghezza e lavori differibili. Confrontare modello residente e profili compatibili. | Runtime alternativo o nodo GPU dedicato. L’uscita esterna rimane soggetta a H20. |
| Interruzioni frequenti durante i rilasci | Drenaggio, versione compatibile dei lavori e margine esplicito per sovrapposizione. | Più repliche o orchestratore se giustificati da continuità e carico. |
| CPU alta ma GPU scarica | Attribuire tempo a tokenizzazione, solver, recupero, validazione e host. | Separare il collo di bottiglia effettivo prima di comprare GPU. |

[Specifiche di capacità](../43-low-level-design/21-capacita.md) e [fonti H21](19-22-evidenze.md#h21) indicano come decidere con carichi realistici. Il disegno preserva i tre confronti del 41. Le formule di C21 servono a scartare proposte incompatibili prima di qualunque misura.
