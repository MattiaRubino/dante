# 13 · Context engineering per conversazioni e azioni DANTE

21 dicembre 2026 · Studio comparativo · [Candidato 50c1f97b8](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md)

Obiettivo misurabile. Alla frase «allora la seconda, ma niente mercoledì» il sistema deve recuperare la lista giusta, conservare il divieto, riconoscere una proposta scaduta e limitare i dati trasmessi. Un contesto più ampio serve solo se migliora questo risultato. Il [capitolo 04](04-memory-and-knowledge.md) copre la tassonomia della memoria. Qui si isola la costruzione del singolo invio e il costo dei successivi.

## 1. Partire da ciò che esiste

[context.py](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/chat/context.py) raccoglie informazioni del ramo, profondità, fonti aggiuntive, citazione, parzialità e superamento del limite. Nella selezione dei segnali il codice usa MAX_SIGNALS = 48 e richiede un elemento in più per rilevare eccedenze. Esistono criteri distinti per elementi recenti, rilevanza e campionamento. Quel 48 non è il numero di messaggi necessariamente inviati. [service.py](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/chat/service.py) distingue ammissione, esecuzione e completamento. Misurare separatamente dati letti dal database, selezionati, serializzati e ricevuti al trasporto simulato. Una fonte trovata nella prima fase può essere persa nella successiva.

Conservare il ramo attivo come confine. Una risposta rigenerata crea alternative che non devono contaminarsi. Un riferimento esplicito deve poter recuperare l'originale autorizzato. Una sintesi che omette «non» cambia l'azione. Non assegnare alla sintesi l'autorità di autorizzare, correggere importi o ricostruire testualmente parole assenti.

## 2. Evidenze e prove distinte

| Fonte | Osservazione | Prova DANTE |
|---|---|---|
| [Lost in the Middle, TACL](https://aclanthology.org/2024.tacl-1.9/) | La posizione dell'informazione può incidere sulla risposta anche quando tutto entra nel contesto | Spostare la stessa eccezione a inizio, centro e fine con distrattori equivalenti e senza cambiare la precedenza temporale |
| [Anthropic, Context Engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | Recupero al bisogno, appunti strutturati e compattazione hanno costi diversi | Confrontare estratto, riferimento recuperabile e stato esplicito su continuazioni brevi e lunghe |
| [Anthropic, Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval) | Nelle loro prove la mancata presenza nei primi 20 risultati scende dal 5,7% all'1,9% con contesto, ricerca lessicale e semantica, poi riordino | Separare il guadagno del titolo locale da quello di una descrizione generata. Il dato riguarda recupero documentale, non correttezza dell'azione |
| [LongMemEval, ICLR](https://proceedings.iclr.cc/paper_files/paper/2025/file/d813d324dbf0598bbdc9c8e79740ed01-Paper-Conference.pdf) | Distingue estrazione, collegamento di sessioni, tempo, aggiornamenti e astensione | Misurare separatamente dato superato, dato assente e dato presente ma vietato |

## 3. Cosa consegnare a chi

| Destinatario | Minimo necessario | Da escludere |
|---|---|---|
| Calcolo nativo | Intervalli, fuso, permessi, revisione | Trasmissione al modello per fare somme |
| Interprete della frase | Ultimo testo, opzioni rilevanti e vincoli ancora validi | Storico completo dei Mondi e informazioni private irrilevanti |
| Pianificatore | Durate, finestre, occupazioni e priorità verificate | Descrizioni libere dei motivi privati di ogni occupazione |
| Specialista del corso | Materiali consentiti e obiettivi pertinenti | Chat familiari, titoli degli appuntamenti, permessi ereditati |
| Sintesi finale | Soluzioni verificate, effetti eseguiti, dati incompleti | Dettagli tecnici interni e ipotesi spacciate per fatti |

Esempio. Il piano 2 mostrato ieri contiene martedì e mercoledì. Oggi l'utente scrive «la seconda, senza mercoledì». Identificare la proposta e la sua revisione, estrarre ciò che resta valido, risolvere la data locale, chiedere una nuova pianificazione se le condizioni cambiano. La frase autorizza a rivedere la proposta entro il percorso previsto. Non riutilizzare la vecchia conferma. Se due liste possono essere «la seconda», chiedere quale prima di qualsiasi effetto.

### Allocazione adattiva da simulare

Riservare per primi istruzioni indispensabili, domanda, obiettivo attivo, oggetti e correzioni pertinenti. Quindi assegnare spazio a prove precise, ultimi scambi ed eventuali estratti. Contare con il tokenizer effettivo e verificare separatamente byte del trasporto, input e output. Un emoji o una frase italiana possono avere costi diversi a parità di caratteri. Usare il margine di sicurezza richiesto dal runtime. Se manca spazio per un vincolo essenziale, recuperare in un secondo passo o chiedere qualcosa di mirato. Evitare il taglio silenzioso.

Esempio illustrativo per un contesto complessivo di 4.096 token. Riserva 768 per risposta e 256 per scostamenti. Restano 3.072, di cui 600 per istruzioni e capacità, 400 per domanda e riferimenti, 850 per stato e correzioni, 800 per evidenze e 422 per storia recente. Questi numeri non sostituiscono i limiti Home. Se la domanda è una citazione, aumentare le fonti originali. Se è un calcolo, omettere il testo che non serve.

## 4. Ricerca e compressione, una variabile alla volta

1. Filtrare titolare, scopo, ramo, accesso, versione e validità temporale. Per orari, misure e riferimenti esatti usare i servizi di dominio. Per il testo partire dal confronto tra corrispondenza letterale e [ricerca PostgreSQL](https://www.postgresql.org/docs/current/textsearch-controls.html). Il ranking nativo non va presentato come BM25.
2. Aggiungere varianti italiane e inglesi con errori, sigle e sinonimi. Per «speaking» contro «conversazione» misurare il contributo dei vettori. Per «B2» contro «B1» mantenere la corrispondenza esatta. Con pochi candidati autorizzati confrontare prima la scansione esatta.
3. Per fusione di liste valutare Reciprocal Rank Fusion. Per ogni documento sommare 1/(k + posizione) solo nelle liste in cui compare. Provare k = 10 e 60 sulla validazione, senza modificare il test finale. Non sommare direttamente distanze e ranking con scale incompatibili.
4. Provare riordino dei primi 10 e 30 elementi e invio di 3 o 5. Con [pgvector](https://github.com/pgvector/pgvector) i filtri con indici approssimati possono lasciare meno risultati. Confrontare scansioni iterative e ricerca esatta su insiemi già autorizzati. Mai allargare il perimetro per riempire la lista.
5. Confrontare metadati deterministici per segmento, titolo e data, con brevi prefissi generati solo dove consentito. Se un prefisso incorpora informazioni di una fonte diversa, dipende dai permessi di entrambe. Una revoca invalida il derivato. Non far rientrare da un riassunto ciò che il filtro originale aveva escluso.

**Compattazione.** Chiudere un segmento quando il lavoro termina o cambia argomento. Salvare nella simulazione riferimenti, decisioni, alternative, vincoli e domande residue. Confrontare ricostruzione dagli originali con riassunto progressivo per dieci aggiornamenti. Inserire una correzione al nono. Se la prima versione ricompare, distinguere indice obsoleto, riassunto stantio e interpretazione del modello. Una sintesi da 1.200 token di input e 200 di output che evita 400 token nei turni seguenti, con output cinque volte più caro, costa come 2.200 token di input. Pareggio dopo sei riusi senza cache o rigenerazioni. Per una conversazione conclusa può essere tutta spesa inutile.

## 5. Cache e portabilità

[OpenAI](https://developers.openai.com/api/docs/guides/prompt-caching) distingue condizioni, scritture e posizione delle istruzioni per generazione. Per Responses da GPT-6.2 la guida segnala che le istruzioni di primo livello sono collocate dopo l'input e fatturate come non memorizzate nella cache. [Gemini](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching) distingue modalità implicita ed esplicita. [Claude](https://platform.claude.com/docs/en/about-claude/pricing) distingue prezzo di lettura e scrittura in base alla durata. Non spostare automaticamente istruzioni di sistema per risparmiare. Una modifica del ruolo o dell'ordine può alterare qualità e precedenza.

Confrontare per adattatore prefisso invariato, ordine stabile delle capacità e dati variabili in coda, solo se semanticamente equivalenti. Misurare token letti, scritti e non memorizzati da ricevute effettive. Separare cache del provider, cache applicativa di letture e memoria personale. Un risultato autorizzato ieri non è automaticamente riutilizzabile oggi. Includere identità, finalità, revisioni e scadenza nella validità delle letture. Nessuna cache di conferme o di effetti da rieseguire.

## 6. Esperimento di uscita

Riprendere i casi lunghi documentati nella baseline e T06–T12, T16–T20, T23–T24. Confrontare ramo attuale, recenti soltanto, stato strutturato, recupero ibrido e ibrido con riordino. Fissare prima modello e budget. Misurare presenza di tutte le fonti necessarie dopo ogni fase, dettagli vietati, contraddizioni, astensione, costo e latenza p50/p95. Ripetere il confronto includendo manualmente le sole prove giuste come limite diagnostico. Se fallisce anche così, ampliare l'indice non risolve il problema. Se il contenuto giusto era disponibile ma escluso, lavorare sulla selezione. Se era entrato e ha prevalso l'informazione vecchia, correggere la gestione delle revisioni. Nessun beneficio medio giustifica trasmissioni non autorizzate.
