# B00 · Origine, commit e riattivazione

[Audit](b00.md) · [Scheda di consegna](cicli-automazioni.md#inventario) · [Classi e transazioni](../../architecture/ai/43-low-level-design/cicli-automazioni.md) · [Mappa di tutti i tipi di scrittura Temporal](../../architecture/ai/43-low-level-design/protezione-temporale.md)

<a id="stime-b10"></a>

## B10 · Dalle registrazioni alla valutazione

**E0.** [Home](../../../apps/backend/src/dante/modules/chat/preferences.py) usa ancora il proprietario B08 per target, data, settimana, sospensione e maschere per campo. Un’indicazione applicabile al turno prevale sul proprio campo. Un divieto esclude la fascia prima dello spareggio. Un fatto di esecuzione non scrive una preferenza.

**E1.** Il chiamante interno autorizzato identifica la coorte, la finestra civile già convertita in istanti, il metodo, il regime e le occasioni. Nel profilo corrente una Activity corrisponde a un’occasione. L’istante previsto colloca le occasioni prive di esecuzione. Il primo avvio effettivo colloca una registrazione. Il [lettore Temporal](../../../apps/backend/src/dante/modules/temporal/recording_evidence.py) esige l’appartenenza di tutte le attività. La sola presenza di parti nominate non certifica la chiusura della principale. Una dichiarazione sulla principale è un solo esito, anche se propagata. Unire intervalli sulla stessa persona dopo aver separato le pause. La mediana usa le singole occasioni complete, il tempo personale totale usa l’unione. I due aggregati rispondono a domande diverse.

Il [raccordo](../../../apps/backend/src/dante/modules/chat/adaptation.py) acquisisce nell’ordine il contesto dell’account e la radice Temporal. Una prova H10 completa con conteggio ammesso e insieme esatto consente di chiudere il denominatore. Per le sole registrazioni disponibili omettere il tasso. Ricontrollare nella transazione di consegna ambito, scadenza, generazione, insieme e versioni anche per un risultato vuoto. Un cambiamento impone di rileggere le finestre interessate. Nessuna cache durevole. La lettura corrente non ricostruisce da sola una proposta storica.

**E2.** Il [valutatore](../../../apps/backend/src/dante/modules/intelligence/application/choices.py) riceve una decisione, le alternative praticabili alla scelta e la [vista del server](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) con il riscontro tecnico della stessa pagina. Nessun segnale implicito di attenzione. Escludere copie, precompilazioni, scelte forzate, automatismi e opportunità cambiate. Risolvere le revisioni prima del conteggio. Le radici ritirate rimangono escluse. Applicare solo uno spareggio binario per gruppo equivalente e conservare l’ordine interno. Controllare le posizioni, il margine residuo togliendo un episodio e il confronto senza ciascun periodo. Il risultato scade entro la prima scadenza dei contributi o della politica.

**Rientro.** La revoca, la sospensione, la scadenza o la perdita di una prova impongono ordine neutro fra alternative tuttora autorizzate e valide. Se cambia il problema scartare anche l’anteprima. Una ripresa richiede una nuova lettura. Nessuna famiglia reale possiede qui una politica qualificata. Il [percorso settimanale](../../../apps/backend/src/dante/modules/chat/week.py) verifica di nuovo ogni alternativa e conserva l’ordine del proprietario. Non raccoglie esposizioni, non emette nuovi incarichi e non cambia un piano adottato. [Prove](registro.md#esito-b10).

<a id="ricerca-b09"></a>

## B09 · Ricerca privata e ricostruzione

[Home](../../../apps/backend/src/dante/modules/chat/context.py) consulta il [lettore registrato](../../../apps/backend/src/dante/modules/chat/retrieval.py) per candidati del ramo autorizzato. La [216](../../../apps/backend/migrations/versions/20261223_216_chat_search.py) indicizza soltanto dialoghi completati, senza contenuti operativi. Il testo resta in `chat_turn`. PostgreSQL mantiene la proiezione GIN nella transazione di origine. La ricerca letterale della libreria conserva la semantica di sottostringa, separata dalla ricerca di contesto.

Il piano lega bisogno, lavoro, titolare e conversazione. Gli identificativi strutturati richiedono corrispondenza intera. Le smentite hanno una ricerca separata dai termini positivi. Il compositore protegge le coppie necessarie e chiede chiarimento se manca spazio. Il controllo finale confronta i riferimenti selezionati e la versione del ramo, inclusi i turni fuori dalla finestra. La versione usa `xmin` solo per questo lavoro e non è un identificatore persistente. Il nuovo lettore non concede navigazione, estratti, faccette o conteggi.

**Fonti simulate.** Il [lettore H17](../../../apps/backend/src/dante/modules/intelligence/application/source_pages.py) lega le pagine a connessione, ambito, filtri, ordine, fotografia e politica. Scarta l’intera lettura se manca la pagina finale o cambia l’accesso. Distingue per elemento un’eco, una modifica indipendente e un’origine ignota. Nessuna di queste prove avvia un’automazione. Il [valutatore](../../../apps/backend/src/dante/modules/intelligence/application/evidence.py) riceve fatti già autorizzati e tipizzati. Un acquisto storico rimane tale anche dopo la vendita. L’esempio non introduce una nuova fonte di beni in Home.

**Cambio di generazione fisica.** A parità di definizione, usare `REINDEX INDEX CONCURRENTLY dante.ix_chat_dialogue_lexical` con ruolo di manutenzione fuori transazione. PostgreSQL costruisce la copia affiancata, recupera le scritture attraverso MVCC, convalida le tuple e commuta sotto lock. Verificare identità, definizione e flag `indisready`, `indisvalid` e `indislive` della nuova generazione, insieme al confronto delle revisioni visibili con la lettura canonica. Il numero di righe da solo è insufficiente. Se la costruzione fallisce conservare la fonte canonica e identificare eventuali indici invalidi prima della manutenzione. Nessun puntatore in memoria, messaggio asincrono o cache applicativa può riportare in uso un valore ritirato. Nessuna garanzia di cancellazione fisica immediata dei vecchi segmenti.

Una modifica del dizionario, del predicato o della normalizzazione richiede una nuova revisione e un confronto separato. Dopo un ripristino tenere il servizio isolato finché le revoche non sono riallineate. Non abilitare percorsi esterni, credenziali o scritture dai risultati. [Prova su PostgreSQL](../../../apps/backend/tests/integration/database/test_chat_retrieval.py).

<a id="memoria-b08"></a>

## B08 · Una sola decisione per campo

- [Chat](../../../apps/backend/src/dante/modules/chat/preferences.py) risolve il titolo in una sola attività corrente. La proposta lega attività, turno, revisione e fuso. Il seguito valido conferma la scelta. Una citazione o un precedente messaggio del sistema non la sostituiscono.
- [Impostazioni](../../../apps/web/src/features/access/ui/memory-settings.tsx) usano il [client](../../../apps/web/src/platform/api/web-memory-remote.ts) tramite lo [strato applicativo](../../../apps/web/src/features/access/application/memory.ts). Le richieste private passano da sessione interattiva e CSRF. Una pagina successiva ricontrolla titolare, posizione, revisione, generazione, settimana e fuso. Il cursore non dà accesso.
- [Proprietario](../../../apps/backend/src/dante/modules/memory/owner.py) serializza per account. La ricevuta distingue il riinvio dalla collisione di intenzioni. Confronta la revisione prima di mutare. Ogni modifica confermata avanza la generazione. [Risoluzione](../../../apps/backend/src/dante/modules/memory/rules.py) per attività, livello e proprietà alla data richiesta con i soli dati già conosciuti. La versione successiva prevale a decorrere dalla sua validità. Una sospensione esplicita blocca l’eredità.
- [Cancellazione chat](../../../apps/backend/src/dante/modules/chat/history.py) ritira riferimenti diretti e copie radicate nella chat nello stesso commit. [Provenienza](../../../apps/backend/src/dante/modules/memory/evidence.py) verifica per ogni sostegno titolare, finalità, valore, scadenza e legame fra conferma e atto. Un testo citato non fornisce un secondo riscontro. Il ritiro della scelta elimina tutte le versioni nel perimetro e i relativi sostegni. Restano ricevute tecniche.
- Dopo ripristino tenere il servizio isolato. Confrontare con una prova indipendente corrente dello stesso proprietario, stato COMMITTED, generazione, revisione e impronta delle relazioni. In assenza di prova o se la catena è incompleta, nessuna ricostruzione dell’indice delle fonti. La funzione locale non fornisce la custodia indipendente in esercizio. Ipotesi automatiche, ricerca esterna, stime e riuso a fini diversi restano esclusi.

<a id="privato-b07"></a>

## B07 · Domanda e avviso privato

| Ingresso | Decisione e potere | Effetto osservabile |
|---|---|---|
| USER_COMMAND nella Home | Solo lettura. Il servizio separa finestre, assenza, diniego e copertura incompleta. | Ricevuta del turno, cancellabile. Nessun movimento, chiamata esterna o attivazione per effetto del testo. |
| Conferma in [Notifiche → Monitoraggi](../../frontend/app-shell/notifications.md) | T1 richiede termini risolti, ultima testa, profilo, autorità e nuova assenza protetta. | Una sola presa in carico per clausola. Un replay legge la decisione già assunta. |
| CONTINUATION sullo slot | T2 assegna una presa. T3 ricontrolla identità, generazione, diritti, fonte, scadenza e fascia completa. | Una card storica al massimo, registrata insieme al riscontro. La verifica manuale successiva non la riscrive. |
| Controllo del titolare | T4 verifica revisione e usa solo il riferimento opaco della richiesta iniziale. | Nuovo termine sulla stessa griglia oppure stop. La rimozione della chat cancella la proiezione della lettura e lascia accessibile il mandato separato. |
| Apertura della singola scheda | Verifica titolare ed esposizione. Registra solo la prima apertura nella revisione 214. | Ricalcola il contatore. Elenco, cronologia e nuova verifica lasciano invariata la lettura. Nessuna nuova pubblicazione. |

[Prove di servizio](../../../apps/backend/tests/integration/database/test_private_watch.py) · [Stato](registro.md#centro-notifiche). Il profilo sintetico non apre canali di produzione. Nessuna regola viene risvegliata da una card.

<a id="scrittori-b06"></a>

## B06 · Scrittori e revisioni personali

[Protocollo](../../architecture/ai/43-low-level-design/protezione-temporale.md) · [Esito](registro.md#esito-b06) · [Mappa fisica](../../../apps/backend/migrations/versions/20261222_209_availability.py) · [Risoluzione dei titolari](../../../apps/backend/migrations/versions/20261222_210_availability_updates.py) · [Ciclo](../../../apps/backend/migrations/versions/20261222_211_availability_cycle.py).

La protezione comune è la riga della persona, inizializzata anche per calendari vuoti. Le funzioni SQL, i comandi applicativi e il DML diretto convergono sugli stessi fatti. Il proprietario è `dante_owner`. La funzione di invalidazione SECURITY DEFINER usa il percorso fisso pg_catalog, dante, pg_temp e non concede esecuzione diretta al runtime. Le modifiche a più righe nello stesso commit producono una sola revisione di base per persona. Appartenenza e politica di fuso hanno anche una revisione distinta. La transazione PostgreSQL identifica l’invalidazione derivata. La chiave nativa resta la causa del comando, anche su ripresa. Nessuna invalidazione emette un nuovo comando automatico.

| Percorso | Punto di serializzazione, effetto e rientro |
|---|---|
| Activity, Event, Schedule, spostamento, piano e annullamento | L’autore o il wrapper che apre la sessione mantiene il commit. Proposte senza occupazione escluse. Inserire, rimuovere o cambiare il corrente invalida nel commit del proprietario, compresi ritiro, undo, nuova durata e spostamento da altro giorno. Il lock nativo e il CAS restano richiesti. |
| Home, personal_plan, calendar_changes | Nel percorso serializzabile la proposta viene rivalutata. Si conserva il rifiuto della forma non rappresentabile. La guardia e la lettura Temporal precedono l’effetto locale. Per la sola disponibilità il compositore non riceve titoli. La lettura non autorizza il movimento. |
| Serie, conversione, extra, eccezione e revisione | La famiglia della regola e i payload risalgono alla sorgente. La preparazione della modifica prende il gate sorgente prima della guardia e conserva il CAS della serie. La coordinata materiale distinta dalla collocazione permette una ricerca per destinazione, anche quando il giorno della regola è diverso. |
| Materializzazione, correzione iniziale e recupero | La riparazione completa resta separata e serializzabile. Riservare due connessioni prima del gate transazionale di sorgente. Il figlio conferma checkpoint e barriera insieme. Il padre attende senza radice e poi verifica titolare, operazione, generazione, passo ed epoca. Le politiche usano savepoint sulla connessione del padre. Il commit finale include chiusura e revisione. Alla ripresa, stessa sorgente e chiave, prova di replay, nuova generazione. Se manca coerenza mantenere il blocco. |
| Session, Actual, vincoli e dipendenze | Le relazioni di esecuzione e i cambi delle politiche invalidano una decisione anche a orario costante. Le prove storiche restano del proprietario. Nessuna inferenza di Actual dalla fine della Session. |
| SQL, import, worker, manutenzione e percorsi inversi | Per le righe aggiornate il trigger segue OLD e NEW in ordine di persona. Per transazioni su più persone prenotare prima tutte le radici ordinate. Le scritture native preesistenti prive di decisione forte incontrano la guardia nel trigger, insieme al commit. Nessun importatore o job indipendente abilitato. Inibire le decisioni forti durante TRUNCATE, replica o interventi proprietario fuori protocollo. |
| Versioni compatibili | La 196 è usata come sorgente storica di upgrade. Il lettore protetto richiede l’intero schema 211 e l’inventario attivo. Prima della commutazione drenare i vecchi materializzatori su tutti i nodi, riconciliare il pregresso e impedire nuovi ingressi da build incompatibili. Non è una verifica delle installazioni remote. |

### Inventario della revisione 211

Dalle [schede](../../database/dictionary/README.md) per relazione. Fra parentesi i privilegi diretti di `dante_runtime`, anche se limitati a colonne. I indica inserimento, U aggiornamento e D cancellazione. Senza parentesi non c’è DML diretto di quel ruolo. Preservare anche i confini delle routine esistenti. La riga `seed` crea la radice. Le altre risolvono la persona dal campo indicato e dalla relazione intermedia.

| Campo | Percorso | Relazioni |
|---|---|---|
| `activity_ref` | `subject` | `activity_decomposition_policy_current_history`, `activity_decomposition_policy_state`, `activity_execution_policy_current_history`, `activity_execution_policy_state`, `activity_responsibility`, `activity_schedule_role`, `activity_session_not_performed` |
| `actual_material_state_ref` | `realization` | `actual_realization_session_basis` |
| `actual_ref` | `actual` | `actual_realization_current_history`, `actual_realization_state` |
| `constraint_ref` | `constraint` | `temporal_constraint_current_history`, `temporal_constraint_state` |
| `decomposition_ref` | `decomposition` | `activity_decomposition_current_history`, `activity_decomposition_state` |
| `dependency_ref` | `dependency` | `plan_dependency_current_history`, `plan_dependency_current_state`, `plan_dependency_state` |
| `event_ref` | `subject` | `event_agenda_current`, `event_expected_participation`, `event_recurrence_current_history` (IU), `event_recurrence_state` (I) |
| `material_state_ref` | `event` | `event_recurrence_boundary_state` (I), `event_recurrence_calendar_dst_policy`, `event_recurrence_calendar_month_day` (I), `event_recurrence_calendar_ordinal_weekday` (I), `event_recurrence_calendar_state` (I), `event_recurrence_calendar_wall_time` (I), `event_recurrence_calendar_weekday` (I), `event_recurrence_calendar_year_month_day` (I), `event_recurrence_cycle_position` (I), `event_recurrence_cyclic_state` (I), `event_recurrence_elapsed_anchor_source`, `event_recurrence_elapsed_state` (I), `event_recurrence_quota_state` (I) |
| `material_state_ref` | `placement` | `schedule_placement_absolute_state` (I), `schedule_placement_coarse_local_period_state`, `schedule_placement_date_state` (I), `schedule_placement_floating_local_state` (I), `schedule_placement_named_zone_state` (I) |
| `material_state_ref` | `realization` | `actual_realization_timing` |
| `material_state_ref` | `routine` | `routine_recurrence_boundary_state` (I), `routine_recurrence_calendar_dst_policy`, `routine_recurrence_calendar_month_day` (I), `routine_recurrence_calendar_ordinal_weekday` (I), `routine_recurrence_calendar_state` (I), `routine_recurrence_calendar_wall_time` (I), `routine_recurrence_calendar_weekday` (I), `routine_recurrence_calendar_year_month_day` (I), `routine_recurrence_cycle_position` (I), `routine_recurrence_cyclic_state` (I), `routine_recurrence_elapsed_anchor_source`, `routine_recurrence_elapsed_state` (I), `routine_recurrence_quota_state` (I) |
| `material_state_ref` | `rule` | `temporal_constraint_boundary_absolute_state`, `temporal_constraint_boundary_state`, `temporal_constraint_duration_state`, `temporal_constraint_window_absolute_state`, `temporal_constraint_window_state` |
| `material_state_ref` | `timing` | `session_timing_absolute` (I), `session_timing_elapsed` (I), `session_timing_pause` (I) |
| `occurrence_ref` | `subject` | `occurrence_generation_actual_anchor`, `occurrence_generation_calendar`, `occurrence_generation_cyclic`, `occurrence_generation_elapsed`, `occurrence_generation_quota` |
| `person_ref` | `seed` | `person` |
| `plan_ref` | `subject` | `plan_current_work_state`, `plan_dependency`, `plan_step`, `plan_step_in_state`, `plan_work_current_history`, `plan_work_state` |
| `routine_ref` | `subject` | `routine_recurrence_current_history` (IU), `routine_recurrence_state` (I) |
| `schedule_ref` | `schedule` | `schedule_movement_policy_current_history`, `schedule_movement_policy_state`, `schedule_placement_current_history` (IU), `schedule_placement_state` (I) |
| `self_person_ref` | `direct` | `account_application_context` (U), `activity_decomposition`, `activity_decomposition_policy`, `activity_execution_policy`, `activity_intention`, `activity_preference` (DI), `availability_cycle` (IU), `conditional_temporal_intent`, `event_expectation`, `event_occurrence_policy`, `event_recurring_seed`, `occurrence_exclusion`, `occurrence_profile_edit`, `occurrence_skip`, `open_recurrence_allowance`, `plan_intention`, `recurring_occurrence_supersession`, `recurring_structure_policy_revision`, `routine_intention`, `routine_occurrence_activity_instance`, `routine_occurrence_policy`, `schedule_placement_lock`, `temporal_objective`, `temporal_objective_definition_revision` |
| `session_ref` | `session` | `session_planned_schedule_link`, `session_timing_current_history` (IU), `session_timing_state` (I) |
| `source_native_ref` | `subject` | `occurrence_generation` |
| `subject_native_ref` | `subject` | `actual`, `schedule` (I), `session_execution_subject`, `temporal_constraint` |

## B05 · Consumo PostgreSQL

Una radice privata governa le verifiche di un solo mandato. [Regole di accesso e conservazione](../../database/dictionary/README.md#private-work). L’evento canonico del proprietario distingue una riconsegna da una causa equivalente. Il vincolo di occasione è per titolare, incarico, revisione e posizione. La pubblicazione è unica per incarico attraverso le revisioni. L’esame distinto è contato anche se rifiutato, il duplicato rilegge la decisione. Una ripresa riusa impegno e identità del controllo. La coda PostgreSQL rappresenta direttamente il seguito dovuto. Il pannello locale partecipa al commit, senza un secondo trasporto. Il profilo tra regole rimane chiuso. [Prove](registro.md#esito-b05).

## B04 · Controllo della partenza

Il [gateway](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) limita il trasporto al profilo Home esistente. Per la [prova dei rami](../../../apps/backend/src/dante/modules/intelligence/application/gateway.py) la radice condivide lo stesso tentativo con persona e progetto. Il rifiuto libera i posti ottenuti localmente e non trasferisce alcuna riserva. Solo il [ledger Home](../../../apps/backend/src/dante/modules/chat/ledger.py) può autorizzare il trasporto UAT. La riconciliazione non riapre il dialogo. [Evidenza locale](registro.md#esito-b04). Nessun produttore automatico attivato.

## B03 · Regia senza nuovi produttori

Nel [servizio Home](../../../apps/backend/src/dante/modules/chat/service.py) il tentativo ripetuto rilegge l’esito sotto il controllo del titolare. Una proposta linguistica non può formare una causa, una ricevuta, un ordine di pubblicazione o una conferma. [La decisione locale](../../../apps/backend/src/dante/modules/intelligence/application/automation.py) esige storia completa, ingresso e arco esatti, identità canonica e limiti sia iniziali sia correnti. Continuazione e controllo restano al proprietario. Il profilo effettivo è chiuso. Le [prove](registro.md#esito-b03) su configurazioni sintetiche non attestano persistenza, numero di card o consegne su worker reali.

<a id="letture-b02"></a>

## B02 · Recupero di una richiesta

La perdita della risposta abilita una lettura privata con sessione e CSRF correnti. [chatWindow](../../../apps/backend/src/dante/modules/chat/api.py) espone la capacità del server. [chatTurnOutcome](../../../apps/backend/src/dante/modules/chat/history.py) collega titolare, chat e request al turno con verifica di accesso anche alla restituzione. Nessuna nuova radice, presa, spesa o attestazione di lettura. Il [client](../../../apps/web/src/features/home/ui/ai-surface/remote.ts) riapre il ramo autorizzato per ottenere il testo. Un suggerimento di sincronizzazione invalida esclusivamente la vista ammessa. Una risposta tardiva non può riattivare una chat eliminata o un’altra sessione. [Prove](registro.md#esito-b02). La barriera dopo il ritiro delle ricevute è una dipendenza di B05.

<a id="letture-b01"></a>

## B01 · Facoltà Home

Per tutte le righe il titolare è l’account attivo della sessione interattiva. L’attore autenticato opera per la propria persona, unico soggetto e destinatario. Scopo `ask_dante`, superficie `home.private`. Il [controllo](../../../apps/backend/src/dante/modules/chat/access.py) confronta sessione, account e persona prima dell’uso e alla pubblicazione. La revisione 1 identifica questa [regola locale](../../../apps/backend/src/dante/modules/intelligence/application/private_read.py). La validità termina alla prima scadenza fra durata assoluta e inattività, senza estensione della decisione iniziale. Il rifiuto `chat.session` interrompe la transazione.

| Operazione e fonte | Uso e primo effetto interno | Limite |
|---|---|---|
| [Invio](../../../apps/backend/src/dante/modules/chat/service.py) · giornata, attività, eventi, disponibilità, sessioni o chiarimento | Il turno identifica l’uso. Il controllo precede `ask_day`. Il recupero tecnico e l’eventuale creazione della conversazione possono già essere avvenuti nella stessa transazione. | Nessun mandato di modifica o di invio al modello. Il turno può registrare la risposta dopo la seconda decisione. |
| Reinvio · ricevuta | Chat dell’account e richiesta individuano il turno dopo il recupero tecnico. Il servizio confronta la busta completa prima della restituzione. | Nessun nuovo lavoro. Per il chiamante interno privo di contesto resta il controllo di sessione. |
| [Finestra e ricerca](../../../apps/backend/src/dante/modules/chat/api.py) · cronologia e biblioteca | Identità di uso generata sul server. La finestra può eseguire `recover` dopo l’ammissione. La ricerca legge nel solo account corrente. | La pubblicazione è l’uscita transazionale del servizio. Resta distinta dalla visualizzazione effettiva. |

Prima della ricerca per ID `admit` verifica l’identità. Sotto il vincolo per account e conversazione, [resolve](../../../apps/backend/src/dante/modules/chat/origin.py) classifica il passo prima di `recover`, della creazione della chat e della riserva. La preparazione precedente del contesto legge un candidato nel solo account. La revisione viene ricontrollata. Un’identità di turno è distinta da quella del tentativo. Una ricevuta che riferisce un cambiamento già applicato può ricomparire senza una seconda esecuzione.

| Operazione | Origine, prove e primo punto di modifica o costo | Proprietario del rifiuto |
|---|---|---|
| Simulazione o proposta | Gesto autenticato, oggetto e versione nel ramo attivo. Il turno può registrare l’anteprima. La simulazione non conserva una proposta applicabile. | Azioni, gruppo o piano settimanale. |
| Conferma e applicazione | Prosecuzione del turno concluso nel ramo corrente. Verifica della proposta, sessione, versione, stato, fuso e condizioni native prima di applicare. | Il dominio può rifiutare ancora. Una conferma testuale isolata non concede l’effetto. |
| Correzione di una preferenza pendente | Collegamento al turno e alla stessa attività e allo stesso tipo di validità. Nuova revisione della proposta. La sostituzione del dato esige una conferma distinta. | Preferenze. Pausa e oblio agiscono solo nel perimetro personale già supportato. |
| Inversione e controlli chat | L’inversione riguarda l’operazione applicata. `chatChange` verifica account, sessione e testa o revisione prima di confermare la transazione. Stop richiede autonomamente il turno attivo e una sessione valida. | Azioni sul dominio, cronologia sui controlli. |
| Conversazione e interpretazione | La riserva precede il tentativo. Il ledger confronta lavoro, sessione, ambito e rotte con la base ammessa. Una risposta tardiva può aggiornare i costi senza pubblicazione. L’interpretazione può solo proporre. | Servizio, ledger e adattatore prima del trasporto. |

[Prove e dipendenze](registro.md#esito-b01). Il collegamento locale usa turno, predecessore, stato e versione. La radice condivisa fra ingressi, la generazione durevole e la presa autonoma restano nei blocchi indicati sotto.

## Inventario iniziale B00

Le classi sono assegnazioni di progetto. Oggi i percorsi non attestano una radice comune. Una scrittura nel dominio può produrre un fatto leggibile e rendere dovuta una verifica già ammessa. Nessuna di queste condizioni permette da sola di iniziare un altro lavoro. Le chiavi dopo la freccia indicano ciò che va garantito. Per i nomi brevi usare i [moduli e le prove proprietarie](componenti.md). Le prove indicate sono punti di ispezione, con esecuzione rinviata.

**Fotografia comune a tutte le righe.** Candidato `d4ccaf605`, specifica `f602a8008`. Nessuna revisione attiva di una politica di espansione fra regole individuata in questo percorso. La revisione `home-bilingual-5` definita in [planner](../../../apps/backend/src/dante/modules/chat/planner.py) viene registrata sul singolo tentativo in [ledger](../../../apps/backend/src/dante/modules/chat/ledger.py). Riguarda la selezione Home e non attesta la politica di espansione. Espansione non qualificata e da mantenere esclusa. Profilo iniziale H05 con insieme di archi vuoto, senza richiedere un grafo fisico generale. Per ogni riga il primo punto scoperto è il controllo indicato nella colonna del rischio. Le prove proprietarie esistenti riguardano il comportamento locale. Per le funzionalità mancanti i confini di prova sono futuri.

## Ingressi, chiamate e uscite

| Produttore → consumatore | Classe e identità | Decisione e commit | Ritorno temuto, controllo mancante e blocco | Prova proprietaria |
|---|---|---|---|---|
| Home → chatSend → admit | USER_COMMAND per nuovo gesto verificato. Account e client_ref risolvono la chat. Turno individuato da chat_ref e request_ref, confronto dell’intera busta. | [api.send](../../../apps/backend/src/dante/modules/chat/api.py), commit di factory.begin dopo controllo sessione, account, testa e parent. | Risposta persa → seconda spesa. B01–02 attestare epoca e recuperare per request anche fuori finestra. | test_private_chat, chat-transport.test.ts, V01–05 |
| Variante, rigenerazione, citazione → selezione | Nuovo turno conversazionale. Una prosecuzione operativa richiede prova CONTINUATION del passo. Nessuna nuova facoltà dal solo source_ref. | [service.admit](../../../apps/backend/src/dante/modules/chat/service.py), confronto source, parent, quote, excerpt e revisione. | Una proposta ritrovata in altro ramo non riattiva il comando. B02–03 registrare versione vista e portata della rettifica. | test_history_pressure, test_dialogue_turn, home-chat.spec.ts |
| Conferma o correzione → azione nativa | CONTINUATION della proposta attestata oppure CONTROL per revoca. Un cambiamento sostanziale richiede nuova decisione. | [actions.handle](../../../apps/backend/src/dante/modules/chat/actions.py), verifica proposta, ramo, revisione, soggetto e stato. Salvataggi interni sotto la transazione di invio. | Cambiare il testo di conferma non crea una radice indipendente. B03 e B11 normalizzare conseguenza e identità della modifica. | test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement, V06–08 |
| Stop, read, delete, archivio → conversazione | CONTROL. Chat, testa o revisione secondo l’azione. Read del turno non attesta la lettura di una futura card. | [history.change](../../../apps/backend/src/dante/modules/chat/history.py), transazione chatChange. Stop agisce sul running corrente. Delete rimuove anche proposta e risultato conversazionali. | B02, B05, B08. Evitare sia ricomparsa da cache sia perdita di controllo di un mandato indipendente. | test_private_chat, home-chat.spec.ts, V28–30 |
| Regia → modello → regolazione | CONTINUATION con radice ammessa → intenzione di spesa e attempt. La prima esposizione di budget è la riserva in admit, il primo invio avviene dopo claim. | [ledger](../../../apps/backend/src/dante/modules/chat/ledger.py) registra tentativo prima della rete. [home.exchange](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) trasporta. settle verifica il riscontro in una transazione distinta. | B03–05. Controllo causa, classe dati e risorse prima di entrambe le soglie. Timeout → tenere esposizione. Callback duplicato non incrementa costo. | test_provider_accounting_and_restart, test_dialogue_lab, V22–24 e V36–40 |
| Window e sweep → recupero | CONTROL sul turno e sul tentativo. Nessuna radice per polling, retry o cambio di processo. | [read_chat](../../../apps/backend/src/dante/modules/chat/api.py) richiama recover. Anche il processo attivato dal [lifespan](../../../apps/backend/src/dante/bootstrap/lifespan.py) riconcilia stati interrotti. | B05. Distinguere presa obsoleta e tentativo forse partito. Un solo regolatore per generazione. Non rigiocare l’effetto. | test_provider_accounting_and_restart, V39–40 |
| Preferenza dichiarata → salvataggio, pausa, oblio | USER_COMMAND verificato, conferma CONTINUATION, sospensione CONTROL. Account, persona, attività, livello, campo e revisione. | [Percorso B08](#memoria-b08) | Bloccare conferme superate. Alla perdita della chat preservare solo scelte autonome e sostegni compatibili. | test_live_day_and_confirmed_memory_across_private_branches, test_personal_memory, V09–11 |
| Gateway → strumento → proprietario | NEW. CONTINUATION o DERIVED su nodo ammesso con operazione e versione. UNKNOWN se il modello inventa l’origine. | Nessun tool remoto Home. La futura esecuzione segue il registro e il commit del dominio, mai il parsing della risposta. | B03, B04, B05, B11. Fermare una richiesta ricorsiva prima della prima spesa e della prima mutazione. | test_effect_contracts come limite. Nuovi casi V31–40 |
| Comando H05 → incarico → card | NEW. USER_COMMAND sulla richiesta, CONTINUATION sullo slot dovuto. Unicità della card per incarico, senza generazione nella chiave della conseguenza. | T1 crea incarico e ricevuta su NO_WINDOW completo. T2 prende lo slot. T3 ricontrolla sotto guardia e registra card e riscontro insieme. T4 serializza stop o modifica. | B05–07. Un risveglio duplicato non apre una seconda osservazione. Termine esclusivo. Un buco osservativo resta tale. | AC05-01–20 e V45, nuove prove con connessioni distinte |
| Fonte o ritiro → indice, stima, consiglio | NEW. DERIVED dalla prova minima per campo. CONTROL per ritiro. Chiave comprensiva di versione della base e dipendenze. | B08–10, blocco sincrono del riuso prima del lavoro differito. Nuova generazione verificata prima dello scambio. | Sintesi → indice → sintesi non rafforza la prova. Conservare separatamente alternative presentate e decisioni libere. | AC09, AC10, AC11, V46 |
| Scadenza autonoma → iniziativa | NEW. SCHEDULE_OCCURRENCE solo da mandato valido e occorrenza nativa. Una prosecuzione H05 rimane sul lavoro esistente. | B12, decisione di contatto, novità e budget condiviso prima di pubblicare. | Due trigger dello stesso fatto, cambio di fuso o riavvio non rigenerano la conseguenza. Controllo e silenzio restano possibili. | AC14 e V25–27 |
| Connettore, evento o pagina → sincronizzazione | NEW. EXTERNAL_CHANGE solo con indipendenza positiva. DERIVED per eco correlato, UNKNOWN per resto ambiguo. | B13, separare cambiamento canonico, versione, cursore e prova di esito. Completare la pagina prima di avanzare il cursore secondo C17. | Non usare ID di trasporto o ritardo come prova di indipendenza. Correlare polling e callback, sospendere nuove uscite dubbie. | AC17 e V41–44 |
| Restore, manutenzione o importazione massiva → ripresa | CONTROL, oppure UNKNOWN se manca storia. Riferimento minimo, ambito, epoca, generazione e ultima avanzata provata. | B05, B06, B14. Prima di aprire le code isolare la copia, confrontare prove successive, ricostruire barriere e saldi. | Restore antecedente a una revoca, esecutore tardivo e reimportazione non generano una radice. Interdire l’ambito non ricostruibile. | AC24, AC26, V47–50. Le prove Recovery precedenti non coprono i nuovi obblighi. |

## Scrittori equivalenti

### Dall’effetto all’ingresso

- **Turno e costo.** Risalire da `chat_attempt.invocation_ref` a turno, chat e account. Verificare [claim e settle](../../../apps/backend/src/dante/modules/chat/ledger.py) anche se la risposta non viene pubblicata. `complete` confronta gli ID dei tentativi posseduti, la testa, lo stato, l’autorizzazione e le origini. Per l’estrazione risolve il risultato e richiama `actions.handle` senza trasferire al provider il diritto di eseguire. La guardia causale dovrà precedere sia la riserva in `admit` sia qualunque chiamata operativa. In caso di timeout conservare la parte esposta.
- **Stato senza nuovo invio.** `chatWindow` e `admit` possono già mutare turni pregressi tramite `recover`. `chatLibrary` non lo richiama. Lo sweep attende 30 secondi fra passaggi, seleziona fino a 100 turni creati da oltre 90 secondi con `SKIP LOCKED` e marca incerti i tentativi ancora in invio. Non rappresenta una presa per slot H05.
- **Preferenza.** Risalire da attività, persona, account e livello alla revisione confermata. [preference](../../../apps/backend/src/dante/modules/chat/preferences.py) rifiuta citazione, variante con source e testo multilinea sul percorso riconosciuto. La pausa può cambiare senza proposta. Anche la prima richiesta di salvataggio può aggiornare `memory_revision`. L’ispezione può cancellare record scaduti. La conferma valida sostituisce la riga del livello, l’oblio per attività cancella entrambi i livelli. Questi sono già punti di scrittura nella transazione di `send`.
- **Effetto nativo.** Risalire dall’operation_id del proprietario, impronta, bersaglio e revisione alla proposta e al comando. L’eventuale `timeline_action` si perde con la chat. Non rigenerare un comando dal testo né usare una richiesta di spostamento capace di applicare come simulazione. Una proposta nativa `pending_confirmation` richiede accettazione con identità propria. Se il seguito e2 è indivisibile, escludere il percorso finché il titolare del commit non lo garantisce. Una mossa inversa è un nuovo effetto.
- **Fatto rientrante.** Ricondurre il cambiamento alla fonte, operazione e generazione. Solo una prova positiva abilita una nuova radice indipendente. Una card H05 conclude un seguito ammesso. La stessa card indicizzata, riassunta o riletta non prova una nuova intenzione né una nuova scelta.

### Scritture del dominio

Le righe seguenti completano l’[inventario fisico con collegamenti alle righe di codice](../../architecture/ai/43-low-level-design/protezione-temporale.md). Il proprietario è Temporal, incluso quando l’adattatore Chat partecipa alla transazione dell’invio. Una mutazione manuale indipendente verificata è USER_COMMAND. Una mutazione prevista da un piano già autorizzato è CONTINUATION. Il fatto prodotto è DERIVED. La nuova verifica di disponibilità consuma il fatto senza riemettere il comando.

| Produttore e confine di commit | Identità e consumatore | Rischio da chiudere in B06 e B11 | Test da estendere quando pertinente |
|---|---|---|---|
| authoring_api, event, activity_replan_api e creazione composita | Intenzione o evento, collocazione, persona, intervallo origine e arrivo → occupazione | Un inserimento su fascia vuota non incontra righe preesistenti. Coprire tutte le radici toccate. | test_activity_constraint_atomic_authoring, test_activity_replan |
| schedule, placement_lock, schedule_move, plan_admission | Revisione materiale e chiave dell’operazione → agenda e proposta | Rimozione, annullamento, cambio lock e mossa concorrente possono alterare la necessità fuori finestra. | test_schedule_revision, test_schedule_unschedule_undo, test_governed_schedule_move, test_plan_admission |
| Chat, personal_plan, personal_changes, changes.commit | Chiave attuale UUIDv5 del turno e indice in changes.key → identità normalizzata per conseguenza, ricevuta e seguito | Il savepoint non è il commit finale. Una sola transazione per conseguenze indivisibili, inclusi obblighi accettati. | test_calendar_edits_verify_every_receipt, test_candidate_solver |
| recurring_authoring, recurring_conversion, recurring_series_edit | Serie, ambito e identità nativa di ogni istanza → revisione e anteprima | Spostamenti fra giorni, vecchie istanze e anteprime scadute. La revisione non crea un duplicato. | test_atomic_recurring_source_authoring, test_recurring_series_bounded_event_acceptance |
| occurrence, open_recurrence_allowance, occurrence_edit_scope, recurring_series_reconciliation, routine_occurrence_materialization | Occorrenza, eccezione e avanzamento → proiezioni di occupazione | Generazione, riparazione e conversione massiva non sono gesti indipendenti. Interdire esito completo se manca copertura. | test_occurrence_checkpoint, test_occurrence_schedule, test_routine_event_recurrence_authoring |
| session_runtime, session_recording_deletion, actual_runtime | Sessione e registrazione → basi di esecuzione e vincoli | Inizio, pausa, revisione retroattiva o ritiro cambiano la base anche senza muovere lo Schedule. | test_session_runtime, test_session_recording_editor |
| temporal_constraint, dipendenze, politiche e cambi di appartenenza | Soggetto, vincolo e revisione → fattibilità, perimetro e destinatario | Un vincolo ritirato può rendere disponibile un’alternativa a X fisso. Invalidare la base completa. | test_temporal_constraint_application, test_schedule_hard_constraint_guard |

**Condizione di attivazione.** La mappa dei percorsi applicativi non attesta la copertura di ogni transazione installata. In B06 ricontrollare anche privilegi, vecchie versioni ancora in servizio, routine SQL, job di manutenzione e percorsi in massa. Ordinare i lock per radice, verificare appartenenza, base ed epoca. Un produttore non riconciliato blocca la garanzia nel suo ambito. Per i passaggi fra regole, iniziare senza archi, ricontrollare politica fissata e corrente, applicare il vincolo più restrittivo senza azzerare il consumo. Un limite di profondità da solo non impedisce la moltiplicazione per rami paralleli.

<a id="conteggi"></a>

## V31–V50 · Registro delle differenze da osservare

Riferimenti ai [casi completi](../../architecture/ai/43-low-level-design/raccordi-casi.md#cicli) e alla [scheda del 44](cicli-automazioni.md#prove). I conteggi attesi riguardano ogni configurazione descritta nella singola variante. **NR** significa non rilevato, mai zero osservato. I dati di [B03](registro.md#esito-b03) distinguono decisioni pure da conteggi di esecuzione. Le altre misure restano aperte. La matrice specifica per ogni percorso quale confine dovrà produrre la misura. Gli archi di prova sono sintetici.

| Variante | Produttore → consumatore e prova mancante | Conteggio o condizione attesa | Osservato |
|---|---|---|---|
| V31 | Politica → validatore B03 | 0 revisioni cicliche attivate, anche con alias. | Respinte configurazioni con ciclo diretto, transitivo e alias. Nessun aggiornamento del profilo immutabile. Registro attivo NR. |
| V32 | Card → regia B05–07 | 1 card, 0 nuove invocazioni, lavori o effetti di rientro. | NR |
| V33 | Nodo B → A dopo riavvio B03–05 | 0 nuovi nodi A. Ricevuta RULE_REENTRY. | RULE_REENTRY con antenato ricostruito e alias. Riavvio e nodi persistiti NR. |
| V34 | A → B, C in B03 | 0 B e 1 C nel profilo sintetico ammesso, 0 entrambi nel profilo iniziale. | Decisioni pure su B e C, 0 e 1 ammesse nella fixture, 0 e 0 con il profilo chiuso. Uscite operative NR. |
| V35 | Conferma da UI e coda → comando B02, B11 | 0 radici aggiuntive per la conferma duplicata, 1 per il nuovo comando indipendente. | NR |
| V36 | B e C → D in PostgreSQL B05 | 1 prenotazione, 1 lavoro, 2 riferimenti allo stesso vincitore. | B05 · Due connessioni, 1 RESERVED, 1 LINKED, stesso controllo e riserva unica. |
| V37 | D ed E → ultimo posto o saldo B04–05 | 1 ammesso, 0 riserve orfane per ciascuna gara. | B04 · Due titolari PostgreSQL, 1 ammissione e 0 riserve orfane. B05 · 1 riserva e 1 LIMIT sia per posto sia per unità. Tre controlli totali su tre prenotazioni. Nessun residuo orfano. |
| V38 | Regia → capacità B03–05 | Massimo ammesso a parità di facoltà, 0 partenze eccedenti ogni dimensione. | Nove dimensioni al limite ammesse, nove primi eccessi respinti. Termine esclusivo. B04 · Un ramo ammesso su fixture. Rami vietati senza impegno, duplicato respinto. Partenze distribuite NR. B05 · Scadenze e due massimi concorrenti su PostgreSQL. Restano gli archi di B11 e le prove integrate B14. |
| V39 | Commit → uscita B05 | Stessa chiave dopo rollback certo, 1 uscita a commit confermato, 0 nuove nell’incertezza. | B05 · Rollback prima del commit, rilettura della stessa chiave e 0 doppie pubblicazioni. Consegna esterna NR. |
| V40 | Gateway → contabilità B04–05 | 1 debito incerto, 1 regolamento per due ricevute uguali, 0 invii sostitutivi. | B04 · PostgreSQL con trasporto sostituito, 1 debito incerto e 1 regolamento su 2 ricevute, 0 reinvii. B05 · Tentativo ignoto del giorno precedente, due sessioni e movimento finale unico. Nessuna rigenerazione. |
| V41 | Due notifiche → fonte B13 | 1 fatto canonico, 0 radici aggiunte. | NR |
| V42 | Versione opaca → riconciliazione B13 | 0 successi dedotti, 0 regole o tentativi autonomi. | NR |
| V43 | Eco vecchia → risorsa B13 | 0 regressioni di versione, 0 attraversamenti verso altra connessione. | NR |
| V44 | Pagina mista → cursore B13 | Al massimo 1 radice per fatto indipendente separabile, 0 per versione indivisibile incerta. Preservare la rilettura. | NR |
| V45 | Modifica → due osservatori B06–07 | 1 card valida, 0 con stop vincente o al termine, 0 nuovi incarichi. | [B07 · servizio e superficie](registro.md#centro-notifiche) |
| V46 | Suggerimento → indice → stima B08–10 | 0 conferme, rafforzamenti o iniziative dalla copia. | NR |
| V47 | Sorgente → ammissione B04, B12 | Copie accorpate, 1 controllo di rientro, 0 effetti del controllo. Stop disponibile. | NR |
| V48 | Vecchio worker → riscontro e diagnosi B05 | Solo fatto ammesso, 0 discendenti, contatti o rinnovi. | NR |
| V49 | Ripristino incompleto → riapertura B05, B14 | 0 radici e nessuna ricostruzione arbitraria di capienza. Percorso isolato. | B05 · Copia anteriore a stop e pubblicazione isolata, 0 prese e 0 pubblicazioni. Contatori incoerenti bloccano l’avvio. Ritiro dello storico distribuito NR. |
| V50 | Cambio di versione → e1 ed e2 B11, B14 | Conservare e1, completare e2 una volta se ammesso e dovuto, 0 uscite e2 se revocato, 0 nuove espansioni. | NR |
