# 34 · Come gli assistenti prendono l'iniziativa

21 dicembre 2026 · Ricerca esterna e lettura statica · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


Un promemoria alle otto, un avviso se cambia la sede di una riunione e il suggerimento spontaneo di ridurre il carico della giornata possono apparire come tre notifiche identiche. Il primo richiede puntualità, il secondo una fonte confrontabile e il terzo una valutazione discrezionale di utilità. Cambiano anche le condizioni in cui è giusto rimanere in silenzio.

## 1. Confronto delle superfici documentate

| Prodotto | Cosa avvia il lavoro | Cosa arriva alla persona | Limite documentato o condizione |
|---|---|---|---|
| [ChatGPT Scheduled](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) | Una volta, ricorrenza, monitoraggio o eventi supportati | Risultato, notifiche via push o posta secondo impostazioni | Disponibilità e frequenza dipendono da piano, app e permessi |
| [ChatGPT Pulse, presentazione iniziale](https://openai.com/index/introducing-chatgpt-pulse/) | Ricerca asincrona con storico, memoria e feedback | Schede tematiche consultabili e approfondibili | Descrizione della versione presentata, senza assumere disponibilità attuale su ogni account |
| [Gemini Scheduled Actions](https://support.google.com/gemini/answer/16316416) | Orario e app collegate | Risposta preparata e relativa notifica | Cronologia richiesta, connessioni necessarie e possibile sospensione per inattività |
| [Claude Scheduled](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) | Lavoro ricorrente remoto oppure dipendente dal computer | Risultati e storico delle esecuzioni | Per il percorso con cartella locale servono computer attivo e app desktop aperta |
| [Microsoft 365 Copilot](https://support.microsoft.com/en-au/microsoft-365-copilot/schedule-your-most-used-copilot-prompts) | Attività periodiche gestibili dal Task Hub | Risposte successive, per esempio revisione degli impegni | I limiti e il motore di esecuzione possono cambiare con la versione |
| [Notion Custom Agents](https://www.notion.com/help/custom-agents) | Eventi di workspace, app e orari, con filtri | Lavoro sulle risorse abilitate e registro attività | Permessi dell'agente, consumo di crediti e costo dei passaggi ulteriori |
| [Reclaim Chat](https://help.reclaim.ai/en/articles/17124965-reclaim-chat-overview-ai-assistant-for-your-calendar) | Revisione notturna o richiesta manuale | Riepilogo, suggerimenti, anteprima e revisione | L'applicazione delle modifiche proposte dalla chat richiede approvazione |

Le guide descrivono condizioni pubbliche. Non dimostrano che ciascun servizio usi continuamente un modello attivo, un determinato broker di messaggi o una specifica frequenza interna di interrogazione.

## 2. Tre comportamenti che spesso vengono confusi

### Eseguire ciò che è stato chiesto

Per «ogni venerdì mostrami le sessioni registrate» l'assenza di novità può essere essa stessa una risposta utile. Per «avvisami solo se la lezione viene spostata» la stessa assenza è motivo per tacere. In entrambi i casi una fonte irraggiungibile impedisce di concludere che nulla sia cambiato.

ChatGPT separa il lavoro programmato dalle modalità di notifica. Claude esplicita che un incarico con dipendenza locale può avere requisiti di disponibilità diversi da uno remoto. Microsoft [documenta una transizione dei task pianificati](https://learn.microsoft.com/en-us/copilot/manage/scheduled-prompts) nella quale la cronologia delle risposte può rimanere disponibile mentre la vecchia pianificazione richiede una nuova configurazione. Memoria dello storico, esistenza dell'incarico e capacità attuale di eseguirlo sono tre proprietà indipendenti.

### Sorvegliare un cambiamento

[Notion](https://www.notion.com/help/custom-agents) permette di combinare trigger e applicare filtri su proprietà, stati o contenuto. Aggiungere una pagina, aggiornarne una proprietà e rimuoverla sono eventi diversi. Una variazione di titolo potrebbe richiedere soltanto l'aggiornamento della scheda già mostrata. Una variazione di ora che crea una sovrapposizione può richiedere una nuova decisione.

L'evento è un motivo per rivalutare il problema. Se lo stesso agente aggiorna una proprietà osservata, esiste il rischio di riattivare il proprio lavoro. Una soluzione concettuale consiste nel distinguere causa, oggetto e revisione, verificare se lo stato desiderato sia già raggiunto e riunire cambiamenti vicini. Non basta ignorare tutte le modifiche automatiche. Alcune hanno effetti reali su altri impegni. Queste sono deduzioni progettuali, non una descrizione del backend di Notion.

### Scoprire qualcosa di potenzialmente utile

Nella presentazione di Pulse, OpenAI descrive elaborazione notturna e schede orientate da memoria e feedback. Un tema può essere utile senza meritare un'interruzione. Il modello di una superficie da consultare consente di tenere separati ricerca, selezione e notifica. Una scheda già prodotta può essere ritirata prima della visita se la situazione cambia.

La [guida Gemini](https://support.google.com/gemini/answer/16316416) segnala che il contenuto può essere preparato nell'ora precedente alla consegna. Per un report settimanale questo può essere sufficiente. Per una stanza cambiata poco prima di una riunione occorre distinguere l'ora di produzione del testo dalla data dell'ultima lettura. Il servizio non documenta in questa pagina una garanzia universale di aggiornamento all'ultimo secondo.

## 3. Reclaim come caso di collegamento fra dati e azione

Il controllo notturno descritto da [Reclaim](https://help.reclaim.ai/en/articles/17124965-reclaim-chat-overview-ai-assistant-for-your-calendar) può individuare conflitti, inviti senza risposta, link mancanti e partecipanti indisponibili. Il digest mattutino può aprire la chat con le correzioni già proposte. La persona può rimuoverne alcune, chiedere alternative e rivedere le modifiche prima di applicarle.

Gli elementi condividono una presentazione ma hanno prove differenti. Per un link mancante basta verificare le informazioni disponibili sulla riunione. Per un invitato indisponibile serve una fonte corrente e ammessa. Per decidere se sia preferibile spostare l'incontro o rifiutarlo occorre giudizio ulteriore. Un ricordo può influire sulla raccomandazione, ma non basta a inviare il rifiuto. Il [capitolo 29](29-calendar-memory.md) documenta anche il comportamento dell'anteprima.

## 4. OpenClaw · come viene rappresentato un incarico proattivo

Il [documento di migrazione](https://github.com/openclaw/openclaw/blob/66f72fa004e243247bb4e1782c6a972fa5fcf35f/docs/gateway/heartbeat.md) descrive il passaggio da monitor heartbeat a normali lavori di automazione. È una differenza di versione importante rispetto alle descrizioni online che danno per scontata la scansione periodica di un file HEARTBEAT.md.

La [funzione che costruisce il lavoro predefinito](https://github.com/openclaw/openclaw/blob/66f72fa004e243247bb4e1782c6a972fa5fcf35f/src/cron/default-proactive-job.ts#L22-L54) associa proprietario, sessione, intervallo, stato, modalità di risveglio, destinazione e contenuto. La funzione ha un intervallo predefinito di trenta minuti, imposta `idleOnly` e può saltare il turno quando gli appunti risultano esplicitamente vuoti. Questo è il valore di una funzione, non una stima delle chiamate effettive per installazione. L'istruzione al modello scoraggia il recupero arbitrario di vecchi incarichi e prevede una risposta silenziosa.

La [guida al contenuto dei lavori](https://github.com/openclaw/openclaw/blob/66f72fa004e243247bb4e1782c6a972fa5fcf35f/docs/automation/cron-jobs/payloads.md#L131-L154) separa diversi aspetti.

- Gli appunti del singolo incarico hanno una revisione. Una modifica concorrente richiede rilettura e riconciliazione. Entrano nel prompt, quindi non sono un archivio di segreti.
- L'esito registrato può indicare nessuna novità, avanzamento, completamento, blocco o necessità di attenzione. La registrazione di un risultato è separata dall'invio di un messaggio.
- Un lavoro senza novità può restare silenzioso dopo aver speso risorse. Se il controllo preliminare riconosce appunti esplicitamente vuoti nel caso configurato, può evitare la chiamata. Sono due risparmi differenti.
- Un fallimento dello strumento seguito da silenzio resta un fallimento. Il destinatario può non ricevere nulla in entrambi i casi, ma il sistema deve poter spiegare perché.

Nel codice dei [timer](https://github.com/openclaw/openclaw/blob/66f72fa004e243247bb4e1782c6a972fa5fcf35f/src/cron/service/timer-constants.ts) compaiono parametri distinti per ritardi e recupero dopo il riavvio. La [gestione degli avvisi di errore](https://github.com/openclaw/openclaw/blob/66f72fa004e243247bb4e1782c6a972fa5fcf35f/src/cron/service/failure-alerts.ts#L337-L360) unisce impostazioni del lavoro e globali, con soglia e intervallo di raffreddamento. Questi parametri riguardano il servizio tecnico. Non sono una regola universale per il numero di suggerimenti opportuni a una persona.

## 5. Home Assistant · cosa fare se arriva un altro evento

Il [motore di esecuzione](https://github.com/home-assistant/core/blob/1bba814eac0549328f301cf3af89b7c438022d1d/homeassistant/helpers/script.py#L2268-L2348) offre un confronto utile indipendente dagli LLM. I modi di esecuzione distinguono un lavoro alla volta, riavvio, coda e parallelismo.

| Modalità | Applicazione concettuale | Rischio |
|---|---|---|
| Single | Scartare un secondo avvio identico durante il primo | Perdere l'unico aggiornamento importante arrivato nel frattempo |
| Restart | Ricalcolare una sintesi sull'ultima revisione | Interrompere un'operazione che aveva già prodotto un effetto esterno |
| Queued | Conservare eventi separati il cui ordine è significativo | Elaborare troppo tardi interventi ormai inutili |
| Parallel | Leggere fonti indipendenti per uno stesso riepilogo | Ricevere due risultati a revisioni diverse o inviare due avvisi |

Nel riavvio il codice inserisce la nuova esecuzione prima di arrestare le altre, preservando la continuità dello stato. Il punto trasferibile è che la cancellazione di un lavoro non equivale al ritiro di una notifica già consegnata. Per ogni famiglia occorre sapere se conta l'ultimo stato, l'intera sequenza o un singolo esito.

Il [capitolo 35](35-attention-and-control.md) affronta la decisione successiva. Anche quando il lavoro è corretto e aggiornato, può essere meglio non interrompere.
