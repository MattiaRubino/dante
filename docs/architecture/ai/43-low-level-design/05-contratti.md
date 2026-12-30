# H05 · Contratti fra interpretazione, agenda e incarico

**Profilo H05.** Il pannello privato corrisponde al [centro Notifiche globale](../../../frontend/app-shell/notifications.md). La conferma esplicita avviene in Monitoraggi. Le risposte di presa in carico presuppongono la conferma e il commit del servizio.

[Quadro HLD](../42-high-level-design/05-lavoro.md) · [Dipendenze](README.md#dipendenze) · [Esecuzione](05-esecuzione.md) · [Casi](05-accettazione.md#casi)

**Perimetro iniziale.** Una persona consulta il proprio calendario Dante. Se è dimostrato che manca una finestra continua, può chiedere controlli periodici fino a un termine con una sola card privata. Primo caso limitato all’intervallo futuro dello stesso giorno con fine dei controlli precedente o uguale all’inizio della fascia. Questi limiti servono a isolare la prima specifica. Non sono limiti definitivi dell’assistente.

## Compatibilità con le basi applicative

Su [main, WorkContract](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/work.py) ha identificatore UUIDv7, revisione positiva, scopo, destinatario, capacità uniche, riferimenti e scadenza con fuso. Ammette solo READ_ONLY e nessuna condizione di approvazione. CONTINUATION e SUPERSEDES richiedono un lavoro precedente diverso. [EffectOutcome](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/effects.py) impone NO_EFFECT su tale profilo. La prima lettura del caso guida può rispettare questo perimetro.

La creazione dell’incarico, la modifica dei suoi limiti, lo stop e la scrittura della card richiedono comandi distinti, governati dai relativi proprietari. Vietato farli passare come letture o cambiare il valore predefinito del contratto esistente. Il lavoro di lettura può produrre il dato necessario a valutare un comando separato. Se quel comando non è disponibile, la seconda parte viene dichiarata inattiva.

Nel candidato [ChatSend](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/contracts.py#L81-L108) distingue richiesta, conversazione e riferimenti del dialogo. ChatReceipt esprime stato del turno ed eventuale modifica alla Timeline. Lasciare timeline_changed falso per questo caso. La ricevuta del monitoraggio deve essere accessibile separatamente e non è deducibile dal completamento del turno.

<a id="c05-01"></a>

## C05-01 · Richiesta risolta

La firma logica proposta è `resolve(input, authenticated_context, shown_revision, clock) → ResolvedIntent | Clarification | Denied`. La preparazione in [C06-05](06-regia.md#c06-05) e [C07-04](07-contratti.md#c07-04) consegna la parte risolta e conserva il destino delle altre clausole. Se manca un dato per l’avviso, il ramo richiesto ma irrisolto rimane visibile al compositore anche quando il dominio riceve la sola lettura. Il seguente oggetto rappresenta un risultato interno sintetico già normalizzato. Non è un payload affidabile inviato dal client o un’API pubblica.

```json
{
  "schema_version": 1,
  "question": "continuous_availability",
  "calendar_scope": "own_dante_calendar",
  "zone": "Europe/Rome",
  "window_start": "2027-01-14T15:00:00+01:00",
  "window_end": "2027-01-14T18:00:00+01:00",
  "duration_minutes": 45,
  "conditional_request": {
    "when": "verified_no_window_now",
    "observe": "sample_current_state",
    "publish_before": "2027-01-14T14:00:00+01:00",
    "surface": "private_panel",
    "max_publications": 1
  },
  "protected_constraints": ["no_calendar_mutation", "no_external_delivery"]
}
```

| Campo o gruppo | Vincolo applicativo | Se fallisce |
|---|---|---|
| schema_version, question, calendar_scope | Versione supportata, tipo riconosciuto e calendario della persona autenticata. Il server lega gli identificatori reali e verifica i diritti. | Versione ignota o bersaglio ambiguo fermano il ramo. |
| zone, window_start, window_end | Zona IANA, data ancorata al turno e offset coerenti. Intervallo semiaperto con fine successiva all’inizio. | Chiarire ora locale inesistente o ambigua se manca un offset disambiguante. Non spostare l’ora in silenzio. |
| duration_minutes | Intero positivo misurato come tempo trascorso. La fascia deve poterlo contenere. | Durata mancante richiede chiarimento. Durata impossibile per costruzione esclude il monitoraggio e va spiegata. |
| conditional_request | Assente per la sola lettura. Se presente, condizione, termine e suo significato, semantica di osservazione, destinatario e frequenza applicabile devono essere risolti prima dell’ammissione. Il mandato deve accettare il limite sulla registrazione logica descritto in [C05-06](05-esecuzione.md#concorrenza). | Una frase ipotetica o citata non costituisce un incarico. Se manca un dato utile solo a questo ramo, conservare la parte indipendente. |
| publish_before | Istante esclusivo. Per questo caso, adesso < termine ≤ inizio fascia. Occorre almeno un controllo futuro ammissibile prima del termine. | Nessun mandato tardivo. Se il termine cade nella fascia serve una regola distinta sul tempo ancora fruibile. |
| protected_constraints | I divieti derivati dall’istruzione e i limiti di servizio si accumulano. Rifiutare contraddizioni e preservare la clausola di origine. | Una richiesta di spostamento non attraversa questo percorso, neppure come ripiego. |

La zona di visualizzazione può cambiare dopo l’ammissione. Gli istanti concordati rimangono invariati. «Segui l’orario locale mentre viaggio» richiede una semantica diversa e resta fuori da questo caso. Un campo aggiuntivo che modifica la conseguenza non può essere ignorato nella conversione fra versioni.

Nel [percorso IT/EN](../../../workstreams/44-implementation-plan/registro.md#regia-incarichi), con inizio e fine validi e ordinati, confrontare la durata con il tempo trascorso tra gli istanti. La parità è ammessa. Se la durata supera la fascia, rispondere «La durata richiesta supera la fascia indicata.» oppure «The requested duration exceeds the specified time window.» Nessuna offerta, incarico o affermazione sulla disponibilità. Un estremo inesistente o ambiguo richiede prima il chiarimento sul cambio d’ora.

**Durata libera e continuità.** [Decisione del titolare](../../../workstreams/44-implementation-plan/registro.md#regia-durate) per entrambe le lingue. Se si chiede di trovare una durata libera, cercare un unico spazio che la contenga interamente, salvo indicazione diversa. Anche la richiesta di un singolo intervallo attesta la continuità. La somma di intervalli separati è un’altra domanda. La sua presenza impedisce di trasformare il turno in questa lettura. Non avviare un monitoraggio per deduzione.

**[Ricerca su una settimana](../../../workstreams/44-implementation-plan/registro.md#spazio-settimana).** Il percorso locale di sola lettura accetta una richiesta diretta, una durata e la settimana civile corrente o successiva. Le tre parti possono cambiare ordine. Per la settimana corrente coprire il tempo ancora utilizzabile fino al lunedì successivo escluso. Per la prossima settimana usare i due lunedì locali, risolti separatamente nella zona del turno. Contare i minuti trascorsi anche durante i cambi di ora. Nessuna deduzione di abitudini, preferenze, ore diurne, obiettivi o tempo già svolto.

Con un giorno e due estremi espliciti, la richiesta diretta di trovare una durata può omettere l’aggettivo di continuità. Per questi ingressi e per la settimana, il campo interno `future_slot` limita il risultato agli inizi ancora futuri o coincidenti con l’istante di verifica. Riesaminare il primo inizio utilizzabile dopo eventuali attese. Mostrare soltanto intervalli interi rappresentabili al minuto. Se un intervallo esatto richiede i secondi e manca un’altra soluzione rappresentabile, l’esito rimane indeterminato. Nessun campo nuovo nell’API.

Una restrizione irrisolta su giorni, orari, attività, condizioni o frazionamento impedisce la lettura estesa. Un ordine di non spostare nulla può accompagnarla. Il riconoscimento non introduce monitoraggi settimanali e non modifica il contratto mascherato. Il calcolo del [residuo rispetto a un obiettivo](12-criteri.md#c12-04) rimane separato.

**Estremi della stessa fascia.** Interpretare insieme gli orari locali espressi con preposizioni o separatore di intervallo. Una forma compatta come `15:15–17:40` richiede due orari espliciti, con minuti oppure indicazione AM/PM. Se si usa AM/PM, richiederlo a entrambi gli estremi e verificare le ore da 1 a 12. Non propagare un suffisso isolato né aggiungere un giorno a un estremo invertito. Restano applicabili i controlli di fuso e durata effettiva. Per completare una durata mancante seguire [C06-05](06-regia.md#c06-05).

**Orari in lettere.** La [copertura IT/EN](../../../workstreams/44-implementation-plan/registro.md#orari-lettere) comprende fasce introdotte da preposizioni, anche con notazione mista. Risolvere in locale le ore italiane esplicite da dodici a ventitré, i minuti esatti e le frazioni di un quarto, mezza e tre quarti. Per le ore brevi in lettere richiedere AM/PM esplicito su entrambi gli estremi. In inglese distinguere anche i minuti introdotti da “oh”. Conservare i segmenti della fonte. Se una congiunzione permette due suddivisioni distinte o resta un qualificatore irrisolto, non adottare la lettura. Un estremo parziale può bastare per impedire l’inoltro della domanda. La stessa risoluzione vale per le fasce di recupero mensile. Una coda invalida esclude l’intera serie di fasce.

**Scelta dell’istante.** Nell’ora ripetuta, la prima e la seconda occorrenza corrispondono ai due istanti ordinati in UTC dalla classificazione IANA. Non aggiungere un’ora convenzionale. In una lacuna serve un nuovo orario civile valido nella stessa data e zona. Una risposta singola non disambigua due estremi incerti insieme. Ricontrollare ordine degli istanti e durata trascorsa. Per il termine dell’avviso controllare inoltre inizio della fascia e prossima osservazione utile. Vedere [C06-05](06-regia.md#c06-05).

<a id="c05-02"></a>

## C05-02 · Lettura di disponibilità

`assess(scope, window, duration, current_access, at) → AvailabilityEvidence` è un’operazione del proprietario temporale. L’AI non ricostruisce autonomamente l’occupazione dalle card visibili sullo schermo.

| Risultato | Requisito | Uso ammesso |
|---|---|---|
| WINDOW | Copertura coerente dell’ambito richiesto e almeno un intervallo valido. Nel caso iniziale si richiede copertura completa per entrambi gli esiti definitivi. | Restituire inizio e fine della prima soluzione valida e istante di osservazione. |
| NO_WINDOW | Tutte le occupazioni rilevanti considerate, nessun intervallo continuo sufficiente. | Può aprire la valutazione di ammissione. |
| UNKNOWN | Copertura parziale, confine irrisolto, snapshot scaduto, errore della fonte o lettura interrotta. | Esporre solo il limite consentito, riprovare nei limiti del mandato già attivo. |
| DENIED | Accesso non ammesso. | Nessun dato sul calendario. Fermare o revocare il percorso pertinente. |

Il risultato interno include ambito verificato, istanti di lettura, revisione della regola di occupazione, grado di copertura, riferimento alla base di verifica, eventuale finestra e motivo del limite. Il riferimento deve poter rilevare anche aggiunte o spostamenti di eventi prima assenti. ID di righe trovate, cache, conteggio delle righe o versione di un solo evento sono insufficienti. Il pannello non riceve i titoli degli impegni che impedivano la disponibilità.

<a id="c05-03"></a>

## C05-03 · Comandi e letture del servizio incarichi

[Consolidamento · Ingresso, epoca e risposte proposte](incarichi-ricevute.md#comandi)

Le firme sono interne e proposte. Validare il bersaglio e l’autorizzazione anche quando si restituisce una ricevuta precedente. Il chiamante non determina proprietario, diritti, stato, generazione del worker o identità della pubblicazione.

| Operazione | Dati richiesti oltre al contesto verificato | Risposta e invarianti |
|---|---|---|
| `admit_watch` | Identità di richiesta e clausola, C05-01, prova NO_WINDOW, base del mandato, profilo di osservazione ammesso | Una sola ricevuta per intenzione. Stato attivo solo dopo transazione riuscita. Un esito cambiato durante la preparazione impone una nuova lettura. |
| `read_watch` | Riferimento dell’incarico | Stato corrente consentito, versione, termine, ultimo controllo valido, prossima verifica se esiste, eventuale lacuna e riferimento visibile alla card. |
| `replace_watch` | Riferimento, revisione attesa, nuova richiesta identificata, parametri completi ammessi | Nella prima versione consente il solo cambio di termine prima della pubblicazione. Conserva identità e limite di una card. Invalida l’esecuzione precedente. |
| `stop_watch` | Riferimento, revisione attesa, identità dell’operazione | Arresto confermato, già fermo, già pubblicato, altro terminale o revisione da rileggere. Mai promettere il ritiro di una pubblicazione già conclusa. |
| `list_active_watches` | Contesto del titolare, pagina e cursore entro ambito | Permette di ritrovare e fermare l’incarico senza la conversazione originale. Nessun recupero di testo cancellato. |

Un riferimento sconosciuto o di un altro titolare restituisce la stessa indisponibilità esterna. Distinguere cause interne in modo minimizzato. Una revisione obsoleta su un oggetto visibile consente una rilettura. Il codice non deve riapplicare in automatico una correzione sopra un’altra modifica materiale.

Nel [pannello privato](../../../workstreams/44-implementation-plan/registro.md#regia-incarichi) il cursore ricevuto indica l’ultimo incarico della pagina. Recuperare la coppia di istante di creazione e identificativo soltanto tra le righe del titolare che rispettano il filtro corrente. Proseguire in ordine decrescente con limite esclusivo. Un riferimento assente da tale insieme resta indisponibile. Dopo l’attesa dei blocchi rileggere lo stato, verificare ancora l’accesso e la visibilità di ogni card. Calcolare il contatore sugli incarichi pubblicati ancora da aprire dopo l’attesa. La sola consultazione della pagina non li segna letti.

### Identità e regole di ripetizione

1. Il canale assegna un identificatore stabile prima del primo invio. La chiave applicativa comprende titolare autenticato, tipo di comando, identificatore della richiesta e riferimento stabile della clausola. Un nuovo tentativo conserva questi valori. L’indice di un array restituito dal modello non è un riferimento stabile.
2. La prima interpretazione ammessa lega il comando ai parametri normalizzati. Una ripetizione identica riutilizza la ricevuta e legge lo stato corrente ammesso, senza far reinterpretare «oggi» nel giorno successivo. Lo stesso identificatore con obiettivo, bersaglio o parametri diversi produce conflitto. Confrontare anche il contenuto intenzionale originario quando disponibile entro il periodo ammesso.
3. Una nuova richiesta esplicita con altro identificatore rappresenta una nuova intenzione possibile. Non accorpare due promesse solo per uguaglianza del testo. Se il legame con la vecchia intenzione è incerto, chiedere o mostrare l’incarico esistente.
4. La durata del riconoscimento deve coprire i rinvii del client e il ciclo dell’incarico. Dopo il limite garantito, una ripetizione non identificabile in modo sicuro richiede una nuova decisione. Evitare che la pulizia delle ricevute trasformi un vecchio retry in un nuovo permesso. La soluzione fisica deve definire come riconoscere queste richieste tardive.

<a id="c05-04"></a>

## C05-04 · Riscontro composito e pubblicazione

La risposta della chat separa `availability`, `watch_admission` e l’eventuale `current_watch`. Ammissione originaria e stato attuale possono divergere. Se la prima richiesta ha avuto successo e poi l’utente ha fermato il monitoraggio, recuperare la ricevuta deve spiegare che l’incarico è stato attivato e risulta ora fermo.

| Asse | Valori logici proposti | Fonte |
|---|---|---|
| Lettura | WINDOW, NO_WINDOW, UNKNOWN, DENIED | C05-02 |
| Ammissione | NOT_REQUESTED, CONDITION_FALSE, UNRESOLVED, REFUSED, ACCEPTED, OUTCOME_UNKNOWN | Esito dell’ammissione oppure incertezza della comunicazione. OUTCOME_UNKNOWN non è uno stato del monitoraggio. |
| Vita dell’incarico | ACTIVE, PUBLISHED, STOPPED, EXPIRED, REVOKED, FAILED | Record applicativo disciplinato da [C05-05](05-esecuzione.md#c05-05) |
| Esposizione | Nessuna card oppure card privata con riferimento stabile, finestra, istante del controllo e attualità | Riscontro del pannello. Apertura e lettura sono fatti separati. |

PUBLISHED indica che la card è stata registrata nel pannello privato secondo la semantica temporale di C05-06. La rappresentazione finale attraversa un controllo di destinatario e visibilità. [PublicationDecision](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/publication.py) disciplina il percorso di risposta esistente. Una card durevole necessita di una decisione sul suo specifico contenuto, oltre alla nuova verifica in lettura. Se fallisce la risposta chat dopo la creazione dell’incarico, l’incarico rimane recuperabile.

### Esiti validi di ammissione

| Situazione al momento della decisione | Risposta del ramo incarico | Può esistere un nuovo incarico? |
|---|---|---|
| Assenza verificata di richiesta di avviso, anche se la lettura è incompleta o negata | NOT_REQUESTED | No |
| Richiesta di avviso, condizione riconosciuta e falsa su WINDOW, anche se manca il solo termine | CONDITION_FALSE | No |
| Ramo richiesto con condizione irrisolta, lettura necessaria UNKNOWN oppure termine necessario ancora ambiguo | UNRESOLVED | No |
| Ramo richiesto che dipende da accesso DENIED, oppure NO_WINDOW con mandato, risorse o canale non ammessi | REFUSED | No |
| NO_WINDOW attuale, mandato valido e commit confermato | ACCEPTED | Sì, uno |
| Commit tentato, conferma perduta | OUTCOME_UNKNOWN | Possibile. Recuperare la ricevuta prima di una nuova decisione. |

Applicare l’[ordine dei controlli](raccordi.md#ingresso). Valutare il ramo della richiesta originaria anche quando C06 consegna a Temporal la sola lettura. Una condizione non identificabile resta irrisolta anche in presenza di una finestra. Un chiarimento che non può cambiare l’esito di un divieto già certo è inutile.

Gli esiti si riferiscono alla prima ammissione. Una ripetizione può recuperare lo stato corrente separatamente senza effettuare una nuova ammissione. La lettura non eseguita per una citazione o un comando incompleto è assente dal risultato, senza inventare UNKNOWN per un controllo mai iniziato.

### Collocazione applicativa proposta

Il canale traduce richieste e ricevute. Intelligence prepara e verifica la lettura. Temporal stabilisce l’occupazione. Un servizio applicativo dedicato possiede mandato operativo e coordinamento del monitoraggio. Il proprietario del pannello gestisce identità e visibilità della card. Le due scritture si compongono in una transazione applicativa nel caso minimo. La scelta dei package definitivi, delle rotte pubbliche e del proprietario fisico dipende dalla verifica di H14–H19. Nessuna tabella, route o estensione dei tipi di main è stata introdotta.
