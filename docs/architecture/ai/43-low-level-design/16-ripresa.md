# H16 · Esecuzione durevole e recupero · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-runtime) · [Architettura](../42-high-level-design/16-esecuzione.md) · [Evidenze](../42-high-level-design/15-18-evidenze.md#h16) · [Scenari](15-18-accettazione.md#ac16) · [Revisione](15-18-revisione.md)

**22 dicembre 2026 · Contratti logici.** Le transazioni di [H05](05-esecuzione.md#concorrenza) restano valide per il primo avviso privato. Qui si precisano gli obblighi aggiuntivi per una catena di effetti e per il riavvio del servizio. I record sono viste logiche da riconciliare in H19 con i proprietari esistenti.

<a id="c16-01"></a>

## C16-01 · Identità e vincoli di unicità

| Oggetto | Identità e dati minimi | Proprietà richiesta |
|---|---|---|
| Ricevuta di comando | Ambito autorizzativo, famiglia, chiave di ripetizione, intenzione normalizzata, riferimento di risultato. | Stessa chiave e stessa intenzione restituiscono la storia ammessa. Contenuto incompatibile produce conflitto. |
| Incarico | ID autonomo, revisione funzionale, formato, obiettivo, mandatario, limiti, stato, scadenze. | Una revisione corrente. Un aggiornamento usa la revisione attesa. La chiusura di un avviso unico non si annulla con un riavvio. |
| Occorrenza di lavoro | Incarico, passo stabile, periodo o evento logico, revisione di input e dipendenze. | Una ripresa riusa l’occorrenza. Un segnale ripetuto non la duplica. Le modifiche sostanziali superano la vecchia revisione. |
| Assegnazione | Occorrenza, proprietario tecnico, generazione monotona, inizio e fine. | Solo la generazione corrente può avanzare. Il tempo è quello autorevole server. |
| Effetto | Intenzione autonoma, occasione, ruolo semantico, oggetto, destinatario, conseguenza immutabile e controllo di duplicazione. | Una decisione applicativa per quella conseguenza. Non dipende dalla posizione del passo nell’array, dal turno o dal worker. |
| Comando nativo | Associazione fra effetto e operazione presso il proprietario. | Conservare chiavi distinte per richiesta e accettazione. Una ricevuta nativa resta correlabile anche dopo cambio di versione. |
| Uscita e tentativo | Una voce logica per consegna prevista. Tentativi con ID proprio, tempi, destinatario vincolato, esito e riscontro. | Nuovo tentativo sullo stesso effetto soltanto se consentito. Mai riusare l’identità per un payload materialmente diverso. |
| Ingresso | Produttore, ambito della fonte, consumatore e ID di evento documentato. | Se disponibile, accettazione idempotente e registrazione atomica del lavoro conseguente. Altrimenti usare riletture ripetibili e convergenza di stato. |

La chiave dell’effetto e la sua rappresentazione semantica hanno funzioni diverse. Per «una volta in tutto» mantenere anche il limite trasversale alle revisioni. Un cambiamento sostanziale genera un successore esplicito, dopo risoluzione di eventuali tentativi precedenti. Un rinnovo di assegnazione non cambia tale identità. Un secondo comando identico intenzionale in futuro può ricevere una nuova chiave.

<a id="c16-02"></a>

## C16-02 · Macchine a stati separate

Il primo incarico H05 mantiene ACTIVE, PUBLISHED, STOPPED, EXPIRED, REVOKED e FAILED. Non modificare la sua macchina a stati per rappresentare la consegna remota. L’esecuzione di una richiesta HTTP segue [ExecutionStatus](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/work.py#L27-L38), che può terminare mentre l’incarico continua.

Per il singolo effetto proponiamo il seguente modello. Le etichette sono una vista di progetto e non estendono l’enum del primo Ask.

```mermaid
stateDiagram-v2
    [*] --> Prepared
    Prepared --> AwaitingDecision
    AwaitingDecision --> Prepared: autorità aggiornata
    AwaitingDecision --> Closed: rifiuto, stop o scadenza
    Prepared --> Closed: stop, scadenza o diniego definitivo
    Prepared --> Committed: commit locale provato
    Prepared --> AuthorizedAttempt: uscita registrata
    AuthorizedAttempt --> PendingRemote: presa in carico tracciabile
    PendingRemote --> PendingRemote: progresso o verifica non conclusiva
    PendingRemote --> Applied: conseguenza dimostrata
    PendingRemote --> NotApplied: mancato effetto definitivo
    PendingRemote --> Uncertain: non più verificabile
    AuthorizedAttempt --> Applied: riscontro sufficiente
    AuthorizedAttempt --> Uncertain: risposta mancante
    AuthorizedAttempt --> NotApplied: mancato effetto certo
    Uncertain --> PendingRemote: operazione identificata in corso
    Uncertain --> Uncertain: riconciliazione protetta
    Uncertain --> Applied: prova positiva
    Uncertain --> NotApplied: prova negativa definitiva
    NotApplied --> Prepared: nuovo tentativo ammesso
    NotApplied --> Closed: termine o stop
    Applied --> [*]
    Committed --> [*]
    Closed --> [*]
```

AuthorizedAttempt indica una decisione persistita prima dell’uscita, con possibilità che l’invio sia avvenuto. Se il processo muore tra registrazione e invio, trattare conservativamente il tentativo come incerto in assenza di prova contraria. Un’accettazione asincrona con riferimento interrogabile o correlazione equivalente passa a PendingRemote. Se manca qualunque possibilità di correlazione, conservare il fatto dell’accettazione con conseguenza Uncertain. Si segue l’operazione senza un secondo comando. Valgono le [regole per riscontri, esiti parziali, arresto e ripetizioni](raccordi.md#uscite). Una mancata risposta locale al commit richiede consultazione della ricevuta sul proprietario autorevole prima della prossima azione. L’incertezza del chiamante sul commit è una condizione di osservazione. Non aggiungere una transizione artificiale nell’archivio che potrebbe avere già confermato Committed. Finché l’esito non è ricostruito, il chiamante non può trattarlo come Prepared. Non usare una replica in ritardo per dedurre che il commit sia fallito.

Il diagramma riguarda una conseguenza elementare osservabile. Un esito composto parziale va scomposto per conseguenza dimostrabile. Un completamento tecnico del fornitore può essere soltanto una prova intermedia rispetto all’obiettivo della persona. La richiesta di annullamento è un comando distinto, il cui esito non sostituisce quello del lavoro originario.

Lo stato composto specifica obblighi conclusi, in attesa, non eseguiti e incerti. Un incarico fermato può avere un tentativo esterno ancora da riconciliare. Un effetto già applicato e poi compensato rimane nella storia come applicato, con una seconda operazione collegata.

Nel [percorso locale](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi), recuperare il monitoraggio con il riferimento originario dal centro globale. La conversazione aperta non conferisce autorità sull’incarico. Per il connettore distinguere la registrazione del tentativo (`possible`) dalla presa in carico tracciata (`accepted`). Entrambe escludono un secondo invio. La presa in carico non prova applicazione o consegna.

<a id="c16-03"></a>

## C16-03 · Ammissione, prenotazione e scadenza della presa

**T1, ammissione.** Verificare autorità, termine, formato, dipendenze e capacità di sostenere la promessa. Serializzare la chiave di comando. In un commit registrare mandato o riferimento valido, lavoro iniziale, prossima attivazione, controllo di consumo quando richiesto e ricevuta. Restituire ammissione dopo commit. Se la risposta si perde, risolvere la stessa chiave. Non bloccare la facoltà di stop a causa di una quota di inferenza.

**T2, presa.** Transazione breve. Selezionare solo lavori in stato compatibile, con passo supportato, eleggibili per tempo e priorità. Bloccare poche righe disponibili con `FOR UPDATE SKIP LOCKED` per la sola coda. Ordinamento deterministico entro la classe, per scadenza utile, prossima attivazione e identità. Prevedere equità fra titolari e capacità riservata agli avvisi già accettati. Incrementare la generazione, assegnare proprietario e scadenza e restituire l’istantanea minima. Un lotto deve poter iniziare prima della scadenza delle prese. Chiudere prima di inferenza, solver, attese o rete.

**Tra le transazioni.** Una richiesta di rinnovo confronta occorrenza, revisione, generazione, proprietario, durata residua e scadenza assoluta. Se la presa è già scaduta, il rinnovo non la rianima. Il worker interrompe il lavoro cancellabile. Un recuperatore classifica lo stato prima di rimettere in coda. Una lettura scaduta si può rifare se ammessa. Un’uscita possibilmente avvenuta richiede riconciliazione.

Nel [monitoraggio locale](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi) il worker misura il tempo residuo a partire da prima dell’ultima lettura dell’orologio PostgreSQL di T2. La latenza del commit consuma parte di questo tempo. Allo scadere interrompe la lettura cancellabile, scarta anche un valore restituito nonostante la cancellazione e lascia che il proprietario stabilisca se riprendere la stessa verifica o chiudere l’incarico. Il timer monotono locale può solo interrompere. Per avanzare vale la verifica transazionale di T3.

**T3, rientro.** Accettare il risultato tecnico solo se coincidono le seguenti guardie. Una mancata corrispondenza impedisce l’avanzamento. Una ricevuta esterna tardiva attendibile va comunque correlata al tentativo come fatto da riconciliare, senza attribuire al vecchio worker il diritto di pubblicare.

```text
same work revision and occurrence
same lease owner and fencing generation
lease still valid after waiting for locks
supported input and decision versions
remaining time sufficient for the required step
current policy, mandate and admissible data
current target and complete protected dependencies
no incompatible prior effect or terminal outcome
```

**T4, stop.** Serializzare stop, sostituzione e decisione finale sullo stesso perimetro di controllo. Aumentare la generazione, rimuovere attivazioni incompatibili e non aprire altri tentativi. Se l'uscita ha già superato il confine protetto, lo stop può diventare «nessun nuovo invio, esito precedente da verificare». Dichiarare questa differenza al momento dell’accettazione di un canale esterno.

<a id="c16-04"></a>

## C16-04 · Transazione della modifica e seguito

[Consolidamento · Confini di commit sul candidato](incarichi-ricevute.md#commit)

Esempio per effetto e1, spostamento, seguito e2, avviso. Presuppone servizi capaci di partecipare all’unità transazionale richiesta. Nessuna transazione PostgreSQL resta aperta durante I/O esterno.

1. Acquisire secondo ordine stabile le risorse che devono competere, inclusi stato di decisione, disponibilità protetta, limiti consumabili e bersaglio. Concordare l’ordine con i percorsi interattivi e le funzioni del dominio. Un lock sull’incarico non blocca un editor della Timeline.
2. Verificare se la ricevuta esiste. Se presente, comporre il risultato senza richiamare la mutazione. Se manca, eseguire C15-05/06 e il comando del proprietario nella transazione esterna quando ammesso.
3. Per `pending_confirmation` associare il riferimento della proposta e attendere la scelta. Non inserire l’avviso di successo. Per `committed` conservare il riferimento del nuovo stato e il consumo. Se l'accettazione avviene successivamente, verificare lo stesso obbligo nella transazione di accettazione.
4. Se l'avviso è indivisibile, includere pubblicazione e riscontro nello stesso commit. Se è differibile, registrare il solo obbligo di e2 con chiave univoca, dipendenza dal successo di e1 e termine. Se la scrittura obbligatoria fallisce, annullare il commit. Una semplice chiamata dopo commit lascerebbe una finestra di perdita.
5. Conflitto di serializzazione o deadlock risolto dal database con aborto certo → ripetere l’intera decisione locale nei limiti del budget e della versione autorizzata. Esito del commit ignoto → consultare la prova transazionale. Non assumere che un errore di connessione equivalga ad aborto.
6. La pubblicazione differita rilegge fatto storico e autorizzazioni. Se l’orario è cambiato ancora, evitare di presentare l’orario precedente come corrente. Un ritiro del canale non rende falso il fatto storico.

Se il servizio proprietario conclude internamente la propria transazione prima che il chiamante possa registrare un seguito obbligatorio, il profilo atomico non è disponibile. Valutare la funzione in sessione o un’intenzione registrata dallo stesso proprietario. Non affidare questa proprietà a una sequenza di due chiamate applicative.

<a id="c16-05"></a>

## C16-05 · Uscite, consumatori e ordine

Associare alla voce di uscita l’evento persistito dal produttore. Nella transazione di consumo collegare ricevuta, eventuale figlio, conseguenza e riserve secondo il [protocollo di ammissione](cicli-automazioni.md#transazioni). Una riconsegna e una nuova attivazione sono casi distinti.

Per un’uscita in outbox conservare tipo e versione, destinatario logico, ID dell’effetto, riferimento minimo al contenuto autorizzato, vincolo di ordine, disponibilità, scadenza e stato del tentativo. Per una conferma puntuale il riferimento deve riprodurre esattamente il contenuto approvato. Se il materiale non è più accessibile o è cambiato non sostituirlo con una nuova generazione AI.

**Prima della trasmissione.** Prenotare il tentativo e le risorse, controllare che le finestre di deduplicazione del destinatario coprano i ritentativi, riesaminare i permessi e la destinazione. Dopo la decisione di uscita persiste un intervallo in cui una revoca può arrivare quando il comando non è più ritirabile. Se il requisito esige revocabilità fino al commit remoto, è necessaria una capacità del destinatario che la imponga. In caso contrario non offrire quella garanzia.

**Lato ricevente interno.** Verificare produttore, generazione e formato. Registrare accettazione e cambiamento locale in un commit oppure salvare un nuovo lavoro durevole prima di prendere in carico il messaggio. Una consegna duplicata compatibile restituisce l’esito originale. Se una sequenza documentata richiede n prima di n+1, attendere il predecessore o rileggere il proprietario. Non assumere sequenze contigue per ogni provider. Separare le risorse indipendenti per non bloccare l'intera persona.

**Riscontro.** Un solo componente controlla i ritentativi per tipo di uscita. Disattivare o contabilizzare le ripetizioni interne di SDK e trasporti. Un timeout dopo possibile accettazione non avvia un invio alternativo. La nuova osservazione del risultato può arrivare da risposta diretta, consultazione di stato o riconciliazione qualificata di H17.

<a id="c16-06"></a>

## C16-06 · Recupero per punto di interruzione

| Ultimo fatto durevole | Azione ammessa | Esito da evitare |
|---|---|---|
| Presa effettuata, nessuna uscita possibile | Riprendere dopo controllo della presa scaduta e nuova generazione. | Dare validità al risultato tardivo dello stesso calcolo. |
| Comando locale forse concluso | Leggere la ricevuta del proprietario e l’eventuale successore. | Deducendo il successo dalla sola uguaglianza di orario si attribuirebbe a Dante una modifica manuale. |
| Commit locale con seguito registrato | Riprendere solo il seguito dovuto. | Spostare nuovamente o consumare una seconda quota. |
| Tentativo registrato, ricezione incerta | Isolare l’incertezza e interrogare il destinatario se autorizzato. | Nuovo tentativo con una chiave diversa. |
| Risposta esterna positiva ricevuta dopo cambio di generazione | Registrare la prova sul tentativo, riconciliare mediante il proprietario corrente. | Scartare l’unica prova dell’effetto o pubblicare da un mandato revocato. |
| Provider ha accettato lavoro asincrono | Monitorare l’ID di operazione fino allo stato terminale se previsto. | Dichiarare completato il lavoro all'accettazione. |
| Errore permanente di formato | Quarantena circoscritta, motivo sanitizzato e gestione operativa. | Ritentativi infiniti o eliminazione silenziosa della promessa. |

Per errori temporanei sicuramente ripetibili usare ritardo esponenziale limitato con dispersione e vincolo di attesa del destinatario. Calcolare il prossimo istante rispetto all’ultima decisione ancora utile. Se non rimane margine passare allo stato di scadenza o fallimento del profilo. La scadenza del lavoro blocca nuove azioni, non cancella la necessità di chiarire quelle già partite. Definire limiti di questa riconciliazione separatamente.

**Passaggio di generazione del connettore.** Dopo una risposta tardiva a invio, consultazione di stato o callback, la generazione precedente non può ottenere il risultato né avanzare il lavoro. Il titolare corrente può acquisire la prova in una transazione distinta solo con generazione superiore attestata, stessa persona, account, storia, epoca, versione, concessione, destinazione e correlazione del tentativo. Ripetere autenticazione e controlli sulla connessione e sullo stato corrente. Conservare lo stop. Nessun nuovo invio, nessuna attestazione di consegna o autorizzazione al riuso tecnico dalla sola prova tardiva. [Verifiche locali](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi).

**Successore di una modifica.** Per [Home](chat-home.md#api) e per il passo nativo, identificare la modifica tramite ricevuta e leggere a parte la collocazione della stessa Schedule sull’attività del titolare. Vincolare anche l’occorrenza quando prevista. Conservare la prova storica se l’intervallo non è più risolvibile. Una coppia di orari locali senza fuso ha bisogno del fuso attuale verificato e di due istanti univoci. Il replay del piano mantiene il riferimento dello stato prodotto anche quando `current` rappresenta uno stato successivo. Nessuna riscrittura o nuova notifica.

**[V18 e V19 nel profilo sintetico](../../../workstreams/44-implementation-plan/registro.md#recupero-operazioni).** La creazione privata ha un'identità stabile e un solo tentativo registrato prima di uscire. Dopo accettazione conservare la stessa operazione anche quando la consultazione scade. Lo stop locale non invia comandi. Solo una decisione distinta può richiedere l'annullamento di quella precisa operazione ancora pendente. Conservare separatamente tentativo ed eventuale conferma di ricezione, anche se il successo originario arriva prima. Dopo una risposta persa rileggere il tentativo e non emetterlo di nuovo. Il successo tardivo resta un fatto storico, senza promozione del percorso fermato.

<a id="c16-07"></a>

## C16-07 · Cambio di versione, ripristino e diagnosi

Una versione in ingresso dichiara formati leggibili, scrivibili e trasformabili, tipi di effetto e livelli di garanzia. Distribuire prima lettori compatibili, poi abilitare i nuovi produttori. Impedire che vecchi worker prenotino formati che non riconoscono. Una migrazione conserva riferimenti, consumi, termini ed effetti incerti e deve poter distinguere versione già convertita. Un ritorno di versione che perderebbe nuove promesse deve lasciare un esecutore compatibile oppure bloccare la migrazione prima dell’attivazione.

**Destinatario privato.** Nel formato 1 di [watch_command](../../../database/dictionary/tables/watch_command.json) il destinatario è implicito nella coppia immutabile account e persona del comando di creazione. Convertire in una destinazione esplicita in lettura soltanto dopo aver verificato la catena di revisioni, gli intenti e l’epoca. Ripetere alla pubblicazione anche dopo una presa valida. Conservare l’originale, senza riscrivere consumi, termini o identità. Un formato ignoto o una catena incompleta bloccano la pubblicazione. Questa regola non fornisce un destinatario predefinito ad altre famiglie.

**[Registro delle deleghe](../../../database/README.md#private-delegation-ledger).** Il formato 1 distingue mandato, saldo, uso e appartenenza degli effetti. Per la diagnosi interna rileggere il mandato sotto protezione del titolare e dell’epoca, ricostruire gli importi dalle ricevute e confrontare ogni appartenenza e saldo. Misurare il numero di riserve aperte e l’età della più vecchia. Rifiutare contraddizioni senza riparazioni implicite. Una storia interamente arretrata potrebbe essere coerente. La [prova locale](../../../workstreams/44-implementation-plan/registro.md#quote-delega) non autorizza la riapertura delle uscite.

**Confronto in isolamento.** Il [servizio](../../../../apps/backend/src/dante/modules/integrations/delegation.py) ricostruisce un’impronta ordinata di tutti i record della coppia account e persona dopo aver verificato isolamento e storia. Include anche mandati senza movimenti, appartenenze, revisioni e ricevute. Richiede una prova indipendente della stessa famiglia con epoca e generazione successive, storia distinta e termine valido dopo la lettura. Una differenza impedisce di attestare la continuità, anche a conteggi uguali. Il confronto è solo diagnostico. Vedere [copia precedente a una revoca](../../../workstreams/44-implementation-plan/registro.md#criteri-vigenti).

Dopo ripristino, tenere chiuse le uscite. Stabilire una nuova epoca che escluda i worker precedenti e riallineare stop, mandati, controlli H09, ricevute, frontiere di sincronizzazione e tentativi forse partiti dopo la copia recuperata. Un contatore ripristinato dal medesimo backup non basta a distinguere due epoche. Se manca una prova indipendente, isolare le operazioni esposte nel periodo dubbio. Riaprire per famiglia quando la dipendenza è dimostrabile. Il protocollo fisico è una dipendenza H19 e H24.

Misurare età del lavoro dovuto, tempo residuo alla presa, ritardi per classe, scadenze perse, conflitti, prese recuperate, tempo in esito ignoto e ultimo punto di avanzamento. Tenere separati registri necessari al recupero e telemetria di prestazione. Un exporter non disponibile non deve rendere ripetibile un effetto già eseguito.

**Raccordo con H19–H22.** Per il confine transazionale effettivo e la ripresa delle assegnazioni consultare [C19-03](19-persistenza.md#c19-03) e [C21-04](21-capacita.md#c21-04).
