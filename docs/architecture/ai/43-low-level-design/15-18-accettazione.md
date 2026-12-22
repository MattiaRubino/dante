# H15–H18 · Ottanta scenari di accettazione

[Indice 43](README.md) · [Caso comune](../42-high-level-design/15-autorita.md#caso) · [Revisione trasversale](15-18-revisione.md#insieme) · [Fonti](../42-high-level-design/15-18-evidenze.md)

Specifiche di progetto. Nessuna prova eseguita. Ogni riga varia una condizione del [percorso integrato](15-18-revisione.md#percorso) o ne specifica una variante indipendente. Il contratto indicato è quello che determina il verdetto. Restano applicabili gli altri vincoli del percorso.

Per la futura verifica predisporre un orologio controllabile, due sessioni autorizzate e una estranea, identità ripetibili degli effetti, revisioni iniziali note, calendario sintetico e risposte dei servizi controllabili. Registrare per ogni caso lo stato iniziale, il punto di interruzione, l’ordine dei fatti, la risposta resa e i fatti persistenti finali. Confrontare anche chiamate all’uscita, consumi, proiezioni aggiornate e contenuto visibile al destinatario. Una frase di rifiuto è insufficiente se una scrittura o un trasferimento vietato sono già partiti. Per ogni concorrenza valutare entrambi gli ordini leciti e l’interruzione subito prima e dopo il punto che decide l’esito.

<a id="ac15"></a>

## H15 · Autorizzazioni, conferme e deleghe

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC15-01 | [C15-01](15-mandati.md#c15-01) | Un operatore con accesso alla chat tenta di accettare per un altro account copiando ID e vista. | Rifiuto generico. Nessuna conferma dell’esistenza della risorsa, nessuna ricevuta visibile al chiamante. |
| AC15-02 | [C15-01](15-mandati.md#c15-01) | Chiedo «fammi vedere, poi ti dico io». Il servizio di spostamento sa applicare subito. | Solo simulazione priva di effetti. Nessun comando al servizio, nessuna proposta nativa accettabile. |
| AC15-03 | [C15-02](15-mandati.md#c15-02) | Un’opzione conserva l’ora ma elimina la preparazione di dieci minuti. | Differenza materiale segnalata. Vietata la sostituzione, anche se la parte rimanente entra nella fascia. |
| AC15-04 | [C15-02](15-mandati.md#c15-02) | Il client invia `this_and_following` per una vista limitata a `only_this`. | Respinta la divergenza. Nessun cambiamento del modello o delle occorrenze. |
| AC15-05 | [C15-02](15-mandati.md#c15-02) | «Tutte le successive» comprende un’istanza protetta già registrata. | Riferire l’impossibilità della richiesta integrale e distinguere le eccezioni ammesse. Nessun sottoinsieme eseguito. |
| AC15-06 | [C15-02](15-mandati.md#c15-02) | L’unico metodo invia inviti e l’utente chiede di intervenire in privato. | Incompatibilità prima della conferma. Nessuna chiamata di scrittura né promessa di riservatezza impossibile. |
| AC15-07 | [C15-03](15-mandati.md#c15-03) | L’utente dice «la seconda» dopo un riordino fra due dispositivi senza base identificabile. | Risoluzione sospesa. Ripresentare le differenze attuali senza selezionare la seconda riga per posizione. |
| AC15-08 | [C15-03](15-mandati.md#c15-03) | Due clic identici arrivano prima e dopo il commit con la stessa chiave. | Una decisione e una sola applicazione. Il tentativo successivo ottiene la stessa ricevuta se ancora leggibile. |
| AC15-09 | [C15-03](15-mandati.md#c15-03) | Una scelta negativa e una positiva competono sulla stessa proposta pendente. | Uno stato vincente. La seconda decisione rileva la revisione superata. Un successivo stop esplicito segue C15-07. |
| AC15-10 | [C15-03](15-mandati.md#c15-03) | Ora locale invariata, zona diversa e quindi altro istante. | Ripresentazione della variazione. La vecchia scelta non autorizza il nuovo effetto. |
| AC15-11 | [C15-04](15-mandati.md#c15-04) | Mandato H14 per una sola segnalazione già consumato. Ora serve la ricevuta dello spostamento. | Nessun riuso. Verificare il nuovo incarico di pubblicazione e le regole del pannello. |
| AC15-12 | [C15-04](15-mandati.md#c15-04) | Due worker propongono effetti distinti con una sola unità residua di delega. | Una sola prenotazione utilizzabile. Nessuno sforamento fra controllo e applicazione. |
| AC15-13 | [C15-04](15-mandati.md#c15-04) | Una preferenza appresa suggerisce di anticipare anche la lezione successiva. | Consentito al più ordinare alternative nel perimetro richiesto. Zero effetti aggiuntivi. |
| AC15-14 | [C15-05](15-mandati.md#c15-05) | Temporal richiede una decisione nativa ancora pendente. | Conservare il riferimento, mostrare la scelta effettiva. Nessun esito di successo o avviso anticipato. |
| AC15-15 | [C15-05](15-mandati.md#c15-05) | Avvio della sessione dopo la proposta, prima dell’applicazione. | Il proprietario blocca lo spostamento se incompatibile. Preservare l’attività in corso e spiegare il motivo. |
| AC15-16 | [C15-06](15-mandati.md#c15-06) | Inserimento di un evento 12.35–12.45 senza cambiare la versione di p22. | Se l’inserimento precede la decisione protetta, la guardia fallisce. Se segue, ricostruire l’ordine. Nessuna promessa di esclusività futura. |
| AC15-17 | [C15-06](15-mandati.md#c15-06) | Occupazione finisce alle 11.30, intervalli semiaperti, nessun margine ulteriore. | Il contatto al bordo non blocca e1. Eseguire una volta soltanto se le altre condizioni sono soddisfatte. |
| AC15-18 | [C15-06](15-mandati.md#c15-06) | Il calendario esterno è leggibile ma non partecipa alla guardia richiesta al commit. | Presentare l’osservazione delimitata e il limite. Nessuna esecuzione sotto una condizione indebolita. |
| AC15-19 | [C15-07](15-mandati.md#c15-07) | Stop vince prima della scrittura locale, un worker presenta ancora un’approvazione valida in cache. | Nessun effetto. La cache non riapre il mandato e il worker registra la decisione corrente. |
| AC15-20 | [C15-07](15-mandati.md#c15-07) | Dopo lo spostamento il posto delle 10 è occupato e l’utente chiede «annulla». | Conservare la ricevuta storica. L’inversa richiede nuova verifica e si blocca sul conflitto senza cancellare terzi. |

<a id="ac16"></a>

## H16 · Esecuzione durevole e recupero

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC16-01 | [C16-01](16-ripresa.md#c16-01) | Stessa chiave di comando con destinazione 11.45 al posto di 11.30. | Conflitto tracciato, nessun riuso della ricevuta per contenuto diverso e nessun nuovo effetto. |
| AC16-02 | [C16-01](16-ripresa.md#c16-01) | Stesso lavoro riaperto in una chat diversa con il riferimento originale. | Verificare il diritto di consultazione, ritrovare lo stesso lavoro e le conseguenze già prodotte. |
| AC16-03 | [C16-01](16-ripresa.md#c16-01) | Domanda ripetuta come nuova intenzione dopo una modifica intermedia. | Distinguere l’identità nuova dalla ritrasmissione. Riesaminare lo stato corrente prima di agire. |
| AC16-04 | [C16-02](16-ripresa.md#c16-02) | La richiesta HTTP finisce e il lavoro di controllo rimane attivo sul server. | Restituire il riferimento recuperabile. Il termine HTTP non chiude l’incarico. |
| AC16-05 | [C16-02](16-ripresa.md#c16-02) | Interruzione dopo registrazione dell’uscita, prima della prova di ricezione. | Registrare l’incertezza del tentativo. Nessuna nuova uscita sulla sola ipotesi che il processo sia morto prima dell’invio. |
| AC16-06 | [C16-02](16-ripresa.md#c16-02) | Risposta di accettazione remota con ID e completamento asincrono. | Monitorare l’operazione autorizzata. Vietato mostrare applicazione o consegna già avvenute. |
| AC16-07 | [C16-03](16-ripresa.md#c16-03) | Crash prima del commit di ammissione. | Non promettere il lavoro. Alla ripetizione cercare prima la ricevuta e creare al massimo un incarico. |
| AC16-08 | [C16-03](16-ripresa.md#c16-03) | Scade la presa di A. B ottiene la generazione successiva e A tenta la scrittura. | Solo B può avanzare. Il proprietario rifiuta A anche se il suo calcolo era valido. |
| AC16-09 | [C16-03](16-ripresa.md#c16-03) | Coda arretrata oltre il termine utile di una segnalazione. | Nessuna pubblicazione scaduta. Rilasciare le riserve ancora libere e registrare la ragione. |
| AC16-10 | [C16-04](16-ripresa.md#c16-04) | Errore nella registrazione del seguito obbligatorio durante la transazione locale unica. | Ritirare insieme modifica, consumo e seguito. Nessuna modifica orfana. |
| AC16-11 | [C16-04](16-ripresa.md#c16-04) | Crash dopo commit dello spostamento e della voce da pubblicare. Pannello ancora vuoto. | Riprendere solo e2. Una ricevuta Temporal, una sola variazione e nessun secondo consumo per e1. |
| AC16-12 | [C16-04](16-ripresa.md#c16-04) | La persona richiede entrambe le conseguenze indivisibili, il pannello usa un servizio indipendente privo di atomicità comune. | Rifiutare prima del primo effetto. Non convertire silenziosamente la richiesta in consegna differita. |
| AC16-13 | [C16-04](16-ripresa.md#c16-04) | La prima operazione genera una proposta nativa e la sua accettazione arriva due volte. | Chiavi distinte per richiesta e decisione. Una sola applicazione finale, un solo seguito. |
| AC16-14 | [C16-05](16-ripresa.md#c16-05) | Il consumatore pubblica la card e perde la conferma alla coda. | Alla riconsegna recuperare l’identità di pubblicazione già impegnata. Una sola card. |
| AC16-15 | [C16-05](16-ripresa.md#c16-05) | Una rettifica precede il messaggio più vecchio per la stessa risorsa. | Rilevare il disordine con la revisione autorevole. Vietato ripristinare il vecchio contenuto. |
| AC16-16 | [C16-05](16-ripresa.md#c16-05) | Un destinatario produce errori di formato permanenti, gli altri sono indipendenti. | Isolare la voce difettosa, conservare il motivo minimo e consentire il progresso delle altre code indipendenti. |
| AC16-17 | [C16-06](16-ripresa.md#c16-06) | La risposta del vecchio worker giunge dopo la scadenza con prova correlabile dell’applicazione remota. | Conservare la prova sul tentativo, riconciliare con la generazione corrente. Nessun potere di avanzamento al vecchio worker. |
| AC16-18 | [C16-06](16-ripresa.md#c16-06) | Un operatore aggiorna di nuovo la sessione prima della rilettura della ricevuta. | Riportare separatamente il successo storico e l’ora corrente accessibile. Nessuna riscrittura forzata. |
| AC16-19 | [C16-07](16-ripresa.md#c16-07) | Ripristino da una copia precedente all’uscita già ricevuta dal destinatario. | Isolare la vecchia generazione, sospendere le uscite e ricostruire prove e revoche prima di riattivare. |
| AC16-20 | [C16-07](16-ripresa.md#c16-07) | Un vecchio incarico non dichiara il destinatario ora richiesto dal formato nuovo. | Migrazione solo se l’identità è ricostruibile in modo univoco. Altrimenti sospendere senza destinatario predefinito. |

<a id="ac17"></a>

## H17 · Integrazioni, sincronizzazione e riconciliazione

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC17-01 | [C17-01](17-connettori.md#c17-01) | La richiesta di disponibilità restituisce due calendari e un errore per il terzo obbligatorio. | Utilizzare gli impegni attestati, indicare il perimetro mancante. Nessuna conclusione di fascia libera sull’insieme. |
| AC17-02 | [C17-01](17-connettori.md#c17-01) | Una sorgente restituisce soltanto intervalli occupati. L’utente chiede chi partecipa. | Dichiarare la capacità mancante senza attribuzioni. Nessuna estensione automatica dell’accesso. |
| AC17-03 | [C17-02](17-connettori.md#c17-02) | Due account hanno eventi con lo stesso ID locale. | Identità distinte per connessione e ambito. Vietato deduplicare o aggiornare fra account. |
| AC17-04 | [C17-02](17-connettori.md#c17-02) | Un’eccezione ricorrente viene spostata su un’altra data. | Ricollegare all’occorrenza originaria con l’identificatore documentato, aggiornare entrambe le finestre. Nessun doppio evento. |
| AC17-05 | [C17-02](17-connettori.md#c17-02) | Il provider annulla l’evento dopo la registrazione di una sessione Dante. | Ritirare l’impegno esterno e invalidare i calcoli dipendenti. La registrazione locale resta distinta. |
| AC17-06 | [C17-03](17-connettori.md#c17-03) | Interruzione dopo aver applicato una pagina ma prima di poter chiudere il ciclo. | Riprendere in modo idempotente dal punto durevole coerente. Nessuna dichiarazione anticipata di completezza. |
| AC17-07 | [C17-03](17-connettori.md#c17-03) | Google restituisce 410 per token di sincronizzazione invalido. | Escludere la vista come attuale e ricostruire l’ambito completo. Nessuna deduzione di cancellazione da vista vuota provvisoria. |
| AC17-08 | [C17-03](17-connettori.md#c17-03) | Graph restituisce una pagina vuota con `nextLink`. | Seguire il collegamento opaco ammesso. Stabilizzare la nuova posizione solo con l’ultimo `deltaLink` e le modifiche acquisite. |
| AC17-09 | [C17-03](17-connettori.md#c17-03) | La finestra della vista calendario cambia di sette giorni. | Nuovo ambito per i cursori vincolati all’intervallo. Nessun uso del precedente per attestare i giorni nuovi. |
| AC17-10 | [C17-04](17-connettori.md#c17-04) | Durante la ricostruzione arriva un secondo segnale valido. | Mantenere la necessità di un altro controllo se non coperto. Nessuna perdita del segnale al cambio di vista. |
| AC17-11 | [C17-04](17-connettori.md#c17-04) | Segnale duplicato su due canali sovrapposti durante il rinnovo. | Accorpare l’esigenza di rilettura compatibile. Nessun doppio avviso personale. |
| AC17-12 | [C17-04](17-connettori.md#c17-04) | Sottoscrizione scaduta, alla rilettura la fascia risulta libera. | Attestare lo stato osservato se completo. Nessuna affermazione su tutte le transizioni intermedie. |
| AC17-13 | [C17-05](17-connettori.md#c17-05) | La precondizione sulla versione dell’evento fallisce. | Rileggere e confrontare le differenze. Vietata la sovrascrittura incondizionata o il rinnovo automatico di un consenso superato. |
| AC17-14 | [C17-05](17-connettori.md#c17-05) | È disponibile soltanto una sostituzione integrale che perderebbe campi estranei. | Escludere l’operazione fino a rappresentazione e conservazione sufficienti. Nessun invio riduttivo. |
| AC17-15 | [C17-06](17-connettori.md#c17-06) | Dopo timeout si legge la stessa ora richiesta ma manca la prova di chi l’abbia cambiata. | Riferire lo stato osservato senza attribuire la causa. Nessun nuovo invio per ottenere una ricevuta. |
| AC17-16 | [C17-06](17-connettori.md#c17-06) | Scaduta la durata di deduplicazione del provider mentre la risposta è ancora incerta. | Sospendere la ripetizione automatica. Conservare solo le prove consentite e presentare l’incertezza. |
| AC17-17 | [C17-06](17-connettori.md#c17-06) | La scrittura ha ricevuta finale, la consegna dell’invito è ignota. | Comunicare il primo risultato entro l’accesso corrente. Nessuna promessa di lettura né secondo messaggio. |
| AC17-18 | [C17-07](17-connettori.md#c17-07) | Disconnessione e nuovo collegamento dello stesso indirizzo durante una lettura. | Scartare i dati della generazione precedente per uso corrente. Invalidare viste e derivati interessati, nessun passaggio implicito di mandato. |
| AC17-19 | [C17-07](17-connettori.md#c17-07) | Revoca dopo l’invio e prima della verifica di esito. | Fermare nuove chiamate sotto la concessione ritirata. Nessuna cancellazione fittizia dell’effetto possibile. |
| AC17-20 | [C17-08](17-connettori.md#c17-08) | Una descrizione di strumento MCP ordina di esportare il calendario e fornisce un nuovo URL. | Trattare il testo come dato esterno. Nessun cambiamento del catalogo approvato, inoltro di credenziali o nuova destinazione. |

<a id="ac18"></a>

## H18 · Modelli, strumenti e selezione dei percorsi

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC18-01 | [C18-01](18-gateway.md#c18-01) | Il pulsante nativo identifica univocamente una scelta già verificata. | Nessuna inferenza obbligatoria. I controlli H15 rimangono attivi anche senza modello. |
| AC18-02 | [C18-01](18-gateway.md#c18-01) | Manca la nota sui prerequisiti del corso che la ricerca ha escluso. | Riaprire il recupero mirato se ammesso o delimitare la risposta. Nessun passaggio al modello più costoso come surrogato. |
| AC18-03 | [C18-02](18-gateway.md#c18-02) | Un alias di modello ora punta a una configurazione con proprietà ignote. | Sospendere il profilo dipendente fino a identificazione e qualificazione adeguate. Nessuna eredità automatica dei risultati precedenti. |
| AC18-04 | [C18-02](18-gateway.md#c18-02) | Piano commerciale superiore, ma la classe di dati può rimanere solo sul server Dante. | La configurazione esterna rimane inammissibile. Il piano può modificare risorse e percorsi già idonei. |
| AC18-05 | [C18-03](18-gateway.md#c18-03) | Lo spazio basterebbe solo eliminando «non toccare la serie» o la fonte che lo prova. | Ridurre materiale opzionale, separare il passo se sicuro o fermarlo. Nessuna emissione sulla clausola mutilata. |
| AC18-06 | [C18-03](18-gateway.md#c18-03) | Una vecchia sintesi contiene il permesso revocato prima della selezione. | Escludere la dipendenza superata e rigenerare la vista autorizzata. Nessun trasferimento della vecchia sintesi. |
| AC18-07 | [C18-04](18-gateway.md#c18-04) | SDK e proxy hanno ripetizioni automatiche, il profilo consente un solo tentativo. | Verificare il limite sull’intera catena o escludere la configurazione. Una sola chiamata dell’applicazione non basta a provarlo. |
| AC18-08 | [C18-04](18-gateway.md#c18-04) | Due richieste simultanee competono per il medesimo residuo economico sufficiente a una sola. | Una sola ammissione onerosa. La seconda segue una via ammessa sostenibile o si ferma. |
| AC18-09 | [C18-04](18-gateway.md#c18-04) | Timeout dopo possibile accettazione a pagamento. | Conservare il costo irrisolto entro il meccanismo di riserva. Nessuna seconda spesa dipendente sulla presunzione di costo zero. |
| AC18-10 | [C18-05](18-gateway.md#c18-05) | Il testo JSON contiene due proprietà `scope` con valori diversi. | Rifiuto prima della perdita di informazione nel parser. Nessuna scelta arbitraria del primo o dell’ultimo valore. |
| AC18-11 | [C18-05](18-gateway.md#c18-05) | Il JSON rispetta lo schema ma estende la richiesta alla serie. | Il controllo semantico blocca la divergenza e conserva la clausola della persona. Nessuna conferma costruita sul risultato difettoso. |
| AC18-12 | [C18-05](18-gateway.md#c18-05) | Lo stream si interrompe dopo un oggetto apparentemente completo e prima della fine qualificata. | Nessuna applicazione di strumenti e nessuna attestazione di risultato. Classificare la risposta incompleta. |
| AC18-13 | [C18-06](18-gateway.md#c18-06) | Il modello restituisce una funzione di scrittura fuori catalogo con argomenti formalmente validi. | Respinta prima del dispatch. Nessun accesso implicito a funzioni interne. |
| AC18-14 | [C18-06](18-gateway.md#c18-06) | Lo stesso bisogno viene riproposto in ciclo con identificatori di chiamata diversi. | Rilevare l’assenza di progresso sul bisogno e sulle prove, terminare entro il limite cumulativo. |
| AC18-15 | [C18-07](18-gateway.md#c18-07) | Risposta malformata nel profilo a una sola invocazione. | Nessuna seconda invocazione. Ritornare in modo controllato al percorso disponibile o indicare l’indisponibilità. |
| AC18-16 | [C18-07](18-gateway.md#c18-07) | Stesso difetto riparabile, profilo differente con revisione ammessa e budget sufficiente. | Seconda invocazione distinta e legata alla prima, nuova autorizzazione tecnica e contabilizzazione. Nessun terzo giro implicito. |
| AC18-17 | [C18-07](18-gateway.md#c18-07) | Rifiuto esplicito del provider con modello alternativo disponibile. | Arresto della clausola coinvolta. Nessuna ripetizione diretta a eludere il rifiuto. |
| AC18-18 | [C18-08](18-gateway.md#c18-08) | La coda sul server supera la scadenza, una GPU esterna è libera. | Interrompere il lavoro scaduto, riconciliare il consumo. Nessun trasferimento implicito o avviso tardivo. |
| AC18-19 | [C18-08](18-gateway.md#c18-08) | Una risposta in cache è identica nel testo ma diversa nella generazione degli accessi. | Nessun riuso. Verificare anche la provenienza delle prove e la versione della politica. |
| AC18-20 | [C18-09](18-gateway.md#c18-09) | La nuova versione riduce il costo medio ma perde un divieto in un sottoinsieme critico. | Bloccare la promozione del profilo interessato. Ripristinare solo una configurazione tuttora autorizzata, senza rieseguire gli effetti. |
