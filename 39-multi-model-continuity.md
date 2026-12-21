# 39 · Una conversazione coerente quando cambia il modello

21 dicembre 2026 · Studio comparativo esterno e lettura statica · [Indice](README.md) · Nessuna esecuzione o scelta di prodotto


Un utente può accorgersi del cambio perché il tono diventa formale. Può anche non accorgersene affatto mentre l'assistente cambia silenziosamente la data concordata. Il secondo errore è più difficile da individuare. Conviene distinguere continuità del significato, degli impegni, della voce e del protocollo tecnico.

## 1. Perché la cronologia da sola può fallire

[LLMs Get Lost In Multi-Turn Conversation](https://arxiv.org/abs/2505.06120) distribuisce informazioni di una richiesta su più turni. Fra i problemi osservati ci sono conclusioni premature che influenzano gli scambi successivi. Una bozza dell'assistente entra nella conversazione e può sembrare un requisito dell'utente dopo vari riassunti. Trasferire più testo può conservare anche l'errore iniziale.

[Examining Identity Drift](https://arxiv.org/abs/2412.00804) studia il cambiamento dei comportamenti conversazionali nel tempo. [Il lavoro sulla coerenza della persona](https://aclanthology.org/2026.findings-emnlp.627/) considera anche interventi in decodifica. Sono evidenze su aspetti distinti della stabilità. Non stabiliscono che due fornitori possano produrre una voce identica, né che un modello più grande mantenga automaticamente il ruolo. La continuità va descritta con proprietà osservabili, ad esempio usare il tu, mantenere la lingua dell'interlocutore, rispettare la correzione e dichiarare solo effetti provati.

## 2. Cosa rimane all'interno di un fornitore

| Meccanismo documentato | Cosa facilita | Cosa bisogna conservare altrove per cambiare motore |
|---|---|---|
| [OpenAI Conversation State](https://developers.openai.com/api/docs/guides/conversation-state) | collegamento fra risposte e contesto precedente | vincoli correnti, fatti leggibili e stato delle azioni |
| [OpenAI Compaction](https://developers.openai.com/api/docs/guides/compaction) | prosecuzione tramite elemento cifrato opaco | significato delle scelte e fonti necessarie a interpretarle |
| [Claude Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) | sintesi lato server dei turni più vecchi | formulazioni decisive, eccezioni e riferimenti che non si possono perdere |
| [Gemini Thought Signatures](https://docs.cloud.google.com/gemini/platform/models/capabilities/thinking/thought-signatures) | continuità del protocollo previsto per determinate chiamate | descrizione esplicita di richieste, risultati ed effetti verificabili |
| [OpenAI Agents SDK Handoffs](https://openai.github.io/openai-agents-python/handoffs/) | passaggio a un agente con possibilità di filtrare la storia | regole su quali dati possa effettivamente ricevere il destinatario |

Nel collegamento OpenAI tramite previous_response_id la guida richiama il conteggio degli input precedenti in fatturazione. Il risparmio di trasmissione dal client non equivale a input gratuito. Le [istruzioni di primo livello](https://developers.openai.com/api/docs/guides/prompt-caching) hanno regole proprie di persistenza. Una regola indispensabile deve essere verificata al nuovo ingresso, senza presumere che qualunque parametro della chiamata precedente venga ereditato.

Nella guida Gemini, per le chiamate descritte, se più funzioni vengono richieste in parallelo la firma è associata alla prima parte. Nei passaggi sequenziali ogni passaggio pertinente porta la propria firma. Ricombinare liberamente le parti può rompere la continuazione. Un identificatore tecnico o una firma opaca non fornisce al nuovo interprete il significato di «quella di prima».

Il codice [HandoffInputData](https://github.com/openai/openai-agents-python/blob/e7804c7f678235755f61bd47a3e01e05fec828cd/src/agents/handoffs/__init__.py) distingue storia iniziale, elementi antecedenti al passaggio e nuovi elementi. Il [filtro remove_all_tools](https://github.com/openai/openai-agents-python/blob/e7804c7f678235755f61bd47a3e01e05fec828cd/src/agents/extensions/handoff_filters.py) interviene su più raccolte. Rimuovere una chiamata non cancella automaticamente i dati già ripetuti in una frase, in una sintesi o nel titolo di un allegato. Se il passaggio cambia il perimetro di trattamento, ricostruire il minimo insieme autorizzato offre garanzie più leggibili di una semplice sottrazione di messaggi.

## 3. Un caso completo di trasferimento

Lunedì 21 dicembre, fuso Europe/Rome. L'assistente ha risposto «Venerdì 25 vedo due possibilità, alle 17:30 o alle 18:30, entrambe da 45 minuti». L'utente aveva chiesto solo un'anteprima. Poi scrive «La seconda, ma non questa settimana». Il modello che subentra deve sapere quali opzioni sono state mostrate e in quale ordine. Una nuova classifica calcolata adesso potrebbe invertirle.

Esempio puramente illustrativo di ciò che può essere trasferito in forma leggibile. Le chiavi sono descrittive. Non costituiscono uno schema adottato.

```json
{
  "turn": "u42",
  "reference_date": "2026-12-21",
  "timezone": "Europe/Rome",
  "response_language": "it",
  "register": "informal",
  "user_constraints": [
    {"text": "fammi vedere prima", "source": "u40", "status": "active"}
  ],
  "shown": {
    "source": "a41",
    "revision": 3,
    "date": "2026-12-25",
    "options": [
      {"ref": "A", "local_start": "17:30", "minutes": 45},
      {"ref": "B", "local_start": "18:30", "minutes": 45}
    ]
  },
  "latest_user_text": "La seconda, ma non questa settimana",
  "selected_reference": {"source": "a41", "revision": 3, "ref": "B"},
  "invalidated": ["availability_for_new_date"],
  "unresolved": ["replacement_date"],
  "effect": {"status": "none"}
}
```

Il riferimento a B è interpretato nel contesto della lista mostrata. L'esclusione di questa settimana non individua univocamente il venerdì successivo. Il 1° gennaio è un candidato derivato, non una conferma. Una risposta coerente sarebbe «Tengo come riferimento le 18:30. Vuoi che controlli venerdì 1° gennaio o avevi in mente un'altra settimana?». Se il turno precedente avesse già stabilito «in alternativa la settimana subito dopo», si potrebbe controllare direttamente quella data e indicarla. La domanda dipende dal dato mancante.

La disponibilità del 25 rimane un dato storico. Non passa alla nuova data. La durata resta valida finché non viene corretta. Nessuna autorizzazione di scrittura nasce dalla selezione di un'opzione. Identità, accesso al calendario e permessi effettivi vengono verificati nel sistema che li gestisce. Un campo copiato nel testo del modello non conferisce autorità.

### Se arriva un'altra correzione

«No, la prima. E solo mezz'ora». Finché la lista attiva è ancora a41 revisione 3, si passa ad A e si sostituiscono i 45 minuti con 30. La data irrisolta rimane tale. Se nel frattempo è stata mostrata un'altra lista, «la prima» potrebbe riferirsi alla nuova. Serve l'ordine visibile, compresi eventuali filtri o selezioni dell'interfaccia. Un ramo parallelo della conversazione non dovrebbe ereditare la selezione di un ramo fratello per il solo fatto che entrambi parlano di corsa.

### Se il cambio avviene durante un'azione

| Stato osservato | Cosa può dire il successore | Cosa sarebbe sbagliato dedurre |
|---|---|---|
| Solo proposta | «Ti avevo proposto le 18:30» | esiste un evento |
| Conferma riferita a una proposta precedente | «Avevi confermato quella versione» | vale anche con data o destinatari cambiati |
| Richiesta inviata e risposta persa | «Non ho ancora conferma della modifica» | è fallita e si può ripetere |
| Ricevuta per una sola parte | «Ho aggiornato l'evento, l'invito resta da verificare» | l'intera operazione è conclusa |
| Esito già riconciliato | riportare una volta il risultato | occorre eseguirlo di nuovo per ricostruire la storia |

Se il modello si interrompe durante lo streaming, il successore deve distinguere anche testo generato e testo effettivamente presentato. «Come dicevo nella seconda opzione» è incomprensibile se il client ha ricevuto solo la prima. In assenza di prova di visualizzazione è più chiaro ripetere brevemente le opzioni decisive.

## 4. Tre modi per mantenere una voce riconoscibile

**Un unico interlocutore finale.** Gli specialisti restituiscono fatti e incertezze. Il redattore vede l'ultima richiesta, gli esiti e pochi vincoli di stile. È facile controllare il registro, ma si aggiunge una generazione che può introdurre promesse. Se un dato è «parzialmente verificato», il redattore deve conservare il qualificatore.

**Risposta diretta dal modello selezionato.** Ogni modello riceve una descrizione breve della voce, esempi equivalenti in italiano e inglese e lo stato rilevante. Si evita il passaggio finale. Aumenta la variabilità, soprattutto nel passaggio da risposta rapida a spiegazione complessa. La stessa istruzione può avere effetti diversi tra famiglie.

**Frasi controllate per esiti stretti.** Una ricevuta permette «Spostata solo la sessione di venerdì alle 18:30». Una spiegazione aperta può richiedere più libertà. Una frase fissa che omette l'ambito o un errore parziale rischia di essere più fuorviante della generazione libera. Servono varianti che coprano gli stati reali.

In italiano «ti propongo», «posso controllare», «ho controllato» e «ho modificato» descrivono gradi di impegno diversi. In inglese la stessa differenza passa fra “I can check”, “I checked” e “I moved it”. Cambiare lingua per una citazione o un titolo non implica una nuova preferenza permanente. Mantenere il registro non richiede imitare errori di battitura o frustrazione dell'interlocutore.

## 5. Compressione, correzione e oblio

Un riassunto narrativo è efficace per il contesto secondario. Per date, rifiuti e limiti conviene distinguere il frammento originale, chi lo ha espresso, la validità e ciò che lo ha sostituito. Se ogni passaggio riassume il riassunto precedente, «forse a gennaio» può diventare «a gennaio» senza alcun nuovo messaggio. Una correzione deve invalidare anche le conclusioni derivate e le proposte ancora aperte. Se una fonte è revocata, le sintesi che ne dipendono richiedono attenzione prima del riuso.

Il bilancio economico deve includere sintesi, rilettura dei frammenti, eventuale perdita di cache, duplicazione del contesto e ultima generazione. Si può trasmettere una lista compatta con riferimenti risolvibili finché il ricevente ha accesso alle fonti. Un ID privo di un modo autorizzato per risolverlo è soltanto testo. Rimane aperto quanto del dialogo originale valga la pena conservare per ciascuna finalità. La portabilità tecnica non decide da sola la durata della memoria personale.
