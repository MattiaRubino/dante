# 11 · Dalla chat alle operazioni. Strumenti, specialisti e lavoro in background

21 dicembre 2026 · Studio isolato, nessun intervento sul prodotto

**Domanda guida.** Quando Mattia scrive «Vado a Londra tra tre mesi, aiutami con l'inglese e organizzami la settimana», quali parti richiedono comprensione linguistica, quali possono essere risolte dal calendario e quali meritano un incarico separato? Quanto può fare DANTE prima di chiedere un'altra decisione?

Questo capitolo approfondisce [03 · agenti](03-agents-and-assistants.md), [07 · architetture e Mondi](07-ai-architecture-proposals.md), [08 · collaudo](08-experimentation-plan.md) e [09 · selezione dei modelli](09-intelligent-orchestration.md). Per [10 · specializzazione](10-fine-tuning-distillation-synthetic-data.md) resta escluso il fine-tuning gestito. Tutte le alternative qui si possono valutare con modelli congelati. I riscontri sul codice riguardano il [commit dcf67c92d di codex/phase-2-ai](https://github.com/MattiaRubino/dante/tree/dcf67c92d323df3d03d1f2cc114662677a90c9e7), senza affermare che siano in main o verificati in esecuzione.

## 1. Cosa significa «un agente che lavora sotto»

| Elemento | Chi sceglie il prossimo passo | Esempio | Deve chiamare un modello? |
|---|---|---|---|
| Funzione di dominio | Il chiamante specifica un'operazione | Somma tempo attivo al netto delle pause | No |
| Strumento offerto alla chat | Il modello o le regole richiedono la funzione entro un contratto | Leggi disponibilità di venerdì | Solo se serve per capire la richiesta |
| Flusso predefinito | Il software conosce passi e diramazioni | Verifica, anteprima, conferma, salvataggio | No |
| Specialista con una sola chiamata | DANTE assegna una trasformazione delimitata | Produci due programmi di conversazione orale | Sì, se generativo |
| Sottoagente | Lo specialista decide quali passi autorizzati compiere fino allo stop | Esamina documenti di un corso, cerca prerequisiti mancanti, restituisci un piano motivato | Solitamente sì, anche più volte |
| Trasferimento della conversazione | Un altro agente assume il dialogo | Tutor per una sessione di esercitazione richiesta dall'utente | Se il tutor è generativo |
| Processo in background | Una coda consegna un incarico a un esecutore | Ricalcola statistiche dopo una correzione | No, salvo lavoro specifico |
| Automazione proattiva | Un evento o una scadenza attiva una regola | Ogni domenica valuta se serve proporre una revisione | Solo dopo i filtri, se utile |

Sono tre dimensioni indipendenti. **Chi decide**, **quando si esegue**, **che cosa è consentito**. Un sottoagente può restituire un risultato in due secondi mentre la chat attende. Un processo notturno può durare minuti senza usare AI. Un agente può terminare la propria attività senza avere mai ricevuto il permesso di scrivere. Lo stesso modello può svolgere più ruoli con contesto e strumenti diversi. Definire un ruolo non richiede una GPU, un servizio o un modello dedicati.

La scelta del modello avviene dentro questo quadro. Una sola operazione può richiedere zero invocazioni, una sola estrazione strutturata o un ciclo. Valutare il costo complessivo fino alla ricevuta, inclusi ripetizioni, contesto scambiato tra componenti e attesa.

## 2. Cosa sappiamo dalle app grandi

Le guide prodotto descrivono ciò che vede l'utente. Le API pubbliche mostrano contratti disponibili agli sviluppatori. Gli SDK mostrano una possibile implementazione. Queste fonti non provano che il prodotto proprietario colleghi internamente gli stessi endpoint o usi lo stesso schema di agenti.

### Google Calendar · contesto della schermata e ambito della modifica

[Gemini in Calendar](https://support.google.com/calendar/answer/15985129?hl=en) permette di aprire un evento e riferirsi a quello. La guida documenta approvazione prima di creare o modificare eventi con ospiti, eliminare eventi o inviare messaggi. Non ne deriva che ogni modifica personale debba richiedere la stessa interazione. DANTE può valutare la selezione dell'Inspector come segnale forte per «sposta questa». Se la selezione cambia durante il dialogo, mostrare il soggetto della proposta anziché associare una conferma al nuovo elemento.

L'[API delle ricorrenze](https://developers.google.com/workspace/calendar/api/guides/recurringevents) distingue serie, istanze ed eccezioni. Modificare tutte le occorrenze una per una può produrre una moltitudine di eccezioni e notifiche. Le [versioni delle risorse](https://developers.google.com/workspace/calendar/api/guides/version-resources) consentono di condizionare la modifica alla versione letta tramite ETag e If-Match. Per DANTE l'equivalente è vincolare l'anteprima all'oggetto e alla revisione pertinenti. Una modifica concorrente richiede una nuova lettura e un confronto degli effetti. Non basta ripetere ciecamente il comando.

### Microsoft Graph e Copilot Studio · disponibilità, proposta, creazione

[GetSchedule](https://learn.microsoft.com/en-us/graph/api/calendar-getschedule?view=graph-rest-1.0) espone informazioni di disponibilità. [FindMeetingTimes](https://learn.microsoft.com/en-us/graph/api/user-findmeetingtimes?view=graph-rest-1.0) restituisce proposte in base a vincoli e partecipanti. [Event](https://learn.microsoft.com/en-us/graph/api/resources/event?view=graph-rest-1.0) documenta transactionId per evitare creazioni ridondanti quando il client ritenta dopo un problema di rete. Una proposta di orario e un invito spedito vanno rappresentati separatamente. La protezione di quel POST non si estende automaticamente a tutti i sistemi coinvolti.

[Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/guidance/multi-agent-patterns) distingue componenti interni che condividono contesto e agenti collegati con strumenti e conoscenze propri. Il passaggio della cronologia è una scelta da controllare. Esempio DANTE. Per valutare due possibili orari il tutor deve ricevere gli slot e il tempo disponibile. Non gli servono i nomi degli appuntamenti privati che rendono occupato il resto della giornata. Se un agente collegato possiede più diritti del chiamante, restringere l'incarico alle autorizzazioni efficaci dell'utente per quella finalità.

### Notion · l'automazione ha un proprietario e un'origine

[Custom Agents con Calendar](https://www.notion.com/help/connect-calendar-to-custom-agents) documenta permessi di lettura o scrittura, conferma configurabile, calendario predefinito ed eventi di creazione, aggiornamento o cancellazione con filtri. Un aspetto cruciale è la condivisione. La guida avverte che chi interagisce con un agente condiviso può vedere dettagli disponibili alla persona che ha collegato il calendario. Per DANTE evitare che la condivisione di un Mondo renda visibile tutto ciò che il suo creatore può consultare. Ricalcolare la visibilità anche quando il risultato sarà presentato in una scheda condivisa.

La [creazione di pagine da template](https://developers.notion.com/guides/data-apis/creating-pages-from-templates) mostra anche un caso molto concreto di lavoro asincrono. La pagina esiste prima che il modello di pagina abbia finito di popolarla. Per un Mondo distinguere esistenza del contenitore, configurazione delle viste, disponibilità degli indicatori e inserimento di eventuali attività. Se una statistica ritarda, mostrare la parte già pronta senza creare due volte il Mondo. Il template è un'analogia tecnica, non una definizione del prodotto DANTE.

### Salesforce Agentforce · rendere disponibili operazioni esistenti

[Create a Custom Action](https://help.salesforce.com/s/articleView?id=ai.agent_actions_custom.htm&language=en_US&type=5) descrive azioni che si appoggiano a metodi applicativi, flussi o servizi esterni e permettono di richiedere conferma. La lezione per DANTE è riutilizzare i casi d'uso già applicati dall'Inspector e da Modifica. Un'operazione interna può essere una normale chiamata applicativa nello stesso backend. HTTP serve quando si attraversa un confine reale. Un protocollo come MCP può esporre in futuro un sottoinsieme verso altri client, sempre con le stesse verifiche.

## 3. Cosa esiste già in DANTE

La [baseline AI](https://github.com/MattiaRubino/dante/blob/dcf67c92d323df3d03d1f2cc114662677a90c9e7/docs/architecture/dante-ai-implementation-baseline-final.md) separa lettura, conoscenza personale, autonomia, azioni, pianificazione e qualificazione. Il [contratto di prodotto sull'autonomia](https://github.com/MattiaRubino/dante/blob/dcf67c92d323df3d03d1f2cc114662677a90c9e7/docs/product/v1-adaptive-intelligence-and-future-social.md#6-configurable-autonomy) descrive quattro livelli configurabili. Sono indirizzi di prodotto, non prova dell'attivazione di tutti i livelli.

- [actions.py](https://github.com/MattiaRubino/dante/blob/dcf67c92d323df3d03d1f2cc114662677a90c9e7/apps/backend/src/dante/modules/chat/actions.py) contiene percorsi di proposta, conferma, rifiuto e ripristino. Nel percorso Ticket esaminato la conferma verifica titolare, attore, fuso, sessione di autenticazione, revisione e stato. Per lo spostamento viene ricostruita la proposta e il ripristino dipende dalla ricevuta. Sono presenti anche regole testuali. Non equivale a comprensione libera universale.
- [changes.py](https://github.com/MattiaRubino/dante/blob/dcf67c92d323df3d03d1f2cc114662677a90c9e7/apps/backend/src/dante/modules/chat/changes.py) distingue operazioni su dipendenze, registrazioni, serie e voci di calendario. L'anteprima e l'applicazione di gruppi passano dalle stesse famiglie di operazioni. Il commit usa il passo atteso e una chiave per turno e indice. L'esistenza di questi controlli richiede ancora prove con ritrasmissioni e turni differenti prima di concludere che qualsiasi doppio effetto sia escluso.

Punto di innesto da valutare. Confrontare comprensione nativa, estrazione strutturata con modello e chiarimento conversazionale sullo stesso insieme di comandi ammessi. Mantenere invariato chi valida e applica. Per capire dove serve l'AI classificare ogni insuccesso come comprensione, riferimento ambiguo, operazione assente, autorizzazione, conflitto, esecuzione o comunicazione.

## 4. Dal messaggio a una modifica verificabile

Esempio. «Sposta la lezione di inglese di venerdì alle 19. Solo questa volta. Se c'è palestra lascia stare».

| Fase | Responsabilità | Errore da escludere |
|---|---|---|
| Capire | Convertire il testo in intento, giorno locale, ora, ambito singolo e condizione | Perdere «se c'è palestra» o applicare all'intera serie |
| Risolvere | Il dominio cerca le occorrenze visibili e verifica la selezione | Inventare un ID o scegliere arbitrariamente tra due lezioni |
| Leggere | Verificare disponibilità e condizione nella finestra rilevante | Interpretare disponibilità sconosciuta come libera |
| Preparare | Controllare blocchi, sessioni, dipendenze, orario e fuso | Aggirare un vincolo che l'editor manuale farebbe rispettare |
| Autorizzare | Applicare il livello previsto per quell'operazione e rendere visibili gli effetti | Considerare una domanda ipotetica come permesso |
| Applicare | Rivalidare la proposta e le condizioni al momento della scrittura | Spostare la lezione dopo che è comparsa palestra |
| Rendicontare | Restituire la ricevuta dell'operazione ed eventuali effetti esterni pendenti | Dire «fatto» sulla base di una proposta generata |

Se «palestra» può significare un evento in quella fascia o qualsiasi allenamento della giornata, chiarire quando le due letture producono risultati differenti. Se l'utente risponde «anzi alle 20», la proposta precedente viene sostituita. Se scrive «sì» dopo due domande indipendenti, richiedere un riferimento preciso. Se il dominio trova palestra, l'esito corretto è non spostare e spiegare perché. Nessun modello deve essere premiato per aver chiamato più strumenti.

### Contratto minimo da mappare sugli oggetti esistenti

Il catalogo presenta al modello solo capacità autorizzate con scopo, argomenti, condizioni di astensione ed esempi negativi. L'applicazione associa identità, permessi, revisione, ambito, scadenza, idempotenza e riferimento alla proposta. Questi valori non si accettano come autorevoli dal testo. Il modello può indicare un riferimento fra quelli visibili nel turno. Il server lo risolve di nuovo e protegge anche gli oggetti indirettamente coinvolti.

Confrontare tre granularità. Una funzione generica di modifica è flessibile ma difficile da controllare. Un comando per ogni campo moltiplica passaggi e stati intermedi. Un comando orientato all'intento, come spostare un'occorrenza preservando durata e dipendenze, permette una validazione completa. Preferire quest'ultimo come primo candidato e confrontarlo con gli altri sulla stessa batteria. Evitare di generare un endpoint o un agente per ogni pulsante.

La conferma deve riferirsi all'effetto mostrato. Un cambiamento sostanziale di destinatari, portata, durata o conseguenze invalida il consenso precedente. Una modifica irrilevante alla grafica della Home non dovrebbe invalidarlo. La validità dipende dalle precondizioni reali, non dal tempo trascorso da solo.

## 5. Creare un Mondo mentre si conversa

Nel modello discusso in [07, sezione 7](07-ai-architecture-proposals.md) il Mondo offre un contesto condiviso. La stessa attività può essere rilevante in più Mondi senza copie. Il Mondo non acquisisce automaticamente la proprietà di attività e dati. Scopo desiderato, programma di lavoro e impegni effettivamente inseriti restano distinti. Quanto segue è una simulazione di design, senza fissare nuove entità o API definitive.

**Primo turno.** «Vorrei parlare meglio inglese. A marzo vado a Londra». L'interfaccia può visualizzare una bozza con il nome, l'obiettivo espresso e un punto da chiarire sul viaggio. Nessun livello linguistico dedotto, nessuna prenotazione creata. Se la data precisa non serve ancora, proseguire senza interrogatorio.

**Secondo turno.** «Posso fare tre sere a settimana, soprattutto conversazione». Il catalogo di DANTE può offrire una vista sull'orientamento, un programma provvisorio e i prossimi passi. Il dominio recupera le disponibilità consentite. Lo specialista facoltativo riceve tempo, preferenze e obiettivo, produce alternative e indica le ipotesi. La Timeline ne verifica la fattibilità. Le undici famiglie di informazioni già discusse funzionano come possibilità di presentazione. Non mostrare undici pannelli vuoti. Nessun grafico di progresso senza misurazioni.

**Terzo turno.** «Niente mercoledì e fammi vedere cosa cambia». Aggiornare le parti interessate della bozza, mantenendo identificativi, posizioni manuali e pannelli fissati. La UI sceglie componenti ammessi, disposizione e accessibilità. L'AI può proporre quali informazioni rendere rilevanti e i riferimenti da collegare. Codice eseguibile, interrogazioni arbitrarie e widget inventati restano fuori dal contratto. Una risposta lenta riferita alla bozza precedente non deve ripristinare il mercoledì.

**Quarto turno.** «Salva il Mondo ma per ora non mettermi niente in calendario». La ricevuta distingue il Mondo salvato, eventuale programma ancora in bozza e zero impegni inseriti. Un ulteriore «ora fissiamo le prime due» richiede una nuova lettura delle disponibilità. Se l'utente invece chiede «salva tutto solo se riesci a fissare entrambe», chiarire in anteprima se quell'atomicità è disponibile.

**Variante trasversale.** L'allenamento e l'inglese competono per le stesse sere. Due specialisti possono restituire candidati indipendenti. Un solo pianificatore confronta i candidati sugli stessi 90 minuti disponibili. Nessuno dei due specialisti prenota in anticipo. Se servono due blocchi da 60 minuti, esplicitare il vincolo incompatibile. Per un Mondo fotografico la stessa impostazione può indicare una galleria e una selezione di scatti. Servono permessi specifici per leggere immagini o metadati. Il semplice collegamento al Mondo non li concede.

## 6. Quando aggiungere specialisti

[Google Research](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) confronta 180 configurazioni, cinque architetture e quattro benchmark. Nel test finanziario scomponibile il coordinamento centrale migliora la prestazione dell'80,9% rispetto al singolo agente. Su PlanCraft, dove ogni passo dipende dal precedente, le varianti multiagente peggiorano dal 39 al 70%. Sono variazioni relative nel rispettivo esperimento. Non stimano la qualità della chat DANTE.

[Anthropic](https://www.anthropic.com/research/multi-agent-research-system) descrive un coordinatore che suddivide una ricerca ampia, incarica specialisti e integra i risultati. Nel loro contesto osservano circa quattro volte i token della chat per gli agenti e quindici volte per i sistemi multiagente. Il caso favorevole è l'esplorazione indipendente di fonti diverse. Se tutti hanno bisogno dello stesso dialogo e degli stessi dati, la duplicazione può annullare il vantaggio.

| Possibilità | Dove provarla in DANTE | Quando fermarsi |
|---|---|---|
| Funzioni native in parallelo | Leggere orari, carico e storico su snapshot coerente | Se la seconda operazione dipende dal risultato della prima |
| Un coordinatore con strumenti | Quasi tutta la conversazione Timeline | Quando un flusso deterministico copre il compito meglio |
| Specialista a chiamata singola | Proporre due programmi per un obiettivo | Se un prompt con pochi esempi equivale in qualità |
| Specialista con strumenti propri | Ricostruire un corso da più materiali autorizzati | Se esaurisce passi o non aggiunge nuove evidenze |
| Passaggio del dialogo | Tutor avviato esplicitamente dall'utente | Se la continuità con la chat principale peggiora |
| Più specialisti coordinati | Confrontare programmi indipendenti di più Mondi | Se risolvono lo stesso sottoproblema o competono per una scrittura |

[OpenAI Agents SDK](https://openai.github.io/openai-agents-python/agents/) permette di studiare il passaggio del controllo, mentre [l'approvazione umana](https://openai.github.io/openai-agents-python/human_in_the_loop/) mostra come un'esecuzione possa essere sospesa e ripresa. [Google ADK](https://cloud.google.com/blog/topics/developers-practitioners/graph-workflows-in-adk-everything-you-need-to-know) è un confronto per flussi espliciti. Valutare i pattern separatamente dall'adozione degli SDK. Il coordinatore già esistente resta il primo punto di confronto.

**Incarico di prova.** Il coordinatore chiede a uno specialista di proporre due percorsi orali con tre slot da 30 minuti. Passa solo obiettivo, vincoli e materiale visibile. Consente lettura del materiale, esclude scritture, inviti e ulteriori deleghe. Prima variante con una chiamata, seconda con massimo due consultazioni e una sintesi, entrambe con tempo e costo aggregati limitati. L'esito deve contenere proposte, fonti, vincoli non soddisfatti e informazioni mancanti. Il coordinatore scarta una risposta relativa a una versione superata. Se lo specialista fallisce, conservare l'eventuale lavoro valido e rendere esplicito il limite. Nessun passaggio a un fornitore vietato.

## 7. Background e proattività senza un modello sempre acceso

Esempio. Dopo «Salva modifiche» su una registrazione cambia il tempo attivo. Un evento applicativo confermato rende obsoleto l'indicatore. Un processo può ricalcolare i minuti, aggiornare la vista e terminare senza chiamare modelli. Dopo «Annulla» non deve partire nessun aggiornamento relativo alla cancellazione scartata. Per tre correzioni ravvicinate riunire il lavoro derivato, mantenendo tutte le ricevute degli effetti originali.

Esempio diverso. Ogni domenica alle 18 locali, se l'utente lo ha richiesto, verificare se ci sono progressi nuovi o conflitti nel programma. Una regola economica controlla revoca, fuso, silenzio, ultima notifica, disponibilità e novità significative. Solo se serve una sintesi si ammette una chiamata. Dopo un mese senza registrazioni, descrivere dati mancanti e offrire di rivedere il piano. Non registrare un fallimento, eliminare il Mondo o dedurre disinteresse.

### Confronto delle alternative operative

1. **Risposta immediata.** Preferibile per letture brevi, anteprime e conferme. Nessun lavoro lasciato implicitamente aperto dopo l'uscita dalla chat.
2. **Lavoro persistente con infrastruttura esistente.** Verificare prima le code e i meccanismi di DANTE. Per operazioni interne valutare la scrittura contestuale dell'effetto e dell'incarico da eseguire, con un processo che acquisisca il lavoro per un intervallo limitato. Evitare la finestra tra salvataggio riuscito e invio alla coda fallito. Rendere espliciti stato, scadenza, tentativi e cancellazione.
3. **Motore dedicato di workflow.** [Temporal](https://docs.temporal.io/durable-execution) e [idempotenza delle attività](https://docs.temporal.io/activity-definition) offrono un confronto se emergono processi lunghi, attese e molte integrazioni. Misurare il costo operativo prima di aggiungere infrastruttura. La ripresa di un flusso non annulla un invito già consegnato.

Conservare separati identificativo del lavoro, singolo tentativo di modello e chiave dell'effetto. Un retry tecnico mantiene l'identità dell'effetto, una modifica realmente nuova ne ha una diversa. Se il provider non conferma la ricezione, cercare prima il risultato tramite riferimento esterno. Se non è possibile verificarlo, esporre lo stato incerto. Una cancellazione ferma i passi residui. Compensare un effetto già visibile può richiedere un'ulteriore operazione e produrre nuove notifiche.

Per automazioni ricorrenti deduplicare per origine, versione e finestra logica. Evitare che la modifica dell'agente riattivi all'infinito lo stesso agente. Verificare permessi al momento della lettura, prima di ogni effetto e prima di presentare risultati. Stabilire cosa accade dopo un'interruzione prolungata. Una proposta di ieri può ormai essere inutile. Non riprodurre dieci notifiche scadute al riavvio.

## 8. Autonomia e verifica comparativa

| Livello previsto dal prodotto | Esempio | Limite da verificare |
|---|---|---|
| Suggerimenti | «Potresti studiare martedì» | Nessuna scrittura sul calendario |
| Anteprima e conferma | «Sposta solo la prossima lezione» | Conferma associata a quella revisione |
| Piccole modifiche autorizzate | Spostare studio personale entro la settimana | Niente ospiti, blocchi o eccezioni fuori delega |
| Delega delimitata | Ridistribuire un programma entro vincoli definiti | Scadenza, revoca, ricevute e nessuna espansione implicita |

Esempi proposti, senza abilitare livelli o scegliere valori predefiniti. Un permesso concesso per lo studio non si trasmette a salute o lavoro. La preferenza «meglio la sera» influenza l'ordinamento dei candidati. Non autorizza uno spostamento.

**Batteria da riusare prima di espandere.** T06–T10 per ambiguità, negazione, fuso, serie e registrazioni. T11–T12 per visibilità e istruzioni presenti nei dati. T13–T15 per fattibilità e conflitti fra Mondi. T17–T18 per effetti incerti e cambi concorrenti. T19–T22 per revoca, iniziativa e indisponibilità. T23–T24 per volume e correzioni. Aggiungere solo coperture mancanti.

| Prova aggiuntiva proposta | Risultato osservabile |
|---|---|
| Mondo salvato senza calendario | Una sola identità, zero eventi, viste coerenti anche dopo riapertura |
| Risposta tardiva dello specialista | Nessun ritorno al giorno escluso, posizioni manuali preservate |
| Due Mondi con lo stesso impegno | Un solo evento, due riferimenti, nessuna doppia contabilizzazione nel totale personale |
| Permesso revocato mentre un lavoro attende | Nessuna lettura successiva o pubblicazione non più autorizzata |
| Doppia consegna e riavvio dopo commit | Una sola modifica, ricevuta recuperabile, nessun invito duplicato |
| Domenica del cambio d'ora e processo fermo | Una valutazione nella finestra prevista o scarto motivato per scadenza |
| Trigger prodotto dalla stessa automazione | Nessun ciclo di chiamate o consumo ricorsivo |
| Tutor chiamato per sbaglio | Ritorno al coordinatore senza dispersione di cronologia o poteri |

**Esperimento decisivo.** Per ciascuna radice confrontare flusso nativo quando applicabile, coordinatore con strumenti, stesso coordinatore con uno specialista e, sui soli casi scomponibili, due specialisti. Tenere costanti modello, proiezione autorizzata, snapshot e budget complessivo. Ripetere con modelli diversi soltanto dopo aver isolato l'effetto dell'architettura. Includere il parallelo di sole funzioni native per separare il guadagno di concorrenza da quello di intelligenza.

Rilevare correttezza degli effetti e delle omissioni, tempo alla proposta e alla ricevuta, interventi richiesti all'utente, contesto duplicato, chiamate e costo per compito riuscito. In background misurare anche lavori senza utilità, tempo in attesa, notifiche scartate, interruzioni indebite e spesa per utente inattivo. Bloccare la promozione dopo qualsiasi effetto vietato o esposizione indebita. Preferire il percorso più semplice quando il vantaggio resta incerto.

**Posizione di partenza.** Una sola conversazione riconoscibile, operazioni governate dai moduli competenti, collaborazione fra specialisti solo dove misurabile e lavoro in background avviato da eventi o scadenze espliciti. Nessun agente permanente per utente o per Mondo, nessun nuovo framework assunto obbligatorio. Il caso da provare per primo è uno spostamento con condizione e ripensamento. Il caso che può giustificare la delega è la costruzione di alternative indipendenti prima della verifica comune del calendario.
