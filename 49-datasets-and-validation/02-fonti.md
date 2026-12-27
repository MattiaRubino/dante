# 49.2 · Quali dati esterni possono servire davvero

[Indice](README.md) · [Dalla storia agli esempi](03-generazione.md)

Schede, articoli e condizioni consultati il 27 dicembre 2026. Lo screening riguarda struttura, provenienza dichiarata e compatibilità del compito. Nessun corpus importato, campionato localmente o approvato. Le schede possono cambiare. Prima di qualunque eventuale uso occorre fissare la revisione dei file e ricostruire la catena delle fonti.

## 1. Italiano, inglese e azioni

| Fonte | Cosa si trova | Cosa terrei per Dante | Limite e destinazione |
|---|---|---|---|
| [Amazon MASSIVE](https://huggingface.co/datasets/AmazonScience/massive) · [studio](https://arxiv.org/abs/2204.08582) | 60 intenzioni, 55 tipi di slot, turni singoli localizzati da SLURP. Lo studio originale tratta 51 lingue, la versione 1.1 ne elenca 52. Scheda CC BY 4.0 | Confronto linguistico per orari, calendario, promemoria, formulazioni brevi e campi mancanti IT/EN | Prima scelta esterna per analisi di copertura. Manca lo stato autorizzativo e temporale di Dante. Non trasferire le classi direttamente |
| [ITALIC](https://huggingface.co/datasets/RiTA-nlp/ITALIC) | Estensione vocale italiana legata a MASSIVE, accesso condizionato, partizioni anche per parlante e rumore | Separare errori di voce, trascrizione e interpretazione se apriremo il canale vocale | Rinviare. Rischio di riusare lo stesso enunciato già incontrato nel testo |
| [Google Mobile Actions](https://huggingface.co/datasets/google/mobile-actions) | Inglese, messaggi, definizioni di strumenti e chiamate. Scheda CC BY 4.0 | Esempio ridotto di funzione e parametri, confronto futuro con FunctionGemma | Non contiene la prova di un mandato Dante. Il visualizzatore indica circa 9.650 righe in un contenitore train, la colonna `metadata` distingue train ed eval |
| [Salesforce xLAM 60k](https://huggingface.co/datasets/Salesforce/xlam-function-calling-60k) · [APIGen](https://arxiv.org/abs/2406.18518) | Chiamate sintetiche, 3.673 API in 21 categorie nello studio. Scheda CC BY 4.0 con passaggio di accesso | Verifiche di formato, esecuzione controllata e significato. Eventuale confronto generale per più argomenti | Una chiamata eseguibile può essere fuori ambito. Non convertire in esempi di scrittura autorizzata |
| [ReDiX xLAM italiano](https://huggingface.co/datasets/ReDiX/xlam-function-calling-60k-ita) | Si dichiara traduzione di xLAM, CC BY 4.0 sulla scheda | Analisi linguistica condizionata alla ricostruzione delle corrispondenze con l'originale | Non usarlo per valutare l'italiano dopo apprendimento sugli originali inglesi. Verificare anche la produzione della traduzione e gli obblighi a monte |
| [ToolACE](https://huggingface.co/datasets/Team-ACE/ToolACE) · [metodo](https://arxiv.org/abs/2409.00920) | Dialoghi sintetici, diversificazione degli strumenti e validazione combinata. Scheda Apache 2.0 | Metodologia per assenza di funzione, selezione, ambiguità e controlli indipendenti | Usare prima il metodo. Il vocabolario delle funzioni non coincide con i profili Home |
| [Salesforce APIGen-MT-5k](https://huggingface.co/datasets/Salesforce/APIGen-MT-5k) | Conversazioni multi-turno, scheda CC BY-NC 4.0 | Studiare come cambiano gli argomenti quando l'utente rettifica | Escluso dalla filiera destinata al prodotto commerciale in assenza di diritti ulteriori |
| [EU Multilang Tool Calling](https://huggingface.co/datasets/stindardlogic/eu-multilang-tool-calling-180k) | La copertura dichiarata riguarda ungherese, bulgaro, greco, croato, slovacco e sloveno | Mostra perché verificare le lingue per configurazione | Fuori dal primo confronto IT/EN |
| [NERMuD](https://huggingface.co/datasets/sapienzanlp/nermud) | Estrazione di entità in italiano in più domini | Eventuale diagnostica per un estrattore di entità | Un nome riconosciuto non risolve il titolare, la serie, il ramo o la validità. Rinviare |

**Esempio di conteggio.** Per italiano e inglese di MASSIVE le suddivisioni riportano ciascuna 11.514 unità di addestramento, 2.033 di validazione e 2.974 di test, ossia 16.521 per lingua. Le 33.042 righe sommate rappresentano localizzazioni collegate. Conservare l'ID sorgente con la lingua come attributo, controllare eventuali adattamenti culturali e rispettare le partizioni originali. Se manca un collegamento affidabile, isolare tutta la derivazione dal confronto riservato. Una traduzione che cambia la lettura di un'ora o di un giorno richiede una nuova annotazione.

### Traduzione semantica verso Dante

| Cosa un dataset generico può etichettare | Informazione aggiuntiva indispensabile | Uso ammesso nello studio |
|---|---|---|
| Impostare un promemoria, venerdì alle 18 | È un esempio citato? È un invito a verificare disponibilità? Destinazione, condizione e durata del mandato? | Candidato di intenzione, nessuna autorizzazione ereditata |
| Cambiare l'evento indicato | Quale oggetto, quale versione, singola occorrenza o serie, sola anteprima? | Prova di estrazione, esclusione dei campi privi di fonte |
| Annotare un nome | È il richiedente, una terza persona o il titolo di una cosa? È una dichiarazione attuale? | Conservare il riferimento testuale, rimandare l'identità al dominio |
| Rispondere con una funzione JSON valida | Il comando era necessario? È stato confermato, eseguito una sola volta e ricevuto? | Test di forma isolato, nessun credito automatico per l'effetto |

## 2. Memoria, ricerca, controllo dello stato

| Fonte | Meccanismo interessante | Cosa manca per qualificare Dante |
|---|---|---|
| [LongMemEval](https://arxiv.org/abs/2410.10813) · [versione cleaned](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) | 500 domande, distribuzione su più sessioni, aggiornamenti, ragionamento temporale e astensione. La scheda cleaned dichiara MIT | Consentire alternative sufficienti, revoca durante la lettura, titolari e rami diversi. Tenere esterno alla formazione del candidato valutato |
| [LoCoMo](https://arxiv.org/abs/2402.17753) · [licenza del repository](https://github.com/snap-research/LoCoMo/blob/main/LICENSE.txt) | Memoria di conversazioni lunghe con cronologia ed eventi | Il testo ha un ciclo diverso dal fatto adottato. CC BY-NC 4.0, riferimento metodologico per il progetto commerciale |
| [BEIR](https://arxiv.org/abs/2104.08663) · [recupero in italiano](https://aclanthology.org/2024.clicit-1.73/) · [mMARCO](https://huggingface.co/datasets/unicamp-dl/mmarco) | Confronto fra lessicale e denso, domini diversi, disponibilità di materiale tradotto | Una pagina rilevante non equivale a un insieme completo di prove ammesse. Verificare fonte di ciascuna collezione e condizioni dei testi a monte prima del riuso |
| [τ-bench](https://arxiv.org/abs/2406.12045) | Verificare il risultato nello stato persistito e la ripetibilità sull'intera interazione | Controllare anche eventi intermedi. Uno stato finale ripristinato può nascondere una lettura indebita o due notifiche |
| [Apple ToolSandbox](https://github.com/apple-aiml-research/ToolSandbox) | Passaggi obbligatori e passaggi vietati con dipendenza dallo stato | Trasporre le dipendenze in ricevute, mandato, arresti e revisioni. Evitare di imporre una sola sequenza legittima |
| [Berkeley BFCL](https://proceedings.mlr.press/v267/patil25a.html) | Correttezza strutturale, uso di strumenti e rilevanza della chiamata | Conservare controlli sulle citazioni originali, scopo e autorità oltre alla funzione attesa |

Un benchmark pubblico può essere già stato visto dal modello base. L'assenza di sovrapposizione nei nostri file non certifica l'intero preaddestramento. Questi riferimenti sono confronti esterni e fonti di idee. La decisione locale richiede famiglie Dante inedite, conservate separatamente.

## 3. Cosa combinare dai sistemi pubblicati

- **[Notion](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto).** Ripetere lo stesso incarico in ambienti isolati con stato iniziale equivalente e calibrare i giudizi. In Dante includere anche l'istante simulato, i permessi e la data di acquisizione. Se due modelli ricevono candidati diversi, dichiarare confronto fra sistemi. Non trasferire le conversazioni dei clienti.
- **[Shopify](https://shopify.engineering/open-model-task-experts).** Prima concordare la griglia fra esperti e controllare il giudice, poi confrontare basi aperte nello stesso compito reale. Per Dante distinguere validatore formale, revisore linguistico e proprietario della regola applicativa. Un modello più grande può segnalare divergenze, non autorizzare effetti.
- **[Google ToolGrad](https://research.google/blog/toolgrad-efficient-tool-use-dataset-generation-with-textual-gradients/).** Costruire prima una sequenza verificabile, risalire alla domanda e correggere i difetti della generazione. Aggiungere una quota di domande scritte alla cieca per scoprire le formulazioni che il generatore non immagina. L'esempio più utile può avere zero azioni.
- **[APIGen](https://arxiv.org/abs/2406.18518), [ToolACE-MT](https://arxiv.org/abs/2508.12685).** Separare la costruzione del piano e la sua realizzazione linguistica, controllare chiamate e dipendenze. Nei casi Dante il piano annotato rimane privato e il testo destinato al modello contiene solo quanto concesso dal profilo.
- **[Ricerca sulla ricorsione dei dati sintetici](https://arxiv.org/abs/2404.01413).** Conservare un nucleo originale stabile e la genealogia delle aggiunte. Accumulare materiale curato o sostituirlo con generazioni successive sono condizioni diverse. Il risultato pubblicato non garantisce qualità per generazioni ricorsive in Dante.

## 4. Diritti e tracciabilità delle derivazioni

Proposta prudenziale per un prodotto potenzialmente a pagamento. La licenza del codice di una libreria, quella dei pesi del generatore, quella del corpus, le condizioni del servizio e i diritti sui singoli contenuti sono verifiche distinte. Una scheda con [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) richiede di predisporre attribuzione, collegamento alla licenza e indicazione delle modifiche per gli usi pertinenti. L'etichetta non risolve eventuali diritti mancanti a monte.

| Passaggio | Evidenza da registrare | In caso di dubbio |
|---|---|---|
| Origine | URL, autore, revisione, data, configurazione, impronta, condizioni accettate e fonte a monte | Solo citazione e analisi della tecnica |
| Trasformazione | Traduzione, strumento o modello, licenza, operatore, genitori, modifiche, filtri | Quarantena della discendenza |
| Destinazione | Lettura, valutazione interna, addestramento, distribuzione dati, distribuzione pesi, servizio commerciale, ciascuna separata | Abilitare solo la destinazione dimostrata |
| Ritiro | Elenco delle versioni di corpus, adattatori, modelli e risultati dipendenti | Bloccare ulteriore uso, verificare sostituzione o ricostruzione da base pulita |

Per un eventuale insegnante via API ricontrollare il contratto effettivamente applicabile. L'[accordo OpenAI](https://openai.com/policies/services-agreement/) contempla limiti sui modelli concorrenti ed eccezioni specifiche, incluse condizioni per classificazione o organizzazione interna. I [termini Gemini API](https://ai.google.dev/gemini-api/terms) e i [termini commerciali Anthropic](https://www.anthropic.com/legal/commercial-terms/) prevedono proprie restrizioni relative allo sviluppo di servizi o modelli concorrenti. Nessuna deduzione automatica sull'ammissibilità di Dante. L'accesso a un servizio di inferenza non basta per assumere il diritto di trasferire gli output nei pesi di un altro prodotto.

**Scelta per partire.** Storie create appositamente, regole Dante, parafrasi umane indipendenti e, solo se conveniente, un generatore locale con diritti verificati. Nessun requisito di importare un dataset pubblico o di acquistare generazioni. Per ogni corpus esterno futuro confrontare prima il riferimento senza quel corpus e poi una sola aggiunta alla volta. Se migliora il formato ma peggiora il rispetto delle negazioni o la copertura IT, escluderla.
