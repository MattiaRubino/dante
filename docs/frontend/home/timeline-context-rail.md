# Home Timeline — controlli e pannello «Attività e risultati»

**Stato:** riferimento corrente del candidato `feature/timeline-temporal-operational` (15 dicembre 2026). L'accettazione visiva nell'app reale e il gate completo restano separati dalle verifiche mirate.

Il contratto completo delle Sessioni e della loro parte di Da registrare è nel
[riferimento ufficiale consolidato](../../domain/decisions/activity-session-operational-lifecycle-v2.md#review-queue).
Le prove per SHA sono nel ledger. In particolare: c13c35e0e, 35 PostgreSQL e
7/7 E2E autenticati PASS; dc6e3683a, 2/2 prove di pressione Da registrare/Cronologia
PASS a 1856 e 1121 px, con un worker. Non è un nuovo gate completo o un nuovo
23/23 strutturale sullo stesso sorgente.

Questo documento descrive le superfici attualmente implementate. Le regole di Schedule, Session, Actual, Outcome e Objective restano nei rispettivi documenti di dominio; un pannello Home non crea una nuova verità su ciò che è accaduto.

## Aree e colori condivisi

La Timeline e «Attività e risultati» leggono lo stesso catalogo finché
la Home rimane aperta. Quando si aggiorna l’ordine delle Aree o una
ricorrenza produce nuove assegnazioni, le due viste ricevono gli stessi
dati. Non serve ricaricare la pagina. Le eccezioni locali delle singole
occorrenze continuano ad avere precedenza.

Se in «Modifica attività» si cambia il colore dell’Area già assegnata,
la scelta resta locale fino al salvataggio. Dopo la conferma del server,
le due viste possono mostrare il colore senza aspettare la rilettura
completa. Devono coincidere l’Area restituita, la revisione di partenza e
il colore precedente. Un salvataggio rifiutato o annullato lascia intatto
il catalogo. La lettura successiva conferma o sostituisce il colore.
La creazione di un’Area e il cambio di assegnazione richiedono la
rilettura delle associazioni.

Una nuova richiesta interrompe la precedente. Una risposta tardiva non
può sostituire i dati più recenti. In caso di errore temporaneo resta
visibile l’ultimo catalogo disponibile. Se il caricamento restituisce
401 o 403, il catalogo condiviso viene svuotato. Chiudendo la Home si
interrompono le richieste e il catalogo viene rilasciato.

## Testata della Timeline

| Controllo | Superficie attuale | Funzione |
| --- | --- | --- |
| Sessioni | Pannello interno alla Timeline, sotto la testata | Raggruppa per Activity le Sessioni disponibili con i comandi ammessi. Il comportamento operativo è descritto in [Timeline Session desk](timeline-session-panel.md). |
| Cattura rapida | Pannello temporaneo sotto l'icona | Mostra l'anteprima già esistente. Campo in sola lettura, invio, allegato, voce e registro disabilitati: non salva alcuna cattura. |
| Bozze | Pannello interno alla Timeline | Cerca le bozze esistenti, le riprende, duplica o elimina tramite conferma. Le bozze non sono Schedule né Sessioni. |
| Rinnovi | Avviso per le serie da rinnovare | Mostra il numero di occorrenze rimaste e permette di continuare o terminare la serie. |

Una lettura iniziata prima della conferma di eliminazione di una bozza non
può farla riapparire dopo il salvataggio. Anche il contatore dei rinnovi
mantiene il dato della lettura più recente quando le risposte arrivano
in ordine inverso.

L'icona di Cattura rapida apre e richiude il pannello; `Escape`, la X o un click esterno lo chiudono. X ed `Escape` riportano il focus al controllo. Lo spostamento della Cattura non attiva un nuovo servizio di registrazione e lascia libera l'altezza del pannello a destra.

## Pannello destro

«Attività e risultati» occupa la colonna destra disponibile e contiene tre viste selezionabili, anche con frecce sinistra/destra da tastiera. La vista iniziale è **Da registrare**. Ogni vista legge dati dell'utente autenticato; le tre liste hanno significati distinti.

| Vista | Cosa presenta oggi | Fonte e azione |
| --- | --- | --- |
| **Cronologia** | Card di Activity, Event e Occurrence materializzate con una collocazione accettata il cui termine è passato. È una vista del piano corrente nel passato, non un attestato di esecuzione o completamento. | Candidati da `GET /api/v1/temporal/home/chronology-candidates`; card dalla lettura canonica `GET /api/v1/temporal/timeline/window`. Click sulla card apre lo stesso Inspector della Timeline. |
| **Da registrare** | Solo Sessioni con motivo `session_unstarted`, raggruppate per Attività. | `GET /api/v1/temporal/resolution-queue`. Registra e click sulla card aprono l'editor condiviso. Non svolta salva subito e aggiorna la coda. |
| **Obiettivi** | Risultati manuali mancanti dopo l'ultimo intervallo. Una card per soggetto con indicazione delle bozze. | `GET /api/v1/temporal/home/objective-work` a pagine di 40. Cercare per titolo o nome dell'obiettivo. La card apre lo stesso Inspector della Cronologia. |

Per definizioni, orari di accesso, conferma e criteri collegati consultare
il [contratto unico degli Obiettivi](../../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md).
L'apertura risolve la Schedule sulla Timeline e controlla anche l'identità
del soggetto. Se la collocazione è cambiata, aggiornare i dati della tab.
Dopo un aggiornamento della Timeline, rileggere anche gli obiettivi mancanti
senza azzerare la ricerca. Alla conferma resta la card con i soli obiettivi
ancora da compilare. Se si elimina un risultato, la card del soggetto
trascorso torna visibile quando corrisponde al filtro.

Il vecchio endpoint `home/finished-work` descrive fatti di Session/Reality; non è la fonte della nuova Cronologia. Da registrare riusa l’[editor raggruppato delle registrazioni](timeline-session-recording-editor.md) dell’Inspector. Gli altri controlli di Reality, Objective e riconciliazione rimangono affidati ai rispettivi owner; il tab Obiettivi conserva il proprio flusso.

La testata mostra «Attività e risultati» e il contatore, senza «DA DANTE A TE».
I tre tab Cronologia / Da registrare / Obiettivi usano testo a 14 px e peso 600,
coerente con gli altri pulsanti. Le prove browser strutturali esistenti verificano font e assenza di
troncamento alle larghezze desktop già incluse nella suite; su `c14c19f51` l'owner ha eseguito gli 11 casi di composizione strutturale
con Chromium e un worker: 11/11 PASS in 8,7 s. Si tratta di prove grafiche con
fixture, distinte dalla suite autenticata su PostgreSQL. Il backend sulla porta
8000 non era attivo e le letture dati accessorie hanno prodotto ECONNREFUSED;
non è evidenza di successo delle API coinvolte. I controlli di composizione,
font, ingombro e assenza del kicker sono comunque passati.

### Da registrare: proprietari e contratto condiviso

`context-rail.tsx` carica la coda, raggruppa per subject Activity e mantiene
l’editor montato indipendentemente dalla card di origine. `activity-review-card.tsx`
legge `/activities/{ref}/children` e presenta piano, gerarchia, azioni e indice di
nomi per la ricerca. `resolution-queue-data-source.ts` converte la risposta canonica.
`ActivitySessionRecordingEditor` è lo stesso componente dell’Inspector.

Ammissione prima/dopo Stop, distinzione Non registrata/Non svolta, prerequisito
della principale, conservazione delle secondarie pendenti, azione rapida,
ricerca per titolo/Sessioni, colore e due scorrimenti sono definiti una sola
volta nel [contratto Sessioni](../../domain/decisions/activity-session-operational-lifecycle-v2.md#review-queue).
Non svolta rapido è immediato con rilettura; nell’editor le scelte sono bozze
fino a Salva modifiche. Reality, Objective e riconciliazione restano ai rispettivi
proprietari. Cronologia conserva le regole specifiche sotto.

### Cronologia: inclusione, ordine e ricerca

Il backend legge solo Schedule con collocazione **corrente accettata** dell'utente. Esclude Activity ritirate o istanze superate, Occurrence saltate/superate e righe Activity pianificate che la Timeline non espone come card autonome. Per una Occurrence con più Schedule seleziona la prima collocazione corrente, coerente con la lettura Timeline. Una Occurrence solo attesa, senza Schedule materializzato, non viene creata da questa lettura e non produce una card apribile.

Per l'inclusione, il termine viene proiettato nel fuso di visualizzazione usato anche dalla Timeline: fine esclusiva per «tutto il giorno», fine dell'intervallo per le forme orarie, fine del giorno per un periodo indicativo. La selezione è in ordine di termine decrescente, con `schedule_ref` come discriminante stabile. Il cursore contiene entrambi; una pagina chiede 40 candidati e il backend legge al massimo una riga ulteriore per stabilire se esiste una pagina successiva. Il numero nell'intestazione conta le card **caricate**, non il totale storico.

Il client risolve ciascun candidato nelle finestre canoniche della Timeline, ciascuna di massimo 62 giorni, e ne riusa titolo, tipo, orario e colore di Area/elemento. Una card senza colore assegnato usa il neutro. Ricerca per titolo, senza distinzione tra maiuscole e minuscole: dopo una breve attesa dalla digitazione il client continua attraverso le pagine storiche fino ai risultati richiesti o alla fine. La barra di ricerca e l'icona di aggiornamento restano sopra la lista; scorrono solo le card. Lo scorrimento vicino al fondo carica automaticamente le pagine successive. Non c'è un pulsante «Mostra precedenti».

L'icona aggiorna i dati senza cancellare il testo cercato; una richiesta precedente viene annullata quando cambia ricerca/vista/aggiornamento. Le invalidazioni della Timeline (per esempio dopo spostamento o eliminazione), il ritorno della finestra in primo piano e il controllo periodico ricostruiscono l'elenco. Se una collocazione passa nel futuro o non è più corrente, scompare alla nuova lettura; un errore mostra `Riprova`. Il refresh non materializza Occurrence e non modifica Schedule. Non è ancora disponibile una misura di latenza su uno storico molto esteso: i test di componente non sono un benchmark.

### Apertura dell'Inspector

Il click sulla card Cronologia invia l'item canonico e il pulsante di origine alla Timeline. La Timeline costruisce la stessa rappresentazione e usa il medesimo `EventDetailDialog` delle proprie card; le future modifiche di quell'Inspector valgono quindi per entrambe le aperture. La card nel pannello è un collegamento di sola lettura, senza Play o Stop propri; eventuali azioni consentite restano governate dall'Inspector e dai loro owner.

## Confini e verifiche

- Nessuna migrazione o nuova tabella per Cronologia: la query è una proiezione autenticata di Schedule/placement esistenti.
- Schedule passato ≠ Session svolta ≠ Activity completata. Stop di una Sessione non conferma automaticamente Activity o Obiettivi.
- Il test PostgreSQL `test_chronology_cursor_reads_only_past_accepted_self_placements` è passato nel WSL dell'owner su `0466c02` (**1 passed, 3 deselected**, 24 novembre 2026). Copre ordine, cursore, isolamento, esclusione del futuro e rifiuto di cursore/fuso errati. Il precedente `MIN(uuid)` era fallito su `93f8a99` ed è stato corretto con `ORDER BY schedule_ref LIMIT 1`.
- I test Web mirati di `context-rail.test.tsx` verificano ricerca oltre la prima pagina, refresh, spostamento nel futuro e apertura dell'Inspector; il typecheck Web/API e i test OpenAPI sono passati nel workspace sul candidato precedente. Browser reale, prestazioni con molto storico e gate completo non sono ancora dichiarati PASS su `0466c02`.

**Implementazione:** `apps/web/src/features/home/ui/timeline/timeline-quick-capture.tsx`, `timeline-draft-vault.tsx`, `timeline-session-panel.tsx`; `apps/web/src/features/home/ui/context-rail/context-rail.tsx`, `past-work.ts`; `apps/backend/src/dante/modules/temporal/resolution_queue_api.py`. I contratti di dominio pertinenti sono [Schedule](../../domain/concepts/schedule.md), [Sessioni operative](../../domain/decisions/activity-session-operational-lifecycle-v2.md) e [Draft Vault](../../domain/concepts/draft-vault.md).
