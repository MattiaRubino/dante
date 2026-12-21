# 18 · Come le applicazioni trasformano il linguaggio in dati affidabili

21 dicembre 2026 · Studio comparativo esterno · Assistenti, applicazioni in produzione, protocolli e ricerca sperimentale

**Domanda.** Come si ottiene un dato utilizzabile quando una persona può dire qualunque cosa? «Prenotami un corso di fotografia», «ho una macchina fotografica» e «so sviluppare i negativi» hanno un argomento comune. La prima frase richiede un'operazione, la seconda descrive una situazione, la terza contiene un'autovalutazione. Una quarta, «se avessi una macchina fotografica», può contenere esattamente lo stesso oggetto senza affermare alcun possesso.

Questo studio riguarda i sistemi pubblicati da terzi. Distingue documentazione di API, resoconti di produzione, prototipi di ricerca e deduzioni comparative. Gli esempi in italiano sono ricostruzioni esplicative. Nessuno è presentato come trascrizione del traffico privato di un prodotto. I risultati numerici sono quelli degli autori. Nessuna classifica combina esperimenti incompatibili.

## 1. Le rappresentazioni che convivono negli assistenti

Un servizio può scambiare JSON in rete e usare internamente una sequenza di comandi, una tabella di parametri, un grafo o un insieme di ipotesi ordinate. Il contenitore visibile a uno sviluppatore non rivela il formato predetto dalla rete neurale. Il modo più semplice per distinguerli è seguire quale domanda risolve ogni rappresentazione.

| Rappresentazione | Domanda | Esempio ridotto | Sistema pubblico |
|---|---|---|---|
| Intento e parametri, detti slot | Quale servizio e con quali valori? | ricerca volo, destinazione Parigi | Alexa Conversations, Dialogflow CX |
| Stato del dialogo | Cosa vale ancora dopo le correzioni? | destinazione Parigi, nuova data, orario mancante | Google D3ST |
| Comandi incrementali | Che cosa cambia in questo turno? | cambia giorno, interrompi procedura | Rasa CALM |
| Riferimento risolto | A quale oggetto si riferisce «quello»? | secondo elemento visibile | Apple MARRS |
| Estrazione ancorata alla fonte | Dove lo ha detto? | frase letterale e intervallo di caratteri | Google LangExtract |
| Relazione | Chi possiede, conosce o preferisce cosa? | soggetto, relazione, oggetto | Microsoft Research, LangMem |
| Chiamata e risultato | Che cosa è stato richiesto e che cosa ha risposto il servizio? | identificatore della chiamata e dati di ritorno | API OpenAI, Gemini, Claude, MCP |
| Relazione temporale | Quando era vero e quando è stato appreso? | disponibilità terminata alla restituzione | Zep / Graphiti |

La distinzione decisiva è fra **spazio delle interpretazioni** e **spazio delle operazioni**. Il primo comprende praticamente qualunque concetto. Il secondo può essere piccolo e definito esplicitamente dall'applicazione. Un sistema può capire il nome di una macchina fotografica mai vista prima senza possedere una funzione specifica per quel modello.

## 2. Come gli assistenti risolvono il problema prima di produrre JSON

### Amazon Alexa Conversations · scegliere, puntare, controllare

Nel [resoconto tecnico di Amazon Science](https://www.amazon.science/blog/science-innovations-power-alexa-conversations-dialogue-management) il progettista dichiara API e modelli di risposta. Il sistema pubblicato distingue tre compiti.

1. Un riconoscitore di entità individua valori tipizzati durante i turni. La conversazione diventa anche un insieme di candidati selezionabili.
2. Un modello di previsione dell'azione sceglie se chiedere un dato, invocare un servizio o rispondere. Il suo vocabolario dipende dalle possibilità offerte dallo sviluppatore.
3. Un altro modello assegna gli argomenti selezionando valori compatibili già riconosciuti nel dialogo tramite un meccanismo di attenzione. Una verifica di consistenza intercetta, fra l'altro, parametri obbligatori assenti. Possono seguire più azioni nello stesso turno.

Esempio ricostruito. «Parto da Roma, vado a Madrid. Anzi, da Pisa». Le tre città sono tutte valori formalmente leciti. Riconoscere il tipo città risolve solo una parte. Occorre distinguere origine e destinazione, superare l'origine precedente e mantenere la destinazione. Puntare a valori del dialogo riduce il rischio di inventare una quarta città. Può comunque selezionare Madrid come origine.

Una seconda fonte, il [contratto Alexa Skills Kit](https://developer.amazon.com/en-US/docs/alexa/custom-skills/request-types-reference.html), mostra come questa famiglia di problemi si manifesta all'esterno. Lo stato del dialogo può essere COMPLETED anche quando l'utente ha risposto di no. La conferma dell'intento e quella dei singoli parametri hanno campi dedicati. Ecco un caso in cui tutti i campi necessari possono essere presenti e l'azione deve comunque fermarsi. Il contratto Skills Kit e la descrizione di Alexa Conversations documentano livelli diversi. Non descrivono necessariamente il motore attuale di Alexa+.

### Google · dal modulo conversazionale agli schemi descritti in linguaggio naturale

[Dialogflow CX](https://cloud.google.com/dialogflow/cx/docs/concept/parameter) conserva la distinzione tra espressione originale e valore risolto. Un valore può essere scritto nella sessione e riempire un parametro omonimo di una pagina. Campi obbligatori, richieste successive e gestori dei tentativi falliti fanno parte del flusso. Il [webhook](https://cloud.google.com/dialogflow/cx/docs/concept/webhook) collega la conversazione al servizio esterno.

Questo spiega due fenomeni apparentemente opposti. L'assistente può evitare di chiedere due volte la stessa informazione, ma due moduli che chiamano entrambi un campo «data» rischiano di riusare una data con significato diverso. È un problema di ambito dello stato, invisibile alla sintassi JSON.

Il filone [Schema-Guided Dialogue](https://arxiv.org/abs/1909.05855) studia la generalizzazione a servizi mai visti. In [D3ST](https://research.google/blog/simple-and-effective-zero-shot-task-oriented-dialogue/) il modello riceve descrizioni degli intenti e dei parametri insieme al dialogo. Gli indici assegnati ai campi variano, per limitare la memorizzazione di un'associazione fissa fra nome tecnico e significato. L'uscita identifica gli indici e i valori che costituiscono lo stato interpretato della conversazione. Si può cambiare catalogo senza chiedere al modello di conoscere in anticipo ogni identificatore proprietario.

[PRESTO](https://research.google/blog/presto-a-multilingual-dataset-for-parsing-realistic-task-oriented-dialogues/) mette sotto pressione questo passaggio con circa mezzo milione di conversazioni, sei lingue, esitazioni, revisioni, cambi di lingua, liste, contatti e note. L'italiano non figura tra le sei lingue. La presenza di un contatto in rubrica modifica l'interpretazione possibile senza cambiare una sola parola della richiesta. È un dataset di ricerca, non la documentazione del formato interno di Gemini.

### Apple · distinguere il riferimento dal comando

[MARRS](https://machinelearning.apple.com/research/marrs) separa il problema di risolvere riferimenti da quello di riscrivere la richiesta usando il contesto. Considera il dialogo, gli elementi sullo schermo e quelli attivi in background. Se un utente dice «mandala a Luca», un estrattore può riconoscere destinatario e azione senza sapere se «la» sia una foto, una posizione o una nota. Un identificatore scelto tra oggetti disponibili risolve una domanda che nessun vincolo sul tipo stringa può risolvere.

Sul piano delle API, [Foundation Models](https://developer.apple.com/videos/play/wwdc2025/286/) permette di descrivere tipi generabili e ricevere istantanee parziali durante lo streaming. La UI può disegnare ciò che è disponibile mentre altri campi restano incompleti. Questo esempio spiega come l'interfaccia possa lavorare con tipi applicativi senza concatenare manualmente frammenti di testo. È un'altra superficie pubblica, senza prova che Siri usi internamente proprio questa combinazione.

### Rasa CALM · un vero esempio di modello dedicato al linguaggio intermedio

Il [paper CALM](https://arxiv.org/abs/2402.12234), la [scheda del generatore specializzato](https://huggingface.co/rasa/command-generator-llama-3.1-8b-instruct/blob/main/README.md) e il [dataset](https://huggingface.co/datasets/rasa/command-generation-calm-v2/blob/main/README.md) rendono ispezionabile la distinzione fra linguaggio e procedura. La variante documentata del modello da 8 miliardi di parametri riceve cronologia e descrizione dei flussi. Produce tipicamente da uno a tre comandi, fra cui avvio, assegnazione di un parametro, annullamento, disambiguazione e passaggio a un operatore. Un interprete applicativo avanza il flusso.

Il beneficio è la possibilità di testare la modifica di stato separatamente dalla frase di risposta. Il prezzo è la dipendenza dal vocabolario di comandi e dalla qualità dei flussi. Il modello pubblicato è specializzato per i comandi e la scheda consultata lascia incompleti i risultati numerici. Non dimostra generalizzazione a ogni settore o lingua.

## 3. Che cosa fanno le piattaforme quando il linguaggio deve diventare un'operazione

### Shopify Sidekick · il risultato può essere il passaggio a un'interfaccia

Le [estensioni pubbliche di Sidekick](https://shopify.dev/docs/apps/build/sidekick/build-app-actions) associano un tipo di oggetto, un'azione e uno schema di input. Nell'elenco compare anche application/calendar-event con creazione e modifica. Per alcuni percorsi l'assistente apre una pagina dell'app. Per altri presenta un'estensione integrata. Un parametro della URL richiede una mappatura dichiarata nello schema. Il fatto che il modello conosca un valore non basta a farlo finire nella destinazione corretta.

Nel [resoconto di produzione](https://shopify.engineering/building-production-ready-agentic-systems) Shopify descrive anche la crescita delle interferenze fra strumenti simili e l'introduzione di istruzioni fornite quando servono, insieme ai dati dello strumento. Istruzioni contestuali possono dipendere dalla pagina, dalle funzionalità abilitate o dalla versione del modello. Lo schema descrive gli input possibili. Il contesto del passo aiuta a scegliere fra input leciti. La superficie applicativa completa l'operazione. Le soglie numeriche di strumenti descritte nell'articolo hanno valore aneddotico sul loro sistema.

### Microsoft Copilot Studio · chi decide ogni parametro

La [configurazione pubblica degli strumenti](https://learn.microsoft.com/en-us/microsoft-copilot-studio/advanced-plugin-actions) rende indipendenti diverse decisioni. Uno strumento può essere scelto dinamicamente oppure invocato solo da un flusso previsto. Un input può essere ricavato dalla conversazione o configurato a parte. A livello di parametro esistono tipo di entità, controlli aggiuntivi, tentativi e domande. La conferma prima di eseguire è una configurazione distinta. Dopo l'esecuzione si possono scegliere le variabili esposte e usare un testo generato o una risposta predefinita con variabili.

Questa granularità è importante. Un sistema può usare un modello per capire la richiesta, un valore fornito dalla sessione per identificare l'account, una domanda per sciogliere un'ambiguità e una ricevuta costruita dal servizio. Dall'esterno sembra una sola risposta di chat.

### Notion · schemi specifici dello spazio e simulazione

Nella [API di aggiornamento](https://developers.notion.com/reference/patch-page), per una pagina in una data source i nomi o gli identificatori delle proprietà devono corrispondere allo schema della sorgente. La [lettura della sorgente](https://developers.notion.com/reference/retrieve-a-data-source) consente di conoscerne la struttura. «Metti in completato» può quindi richiedere prima di distinguere una casella booleana da una proprietà di stato. Entrambe potrebbero avere la stessa etichetta visibile.

L'articolo [Inside Notion’s upgraded model router](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto) descrive Gymmy, ambienti isolati con codice applicativo, dati dello spazio e motore di ricerca. Notion confronta le esecuzioni partendo da copie dello stesso stato. Per valutazioni qualitative ha sperimentato confronti a coppie, più giudici e punteggi Elo dopo aver osservato rumore nei voti singoli. La prima fonte prova il vincolo dell'API. La seconda documenta il metodo di prova. Nessuna delle due svela il JSON privato usato a ogni turno da Notion Agent.

### Google Calendar · corretto quando interpretato, superato quando applicato

La [guida alle versioni delle risorse](https://developers.google.com/workspace/calendar/api/guides/version-resources) descrive un confronto tramite etag e If-Match. Se la versione è cambiata l'aggiornamento condizionale può fallire con 412. L'orario estratto poteva essere perfetto al momento della lettura e ormai incompatibile con un aggiornamento fatto da un collega. La [guida per gli utenti di Gemini](https://support.google.com/gemini/answer/15305236) mostra le funzioni di calendario disponibili. L'uso effettivo di questo specifico protocollo da parte di Gemini non è dimostrato da quelle pagine.

## 4. Cosa avviene durante la generazione

- **Istruzione testuale.** Il modello imita il formato mostrato. Il costo dipende anche dalle ripetizioni necessarie. Può aggiungere Markdown, omettere proprietà o seguire istruzioni presenti nel dato.
- **Modalità JSON.** Dove prevista, restringe la sintassi. Anche un oggetto vuoto può essere JSON valido. Un tipo MIME HTTP da solo non dà una garanzia sul testo generato.
- **Generazione vincolata.** Un'implementazione documentata da [OpenAI](https://openai.com/index/introducing-structured-outputs-in-the-api/) compila lo schema in una grammatica. A ogni passo il sistema verifica quali token possono continuare il prefisso. I token incompatibili vengono esclusi prima del campionamento. Un token può rappresentare più caratteri. Dopo l'apertura di una stringa il vincolo è diverso da quello dopo la chiusura dell'oggetto. Un enum può limitare i valori a tre scelte, ma tutte e tre possono essere sbagliate se manca l'opzione di astensione.
- **Chiamata di funzione.** Il modello propone uno strumento e argomenti. La scelta dello strumento, la conformità degli argomenti e il diritto di eseguirlo sono tre decisioni separate. Forzare sempre una chiamata può trasformare una domanda innocua in una proposta inutile. Lo stesso SDK può nascondere la fase di invocazione se configurato per l'esecuzione automatica.
- **Parsing e convalida esterni.** Il controllo locale rimane anche con generazione vincolata. La correzione automatica di JSON troncato può cambiare il significato, per esempio perdendo «tranne venerdì». Riparare la sintassi non recupera il testo mancante.

### Differenze operative da inserire nel confronto

| Superficie documentata | Meccanismo | Conseguenza tecnica |
|---|---|---|
| [OpenAI Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs) e [function calling](https://developers.openai.com/api/docs/guides/function-calling/) | Formato strutturato della risposta o parametri strict di una funzione. Responses e Chat Completions hanno involucri diversi | Configurare esplicitamente la modalità, oggetti chiusi e proprietà richieste nel profilo strict. Controllare completamento e rifiuto prima del parsing. Associare il risultato al call_id pertinente |
| [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output) e [function calling](https://ai.google.dev/gemini-api/docs/function-calling) | Schema per dati estratti e dichiarazioni di funzione per richieste di azione. La superficie documentata supporta un sottoinsieme | La guida consultata segnala allOf ignorato e oneOf trattato come anyOf in quel percorso. Evitare di delegare l'esclusività al provider. Testare separatamente endpoint, SDK e modello e preservare i metadati di continuazione richiesti |
| [Claude](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e [regole schema](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules) | Output JSON e strumenti strict. Compilazione e cache della grammatica | Misurare prima richiesta e riuso. Per il testo JSON controllare end_turn, rifiuto e max_tokens. Per gli strumenti verificare il blocco specifico. Controllare localmente anche la grafia degli enum. Evitare dati personali nei nomi, enum, esempi e descrizioni dello schema |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md), [Ollama](https://docs.ollama.com/capabilities/structured-outputs), [vLLM](https://docs.vllm.ai/en/latest/features/structured_outputs/) e [XGrammar](https://github.com/mlc-ai/xgrammar) | Grammatiche e profili JSON Schema con supporto dipendente dal motore | Possibile confronto locale senza addestramento. Verificare anche formato chat, tokenizer, quantizzazione, memoria e tempo al primo risultato. Nessuna stima di prestazioni su un dispositivo specifico senza prova |

### Cosa costa il vincolo e perché può cambiare il contenuto

[XGrammar](https://arxiv.org/abs/2411.15100) affronta il costo di esaminare il vocabolario a ogni passo. Distingue token il cui comportamento può essere precalcolato da token che dipendono dallo stato della grammatica durante la generazione. Ottimizzare questa operazione incide sulla velocità. Non migliora automaticamente la scelta fra due valori consentiti.

[Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047) studia un problema più sottile. Immaginiamo due prefissi quasi equiprobabili. Dopo il primo quasi tutti i completamenti sono validi, dopo il secondo pochissimi lo sono. Entrambi sono accettabili adesso. Filtrare solo i token illegali a questo passo non tiene conto della probabilità di completare correttamente ciascun ramo. Ne può risultare una distribuzione diversa da quella del modello condizionata alla validità dell'intera sequenza. Il lavoro propone di stimare anche le possibilità future. È una tecnica di ricerca, non una proprietà che si possa attribuire a qualunque API strict.

[Structure Tax](https://aclanthology.org/2026.aacl-long.209/) mostra sui compiti studiati che imporre la decisione all'inizio può peggiorare la risposta, specialmente per modelli piccoli. Un ordine che consente l'elaborazione prima della risposta riduce il problema nei loro esperimenti. Una deduzione da verificare separatamente è confrontare «categoria poi prova testuale» e «prova testuale poi categoria». Una prova testuale è osservabile nella fonte. Non serve accedere al ragionamento privato di un modello. Inoltre l'ordine di generazione può influire sulla previsione anche se, per il consumatore JSON, l'ordine delle proprietà di un oggetto non dovrebbe cambiare il significato.

## 5. Il viaggio completo di una chiamata

Esempio didattico con interfacce pubbliche. Una persona chiede «ci sono posti per due nel corso di sabato?». Il servizio pubblica il nome di una funzione di sola lettura, una descrizione e i tipi. Il modello richiede la funzione. Il client verifica i parametri, chiama un servizio, associa il risultato alla richiesta e, se serve, chiede al modello di spiegarlo. Il servizio potrebbe anche renderizzare direttamente il risultato.

~~~json
{
  "type": "function_call",
  "name": "check_availability",
  "call_id": "call_A",
  "arguments": "{\"course_ref\":\"C7\",\"seats\":2}"
}
~~~

~~~json
{
  "type": "function_call_output",
  "call_id": "call_A",
  "output": "{\"status\":\"available\",\"seats_left\":3,\"reserved\":false}"
}
~~~

Esempi ridotti in stile Responses. Il riferimento C7 si presume già risolto. Nella prima busta arguments è una stringa JSON da decodificare. Nella seconda il dato proviene dal servizio. Tre posti disponibili e zero prenotazioni effettuate sono compatibili. La frase «ho prenotato» sarebbe falsa anche con due buste formalmente impeccabili.

| Interfaccia | Come associa la richiesta al ritorno | Cosa osservare |
|---|---|---|
| [OpenAI Responses](https://developers.openai.com/api/docs/guides/function-calling/) | function_call seguito da function_call_output con call_id | Distinguere identificativo dell'elemento e della chiamata. Gli argomenti possono arrivare come stringa |
| [Gemini Interactions](https://ai.google.dev/gemini-api/docs/function-calling) | Passo function_call e passo function_result associato con call_id | Nella modalità senza stato si riportano anche i passi pertinenti del modello. Altre API Gemini hanno involucri diversi |
| [Claude Messages](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) | Blocco tool_use con id, blocco tool_result con tool_use_id nel messaggio successivo del client | Il ruolo di trasporto user può contenere l'esito di un programma. Non è automaticamente un'affermazione della persona |
| [MCP 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) | Il client invoca tools/call tramite JSON-RPC. Lo strumento può dichiarare inputSchema e outputSchema e restituire structuredContent | Il risultato strutturato del server esiste anche senza generazione vincolata. La copia testuale per compatibilità non è una seconda fonte indipendente |

Un identificativo di correlazione consente di ricongiungere risultati paralleli arrivati fuori ordine. L'idempotenza richiede invece che ripetere una richiesta produca l'effetto previsto senza duplicazioni. L'autorizzazione riguarda il diritto di eseguire quell'azione. La versione della risorsa riguarda lo stato sul quale si agisce. Sono garanzie indipendenti. Una ricevuta di prenotazione perduta è un problema di riconciliazione col servizio. Ripetere l'estrazione linguistica non stabilisce se sia già avvenuto l'addebito.

### Cosa rompe il contratto dopo la generazione

- Una risposta valida come frammento di testo può essere incompleta secondo il motivo di fine. Una risposta interrotta dopo la prima di due operazioni non dà certezza sulla seconda.
- Il [parser JSON standard Python](https://docs.python.org/3/library/json.html) conserva di default l'ultima occorrenza di un nome duplicato. Un validatore che riceve il dizionario può aver già perso l'informazione del conflitto. Anche le conversioni permissive richiedono attenzione. [Pydantic](https://docs.pydantic.dev/latest/concepts/strict_mode/) documenta differenze tra input JSON e oggetti Python persino in modalità strict.
- [Pydantic AI](https://ai.pydantic.dev/output/) espone tre meccanismi distinti, risultato tramite strumento, formato nativo e formato richiesto nel prompt. Un'identica classe del linguaggio applicativo può quindi nascondere percorsi con garanzie differenti.
- [Anthropic](https://www.anthropic.com/research/writing-tools-for-agents) spiega come restringere il contenuto restituito dagli strumenti e rendere utili gli errori. «Data assente» può consentire una domanda precisa. Un errore di accesso non equivale a «nessun corso disponibile».
- [OWASP](https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/) analizza il rischio di usare output generati in interpreti successivi. Una stringa valida per JSON può essere pericolosa se interpretata come markup, istruzione o query. Anche il testo importato tramite uno strumento resta contenuto di provenienza esterna.

## 6. Dove le grandi aziende controllano l'esattezza dei valori

### Uber · il controllo incrociato con un sistema esistente

[TextSense](https://www.uber.com/us/en/blog/advancing-invoice-document-processing-using-genai/) mostra il passaggio da documenti eterogenei a campi e righe di fatture. Uber segnala un problema che la sola validazione dello schema non vedeva. I modelli specializzati sperimentati potevano estrarre bene la prima riga e degradare dalla seconda in poi. Il confronto con GPT-4 ha evidenziato la differenza tra accuratezza dell'intestazione e accuratezza delle righe. È una distinzione importante in tutte le estrazioni contenenti elenchi.

La soluzione descritta estrae i dati, applica logica aziendale dopo la previsione, controlla rispetto a dati o regole esistenti, arricchisce e passa alla revisione umana. Uber riporta circa il 90% di accuratezza complessiva e il 70% di riduzione del tempo medio di gestione. Il secondo risultato misura il processo assistito. Non equivale al 70% di documenti eseguiti senza supervisione. L'automazione completa di certi casi compare fra gli sviluppi futuri dell'articolo.

### Amazon Catalog · il disaccordo come indicatore di rischio

Il [team Catalog](https://aws.amazon.com/blogs/machine-learning/how-the-amazon-com-catalog-team-built-self-learning-generative-ai-at-scale-with-amazon-bedrock/) distingue generatori ed esaminatori. I primi estraggono attributi, i secondi cercano problemi nelle estrazioni. I casi controversi ricevono un'analisi più costosa. Entrano anche segnali successivi come correzioni dei venditori e resi o recensioni dei clienti. Il supervisore cerca schemi ricorrenti e gli insegnamenti vengono riutilizzati nelle istruzioni dei modelli.

Gli autori osservano che il disaccordo intermedio è stato particolarmente informativo. Se tutti litigano su quasi ogni attributo, il sistema di base può essere inadatto. Se il disaccordo è rarissimo, si possono trovare rumore o limiti difficili da correggere. L'accordo fra modelli con lo stesso errore resta possibile. La descrizione AWS distingue esplicitamente l'architettura illustrativa dai dettagli interni della produzione. Il titolo di un prodotto, inoltre, è un compito generativo diverso dall'estrazione esatta di una misura.

### OpenAI · verificare una risposta eseguendo una rappresentazione alternativa

L'[agente dati interno](https://openai.com/index/inside-our-in-house-data-agent/) opera su domande analitiche. Uno schema di tabella spiega tipi e colonne, ma può non dire quale filtro definisca una metrica. Il sistema usa anche informazioni provenienti dal codice e dal contesto organizzativo. Se un'analisi restituisce zero righe, può riesaminare join e filtri. Un risultato vuoto non prova da solo né errore né assenza.

Nella valutazione, una domanda è associata a una query di riferimento scritta manualmente. Il sistema esegue la query prodotta e confronta dati e query con il riferimento, usando anche un valutatore. Due query testualmente diverse possono restituire la stessa risposta. Viceversa una query valida può produrre il dato sbagliato. Una sola coincidenza sul database di prova resta una prova limitata se mancano dati capaci di distinguere le due interpretazioni.

Questo caso collega direttamente azioni e memoria. L'articolo descrive una correzione su come riconoscere un esperimento mediante un filtro specifico e la possibilità di chiedere di salvare l'insegnamento. È una testimonianza sull'agente aziendale descritto. Non rivela l'implementazione della memoria di ChatGPT.

## 7. Come si rappresentano milioni di possibili informazioni personali

### Prima separazione · menzione, relazione e valore aperto

Nel lavoro di [Microsoft Research](https://www.microsoft.com/en-us/research/publication/personal-knowledge-graph-population-from-user-utterances-in-conversational-understanding/) la costruzione del grafo personale passa da tre decisioni. Determinare se l'enunciato contiene una dichiarazione personale, riconoscere la relazione, estrarne gli argomenti. La ricerca usa esempi ottenuti a partire da relazioni note e testi contenenti le entità. Il repertorio delle relazioni è predefinito. Il nome della persona che riempie la relazione può variare liberamente.

[CHARM, Max Planck Institute](https://www.mpi-inf.mpg.de/departments/databases-and-information-systems/research/pkb) studia valori di attributi mai osservati in addestramento tramite parole chiave e recupero di documenti. È importante distinguere un nuovo **valore** da una nuova **relazione**. Riconoscere una professione rara fra valori aperti non equivale a imparare un nuovo tipo di rapporto tra persone.

| Rappresentazione | Come assorbe la varietà | Cosa diventa difficile |
|---|---|---|
| Campi chiusi, valori aperti | Nuovi nomi di strumenti, persone o tecniche | Esprimere relazioni impreviste o condizioni |
| Frasi autonome | Conservano dettagli senza tassonomia completa | Confrontare, deduplicare e ricostruire lo stato attuale |
| Triple con relazioni controllate | Collegano più persone, oggetti e abilità | Rappresentare supposizioni, eccezioni e tempi senza qualificatori |
| Relazioni testuali aperte | Accolgono concetti nuovi | «Possiede», «ha a disposizione» e «usa» possono essere fusi impropriamente |
| Raccolta di episodi più indice derivato | Permette di riesaminare l'origine e collegare aggiornamenti | Costo, cancellazione e coerenza delle rappresentazioni derivate |

### Seconda separazione · testo originale e significato attribuito

[LangExtract](https://developers.googleblog.com/introducing-langextract-a-gemini-powered-information-extraction-library/) usa esempi di estrazione, allineamento al testo, segmenti più piccoli, parallelismo e passaggi multipli. Nel [repository](https://github.com/google/langextract) è visibile l'importanza di esempi letterali coerenti con la fonte. La tracciabilità permette di rivedere il tratto pertinente. Se il testo contenesse «non ho mai detto che possiedo una Nikon», la sottostringa «possiedo una Nikon» sarebbe perfettamente localizzabile e semanticamente fuorviante. Gli operatori che cambiano il significato possono stare fuori dal tratto selezionato.

Ecco un confronto costruito per distinguere i problemi. Le interpretazioni sono possibili letture prudenti, non output misurati di un prodotto.

| Enunciato | Informazione sostenuta | Errore invisibile a uno schema di tipi |
|---|---|---|
| Ho una macchina fotografica | La persona dichiara di averne una | Convertire la disponibilità in proprietà legale o dedurre una marca |
| Ce l'ho fino a venerdì, è di Luca | Disponibilità limitata, proprietario dichiarato Luca | Creare un secondo oggetto senza risolvere «la» o dedurre una data senza riferimento |
| Vorrei una macchina fotografica | Desiderio | Aggiungerla all'inventario |
| Mio fratello sa usare Lightroom | Abilità attribuita a terzi | Arricchire il profilo del parlante |
| So usare Lightroom, ma solo per ritagliare | Competenza dichiarata e circoscritta | Assegnare un livello avanzato |
| Conosco Marco e conosco il francese | Relazione personale e conoscenza linguistica | Usare la stessa relazione per ogni «conosco» |
| Ho restituito la fotocamera ieri | Termine dichiarato di un rapporto con un oggetto | Cancellare ogni fotocamera o ogni competenza fotografica |
| Non ricordarlo | Istruzione sulla gestione del dato | Estrarre la frase come nuova preferenza permanente |

### Terza separazione · cosa scrivere subito e cosa decidere alla lettura

**Mem0 è un confronto particolarmente istruttivo perché lo stesso progetto ha cambiato approccio.** Nel [paper del 2025](https://arxiv.org/html/2504.19413v1) una fase estrae candidati. Una seconda confronta il candidato con memorie simili recuperate e sceglie, tramite strumento, fra inserimento, integrazione, rimozione e nessuna modifica. L'errore nel recupero iniziale può quindi produrre una duplicazione o una revisione sbagliata.

Le guide di migrazione [Platform v2 → v3](https://github.com/mem0ai/mem0/blob/main/docs/migration/platform-v2-to-v3.mdx) e [OSS v2 → v3](https://github.com/mem0ai/mem0/blob/main/docs/migration/oss-v2-to-v3.mdx) documentano invece estrazione in un passaggio con sole aggiunte. Il cambiamento viene rappresentato da una nuova informazione e il recupero deve privilegiare quella pertinente e attuale. Le due distribuzioni differiscono nelle funzioni di gestione del grafo. La regola di sola aggiunta riguarda l'estrattore automatico. Non stabilisce cosa accada a una richiesta esplicita di cancellazione. Le guide su main sono fonti mobili.

**Zep / Graphiti** nel [paper originale](https://arxiv.org/html/2501.13956v1) estrae entità da episodi, cerca possibili corrispondenze con ricerca testuale e vettoriale, risolve identità e deduplica relazioni. Le scritture usano query predefinite. Per i fatti distingue due assi temporali, quando sono validi nel mondo e quando il sistema li ha acquisiti o superati. Una nuova affermazione può chiudere un intervallo precedente in caso di contraddizione temporale. L'identificazione della contraddizione rimane fallibile.

Esempio. Il 15 maggio una persona comunica di aver restituito la macchina il 10. Alla domanda «il 12 l'avevo ancora?» l'informazione disponibile oggi indica di no. Alla domanda «il 12 il servizio sapeva già che l'avevo restituita?» la risposta può essere no per un motivo diverso. Se il sistema conserva un solo timestamp perde una delle due risposte. Se la persona possiede anche un secondo apparecchio, prima serve risolvere l'identità dell'oggetto.

[LangMem](https://langchain-ai.github.io/langmem/guides/extract_semantic_memories/) documenta infine la differenza fra una collezione di ricordi e un profilo singolo. Il profilo facilita la lettura compatta, la collezione consente riferimenti e revisioni più granulari. La [documentazione utente di ChatGPT](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) avverte che un riepilogo può non rappresentare ogni dettaglio o fonte. Anche [Gemini](https://support.google.com/gemini/answer/16598469) descrive personalizzazione da chat passate. Questi comportamenti esterni non dimostrano l'uso interno di triple, database vettoriali o di una delle librerie citate.

## 8. Come si misura il successo senza scambiare la forma per la sostanza

### Tre risultati che sembrano contraddirsi

1. [OpenAI, introduzione degli Structured Outputs](https://openai.com/index/introducing-structured-outputs-in-the-api/). Sul proprio test di aderenza agli schemi l'azienda riportò il 100% con la configurazione strict valutata. La [documentazione operativa](https://platform.openai.com/docs/guides/structured-outputs) distingue risposte completate, rifiuti, errori e interruzioni. La percentuale non è una stima della verità delle informazioni estratte.
2. [JSONSchemaBench](https://arxiv.org/abs/2501.10868) confronta sei sistemi su circa diecimila schemi reali e sulla suite ufficiale JSON Schema. Separa copertura delle funzionalità, efficienza e qualità del risultato. Un motore che accetta soltanto un sottoinsieme semplice può ottenere ottimi numeri sui casi ammessi. Per il confronto serve conoscere anche gli schemi esclusi.
3. [ExtractBench, versione 1, tabelle 5 e 8](https://arxiv.org/html/2602.12247v1) valuta 35 documenti PDF e sei modelli. Nel gruppo sportivo 27 tentativi su 30 producono JSON conforme, ma solo 45 delle 360 valutazioni di campo passano. Le discrepanze negli array annidati penalizzano gruppi di dati anche quando molti valori elementari sono giusti. Il 12,5% si riferisce ai controlli definiti dagli autori. Non vuol dire che l'87,5% dei singoli numeri sia inventato.

Nel terzo studio, fra tutte le categorie, 107/210 tentativi nel confronto basato su prompt e 77/210 in quello con API strutturate hanno prodotto un risultato valido secondo la procedura degli autori. I sette documenti finanziari con uno schema da 369 campi pesano per circa l'84% delle valutazioni di campo complessive e nessun modello valutato completa validamente quel gruppo. Il risultato aggregato dipende fortemente dal peso assegnato alla complessità. Non consente di concludere che un prompt libero vinca su una chiamata di calendario con tre parametri. Il benchmark include il viaggio completo da PDF a risposta e usa un denominatore diverso dal test di conformità del fornitore.

### Quali controlli rispondono a quali dubbi

| Oggetto | Misura utile | Perché una misura più semplice inganna |
|---|---|---|
| Canale | Tentativi totali distinti da rifiutati, interrotti, errori e completati | L'accuratezza sui soli completati nasconde la disponibilità |
| Schema | Schemi supportati rispetto ai proposti e risposte valide rispetto ai tentativi | Accettare la richiesta HTTP non dimostra l'applicazione di ogni vincolo |
| Valore | Identificatori esatti, quantità normalizzate per unità, tolleranze dichiarate, equivalenza di testo | Lo stesso confronto per nomi e importi produce errori diversi |
| Collezione | Allineamento degli elementi per identità, precisione, richiamo, duplicati e ordine dove significativo | Due liste con gli stessi nomi possono associare le quantità alle persone sbagliate |
| Estrazione personale | Attribuzione al soggetto, relazione, polarità, validità temporale e supporto della fonte | Il riconoscimento del sostantivo può riuscire anche in una negazione |
| Astensione | Errori sui casi accettati insieme alla frazione coperta e alle domande inutili | Rifiutare tutto rende artificialmente basso il numero di errori operativi |
| Strumento | Scelta, argomenti, omissioni, chiamate superflue e ordine se necessario | Una risposta cortese può coprire un'azione sbagliata |
| Risultato | Stato finale, effetti collaterali, coerenza della ricevuta e ripetibilità | La stessa frase può seguire un successo, una simulazione o un fallimento |
| Costi | Tempo e costo per compito corretto, inclusi tentativi extra e revisione umana | Una singola inferenza economica può generare molto lavoro a valle |

Il [Berkeley Function Calling Leaderboard](https://openreview.net/attachment?id=2GmDdhBdDk&name=pdf) tratta anche dialoghi con più turni. [Apple Evaluations](https://developer.apple.com/documentation/Evaluations/evaluating-tool-calling-behavior) documenta il confronto di chiamate, traiettorie e argomenti. [τ-bench](https://arxiv.org/abs/2406.12045) confronta lo stato finale del database con l'obiettivo annotato e misura la capacità di riuscire ripetutamente. Riuscire almeno una volta in cinque prove e riuscire in tutte e cinque sono criteri diversi. Il secondo espone l'instabilità di un assistente che modifica dati.

[CONSTRUCT](https://arxiv.org/abs/2603.18014) studia la stima di affidabilità per intero risultato e per campo, anche su API senza probabilità dei token. L'obiettivo è concentrare la revisione sulle zone a rischio. Il lavoro sperimentale non fornisce una soglia universale. Il disaccordo fra estrattori, un punteggio di rischio e la verifica su un registro autorevole portano evidenze di forza diversa.

## 9. Sintesi comparativa e confine con lo studio della memoria

I sistemi analizzati collocano il lavoro in punti diversi. Alexa pubblica la scelta fra valori già riconosciuti. Rasa restringe le trasformazioni descrivibili dal modello. I provider vincolano la generazione. Shopify consegna parte del processo a superfici applicative. Uber confronta il dato estratto con regole, archivi e persone. Amazon Catalog investe di più sui disaccordi. Notion e l'agente dati di OpenAI verificano il comportamento attraverso esecuzioni osservabili. Mem0 e Graphiti divergono sul momento in cui risolvere i cambiamenti.

Ci sono almeno tre significati distinti di «corretto» per una dichiarazione personale. La trascrizione può essere fedele. L'interpretazione può essere coerente con quello che la persona intendeva. L'informazione può essere ancora vera oggi. Ciascun livello può fallire anche se il precedente ha funzionato.

La frontiera verso la memoria emerge quando l'assistente deve scegliere fra conservare la frase, una relazione, un aggiornamento dello stato corrente oppure una regola utile in futuro. La ricerca successiva può tenere distinte quattro domande.

- **Origine.** Come distinguere una frase dell'utente, una citazione, una deduzione e un risultato restituito da un servizio?
- **Identità e tempo.** Come riconoscere che due frasi si riferiscono alla stessa macchina e distinguere una rettifica da un cambiamento reale?
- **Persistenza.** Quando è opportuno riusare l'informazione oltre il dialogo, con quali controlli e come si propaga una rimozione alle copie derivate?
- **Recupero.** Come verificare che una risposta futura usi il fatto pertinente e aggiornato senza riproporre una versione superata?

La conclusione comune riguarda il confine delle prove. Uno schema dimostra certe proprietà del messaggio. Una fonte dimostra da dove viene il contenuto. Una verifica sul servizio dimostra un esito. Nessuna delle tre sostituisce le altre.
