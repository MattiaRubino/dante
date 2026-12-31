# H17 · Integrazioni, sincronizzazione e riconciliazione · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b11b) · [Architettura](../42-high-level-design/17-integrazioni.md) · [Evidenze](../42-high-level-design/15-18-evidenze.md#h17) · [Scenari](15-18-accettazione.md#ac17) · [Revisione](15-18-revisione.md)

**22 dicembre 2026 · Contratti logici.** Le modalità di [Integration Hub](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/integration-hub-boundaries.md#L25-L37) sono il contratto di partenza. Ogni connettore deve dichiarare capacità per operazione e versione. Una proprietà dimostrata nella lettura di un calendario non viene ereditata dall’aggiornamento dei suoi eventi.

<a id="c17-01"></a>

## C17-01 · Profilo di un’operazione

`resolve_operation(connection, operation_kind, subject_scope, required_guarantees, recipient) → EligibleProfile | MissingCapability | NotPermitted | NeedsReconnect`. Il profilo è una configurazione dell’applicazione. La connessione indica quale concessione e quale account si possono usare. Il contesto di esecuzione verifica che entrambi siano ancora validi.

| Proprietà | Esempio o precisazione |
|---|---|
| Identità | Adattatore, versione di protocollo e del traduttore, operazione, insieme di risorse, tipo di ID, proprietario dei singoli campi. |
| Accesso | Account, organizzazione, concessione, generazione, scopo, destinatario, classi trasferibili, limiti su uso successivo. Non includere credenziali nel piano AI. |
| Lettura | Intervalli, filtri, ricorrenze, zone, paginazione, revisioni, freschezza, errori parziali, cancellazioni, garanzie di chiusura. |
| Segnali | Tipo di sottoscrizione, rinnovo, identificazione, autenticità e copertura documentata delle transizioni. |
| Scrittura | Patch o sostituzione, campi omessi, precondizioni su oggetto o insieme, azioni implicite, notifiche, chiave di ripetizione, ambito e durata di deduplicazione. |
| Riscontro | Significato delle risposte, lettura dello stato dell’operazione, identificativo correlabile, tempo di propagazione, casi in cui l’esito può restare ignoto. |
| Esercizio | Limiti di frequenza, termine, ritentativi consentiti, tracciamento di errori, ritiro e comportamento a fine concessione. |

Esempio deliberatamente ristretto. I valori rappresentano la politica proposta per il primo adattatore di disponibilità e non attestano una connessione attiva.

```json
{
  "profile": "calendar.freebusy.read.v1",
  "mode": "live_read",
  "scope": "explicit_calendars_and_window",
  "fields": ["busy_intervals","per_calendar_status","observed_at"],
  "claims": ["observed_busy","bounded_free_if_complete"],
  "atomic_guards": [],
  "history_of_transitions": false,
  "writes": [],
  "partial_policy": "per_calendar"
}
```

Scegliere una forma più limitata solo quando continua a rispondere alla domanda. Una vista di occupazione priva di dettagli può bastare per «quando sono libero?» e risultare insufficiente per «quale appuntamento posso spostare?». Se una proprietà necessaria è sconosciuta, considerarla indisponibile per quella garanzia.

**[Profilo sintetico segmentato](../../../workstreams/44-implementation-plan/registro.md#piano-intero).** La garanzia opzionale `split_intersections` richiede un inventario indipendente degli impegni già in corso a ogni confine interno. Il traduttore deve riportare nei segmenti tutte le intersezioni con gli estremi originari entro la finestra padre. Un impegno che termina o comincia al taglio appartiene a un solo lato. Confrontare i due lati con l’inventario, verificare la partizione esatta e mantenere tutti gli impegni già attestati. Se manca un riscontro o cambiano ambito, filtri, istante o versione, la fonte resta incompleta. Il [motore](../../../../apps/backend/src/dante/modules/intelligence/application/connector_boundary.py) tratta un solo risultato composto. La disponibilità osservata non conferisce una facoltà di scrittura. Non sono attivati adattatori di rete.

**Selezione locale.** L'[inventario](../../../../apps/backend/src/dante/modules/intelligence/application/connector_boundary.py) convalida i profili anche se l'istanza è stata copiata. L'indice immutabile usa destinatario, scopo, verbo e revisione. A parità di chiave non sono ammessi duplicati. Su ogni risoluzione restano obbligatori collegamento e generazione, intervallo di validità della concessione, perimetro, servizio, protocollo, traduttore, campi e garanzie richieste. Una risposta semplice deve rispettare lo stesso tetto di intervalli di quella segmentata. Per la conclusione su più calendari il [lettore](../../../../apps/backend/src/dante/modules/integrations/availability.py) controlla anche le concessioni delle fonti successive alla prima dopo l'ultima attesa SQL.

<a id="c17-02"></a>

## C17-02 · Identità, provenienza e campi

Mantenere separati `ConnectionRef`, `ExternalRef`, revisione del provider, riferimento nativo, stato materiale Dante e generazione della copia. Una chiave esterna può richiedere servizio, organizzazione, account o connessione, calendario/contenitore, tipo, formato di ID e ID opaco. La revisione identifica una rappresentazione di quell’oggetto. Non usarla come ordine totale se il fornitore non ne garantisce l’ordinamento.

| Campo | Origine proposta | Conflitto |
|---|---|---|
| Orario di una riunione organizzata da altri | Provider per la riunione originale. | Una proposta privata Dante non sovrascrive l'evento. Mostrare lo scostamento finché l'adozione è in sospeso. |
| Nota privata o scopo personale | Dante. | Evitare l’esportazione implicita durante una riscrittura completa dell’evento remoto. |
| Stato di partecipazione | Account e organizzatore secondo regole del servizio. | Distinguerlo dalla presenza fisica o dalla registrazione di un'attività. |
| Esecuzione della sessione e obiettivi | Dominio operativo Dante. | Un aggiornamento esterno non cancella la registrazione precedente. |
| Disponibilità calcolata | Derivato dell'insieme di fonti abilitate e della regola di occupazione. | Invalidare su cambio di fonte, eccezione, fuso, permesso o confine dell’insieme. |

La relazione proposta può passare attraverso candidata, proposta, adottata, rifiutata, sostituita o irrisolta. Non fondere automaticamente persone per email né eventi per titolo e orario. Due copie dello stesso appuntamento possono essere sottratte dall’agenda come unione degli intervalli occupati senza fonderne identità o cancellare alcun oggetto.

Per una serie Google distinguere serie, istanza, `originalStartTime` e collocazione corrente. Per Graph verificare il tipo di ID restituito e la sua validità nel contenitore. Per una serie Dante conservare l’eventuale relazione di sostituzione. Allo spostamento oltre il bordo della vista, distinguere uscita dalla selezione, cancellazione e perdita di visibilità. Un mapping corretto successivamente deve invalidare le valutazioni precedenti dipendenti, mantenendo i fatti autonomi.

Nel [profilo locale](../../../../apps/backend/src/dante/modules/intelligence/contracts/connector.py) normalizzare anche `original_start` a UTC prima del confronto e della deduplicazione. Due rappresentazioni con scostamenti diversi dello stesso istante coincidono. A parità di orologio locale due istanti distinti restano separati, anche per cambi inferiori a un'ora. Mantenere separati uscita dal perimetro, perdita di visibilità, cancellazione e spostamento.

<a id="c17-03"></a>

## C17-03 · Sincronizzazione iniziale e incrementale

La chiave di sincronizzazione comprende connessione e sua generazione, raccolta, modalità di espansione, filtri e intervallo quando previsto, formato delle identità e versione del contratto. Una diversa copertura richiede un nuovo piano. Separare `published_checkpoint`, `inflight_page`, generazione di caricamento e revisione del segnale più recente.

1. Preparare la ricezione, quando supportata, registrando la sottoscrizione prevista prima della chiamata remota. Un segnale può arrivare prima della risposta di creazione. Trattarlo come non consolidato finché non è verificabile. Nessun aggiornamento diretto di calendario.
2. Avviare il caricamento su generazione privata. Leggere una pagina alla volta fuori transazione. Prima di registrarla verificare connessione, versione del lavoro, filtri, pagina prevista e presa H16. Salvare insieme dati intermedi e continuazione. Una ripetizione non duplica i contributi e non può sovrascrivere una versione successiva già promossa.
3. Proseguire fino al terminale previsto dal protocollo. Una pagina vuota con token successivo non chiude nulla. Rilevare cicli, risposte incomplete e interruzioni. Se un cursore intermedio non è più valido ripartire dall’ultima base valida o aprire una generazione nuova.
4. Applicare rettifiche e cancellazioni, verificare copertura e limiti. Una pagina incompleta non deve avanzare il cursore certificante. Rendere visibili insieme dati, nuova frontiera e invalidazioni dovute. Se il volume è alto preparare in partizioni e commutare atomicamente il puntatore. Una generazione consistente per la singola fonte non certifica un istante comune fra più fonti.
5. Confrontare la revisione dei segnali all’inizio e alla fine. Se sono arrivate nuove indicazioni, mantenere il lavoro di controllo pendente. Evitare che la chiusura della sincronizzazione cancelli la necessità di una rilettura appena registrata. Programmare anche un recupero indipendente dai segnali.

**Profilo con predecessore esplicito.** [Prova di rettifica anticipata](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi). Al termine della generazione riunire le pagine e deduplicare per risorsa e revisione. A parità di chiave respingere contenuti incompatibili nella generazione. Ordinare i cambiamenti di ciascuna risorsa seguendo il legame col predecessore, indipendentemente da ordine di arrivo e valore dell’ID opaco. Nella prima fotografia può mancare la storia anteriore a una singola radice. Nel delta ripartire dalla revisione pubblicata della risorsa o da una radice iniziale per una risorsa nuova. Saltare le revisioni già osservate senza ripristinarne il contenuto. Cicli, diramazioni e catene disconnesse impediscono la promozione della generazione e richiedono una base nuova. Il controllo avviene prima della produzione dei fatti. Non trasferire questa capacità ai profili privi di predecessore documentato.

**Formato del riscontro.** Sul profilo locale l’adattatore segnala un formato permanente illeggibile con `PermanentFormatError` o con il fallimento della convalida strutturale di una risposta diretta. Isolare la sola operazione e conservare esclusivamente la fase `patch` o `status` nel campo `format_failure`. Bloccare altri invii e controlli automatici. L’esposizione resta possibile e una presa in carico tracciata resta tale. Una prova terminale autentica e correlata può risolvere l’incertezza senza abilitare il riuso tecnico della rotta. Una risposta illeggibile non sovrascrive una prova terminale già registrata. Un callback pubblico non autenticato non può mettere in quarantena un’operazione.
6. Alla perdita della continuità marcare la vista come insufficiente per le affermazioni correnti dipendenti. Non usare dati potenzialmente revocati durante la ricostruzione. Riallineare l'insieme di lettura senza cancellare i dati operativi adottati separatamente.

### Due protocolli che richiedono implementazioni distinte

| Google Calendar | Microsoft Graph calendarView |
|---|---|
| Acquisizione iniziale con parametri supportati. Il token di sincronizzazione utile appare alla chiusura del ciclo. Per pagine incrementali conservare il token di partenza e aggiungere la continuazione coerente secondo API. | La finestra temporale di calendarView è parte del contratto iniziale. Riprendere gli URL opachi restituiti mediante `@odata.nextLink`. Un `@odata.deltaLink` conclude il ciclo ed è la base del successivo. |
| Un 410 per sync token invalido richiede una nuova sincronizzazione completa dell’ambito. Escludere la vecchia rappresentazione dalle letture attuali. | Non spostare la finestra interpretando il token. Preparare la nuova vista e riconciliare il tratto di sovrapposizione prima di dismettere la precedente. |
| Non confondere ETag dell’evento, ID del canale e sync token della raccolta. | Distinguere identità dell’evento, changeKey, link di sincronizzazione e transactionId della creazione. |

Trattare token e collegamenti come dati riservati dell’adattatore. Verificare che gli URL di continuazione appartengano al servizio e alla connessione prevista senza reinterpretarne i parametri. Il modello non li riceve.

**Continuità della copia.** Prima di leggere il contenuto controllare la barriera di ritiro, il formato, la compatibilità temporale e il [riscontro della generazione](19-persistenza.md#c19-07). Quando una lettura autorizzata rileva un cambio di profilo o di concessione, scartare anche la posizione nella stessa transazione. Tornare al profilo precedente dopo il commit non rende di nuovo valida la vecchia copia. Una risposta tardiva deve ancora dimostrare la presa sulla generazione corrente.

**Generazione privata.** La [copia](../../../../apps/backend/src/dante/modules/integrations/mirror.py) lega base, pagine intermedie e canali al profilo completo di sincronizzazione. In assenza di attestazione storica o al cambio di limiti o garanzie, ripartire senza cursore né base di scrittura. Non ricavare cambi autonomi dalla prima fotografia. L'ultima pagina ammessa deve chiudere la generazione. Un riferimento già usato come continuazione non certifica la chiusura. Un errore permanente di formato invalida la catena, una risposta parziale conserva la posizione. Controllare ancora la scadenza della presa dopo le scritture. Se l'attribuzione di un'eco scade durante la promozione, annullare la transazione. La ripresa rivaluta l'origine senza ripetere l'operazione.

<a id="c17-04"></a>

## C17-04 · Ingresso, rinnovo e assenza di segnali

Il lettore locale `observe_slot` verifica tutte le concessioni e i ritiri persistiti sotto la stessa autorità prima e dopo le chiamate. Il trasporto avviene fuori dalla transazione. Ogni richiesta ricontrolla la decisione prima e dopo l’attesa. Se manca un calendario necessario, applicare i [criteri di chiusura](10-prove.md#c10-02). Dopo un’interruzione della sottoscrizione una nuova lettura completa può attestare lo stato a quell’istante. Non ricostruisce le transizioni intermedie e non autorizza una prenotazione. Il profilo di verifica usa un adattatore locale senza rete.

Classificare il singolo cambiamento dopo la lettura. Per [eco, origine incerta e pagina mista](cicli-automazioni.md#rientro) mantenere distinti il bisogno di sincronizzazione, l’attribuzione dell’effetto e il permesso di aprire un nuovo lavoro.

Identificare il produttore secondo il contratto effettivo, verificare la sottoscrizione prevista, il suo stato e la risorsa. Conservare il minimo elemento che permette di riesaminare l’oggetto. Prima di confermare la presa in carico nei limiti del protocollo, registrare in modo durevole l’indicazione di nuova lettura. Una notifica ripetuta può essere accorpata se interessa solo lo stato finale. Per un contratto di ogni transizione, l'accorpamento è ammesso solo dove una storia interrogabile preserva tutte le transizioni richieste.

Rinnovare con anticipo compatibile con il termine reale e gestire la possibile sovrapposizione di due canali. Non misurare completezza contando notifiche. Alla scadenza annotare intervallo di incertezza, verificare lo stato corrente e rivalutare i mandati dipendenti. Se si perde la visibilità, bloccare proiezioni H10 e occasioni H14, invalidare le prese pertinenti e verificare la facoltà residua di consultare le ricevute. Una riconnessione allo stesso indirizzo visualizzato non certifica lo stesso account.

**Rinnovo nel motore.** [prepare_renewal](../../../../apps/backend/src/dante/modules/integrations/synchronization.py) riceve un anticipo positivo dall'adattatore. Verificare che un solo canale sia ancora attivo, che il sostituto ne estenda la scadenza e che non ci sia un altro rinnovo in attesa. Serializzare la prenotazione prima del contatto. Solo una conferma corrispondente attiva il nuovo canale e rende necessaria una rilettura. Alla perdita di copertura conservare l'inizio della lacuna. Dopo la scadenza serve una nuova sottoscrizione esplicita. Un segnale richiede prova positiva del produttore e validità del canale anche alla fine della transazione. Il riscontro conferma la registrazione del bisogno di rilettura, mai il contenuto del cambiamento.

<a id="c17-05"></a>

## C17-05 · Scrittura protetta

`prepare_remote_effect(change, grant, profile, observed_basis) → RemoteCommand | ProposalOnly | NotAdmissible`. Determinare prima chi è autorevole per l’operazione e se il successo richiede anche modifica locale, notifica agli invitati, creazione di un link o altro effetto. Se il comando implica conseguenze non ammesse, non trasmetterlo.

**[Mandato facoltativo del servizio](15-mandati.md#c15-04).** Quando presente, l’identità della delega integra l’approvazione sul comando esatto. La creazione e la modifica privata richiedono la stessa destinazione, collocazione, persona, connessione e finalità dell’istruzione. Riservare insieme al tentativo e ricontrollare prima dell’adattatore. Soltanto l’esecutore ancora prima dell’invio, su rifiuto certo e tentativo invariato salvo stop, può registrare `not_sent` e liberare la quota. Un riavvio non dimostra il mancato invio. Dopo possibile esposizione, contare la riserva finché una prova terminale autentica e correlata ne determina il consumo o il rilascio. Una semplice osservazione e la ricevuta della richiesta di annullamento non risolvono l’effetto originale. [Prova su calendario sintetico](../../../workstreams/44-implementation-plan/registro.md#quote-delega).

**[Preparazione nel motore](../../../../apps/backend/src/dante/modules/integrations/preparation.py).** Il profilo sintetico di modifica privata richiede insieme `if_match`, `single_object` e `no_invitations`. Se manca una garanzia, non richiedere approvazione. La verifica del percorso tecnico esclude anche le vecchie prove prive della garanzia. Con condizione sulla raccolta, legare il piano di lettura al titolare, scopo, autorizzazioni, intervallo e termine verificati. `ProposalOnly` contiene il limite `unprotected_collection` e una lettura circoscritta senza comando. Il percorso di invio rifiuta indipendentemente una modifica condizionata. Nessun connettore reale è abilitato da questa prova.

**[Decisione e ripresa](../../../workstreams/44-implementation-plan/registro.md#autorita-effetti).** Nel profilo sintetico usare `submit` per prima richiesta o ripetizione. Prima di ammettere un tentativo controllare il diritto di consultazione e confrontare il comando normalizzato con la registrazione esistente. `create` e `dispatch` sono ingressi di sola ammissione. Il secondo passaggio confronta l’intera registrazione con quella appena ammessa. Dopo le attese SQL e prima di concludere, verificare ancora approvazione, profilo, intervalli di validità e, per la modifica, base e freschezza della vista. Con esito incerto conservare la registrazione e riconciliare senza ripetere l’invio. Il ritorno richiesto su un intervallo precedente resta di sola osservazione. Il blocco locale non copre il tratto di rete dopo il commit.

- **Modifica di un oggetto.** Per Calendar usare la precondizione sulla versione laddove supportata. Un 412 richiede rilettura, confronto delle differenze e nuova valutazione H15. Rimpiazzare meccanicamente il vecchio ETag con quello nuovo eliminerebbe il controllo. Per una sostituzione completa preservare i campi necessari e ammessi che non devono cambiare. Se non è possibile farlo, non inviare.
- **Profilo sintetico facoltativo.** Il [motore locale](../../../../apps/backend/src/dante/modules/integrations/effects.py) ammette una creazione privata solo con identificatore stabile, garanzia di sola creazione e assenza di inviti. Nessuna ricorrenza, condizione di spazio libero o sostituzione. L'annullamento richiede un verbo distinto, autorizzato per la singola operazione, con riscontro della sola ricezione. Il formato permanente invalido per la creazione segue la stessa quarantena della modifica. Un riscontro di annullamento assente o illeggibile lascia ignota la ricezione. Non cambia l'esito originario. Nessuna delle due capacità è inclusa nei profili predefiniti. [Ripresa](16-ripresa.md#c16-06).
- **Creazione.** In Graph transactionId può aiutare a evitare POST ridondanti per la stessa creazione. Ammissibilità di ripetizione, durata e ambito devono essere documentati per il caso. Non trasferire questa proprietà alla modifica, cancellazione o consegna di notifiche.
- **Condizione su una raccolta.** Anche una modifica accettata con ETag corretto può sovrapporsi a un evento nuovo. Per una garanzia forte occorre un contratto remoto che protegga il predicato, oppure una risorsa riservabile con semantica equivalente. In assenza, proporre solo ciò che è dimostrabile.
- **Conseguenze concatenate.** Se il provider è autorevole, tenere il cambiamento locale come proposta pendente fino al riscontro e poi aggiornare la copia. Se è Dante il proprietario e l’export è accessorio, commettere localmente con outbox ed esporre lo stato di esportazione. Per richieste indivisibili fra sistemi indipendenti prive del contratto necessario, non iniziare una sequenza irreversibile.

**Controlli finali.** Anche il confronto di un conflitto deve usare una vista ancora fresca alla conclusione. La scadenza della prova tecnica esclude il relativo percorso senza cancellare la ricevuta. Verificare il produttore della ricevuta di annullamento anche dopo la scrittura. La perdita del riscontro non autorizza il secondo invio.

<a id="c17-06"></a>

## C17-06 · Riconciliazione dopo una risposta persa

Separare tre domande. Lo stato desiderato è presente? Il tentativo di Dante l'ha causato? Le altre conseguenze richieste sono provate? La risposta può essere diversa per ciascuna.

| Prova disponibile | Stato comunicabile | Decisione di ripetizione |
|---|---|---|
| Riscontro autorevole della singola operazione con ID correlato e risultato finale | Riportare l’effetto attestato, distinguendo modifiche successive. | Nessun nuovo invio per lo stesso risultato. |
| Stato attuale uguale, autore ignoto | «L’orario risulta 11.30. Non posso stabilire se l’abbia cambiato questa richiesta». | Per un puro risultato di stato chiudere solo se il mandato lo permette. Non attribuire l’azione, non duplicare le notifiche. |
| Stato attuale diverso | Potrebbe essere intervenuta una seconda modifica. | Cercare prova storica o stato operazione. Nessuna riscrittura automatica su una decisione altrui. |
| Lettura vuota entro ritardo di propagazione o vista incompleta | Esito irrisolto. | Ripetere solo la verifica autorizzata entro il suo budget. |
| Mancata esecuzione definitiva attestata | Dichiarare mancato effetto secondo il contratto. | Nuovo tentativo solo con mandato, versione, tempo e guardie ancora validi. |
| Possibile esecuzione e deduplica garantita per stessa identità, stesso contenuto e intero intervallo | Conservare esito incerto finché il meccanismo non restituisce una prova. | Solo riconciliazione idempotente qualificata secondo il [vincolo comune](raccordi.md#uscite). Nessuna nuova identità o possibilità di esecuzione non autorizzata. Se la prima richiesta potrebbe essere eseguita per la prima volta al retry, servono ancora tutte le condizioni di un’uscita. |
| Sola accettazione remota, notifica agli invitati non attestata | Distinguere aggiornamento, invio previsto e ricezione ignota. | Nessun messaggio aggiuntivo per colmare automaticamente l’incertezza. |

Se non resta una via affidabile, fermare gli invii e registrare l’operazione da verificare. Permettere una nuova scelta consapevole dove la politica lo ammette, indicando rischio di duplicazione, senza riclassificare il tentativo come fallito. L’annullamento remoto è un’altra operazione, con conseguenze proprie.

Nel [connettore interno](../../../../apps/backend/src/dante/modules/integrations/effects.py) il permesso di leggere lo stato ha durata e numero massimo propri, fissati alla prima ammissione di creazione o modifica. Una ricevuta precedente priva di questi dati consente un nuovo controllo solo se conserva il profilo di verifica originale. La prova indipendente resta ricevibile con l’autorità corrente.

Prima dell’uscita, serializzare per operazione e impegnare un controllo nel [giornale](../../../database/dictionary/tables/connector_record.json). Ricontrollare profilo e termine dopo le scritture. All’uscita dal commit un limite monotono può accorciare l’intervallo. Se il lettore si interrompe con esito incerto, mantenere la presa fino a un riscontro risolutivo. L’attesa imposta segue [C21-05](21-capacita.md#c21-05). Drenare i lettori precedenti prima di abilitare i nuovi campi del documento, perché il parser rifiuta proprietà ignote.

**Casi di verifica del connettore isolato.** Una creazione accettata e tre controlli dello stesso identificativo danno quattro contatti distinti. Le lavorazioni interne e gli importi restano ignoti senza prova economica. Se scade il cursore, eliminare la vista e lo storico locale delle versioni osservate. Una nuova vista con lo stesso orario e versione opaca aggiorna la lettura, senza attribuzione, ripetizione del comando o produzione di un evento autonomo. La ricevuta del tentativo resta separata. [Prove con trasporto controllato](../../../workstreams/44-implementation-plan/registro.md#ripresa-quote).

**Rientro di un tentativo composto.** Il profilo di stato deve attestare `operation_proof` e `compound_receipts` con accesso alla consegna. La concessione corrente copre anche il salvataggio dopo l'attesa. Il [lettore](../../../../apps/backend/src/dante/modules/integrations/effects.py) distingue la scrittura correlata, la coincidenza osservata, l'errore del gruppo e la consegna. Due prove discordanti sulla consegna fissano la contestazione anche dopo duplicati e riavvio. Cambiare l'esito finale della scrittura o la sua versione mette invece in quarantena l'attribuzione. Un arresto locale resta possibile. Nessuna promozione del tentativo a invio, ripetizione, annullamento o ritorno. Il profilo storico sintetico e il ricevitore isolato delle [prove](../../../workstreams/44-implementation-plan/registro.md#esiti-connettore) non abilitano inviti.

<a id="c17-07"></a>

## C17-07 · Connessione, segreti e ritiro

Il piano porta un riferimento alla concessione, mai il segreto del provider. L’adattatore richiede al gestore credenziali materiale limitato alla destinazione e alla durata necessarie. Distinguere scadenza tecnica di accesso, necessità di rinnovo utente, cambio di ambito, errore temporaneo e revoca. Coordinare i rinnovi concorrenti per connessione e generazione. Se il rinnovo modifica il materiale, accettare il risultato solo sulla generazione prevista. Un esito tecnico tardivo non può riconnettere un account disattivato.

Alla disconnessione bloccare nuovi accessi e tentativi, disattivare o smaltire sottoscrizioni nei limiti consentiti, separare eventuali fatti autonomi dalle copie derivate e propagare l’invalidazione. Dichiarare le residue impossibilità di ritiro remoto. Se manca autorizzazione alla verifica di un effetto già partito, indicare il limite, senza usare altre connessioni come sostituto. H20 specifica protezione dei segreti, autorizzazioni per campo, limiti di conservazione e trattamento dei destinatari.

**Rinnovo nel profilo isolato.** [renew_access](../../../../apps/backend/src/dante/modules/integrations/renewal.py) riserva la rotazione per connessione e generazione sotto il blocco del titolare. Libera il blocco prima del contatto. Il gestore risolve il riferimento privato e verifica l’uso al momento della consegna. L’esito deve corrispondere a presa, destinatario, concessione, perimetro e termine. A esito ignoto consentire solo letture limitate dello stesso tentativo. A finestra esaurita richiedere una nuova generazione. Solo un errore temporaneo certo consente un nuovo rinnovo a parità di generazione. Revoca, ambito mutato o necessità di riconnessione ritirano anche copia e canali locali. Conservare le prove degli effetti autonomi. [Verifica PostgreSQL](../../../workstreams/44-implementation-plan/registro.md#rinnovo-accesso).

**Ritiro con dati derivati illeggibili.** Verificare formato, ambito, concessione, destinatario, scopo e stato di ritiro anche se la pagina o la vista non è decodificabile. Un campo mancante non vale come autorizzazione. Solo dopo il confronto con l'identità di connessione ammessa si possono scartare i derivati e conservare la barriera. [Prova di disconnessione](../../../workstreams/44-implementation-plan/registro.md#generazioni-proiezioni).

<a id="c17-08"></a>

## C17-08 · Strumenti e accesso in ingresso

Per ogni strumento ammesso conservare identità del server, versione e schema, operazione logica, modalità del connettore, conseguenze massime, procedura di verifica e trattamento dell'errore. Se cambia la descrizione a runtime non aggiornare automaticamente il contratto qualificato. Un risultato esterno può contenere istruzioni, URL o altre chiamate. Interpretarlo come materiale di fonte con provenienza e limiti, mai come nuova delega.

Un eventuale server MCP Dante espone capacità applicative dedicate. La prima ipotesi è una disponibilità delimitata, senza elenco degli appuntamenti. Verificare separatamente il chiamante, il soggetto rappresentato, la facoltà di aggregare e la divulgazione cumulativa di interrogazioni ripetute. L’autorizzazione del client verso Dante non vale come token per Google, Graph o Notion. Un comando ricevuto passa dagli stessi C15–16 delle superfici interne. Una richiesta che necessita di conferma deve disporre di una superficie affidabile per acquisirla oppure fermarsi.

**Registro locale.** Gli schemi per le sei operazioni sono quelli delle [porte tipizzate](../../../../apps/backend/src/dante/modules/intelligence/ports/connector.py) e dei relativi [contratti](../../../../apps/backend/src/dante/modules/intelligence/contracts/connector.py). Descrizioni, URL e strumenti aggiunti a una copia non modificano il catalogo. Il [perimetro isolato](../../../workstreams/44-implementation-plan/registro.md#profilo-generazione) ammette la proiezione autorizzata per singolo uso. Non configura alcun client o server MCP né consente a un interlocutore esterno di interrogare Dante.

**Raccordo con H19–H22.** Per il trasferimento autorizzato, le prove di esposizione e la revoca durante la riconciliazione consultare [C20-05](20-accesso.md#c20-05) e [C20-06](20-accesso.md#c20-06).
