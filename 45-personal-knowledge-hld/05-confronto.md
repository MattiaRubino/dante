# 45.5 · Come altri sistemi trattano fonti, correzioni e storico

[Architettura](04-tre-ingressi.md) · [Confronti precedenti](03-riscontri.md) · [Contratti di ingresso](../46-personal-knowledge-lld/04-acquisizione.md)

Ricerca documentale del 23 dicembre 2026. Le fonti distinguono comportamenti di prodotto, contratti pubblici di API, implementazioni aperte e letteratura. Non si presume di conoscere lo schema privato dei servizi. Per ogni confronto segue la decisione proposta per Dante e il punto in cui l’analogia smette di essere utile.

## 1. Come ricevere più registrazioni della stessa cosa

**Apple Salute.** [Gestione e priorità delle fonti](https://support.apple.com/en-us/108779) documenta sorgenti consultabili per tipo di dato, con un ordine predefinito che privilegia l’inserimento manuale e con possibilità di modificare le priorità. Per Dante è utile mostrare quale origine ha determinato un risultato. Un ordine globale «manuale prima di tutto» sarebbe fragile. Se la persona scrive «circa un’ora» e una sessione registra 48 minuti attivi su 60 trascorsi, entrambe le rappresentazioni possono essere coerenti.

**Android Health Connect.** Il contratto di [scrittura](https://developer.android.com/health-and-fitness/health-connect/write-data) supporta identificatore assegnato dall’app e versione per gli aggiornamenti. La [lettura aggregata](https://developer.android.com/health-and-fitness/health-connect/aggregate-data) documenta deduplicazione per attività e sonno con priorità dell’utente. Il perimetro è limitato e distingue letture aggregate e contributi delle singole app. L’esempio di [sincronizzazione](https://developer.android.com/health-and-fitness/health-connect/sync-data) filtra anche l’origine della propria applicazione. In Dante occorre gestire tre problemi distinti.

- Consegna della stessa operazione due volte. Risolvere nella transazione con ricevuta e impronta.
- Stessa rilevazione raggiunta da più viste. Risolvere con radice comune e versione fornita dal proprietario.
- Due registrazioni indipendenti che forse raccontano lo stesso episodio. Non si risolve con la chiave del messaggio. Occorre una decisione sulla popolazione conteggiata e sulla sovrapposizione.

**Scelta.** Conservare entrambe le testimonianze ammissibili se discordano. Scegliere per domanda e per dimensione. Mostrare l’atto correttivo esplicito quando presente. Lasciare aperta l’incertezza quando manca identità. Un sistema che scarta l’ultimo dato simile perde due ripetizioni autentiche dello stesso esercizio.

## 2. Come passare da strumenti configurabili a dati affidabili

**Notion.** Le [proprietà dei database](https://www.notion.com/help/database-properties) distinguono, tra l’altro, stato e selezione multipla. Le [relazioni e aggregazioni](https://www.notion.com/help/relations-and-rollups) collegano elementi e calcolano valori a partire dalle relazioni. Questo consente di separare l’oggetto da quanto ne mostra una vista. Per Dante una riga di un elenco può essere lo stesso libro in due viste. La possibilità di calcolare una somma non garantisce che una somma sia significativa.

La documentazione degli [eventi Notion](https://developers.notion.com/reference/webhooks-events-delivery) tratta la notifica come segnale per acquisire contenuto aggiornato e descrive il raggruppamento di modifiche frequenti. Per Dante una notifica sullo stato corrente può essere accorpata se serve soltanto a invalidare una cache. Una sequenza di movimenti di magazzino deve invece rimanere ricostruibile nel registro del proprietario, anche quando il destinatario riceve un unico avviso.

**ODK Central.** Le [Submission](https://docs.getodk.org/central-submissions/) mantengono una storia di revisioni e azioni. Gli aggiornamenti delle [Entity](https://docs.getodk.org/central-entities/) provenienti da compilazioni concorrenti possono generare conflitti. Per alcune importazioni il comportamento differisce. Questo distingue il modulo compilato dal soggetto aggiornato. In Dante una Scheda svolta conserva la sua versione, mentre l’oggetto «esercizio» rimane modificabile. Modificare la definizione di oggi non deve reinterpretare i risultati storici. Ogni ingresso, compreso un eventuale import futuro, deve dimostrare la stessa protezione della versione.

**Home Assistant e OpenTelemetry.** [Le entità sensore](https://developers.home-assistant.io/docs/core/entity/sensor/) dichiarano la classe dello stato e informazioni di reset. Il [modello delle metriche](https://opentelemetry.io/docs/specs/otel/metrics/data-model/) distingue variazione per intervallo e cumulato, con problemi di sovrapposizione e riavvio. Dante può riusare i concetti di natura della misura, intervallo e serie. Non serve spedire misure personali all’infrastruttura di telemetria. Per una lettura «contatore 90, ora 4» serve sapere se si è azzerato, è stato rettificato o è un altro contatore.

**UCUM.** [Il sistema di codifica delle unità](https://ucum.org/ucum) offre un lessico per le quantità fisiche. Il dominio storico di Dante rende necessario anche un significato. Due valori in secondi possono rappresentare pausa e attività. Una scala di fatica da 1 a 5 è ordinata, non intercambiabile con cinque ripetizioni. Proposta iniziale di dizionario chiuso di unità con mapping verificato, senza imporre a ogni strumento un interprete completo di espressioni di unità.

## 3. Come distinguere esercizio, conoscenza e apprendimento

**Anki.** La [cronologia di una carta](https://docs.ankiweb.net/stats.html) espone revisioni e valutazioni, mentre le [opzioni del pianificatore](https://docs.ankiweb.net/deck-options.html) descrivono strategie di programmazione. Il punto utile è che il comportamento osservato e il calcolo della prossima opportunità rimangono distinguibili. Per Dante 30 ripassi non equivalgono a 30 concetti appresi. Una ripetizione può essere utile senza costituire una nuova abilità.

**xAPI.** La [specifica storica ADL](https://github.com/adlnet/xAPI-Spec/blob/master/xAPI-Data.md) descrive dichiarazioni di esperienze e il meccanismo per renderle non valide conservando la traccia. Riprendere il riferimento alla dichiarazione rettificata. Non assumere che la sola invalidazione soddisfi una richiesta di cancellazione. Le copie e i dati ritirati seguono K09. Non si propone di introdurre un Learning Record Store.

**W3C PROV.** [Entità, attività, agenti e derivazioni](https://www.w3.org/TR/prov-dm/) aiutano a distinguere chi compila un modulo dalla persona descritta e dal processo che calcola un indicatore. Il costo di una rappresentazione completa per ogni rendering non è giustificato. Conservare il minimo sufficiente per ricostruire decisioni, invalidare risultati ed evitare doppi conteggi.

## 4. Come integrare testo libero e memoria

| Sistema | Evidenza | Parte che riprendiamo | Limite per Dante |
|---|---|---|---|
| [ChatGPT](https://help.openai.com/en/articles/8590148-memory-faq) | Memoria e cronologia hanno controlli ed effetti distinti | Spiegare cosa resta dopo disattivazione o cancellazione | Conservare i controlli del candidato determinati in H09. Nessuna equivalenza fra prodotti |
| [Mem0](https://docs.mem0.ai/core-concepts/memory-operations/add) | La modalità di aggiunta distingue estrazione e memorizzazione diretta. La documentazione avverte del rischio di doppioni fra modalità | Separare ingresso diretto e proposta estratta, con identità comune dell’origine | Non inserire testo grezzo e poi promuoverlo come prova indipendente |
| [Graphiti](https://github.com/getzep/graphiti) | Il progetto descrive una rappresentazione temporale e invalidazioni delle relazioni | Ricostruire cosa valeva e cosa risultava noto al momento della decisione | Una contraddizione apparente può indicare condizioni diverse. Il dominio risolve il conflitto |
| [LongMemEval](https://arxiv.org/abs/2410.10813) | Estrazione, ragionamento fra sessioni e nel tempo, aggiornamenti e astensione | Misurare separatamente le cinque capacità | Un buon punteggio conversazionale non misura autorizzazioni, effetti o cancellazioni |
| [LoCoMo](https://arxiv.org/abs/2402.17753) | Valutazione della memoria in conversazioni estese | Costruire storie distribuite tra turni distanti | In Dante aggiungere revisioni delle fonti strutturate senza nuovi messaggi |

**Conseguenza pratica.** Un campo tipizzato e autorizzato può essere acquisito senza un LLM e senza tradurlo prima in prosa. Per la chat usare la regia esistente e chiedere un’estrazione solo dove necessaria. Valutare il modello sul significato, sulle prove e sugli effetti evitati. Nessun motore di memoria esterno ottiene autorità su regole, osservazioni o comandi di dominio.

## 5. Consegna, perdita di aggiornamenti e ricostruzione

- [Google Calendar, sincronizzazione incrementale](https://developers.google.com/workspace/calendar/api/guides/sync) richiede di completare le pagine prima di adottare il token finale e di gestire le cancellazioni. Un token invalidato può richiedere una risincronizzazione completa. In Dante si ricostruisce la vista interessata dalle fonti correnti autorizzate. Non si cancella l’archivio nativo.
- [AWS, transactional outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) affronta la doppia scrittura fra database e consegna, incluso il rischio di duplicati. [Google Pub/Sub](https://docs.cloud.google.com/pubsub/docs/ordering) mostra perché anche con ordinamento bisogna prevedere riconsegne. Per Dante usare inizialmente una transazione del proprietario e consegna idempotente dove serve. Nessun requisito di broker o infrastruttura cloud.
- PostgreSQL documenta [vincoli e chiavi composte](https://www.postgresql.org/docs/18/ddl-constraints.html) e [atomicità di INSERT con ON CONFLICT DO UPDATE](https://www.postgresql.org/docs/18/sql-insert.html). Un upsert incondizionato può essere atomico e insieme semanticamente errato, ad esempio quando un retry con contenuto diverso sovrascrive una correzione. Il confronto della revisione e dell’intento resta esplicito.

## 6. Alternative rimaste dopo il confronto

| Opzione | Quando conviene | Decisione per il primo progetto |
|---|---|---|
| Leggere dai proprietari a ogni richiesta | Dati pochi, aggiornati, con una versione verificabile | Prima scelta per valori correnti e controlli, misurare latenza e lock |
| Proiezioni incrementali nel database | Storico esteso, aggregati costosi, necessità di invalidazione inversa | Aggiungere solo ai lettori che lo giustificano. Mai risposta attuale da una generazione superata |
| Registro distribuito di eventi | Più consumatori indipendenti o volumi misurati oltre le capacità locali | Rinviato. Conservare contratti compatibili con riconsegna e ripartenza |
| Indicizzazione semantica o grafo | Richiamo di descrizioni non risolvibili con tipi e ricerca lessicale | Solo come indice derivato e sotto gli stessi permessi. Nessun calcolo di totali per somiglianza |
| Copia di tutti i campi in un profilo globale | Lettura semplice per il consumatore | Esclusa. Contrasta col modello D e moltiplica punti di rettifica, ritiro e classificazione |

Resta da misurare se un indice incrementale migliora davvero il tempo di risposta per le domande scelte. Non richiedono un esperimento la distinzione tra obiettivo e risultato, il divieto di contare le copie e la necessità di rispettare una revoca.
