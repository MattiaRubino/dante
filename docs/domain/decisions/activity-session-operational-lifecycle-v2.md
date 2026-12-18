# Activity and Session operational lifecycle v2

**Status:** CURRENT / NORMATIVE
**Accepted:** 2026-10-14; consolidated current Session contract 2026-12-13
**Supersedes:** the timed-internal-Session availability and edit/delete rules in `activity-session-live-timeline-v1.md` and `activity-intervals-and-sessions-v2.md`.

This is the single current product contract for Activity Sessions: live capture,
retrospective recording, explicit non-performance, correction/deletion, planning
locks and the Session part of Da registrare. Read the rules below directly;
chronological amendments are not required to reconstruct the current behavior.
The broader Session concept remains in [Session](../concepts/session.md).
Frontend/API ownership is indexed in the existing
[recording editor reference](../../frontend/home/timeline-session-recording-editor.md).

Acceptance is separate from the contract. Exact-source execution evidence and
the pending test stages live in the existing
[workstream ledger](../../workstreams/timeline-temporal-operational-map.md).
The candidate is not protected-main integration or a full repository gate.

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
Session requiring review after main Stop shows `Da registrare` without a
synthetic Session history row.

Objectives with quantity or range targets label the configured threshold as
`Obiettivo …`; an unset assessment is not rendered as a Session warning beside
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

### Date bars for all-day and long intervals (current presentation clarified 2026-11-22)

Date-span schedules appear in a sticky lane before 00:00 on each covered day.
Exact intervals longer than 24 hours use the same lane with their planned
clock boundaries and `Su più giorni` precision. Up to two bars stay visible;
the `Mostra altri N` control expands the remaining bars inside the lane with
bounded scrolling. The later owner-approved compact bar contains kind/title/date
range, its appearance color and eligible main runtime controls; named Session,
Objective and Area textual detail belongs to the dedicated panels/Inspector,
not extra metadata counters on the bar. See the [current all-day presentation](../../product/temporal/inspector-presentation.md#10-fascia-tutto-il-giorno-contenitore-e-controllo-delle-sessioni-22-novembre)
for geometry and interaction. Clicking opens the existing Inspector, which
expresses date spans as `Tutto il giorno` and preserves the original planned
range even after an early Stop. This reconciles the October description with
the accepted November presentation without changing execution or persistence.

The bar stays at its planned date coordinates during Play/Pause. Only the
current-day segment exposes available Session controls. The generic Activity
Session's Stop ends its active internal Sessions and retires bar segments on
days after the actual Stop day; the Stop day and earlier segments remain.
Internal Session Stop alone does not retire bars. Neither action rewrites the
Schedule or deletes the factual Session history. An Event's date bar does not
gain an Activity Session.

## Availability and timer rules

### Recording targets, states and limits

The UI name «Sessione attività» means the optional generic main. A named
«Sessione» is an execution part configured on the Activity, identified by its
planned Schedule reference; that definition has no independent planned clock.
A real attempt has its own SessionRef and timing MaterialState. These identities
must not be merged. There is no real Session created just because a definition,
Activity interval or recurring instance exists. The Activity can configure up to
100 named parts; a recording supports up to 100 active intervals (99 gaps/pauses).
The batch admits at most 101 timing/outcome targets: main plus 100 named parts.
These are separate limits; neither is a limit of three visible Session rows.

| State of one target | Meaning | Permitted recording-editor action |
| --- | --- | --- |
| Non registrata | No real timing and no explicit Non svolta | Registra / Non svolta, subject to the main prerequisite. Passage of time alone is never Non svolta. |
| Timing drafted | Local proposal, no canonical Session yet | Edit/remove local active intervals, cancel choice, or Save. |
| Real attempt running/paused | Existing live execution with unknown end | Read its summary; use live Pause/Resume/Stop. Retrospective timing correction requires Stop first. Explicit deletion may be prepared separately. |
| Real attempt ended | Persisted timing and identity | Correggi the same attempt, or prepare its explicit deletion. No fresh Registra for the same recorded definition. |
| Non svolta drafted | Local declaration of absence | Cancel/change the local choice or Save; not a zero-duration Session. |
| Non svolta saved | Explicit canonical non-performance | Correggi/reopen or prepare deletion. Live controls remain suppressed until an explicit reopening is saved. |

A stopped attempt does not become startable because the plan moves, an editor
opens, or a correction is saved. Distinct live-attempt admission remains governed
by the Session-panel rules below. Session timing never confirms an Activity,
Actual, Reality, Objective or other result automatically. Events do not acquire
an Activity Session from these controls.

### Shared retrospective editor and presentation

Inspector exposes «Registrazioni delle Sessioni» when the Activity has main
capture, a configured named part, or existing real attempts. This availability
uses structural/attempt reads, not a successful editor-only fetch. Opening the
editor loads its own factual data; a failure stays visible there with retry.
The same editor opens from Da registrare. It manages the whole selected Activity;
opening it from one row does not silently prefill or persist that target.

The Activity title, modal header and footer remain fixed. Only the recording
body scrolls. Narrow screens stack time fields; date/time popups near the end
are brought into view within that region. The footer always offers **Annulla**
and **Salva modifiche**, disabled when there is no change to save. Save/X/Cancel
cannot interrupt an in-flight Save. No decorative divider is shown beneath an
unexpanded main choice or compact absence summary. Status is below its name;
saved times are below the interval label. Correggi/Annulla and Elimina stay
adjacent on the same interval, never in an unstable middle column.

| Visible section | Inclusion and actions |
| --- | --- |
| Registrations | Saved/drafted real main and named timing. With a main, its active intervals are parents and named active parts are nested under their assigned parent. Without a main, named parts are independent blocks. |
| Sessioni non registrate | Configured named targets with no real/drafted timing or explicit absence. Amber border; Registra / Non svolta per row. Registra assigns the first available main interval; + Registra sessione allows choosing another interval. |
| Sessioni non svolte | Only explicit local or saved absences, including the main's inherited cascade. Indented rows and tree connectors; saved declarations retain their correction action. |

Empty lower sections disappear entirely: no empty box, title or «Nessuna…».
A main without named parts never creates an empty named list. With the main at
its initial choice, named registration choices appear after Registra. Selecting
Non svolta moves only the explicit target to that section, except for the
explicit main cascade. Removing every drafted active part returns that named
target to Non registrate. Untouched targets remain unresolved after Save.
A live main without editable historical intervals cannot accept retrospective
child registration; use its live controls and Stop first.

### Factual intervals, parent containment and time input

Registra creates a concluded real attempt with start/end in the past. It never
starts/stops a live timer or changes configured Activity intervals. The main and
its named parts can be prepared together in one draft and saved atomically.
«Registra sessione» selects an already-configured named part, never creates a
new definition. «Nome · Riprendi» in another main interval adds an active part to
the same SessionRef/draft. Resuming a historically ended recording here is an
explicit correction, preserving identity and adding a timing MaterialState.

Each named active part must fit wholly inside an active main part. It cannot
occupy a main pause. Its own gap between parts includes the entire main pause.
Different named Sessions may overlap each other; active parts of the same
Session may not overlap. Without main capture there is no invented parent.
Saved paused time is derived from gaps between active parts; there is no separate
«+ Pausa» form. Active duration excludes those gaps, while elapsed duration
includes them. The progress bar distinguishes the two.

New manual parts have minute precision, minimum duration one minute and minimum
gap one minute. These minima do not retroactively rewrite uncorrected history.
Previous/next active parts, parent boundaries and the current instant constrain
new or explicitly corrected values. A configured Schedule is never the factual
upper/lower bound merely because it was planned there.

During typing, hour/minute fields remain editable without synchronous clamping,
unmounting a child or moving it between parents. On field confirmation (blur,
Enter or date selection), only the confirmed boundary may normalize within its
admissible range. Arrow-driven temporary inversion remains editable so the
other boundary can also be moved. Invalid final input cannot be saved.
Parent/child assignments stay stable throughout invalid intermediate drafts;
canonical saved data reconstructs them only after a successful Save.

Aggiungi intervallo proposes previous end + one minute and a past end within
now/parent limits. If no valid slot exists it creates an editable row with the
normal controls, tentative start and blank end. It never copies an overlapping
interval, splits/truncates the previous one, or adds an extra adjustment button.
If no positive minute fits, the end stays blank rather than preceding its start.
After explicit edits or time advancement the row can become valid.

Errors identify the responsible interval and clock. A future-bound failure
uses «Non puoi registrare nel futuro. Fine massima: …», including a blank or
normalized end caused by that bound. The pause/duration warning is used for
spacing or parent limits instead. It must not hide a future-time violation.
Other fields/rows are not rewritten to make a local proposal pass.

The editor receives the Timeline viewing IANA zone, falling back to device zone;
it does not provide another zone selector. It reuses the ordinary Dante date/time
controls, converts local values to instants and persists those instants.
A nonexistent DST wall time is refused. Repeated wall times require the
existing «Prima volta» / «Seconda volta» choice, preserved on correction.
Date rollover, all-day Activity plans and a different viewing zone do not change
factual duration or silently change Schedule coordinates.

### Save, correction, cancellation and conflicts

| Action | Canonical effect |
| --- | --- |
| Open, choose Registra/Non svolta, type, add/remove local intervals | None. These are drafts. |
| Correggi on ended timing | Draft revision of the same SessionRef; current timing is unchanged before Save. |
| Correggi on saved Non svolta, then Save with no replacement | Explicit reopening; the target becomes unresolved under current queue admission. |
| Correggi on saved Non svolta, choose Registra and Save | Reopen absence and write factual timing in one transaction. |
| Cancel one local choice/correction | Restore that row's saved state, keeping unrelated drafts. |
| Footer Annulla, X or Escape | If dirty, confirm discard; discard all local choices/corrections/deletions without changing facts. Continue editing keeps the complete draft. |
| Save accepted and canonically read back | Clear draft, notify Timeline/Inspector/rail and return to Home. |
| Invalid/stale/failed Save or incomplete readback | Keep editor open with inputs/error; no success claim. Retry of unchanged intent retains operation identities. |

Batch Save is one owner-scoped SERIALIZABLE transaction. Main writes precede
named writes. Coordinated main/child corrections are checked on their **final**
transaction state, so old bounds cannot reject a valid coordinated move; the
single-record compatibility command still enforces the final invariant.
Foreign ownership, obsolete timing revisions, invalid containment and immutable
Actual dependencies are refused. Correcting a consumed timing basis requires
explicitly resolving its owning Actual first. A refusal rolls back the complete
group, not merely the last row. Canonical readback must confirm every expected
receipt/outcome/removal before the UI clears the draft.

Confirmation of recording deletion is also only a local intent in both editors;
the deletion contract, child-first rule and Save receipt are specified under
[Editing, moving and deleting](#editing-moving-and-deleting). A running recording
staged for deletion keeps running until Save. Whole Activity/series hard deletion
and Objective-result deletion are separate operations, not this draft protocol.

### Live panel availability and directional controls

The Session panel uses the Activity interval, not an internal Session time:

- named rows become available `PREVIEW_LEAD` before a precise Activity interval and remain available until its end;
- an Activity without an exact interval does not receive an invented minute-level availability;
- starting from the Inspector makes the started row actionable immediately, even outside the current Activity interval;
- Stop removes that completed attempt from the panel; it never offers Play for that same attempt;
- unstarted review is suspended while the real main Session is open; after main Stop, only named Sessions without any real attempt appear in **Da registrare**, including if Stop precedes the planned end;
- explicitly starting the main Activity Session makes all its configured internal Session rows visible immediately, even hours before the five-minute preview or beyond the planned end. This never starts any internal Session automatically or changes the accepted Activity interval;
- pausing the main keeps its unstarted internal rows visible but not startable; resuming the main makes them startable again without auto-resuming any child;
- stopping an internal Session removes its completed attempt from the panel for the current main attempt, including outside the normal preview; a genuinely admissible new main attempt can make configured internal rows eligible again; a completed main is not restarted by a later planned interval;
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

Prepared deletions belong only to the selected Activity/instance. They cannot
be silently propagated through a wider recurring-series edit scope. Establishing
a **new** recurrence currently uses a separate command: the editor refuses to
combine that conversion with pending recording deletions and asks to save the
deletions first. This is a declared transaction boundary, not a partial Save.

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

Moving an Activity removes its unstarted rows from the Session Panel when the current interval no longer makes them available. With no historical main Play, they appear in **Da registrare** when the current accepted plan has ended; moving the plan into the future clears only that time-derived review. A **real stopped main Session** independently requires review of never-started internal Sessions even before the planned end, and a later plan movement cannot erase that accepted Stop fact. Retained open/paused rows remain in the panel and completed rows remain historical.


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

Da registrare is a read projection of the current plan and real facts, not a
second owner of Session truth. Technical reason `session_unstarted` means
**Non registrata**, never an automatically inferred Non svolta.

| Current situation | Session admission to Da registrare |
| --- | --- |
| No real main Stop; at least one current Activity interval has not ended | No time-derived Session review yet. Use all intervals, or the envelope when explicit intervals are absent. |
| Every current interval has ended; no real main attempt | Unrecorded enabled main and unrecorded configured named parts. |
| Main real attempt open, including paused | Suspend unstarted Session notices while the main is open. |
| Main explicitly stopped at an instant already reached | Unrecorded named parts immediately, even before planned end or without a plan. The main is recorded and never becomes unstarted. |
| Main capture disabled | Only unrecorded named parts after current-plan expiry; no invented generic main. |
| Target has any real attempt | Exclude it from unrecorded-target notices; other work belongs to its own surface. |
| Target has saved explicit Non svolta | Exclude it; main absence covers its named cascade. |
| Absence/deletion reopening saved | Re-evaluate the ordinary admission rules; reopening alone need not make a future Activity visible. |

Moving the current plan into the future clears a review caused only by time.
It cannot erase a real main Stop or make a recorded part unrecorded. A plan gap
is not the end of all remaining Activity intervals. A missing/malformed temporal
boundary does not fabricate a minute-level deadline. All-day expiry uses the
exclusive next civil midnight in the viewing zone, including DST days.

### One Activity card, hierarchy, actions, search and scrolling

The rail groups by Activity subject reference, never by title: one card for all
its unresolved Sessions and any other owner-specific checks. Title/symbol and
Area/element border color follow the ordinary card; accepted planned intervals
are below the title. All-day labels show inclusive civil date ranges converted
from the exclusive end; exact zoned times use resolved instants in the Timeline
viewing zone. A missing optional detail falls back to the review timestamp,
without inventing a planned clock.

Main first, then configured named order with indentation and tree connectors.
While the main is unrecorded, named Non svolta/Registra actions are disabled,
with the main prerequisite and absence cascade explained. Saving main timing
unlocks them; cancelling the main draft does not. Independent named parts have
no invented main prerequisite. Registra on a row, title/card click, or keyboard
Enter/Space opens the same whole-Activity editor as Inspector, in the same zone.
No route creates timing or an absence just by opening the editor.

**Quick Non svolta outside the editor is an immediate explicit Save**, distinct
from local editor choices. It uses the existing atomic batch/outcome command,
waits for canonical readback, then refreshes the queue. On a named part it
resolves that target only; pending siblings and other owner checks remain. On
the main it explicitly includes the named cascade. Busy guards stop double
submission. Error, conflict or incomplete readback keeps the pending row and
an error; unchanged retry preserves operation identity. Editor Save also keeps
untouched siblings pending. The editor remains mounted independently of its
opener card, so a refreshed/removed card cannot discard an unsaved draft.

Search is case-insensitive over Activity title and **all configured Session
names**, including recorded/resolved parts; the resulting card still shows its
remaining unresolved parts. Search text survives refresh and partial resolution.
Details load even for temporarily filtered-out cards. Superseded requests are
cancelled/ignored. A resolved target must not make its other pending siblings
vanish merely because it was the searched name. Cards leave only when no checks
remain, or the Activity no longer matches the filter/current queue.

Header, tabs and search stay fixed. Da registrare and Cronologia each have an
outer vertical card scroller bounded by the Timeline column; content cannot
extend Home height indefinitely. Each review card also has an independent
keyboard-reachable Session-list scroller, approximately three standard rows
visible (long names can increase row height). Both reserve scrollbar space so
bars do not cover text/buttons. This viewport limit never truncates the number
of configured or pending Sessions. Cronologia has paged past-plan cards and
opens Inspector; it does not assert execution and does not inherit Session-name
search, which is specific to Da registrare.

Focus/visibility, refresh, periodic reconciliation and Session/Timeline
invalidations reload canonical reads without clock-driven writes. The headings
«DA DANTE A TE» and «Realtà, verifiche e decisioni che aspettano una risposta.»
are absent; rail tabs use the established 14px/600 button text.

## Explicit non-performance and reopening

Non svolta is an explicit declaration, not a real Session of zero duration,
not failure inferred from missing input, and not Activity/Objective completion.
The main declaration is offered only without existing execution, includes all
its named parts, leaves planned card coordinates intact and suppresses main
Play. Independent named parts can be declared separately. A conflicting real
attempt, including a running one, cannot be overwritten by an absence.

Saved Non svolta protects the corresponding definition/capture configuration;
a main declaration also protects the planned clock/intervals. A named declaration
follows the same narrower planning policy as a concluded named attempt.
Activity Edit shows its record with the confirmed, staged deletion command.

Correggi in the recording editor reopens the initial choice locally. Save with
no replacement removes the explicit outcome; Save with timing records execution
instead, in the same transaction. Reopening main removes its inherited absence
cascade, never real timing. A separately reopened named part stays unresolved
until deliberately chosen again; saving another row does not reapply absence.
Cancel keeps all saved declarations. Outcome receipts preserve accepted before/
after evidence and prevent replay from clearing a newer declaration. The
whole-editor deletion receipt likewise returns its original accepted response.
No Session read or queue refresh manufactures Actual, Outcome or Objective facts.
