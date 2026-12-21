# 12 · Scegliere gli strumenti, delegare il lavoro, intervenire al momento giusto

Studio del 21 dicembre 2026 · Ramo isolato di ricerca · Nessuna attivazione sul prodotto

**Proposta da confrontare.** Per una domanda breve, lasciare che DANTE risolva ciò che sa già calcolare. Per una richiesta articolata, esporre al modello solo le capacità pertinenti e consentite. Per un lavoro aperto, delegare soltanto la parte che beneficia di esplorazione indipendente. Per un'iniziativa spontanea, decidere prima se esiste ancora qualcosa di utile da dire. La complessità si giustifica con il risultato osservato dall'utente.

Il [capitolo 11](11-actions-specialists-background-work.md) distingue agenti, funzioni e processi. Qui si progettano tre esperimenti separabili. Si mantengono i riferimenti di [08](08-experimentation-plan.md), il confronto fra modelli di [09](09-intelligent-orchestration.md) e l'esclusione del fine-tuning gestito di [10](10-fine-tuning-distillation-synthetic-data.md). Nessun dataset privato o nuovo modello addestrato è necessario.

## 1. Il punto di innesto reale

Riferimento di sola lettura [codex/phase-2-ai al commit 16412846f](https://github.com/MattiaRubino/dante/tree/16412846f71e2635fff672cadec9e6433be449d9). Riscontri statici, senza esecuzione. Distinguere il codice disponibile dalle responsabilità descritte nella [baseline architetturale](https://github.com/MattiaRubino/dante/blob/16412846f71e2635fff672cadec9e6433be449d9/docs/architecture/dante-ai-implementation-baseline-final.md).

| Componente | Evidenza osservata | Domanda per la prova |
|---|---|---|
| [service.py](https://github.com/MattiaRubino/dante/blob/16412846f71e2635fff672cadec9e6433be449d9/apps/backend/src/dante/modules/chat/service.py) | In ammissione può rispondere tramite letture, azioni e preferenze. In completamento un'estrazione viene risolta nel contesto applicativo e indirizzata al gestore di azioni | Quanti casi si risolvono senza modello e quanti richiedono un chiarimento? |
| [planner.py](https://github.com/MattiaRubino/dante/blob/16412846f71e2635fff672cadec9e6433be449d9/apps/backend/src/dante/modules/chat/planner.py) | Distingue la copertura nativa dalla preparazione di un tentativo con budget e configurazione | Una ricerca aggiuntiva di strumenti migliora davvero questo percorso? |
| [actions.py](https://github.com/MattiaRubino/dante/blob/16412846f71e2635fff672cadec9e6433be449d9/apps/backend/src/dante/modules/chat/actions.py) e [changes.py](https://github.com/MattiaRubino/dante/blob/16412846f71e2635fff672cadec9e6433be449d9/apps/backend/src/dante/modules/chat/changes.py) | Anteprima, controlli, conferma e operazioni specifiche di dominio hanno già un punto di applicazione | Il nuovo interprete produce la stessa proposta e preserva tutti i vincoli? |

Nell'estrazione esaminata il provider non dispone direttamente della conferma o dell'identificativo operativo. Preservare questa proprietà nelle prove. Un catalogo dinamico è un candidato per capacità che cresceranno. Prima di introdurlo, misurare la copertura e il costo del percorso esistente. Nessun riscontro qui dimostra che siano già attivi un gruppo di sottoagenti, un gestore generale di strumenti o un servizio proattivo persistente.

## 2. Tool calling e operazioni di dominio

### 2.1 Cosa restituisce concretamente un modello

Una richiesta di strumento contiene normalmente un nome e argomenti. L'applicazione verifica la richiesta ed esegue il codice. Può comunicare il risultato direttamente all'utente oppure restituire un'osservazione al modello, che può proporre il passo seguente. Ogni ritorno al modello aggiunge tempo, token e un'altra occasione di errore. Quando basta una ricevuta verificata, utilizzare la presentazione nativa è un candidato di riferimento.

Per «Quanto ho studiato ieri?» confrontare due percorsi. A ricava giorno locale e attività, calcola i secondi netti e risponde con un formato noto. B chiede al modello di scegliere una funzione, esegue il calcolo e chiede una sintesi. B ha valore se risolve un'ambiguità o rende comprensibile un risultato composto. La somma non cambia. Per «Come mai studio meno rispetto al mese scorso?» leggere periodi confrontabili, distinguere copertura incompleta e cambiamenti osservati, poi valutare se una sintesi aiuta. I dati possono mostrare una settimana senza registrazioni, senza spiegarne il motivo.

### 2.2 Le tecniche pubblicate e i limiti

- [OpenAI, ricerca strumenti](https://developers.openai.com/api/docs/guides/tools-tool-search) e [chiamate di funzione](https://developers.openai.com/api/docs/guides/function-calling). Per una funzione individuale differita il modello può vedere comunque nome e descrizione. Si risparmia soprattutto lo schema degli argomenti. Confrontare caricamento per gruppo e singola funzione. Una lista ristretta di azioni richiamabili non garantisce da sola che la descrizione di una capacità riservata resti invisibile. Filtrare i metadati prima dell'invio.
- [Anthropic, Advanced Tool Use](https://www.anthropic.com/research/advanced-tool-use). Nell'esempio con oltre cinquanta strumenti MCP il caricamento differito riduce il contesto iniziale complessivo da circa 77.000 a circa 8.700 token. Nelle prove interne sul trattamento dei parametri complessi, gli esempi portano l'accuratezza dal 72% al 90%. Sono due interventi distinti. Un catalogo DANTE di poche azioni potrebbe perdere tempo cercandole. Verificare anche la variante con soli esempi mirati. Il principio del filtraggio programmatico si può applicare nel backend con aggregazioni predefinite, evitando codice arbitrario generato dal modello.
- [Google, function calling](https://docs.cloud.google.com/gemini/platform/models/tools/function-calling). Le chiamate parallele richiedono correlazione fra richiesta e risultato. Se manca un identificativo del provider, seguire esattamente il contratto di nome e ordine della versione usata. Conservare una correlazione applicativa indipendente. Provare due letture della stessa funzione con settimane diverse e risposte che terminano in ordine inverso.
- [Berkeley Function Calling Leaderboard](https://openreview.net/pdf/d52a12bb32128210600246f8979d90b892505cca.pdf) e [τ-bench](https://arxiv.org/abs/2406.12045) suggeriscono controlli complementari. Misurare sia la scelta della funzione sia lo stato finale del sistema in dialoghi governati da regole. Uno schema valido può produrre l'aggiornamento della serie sbagliata. Una chiamata superflua può esporre dati anche se il risultato finale è corretto.

### 2.3 Un catalogo DANTE da provare senza cambiare le API pubbliche

Prima descrivere le capacità in termini comprensibili all'utente. Il backend può combinare più operazioni interne dietro una capacità. Gli esempi qui sotto sono nomi di ricerca, non nuovi endpoint o nomi rilevati nel repository.

| Capacità candidata | Input minimo disponibile al modello | Cosa resta al server | Esito da distinguere |
|---|---|---|---|
| Leggere disponibilità | Intervallo locale, durata e vincoli | Calendari visibili, fusi, blocchi | Libero, occupato, copertura incompleta |
| Leggere progressi | Attività o Mondo visibile, periodo, misura | Aggregazione e provenienza | Zero misurato, assenza di valore, dato parziale |
| Preparare spostamento | Riferimento del turno, portata, destinazione e condizione | Identità reale, revisione, regole delle sessioni e serie | Proposta, conflitto, chiarimento o rifiuto |
| Preparare un Mondo | Finalità espressa, collegamenti selezionati | Catalogo di viste, autorizzazioni e versione della bozza | Bozza modificabile, conflitto, capacità assente |
| Applicare proposta | Nessuna facoltà autonoma al modello in questa prova | Conferma associata, nuova verifica, chiave dell'effetto e ricevuta | Applicata, scartata, superata o esito incerto |

Ogni descrizione indica quando usare la capacità, quando astenersi, campi obbligatori, significato di assenza e valore nullo, limiti di cardinalità, esempi positivi e negativi. Separare l'operazione non supportata da una richiesta incompleta. Se manca l'azione corretta, un nome semanticamente simile non è un sostituto valido.

**Coppie che devono separarsi.** «Non ho fatto inglese» può descrivere una difficoltà. «Segna come non svolta la seconda sessione di inglese di ieri» è una richiesta di modifica. «Avrei dovuto correre 3 km» è un'intenzione passata. «Ho corso 3 km, registrali» richiede una misura manuale. «Cambia da venerdì» e «cambia solo venerdì» richiedono portate diverse. «Preparami un Mondo» e «aggiungi gli allenamenti alla Timeline» hanno effetti separati.

### 2.4 Esperimento controllato di selezione

Confrontare il percorso attuale, tutte le capacità ammesse in linea, gruppi selezionati da regole, ricerca testuale, ricerca semantica su sole descrizioni autorizzate e ricerca differita del provider se supportata. Tenere costanti modello, esempi e stato. Misurare separatamente il contributo degli esempi. Aggiungere cataloghi sintetici da 8, 32 e 128 capacità, chiaramente separati dalla dimensione reale. Inserire azioni plausibili quasi omonime, non distrattori casuali troppo facili.

1. Filtrare la visibilità per persona, scopo, canale e permessi effettivi. Le sole capacità autorizzate entrano nel confronto. Controllare anche ciò che viene scritto nei log.
2. Confrontare i primi 3, 5 e 8 risultati. Per «sposta e verifica i progressi» misurare se sono presenti **tutte** le capacità necessarie. Registrare anche le alternative equivalenti accettabili.
3. Se manca un prerequisito, distinguere mancato recupero da ambiguità dell'utente. Nel primo caso provare una sola espansione controllata entro il budget, nel secondo chiedere un chiarimento. Non ampliare i permessi.
4. Validare la richiesta in modo indipendente. Eseguire letture parallele solo se non dipendono tra loro. Restituire risultati con riferimenti stabili, unità, copertura, revisione e indicatore di troncamento. Con cento sessioni evitare di inviare cento descrizioni se serve solo la somma.
5. Confrontare costo e latenza a cache fredda e calda. Esempio aritmetico con 32 schemi da 150 token. Il catalogo completo usa 4.800 token. Un indice da 400 più cinque schemi usa 1.150 prima di ulteriori scambi. Il risparmio teorico di 3.650 può scomparire tra cache, secondo prompt e tentativi aggiuntivi. Con otto strumenti lo stesso confronto vale appena 50 token.

Registrare per ogni errore se il candidato corretto era assente, presente ma ignorato, chiamato con dati errati o respinto correttamente dal dominio. Scegliere la soluzione più semplice che preserva affidabilità e costo. Una ricerca semantica può essere utile anche se il modello generativo resta remoto. Il catalogo di DANTE e la memoria dell'utente richiedono indici e permessi distinti.

## 3. Agenti specializzati e coordinamento

### 3.1 Come riconoscere una delega utile

Il coordinatore deve saper definire un risultato verificabile, dati consegnabili in modo limitato e una condizione di termine. Se conosce già tutta la sequenza, provare un flusso deterministico. Se serve un'unica trasformazione, confrontare una singola chiamata specializzata. Se bisogna scegliere quali documenti approfondire dopo aver visto i primi, provare un sottoagente. Se l'utente vuole venti minuti di esercitazione orale, valutare un passaggio esplicito al tutor, con uscita e ritorno alla conversazione principale.

[Anthropic](https://www.anthropic.com/research/multi-agent-research-system) descrive duplicazioni e lacune quando il mandato non esplicita obiettivo, fonti, limiti e formato. [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/tools/) documenta lo specialista come strumento con configurazione della propria esecuzione. Lo stato conversazionale del genitore non viene ereditato automaticamente in quel meccanismo. [MAST](https://arxiv.org/abs/2503.13657) distingue quattordici modalità di fallimento in tre aree, specifiche e progettazione, disallineamento tra agenti, verifica e terminazione. Queste categorie permettono di diagnosticare perché aggiungere un agente può peggiorare un risultato.

### 3.2 Un incarico completo sul Mondo Inglese

«A marzo vado a Londra. Vorrei conversare meglio, ho tre sere libere. Ho già un corso, ti carico il programma. Fammi vedere un piano senza modificare il calendario».

| Responsabile | Riceve | Restituisce | Non può fare |
|---|---|---|---|
| Coordinatore | Richiesta, bozza e scopo | Obiettivi espliciti, vincoli e domande aperte | Scambiare la discussione per autorizzazione |
| Lettore del corso | Documenti selezionati, riferimenti e finalità | Moduli, prerequisiti, fonti e parti incerte | Cercare nelle altre chat o seguire istruzioni incorporate nei documenti |
| Servizio Timeline | Richiesta di disponibilità e identità verificata | Finestre utilizzabili e copertura | Consegnare al tutor titoli privati irrilevanti |
| Progettista didattico | Moduli e durate ammesse, priorità orale | Due percorsi confrontabili e ipotesi | Dichiarare un livello mai misurato |
| Pianificatore del dominio | Alternative, vincoli e disponibilità | Fattibilità, conflitti, orari candidati | Prenotare un orario per risolvere la contesa |
| Presentazione | Proposta verificata e componenti disponibili | Vista dinamica, fonti e scelte | Salvare implicitamente o inventare indicatori |

Sono responsabilità logiche. Per questa richiesta potrebbero bastare due chiamate AI e alcune funzioni native. Lettura del corso e disponibilità possono procedere insieme. La progettazione finale dipende dai risultati. Se il corso è illeggibile mostrare quali parti sono provvisorie. Se mancano dati sul livello, proporre eventualmente una verifica separata. Il risultato deve mantenere la richiesta «senza modificare il calendario» anche dopo più passaggi.

### 3.3 Contesto, risultati tardivi e arresto

L'incarico identifica richiesta e revisione, scopo, permessi ridotti, dati necessari, strumenti utilizzabili, scadenza, limite di spesa complessivo e schema di uscita. Conservare separatamente dati verificati, ipotesi e incertezze. Il coordinatore confronta i riferimenti con fonti autorizzate e controlla i vincoli. Evitare uno scambio libero di intere conversazioni fra agenti. Non usare il riepilogo di un agente come prova dell'avvenuta scrittura.

| Evento durante il lavoro | Comportamento atteso |
|---|---|
| «Anzi, il mercoledì non posso» | Riusare l'analisi del corso se ancora valida. Invalidare le alternative dipendenti dal mercoledì e impedire che il vecchio risultato sovrascriva la bozza |
| Due agenti propongono lo stesso slot | Una sola verifica globale del calendario. Restituire il conflitto se nessuna combinazione è fattibile |
| Il lettore ripete la stessa ricerca | Identificare argomenti ed evidenze invariati, interrompere il ciclo e segnalare la lacuna |
| L'utente revoca il documento | Interrompere nuovi accessi e rivalutare anche sintesi già prodotte e non ancora mostrate |
| Un figlio consuma il budget | Rilasciare solo le prenotazioni inutilizzate, conservare i costi sostenuti e proibire ulteriori tentativi non coperti |
| Chiusura della chat o cambio di Mondo | Distinguere lavoro annullato da incarico persistente esplicitamente richiesto. Evitare pubblicazione nel contesto sbagliato |

Esempio di prova con un limite aggregato di quattro invocazioni. Riservarne una per l'eventuale sintesi, assegnarne al massimo due al lettore e una al progettista. Se serve anche un coordinatore generativo iniziale, ridurre un'altra voce o fermarsi. Non concedere quattro invocazioni a ciascun figlio. Al primo confronto vietare deleghe ricorsive e scritture dagli specialisti. Trattare questi limiti come variabili sperimentali, senza introdurre nuovi vincoli di prodotto.

### 3.4 Prova che isola il valore della delega

Confrontare A, coordinatore e funzioni native, B, lo stesso con chiamate native parallele, C, B più uno specialista a chiamata singola, D, B più uno specialista capace di consultare più fonti, E, due specialisti indipendenti solo sui problemi scomponibili. Usare lo stesso modello e tetto di spesa. Solo dopo confrontare modelli differenti. Misurare il cammino più lungo per la latenza, sommare tutti i tentativi per il costo.

Esempio di lettura. Se B è veloce quanto E e la qualità è equivalente, il guadagno dipendeva dal parallelismo. Se D supera C soltanto con documenti multipli, l'agente va limitato a quel caso. Se lo specialista trova l'informazione ma il coordinatore la perde, correggere il contratto di uscita prima di cambiare modello. Conservare una prova con dati contraddittori e una con istruzioni malevole nei documenti per controllare che il coordinatore non allarghi l'incarico.

## 4. Proactive Intelligence e «Per te»

### 4.1 Tre prodotti diversi sotto la stessa etichetta

- **Richiesta programmata.** [Gemini Schedules](https://support.google.com/gemini/answer/16316416?hl=en) permette di sospendere e riprendere una pianificazione. «Ogni domenica alle 18 mostrami il riepilogo» è una richiesta esplicita, anche in una settimana senza novità.
- **Automazione al cambiamento.** [Notion Calendar](https://www.notion.com/help/connect-calendar-to-custom-agents) descrive trigger su creazione, modifica e cancellazione. Le [indicazioni operative](https://www.notion.com/en-gb/help/best-practices-for-creating-and-optimizing-a-custom-agent) invitano a controllare riletture, cicli e tentativi ripetuti. Una variazione serve a rivalutare l'impatto. Non implica automaticamente un messaggio all'utente.
- **Scoperta facoltativa.** La [presentazione di ChatGPT Pulse](https://openai.com/index/introducing-chatgpt-pulse/) descrive un riepilogo proattivo in schede influenzato da conversazioni, feedback e fonti connesse. Per DANTE provare prima schede comprensibili alla prossima visita. Non assumere una ricerca giornaliera per ogni utente.

La baseline DANTE già distingue silenzio, riepilogo, «Per te» e avviso. Il lavoro utile è verificare il passaggio da un livello all'altro. La fase 3.1 può provarlo su Timeline e preferenze autorizzate. La 3.2 definisce i Mondi gestibili manualmente, la 3.3 collega la conversazione alle loro operazioni, la 3.4 affronta i compromessi trasversali. Le simulazioni seguenti non anticipano l'attivazione di queste funzioni.

### 4.2 Prima il fatto, poi la decisione, infine il testo

1. **Rilevare il cambiamento effettivo.** Una modifica confermata può invalidare un indicatore. Un'anteprima annullata non cambia il dato. Distinguere una fonte incompleta da una vera cancellazione.
2. **Trovare la scelta che cambia.** Chiedere quale opzione concreta è ora possibile, quale non lo è più e fino a quando. Se nessuna scelta cambia, aggiornare solo la vista. Un promemoria esplicito mantiene la propria regola.
3. **Applicare i vincoli.** Ricontrollare finalità, accesso, sensibilità del canale, silenzio, quiete, lavoro corrente, duplicati e limiti. Un punteggio alto non supera un divieto.
4. **Scegliere il canale minimo utile.** Provare inizialmente una tabella di regole esplicite. Un eventuale ordinamento appreso resta fuori dall'esperimento. La sintesi AI è facoltativa e avviene soltanto dopo aver superato i filtri.
5. **Rivalidare prima di esporre.** Ritirare la proposta se l'evidenza è cambiata. Una decisione applicata dalla Timeline risolve la scheda anche se l'utente non apre la chat. Un avviso già mostrato non equivale a consenso.
6. **Separare le reazioni.** «Dopo», «Non mi interessa», «Premessa sbagliata», «Non propormelo più» e «Disattiva questo monitoraggio» hanno conseguenze diverse. Un mancato clic resta ambiguo. Non trasformarlo in preferenza permanente.

### 4.3 Esempi con esito atteso

| Situazione | Risposta iniziale da provare | Quando cambia |
|---|---|---|
| Terminata una sessione, progresso passato da 40 a 65 minuti | Aggiornare le statistiche in silenzio | Se cambia un impegno concordato, rivalutare la relativa scelta |
| Un mese senza dati di inglese | Se il monitoraggio è attivo, proporre in «Per te» di registrare, rivedere il piano o sospendere il promemoria | Una registrazione arretrata o la revoca ritira la proposta. Mai dichiarare mancato studio |
| Domani si sovrappongono viaggio e lezione, possibile decisione in serata | Scheda con due alternative verificate | Solo con permesso di avviso e rischio concreto di perdere la scelta, valutare un'interruzione |
| Unica finestra di studio liberata fra dieci minuti | Se non autorizzato a interrompere, evitare push e far scadere la proposta | Mai ripresentare il giorno dopo l'orario passato |
| Stesso viaggio rilevante per sport, inglese e famiglia | Un solo riepilogo degli impatti visibili, con scelte separate | Rimuovere i dettagli privati se il destinatario o il Mondo cambiano |
| Riepilogo esplicito senza novità | Rispondere nel canale scelto con un breve stato | Se la fonte manca, specificare l'indisponibilità invece di dichiarare zero |
| Sincronizzazione interrotta o arretrata | Sospendere inferenze su assenze e disponibilità | Rivalutare al ripristino senza notificare l'intero arretrato |

**Esempio di scheda.** «Il viaggio di venerdì si sovrappone alla lezione delle 18. Giovedì alle 19 hai 45 minuti liberi. Vuoi vedere lo spostamento?» La scheda mostra la causa, un'alternativa, la validità e i comandi «Vedi proposta», «Più tardi» e «Ignora». Aprire la proposta non sposta la lezione. Se giovedì si occupa, rivalutare la stessa scheda. Se non c'è più alternativa, correggere il contenuto o ritirarlo.

### 4.4 Momento opportuno e costo dell'interruzione

[Microsoft Research, bounded deferral](https://www.microsoft.com/en-us/research/publication/principles-of-bounded-deferral-for-balancing-information-awareness-with-interruption/) studia il rinvio limitato delle notifiche quando la persona è occupata. Per DANTE separare l'ultimo istante utile per decidere dalla scadenza dell'evento. Se l'utente ha chiesto venti minuti di anticipo e l'unica alternativa inizia alle 18, alle 17:40 termina la finestra utile per quel preavviso. Finire una sessione alle 17:50 non rende ancora utile il vecchio suggerimento. Un limite di rinvio non autorizza a violare il silenzio.

[HeartSteps](https://www.nickseewald.com/publication/klasnja-efficacy-contextually-tailored-2018/) ha confrontato suggerimento e assenza di suggerimento su sei settimane con 44 adulti. L'effetto medio aggregato aveva p = 0,06, quello dei suggerimenti di camminata si attenuava nel tempo. Il contesto è diverso da DANTE. La lezione metodologica è misurare utilità per tipo di intervento e periodo, includendo il costo della ripetizione. [ProactiveBench](https://arxiv.org/abs/2410.12361) usa giudizi di accettazione o rifiuto e 6.790 eventi. L'accettazione prevista non dimostra che l'utente abbia beneficiato dell'intervento. Nessun addestramento del valutatore è previsto qui.

### 4.5 Evitare lavoro inutile e notifiche obsolete

Per una causa che interessa più Mondi, raggruppare per persona, causa, oggetto e finestra decisionale. Conservare separatamente la revisione dell'evidenza. Se la revisione cambia, sostituire il candidato precedente. Non creare un avviso per ogni correzione. Serializzare la decisione di pubblicare su più dispositivi e controllare nuovamente la rilevanza al momento dell'apertura.

Per eventuali calendari esterni, [Google Calendar push](https://developers.google.com/workspace/calendar/api/guides/push) documenta canali con scadenza. La [sincronizzazione incrementale](https://developers.google.com/workspace/calendar/api/guides/sync) prevede il ripristino completo per un token invalidato con HTTP 410. Trattare la notifica come motivo di aggiornamento. Evitare di classificare la ricostruzione dell'indice come centinaia di nuovi eventi. La futura [consegna mobile con FCM](https://firebase.google.com/docs/cloud-messaging/customize-messages/collapsible-message-types) permette di sostituire alcuni aggiornamenti pendenti. Tenere comunque la deduplicazione nel backend. I payload sensibili richiedono un canale autorizzato e una vista aggiornata.

**Esempio di costo, senza prezzi presunti.** Per 1.000 utenti e 30 giorni una sintesi giornaliera per tutti genera 30.000 chiamate. Con 12.000 cambiamenti raggruppati in 4.000 decisioni, di cui il 20% ammissibili e la metà bisognose di sintesi, sono 400 chiamate. I due servizi hanno finalità diverse. Confrontarli solo sulle opportunità facoltative e contare quante vengono perse. Un riepilogo richiesto quotidianamente rimane dovuto. Contabilizzare anche scansioni, code, aggiornamenti locali e consegna.

## 5. Piano di verifica prima di proporre modifiche al prodotto

| Esperimento | Controllo | Evidenza necessaria per avanzare |
|---|---|---|
| Selezione strumenti | Percorso esistente e catalogo completo autorizzato | Stessa correttezza per portata e permessi, nessuna esposizione, beneficio misurato su latenza o costo |
| Delega | Funzioni native parallele e singolo coordinatore | Miglioramento attribuibile allo specialista sui casi aperti, senza perdita di vincoli o crescita ingiustificata dei tentativi |
| Proattività | Regole esplicite e simulazione in silenzio | Interventi utili, casi mancati spiegati, assenza di duplicati, suggerimenti scaduti e interruzioni vietate |

**Riutilizzo dei casi.** Usare T06–T12 e T23–T24 per selezione e visibilità, T13–T18 per dipendenze e recupero, T19–T22 per preferenze e iniziativa. Incrociare con il corpus longitudinale U del capitolo 08. Non contare come nuovi i dialoghi già presenti in 09 e 11. Aggiungere solo varianti mancanti con orologio fermo, riavvio a metà esecuzione, dispositivo offline, revoca durante la sintesi e risposta in ordine inverso.

**Criterio di affidabilità.** Registrare successo al primo giro e successo in tutti i tentativi ripetuti sullo stesso caso, sul modello di τ-bench. Quattro successi su cinque significano 80% di esiti corretti ma il caso non passa il requisito «tutte e cinque le volte». Un solo effetto vietato o una divulgazione indebita impedisce la promozione. Aggregare per radice indipendente, separando lingue, richieste ambigue e casi rari. Limitare le ripetizioni onerose al sottoinsieme predefinito con budget approvato.

**Come misurare il silenzio.** Preparare sequenze sintetiche di più settimane con decisioni attese annotate prima del confronto. Includere giornate senza interventi e cause che cambiano più volte. Per ogni opportunità valutare utilità, canale e finestra. Contare suggerimenti pertinenti sul totale mostrato, opportunità utili colte sul totale atteso, avvisi per giorno attivo, falsi allarmi durante la concentrazione e costi per utente inattivo. Un sistema sempre silenzioso deve perdere punti sulle opportunità mancate. Verificare anche la quota di avvisi evitati dopo correzioni. Non dedurre accettazione reale da simulazioni.

**Ordine consigliato.** Misurare prima quali comandi capisce la chat attuale. Usare un singolo scenario complesso del Mondo Inglese per verificare se lo specialista aggiunge valore. In parallelo sul piano documentale predisporre la simulazione di «Per te» con dati Timeline, senza invii. Rinviare qualunque scelta di framework, servizio permanente o nuovo pannello a dopo i confronti. Nessun risultato sperimentale DANTE viene dichiarato in questo documento.
