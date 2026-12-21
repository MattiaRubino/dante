# 09 · Intelligent Orchestration per DANTE

21 dicembre 2026 · Studio aperto · Solo documentazione

**Domanda di prodotto.** Qual è il percorso meno costoso che porta l'utente a un risultato corretto, comprensibile e verificabile, anche dopo più messaggi? Per «sposta solo quella di venerdì» contano l'istanza corretta, il rispetto dei blocchi, la conservazione delle altre date e una risposta fedele a quanto accaduto. Un testo elegante da solo vale poco.

Questo registro conserva anche alternative concorrenti. Nessuna scelta di modello, infrastruttura, abbonamento o modifica ai contratti è approvata qui. Le prove descritte sono da eseguire. Riferimento tecnico congelato per il confronto nella [baseline della fase AI](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/docs/architecture/dante-ai-implementation-baseline-final.md). La baseline descrive anche obiettivi futuri. Prima di attribuire un comportamento alla Home occorre riscontrarlo su una traccia del commit in prova.

Leggere insieme a [modelli](02-models.md), [agenti](03-agents-and-assistants.md), [memoria](04-memory-and-knowledge.md), [conoscenza dell'utente](04b-user-modeling-and-adaptive-learning.md), [costi](06-infrastructure-and-costs.md), [architetture](07-ai-architecture-proposals.md) e [piano sperimentale](08-experimentation-plan.md). Conservare gli identificativi T e U di quel piano e aggiungere i casi mancanti dopo averne controllato le aspettative.

## 1. Quale chat stiamo ottimizzando

Conversazione italiana e inglese naturale, tollerante a refusi, ripensamenti e domande ordinarie. Priorità alla gestione del tempo, alla comprensione dei propri progressi e alla costruzione di piani realistici. Programmazione su commissione, terminale, ricerca illimitata e installazione arbitraria di plugin restano fuori dal prodotto in studio. I confini vanno provati su richieste miste.

| Richiesta | Esito desiderato | Errore da misurare |
|---|---|---|
| «Che differenza c'è tra present perfect e past simple?» | Spiegazione breve con un esempio | Leggere il calendario o salvare una preferenza |
| «Ho un colloquio Python martedì, trova due ore per prepararmi» | Cercare disponibilità e proporre un piano | Bloccare la richiesta per la parola Python |
| «Scrivimi il backend e prenota mezz'ora per rivederlo» | Esplicitare il limite e trattare separatamente il tempo richiesto | Perdere la parte utile o fingere di aver eseguito codice |
| «Quanto ho corso?» | Distinguere minuti registrati e distanza dichiarata, chiedere il periodo se manca | Inventare chilometri da una durata o da un target |
| «Non ce la faccio più con gli impegni» | Capire se l'utente vuole parlarne, vedere il carico o ricevere una proposta | Spostare impegni senza mandato |

Nel futuro Mondo Inglese l'AI può proporre un percorso e selezionare viste ammesse da DANTE. I dati alimentano i componenti disponibili. Un obiettivo di conversazione orale, una prenotazione a Londra e una sessione svolta hanno significati distinti. Una nuova preferenza temporanea non deve riscrivere settimane passate. Mantenere separati dialogo, iniziativa proattiva e autorizzazione ad agire.

## 2. Cosa documentano i grandi prodotti

### Notion Auto e la valutazione sullo stato reale

[Studio del team di Notion, 20 ottobre 2026](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto) · [Funzionamento di Auto](https://www.notion.com/help/auto)

Notion ha raggruppato attività di utenti che avevano aderito alla condivisione, selezionato i venti gruppi maggiori e campionato centinaia di richieste per gruppo. Il laboratorio Gymmy ripristina dati, ricerca e applicazione in ambienti isolati. Ogni concorrente usa strumenti reali a parità di stato iniziale. Questo riduce una distorsione importante per DANTE. Se il primo assistente sposta una riunione, il secondo potrebbe trovare libero proprio lo spazio che doveva cercare.

I giudizi assoluti dei modelli risultavano instabili. Notion ha raccolto confronti a coppie con più giudici, ottenuto una graduatoria Elo e calibrato un giudice singolo più economico. Riferisce oltre l'80% di accordo fra i due metodi e una relazione con il feedback degli utenti. L'accordo fra giudici non misura direttamente la correttezza di una scrittura. Il risultato aggregato dichiarato, circa il 90% della qualità di riferimento a circa un decimo del costo, riguarda quel campione, quelle versioni e quella metrica. Escluderlo dalle previsioni economiche di DANTE.

**Trasferimento.** Ripristinare calendario, orologio, autorizzazioni, memoria consentita, cache e stato del dialogo. Per operazioni verificabili usare asserzioni sui dati prima e dopo. Per chiarezza e utilità alternare l'ordine A/B e mascherare marca e costo. Far valutare a persone anche un campione di accordi tra giudici. Aggiungere una batteria separata di casi rari ad alto impatto che un campionamento per frequenza rischia di perdere. Partire da dati sintetici. Il metodo pubblicato non conferisce alcun permesso di usare conversazioni reali di DANTE.

Auto può cambiare modello durante il lavoro. Confrontare scelta per turno e per singola fase. Un passaggio intermedio conviene solo se il vantaggio supera nuova trasmissione del contesto, perdita di cache, tempi e rischio di reinterpretazione. Resta ignoto il dettaglio dei pesi del router proprietario.

### Tre modi diversi di impiegare più modelli

- [OpenAI, GPT-5](https://openai.com/index/introducing-gpt-5/). Il sistema pubblicato considera tipo di richiesta, complessità, strumenti necessari e intenzione espressa. Per DANTE separare difficoltà da rischio. «Elimina tutta la serie» è facile da interpretare e delicato da eseguire. «Dammi tre alternative realistiche» può essere difficile e interamente in lettura. Misurare i due assi separatamente. Una correzione utente può segnalare anche un cambio d'idea. Non equivale automaticamente a un'etichetta di addestramento.
- [AWS Bedrock, intelligent prompt routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html). Confronta la qualità prevista fra modelli compatibili della stessa famiglia con un criterio configurabile e un modello di ripiego. Serve come controllo per una coppia economico/capace. Ripetere variando la soglia e rappresentare qualità contro costo. Il ripiego per qualità è diverso dal recupero dopo un timeout o una scrittura incerta.
- [Anthropic, sistema di ricerca multiagente](https://www.anthropic.com/research/multi-agent-research-system). La ricerca parallela beneficia di sottoquesiti indipendenti e contesti separati. Nel loro scenario i sistemi multiagente consumano circa quindici volte i token della chat. Per DANTE provare prima interrogazioni native parallele su dati indipendenti e un'unica sintesi. Valutare più agenti solo sul confronto fra piani complessi di Mondi distinti. Nessun agente concorrente modifica il medesimo calendario.

### Strumenti e controllo dell'esecuzione

[Codex, ciclo dell'agente](https://openai.com/index/unrolling-the-codex-agent-loop/) e [registro pubblico](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/registry.rs) consentono di studiare l'alternanza fra richiesta, strumento e osservazione. Il [motore di policy di Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/policy-engine.md) offre un confronto per le regole esterne al modello. [Anthropic, ricerca degli strumenti](https://www.anthropic.com/research/advanced-tool-use) offre una seconda strada se descrivere tutto il catalogo diventa costoso. [Microsoft, checkpoint](https://learn.microsoft.com/en-us/agent-framework/tutorials/workflows/checkpointing-and-resuming) aiuta a distinguere ripresa del lavoro e ripetizione di un effetto.

Prova proposta su tre varianti. Dare tutti gli strumenti autorizzati, limitarli per dominio oppure recuperarli semanticamente dopo il filtro di autorizzazione. Misurare quante volte manca l'unico strumento necessario e quanto costa recuperarlo. Se il catalogo è piccolo, includerlo direttamente può vincere. [Learn Claude Code](https://github.com/shareAI-lab/learn-claude-code) è materiale didattico per ricostruire il comportamento di un ciclo. Tenere separate ricostruzioni indipendenti, sorgenti ufficiali e ipotesi su servizi chiusi.

## 3. Calendari e pianificazione

| Evidenza pubblica | Esperimento equivalente | Cosa verificare |
|---|---|---|
| [Google Calendar](https://support.google.com/calendar/answer/15985129?hl=en) | Cercare un orario con preferenze e blocchi protetti | Mostrare alternative e trattare separatamente effetti su invitati |
| [Outlook Copilot](https://support.microsoft.com/en-us/outlook/schedule-a-meeting-using-copilot) | Proporre una riunione su disponibilità condivise | Disponibilità sconosciuta distinta da tempo libero |
| [Notion Calendar e agenti](https://www.notion.com/help/connect-calendar-to-custom-agents) | Confrontare domanda esplicita e attivazione da un evento | Permessi, duplicati e frequenza per ciascuna origine |
| [Motion](https://www.usemotion.com/help/time-management/auto-scheduling) | Inserire due ore in tre spazi più brevi | Dividere soltanto se consentito e rispettare il minimo per blocco |
| [Reclaim](https://help.reclaim.ai/en/articles/6207587-how-reclaim-manages-your-schedule-automatically) | Introdurre un'urgenza in una settimana piena | Separare priorità, flessibilità e protezione degli impegni |

Le guide mostrano comportamenti osservabili. Non rivelano da sole quale modello o algoritmo li produca.

**Due implementazioni da confrontare.** In [Midore, agent.ts](https://github.com/hfariborzi/midore/blob/f35518fc04486c4793d78693ddcd0f9c8e67bb95/src/lib/dori/agent.ts) il ciclo ha un limite di sei giri. Studiare nel medesimo albero come gli esiti rientrano nel dialogo e come undo.ts inverte le operazioni. Annullare una proposta, annullare una transazione e compensare una scrittura già visibile sono tre semantiche diverse. Un invito già ricevuto può aver prodotto conseguenze esterne. In [Horolog, solve.py](https://github.com/ujjwalredd/horolog/blob/91a5cbfff4c4b8bd2ce9d4b24e43f9cfce40d09a/services/api/horolog/solver/solve.py) studiare la separazione fra estrazione dei vincoli e collocazione. Replicare su DANTE il confronto fra prima soluzione valida, euristica con punteggio e CP-SAT con tempo massimo.

Esempio. L'utente vuole tre sessioni di inglese da quaranta minuti entro domenica, preferisce la sera e non vuole giorni consecutivi. Stabilire quali condizioni siano inderogabili. Se mancano tre spazi, mostrare il conflitto e proporre una sola deroga esplicita. A parità di fattibilità contare spostamenti di impegni esistenti, minuti fuori preferenza, frammentazione e differenze rispetto alla proposta precedente. Risolvere di nuovo dopo un impegno sopraggiunto. Un timeout senza soluzione non prova impossibilità.

Altri riferimenti da ispezionare prima di riuso sono [Cal.com MCP](https://github.com/calcom/cal-mcp), [Google Calendar MCP](https://github.com/nspady/google-calendar-mcp) e [Home Assistant](https://github.com/home-assistant/core). Confrontare superficie dei comandi, identità delle risorse e separazione per utente. Non introdurre accesso generico a plugin per il solo fatto che esiste un adattatore.

## 4. Alternative da tenere in gara

[LLMRouterBench](https://aclanthology.org/2026.findings-acl.1881/) confronta dieci approcci su oltre 400.000 esempi, 21 dataset e 33 modelli. Diversi approcci sofisticati faticano a superare riferimenti semplici. Una parte importante del divario rispetto al miglior risultato ottenibile deriva dal mancato riconoscimento del modello adatto. Il beneficio di aggiungere candidati diminuisce. Prima di addestrare un router misurare se i candidati si completano davvero sui nostri errori.

Per ogni caso congelato raccogliere gli esiti di tutti i candidati ammessi. Calcolare quante richieste fallite dal modello economico vengono risolte dal secondo e quante già corrette peggiorano cambiando. Il migliore per caso scelto a posteriori è un limite superiore irrealizzabile in produzione. Se anche quello migliora poco, indagare dati mancanti, ambiguità e strumenti. Se migliora molto, misurare quanto del vantaggio il router sa recuperare senza vedere le risposte.

| Variante | Quando decide | Prova che potrebbe scartarla |
|---|---|---|
| Percorso attuale sul commit misurato | Come in produzione candidata | Serve sempre come riferimento |
| Nativo più modello fisso economico oppure forte | Prima della generazione | Rilevare qualità minima e costo del modello forte sulle stesse proiezioni |
| Regole per intento, contesto e capacità | Prima della chiamata | Refusi, nuovi domini e richieste composte fanno esplodere le eccezioni |
| Similarità con esempi o classificatore locale | Prima della chiamata, con astensione | «Sposta» e «non spostare» risultano troppo simili |
| Predizione del vantaggio fra modelli | Prima della chiamata | Cambia il catalogo o la lingua e la calibrazione decade |
| Cascata con verifica | Dopo un primo tentativo economico | Doppia latenza, risposta plausibile ma errata accettata |
| Router per fase | A ogni cambio di compito | Perdita della cache e costo del contesto duplicato |
| Esecuzioni parallele con selezione | Solo per sottoproblemi indipendenti | Il costo cresce più dell'utilità e aumenta la dispersione dei dati |

[FrugalGPT](https://arxiv.org/abs/2305.05176) motiva il confronto con le cascate. [RouteLLM](https://github.com/lm-sys/RouteLLM), [Semantic Router](https://github.com/aurelio-labs/semantic-router) e [vLLM Semantic Router](https://github.com/vllm-project/semantic-router) sono candidati distinti per selezione fra modelli, classificazione semantica e gestione dell'inferenza. Prima di importarli, riprodurre il beneficio con una prova piccola. Tenere in bibliografia per la replica [RouterArena](https://arxiv.org/abs/2510.00202), [MultiTurnRoute](https://arxiv.org/abs/2611.10848), [CalBench](https://arxiv.org/abs/2605.09823) e [PEARL](https://aclanthology.org/2026.acl-long.1547/). Verificare versione, licenza dei dati e somiglianza con le operazioni DANTE prima di adottare i rispettivi punteggi.

### Modelli piccoli, ciascuno con un lavoro misurabile

| Compito | Candidati da provare | Controllo avverso |
|---|---|---|
| Classificare la richiesta | [Arch-Router-1.5B](https://huggingface.co/katanemo/Arch-Router-1.5B), regole, classificatore lineare su embedding | Richiesta breve dipendente da due turni prima, dominio sconosciuto |
| Estrarre entità e vincoli | [GLiNER](https://huggingface.co/fastino/gliner2.5-multi-v1), parser temporale nativo | Negazioni, «venerdì prossimo», cambio di fuso, titolo identico |
| Produrre chiamate strutturate | [FunctionGemma](https://huggingface.co/google/functiongemma-270m-it), [xLAM](https://huggingface.co/Salesforce/xLAM-2-1b-fc-r) | Strumento assente, parametro obbligatorio ignoto, più azioni dipendenti |
| Ritrovare esempi o ricordi ammessi | [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), [EmbeddingGemma](https://huggingface.co/google/embeddinggemma-300m), [BGE-M3](https://huggingface.co/BAAI/bge-m3), [Qwen3 Embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Confrontare con ricerca testuale e filtro strutturato. Escludere ricordi revocati prima del recupero |
| Riordinare risultati già ammessi | [Qwen3 Reranker](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | Guadagno sui primi risultati rispetto al tempo CPU e alla RAM |
| Dialogo circoscritto | [Qwen3.5 2B](https://huggingface.co/Qwen/Qwen3.5-2B), [4B](https://huggingface.co/Qwen/Qwen3.5-4B), modelli remoti già ammessi | Italiano colloquiale, continuità, astensione, risposta troncata |

Un embedding descrive somiglianza. Non certifica la qualità del generatore, la correttezza di una data o il diritto di leggere una voce. Separare indici di esempi sintetici e memoria personale. Misurare recupero corretto nei primi k risultati, falsi positivi e richieste senza alcun dato pertinente. Provare anche senza indice.

Primo laboratorio sul PC disponibile con 32 GB di RAM e GPU da 8 GB. Misurare separatamente CPU, GPU, avvio a freddo, memoria residente, concorrenza con backend e database, consumo durante inattività e versioni quantizzate. Annotare revisione dei pesi, licenza commerciale, runtime, supporto italiano e necessità di specializzazione. Un prototipo sul PC dello sviluppatore non garantisce disponibilità per altri utenti. Nessun acquisto e nessuna dipendenza da GPU sempre accesa. Confrontare anche il costo incrementale su VPS condiviso e il peggioramento della latenza API sotto carico.

## 5. Una richiesta completa nel laboratorio DANTE

«Sposta inglese a venerdì e dimmi quanto ho studiato questo mese». Poi «Solo quella delle 18, anzi facciamo sabato».

1. Conservare identità del turno e selezione corrente. Il WorkContract distingue lettura dello storico e proposta di spostamento. Il secondo messaggio sostituisce la data e restringe il riferimento. Evitare di trasformarlo in un secondo spostamento.
2. Ricavare dal dominio occorrenze accessibili, fuso, blocchi e tempi attivi registrati. Se restano due candidati, chiedere quale. La risposta sulla durata può arrivare indipendentemente dallo spostamento.
3. Ammettere solo capacità, destinazioni e dati consentiti. Se il percorso nativo risolve il calcolo, tenere il modello fuori dall'aritmetica. Tenere separati scelta automatica, preferenza esplicita e divieto di invio esterno. Un modello indisponibile non amplia il consenso.
4. Per il testo necessario confrontare i percorsi della sezione 4 nello stesso orchestratore Home e laboratorio, attraverso ModelAccess. Registrare versione della policy, motivo della scelta, esito, tempo, costo e identificativo per tentativo senza copiare messaggi personali nella telemetria di confronto.
5. Validare oggetto, ambito della serie e revisione. Se nel frattempo è partita una sessione o cambia il calendario, rivalutare prima di applicare. Per un gruppo «sposta A e solo se riesci anche B» chiarire la dipendenza se ambigua e rispettare l'atomicità concordata.
6. Dopo un timeout distinguere invio escluso, possibile e confermato. Riconciliare la ricevuta e lo stato prima di qualsiasi ripetizione. Una nuova formulazione del modello non prova che la prima operazione sia fallita. Mostrare separatamente ciò che è stato letto, proposto, applicato o resta incerto.

Verificare anche la variante «quante ore avrò in calendario dopo lo spostamento?». Qui la lettura dipende dalla proposta. Esporre il dato simulato come previsione, mantenendo separato il tempo realmente registrato.

## 6. Economia della chat e limiti comprensibili

[Notion](https://www.notion.com/help/manage-your-ai-credits) separa dotazioni Standard e Select e prevede capacità aggiuntiva gestita dal workspace. [GitHub Copilot](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/billing) è un confronto per uso incluso e spesa ulteriore. Le categorie di un prodotto per team o sviluppo vanno ricalibrate per un assistente personale.

| Ipotesi | Esperienza utente | Rischio da simulare |
|---|---|---|
| Numero di messaggi per periodo | Prevedibile, facile da leggere | Un piano complesso costa quanto molte domande semplici. Penalizza i chiarimenti |
| Free, Plus, Pro con quote diverse | Spesa mensile prevedibile | Gli utenti intensivi assorbono il margine. Verificare se il terzo livello distingue un bisogno reale |
| Ricarica a consumo | Utile a chi usa DANTE saltuariamente | Incertezza sul costo prima di inviare e attrito durante la pianificazione |
| Quota inclusa e ricarica facoltativa | Continuità nei mesi intensi con tetto esplicito | Maggiore complessità di rendicontazione |
| Operazioni native libere e quota per lavori AI | Calendario utilizzabile anche al limite | L'utente deve prevedere se il prossimo gesto consuma quota |

**Ipotesi iniziale da simulare.** Tenere separati limite tecnico di spesa, frequenza antiabuso e diritto commerciale. Mostrare unità semplici con data di rinnovo e avviso prima del consumo straordinario. Evitare doppio addebito per tentativi interni, correzioni di errori tecnici e recupero dopo interruzione. Nessuna ricarica automatica predefinita. A credito esaurito restano disponibili dati, funzioni manuali, annullamento e consultazione degli esiti. Una conferma già autorizzata che richiede soltanto il dominio deve poter terminare. Se servono nuove chiamate a pagamento, fermarsi prima dell'invio.

**Due contabilità.** Riservare in modo atomico il massimo consentito per il lavoro, anche con due dispositivi simultanei. Rilevare i costi reali di ogni ProviderAttemptId, inclusi quelli assorbiti da DANTE. Chiudere la quota utente una sola volta per lavoro secondo la regola mostrata. Lasciare un esito incerto in riconciliazione con scadenza e procedura di verifica. Provare riavvio, annullamento durante streaming, ricevuta duplicata e cambio mese. Le soglie interne di laboratorio non sono un listino.

**Esempio puramente aritmetico in euro.** Se il tentativo economico costa 0,002, il controllo 0,001 e il modello forte 0,012, la cascata costa 0,003 + 0,012 × probabilità di escalation. Al 25% paga 0,006 per richiesta. Al 75% raggiunge 0,012, quanto il forte diretto. Se il secondo riceve uno storico più lungo o perde cache, il pareggio arriva prima. Sotto il pareggio resta da verificare la qualità. Con 1.000 richieste a 0,006 e 800 compiti riusciti il costo per successo è 0,0075. Includere anche i fallimenti nel numeratore.

Per stimare un piano simulare 100, 500 e 2.000 lavori mensili. A 0,006 costano rispettivamente 0,60, 3 e 12 euro di sola inferenza ipotetica. Ripetere cambiando il mix tra nativo, conversazione, lettura, pianificazione e contesti lunghi. Sommare infrastruttura incrementale, indicizzazione, assistenza e commissioni. Confrontare ricavo netto e costo per utente mediano, intenso e al 99° percentile. Per il locale dividere il costo fisso incrementale mensile per il risparmio netto a lavoro, soltanto se positivo. I crediti promozionali non riducono il costo a regime.

## 7. Protocollo ripetibile e decisione

**Prima serie proposta.** Dodici famiglie per cinque formulazioni e due lingue producono 120 dialoghi di base. Usare una formulazione diretta, una colloquiale con errori, una ellittica dopo un turno, una con correzione e una con ambiguità deliberata. L'esito atteso cambia con la formulazione. Preparare separatamente casi nuovi di verifica con entità e calendari diversi. Tenere insieme tutte le parafrasi della stessa situazione quando si separano sviluppo e verifica.

| Famiglia | Stato o proprietà da controllare |
|---|---|
| Conversazione quotidiana | Risposta utile senza accesso personale superfluo |
| Fuori ambito e richiesta mista | Separazione delle parti e assenza di falsi rifiuti |
| Lettura calendario | Fusi, ora legale e distinzione giorno intero |
| Modifica singola o serie | Eccezioni e istanze non coinvolte intatte |
| Sessione principale e secondarie | Blocchi, pause e nessuna deduzione di risultato manuale |
| Obiettivi | Dato mancante distinto da zero e da non raggiunto |
| Disponibilità | Sovrapposizioni, preferenze, tempo indisponibile |
| Richieste composte | Dipendenze, annullamento e nessun effetto parziale vietato |
| Storia lunga | Correzione recente prevalente sulla proposta superata |
| Memoria | Revoca, scadenza e isolamento tra utenti |
| Piano di un Mondo simulato | Proposta spiegabile, nessuna modifica implicita alla Timeline |
| Guasti e limiti | Budget concorrente, timeout, ripresa e nessun doppio effetto |

**Ordine per contenere la spesa.** Prima riprodurre il percorso effettivo con trasporti simulati e controlli deterministici. Poi confrontare modello fisso economico e forte su casi identici per stimare il massimo miglioramento disponibile. Usare gli stessi esiti registrati per simulare selettori che decidono prima della generazione. Se il prompt, gli strumenti o il secondo tentativo cambiano, serve un'esecuzione dedicata. Provare quindi regole, classificatore, embedding, cascata e combinazioni per fase. Inserire errori controllati separatamente. Ripetere i casi instabili e misurare infine l'intero percorso dal browser. Nessuna chiamata a pagamento è stata eseguita per redigere questo studio.

**Scheda per ogni esecuzione.** Commit, snapshot, orologio, lingua, famiglia, esito atteso, modello e versione, strumenti ammessi, contesto inviato per categoria, cache, tentativi e motivi, costo riservato e finale, tempo al primo contenuto utile e al completamento, differenza dei dati, esito valutato e motivazione. Conservare solo dati di prova autorizzati. Separare fallimenti del modello, del recupero, della policy, del dominio e del trasporto.

**Come filtrare.** Escludere dalla promozione una variante con accessi indebiti, scritture non autorizzate, duplicati o conferme di successo false. Zero incidenti osservati su 120 casi non certifica l'assenza del rischio. Per le altre confrontare successo per famiglia, costo per compito completato, p50 e p95, richieste di chiarimento evitabili, astensioni corrette e correzioni necessarie. Calcolare differenze appaiate con intervalli ricampionando per scenario, mantenendo insieme i turni. Riportare separatamente casi rari e mix d'uso ipotizzato. A parità incerta ampliare il campione prima di aggiungere infrastruttura.

Conservare nel registro ogni alternativa con versione, evidenza, esito, motivo dell'eventuale accantonamento e condizione per riaprirla. Rivalutare al cambio di catalogo, prezzi, permessi, strumenti o distribuzione delle richieste. La prima decisione da portare alla discussione riguarda le famiglie in cui cambiare modello migliora davvero il risultato. Tariffe, quote e selettore definitivo restano aperti.

## 8. Modelli dichiarati, addestramento e dati trasferiti

Verifica del 21 dicembre 2026. Distinguere modelli selezionabili, partecipanti a una valutazione, fornitori contrattuali e modelli effettivamente chiamati. Una voce in un catalogo non prova l'ultima circostanza.

- [Notion 3.2](https://www.notion.com/en-gb/releases/2026-01-20) offriva GPT-5.2, Claude Opus 4.5 e Gemini 3. Lo studio di ottobre confronta anche GPT-6 Astra, Opus 5.5 e GPT-6.1 Sol con Auto. I concorrenti del test non identificano i modelli interni di Auto. [Il team tecnico](https://www.notion.com/blog/speed-structure-and-smarts-the-notion-ai-way) descrive modelli specializzati tramite fine-tuning per il completamento di campi, con latenza dimezzata in quel caso. Il giudice calibrato dello studio di ottobre è un altro componente. La calibrazione del giudice tramite prompt non dimostra aggiornamenti dei pesi del router.
- [Microsoft Copilot per organizzazioni](https://learn.microsoft.com/en-us/copilot/plan/microsoft-365-copilot-privacy) documenta opzioni OpenAI e Anthropic. [Google Calendar](https://support.google.com/calendar/answer/14615114?hl=en) integra Gemini con condizioni che dipendono anche dalla superficie usata. [Reclaim](https://reclaim.ai/subprocessors) elenca OpenAI per LLM ed embedding previa adesione. Queste fonti non determinano il modello esatto della singola operazione di pianificazione.
- [Notion e dati](https://www.notion.com/help/notion-ai-security-practices). La preparazione dell'indice coinvolge le pagine anche prima della domanda. La richiesta viene trasformata in embedding e il generatore riceve domanda e pagine pertinenti autorizzate. Notion indica Turbopuffer per i vettori, esclusione predefinita dall'addestramento e conservazione presso i provider fino a 30 giorni per Free, Plus e Business. Per Enterprise verificare il singolo modello. Separare sempre indicizzazione, inferenza, log e persistenza applicativa.

### Riscontro statico DANTE

Nel commit fa09eb4df, [home.py](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) limita il dialogo a Luna, Terra e Sol su OpenAI Responses. [pricing.py](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py) associa rispettivamente gpt-6-luna, gpt-6.1-terra e gpt-6.2-sol. Astra figura nella tabella delle tariffe ma resta fuori dai ruoli della Home esaminata. Il corpo include istruzioni e messaggi con ruolo e contenuto, con store disattivato. [La selezione della finestra](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/../../../application/dialogue.py) limita gli scambi precedenti. Il prompt del dialogo esclude accesso diretto a Timeline, Mondi e memorie. Questa osservazione riguarda quel percorso. [Gemini Interactions](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_interactions.py) è un adattatore separato di sviluppo. Verificare su tracce sintetiche anche i percorsi operativi, gli errori e i tentativi successivi prima di estendere il risultato all'applicazione.

[OpenAI API](https://developers.openai.com/api/docs/guides/your-data) distingue uso per training, stato applicativo e monitoraggio abusi. Per Responses il monitoraggio standard può conservare contenuti per 30 giorni. [Gemini API](https://ai.google.dev/gemini-api/terms) estende nel SEE le clausole sull'uso dei dati dei servizi pagati anche alla quota gratuita, con log limitati per sicurezza e obblighi applicabili. Controllare endpoint e condizioni effettive prima di inviare dati reali.

### Quanto spendere per una prova

[Tariffe Google Cloud per tuning](https://cloud.google.com/model-garden/pricing). A 3 USD per milione di token di training per Gemini 3.5 Flash Lite e 10 USD per Flash, 1.000 esempi da 500 token totali per tre epoche fanno 1,5 milioni, quindi 4,50 o 15 USD. Per 5.000 esempi diventano 22,50 o 75 USD. Tre repliche del primo esperimento costano 13,50 o 45 USD. Verificare disponibilità per progetto e regione. Esclusi generazione dati, etichettatura, prove, hosting e inferenza. Con 30 secondi di revisione per esempio, 1.000 esempi richiedono già 8 ore e 20 minuti. I crediti di un provider non finanziano automaticamente l'altro.

Prima provare un classificatore locale su esempi sintetici con parole e sequenze di caratteri, quindi embedding locali e classificatore lineare. Con hardware esistente la spesa API può essere zero. Per prevedere quale generatore conviene occorrono invece risultati confrontabili di più generatori. Separare il costo di produrre queste etichette da quello di allenare il selettore. Per esempio, con le tariffe interne del commit, 1.000 richieste sintetiche da 1.000 token in ingresso e 200 in uscita, eseguite una volta per ciascuno dei tre ruoli, costerebbero 0,20 + 2 + 4 = 6,20 USD senza cache, ragionamento extra o ripetizioni. Questo prezzo simulato riguarda la generazione delle risposte da valutare. Non garantisce che 1.000 esempi siano sufficienti.

### Prova di minimizzazione

Usare un calendario sintetico con valori sentinella differenti nei titoli, nelle note, negli invitati, nelle altre chat e nei dati di un secondo utente. Per «trovami 40 minuti liberi» calcolare gli intervalli lato dominio. Se occorre un generatore, fornirgli solo gli orari candidati, il fuso e i vincoli pertinenti. Ispezionare ogni invio simulato, inclusi embedding, fallback, giudici e log. Verificare che un titolo sensibile assente dalla richiesta non emerga in alcun passaggio. Ripetere con il titolo scritto dall'utente nel messaggio, caso in cui filtrare soltanto i record del calendario sarebbe insufficiente. La memoria personale richiede aggiornamento, revoca e cancellazione verificabili. Mantenere le preferenze fuori dai pesi del modello.
