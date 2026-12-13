# Activity and Session operational lifecycle v2

**Status:** CURRENT / NORMATIVE
**Accepted:** 2026-10-14
**Supersedes:** the timed-internal-Session availability and edit/delete rules in `activity-session-live-timeline-v1.md` and `activity-intervals-and-sessions-v2.md`.

These are accepted product rules. They are not evidence that every rule is
implemented or accepted in PostgreSQL and the browser. Track that separately
in `../../workstreams/timeline-temporal-operational-lifecycle-matrix.md`.

## Model

An **Activity** is the intended work. Its **Activity intervals** are the accepted plan. A **Session** is one real execution attempt. Starting, pausing, resuming or stopping a Session never moves an Activity interval and never completes the Activity by itself.

An Activity may expose one optional generic **Activity Session** and zero or more named **internal Sessions**. Named Sessions are Activity-owned execution parts. They are not calendar placements and therefore have no configured start/end, no own reminder, and no Timeline card.

A real Session can start before an Activity interval or end after it. Its timestamps are factual execution history and remain independent of later planning changes.

## Timeline presentation

The Activity card keeps its planned interval as the editable Schedule, with
planned and real times labelled separately. Starting its generic Activity
Session immediately places the *visible* card at the real start, including
when that falls on another day; Play/Pause preserve its planned visual height.
Stop immediately places and sizes it by the real start/end. This projection
never writes the Schedule or replaces the factual Session timestamps. A very
short completed interval makes the elastic ruler reserve the card's minimum
readable height, so its visible end still corresponds to the ruler end.

Starting/stopping an internal Session alone neither relocates nor resizes the
Activity card. The card only shows the count of configured internal Sessions;
their names, controls and history belong in the Session panel/Inspector.

### Activity Inspector presentation (2026-10-18)

The existing action toolbar stays at the top. Beneath the Activity title, the
Inspector shows the planned calendar date and time without a redundant zone
label. The generic Activity Session has its Play/Pause/Stop controls beside
that planned line; it must not also appear among the named internal Sessions.
One line directly below shows its factual start and active timer while open
(`Avviata alle … · In corso …` or `In pausa …`); the timer accumulates only
active seconds and freezes during pause. After Stop the line shows factual
start–end and total active duration. Named internal Sessions use the same
summary beneath each name. While the generic Session is paused, internal
Session controls remain visible: Play/Resume is disabled until the generic
Session resumes, but Stop remains available for an already-started internal
Session. Its factual active duration stays frozen through the pause; resuming
the generic Session does not resume it automatically. A never-started internal
Session requiring review after main Stop shows `Da verificare` without a
synthetic Session history row.

Objectives with quantity or range targets label the configured threshold as
`Obiettivo …`; an unset assessment is not rendered as `Da verificare` beside
every Objective. Boolean/qualitative Objectives show their name and the
appropriate input, without a redundant target/status badge. Long names
truncate within their own column and retain the complete text in a tooltip.
In Activity Edit, the quantity/range fields share one row at desktop width.

The subsequent Inspector order is named Sessions (when configured), Life Area
(when assigned), Objectives, and description (when present). The Life Area
accent colors the Inspector border; absent one, the item's appearance color
is used. Session status colors on Timeline cards are unchanged. These are
presentation rules and do not modify Schedule or Session persistence.

The Home Timeline provides a rolling **Timeline**, a single **Giorno**, and a
seven-column **Settimana** view. The first two retain the elastic density and
right-hand expansion; the week uses a shared minute scale across columns.
Quarter-hour ruler labels are shown only where their actual mapped positions
have sufficient room; they do not imply a fixed linear 15-minute grid.

### Date bars for all-day and long intervals (2026-10-18)

Date-span schedules appear in a sticky lane before 00:00 on each covered day.
Exact intervals longer than 24 hours use the same lane with their planned
clock boundaries and `Su più giorni` precision. Up to two bars stay visible;
`+N` opens the remaining bars. A bar shows the title, planned period, Life Area
when assigned, and counts for configured Sessions and Objectives. Clicking it
opens the existing Inspector. The Inspector expresses date spans as `Tutto il
giorno` and shows the original planned range even after an early Stop.

The bar stays at its planned date coordinates during Play/Pause. Only the
current-day segment exposes available Session controls. The generic Activity
Session's Stop ends its active internal Sessions and retires bar segments on
days after the actual Stop day; the Stop day and earlier segments remain.
Internal Session Stop alone does not retire bars. Neither action rewrites the
Schedule or deletes the factual Session history. An Event's date bar does not
gain an Activity Session.

## Availability and timer rules

### Registrazioni manuali nell'Inspector (2026-11-24)

L'azione «Registrazioni delle Sessioni» compare soltanto se l'Attività ha
la Sessione principale abilitata, almeno una Sessione interna configurata o
tentativi fattuali ancora esistenti. L'editor è dedicato agli intervalli
**effettivi**, anche per tentativi conclusi: non avvia, mette in pausa o ferma
il timer live e non aggiunge/rimuove configurazioni pianificate. Mostra tutti
i tentativi della stessa Attività, distinguendo principale e secondarie.

**Editor di gruppo approvato il 25 novembre:** l'utente può configurare
in una sola bozza principale e secondarie, con gerarchia visiva per
intervallo attivo della principale. Registra sessione sceglie una
Sessione pianificata già configurata, non crea una seconda configurazione.
Ogni Sessione conserva un unico tentativo con fino a 100 intervalli attivi
e pause derivate dagli spazi fra i tratti.
Se una secondaria è presente nell'intervallo 1 e riprende
nell'intervallo 2 della principale, «Riprendi» aggiunge un **nuovo tratto
attivo alla stessa SessionRef**, senza duplicare il tentativo.
Lo spazio fra i tratti è pausa anche per la secondaria; deve contenere
tutta la pausa della principale. Ogni tratto secondario compare nella
rispettiva sezione padre anche dopo la rilettura canonica. Una ripresa
retroattiva di un tentativo già concluso è una **correzione**, con un
nuovo MaterialState e stessa SessionRef. Quando la principale è
disabilitata, le secondarie sono blocchi autonomi. Il salvataggio
di gruppo è atomico; PostgreSQL revalida contenimento, storia,
idempotenza, proprietario e revisioni. Una correzione non può
invalidare una secondaria già registrata. Durante l'immissione di ore/minuti la UI **non può** restringere
in modo sincrono il campo: un valore ancora parziale, valido o no, deve
restare editabile e il suo componente non può smontarsi né cambiare
intervallo padre. La UI segnala localmente il superamento e applica
il minimo/massimo alla conferma dell'orario, senza pulsante dedicato;
il salvataggio rifiuta valori fuori limite senza modificare i fatti.
La scelta di una secondaria e l'aggiunta dei suoi intervalli restano
possibili anche se l'ora del padre è provvisoriamente incompleta:
si genera solo una bozza, mai un fatto valido prima della verifica.
La verifica transazionale resta autorevole.
Per nuovi intervalli manuali: durata minima e pausa minima
di 1 minuto, con precisione al minuto. La conferma di un singolo
campo può normalizzarlo al minimo/massimo calcolato da precedente,
successivo, padre e ora attuale; la digitazione parziale resta libera.
Se non c'è spazio, Aggiungi produce una riga con inizio precompilato a fine precedente + 1 minuto se noto e fine vuota nei
controlli standard, non una copia sovrapposta. Per liberare spazio si
modifica esplicitamente l'intervallo precedente; nessun taglio automatico
né pulsante aggiuntivo.
Non si alterano silenziosamente gli storici né altre SessionRef:
correzioni coordinate sono atomiche e producono revisioni MaterialState.
Il minimo nuovo non si applica retroattivamente ai fatti non corretti. Il nuovo editor non modifica
Play/Pausa/Stop, Schedule o le regole di ricorrenza.

Se principale e secondaria già registrate sono corrette nello stesso gruppo,
PostgreSQL valuta il contenimento sullo stato finale della transazione. Il
controllo differito si applica anche alla correzione singola: nessun commit
può lasciare una secondaria fuori dai tratti attivi della principale.

«Registra» accetta inizio/fine nel passato e pause ordinate. Il risultato è
una Sessione conclusa, non una Sessione pronta per Play. Una configurazione
già registrata non offre una seconda registrazione manuale; resta «Correggi»
sulla sua identità fattuale. Correggere una Sessione conclusa crea un nuovo
MaterialState temporale e conserva lo stato precedente nella storia; il
piano resta intatto. Un tentativo aperto deve prima concludersi con i controlli
live. La correzione rifiuta una revisione stale o un tentativo già utilizzato
come base di un Actual registrato; quest'ultimo deve essere risolto
esplicitamente prima di cambiare il suo fondamento temporale.

Con la principale abilitata, gli intervalli attivi delle secondarie devono
rientrare nel suo intervallo attivo, senza occupare le pause della principale.
La correzione della principale verifica di nuovo tutte le secondarie già
registrate. Ogni comando è owner-scoped, con idempotency receipt e controllo
della versione corrente. Le righe «Da verificare» continueranno ad aprire
questo stesso editor nella fase di integrazione del pannello destro.

The Session panel uses the Activity interval, not an internal Session time:

- named rows become available `PREVIEW_LEAD` before a precise Activity interval and remain available until its end;
- an Activity without an exact interval does not receive an invented minute-level availability;
- starting from the Inspector makes the started row actionable immediately, even outside the current Activity interval;
- Stop removes that completed attempt from the panel; it never offers Play for that same attempt;
- unstarted review is suspended while the real main Session is open; after main Stop, only named Sessions without any real attempt appear in **Da verificare**, including if Stop precedes the planned end;
- explicitly starting the main Activity Session makes all its configured internal Session rows visible immediately, even hours before the five-minute preview or beyond the planned end. This never starts any internal Session automatically or changes the accepted Activity interval;
- pausing the main keeps its unstarted internal rows visible but not startable; resuming the main makes them startable again without auto-resuming any child;
- stopping an internal Session removes its completed attempt from the panel for the current main attempt, including outside the normal preview; starting a genuinely new main attempt makes configured internal rows eligible again;
- an open or paused row remains actionable after the Activity interval ends until explicitly stopped or deleted.

If generic Activity capture is enabled, a named Session requires the generic Session to be running. Pausing or stopping generic capture pauses or stops open named Sessions. Resuming the generic Session does not resume a named Session. With generic capture disabled, named Sessions run independently.

Multiple Activity intervals remain planning only. There is no Session per interval. Pausing during one interval then resuming during another resumes the same real Session. A main Stop ends the shared attempt and removes later interval cards of that Activity from the Timeline and future Session-panel availability. The accepted Schedule intervals remain intact for editing and history; Stop does not create separate Activity identities or reset named Session facts. A completed main attempt does not offer Play again on a later interval card.

## Reminder

Reminder belongs to the Activity interval/Schedule only. Internal Sessions have no `Ricorda` control. The panel preview is the current five-minute availability rule; making that lead configurable is a future policy change, not a per-Session reminder.

## Editing, moving and deleting

**Revised 2026-10-19:** plan and execution are independent. The generic
Activity Session capture switch remains frozen while *any* real attempt
exists, even if all attempts have ended. Planning has a narrower lock:

| Factual attempts on this Activity | Clock/date, all-day, intervals | Generic capture switch |
| --- | --- | --- |
| None | Editable | Editable |
| Only concluded named internal Sessions; no generic attempt | Editable | Locked |
| Any running/paused named Session, or any generic Activity Session (including concluded) | Locked | Locked |

Completed named attempts retain their actual times, active duration, identity
and link to their named configuration when the Activity is replanned. They
remain **svolte**: moving the planned interval does not reset or reopen that
attempt. Whether a distinct new attempt can later be offered in a different
Activity interval remains governed by the existing Session-panel availability
rules, not by this edit. A named configuration linked to *any* attempt cannot be
deleted until its linked attempts are explicitly deleted. Unrecorded named
configurations can still be added; unrelated metadata, Objectives and named
Session names are not frozen. A drag gesture with any attempt leaves the plan
untouched and opens Activity Edit, even for the concluded-child-only case.
Edit is the deliberate path to replan that case. The server rechecks current
attempts on Save and refuses a stale or newly blocked temporal change; a
concurrent Play must not silently bypass this policy. The former
Keep/Delete/Cancel disposition at move or Save is retired. Replanning never
deletes factual records implicitly.

For a future AI authoring client, the same rule is authoritative: classify
attempts by immutable generic-versus-named provenance and current open/ended
state, not by card color, planned interval count, or a generated summary.
Read current Activity settings and attempts, propose only the allowed edit,
and submit through the existing owner-scoped guarded commands. A rejected
write requires a fresh read and explicit user choice; the AI must neither
delete attempts to make its proposal pass nor silently apply it to recurring
siblings or their source. An ended named attempt is not a new unstarted
Session, and its factual times never become new planned times automatically.

Edit shows each factual attempt under its named Session, or below the Session
configuration block for a generic attempt. Each row labels the actual start,
the end if stopped, active time (frozen on pause), and the runtime state.
`Elimina registrazione` asks for confirmation of a local removal intent;
**only Salva modifiche commits it** (approved 13 December 2026). The selected
attempt and its permitted pauses/runtime/owned dependent graph are deleted
inside the same transaction as the owning editor's other changes. Until Save,
an open attempt keeps running; committed deletion interrupts it without an
implicit Stop. A real main attempt cannot be deleted while any named real attempt (running,
paused or ended) or saved named Non svolta remains. First explicitly prepare the secondary removals, then the main; the Save
deletes children first and no implicit real-child cascade occurs.
This rule applies in both Activity Edit and the recording editor and is enforced
inside the owner-scoped PostgreSQL deletion capability (forward revision 195).
The UI disables the main deletion and explains the prerequisite; a stale client
or direct API call receives HTTP 409 `temporal.activity_session.children_recorded`.
Explicit reopening/deletion of a main Non svolta retains the already-confirmed
inherited absence cascade; whole Activity/series deletion remains a distinct operation.
Ownership and the complete impact fingerprint are checked inside
the transaction. If the fact has changed, the operation refuses and the UI
reloads; unrelated attempts survive. Removing the last blocking attempt
unlocks planning if the remaining attempts are all concluded named Sessions;
only removing *all* attempts unlocks generic capture. Card drag without any
attempt again uses the ordinary movement path.

Removing a named internal Session without real attempts remains a draft
operation applied on Save. A named Session with attempts cannot be removed
with its configuration X until its individual factual attempts are explicitly
deleted. Confirmed removals remain local until Save; cancelling Edit discards
both configuration drafts and staged factual removals. A failed owning Save
rolls back all its changes, including every selected deletion. An owner-scoped
whole-request receipt prevents a lost-response retry from deleting newer facts.

Deleting a non-recurring Activity is a hard cascade after one confirmation:
Activity, Objectives, Schedule and intervals, reminders, named Session
configuration and every real Session are deleted. Dante does not retain an
archive/tombstone for this product action.

Deleting an Activity that belongs to a recurring Routine first asks for a
scope:

| Choice | Effect |
| --- | --- |
| **Solo questa istanza** | Delete that materialized Activity and all of its Objectives, Schedule/intervalli, reminders, Session configuration and real Sessions. Persist the occurrence as skipped so the Routine cannot recreate the deleted Activity. Other instances and the Routine remain intact. |
| **Tutta la serie** | Delete the Routine/recurrence source, every materialized and future instance, and for every materialized Activity all Objectives, Schedule/intervalli, reminders, Session configuration and real Sessions. Nothing of the series remains. |
| **Annulla** | Delete nothing. |

Both deletion paths are one atomic operation. A partial series deletion or a
deleted occurrence that later rematerializes is invalid.

Moving an Activity removes its unstarted rows from the Session Panel when the current interval no longer makes them available. With no historical main Play, they appear in **Da verificare** when the current accepted plan has ended; moving the plan into the future clears only that time-derived review. A **real stopped main Session** independently requires review of never-started internal Sessions even before the planned end, and a later plan movement cannot erase that accepted Stop fact. Retained open/paused rows remain in the panel and completed rows remain historical.


## Event parity — deletion, recurrence scope and scheduling

**Accepted product extension (2026-10-15):** The same intent, scope, atomicity,
history-versus-plan, ownership, and no-silent-regeneration rules apply to
**Events**, with Event-owned data instead of Activity-only Session configuration.
An Event remains occurrence-centred: an individual recurring Event instance is
an Occurrence, not a new unrelated Event source.

- **One-off Event / non-recurring Activity:** one explicit hard-delete confirmation
  removes the owned object and its complete owned graph. Event graph includes
  agenda/profile, Schedule and Reminder, Objectives, participation and attendance
  records, Actual/Outcome/Confirmation/reconciliation and any other records
  canonically owned by that Event; Activity graph includes its corresponding
  Activity-specific members and real Session attempts. Never traverse into
  independently owned people, Life Areas, or other subjects.
- **Solo questa istanza:** delete only the selected recurring Event Occurrence's
  owned instance graph, including its Schedule, reminders, participation/attendance
  and factual records specifically owned by that instance; retain the shared
  source Event and all sibling Occurrences. Record a durable technical exclusion
  (e.g. an Occurrence skip) so future materialization cannot recreate the
  deleted instance. For recurring Activity the equivalent action deletes the
  selected Activity's full owned graph, keeping only the technical exclusion.
- **Tutta la serie:** atomically delete the recurring Event source, recurrence,
  every existing/materialized Occurrence and its owned graph, and eliminate all
  future generation. The Activity equivalent deletes its Routine/recurrence
  source, every materialized Activity instance and each owned graph.
  A partial deletion, surviving generated future instance or orphan is invalid.
- **Annulla:** no changes. Every hard-delete action is irreversible in product
  terms: there is no historical archive or Undo for deleted truth.
- **Rimuovi dalla Timeline / sposta:** change only the accepted temporal
  placement, with coordinated preview/confirmation and guarded plan Undo.
  Do **not** hard-delete the Event/Activity or erase actual attendance/results.
  An Event whose placement is withdrawn remains the same expected Event,
  possibly postponed/unplaced, with its original expectation reconstructible.
- **Ricorrenze, modifiche:** preserve stable instance identity, distinguish
  `Solo questa` from `Questa e le prossime` for edits when those are supported,
  and never silently apply a single-instance change to a series.
  For **hard deletion** the choices remain exactly `Solo questa istanza`,
  `Tutta la serie` and `Annulla`.

Deletion must be a **single owner-scoped serializable transaction** with a
current source/instance revision and impacted-history fingerprint, locks
against concurrent checkpoint/materialization, and all-or-nothing graph
removal. Externally owned/shared references must fail closed instead of
causing cross-owner data deletion. The API and UI may offer the action only
after the database provides this guarantee. Passage of time and scheduling
changes do not manufacture Actual, Outcome, attendance or Confirmation.

**Implementation/evidence status:** the scoped deletion and Timeline operations
are present as an integration candidate through `_158`; this does not prove
their PostgreSQL/API/Web/browser acceptance or a same-SHA full gate. Do not
apply the destructive operations to real data until those checks pass.

## Review queue

When every current Activity interval has ended, **Da verificare** projects "non registrata" for the main Session and any named Sessions without a real attempt. Once the main Activity Session is started, these notices are **suspended while the main is open (running or paused)**. When the main is explicitly stopped, the main itself must **never** be called unstarted again, but each named Session that was never started enters Da verificare. A real main Stop triggers this review even if the Activity's current plan end is still in the future. An attempted named Session must never be called "non registrata". This does not claim that any child happened or completed and does not change the accepted planning structure or execution facts.

For an Activity with planned internal Sessions but **no main live capability**, unattempted named Sessions remain projected in Da verificare after the current Activity plan expires. Explicit resolution of unperformed Sessions is available through the recording editor described below; the direct Da verificare entry point now opens that same shared editor. A record-only Activity has no generic Play row and follows its separate Reality review policy. Time-derived visibility follows the current plan. These queue entries are not completion, failure, Actual, Outcome or Confirmation: recording, replanning or resolution are separate follow-up workflows. A saved explicit non-performance excludes its target from unresolved Session review; reopening that declaration and saving without timing makes it unresolved again only under the existing admission conditions. Neither opening the editor nor saving another target resolves it implicitly. Main non-performance resolves its named cascade; unrelated Objectives/results keep their own review rules.

## Esiti «Non svolta»

Per una Sessione principale mai registrata il pannello propone Registra / Non svolta.
Registra apre gli stessi intervalli esistenti. Non svolta comprende a cascata tutte
le Sessioni interne; non crea timing o Sessioni di durata zero. Non può sostituire
esecuzioni già esistenti, comprese quelle ancora aperte. La card rimane nella
collocazione pianificata e indica «Sessione attività: non svolta» senza Play.
Con principale disabilitata ogni Sessione interna ha la propria scelta iniziale.
Le esecuzioni già registrate conservano presentazione e correzione esistenti.

Le secondarie senza risposta appartengono a Sessioni non registrate; quelle
marcate esplicitamente appartengono a Sessioni non svolte. Il salvataggio non
converte più le secondarie intatte in mancati svolgimenti. Aprire il pannello,
scegliere Registra o spostare una scelta fra le sezioni non persiste niente fino a Salva.
Il salvataggio resta atomico e la rilettura canonica deve confermare gli esiti.
Le dichiarazioni salvate sospendono i comandi live fino alla loro riapertura esplicita.

## Correzione della registrazione «Non svolta»

Le secondarie con mancato svolgimento esplicito sono in **Sessioni non svolte**; quelle senza risposta sono **Sessioni non registrate**. Non svolta è una
registrazione esplicita: in Modifica mostra il proprio record e il comando
Elimina registrazione con conferma, come le altre registrazioni. La principale
non svolta blocca orari/intervalli; qualunque registrazione blocca il cambio della
configurazione principale; una secondaria non svolta protegge la sua rimozione,
con la stessa distinzione già applicata ai tentativi conclusi delle secondarie.

Nel pannello delle registrazioni Correggi riapre la scelta Registra / Non svolta.
Salvare dalla scelta iniziale ritira l'esito corrente e lascia la Sessione da
verificare secondo le regole esistenti. Registra consente invece un nuovo timing
fattuale. Riaprire la principale riapre anche tutte le secondarie della cascata.
Le secondarie riaperte singolarmente non tornano automaticamente non svolte al
salvataggio, finché non viene scelta nuovamente quell'opzione. Prima di salvare,
chiudere il pannello conserva l'esito persistente precedente.

Riapertura, nuovi esiti e timing condividono una transazione SERIALIZABLE. Una
ricevuta immutabile conserva gli esiti prima e dopo e impedisce che una ripetizione
della stessa richiesta riapra una dichiarazione successiva. Nessun timing reale
viene cancellato correggendo un esito di mancato svolgimento.

Il flusso UI corrente, le differenze fra Annulla locale e chiusura del pannello,
la struttura delle secondarie e i confini ancora aperti sono nel
[riferimento dell'editor delle registrazioni](../../frontend/home/timeline-session-recording-editor.md).
Annulla/X prima di Salva non modificano dichiarazioni o timing persistenti.
La registrazione del mancato svolgimento risolve la verifica della Sessione,
non completa l'Attività né i suoi Obiettivi.

La chiusura dell’editor delle registrazioni non modifica le Sessioni non
registrate. Salva registra esclusivamente timing ed esiti selezionati: nessuna
assenza viene dedotta dalle righe lasciate intatte. Eliminare una registrazione
qui e in Modifica prepara una rimozione locale: Salva modifiche applica il
comando definitivo insieme alle altre modifiche, Annulla/X scarta anche quella
rimozione. Il popup non produce scritture; un errore del gruppo non lascia
cancellazioni parziali.

La coda raggruppa le verifiche in una card per Attività e separa Sessioni non
registrate da esiti Non svolta già registrati. Registra e il click sulla card
aprono l’editor condiviso; Non svolta registra subito soltanto la destinazione
esplicita secondo le regole canoniche, con cascata sulla principale e rilettura.
Uno Stop reale rende le secondarie non registrate verificabili anche prima della
fine del piano. Le altre verifiche di Reality, Objective e riconciliazione restano
indipendenti. Nessuna lettura della coda crea Session, Actual o risultato.
