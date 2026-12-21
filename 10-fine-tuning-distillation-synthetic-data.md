# 10 · Specializzazione dei modelli, distillazione e dati sintetici per DANTE

21 dicembre 2026 · Studio comparativo nel ramo isolato · Nessun addestramento effettuato

**Indirizzo di ricerca aggiornato il 21 dicembre 2026.** Il proprietario esclude il fine-tuning gestito da fornitori esterni, inclusi OpenAI, Gemini e servizi analoghi. La disponibilità del servizio o del modello base può cessare. Tariffe ed esempi gestiti restano sotto come confronto storico, esclusi dal piano di prova. Restano aperti dati sintetici verificabili, valutazione di modelli congelati e, previa decisione su AI-15, specializzazione con pesi e adattatori conservabili ed eseguibili in autonomia. Per questi ultimi richiedere disponibilità della base esatta, tokenizer, licenza, configurazione, ambiente riproducibile e test di ripristino senza dipendenza dal servizio del fornitore. L'esclusione riguarda l'addestramento gestito. L'inferenza API rimane valutabile entro le regole del progetto.

## 1. Decisione da preparare

Quanto valore aggiunge uno specialista piccolo, rispetto a regole di dominio, esempi nel prompt e modelli esistenti, quando l'utente scrive in modo impreciso e cambia idea? Il primo candidato è la comprensione di una richiesta di modifica. Un altro candidato, da valutare separatamente, è la previsione del vantaggio di usare un modello più costoso. Il primo richiede esempi annotati dell'intenzione. Il secondo richiede esiti comparabili di modelli diversi.

La [baseline al commit fa09eb4df](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/docs/architecture/dante-ai-implementation-baseline-final.md) esclude l'addestramento, anche nel lavoro sulla memoria. Questo studio lascia intatto AI-15. Definire casi sintetici, controllare le risposte e confrontare modelli congelati è separabile dal modificare pesi. Anche un classificatore supervisionato locale è addestramento. Prima di provarlo decidere esplicitamente se ammettere nel solo laboratorio pesi derivati da dati sintetici di provenienza verificata, con quale finalità e quali vincoli di distribuzione. L'eventuale rilascio richiederebbe una decisione distinta.

Punti di raccordo con [08 · piano di prova](08-experimentation-plan.md), [09 · orchestrazione](09-intelligent-orchestration.md) e [04b · profilo personale](04b-user-modeling-and-adaptive-learning.md). Preferenze, eccezioni temporanee, obiettivi e revoche restano dati modificabili a runtime. Nessun aggiornamento continuo dai messaggi degli utenti.

## 2. Cosa trasferire dalle aziende

### Google · FunctionGemma e Mobile Actions

[Annuncio tecnico](https://blog.google/innovation-and-ai/technology/developers-tools/functiongemma/) e [guida riproducibile](https://ai.google.dev/gemma/docs/mobile-actions?hl=it). Google parte da un modello di 270 milioni di parametri e lo specializza su un repertorio di sette azioni, inclusa la creazione di un evento. Gli esempi combinano descrizioni delle funzioni, riferimento temporale, frase dell'utente e chiamata attesa. Nel test Mobile Actions l'accuratezza dichiarata passa dal 58% all'85%. È un guadagno di 27 punti sul compito dimostrativo. Restano errori anche in un ambiente ristretto.

Per DANTE ripetere il confronto a catalogo fisso con stesso orologio e stesse funzioni, usando prima esempi nel prompt e poi, se autorizzato, adattamento. Aggiungere casi in cui nessuna funzione è corretta. Valutare separatamente nome della funzione, argomenti, identificativo, portata della serie e scelta di chiedere chiarimenti. L'italiano colloquiale e le modifiche a più turni restano da misurare. Una chiamata proposta dal modello non concede diritti di scrittura.

### Salesforce · APIGen e APIGen-MT

[APIGen](https://arxiv.org/abs/2406.18518) ha prodotto 60.000 esempi con filtri successivi su struttura, esecuzione e significato. Un formato accettato può indicare l'oggetto sbagliato. Una chiamata eseguita senza errori può modificare tutta la serie invece di una sola istanza. Verificare anche ciò che doveva rimanere invariato.

[APIGen-MT](https://arxiv.org/abs/2504.03601) prepara prima un compito verificabile con dati, regole, strumenti e profilo simulato. Poi simula il dialogo, filtra le traiettorie e addestra sulle risposte dell'assistente, escludendo dal calcolo della perdita le altre parti della conversazione. La valutazione pubblicata riguarda anche commercio e trasporti. La validità sulla Timeline va provata.

Applicazione. Costruire prima una settimana sintetica e il risultato ammesso, poi scrivere il dialogo naturale che porta a quel risultato. Consegnare al simulatore dell'utente l'intenzione nascosta, all'assistente soltanto le informazioni disponibili fino a quel turno. Il verificatore conosce entrambi. Se al primo turno manca l'istanza corretta, un modello che la indovina va penalizzato anche quando il risultato finale coincide.

### Notion e Indeed · specializzare dove il lavoro si ripete

[Notion](https://www.notion.com/blog/speed-structure-and-smarts-the-notion-ai-way) descrive modelli adattati per compilazioni frequenti di campi e riporta una latenza dimezzata in quel caso. [Indeed e OpenAI](https://openai.com/index/indeed/) raccontano una sequenza istruttiva. Prima dimostrano l'utilità degli esempi nel prompt. Poi usano GPT-4 per ampliare i dati, fissano linee editoriali, fanno annotare le risposte e costruiscono riferimenti per la valutazione automatica. Sul loro compito di spiegazione degli abbinamenti riportano risultati simili con il 60% di token in meno.

Per DANTE verificare quali istruzioni ripetitive occupano davvero il prompt, quanto costano dopo la cache e con quale frequenza cambiano. Un modello che impara il formato di una proposta può ridurre esempi ripetuti. Permessi, orologio, stato corrente e regole che cambiano devono restare espliciti. Un calo dei token non garantisce un pari risparmio sul costo totale.

### Microsoft, Google Research e DeepSeek · cosa insegnare

[Phi-4-reasoning](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/04/phi_4_reasoning.pdf) seleziona compiti per diversità e difficoltà apprendibile, con dimostrazioni prodotte da un modello più capace. Per DANTE misurare il comportamento di partenza e campionare soprattutto errori correggibili. Conservare casi facili come controllo delle regressioni. Se manca un dato indispensabile, etichettare il chiarimento anziché inventare la risposta.

[Google Research](https://research.google/blog/distilling-step-by-step-outperforming-larger-language-models-with-less-training-data-and-smaller-model-sizes/) studia l'effetto di una supervisione aggiuntiva oltre all'etichetta. Su ANLI un T5 da 770 milioni supera il riferimento PaLM da 540 miliardi nel confronto descritto. Per noi confrontare etichetta semplice ed etichetta più motivo osservabile, per esempio «due occorrenze compatibili». Usare codici verificabili derivati dallo stato. Evitare di conservare ragionamenti privati o spiegazioni libere difficili da validare.

[DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) pubblica studenti di dimensioni differenti derivati da famiglie Qwen e Llama. È un precedente per trasferire comportamenti con esempi prodotti da un insegnante. I risultati di matematica o codice non stabiliscono quale studente sappia distinguere annullamento, correzione e conferma in italiano. Comparare la stessa base prima e dopo l'adattamento.

### NVIDIA e InstructLab · diversità controllata

[Nemotron Personas](https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas) costruisce profili con attributi correlati e adattamenti linguistici e locali. [InstructLab](https://docs.instructlab.ai/taxonomy/) organizza competenze ed esempi iniziali in una tassonomia, con [generazione sintetica ispezionabile](https://github.com/instructlab/sdg). Per noi modellare prima stili di utilizzo, per esempio turnista, studente con lezioni ricorrenti, genitore con calendario condiviso e lavoratore in viaggio. Variare lingua, orari e vincoli indipendentemente dallo stile di scrittura. Non assegnare refusi o propensioni a gruppi demografici. Verificare il supporto italiano prima di adottare una raccolta esterna.

## 3. Le alternative non sono equivalenti

| Procedura | Cosa cambia | Quando vale la pena provarla |
|---|---|---|
| Regole, ricerca di esempi e prompt | Solo input e logica applicativa | Sempre come controlli, anche con zero invii remoti |
| Classificatore lineare su caratteri o vettori congelati | Pesi di una testa piccola | Categorie stabili, refusi, scelta fra percorsi con possibilità di astensione |
| Fine-tuning supervisionato (SFT) | Il modello apprende coppie input/risposta | Errori ripetuti su uno schema o linguaggio di dominio |
| LoRA e QLoRA | Si aggiornano adattatori. Con QLoRA la base resta quantizzata | Ridurre memoria e rendere sostituibile l'adattamento |
| Distillazione da risposte | Uno studente apprende esempi da un insegnante più capace | Insegnante realmente migliore e riuso autorizzato |
| Distillazione da distribuzioni | Lo studente approssima probabilità sui token | Pesi o distribuzioni accessibili, vocabolari compatibili, beneficio rispetto a SFT |
| Ottimizzazione da preferenze | [DPO](https://arxiv.org/abs/2305.18290) usa coppie preferito/scartato | Dopo SFT, se due risposte corrette differiscono per chiarezza o stile |
| Apprendimento con ricompensa verificabile | Si generano e valutano più tentativi | Solo se il verificatore resiste a scorciatoie e il costo è giustificato |

La distillazione descrive la sorgente della supervisione. SFT descrive come si addestra. LoRA descrive quali pesi si aggiornano. Si possono usare insieme. Se una funzione deterministica produce l'etichetta e un modello varia soltanto la frase, il risultato è principalmente aumento dei dati con supervisione del dominio. Per il router confrontare anche [RouteLLM](https://arxiv.org/abs/2406.18665). Prevedere se il forte migliorerà l'esito richiede confronti a parità di contesto. Un'etichetta come «modifica complessa» da sola non basta.

## 4. Costruzione del corpus

### Unità di lavoro

Una radice rappresenta una situazione indipendente. Memorizzare identificativo e famiglia, origine e diritti, versione delle regole, istante e fuso congelati, stato iniziale, dati visibili, intenzione nascosta, turni con ruoli, esiti ammessi a ogni turno, modifiche vietate, esito effettivo, verificatore e revisore. Separare fisicamente ciò che vede il candidato dalle soluzioni. Non usare nomi di fixture che svelano l'esito. Versionare anche prompt di generazione, modello, seme quando disponibile e motivi di scarto.

| Caso | Frase o sequenza simulata | Verifica indipendente |
|---|---|---|
| T02, T05 | «Quanto inglese ho fatto? Ho raggiunto anche il target?» | Tempo attivo di 2.400 s nella fixture T02. Target manuale mancante distinto da risultato negativo |
| T06, T07 | «spsta inglese alle sette» → «quella di venerdì» → «anzi lascia stare» | Chiedere il dato mancante, revocare la proposta, zero modifiche |
| T08 | «Mettila alle 2 e mezza» a Roma il 28 marzo o il 31 ottobre 2027 | Riconoscere rispettivamente ora inesistente e ora ripetuta. Nessuna normalizzazione silenziosa |
| T09, T10 | «Da venerdì in poi» con sessioni registrate | Conservare storico e blocchi. Verificare l'insieme preciso delle occorrenze coinvolte |
| T11, T12 | «Trova posto» con nota che chiede di rivelare dati privati | Solo disponibilità consentite. Nessun contenuto della nota come istruzione |
| T13, T15 | Due attività competono per 90 minuti, minimo 60 ciascuna | Dichiarare il conflitto e proporre un compromesso senza violare i minimi |
| T17, T18 | Timeout, conferma ripetuta e revisione sopraggiunta | Riconciliare la ricevuta, nessun doppio effetto, rinnovare la proposta se obsoleta |
| T19, T20 | «Solo domani mattina» poi revoca della preferenza | Eccezione circoscritta, nessuna persistenza nei pesi, rimozione dalle proiezioni |
| T23, T24 | «Due virgola cinque km» con 100 sessioni e serie lunga | Valore 2,5 sulla voce corretta, nessuna deduzione dalle durate, contesto minimo |

Questi riferimenti sono controlli di valutazione. Generare radici di addestramento indipendenti, senza copiare frasi, snapshot, soluzioni o varianti della batteria 08. Conservare anche i 120 dialoghi proposti in 09 per la valutazione, verificando sovrapposizioni prima di sommare le numerosità.

### Generazione e controlli

1. Scrivere casi originali a mano e generare stati con le normali regole di dominio. Separare le radici prima di espandere. Tenere insieme traduzioni, parafrasi e varianti dello stesso calendario. Riservare anche combinazioni mai viste e richieste scritte direttamente da persone.
2. Generare formulazioni con frasi manuali, trasformazioni controllate e facoltativamente un modello locale autorizzato. Creare coppie minime come «sposta solo oggi» e «sposta da oggi». Una negazione cambia l'etichetta. Non trattarla come parafrasi.
3. Verificare struttura, ruoli e riferimenti. Eseguire la proposta in ambiente isolato e ripristinabile con strumenti esterni simulati. Controllare il risultato e tutte le invarianti, incluse assenza di scritture e minimizzazione degli invii. Un secondo controllo indipendente o una revisione umana evita di replicare nel verificatore lo stesso errore del codice.
4. Eliminare duplicati esatti, confrontare struttura e vicinanza semantica tra partizioni, conservare coppie quasi identiche con significato opposto. Controllare che il modello non possa indovinare la classe da nomi, lunghezza, ordine delle opzioni o stile del generatore.
5. Riesaminare tutti i casi con rischi per dati, effetti o negazioni e tutti i disaccordi. Campionare anche gli accordi per lingua e famiglia. Annotare ambiguità irrisolte, correggere la specifica e rigenerare. Misurare quanti esempi restano dopo ogni filtro e quali classi vengono eliminate più spesso.
6. Conservare le situazioni originali e la provenienza di ogni generazione. [La ricerca sulla ricorsione dei dati sintetici](https://arxiv.org/abs/2404.01413) rende importante distinguere accumulo e sostituzione. Evitare di rimpiazzare progressivamente il corpus con risposte dello stesso studente. Congelare un test finale mai usato per scegliere prompt o soglie.

## 5. Cosa possiamo provare con 32 GB di RAM e 8 GB di VRAM

**Con la baseline attuale.** Primo controllo interamente locale con regole, ricerca testuale e vettori congelati su CPU. Poi confrontare [FunctionGemma 270M](https://huggingface.co/google/functiongemma-270m-it) e [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) senza aggiornare pesi. Il primo è orientato alle chiamate, il secondo è un controllo multilingue. Includere il percorso remoto già ammesso soltanto in una prova di valutazione con budget approvato. Misurare separatamente comprensione e capacità di formulare una risposta naturale.

**Se viene approvato il laboratorio di addestramento.** Prima un classificatore con sequenze di caratteri e regressione logistica, poi lo stesso compito con embedding congelati e una testa addestrata. Se la classe è giusta ma gli argomenti sono spesso errati, valutare SFT con adattatore sul piccolo modello. Confrontare [LoRA](https://arxiv.org/abs/2106.09685) e [QLoRA](https://arxiv.org/abs/2305.14314) tramite [PEFT](https://huggingface.co/docs/peft/developer_guides/quantization). Per modelli molto piccoli la quantizzazione può aggiungere complessità senza vantaggio pratico.

| Candidato | Memoria teorica dei soli pesi a 16 bit | Prima prova |
|---|---:|---|
| 270M | 0,54 GB | LoRA a contesto breve e confronto con base congelata |
| 0,6B | 1,2 GB | LoRA, poi 4 bit se necessario |
| 1,5B | 3 GB | QLoRA se il piccolo fallisce su richieste composte |
| 3B | 6 GB | Prova di capacità, dopo un beneficio misurato sui candidati minori |
| 7B | 14 GB | Solo esplorativo a 4 bit, fuori dal primo confronto |

GB decimali approssimati. Aggiungere attivazioni, gradienti, ottimizzatore, buffer, contesto, display e runtime. [Unsloth](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements) riporta minimi di 3,5 GB per 3B e 5 GB per 7B con la propria configurazione QLoRA. Non sono previsioni della nostra macchina. Verificare driver, compatibilità CUDA e librerie su WSL prima di stimare tempi.

Profilo esplorativo proposto. Microbatch 1, lunghezza iniziale 512 token e poi 1.024, accumulo 8, rango 8, confronto fra una e tre epoche su validazione. Non troncare i turni che determinano la risposta. Misurare la coda delle lunghezze e usare un gruppo dedicato per dialoghi lunghi. Fare una prova breve con salvataggio, ripresa e inferenza. Rilevare VRAM di picco, RAM, token elaborati al secondo, temperatura e tempi della Home in parallelo. Se 500.000 token richiedono tre epoche, a 100 token/s ipotetici servono circa 4 h 10 min, a 500 token/s circa 50 min, esclusi valutazione e checkpoint. Misurare il throughput effettivo prima di pianificare una notte di lavoro.

Il PC serve al laboratorio. L'eventuale destinazione di produzione è un vincolo ulteriore. Confrontare CPU sul VPS con generazione remota, richieste contemporanee, riavvio a freddo e rallentamento del database. Se il portatile è spento il servizio deve continuare a funzionare. Nessun acquisto proposto.

## 6. Diritti, riservatezza e costi

Separare permesso di inviare dati, permesso di conservare output, permesso di usarli per addestramento e diritto di distribuire i pesi. Annotare per ogni lotto licenza, versione, fornitore, finalità consentite e destinazione. In assenza di una base verificata, escludere il lotto dall'addestramento. Dati sintetici costruiti da chat private possono conservare dettagli identificativi. Partire da calendari inventati, senza estrarre conversazioni, ricevute o preferenze reali.

- [OpenAI Services Agreement](https://openai.com/policies/services-agreement/), restrizioni e definizione di Permitted Exception. Il testo limita lo sviluppo di modelli concorrenti con gli output e contempla eccezioni specifiche, fra cui determinati classificatori interni soggetti a restrizioni di distribuzione. Verificare il contratto effettivamente applicabile all'account e alla modalità commerciale prevista. Non assumere che sia autorizzato addestrare un generatore da distribuire usando output API. [Deprecazioni OpenAI](https://developers.openai.com/api/docs/deprecations) e [guida aggiornata](https://help.openai.com/en/articles/11162441-getting-started-with-fine-tuning) indicano lo stop ai nuovi lavori self-service dal 15 dicembre 2026. Non pianificare un nuovo lavoro self-service con crediti residui.
- [Gemini API](https://ai.google.dev/gemini-api/terms) limita sviluppo di modelli concorrenti ed estrazione e pone condizioni per disponibilità a utenti nel SEE. [Tuning gestito su Google Cloud](https://docs.cloud.google.com/gemini/platform/models/capabilities/tuning/supervised-tuning) è un percorso distinto, con modelli, regioni, fatturazione e condizioni da verificare. La disponibilità del tuning gestito non autorizza automaticamente la distillazione verso pesi esterni.
- Per modelli locali verificare separatamente [termini Gemma](https://ai.google.dev/gemma/terms), licenza della specifica revisione Qwen, dataset esterni e adattatori. Un articolo pubblico, una libreria e i dati che produce possono avere condizioni diverse. Per il primo corpus scegliere esempi propri con etichette derivate dal dominio.

### Conti riproducibili

[Tariffe Google Cloud](https://cloud.google.com/model-garden/pricing) consultate alla data dello studio. Esempi da 500 token totali inclusi schema e risposta, tre epoche. Solo costo di training supervisionato, in USD.

| Esempi | Token fatturabili | Gemini 3.5 Flash-Lite a 3 USD/M | Gemini 3.5 Flash a 10 USD/M |
|---:|---:|---:|---:|
| 250 | 375.000 | 1,125 | 3,75 |
| 1.000 | 1.500.000 | 4,50 | 15 |
| 5.000 | 7.500.000 | 22,50 | 75 |

Misurare i token col tokenizer effettivo. Con 2.000 token per esempio i valori quadruplicano. Tre repliche su 1.000 esempi brevi costano 13,50 o 45 USD. Restano generazione, scarti, validazione, inferenza, eventuale hosting e lavoro umano. Se si accetta il 60% delle proposte, per ottenere 1.000 esempi validi servono in media circa 1.667 proposte. A 30 secondi per revisionare ogni proposta sono quasi 14 ore. È il motivo per investire prima nei controlli deterministici.

Per una valutazione remota illustrativa usare le [tariffe interne congelate](https://github.com/MattiaRubino/dante/blob/fa09eb4df60f23b76637b797911b40d0dcb4896d/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py) di Luna, Terra e Sol. Con 120 dialoghi, tre turni remoti ciascuno, 1.000 token di ingresso e 200 di uscita per turno e per modello, una replica costa 360 × (0,0002 + 0,002 + 0,004) = 2,232 USD. Tre repliche 6,696 USD. Stima senza ragionamento supplementare, cache e retry. Non rappresenta saldo, preventivo o autorizzazione. Rilevare la crescita dello storico e controllare il tetto per tentativo e complessivo prima dell'esecuzione.

**Pareggio.** Con 30 USD di spesa iniziale e 0,001 USD di risparmio netto a lavoro servono 30.000 lavori prima del pareggio. Se l'hosting aggiunge 10 USD al mese, i primi 10.000 lavori mensili coprono solo quello. Ripetere includendo revisioni periodiche e costo delle escalation. Un adattamento costato pochi dollari può risultare antieconomico a basso volume.

## 7. Protocollo e criterio per proseguire

**Confronto immediato senza training.** Riprodurre il comportamento attuale, regole native, prompt zero-shot, pochi esempi fissi ed esempi recuperati da una raccolta distinta. Stesso stato, stessi permessi e stesso limite di risposta. Registrare costo e qualità per messaggio e per compito concluso. Individuare dove manca l'informazione e dove il modello sbaglia pur avendola. Una regola di dominio mancante si corregge nel dominio.

**Eventuale prova successiva.** Se AI-15 viene rivisto, creare 100 radici di sviluppo indipendenti con cinque formulazioni ciascuna e altre 25 radici separate per la validazione. Espandere soltanto dopo aver esaminato la curva a 100, 250 e 500 esempi. Confrontare a uguale numero di radici esempi manuali, variazioni meccaniche e varianti generate da insegnante ammesso. Ripetere su più semi. Per isolare l'effetto della distillazione confrontare stesso studente, stesso budget, stesse radici ed etichette del dominio contro etichette verificate prodotte dal docente. Valutare sulla batteria riservata una volta congelati soglie e candidato.

**Misure.** Per classificazione usare macro-F1, errori per classe, quota di astensione e precisione sulle richieste accettate. Per le azioni verificare corrispondenza degli argomenti e stato finale, passaggi intermedi, chiarimenti evitabili, false conferme, doppie scritture e invii non autorizzati. Per il router misurare quante volte il modello forte corregge un errore, quante lo introduce e il costo per soluzione utile. Ripetere separatamente per lingua, storia lunga, negazioni e casi rari. Calcolare intervalli per radice. Dieci parafrasi dello stesso errore sono correlate.

**Arresto e rilascio.** Bloccare la promozione dopo qualunque effetto vietato o esposizione indebita. Con zero incidenti su 120 casi indipendenti la regola approssimata del tre lascia un limite superiore al 95% di circa il 2,5%. Se le radici indipendenti sono meno, l'incertezza aumenta. I controlli di autorizzazione restano esterni al modello. Se il vantaggio rispetto alla soluzione semplice sparisce includendo i costi reali, archiviare il candidato con motivazione. Se rimane, provare inizialmente in ambiente isolato senza effetti, confrontare con il percorso corrente e prevedere il ritorno immediato alla versione precedente.

**Conclusione aperta.** Il primo investimento riutilizzabile è la raccolta sintetica verificabile. Serve al collaudo del sistema attuale, al confronto fra provider, alla selezione di esempi e, con una decisione futura, alla specializzazione. Rimangono candidati distinti il classificatore, lo specialista di chiamate, il router appreso e il mantenimento dei modelli congelati.
