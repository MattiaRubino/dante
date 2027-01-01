# H06 · Regia del turno, dipendenze e revisioni

**Consegna di un candidato.** C06 segmenta l’atto e governa le dipendenze operative. [C09-02](09-ammissione.md#c09-02) conserva gli ancoraggi. [K43–44](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k43) assegna il significato personale verificato. Una creazione Temporal e una preferenza nella stessa frase producono decisioni separate. L’esito dichiarato al chiamante segue la ricevuta pertinente.

[HLD H06](../42-high-level-design/06-orchestrazione.md) · [Profilo H07](07-contratti.md) · [Validazione](07-esecuzione.md) · [Accettazione](06-07-accettazione.md)

Specifica logica. I tipi qui descritti sono interni e proposti. La persistenza delle singole viste resta soggetta alla finalità e ai tempi di H08, H19 e H20. Un turno puramente conversazionale non richiede un nuovo registro permanente.

<a id="c06-01"></a>

## C06-01 · Ammettere il turno

Firma proposta `prepare_turn(envelope, access, clock, active_refs) → Replay | Conflict | Admitted | Denied`. Il canale presenta le proprie asserzioni. Il server ricava identità e autorizzazioni e ne verifica la validità. Un identificatore ricevuto non prova titolarità.

| Dato interno | Fonte e momento | Invariante |
|---|---|---|
| request_ref, input_revision, channel | Identità di richiesta stabile prima del primo invio, versione del contenuto e canale | Il ritentativo della stessa richiesta non ridefinisce il testo. Un’edit produce una nuova richiesta correlata alla precedente. |
| actor, owner, subject, audience, purpose | Accesso autenticato e risoluzione di dominio | Distinguere chi agisce, chi possiede il dato, di chi si parla e chi riceverà il risultato. Il profilo H05 richiede coincidenza per la persona interessata. |
| accepted_at, zone, locale | Orologio del server, preferenze applicabili e contesto temporale verificato | Fissare al primo ingresso «oggi», ancoraggio e lingua. Misurare separatamente il tempo corrente durante l’esecuzione. |
| segments | Frammenti ordinati con origine, autore, revisione, modalità ed eventuale posizione nella fonte | L’inventario include il residuo non riconosciuto. La segmentazione preserva ordine e connettivi. Trascrizioni parziali e contenuti recuperati restano distinguibili. |
| shown_ref, work_ref, expected_revision | Vista resa disponibile e lavoro identificato, se presenti | Verificare che siano raggiungibili nell’ambito autorizzato. In dubbio chiedere un riferimento visibile. |
| permitted_capabilities, exposure, budget, deadline | Politiche attuali e limiti del servizio | Ogni passo può restringerli. Un ripiego non può allargarli. Distinguere termine di risposta del turno e termine dell’incarico. |

**Ordine.** Autenticare, risolvere l’ambito ammesso, cercare la richiesta in quell’ambito, confrontare revisione e contenuto ammesso. In caso di conflitto fermare prima di P1/P2. Per richiesta conclusa autorizzare il recupero, poi rileggere lo stato accessibile. Per richiesta in corso collegarsi al suo esito o restituire «in elaborazione». Se manca la prova di esito di una precedente mutazione, entrare in riconciliazione. Solo una richiesta nuova percorre l’interpretazione iniziale. Il [raccordo con C05-03](raccordi.md#ingresso) distingue chiave di Home, ingresso autonomo, clausola ed effetto. La protezione fisica per le richieste tardive va qualificata sul canale prescelto.

<a id="c06-02"></a>

## C06-02 · Rappresentazione delle parti

Un piano aciclico nel singolo turno non esclude un ritorno attraverso altri incarichi. Impedire che una parte o un risultato generato dichiari la propria origine come gesto utente. Per i passaggi tra lavori applicare il [controllo degli antenati](cicli-automazioni.md#ammissione).

Si costruisce una vista per revisione. Le chiavi proposte dal modello hanno validità locale alla risposta. Dopo la validazione il server assegna un riferimento stabile per ogni clausola ammessa e conserva l’associazione con i frammenti di origine nella misura necessaria. Due richieste intenzionalmente ripetute richiedono identità distinte. Due ritentativi della stessa richiesta conservano l’identità originaria.

| Elemento | Contenuto minimo | Regola |
|---|---|---|
| Part | part_ref, source_refs, mode, goal, subject_ref, intended_result, scope, revision | Un risultato autonomo per parte. Un divieto non è una parte da eseguire. |
| Constraint | origine, operatore, valore o riferimento, portata, durata di validità | Separare limite esplicito, regola di servizio e ipotesi. Mai attenuare un divieto in un punteggio. |
| Link | kind, from_ref, to_ref, predicate se pertinente | Identificatori verificati e semantica del dominio. Vietati bersagli mancanti, cicli esecutivi e autoattivazioni. |
| Basis | Identità e versione delle fonti, copertura, scopo e limiti di riuso | Una revisione invalidata rende non utilizzabili i risultati che la richiedono. |
| Disposition | parte, esito di preparazione, motivo, riferimento alla prova o al dato mancante | Ogni parte richiesta deve comparire nel bilancio finale, anche se non può essere eseguita. |

| Relazione | Semantica | Quando si può proseguire |
|---|---|---|
| REQUIRES(A,B) | B usa un risultato di A. | A disponibile, attuale e sufficiente per B. |
| WHEN(A,p,B) | B è condizionata al predicato p sul risultato di A. | Vero abilita la valutazione di B. Falso chiude il ramo. Ignoto non equivale a falso. |
| LIMITS(C,S) | Il vincolo C restringe l’insieme di parti S. | Applicare a ogni destinazione e mantenere sulle derivazioni pertinenti, incluso un eventuale incarico. |
| EXCLUDES(A,B) | Alternative incompatibili. | Selezione risolta dal mandato o dalla persona. Mai scegliere per ordine di arrivo. |
| TOGETHER(S) | La persona richiede un risultato indivisibile. | Solo se il proprietario garantisce quella semantica. In assenza di garanzia offrire una diversa proposta, prima di procedere. |
| REVISES(new,old) | Relazione storica tra revisioni. | Controllare identità, versione e campi modificabili. Non introduce una dipendenza di esecuzione all’indietro. |

Per programmare le letture si raggruppano le unità indivisibili, si controllano contraddizioni interne e si ordinano REQUIRES e WHEN. Ogni prerequisito deve essere verificato anche dentro un gruppo. Un gruppo non può nascondere una dipendenza circolare. Le relazioni di esclusione e portata si applicano come vincoli. Per H05 il grafo è costruito direttamente dai tipi riconosciuti, senza un motore generico o un database a grafo.

Nella [regia locale](../../../workstreams/44-implementation-plan/registro.md#regia-dipendenze) mantenere distinti l’ordine interno a un gruppo e quello tra gruppi. Un ciclo può manifestarsi in uno solo dei due. I membri di gruppi sovrapposti appartengono alla stessa unità indivisibile, da valutare per intero. I vincoli di esclusione e lo stato di blocco si propagano ai dipendenti. Una condizione richiede un predicato esplicito. Un legame storico non è un prerequisito.

Un limite non impone un ordine di esecuzione. Se è irrisolto, appartiene a un ciclo esecutivo o dipende da una parte indisponibile, blocca tutte le destinazioni nella sua portata. Dopo aver contratto i gruppi, propagare il blocco lungo LIMITS, WHEN e REQUIRES fino a esaurimento. Conservare i rami estranei. Una fonte duplicata o una revisione che non è un intero positivo non può stabilire una nuova base. Una ricevuta fuori revisione può spiegare un chiarimento rimasto aperto, senza autorizzare il lavoro.

**Conferma di una modifica.** Per le proposte semplici, i gruppi e i piani della settimana, il server lega la proiezione ordinata alla conversazione, al turno, alla richiesta e al ramo. Nel confronto rientrano l’istante di origine, la lingua, i fusi, la domanda e la risposta presentata. I successivi riscontri di visualizzazione restano separati. La verifica locale di coerenza si aggiunge ai controlli del titolare e non assegna permessi. Prima di consumare la proposta, sostituire la durata o annullare una modifica, verificare il legame e la base corrente. Le proposte precedenti senza legame richiedono una nuova anteprima. Le ricevute storiche restano leggibili. In caso di perdita della risposta, ripetizione del comando e consultazione dell’esito controllano la stessa [corrispondenza delle parti](07-esecuzione.md#c07-06).

**Parti autonome.** Una serie e una dichiarazione personale nello stesso messaggio hanno esiti separati. La seconda usa l’identità della serie appena creata solo quando la persona indica quella serie. La conferma lega la dichiarazione all’anteprima. Usare l’identità dell’operazione nel dominio del rispettivo titolare e un riferimento distinto per ogni tentativo. Conservare turno di origine, esito e revisione della sola adozione riuscita. Il rifiuto della preferenza non annulla la serie. Senza dichiarazione ammessa non esiste un tentativo personale. Il bilancio interno può essere più dettagliato della risposta pubblica V1, che non ha uno stato per il rifiuto della preferenza. Non trasformare il rifiuto in una nuova proposta.

Nella disponibilità conservare separatamente il legame della lettura e della condizione con conversazione, turno e richiesta e quello con la concessione del servizio. Il termine iniziale è un termine dell’offerta. La revisione del monitoraggio può cambiarlo senza alterare la domanda originale. Una nuova conferma richiede una concessione ancora valida. Il controllo di un incarico già accettato usa la sua autorità indipendente.

**Esempio.** Q chiede la disponibilità. W chiede il controllo futuro e autorizza al massimo una pubblicazione alle condizioni concordate. WHEN(Q, verified_no_window_now, W) dipende da Q. LIMITS(divieto_spostare, {Q,W}) rimane valido anche alla scadenza. La pubblicazione futura è una fase di W gestita da H05. Non inviare al pannello un comando parallelo alla prima lettura.

<a id="c06-03"></a>

## C06-03 · Copertura e scelta del percorso

1. **Delimitare.** Separare testo diretto, materiale riportato ed elementi della superficie. Annotare connettivi, eccezioni, polarità, termini, cambi di soggetto, ordinali e indicatori di sospensione. Un riconoscitore è una fonte di segnali. Non può certificare l’assenza di significati non riconosciuti.
2. **Tentare P1** se il comando ha una forma supportata e l’intero perimetro associato è risolto. Si può accettare una parte indipendente solo dopo la verifica della portata residua. Un pulsante con testo aggiunto che cambia le condizioni richiede una nuova risoluzione.
3. **Usare P2** dove rimangono legami da capire. Conservare il contesto comune minimo e tutti i divieti pertinenti. Richiedere al profilo solo le famiglie che sa rappresentare. Se manca autorizzazione a trasferire un dato decisivo, limitarsi al percorso locale ammesso o chiedere quel dato in una forma utilizzabile.
4. **Riconciliare.** Confrontare proposta, tracce indipendenti e inventario originale. Assegnare ogni frammento a richiesta, qualificatore, materiale informativo, citazione, testo di raccordo o irrisolto. Un blocco di testo non è coperto solo perché compare per intero in una citazione restituita dal modello. Controllare ogni qualificatore rilevante e il suo destinatario.
5. **Provare l’autonomia.** Per ciascuna interpretazione plausibile del residuo confrontare operazione, soggetto, dati letti, autorità, risultato, destinatario, termine e vincoli. Se una parte differisce o le alternative non sono circoscrivibili, sospendere le parti che il residuo può modificare. Se la portata è ignota su tutto il turno, sospendere l’intero turno operativo.
6. **Preparare.** Ogni parte riceve READY, NEEDS_INPUT, BLOCKED, UNSUPPORTED, SUPERSEDED o INFORMATION_ONLY. READY indica completezza semantica. Il passaggio al dominio richiede ancora accesso corrente e prerequisiti verificati. Una parte condizionale pronta rimane in attesa del predicato. Per la parte ammessa si produce il tipo richiesto dal proprietario.
7. **Rendere conto.** Collegare a ciascuna parte un risultato o la ragione della mancata esecuzione. L’ordine dell’array del modello e l’ordine di completamento dei servizi non stabiliscono né priorità né ordine di esposizione.

**[Coordinate e vincoli nelle richieste miste](../../../workstreams/44-implementation-plan/registro.md#durate-e-parti).** Per una proposta P1, giorno e orario possono precedere il verbo se restano univoci e appartengono allo stesso comando. Un secondo orario irrisolto non entra nel nome. Uno spostamento singolo può lasciare fermo un altro impegno esplicitamente nominato solo entro la garanzia che il titolare muova un unico bersaglio e rispetti le occupazioni. In caso di possibile coincidenza o di condizione irrisolta sospendere la proposta.

**[Più operazioni e dichiarazioni indipendenti](../../../workstreams/44-implementation-plan/registro.md#gruppi-misti).** Quando almeno tre direttive dirette combinano una o più operazioni di calendario con una o più preferenze esplicite, G06 conserva le posizioni nel messaggio e lega ogni parte ai segmenti della stessa revisione. Nel grafo i legami di esecuzione congiunta restano interni a ciascuno dei due gruppi. La validità di una preferenza non autorizza il calendario e la decisione sull’anteprima non riapre il salvataggio personale. Un semplice a capo o la congiunzione interna a un nome non identifica una seconda direttiva.

**[Spostamento e preferenza riferiti alla stessa attività](../../../workstreams/44-implementation-plan/registro.md#revisione-regia).** Se una direttiva esplicita di memoria segue un unico spostamento e designa quella stessa attività, G06 collega le due parti con `REQUIRES` per risolvere il soggetto. Le parti conservano esiti distinti. Verificare l’intero turno originale, le posizioni e l’ordine. Anche una condizione aggiunta fuori dai due intervalli invalida il legame precedente. Il giorno e il fuso individuano la vista personale da controllare. Con giorno mancante chiedere i dettagli dello spostamento. Con attività assente o non univoca chiedere di identificarla. Un riferimento senza prova non diventa un titolo di calendario. Restano ammessi i titoli letterali indicati esplicitamente.

L’orario occupato o il rifiuto dello spostamento non annullano una preferenza autonoma con destinatario verificato. L’anteprima non applica lo spostamento. La conferma conserva la durata originaria. Le serie e i gruppi con più possibili antecedenti non ereditano il legame.

Il percorso locale accetta un singolo comando nativo oppure un insieme di creazioni, spostamenti, collocazioni e cambi di durata rappresentabili senza perdita dal calendario. Non trasformare in un orario esatto una richiesta di disponibilità a partire da un’ora. Non eliminare condizioni, vincoli o riferimenti irrisolti per far entrare un comando nel gruppo. Applicare i limiti dei due titolari all’insieme completo. Un veto locale può lasciare disponibile la sola anteprima se separa direttive autonome. Le serie mantengono il proprio percorso. La composizione mista non passa al modello.

Un connettivo esplicito o la punteggiatura tra parti complete può accompagnare un cambio di riga. L’a capo da solo non autorizza un’operazione di calendario. In presenza di un divieto di memorizzazione, riconoscere ciascun lato prima di proporre la sola operazione indipendente. Una frase interrotta non acquista autorità ricomponendola attraverso il divieto.

**Domande di disponibilità incomplete.** Per escludere l’inoltro al dialogo ordinario basta un indizio di richiesta insieme a un indizio di disponibilità o fascia anche parziale. Per questa sola esclusione si possono considerare segmenti diretti distinti nello stesso turno. Non unire le frasi per eseguire una lettura. Riutilizzare le forme di durata di C05-01 anche quando manca l’intera fascia. Separare le discussioni, le citazioni, gli esempi e le scelte da una lista. In un confronto esplicito, una finestra dichiarata dall’utente come limite delle opzioni non equivale a una domanda sulla propria disponibilità. Verificare anche gli altri segmenti diretti. Un’altra richiesta, una seconda fascia non attribuita o un indizio di disponibilità conservano le protezioni. Un orario ambiguo può impedire il passaggio al dialogo, senza consentire una lettura. Una domanda altrimenti risolta sulla durata di uno spazio può ricevere il chiarimento locale senza invocare un interprete esterno.

**Istruzioni di agenda incomplete.** Il limite che impedisce la trasmissione al dialogo generico non annulla il chiarimento già disponibile presso il titolare del comando diretto. Se l’istruzione corrente è una sola, autonoma, priva di citazioni e riconosciuta come incompleta, indicare i parametri necessari senza estrazione esterna, anteprima o modifica. Una risposta a un chiarimento attivo o un vincolo ulteriore conserva la propria regia. [Prova di regressione](../../../workstreams/44-implementation-plan/registro.md#chiarimento-locale).

**Portata fra le frasi.** La stessa distinzione vale per lo spostamento e la preferenza. Una richiesta di spostamento e un riferimento temporale, oppure un’espressione di preferenza e una durata o fascia in frasi dirette distinte, possono impedire l’invio al dialogo. Da soli non autorizzano né l’operazione né il trasferimento all’interprete. Un verbo generico e una quantità di tempo possono invece riguardare un argomento qualsiasi. Separare le domande sul significato di una citazione dalla richiesta di agire. In modifica o risposta con citazione controllare comunque la domanda corrente prima del dialogo. Il testo precedente e l’estratto non colmano le lacune della domanda.

Prima di risolvere un titolo libero, controllare che non abbia assorbito un vincolo, una rettifica o una seconda istruzione. Applicare la verifica anche al comando ricostruito dal profilo mascherato. Conservare le coordinate originali anche se si tollerano spazi ripetuti nel riconoscimento del vincolo. Se rimane una condizione di portata incerta, sospendere le parti interessate prima di accedere ai dati o proporre una modifica.

In caso di errore strutturale dell’intera risposta P2 non recuperare pezzi arbitrari di JSON. Un’eventuale parte P1 rimane utilizzabile se la sua autonomia era verificabile indipendentemente da quella risposta. Per un risultato P2 strutturalmente valido ma incompleto, la regola del punto 5 governa le parti superstiti. Nessuna dichiarazione di completezza linguistica universale è possibile. Le omissioni non intercettate rimangono oggetto di qualificazione.

<a id="c06-04"></a>

## C06-04 · P3 e correzioni concorrenti

Firma proposta `revise(previous, delta, expected_revision, current_basis) → Updated | NeedsInput | Conflict | Reconcile | Terminal`. Ogni variazione esplicita quali premesse sono cambiate. Si invalida la chiusura delle dipendenze interessate prima di accettare nuovi risultati. Il lavoro precedente resta storicamente distinguibile.

| Cambiamento | Conservare | Invalidare e fare |
|---|---|---|
| «La seconda, ma venerdì» | Identità della seconda opzione sulla vista originale. | Disponibilità, compatibilità, ordinamento dipendente e precedente approvazione. Produrre proposta rivista. |
| «30, solo questa volta» | Attività e preferenza generale. | Durata dell’istanza, calcoli e conferme che la usavano. Chiedere l’unità se ambigua. |
| «Anzi, fino alle 13» riferito a un incarico ACTIVE | Identità dell’incarico e tetto di una card. | Rileggere stato, verificare termine, cadenza e mandato, poi replace_watch con revisione attesa. Se fallisce, indicare il termine realmente attivo. |
| «Guarda anche l’agenda di Luca» | Risultato personale se tuttora indipendente e consentito. | Nuovo ambito e soggetto. Non estendere il mandato H05. |
| «Stop» su un avviso precisamente selezionato | Identità, revisione e storico dell’effetto. | stop_watch. Se PUBLISHED ha preceduto lo stop, riferire l’avvenuta pubblicazione. |
| «Stop» durante la generazione della risposta | Stato effettivo delle operazioni già affidate. | Interrompere l’output del turno. Distinguere il controllo esplicito dell’incarico. Se il testo è ambiguo chiarirne il bersaglio. |
| Risultato arrivato dopo una correzione | Identità tecnica del tentativo per riconciliazione autorizzata. | Nessun uso come prova corrente. Se poteva aver prodotto un effetto, recuperarne lo stato. |
| Correzione del termine a incarico scaduto | Ricevuta terminale. | Nessuna riapertura. Una nuova richiesta richiede nuova ammissione. |

**Durata di una sola creazione in Home.** La [rettifica dell’anteprima](../../../frontend/home/chat.md#cambiare-la-durata-prima-della-conferma) è una continuazione. Solo una proposta pendente di creazione singola sul turno immediatamente precedente risolve l’unità in minuti. Il server vincola soggetto, sessione, conversazione, testa, revisione e fuso. Ricalcola la fine rispetto all’inizio civile mostrato e rivalida disponibilità, calendario e collocazione, senza reinterpretare il giorno relativo. Nuova anteprima e nuova conferma sono operazioni diverse. La richiesta non conferisce diritti su preferenze, spostamenti, operazioni di gruppo, simulazioni o serie. Per un corso già esistente il confronto resta informativo.

**Mese di un totale.** «Correggi il totale a ottobre» rivede la domanda, senza autorizzare la rettifica delle sessioni originarie. In Home occorre la lettura mensile corrente subito precedente, sul ramo attivo e nello stesso fuso. L’anno si eredita solo da quella lettura o viene sostituito esplicitamente. Una lettura storica non disponibile non è una base. Rivalutare l’aggregato tramite [K46](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k46) e invalidare le sole proposte che lo usavano per ammissibilità o ordinamento. Non reinterpretare il testo generato e non dedurre dipendenze dalla sola vicinanza fra messaggi.

**Simulazione interna del residuo.** Per un obiettivo esplicito in minuti, una dipendenza diretta REQUIRES dal totale personale consente di sottrarre il tempo attivo verificato. L’invalidazione per esclusione, condizione o appartenenza a un gruppo non prova tale dipendenza. Il proprietario deve risolvere anche le altre premesse prima del calcolo. Tenere separati il totale del mese civile e la stima su una popolazione di attività.

Verificare soggetto, sessione, ramo, lavoro, revisione, parti, fuso, mese e obiettivo al primo accesso e alla consegna. Per un periodo futuro, una lettura incompleta, una sessione aperta, un residuo frazionario o non positivo non produrre un piano in minuti interi. Risolvere fuori dalla transazione. Se il totale cambia, scartare il risultato e riesaminare entro il tempo residuo. Se cambia la decisione, fermarsi. Nessuna scrittura in agenda o nella conoscenza personale. La simulazione interna non introduce un nuovo comando in Home.

**Proposta su richiesta in Home.** La richiesta esplicita di cercare spazio per un obiettivo mensile di tempo personale registrato crea una dipendenza dal totale. Ricalcolare il residuo in minuti interi sulle sessioni verificate. Se manca la finestra chiedere giorni e orari. Per un mese passato proporre il recupero nel mese corrente solo dopo assenso. Sottrarre anche il tempo personale già registrato nel mese di recupero, una sola volta. Cercare anzitutto uno spazio continuo nelle finestre indicate. Se non basta, mostrare gli spazi liberi e chiedere prima di suddividere. Una correzione del mese rimuove i precedenti assensi. Riesaminare disponibilità e totale alla consegna. L’elenco informativo non richiede un risolutore di piani e non crea un Goal, una sessione o un impegno.

Per autorizzare il calcolo servono richiesta di ricerca, obiettivo con unità e mese risolto nello stesso testo diretto. Un indizio di ricerca mensile con condizioni ulteriori impedisce l’inoltro al dialogo generico senza autorizzare una lettura. Applicare la stessa regola alla risposta parziale sulle fasce solo sulla testa mensile pertinente. Al cambio di sessione o fuso la proposta non si trasferisce. La conferma della suddivisione vale soltanto per gli intervalli e il residuo ancora verificabili.

**Controllo di progresso.** Prima di ripetere una fase identificare parte, revisione, variabile irrisolta, nuova fonte o informazione disponibile, residuo di tempo e costo ammesso. A parità di tali elementi e risultato, fermare la ripetizione. Una successione di fonti mutevoli termina comunque al limite di servizio. Una lettura resa obsoleta può richiedere una nuova fotografia. Un output senza vincoli essenziali richiede ripristinare il contesto o chiedere chiarimenti. Un effetto incerto richiede riconciliazione. Un rifiuto di autorità chiude il percorso.

**Concorrenza.** La revisione è verificata dal proprietario al momento della mutazione. Una vecchia risposta non può sovrascrivere una nuova scelta. Due dispositivi che correggono la stessa base ricevono un esito applicato e un conflitto da rileggere se le operazioni sono diverse. Una ripetizione della stessa operazione recupera la ricevuta. Rimangono vincolanti le [transazioni di H05](05-esecuzione.md#concorrenza).

Per il [ricalcolo mirato](../../../workstreams/44-implementation-plan/registro.md#regia-dipendenze) propagare il cambiamento da fonte a dipendenti, in entrambi i versi per gruppi indivisibili ed esclusioni. Tenere separata la storia delle rettifiche. Nella verifica delle opzioni esposte confrontare l’istante di scadenza anche per l’identità della vista e della ricevuta. Alla scadenza il riferimento cessa di valere. Le due occorrenze della stessa ora locale non sono intercambiabili.

<a id="c06-05"></a>

## C06-05 · Passaggio al dominio e al turno successivo

Un risultato di regia contiene la revisione analizzata, le parti con destinazione, le richieste risolte disponibili, le dipendenze ancora aperte, il chiarimento minimo e gli eventuali riferimenti a ricevute. Se la sola lettura è risolta, consegnare a C05-01 la richiesta senza conditional_request e trattenere separatamente il ramo richiesto ma irrisolto. La composizione deve riportare UNRESOLVED per quel ramo se resta irrisolto dopo la lettura. Se la condizione è certa e falsa si applica CONDITION_FALSE secondo [C07-07](07-esecuzione.md#c07-07). NOT_REQUESTED sarebbe corretto soltanto se la persona non avesse richiesto l’avviso.

Alla risposta al chiarimento, agganciare il valore alla domanda ancora aperta e al suo lavoro. Rivalutare «ora», scadenza e disponibilità prima dell’ammissione. Il giorno risolto in origine non scorre con il cambio di data. Se il nuovo turno ha cambiato l’obiettivo, esplicitare la nuova base. Una risposta «sì» non risolve la scelta fra due alternative e non aggiorna un mandato scaduto.

**Completamento della durata in Home.** Verificare la conversazione del titolare, il genitore completato ancora in testa, la ricevuta nativa con limite e il riferimento alla stessa clausola. Ricostruire dalla fonte diretta che manca la durata. Escludere revisioni di altre risposte, citazioni e controlli di presentazione. Ricontrollare sotto blocco. Solo alla domanda esplicita sul numero di minuti, una quantità numerica senza unità indica minuti. Accettare anche una durata esatta con unità, comprese ore e frazioni. Non troncare risposte con alternative o condizioni aggiuntive.

Conservare il giorno calcolato all’invio originario e le restrizioni sulla lettura. Se è cambiato il fuso, la fascia è già iniziata o la durata non entra, non cercare un altro spazio di propria iniziativa. Rivalutare al nuovo turno accesso, occupazione, cadenza e termine. Un termine di controllo ormai scaduto non annulla una lettura indipendente. La risposta sulla durata non conferma incarichi. Rileggere la ricevuta alla ripetizione del comando. Nessuna ricerca fuori dalla catena di chiarimenti o scrittura nella conoscenza personale.

**Risposta sull’ora civile.** Riprendere soltanto la catena contigua di chiarimenti sul ramo attivo. Ogni risposta completa un campo della stessa richiesta. Il profilo corrente consente la durata, un estremo della fascia e il termine dell’avviso. Verificare a ritroso la fonte e in avanti ogni passaggio con le ricevute. Controllare identità della clausola, stato, fuso, revisione e ordine temporale. Non usare il testo dell’assistente per decidere che cosa era stato chiesto. Se il primo turno proviene dall’interprete mascherato, ricostruire la proiezione locale solo in presenza della ricevuta del proprietario. La continuazione resta locale.

Per il termine richiedere la prova della lettura negativa e della condizione rimasta irrisolta, senza offerta né incarico attivo. Una lettura positiva che rende falsa la condizione non ha aperto quella domanda. Ricalcolare la disponibilità e rivalutare il termine prima di preparare un’eventuale offerta. La scelta di un orario non equivale alla conferma in Notifiche.

Alla chiusura del turno il sistema conserva solo quanto consentito per il lavoro ancora aperto. Una vista presentata, la traccia tecnica di un tentativo e il mandato di un incarico hanno finalità differenti. La cancellazione della chat si gestisce secondo la dipendenza effettiva di H05. Nessun recupero implicito del testo cancellato attraverso log o cache.
