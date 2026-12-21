# 28 · Notion, memoria personale e ricerca su uno spazio condiviso

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


La stessa applicazione offre un caso raro di documentazione sia dell'esperienza utente sia di una parte dell'infrastruttura di ricerca. Le due fonti vanno lette separatamente. La descrizione del motore vettoriale non dimostra che i ricordi privati utilizzino quello stesso archivio.

## 1. Che cosa legge l'agente e perché

| Superficie | Origine e utilizzo documentati | Conseguenza |
|---|---|---|
| [Istruzioni](https://www.notion.com/en-gb/help/instructions-for-notion-agent) | Una pagina attiva alla volta, usata nelle chat dell'agente personale per stile, formato e regole | Una modifica alla pagina può cambiare il comportamento senza cambiare la biografia |
| [Memories e About](https://www.notion.com/help/view-your-notion-agent-memories) | La persona può aprire il database dei ricordi, modificarli o rimuoverli, oppure leggere la sintesi usata dagli agenti | Un elenco di elementi e una rappresentazione compatta servono a scopi differenti |
| [Connettori](https://www.notion.com/help/notion-ai-connectors) | Contenuti accessibili secondo una mappatura dei permessi e indicizzati con ritardo | La ricerca potrebbe non vedere ancora una modifica della fonte |
| [Agenti condivisi](https://www.notion.com/en-gb/help/custom-agents-sharing-and-permissions) | L'agente ha risorse e permessi propri | L'accesso tramite agente può avere un perimetro diverso da quello diretto della persona |
| [Calendario](https://www.notion.com/help/blocking) | Un evento può bloccare tempo altrove mostrando i dettagli oppure soltanto l'occupazione | Rappresentare un vincolo non richiede sempre di trasferire il contenuto privato |

### Il caso più importante per la memoria

La guida Memories indica che l'agente personale può ricordare ruolo, collaboratori, progetti, pagine frequenti, preferenze e correzioni emerse mentre lavora nella chat. Precisa anche che, nella versione documentata, non trae autonomamente ricordi dalle altre pagine, dai commenti o dalle app collegate. Una pagina può quindi essere ricercabile, citabile e utile senza trasformarsi in un attributo della persona.

La stessa guida consente agli strumenti AI collegati tramite Notion MCP di leggere e scrivere nella medesima memoria. “Privata” descrive l'ambito personale. Un altro strumento autorizzato può operare in quell'ambito. Il titolare dello spazio può disabilitare la funzione e la persona può disattivarla per sé. Per i Custom Agents l'impostazione è distinta, inizialmente disattivata nella guida consultata.

L'apertura a più strumenti rende particolarmente utile conservare l'origine delle modifiche. Un assistente può leggere una nota, riformularla e restituirla come nuova informazione. Se il secondo salvataggio perde il riferimento al primo, due applicazioni potrebbero rafforzare la medesima deduzione. È un rischio architetturale dedotto dalla portabilità, non un difetto accertato di Notion.

### La differenza fra agente personale e condiviso

La memoria personale non concede accessi ulteriori alle risorse. Per un agente personalizzato condiviso, Notion descrive invece un'identità con autorizzazioni proprie. Chi lo utilizza può ricevere informazioni, e in certe configurazioni produrre modifiche, anche su risorse a cui non accede direttamente. Un assistente di reparto può così rispondere da documenti privati assegnatigli dal responsabile.

Questa scelta può essere voluta in ambito aziendale. In un sistema personale che genera una scheda da condividere, il fatto che l'assistente sappia spiegare il motivo di un impegno non implica che il gruppo debba conoscerlo. Va stabilito chi autorizza la lettura, per conto di chi si opera e chi vedrà il risultato.

## 2. Come Notion ha evoluto la ricerca

Fonte tecnica primaria per l'intera sezione, [Two years of vector search at Notion](https://www.notion.com/en-gb/blog/two-years-of-vector-search-at-notion). È una cronologia industriale. Le fasi descritte non sono componenti che occorra installare tutte insieme.

1. **Caricamento storico e modifiche.** Il sistema iniziale elaborava pagine preesistenti in lotti con Spark e seguiva le modifiche tramite consumatori Kafka. Il partizionamento usava lo spazio di lavoro. Per gestire la capacità venivano create generazioni di indici cui assegnare nuovi spazi.
2. **Separazione di calcolo e spazio occupato.** L'azienda descrive una migrazione serverless e successivamente una valutazione di turbopuffer, basato su object storage. Nel passaggio sono cambiati anche altri elementi, compreso il modello di embedding. Il resoconto indica per quella migrazione una riduzione del 60% della spesa per il motore di ricerca e una mediana delle interrogazioni passata da 70–100 a 50–70 ms. Non è un confronto controllato fra soli database.
3. **Aggiornamento differenziale.** Una pagina viene suddivisa in segmenti. Per ogni segmento si conservano impronte distinte del testo e dei metadati. Lo stato precedente della pagina è recuperabile in DynamoDB. Se cambia il testo si ricalcolano i vettori dei segmenti cambiati. Se cambiano soltanto i permessi, l'indice può ricevere un aggiornamento dei metadati. Notion riporta il 70% di riduzione del volume dati per queste modifiche. Non è una riduzione del 70% del costo complessivo dell'AI.
4. **Produzione e servizio degli embedding.** Il resoconto descrive il passaggio a Ray su Anyscale, con elaborazioni CPU per il testo e GPU per gli embedding, oltre a Ray Serve per mantenere modelli caricati e raggruppare richieste. La riduzione superiore al 90% menzionata per l'infrastruttura di generazione era una previsione durante il passaggio. Non sommarla ai risultati precedenti.

**La lezione trasferibile a un'app piccola è il confronto fra versioni.** Se la descrizione di un corso cambia in un paragrafo, si può riutilizzare il lavoro invariato. Se il proprietario restringe i permessi, la priorità è escludere immediatamente il contenuto non più autorizzato. Il vettore potrebbe essere matematicamente identico a prima, ma non essere più utilizzabile. Se il segmento contiene anche intestazioni o riassunti generati da altre fonti, la versione deve considerare quelle dipendenze.

## 3. I diversi significati di «aggiornato»

La [guida ai connettori](https://www.notion.com/help/notion-ai-connectors) indica fino a 36 ore per l'acquisizione iniziale, fino a tre ore per nuovi contenuti con possibili ulteriori ritardi su grandi volumi, fino a un'ora per rendere non ricercabile il contenuto di alcuni connettori disconnessi e cancellazione dei dati entro un giorno dalla disconnessione. Sono indicazioni della guida generale, soggette alla singola integrazione. Non descrivono il tempo di aggiornamento di una nota personale né il tempo di revoca di qualsiasi permesso.

Esempio. Il docente sposta un corso da mercoledì a venerdì. Il documento indicizzato cita mercoledì, il calendario corrente venerdì e la memoria conserva soltanto che la persona segue il corso. Per «quando devo presentarmi?» l'ordine di similarità dei documenti non risolve il conflitto. Bisogna identificare la fonte responsabile dell'orario, controllare che sia l'occorrenza giusta ed esplicitare la divergenza se non risolvibile. Una notifica preparata prima del cambio va riesaminata prima della consegna.

## 4. Alternative proporzionate al problema

Per pochi dati personali strutturati può bastare una query con identità, ambito e validità. Per cercare una citazione serve un riferimento al documento e una ricerca lessicale. Quando i termini cambiano tra lingue o formulazioni, la ricerca semantica può aggiungere candidati. Una replica esterna diventa interessante quando servono molte interrogazioni su materiale lento o distribuito. Introduce anche ritardo, copie da revocare e possibilità di conflitto.

Il [capitolo 30](30-retrieval-in-code.md) segue il recupero nel codice pubblico. Il [capitolo 31](31-memory-lifecycle-review.md) confronta queste scelte con il ciclo di vita della memoria personale.
