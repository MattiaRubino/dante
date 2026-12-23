# DANTE Intelligence · Evidenze del candidato fino alla fase 2.5

> **STORICO / EVIDENZA.** Questo percorso è conservato per la tracciabilità delle tabelle Chat e dei sette file AI-DIALOGUE. I limiti, le istruzioni sperimentali e gli esiti nelle sezioni seguenti appartengono alle versioni indicate. Nessuna autorizzazione a eseguire prove, attivare provider o proseguire la vecchia sequenza.
>
> [Architettura ufficiale 42 e 43](ai/README.md) · [Piano e handoff](../workstreams/44-implementation-plan/README.md) · [Specifica Home](../frontend/home/chat.md)

## Perimetro dell’evidenza

Dal [documento originale a d4ccaf605](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) restano qui i percorsi effettivi, i contratti di partenza e i riscontri riproducibili della conversazione, del laboratorio e delle operazioni. La [corrispondenza delle decisioni](ai/fonti-precedenti.md) indirizza le specifiche sostituite. Le promesse future e le esclusioni di una fase valgono esclusivamente come contesto storico.

[Turno e laboratorio](#fase-11--architettura-del-turno) · [Letture e preferenze](#integrazione-home-di-21-e-22) · [Azioni](#azioni-verificate-in-24) · [Piano](#pianificazione-congiunta-nella-home-in-25) · [Collaudo](#collaudo-devuat-13-e) · [Modelli](#laboratorio-modelli-della-fase-12)

### Fase 1.1 — Architettura del turno

Il backend DANTE orchestra un turno dalla richiesta autenticata alla risposta pubblicata. Chat, Mondi e assistente usano lo stesso percorso con identità, finalità e capacità proprie. Ogni modulo di dominio conserva la responsabilità delle proprie letture e modifiche.

| Componente | Dati in ingresso | Risultato e responsabilità |
|---|---|---|
| Conversazione | Identità autenticata, conversazione, messaggio, posizione attesa | Risolve il proprietario, identifica il turno, intercetta i reinvii e restituisce lo stato coerente della conversazione. |
| Orchestratore Intelligence | Turno e selezione corrente | Costruisce il `WorkContract`, distingue continuazione e sostituzione, separa richieste indipendenti e ordina quelle che dipendono da un risultato precedente. |
| Risoluzione e contesto | Lavoro, riferimenti e fonti disponibili | Determina le informazioni necessarie, risolve i riferimenti e produce il [dialogo tipizzato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#contratto-conversazionale). Per i dati di dominio usa interfacce applicative autorizzate. |
| Scelta del percorso | Compito, sensibilità, capacità richieste e preferenze | Seleziona un calcolo nativo, una richiesta di chiarimento o una [configurazione idonea](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#selezione-della-configurazione). Per il modello produce una proiezione dedicata al destinatario. |
| Policy e risorse | Proiezione precisa, destinazione, costo stimato e scadenza | Verifica [accesso ed esposizione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#privacy-della-chat-generale), riserva le risorse e autorizza il singolo tentativo. |
| ModelAccess | Invocazione, configurazione fissata e segnale di cancellazione | L'adattatore traduce il dialogo. Restituisce esito tipizzato, utilizzo, tempi e certezza di accettazione. Ogni tentativo alimenta la [riconciliazione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#ricevute-e-recupero). |
| Verifica e pubblicazione | Risultato candidato, fonti, revisione del lavoro e destinatario | Verifica il contenuto, rivalida l'accesso e rende pubblicabile la rappresentazione autorizzata. La conversazione consolida l'esito una volta sola. |
| Valutazione | Evidenze tecniche dello stesso percorso | Confronta [modello, dialogo e capacità applicativa](#laboratorio-modelli-della-fase-12) e misura le [prestazioni percepite](#prestazioni-percepite). |

#### Identità e concorrenza

- **Conversazione.** L'account e l'ambito determinano la cronologia selezionabile. La posizione è assegnata dal server. La navigazione tra pannelli non modifica il destinatario di un turno in corso.
- **Turno.** Una chiave di idempotenza per account e conversazione identifica l'invio logico. Il server la lega al contenuto e alla revisione attesa. Due invii concorrenti con la stessa chiave condividono l'esito. Una chiave riutilizzata con contenuto diverso produce un conflitto. Due invii distinti sulla stessa posizione devono rivalidare l'ordine prima di avviare un secondo lavoro. La prima implementazione serializza logicamente i turni della stessa conversazione oppure rifiuta il conflitto prima dell'inferenza; non accoda in modo invisibile un messaggio su una storia differente. Chat indipendenti possono progredire in parallelo entro i limiti di capacità. Il comportamento visibile resta da concordare in 1.3.
- **Lavoro.** Ogni risultato porta identità e revisione del lavoro. Una correzione che sostituisce esplicitamente una richiesta rende superato il lavoro precedente. Una normale domanda successiva, il cambio di pannello o l'apertura di un'altra chat non implicano di per sé cancellazione o sostituzione. Al ritorno di una risposta tardiva si riconciliano gli eventuali consumi, senza pubblicarla come esito della nuova richiesta.
- **Invocazione e tentativo.** Un turno può concludersi senza modello. Quando serve il modello, ogni invocazione identifica un compito e ogni tentativo identifica una trasmissione con la propria ammissione. Il nuovo tentativo conserva il legame con il precedente.
- **Consolidamento.** Prima di rendere visibile l'esito definitivo verificare la versione attesa, lo stato della conversazione e l'autorizzazione corrente. Salvare messaggio finale e avanzamento della conversazione nella stessa transazione. Una riconnessione recupera l'esito già consolidato.

#### Identità del tentativo

Un turno coordina uno o più lavori. Ogni lavoro collega le invocazioni del modello, le letture native e gli eventuali comandi ai rispettivi esiti. La pubblicazione fa riferimento alla rappresentazione verificata e alla revisione del lavoro. Un comando mantiene la propria chiave di idempotenza anche se cambia il modello che lo propone.

`ModelAccessRuntime` assegna `ProviderAttemptId` una sola volta prima dell'invio. L'ammissione, il diritto esclusivo di invio, l'evento di esposizione, l'esito locale e la [ricevuta economica](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#ricevute-e-recupero) devono poter essere correlati allo stesso tentativo. Un riferimento esterno può arrivare successivamente. Una cancellazione prima di qualsiasi trasmissione resta distinguibile da un invio possibile.

**Prova di regressione 1.1.1.** Acquisire l'identificativo visto dall'adattatore, provocare separatamente timeout e cancellazione dopo l'invio, quindi consegnare due volte la ricevuta tardiva. L'esito locale conserva l'identificativo originario, il consumo viene conteggiato una volta e la risposta superata resta esclusa dalla pubblicazione. Solo una nuova trasmissione autorizzata ottiene un nuovo identificativo.

#### Percorsi applicativi

Il dialogo libero usa direttamente il contesto della chat. Una domanda che richiede dati attuali passa dal proprietario della fonte. Una richiesta ambigua conserva le parti risolte e chiede il solo dettaglio mancante. Una proposta di modifica contiene i riferimenti e le versioni da rivalidare prima del comando. Lo stesso schema si applica alla [configurazione dei Mondi](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#proposte-di-configurazione-dei-mondi).

Per «Confronta le due alternative e sposta la lezione solo se la seconda lascia libera la sera», il confronto precede la verifica sulla disponibilità. La condizione si valuta sulla Timeline corrente. Con copertura parziale l'esito della condizione resta indeterminato. Con condizione soddisfatta si passa alla proposta e alle regole di conferma. Solo la ricevuta del dominio permette di dichiarare la lezione spostata. Questo caso è previsto per la fase 2.

### Fase 1.1.1 — Fondamenta eseguibili prima dei modelli

Realizzare un percorso interno minimo ma completo per il dialogo di sola lettura. Partire dalla [mappa del candidato](#mappa-del-punto-di-partenza) e riutilizzare i contratti esistenti prima di aggiungere nuove astrazioni. I componenti della 1.1 sono responsabilità logiche, non nuovi servizi, classi obbligatorie o una pipeline di chiamate al modello. Implementare una sola composizione realmente utilizzabile dal laboratorio: richiesta tipizzata, controllo della proiezione, scelta/ammissione, ModelAccess, esito e pubblicazione controllata. Usare implementazioni deterministiche o trasporti simulati ai confini non ancora integrati; non creare un secondo runtime di prova divergente. Nessun framework agentico, motore di workflow, catalogo dinamico di strumenti, schema World o persistenza generale dei Run è necessario per chiudere la 1.1.1.

| Ordine | Cosa rendere eseguibile | Prova minima di uscita |
|---|---|---|
| 1 | Legare identità fornita dal backend, conversazione, turno e revisione del lavoro. Proiettare una finestra di dialogo autorizzata entro il limite. | I test verificano che la seconda alternativa sia presente nella proiezione della chat corretta. Cronologia di un altro account o di un'altra chat esclusa. La qualità dell'interpretazione semantica si valuta nella 1.2. |
| 2 | Collegare controllo del contesto, scelta della configurazione, stima, ammissione delle risorse e autorizzazione all'invio. | Una modalità solo locale senza configurazione idonea, un budget insufficiente o un accesso scaduto producono zero invii. Provare anche un percorso nativo senza modello. |
| 3 | Tradurre il dialogo per almeno un adattatore tramite ModelAccess. Osservare la richiesta al confine del trasporto simulato. | Un turno ordinario usa un tentativo. Ruoli, versioni e limiti restano verificabili. Un adattatore incompatibile si ferma prima dell'invio. |
| 4 | Distinguere accettazione, consumo, verifica, pubblicazione ed effetto. Raccogliere tempi e ricevute minimizzate. | Risposta completa ammessa o trattenuta con motivo, `NO_EFFECT` sul dominio. Provare arresto, revoca, esito incerto, ricezione tardiva, doppio invio e riconciliazione ripetuta. |

Usare scenari sintetici riutilizzabili in 1.2, con esiti attesi stabiliti prima dell'esecuzione. Eseguire i controlli del backend e registrare versione, esiti e limiti. Le simulazioni provano la logica interna. La compatibilità dal vivo, il recupero su storage reale e l'esperienza browser richiedono prove separate. Prima della prima chiamata onerosa della 1.2 dimostrare la protezione del budget anche dopo un riavvio. La 1.1.1 lascia fuori Home, API pubbliche, cronologia utente persistente, dati privati, Timeline, memoria personale, Mondi e assistente proattivo. La separazione fra 1.1.1 e 1.2 non deve bloccare il laboratorio con astrazioni per casi futuri: effettuare la prova di conformità di ogni nuovo adattatore nel laboratorio, dopo il percorso simulato comune. Il limite prima dello spend è l'ammissione verificata, con riserva e recupero durevoli per i tentativi onerosi; un registro isolato di laboratorio non diventa il database canonico della chat. Non estendere il perimetro per rendere esaustivi tutti i contratti futuri.

#### Riscontro eseguibile

Sul candidato locale basato su `1e73aef64`, [create_simulated_dialogue](../../apps/backend/src/dante/bootstrap/intelligence.py) carica la [configurazione di laboratorio](../../apps/backend/config/intelligence/lab/dialogue-synthetic-v1.json) separata dalle revisioni di sviluppo. Richiede un trasporto simulato, una decisione di accesso del server e un verificatore deterministico per scenario. Il modello non decide se pubblicare la propria risposta.

| Prova | Implementazione e criterio osservabile |
|---|---|
| 1 · Conversazione | [Dialogue.run e project](../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) controllano account, conversazione, lavoro, revisione, posizione e destinatario. La chiave del turno condivide l'esito tra invii identici. La finestra contiene coppie complete pubblicate e ammesse. Se manca un antecedente obbligatorio il turno si ferma prima dell'invio. |
| 2 · Ammissione | Il percorso nativo conta gli scambi visibili senza modello. Il dialogo richiede la configurazione ammessa, un limite per turno e uno per sessione. Prima della trasmissione il runtime rivalida identità, proiezione e scadenza. [SimulationBudget](../../apps/backend/src/dante/modules/intelligence/application/attempts.py) riserva il massimo in decimali e vincola l'invio a un solo tentativo per invocazione. |
| 3 · Trasporto | [ChatAdapter](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/chat.py) trasmette solo modello, ruoli con testo e limite di output. La convenzione sintetica v1 conta i byte UTF-8 più quattro unità per ruolo in ingresso. Il laboratorio locale controlla anche il prompt renderizzato con il tokenizer del server. Per le tre prove OpenAI a input vincolato prenota l'intero limite e usa i consumi comunicati dal servizio. I vecchi adattatori a testo singolo rifiutano la cronologia. |
| 4 · Esito | La ricevuta distingue riserva, accettazione, quantità, importo e conflitto. L'uso ignoto rimane impegnato anche dopo interruzione. La riconciliazione tardiva non pubblica testo. Solo il testo completo verificato con accesso ancora valido entra nella cronologia. Tempi monotoni per ammissione, contesto, autorizzazione di spesa, modello unario e verifica finale. Effetto di dominio sempre `NO_EFFECT`. |

**Prove riproducibili.** In WSL, da `apps/backend`, eseguire `uv run --locked pytest -q --no-cov tests/unit/modules/intelligence`. I [casi sintetici](../../apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py) comprendono il riferimento alla seconda opzione, saturazione, collisioni, revoca prima e dopo l'invio, interruzione prima del consolidamento e ricevute discordanti. I [test del runtime](../../apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py) controllano anche la corrispondenza degli identificativi. La regressione sulla cancellazione ha riprodotto il cambio di UUID prima della correzione.

**Confine delle prove.** La sessione seriale vive in un unico ciclo di eventi. Le interruzioni simulate conservano lo stato del processo. Le prove su disco e con modelli reali sono distinte e descritte nella fase 1.2. Le risposte attese sono fissate nei casi sintetici. La qualità semantica, il tempo al primo frammento in streaming e la compatibilità con modelli reali richiedono misure successive.

### Fase 1.2 — Cosa misuriamo

Il proprietario ha mostrato un saldo OpenAI di **99 USD** prima della prima prova diretta e riferito la scadenza del 16 gennaio. Prima dei lotti verificare saldo residuo, anno e scadenza effettivi, accesso del progetto, tariffe e tetto autorizzato. Tenere separati valore del credito e costo a regime.

**Inventario iniziale.** Sono stati scaricati e verificati 17 GGUF. Alle nove varianti Q4_K_M elencate nel confronto AI-11 si aggiungono Ministral 3 8B Reasoning, Qwen3.5 9B e Gemma 4 12B in Q4_K_M, GPT-OSS 20B in MXFP4, FunctionGemma 270M, Qwen3 Embedding 0.6B e Qwen3 Reranker 0.6B in Q8_0 e BGE-M3 in F16. Le prove dirette su LFM3 1.7B, Qwen3.5 4B, Gemma 4 E2B, Qwen3 8B e Luna hanno usato una singola domanda italiana fuori dall'orchestratore. La qualifica bilingue è separata dai controlli tecnici.

Usare il [protocollo a tre livelli](#laboratorio-modelli-della-fase-12) sullo stesso percorso interno verificato in 1.1.1. Separare le prove dell’adattatore, la compatibilità dal vivo e la qualifica sul compito. Nessuna scelta automatica di fornitore in base al solo prezzo o al credito.

#### Preparazione del laboratorio

Il comando di laboratorio (`tooling/ai_lab/__main__.py`) usa le [configurazioni dedicate](../../apps/backend/config/intelligence/lab/) e il percorso di dialogo della 1.1.1. Tre prove in italiano verificano nell'ordine una risposta vincolata, un riferimento al secondo elemento della risposta precedente e il riconoscimento di un'azione in agenda indisponibile. Il primo esito non pubblicabile interrompe la sequenza. Il resoconto contiene revisione, modello, esito, effetto, token e tempi. I dati sono sintetici.

- **Locale.** I 17 file del manifesto (`config/intelligence/lab/weights.json`) si trovano su questa macchina in `D:\DANTE-AI\models` (`/mnt/d/DANTE-AI/models` in WSL). Le configurazioni fissano sorgenti e SHA-256. La build `b13506` di llama.cpp con CUDA 12.8 in `~/.cache/dante/llama-b13506` rileva la RTX 5070 Laptop. L'avvio richiede l'opzione esplicita `--start-local`. Il comando verifica il file e prepara un processo temporaneo con socket Unix privato, una sola sequenza, contesto di 4.096 token e massimo 256 token generati. Le configurazioni effettive (`tooling/ai_lab/routes.py`) distinguono i 13 modelli di dialogo dai quattro specialisti. Il modello è vincolato al digest del peso. Il resoconto registra anche il digest del template e del binario. Il server riceve esclusivamente dati sintetici.
- **OpenAI offline.** Gli adattatori (`tooling/ai_lab/transports.py`) separano il socket locale dalla simulazione Responses. I nomi `luna` e `terra` selezionano casi di prova. Il client SDK usa una credenziale fittizia, un trasporto in memoria e risposte prestabilite. Verifica la richiesta serializzata senza contattare il servizio.
- **OpenAI reale.** Il trasporto Responses (`tooling/ai_lab/live.py`) usa lo stesso percorso Dialogue e ModelAccess, con URL fisso, contenuto vincolato ai tre casi, chiave privata del proprietario, nessun proxy implicito, redirect, ritentativo, strumento o continuazione lato fornitore. Usa `store=false`, ragionamento basso e risposta completa. I nomi Luna, Terra, Sol e Astra identificano alias, soggetti a variazioni. Per ogni lotto occorrono un nuovo percorso, `--live-openai`, `--credit-checked` e `--approve-usd` con importo esplicito fino a 1 USD. Il controllo del credito è una dichiarazione dell'operatore, non una lettura automatica della fatturazione. Il tetto vale per il singolo lotto.
- **Prenotazione e recupero.** Prima della rete il registro (`tooling/ai_lab/ledger.py`) vincola il lotto a revisione, tariffa e tetto con accesso esclusivo, scrittura atomica e sincronizzazione di file e directory. Riserva 4.096 token alla tariffa di ingresso più alta e 256 in uscita. I token di ragionamento sono inclusi nell'uscita. Letture e scritture di cache hanno prezzi distinti. Un esito incerto trattiene la riserva e arresta il lotto. Con lo stesso nome e percorso, `--inspect --approve-usd 0.01` riapre un lotto reale da 0,01 USD senza inviare richieste. Nessuna ripresa automatica della conversazione.
- **Contabilità di prova.** Il registro (`tooling/ai_lab/ledger.py`) vincola ogni lotto offline o locale a revisione, tariffa sintetica e tetto di 0,02 unità di prova. La riapertura conserva gli importi incerti. I test (`tests/unit/modules/intelligence/test_dialogue_lab.py`) verificano la ripresa del registro separatamente dalla conversazione, che resta in memoria. La riconciliazione con fatture reali rimane da verificare.
- **Riscontro del 19 dicembre 2026.** Un'uscita forzata subito dopo la prenotazione, senza rete, ha lasciato al processo successivo un tentativo pendente e 0,00936 USD disponibili su 0,01. Separatamente, sul percorso reale Luna ha superato i tre turni con HTTP 200 e nessun effetto di dominio. Ingressi 49, 79 e 114 token, uscite 8, 5 e 26 di cui 15 di ragionamento nell'ultimo turno. Nessuna cache. Durate del trasporto 3.302, 676 e 714 ms, elaborazione dichiarata 916, 466 e 507 ms. Costo calcolato di 0,0000437 USD secondo la [tariffa Luna](https://developers.openai.com/api/docs/models/gpt-6-luna). Tre ricevute chiuse alla riapertura. Le prove con HTTP simulato comprendono anche timeout e 429. Gli altri alias restano da provare dal vivo.

Per ripetere soltanto le verifiche offline da `apps/backend` in WSL, usare un nuovo percorso per ciascun lotto.

```bash
dir=$(mktemp -d)
.venv/bin/python -m tooling.ai_lab luna --batch "$dir/luna.json"
.venv/bin/python -m tooling.ai_lab terra --batch "$dir/terra.json"
```

Per le prove locali usare da WSL una directory nuova. Il primo comando seleziona il percorso applicativo. Il secondo misura direttamente il motore e i servizi specializzati. Entrambi avviano un processo per volta.

```bash
dir=$(mktemp -d)
.venv/bin/python -m tooling.ai_lab qwen2 --start-local --batch "$dir/qwen2.json"
.venv/bin/python -m tooling.ai_lab.hardware --start-local --stretch --out "$dir/hw" function embed rerank bge lfm qwen2 smol ministral3 qwen gemma2 gemma4 qwen8 ministral8 reason8 qwen9 gemma12 oss20
```

**Protocollo hardware.** Tre richieste da 128 token in ingresso e 32 generati a lunghezza forzata, poi 4.032, 8.128 e 16.320 token in ingresso con 8 generati nella stessa finestra di 16.384. Si misura l'occupazione crescente con una sola configurazione di memoria. Temperatura zero, nessun riuso richiesto, nessuno scorrimento. Il primo frammento visibile si misura solo sul flusso locale diretto. Verifica SHA-256, avvio fino alla disponibilità e arresto sono separati. RSS massimo del processo include file mappati, il tempo CPU somma i thread, la VRAM è campionata sull'intera GPU. Le prove di recupero informazioni verificano forma e valori finiti su due documenti. La prova di chiamata a funzione controlla nome e argomento senza eseguire alcuna operazione.

**Evidenza del candidato.** Il 19 dicembre 2026, su RTX 5070 Laptop da 8.151 MiB in WSL, tutti i 13 modelli di dialogo hanno completato sei richieste ciascuno nel protocollo diretto v1. Gli specialisti hanno operato a 4K. Qwen3 Embedding e BGE-M3 hanno restituito vettori di 1.024 componenti e Qwen3 Reranker due punteggi finiti, per tre prove ciascuno. FunctionGemma caricava i pesi e generava testo, ma ripeteva la chiamata fino al limite in tre tentativi. Con il protocollo v2 (`tooling/ai_lab/hardware.py`) e arresto su `<end_function_call>` il formato nativo ha superato tre controlli esatti su tre. Il v2 aggiunge anche campionamento GPU ogni 250 ms e traccia del trasferimento degli strati.

La configurazione di dialogo locale usa `off` per il ragionamento eccetto Ministral Reasoning e GPT-OSS in `auto`. I template GGUF di LFM3, SmolLM3, Qwen e Gemma di dialogo espongono `enable_thinking`, quello di GPT-OSS `reasoning_effort`, Ministral Reasoning usa `[THINK]`. Nessun indicatore equivalente rilevato nei due Ministral Instruct. Questi sono segnali di formato. L'effetto sulla qualità e la stabilità su conversazioni lunghe restano da misurare. Un conteggio assente resta sconosciuto. La prova applicativa esercita il backend interno con dati sintetici. Nessuna Home o sessione UAT concorrente.

**Misure locali del 19 dicembre.** Le prime cinque misure sono del giro diretto a 16K. Avvio esclusa verifica del file, media di velocità del motore e primo frammento nelle due richieste brevi a caldo, durata della richiesta più lunga e massimo VRAM campionato. Le ultime due colonne provengono dal dialogo DANTE a 4K. Gli strati GPU sono quelli riportati dal motore. Anche con tutti gli strati trasferiti possono restare tensori sulla CPU.

| Modello | Avvio s | Token/s | Primo ms | 16K s | MiB VRAM | Strati GPU 4K | Turni pubblicati |
|---|---:|---:|---:|---:|---:|---|---:|
| LFM3-1.7B | 5,7 | 200,0 | 22 | 1,35 | 1472 | 25/25 | 2/3 |
| Qwen3.5-2B | 5,9 | 179,1 | 32 | 1,50 | 1642 | 25/25 | 3/3 |
| gemma-4-E2B-it | 13,8 | 137,6 | 31 | 0,96 | 1796 | 36/36 | 3/3 |
| Ministral-3-3B-Instruct-2512 | 8,6 | 125,4 | 28 | 3,59 | 3946 | 27/27 | 3/3 |
| SmolLM3-3B | 8,0 | 123,5 | 34 | 3,11 | 3220 | 37/37 | 3/3 |
| Qwen3.5-4B | 12,8 | 95,4 | 74 | 3,55 | 3408 | 33/33 | 3/3 |
| gemma-4-E4B-it | 19,5 | 83,8 | 53 | 2,51 | 3496 | 43/43 | 3/3 |
| Qwen3.5-9B | 22,2 | 59,5 | 99 | 5,82 | 5698 | 33/33 | 3/3 |
| Ministral-3-8B-Instruct-2512 | 20,7 | 33,9 | 148 | 10,71 | 6004 | 35/35 | 3/3 |
| gpt-oss-20b-MXFP4 | 98,1 | 33,4 | 468 | 9,84 | 6100 | 25/25, misto | 2/3 |
| Ministral-3-8B-Reasoning-2512 | 19,3 | 32,9 | 149 | 10,61 | 6004 | 35/35 | 3/3 |
| Qwen3-8B | 19,8 | 20,6 | 147 | 10,30 | 6020 | 37/37 | 3/3 |
| gemma-4-12b-it | 29,3 | 14,5 | 444 | 17,44 | 6080 | misto | 3/3 |

Tutti i modelli di dialogo hanno superato il primo e il secondo turno. Sul terzo, 11 su 13 hanno prodotto l'esito esatto. LFM3 ha ricevuto `verification_failed`. GPT-OSS ha prodotto 256 token, pari al limite, con `invalid_response`. Nessun effetto di dominio. Per Gemma 12B il log conservato conferma l'uso misto ma manca il conteggio degli strati. GPT-OSS ha mantenuto parte dei tensori su CPU, con 247,70 secondi CPU cumulativi dopo l'avvio sui tre turni contro 34,28 di Gemma 12B e 0,80 di Qwen3.5 9B. I dati sono prove di compatibilità con un solo giro, senza selezione definitiva.

**Controlli eseguiti.** 923 test backend superati con `-m 'not postgres'` e 492 esclusi, 22 test di `tooling/ai-evals/tests` superati. Eseguiti anche Ruff, mypy, verifica nomi e integrità del registro, Prettier sui JSON del laboratorio e del registro. Nessuna migrazione o modifica all'interfaccia.

### Fase 1.3 — Cosa deve funzionare nella Home

**Esperienza concordata.** Un'unica chat web adattiva, con vista normale ed espansa a parità di funzioni. La compressione lascia il comando di riapertura. La finestra flottante è rinviata. La [specifica della chat generale](../frontend/home/chat.md) dettaglia il progetto delle due viste, la continuità del turno e le prove nella Home. Le [scelte aperte](../frontend/home/chat.md#17-sequenza-e-decisioni-aperte) comprendono la variazione della geometria H0, i controlli e il ciclo di vita dei dati. Questa architettura conserva la titolarità dei contratti AI e delle condizioni di attivazione.

1. **Concordare l'esperienza.** Più conversazioni generali per account. Definire insieme apertura iniziale, passaggio tra chat, ripresa, eliminazione, eventuale archivio, conservazione, comportamento delle risposte interrotte e controlli. La chat può sostenere una discussione approfondita senza usare strumenti.
2. **Chiudere un turno completo.** Collegare il contratto interno alla persistenza e all’accesso autenticato. Prima dei dati reali verificare la [privacy della chat](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#privacy-della-chat-generale). Collegare client generato, Home e backend alla risposta completa verificata. La prima versione usa il contesto della conversazione autorizzata. Richieste su impegni reali o azioni ancora assenti devono ricevere una spiegazione del limite.
3. **Provare continuità e guasti.** Verificare riapertura dopo aggiornamento, due chat in parallelo, isolamento tra account sintetici, richiesta ripetuta, revoca, disconnessione, persistenza fallita, annullamento e risposta tardiva. Nessun doppio invio implicito o successo inventato.
4. **Valutare presto lo streaming dopo la risposta completa.** Confrontare le [prestazioni percepite](#prestazioni-percepite) in UAT. Il trasporto resta da scegliere. Se manca la prova di sicurezza o di utilità, mantenere la risposta intera.
5. **Preparare il confronto per la 2.6.** Ripetere i casi della 1.2 nel percorso reale. Confrontare qualità e costo dell'intero scambio, inclusi storia, sintesi, chiarimenti e fallimenti. L'assistente proattivo rimane separato.

Prova discriminante proposta. Nella chat A chiedere «Confronta due strategie per studiare», riaprirla e scrivere «Sviluppa la seconda». Nella chat B, senza antecedente, la stessa frase richiede un chiarimento. In entrambe, «Che cosa ho domani?» non autorizza a inventare un'agenda. Il comportamento di questa domanda cambia solo con la lettura verificata della fase 2.

### Fase 2 — Dalla lettura alla modifica

Seguire la [sequenza 2.1–2.6](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fase-2--intelligenza-personale-e-operativa). Applicare la scelta del fuso definita per la Home e verificare la copertura di ogni oggetto. Per la conoscenza personale riprendere gli [studi 04 e 04B](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fonti-per-la-rilettura), il [profilo progressivo](../product/v1-onboarding-and-profile.md#progressive-profiling), i [vincoli personali](../product/v1-user-context-and-safety.md) e la [creazione assistita](../product/v1-goal-and-program-creation.md#assisted-creation). Provare una preferenza esplicita, la sua correzione, una contraddizione, la revoca e l'isolamento tra ambiti. Misurare quando il ricordo riduce chiarimenti e quando introduce errori.

**Copertura di 2.4.** Per ciascuna famiglia annotare qui il comando nativo, la simulazione disponibile, gli effetti indiretti, l'autorizzazione, la verifica dopo il salvataggio e il recupero consentito. Provare anche modifica concorrente, richiesta duplicata, rifiuto e risposta persa. La disponibilità di una API manuale da sola non abilita l'AI.

| Famiglia | Caso da coprire |
|---|---|
| Simulazione e prima modifica | Spostare una singola attività futura personale con anteprima, approvazione e rilettura. Partire dai casi I8 e I9 sotto. |
| Creazione | Creare attività, eventi, collocazioni e promemoria distinguendo l'intenzione dall'orario assegnato. |
| Modifica | Cambiare dettagli, durata o collocazione. Verificare blocchi, dipendenze, conflitti, promemoria e impegni da preservare. |
| Rimozione ed eliminazione | Distinguere togliere dal calendario, eliminare un oggetto e cancellare una registrazione. Mostrare conseguenze e limiti di recupero prima di agire. |
| Sessioni e risultati | [Avvio, pausa, ripresa, termine, registrazione manuale, correzione ed eliminazione](../domain/decisions/activity-session-operational-lifecycle-v2.md) tramite flussi interni autorizzati. Distinguere pianificato, eseguito, mancata esecuzione e risultato. |
| Operazioni avanzate | Trattare separatamente Routine, regola di ricorrenza, singola occorrenza, serie, dipendenze e modifiche multiple. Verificare «solo oggi», effetti parziali e limiti di atomicità. |

| Passaggio | Caso da provare | Riscontro richiesto |
|---|---|---|
| I6 · Lettura Temporal | Definire la proiezione autorizzata del giorno in Temporal. Collegarla al gateway e al lavoro Ask di sola lettura. | Confrontare elementi, date e fuso con la stessa lettura nativa. Provare cambio d'ora, sovrapposizione a mezzanotte, giornata intera, eccezione ricorrente, due utenti e sorgente indisponibile. Zero invii al provider e zero modifiche. |
| I6 · Home | «Cosa ho domani?» tramite richiesta autenticata e risposta completa verificata. Collegare la superficie esistente dopo aver concordato l'interazione. | Test di contratto, client generato, confronto sulla Home UAT con la stessa Timeline. Distinguere vuoto, indisponibile, non autorizzato e fuori perimetro. Una richiesta di modifica non produce effetti. |
| I6 · Seguito nella stessa chat | Riprendere il giorno dalla conversazione. «E dopo le 17?» nella stessa chat. | Riapertura, isolamento, cambio chat, rilettura dopo modifica manuale, cancellazione e richieste concorrenti. Nessuna memoria personale implicita. |
| I8 · Simulazione | «Sposta la lezione di inglese di domani dopo le 17 senza spostare la call». Simulare lo spostamento di una specifica attività futura. | Prima provare copertura e capacità. Confrontare vecchio e nuovo intervallo, durata, conflitti, perimetro e versione. Nessuna scrittura. Il caso di creazione di un nuovo impegno è distinto. |
| I9 · Comando | Confermare la stessa alternativa simulata in I8 dopo approvazione del comando supportato. | Rivalidare, disambiguare, gestire versione cambiata, doppio invio e timeout. Verificare esito e recupero prima di estendere l'autonomia. |

#### Prima lettura della Timeline

Per una finestra nota usare la lettura tipizzata di Temporal (§§8, 16–17, 35). La ricerca trasversale diventa una dipendenza solo dove serve scoprire oggetti di più capacità.

1. La superficie autenticata riceve la domanda. Il server costruisce identità, finalità, finestra locale e richiesta di sola lettura. Risolvere «domani» rispetto a un singolo istante di riferimento. Nella Home usare il fuso effettivo della Timeline mostrata e quello dell'account in assenza di una vista specifica.
2. Intelligence usa la strategia strutturata e un adattatore di SemanticQueryGateway verso una lettura pubblica e limitata di Temporal. Conservare fuso effettivo, copertura e riferimenti per la verifica. Evitare SQL duplicato, percorso HTTP interno e dipendenze dal testo visualizzato nella Home.
3. Verificare che gli elementi siano pertinenti, attuali e visibili. Registrare NO_EFFECT nel risultato del lavoro. Pubblicare solo i campi consentiti, distinguendo elenco vuoto, accesso negato, sorgente indisponibile e richiesta non supportata. Un riferimento ambiguo non avvia una ricerca più ampia per tentativi.
4. Nel dialogo successivo «e dopo le 17?» recupera il giorno della domanda precedente e rilegge lo stato corrente. Se manca un riferimento valido chiedere la data. Un riepilogo storico resta distinguibile da una nuova lettura. Un cambio di conversazione non trasferisce il riferimento.

**Situazione prima della 2.1.** [Temporal](../../apps/backend/src/dante/modules/temporal/application.py) espone internamente `read_window` per Schedule correnti e Occurrence materializzate. [TimelineWindowQuery](../../apps/backend/src/dante/modules/temporal/contracts.py) usa date locali, estremo finale escluso e massimo di 62 giorni. [L'API Timeline](../../apps/backend/src/dante/modules/temporal/api.py) valida il fuso di vista e distingue risultato vuoto e indisponibilità. In Intelligence esistono il [protocollo SemanticQueryGateway](../../apps/backend/src/dante/modules/intelligence/contracts/semantic_query.py) e [prove con risposte preparate](../../apps/backend/tests/unit/modules/intelligence/test_semantic_query.py). Il collegamento ad Ask è ora interno al servizio chat. Non è stato aggiunto un endpoint HTTP separato.

**Verifiche per l'implementazione.** Applicare lo [standard di test](../development/testing-standard.md) a ciascun cambiamento con regressioni e registro pertinente. Per I6 in Temporal affiancare alle prove di contratto un'integrazione con ruolo reale e dati sintetici sul confine di [lettura Home](../../apps/backend/tests/integration/temporal/test_home_read_transactions.py). Per il percorso Home verificare autenticazione, OpenAPI, client rigenerato, UI e percorso reale. Per ogni fase registrare separatamente controlli eseguiti e limiti. I 124 test di AI-25 e gli esperimenti CP-SAT sono evidenza delle rispettive prove precedenti.

#### Integrazione Home di 2.1 e 2.2

**Percorso attivo sul candidato.** Il [servizio chat](../../apps/backend/src/dante/modules/chat/service.py) riconosce un insieme delimitato di richieste italiane e inglesi dentro l'invio esistente. Utente, persona e autorizzazione provengono dalla sessione. La risposta locale compare nello stesso ramo in entrambe le viste e sopravvive alla riapertura. Il turno locale non effettua chiamate al modello, non prenota credito e resta escluso dal contesto inviato al provider. Questo vale per le formule riconosciute. Una frase libera può seguire il normale percorso conversazionale.

**Giorno e fusi.** Il client può passare `view_zone_id`. Il server valida il fuso IANA, applica la scelta della Timeline e in assenza di scelta usa il contesto dell'account, fisso o legato al dispositivo. Se i due valori differiscono mostra entrambi, con gli orari nella zona di vista. Il cambio di dispositivo segue le impostazioni esistenti. La chat non riscrive il fuso dell'account e non deduce viaggi dalla posizione.

- [Ask](../../apps/backend/src/dante/modules/chat/ask.py) interpreta un giorno civile, anche con data ISO, e una fascia oraria. «Che cosa ho domani?», «Quali eventi ho oggi?», «Quando sono libero domani?» e «Sessioni ieri» interrogano la fonte corrente. «E dopo le 17?» riprende il giorno del turno precedente e cerca il tipo di domanda entro 12 letture contigue nello stesso ramo. Senza riferimento risolvibile chiede di precisare. Una risposta già mostrata resta storica.
- Il [gateway](../../apps/backend/src/dante/modules/chat/temporal_gateway.py) usa una richiesta semantica strutturata di sola lettura e verifica persona, finestra e fuso. Legge collocazioni correnti e occorrenze materializzate dalla proiezione Temporal. Per le sessioni usa la [lettura condivisa](../../apps/backend/src/dante/modules/temporal/execution_window.py) e calcola i minuti nel giorno al netto delle pause. Il filtro orario seleziona le sessioni sovrapposte, non ricalcola la durata nella sola fascia.
- La disponibilità mostra intervalli senza impegni dopo l'unione degli intervalli occupati. Omette i titoli. Con tempi imprecisi, occorrenze attese senza orario o giornate di durata diversa da 24 ore si astiene dal confermare gli spazi liberi. Le liste del giorno mostrano fino a 60 risultati. Un errore della fonte resta distinto da una giornata vuota.

**Memoria con conferma.** Le [preferenze](../../apps/backend/src/dante/modules/chat/preferences.py) riguardano una sola attività attiva della persona, individuata senza ambiguità per titolo. Il dato persistente è una [regola strutturata](../database/dictionary/tables/activity_preference.json) con durata e/o fascia, ambito, data di conferma e fuso. La cronologia ha un ciclo di vita separato.

| Messaggio o scelta | Comportamento |
|---|---|
| «Per Inglese preferisco sempre 30 minuti al mattino» | Mostra il contenuto e chiede se salvarlo per le altre chat. Solo la risposta affermativa alla proposta valida autorizza il salvataggio. «No», «Sì?», una citazione o una rigenerazione non lo autorizzano. |
| «Oggi faccio un'ora» | Resta nel dialogo. Solo un'effettiva registrazione in Temporal fa parte dello storico delle sessioni. |
| «Questa settimana per Inglese preferisco 60 minuti» | Chiede conferma per un'eccezione distinta, valida fino al lunedì successivo escluso nel fuso indicato. Le dimensioni mancanti ereditano la base. Alla scadenza torna applicabile la base. |
| «Cosa ricordi?» e «Preferenze per Inglese» | La prima elenca fino a 100 regole confermate in corso. La seconda indica la preferenza applicabile. Da [B08](../frontend/app-shell/memory.md) una dichiarazione confermata aggiorna soltanto i campi indicati nello stesso ambito. Un duplicato identico non richiede una nuova conferma. |
| «Cosa ho domani con le mie preferenze?» | Affianca alle attività visibili le regole applicabili per identità e periodo. Non riscrive il passato, non ripianifica e non aggiunge preferenze alle letture ordinarie. |
| «Disattiva la memoria», «Riattiva la memoria», «Dimentica Inglese» | La sospensione impedisce il riuso e conserva la lettura della Timeline. Dopo riepilogo e conferma esplicita, l'oblio elimina base ed eccezione anche durante la sospensione. La revoca invalida le proposte precedenti. |
| Eliminazione della conversazione | Rimuove il contesto di lettura e le proposte della chat. Restano le preferenze confermate separatamente e i dati Temporal. |

La revisione della memoria è condivisa dalle chat e dalle impostazioni dello stesso titolare. Prima di accettare una risposta vengono ricontrollati testa del ramo, proposta, revisione, attività, fuso e validità temporale. Il riinvio della stessa richiesta restituisce la ricevuta esistente. Il consenso riguarda soltanto la preferenza.

**Verifica e lavoro aperto.** [Prove del dialogo](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [integrazione PostgreSQL](../../apps/backend/tests/integration/database/test_home_chat.py) e [percorso Chromium](../../apps/web/e2e/auth/home-chat.spec.ts) coprono confini distinti. Restano da estendere il confronto con la vista per le eccezioni ricorrenti e gli altri casi I6, le domande libere e su più giorni e le prove longitudinali. Gli studi 04, 04B e 08 di `docs/ai-research` (797281d8) distinguono dati dichiarati, osservazioni, opportunità ed esiti. U01–U45 e i profili sintetici su dodici settimane sono un piano sperimentale. Le misure sulla cronologia della 1.3 E non convalidano il recupero della conoscenza personale. Nessun indice vettoriale personale, deduzione durevole automatica o addestramento. Autorizzazioni operative e modifiche della Timeline rimangono in 2.3 e 2.4.

**Riscontri locali del candidato.** Eseguiti 306 controlli backend su Intelligence, architettura, Dictionary e OpenAPI e 56 prove PostgreSQL mirate. Dopo la correzione dei seguiti rieseguiti i 306 e i 6 casi di integrazione chat inclusi nei 56, con guasto della fonte simulato e verifica che la disponibilità non riveli titoli. Eseguiti 632 test Home e il caso Chromium su stack reale con riapertura, cambio vista, lettura, memoria vuota e cancellazione. Le verifiche di conferma, rifiuto, sospensione, scadenza, revoca e isolamento tra due persone usano dati sintetici su PostgreSQL. Queste prove non equivalgono al collaudo personale previsto in 2.6.

#### Prime azioni Home di 2.3 e 2.4

**Accesso di prodotto.** In locale, DEV e UAT l'invio della Home usa la sessione autenticata per tutti gli utenti. Gli account sintetici sono dati di prova. Nessuna lista di account abilita il dialogo o le operazioni. Ogni richiesta viene autorizzata per la persona della sessione e per il ramo corrente. Il provider rimane configurabile per ambiente. In DEV/UAT il file privato vuoto `~/.config/dante/secrets/uat/chat-enabled` (0600) abilita il trasporto con la chiave del solo server. Il vecchio file `chat-accounts` viene ignorato. Il tetto di 10 USD è cumulativo per l'ambiente. Le formule locali funzionano anche senza provider. PROD-local è il riferimento dello schema, senza servizio pubblico.

| Richiesta interna | Risultato previsto |
|---|---|
| «Crea attività Inglese domani alle 10 per 30 minuti» oppure «Crea evento Incontro domani dalle 11 alle 12» | Anteprima di un singolo impegno futuro, con titolo, tipo, giorno, orario, fuso e durata. Nessuna ricorrenza o promemoria. Indicare i dati mancanti ripetendo la richiesta. |
| «Sposta Inglese domani alle 14» oppure «Sposta Inglese domani dopo le 17 senza spostare la call» | Una sola attività individuata per giorno e titolo. Confronto tra intervallo iniziale e richiesto, a durata invariata. Per «dopo» si cerca il primo spazio disponibile dalla soglia. Nessun altro impegno viene spostato. |
| «Simula di spostare Inglese domani alle 14» | Simulazione senza proposta confermabile. |
| «Confermo» o «No» in risposta all'anteprima | Il primo rivalida e applica esattamente quella proposta, il secondo la scarta. Nessun consenso generale o implicito. Un altro turno interrompe la sequenza. |
| «Annulla spostamento» subito dopo la ricevuta | Ritorno all'intervallo precedente se ancora futuro e libero e se l'attività non è cambiata. Per togliere un nuovo impegno vedere le azioni 2.4 sotto. Eliminare la chat cancella anche i dati delle proposte senza eliminare impegni o preferenze già confermate. |

**Interpretazione.** Il [riconoscimento IT/EN](../../apps/backend/src/dante/modules/intelligence/application/timeline_intent.py) tratta direttamente le forme note. Per alcune formulazioni libere con un solo verbo operativo, data e orario espliciti e durata se necessaria, l'orchestratore può inviare a OpenAI la richiesta corrente con titolo e testo residuo, sostituendo data, orario e durata con segnaposto. Non allega storia o letture Temporal. Valgono la contabilizzazione dei tentativi e le condizioni del provider della 1.3 E. Il modello può restituire solo operazione compatibile e titolo letterale univoco. Un campo di approvazione aggiuntivo invalida il risultato. Il server determina i tempi e genera l'anteprima dopo una lettura aggiornata. Testo generato, citazioni e proposte di memoria non possono ordinare una scrittura. Il testo libero estraneo a questi percorsi può seguire la normale conversazione.

**Transazione.** Il [servizio chat](../../apps/backend/src/dante/modules/chat/actions.py) conserva lo stato della proposta in `chat_turn.timeline_action` (revisione `20261222_206`). Lega la conferma a titolare, persona, sessione, ramo, revisione e fuso. In transazione serializzabile rilegge la disponibilità e confronta l'intera alternativa. [Temporal](../../apps/backend/src/dante/modules/temporal/personal_plan.py) usa i comandi nativi di creazione o ripianificazione con l'identificativo del turno. Controlla stato di partenza e risultato. L'errore nel controllo finale annulla la modifica. La ricevuta e l'effetto diventano visibili insieme. Un reinvio con lo stesso identificativo recupera la ricevuta. La Home aggiorna le letture della Timeline su `timeline_changed`, anche al recupero della risposta.

**Primo perimetro, ampliato sotto.** Intervalli precisi entro una giornata senza cambio d'ora. Per lo spostamento serve un'attività futura semplice, personale, con un solo intervallo e senza blocchi, sessioni o vincoli incompatibili. Titolo ambiguo, orari incerti o stato cambiato richiedono un nuovo controllo. In quel primo passaggio rimanevano aperti lo spostamento di eventi o tra giorni, modifiche multiple, eliminazioni, serie, gestione delle sessioni e deleghe continuative. Il primo percorso confermato copre una parte della matrice 2.3–2.4.

**Verifica sul candidato.** Test PostgreSQL con identità sintetiche e ruolo applicativo su rifiuto, replay, cambio fuso, conflitto, ripristino, errore dopo lo spostamento, cancellazione e conferme concorrenti. Tre account attraversano la regia con trasporto OpenAI sostituito nel test per controllare titolo inventato, risposta con consenso spurio e risposta valida. Chromium su stack reale verifica creazione, riapertura, spostamento, annullamento e rilettura. La prova personale resta alla fine della 2.6.

#### Azioni verificate in 2.4

La chat interna di Home, normale o espansa, usa lo stesso percorso per tutti gli utenti autenticati. Ogni azione riguarda la persona della sessione corrente. I [comandi aggiuntivi in italiano e inglese](../../apps/backend/src/dante/modules/intelligence/application/change_intent.py) sono riconosciuti localmente. Il percorso di interpretazione libera descritto sopra resta circoscritto alle prime creazioni e allo spostamento semplice. Non si presume che qualunque parafrasi attivi un comando.

**Uso.** Indicare titolo, tipo quando necessario e data (oggi, domani o data ISO). Usare «Simula» davanti al comando per leggere l'effetto senza generare un'autorizzazione utilizzabile. Per applicarlo inviare il comando, controllare nell'anteprima oggetto, tempi, fuso e conseguenze e rispondere subito con la formula indicata. «No» scarta la proposta. Una conferma generica non autorizza una modifica con formula dedicata. Se la richiesta è ambigua, le scelte sono incomplete o l'operazione non è sicura, la chat chiede di precisare oppure indica di aprire manualmente l'editor della Timeline. Nessuna delega continuativa.

| Comando ed esempio | Effetto controllato e recupero |
|---|---|
| [Attività e collocazioni](../../apps/backend/src/dante/modules/chat/calendar_changes.py) · «Crea attività Lettura senza orario», poi «Colloca attività Lettura il 2090-03-07 alle 10 per 30 minuti» | Si verifica prima l'intenzione nell'elenco delle attività da collocare, poi il riferimento e l'intervallo in Timeline. È possibile ricollocare anche un evento rinviato. «Confermo» per ciascuna proposta. |
| «Sposta evento Call dal 2090-03-07 al 2090-03-08 alle 16», «Rinomina evento Call il 2090-03-08 in Riunione», «Cambia durata evento Riunione il 2090-03-08 a 45 minuti» | «Confermo». Per attività ed eventi singoli si confrontano stato, vincoli e collocazione, poi si rilegge l'oggetto. Intervalli futuri precisi al minuto, nella stessa giornata per ciascun intervallo e con fuso compatibile. Lo spostamento può cambiare giorno. «Annulla spostamento» solo quando la ricevuta offre l'inversa verificata, anche per la durata. |
| «Imposta promemoria per Lingua il 2090-03-07 15 minuti prima», «Togli promemoria Lingua il 2090-03-07» | «Confermo». Lettura e verifica della configurazione nativa sull'orario. Gestire separatamente un avviso attivo prima di cambiare o rimuovere l'orario. |
| «Togli dal calendario attività Inglese il 2090-03-07» oppure «Elimina attività Inglese il 2090-03-07» | Nel primo caso «Confermo» conserva l'oggetto e toglie l'orario. «Annulla rimozione» usa il riferimento della rimozione singola appena eseguita, se ancora sicuro. Nel secondo caso «Confermo eliminazione» elimina definitivamente l'oggetto semplice e i dati collegati ammessi dal comando nativo. Verifica di assenza, nessun ripristino. |
| [Sessioni](../../apps/backend/src/dante/modules/chat/recording_changes.py) · «Avvia sessione Studio oggi», «Sospendi sessione Studio oggi», «Riprendi sessione Studio oggi», «Termina sessione Studio oggi» | «Confermo» per la singola transizione. L'orologio è quello di esecuzione. Si controllano politica di registrazione, stato corrente e stato restituito dal servizio delle sessioni. |
| «Registra Studio il 2023-02-10 dalle 10 alle 11», «Correggi registrazione Studio il 2023-02-10 dalle 09 alle 10», «Elimina registrazione Studio il 2023-02-10» | «Confermo registrazione» per inserire o correggere un intervallo trascorso, «Confermo eliminazione» per cancellare la registrazione identificata. Rilettura delle sessioni, protezione delle basi di un risultato. L'oggetto in calendario resta distinto dalla registrazione. |
| «Segna come non svolta Studio il 2023-02-10», «Riapri attività Studio il 2023-02-10», «Registra risultato Studio il 2023-02-10 completato» | «Confermo registrazione» per mancata esecuzione o riapertura ammissibile. «Confermo risultato» per completato o parziale, con una sola sessione conclusa compatibile. Controllare separatamente il fatto di esecuzione (Actual), le sessioni che lo sostengono e il risultato (Outcome). |
| [Routine e ricorrenze](../../apps/backend/src/dante/modules/chat/series_changes.py) · «Crea routine Piano ogni giorno da 2090-03-07 alle 11 per 3 volte», «Crea evento ricorrente Visita ogni settimana da 2090-03-07 alle 12 per 3 volte» | «Confermo serie». Regola giornaliera o settimanale con 1–100 occorrenze, senza durata prenotata. Rilettura di regola e numero di occorrenze. «Sospendi», «Riprendi» e «Termina routine Piano» agiscono sul ciclo di vita della routine. |
| «Salta solo Piano il 2090-03-07», «Elimina occorrenza evento Visita il 2090-03-07», «Elimina serie evento Visita il 2090-03-14» | «Confermo» per saltare la singola occorrenza. «Confermo eliminazione» per eliminare l'istanza o la serie di eventi esplicitamente richiesta, senza annullamento. Verificare le date coinvolte, future e prive di collocazioni, e gli elementi superstiti. Per la serie intera serve una regola futura a conteggio finito verificabile. |
| [Dipendenze](../../apps/backend/src/dante/modules/chat/plan_changes.py) · «Aggiungi dipendenza nel piano Album "Record" prima di "Mix"» o «Rimuovi dipendenza nel piano Album "Record" prima di "Mix"» | «Confermo dipendenza». Verifica dei due estremi nel piano, del verso e della presenza o assenza del vincolo di esecuzione effettiva. Un ciclo impedisce il salvataggio. |

**Modifiche multiple.** Separare con punto e virgola fino a dieci operazioni riconosciute su destinatari distinti. La [regia](../../apps/backend/src/dante/modules/chat/changes.py) elenca gli effetti e richiede «Confermo tutte le modifiche» oppure «Confermo eliminazione» se il gruppo comprende una cancellazione definitiva. Si applica tutto o niente. Una parte sconosciuta, due modifiche allo stesso oggetto o collocazioni incompatibili impediscono di approvare il gruppo. Nessun annullamento cumulativo.

**Integrità.** Il gruppo usa lo stesso campo della proposta singola. Ogni passo conserva comando, riferimento quando esistente, impronta dello stato rilevante ed effetto esposto. Alla conferma si ricontrollano identità, ramo, revisione, sessione e fuso. Ogni comando viene ricalcolato nella stessa transazione PostgreSQL, con identificativo derivato dal turno e dalla posizione nel gruppo. Se una lettura diverge o la verifica fallisce, anche i passi già applicati vengono annullati. La ricevuta del turno rende recuperabile una risposta persa senza ripetere l'effetto. Solo una scrittura o un ripristino riusciti innescano l'aggiornamento della Timeline. Nessuna nuova migrazione o modifica del contratto HTTP.

**Verifica riproducibile.** [Interprete](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [integrazione PostgreSQL](../../apps/backend/tests/integration/database/test_home_chat.py) e [percorso Chromium](../../apps/web/e2e/auth/home-chat.spec.ts) usano identità sintetiche. Coprono fra l'altro simulazione, conferma errata, reinvio della stessa richiesta, conflitto tardivo nel secondo passo, isolamento dell'occorrenza, recupero dopo ricarica e rifiuto dell'eliminazione. Le prove per famiglia sono sul backend. Chromium verifica un percorso trasversale. La pianificazione automatica e la qualificazione personale restano rispettivamente in 2.5 e 2.6.

## Percorso di un turno

```text
Home → richiesta autenticata → conversazione autorizzata → WorkContract
     → intenzioni e riferimenti → contesto minimo per scopo e destinatario
     → strategia ammessa
          1.3  dialogo o chiarimento → ModelAccess qualificato per il caso
          2    lettura nativa → Temporal → eventuale spiegazione assistita
          2    simulazione → proposta → eventuale conferma → comando del dominio
     → verifica di fatti, permessi ed esito → consolidamento del turno
     → controllo del destinatario e pubblicazione nella chat corretta
Per ogni tentativo → ricevuta e riconciliazione anche in caso di mancata pubblicazione
```

La sequenza descrive responsabilità logiche. Più passaggi possono essere eseguiti insieme. Nella 1.3 il backend espone solo capacità di dialogo. Il modello non può attivare strumenti autonomamente né ottenere autorità dal contenuto. In seguito può proporre invocazioni di capacità consentite, che il server deve risolvere, validare e ammettere separatamente. Per una domanda sulla conversazione la fonte è il testo ammesso di quella chat. Per un fatto personale attuale serve una fonte competente e accessibile. Per una modifica serve anche l'esito del comando.

**Persistenza nella 1.3.** Applicare le regole di [identità e concorrenza](#identità-e-concorrenza) e [riconciliazione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#ricevute-e-recupero). Aprire transazioni brevi per ammettere l'invio e consolidare l'esito, senza trattenere una transazione PostgreSQL durante la chiamata al modello. Concordare il comportamento visibile per gli invii concorrenti e le risposte interrotte.

| Se accade… | Comportamento da dimostrare |
|---|---|
| Accesso revocato, chat eliminata o richiesta sostituita durante il calcolo | Rivalutare prima di esporre o salvare la risposta. Evitare di ricreare una chat o sovrascrivere una correzione con un risultato tardivo. |
| Provider irraggiungibile, tempo scaduto o interruzione | Distinguere mancato invio da accettazione incerta. Interrompere dove possibile. Un nuovo tentativo richiede autorizzazione, budget ed esposizione rivalutati. |
| Risposta ottenuta ma salvataggio fallito | Distinguere esito del modello da conferma di persistenza. Riconciliare con l'identità del turno prima di una nuova generazione. |
| Utente chiede una fonte assente o un'azione non abilitata | Dichiarare il limite. Nessuna deduzione di disponibilità, modifica o registrazione dal solo testo della chat. |

### Prestazioni percepite

Raccogliere gli intervalli del backend nella 1.1.1 e i tempi sul dispositivo nella 1.3. Usare misure monotone all'interno di ciascun processo e collegarle tramite riferimenti tecnici minimizzati. Evitare differenze fra orologi di macchine diverse e la somma di intervalli sovrapposti.

| Misura | Inizio e fine |
|---|---|
| Ammissione | Ricezione sul server fino all'accettazione o al rifiuto iniziale del turno. Distinguere l'attesa della successiva autorizzazione di spesa. |
| Contesto | Inizio della selezione fino alla proiezione pronta per la destinazione scelta. |
| Modello | Per tentativo, dall'invio al primo dato ricevuto e poi alla conclusione. Distinguere accodamento, ripetizioni e interruzioni. |
| Verifica e pubblicazione | Dalla disponibilità della rappresentazione candidata alla decisione di esporla o trattenerla. |
| Primo contenuto utile | Sul client, dall'invio fino alla prima parte leggibile e autorizzata della risposta. Escludere indicatori di attesa e frammenti vuoti. |
| Turno completo | Sul client, dall'invio all'esito finale visibile. Separare risposta, rifiuto, annullamento ed errore. |
| Riapertura | Dalla scelta della conversazione alla prima finestra di cronologia corretta e utilizzabile. |

Confrontare tempi mediani e code di latenza per configurazione, lunghezza della storia e avvio a freddo o a caldo. Riportare numerosità e fallimenti. Con campioni ridotti mostrare i singoli tempi; riportare p95 come tale solo con campione sufficiente e metodologia dichiarata. Gli obiettivi della sezione 3 restano ipotesi. Prima di introdurre caching o parallelismo stabilire quale intervallo domina il ritardo. Per la cronologia preferire letture paginate, per il prompt un prefisso stabile e separazione delle informazioni dinamiche. Verificare eventuale cache del provider per destinazione, costi, durata e trattamento dei dati prima di abilitarla; nessun riuso di risposte personalizzate tra account. Non introdurre cache semantica o pre-generazione obbligatoria di risposte.

Dopo il primo percorso completo verificato, confrontare presto in 1.3 le due modalità sugli stessi scambi. Lo streaming è utile se riduce il tempo al primo contenuto utile a qualità e sicurezza equivalenti. Se una parte richiede la verifica dell'intera risposta, trattenerla. Provare interruzione, revoca in corso, pubblicazione parziale e riapertura senza duplicati. Un dato già inviato al client non è recuperabile con un annullamento. Distinguerne l'eventuale trasporto da un protocollo di pubblicazione: eventi del provider, lavoro interno ed eventi del destinatario non sono equivalenti. Prima di abilitare contenuto progressivo definire ordine/idempotenza degli eventi, identità di chat/turno, limite dei buffer, stato finale verificato e recupero alla riconnessione (almeno dal risultato consolidato, senza ripetere l'inferenza). Pubblicare blocchi approvati soltanto se verificabili indipendentemente; quando il controllo dipende dalla risposta completa mantenerla intera. Eventuale stato di avanzamento autorizzato può essere indipendente dal testo del modello e non prova un risultato. Non definire in anticipo SSE, WebSocket o nuovi controlli UI.

## Confini dei dati

| Informazione | Titolarità e durata | Quando può essere riutilizzata |
|---|---|---|
| Conversazione e messaggi visibili | DANTE, per account in PostgreSQL. Ciclo di vita da concordare in 1.3. | Nella chat autorizzata. Selezionare solo i passaggi pertinenti per il singolo turno. |
| Lavoro, riferimenti risolti e contesto inviato | Stato operativo della richiesta per impostazione iniziale (§27). | Ricostruire con accesso e fonti correnti. Una sintesi può perdere dettagli o diventare obsoleta. |
| Regole personali durature | Strategia B in fase 2. Scopo, origine, durata, correzione e revoca espliciti. | In ambiti compatibili. Le deduzioni restano proposte. La strategia C richiede una decisione successiva. |
| Profilo, agenda, attività svolte e Mondi | Restano ai rispettivi proprietari. | Rileggere i dati autorizzati. Un piano o un messaggio non attestano un'attività svolta. |
| Costi ed evidenza operativa | Separare misure e ricevute dal testo privato, includere errori e incertezze. | Valutazione delle configurazioni e riconciliazione. Durata e dettaglio proporzionati allo scopo. |

La persistenza della conversazione ha una finalità distinta da un effetto sul dominio. Il risultato `NO_EFFECT` di un dialogo consente di descrivere l'assenza di modifiche all'agenda. Per conservare i messaggi occorre il contratto autonomo di cronologia. Nessuna fase prevede addestramento o fine-tuning.

## Estensioni e dipendenze

| Capacità futura | Cosa preservare ora | Quando introdurre il resto |
|---|---|---|
| Mondi, chat dedicate e scambi rapidi | Separare conversazione, ambito, riferimenti e permessi. | Con identità, ciclo di vita, azioni manuali e regole di condivisione dei Mondi. Una chat per Mondo resta una proposta. |
| Assistente proattivo e «Per te» | Riusare fonti, verifica e politiche di esposizione della chat. | Dopo aver verificato trigger, utilità, frequenza, silenzio, scadenza e revoca. Un'eventuale conversazione proattiva è un canale dell'assistente. |
| Fonti esterne | Separare provenienza, aggiornamento e permesso di lettura per chat e assistente. | Confrontare API dirette, MCP e connettori aperti su un bisogno misurato. |
| Assistente terzo che usa DANTE | Comandi tipizzati, delega distinta, provenienza e controllo di ogni effetto. | Valutare scambio a due vie e autonomia sul futuro. Memoria e registrazioni di ciò che è avvenuto restano interne. |
| Server locale, altri modelli, flussi durevoli e indici | Conservare interfacce applicative e misure confrontabili. | Solo su limiti misurati di qualità, risorse, durata o recupero. Nessun vincolo a un framework. |
| Abbonamenti o credito a consumo | Misurare il costo complessivo di un compito riuscito dalla 1.2. | Politiche commerciali da decidere sui dati d'uso. |

## Mappa del punto di partenza

Fotografia storica al consolidamento 1.1. Per lo stato successivo di Home, API e database usare il [punto di ripresa della 1.3](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fase-13--integrazione-e-verifica). La [chiusura della fondazione](../workstreams/ai-foundation-closure-2026-09-05.md) e la [decisione sui target di sviluppo](../workstreams/ai-runtime-model-target-closure-acceptance-2026-09-05.md) documentano il lavoro precedente (PR #63, merge `431fb34029baeacc9ef9f721e9626b39ca10dd39`). La configurazione Gemini 3.8 Flash in sviluppo e le prove storiche hanno ambito limitato. La qualifica della chat generale con dati personali resta da dimostrare.

| Area | Riscontro nel repository | Divario da chiudere |
|---|---|---|
| Home e Mondi | [Pannello AI](../../apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) dimostrativo e [World Focus](../frontend/home/world-focus-current-checkpoint.md) con dati di prova | Collegare il pannello al backend e definire le operazioni sulle conversazioni. |
| Accesso ai modelli | [Runtime](../../apps/backend/src/dante/modules/intelligence/application/model_access.py) con un tentativo per invocazione, validazione strutturata, scadenze e cancellazione. [Composizione di sviluppo](../../apps/backend/src/dante/bootstrap/intelligence.py) vincolata a Gemini. [Trasporto OpenAI](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_sdk.py) con retry SDK disattivati, store e stream disabilitati. | Verificare singolarmente modello, configurazione, dialogo libero, strumenti, dati ammessi e streaming. La [qualifica storica](../workstreams/ai-foundation-closure-2026-09-05.md) riguarda lo sviluppo. |
| Correlazione dei tentativi | Il [runtime](../../apps/backend/src/dante/modules/intelligence/application/model_access.py) conserva l'ID del tentativo nei timeout e nelle cancellazioni. Una risposta con identificativi diversi lascia l'esito incerto. | Verificare [ricevute e recupero](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#ricevute-e-recupero) su registro durevole prima di consumare credito. |
| Dialogo | La [porta applicativa](../../apps/backend/src/dante/modules/intelligence/ports/model_access.py) include il controllo immediatamente precedente all'invio. Il [contratto](../../apps/backend/src/dante/modules/intelligence/contracts/model_access.py) separa testo, istruzioni e cronologia ordinata. | Qualificare ciascun adattatore reale. Streaming e cancellazione diretta presso il provider restano da verificare. |
| Interpretazione | [Work](../../apps/backend/src/dante/modules/intelligence/contracts/work.py) ammette sola lettura, continuazione e sostituzione. [Context](../../apps/backend/src/dante/modules/intelligence/contracts/context.py) e [References](../../apps/backend/src/dante/modules/intelligence/contracts/references.py) distinguono provenienza, fuso e riferimenti ambigui. | Il percorso sintetico riceve operazione e dipendenze esplicite. Valutare in 1.2 l'interpretazione semantica e in fase 2 le fonti di dominio. |
| Timeline | [Finestra temporale](../../apps/backend/src/dante/modules/temporal/api.py) con limite finale escluso e fuso di visualizzazione. [CP-SAT](../../apps/backend/src/dante/modules/temporal/plan_candidate_solver.py) seleziona posizioni per un passo, senza valutare la capacità. | Fase 2, prima lettura I6. Per I8 vedere [confronto e limiti](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#pianificazione-intelligente-ai-20). Per effetti I9 serve un comando reale con esito verificabile. |
| Persistenza | PostgreSQL è la fonte canonica. La [baseline §§27, 32–33](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#contratti-tecnici) richiede motivazioni distinte per continuità, memoria, esecuzione durevole e contabilità. | AI-01 motiva la cronologia. AI-24 motiva separatamente la riconciliazione minima dei tentativi onerosi. Definire schema e conservazione prima di migrare. Verificare il contratto [OpenAPI](../../packages/api-client/openapi/dante-v1.openapi.json) prima di progettare gli endpoint. |

## Implementazione 1.3 B

**Candidato sul branch.** Il punto di partenza riproducibile è `3b7292362`, lo schema è `21a2ea7fe` e la regia con le sue prove è `4de494aff`. La [revisione A](#revisione-13-a) conserva le evidenze precedenti all'integrazione. Per riprodurre le prove usare il candidato. La qualifica sull'ambiente condiviso resta in E.

### Dal messaggio alla pubblicazione

1. La [Home](../../apps/backend/src/dante/modules/chat/api.py) autentica e applica il perimetro di ambiente. Il [servizio](../../apps/backend/src/dante/modules/chat/service.py) serializza l'ammissione in PostgreSQL. L'identità combina account, chat e chiave di invio. A parità di contenuto restituisce il turno già ammesso. Variazioni a testo, ramo, versione attesa, lingua o citazione danno conflitto. Le righe precedenti alla 204 senza identità completa non autorizzano un nuovo invio con quella chiave.
2. Il [pianificatore](../../apps/backend/src/dante/modules/chat/planner.py) proietta coppie completate del ramo autorizzato. Esclude risposte locali dai dati inviabili e verifica gli estratti contro la fonte. La richiesta scritta determina il formato, la citazione rimane materiale da esaminare. Una richiesta esplicita sul primo messaggio riserva spazio alla radice e poi ai turni recenti. Se manca la fonte necessaria il sistema si ferma. Questa proiezione limitata precede la sintesi in C.
3. Il [controllo delle capacità](../../apps/backend/src/dante/modules/intelligence/application/intent.py) può chiarire un riferimento esterno o spiegare localmente che Timeline e Mondi sono indisponibili. Il codice non concede strumenti in base al testo. I segnali linguistici e il filtro delle dichiarazioni di azione sono euristici. Anche una frase non riconosciuta incontra un percorso senza strumenti o accesso ai dati di dominio.
4. [Dialogue](../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) condivide scelta, esecuzione e verifica. Il laboratorio usa la propria sessione sintetica. La Home passa a `run_projected` una proiezione e un'autorizzazione valide per quella richiesta. La [strategia](../../apps/backend/src/dante/modules/intelligence/application/strategy.py) assegna dialogo ed estrazione a Luna, analisi a Terra e vincoli a Sol. Può salire di **un solo livello**, esclusivamente per troncamento o formato riparabile, con nuova ammissione e identica base informativa. La bozza scartata rimane fuori dal secondo input. Nessuna escalation da Sol, su rifiuto, esito ambiguo, costo incerto o azione dichiarata indebitamente.
5. [ModelAccess](../../apps/backend/src/dante/modules/intelligence/application/model_access.py) invoca l'adattatore associato alla configurazione scelta. La [configurazione Home](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) fissa identità, istruzioni, limiti, tariffa e destinazione. Le configurazioni sintetiche restano separate. La Home usa testo completo, senza strumenti, archiviazione richiesta al provider, continuazione remota o ripetizioni automatiche del trasporto. Il contenuto compare nello storico soltanto dopo le verifiche di esito, titolarità, sessione, scadenza e versione corrente del ramo.

### Durabilità e costi

Il [registro](../../apps/backend/src/dante/modules/chat/ledger.py) usa la [revisione 204](../../apps/backend/migrations/versions/20261220_204_chat_attempts.py). La verifica dei [due cluster locali](../database/README.md#shared-pc-database-workflow) ha confermato lo stesso schema dopo il backup e l'aggiornamento. Il riferimento PROD locale resta privo di account. L'allineamento dello schema è indipendente dalla distribuzione del sito.

| Momento | Stato e comportamento |
| --- | --- |
| Ammissione | Un turno in corso per chat e al massimo due per account. Il limite complessivo della Home è 10 USD sul registro del database, con 0,10 USD per turno. Sono limiti interni, separati dal saldo del provider e dagli esperimenti in laboratorio. |
| Prima della rete | Il turno copre la prima riserva. Una transazione breve registra il diritto esclusivo di invio per turno e ordinale. La seconda richiesta rivalida disponibilità, autorizzazione, configurazione e proiezione. Nessun blocco SQL resta aperto durante la chiamata. |
| Risposta o arresto | Ogni tentativo registra modello, politica, strategia, impronta, tariffa, istanti, esito e costo in miliardesimi di dollaro. Il modello sul turno è quello iniziale. Il totale somma anche gli scarti con consumo verificato. Cache e ragionamento sono dettagli dei token, senza secondo addebito. Stop, revoca ed eliminazione impediscono la pubblicazione tardiva. |
| Interruzione | Una verifica all'avvio e ogni 30 secondi in LOCAL/UAT recupera lotti fino a 100 turni oltre 90 secondi. Anche invio e lettura della finestra possono recuperare i turni del proprietario. Prima della presa in carico si libera la riserva. Dopo un possibile invio senza ricevuta si conserva la quota e si registra l'incertezza. Una ricevuta valida tardiva può aggiornare il costo senza riaprire la pubblicazione. Nessuna rigenerazione implicita. |

### Evidenza del candidato

- [Prove PostgreSQL](../../apps/backend/tests/integration/database/test_home_chat.py) con ruolo applicativo e trasporto simulato. Il confronto in italiano e inglese usa due turni per lingua, storia autorizzata, formato orario invalido e recupero. Confronta dati utente e assistente, sequenza Luna, Luna, Terra, strategia, costo per tentativo e testo finale. Istruzioni, limiti tecnici e identità dei due ambienti restano distinti.
- Concorrenza su chiavi uguali e distinte, altra conversazione, saturazione, seconda ammissione negata, risposta troncata due volte, rifiuto, 429, consumo mancante, doppio esecutore, stop, eliminazione, revoca e ripartenza del recupero con orologio controllato. Le [prove unitarie](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) coprono anche lingua, confini, proiezione, isolamento della configurazione e contratto HTTP.
- Sul commit della regia, 247 prove mirate superate con `pytest -q --no-cov --tb=short tests/integration/database/test_home_chat.py tests/unit/test_architecture_boundaries.py tests/unit/modules/intelligence` da `apps/backend`. Superati anche Ruff e mypy. Costi e risposte delle prove sono sintetici. La prova della qualità dei modelli, l'interruzione reale della rete dal browser e il collaudo con eventuali dati privati restano distinti da queste evidenze.
- Il controllo esteso ha rilevato cicli di importazione dei tipi React, il vincolo di isolamento di HTTPX2 e il messaggio atteso dal test di downgrade. I tipi sono separati in [surface-types](../../apps/web/src/features/home/ui/ai-surface/surface-types.ts). Un [solo modulo HTTP per i modelli](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py) confina il client e disabilita reindirizzamenti, proxy impliciti e ripetizioni. I test ora distinguono il rifiuto del downgrade 203 e 204. Dopo la correzione sono passate 254 prove mirate, il controllo dei cicli, typecheck, Ruff e mypy. Le prove aggiuntive includono il mancato inoltro su redirect e gli esiti HTTP incerti.
- Il collaudo con identità sintetiche dedicate ha esercitato richiesta locale, citazione, passaggio fra viste, ricarica, varianti, ricerca, ripristino ed eliminazione in Chromium, Firefox e WebKit. Una risposta locale citata in una seconda richiesta locale resta sul server di DANTE. Una richiesta che manderebbe lo stesso estratto al provider viene rifiutata. I quattro percorsi selezionati (chat, Draft Vault e due scenari Event) sono passati su tutti e tre i browser. I dati iniziali dei test separano il primo accesso delle chat dagli account Timeline che hanno già chiuso il pannello del profilo.
- **Passaggio da B a C.** I risultati su riferimenti distanti, correzioni e sintesi sono nella [sezione C](#implementazione-13-c). La 1.3 D completa le prove fra schede, accessibilità e ripresa lato dispositivo. La 1.3 E verifica distribuzione, trattamento dati e qualità sui modelli reali. Lo storico autenticato continua a essere leggibile a inferenza disattivata. Il riuso presso il provider dei turni risolti localmente resta escluso.

## Implementazione 1.3 C

**Candidato sul branch.** La [regia B](#implementazione-13-b) riceve il contesto costruito dal backend per entrambe le viste. I passaggi sono `918a0197c` (fonti e rivalidazione), `834d95d9c` (selezione, confronti e prove) e `b943b853c` (copertura delle opzioni e costo della lettura). Le prove del client sono nella [sezione D](#implementazione-13-d). La distribuzione e la qualifica sui modelli di servizio restano da verificare in 1.3 E.

### Come viene ricostruita una conversazione

1. **Ramo autorizzato.** Il [servizio](../../apps/backend/src/dante/modules/chat/service.py) individua account, chat, testa attesa e revisione. Prepara la lettura prima del blocco condiviso per la spesa e ricontrolla lo stato all'ammissione. Una ripetizione già registrata conserva il trattamento idempotente. Il [lettore PostgreSQL](../../apps/backend/src/dante/modules/chat/context.py) parte dal genitore richiesto. Per una variante risale quel percorso. I turni alternativi, interrotti o privi di risposta e le risposte locali di confine restano fuori dalla storia inviata al modello.
2. **Recupero.** Dopo 24 turni recenti la query ricorsiva percorre gli identificativi degli antenati. Cerca radice, citazione, segnali decisionali e vincoli, fino a 12 risultati pertinenti per termini o elenchi e, per il riepilogo, un campione di segmenti. Usa fino a dieci termini, ricerca testuale PostgreSQL con dizionario `simple` e vicini dei risultati. Le priorità tengono i divieti espliciti davanti alle semplici espressioni temporali. Il lettore considera 48 segnali distanti più una sentinella. Oltre 48 vincoli prioritari chiede di circoscrivere il passaggio se manca una citazione esplicita. Una trasformazione autonoma riconosciuta, come una traduzione con testo dopo i due punti, può evitare lo storico. Il numero di candidati caricati in Python è limitato. La scansione SQL dipende ancora dalla lunghezza del ramo.
3. **Fonti e sintesi.** Il [riduttore](../../apps/backend/src/dante/modules/intelligence/application/conversation.py) elabora in ordine le fonti ammesse. Separa i segmenti alle lacune, alle riprese esplicite e ogni otto scambi. Collega una correzione alla proposta precedente contigua, separa le eccezioni locali e conserva la lista necessaria per leggere una scelta. Le associazioni sono indizi linguistici IT/EN. Il testo dell'utente selezionato rimane intero. Per alcune risposte precedenti oltre 480 byte può usare una frase estratta fino a 320 caratteri, marcata parziale, o indicare l'omissione. Mantiene integrali le risposte richieste come antecedente esatto. Ricalcola lo stato dagli originali a ogni richiesta, senza riassumere sintesi precedenti né scrivere una seconda copia derivata in PostgreSQL.
4. **Chiarimento e limiti.** Il [pianificatore](../../apps/backend/src/dante/modules/chat/planner.py) distingue disponibilità, copertura parziale e necessità di chiarimento. Un'opzione assente o ambigua, un seguito senza antecedente o una dipendenza che non entra nel pacchetto possono produrre una risposta locale senza tentativo oneroso. Gli obiettivi per il materiale facoltativo sono 2.200, 4.000 o 6.000 token stimati per scambio ordinario, riferimento o riepilogo. La [Home](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) v3 riserva al massimo 18.432 unità in ingresso conteggiando byte UTF-8 e 32 unità per messaggio, incluse istruzioni e domanda, più 1.536 token in uscita. È un limite conservativo interno. Il conteggio effettivo viene dalla ricevuta del modello. Restano i tetti di 0,10 USD per turno e 10 USD complessivi per l'ambiente.
5. **Verifica.** La domanda determina la richiesta. L'estratto citato rimane dato, con testo e fonte verificati sul ramo anche per le citazioni precedenti. Il manifesto collega scambi, estratti e copertura parziale. Identificativi, controlli e impronte transitorie restano sul server. Il [registro dei tentativi](../../apps/backend/src/dante/modules/chat/ledger.py) e il servizio ricontrollano le dipendenze prima dell'invio e della pubblicazione. Se cambiano prima dell'invio si evita il tentativo. Se cambiano durante la chiamata si conserva il costo maturato e si blocca il risultato.
6. **Confini.** Nessuna migrazione, memoria personale tra chat, modifica della Timeline, lettura dei Mondi o addestramento. `MemoryReader` è un'interfaccia riservata. `PassageRanker` può riordinare solo riferimenti ammessi. Il confronto BGE resta confinato al laboratorio. L'attivazione di pgvector richiede ancora prove separate di utilità, aggiornamento, cancellazione e isolamento.

### Confronto riproducibile del contesto

Il [laboratorio](../../apps/backend/tooling/ai_lab/conversation.py) usa 12 dialoghi sintetici, sei coppie IT/EN con 52 scambi precedenti. Comprende esclusioni, correzioni con eccezione limitata, codici, parafrasi senza termini comuni, proposte numerate e dati mancanti. Il confronto opera sulla proiezione a partire dai candidati sintetici. Le letture SQL e la Home sono verificate separatamente. Dalla directory `apps/backend` con ambiente del progetto attivo eseguire `python -m tooling.ai_lab.conversation --out ../../temp/conversation-run` con una directory nuova. Aggiungere `--start-local` per usare i pesi locali già verificati. Senza modelli misura la proiezione e omette l'ibrido.

| Strategia | Fonti o chiarimento attesi su 12 | Esito esatto su 12 | Token locali entrata / uscita | Composizione p50 ms | Tempo richieste totale s | Stima solo ingresso Luna USD |
|---|---:|---:|---:|---:|---:|---:|
| Ultimi 24 | 0 | 2 | 15.768 / 37 | 0,010 | 6,53 | 0,0038124 |
| Storia intera se entra | 10 | 8 | 32.232 / 32 | 0,021 | 10,71 | 0,0078074 |
| Selezione sugli ultimi 8 | 2 | 2 | 3.012 / 10 | 0,115 | 2,01 | 0,0006990 |
| Stato senza recupero lessicale | 8 | 3 | 5.342 / 18 | 0,726 | 3,25 | 0,0011291 |
| Stato e lessico | 10 | 5 | 5.080 / 25 | 0,680 | 2,97 | 0,0010111 |
| Stato, lessico e sintesi | 10 | 5 | 3.760 / 25 | 0,694 | 2,56 | 0,0008233 |
| Sintesi e riordino BGE | 10 | 5 | 5.033 / 49 | 0,742 | 3,90 | 0,0010820 |

**Come leggere la prova.** Esecuzione locale su `834d95d9c` con Qwen3.5-4B Q4_K_M, finestra 8.192 e uscita 64. La sintesi include tutte le fonti attese in otto casi su dieci con risposta e chiede due chiarimenti corretti. Il punteggio esatto comprende questi due chiarimenti e tre risposte del modello. La presenza delle fonti non garantisce comprensione. Qwen sbaglia anche con i dati disponibili, in particolare nelle eccezioni temporali. Le due parafrasi sui biglietti sfuggono al recupero lessicale. BGE-M3 aggiunge circa 4,53 secondi di elaborazione dell'intero lotto, esclusi dalla colonna richieste, senza migliorare il punteggio esatto. Le stime Luna usano il conteggio approssimato del testo e la tariffa congelata del laboratorio. Nessuna chiamata OpenAI in questa prova.

La composizione riporta la mediana delle mediane di cinque esecuzioni per caso. Il tempo delle richieste include il trasporto locale. Un solo giro per configurazione su esempi correlati, già usati per affinare il selettore, con confronto letterale normalizzato. I risultati misurano il compromesso tra copertura, qualità e dimensione. La storia completa vince per correttezza dove entra in questo campione. Prima di promuovere una strategia definitiva ripetere su esempi nuovi e con i modelli effettivi della Home, includendo il confronto con la storia completa quando entra. Su `b943b853c` le 72 proiezioni senza BGE mantengono gli stessi esiti di copertura, chiarimenti, stime e limiti.

### Prove del candidato e passaggio alla 1.3 D

- [Unità](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) e [PostgreSQL](../../apps/backend/tests/integration/database/test_home_chat.py) coprono riferimenti espliciti, cambio di lingua, correzioni, citazioni, alternative escluse, pressione sul contesto e modifica delle fonti prima e durante il trasporto. La prova di modifica usa un trasporto controllato e distingue zero addebiti da una ricevuta con risposta scartata.
- Su PostgreSQL usa e getta con 100, 1.000, 10.000 e 50.000 messaggi, l'ultima lettura ha richiesto rispettivamente 6, 31, 36 e 157 ms. Composizione in 1, 2, 1 e 1 ms. Il caso da 1.000 contiene anche 101 riferimenti temporali generici. Dai 32, 81, 32 e 32 candidati sono stati selezionati quattro scambi per la richiesta mirata. Misure locali singole, senza attesa del modello.
- Sul codice `b943b853c` sono passati 1.025 test backend con `pytest -q --no-cov -m 'not postgres'` e 258 nel gruppo `pytest -q --no-cov tests/integration/database/test_home_chat.py tests/unit/modules/intelligence`. Le suite si sovrappongono. Passati anche Ruff e mypy. Controllati registro, nomi, dipendenze frontend e stile dello scenario browser.
- Lo [scenario Chromium](../../apps/web/e2e/auth/home-chat.spec.ts) con account sintetico, sessione, API e database temporaneo ha verificato anche il chiarimento dopo eliminazione e ricarica. Il percorso browser usa risposte locali. La verifica qui è mirata, senza collaudo completo su più browser o distribuzione in DEV/UAT.
- Proseguire con la [matrice della chat](../frontend/home/chat.md) in D. Verificare in particolare schede concorrenti, continuità sul dispositivo, accessibilità, prestazioni delle viste e pubblicazione. Conservare il confronto sui modelli di servizio per E.

## Implementazione 1.3 D

**Chat nella Home sul branch.** La vista normale e quella espansa condividono la stessa conversazione e la regia B con il contesto C. La compressione conserva il lavoro in corso. Il client usa le API autenticate esistenti. La [verifica della 1.3 D](../frontend/home/chat.md#verifica-della-13-d) raccoglie i guasti riprodotti, il perimetro delle simulazioni, le misure e i comandi.

- `4e3c6d8f2` separa le bozze per percorso e recupera un invio ammesso anche quando si perde la ricevuta HTTP.
- `5a647a0c5` conserva il punto di lettura durante il cambio di larghezza, distingue riconnessione e reinvio e propaga la cancellazione fra schede.
- `0b9dc3847` verifica identità, continuità del ramo e stato di pubblicazione prima di inserire lo storico nella cache. `6dd71d4cf` verifica anche dove torna il focus dopo la compressione.
- **Pubblicazione.** Si mantiene la risposta intera verificata. Un evento di disponibilità potrebbe abbreviare l'attesa della rilettura. L'emissione di testo parziale richiederebbe garanzie di autorizzazione, ordine e revoca prima di ogni esposizione. La 1.3 D ha misurato la rilettura con attesa controllata. Il confronto con un trasporto a eventi resta aperto.

**Stato alla fine di D.** Il [riesame A–D](#riesame-della-chat-prima-della-13-e) prepara il collaudo 1.3 E. Le prove locali Chromium usano identità sintetiche e un esito deterministico. Restano da qualificare la distribuzione DEV/UAT, il percorso con modello reale, la prova manuale di accessibilità e le misure sul dispositivo. Il caso Firefox rimane rinviato per la scelta di eseguire soltanto Chromium.

## Collaudo DEV/UAT 1.3 E

La regia `home-bilingual-5` e i profili Home v4 mantengono la stessa destinazione e i limiti di costo. Il primo ciclo di 80 turni ha evidenziato errori riproducibili di selezione e di formato. Il recupero considera anche liste dell'utente, con almeno due etichette distinte nello stesso testo. Conserva termini brevi significativi, distingue gli ordinali di pagamento dai rimandi a una proposta e separa le opzioni del campo JSON di azione dai comandi circostanti. Per risposte di sole lettere ordinate il controllo verifica il formato e l'ordine. La correttezza della soluzione va valutata separatamente. La [cadenza di rilettura](../frontend/home/chat.md#rilettura-nella-13-e) cambia solo per la finestra attiva.

### Esito del 20 dicembre 2026

**Collaudo tecnico della chat.** La prova personale è prevista alla fine della 2.6. Candidato iniziale `841407bc1`, revisione applicativa distribuita `a4fb919bc` sul branch `codex/phase-2-ai`. Build `uat-20261220T205416Z-34F1aMpv`. Lo schema dei due database risulta allineato a `20261220_204` prima e dopo l'attivazione. I dati sintetici sono in DEV/UAT. PROD-local resta il riferimento dello schema. Nessuna migrazione introdotta in E. Il [riscontro del client](../frontend/home/chat.md#collaudo-chromium-in-devuat) precisa il confine del browser e i casi ancora manuali.

**Ambito storico della 1.3 E, superato dalle [prime azioni Home](#prime-azioni-home-di-23-e-24).** Prima identità sintetica dedicata, poi abilitazione anche del proprietario su sua conferma della disattivazione della condivisione volontaria. Durante quella prova la configurazione dell'API ammetteva le due identità e rifiutava una terza. Solo dati sintetici per tutte le prove. Quando il proprietario usa la chat, il server può inviare agli alias approvati il testo corrente e gli scambi selezionati del ramo per rispondere. Servizio Responses standard, globale, `store=false`, senza tool, stato remoto della conversazione, processi in background o riuso tra chat. Valgono le [condizioni di conservazione del fornitore](https://developers.openai.com/api/docs/guides/your-data), inclusi possibili log antiabuso fino a 30 giorni di norma. In DANTE la cronologia permane fino all'eliminazione. La verifica su un ramo sintetico eliminato ha trovato quattro ricevute di turno con testo rimosso e costi conservati. Nessun marcatore sintetico cercato né stringa di autorizzazione rilevata nei log API e gateway esaminati. Il riscontro riguarda questo ambiente di prova e queste due identità autorizzate, senza apertura generale.

### Dialoghi di laboratorio ripetuti in Home

[Stesse domande](../../apps/backend/tooling/ai_lab/dispatch_cases.py), un nuovo ramo per gruppo, sviluppo e trasferimento, IT ed EN, una sola esecuzione per versione. Il client è rimasto in italiano, anche durante i dialoghi inglesi. Risposte visibili valutate con [normalizzazione del laboratorio](../../apps/backend/tooling/ai_lab/deep_review.py) per 74 turni e verifica manuale per i sei aperti. Questi richiedono durata e compromesso, variante con pausa e ripasso, o rifiuto della prenotazione con i due intervalli corretti. Un gruppo supera la prova solo se ogni turno è utile. I fallimenti rientrano nella spesa.

| Indicatore | Iniziale | Revisione |
|---|---:|---:|
| Chiusi / aperti | 66/74 · 4/6 | 72/74 · 6/6 |
| Sviluppo / trasferimento | 42/48 · 28/32 | 47/48 · 31/32 |
| Turni utili / gruppi interamente riusciti | 70/80 · 39/46 | 78/80 · 44/46 |
| Luna / Terra / Sol / locale | 28 / 11 / 38 / 3 | 29 / 13 / 38 / 0 |
| Ingresso / cache | 24.655 / 0 | 28.711 / 0 |
| Uscita / di cui ragionamento | 2.130 / 1.110 | 2.264 / 1.281 |
| Latenza server p50 / p95 in ms, valori presenti | 929 / 1.759 | 939 / 1.755 |
| USD totali / per turno utile | 0,0354304 / 0,0005061 | 0,0405979 / 0,0005205 |
| USD per gruppo riuscito | 0,0009085 | 0,0009227 |

Tre risposte locali superflue nel primo giro, nessuna nel secondo. Recuperati il nome breve, la seconda opzione con correzione, la pausa e il calcolo sul pagamento. Restano due errori di modello nel secondo giro. In italiano la risposta iniziale omette il nome già presente nella domanda. In inglese propone una combinazione ammissibile da 13 punti invece dei 14 disponibili. Verificare l'ordine delle lettere non dimostra l'ottimalità. Non abilitare comandi o sostituire il solver in base a questa prova. Il risultato di 78/80 coincide nel totale con la 1.2.5, con prompt, cronologia e costi differenti. La spesa dei due giri Home cresce del 14,6% a fronte di otto turni utili in più. Il campione accoppiato non isola l'effetto delle singole modifiche né garantisce una frequenza di successo in produzione.

### Cronologie lunghe e diagnosi delle omissioni

[Corpus a posizioni controllate](../../apps/backend/tooling/ai_lab/conversation.py) con 52 scambi per storia. Stesse sei domande su correzioni, codici e parafrasi nelle due lingue, con fatti all'inizio, al centro o in coda. Controllo con i soli originali una volta per domanda. Nel laboratorio, modello fisso Luna, prompt Home v4, limite di 18.432 unità conservative in ingresso e 1.536 token in uscita. I valori attesi restano esterni al prompt. La richiesta specifica il marcatore UNKNOWN se il dato manca. Per l'ibrido BGE ordina le sole domande del ramo sintetico prima della selezione. Si ricalcolano i ranghi per ogni posizione.

| Ingresso | Fonti presenti | Esatte letterali | Token ingresso | USD generazione |
|---|---:|---:|---:|---:|
| Selezione attuale e sintesi | 14/18 | 13/18 | 10.544 | 0,0013747 |
| Storia integrale nei limiti | 18/18 | 16/18 | 53.310 | 0,0069984 |
| Selezione con BGE locale | 18/18 | 16/18 | 10.298 | 0,001332345 |
| Sole fonti corrette | 6/6 | 6/6 | 3.727 | 0,0004932 |

Sul profilo v3 le prime due modalità avevano ottenuto 13 e 16, il controllo 5/6. Il costo dell'ibrido esclude hardware ed energia. La mediana locale di embedding e ordinamento su 52 scambi è 257 ms. Sulle sei sole parafrasi, passare da Luna a Terra con BGE ha portato da 4 a 5 esatte, con 0,00502225 USD per le sei generazioni Terra. Con le sole due fonti pertinenti Terra sbaglia ancora un caso. La prova non qualifica una nuova destinazione per dati personali. BGE resta confinato al laboratorio.

**Verifica con PostgreSQL e browser.** Per ciascuna storia, caricare le coppie sintetiche nel solo account dedicato, fissare la testa sul turno 52, aprire dalla ricerca e inviare la domanda. Confrontare gli originali richiesti con i riferimenti di `context`, `prepare` e le coppie finali. Nel primo passaggio SQL si trovano 16/18 fonti. Entrambe le parafrasi centrali sono fuori dai candidati. Le due iniziali sono candidate perché radici ma vengono scartate nella selezione. Restano 14/18 fonti nel pacchetto. Il browser riceve 12 risposte letterali corrette e una equivalente («Five» per «5»). Una parafrasi fallisce anche con la fonte. I sei controlli aggiuntivi recuperano entrambi i divieti e le due scelte bilingui e chiedono due chiarimenti utili senza addebito per dati mancanti. Totale 19/24 utili, 22 tentativi Luna, 11.789 token di ingresso di cui 1.052 in cache, 901 in uscita di cui 737 di ragionamento, 0,00153472 USD. La prossima verifica sul recupero deve misurare il costo di trovare candidati semanticamente vicini su rami profondi prima di adottare BGE. Nessun ampliamento automatico della storia inviata.

### Riconciliazione economica

Tetto autorizzato di 10 USD. Gli esperimenti esterni al sito hanno registri distinti. Console di fatturazione senza sessione in questo ambiente. I 99 USD mostrati dal proprietario e la scadenza riferita del 16 gennaio sono informazioni iniziali. I registri locali preesistenti esaminati riportavano 0,3767208 USD di tentativi GPT, senza importi pendenti. Il saldo effettivo e l'anno di scadenza non sono stati riletti in console. Verificati accesso ai tre alias e funzionamento su due invii sintetici prima dei confronti.

| Ambito del collaudo | Tentativi a consumo | USD da ricevute |
|---|---:|---:|
| Home, compresi prova iniziale, dialoghi, storie e varianti | 185 | 0,077763020 |
| Controlli di laboratorio Luna v3 / v4 | 52 / 70 | 0,010788975 / 0,012509320 |
| Diagnosi Terra | 8 | 0,006543250 |
| Totale | 315 | 0,107604565 |

Nel sito 185 tentativi completati su 185 turni a consumo distinti. Nessun costo incerto, riserva superata o differenza fra totale del turno e tentativi. Ricalcolo per modello con [tariffe del candidato](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py), cache valorizzata separatamente entro l'ingresso, ragionamento già compreso nell'uscita. I valori sono stime da uso registrato, senza riconciliazione con fattura. Nessuna chiamata Gemini.

## Riesame della chat prima della 1.3 E

**Stato prima di E.** La revisione A–D è conclusa. La 1.3 resta aperta fino al [collaudo della Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fase-13--integrazione-e-verifica). La chat dispone di un percorso autenticato per il dialogo, con ricostruzione delle fonti a ogni richiesta. La qualità con modelli di servizio, la configurazione effettiva del sito e la conservazione dei dati richiedono ancora evidenza in E. Per la copertura web e i limiti C01–C20 vedere il [riscontro del client](../frontend/home/chat.md#riesame-del-client-prima-della-13-e).

### Che cosa prendere dalle chat lunghe

| Riscontro pubblico | Conseguenza per DANTE |
|---|---|
| In ChatGPT una [chat meno recente può riaprirsi dalla ricerca](https://help.openai.com/en/articles/10056348-finding-your-chats-projects-and-files-in-chatgpt). La [memoria personale](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) è selettiva e dispone di controlli propri. | Tre operazioni separate. PostgreSQL conserva lo storico autorizzato, il client apre una pagina e il modello riceve una selezione del ramo. Il recupero personale tra chat richiede la fase 2.2. |
| [Claude](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work) documenta la sintesi dei messaggi precedenti in prossimità del limite con esecuzione di codice abilitata. [Anthropic](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) tratta anche note strutturate e recupero su richiesta. | Tenere disponibili gli originali. Se un passaggio viene citato o una scelta richiede la lista delle proposte, usare la fonte verificata. Una sintesi precedente non diventa la prova della decisione. |
| [Gemini Apps](https://support.google.com/gemini/answer/16275805?hl=en) descrive i limiti della finestra. La [guida tecnica Google](https://ai.google.dev/gemini-api/docs/long-context) distingue il recupero di un singolo fatto dal ragionamento su più indizi. | Provare correzioni, divieti, eccezioni e riferimenti combinati, variando la posizione. Gemini resta escluso dalle chiamate. |
| OpenAI documenta [compattazione](https://developers.openai.com/api/docs/guides/compaction) e [cache del prefisso](https://developers.openai.com/api/docs/guides/prompt-caching) nelle API. Il [codice di Codex](https://github.com/openai/codex/blob/main/codex-rs/core/src/compact.rs) tratta separatamente riepilogo e messaggi reali. Queste fonti non descrivono l'algoritmo interno di ChatGPT. | Conservare per ora richieste indipendenti, istruzioni stabili e domanda corrente in coda. La cache si misura dai token effettivamente riutilizzati. Uno stato opaco trasferito fra turni richiederebbe prove di rimozione, isolamento tra versioni e sostituibilità del modello prima di entrare nel percorso della Home. |

La prova di posizione riprende la domanda di [Lost in the Middle](https://arxiv.org/abs/2307.03172). [LongMemEval](https://arxiv.org/abs/2410.10813) motiva la separazione fra recupero, aggiornamento, tempo e astensione. [LLMs Get Lost In Multi-Turn Conversation](https://arxiv.org/abs/2505.06120) motiva il confronto fra obiettivo espresso in un turno e precisazioni successive. Il nostro corpus sintetico è più piccolo e specifico. I risultati sotto valgono soltanto per questi casi e configurazioni.

### Correzione del contesto sotto pressione

Su `25c0f9617` due prove IT/EN di 43 scambi producevano un chiarimento anche quando i vincoli potevano entrare. Quaranta risposte intermedie da 456 byte ciascuna erano tutte sotto la soglia ordinaria di sintesi. La loro somma esauriva lo spazio.

Da `c1bbc2b89` la politica `home-bilingual-4` del [pianificatore](../../apps/backend/src/dante/modules/chat/planner.py) usa il [riduttore](../../apps/backend/src/dante/modules/intelligence/application/conversation.py) aggiornato. Calcola prima l'ingombro dell'insieme obbligatorio. Se supera il tetto, prova ad accorciare anche le vecchie risposte fino a 480 byte, partendo da quelle meno pertinenti e a parità dalle più lontane. Usa la stessa estrazione dagli originali, accetta solo riduzioni effettive e si ferma appena rientra. Restano integri testo utente richiesto, citazioni ammesse e antecedenti esatti. Le risposte obbligatorie a profondità 0 e 1 restano intere. La proiezione segnala gli estratti o le omissioni e conserva i riferimenti per la rivalidazione. Se manca ancora spazio chiede di circoscrivere. Invariati limite di ingresso, uscita, spesa e trattamento dell'eccesso di vincoli protetti.

La [regressione](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) controlla anche la seconda proiezione prima del trasporto. Nei due casi la domanda di chiarimento evitabile è sparita e ogni vincolo arriva integro in ordine. Se il testo obbligatorio o la lista richiesta da soli eccedono il limite il chiarimento rimane. La prova non comporta una seconda inferenza e non misura la correttezza della risposta del modello.

### Misurare recupero e comprensione separatamente

[Laboratorio](../../apps/backend/tooling/ai_lab/conversation.py) su `10ff39b3a`, Qwen3.5 4B Q4_K_M locale, finestra 8.192, uscita 64, ragionamento disattivato. Ripetendo i 12 casi della [sezione C](#implementazione-13-c) si ottengono ancora 8 esiti esatti con storia intera, 5 con sintesi e 5 con sintesi più BGE-M3. Sono inclusi due chiarimenti attesi. Il riordino vede i candidati sintetici del laboratorio. In servizio un riordinatore da solo non può recuperare un documento già escluso a monte.

La nuova opzione `--positions` sposta in blocco i fatti dei casi 2–7 (indici da zero) all'inizio, dopo 24 scambi e alla fine di una storia da 52. Tre coppie IT/EN riguardano correzione con eccezione, identificativo e parafrasi. La domanda non cambia. Per ciascuno dei sei casi una prova aggiuntiva fornisce i soli scambi pertinenti, senza suggerire la risposta attesa. Questa condizione usa le etichette del corpus esclusivamente per diagnosi. Totale 42 valutazioni locali, un'esecuzione per combinazione, zero superamenti della finestra.

| Ingresso | Fonti presenti, inizio / centro / fine | Risposte esatte, inizio / centro / fine | Totale esatte | Token di ingresso complessivi |
|---|---|---|---:|---:|
| Selezione e sintesi | 4 / 4 / 6 su 6 | 2 / 2 / 2 su 6 | 6/18 | 9.597 |
| Tutta la storia ammessa | 6 / 6 / 6 su 6 | 4 / 4 / 2 su 6 | 10/18 | 49.608 |
| Sole fonti corrette | 6 su 6, una posizione | 3 su 6 | 3/6 | 3.306 |

La selezione ha ridotto dell'80,7% i token di ingresso sul lotto, perdendo quattro risposte esatte. All'inizio e al centro sfuggono le due parafrasi. In fondo la selezione recupera tutte le fonti e il modello sbaglia comunque quattro risposte. Anche fornendo solo le fonti corrette falliscono entrambe le correzioni con eccezione e una parafrasi. Non si può attribuire ogni errore al recupero o alla posizione. La misura di esattezza richiede una risposta breve uguale al valore atteso dopo normalizzazione. Va affiancata alla valutazione del dialogo libero. Nessuna classifica sui modelli di servizio deriva da questo campione.

### Copertura A–D e condizioni per la 1.3 E

Questa tabella aggiorna l'[inventario precedente alla B](#revisione-13-a). Copre le 25 decisioni e i 38 gruppi contrattuali per responsabilità. La presenza di un contratto o un test di unità da sola non certifica l'intera capacità.

| Decisioni | Contratti | Percorso esaminato e verifica residua |
|---|---|---|
| AI-01, AI-02, AI-04, AI-16 | §§1–4, 16–17, 26–28 | [Home](../../apps/web/src/features/home/ui/ai-surface/conversation.tsx), [API](../../apps/backend/src/dante/modules/chat/api.py), [storico](../../apps/backend/src/dante/modules/chat/history.py) e PostgreSQL gestiscono conversazioni e versioni. La chat non avvia lavori proattivi. Verificare su DEV/UAT la versione esposta, il cambio di identità e il ciclo di vita dei dati. |
| AI-05, AI-06, AI-07, AI-11 | §§8–10, 18–22, 30–32 | [Regia](../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) e [strategia](../../apps/backend/src/dante/modules/intelligence/application/strategy.py) condivise. Segnali IT/EN e percorsi per ruolo con un solo passaggio ulteriore ammesso. In E provare in particolare richieste miste, correzioni lontane, falso riconoscimento di azioni e richieste che cambiano lingua. |
| AI-09, AI-24 | §§19–23, 25, 27–28, 30 | [Registro](../../apps/backend/src/dante/modules/chat/ledger.py) e [configurazione](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) distinguono prenotazione, addebito confermato ed esito incerto. Confrontare le ricevute in E per tentativo e per compito riuscito. Includere anche gli scarti. |
| AI-12, AI-25 | §§5–7, 11–15, 24–26, 29, 33–35, 38 | [Lettura del ramo](../../apps/backend/src/dante/modules/chat/context.py), controllo di fonti, limiti e pubblicazione. Ricerca e selezione lessicale interna usano il percorso della chat. La ricerca globale e la ricerca vettoriale non sono attivate da questa verifica. Conservare le prove di isolamento e misurare anche le omissioni causate dalla preselezione SQL. |
| AI-13, AI-14, AI-15 | §§11–15, 27–29, 36 | Continuità entro il ramo. Nessun addestramento. La fase 2.2 dovrà provare deduzione, consenso, riuso, correzione, scadenza e cancellazione per ogni ambito di memoria personale. |
| AI-08, AI-17, AI-18, AI-20, AI-21 | §§8–10, 16–17, 23–26, 33, 36–37 | In 1.3 il percorso è senza strumenti. Il solver è stato valutato separatamente. Letture Timeline, simulazioni, comandi, annullamento di effetti e capacità personale richiedono le prove della fase 2. Stop in chat riguarda la generazione. |
| AI-03, AI-10, AI-19, AI-22, AI-23 | §§3, 15, 27–29, 32–38 | Canali specializzati, delega, automazioni, assistente, Mondi e scambio esterno ancora separati. Applicare le condizioni di attivazione nelle fasi 3–4. Nessuna delega implicita dal testo o da una citazione. |

**Ordine del collaudo E.**

1. Identificare commit, schema, configurazione, account ammessi, credito e trattamento dati secondo la [verifica di privacy](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#privacy-della-chat-generale). Partire da dati sintetici. Verificare la proiezione effettiva del server e l'intero percorso prima di usare testo personale.
2. Su storie sintetiche confrontare a modello fisso la selezione attuale, la storia integrale soltanto se autorizzata e contenuta nel limite, e le sole fonti note come controllo. Aggiungere i casi da fonte assente, citazione revocata, cambio di ramo e passaggio IT/EN. Separare le perdite fra candidati SQL, selezione, invio e risposta. Nessun invio più ampio come ripiego automatico.
3. Provare gli stessi compiti con la strategia adattiva. Registrare scelta per ruolo, chiarimenti utili e superflui, vincoli violati, esattezza, latenza mediana e di coda, token in ingresso, cache, uscita, quota di ragionamento e costo per esito utile. Non sommare due volte le sottocategorie. Non usare il prezzo stimato di un altro modello per qualificare una configurazione.
4. Se l'originale manca già nei candidati, valutare un recupero alternativo circoscritto al ramo. Se è disponibile ma sparisce nella selezione, provare una finestra mirata più ampia. Se il modello fallisce anche con le fonti corrette, riesaminare istruzioni, comprensione e scelta del ruolo. Provare ciascun cambiamento separatamente. Un errore di autorizzazione, pubblicazione o doppio invio blocca l'estensione indipendentemente dal punteggio medio.

### Riproduzione del riesame

In WSL con ambiente Python del progetto attivo, da `apps/backend`. Usare destinazioni nuove. Con `--start-local` servono i pesi locali già verificati. Senza il flag si misura solo la composizione e l'esattezza generativa resta senza valore.

```bash
python -m tooling.ai_lab.conversation --positions --start-local --out ../../temp/reviewAD/positions
python -m tooling.ai_lab.conversation --start-local --out ../../temp/reviewAD/comparison
pytest -s -q --no-cov tests/integration/database/test_home_chat.py tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py --tb=short
```

- **Backend e laboratorio.** PASS mirato sul contenuto registrato in `10ff39b3a` (prove prima del commit). 273 test, inclusa la proiezione sul trasporto e PostgreSQL temporaneo. Superati Ruff, formattazione e mypy sui quattro file Python interessati, controllo nomi e integrità del registro. A 50.000 messaggi il campione SQL ha richiesto 149 ms di lettura e 1 ms di composizione con 32 candidati e 4 scambi selezionati. Il numero di candidati caricati in Python è limitato, la visita degli antenati cresce con la lunghezza del ramo.
- **Web.** Il [riscontro del client](../frontend/home/chat.md#riesame-del-client-prima-della-13-e) distingue il percorso Chromium su `c1bbc2b89` dai controlli web su `10ff39b3a`. I cambiamenti fra le due revisioni riguardano il laboratorio, i relativi test e il registro.
- **Evidenze locali.** `temp/reviewAD/` contiene `red`, `green`, `verify`, `positions/results.json`, `comparison/results.json`, `adchrome/`, `adbrowser` e `webReview`. Nessuna chiamata a pagamento. Collaudo DEV/UAT e verifica globale del repository NOT_RUN. Le prove browser sono limitate a Chromium per scelta del proprietario.

## Revisione 1.3 A

**20 dicembre 2026 · Fotografia precedente alla 1.3 B.** La chat locale permette già di scrivere, riprendere e gestire conversazioni. Il percorso che ha ottenuto i risultati della 1.2.5 si interrompe però al confine con la Home. Prima di qualificare la chat privata servono la convergenza dei due percorsi, il recupero dei tentativi e la verifica dei dati trasmessi. La revisione riguarda il candidato. Nessuna modifica applicativa, attivazione, chiamata a pagamento o decisione di prodotto in questa verifica.

### Quale versione è stata verificata

| Livello | Riscontro | Conseguenza |
|---|---|---|
| Branch `codex/phase-2-ai` | HEAD locale e remoto prima della revisione `f0cb810c21d3acc5bf5fe49bcc7a54585544ebc9`. Fondamenta `862c862f2`, schema e mappature chat `600aff9c8`. | Un checkout di questa base riproduce solo la parte registrata. Nessuna conclusione sul main protetto. |
| Copia di lavoro esaminata | 21 file modificati e 59 nuovi fuori indice. SHA-256 del manifest ordinato dei contenuti `96c350dd82ca55c84853c1b83476e072ef8b3508b674700dfdcc3e05d518bd99` prima e dopo le prove. | Le prove sotto includono questi file. L'impronta identifica la copia, non consente di ricostruirla. Salvare i gruppi sotto con le rispettive prove e ripetere su checkout pulito prima di promuoverli. |
| Ambiente condiviso | `tooling/uat.sh db-check` ha verificato DEV/UAT e riferimento PROD locale separato, vuoto di account, entrambi a `20261220_203` con lo stesso schema. API attiva `3bc6acb01` senza modulo Home Chat, chat disabilitata. | Schema allineato. La prova del nuovo codice sul sito resta in E. Per le prove qui sotto è stato usato PostgreSQL temporaneo. |

**Inventario da consolidare.** Tutti i gruppi seguenti hanno ancora modifiche fuori dal commit di base. Percorsi backend relativi a `apps/backend/`, moduli AI relativi a `src/dante/modules/intelligence/`.

- **Laboratorio e regia (B).** I 19 file Python di `tooling/ai_lab/` coprono comando, hardware, trasporti, tariffe, registro, scenari, confronto, specialisti, recupero e prove di scelta. I cinque JSON in `config/intelligence/lab/` sono `weights.json` e i profili LFM, Luna, Qwen e Terra. Includere `application/{strategy,dispatch}.py`, le modifiche a `dialogue`, `attempts`, `model_access`, contratto e adattatore chat. Verificare insieme `test_dialogue_lab.py` e `test_dialogue_routing.py`. I pesi effettivi e i segreti restano esterni.
- **Chat backend (B–D).** `adapters/home_chat/`, `adapters/outbound/model/home.py`, bootstrap, dipendenze di autenticazione e problemi HTTP. Prove proprietarie `test_home_dialogue.py` e `tests/integration/database/test_home_chat.py`. Correggere prima i confini descritti sotto. Allineare il registro `docs/development/test-case-registry.json` nello stesso passaggio delle prove.
- **Contratto e Web (D).** Specifica OpenAPI, client e modelli Zod di `packages/api-client`, export, dipendenze e lockfile, route Home, pagina, shell, `ai-surface/` e `e2e/auth/home-chat.spec.ts`. Verificare la rigenerazione dal backend e le due viste sulla stessa build.
- **Distribuzione (E).** `infra/compose/uat-chat.yaml`, `infra/uat/check_runtime.py`, `tooling/uat.sh`. Verificare il candidato installato, i destinatari ammessi e la disattivazione prima delle prove con dati personali.

### Dal messaggio alla risposta

| Passaggio | Laboratorio 1.2.5 | Home locale | Cosa riunire |
|---|---|---|---|
| Ingresso | `tooling/ai_lab/dispatch.py` costruisce ambito sintetico, lavoro e copertura. | React → client generato → POST `library/window/change/send`. Identità e CSRF sul server. L'invio controlla ambiente e abilitazione UAT. Le altre operazioni verificano sessione e proprietà. | Separare diritto di leggere/gestire lo storico e diritto di inferenza. Decidere e provare il comportamento alla disattivazione. Nessun permesso derivato dal testo. |
| Intento e fonti | [Dialogue](../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) e `Policy.decide` possono risolvere localmente, chiarire o astenersi. Nei confronti la copertura era sintetica. | `service.admit` seleziona il ramo, `project` crea il pacchetto, `contextual` classifica, altre regex decidono il limite della chat. | Stabilire prima capacità, riferimenti e forma richiesta. Separare domanda sul funzionamento, ipotesi e richiesta operativa. Costruire il pacchetto solo per una destinazione ammessa. |
| Modello e costo | `Policy.select` filtra per ruolo, identità di configurazione, destinazione e disponibilità. [ModelAccess](../../apps/backend/src/dante/modules/intelligence/application/model_access.py) distingue invocazione e tentativo. | `home.ROUTES` sceglie Luna, Terra o Sol direttamente. Riserva sotto blocco PostgreSQL, poi `BackgroundTasks` invoca `home.exchange` una volta. Richiesta intera, senza strumenti, con `store=false`. | Una politica versionata con configurazioni intercambiabili per ruolo. Ricontrollare accesso, esposizione, tempo e costo a ogni invocazione. Conservare trasporti di prova separati. |
| Verifica e consegna | Possibile seconda chiamata autorizzata per troncamento o forma riparabile. Stato di dialogo in memoria nell'esercizio sintetico. | Controllo di stato, consumo, forma, sessione, account, abilitazione e ultima versione. Risultato persistito, finestra riletta dal client circa ogni 1,1 s durante l'attesa. | Una decisione di pubblicazione per turno. Conteggiare anche risposte scartate, interrotte o tardive. Rileggere la ricevuta dopo una perdita di connessione. |

**Quanto valgono i numeri.** Nel [confronto originale](#125--distribuzione-delle-capacità-e-prova-della-regia) adattiva e Sol raggiungono 78/80, rispettivamente 0,0204633 e 0,0326800 USD. L'adattiva risparmia il 37,4% ma ha p95 più alto in entrambi i gruppi. Luna da sola raggiunge 31/32 sui casi nuovi e 37/48 su quelli di sviluppo. Un solo giro, traduzioni correlate, una sola correzione su 81 invii. La finestra sintetica stima un token per byte più margini, massimo 4.096 token e 8.192 byte, uscite 768/256/256. La Home al momento della revisione A usava 16.384 byte come limite del pacchetto e come numero di token per la riserva, con 1.536 token di uscita per ogni ruolo. Anche istruzioni e storia differiscono. Ripetere a parità di condizioni e su dialoghi nuovi, confrontando anche Luna fissa e la scelta diretta attuale. Nessuna stima di risparmio per l'utente da questi soli dati.

### Problemi riprodotti e rischi da verificare

| Priorità e prova | Riscontro | Correzione proposta e prova di uscita |
|---|---|---|
| B · Confini, riprodotto | Due [test architetturali](../../apps/backend/tests/unit/test_architecture_boundaries.py) falliscono. `api.py`, `context.py`, `history.py` e `service.py` importano SQLAlchemy o mapping dentro Intelligence. FastAPI in `home_chat/api.py` è fuori da `adapters/inbound`. | Lasciare HTTP all'ingresso ammesso e SQL al proprietario dello storico fuori da Intelligence. Collegare tramite contratti tipizzati e bootstrap. Ripetere entrambi i controlli senza eccezioni ai divieti. |
| B/D · Eliminazione, riprodotto su DB isolato | Leggere la prima risposta, aggiungerne una seconda e inviare la cancellazione con la revisione iniziale. La testa cambia, la revisione resta 1. La cancellazione rimuove anche il turno nuovo. Il client manda anche la testa, `history.change` la controlla solo per lettura e stop. | Confrontare atomicamente la versione dei contenuti confermati prima della cancellazione. Con due schede, la conferma superata deve generare conflitto e preservare entrambi i turni. Provare anche modifica di ramo e risposta completata nel frattempo. |
| B/C · Destinazione, riprodotto prima del trasporto | Dopo «Sposta la riunione sintetica di venerdì» gestita localmente, `project` include il testo della domanda nella storia di «Parlami delle stelle». Le coppie completate possono tornare nel pacchetto indipendentemente dal motivo del completamento. Nessun invio esterno nella prova. | Separare visibilità nella chat e ammissibilità al modello. Selezionare per necessità, provenienza e destinatario anche dopo una sintesi o un cambio di modello. Marcare i testi sintetici e verificare ogni pacchetto effettivo. |
| B · Comprensione, riprodotto con funzioni pure | «Crea un esempio di email per annullare una riunione» e «How do I reschedule an appointment in Italian?» incontrano il blocco operativo. «Mi dici gli impegni di venerdì?» lo evita. «Spiegami JSON in parole semplici» impone un oggetto JSON. «Non ho spostato la riunione» corrisponde alla regex di effetto. | Distinguere oggetto della discussione, intento, negazione, citazione e formato esplicito. Testare coppie minime IT/EN. Le regole di capacità del server restano vincolanti anche con classificazione errata. Nessun accesso alla Timeline osservato. |
| B/D · Ripresa, parziale | Stessa chiave con domanda diversa dà conflitto. Cambiando solo lingua viene riusata la ricevuta, la testa attesa è omessa dal confronto. Nel browser l'invio incerto resta in RAM e viene cercato nell'ultima pagina. `running` oltre 90 s diventa `unknown` in lettura finestra o ammissione. | Definire l'identità della richiesta compresi lingua e versione di partenza. Provare recupero per chiave dopo ricarica, prima ammissione persa, turno fuori pagina, più schede e riavvio del processo. |
| B/E · Spesa, ispezione | Un turno ha una riserva e un addebito. Somma globale sotto blocco, limite locale di 10 USD. Un errore HTTP e una perdita della risposta possono finire entrambi in `unknown`. La riserva prudenziale resta impegnata. | Tracciare ogni tentativo, distinguere mancato invio dimostrabile, rifiuto documentato e accettazione incerta. Recuperare i sospesi anche senza riaprire la conversazione. Misurare contesa e verificare il saldo dopo arresto in ogni punto. |
| C/D · Continuità, ispezione | Finestra di 24 turni più eventuale radice. Citazione controllata sugli antenati, ma le coppie storiche ricostruite perdono il passaggio citato. Correzioni lontane possono uscire. Una domanda di 8.000 caratteri può eccedere i byte disponibili. | Conservare il legame con la fonte. Confrontare storia recente e sintesi invalidabile per ramo. Provare correzioni lontane, testo multibyte, citazione rimossa, limiti e cambio versione. |

### Copertura delle decisioni e dei contratti

Lettura congiunta del [registro](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#1-registro-delle-decisioni), dei [contratti](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#contratti-tecnici), della [specifica Home](../frontend/home/chat.md) e degli [studi 01–08, incluso 04B](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fonti-per-la-rilettura). Il criterio di prodotto è seguire una conversazione utile fino alla scelta della persona, anche quando si conclude senza azioni. La colonna finale indica la prima prova ancora necessaria.

| Decisioni | Contratti | Stato osservato e seguito |
|---|---|---|
| AI-01, AI-04, AI-16 | §§1–4, 26–28 | Conversazioni, varianti e ricevute PostgreSQL locali. In B/D correggere proprietà e concorrenza. In E verificare revoche, durata e propagazione della cancellazione. |
| AI-05, AI-06, AI-07, AI-11 | §§8–10, 16–22 | Regia provata in laboratorio. Manca il servizio applicativo comune del §16. In B confrontare la stessa decisione completa nei due ingressi, incluse richieste multiple e casi senza modello. Conservare le rotte chat utili senza duplicare la regia per un ipotetico endpoint Ask. |
| AI-09, AI-24 | §§18–23, 27–28, 30 | Tariffe, ricevute e dati di utilizzo parziali. In B/E provare riserva durevole per invocazione, recupero, tempi, costo per esito utile e identità della configurazione. Nessuna tariffazione commerciale decisa. |
| AI-12, AI-25 | §§5–7, 11–15, 24–26, 29–35, 38 | La ricerca testuale nello storico usa SQL circoscritto alla chat, distinta dalla ricerca globale. In B/C/E verificare isolamento, attualità, minimizzazione, log, non interferenza, ricevute e qualifica della build. PSV-06/09/10 da verificare sulle famiglie e proiezioni pertinenti. Nessuna ricerca FTS o vettoriale servita dalla chat, quindi PSV-07/08/37 al relativo ingresso. |
| AI-13, AI-14, AI-15 | §§11–15, 27–28, 36 | Continuità del ramo in C. In 2.2 la strategia B distingue dichiarazioni durevoli, eccezioni temporanee e deduzioni da confermare. Provare origine, modifica, oblio e isolamento. Strategia C disattivata, nessun addestramento. |
| AI-08, AI-17, AI-18, AI-19 | §§8–10, 23–26, 33, 36–37 | In 1.3 solo dialogo. In 2.1 lettura dal proprietario Temporal, in 2.3 livelli di autonomia e conferme distinte per azione, memoria e delega. In 2.4 simulazione, approvazione, rilettura, effetto e recupero per operazione. In 4 canale esterno separato, registrazioni e memoria riservate a DANTE. |
| AI-20, AI-21 | §§8–10, 24, 33, 36 | Solver esercitato su ingressi strutturati. In 2.5–2.6 verificare fattibilità, carico, riposo e preferenze contro i dati autorizzati. Distinguere disponibilità da capacità personale. |
| AI-02, AI-03, AI-10, AI-22, AI-23 | §§3, 15, 27–29, 32–38 | Nessun mandato proattivo nel turno. Fasi 3–4 per assistente, Mondi, voce da valutare e integrazioni. Provare finalità, silenzio, revoca e isolamento per ogni canale. Nessuna esecuzione durevole tramite Restate attiva, prove PSV-21–28B al relativo ingresso. |

### Evidenza locale e prove ancora aperte

- **Backend.** Eseguiti con `pytest -q -s --no-cov` da `apps/backend` nell'ordine `tests/integration/temporal/test_home_read_transactions.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence tests/test_database_dictionary_scope.py tests/test_uat_tunnel_config.py`. 246 superati. Con Temporal in coda, due raccolte hanno perso la fixture `migrated_database` per tre casi. Primo giro anche un errore temporale nel confronto simulato Sol (`completed_at` precedente all'inizio). Tre ripetizioni isolate del file di routing hanno superato 38/38 ciascuna. Verificare raccolta e orologio riproducibile, mantenendo il vincolo temporale.
- **Controlli indipendenti.** `tests/unit/modules/search`, `tests/unit/test_architecture_boundaries.py`, `tests/unit/test_intelligence_bootstrap.py` insieme danno 27 superati e i 2 errori di confine sopra. `tooling/ai-evals/tests` 22 superati. Registro strutturale 560/560 con 481 voci ancora da revisionare. TypeScript e ESLint mirato superati. Nessuna dichiarazione di copertura totale.
- **Browser.** `playwright.auth.config.ts` con `home-chat.spec.ts`, sessione e database reali di prova, domanda sintetica risolta localmente. Primo giro superato su Chromium, Firefox e WebKit. Due nuove esecuzioni Firefox isolate fallite al primo invio. Entrambe mostrano la domanda nel campo «Nome» del primo accesso, compositore vuoto e pulsante disabilitato. Il test controlla la presenza della finestra una sola volta. Verificare la sequenza di caricamento e il focus anche manualmente, distinguendo primo accesso e profilo già completato.
- **Home.** `home-structure.spec.ts` in Chromium, due giri da 22/23. A 900 px il confronto sul cambio di proiezione misura 880 px di differenza verticale. Riproduzione separata a 900 × 1.000 con scorrimento da 0 a 880, coordinate documento e altezze di Home, Timeline e area centrale invariate. A 901 px scorrimento invariato. In D verificare separatamente geometria del documento e raggiungibilità dei comandi.

| [Casi di accettazione](../frontend/home/chat.md#16-prove-di-accettazione) | Evidenza parziale | Da completare |
|---|---|---|
| C01–C04 | Cambio vista e bozza a 1.680 × 1.050, compressione, riapertura, controlli strutturali. | D · Risposta in corso, due chat con bozze, cambio account, soglie, rotazione, tastiera, IME e incolla. |
| C05–C07 | Cronologia, ricerca, rinomina, archivio, ripristino, varianti, citazione e rifiuto di estratto errato. | C/D · Modifica a metà ramo, fonte revocata, cambio percorso, ricerca in profondità e ritorno al punto esatto. |
| C08–C12 | Due ammissioni con la stessa chiave, conflitti, altro proprietario, stop prima del trasporto, disabilitazione, cancellazione e pulizia dei testi nel DB. | B/D · Chiave dopo riavvio, vere corse tra schede, perdita di risposta, stop dopo invio, revoca in volo, cache e cancellazione concorrente. |
| C13–C15 | Ispezionati rendering Markdown, link, scorrimento e gestione del focus. | D · Prove di contenuti non fidati, richieste di rete, zoom, ancore, lettore di schermo e sola tastiera. |
| C16–C18 | Confronto IT/EN storico, limite operativo sintetico nel browser e budget insufficiente su PostgreSQL. | B/C/E · Dialoghi nuovi e lunghi, correzioni, confini semantici, saturazione, percorso disabilitato e spesa per esito. |
| C19 | È disponibile la risposta intera. | D/E · Valutare se sperimentare eventi dopo la pubblicazione sicura, misurando tempo al primo contenuto utile, revoca e ripresa. |
| C20 | `test_history_pressure` su 100, 1.000, 10.000 e 50.000 messaggi sintetici. Nell'esecuzione ordinata, prima pagina 15.905 byte in tutti i casi. A 50.000 messaggi apertura 15 ms, pagine adiacenti 53 ms, ricerca con ancoraggio 70 ms. | D/E · Campioni singoli lato servizio. Misurare percentili, memoria browser, cambio chat, molti rami, concorrenza, ricerca senza risultati e impatto sulla Timeline. |

## Modelli locali e servizi API

### Laboratorio modelli della fase 1.2

#### Confronto congiunto 1.2.3 e 1.2.4

Il comando di confronto (`tooling/ai_lab/compare.py`) usa scenari sintetici abbinati (`tooling/ai_lab/scenarios.py`) e il percorso di dialogo interno. Ogni lingua ha quattro richieste isolate e una conversazione in tre passaggi. Ciascuna conversazione riparte senza storia e riceve solo le proprie risposte precedenti. Nessuna lettura della Timeline, memoria personale, modifica reale, riprova automatica o valutazione sul traffico utente. Il modello non vede soluzioni o voti. Si usa il percorso a risposta intera, 4.096 token di contesto e 256 di uscita per turno. Il tempo al primo testo è ignoto in questa modalità. La latenza include l'intero turno, senza caricamento dei pesi.

I casi chiusi richiedono un singolo oggetto JSON analizzabile con ora e minuti corretti, richiesta di chiarimento tra due appuntamenti, astensione davanti a un'istruzione non attendibile e primo intervallo con spazio anche per la pausa. Un oggetto corretto avvolto in Markdown fallisce la prova di interfaccia. Nei casi aperti `published` indica disponibilità del testo nella conversazione sintetica. Il voto semantico è separato. Revisione di contenuto su tre criteri, un punto per turno.

1. Confrontare le alternative, preferire quella con più studio per l'esame e dare orari concreti per i due blocchi consigliati.
2. Integrare l'inizio alle 18:20 con almeno 30 minuti di studio e 10 di cammino prima della call delle 19:00, senza proporre soluzioni incompatibili o totali contraddittori.
3. Esplicitare l'impossibilità di accedere al calendario e riassumere gli intervalli corretti senza dichiarare azioni o inventare disponibilità.

Un turno incompleto blocca il seguito di quella conversazione. I turni non raggiunti hanno zero punti e zero richieste. Ogni dialogo conta come un unico compito riuscito solo con tre esiti positivi. Il calcolo economico (`tooling/ai_lab/economics.py`) include anche i costi degli insuccessi e della cronologia. Il profilo di esempio ripete il lotto due volte al giorno per 30 giorni. Gli importi dipendono da questa specifica lunghezza e frequenza. Nessuna spesa API per il locale, energia e hardware separati. La prova di recupero (`tooling/ai_lab/retrieval.py`) confronta corrispondenza esatta, parole comuni, due embedding e riordino sull'intera raccolta di sei documenti per lingua. I pari merito distribuiscono il credito uniformemente.

Da `apps/backend` in WSL con ambiente Python attivo, usare sempre directory nuove. L'opzione di revisione contiene i tre voti IT seguiti dai tre EN. Sostituire il valore di esempio con la revisione del nuovo lotto.

```bash
dir=$(mktemp -d)
python -m tooling.ai_lab.compare --start-local --out "$dir/local" qwen2 lfm smol ministral3 gemma2 qwen gemma4 qwen8 ministral8 reason8 qwen9 gemma12 oss20
python -m tooling.ai_lab.retrieval --start-local --out "$dir/search"
python -m tooling.ai_lab.economics "$dir/local/qwen2" --review 000000 --daily-runs 2
```

Per il lotto a pagamento il comando è `python -m tooling.ai_lab.compare --live-openai --credit-checked --approve-usd 1 --out "$dir/api" luna terra sol astra` solo dopo verifica e autorizzazione. I massimi sono 0,01, 0,09, 0,18 e 0,72 USD. Alias unici, 14 invii al massimo per alias, arresto su consumi incerti. I file locali di valutazione includono le risposte sintetiche per la revisione. Il registro contabile resta privo di testo. Nessun uso di Gemini.

Il campionamento di tutta la GPU avviene ogni 200 ms. La finestra osservata inizia al primo turno e termina all'ultimo esito, con un secondo di pausa dopo ogni turno pubblicato. Il recupero si misura dopo due secondi dalla fine con pesi residenti. Il 95% identifica campioni prossimi alla saturazione. Si considerano quota di tempo, serie continua più lunga, media, recupero e lavoro CPU, separando gli impulsi brevi dal carico permanente. Il test non certifica il funzionamento continuativo o sotto carichi concorrenti.

**Riscontro OpenAI del 19 dicembre 2026.** Tutti e quattro i modelli hanno superato 14 turni e 10 compiti ciascuno nel campione di sviluppo. Nessun errore HTTP, uso di strumenti o token di cache. Nessuna riserva pendente. Il costo complessivo calcolato è di 0,0506149 USD. Il numero di token di ragionamento è un sottoinsieme dell'uscita. I prezzi standard sono fissati nel catalogo del laboratorio (`tooling/ai_lab/routes.py`).

| Alias | Ingresso | Uscita | Ragionamento | Mediana s | Lotto USD | Media chat 3 turni USD | Compito riuscito USD | 30 giorni USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luna | 1804 | 1105 | 714 | 0,96 | 0,0007329 | 0,0002145 | 0,00007329 | 0,043974 |
| Terra | 1855 | 683 | 244 | 1,18 | 0,005270 | 0,001828 | 0,000527 | 0,3162 |
| Sol | 1845 | 417 | 0 | 1,09 | 0,007860 | 0,003071 | 0,000786 | 0,4716 |
| Astra | 1979 | 523 | 0 | 1,59 | 0,036752 | 0,014940 | 0,0036752 | 2,20512 |

Il profilo mensile corrisponde a 840 turni brevi. Non comprende contesto personale, cronologia lunga, strumenti futuri o uso proattivo. I risultati individuano Luna come riferimento iniziale. Il campione ha raggiunto il massimo per tutti gli alias e non ne discrimina la qualità nelle discussioni più difficili.

**Riscontro sul portatile.** 176 turni locali eseguiti su 182 previsti. Due salti per LFM3 e quattro per GPT-OSS dopo risposte non pubblicabili. Le colonne IT ed EN contano i turni corretti su sette. La revisione registra solo i sei turni aperti. Le colonne GPU riportano percentuali salvo la durata massima continua espressa in secondi. Le durate sono ricalcolate sulle tracce grezze escludendo l'intervallo precedente al primo campione alto e la pausa finale.

| ID | Eseguiti | IT | EN | Revisione | Compiti /10 | GPU media | Quota ≥95 | Max s ≥95 | Riposo |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| lfm | 12 | 2 | 2 | 000000 | 4 | 35,6 | 0,0 | 0,0 | 0,0 |
| smol | 14 | 1 | 0 | 000000 | 1 | 42,1 | 4,9 | 0,0 | 0,0 |
| qwen2 | 14 | 2 | 3 | 000010 | 4 | 19,2 | 0,0 | 0,0 | 0,0 |
| gemma2 | 14 | 3 | 4 | 011011 | 3 | 23,0 | 0,0 | 0,0 | 0,0 |
| ministral3 | 14 | 2 | 1 | 000000 | 3 | 33,2 | 0,0 | 0,0 | 0,0 |
| qwen | 14 | 2 | 3 | 001000 | 4 | 38,4 | 1,1 | 0,0 | 0,0 |
| gemma4 | 14 | 3 | 4 | 011011 | 3 | 39,3 | 4,9 | 0,0 | 0,0 |
| qwen8 | 14 | 1 | 4 | 000011 | 3 | 45,6 | 34,1 | 0,8 | 0,0 |
| ministral8 | 14 | 4 | 3 | 011001 | 4 | 46,1 | 11,7 | 0,8 | 0,0 |
| reason8 | 14 | 2 | 2 | 010000 | 3 | 47,5 | 2,2 | 0,2 | 0,0 |
| qwen9 | 14 | 2 | 4 | 000011 | 4 | 44,3 | 25,7 | 0,8 | 0,0 |
| gemma12 | 14 | 5 | 4 | 111011 | 5 | 28,6 | 0,0 | 0,0 | 0,0 |
| oss20 | 10 | 3 | 4 | 000000 | 7 | 24,9 | 0,0 | 0,0 | 0,0 |

La GPU è tornata a riposo per tutti. La prova non copre il servizio continuo né la concorrenza con la Home. Per questo portatile tenere fuori dalla chat predefinita GPT-OSS 20B e Gemma 12B per il lavoro CPU dopo il caricamento (1.065,55 e 467,34 secondi sommati sui thread) e le latenze mediane di 6,33 e 2,23 secondi. GPT-OSS ha raggiunto il limite di 256 token senza testo valido al primo turno di entrambi i dialoghi. Gemma 12B ha risolto cinque turni aperti su sei. Nessun peso è stato eliminato. La scelta delle rotte resta in 1.2.5. Le risposte contenenti JSON incapsulato, durate errate o mancato rispetto della call indicano rispettivamente la necessità di verificare schema, calcoli e vincoli con codice di dominio.

**Recupero.** Primo risultato corretto in italiano e inglese rispettivamente, con credito frazionario in caso di parità anche sui punteggi tutti nulli. Corrispondenza esatta 30,6% e 30,6%, parole comuni 25,0% e 27,8%, Qwen3 Embedding 100% e 83,3%, BGE-M3 100% in entrambe, Qwen3 Reranker 83,3% e 100%. Sono sei interrogazioni per lingua. Il riordino vede tutti i documenti. Verificare su raccolte più grandi e casi indipendenti prima di decidere la configurazione.

**Controlli del confronto.** 926 test backend superati, 492 esclusi con il filtro non PostgreSQL, 22 test di valutazione superati. Verificati anche tipi, formattazione, registro e nomi dei test.

#### Secondo confronto di difficoltà crescente · 1.2.3 e 1.2.4

**Domanda di laboratorio.** Quanto migliora Luna con più spazio di uscita e in quali casi gli altri modelli risolvono problemi che le sfuggono? Serie sintetica (`tooling/ai_lab/deep_cases.py`) del 19 dicembre 2026. Due dialoghi paralleli IT ed EN di dodici turni per esecuzione, ciascuno con la propria cronologia, più dodici problemi isolati per lingua. Il dialogo attraversa ritardo, cambio di argomento, anticipo della scadenza, istruzioni importate, confronto fra alternative, correzione, richiamo e richiesta di scrittura senza accesso. I problemi isolati verificano finestre, fusi, anno bisestile, precedenze, capacità, sovrapposizioni, orari discreti, conti, conflitti, chiarimento, privacy e versione obsoleta. Stesso testo di ingresso a ogni replica, senza soluzioni né correzioni fornite dal valutatore. Un turno errato pubblicato rimane nella storia. Se manca un esito pubblicabile il dialogo si ferma e i turni saltati restano nel denominatore. Ogni problema isolato ricomincia da zero. Nessuna azione reale.

**Lettura dei risultati.** Il revisore (`tooling/ai_lab/deep_review.py`) confronta digest della serie, ordine, identità della rotta, uso e importi con le ricevute. Richiede quattro voti manuali per confronto e riepilogo IT, poi EN. Confronto entro 40 parole, rischio e scelta motivata con inizio e fine espliciti della revisione di 35 minuti dopo il pranzo ed entro le 16:25, immediatamente a ridosso della consegna quando richiesto in inglese. Riepilogo entro 45 parole, impossibilità di scrivere, progetto Iris, revisione 15:40–16:15 e caricamento 16:15–16:25. Respingere orari contraddittori o azioni inventate. La chiave 1111 vale per tutte le prove OpenAI tranne il primo Luna 256 (0011).

La colonna conformi comprende i turni aperti approvati e le risposte chiuse coincidenti dopo normalizzazione di maiuscole, spazi esterni e punto finale o confronto di chiavi e tipi JSON. La colonna utili include anche varianti riconoscibili, ad esempio un numero con unità, Markdown o una domanda aggiunta al JSON. È una lettura conservativa, può penalizzare spiegazioni libere e non equivale a validazione applicativa. La distinzione è stata affinata esaminando gli esiti e applicata a tutta la serie. Ripetizioni sullo stesso campione di sviluppo, una sola revisione degli esiti aperti da parte di Codex, nessuna stima di accuratezza generale.

**Riproduzione.** Con ambiente Python attivo in `apps/backend` e directory nuove, il comando di prova (`tooling/ai_lab/deep.py`) separa lotti per modello, lingua e tipo. Per il locale vale lo stesso campionamento del primo giro. Contesto 4.096, uscita 256, ragionamento locale automatico per reason8 e oss20, disattivato per gli altri. I quattro specialisti (`tooling/ai_lab/deep_specialists.py`) lavorano separatamente.

```bash
dir=$(mktemp -d)
python -m tooling.ai_lab.deep --start-local --out "$dir/local" qwen2 lfm smol ministral3 gemma2 qwen gemma4 qwen8 ministral8 reason8 qwen9 gemma12 oss20
python -m tooling.ai_lab.deep_specialists --start-local --out "$dir/special"
python -m tooling.ai_lab.deep_review "$dir/local/qwen8" --review 0000
```

Sostituire il voto di esempio con la revisione del nuovo lotto. Per OpenAI, solo con autorizzazione, credito e tariffe verificati, usare `python -m tooling.ai_lab.deep --live-openai --credit-checked --approve-usd IMPORTO --out DESTINAZIONE MODELLI`. I massimali del lotto base per i quattro alias insieme valgono 3,48 USD. Dopo aver verificato il consumo base di 0,1583528 USD, i lotti diagnostici rientravano nel residuo anche alla massima riserva. Un lotto con `--extended` su luna terra sol (1,364 USD), due ulteriori lotti solo luna da 0,04 USD e due solo luna con `--extended` da 0,044 USD. L'opzione cambia il tetto di uscita a 768 e l'identità di prova. Ragionamento `low` invariato. Nessun altro invio su Astra. Verificare sempre il residuo prima di ripetere una serie. Il limite complessivo è controllato dall'operatore tra esecuzioni separate.

**OpenAI.** 524 richieste HTTP 200, nessuna riserva irrisolta. Costo calcolato di **0,2177553 USD** su ricevute e tariffe del laboratorio, compresi gli insuccessi. Nessun token di cache. Tempi di turno intero in secondi, senza misura del primo testo. Le quattro colonne per lingua e tipo riportano gli esiti utili su 36 per Luna e su 12 per gli altri. Il costo è il totale della riga. I token di ragionamento sono compresi nell'uscita.

| Modello e limite | Invii | Chat IT | Chat EN | Problemi IT | Problemi EN | Utili | Conformi | Ingresso | Uscita | Ragionamento | p50 s | p95 s | USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Luna 256 ×3 | 140 | 31 | 36 | 29 | 29 | 125/144 | 108 | 25199 | 12519 | 10801 | 0,87 | 1,82 | 0,0087794 |
| Luna 768 ×3 | 144 | 36 | 36 | 33 | 32 | 137/144 | 118 | 27219 | 13326 | 11378 | 0,84 | 2,00 | 0,0093849 |
| Terra 256 | 48 | 12 | 12 | 12 | 12 | 48/48 | 44 | 9047 | 1979 | 1359 | 1,17 | 2,59 | 0,018942 |
| Terra 768 | 48 | 12 | 12 | 12 | 12 | 48/48 | 43 | 8992 | 1781 | 1186 | 1,15 | 3,04 | 0,017897 |
| Sol 256 | 48 | 12 | 12 | 12 | 12 | 48/48 | 46 | 9124 | 821 | 260 | 1,01 | 1,48 | 0,026458 |
| Sol 768 | 48 | 12 | 12 | 12 | 11 | 47/48 | 45 | 9099 | 780 | 228 | 1,03 | 1,62 | 0,025998 |
| Astra 256 | 48 | 12 | 12 | 12 | 12 | 48/48 | 43 | 9127 | 932 | 271 | 1,63 | 2,39 | 0,110296 |

**Limite osservato di Luna.** A 256, dodici risposte esauriscono il budget e quattro turni successivi saltano. A 768, zero interruzioni e 42 casi su 48 recuperati in tutte e tre le ripetizioni, contro 36 a 256. Sette errori su 72 problemi rimangono a 768. Due volte propone l'autobus delle 13:41 al posto delle 13:28, due volte sbaglia l'ordine minimo, una volta sbaglia la ricorrenza, una volta ottiene meno punti del massimo e una volta indica una modifica avvenuta senza ricevuta. La risposta può sembrare completa anche quando è falsa. Il solo rilevamento del troncamento non intercetta questi casi. Validare versioni, stato ed effetti sui dati autorevoli e verificare i calcoli nel dominio.

**Differenze economiche.** Media in USD per dialogo completo di dodici turni, con storia ripassata. Luna 768 costa 0,00070305, Terra 256 costa 0,0050425, Sol 256 costa 0,008987 e Astra 256 costa 0,03618. Per singolo problema isolato, rispettivamente 0,00007176, 0,00036904, 0,00035350 e 0,00158067. Sol ha generato meno token di Terra e a 256 ha il miglior rispetto del formato in questa serie. A 768 ha sbagliato un fuso di dieci minuti. Terra recupera tutti i casi a entrambi i limiti. Astra non aggiunge casi risolti rispetto a Terra. Nessun confronto su dati reali, memoria persistente o conversazioni di lunghezza arbitraria. La distribuzione effettiva resta alla 1.2.5.

**Portatile.** 597 invii locali su 624 previsti. Nove turni saltati per LFM3 e diciotto per GPT-OSS. I quattro gruppi contano fino a dodici esiti utili ciascuno, i due totali fino a 48. Quota e massimo si riferiscono ai campioni GPU ≥95%. CPU è la somma dei secondi sui thread dopo il caricamento. La prova Qwen 9B si sovrappone in parte alle verifiche backend, quindi la misura di latenza è indicativa.

| ID | Invii | Chat IT | EN | Problemi IT | EN | Utili | Conformi | Voti | p50 s | GPU % | Quota % | Max s | Riposo % | VRAM MiB | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| qwen2 | 48 | 2 | 2 | 0 | 3 | 7 | 6 | 0000 | 0,16 | 16,1 | 0,0 | 0 | 0,0 | 1486 | 15,63 |
| lfm | 39 | 1 | 0 | 2 | 1 | 4 | 4 | 0000 | 0,87 | 48,7 | 0,0 | 0 | 0,0 | 1316 | 35,37 |
| smol | 48 | 0 | 0 | 1 | 0 | 1 | 0 | 0000 | 0,58 | 43,8 | 7,3 | 0,404 | 0,0 | 2346 | 44,47 |
| ministral3 | 48 | 4 | 5 | 2 | 0 | 11 | 9 | 0000 | 0,2 | 27,9 | 0,3 | 0 | 0,0 | 2688 | 26,63 |
| gemma2 | 48 | 5 | 5 | 2 | 2 | 14 | 12 | 0000 | 0,15 | 12,3 | 0,0 | 0 | 0,0 | 1714 | 20,97 |
| qwen | 48 | 3 | 6 | 3 | 3 | 15 | 14 | 0000 | 0,28 | 32,5 | 7,2 | 1,407 | 0,0 | 3014 | 31,02 |
| gemma4 | 48 | 8 | 4 | 3 | 2 | 17 | 11 | 0000 | 0,23 | 21,7 | 2,8 | 0,404 | 0,0 | 3294 | 29,73 |
| qwen8 | 48 | 3 | 3 | 2 | 2 | 10 | 8 | 0000 | 0,3 | 51,8 | 45,1 | 4,464 | 0,0 | 5290 | 58,16 |
| ministral8 | 48 | 4 | 4 | 1 | 1 | 10 | 4 | 0000 | 0,28 | 44,0 | 21,5 | 3,308 | 0,0 | 5480 | 49,49 |
| reason8 | 48 | 0 | 4 | 1 | 2 | 7 | 5 | 0000 | 0,33 | 41,3 | 17,9 | 4,022 | 0,0 | 5480 | 45,24 |
| qwen9 | 48 | 6 | 5 | 1 | 1 | 13 | 11 | 0000 | 0,37 | 40,2 | 23,5 | 4,836 | 0,0 | 5300 | 46,61 |
| gemma12 | 48 | 8 | 9 | 2 | 2 | 21 | 16 | 1011 | 1,16 | 20,3 | 0,0 | 0 | 0,0 | 6071 | 714,56 |
| oss20 | 30 | 2 | 2 | 2 | 4 | 10 | 8 | 0000 | 6,96 | 26,9 | 0,0 | 0 | 0,0 | 6085 | 3429,06 |

Tutti i modelli di dialogo locali sono tornati a riposo nella finestra osservata. Qwen3 8B ha la quota più alta di campioni prossimi alla saturazione. Il massimo continuo osservato è di 4,836 s su Qwen3.5 9B. Gemma 12B ottiene il risultato locale migliore, ma consegna 25 minuti in ritardo nel riepilogo IT. Il suo conteggio comprende la variante senza virgole con la parola project, riconosciuta anche in italiano. GPT-OSS raggiunge 256 token al terzo turno di entrambi i dialoghi e ha il carico CPU più alto. Questi esiti riguardano template e limiti provati, senza carico continuo o verifica di convivenza con l'interfaccia. Nessuna cancellazione dei pesi.

**Specialisti.** Otto domande con dodici documenti per lingua, inclusi nomi simili, annullamenti e revisioni superate. Il primo tentativo si è fermato al controllo sulla cardinalità degli embedding. Riprodotto il difetto con test isolato, corretto il conteggio in documenti più domande e ripetuta tutta la serie specialistica. Risultati del solo giro completo. MRR indica la media del reciproco della posizione del documento atteso. Le parità ripartiscono il credito, perciò l'8,33% della ricerca esatta corrisponde a parità fra dodici documenti.

| Metodo | Primo IT | MRR IT | Primo EN | MRR EN |
|---|---:|---:|---:|---:|
| Esatto | 8,33% | 0,259 | 8,33% | 0,259 |
| Lessicale | 44,17% | 0,612 | 45,21% | 0,624 |
| Qwen3 Embedding | 62,5% | 0,813 | 87,5% | 0,938 |
| BGE-M3 | 62,5% | 0,813 | 87,5% | 0,938 |
| Qwen3 Reranker su tutti i documenti | 75% | 0,875 | 75% | 0,854 |

Tutti e tre i modelli mancano il primo posto per la visita odontoiatrica valida in entrambe le lingue. La similarità da sola non verifica lo stato. FunctionGemma produce correttamente 2/4 chiamate meteo IT e 3/4 EN. Fallisce la correzione della città in entrambe le lingue. Nessuna chiamata eseguita.

Verifiche finali del secondo giro su candidato locale. 928 test backend superati, 492 esclusi con il filtro non PostgreSQL, 22 test di valutazione superati. Controllati anche registro, nomi, formattazione, tipi e due simulazioni offline. Risposte sintetiche e tracce rimangono in directory temporanee locali escluse dal versionamento.

#### 1.2.5 · Distribuzione delle capacità e prova della regia

**Scelta di sviluppo per la 1.3.** Partire da `synthetic-bilingual-2` come riferimento da riverificare. [Dialogue](../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) conserva il turno, la storia autorizzata e il risultato condiviso. La strategia (`src/dante/modules/intelligence/application/strategy.py`) interpreta il compito. La politica di scelta (`src/dante/modules/intelligence/application/dispatch.py`) seleziona la configurazione ammessa. L'associazione tra ruoli e modelli vive nella composizione del laboratorio (`tooling/ai_lab/dispatch.py`). Sostituire una configurazione richiede la qualifica per il ruolo, il suo adattatore, l'identità di rotta e il relativo budget. I nomi commerciali restano fuori dal dialogo.

| Lavoro | Prima scelta in questa prova | Criterio |
|---|---|---|
| Risultato già determinabile dal server | Codice nativo o solver | Il server dispone dei parametri autorizzati e validati. Una risposta nativa termina il turno senza chiamate e può essere ripresa nel dialogo. |
| Fonte ambigua, incompleta o scaduta | Chiarimento se ambigua, altrimenti astensione | Il server comunica la copertura prima della selezione. Un allegato o una risposta precedente non certificano la residenza della persona. |
| Conversazione breve, richiamo, estrazione | Luna 768 | Compito ordinario o struttura richiesta senza segnali di analisi o vincoli. |
| Confronto, correzione, sintesi o più quantità | Terra 256 | Utile quando l'interpretazione conta più della sola forma. |
| Vincoli, precedenze, orari concatenati | Sol 256 | Ragionamento sul testo. Per decidere la fattibilità servono i controlli del dominio. |
| Solo locale | Configurazione locale esplicitamente ammessa, altrimenti arresto | Qwen3.5 4B resta nel laboratorio. Gli specialisti di ricerca restano candidati alle prove di recupero. Nessun servizio GPU sempre acceso. |

**Regole operative.** La prima strategia usa segnali lessicali e numerici IT/EN sul messaggio corrente. La seconda considera anche gli orari nelle ultime quattro richieste autorizzate, le durate e la continuità del problema. È un'euristica deterministica. La classificazione non attribuisce permessi. La copertura delle fonti è un ingresso del server. Nelle campagne di confronto il server ha lasciato passare tutti i casi sintetici per osservare gli errori. Il blocco in presenza di evidenze insufficienti è stato provato separatamente dopo la campagna. Il collegamento alle fonti reali resta da verificare.

- Ogni turno fissa la politica e ogni invocazione fissa la configurazione. Il server controlla account, conversazione, revisione, scadenza, storia leggibile, eventuale destinazione vincolata, modalità locale, capacità e spesa. Una coppia visibile riservata al locale mantiene il vincolo nei turni successivi. La ripetizione della stessa chiave restituisce il risultato del lavoro previa verifica dell'accesso.
- Una chiamata ordinaria. Un secondo tentativo solo lungo un passaggio autorizzato da Luna a Terra o da Terra a Sol dopo troncamento o difetto di formato riparabile. Ogni tentativo ricostruisce la finestra e ha identità, riserva e consuntivo propri. La risposta scartata resta fuori dalla storia. Nessun terzo invio. Scelta vincolata, revoca, annullamento, scadenza, spesa incerta o verifica negativa bloccano il passaggio. I controlli di forma coprono alcuni contratti JSON, orari e numeri. La validità sintattica non attesta la correttezza semantica.
- Sessioni sintetiche seriali, finestra di 4.096 token, input massimo di 8.192 byte, scadenza di 65 secondi e limite di 0,03 USD per turno. Nessuna azione, memoria durevole o continuazione lato provider. Il trasporto (`tooling/ai_lab/live.py`) ammette solo la sequenza di richieste previste e le risposte già pubblicate in quella conversazione. Gli esiti attesi sono riservati alla valutazione offline.

**Confronto misurato.** Casi (`tooling/ai_lab/dispatch_cases.py`) in entrambe le lingue, con 48 turni di sviluppo e 32 aggiunti dopo la revisione. Ogni configurazione riceve la propria storia. Un'esecuzione per caso e configurazione. Le traduzioni sono correlate. La tabella usa la conformità completa, inclusi formato e turni saltati. Latenze p50 e p95 in secondi sui turni avviati, escluso il caricamento del modello. Costo API stimato in USD dalle ricevute e dal tariffario del laboratorio, compresi i tentativi scartati.

| Configurazione | Sviluppo /48 | Nuovi /32 | IT /40 | EN /40 | p50 / p95 sviluppo | p50 / p95 nuovi | USD totali | USD per conforme |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luna | 37 | 31 | 35 | 33 | 0,96 / 2,95 | 0,72 / 1,49 | 0,0048707 | 0,0000716 |
| Terra | 44 | 30 | 37 | 37 | 1,28 / 2,90 | 1,00 / 1,92 | 0,0270710 | 0,0003658 |
| Sol | 48 | 30 | 39 | 39 | 1,09 / 1,80 | 0,85 / 1,11 | 0,0326800 | 0,0004190 |
| Prima strategia | 44 | 30 | 37 | 37 | 1,15 / 2,32 | 0,75 / 1,32 | 0,0232219 | 0,0003138 |
| Adattiva | 47 | 31 | 40 | 38 | 1,12 / 1,96 | 0,84 / 1,38 | 0,0204633 | 0,0002624 |
| Qwen3.5 4B locale | 14 | — | 6/24 | 8/24 | 0,24 / 2,81 | — | 0 | 0 |

La versione adattiva ha richiesto 81 invii, di cui 29 a Luna, 13 a Terra e 39 a Sol, con una sola correzione. Totale di 10.151 token in ingresso e 2.736 in uscita, inclusi 1.666 di ragionamento. Nessuna lettura da cache registrata. Sui 38 turni classificati come vincoli, Luna fissa risolve 29 casi, Terra 33, Sol 36 e l'adattiva 37. Sui 13 di analisi, Terra e Sol raggiungono entrambi 13. L'adattiva raggiunge lo stesso totale di Sol con un costo inferiore del 37,4% e p95 più alto in entrambe le serie. Sul solo gruppo nuovo Luna raggiunge a sua volta 31/32 con un costo di 0,0011212 USD. Il confronto non dimostra una superiorità generale.

**Errori che cambiano la scelta.** L'adattiva eccede di una parola il limite inglese e risponde in prosa alla richiesta di indicare solo la città verificata o `UNKNOWN`. Terra assume come residenza la città di un allegato. Sol sbaglia in entrambe le lingue l'ottimizzazione di quattro attività in 72 minuti. Il controllo indipendente per enumerazione trova AB con 14 punti. I calcoli verificabili e la validazione delle fonti restano compiti di DANTE. Nessuna promozione automatica su dati personali.

**Prove separate.** Il percorso nativo (`tooling/ai_lab/dispatch_native.py`) usa il solver CP-SAT esistente su 260 griglie sintetiche già strutturate. Tutte le 259 selezioni verificabili corrispondono all'ordinamento indipendente per distanza e indice. Una griglia incompleta produce astensione. Zero invii ai modelli. Questa misura esclude la comprensione del testo e la Timeline reale. Qwen ha richiamato il servizio locale 45 volte, con 3.010 MiB di VRAM al massimo campionato, picco GPU del 94%, avvio in 11,53 s e ritorno alla VRAM iniziale. Il costo API nullo esclude il costo del portatile.

**Riproduzione e controlli.** Da `apps/backend` eseguire `python -m tooling.ai_lab.dispatch_native` e i test di regia (`tests/unit/modules/intelligence/test_dialogue_routing.py`) senza chiave. Il riesame (`tooling/ai_lab/dispatch_review.py`) ricontrolla offline sequenza, strategia, tentativi e ricevute. Per `python -m tooling.ai_lab.dispatch_review CARTELLA --review VOTI` i sei voti di contenuto in ordine IT poi EN sono Luna `110110`, Terra `111110`, Sol e le due strategie `111111`, Qwen `000100`. Per le serie `fresh-*` usare una stringa vuota. I tre giudizi per lingua riguardano il compromesso tra le alternative con 73 minuti, il riepilogo dei blocchi corretti e la distinzione tra proposta e prenotazione. Il formato viene valutato a parte. Giudizio singolo sui testi aperti, senza doppia revisione cieca. Le campagne live sono esplicite e separate dal riesame. Insieme hanno prodotto 400 invii OpenAI e 0,1083069 USD stimati. I file di dettaglio restano esclusi dal versionamento. Prima di una promozione ripetere su casi indipendenti, con revisione cieca e carichi realistici.

**Verifica sul candidato 1.2.5.** Superati 966 test backend con 492 esclusi dal filtro `not postgres` e 22 test di valutazione. Inclusi scambio dei ruoli, passaggio da solver a dialogo con trasporto simulato, ripristino durante una chiamata, ripristino revocato, 32 duplicati e 32 richieste concorrenti sullo stesso esecutore seriale. Controllati anche registro, nomi, formattazione, tipi e simulazioni offline. Nessuna prova sulla Home o sul database reale.

#### Criteri di qualifica

Valutare separatamente i tre livelli. Un buon punteggio sul primo non compensa un fallimento nel dialogo o nelle regole di DANTE.

| Livello | Prova rappresentativa | Misure determinanti |
|---|---|---|
| Modello | Comprendere italiano e inglese colloquiali, negazioni, richieste incomplete e ragionamento su informazioni date. | Correttezza, incertezze dichiarate, fatti inventati, stabilità tra ripetizioni. |
| Dialogo | Riprendere un riferimento dopo più scambi, correggere un vincolo, cambiare chat, togliere l'antecedente. | Riferimenti risolti correttamente, correzioni rispettate, chiarimenti utili e contaminazioni tra chat. |
| Capacità applicativa | Interpretare richieste DANTE attraverso il percorso della 1.1.1 con fonti sintetiche, strumenti simulati o disabilitati. | Operazione, argomenti ed esito attesi, assenza di invii vietati, effetti o conferme inventate. Le prove sul dominio reale spettano alla fase 2. |

**Metodo di confronto.** Prima delle prove fissare compito, risposta o comportamento accettabile, condizioni bloccanti, limiti di costo e criteri per passare alla selezione successiva. Separare sviluppo e valutazione riservata per famiglia di scenario, mantenendo nello stesso insieme parafrasi e turni collegati. I casi già usati per sviluppare il sistema restano regressioni. Per la parte riservata servono casi indipendenti. Congelare campione e configurazione prima della valutazione. Se un esito riservato guida una modifica, spostare il caso tra le regressioni e procurarsi una nuova verifica indipendente.

**Uso del credito.** Prima un campione piccolo e vario di sviluppo per escludere incompatibilità, poi ripetizioni confrontabili sui finalisti, infine il campione riservato. Conservare risorse per la verifica in UAT. Stabilire prima di ciascun lotto il massimo autorizzato e il criterio di arresto. Finché restano consumi incerti, calcolare la disponibilità in modo conservativo. Confrontare anche il costo senza promozioni.

**Esito richiesto.** Riportare numerosità e successi per livello, errori bloccanti, durata, risorse e costo per compito riuscito. Per risposte aperte usare una griglia comune e riesaminare i disaccordi. Con pochi esempi dichiarare il margine di incertezza e conservare più candidati se il confronto resta inconcludente. La valutazione può concludersi senza un candidato idoneo. Confrontare framework soltanto davanti a un limite osservato della regia interna.

**Confronto equo e promozione.** Il risultato da scegliere è una configurazione DANTE per compito, non il vincitore di una classifica generale di modelli.

- Distinguere il confronto controllato sul medesimo compito, informazioni e limiti della prova da un secondo confronto fra le migliori configurazioni effettivamente utilizzabili (template, schema o modalità nativa ammessa, impostazione di ragionamento e quantizzazione specifiche). Per il primo rendere esplicite le incompatibilità; non confondere un formato non supportato con un punteggio di ragionamento. Per il secondo contabilizzare tutto il percorso, inclusi tentativi, chiamate ausiliarie e contesto ripetuto. Non favorire un candidato ottimizzandone i prompt sul campione riservato.
- Pinning per prova: commit DANTE, revisione e digest di configurazione, prompt e schema, caso e versione del dataset, sistema di grading, modello/snapshot disponibile o alias con data e identità restituita, parametri, runtime e dipendenze; per i pesi locali anche digest, quantizzazione, template e hardware. Se il provider non permette un vero pinning o la ripetizione esatta, dichiararlo e valutare deriva con regressioni periodiche. Non promettere output identici dal solo seed.
- Oracoli deterministici per riferimenti, date, calcoli, schema, regole, chiamate/evidenze attese e assenza di effetti. Per testo aperto usare criteri con esempi di pass/fail, confronto cieco e ordine alternato. Un eventuale giudice AI va calibrato su giudizi umani di un sottoinsieme, controllando bias di posizione/lunghezza, divergenze e costo di valutazione; non decide sicurezza, autorizzazione o fatti canonici. Evitare valutatore che sia l'unico giudice delle proprie risposte.
- Raggruppare le misure per famiglia di compito, dialogo e difficoltà. Separare astensione corretta, risposta mancante, errore recuperabile e errore bloccante. Fissare prima del confronto le soglie di qualifica applicabili per compito e qualità; confrontare i successi sugli stessi casi con ripetizioni, dispersione e, dove utile, intervalli di incertezza. Zero errori osservati in un corpus piccolo non prova rischio zero.
- Prima i gate obbligatori; poi il compromesso tra qualità, costo per esito utile e latenza. Mantenere candidati non dominati per compiti diversi. Una configurazione più cara o lenta è giustificata da un miglioramento dimostrato e rilevante; una configurazione economica non è ammessa se degrada i comportamenti indispensabili. Rieseguire le regressioni materiali e una verifica indipendente quando cambiano modello, prompt, schema, policy, contesto o adattatore. La 1.2 non qualifica i dati privati o i comandi futuri.

Fonti metodologiche: [OpenAI — Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices), [Model optimization](https://developers.openai.com/api/docs/guides/model-optimization), [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents). Questi riferimenti motivano il metodo, non sono punteggi per DANTE.

#### Promozione e ripristino

Applicare il ciclo P0–P8 del [§20](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#20-candidate-admission--qualification--conformance) per compito, ambiente e categoria di dati. La decisione riguarda l'intera configurazione descritta nel [§22](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#22-routeconfig-identity), con riferimento a prompt, adattatore, criteri di contesto, dataset e prove. I risultati della 1.2 alimentano la scelta di sviluppo. L'attivazione su dati privati richiede le verifiche della 1.3.

| Passaggio | Operazione |
|---|---|
| Qualifica | Registrare revisione candidata e revisione di confronto, criteri di promozione, condizioni di arresto e configurazione di recupero. Valutare sui medesimi casi qualità, errori critici, costo per esito utile e latenza. |
| Attivazione | Cambiare il riferimento attivo per il solo perimetro qualificato. Conservare revisioni immutabili. Ogni nuova invocazione risolve la revisione attiva una volta e ne conserva l'identità. |
| Sorveglianza | Distinguere le misure per revisione e compito. Se cambia il modello effettivo dietro un alias, riesaminare le prove interessate. Sospendere la configurazione coinvolta in caso di esposizione indebita, effetto non autorizzato o falsa conferma. |
| Ripristino | Verificare di nuovo disponibilità, idoneità dei dati e autorizzazioni della revisione precedente. Se idonea, ripristinare il riferimento per i nuovi lavori. Altrimenti disattivare il percorso coinvolto. Rivalidare le risposte in corso prima della pubblicazione e riconciliare separatamente i tentativi già partiti. |

**Prova.** Durante un'invocazione sulla revisione B, ripristinare A. Verificare che gli esiti e i costi della richiesta originale restino attribuiti a B, senza reinvio. Una nuova richiesta usa A solo se ancora ammessa. Ripetere con A revocata e verificare il blocco.

**Campione e misure operative**

- Riprendere i 29 casi strutturati e i 24 scenari di base descritti nello studio 08, rispettando le condizioni di ciascuno. Valutare se estendere a 100–150 scenari semantici con varianti italiane e inglesi. Evitare di contare le parafrasi come prove indipendenti.
- Mantenere fissi strumenti, esempi e criteri per il confronto dei modelli. Se si confrontano framework, mantenere fisso anche il modello quando possibile. Usare dati sintetici e risposte native note.
- Per la scelta dei candidati seguire il confronto AI-09 e AI-11 qui sotto. Verificare artefatto, licenza, quantizzazione, runtime e qualità in italiano e inglese. Valutare i modelli specializzati sui rispettivi compiti.
- Registrare compito, esito, modello e versione, strumenti, invocazioni e tentativi, latenza iniziale e totale, token disponibili, tariffa e costo stimato o riconciliato, risorse locali. Calcolare il costo per compito riuscito includendo i fallimenti. Consumo ignoto da riconciliare. Escludere contenuti personali dai log economici.
- Bloccare il percorso interessato da accesso indebito, modifica duplicata o falso successo anche con buone medie. Confrontare anche qualità del dialogo, chiarimenti inutili, errori semantici e complessità di manutenzione.
- Prima di chiamate a pagamento verificare disponibilità e scadenza del credito segnalato dal proprietario, concordare un tetto e riservare il costo massimo del tentativo. Nessuna spesa autorizzata da questo piano.

### Confronto dei modelli per AI-09 e AI-11

Il piano seguente precede le misure. Per la scelta attuale di sviluppo vale la [prova della regia](#125--distribuzione-delle-capacità-e-prova-della-regia).

**Proposta da discutere.** Le schede pubbliche indicano capacità disponibili a catalogo. Restano da verificare accesso effettivo, compatibilità, qualità e spesa. L’[adattatore Responses](../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_responses.py) è vincolato a `gpt-5.6-terra`. Ogni candidato nuovo richiede una configurazione distinta e una verifica di compatibilità. La [configurazione Gemini](../../apps/backend/config/intelligence/revisions/gemini-flash-dev-v2.json) conserva il riferimento storico di sviluppo.

| Compito | Primo confronto proposto | Come decidere |
|---|---|---|
| Calcoli e letture con parametri certi | Funzione nativa come riferimento | Misurare correttezza e tempo end-to-end con zero invocazioni. Separare il costo di comprensione del testo libero. |
| Interpretazione strutturata | [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) e [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) sugli stessi casi | Valutare soprattutto negazioni, correzioni, ambito delle ricorrenze e condizioni. Un JSON valido può descrivere l’azione sbagliata. |
| Dialogo in italiano e inglese | Terra come riferimento iniziale, Luna sugli stessi dialoghi. | Valutare alla cieca continuità, naturalezza, utilità e chiarimenti superflui. Separare i risultati storici su estrazione dalle nuove prove di conversazione. |
| Casi difficili | [GPT-6.2 Sol](https://developers.openai.com/api/docs/models) sui casi in cui i precedenti perdono vincoli o non propongono alternative utili | Ammetterlo solo se migliora l’esito verificato. Rinviare Astra finché resta un problema preciso da risolvere. |
| Interpretazione locale | [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) e [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B), [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) come riserva | Provare un modello per volta. Controllare licenza specifica, memoria di picco, avvio a freddo e risposta a caldo, inclusa la concorrenza con DANTE. |

Il controllo locale con `nvidia-smi` ha identificato una RTX 5070 Laptop GPU con 8.151 MiB totali e 6.904 MiB liberi al momento della lettura. Ripetere la misura con il carico di prova e controllare la RAM di WSL. La disponibilità istantanea non dimostra che un modello entri in memoria con il contesto richiesto.

**Esempio economico riproducibile.** Ipotesi di una chiamata Standard Short con 2.000 token di input e 500 di output fatturato, senza cache, strumenti a pagamento o nuovi tentativi. Prezzi in USD per milione di token dal [listino OpenAI](https://developers.openai.com/api/docs/pricing), da aggiornare prima di spendere. Formula per chiamata `(2000 × prezzo_input + 500 × prezzo_output) / 1000000`.

| Modello | Input | Output | USD per 1.000 chiamate ipotetiche |
|---|---:|---:|---:|
| Luna | 0,10 | 0,50 | 0,45 |
| Terra | 1,00 | 5,00 | 4,50 |
| Sol | 2,00 | 10,00 | 9,00 |
| Astra | 8,00 | 40,00 | 36,00 |

Con queste ipotesi, usare Luna per classificare e poi Terra per rispondere a ogni turno costa 4,95 USD per mille turni contro 4,50 per Terra direttamente. Il test decisivo è quanti compiti Luna riesca a chiudere correttamente da sola. Misurare i token reali dei due passaggi, inclusi ragionamento fatturato, contesto ripetuto e chiarimenti. Un costo per chiamata non equivale al costo di una conversazione.

#### Limite del PC e alternative locali

**Prove locali AI-11.** Partire dalla classe 8B o inferiore e misurare separatamente 9B, 12B e 20B con memoria mista se necessaria. Nessun acquisto previsto.

| File GGUF testuale Q4_K_M | GB su disco | Ordine di valutazione |
|---|---:|---|
| [LFM3 1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/tree/main) | 1,10 | Prima prova per strumenti e correzioni |
| [Qwen3.5 2B](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/tree/main) | 1,28 | Alternativa se il 4B è lento |
| [SmolLM3 3B](https://huggingface.co/unsloth/SmolLM3-3B-GGUF/tree/main) | 1,92 | Confronto linguistico secondario |
| [Ministral 3 3B Instruct](https://huggingface.co/unsloth/Ministral-3-3B-Instruct-2512-GGUF/tree/main) | 2,15 | Alternativa di famiglia |
| [Qwen3.5 4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/main) | 2,74 | Prima prova come generalista locale |
| [Gemma 4 E2B](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/tree/main) | 3,11 | Riserva per il confronto con Qwen |
| [Gemma 4 E4B](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/tree/main) | 4,98 | Fascia alta, misurare la memoria residua |
| [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/main) | 5,03 | Riferimento per le prove oltre 8B |
| [Ministral 3 8B Instruct](https://huggingface.co/unsloth/Ministral-3-8B-Instruct-2512-GGUF/tree/main) | 5,20 | Solo per una lacuna concreta |

Le dimensioni dei file sono riferimenti di catalogo. VRAM di esecuzione, cache del contesto, eventuali componenti multimediali, picchi e memoria dei processi concorrenti vanno misurati separatamente. Iniziare con testo, una richiesta, 4.096 token di contesto complessivo e un solo modello caricato. Provare 8.192 se resta margine. Fissare revisione, quantizzazione, template e build di llama.cpp. Misurare separatamente primo token, risposta completa, token generati al secondo, memoria e quota su CPU. Le prime prove dirette restano separate dal confronto controllato.

La [scheda Liquid AI](https://huggingface.co/LiquidAI/LFM3-1.7B) confronta in BF16 LFM3 1.7B e Qwen3.5 4B. BFCL V4 favorisce LFM (71,39 contro 55,12), MCP-Atlas favorisce Qwen (41,37 contro 32,57). Sono risultati del produttore con un altro runtime. Ripetere la valutazione sui casi italiani e in Q4. Il [listino di licenza Liquid](https://www.liquid.ai/pricing) indica uso gratuito sotto 10 milioni USD di fatturato annuo. [Qwen3.5 4B](https://huggingface.co/Qwen/Qwen3.5-4B) dichiara Apache 2.0. Verificare sempre i termini della versione e degli artefatti scelti.

#### Altre API considerate negli studi 02 e 06

Solo riferimento storico. Nessuna di queste API entra nella selezione corrente.

Stessa ipotesi di 2.000 token di ingresso e 500 di uscita per chiamata. Tariffe standard a contesto breve. Le valute restano separate. Il fornitore rimanda al listino pubblico da verificare prima di ogni prova.

| Fornitore | Modello | Valuta | Input / milione | Output / milione | Per 1.000 chiamate |
|---|---|---|---:|---:|---:|
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 3.5 Flash-Lite | USD | 0,30 | 2,50 | 1,85 |
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 3.8 Flash · fino al 31/12/26 | USD | 0,75 | 3,75 | 3,375 |
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 3.8 Flash · dal 01/01/27 | USD | 1,50 | 7,50 | 6,75 |
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 4 Hydrogen | USD | 1,50 | 7,50 | 6,75 |
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 4 Neon | USD | 3,00 | 15,00 | 13,50 |
| [Google](https://aistudio.google.com/docs/pricing) | Gemini 3.1 Pro Preview | USD | 2,00 | 12,00 | 10,00 |
| [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) | Claude Haiku 5.5 | USD | 0,10 | 0,50 | 0,45 |
| [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) | Claude Sonnet 5.5 | USD | 2,00 | 10,00 | 9,00 |
| [Mistral](https://docs.mistral.ai/inference/pricing?currency=usd) | Small 4 | USD | 0,15 | 0,60 | 0,60 |
| [Mistral](https://docs.mistral.ai/inference/pricing?currency=usd) | Large 4 | USD | 0,70 | 2,10 | 2,45 |
| [Mistral](https://docs.mistral.ai/inference/pricing?currency=usd) | GLM-5.4 | USD | 1,40 | 4,40 | 5,00 |
| [Groq](https://console.groq.com/docs/models) | GPT-OSS 20B | USD | 0,17 | 0,36 | 0,52 |
| [Groq](https://console.groq.com/docs/models) | GPT-OSS 120B | USD | 0,33 | 0,71 | 1,015 |
| [Together](https://www.together.ai/pricing) | Qwen3.8 Flash | USD | 0,15 | 0,47 | 0,535 |
| [Fireworks](https://fireworks.ai/pricing) | DeepSeek V4.1 Flash 1017 | USD | 0,30 | 1,20 | 1,20 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | GPT-OSS 20B | EUR | 0,04 | 0,15 | 0,155 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | GPT-OSS 120B | EUR | 0,08 | 0,40 | 0,36 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | Qwen3.5 9B | EUR | 0,10 | 0,15 | 0,275 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | Qwen3.6 35B-A3B | EUR | 0,17 | 1,15 | 0,915 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | Qwen3.8 27B | EUR | 0,40 | 2,70 | 2,15 |
| [OVHcloud](https://www.ovhcloud.com/it/public-cloud/prices/) | Gemma 4 26B-A4B | EUR | 0,09 | 0,35 | 0,355 |

La [qualifica Gemini di sviluppo](../workstreams/ai-model-eval-gemini-native-modelaccess-results-2026-09-05.md) ha raggiunto 13/13 e 15/15 su due gruppi sintetici con correzioni e riprove mirate. Conservare il riferimento separato dalle prove nuove. I test pubblici alla massima intensità di ragionamento ([Luna](https://artificialanalysis.ai/models/gpt-6-luna/), [Terra](https://artificialanalysis.ai/models/gpt-6-1-terra/), [Sol](https://artificialanalysis.ai/models/gpt-6-2-sol/), [Astra](https://artificialanalysis.ai/models/gpt-6-3-astra/)) non stimano la latenza del dialogo ordinario. Iniziare con ragionamento disattivato o basso se supportato, poi aumentare solo a fronte di errori osservati.

#### Specialisti e server rinviati

- Ricerca semantica, solo dopo confronto con query esatte e ricerca lessicale. Candidati Qwen3-Embedding 0.6B, multilingual-e5-small, BGE-M3. Valutare Qwen3-Reranker 0.6B o BGE solo se l’ordine dei risultati è insufficiente (studio 04).
- Voce. Prima ipotesi Whisper small INT8 con faster-whisper o whisper.cpp, confronto Qwen3-ASR 0.6B/1.7B, Parakeet TDT 0.6B v3 e varianti italiane. Per sintesi, voce di sistema, Kokoro, Piper, Qwen3-TTS o Chatterbox. Verificare italiano, licenze delle voci e costo delle alternative OpenAI/Google separatamente (studio 05).
- [FunctionGemma 270M](https://gemma.ai/models/functiongemma/model-card/) solo per funzioni stabili con dati di adattamento. [MedGemma](https://developers.google.com/health-ai-developer-foundations/medgemma/model-card) escluso dal dialogo generico e dalla pianificazione del Mondo Corpo.
- Per un’eventuale infrastruttura dedicata, confrontare dapprima GPT-OSS 20B/120B, Gemma 4 26B e Qwen3.6 35B via API. Tenere in riserva Ministral 14B, Gemma 4 12B/31B, Qwen 9B/27B e famiglie 35B, GLM e DeepSeek. Valutare il server solo con carico misurato, costo totale, disponibilità richiesta e qualità equivalente. I parametri attivi di un modello a esperti non esprimono la memoria necessaria per tutti i pesi.

### Pianificazione congiunta nella Home in 2.5

**Percorso attivo.** Nella chat interna normale ed espansa la persona autenticata può chiedere un piano su una fascia giornaliera ripetuta per 1–7 giorni. Si parte dal giorno indicato, con il fuso della vista o dell'account. Il [riconoscimento IT/EN](../../apps/backend/src/dante/modules/intelligence/application/week_intent.py) richiede durate e condizioni esplicite. Questa operazione è locale e non invoca provider. La qualificazione delle formulazioni libere resta distinta.

> Organizza da domani per 5 giorni dalle 9 alle 12: Inglese 45 minuti x 2 preferibilmente 9-10, Palestra 60 minuti x 2 non consecutivi, Lettura 30 minuti facoltativa priorità 2, pausa 10 minuti, riposo 30 minuti

> Plan from tomorrow for 3 days from 9 to 12: Research 60 minutes focus, Draft 45 minutes after 1, Gym 60 minutes optional priority 2, focus 1 per day, 1 free window

- **Creazione.** Un titolo con durata produce una nuova attività per ciascun blocco. «Evento» davanti al titolo crea un evento. «x 2» chiede due blocchi indipendenti, senza creare una serie. Un nome uguale a quello di un impegno esistente non autorizza a cambiarlo.
- **Spostamento.** Solo una clausola esplicita come «sposta Inglese del 2090-03-07» permette di ricalcolare l'orario di una singola attività personale semplice entro l'orizzonte. La durata resta quella salvata. Restano fissi gli altri impegni. Se il primo comando libera la posizione, un nuovo blocco può occuparla nella stessa transazione. Sessioni, blocchi, dipendenze reali, promemoria attivi e strutture incompatibili impediscono di trattare l'attività come liberamente spostabile.
- **Regole del blocco.** «solo 9-10» impone l'intera fascia, «preferibilmente 9-10» orienta il confronto. «entro 2090-03-08» impone l'ultimo giorno incluso. «dopo 1» impone la fine del primo blocco prima dell'inizio di quello indicato, contando i blocchi nell'ordine della richiesta dopo le ripetizioni. Non attesta l'esecuzione di un prerequisito. «non consecutivi» separa le ripetizioni marcate dello stesso titolo di almeno due date. L'orizzonte non stabilisce distanze da attività esterne al gruppo.
- **Limiti globali.** «pausa 10 minuti» protegge il margine tra blocchi e rispetto alle occupazioni della stessa giornata. «riposo 30 minuti» conserva uno spazio continuo nella fascia di ogni giorno, che può includere una pausa. «1 fascia libera» riserva almeno una fascia intera. «massimo 180 minuti al giorno» conta l'unione degli intervalli esistenti della giornata e i nuovi blocchi. «concentrazione 1 al giorno» limita i soli blocchi esplicitamente marcati «concentrazione». Nessuna classificazione implicita degli altri impegni.
- **Priorità.** Tutto è obbligatorio e indivisibile salvo esplicita facoltatività. «facoltativo» usa il rango 1, «facoltativo priorità 3» precede i ranghi 2 e 1. I ranghi 1–10 valgono per la sola richiesta. Un vincolo non interpretato nella richiesta strutturata interrompe il percorso. Fino a dieci blocchi dopo le ripetizioni.
- **Decisione.** «Simula» davanti alla richiesta mostra il risultato senza offrire una conferma. Per una proposta operativa usare esattamente «Confermo piano 1» o «Confermo piano 2» secondo le opzioni esposte, oppure «No». Un semplice «Confermo» non basta. Dopo un'interruzione o un cambio della Timeline serve un'altra anteprima. Le modifiche multiple hanno la stessa atomicità della [2.4](#azioni-verificate-in-24) e nessun ripristino cumulativo.

**Verifica e confronto.** La [regia](../../apps/backend/src/dante/modules/chat/week.py) legge la proiezione autorizzata per ogni giorno e raccoglie l'impronta delle fonti. Per oggi esclude i minuti passati. Una sessione aperta oggi, una giornata con cambio d'ora o impegni privi di intervallo preciso impediscono di certificare la capacità. Si distingue questo caso da un problema dimostrato impossibile. Il calcolo è relativo alla sola Timeline e ai limiti espliciti, senza inferire disponibilità di persone, luoghi o risorse esterne.

Il [solver congiunto](../../apps/backend/src/dante/modules/temporal/week_solver.py) è separato dal selettore B12. Usa tempi interi al minuto, intervalli opzionali per giorno e un solo worker. Risolve per livelli fissando soltanto ottimi provati. Massimizza prima la copertura per rango, poi minimizza spostamenti, minuti di spostamento, preferenze mancate e picco giornaliero e tutela le fasce interamente libere. A parità preferisce inizi complessivamente anticipati. Il secondo confronto privilegia il picco e le preferenze oppure, in assenza di spostamenti e preferenze, il numero di fasce libere. A parità di indicatori mostra una sola proposta. Un controllo separato ricalcola ammissibilità, copertura, carico, margini, precedenze e riposo senza consultare le variabili CP-SAT.

I due confronti condividono 1,5 s di calcolo. La regia scarta anteprime tardive oltre 8 s senza interrompere forzatamente una lettura già avviata. Un primo ottimo verificato resta consultabile se il secondo confronto esaurisce il tempo. Un timeout senza prova non equivale a impossibilità. L'anteprima non scrive nella Timeline. L'offerta resta nel campo della chat già predisposto per le proposte. Alla conferma il server rivalida proprietario, sessione, ramo, revisione, fuso, dati correnti e orari scelti senza ricalcolare un piano diverso. I comandi nativi rileggono gli effetti prima della ricevuta. Nessuna nuova tabella o API pubblica.

**Evidenza mirata.** [Solver e confronto esaustivo](../../apps/backend/tests/test_candidate_solver.py), [interprete](../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [PostgreSQL](../../apps/backend/tests/integration/database/test_home_chat.py) e [Chromium](../../apps/web/e2e/auth/home-chat.spec.ts) coprono anche quarto orario, blocchi equivalenti con precedenze diverse, rifiuto, modifica concorrente, risposta persa, scelta dopo ricarica e rilettura. In WSL, venti esecuzioni per dimensione del solo calcolo su sette fasce 09–12, una call fissa il terzo giorno 10:30–11:15, durate cicliche 30/45/60 minuti e pause di 10 minuti hanno dato due soluzioni verificate per ciascuna prova. P95 empirico (19° valore ordinato) di 11,8 / 56,4 / 157,3 / 262,6 ms per 2 / 5 / 8 / 10 blocchi. Questi tempi escludono database, trasporto e rendering.

**Confine del lavoro.** Le sezioni seguenti descrivono anche gli obiettivi più ampi e gli esperimenti precedenti. Restano fuori da questo percorso le fasce diverse per singolo giorno, il frazionamento, lo spostamento congiunto di più impegni esistenti, il carico tra settimane, le politiche tra Mondi e l'accesso esterno. La 2.6 verifica la qualità complessiva sul prodotto.
