# Contratto di integrazione della chat Home

[F01, F02, F15](../42-high-level-design/architettura-integrata.md) · [Home del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/frontend/home/chat.md) · [C05-04](05-contratti.md#c05-04) · [C08-09](08-continuita.md#c08-09) · [Consegna](../../../workstreams/44-implementation-plan/blocchi.md#b02)

Questa specifica conserva le due viste, il compositore, la libreria e i percorsi definiti in Home. Descrive lo scambio con la nuova AI. I nomi di endpoint aggiuntivi sono proposte tecniche per il ramo destinatario. Prima di registrare una rotta controllare collisioni, generazione del client e regole del progetto. Nessun nuovo pulsante, testo di prodotto o cambiamento del layout viene approvato da questa pagina.

<a id="rami"></a>

## 1. Identità e transizioni della conversazione

Il [contratto attuale](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/contracts.py#L51-L108) distingue ID della conversazione usato dal client, request, head, parent, source, quote, excerpt, lingua e zona. Risolvere il riferimento lato server sul titolare. `head` è la testa corrente che ci si aspetta sul server, `tip` la foglia del percorso visitato, `parent` il predecessore della nuova domanda. L’identità del turno è distinta da quella del comando nativo. Il numero di riga dello schermo non è un identificatore.

| Gesto o evento | Identità e letture | Conseguenze |
|---|---|---|
| Invio nuovo | Prima dell’invio creare una request. Legare la bozza a account, chat, ramo e versione. Congelare l’intera busta incluso il fuso. | Una sola ammissione in concorrenza. Se esiste già una risposta pendente applicare il comportamento busy del servizio. |
| Ripetizione tecnica | Stessa request e identici campi confrontati in [admit](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py#L137-L167). Consultare la ricevuta prima di riesaminare una testa cambiata. | Nessun nuovo lavoro, addebito o effetto. Stessa chiave con un solo dato incompatibile produce conflitto. |
| Cambio di variante | Caricare il percorso richiesto con il relativo tip. Verificare che ogni genitore sia compatibile con il figlio. | Nessuna generazione, modifica, deduzione di preferenza o riapplicazione. Conservare posizione e bozza separatamente. |
| Modifica di una domanda | Nuova request, source uguale al turno d’origine, parent pari al genitore di source. Verificare appartenenza e testa attesa. | Nuovo ramo. Non riscrivere discendenti storici. Escludere sostegni invalidati dal ramo corrente. Una conferma esistente non si trasferisce. |
| Rigenerazione | Nuova request e source, stessa domanda d’origine. Trattare ogni invio con source come privo di nuova autorità operativa nel profilo iniziale. | Nuova generazione ammessa al costo corrente, leggendo le ricevute consentite. Nessuna nuova azione o ammissione di incarico. Se fallisce resta consultabile la precedente risposta. |
| Citazione | Verificare origine, testo e appartenenza al percorso attuale, come da H08. Se l’estratto non è univoco e cambia il significato chiedere una nuova selezione. | Il testo citato rimane dato. Non può essere conferma, delega o istruzione di sistema. |
| Chat archiviata | Conservare la semantica della libreria. Rifiutare i nuovi invii finché richiesto dal proprietario. | L’archiviazione non autorizza estrazione storica né annulla automaticamente incarichi autonomi. |
| Eliminazione | Verificare revisione e turno corrente con il proprietario. Chiudere accessi alle varianti, cache, selezione, citazioni e bozze pertinenti. | Invalidare riuso e derivati secondo [ritiro](dati-personali.md#ritiro). L’inventario indipendente conserva soltanto ciò che è consultabile senza recuperare la chat. |

Per il profilo esistente modifica e rigenerazione possono avere busta indistinguibile. Non dedurre poteri diversi confrontando stringhe. Per agire l’utente conferma o comanda sul percorso attivo con il contratto nativo. Il servizio mantiene i [vincoli di ramo e citazione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/actions.py#L276-L310).

### Doppia concorrenza

A e B vedono la testa T7. A invia e ottiene T8. Il nuovo invio di B con testa T7 e chiave diversa deve rileggere il ramo, senza cambiare automaticamente predecessore alla sua domanda. Se B chiede invece la ricevuta dell’invio di A con la stessa busta valida, la ripetizione può restituire il fatto storico. Il server ricontrolla sempre l’accesso. Una revisione di chat più recente non rende valida una proposta su una diversa versione dell’agenda.

<a id="api"></a>

## 2. Contratto HTTP applicativo

Conservare [i quattro POST del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/api.py#L28-L74) sotto `/api/v1/chat`. La sessione, l’identità e la protezione CSRF vengono dalla piattaforma. Le letture autenticate esistenti non vengono trasformate in GET. La nuova lettura seguente è separata dai comandi H05. Il browser non può presentare un oggetto ResolvedIntent fidato.

| Operation ID | Contratto iniziale | Uso |
|---|---|---|
| chatLibrary | ChatQuery → ChatLibrary | Elenco autorizzato, storico e ricerca isolati per account. |
| chatWindow | ChatWindow → ChatPage | Percorso paginato. Validare la finestra prima della cache. Conservare `answer = null` salvo completed. |
| chatSend | ChatSend → ChatReceipt | Restituire id, turn, state e timeline_changed attuali. Nessun nuovo campo obbligatorio per i vecchi client. |
| chatChange | ChatChange → ChatReceipt | Stop sul turno corrente, lettura, archivio, ripristino, pin, rinomina e cancellazione secondo la versione esistente. |
| chatTurnOutcome · nuovo | `POST /api/v1/chat/outcome` con ChatOutcomeQuery → ChatOutcomeV1 | Rilettura per request anche fuori dalla pagina corrente. Nessuna nuova interpretazione o mutazione di dominio. |
| chatViewPresented · nuovo e condizionale | `POST /api/v1/chat/presented` con PresentationV1 → riscontro 204 | Solo sulle superfici abilitate per alternative numerate. Mai sostituire l’atto dell’utente. |

**Introduzione senza rotture.** Il client riceve la capacità della superficie dalla configurazione controllata dal server. Se manca, conserva la chat attuale. Le nuove funzioni che richiedono un esito strutturato restano escluse su quella superficie. La via server ricontrolla il profilo. Il fallimento del nuovo endpoint non giustifica il riinvio a chatSend. Gli incarichi autonomi si controllano tramite [servizio H05](incarichi-ricevute.md#comandi) anche senza chat.

### Tipi pubblici da materializzare

Usare modelli Pydantic chiusi e unioni discriminate per risposta, schema OpenAPI generato e validazione del client. Campi obbligatori, null esplicito solo dove indicato. UUID opachi, istanti RFC 3339 con offset, tempo civile con zona IANA quando pertinente, interi positivi per versioni. Non coinvolgere il validatore ridotto degli output LLM per i DTO del servizio.

```text
ChatOutcomeQuery = {id: UUID, request: UUID, include_current?: boolean}
ChatOutcomeV1 = {version: 1, id: UUID, request: UUID, turn: UUID,
  turn_state: TurnState, parts: OutcomePart[], sync: SyncHint[]}
TurnState = running | completed | stopped | refused | failed | unknown
SyncHint = timeline | plan | watches | memory
OutcomePart = ReadPart | WatchPart | MovePart | MemoryPart | LimitPart
BasePart = {clause: UUID, kind: discriminator, as_of: Instant}
ReadPart = BasePart + {kind: availability, result: WINDOW | NO_WINDOW | UNKNOWN | DENIED,
  window: Interval | null}
Interval = {start: Instant, end: Instant, zone: IANA}
WatchPart = BasePart + {kind: watch, admission: NOT_REQUESTED | CONDITION_FALSE |
  UNRESOLVED | REFUSED | ACCEPTED | OUTCOME_UNKNOWN, current: WatchView | null}
WatchView = {ref: UUID, revision: positive, state: ACTIVE | STOPPED | EXPIRED |
  FAILED | REVOKED | PUBLISHED, deadline: Instant, card_ref: UUID | null}
MovePart = BasePart + {kind: move, result: preview | awaiting_confirmation |
  committed | rejected | uncertain, evidence_ref: UUID | null,
  current?: Interval | null}
MemoryPart = BasePart + {kind: memory, result: candidate | adopted |
  corrected | suspended | withdrawn, controlled_ref: UUID | null}
LimitPart = BasePart + {kind: limit, reason: incomplete | unsupported |
  unavailable | needs_input | not_permitted | superseded}
PresentationV1 = {id: UUID, turn: UUID, view: UUID, revision: positive,
  surface_ref: UUID, page_ref: UUID, ordered_options: UUID[], event_ref: UUID}
```

1. Autorizzare prima della consultazione per id e request. Risolvere nella storia attiva del titolare. Per vecchi turni privi di riscontri tipizzati le parti possono essere vuote. Vietato ricostruire gli effetti analizzando la risposta salvata.
2. Una sola combinazione `(clause,kind)` per risposta nel profilo iniziale. Se una clausola contiene più effetti dello stesso tipo scomporla in clausole stabili prima della persistenza. Ordine di richiesta, poi tipo stabilito dal profilo. Nessun nome di tabella, ID esterno, token o dato di costo privato viene esposto per comodità.
3. WINDOW richiede entrambi gli estremi in ordine crescente. Ogni altro esito ha window nullo. ACCEPTED indica ammissione storica attestata. Il current può essere nullo se non è più visibile. Solo PUBLISHED consente card_ref e solo se consultabile. Accesso storico ritirato comporta omissione o limite senza rivelare la fonte.
4. Committed richiede una prova nativa risolta sul server. L’evidence_ref è un riferimento pubblico opaco opzionale, non il testo dell’operazione nativa. SyncHint sollecita una rilettura autorizzata. Non modifica dati. L’assenza di suggerimenti di sincronizzazione non prova l’assenza di effetti.

   **Orario corrente.** Se la risposta alla lettura della pagina dichiara `X-Dante-Move-Current: 1`, il lettore può richiedere `include_current: true`. Senza la richiesta esplicita omettere il campo per i lettori precedenti. Solo una modifica attestata può restituire un intervallo. La ricevuta indica il successo storico e il suo istante. `current` è la lettura separata della collocazione autorizzata, anche dopo un successore. Nessun ripristino dell’orario originario. L’assenza del valore non prova un annullamento. [Prova di regressione](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi).
5. Con turno non concluso restituire solo fatti indipendenti già esponibili. Il testo arriva esclusivamente da chatWindow. Se il ramo non è più visibile, eliminare la proiezione anche se la risposta arriva dopo il cambio.
6. Verificare PresentationV1 sul manifesto emesso per quella superficie, destinatario, ramo e pagina. Accettare solo opzioni uniche e ordine autorizzato. Deduplicare sull’evento nella vista. Conflitto se una stessa chiave descrive altro contenuto. Scadenza, revoca o assenza di prova impediscono l’interpretazione ordinale dipendente e l’uso in E2. Un lettore senza riscontro continua a mostrare il testo consentito.

**Esempio sintetico.** La chat ha terminato il turno. L’incarico, invece, è ancora attivo. Gli identificativi illustrano le relazioni e non rappresentano dati reali.

```json
{
  "version": 1,
  "id": "018eff00-0000-7000-8000-000000000001",
  "request": "018eff00-0000-7000-8000-000000000002",
  "turn": "018eff00-0000-7000-8000-000000000003",
  "turn_state": "completed",
  "parts": [
    {"clause": "018eff00-0000-7000-8000-000000000004", "kind": "availability", "as_of": "2027-01-14T12:00:00+01:00", "result": "NO_WINDOW", "window": null},
    {"clause": "018eff00-0000-7000-8000-000000000005", "kind": "watch", "as_of": "2027-01-14T12:00:01+01:00", "admission": "ACCEPTED", "current": {"ref": "018eff00-0000-7000-8000-000000000006", "revision": 1, "state": "ACTIVE", "deadline": "2027-01-14T14:00:00+01:00", "card_ref": null}}
  ],
  "sync": ["watches"]
}
```

### Comandi autonomi H05

Le operazioni di [incarichi e ricevute](incarichi-ricevute.md#comandi) descrivono porte logiche. Per H05 l’unico adattatore utente è [Notifiche](../../../frontend/app-shell/notifications.md). La chat registra la lettura e l’eventuale proposta. Il centro usa POST autenticati sotto `/api/v1/notifications`. `list` distingue notifiche, monitoraggi e cronologia. `confirm` indica conversazione, richiesta e clausola al servizio, che risolve i termini e ammette l’incarico in T1 solo dopo conferma esplicita. `stop` e `revise` trasmettono la revisione attesa nel campo `revision`. `badge` conta le schede visibili ancora da aprire. `open` registra la prima apertura di una singola scheda e `refresh` produce una nuova lettura. I riferimenti del modello e il rendering del turno non creano un incarico.

| Operazione | Dati obbligatori | Esito |
|---|---|---|
| admit_watch | Riferimento server alla richiesta risolta, versione e busta di comando | Ricevuta di ammissione con stato corrente se visibile. Nessuna seconda creazione dal rendering della risposta. |
| read_watch | watch_ref dal percorso | WatchDetail oppure indisponibilità opaca. |
| list_active_watches | Filtro active, limite positivo entro profilo, cursore opaco facoltativo | Lista di WatchDetail e next_cursor nullo a fine elenco. Nessun testo della chat. |
| replace_watch | watch_ref, expected_revision, publish_before, busta di comando | Revisione successiva e nuova pianificazione solo se ancora attivo. Revisione attesa separata dall’ora proposta. |
| stop_watch | watch_ref, expected_revision, busta di comando | Stato vincente e riscontro. Una ripetizione ammessa non modifica due volte la generazione. |
| read_command | Riferimento opaco alla busta di comando | Esito storico separato dalla proiezione corrente. Non consegnare dettagli sottratti successivamente all’accesso. |

`WatchDetail` estende WatchView con finestra, durata in minuti, ancoraggio, cadenza in secondi, ultima osservazione valida facoltativa, prossima verifica facoltativa, numero di slot esigibili e lacune. Il limite di pubblicazione è uno. La prossima verifica è nulla nei terminali. Una presa in corso non deve generare la falsa indicazione che il controllo sia già avvenuto. Calcolare il numero di lacune rispetto alle scadenze esigibili, distinguendo gli slot ancora in lavorazione nell’intervallo ammesso. La presenza di una card non attesta che la persona l’abbia letta.

La busta contiene riferimento server, identificativo richiesta, riferimento clausola, tipo, epoca e scadenza verificabili. Per un ingresso indipendente con comando utente risolto, emetterla tramite il servizio prima della mutazione, legata al bersaglio e ai parametri normalizzati. Oltre l’epoca ammessa distinguere consultazione storica da nuova decisione. Usare `expected_revision` nel corpo dei due comandi di controllo. Una modifica di terzi fra lettura e controllo non si supera con una sostituzione automatica del valore atteso. In caso di concorrente conclusione terminale esporre lo stato vincente nei limiti del permesso corrente.

### Errori e compatibilità

Il [trasporto candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/remote.ts#L79-L95) usa length come ripiego su 422 privo di codice chat riconosciuto. La [vista](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/conversation.tsx#L95-L124) riconduce codici ignoti a network. Estendere il decodificatore per operazione e codice prima di introdurre nuovi esiti. Conservare la busta problem della piattaforma. I codici sotto valgono per i nuovi percorsi e si mappano nel livello client, senza cambiare arbitrariamente quelli attuali.

| Caso | Stato e codice proposto | Reazione del client |
|---|---|---|
| Lunghezza oltre limite verificata | 422, chat.length | Recuperare la bozza senza sovrascriverne una più nuova. |
| Parametro temporale formalmente impossibile nel comando | 422, watch.invalid_deadline | Consentire la correzione del termine. Se manca un dato nella conversazione, chiarimento ordinario, nessun errore di trasporto. |
| Corpo non valido senza motivo riconosciuto | 422, codice non classificato | Errore di validazione generico, senza diagnosi inventata di lunghezza. |
| Ramo o intenzione incompatibile | 409, chat.conflict oppure watch.intent_conflict | Rileggere. Mai rifare il comando con nuova chiave in automatico. |
| Revisione incarico superata | 412, watch.stale_revision | Aggiornare stato e termine. Ripresentare la decisione se ancora applicabile. |
| Risorsa assente o estranea | 404, chat.missing oppure watch.missing | Uniformare la risposta per il chiamante. Nessuna deduzione di mancato commit. |
| Budget o saturazione | chat.budget secondo contratto corrente, oppure 429 con watch.busy | Distinguere limite economico da attesa. Riprovare solo letture ammesse, entro il termine. |
| Indisponibilità o perdita di risposta | 503 qualificato oppure assenza di risposta | Conservare la richiesta in verifica, rileggere la ricevuta. Evitare di classificare un errore temporaneo come rifiuto definitivo. |

Conservare la gestione di sessione della superficie corrente. Un diniego di ramo che non invalida la sessione deve viaggiare come esito consentito o indisponibilità opaca secondo il relativo contratto. Nessuna conversione di un rifiuto di autorità in tentativo con un altro modello.

<a id="recupero"></a>

## 3. Recupero e stati

Per `memory` usare lo stesso percorso di sincronizzazione sia per la conferma HTTP sia per il recupero del turno. Oltre all’evento nella finestra corrente, una Home aperta nella stessa sessione riceve la sola indicazione `memory` sul canale della chat. Non inoltrarla a catena. Il [Profilo](../../../frontend/app-shell/memory.md) rilegge la propria vista sotto autorizzazione, anche se la prima lettura precedente alla modifica è ancora pendente. Nessun campo o testo della memoria nel segnale.

1. Seguire [send](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/conversation.tsx#L383-L476). Bloccare la doppia sottomissione locale prima del primo await. Per ogni sessione attiva conservare la busta incerta in memoria, separata dalla bozza successiva. Dopo reload nessuna copia del testo in sessionStorage. Se la policy consente il riferimento aggiuntivo, conservare soltanto la coppia opaca chat/request legata alla sessione e ritirarla a esito noto, logout o cambio identità.
2. Con risposta persa consultare chatTurnOutcome se disponibile, anche quando il turno non è più nella finestra. Senza profilo nuovo rileggere il percorso storico. Una pagina senza quel turno non prova che l’invio sia fallito. Se la busta è andata persa non ricrearla inferendo parametri, data o clausole. Rileggere l’inventario dei lavori prima di proporre una nuova decisione.
3. Conservare [nextRead](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/remote.ts#L48-L60) come riferimento del candidato. Durante un turno pendente recente e in testa, 400 ms nei primi 3 secondi, poi 1.100 ms. Usare il passo lungo se la pagina è storica o l’orologio non è affidabile. Nessun polling di turno dopo errore o terminale. Lo stato di un incarico attivo non mantiene aperto il polling della conversazione.
4. Se l’utente chiude la superficie interrompere la relativa osservazione. Lo stop su `chatChange` controlla la testa e il turno. `stop_watch` agisce sul mandato autonomo. La revoca di un permesso controlla le future uscite. Una cancellazione del fetch non equivale a nessuna di queste tre operazioni.
5. Trattare una risposta tardiva come fatto da riconciliare in una cache valida per la medesima sessione oppure scartarla. Invalidare le viste Timeline e piano se confermato dal proprietario. Una modifica già applicata sopravvive al testo interrotto. Una spesa dubbia non viene liberata alla chiusura del pannello.

**Se un giorno si abilitano gli eventi.** Usare prima avanzamenti di stato server con sequenza contigua per generazione, solo se si dimostra il collo di bottiglia. Distinguere cursore provider e cursore pubblico. Scartare duplicati, fermarsi su un salto e rileggere l’istantanea autenticata. Al cambio di generazione ignorare gli eventi precedenti. Il terminale confermato prevale. Nessuna trasmissione di argomenti parziali, ragionamento interno o testo ancora da validare. L’edizione iniziale non richiede SSE, WebSocket o salvataggio dei frammenti.

<a id="vista"></a>

## 4. Presentazione e accessibilità

- Riprendere [proporzioni, viste e controlli Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/frontend/home/chat.md#L53-L133). La transizione fra le due viste conserva identità del percorso, bozza, composizione IME, selezione e ancoraggio. Un Enter durante la composizione non invia. Un cambio di conversazione non mostra testo del percorso precedente durante il caricamento.
- Conservare [Markdown](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/markdown.tsx#L5-L44) con HTML disattivato, sole destinazioni HTTPS valide senza credenziali incorporate, immagini remote rese come alternativa testuale, nessun caricamento esterno automatico. Link, citazioni e comandi di dominio hanno componenti e autorizzazioni distinte. Il testo generato non può produrre automaticamente controlli operativi.
- Legare copie e citazioni alla versione di testo consentita. Non copiare ID interni, dati economici invisibili o strumenti. Una seconda scheda che elimina la fonte invalida la citazione preparata alla successiva verifica. Rileggere prima dell’invio.
- Se si sta leggendo lo storico, preservare messaggio di ancoraggio e scostamento anche inserendo pagine più vecchie. Seguire il fondo solo se la persona era già sul fondo o lo richiede. Non spostare il focus a ogni rilettura. Segnalare le transizioni significative una volta, senza annunci ripetuti a ogni polling.
- Usare i testi localizzati esistenti per IT ed EN. L’esito operativo usa parametri verificati e la zona corretta. Un fallimento della riformulazione degrada alla formulazione verificata. Un nuovo testo o controllo che cambia il comportamento richiede una decisione UI puntuale prima della sua introduzione.

**Invarianti per l’accettazione.** Una richiesta incerta oltre la prima pagina resta recuperabile. Due schede non sovrascrivono un’altra revisione. Rigenerare non sposta. Interrompere il dialogo non cancella l’incarico. Nessuna card compare in una chat diversa. Un 422 temporale non segnala testo lungo. Il completamento della chat e quello del lavoro restano osservabili separatamente.
