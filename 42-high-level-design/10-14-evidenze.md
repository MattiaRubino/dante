# H10–H14 · Fonti, innesti e costo delle alternative

[Indice 42](README.md#indice) · [Decisioni concordate](../41-architettura-ai-dante.md#architettura-concordata) · [Revisione H01–H14](../43-low-level-design/10-14-revisione.md)

**22 dicembre 2026 · Ricerca per il disegno.** Le guide di prodotto descrivono capacità documentate. Gli articoli tecnici raccontano singole soluzioni. Il codice pubblico consente di seguire il comportamento di una specifica funzione. Uno studio sperimentale misura il campione studiato. Nessuna di queste fonti certifica il comportamento del futuro sistema Dante. Le scelte di trasferimento sono motivate qui per singola responsabilità.

## Versioni esaminate

[main](https://github.com/MattiaRubino/dante/tree/950384e7c899c0054c5eb50641e62151610f2fac) e [codex/phase-2-ai](https://github.com/MattiaRubino/dante/tree/d4ccaf6051fa393036eed984ce6afce52e7f68d5). Al momento del controllo i file citati per ricerca, interrogazioni semantiche, recupero, validazione delle misure, finestre degli obiettivi, selezione di orari vicini e decisione di pubblicazione hanno identico oggetto Git sui due riferimenti. Il risolutore settimanale esaminato è presente a quel percorso soltanto sul candidato. Le funzioni elencate sono punti di innesto. La loro lettura statica non dimostra l’esecuzione di un percorso end-to-end.

<a id="h10"></a>

## H10 · Trovare le prove e conoscere i limiti

Base di confronto [R06](../41-architettura-ai-dante.md#r06-ricerca), [espansione dei documenti](../41-architettura-ai-dante.md#perimetro-file), [studio 30](../30-retrieval-in-code.md) e [continuità di contesto](../43-low-level-design/08-continuita.md).

| Fonte | Osservazione | Trasferimento e limite |
|---|---|---|
| [Notion Engineering](https://www.notion.com/blog/two-years-of-vector-search-at-notion) | Descrive l'evoluzione di indicizzazione e ricerca vettoriale su larga scala, con compromessi fra capacità e costo. | Separare aggiornamento dell’indice e servizio di lettura. Il costo osservato in Notion non stima quello di Dante. La ricerca di un oggetto noto resta diretta. |
| [OpenAI Retrieval](https://developers.openai.com/api/docs/guides/retrieval/) | La ricerca semantica può raggiungere testi lessicalmente lontani. La riscrittura può cambiare la query ed essere esaminata. | Conservare gli invarianti del bisogno fuori dalla query generata. Una riscrittura utile per richiamo può perdere «non», una data o una condizione. |
| [Anthropic Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval) | Il contesto aggiunto ai frammenti, la ricerca lessicale, i vettori e il riordinamento intervengono in punti differenti. | Confrontare prima l’aggiunta di titolo e percorso, poi l’eventuale testo generato. Non attribuire al riordinatore il miglioramento di un intero insieme di tecniche. |
| [PostgreSQL full text](https://www.postgresql.org/docs/current/textsearch-controls.html) e [intervalli](https://www.postgresql.org/docs/current/rangetypes.html) | Analisi linguistica, pesi e ricerca testuale sono distinti dai predicati esatti su intervalli. | Sfruttare tipi del dominio, indicizzazione testuale e separazione dei codici. La pertinenza testuale non prova il rispetto di una data. |
| [pgvector](https://github.com/pgvector/pgvector#filtering) e [scansione HNSW](https://github.com/pgvector/pgvector/blob/b41c7f8fb9498f80f468526dbc0d5f102d62fba7/src/hnswscan.c#L248-L324) | Nella ricerca approssimata un filtro può ridurre i risultati. La scansione iterativa incontra limiti di memoria e tuple. | Isolamento prima dell’esposizione, controllo della partizione autorizzata, confronto con distanza esatta e diagnostica della perdita. I limiti di scansione escludono una deduzione di assenza dal solo risultato. |
| [LongMemEval](https://arxiv.org/abs/2410.10813) | Include aggiornamenti della conoscenza, tempo, più sessioni e astensione. | Valutare correzioni lontane dal messaggio iniziale. Servono anche autorizzazioni e conseguenze indirette proprie di Dante. |
| [Google Calendar FreeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) e [sync](https://developers.google.com/workspace/calendar/api/guides/sync) | Sono possibili errori specifici di calendario. L'invalidazione del token richiede riallineamento. | Interpretare i risultati per fonte e privilegiare il perimetro dimostrabile. Un recupero completo dello stato corrente non ricostruisce tutte le transizioni passate. |

**Innesto.** [SearchApplication](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/search/application.py#L96-L152) determina la garanzia ammessa nell'intersezione delle famiglie e registra l'eventuale riduzione. [SearchGuarantee](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/search/contracts.py#L44-L76) include approssimazione e campionamento. [SemanticQuery](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/semantic_query.py#L20-L28) separa l’operazione indisponibile dal risultato e [RetrievalBatch](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/retrieval.py#L197-L224) espone limiti del recupero. C10 conserva il livello richiesto in ingresso anche dopo quella riduzione, esplicita quali famiglie erano necessarie e verifica le eccezioni. Un adattatore futuro può cambiare motore senza chiedere al modello di ricostruire lo stato delle fonti.

<a id="h11"></a>

## H11 · Imparare dalle opportunità reali

Base [R07](../41-architettura-ai-dante.md#r07-adattamento), [studio 32](../32-personal-adaptation.md), [studio 33](../33-preference-evidence.md) e [C09-12](../43-low-level-design/09-consolidamento.md#c09-12).

| Fonte | Riscontro | Conseguenza per Dante |
|---|---|---|
| [Google Rules of ML](https://developers.google.com/machine-learning/guides/rules-of-ml/) | Il disallineamento fra informazioni disponibili al momento della decisione e caratteristiche ricostruite in seguito introduce errori. | Per le famiglie consentite conservare l'informazione minima su alternative e contesto al momento della scelta. Evitare di retroproiettare la disponibilità attuale. |
| [Joachims, Swaminathan e Schnabel](https://arxiv.org/abs/1608.04468) | I feedback impliciti risentono della posizione. Correggerli richiede assunzioni specifiche sulle probabilità di osservazione. | Distinguere prima opzione, preselezione e alternative visibili. Un confronto sbilanciato può risultare inutilizzabile anche con molti clic. |
| [Vowpal Wabbit, banditi contestuali](https://vowpalwabbit.org/docs/vowpal_wabbit/python/latest/tutorials/python_Contextual_bandits_and_Vowpal_Wabbit.html) | Il formato di apprendimento lega azione, costo e probabilità della politica. | La probabilità non si inventa in seguito. Senza supporto per le alternative non stimate, evitare conclusioni causali. Nessun obbligo di esplorare sui calendari reali. |
| [Notion, gestione delle memorie](https://www.notion.com/en-gb/help/view-your-notion-agent-memories) e [H09](09-evidenze.md#prodotti) | La gestione delle voci rende osservabili rettifiche e cancellazioni. | Estendere l’ispezione al motivo di uno spareggio. Un controllo «non usare questa deduzione» deve avere effetto prima della successiva classifica. |

**Innesto.** [Preferenze del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/preferences.py#L205-L356) offre già gestione di preferenze confermate. [Finestre di esecuzione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/execution_window.py) espone riferimenti per le sessioni registrate nel candidato. Il contratto di esposizione delle alternative non si ricava da quelle registrazioni. La nuova responsabilità è distinguere insieme fattibile, presentazione, scelta e risultato per l’unica domanda che si intende apprendere. Se manca l’accesso consentito a una di queste prove, C11 consente ancora le altre funzioni indipendenti.

<a id="h12"></a>

## H12 · Confrontare esiti e criteri

Base [R04](../41-architettura-ai-dante.md#r04-criteri) e [calcolo delle misure](../41-architettura-ai-dante.md#r04-misure).

- La [guida MCDA del governo britannico](https://www.gov.uk/government/publications/green-book-supplementary-guidance-multi-criteria-decision-analysis/use-of-multi-criteria-decision-analysis-in-options-appraisal-of-economic-cases) esplicita dominanza, peso della variazione effettiva di un criterio e analisi di sensibilità. Importiamo la domanda «quale differenza cambia la scelta?». Una procedura per decisioni pubbliche non fornisce i pesi di una persona. In Dante i due orari sono confrontabili solo dopo aver verificato il medesimo risultato richiesto.
- [Timefold, livelli di punteggio](https://docs.timefold.ai/timefold-solver/latest/constraints-and-score/overview) mostra il confronto lessicografico fra livelli. È utile per preservare priorità. Un piano che minimizza violazioni rimane inaccettabile per un vincolo inderogabile. Un'alternativa con deroghe entra in un altro scenario dichiarato.
- [Calendar FreeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) offre informazioni di occupazione, non un giudizio sul costo opportunità. In Dante distinguere un conflitto certo da un tempo di preparazione ancora incerto e da una preferenza di giornata.

**Innesto.** [Misurazioni](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/objective_measurements.py#L13-L59) controlla anche soglie, riferimenti di sessione e compatibilità con il modello. [Finestre](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/objective_windows.py) include filtri su identità e sostituzioni. Questi meccanismi vanno riutilizzati entro il contratto del proprietario. La validità formale di una soglia non assicura la completezza dei contributi. C12 separa qualità della misura, esito del criterio, finestra e accettazione, prima di confrontare le alternative.

<a id="h13"></a>

## H13 · Orari, stabilità e dimostrazioni

Base [R08](../41-architettura-ai-dante.md#r08), [programma](../41-architettura-ai-dante.md#struttura-programmi) e [studio 15](../15-planning-intelligence.md).

| Fonte | Meccanismo verificabile | Adattamento |
|---|---|---|
| [Google Calendar, ricorrenze](https://developers.google.com/workspace/calendar/api/guides/recurringevents) | Inizio originario distinto da quello corrente di un’istanza spostata. | Conservare identità e sostituzioni anche se cambiano gli orari. Il mapping con la serie Dante deve essere verificato dal connettore. |
| [Reclaim, blocchi](https://help.reclaim.ai/en/articles/6473767-how-to-stop-reclaim-events-from-moving-using-locks) e [Timefold, ripianificazione](https://docs.timefold.ai/timefold-solver/latest/responding-to-change/non-disruptive-replanning) | Il blocco impedisce lo spostamento. L'ottimizzazione poco invasiva può invece penalizzare la modifica di elementi ammessi. | Separare oggetto protetto, oggetto temporaneamente congelato e costo di modifica. Un blocco di ricerca non identifica automaticamente una scelta della persona. |
| [OR-Tools, CP-SAT](https://developers.google.com/optimization/cp/cp_solver) e [job shop](https://developers.google.com/optimization/scheduling/job_shop) | Modello intero, precedenze e risorse esclusive. Lo stato di fattibilità è distinto dall'ottimalità e dall'esito ignoto. | Usare il motore quando le scelte sono accoppiate. Esplicitare vincoli fuori modello e risultato certificabile. |
| [OR-Tools, sorgente flexible job shop](https://github.com/google/or-tools/blob/946a11922cac4faa5d2e2d22fcd9dad580dd5965/examples/python/flexible_job_shop_sat.py#L116-L169) | L’intervallo principale è legato a intervalli opzionali tramite una presenza, scelta esclusiva e non sovrapposizione per risorsa. | Il turno del laboratorio può essere un’alternativa esclusiva. Nell’esercizio divisibile più sedute devono invece poter contribuire alla medesima quantità. Copiare il vincolo di esclusività in quel caso distruggerebbe soluzioni valide. |

**Riscontro che cambia la scelta.** [Selettore condiviso](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/plan_candidate_solver.py#L1-L62) usa una griglia di 97 posizioni già filtrate e seleziona fino a tre indici vicini. L'esito riguarda le posizioni ammesse in ingresso. [Week solver del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/week_solver.py#L82-L111) ha un perimetro settimanale limitato. [La seconda ricerca](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/week_solver.py#L178-L202) cambia l’ordine dei criteri flessibili e confronta punteggi. [L’ottimizzazione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/week_solver.py#L277-L337) fissa progressivamente i livelli e termina con un controllo separato. Manteniamo il controllo, il budget e la gerarchia. Servono rappresentazione del residuo divisibile e diversità per conseguenze. Due opzioni con lo stesso punteggio possono offrire giorni diversi, importanti alla persona. Il nuovo profilo di anteprima non cambia retroattivamente il trattamento rigoroso dei timeout del candidato.

<a id="h14"></a>

## H14 · Coordinare le iniziative e rispettare l’attenzione

Base [R03](../41-architettura-ai-dante.md#r03), [occasioni](../41-architettura-ai-dante.md#iniziativa-canali), [studi 34](../34-proactive-assistants.md) e [35](../35-attention-and-control.md).

| Fonte | Cosa possiamo osservare | Scelta per Dante |
|---|---|---|
| [OpenAI Tasks](https://help.openai.com/en/articles/10291617-tasks-in-chatgpt), [Notion Custom Agents](https://www.notion.com/help/custom-agents) e [permessi](https://www.notion.com/help/custom-agents-sharing-and-permissions) | Attivazioni e accessi configurabili. Un'attività può dipendere da servizi collegati e autorizzazioni. | Innesco, facoltà di leggere, effetto e destinatario richiedono controlli distinti. Le guide pubbliche non documentano un protocollo transazionale da replicare. |
| [Google Calendar, focus time](https://support.google.com/calendar/answer/11190973?hl=en) | Una fascia dedicata può influire anche sulle interruzioni. | La quiete entra nell’arbitraggio comune. Non assumere che una sessione Dante abbia già mutato le impostazioni del dispositivo. |
| [Fitz e colleghi](https://www.sciencedirect.com/science/article/abs/pii/S0747563219302596) | Nel campione esaminato raggruppare le notifiche a cadenze diverse produce risultati diversi. | Offrire riepiloghi e controlli. Non adottare una frequenza universale né ritardare un avviso concordato per inserirlo in un riepilogo. |
| [Nahum-Shani e colleghi](https://pmc.ncbi.nlm.nih.gov/articles/PMC5364076/) | Il disegno distingue momenti decisionali, variabili contestuali, regole e opzioni di intervento. | Modellare il silenzio come risultato possibile. Si trasferisce lo schema decisionale, senza estrapolare effetti clinici o introdurre misurazioni personali aggiuntive. |
| [Firebase Cloud Messaging](https://firebase.google.com/docs/cloud-messaging/customize-messages/collapsible-message-types) | Un messaggio sostituibile ancora pendente può lasciare posto a uno successivo. | Adatto al segnale di sincronizzazione. La sostituzione del trasporto non offre una singola pubblicazione logica tra dispositivi. |
| [Prometheus Alertmanager, sorgente](https://github.com/prometheus/alertmanager/blob/448acfea2e7a9ac15e4b2d678a7e5e6e552e1700/notify/notify.go#L241-L271) | Per ciascuna integrazione il percorso compone attesa, deduplicazione, ritentativi e registrazione. | Separare tentativo da riscontro. Per Dante aggiungere prima una decisione sulla persona e sull’occasione. Deduplicare solo all’interno di ciascuna integrazione potrebbe lasciare una notifica e un avatar concorrenti. |

**Innesto.** [PublicationDecision](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/publication.py#L15-L84) rappresenta destinazione, superficie, verifica, attualità e controlli finali. C14 si appoggia a quelle responsabilità e aggiunge identità dell’occasione, accesso al budget e ciclo dei tentativi. Il gate di pubblicazione non certifica ricezione, lettura o esistenza del worker. La transazione del pannello resta la [specifica H05](../43-low-level-design/05-esecuzione.md#concorrenza).

## Costo di sostituzione

Cambiare dizionario o modello vettoriale richiede ricostruire indici ed eseguire una qualificazione mirata. Cambiare ordinatore richiede poter ricostruire cosa si poteva osservare e come le opzioni erano esposte. Cambiare solver impone di ricertificare traduzione e prove. Cambiare canale richiede preservare ricevute e volontà della persona anche durante la transizione. In tutti i casi mantenere le identità nel dominio riduce la migrazione. Non recupera una prova che il sistema non ha mai acquisito.
