# 48.2 · Quali scelte reggono al confronto esterno

[Indice](README.md) · [Dante](01-dante.md) · [Modelli](03-modelli.md)

Una descrizione di prodotto prova ciò che l'autore dichiara per quel prodotto. Una pubblicazione tecnica può spiegare un meccanismo. Una libreria rende una soluzione ispezionabile. Nessuna delle tre sostituisce una misura sul carico di Dante. I collegamenti puntano alle fonti consultate il 27 dicembre 2026.

## 1. Tre modi diversi di ottenere valore da un modello piccolo

### Notion · prima misurare la funzione, poi scegliere il modello

Notion descrive [modelli specializzati per compilare campi](https://www.notion.com/blog/speed-structure-and-smarts-the-notion-ai-way). Sul compito ripetitivo di compilazione dichiara una latenza dimezzata con qualità migliore. Il caso interessa Dante per il rapporto tra volume, struttura dell'uscita e ripetibilità. Una frase che contiene revoca, destinatario e condizione introduce dipendenze assenti in molti campi singoli. Non emerge da questa fonte una ricetta di pesi e dataset che si possa replicare integralmente.

Nel successivo [studio su Auto](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto) Notion ricrea ambienti isolati con applicazione, ricerca e database. Confronta risposte a coppie, calibra la valutazione individuale e riporta su migliaia di compiti simulati circa il 90% della prestazione dei modelli di punta a un costo medio inferiore di circa il 90%. La metrica aggregata non è la percentuale di azioni corrette. Il risultato non fissa un obiettivo di risparmio per Dante.

**Trasferimento.** Simulare lo stato iniziale e controllare il risultato finale. Se il modello scrive «Ho spostato solo quella di giovedì» ma sono cambiate tre occorrenze, il giudizio testuale conta zero per l'esito operativo. Un giudice linguistico può valutare tono, chiarezza e utilità dopo i controlli di stato. Usare esempi sintetici autorizzati.

### OpenAI e Indeed · il vantaggio può essere nel prompt

[Indeed](https://openai.com/index/indeed/) descrive un compito delimitato di spiegazione dell'abbinamento fra persona e offerta. Il gruppo ha usato esempi nel prompt, indicazioni sui contenuti, annotazione e aumento dei dati con GPT-4. Riferisce risultati simili con un modello minore e il 60% di token in meno. Una [seconda pubblicazione OpenAI](https://openai.com/index/introducing-improvements-to-the-fine-tuning-api-and-expanding-our-custom-models-program/) riporta l'80% in meno nei token del prompt. Le due dichiarazioni hanno descrizioni e denominatori diversi. Non si sommano né si scelgono in base a quella più conveniente.

**Trasferimento.** Prima di addestrare misurare token fissi di istruzioni, schema, esempi, dati variabili, cronologia e risposta. Se la parte dominante è la cronologia, il fine-tuning sulle istruzioni agisce su una voce secondaria. Se lo schema è imposto dal protocollo, resta necessario anche dopo l'addestramento. L'esempio documenta una collaborazione con un fornitore e non dimostra l'economia di un server proprio.

### Shopify · localizzare il lavoro ripetuto e costoso

[Sidekick](https://shopify.engineering/open-model-task-experts) delega a uno specialista il lavoro intenso di lettura dello schema, ricerca di documentazione e composizione di query GraphQL. Per quel lavoro Shopify riporta circa 40 token letti per token prodotto e descrive la scelta di Nemotron 3.5 Lightning, 30 miliardi di parametri totali e circa 3 attivi per token. La selezione avviene nel contesto operativo dello specialista.

**Trasferimento.** Per Dante il possibile equivalente è tradurre un'intenzione in una proposta stretta e ripetibile. L'equivalenza si ferma prima dell'accesso ai dati. Una domanda sui progressi ha già un proprietario e una lettura mirata. Passare lo schema del database per far scrivere SQL al modello amplierebbe il problema. Inoltre i parametri attivi per token non descrivono tutti i pesi da rendere disponibili in memoria.

## 2. Quando addestrare e cosa condividere

| Esperienza | Evidenza | Decisione conseguente per Dante |
|---|---|---|
| [Apple · modelli e adattatori](https://machinelearning.apple.com/research/introducing-apple-foundation-models) | Descrive adattatori LoRA per funzionalità, caricati e sostituiti dinamicamente. Nella specifica configurazione da circa 3B, un adattatore di rango 16 occupa tipicamente decine di MB. | Ipotesi E plausibile quando più compiti richiedono davvero personalizzazioni diverse sulla stessa base. Misurare caricamento, cache, regressione e compatibilità. Nessun adattatore per persona. |
| [Google DeepMind · FunctionGemma](https://gemma.ai/models/functiongemma/model-card/) | Mobile Actions passa dal 58% all'85% con specializzazione, +27 punti. Misura di chiamate mobili nel loro protocollo. | Compito ristretto e stabile. Verificare su Dante correzioni, astensione e lingua. Il suffisso it indica instruction tuning, non qualifica italiana. |
| [LinkedIn · distillazione con più insegnanti](https://www.linkedin.com/blog/engineering/infrastructure/the-training-infrastructure-behind-ai-powered-job-search-eight-x-faster-multi-teacher-distillation) | Più modelli producono segnali per addestrare uno studente di ranking a bassa latenza. Il fattore 8× del titolo riguarda l'infrastruttura di addestramento. | Combinare in laboratorio fonti di etichette diverse. Lo stato corretto viene dal dominio, il giudizio linguistico da valutatori separati. Risolvere i conflitti prima dell'uso. |
| [DeepSeek · R1](https://github.com/deepseek-ai/DeepSeek-R1) | Pesi distillati derivati anche da modelli Qwen e Llama preesistenti. Il progetto dichiara circa 800 mila esempi curati per la distillazione. | Precedente di trasferimento da modello grande a piccolo. Quantità e obiettivi di ragionamento non stimano i dati per tre profili strutturati. |
| [ByteDance Seed · Seed-Coder](https://github.com/ByteDance-Seed/Seed-Coder) | Uso di modelli per selezionare e curare dati di codice. Evidenza indiretta su un dominio diverso. | Riprendere la selezione degli esempi difficili e il controllo della diversità. Scartare il modello di codice come prima scelta per la chat personale. |
| [Alibaba · Qwen3 Embedding](https://arxiv.org/abs/2506.05176) | Famiglie separate per rappresentazioni e riordino, con dati sintetici multilingui. | Un modello di recupero può valere più di un ulteriore generatore. Riutilizzare i due checkpoint già censiti separando aumento di copertura e aumento di precisione. |
| [Tencent · Hunyuan A13B](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/main/README.md) e [parser](https://github.com/Tencent-Hunyuan/Hunyuan-A13B/blob/main/agent/hunyuan_tool_parser.py) | Documentazione di un parser specifico per le chiamate. Dimostra la dipendenza dal protocollo del modello. | Registrare parser, template, arresto e versione insieme ai pesi. Nessuna evidenza che il parser specifico sia riutilizzabile per Qwen o Gemma. |

## 3. Routing commerciale e regia di prodotto

- [Anthropic](https://www.anthropic.com/research/building-effective-agents) consiglia l'instradamento quando le categorie sono distinguibili in modo affidabile. In Dante l'unità può essere un gruppo di clausole collegate. Una frase con due intenzioni e una rettifica può richiedere un'interpretazione unica. Separare le clausole per ridurre la taglia del modello può distruggere il vincolo più importante.
- [Microsoft Foundry](https://learn.microsoft.com/en-gb/azure/ai-services/openai/concepts/model-router) espone modalità di scelta e sottoinsiemi di modelli. [SwitchCraft](https://www.microsoft.com/en-us/research/project/switchcraft-model-routing-for-agentic-ai/) descrive anche una valutazione con un intero benchmark tenuto fuori. Per Dante, mantenere fuori famiglie di storie e di strumenti. Una soglia calibrata sullo stesso gruppo di parafrasi avrebbe valore predittivo debole.
- [AWS Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html) descrive una scelta per famiglia con soglia sulla qualità prevista e destinazione alternativa. Segnala ottimizzazione per richieste in inglese. Se una destinazione non è ammessa per il contenuto, si esclude prima della previsione. Dante deve conoscere anche la destinazione effettiva usata da un servizio gestito.
- [RouteLLM](https://arxiv.org/abs/2406.18665) apprende la scelta da preferenze, [RouterBench](https://arxiv.org/abs/2403.12031) aiuta a confrontare politiche su risultati raccolti. Misurare la perdita rispetto al migliore risultato disponibile per singolo caso e il guadagno rispetto a una scelta fissa realistica. Il migliore a posteriori resta un limite teorico di confronto.

**Convergenza.** La selezione deve competere con una politica semplice e con il miglior modello fisso per ciascun compito. Se un fornitore instrada internamente senza attestare destinazione e versione sufficienti per H18, resta escluso dai profili che richiedono tali garanzie.

## 4. Recupero e ordinamento su larga scala

| Sistema | Meccanismo pubblicato | Applicazione con i vincoli di Dante |
|---|---|---|
| [Spotify · ricerca di episodi](https://www.engineering.atspotify.com/2022/3/introducing-natural-language-search-for-podcast-episodes) | Ricerca esatta e semantica portano candidati a un ranking finale. L'esatta resta utile per termini precisi. | Mantenere codici e riferimenti stabili. Aggiungere una sorgente di candidati per parafrasi, limitando il lavoro quando esiste già un identificatore sicuro. |
| [Meta · Instagram Explore](https://engineering.fb.com/2023/08/09/ml-applications/scaling-instagram-explore-recommendations-system/) | Una fase leggera restringe il gruppo prima della valutazione costosa. Può imparare la selezione della fase successiva. | Su pochi elementi della stessa persona il confronto esatto può essere sufficiente. Eliminare prima i riferimenti inammissibili, tenere insieme prova e controprova. La popolarità non indica verità. |
| [Uber · Delivery Search](https://www.uber.com/us/en/blog/evolution-and-scale-of-ubers-delivery-search-platform/) | Aggiornamento coordinato di modello di embedding e indice. | Versionare lo spazio vettoriale. Al cambio encoder, nuovo indice, controllo di copertura, cambio coerente e rientro. Una cancellazione deve prevalere su entrambe le generazioni. La frequenza di Uber non è una regola di freschezza per i dati personali. |

Le tre esperienze sono compatibili. Il primo problema di Dante è recuperare tutto il gruppo di prove ammesse, incluse le rettifiche. Il secondo è tenere il gruppo entro il budget. Il terzo è mantenere allineato il ciclo di vita. Mettere subito tre modelli in serie darebbe un costo certo senza isolare quale di questi problemi sia presente.

## 5. Una verifica che cambia il modo di preparare i dati

Nella [scheda sperimentale Qwen3.5-4B-EU-Tool](https://huggingface.co/birgermoell/Qwen3.5-4B-EU-Tool) l'autore confronta 150 casi che richiedono chiamata e 150 che la escludono. Gli argomenti esatti passano dall'87,3% al 96%, l'astensione dall'80,7% all'84%, la validità formale dal 99,3% al 98%. In una successiva variante GRPO il segnale di ricompensa ignorava l'astensione. L'autore riferisce che il modello chiamava sempre una funzione e ha pubblicato la variante supervisionata. È una valutazione dello sviluppatore, senza replica indipendente e senza qualifica Dante.

Questa è una ragione concreta per definire casi negativi prima del training. «Sposta la lezione», «come si sposta la lezione?», «non spostare la lezione» e «ha detto di spostare la lezione» contengono quasi gli stessi termini. Cambia l'atto. Il dataset deve distinguere anche «vorrei vedere prima» e «non ho abbastanza informazioni». Un'unica classe generica di fallimento impedisce di capire se il modello si astiene bene.

[APIGen](https://arxiv.org/abs/2406.18518) porta tre controlli utili, sulla struttura, sull'esecuzione simulata e sul significato. [ToolSandbox](https://github.com/apple-aiml-research/ToolSandbox) aggiunge dipendenze di stato e informazioni insufficienti. [BFCL](https://proceedings.mlr.press/v267/patil25a.html) distingue dimensioni dell'uso di strumenti. Per Dante il controllo ultimo rimane il contratto del proprietario, compresa l'assenza di effetti dove proibiti. Nessuna prova sintetica richiede un calendario o un account reale.
