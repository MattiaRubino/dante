# H12 · Decisioni, criteri e risultati · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r04) · [Architettura](../42-high-level-design/12-decisioni.md) · [Fonti e codice](../42-high-level-design/10-14-evidenze.md#h12) · [Scenari](10-14-accettazione.md#ac12) · [Revisione](10-14-revisione.md)

**22 dicembre 2026 · Contratti logici.** Le misure sono richieste tipizzate al proprietario. La struttura interna per una decisione può contenere risultati incompleti con limiti espliciti. La scrittura di un obiettivo e l’accettazione dell’esito hanno contratti propri.

<a id="c12-01"></a>

## C12-01 · Identità del criterio e base di calcolo

`EvaluationSpec` vincola univocamente criterio e revisione, soggetto, popolazione eleggibile, finestra e fuso civile, granularità, misura, unità e conversione, aggregatore, comparatore ed estremi inclusi o esclusi, trattamento dei mancanti, evidenza sufficiente, autorità di accettazione e politica di revisione. Risolvere anche il momento della conoscenza. Per «come sto rispetto al piano originale» preservare la base originaria. Per «quanto resta oggi» utilizzare il piano corrente e la corrispondenza tra occorrenze sostituite. Se la corrispondenza manca, mantenere separati i risultati.

`Contribution` collega l’unità eleggibile al dato validato, con revisione, eventuale sostituzione, qualità, intervallo e quota attribuibile. L'identità deve consentire al proprietario di riconoscere una sessione importata due volte. Un evento può contribuire legittimamente a due obiettivi distinti, ma il totale di tempo occupato della persona deve contarlo una sola volta. Usare aritmetica esatta per confrontare soglie in unità canoniche. Arrotondare per la presentazione solo dopo la decisione.

**[Revisioni nel motore](../../../../apps/backend/src/dante/modules/intelligence/application/goal_evaluation.py).** Su una popolazione certificata usare il criterio noto alla data richiesta e vigente all’inizio della finestra. Se la decorrenza cambia al suo interno, separare le finestre prima della valutazione. Non scegliere arbitrariamente fra revisioni con la stessa decorrenza. Una simulazione richiede la revisione esplicita compatibile con la popolazione e non ammette accettazione o richiesta di nuove prove.

**[Sostituzioni e conversioni](../../../workstreams/44-implementation-plan/registro.md#fonti-stime).** Per i conteggi, il titolare può attestare la corrispondenza tra due popolazioni della stessa persona e famiglia anche se il metodo cambia. Vincolare la mappa alla base corrente, alla revisione e all’istante di conoscenza. Richiedere un solo predecessore per successore e viceversa. Per i successori coperti utilizzare la prova originaria con la sua autorità e versione, purché l’istante rientri anche nella nuova finestra. Rifiutare una doppia attribuzione. Per gli altri elementi occorre una prova propria. Una prova ritirata riapre il successore. Senza mappa mantenere separati i risultati. Un cambio di mappa invalida l’accettazione precedente.

Per il mantenimento la revisione del criterio dichiara l’unità di confronto e le versioni convertibili nel suo contesto. Richiedere la versione esatta di ogni lettura quando la tabella è presente. Usare fattori razionali positivi sulla stessa dimensione prima del confronto, conservando il valore ricevuto. Un cambio di scala richiede una nuova versione. In assenza di tabella resta il confronto diretto nella sola unità del criterio.

<a id="c12-02"></a>

## C12-02 · Risultati per famiglia

| Forma | Calcolo | Presidio |
|---|---|---|
| Traguardo | Verifica dello stato o attestazione necessaria entro data. | Dichiarazione, validazione e accettazione esterna distinte. |
| Quantità | Somma di incrementi identificati. Per letture cumulative usare differenze con regole esplicite su azzeramenti e rettifiche. | Nessun totale da unità incompatibili. Non sommare istantanee successive. |
| Frequenza | Conteggio per finestra della corretta unità e successivo allineamento alle finestre richieste. | Sei sedute in una settimana non soddisfano «tre a settimana» per due settimane. |
| Mantenimento | Durata documentata entro limiti o esiti per finestra secondo definizione. | Nessuna interpolazione fra osservazioni sparse se non prevista. |
| Prerequisiti | Valutazione delle congiunzioni e alternative ammesse. | Un passo indispensabile non può essere compensato da più opzionali. Ciclo irrisolto blocca il piano dipendente. |
| Qualitativo | Confrontare scala, rubrica, livello e autorità della valutazione. | Se la scala non è ordinabile restituire evidenza descrittiva senza percentuale artificiale. |

Nel [valutatore interno](../../../../apps/backend/src/dante/modules/intelligence/application/criteria.py) l’attribuzione richiede obiettivo, popolazione, unità osservata, revisione e prove correnti. Per ogni obiettivo riunire gli intervalli autorizzati. Per il tempo personale riunirli una sola volta attraverso tutti gli obiettivi. Una rettifica richiede di convalidare nuovamente l’attribuzione.

Per le letture cumulative indicare una base iniziale certa, un solo contatore con unità canonica e l’eventuale base di ripartenza attestata. Risolvere le revisioni note prima di ordinare per istante della lettura. Respingere coincidenze ambigue, unità diverse e decrementi senza ripartenza. Per la frequenza su finestre disgiunte usare lo stesso istante di conoscenza e tutte le finestre richieste. Una finestra assente non fornisce uno zero certo. Un fallimento definitivo basta a escludere il requisito congiunto.

Separare `measure_status` (completa, delimitata, parziale, incompatibile), `criterion_status` (soddisfatto, non soddisfatto, indeterminato, non applicabile), `window_status` (in corso, conclusa, rettificata) e `acceptance_status` del proprietario. Un criterio oggi non raggiunto in una finestra aperta non equivale a fallimento finale. La soglia raggiunta in anticipo resta suscettibile di rettifica. Per intervalli con massimo, lavoro aggiuntivo può persino rendere falso un criterio attualmente soddisfatto.

Per le [prove interne](../../../workstreams/44-implementation-plan/registro.md#criteri-vigenti) usare l’inventario chiuso delle occasioni e una fonte abilitata. Un ritiro più recente riapre il relativo esito. Su conteggi interi considerare solo soglie raggiungibili, anche con estremi esclusi. Le misure di mantenimento coprono l’unione degli intervalli attestati, senza duplicare sovrapposizioni. Risolvere le dipendenze necessarie in ordine topologico. Un ciclo nella parte richiesta impedisce la conclusione. Per confrontare livelli servono scala ordinata, rubrica, difficoltà e valutatore confrontabili. Tenere separata la variazione della pratica.

<a id="c12-03"></a>

## C12-03 · Informazione mancante e domanda minima

Con valori ammissibili inclusi in un insieme S, attestare il predicato se vero per ogni valore possibile, negarlo se falso per tutti. Altrimenti cercare la prova discriminante. Con limiti conservativi [L,U] e soglia inclusiva t, almeno t è certo se L ≥ t e impossibile se U < t. Per al massimo t invertire i controlli. Per valore fra a e b verificare inclusione completa o disgiunzione. L’intersezione dei soli intervalli non dimostra l’esistenza di una soluzione discreta. Non inventare U quando un mancante non ha limite noto.

**R04 riesaminato.** Dieci incontri originari, otto vigenti, sei svolti, uno non svolto e uno da verificare. Sotto ipotesi di occasioni equivalenti con contributo binario, L = 6 e U = 7. La copertura degli esiti è 7/8, il completamento accertato 6/8. Per almeno sei rispondere sì. Per almeno sette chiedere o rileggere il singolo esito se la fonte può attestarlo. Per otto l'esito mancante non cambierebbe la conclusione. Nessun recupero invasivo per rendere bella una percentuale. Se la settimana è ancora aperta e sono ammesse sostituzioni future, il limite sul consuntivo attuale non costituisce un limite sul piano futuro.

Per minuti attivi con obiettivo minimo T e progresso non negativo tra L e U, il residuo è compreso fra `max(0,T−U)` e `max(0,T−L)`. Un piano robusto sul residuo massimo è ammissibile solo se l’eccesso di lavoro non viola un altro limite e la persona ha chiesto quel margine. Per un obiettivo esatto non aggiungere un margine arbitrario.

Se il dominio certifica un insieme discreto di progressi, trasformare ogni valore nel suo residuo e rimuovere i duplicati dopo aver applicato il minimo zero. Non riempire i vuoti fra gli estremi. La quantità aggiuntiva resta quella chiesta.

Nel [calcolo del residuo](../../../../apps/backend/src/dante/modules/intelligence/application/criteria.py) distinguere il significato della richiesta da un progresso ancora incerto e da un totale esatto già superato. Se il residuo per un minimo varia, il massimo è proponibile soltanto con richiesta esplicita e con un limite certificato che copra **tutta** la quantità proposta in ogni stato ammissibile. La certificazione spetta al titolare dei vincoli per quella valutazione. Non sostituisce la verifica del piano. Su un obiettivo esatto non usare il margine, neppure quando i residui si appiattiscono a zero ma si ignora se vi sia stato un superamento.

**Home, settimana corrente.** [Interprete locale](../../../../apps/backend/src/dante/modules/chat/weekly_language.py) e [rilettura](../../../../apps/backend/src/dante/modules/chat/weekly_goal.py) in italiano e inglese. La settimana va da lunedì a lunedì escluso nel fuso del turno. Contare solo il tempo attivo accertato fino ad ora, ritagliando pause e sessioni al confine. Per un’attività vincolare il riferimento corrente e distinguere gli omonimi con le collocazioni verificate. Se manca il riferimento chiedere l’attività. Usare il tempo personale senza sovrapposizioni soltanto quando esplicito. Un titolo incerto non autorizza quel totale.

Per un traguardo minimo indicare minuti registrati e residuo, mai sotto zero. Con la sola aggiunta mantenere la quantità chiesta senza interrogare il progresso. Se la persona esprime entrambe le intenzioni confrontare le due quantità effettive, anche se le durate iniziali erano diverse. Chiedere di scegliere solo se il risultato cambia. Risolvere una risposta nella stessa conversazione sulla testa corrente e sulle alternative ricalcolate. Una risposta numerica superata non autorizza la quantità precedente. La normale ricerca di disponibilità resta indipendente da questo calcolo.

Solo su richiesta di proposta usare giorni e fasce forniti dalla persona. Richiederli se mancano. Limitare la ricerca al futuro della stessa settimana, anche al cambio di mese e di ora legale. Prima cercare uno spazio continuo, poi chiedere il consenso alla divisione quando la somma basta. Il consenso riguarda soltanto la proposta verificata. Alla riapertura rileggere il dato e gli spazi se necessari, senza proiettare il risultato su un’altra settimana. [Prove Home](../../../workstreams/44-implementation-plan/registro.md#obiettivo-settimana).

Per il mantenimento, il [valutatore](../../../../apps/backend/src/dante/modules/intelligence/application/goal_evaluation.py) restituisce alla sola autorità prevista gli intervalli scoperti fino alla data di conoscenza, limitati alla finestra. Non richiedere nuove prove dopo una violazione determinante né per le simulazioni storiche. Una parte futura senza osservazioni può lasciare il giudizio aperto anche quando non c’è nulla da chiedere ora. [Verifiche](../../../workstreams/44-implementation-plan/registro.md#prove-mancanti).

<a id="c12-04"></a>

## C12-04 · Passaggio al pianificatore e ritorno

La [simulazione del residuo](../../../../apps/backend/src/dante/modules/chat/recording_plan.py) opera su un obiettivo esatto di minuti attivi e una popolazione chiusa. Il mandato specifica se la dose è totale, aggiuntiva o irrisolta. Questa distinzione presuppone che sia in esame un obiettivo sul consuntivo. Una semplice domanda di disponibilità conserva la durata chiesta, indipendentemente da quanto già registrato. Nel primo caso sottrarre il progresso accertato, nel secondo mantenere tutta la quantità richiesta. Se le due letture divergono e manca la scelta, `decide_simulation` restituisce una domanda tipizzata dopo la rilettura. Il chiamante che accetta solo proposte si astiene. Se il progresso è zero, la distinzione non modifica il risultato. Durate tipiche, inventario ignoto, dati parziali o minuti frazionari non autorizzano a scegliere una dose. La revisione del problema derivato lega anche il significato della quantità a metodo, calendario, algoritmo, fonti e autorizzazioni. Prima della restituzione verificare di nuovo soluzione, restrizioni locali e livelli dichiarati. Un esito relativo a una variante esclusa dal problema principale resta separato. Una rettifica a mandato invariato riapre il calcolo entro il termine originario. Con mandato diverso o scaduto interrompere la restituzione.

La compilazione invia a H13 il problema prima dell’ordinamento. L'analisi dei piani ritorna a H12 dopo il verificatore. Si evita così che il generatore giudichi da solo la validità dei propri candidati. Esempio ridotto della parte negoziabile del problema, dopo aver fissato le 120 unità aggiuntive.

```json
{
  "v": 1,
  "problem": "eng-week@4",
  "basis": ["method@3","calendar@8","intent@2"],
  "goal": {"kind":"active_minutes","operator":"eq","target":120},
  "hard": ["no_existing_moves","method@3","calendar@8"],
  "ordered": [
    {"min":"evenings_used","definition":"local_18_or_later"},
    {"min":"preparation_minutes"}
  ],
  "show_tradeoff": "free_weekend",
  "allowed_effects": []
}
```

Il secondo criterio è illustrativo e va giustificato dalla politica mostrata o dalla persona. Una serata è una data civile distinta con occupazione positiva nella fascia serale, preparazione inclusa nel caso. Definire la gestione oltre mezzanotte prima del calcolo. Il campo `allowed_effects` vuoto è una restrizione. Un eventuale elenco positivo sarebbe comunque subordinato al servizio di autorità. Il mandato separato per un avviso non viene compilato in facoltà di spostamento.

Il ritorno include `problem_rev, verified_candidates, rejected_reasons, unresolved, searched_scope, proof_limits, objective_bounds, valid_until, recheck_keys`. Una revisione diversa impedisce la composizione. Una proposta incompleta deve esplicitare il residuo. Se H12 richiede una variante, emettere un nuovo problema con differenza esplicita, scopo invariato e quota residua. Fermarsi senza novità informativa o se il costo della variante non è ammesso.

**[Mandato del motore e varianti](../../../workstreams/44-implementation-plan/registro.md#piano-risorse).** Per gli obiettivi in minuti attivi il titolare può fornire al [calcolo del residuo](../../../../apps/backend/src/dante/modules/chat/recording_plan.py) un perimetro di lettura del calendario e una sequenza di proposte anteriori. Il perimetro è distinto dalla facoltà di leggere i consuntivi. La quantità aggiuntiva conserva la dose intera anche dopo rettifica del consuntivo. La quantità totale usa il residuo esatto. Le clausole di metodo applicabili restringono durata, numero di sedute e preparazione indipendentemente dal nome dell’attività.

La verifica ricostruisce la sequenza a partire dal primo esito, controllando identità, scadenze, decisione, algoritmo, basi, collocazioni, costi e ambito della ricerca. Ogni variante conserva il riferimento alla vista precedente e ha una propria revisione di ricerca. Esclude gli insiemi di date civili già presentati. La scadenza non supera quella del genitore. Non combinare una nuova esclusione con i fissaggi di una riparazione locale. Un esito privo di alternative distinte riguarda solo lo spazio residuo. Se manca copertura si resta nell’incertezza. Il servizio che restituisce solo proposte non trasforma gli esiti negativi in messaggi o effetti.

Il limite temporale comprende acquisizione, attesa del risolutore, calcolo, rilettura e consegna. A mandato invariato e base cambiata la proposta principale si ricalcola. Una variante che ha perso il genitore si ferma. La vista conserva i limiti dimostrati, i livelli irrisolti, i minuti attivi e occupati e le dipendenze da rileggere. Il testimone contiene gli estremi per seduta. La simulazione non ammette copertura parziale della dose né cambiamenti a elementi adottati.

<a id="c12-05"></a>

## C12-05 · Ordinamento e sensibilità

1. Separare le alternative per stesso obiettivo coperto, metodo equivalente e stato di verifica. Un candidato condizionato non elimina un candidato verificato. Inserire l'opzione di mantenere il piano attuale o rinviare quando ammissibile. Esplicitarne il costo, anche le scadenze perse.
2. Orientare i criteri nello stesso verso logico. A domina B se non peggiora alcun criterio applicabile e ne migliora almeno uno. Con intervalli per costi è sufficiente che il massimo di A non superi il minimo di B su ogni dimensione, con una strettamente migliore. Se manca un criterio decisivo, conservare l'incomparabilità. Eliminare duplicati solo se le conseguenze per la persona coincidono.
3. Applicare priorità lessicografiche concordate. Se esistono fasce di equivalenza, definirle mediante classi stabili di dominio. Evitare «vicino all’elemento precedente» come relazione di equivalenza, perché può non essere transitiva. Per pesi espliciti normalizzare rispetto ad ancore indipendenti dai candidati e controllare che costo e beneficio non siano duplicati.
4. Distinguere preferenza stimata, indicazione corrente e criterio rigido. Consentire E2 solo sulle classi residue definite. A parità usare ordine neutro stabile e identificatore riproducibile, registrare il criterio di esposizione disponibile a C11-02. Non presentare quel dettaglio tecnico come motivo personale.
5. Richiedere, se utile, almeno una soluzione con diversa conseguenza prioritaria. Se il generatore restituisce tre slittamenti dello stesso piano, una narrativa differente non crea nuove alternative. Il sistema può mostrare una scelta sola e dichiarare il limite.

Nel [motore di ordinamento](../../../../apps/backend/src/dante/modules/intelligence/application/criteria.py) i costi arrivano già orientati e su scale definite dal proprietario. L’aggiunta di alternative non cambia le scale. Se l’intero gruppo soddisfa la prova di equivalenza di E2, tutti i costi sono esatti e identici e non esistono precedenze da calcolare a coppie. Mantenere l’ordine neutro con identificatore a parità di posizione. L’eventuale spareggio successivo richiede i [presupposti di C11-04](11-stime.md#c11-04).

Per una o due dimensioni esatte nella stessa classe, ordinare per costo e ricostruire la dominanza dal minimo già incontrato sull’ultima dimensione. Vettori identici condividono il giudizio. Fondere le classi secondo l’ordine neutro fra alternative disponibili. Per più dimensioni o dati incerti resta il confronto generale. La ponderazione esplicita usa dimensioni distinte, scale e ancore fissate prima del confronto. Il punto di pareggio è ipotetico e non modifica i pesi. In revisione si confrontano solo viste autorizzate dello stesso problema e si conserva l’identità del piano adottato.

**Sensibilità del caso guida.** Su A e B ipotizzare un costo aggiuntivo p, espresso in minuti equivalenti per serata occupata, e nessun altro criterio. I costi diventano 140 + p e 150. B vince per p > 10. Questa soglia aiuta a formulare «ti conviene tenere libera la sera anche se richiede una preparazione in più?». Non attribuire p alla persona. Se il weekend è prezioso il confronto deve includerlo esplicitamente. Una priorità assoluta della sera evita del tutto la conversione.

<a id="c12-06"></a>

## C12-06 · Pubblicazione e revisione dell’esito

Ogni opzione presentata porta identità della vista, versione del problema, conseguenze osservabili, differenze dal piano adottato, basi decisive, costo opportunità, limiti e validità. H07 può dire «tra quelle verificate» se lo spazio non è chiuso. L’affermazione «migliore in assoluto» richiede obiettivo, ordine, universo e prova coerenti. Per «la seconda, ma venerdì» ripartire dalla vista originale H08, applicare la modifica e verificare di nuovo, senza usare il secondo elemento di una graduatoria aggiornata.

Per confrontare un altro giorno verificare prima l’identità della collocazione originale. Gli eventi ricorrenti e le attività materializzate da routine espongono il legame con la serie in modi diversi. Per queste ultime seguire lo Schedule verificato, l’Occurrence e la sorgente autorizzata. Sul giorno richiesto ricontrollare l’unicità dell’istanza collegata, gli orari e le sovrapposizioni attuali. Un titolo uguale o una sola ricorrenza attesa senza collocazione non sono prova di un intervallo prenotato. Il confronto non costituisce conferma.

Dopo una rettifica distinguere proposta decaduta, piano adottato ancora esistente, esecuzione reale e risultato valutato. Se il cambiamento rende la raccomandazione precedente peggiore, aggiornare la vista o produrre un’occasione ammessa H14. Nessuna riscrittura tacita del piano. Le ragioni tecniche interne e i dati di terzi non passano nella spiegazione all’utente.

**[Consegna e revisione](../../../workstreams/44-implementation-plan/registro.md#piano-risorse).** Alla conferma di un piano settimanale ricostruire sotto la protezione del calendario tutte le alternative presentate, comprese le conseguenze della posizione non scelta. Verificare titolare, sessione, fuso, revisione, ordine, quantità e comandi senza sostituire i risultati con una nuova ricerca. Nel pannello privato una diversa collocazione effettiva nella stessa finestra cambia la versione della scheda e conserva l’identità dell’occasione. Una revisione tecnica senza differenze visibili non riemette la scheda. La risposta a una versione precedente viene respinta.
