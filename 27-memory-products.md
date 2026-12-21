# 27 · Cosa significa «mi ricordo» in cinque assistenti

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


## 1. Il problema che si vede dal prodotto

«Come avevamo deciso di organizzare il corso?» può richiedere di ritrovare una frase esatta, ricostruire una decisione poi corretta, applicare una preferenza valida o consultare la data corrente sul calendario. Sono domande diverse. La cronologia documenta cosa ci si è detti. La memoria aiuta a scegliere cosa conta adesso. Il calendario documenta cosa è fissato. La risposta finale può richiedere più di una fonte.

Questo confronto riguarda il comportamento descritto dai produttori nelle guide consultate il 21 dicembre 2026. La disponibilità dipende da versione, distribuzione, account e impostazioni. Una funzione esposta via API non dimostra l'architettura interna del servizio consumer. Per estrazione e selezione vedere [21](21-personal-facts.md) e [22](22-memory-selection.md).

| Prodotto e superficie | Unità che l'utente può riconoscere | Da dove arriva il contesto | Limite da ricordare |
|---|---|---|---|
| ChatGPT | Sintesi, ricordi, chat precedenti e fonti quando disponibili | Conversazioni, informazioni salvate e altre fonti ammesse | Un riepilogo o l'elenco delle fonti possono essere incompleti |
| Claude | Ricerca delle chat e sintesi generale o di progetto | Conversazioni comprese nell'ambito | Una sintesi periodica può essere meno recente del singolo messaggio |
| Gemini Apps | Personalizzazione tramite chat passate | Attività conservata per gli account ammessi | Lo stesso canale può produrre una fonte e non usare quella forma di personalizzazione |
| Microsoft 365 Copilot | Memorie gestibili in WorkIQ e uso della cronologia | Informazioni conservate e conversazioni, con controlli distinti | Disattivare il salvataggio non elimina le voci precedenti |
| Notion Agent | Database Memories, pagina About e istruzioni | Chat e strumenti di memoria via MCP autorizzati | La ricerca nelle pagine e la costruzione dei ricordi seguono percorsi differenti |

## 2. OpenAI · contesto sintetizzato e fonti consultabili

[Dreaming](https://openai.com/index/chatgpt-memory-dreaming/) descrive il passaggio da informazioni annotate durante il dialogo a un processo capace di sintetizzare più conversazioni in background. L'esempio del viaggio mostra una distinzione temporale importante. Il luogo più recentemente citato non coincide necessariamente con il luogo in cui si trova oggi la persona. Rileggere la fonte può aiutare a distinguere una meta programmata, una permanenza e un rientro.

La [guida alla memoria](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) distingue ciò che compare nel riepilogo da tutto ciò che può influenzare la personalizzazione. Le fonti possono comprendere vecchie chat, istruzioni, ricordi, file o email collegate. La loro esposizione può essere parziale. Un collegamento condiviso alla conversazione non include le Memory Sources. Questo riguarda la presentazione delle fonti. Una frase personale già incorporata nella risposta resta un problema da esaminare separatamente.

Tre comandi all'apparenza simili hanno conseguenze diverse. Ridurre i riferimenti futuri tramite il controllo dedicato lascia la fonte originale. Spegnere la memoria lascia le vecchie chat. Riattivarla può consentire di ricavare di nuovo informazioni dalle chat conservate. La possibilità di correggere la sintesi non costituisce perciò una descrizione completa del ciclo di cancellazione.

Nei [progetti condivisi](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) la memoria viene limitata al progetto e il contesto personale esterno dei partecipanti resta escluso. Una conversazione che passa da lavoro individuale a lavoro condiviso cambia quindi anche la domanda «quali informazioni possono essere richiamate?». Non è sufficiente aggiungere un filtro sui destinatari della risposta dopo aver già preparato tutto il contesto.

## 3. Anthropic · cronologia, sintesi, file e finestra attiva

La [guida di Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) separa ricerca delle conversazioni e sintesi periodica. Descrive un aggiornamento ogni 24 ore per la sintesi generale, con aree e sintesi dedicate ai progetti. Per una decisione appena cambiata la ricerca puntuale e la sintesi possono dunque fornire viste diverse. La [modalità incognito](https://support.claude.com/en/articles/12260368-use-incognito-chats) esclude l'uso della memoria esistente e la formazione di ricordi futuri. La stessa guida distingue tale comportamento dalla conservazione tecnica, indicando un periodo ordinario di 30 giorni e possibili condizioni organizzative differenti.

Sul piano degli strumenti per sviluppatori esistono invece tre operazioni distinte.

| Meccanismo | Dove agisce | Conseguenza |
|---|---|---|
| [Memory tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool) | Il modello richiede operazioni su file che l'applicazione implementa lato client | Il gestore sceglie archivio e ambito. La continuità dipende da quale directory viene presentata alla sessione successiva |
| [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) | Rimuove selettivamente contenuti dal contesto, per esempio risultati di strumenti ormai voluminosi | Liberare spazio nel prompt non dimostra la rimozione dal sistema di origine |
| [Compattazione e note](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | Conserva una rappresentazione più breve per continuare un lavoro lungo | Una sintesi può omettere un divieto, il motivo di un rifiuto o il collegamento al documento |

Un assistente che riceve file persistenti deve tenere separati testo di lavoro e autorizzazioni. Una nota che afferma «l'utente mi ha autorizzato» non sostituisce la decisione verificabile del servizio. Questi strumenti documentano possibilità per sviluppatori. Non identificano il backend di Claude.

## 4. Google e Microsoft · la memoria dipende anche dal canale

Per la funzione descritta nella [guida Gemini Apps](https://support.google.com/gemini/answer/16598469), Google richiede un account personale idoneo e Keep Activity attivo. La pagina esclude account di lavoro, scolastici o supervisionati per questa particolare funzione. Segnala un'asimmetria interessante. La personalizzazione in questione non è disponibile nelle chat Live, ma in una conversazione testuale si può chiedere di richiamare una precedente conversazione Live. Il prodotto distingue quindi il luogo di acquisizione da quello di riuso. La guida segnala anche che l'eliminazione può propagarsi con ritardo e che uno stesso dato può apparire in più conversazioni.

In Microsoft 365, le guide su [WorkIQ](https://support.microsoft.com/en-us/microsoft-365-copilot/manage-copilot-memory-in-microsoft-365-copilot) e sulla [cronologia di Copilot Chat](https://support.microsoft.com/en-us/microsoft-365-copilot/how-microsoft-365-copilot-chat-history-works) mostrano controlli per memorie salvate e personalizzazione dalla cronologia. Si possono eliminare singole voci o l'insieme dei ricordi. Spegnere la memoria non cancella automaticamente quelli precedenti. Non si può attribuire questo contratto a tutte le edizioni di Copilot.

## 5. Confronto applicato a un solo cambiamento

Esempio sintetico. Una persona studia il martedì, poi scrive «Per questo mese soltanto, passa al giovedì». Un'altra conversazione contiene la citazione della vecchia preferenza.

- La ricerca testuale può trovare entrambe. Il risultato più recente può essere la citazione.
- La sintesi può rappresentare la situazione corrente in modo compatto, ma deve preservare il limite del mese e la regola di ritorno.
- Una preferenza strutturata può distinguere giorno ordinario ed eccezione. Non dice se il calendario sia stato modificato.
- Una fonte operativa può mostrare le lezioni davvero fissate. Non dimostra quale giorno l'utente preferisca.
- Un progetto condiviso può ricevere soltanto le date del corso, senza la ragione privata della variazione.

La differenza decisiva è tra sapere che la persona lo ha detto, conoscere la validità della regola ed essere autorizzati a usarla qui. L'[approfondimento Notion](28-notion-knowledge.md) segue le fonti condivise. Il [confronto dei calendari](29-calendar-memory.md) mostra cosa accade quando il dato diventa operativo.
