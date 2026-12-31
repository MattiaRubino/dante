# H23 · Diagnosi, spiegazioni e tracciabilità

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14a) · [Contratti](../43-low-level-design/23-osservabilita.md) · [Fonti](23-26-evidenze.md#h23) · [Scenari](../43-low-level-design/23-26-accettazione.md#ac23) · [Revisione](../43-low-level-design/23-26-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** Deve essere possibile rispondere a «perché mi hai spostato la lezione?» anche se il tracciamento tecnico è spento. La risposta deriva dalle decisioni, dalle versioni e dagli esiti del servizio che ha operato. Il tracciamento aiuta a capire dove il sistema ha perso tempo o incontrato un errore. Il suo contenuto resta limitato anche durante un incidente.

<a id="caso"></a>

## Un reclamo, tre domande diverse

Riprendiamo [il sabato dopo l’eliminazione della chat](../43-low-level-design/19-22-revisione.md#percorso). La persona vede due volte la card e dice «Dante ha spostato due volte la lezione e mi ha fatto pagare due volte». Le tre affermazioni richiedono riscontri indipendenti.

| Domanda | Prova che decide | Falso indizio |
|---|---|---|
| Quanti spostamenti? | Operazioni applicate dal dominio, identità dell’effetto e catena delle revisioni. Separare altre modifiche manuali. | Due richieste HTTP, due generazioni del worker o due righe di log. Anche lo stesso orario finale può nascondere più operazioni. |
| Quanti avvisi? | Occasione, destinatario, identità di pubblicazione, riscontri di scrittura ed eventuali segnali di visualizzazione ammessi. | La stessa card presente su due dispositivi non dimostra due pubblicazioni. Una sola pubblicazione non esclude un problema di rendering o due interruzioni. |
| Quanto è stato consumato? | Tentativi materiali, riserve, costi confermati, rettifiche e regola dell’eventuale credito commerciale. | Somma del riepilogo di turno con il dettaglio dei tentativi. Un pagamento al provider non prova una fatturazione all’utente. |

Se risultano un solo spostamento e una sola pubblicazione, ma manca la prova di visualizzazione, formulazione possibile «Ho spostato la lezione una volta. Risulta un avviso pubblicato. Non posso stabilire quante volte sia apparso sullo schermo». Aggiungere lo stato del consumo solo se pertinente e consultabile. La spiegazione può essere prodotta dal codice applicativo anche con tutti i modelli indisponibili.

## Tre registri, tre responsabilità

Per ogni promessa soggetta a scadenza, conservare distinta la prima classificazione da quella ricostruita con prove arrivate più tardi. Il [prospetto per coorte](../43-low-level-design/raccordi.md#misure) mostra perché una ricevuta tardiva può cambiare il risultato senza aumentare il numero di impegni.

| Registro | Proprietario e pubblico | Contenuto e durata |
|---|---|---|
| Decisione consultabile | Servizio proponente e dominio. Persona autorizzata nella superficie attuale. | Condizioni dichiarabili, versione mostrata, differenze, eventuale delega, scelta e risultato. Durata legata alla finalità e ai ritiri H09, H19. |
| Esecuzione e risorse | Proprietari dell’effetto, pubblicazione e risorse. Vista tecnica minima per riconciliazione autorizzata. | Ricevute, versioni, tentativi ed esposizioni con identità propria. Persistenza obbligatoria dove serve per evitare perdita, duplicazione o spesa. |
| Telemetria | Osservabilità di piattaforma. Operatore limitato alla diagnosi. | Tempi, classi di esito, pressione, versione tecnica e correlazione temporanea. Filtrabile e soggetta a perdita. Nessuna copia dell’agenda o dell’intera conversazione. |

Per un evento di sicurezza soggetto a tracciamento obbligatorio mantenere il record minimo nel servizio competente. Il terzo registro non sostituisce un audit autorizzativo. Se manca un riscontro obbligatorio non applicare una modifica che richiede quel riscontro nella stessa transazione. Una perdita di metriche facoltative consente invece al lavoro già sicuro di concludersi.

## Dove si inserisce nella piattaforma

```mermaid
flowchart TD
    UI["Persona"] --> EX["Vista di spiegazione"]
    EX --> AUTH["Permessi attuali"]
    AUTH --> DEC["Decisione e versioni"]
    AUTH --> REC["Ricevute e risorse"]
    DOM["Servizi Dante"] --> DEC
    DOM --> REC
    DOM --> MIN["Segnali ammessi"]
    MIN --> COL["Alloy"]
    COL --> OPS["Grafana e operatore"]
    OPS --> CHECK["Richiesta di diagnosi autorizzata"]
    CHECK --> AUTH
```

L’ultimo collegamento rappresenta una richiesta separata all’applicazione. Un utente di Grafana non acquisisce accesso alle fonti. La diagnosi puntuale deve funzionare con un riferimento fornito dalla persona o ricavato da un incidente ammesso, con accesso limitato alla finalità. Evitare collegamenti pubblici contenenti ID di attività o conversazione e richieste di copiare contenuto personale in un ticket.

**Stack iniziale.** Conservare il [contratto di osservabilità](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/observability-runtime-contract.md#L14-L54) e le attuali integrazioni OpenTelemetry, Alloy, Grafana e Faro nei rispettivi ambienti. Aggiungere in futuro pochi segnali applicativi, con elenco chiuso e riesame di costo. Il backend deve filtrare prima di esportare. La trasformazione del collector è una seconda difesa. Niente tracciamento parallelo automatico di prompt e strumenti da un SDK o da un nuovo proxy.

| Approccio | Quando è utile | Decisione |
|---|---|---|
| Registro applicativo e viste tipizzate | Spiegare scelte, modifiche, stop ed esiti incerti | Necessario dove il prodotto promette di rendere conto di un effetto. |
| Metriche e tracce della piattaforma esistente | Latenza, saturazione, divergenza fra fasi e variazioni con una release | Prima scelta. Conservare canali, permessi, limiti e interruttori della piattaforma. |
| SDK di osservabilità AI come Langfuse o tracing nativo | Analisi di esperimenti complessi e confronti fra configurazioni | Iniziare eventualmente con casi sintetici isolati se il laboratorio resta difficile da diagnosticare. Ulteriore destinazione da autorizzare. |
| Registrazione integrale delle conversazioni per riprodurre incidenti | Rende comodo rivedere il testo ma crea una seconda copia privata con scopi e ritiri diversi | Esclusa come modalità ordinaria. Ricostruire varianti sintetiche delle condizioni rilevanti e collegarle alle regressioni H25. |

## Gli avvisi tecnici devono essere azionabili

Un [arresto della catena](cicli-automazioni.md#esito) produce una motivazione protetta. Aggregare gli allarmi tecnici senza reimmetterli fra le cause di prodotto. La persona vede lo stato dell’incarico interessato solo quando c’è una conseguenza utile da comunicare.

L’avviso sullo stato di Dante va al responsabile del servizio. Una card proattiva H14 va alla persona. I due flussi hanno destinatari, priorità e limiti distinti. Se in sviluppo viene arrestato Docker, l’assenza del processo locale non deve essere interpretata da una regola di produzione come indisponibilità dei clienti.

- **Immediato.** Possibile duplicazione di una conseguenza, esposizione non ammessa o vecchio worker in grado di inviare dopo ripristino. Bloccare la capacità interessata mediante i controlli applicativi. Un alert da solo non è un interruttore affidabile.
- **Intervento operativo.** Crescita delle promesse in ritardo, aumento delle spese irrisolte, ritiri oltre termine o saturazione con impatto dimostrabile. Raggruppare per causa e assegnare un responsabile.
- **Analisi differita.** Modifica di qualità, distribuzione di fallback, crescita della coda a bassa priorità o costo crescente senza violazione immediata. Esaminare per versione e famiglia.
- **Solo diagnostica locale.** Arresti previsti, esempi sintetici, prove isolate. Nessun inoltro ordinario alle destinazioni di produzione. Le prove esplicite del canale operativo mantengono il proprio contratto.

Il candidato verifica gli [indicatori e i guasti di raccolta](../../../workstreams/44-implementation-plan/registro.md#segnali-servizio) fino al ricevitore OTLP locale. La ricostruzione privata delle scadenze usa un unico istante di lettura. I parametri per le prove del motore restano separati dalle soglie del servizio in esercizio.

Sul candidato la [diagnosi delle fasi e degli incidenti](../../../workstreams/44-implementation-plan/registro.md#produttori-servizio) distingue le osservazioni locali dalle prove del proprietario. Un riavvio conserva lo stato dell'incidente e le consegne pendenti. Il destinatario tecnico deve riconoscere una replica della stessa consegna. L'abilitazione del canale resta una decisione operativa del gestore.

Per spiegare una scelta, distinguere la prova della pagina mostrata dalla possibilità di proporre qualcosa adesso. Conservare l'ordine effettivo delle alternative. Una risposta può restare leggibile quando è scaduta la prova delle fonti. In quel caso dichiarare il limite senza rieseguire la richiesta. [Verifica sul candidato](../../../workstreams/44-implementation-plan/registro.md#prove-ripresa-diagnosi).

Le [specifiche C23](../43-low-level-design/23-osservabilita.md) definiscono la correlazione, gli indicatori, il comportamento con campioni mancanti e le verifiche di un incidente. Le nuove regole di allarme sono proposte. Non è stata modificata la configurazione Grafana.
