# Home Timeline — controlli e pannello «Attività e risultati»

**Stato:** riferimento corrente del candidato `feature/timeline-temporal-operational` (13 dicembre 2026). L'accettazione visiva nell'app reale e il gate completo restano separati dalle verifiche mirate.

Verifica dell’owner su `b23f50b01` (13 dicembre 2026), fonte
`Markdown incollato(20261213-093609).md`: **7/7 E2E autenticati PASS in 1,5 min**,
Chromium con un worker e PostgreSQL temporaneo 18.6. Passano anche gerarchia,
salvataggi parziali, Non svolta della singola secondaria e ricerca per nome di
Sessione mantenendo la card con le verifiche pendenti. Build e budget PASS.

La suite strutturale Home riporta **21 PASS / 2 FAIL in 27,5 s**: le due nuove
prove superano altezza del pannello, tre righe, spazio per la barra e scroll
indipendenti, poi falliscono sulla visibilità dell’ultima card nella finestra.
La preparazione del test viene corretta portando l’intero pannello nel viewport
prima degli scroll interni. I controlli dell’ultima card restano e si verifica
anche che la pagina non si sposti. Il rilancio dell’owner su `dc6e3683a`
con filtro `Review and History keep` passa: **2/2 in 5,0 s**, alle larghezze
1856 e 1121 px, con un worker. Passano anche visibilità dell’ultima card,
pagina ferma durante gli scroll, bordi e 25 card in Cronologia. Build (436 ms)
e budget PASS. I 21 casi strutturali precedenti e il 7/7 autenticato restano
evidenze distinte su `b23f50b01`: non è un nuovo 23/23 sullo stesso sorgente.
Gli ECONNREFUSED sono le letture accessorie della suite fixture senza backend;
non attestano successo API. Accettazione visiva manuale e gate completo restano
separati. Il rilievo ESLint già presente nell’effetto Cronologia è documentato
nella [mappa operativa](../../workstreams/timeline-temporal-operational-map.md).

Verifica mirata precedente dell’owner su `87ed46e8f` (12 dicembre 2026):
**1/1 E2E Chromium PASS in 23,6 s**, un worker e PostgreSQL temporaneo 18.6,
con filtro `Review groups unresolved Sessions`. Passano il caricamento
dell’orario pianificato, il raggruppamento, l’apertura dell’editor da riga e card,
Annulla senza scritture, registrazione della principale, Non svolta rapido della
secondaria e riletture canoniche. Build e budget dei bundle PASS.
La prova risolve il precedente errore sull’orario. Le altre sei prove passate
nel giro precedente restano evidenze separate: non è un nuovo 7/7 sullo stesso
sorgente, né accettazione visiva manuale o gate completo.

Evidenze precedenti, conservate sui rispettivi sorgenti:

Verifica mirata dell’owner del 12 dicembre su `5d1ae086d`, log
`Markdown incollato(20261212-100407).md`: regressioni PostgreSQL Session Panel
e Home workspace completate senza errori, con exit zero; Chromium **6 PASS /
1 FAIL in 1,5 min**. La nuova prova Da verificare si ferma all’accesso (429),
prima delle azioni del pannello. Build e budget dei bundle PASS.
La candidata corregge l’isolamento degli account di test: ciascuno dei sette
percorsi usa ora uno slot già predisposto diverso. Il nuovo giro browser
resta da eseguire; nessun PASS della nuova prova è attribuito al log precedente.

Rilancio dopo l’isolamento degli account, fonte
`Markdown incollato(20261212-101647).md`: **6 PASS / 1 FAIL in 1,4 min**.
L’accesso riesce; la nuova prova raggiunge la card ma resta sulla data provvisoria
invece dell’orario pianificato. La candidata rimuove l’attesa di visibilità dal
caricamento dei dettagli; il nuovo caso di componente passava, mentre il rilancio
browser mirato restava da eseguire (esito corrente sopra). Il controllo E2E sull’orario è conservato.

Questo documento descrive le superfici attualmente implementate. Le regole di Schedule, Session, Actual, Outcome e Objective restano nei rispettivi documenti di dominio; un pannello Home non crea una nuova verità su ciò che è accaduto.

## Testata della Timeline

| Controllo | Superficie attuale | Funzione |
| --- | --- | --- |
| Sessioni | Pannello interno alla Timeline, sotto la testata | Raggruppa per Activity le Sessioni disponibili con i comandi ammessi. Il comportamento operativo è descritto in [Timeline Session desk](timeline-session-panel.md). |
| Cattura rapida | Pannello temporaneo sotto l'icona | Mostra l'anteprima già esistente. Campo in sola lettura, invio, allegato, voce e registro disabilitati: non salva alcuna cattura. |
| Bozze | Pannello interno alla Timeline | Cerca le bozze esistenti, le riprende, duplica o elimina tramite conferma. Le bozze non sono Schedule né Sessioni. |

L'icona di Cattura rapida apre e richiude il pannello; `Escape`, la X o un click esterno lo chiudono. X ed `Escape` riportano il focus al controllo. Lo spostamento della Cattura non attiva un nuovo servizio di registrazione e lascia libera l'altezza del pannello a destra.

## Pannello destro

«Attività e risultati» occupa la colonna destra disponibile e contiene tre viste selezionabili, anche con frecce sinistra/destra da tastiera. La vista iniziale è **Da verificare**. Ogni vista legge dati dell'utente autenticato; le tre liste hanno significati distinti.

| Vista | Cosa presenta oggi | Fonte e azione |
| --- | --- | --- |
| **Cronologia** | Card di Activity, Event e Occurrence materializzate con una collocazione accettata il cui termine è passato. È una vista del piano corrente nel passato, non un attestato di esecuzione o completamento. | Candidati da `GET /api/v1/temporal/home/chronology-candidates`; card dalla lettura canonica `GET /api/v1/temporal/timeline/window`. Click sulla card apre lo stesso Inspector della Timeline. |
| **Da verificare** | Una card per Attività con titolo, orari e Sessioni non registrate; conserva eventuali verifiche di Reality, Objective e riconciliazione dello stesso owner. | `GET /api/v1/temporal/resolution-queue`; Registra e click sulla card aprono l’editor condiviso. Non svolta registra subito l’esito esplicito, con rilettura. |
| **Obiettivi** | Obiettivi privi di risultato confermato, raggruppati per Activity/Event/Occurrence; segnala anche un input provvisorio salvato. | `GET /api/v1/temporal/home/objective-work?limit=40`; espande gli stessi `ObjectiveControls` usati nell'Inspector. La bozza di input non equivale al risultato confermato. |

Il vecchio endpoint `home/finished-work` descrive fatti di Session/Reality; non è la fonte della nuova Cronologia. Da verificare riusa l’[editor raggruppato delle registrazioni](timeline-session-recording-editor.md) dell’Inspector. Gli altri controlli di Reality, Objective e riconciliazione rimangono affidati ai rispettivi owner; il tab Obiettivi conserva il proprio flusso.

La testata mostra «Attività e risultati» e il contatore, senza «DA DANTE A TE».
I tre tab Cronologia / Da verificare / Obiettivi usano testo a 14 px e peso 600,
coerente con gli altri pulsanti. Sono una rifinitura di presentazione: selezione,
contatori, navigazione con le frecce e comportamento delle tre viste restano
invariati. Le prove browser strutturali esistenti verificano font e assenza di
troncamento alle larghezze desktop già incluse nella suite; su `c14c19f51` l'owner ha eseguito gli 11 casi di composizione strutturale
con Chromium e un worker: 11/11 PASS in 8,7 s. Si tratta di prove grafiche con
fixture, distinte dalla suite autenticata su PostgreSQL. Il backend sulla porta
8000 non era attivo e le letture dati accessorie hanno prodotto ECONNREFUSED;
non è evidenza di successo delle API coinvolte. I controlli di composizione,
font, ingombro e assenza del kicker sono comunque passati.

### Da verificare: ricerca, card e azioni rapide

Le voci Activity della coda canonica sono raggruppate per `subject_ref`: una sola
card, anche quando principale, secondarie e altre verifiche sono irrisolte insieme.
Il contatore conta le card, non le singole Sessioni. Event e Occurrence mantengono
i controlli dei rispettivi owner. Ricerca e aggiornamento hanno la stessa
presentazione della Cronologia, restano fuori dallo scorrimento delle card e
mantengono il testo durante il refresh. La ricerca locale, senza distinzione tra
maiuscole/minuscole, confronta il titolo e tutti i nomi delle Sessioni configurate
nell’Attività, anche quelle già registrate. Le descrizioni della coda sono il
ripiego mentre arrivano i dettagli. Anche le card temporaneamente nascoste dal
filtro caricano i nomi: cercare una Sessione già registrata ritrova l’Attività se
ha altre verifiche pendenti. Risolvere la Sessione cercata non nasconde le altre;
la card scompare quando non ha più verifiche o non corrisponde alla ricerca.

La card mostra titolo, simbolo Activity e colore secondo la stessa regola della
Timeline, poi gli intervalli accettati. Legge subito i dettagli canonici da `/children`
per le card della coda, anche nascoste dalla ricerca, senza attendere notifiche di visibilità;
le letture superate sono annullate; per gli orari con fuso usa gli istanti risolti, comprese
le scelte DST, nel fuso di visualizzazione della Timeline. Tutto il giorno
mantiene le date civili e sottrae un giorno alla fine esclusiva. In assenza di
dettagli leggibili mostra la data della verifica, senza inventare un orario.
Le Sessioni intatte sono elencate sotto, con nome, Non svolta e Registra a destra.
La Sessione attività, quando irrisolta, precede sempre le secondarie; queste
hanno rientro e collegamenti a scaletta, nell’ordine della struttura accettata.
Finché la principale è non registrata, i pulsanti Non svolta/Registra delle
secondarie sono disabilitati: si registra prima la principale dall’editor, oppure
si dichiara Non svolta per la principale e tutte le sue secondarie. Un testo
vicino alla lista spiega la cascata. Dopo il salvataggio della principale si
abilitano i comandi delle secondarie; Annulla non li abilita. Se la principale
non è prevista, le Sessioni indipendenti restano subito azionabili.

La frase introduttiva «Realtà, verifiche e decisioni che aspettano una risposta.»
è rimossa. In Da verificare e Cronologia il bordo della card conserva il colore
canonico di Area/elemento anche dopo lo skin generale del pannello; senza colore
assegnato resta il neutro già previsto.

Il contenuto del pannello non determina più l’altezza della griglia Home: resta
nella colonna della Timeline. Testata, schede e ricerca rimangono ferme; la lista
delle card ha scorrimento verticale interno, anche in Cronologia. Dentro ogni
card Da verificare l’elenco Sessioni ha un secondo scorrimento indipendente,
con circa tre righe standard visibili. Nomi lunghi possono occupare più spazio;
non sono troncati e non impongono un’altezza fissa alle righe. Entrambi gli
scorrimenti riservano la sede della barra; i pulsanti rimangono fuori dalla
barra e la lista interna è raggiungibile da tastiera.

- Registra sulla riga, click sul titolo o in uno spazio della card aprono lo
  stesso `ActivitySessionRecordingEditor` dell’Inspector, per l’intera Attività,
  con lo stesso fuso. La card è apribile anche con Invio/Spazio da tastiera.
  Non crea timing, scelte o un secondo editor specifico della coda.
- **Non svolta è una scrittura immediata**, mediante il batch atomico già usato
  dall’editor: nessun comando di timing, solo la destinazione scelta. Per la
  principale valgono la cascata e i rifiuti canonici già esistenti. Non si apre
  l’editor e non si registra il mancato svolgimento delle altre verifiche.
- L’azione rapida attende la rilettura dell’esito; poi ricarica la coda. La card
  resta se contiene altre Sessioni/verifiche irrisolte. Conflitto, rete o rilettura
  incompleta mantengono la riga e mostrano l’errore. I doppi click sono bloccati
  durante la scrittura; un retry conserva lo stesso identificativo dell’operazione.
- L’editor resta montato indipendentemente dalla presenza della card. Annulla
  mantiene le bozze non salvate fuori dal database e ripristina il focus; Salva
  aggiorna coda e Timeline. Un esito salvato si corregge dall’editor condiviso.
- Refresh, invalidazioni Timeline/Sessione, ritorno in primo piano e controllo
  periodico aggiornano l’elenco. Le risposte di richieste superate sono ignorate:
  non possono far ricomparire una card già risolta dalla lettura più recente.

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

### Sessioni mai avviate: regole mantenute e chiusura esplicita

Senza Stop reale della principale, tutti gli intervalli Activity devono essere
terminati; senza intervalli espliciti si usa l’envelope. Una principale aperta,
anche in pausa, sospende le segnalazioni. Dopo uno Stop reale già avvenuto le
secondarie senza registrazione sono verificabili subito, anche senza piano o
prima della sua fine. La principale effettivamente registrata non torna mai
non registrata per uno spostamento. Le secondarie già eseguite sono escluse.
Il codice storico session_unstarted identifica le righe non registrate; non è
un esito Non svolta. Solo la dichiarazione esplicita salvata risolve quel target
(e la cascata della principale); Objective e Reality restano indipendenti.
