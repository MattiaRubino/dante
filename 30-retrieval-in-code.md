# 30 · Dalla memoria salvata al contesto che il modello riceve

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


Lettura statica di repository pubblici. I collegamenti fissano le revisioni consultate e, dove utile, le righe. Le quantità riportate sono costanti o comportamenti leggibili nelle sorgenti. Nessuna esecuzione o misura locale. Il [capitolo 23](23-open-source-traces.md) seguiva la scrittura. Qui interessa perché un ricordo già disponibile possa non arrivare alla risposta o arrivarci quando sarebbe meglio escluderlo.

## 1. Tencent WeKnora · quanto materiale è davvero raggiungibile

Il [servizio di ricerca](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/search.go#L13-L38) documenta un problema concreto della versione precedente. La graduatoria lessicale esaminava un massimo fisso di 400 elementi anche quando la capacità configurabile arrivava a 2.000. Una nota poteva quindi essere conservata e inaccessibile da quel ramo, per quanto precisa fosse la domanda. Nella revisione letta il limite del gruppo lessicale segue la capacità effettiva. La ricerca semantica accede all'archivio separatamente.

### Percorso della domanda

1. Il [servizio](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/search.go#L55-L132) verifica l'ambito, recupera i candidati attivi e richiede una selezione tracciabile.
2. Il [ranking lessicale](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/lexical.go#L30-L101) distingue parole e unità testuali, comprese coppie di caratteri e caratteri Han. È una scelta concreta per lingue che non separano sistematicamente le parole con spazi. La [normalizzazione](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/lexical.go#L198-L256) considera il peso delle caratteristiche della domanda, aggiunge un contributo dell'importanza e usa la validità iniziale per i pareggi. La soglia lessicale osservata è 0,15. Non è una probabilità di verità.
3. Il [ramo vettoriale](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/recall_trace.go#L233-L303) può introdurre risultati fuori dall'insieme iniziale. Il codice registra quanti candidati aggiunge e perché una ricerca sia stata saltata. Se la parte vettoriale non produce risultati, distingue ricerca soltanto lessicale e assenza di corrispondenze.
4. La [fusione](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/vector.go#L256-L280) usa Reciprocal Rank Fusion. Per ogni elenco in cui compare l'elemento si somma il reciproco di 60 più la posizione, qui numerata da zero. L'algoritmo evita di confrontare direttamente un punteggio lessicale e una similarità vettoriale con scale diverse.
5. Il passaggio finale limita il numero di elementi e il volume in unità di testo Go. Quel volume non coincide con i token del modello. Una memoria può superare la selezione semantica e non entrare nel contesto consegnato.

**Punto di diagnosi.** Se la domanda cita un codice esatto, una corrispondenza letterale isolata può essere più informativa di una frase generica molto visibile in entrambi gli elenchi. La fusione premia anche la concordanza dei classificatori. Per un identificatore noto, il recupero diretto rimane un'alternativa distinta.

C'è anche una tensione fra diagnosi e riservatezza. Nel codice di tracciamento compare una porzione della domanda. La sua riduzione in lunghezza non ne garantisce l'anonimato. I contatori di candidati, omissioni e motivi di esclusione possono essere utili senza salvare il contenuto della domanda.

## 2. OpenClaw · punteggi, progetto, tempo e varietà

Il [modulo ibrido](https://github.com/openclaw/openclaw/blob/15f54dde38170518192516034695ea2be3e55af6/extensions/memory-core/src/memory/hybrid.ts#L76-L211) aggrega candidati con segnali vettoriali, testuali e di percorso. Applica una trasformazione del segnale lessicale prima della combinazione pesata e prevede trattamenti specifici per corrispondenze esatte di percorso. Le fonti possono mantenere riferimenti a file e righe. La regola di ordinamento è quindi più articolata della semplice distanza fra due vettori.

- **Progetto e importanza.** Nel [modulo dedicato](https://github.com/openclaw/openclaw/blob/15f54dde38170518192516034695ea2be3e55af6/extensions/memory-core/src/memory/project-ranking.ts#L15-L49), in presenza di chiavi di progetto attive, una corrispondenza di tutte le chiavi pertinenti moltiplica il punteggio per 1,15, una mancata corrispondenza per 0,9. L'assenza del confronto è neutra. L'importanza interviene con un moltiplicatore distinto. Queste sono preferenze di ordinamento. Un moltiplicatore di 0,9 lascia un candidato in gara. Un divieto di accesso deve escluderlo.
- **Tempo.** Il [decadimento](https://github.com/openclaw/openclaw/blob/15f54dde38170518192516034695ea2be3e55af6/extensions/memory-core/src/memory/temporal-decay.ts#L18-L106) utilizza un'emivita configurabile con una curva esponenziale. Distingue percorsi datati, date di modifica e materiali senza decadimento temporale, compresi MEMORY.md e USER.md nel ramo osservato. Rinominare o modificare una nota può alterare i segnali disponibili senza cambiare la data reale dell'evento.
- **Varietà.** Il [riordino MMR](https://github.com/openclaw/openclaw/blob/15f54dde38170518192516034695ea2be3e55af6/extensions/memory-core/src/memory/mmr.ts#L23-L69) normalizza la rilevanza e penalizza la massima somiglianza con gli elementi già scelti. Il [punto d'invocazione](https://github.com/openclaw/openclaw/blob/15f54dde38170518192516034695ea2be3e55af6/extensions/memory-core/src/memory/hybrid.ts#L220-L263) mostra che è opzionale e considera le corrispondenze di percorso. Può evitare che copie quasi equivalenti occupino tutta la finestra. Una rettifica di una sola parola può però assomigliare molto all'originale. Prima di eliminare ripetizioni occorre riconoscere correzioni e negazioni.

**Confronto.** WeKnora fonde ordini relativi. OpenClaw combina punteggi trasformati e fattori contestuali. La prima tecnica rende meno importante la scala delle sorgenti. La seconda permette un trattamento fine di percorsi, attualità e progetto. Nessuna delle due decide se il ricordo debba prevalere su un'esplicita eccezione del turno.

## 3. LangMem e LangGraph · una lettura può cambiare ciò che verrà scritto

[LangMem, MemoryStoreManager](https://github.com/langchain-ai/langmem/blob/fe6d15e70d8bb0747683be4ac251f7841d8fafad/src/langmem/knowledge/extraction.py#L992-L1075) determina il namespace dalla configurazione, può usare richieste di ricerca generate o finestre di diversa ampiezza dei messaggi recenti, raccoglie i risultati, li deduplica per namespace e chiave e limita la lista. Nel percorso asincrono letto, la mappa viene popolata per assegnazione prima dell'ordinamento. Se la stessa chiave appare più volte non è lecito presumere che si conservi sempre il maggiore dei punteggi.

Il componente può poi arricchire le memorie e [preparare aggiunte e cancellazioni](https://github.com/langchain-ai/langmem/blob/fe6d15e70d8bb0747683be4ac251f7841d8fafad/src/langmem/knowledge/extraction.py#L1072-L1138). Questo collega due problemi spesso trattati separatamente. Una ricerca insufficiente durante la risposta produce una risposta incompleta. Una ricerca insufficiente prima della scrittura può creare un duplicato, lasciare una contraddizione o associare la correzione alla nota sbagliata. Le chiamate asincrone visibili nel codice non provano che tutte le operazioni siano atomiche.

[LangGraph Store](https://github.com/langchain-ai/langgraph/blob/88bcebd3ffcc98d1ddc0ec80ce65283b8f43e99e/libs/checkpoint/langgraph/store/base/__init__.py#L45-L108) distingue namespace gerarchico, chiave, valore e tempi. Un namespace identifica una collezione, ma la scelta di un namespace autorizzato resta responsabilità dell'integrazione. Non dovrebbe essere affidata al solo testo generato.

### Tre tempi che una semplice scadenza non rappresenta

L'[adattatore PostgreSQL](https://github.com/langchain-ai/langgraph/blob/88bcebd3ffcc98d1ddc0ec80ce65283b8f43e99e/libs/checkpoint-postgres/langgraph/store/postgres/base.py#L259-L304) prevede condizioni per omettere elementi scaduti e aggiornare la scadenza alla lettura secondo i parametri. Il [servizio asincrono](https://github.com/langchain-ai/langgraph/blob/88bcebd3ffcc98d1ddc0ec80ce65283b8f43e99e/libs/checkpoint-postgres/langgraph/store/postgres/aio.py#L294-L355) contiene una cancellazione periodica che richiede l'avvio del processo dedicato. Configurare una durata, escludere un risultato e rimuovere fisicamente la riga sono tre eventi distinti.

Una durata mobile può avere senso per una cache frequentemente usata. È pericolosa come unica rappresentazione di «fino a venerdì». Consultare la preferenza ogni giorno non deve prorogare il viaggio. Serve una distinzione concettuale fra fine della validità, possibilità di richiamo e conservazione tecnica.

## 4. Come riconoscere dove si perde l'informazione

| Sintomo | Passaggio plausibile | Perché cambiare modello può non servire |
|---|---|---|
| Un vecchio riferimento univoco non emerge mai | Insieme di candidati incompleto | Il modello non vede quella nota |
| Emergono soltanto copie della stessa risposta | Fusione, ridondanza o dipendenze fra sintesi | Più testo rafforza l'errore |
| La durata è giusta ma il giorno è vecchio | La correzione agiva su un campo solo | Il recupero ha selezionato un record intero senza precedenza per campo |
| Una nota di un altro gruppo influenza la risposta | Ambito escluso troppo tardi | Ridurre il punteggio non elimina l'accesso |
| La memoria appare scaduta ma riemerge da una sintesi | Derivato privo di dipendenze | La rimozione della prima copia lascia disponibili le altre |
| La risposta è corretta ma invasiva | Applicazione di un dettaglio irrilevante | Il recupero è riuscito, la scelta di usarlo è sbagliata |

La conclusione è che memoria e contesto hanno responsabilità distinte. L'archivio conserva ciò che è ammesso. Il recupero cerca ciò che potrebbe servire. Il contesto contiene ciò che il destinatario può usare per questo compito. La risposta può usare ancora meno.
