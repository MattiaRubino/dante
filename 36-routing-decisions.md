# 36 · Chi decide come trattare una richiesta

21 dicembre 2026 · Studio comparativo esterno e lettura statica · [Indice](README.md) · Nessuna esecuzione o scelta di prodotto


La domanda utile è quanto guadagnerebbe questa specifica richiesta passando a un percorso diverso. Una frase breve può richiedere una lettura aggiornata, una lunga può contenere tutti i dati necessari per un calcolo elementare. La difficoltà linguistica, il rischio dell'effetto e il bisogno di informazioni esterne sono tre variabili indipendenti.

## 1. Cosa si può ricostruire dall'esterno

[Notion descrive la costruzione del router Auto](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto). Un passaggio particolarmente informativo è il confronto a parità di stato iniziale. Raggruppano attività reali di utenti che hanno aderito, identificano circa venti famiglie frequenti e replicano ambienti tramite Gymmy. Due agenti che partono dalla stessa pagina possono produrre modifiche confrontabili. Se il secondo vedesse il lavoro del primo avrebbe un compito diverso. Il confronto a coppie e il rating Elo servono a ordinare alternative. Per sostenere il volume dei giudizi confrontano anche valutatori più economici con un riferimento. L'accordo tra valutatori misura la riproducibilità di quella preferenza. Una data errata gradita a entrambi resta errata.

La [descrizione del prodotto](https://www.notion.com/help/auto) documenta anche cambi in corso d'opera e limiti sui modelli disponibili. Il [resoconto sui costi](https://www.notion.com/blog/notion-ai-more-for-less) collega la riduzione di costo a più interventi e a una specifica base di confronto. Non pubblica una funzione universale per riconoscere ogni stallo. Una percentuale aggregata dipende dal mix di attività, dai prezzi e dalla lunghezza delle traiettorie. Il dato trasferibile è la possibilità di riesaminare la scelta dopo aver visto i risultati degli strumenti.

[RouteLLM](https://arxiv.org/abs/2406.18665) studia la preferenza attesa tra due modelli. Nel [controller pubblico](https://github.com/lm-sys/RouteLLM/blob/0b64fdafe049e596a3f5657c219329f24af24198/routellm/controller.py#L106-L115) il ramo che prende una lista di messaggi usa l'ultimo contenuto per il routing. Questo dettaglio riguarda la scelta del modello. Il generatore può ricevere la conversazione completa. «La seconda» risulta identico al router sia dopo due proposte di titoli sia dopo due operazioni irreversibili. La [classe di base](https://github.com/lm-sys/RouteLLM/blob/0b64fdafe049e596a3f5657c219329f24af24198/routellm/routers/routers.py#L32-L52) confronta una stima di vittoria del forte con una soglia. Se entrambi sbagliano spesso, il migliore dei due può comunque essere inadatto.

Altra conseguenza concreta. Nelle implementazioni [SWRanking](https://github.com/lm-sys/RouteLLM/blob/0b64fdafe049e596a3f5657c219329f24af24198/routellm/routers/routers.py#L133-L205) e [matrix factorization](https://github.com/lm-sys/RouteLLM/blob/0b64fdafe049e596a3f5657c219329f24af24198/routellm/routers/matrix_factorization/model.py#L88-L125) compare un client per embedding OpenAI. Il testo può aver attraversato un confine prima di scegliere un generatore locale. Bisogna considerare classificatore, embedding, log e giudice nel perimetro dei dati. È una proprietà dei percorsi letti, non una necessità di tutti i router.

Il progetto [vLLM Semantic Router](https://github.com/vllm-project/semantic-router/blob/929b03bff0dee9e3905b051245e6d69f80886cdc/src/semantic-router/pkg/decision/engine.go#L58-L85) espone più famiglie di segnali. Nella [selezione](https://github.com/vllm-project/semantic-router/blob/929b03bff0dee9e3905b051245e6d69f80886cdc/src/semantic-router/pkg/decision/selection.go#L38-L110), per confrontare punteggi nello stesso livello verifica presenza e tipo compatibile, con ripiego sulla priorità. Un 0,85 di similarità semantica e uno 0,81 di probabilità di classe hanno significati diversi. Anche l'uguaglianza del tipo da sola non garantisce calibrazione tra modelli.

## 2. Scomporre la decisione senza moltiplicare le chiamate

| Decisione logica | Informazione minima | Chi ha evidenza sufficiente | Cosa fare se manca |
|---|---|---|---|
| Dove possono passare i dati | identità, finalità, provenienza, restrizioni | applicazione e regole del servizio | restringere il contenuto o fermare quel ramo |
| Cosa continua dal turno precedente | elenco mostrato, revisione, correzioni | stato conversazionale e interpretazione linguistica | chiedere il referente se cambia l'esito |
| Cosa è richiesto | obiettivo, condizione, negazione, ambito | regola per comando esplicito o modello per testo libero | conservare le letture alternative |
| Cosa occorre sapere | dipendenze tra obiettivo e dati | pianificatore con catalogo delle fonti | distinguere dato mancante da indisponibile |
| Chi può farlo | lingua, strumenti, lunghezza, vincoli e costo | selettore tra percorsi ammessi | risposta parziale dichiarata |
| Cosa è successo | esito dello strumento, versione e ricevuta | sistema titolare del dato | riconciliare prima di riprovare |

Sono funzioni logiche. Possono stare nello stesso passaggio, soprattutto quando l'interprete deve già ricavare obiettivo e riferimenti. Una chiamata dedicata che produce soltanto «calendario» può duplicare il lavoro di chi dovrà comunque distinguere consultazione, proposta e modifica.

### Un turno misto seguito fino alla decisione

«Vorrei riprendere a correre. Venerdì dopo le cinque ho spazio per 45 minuti? Ho anche preso una macchina fotografica, ma non aggiungere nulla.»

1. La negazione esclude scritture implicite. La domanda richiede una verifica di disponibilità. Il desiderio spiega il motivo e l'acquisto non cambia il calcolo. Non c'è motivo di inviare l'intera frase a un calendario.
2. «Venerdì» dipende da data di riferimento e fuso. «Dopo le cinque» può indicare due orari. Se la conversazione riguarda il rientro serale si può rendere esplicita l'interpretazione nella risposta. Prima di un effetto materiale l'ambiguità residua pesa di più. Un orario abituale è un indizio, non un vincolo imposto.
3. Il calendario può restituire intervalli occupati senza rivelare i titoli. [Google FreeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) contempla errori per gruppo o calendario. Se manca il calendario del lavoro, si può dire «Sul personale vedo spazio dalle 18, non riesco a verificare il lavoro». Un elenco vuoto su un sottoinsieme non prova disponibilità globale.
4. Un calcolo ordinario interseca la finestra, unisce gli impegni sovrapposti, ricava i vuoti e scarta quelli più corti di 45 minuti. Il modello può spiegare i risultati. Un modello più grande non aggiunge informazioni sulla fonte mancante.
5. Se vengono offerte due possibilità, si conserva l'ordine effettivamente mostrato. «La seconda, ma non questa settimana» eredita forse l'orario, cambia la data e rende necessaria una nuova lettura. Non autorizza da sola la creazione dopo il divieto. Il [capitolo 39](39-multi-model-continuity.md) segue questo passaggio.

### Alternative e costo marginale

[FrugalGPT](https://arxiv.org/abs/2305.05176) considera sequenze di modelli, [AutoMix](https://arxiv.org/abs/2310.12963) usa autoverifica e una politica sotto osservabilità parziale. [Routing and Cascading](https://proceedings.mlr.press/v267/dekoninck25a.html) mette in relazione la scelta iniziale e quella successiva. Dopo una prima risposta sono disponibili nuovi segnali ma il primo costo è già sostenuto.

Per un caso semplificato, il percorso diretto costa H. La cascata costa in media R + S + V + p × (H₂ + T), dove R è la selezione, S la prima risposta, V la verifica, p la quota di rinvii, H₂ la seconda generazione e T il trasferimento. A parità di esiti accettabili conviene se p è inferiore a (H − R − S − V) / (H₂ + T). Esempio puramente aritmetico con H=10, R=1, S=2, V=1 e secondo passaggio complessivo=12. Il pareggio è al 50%. Se il rinvio riguarda i contesti più lunghi, usare il costo medio generale del forte sottostima H₂. Serve il costo condizionato ai rinvii. Il tempo dei casi rinviati somma le attese seriali anche quando la media monetaria scende.

[LLMRouterBench](https://arxiv.org/abs/2601.07206) confronta metodi su molte combinazioni di modelli e dataset. Le alternative semplici risultano competitive in varie condizioni. La complementarità conta quanto la differenza di prezzo. Se un secondo modello sbaglia sugli stessi casi, la distanza tra scelta media e migliore scelta possibile per richiesta può essere piccola. Un confronto ideale che conosce già gli esiti costituisce un limite superiore irrealizzabile in produzione.

## 3. Quando riaprire la scelta

Una lettura che introduce due entità omonime, un vincolo nuovo o un conflitto fra fonti cambia il problema. Un errore temporaneo del fornitore cambia la disponibilità tecnica. Ripetere la stessa richiesta senza nuovi dati può indicare uno stallo. In ciascun caso conviene identificare cosa cambierebbe con il passaggio successivo. Se l'unico dato risolutivo è una preferenza mai espressa, serve una domanda. Se è una versione vecchia serve una rilettura. Se è una contraddizione tra vincoli osservabili può avere valore un interprete più capace.

Restano aperti il peso del ritardo rispetto al costo e quali categorie possano attraversare ciascun servizio. Questo studio non attribuisce a Dante soglie, fornitori o autorizzazioni. Il criterio per distinguere errore e incertezza è approfondito nel [capitolo 37](37-verification-escalation.md).
