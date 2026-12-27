# 50.2 · Recupero semantico, fusione e riordinamento

[Indice](README.md) · [Interpretazione](03-interpretazione.md)

## 1. Tre interventi che producono risultati diversi

Nel [laboratorio storico](../48-models-and-specialization/01-dante.md) alcune parafrasi sparivano dalla ricerca PostgreSQL e altre durante la selezione. Il risultato su BGE con accesso all'intero corpus sintetico risponde a una domanda diversa dal suo valore in mezzo al percorso attuale. I numeri storici motivano l'indagine. Non misurano il comportamento della versione corrente.

La lettura congiunta del codice permette di specificare meglio l'intervento.

1. [context.py](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/chat/context.py#L175-L233) parte da un percorso recente con `RECENT = 24`. In presenza di una storia parziale e delle condizioni previste cerca anche lontano. Esistono ulteriori vie per segnali, liste e citazioni. Ventiquattro non è il limite totale della memoria.
2. [retrieval.py](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/chat/retrieval.py#L182-L273) distingue codici e ricerca lessicale. Se la query non ha termini o identificatori ricercabili la funzione `candidates` restituisce una lista vuota. La richiesta specifica usa `_LIMIT = 12`, garanzia `BEST_EFFORT` e un perimetro di ramo, scopo e destinatario. Anche dodici è un limite di quella via.
3. [PassageRanker](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/conversation.py#L274-L278) riceve fonti già ammesse. Nel [punteggio](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/conversation.py#L493-L535) i primi tre riferimenti restituiti ricevono un incremento unitario per voce ammessa. In presenza di codici devono risultare già nei punteggi. Il contributo lessicale include tre punti per ciascun termine condiviso con i termini della nota e un punto per quelli presenti nella risposta. Vincoli, eccezioni e riferimenti obbligatori seguono regole proprie.

**Conseguenza.** Supponiamo punteggi lessicali 6, 4 e 0 per tre fonti ammesse, senza codici. Se il riordinatore le restituisce tutte e tre nell'ordine inverso, con riferimenti unici, diventano 7, 5 e 1 nell'ordine iniziale. Il segnale può recuperare un elemento privo di punti, ma il primo posto restituito non vale più del terzo in questo passaggio. La qualità intrinseca di un riordinatore può restare invisibile alla selezione finale. Questa è una deduzione dalla formula, non una prova eseguita.

Verificare anche la proprietà di unicità all'interfaccia. Il ciclo locale scorre i primi tre riferimenti. Una futura integrazione deve esplicitare la gestione di duplicati, elementi fuori insieme e pareggi, evitando che un riferimento ripetuto riceva più voti. Non si presume che un adattatore in uso oggi produca duplicati.

## 2. Sequenza minima per individuare il difetto

| Variante futura | Cosa cambia | Cosa rimane fisso | Quando fermarsi |
|---|---|---|---|
| B0 | Fotografia del percorso effettivo | Istante, query, ramo, diritti, corpus, lettore e budget | Se la domanda è già risolta, conservarla come controllo |
| B1 | Dare al lettore il gruppo corretto completo e autorizzato | Stessa domanda, vincoli e generatore | Se sbaglia ancora, diagnosi di lettura o resa |
| B2 | Selezione ideale fra i candidati attuali | Nessuna fonte aggiunta | Se il gruppo non esiste tra i candidati, sospendere il confronto dei riordinatori su quel difetto |
| B3 | Ricerca esatta vettoriale su tutto e solo il sottoinsieme ammesso, a fianco del lessicale | Stessa revisione, stesso taglio finale, controllo dei codici | Se non migliora la disponibilità dei gruppi, verificare lingua, segmentazione, filtri e domanda |
| B4 | Fusione e composizione per gruppi a candidati fissati | Stesse graduatorie di partenza e tetto | Se bastano le regole, evitare un secondo modello |
| B5 | Riordinatore congelato prima del taglio utile | Stesso insieme ammesso e stesso budget effettivo | Se il guadagno scompare dopo la composizione, localizzare il punto che lo annulla |
| B6 | Solo previa decisione, adattare un encoder oppure un riordinatore | Campione, criteri, formato dei documenti e alternativa congelata | Escludere il candidato se migliora le posizioni senza migliorare i compiti finali o peggiora i vincoli |

Registrare per ciascuna domanda il percorso di ogni gruppo sufficiente definito nel [49.3](../49-datasets-and-validation/03-generazione.md). Annotare separatamente assenza all'origine, indisponibilità legittima, perdita durante ricerca, riordinamento, espansione, taglio, lettura o consegna. Per un archivio piccolo confrontare il costo della scansione esatta sul sottoinsieme ammesso. Prima di introdurre un indice approssimato misurare la saturazione dell'esatto e la perdita di copertura sotto i filtri reali.

## 3. Scegliere il componente congelato

| Componente | Rappresentazione da fissare | Perché è nel confronto |
|---|---|---|
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) · [articolo](https://arxiv.org/abs/2402.03216) | Usare inizialmente la sola modalità densa. Separare le eventuali rappresentazioni lessicali e multivettoriali | Esiste una traccia Dante. Attivare tre modalità insieme impedirebbe di capire la causa del guadagno |
| [Qwen3 Embedding 0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Istruzione di compito sulla domanda, trattamento dei documenti secondo scheda, posizione di pooling, lunghezza e normalizzazione | Confronto indipendente, misurare quali domande recupera in aggiunta a BGE |
| [Multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) | Prefissi `query: ` e `passage: ` anche per l'italiano, pooling e normalizzazione corretti | Controllo leggero se CPU, memoria o rinnovo frequente dell'indice contano più della massima capacità |
| [Qwen3 Reranker 0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | Coppia domanda–documento, istruzione, suffisso e punteggio sui token previsti yes/no | Già presente nel laboratorio. La differenza fra i due logit misura un ordinamento relativo, senza assicurare probabilità calibrate di verità |
| [BGE reranker v2 M3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Codifica congiunta, punteggio per coppia, taglio dichiarato | Alternativa se il formato generativo del riordinatore Qwen costa troppo o perde qualità in una lingua |

Le [misure nel 48.3](../48-models-and-specialization/03-modelli.md) riportano, su otto domande difficili per lingua, la stessa quota al primo posto per BGE e Qwen Embedding, 62,5% IT e 87,5% EN. Occorre la tabella dei disaccordi. Se perdono le medesime domande, mantenerli entrambi non recupera quelle perdite. Se gli errori divergono, stimare il massimo teorico dell'unione e il costo reale di due vettorizzazioni prima di progettare una combinazione.

## 4. Fusione e vincoli di stato

La regola da cui partire è già scritta in [C10-03](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/10-prove.md#c10-03). Raggruppare per origine, versione e unità citabile. Ogni ramo contribuisce una volta per gruppo. Sommare `peso / (c + posizione)` con ranghi da uno. Un'assenza vale zero. Pesare e versionare esplicitamente le fonti della graduatoria. Risolvere i pareggi con un identificatore stabile.

Esempio didattico con pesi unitari e c pari a 10. Un documento A primo nel lessicale e assente nel denso ottiene 1/11. B secondo in entrambi ottiene 2/12. C primo solo nel denso ottiene 1/11. B passa davanti. Se A contiene una rettifica obbligatoria di B, portarla con B anche quando il limite accoglierebbe solo il primo gruppo. Se non c'è spazio per il dato e la sua limitazione, scegliere una proiezione più breve autorizzata o astenersi.

La [reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) evita di sommare scale numeriche eterogenee, ma dipende dalla finestra e dalla costante. [Bruch e colleghi](https://arxiv.org/abs/2210.11934) documentano casi in cui una combinazione convessa di punteggi funziona meglio. Trattarla come alternativa condizionata. Definire prima la normalizzazione per ramo, punteggi mancanti, caso di valori tutti uguali e popolazione usata per apprendere il peso. Separare il costo di taratura IT/EN. Nessun uso del valore assoluto come soglia di autorizzazione.

**Codici ed eccezioni.** Uno spostamento di una cifra cambia il referente. Una ricerca semantica può suggerire una domanda di chiarimento soltanto entro il perimetro previsto. Non corregge tacitamente un codice. La somiglianza fra «visita annullata» e «visita» è attesa. Stato, versione e relazione di annullamento si risolvono presso il proprietario. Un addestramento che penalizzasse indiscriminatamente i testi contenenti «annullato» perderebbe proprio le prove necessarie per rispondere «quale ho annullato?».

## 5. Se rimane un errore ripetibile, cosa addestrare

### Encoder a due torri

Domanda e documento sono codificati separatamente. Si possono precomputare le rappresentazioni dei documenti e confrontare molte righe a costo contenuto. Una coppia positiva deve collegare domanda e prova utile in quello specifico stato. Per un gruppo composto da identificazione e vendita, entrambe le parti sono rilevanti e nessuna basta da sola.

Per la [perdita contrastiva](https://www.sbert.net/docs/sentence_transformer/loss_overview.html) si confronta il punteggio del positivo con quelli degli altri candidati. In una versione con un positivo, la perdita è il logaritmo negativo della probabilità assegnata al positivo dalla softmax delle similarità scalate. Il vantaggio è riusare i documenti del lotto come negativi. Il rischio è trattare come errata una prova valida per due domande. Il [campionatore senza duplicati](https://www.sbert.net/docs/package_reference/base/sampler.html) rimuove duplicazioni letterali ma non riconosce equivalenze, alternative o correzioni.

- Costruire lotti con famiglie compatibili e una maschera delle alternative. Se le relazioni non sono verificabili, usare triplette curate o una funzione multi-positivo che non metta le prove in competizione artificiale.
- Estrarre negativi difficili soltanto dal materiale ammesso con lo stesso scopo. Separare oggetto omonimo, documento superato, citazione, controprova necessaria e candidato non ancora giudicato. Rivedere i vicini a ogni cambio di base.
- L'accumulo di gradienti su micro-lotti separati non crea da solo un'unica matrice di negativi. Per lotti effettivi più ampi considerare `CachedMultipleNegativesRankingLoss` e misurare il costo del ricalcolo.
- Se si cambia l'encoder dei documenti, ricostruire il relativo spazio. Un adattamento della sola domanda può evitare la ricostruzione solo mantenendo fisso e verificato lo spazio dei documenti. Dimensioni uguali non dimostrano compatibilità.

### Riordinatore a codifica congiunta

Qui si paga una valutazione per coppia o gruppo. Si può cambiare il riordinatore senza rigenerare i vettori se la produzione dei candidati resta identica. La sua popolazione di apprendimento deve assomigliare a quella che raggiunge davvero il componente. Un modello allenato soltanto a distinguere documenti casuali facili può essere inutile sui primi risultati del lessicale.

| Dato disponibile | Obiettivo candidato | Limite |
|---|---|---|
| Coppia con rilevanza binaria verificata | Entropia incrociata binaria | Non descrive bene una prova parziale né il costo di escluderla |
| Due elementi confrontabili per la stessa query | Ordinamento a coppie o regressione della differenza dei punteggi di un docente | Il margine del docente può essere mal calibrato. Non confrontare richieste diverse |
| Lista con gradi affidabili | [Perdite per liste come LambdaLoss](https://sbert.net/docs/package_reference/cross_encoder/losses.html) | Ottimizzare nDCG non assicura la presenza congiunta delle fonti |
| Gruppo di prove indivisibile | Ordinare gruppi ammissibili dopo l'espansione delle dipendenze | Se il gruppo supera il budget occorre una regola di composizione, indipendentemente dal punteggio |

Una terza strada è l'interazione tardiva di tipo [ColBERT](https://arxiv.org/abs/2004.12832). Mantiene più rappresentazioni per documento e confronta parti della domanda con parti del testo. Valutarla solo se gli errori di dettaglio sopravvivono al recupero denso e la codifica congiunta costa troppo. Il costo aggiuntivo comprende vettori, ricostruzione e ritiro di più rappresentazioni per fonte.

## 6. Passaggio fra versioni

Applicare [C10-05](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/10-prove.md#c10-05) anche agli encoder adattati. Versionare pesi, eventuale adattatore, tokenizer, istruzioni, pooling, dimensioni, normalizzazione, metrica, segmentazione e revisioni delle fonti. Preparare una nuova generazione isolata, recuperare modifiche e ritiri intervenuti durante la costruzione, verificare le revisioni attive e cambiare il riferimento in modo atomico. Il vecchio indice è un ritorno valido solo se riallineato anche alle revoche nel frattempo avvenute.

**Decisione.** Tenere separati tre costi di sostituzione. Cambiare l'ordine a candidati invariati richiede nuova qualificazione di selezione e composizione. Cambiare lo spazio dei documenti aggiunge la migrazione dell'indice. Cambiare l'ammissibilità delle fonti è una decisione di dominio fuori dal mandato di un modello. Il primo intervento da confrontare resta la composizione corretta con modelli congelati.
