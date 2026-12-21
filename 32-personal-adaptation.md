# 32 · Come un assistente si adatta alla persona

21 dicembre 2026 · Ricerca esterna e lettura statica · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


«Preferisco studiare la sera» è una dichiarazione. «Nelle ultime settimane ho studiato soprattutto la sera» descrive una distribuzione. «Se mi proponi una lezione la sera avrò più probabilità di completarla» è una previsione. «Mandami un avviso ogni sera» è una richiesta di servizio. Una sola frase nel profilo non riesce a rappresentare correttamente tutte e quattro le cose.

Il [capitolo 04B](04b-user-modeling-and-adaptive-learning.md) confronta metodi statistici, correzioni e apprendimento longitudinale. Il [14](14-personal-intelligence.md) distingue scelta libera ed eccezione. Qui seguiamo sistemi esterni per capire quale variabile cambia concretamente, da quale segnale dipende e quale conclusione sarebbe ingiustificata. Nessun addestramento o esecuzione.

## 1. Sei oggetti diversi che possono cambiare

| Sistema | Evidenza | Cosa cambia | Cosa non dimostra |
|---|---|---|---|
| Gmail | Aperture, risposte, corrispondenti e correzione del marcatore | Priorità assegnata a messaggi futuri | Una mail importante merita sempre un'interruzione |
| Calendar Apprentice | Riunioni precedenti e caratteristiche del contesto | Regole di consiglio per giorno, ora, luogo e durata | L'agenda osservata rappresenta sempre le preferenze libere |
| Duolingo Birdbrain | Risposte e difficoltà dell'esercizio | Stima della probabilità di riuscita e scelta del materiale | Un errore indica disinteresse |
| FSRS | Valutazione di una revisione, storia della scheda e tempo | Stato della singola scheda e prossima revisione | La persona vuole una notifica proprio a quell'ora |
| WeKnora | Documenti richiamati nelle risposte precedenti | Ordine di alcuni documenti pertinenti | La persona ha approvato il contenuto |
| Reclaim | Preferenze esplicite, disponibilità e configurazione | Suggerimenti o collocazione del tempo flessibile, secondo il percorso | Una memoria costituisce una delega generale |

Tre implementazioni possono apparire identiche all'utente. Un risultato più pertinente può derivare da una nota aggiunta al contesto, da una variazione del ranking o da un aggiornamento di un predittore specializzato. Per attribuirlo a una modifica dei pesi del modello linguistico servirebbe un'evidenza ulteriore.

## 2. Un precedente molto vicino al problema dei calendari

[Mitchell, Caruana, Freitag, McDermott e Zabowski, Experience With a Learning Personal Assistant, Carnegie Mellon, 1994](https://publications.ri.cmu.edu/storage/publications/pub_files/pub1/mitchell_tom_1994_2/mitchell_tom_1994_2.pdf#page=1) descrive CAP, un assistente di calendario studiato su circa cinque anni-persona di utilizzo. Il vantaggio della pubblicazione storica è il dettaglio del meccanismo, spesso assente nelle guide commerciali moderne.

- Ogni notte il processo aggiorna le prestazioni delle singole regole e considera un insieme recente di riunioni. Gli autori documentano una finestra di 180 esempi per il loro contesto universitario. Lo stesso numero rappresenterebbe periodi radicalmente diversi per persone con densità di appuntamenti diverse.
- Un procedimento simile a ID3 costruisce alberi decisionali. I percorsi vengono convertiti in regole e le condizioni possono essere semplificate. Giorno della settimana, ora, luogo e durata vengono trattati separatamente. Le nuove regole vengono unite alle precedenti, deduplicate e ordinate in base alla loro qualità osservata.
- Gli autori motivano l'interesse per regole leggibili e valutabili singolarmente. La pausa estiva illustra il problema di una storia che contiene regolarità ormai poco rappresentative. Una regola sull'orario può invecchiare mentre quella sulla durata rimane utile.

**Limite.** Una riunione fissata con un docente alle otto potrebbe dipendere esclusivamente dalla disponibilità del docente. Prevedere bene a che ora verrà fissata la prossima è possibile anche descrivendo male i desideri dell'utente. Per questo la previsione del comportamento, la preferenza dichiarata e il consiglio da offrire richiedono evidenze diverse.

## 3. Prodotti moderni, differenze fra impostazione, personalizzazione e osservazione

[Gmail](https://support.google.com/mail/answer/186543) combina segnali relativi ai rapporti e al comportamento sui messaggi. La persona può vedere il motivo della classificazione e correggere il marcatore. La correzione si riferisce a una proprietà circoscritta, l'importanza. Una risposta frequente può dipendere da un obbligo. Trasformarla in affinità personale o permesso di contatto altererebbe il significato del dato.

[Google Calendar Time Insights](https://support.google.com/calendar/answer/10738043) documenta un denominatore concreto per le riunioni conteggiate nella vista specifica. Sono richiesti partecipazione accettata, almeno un altro invitato, stato occupato e durata inferiore a otto ore. Le statistiche escludono quindi alcune voci perfettamente visibili nell'agenda. Il dato misura un sottoinsieme del pianificato. Non è un sensore di presenza effettiva. Ogni suggerimento ricavato da un conteggio dovrebbe conservare la definizione della popolazione osservata.

[Reclaim Habits](https://reclaim.ai/features/habits) permette di specificare finestre, giorni ideali, flessibilità e frequenza. [Motion](https://www.usemotion.com/help/time-management/auto-scheduling/concept-auto-scheduling/best-practices) raccomanda di fornire durate realistiche, scadenze e priorità. Ricalcolare il piano al variare delle disponibilità è già una forma di adattamento utile. Queste guide da sole non provano che il sistema abbia inferito una preferenza duratura o imparato una distribuzione personale delle durate. Per il rapporto fra memoria della chat e automatismi vedere [29](29-calendar-memory.md).

[Notion Agent](https://www.notion.com/help/view-your-notion-agent-memories) permette di riesaminare ricordi e sintesi. [ChatGPT Dreaming](https://openai.com/index/chatgpt-memory-dreaming/) descrive un consolidamento in background. [Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) distingue sintesi e ricerca tra conversazioni. Le tre funzioni possono ridurre il bisogno di ripetere dettagli. Nessuna, considerata isolatamente, dimostra che l'utente abbia convalidato ogni deduzione conservata.

## 4. Quando una variabile precisa è più utile di un profilo generale

[Duolingo Birdbrain](https://blog.duolingo.com/learning-how-to-help-you-learn-introducing-birdbrain/) mette in relazione ciò che lo studente ha mostrato di conoscere e la difficoltà del materiale. La previsione riguarda una specifica interazione fra persona ed esercizio. Lo stesso studente può avere probabilità diverse su due esercizi nello stesso momento. Il sistema può scegliere materiale di difficoltà adeguata senza trasformare la difficoltà di un compito in una caratteristica permanente della persona.

Nel progetto pubblico [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs/blob/cb8b14e5157d14e7f8e448be2e5cbb933197ff6c/fsrs/scheduler.py#L210-L305) la stima di recuperabilità di una scheda dipende dal tempo trascorso e dalla sua stabilità. La revisione usa la valutazione ricevuta, lo stato della scheda e la storia temporale. Il [ricalcolo da revisioni precedenti](https://github.com/open-spaced-repetition/py-fsrs/blob/cb8b14e5157d14e7f8e448be2e5cbb933197ff6c/fsrs/scheduler.py#L521-L559) rende ispezionabile la distinzione tra eventi conservati e stato derivato. Il ritorno convenzionale della funzione quando manca una revisione precedente non è una dimostrazione di ignoranza. Il valore ha il significato previsto dal codice per un oggetto ancora privo di storia.

Trasferimento concettuale. Se la persona impiega più tempo del previsto per una lezione, distinguere almeno complessità del materiale, durata attiva, pause, interruzione e stima iniziale. Una mediana di durata può aiutare a proporre spazio sufficiente. Non misura comprensione, motivazione o preferenza. Una previsione sulla probabilità di completare il compito è una domanda ulteriore.

## 5. Un caso cinese leggibile fino alla formula

In [Tencent WeKnora, memory_affinity.go](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/chat_pipeline/memory_affinity.go) il componente interviene sul riordino dei frammenti. Raccoglie identificatori distinti dei documenti già candidati, con limite di 200 per la consultazione delle affinità. Recupera i conteggi personali dal [servizio di memoria](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/service.go#L1106-L1150). Sotto una soglia il fattore rimane neutro. Oltre la soglia la crescita segue un rapporto logaritmico saturato. Il moltiplicatore massimo è 1,15 e il riferimento di saturazione è otto riusi. Il risultato viene riordinato in modo stabile quando vi sono modifiche.

La parte più interessante è il motivo documentato nei commenti. Il documento può apparire spesso perché il recupero lo propone sistematicamente. Lo stesso segnale dipende dunque dalla politica precedente. Il limite riduce il peso del segnale, senza eliminare la distorsione. Un documento fuori dalla lista di partenza non viene recuperato da questo solo riordino.

Esempio trasversale. Se il primo piano propone sempre le 18 e l'utente accetta per comodità, l'assistente sta raccogliendo anche informazioni sulla propria interfaccia. Aumentare indefinitamente il peso delle 18 rende sempre meno visibili le alternative. L'analogo utile della saturazione è contenere il contributo di osservazioni dipendenti, mantenere correggibile la regola e distinguere scelte volontarie da esiti imposti. Le costanti di WeKnora non sono parametri per un calendario.

## 6. Dove collocare l'adattamento

| Metodo | Dati e strumenti | Vantaggio | Quando fermarsi |
|---|---|---|---|
| Regola esplicita | Preferenza, ambito, eccezione e origine | Correggibile e leggibile | La persona non l'ha richiesta o l'ambito è ambiguo |
| Statistica personale | Intervalli confrontabili, copertura e dispersione | Economica e spiegabile | Pochi casi, dati parziali o condizioni cambiate |
| Riordino contestuale | Alternative ammissibili, segnali limitati, ordine di esposizione | Personalizza senza cambiare la base delle opzioni | Mancano alternative libere o domina l'effetto della prima posizione |
| Stato predittivo per oggetto | Cronologia affidabile e risultato osservabile | Adatta un compito preciso | Il risultato reale non è misurabile o l'obiettivo è sbagliato |
| Sintesi linguistica | Fonti autorizzate, attribuzione e correzioni | Coglie motivazioni e condizioni aperte | La sintesi non riesce a preservare un'eccezione decisiva |

La [ricerca Google sulla personalizzazione sul dispositivo](https://research.google/pubs/federated-evaluation-of-on-device-personalization/) considera anche adattamenti di un modello globale su una tastiera e la distribuzione dei benefici fra utenti. È una famiglia tecnica differente, utile come confronto per capire perché una media aggregata non descrive ogni persona. Non si apre qui un percorso di training. Il [capitolo successivo](33-preference-evidence.md) segue la vita della singola ipotesi e le possibilità di smentirla.
