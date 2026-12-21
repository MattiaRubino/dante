# 38 · Quanto lavoro si può togliere a un modello piccolo

21 dicembre 2026 · Studio comparativo esterno e lettura statica · [Indice](README.md) · Nessuna esecuzione o scelta di prodotto


Un assistente riceve «Sposta solo quella di venerdì dopo le 17, se non tocca la riunione. Anzi, fammi vedere prima». La parte difficile per l'interprete è tenere insieme riferimento, eccezione, condizione e revoca dell'esecuzione immediata. Espandere la ricorrenza, confrontare intervalli e verificare una versione sono lavori separabili. La qualità dipende da quali difficoltà rimangono nel compito assegnato al modello.

## 1. Tre tipi di specializzazione che le fonti permettono di distinguere

[Shopify Engineering](https://shopify.engineering/open-model-task-experts) descrive un assistente che dialoga col commerciante e delega interrogazioni GraphQL a uno specialista. Il rapporto riportato è circa 40 token letti per uno emesso per quel sottocompito. Una risposta visibile breve può quindi nascondere molta lettura di schema e documentazione. Prima di attribuire il risultato alla sola dimensione del modello, contano la descrizione degli strumenti, il contesto, la specializzazione e il post-addestramento. I guadagni riportati sul loro carico non stimano le prestazioni di un modello generico in italiano.

[Small Language Models are the Future of Agentic AI](https://research.nvidia.com/labs/lpr/slm-agents/index.html) è una presa di posizione a favore di modelli piccoli per lavori ripetitivi e circoscritti. [FunctionGemma](https://ai.google.dev/gemma/docs/functiongemma) offre un caso di modello da 270 milioni di parametri orientato alla chiamata di funzioni e a ulteriore adattamento. [ToolACE](https://arxiv.org/abs/2409.00920) esplora la generazione e verifica di dati per imparare a usare strumenti. Queste fonti riguardano anche capacità acquisite durante l'addestramento. Non dimostrano che aggiungere due esempi a un modello congelato riproduca la stessa competenza.

| Cosa cambia | Meccanismo | Costo nascosto | Reversibilità |
|---|---|---|---|
| Compito | ridurre le alternative, calcolare fuori dal modello | mantenere regole e cataloghi | cambiare la funzione o il catalogo |
| Contesto | istruzioni, esempi selezionati e prove locali | recupero, token, rischio di esempi fuorvianti | sostituire i contenuti |
| Pesi | specializzazione tramite addestramento | dati, verifica, mantenimento fra versioni | richiede un altro artefatto |

L'analisi seguente riguarda le prime due leve. Un piccolo modello può essere generalista nei pesi e specialista soltanto per i dati e le opzioni che riceve.

## 2. Ridurre lo spazio delle decisioni senza togliere la risposta corretta

**Riferimenti.** Se l'utente dice «quella», il modello può scegliere fra riferimenti locali A e B collegati alle opzioni mostrate, con possibilità di indicare «nessuna» o «ambiguo». L'applicazione conserva la relazione con gli identificatori reali e la revisione. Costringere la scelta fra A e B quando il candidato giusto è C produce un risultato formalmente valido e inevitabilmente errato. Serve poter ampliare la ricerca se le opzioni non spiegano la frase.

**Ambito.** L'interprete conserva «solo quella di venerdì» come evidenza dell'ambito singolo. «Da venerdì» richiede un'interpretazione diversa. Se il titolo è uguale, l'entità rilevante può essere un'occorrenza spostata, una serie o un'altra attività omonima. Un vincolo sintattico può impedire valori inventati, senza sapere quale oggetto l'utente intendeva.

**Condizione.** «Se non tocca la riunione» richiede di distinguere sovrapposizione, adiacenza ed eventuale margine. Nei normali intervalli semiaperti, un'attività che termina alle 18 e una riunione che inizia alle 18 non si sovrappongono. La persona potrebbe volere tempo per spostarsi. Si può mostrare «finiresti esattamente quando inizia la riunione» senza inventare un margine personale.

**Modalità.** «Anzi, fammi vedere prima» modifica cosa è consentito fare preservando orario e condizione. Se l'ultimo frammento viene classificato isolatamente come domanda generica si perdono i vincoli. Se il primo viene eseguito appena riconosciuto si perde la correzione. Il confine utile della decisione è l'intero turno, con eventuali rettifiche precedenti ancora valide.

Una rappresentazione illustrativa, limitata al significato e senza comandi eseguibili, potrebbe essere questa.

```json
{
  "mode": "preview",
  "target": {"candidate": "A", "scope": "one_occurrence"},
  "time_expression": "venerdì dopo le 17",
  "condition": {"reference": "B", "text": "se non tocca la riunione"},
  "open_questions": ["required_buffer"],
  "evidence": ["solo quella", "fammi vedere prima"]
}
```

Il JSON assicura una forma comune solo se sostenuto da schema e controlli. Il collegamento fra A e la lista, la presenza dei frammenti nel turno e la compatibilità tra anteprima ed effetti sono verifiche distinte. L'incertezza sul margine può restare annotata se esiste un'opzione con ampio spazio, diventando importante solo quando determina la scelta.

## 3. Recupero ed esempi dinamici

Un catalogo esteso mette in competizione strumenti simili. Una prima selezione lessicale può ritrovare nomi e identificatori esatti. Una rappresentazione semantica recupera parafrasi. La combinazione può includere in modo deliberato un'opzione vicina ma diversa per rendere visibile il confine. Prima si limitano le fonti al perimetro ammesso. La domanda non deve trascinare in memoria l'intera storia dell'utente per scegliere un intervallo.

[What Makes Good In-Context Examples?](https://aclanthology.org/2022.deelio-1.10/) studia il recupero di esempi vicini. [Fantastically Ordered Prompts](https://aclanthology.org/2022.acl-long.556/) mostra sensibilità all'ordine. Per il caso precedente, tre esempi quasi identici con «sposta» possono rinforzare una risposta automatica. Una coppia contrastante «sposta solo venerdì» e «mostrami cosa succederebbe se spostassi da venerdì» espone due differenze. Se interessa isolare una sola, tenere fisso l'ambito e cambiare esclusivamente il verbo. Le frasi di esempio devono essere riconoscibili come illustrative, altrimenti una data inventata può entrare nella proposta corrente.

Nel codice [KNN di DSPy](https://github.com/stanfordnlp/dspy/blob/7137cc4306e2414fcb9def5d9979810c9a6f9c9c/dspy/predict/knn.py) si vede la selezione tramite rappresentazioni vettoriali. [KNNFewShot](https://github.com/stanfordnlp/dspy/blob/7137cc4306e2414fcb9def5d9979810c9a6f9c9c/dspy/teleprompt/knn_fewshot.py) aggiunge un passaggio poco ovvio. Il percorso forward può invocare la compilazione BootstrapFewShot sul sottoinsieme recuperato. Contare solo il costo della ricerca vettoriale può escludere lavoro di generazione e selezione. [DSPy](https://arxiv.org/abs/2310.03714) tratta più in generale la composizione e ottimizzazione di programmi linguistici. Una libreria che automatizza queste scelte non rende gratuito il lavoro.

Una scomposizione ragionata del contesto separa istruzioni stabili, glossario del compito, strumenti pertinenti, pochi esempi, stato della conversazione e richiesta attuale. Un dato variabile inserito all'inizio può ridurre il riuso del prefisso. Uno strumento rimosso per risparmiare spazio può togliere l'unica alternativa corretta. La riduzione più sicura elimina dati irrilevanti mantenendo eccezioni, negazioni e indicazioni della provenienza.

## 4. Decomposizione e cooperazione

[Least-to-Most Prompting](https://arxiv.org/abs/2205.10625) esplora sottoproblemi risolti in successione. Nel caso di un assistente esiste un rischio di propagazione. Se il primo passaggio associa la riunione sbagliata, tutti i calcoli successivi possono essere impeccabili. Un secondo interprete dovrebbe ricevere la frase originale e i candidati pertinenti insieme al punto controverso. Trasmettere solo la prima conclusione cristallizza l'errore.

La lettura di [Qwen-Agent, parser delle chiamate](https://github.com/QwenLM/Qwen-Agent/blob/31a4d36d123688581a9e9744427272b33ce940e0/qwen_agent/llm/fncall_prompts/nous_fncall_prompt.py#L128-L214), mostra come delimitatori e output incompleto in streaming richiedano trattamento esplicito. Il [ciclo dell'agente](https://github.com/QwenLM/Qwen-Agent/blob/31a4d36d123688581a9e9744427272b33ce940e0/qwen_agent/agents/fncall_agent.py#L77-L108) limita i passaggi tra modello e funzioni. Un frammento che sembra una chiamata mentre arriva il testo resta incompleto. La chiusura del formato consente il parsing. Restano da verificare argomenti, autorizzazioni ed effetto richiesto. Lo stesso schema interno può richiedere serializzazioni diverse per famiglie diverse di modelli.

| Situazione | Ripartizione plausibile | Punto debole |
|---|---|---|
| Due orari espliciti da confrontare | estrazione semplice e calcolo nativo | fuso o giorno sottinteso |
| Molti eventi, una condizione chiara | filtraggio strutturato, sintesi dei soli risultati | filtri troppo stretti |
| Correzioni intrecciate tra turni | interpretazione congiunta, poi calcolo | perdere una negazione nella sintesi |
| Due letture incompatibili entrambe plausibili | conservare entrambe e chiedere la differenza decisiva | un modello più grande può solo indovinare |
| Spiegazione di un risultato già provato | frase deterministica o generazione breve ancorata ai dati | trasformare un'opzione in promessa |

## 5. Dove finisce il vantaggio economico

Esempio contabile ipotetico. Tre specialisti che rileggono ciascuno 1.500 token comuni e 200 specifici leggono 5.100 token. Un unico passaggio che condivide il contesto e comprende i tre blocchi ne legge 2.100. A prezzo uniforme sull'input, senza cache e prima delle risposte intermedie, lo specialista deve costare meno del 41,2% per token per pareggiare. Il parallelismo può accorciare l'attesa, lasciando intatto il volume. Se le tre decisioni sono dipendenti, anche quel vantaggio scompare.

Il calcolo adattivo più utile elimina prima il lavoro ridondante. Si può chiudere dopo una lettura certa, ampliare i candidati quando manca un referente, richiedere capacità linguistica aggiuntiva solo sulla contraddizione residua. Il limite aperto è quali casi una famiglia concreta gestisca bene in italiano colloquiale e inglese. I risultati su GraphQL, matematica o chiamate sintetiche non determinano questa risposta.
