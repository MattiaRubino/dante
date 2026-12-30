# H08 · Contratti del contesto e criteri di sufficienza

[HLD](../42-high-level-design/08-contesto.md) · [Decisioni e codice](../42-high-level-design/08-evidenze.md#codice) · [Algoritmo](08-composizione.md) · [Continuità](08-continuita.md) · [Casi](08-accettazione.md)

**Stato.** Specifica logica. I sette tipi centrali e BasisManifest sono già definiti in [main, context.py](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/context.py). I nomi C08 identificano comportamenti di composizione proposti. Le viste e associazioni indicate come logiche non introducono nuovi contratti radice, tabelle o endpoint. I nomi semplificati negli esempi sono alias locali e non identificatori accettabili dalle classi Python.

<a id="c08-01"></a>

## C08-01 · Dal lavoro al fabbisogno

Firma applicativa proposta `plan_context(work, revision, parts, entry_scope, consumer, limits) → bypass oppure ContextPlan con InformationNeed e strategie`. La strada diretta rimane disponibile per un comando applicativo già risolto che non richiede contesto composto, con i controlli del dominio. Un bisogno linguistico antecedente alla formazione di un incarico resta legato al lavoro di interpretazione ammesso. La creazione di un mandato durevole non è una precondizione per capire la richiesta.

| Tipo esistente | Responsabile logico | Associazione da verificare a runtime |
|---|---|---|
| ContextPlan | Regia con Intelligence | Lavoro e revisione correnti, scopo, principale, attore ed eventuale rappresentato, compartimento, ambito di realtà, riferimenti, esclusioni e limiti. Insiemi protetti e irrisolti inclusi nei bisogni dichiarati. |
| InformationNeed | Regia, politica o capacità che formula la necessità | Un quesito verificabile con origine, bersaglio, soggetto, tempo, fedeltà, copertura, attualità e coerenza. Ogni bisogno del piano risolve una sola revisione attiva. |
| ContextStrategy | Intelligence con il proprietario della fonte | Strategia abilitata per il bisogno, garanzia richiesta, fonti ammesse, trasformazioni, esclusioni e limite di affinamento. |
| ContextFragment | Adattatore della fonte dopo verifica | Almeno un bisogno del piano, fonte e versione dove richiesta, provenienza, autorità, rappresentazione, validità, trasformazioni e sensibilità. |
| ContextReadiness | Verificatore applicativo | Una valutazione per proiezione e fase. Nessun bisogno pertinente dimenticato. La stessa revisione può perdere sufficienza. |
| ConsumerContext | Compositore | Vista di un solo destinatario, scopo, revisione e compartimento. Riferimenti a frammenti, istruzioni, capacità, continuità e limiti. |
| ContextManifest | Confine di esposizione | Evidenza della proiezione che può avere raggiunto quel destinatario. Collegamento a ConsumerContext, piano, fonti, trasformazioni e stato dell’esposizione. |
| BasisManifest | Verificatore del risultato e proprietario | Dipendenze materiali della conclusione, coerenza e attualità richieste, con istante di validità. Può includere una verifica locale mai inviata al modello. |

I costruttori verificano vincoli locali. L’applicazione deve verificare congiuntamente le chiavi e le revisioni fra oggetti. In particolare ContextPlan contiene gli ID dei bisogni, ConsumerContext gli ID dei frammenti e ContextReadiness l’identità del piano. Nessuno di questi soli elenchi attesta che i valori siano completi per un destinatario.

### Associazioni minime per un’operazione

| Associazione logica | Chiave e cardinalità | Vincolo |
|---|---|---|
| Piano → parti | lavoro, revisione del lavoro, piano, revisione del piano → una o più parti C06 | Conservare il legame con la clausola stabile anche se l’interprete riordina l’output. |
| Piano → revisioni dei bisogni | piano e revisione → coppie uniche bisogno e revisione | Ogni ID dichiarato compare una volta. Se cambia il significato o la revisione richiesta di un bisogno, formare una nuova revisione del piano associato. |
| Parte → bisogni | parte e fase → insieme necessario, insieme utile e obblighi condivisi | Vietato eliminare un vincolo condiviso separando una parte. Gli obblighi trasversali rimangono riconducibili all’origine. |
| Valutazione → proiezione | readiness_id → piano, revisione, parte o gruppo, fase, destinatario, profilo, base di accesso e istante | Poiché il tipo di main non espone consumer_id, mantenere il legame applicativo esplicito. Non cercare «l’ultimo READY» per solo plan_id. |
| Vista → rappresentazioni | context_id → sequenza ordinata di riferimenti, ruoli, versioni, gruppi e trasformazioni | Ogni identificatore risolve una rappresentazione autorizzata. Vietato sostituire contenuti dopo la verifica finale. |
| Tentativo → riscontro | tentativo e destinatario → vista, politica, ammissione risorse, esposizione, esito | Un nuovo destinatario ha una nuova valutazione. Nessuna autorizzazione ereditata da un tentativo fallito. |
| Risultato → base | parte e revisione del risultato → basis_id, prove e condizioni ancora valide | Un cambiamento materiale invalida la conclusione interessata, anche se il testo generato non cita la fonte. |

Le associazioni possono vivere in memoria per una sola esecuzione. Per una ripresa durevole il proprietario conserva le dipendenze minime e ricostruisce una vista nuova. Se un legame necessario non è ricostruibile, fermare la parte e dichiararne il limite. Identificatori e revisioni seguono i requisiti dei tipi esistenti, inclusi UUIDv7 dove previsti, revisioni positive e istanti con fuso.

<a id="c08-02"></a>

## C08-02 · Dichiarare la prova necessaria

**Riferimento temporale fra opzioni.** Per «prima» o «dopo» con un titolo, rileggere il giorno accessibile della lista e verificare identità e stato delle opzioni. Considerare anche l’articolo come possibile parte del titolo. Occorrono un solo riferimento e una sola opzione distinta che termini entro l’inizio o inizi dalla fine del riferimento. Con dati ambigui o mancanti non scegliere. Nessun titolo di esempio è una costante del dominio. [AC08-10](../../../workstreams/44-implementation-plan/registro.md#audit-ingressi).

Un bisogno è ben definito quando si può stabilire a priori che cosa lo soddisfa, che cosa lo contraddice e quando diventa inutilizzabile. «Recupera contesto utile» non basta. Esempio ridotto per la lista di H08. Le righe illustrano i criteri del bisogno implementabili con i tipi indicati.

| Alias | Domanda e origine | Fonte e garanzia minima | Scadenza o conflitto |
|---|---|---|---|
| N1 | Quale opzione era seconda nella lista indicata? Richiesta diretta. | Vista identificata, revisione e posizione esposta, corrispondenza esatta all’oggetto. | Due liste plausibili, pagina mancante o posizione mai presentata. |
| N2 | Quali vincoli restano attivi? Contratto e politica. | Stato del lavoro, rettifiche e limiti completi nel perimetro del piano. | Correzione successiva, scopo cambiato o copertura insufficiente delle eccezioni. |
| N3 | Quale data e quale zona? Capacità temporale. | Quadro di interpretazione e riferimento alla settimana, risoluzione univoca. | Due date plausibili, ora locale ambigua o inesistente. |
| N4 | Il laboratorio è disponibile e può durare 30 minuti? Capacità di pianificazione. | Offerta corrente o fonte autorevole con regola e relative eccezioni. | Edizione superata o durata non determinabile. |
| N5 | L’intervallo è libero? Verificatore. | Fonte temporale corrente, insieme pertinente e versione della regola di occupazione. | Modifica concorrente, inserimento prima assente, copertura incompleta. |
| N6 | Quali erano le ragioni del confronto? Richiesta eventuale. | Scambi autorizzati e riferimenti originali. Sintesi ammessa per orientamento. | Se la domanda richiede citazione letterale, elevare il requisito di fedeltà. |

La prima interpretazione può dipendere da N1–N3. La fattibilità dipende anche da N4–N5. N6 è fuori dal caso base. La regola «non spostare» rimane obbligatoria se il pianificatore riceve solo intervalli. Se una preferenza incide sull’ordinamento, collegarla al bisogno di ordinamento e conservare l’alternativa neutra quando richiesta. Il modello può proporre MODEL_DISCOVERED. È l’applicazione a riconoscere scopo, fonte ammissibile e necessità prima di qualsiasi acquisizione.

### Ambito di realtà e quadro di interpretazione

| Domanda | RealityScope | Comportamento |
|---|---|---|
| «Com’è adesso il mio calendario?» | CANONICAL_CURRENT | Lettura dello stato attuale del dominio. Nessun as_of o scenario_ref su questo oggetto. |
| «Che cosa risultava alle 10 di ieri?» | MATERIAL_HISTORICAL con as_of | Usare una fonte capace di ricostruire quel momento. Una riga odierna con data evento di ieri non basta. |
| «E se spostassi il corso?» | SCENARIO con scenario_ref | Isolare ipotesi e versioni della simulazione. Nessun aggiornamento dello stato reale. |
| «Che cosa dichiara il sito del corso?» | OPEN_WORLD_ASSERTION | Dichiarazione attribuita alla fonte con limiti di data ed edizione. Non attesta l’iscrizione. |
| «Confronta l’offerta di oggi col mio piano di ieri» | MIXED nel piano quando giustificato | Mantenere separati bisogni e frammenti delle singole basi. Dichiarare quale conclusione appartiene a quale tempo. |

Distinguere tempo dell’evento, periodo di validità, istante in cui il sistema lo ha saputo, istante di acquisizione e momento della decisione. «Quanto ho fatto in ottobre?» può essere un aggregato delle registrazioni attuali riferite a ottobre. «Quanto risultava a fine ottobre?» richiede anche lo stato noto a quella data. Se la fonte non supporta la seconda ricostruzione, offrire la prima solo dichiarando la differenza.

RuntimeInterpretationFrame specifica istante di riferimento, zona, lingua e, quando decisivi, calendario, confine del giorno, risoluzione DST, unità e luogo. Un’ora ripetuta richiede offset o scelta determinabile. Un intervallo con fusi differenti conserva i riferimenti di entrambi gli estremi presso Temporal. Non appiattirli sul solo fuso della vista. Un retry usa l’ancoraggio originario. Una nuova espressione relativa in una correzione ha un proprio ancoraggio, con eventuale riferimento esplicito alla settimana già discussa.

<a id="c08-03"></a>

## C08-03 · Acquisizione, verifica e conflitti

Per il [lettore paginato](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) legare il cursore al perimetro corrente. Per i contributi interpretati controllare le revisioni sia della definizione sia dell’interprete su ogni contributo. Ricordare entro il budget della richiesta tutte le coppie riferimento e revisione già viste. Un ritiro o una provenienza differente a parità di coppia invalida l’intera lettura, in qualunque ordine di consegna.

Per una fascia privata, `SlotContext.prepare` deriva piano, bisogno protetto e strategia di lettura diretta dalla decisione del titolare. Lavoro, revisione, soggetto, scopo, intervallo, insieme dei calendari e limiti di chiamate, intervalli, byte e tempo appartengono alla stessa decisione. La disponibilità richiede la copertura congiunta descritta in [H10](10-prove.md#c10-02). Una variazione della decisione durante le letture invalida il risultato, anche se non cambia l’identificativo del bisogno. La vista del destinatario contiene solo esito e istante osservato, entrambi assenti se non dimostrabili. Nessun modello o incarico implicito.

Per le [sessioni registrate](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) conservare nel servizio la finestra effettiva, l’istante di lettura, le revisioni e il numero di tentativi aperti. Il testo locale può quantificare il tempo delle sole sessioni concluse anche se quello complessivo resta incerto. Il turno e il destinatario devono coincidere con l’ammissione della lettura. La scadenza si valuta all’uso, anche per una domanda sul passato.

Per [dipendenze e rientro](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) ogni arco punta a una versione. Se manca un ingresso necessario, escludere l’intera derivazione prima del conteggio. Le altre prove indipendenti possono restare utilizzabili. Una proiezione riletta mantiene la causa derivata anche dopo una traduzione o una nuova indicizzazione.

Nel [confronto privato di più proposte](../../../workstreams/44-implementation-plan/registro.md#rilettura-personale) vincolare l’insieme al lavoro, alla persona e alla versione del produttore. Ogni alternativa conserva la revisione delle proprie prove. Valutare il vincolo prima dell’ordinamento, sospendere le alternative incerte e conservare l’ordine relativo di quelle ammesse. Ricontrollare la popolazione dopo l’ultima lettura. Un esito intermedio non concede il diritto di pubblicare né di eseguire un’azione.

1. **Scegliere la garanzia.** COMPLETE_REQUIRED per un inventario completo del perimetro richiesto. BOUNDED_COMPLETE per un insieme delimitato dichiarato. BEST_EFFORT per orientamento. SAMPLE_ACCEPTABLE soltanto se un campione soddisfa davvero la domanda. Non convertire il livello in base a quanto si è riusciti a recuperare.
2. **Definire l’universo ammissibile.** Titolare, soggetto, attore e rappresentato, scopo, ramo, fonte, tempo, classi escluse e trasformazioni ammesse. Applicare i vincoli durante l’acquisizione, anche nella ricerca approssimata. Un indice che non può garantire isolamento sufficiente non è utilizzabile per quella ricerca.
3. **Preferire la fonte più diretta.** Riferimento univoco → lettura per identità e revisione. Conteggio → aggregazione del proprietario. Oggetti collegati → attraversamento limitato. Passaggio ignoto → ricerca ammessa e rilettura della fonte. Una preferenza appresa non sostituisce una registrazione corrente.
4. **Validare il candidato.** Verificare [stato e ammissibilità](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/retrieval.py#L42-L66) prima di formare il frammento. Ritirato, oscurato o invisibile resta fuori. Un candidato storico ammissibile può sostenere una conclusione storica. I risultati limitati preservano i limiti.
5. **Costruire ContextFragment.** Usare riferimento nativo, record circoscritto, stato materiale o fonte esterna secondo la [vera identità disponibile](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/references.py#L47-L99). Non creare uno stato materiale fittizio. Conservare rappresentazione di testo, record o aggregato, provenienza, vincoli e data di validità. Se una garanzia esige revisione e la fonte non la espone, serve un altro controllo del proprietario o una conclusione più debole.
6. **Riconciliare.** Raggruppare prove dello stesso fatto per origine materiale. Due riassunti della stessa chat non sono due testimonianze. Controllare soggetto, proprietà, periodo, unità e modalità prima di dichiarare conflitto. Conservare i riferimenti incompatibili finché la differenza è materiale.

| Conflitto apparente | Risoluzione proposta |
|---|---|
| Preferenza abituale di 45 minuti e richiesta attuale di 30 per una volta | Prevale l’eccezione nel proprio ambito. Non correggere il profilo generale. |
| Evento in calendario e frase «non ci sono andato» | Presenza di un piano e dichiarazione sulla partecipazione sono fatti diversi. Per i risultati leggere la registrazione e indicare l’eventuale discrepanza. |
| Regolamento aggiornato e vecchia brochure | Verificare edizione, corso e periodo applicabile. Una data di download più recente non risolve il conflitto. |
| Due record correnti incompatibili della medesima autorità | Segnalare CONFLICTED e coinvolgere il proprietario. Somiglianza, frequenza e ordine di arrivo non scelgono la versione valida. |
| Calendario letto alle 12.00 e disponibilità del corso cambiata alle 12.01 | Per una conclusione congiunta verificare che esista una base coerente. Se necessario ripetere la lettura invalidata o esporre due osservazioni separate. |

**Copertura.** Dichiarare predicato, intervallo, fonti attese e considerate, eventuali limiti di paginazione, filtri, versione della regola e prova di completamento. Se la visibilità è parziale limitare la conclusione al perimetro consentito senza rivelare risorse nascoste. Un esempio positivo basta soltanto quando il contratto lo ammette. [C05-02](05-contratti.md#c05-02) richiede copertura completa per entrambi gli esiti definitivi. Vietato generalizzare una lista dei primi risultati a prova di assenza o di ottimalità.

Confrontare separatamente il tempo in cui il fatto vale e quello in cui Dante poteva conoscerlo. Usare istanti UTC anche per versioni nello stesso fuso durante l’ora ripetuta. Conservare il fuso civile per l’interpretazione. Verificare su ogni pagina che soggetto, perimetro, generazioni, versione della politica e fotografia corrispondano alla lettura ammessa. Controllare ancora prima di consegnare. Un numero non sostituisce un permesso esplicito di contare o la prova di coerenza tra più fonti.

<a id="c08-04"></a>

## C08-04 · Quando si può procedere

Nel [percorso Home](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) l’account del lavoro e quello della conversazione pianificata devono coincidere prima di cercare il turno. Un incarico consegnato al proprietario errato non può nemmeno fermare quello legittimo. Per il proprietario corretto riconvalidare sessione, ramo e fonti prima di inviare e alla pubblicazione. Se la revoca segue l’invio, conservare il tentativo già avvenuto e negare effetti successivi.

Valutare ogni bisogno richiesto per quello specifico destinatario, poi il gruppo indivisibile, poi le altre parti autonome. Il piano contiene solo i bisogni pertinenti alla valutazione o una proiezione esplicitamente delimitata con tutti i vincoli ereditati. Il verificatore richiede parità tra gli ID attesi e quelli valutati per quel piano. Una valutazione parziale del piano più ampio non può autorizzarlo per intero.

| Stato dei bisogni o della vista | ContextReadinessState proposto | Passo ammesso |
|---|---|---|
| Tutti i requisiti pertinenti soddisfatti, base coerente e proiezione valida | READY | Procedere alla verifica del confine successivo. Nessuna autorizzazione di effetto implicita. |
| Resta solo un limite compatibile con il risultato promesso | PARTIAL_WITH_DECLARED_LIMITATION | Specificare il limite nel riscontro e verificare che la formulazione non sostenga più della prova. |
| MISSING, PARTIAL o SOURCE_UNAVAILABLE con altra lettura utile e ammessa | NEEDS_ACQUISITION | Recuperare l’informazione precisa se esistono margine e progresso. |
| AMBIGUOUS_TARGET o AMBIGUOUS_INTERPRETATION dopo le risoluzioni ammesse | NEEDS_CLARIFICATION | Chiedere la minima distinzione senza esporre alternative vietate. |
| CONFLICTED su requisito decisivo | CONFLICTED | Riconciliare o limitare alle affermazioni indipendenti. |
| STALE o invalidazione di versione | STALE | Sospendere la conclusione interessata e rileggere se consentito. |
| POLICY_BLOCKED su uso necessario | POLICY_BLOCKED | Fermare quella destinazione. Valutare una via autorizzata con propria decisione. |
| SOURCE_RETIRED o mancanza definitiva senza alternativa. Vista obbligatoria troppo grande | INSUFFICIENT se nessun altro impedimento più specifico | Rimuovere dipendenze ritirate, interrompere o proporre uno scopo più ristretto. |

Se coesistono problemi mantenere i motivi per bisogno. Per scegliere l’azione immediata applicare prima revoca e diniego, poi invalidità della base, conflitto, necessità di una scelta umana, recupero utile e infine insufficienza residua. Un diniego su materiale facoltativo ne elimina il contenuto. Ricomporre e rivalutare i requisiti senza svelarne l’esistenza. Una clausola obbligatoria non può diventare facoltativa perché la fonte è inaccessibile.

In [Home](../../../workstreams/44-implementation-plan/registro.md#regia-garanzie) una mancanza obbligatoria ormai irreparabile impedisce di avviare altre letture facoltative per tentare di risolverla. Mantenere separati tutti i motivi. Rivalutare bisogni e strategie dai requisiti del lavoro anche quando gli identificativi sono invariati. Verificare congiuntamente soggetto, permessi, lingua, scopo, destinazione, ordine dei profili, costo e scadenza. Confrontare gli istanti sulla linea temporale anche durante l’ora ripetuta.

Per il dialogo privato Home, se un passaggio selezionato è escluso, considerare anche l’originale e le dipendenze indirette delle citazioni. Escludere l’intera coppia domanda e risposta e i passaggi dipendenti. Fermarsi se il riferimento è esplicito, se potrebbe cambiare l’oggetto della risposta breve o se occorre quel materiale per una revisione, una scelta o un richiamo. Negli altri casi ripetere la selezione fra i soli gruppi ammessi già scelti. Esigere gli stessi riferimenti obbligatori e le stesse controprove. Registrare copertura parziale, ricalcolare ordine, costo e vincoli di versione. Il ramo ridotto non autorizza conteggi esaustivi.

Per una proposta su una serie la disponibilità verificata e l’identità della serie sono obbligatorie. Il ritiro della fascia personale lascia la ricerca utilizzabile con una durata esplicita. Se manca anche la durata, chiedere solo quella. Una revisione nativa diversa impedisce la proposta anche con preferenze sospese. La preferenza non risolve l’identità. Per un monitoraggio condizionale mantenere la lettura iniziale separata dall’autorità di controllare e pubblicare. Una lettura incompleta o attribuibile ad altra richiesta non apre il ramo dell’incarico. Ripetere la verifica alla conferma, al controllo richiesto dal pannello e prima di pubblicare.

**Quando cambia la vista.** Se cambiano contenuto, versione della fonte, destinatario, profilo, budget effettivo, scopo, autorizzazioni o istante rilevante, rivalutare prima dell’uso. Se cambia il perimetro necessario, rivedere il piano. Se cambia solo la rappresentazione a parità di requisiti, creare una nuova proiezione e rivalutazione. Una vista pronta per il modello A non certifica la vista per B.

### Come distinguere una richiesta di chiarimento da un limite del servizio

| Causa accertata | Chi può risolverla | Comportamento verso la persona |
|---|---|---|
| Due liste ugualmente plausibili e accessibili | La persona può distinguerle. | «Intendi la seconda lezione o il secondo orario?» |
| Manca la revisione di una vista ma il servizio sa recuperarla nell’ambito autorizzato | Il servizio di presentazione. | Recuperarla prima di chiedere una ripetizione. Non attribuire alla persona un’ambiguità tecnica. |
| La fonte di una lista è stata rimossa e la vista non è ricostruibile | La persona può indicare nuovamente l’opzione se desidera proseguire. | «Non riesco più a ricostruire quell’elenco. Quale opzione vuoi riprendere?» Non riproporre dati ritirati. |
| Il calendario risponde solo in parte | Il proprietario della lettura. | «Non riesco a verificare tutta la fascia». Evitare una domanda sul significato di «45 minuti» se era già chiaro. |
| La rappresentazione obbligatoria supera il limite del modello | Il compositore o un altro profilo autorizzato. | Tentare la riduzione fedele. Chiedere di scegliere un perimetro più piccolo solo se ciò cambia davvero la fattibilità e il risultato è utile. |
| Manca il diritto di usare una fonte | Autorità della fonte e politica del servizio. | Non chiedere di incollare contenuti vietati per aggirare il limite. Esporre solo l’impedimento che si può dichiarare. |

### Traccia completa di una decisione sulla lista

La traccia usa gli alias di C08-02 e [v7/v8](08-continuita.md#c08-09). Tutte le informazioni sono sintetiche. L’attuazione può evitare una chiamata al modello quando il referente è risolvibile direttamente.

| Passaggio | Bisogni e risultati | Decisione e dipendenze persistenti solo quando necessarie |
|---|---|---|
| 1 · Interpretazione | N1 soddisfatto da v7, N2 dal limite esplicito, N3 dal piano della settimana. | READY per riconoscere laboratorio e nuova data. La disponibilità resta indeterminata. |
| 2 · Preparazione | N4 soddisfatto dalla revisione del catalogo, N5 da acquisire. | NEEDS_ACQUISITION per la fattibilità. Leggere la sola fascia necessaria. Non domandare alla persona se ha impegni quando il calendario è leggibile. |
| 3 · Verifica | N5 soddisfatto dal calendario. N4 e N5 formano una base coerente. | READY per una proposta senza spostamenti, con riferimento alla versione di catalogo e alla copertura dell’intervallo. Nessun permesso di prenotazione derivato dalla prontezza. |
| 4 · Modifica concorrente | Un evento occupa la fascia prima della pubblicazione. N5 diventa STALE. | Conservare N1–N4 se tuttora validi. Invalidare la fattibilità, leggere nuovamente la fascia entro il limite di tempo. |
| 5 · Esito | La nuova prova N5 stabilisce che la fascia è occupata. | READY per riferire l’incompatibilità. Il laboratorio è rimasto identificato, nessun altro impegno è stato spostato. |

Un risultato negativo ben dimostrato può essere READY. La prontezza indica che le premesse bastano a sostenere quella risposta.

[Passare alla composizione concreta](08-composizione.md#c08-05) · [Verificare i casi limite](08-accettazione.md)
