# H17 · Integrazioni, sincronizzazione e riconciliazione

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b11b) · [Contratti](../43-low-level-design/17-connettori.md) · [Evidenze](15-18-evidenze.md#h17) · [Scenari](../43-low-level-design/15-18-accettazione.md#ac17) · [Revisione](../43-low-level-design/15-18-revisione.md)

**22 dicembre 2026 · Disegno.** Per «sono libero sabato?» il risultato dipende da quali agende la persona intende e da come Dante le conosce. Per «sposta solo se sono libero» serve anche una protezione sulla condizione al momento dell’effetto. Il secondo requisito può restare impossibile da garantire pur avendo un’ottima ricerca e dati molto recenti.

## Il ruolo del servizio di integrazione

Il [confine applicativo esistente](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/integration-hub-boundaries.md#L13-L37) distingue cinque modalità. Riutilizzare questa distinzione per ogni fonte, perfino quando uno stesso account ne supporta più di una. Il servizio di integrazione mantiene la relazione con il provider. Il dominio proprietario conserva ciò che la persona ha adottato in Dante. L’orchestratore chiede una capacità definita, senza conoscere come si autentica il provider o come codifica un token.

| Modalità | Esempio del corso | Cosa accade con una revoca |
|---|---|---|
| Importazione accettata | La persona crea un’attività Dante a partire da una lezione esterna. | Verificare autonomia dell’oggetto adottato e vincoli della fonte. Non cancellare implicitamente l’attività soltanto perché la copia remota è sparita. |
| Copia sincronizzata | Replicare gli intervalli occupati del calendario di lavoro autorizzato. | Sospendere affidamento e riuso. Applicare la politica di ritiro anche a derivate e cache. |
| Lettura al bisogno | Controllare le disponibilità di sabato al momento della domanda. | Nessun nuovo accesso. Il risultato storico resta soggetto a diritti, scopo e limiti di conservazione. |
| Proiezione per ricerca | Indicizzare il programma per ritrovare prerequisiti e note. | Chiudere l’accesso anche quando l’eliminazione fisica richiede tempo. H09 e H10 governano l'invalidazione. |
| Azione sul provider | Aggiornare una riunione esterna o inviare un messaggio. | Sospendere nuove uscite. Determinare se resta una conseguenza già accettata o incerta e cosa sia consentito riconciliare. |

**Regola di progettazione.** La concessione di collegare un account, il diritto di consultarne un campo, il mandato di agire e l’uso in memoria personale sono decisioni diverse. Una traduzione di formato non cambia il proprietario del dato.

## Stesso orario, garanzie diverse

Riprendiamo [la lezione delle 11.30](15-autorita.md#caso). In tutte le varianti l’interfaccia potrebbe mostrare lo stesso spazio bianco.

| Evidenza e meccanismo | Cosa si può offrire |
|---|---|
| Solo calendario Dante, insieme chiuso, tutti gli scrittori rispettano la protezione dell’intervallo | Applicazione condizionata alla disponibilità interna al commit, se autorizzata. |
| Calendario esterno letto alle 11, nessun riscontro successivo | Disponibilità osservata alle 11 nel perimetro letto. Esplicitare l'istante se decisivo. |
| ETag dell’evento esterno su cui si vuole intervenire | Aggiornamento condizionato alla versione dell’evento se il provider lo supporta. Non protegge l'inserimento contemporaneo di un altro evento. |
| Copia sincronizzata ancora in caricamento | Eventuali conflitti documentabili solo con basi valide e semantica compatibile. Nessuna garanzia generale di libertà. |
| Più calendari indipendenti e richiesta di assenza assoluta di conflitti al commit | Se manca un’operazione che garantisca quella condizione su tutte le fonti, offrire anteprima o un diverso impegno esplicitamente autorizzato. |
| Risposta persa dopo modifica presso il provider | Mostrare esito da verificare. Una lettura coincidente può dimostrare lo stato attuale senza dimostrare l'autore della modifica o l’invio degli inviti. |

La prima integrazione utile per un’agenda esterna è una lettura circoscritta alle informazioni di disponibilità quando sono sufficienti. Non trasferire al modello titoli, indirizzi e invitati per calcolare un’intersezione di intervalli. Attivare una replica quando ricorrenza delle interrogazioni, costi e termini giustificano la sincronizzazione e si è capaci di gestire il ritiro. Abilitare scritture operazione per operazione.

## Dalla notifica alla conoscenza utilizzabile

Separare prova del cambio e prova dell’indipendenza. Il [rientro di una scrittura](../43-low-level-design/cicli-automazioni.md#rientro) può completare il riscontro di Dante. Quando l’origine è incerta, mantenere la sincronizzazione consentita senza aprire un nuovo lavoro autonomo.

```mermaid
flowchart TD
    A["Segnale o timer"] --> B["Registra la necessità di rilettura"]
    B --> C{"Cursore ammissibile?"}
    C -->|Sì| D["Acquisisci modifiche"]
    C -->|No| E["Prepara nuova generazione"]
    D --> F["Valida pagine, diritti e copertura"]
    E --> F
    F -->|Lacuna| G["Sospendi le conclusioni dipendenti"]
    F -->|Completa per il perimetro| H["Promuovi dati e frontiera"]
    H --> I["Rivaluta lavori e indici"]
    G -->|Ripresa consentita| B
```

Il segnale può annunciare un cambio senza contenere il valore nuovo. Anche la consegna più rapida non garantisce di aver osservato tutte le transizioni. Un monitoraggio basato su stato corrente può riprendere alla prima lettura completa. Un incarico che richiede ogni apertura di un posto rimane incompleto se il provider non permette di ricostruire il periodo perso.

**Identità e validità della copia.** Due istanze della stessa serie possono partire alla stessa ora civile durante un cambio di fuso o di ora legale. Distinguere gli istanti originali e conservare l'identità anche dopo uno spostamento. L'ora corrente e il titolo non identificano l'istanza. Una copia è riusabile soltanto con la stessa concessione, lo stesso ambito e il [profilo di sincronizzazione](../43-low-level-design/17-connettori.md#c17-03) che ne ha qualificato la lettura. Una nuova versione ricomincia dalla base. Il rinnovo di un canale non ricostruisce le transizioni perdute.

## Come scegliere l’interfaccia

| Opzione | Uso proposto | Limite da rendere esplicito |
|---|---|---|
| Servizio applicativo interno | Attività, eventi, obiettivi e bozze già governati da Dante. | Evitare di accedere direttamente alle tabelle operative per aggirare il contratto. |
| Adattatore tipizzato a un’API | Scelta iniziale per effetti che richiedono revisione, notifica agli invitati, identità di tentativo e riscontro. | Qualificare ogni operazione e versione. Tenere i dettagli del provider fuori dalla regia. |
| MCP come client | Capacità selezionate con schema, server, destinazione e versione ammessi. | Scoprire uno strumento non ne certifica l'affidabilità né autorizza il suo uso. |
| Dante esposto a un assistente esterno | Futuro accesso a una proiezione minima di disponibilità o a simulazioni delimitate. | Client, destinatario, delega in ingresso e budget propri. Nessun transito automatico delle credenziali verso altri provider. |
| Scambio di file | Importazione o esportazione esplicita, senza promessa di sincronizzazione continua. | Identità di origine, edizione, duplicati e assenza di aggiornamenti successivi automatici. |

Una libreria comune può gestire tempi, classificazione degli errori e registrazione minima dei tentativi. Evitare di normalizzare un aggiornamento del calendario, un inserimento in un database Notion e una ricerca pubblica come una generica chiamata che «ha risposto 200». La semantica di successo è dell’operazione.

**Esiti composti.** Un errore dell'intero gruppo non annulla la prova su un singolo effetto. Se la modifica è certa ma i riscontri sulla consegna discordano, conservare la modifica e lasciare irrisolta la sola consegna. L'osservazione dello stato corrente non prova chi lo abbia cambiato. [Riconciliazione](../43-low-level-design/17-connettori.md#c17-06).

Il [rinnovo dell’accesso](../43-low-level-design/17-connettori.md#c17-07) vale per una sola connessione e generazione. Il rinnovo della sottoscrizione riguarda invece la copertura degli aggiornamenti. Nessuno dei due rinnova una decisione della persona o abilita una scrittura.

## Sostituibilità e limiti rimasti

La parte trasferibile è la richiesta logica, insieme a controlli di copertura, versioni e prove richieste. Identità esterne, finestre di sincronizzazione, politiche sui partecipanti e garanzie di ripetizione restano nell'adattatore. Nel passaggio di provider occorre riallineare le associazioni e conservare la via di riconciliazione dei vecchi tentativi. Vietare il doppio invio di scritture come metodo di confronto. Una lettura di confronto è possibile solo con un proprio perimetro autorizzato.

Nessun account viene collegato con questo disegno. Le schede delle API nella [comparativa](15-18-evidenze.md#h17) documentano capacità pubbliche ed esclusioni. Prima di aprire un profilo serviranno identità, diritti, piano del provider, limiti operativi e prove sul contratto realmente usato.
