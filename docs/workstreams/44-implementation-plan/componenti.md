# B00 · Componenti, dipendenze e decisioni di transizione

**Mappa trasversale dei componenti personali.** Per il raccordo fra Home, Memory e Temporal vedere [47.7](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md). Verificare separatamente il comando ricorrente, il lettore per serie, la vista per argomento, il recupero da una chat diversa e la proiezione ammessa al modello. La presenza di un lettore per attività o di un totale mensile non attesta l’intero percorso.

[Handoff](b00.md) · [File per gruppo](inventario.md) · [Contratti per profilo](contratti-b00.md) · [Cicli](produttori.md) · [Ordine e commutazione](transizione.md)

## Completamento integrato · [stato e prove](registro.md#completamento)

**Percorsi di Home e limiti del [riesame](registro.md#riesame-regia).** Il [servizio chat](../../../apps/backend/src/dante/modules/chat/service.py) lega ramo e revisione ai segmenti del turno nuovo dopo il blocco della conversazione. La disponibilità passa dal risolutore nativo, lo spostamento dal controllo dell’occorrenza in Temporal e le preferenze dal proprietario Memory. Per una parafrasi idonea di calendario il [controllo del titolo](../../../apps/backend/src/dante/modules/intelligence/application/timeline_intent.py) verifica l’operazione e l’intera denominazione sul testo con segnaposto. Solo anteprima. La [proiezione](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) dei tre [profili strutturati](../../architecture/ai/43-low-level-design/regia-modelli.md#profili) passa dal [gateway](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) solo con abilitazione esplicita per composizione in UAT. La [consegna](../../../apps/backend/src/dante/modules/chat/interpretation.py) rilegge la fonte dopo la risposta e passa al titolare solo la richiesta verificata. Per la memoria, [adozione e controllo](../../../apps/backend/src/dante/modules/memory/owner.py) nella stessa transazione dell’esito. [Copertura e limiti](registro.md#regia-profili).

[Blocco A · relazioni fra preferenze](registro.md#regia-eccezioni). `interpretation_routes.py` ricostruisce la vista e verifica l’assegnazione delle parti e la direzione dell’eccezione. `interpretation_profiles.py` identifica il validatore comune ad adattatore, composizione e gateway. `chat/planner.py` usa `select_current_projection` per l’interprete. La selezione della cronologia rimane nel dialogo. `chat/interpretation.py` verifica il testo mascherato prima dell’invio e alla consegna. Per l’adozione, Memory ricostruisce dal turno autorizzato l’ambito di ciascuna dimensione.

[Blocco A · validità per dimensione](registro.md#regia-validita). `intelligence/application/preference_language.py` condivide forme lessicali di data, ordine ed eccezione. `interpretation_routes.py` conserva la posizione e distingue validità singola ed eccezione. `memory/admission.py` verifica i valori, risolve decorrenza e termine e separa la richiesta autonoma di agenda. `memory/claims.py` lega ogni quantità e fascia alla propria proposizione. `chat/preferences.py` presenta i campi per livello.

[Blocco A · interpretazione personale](registro.md#regia-significato). `memory/habit_language.py` individua i ruoli e le posizioni. `memory/habits.py` controlla dichiarazioni, interrogazioni, ricorrenza, compatibilità e duplicati del turno. La rilettura presso il proprietario usa la stessa classificazione sul testo originale. `statement_v1` resta riservata alla conversione dei riferimenti storici.

[Blocco A · vincolo della risposta](registro.md#regia-risposta). `interpretation_routes.Projection.expose` produce il pacchetto e la vista dello stesso tentativo. `chat/ledger.py` verifica il piano prima dell’invio. `adapters/outbound/model/home.py` separa stato terminale, consumo e testo utilizzabile. `chat/interpretation.py` riscontra la fonte corrente e la vista conservata prima della consegna. Per l’origine esterna controllare anche `turn_policy.home_plan`, `partition` e l’ammissione delle dichiarazioni personali.

[Blocco A · modalità di avviso](registro.md#regia-modalita). `turn_policy.calendar_clauses` riconosce le clausole mantenendo i riferimenti al turno. `interpretation_routes` usa gli stessi confini e maschera le alternative. `partition` conserva la lettura indipendente. `turn_results.compose` distingue condizione falsa, ritiro, accesso e domanda sulla modalità. In `chat/availability.py` il percorso senza mandato non emette un’offerta.

[Blocco A · validità settimanale](registro.md#regia-settimana). `preference_language.weekly_exceptions` descrive gli ordini ammessi per le due vie. `preference_parts` conserva le coordinate per l’interprete. `memory.admission` controlla la richiesta completa, il bersaglio e la validità locale. La scadenza resta di competenza della memoria.

[Blocco A · ordine di arrivo](registro.md#regia-ordine). `turn_results.reconcile` associa i tentativi alle prove. `compose` verifica la validità degli istanti anche a cavallo dei cambi d’ora. `chat.contracts.Interval` verifica l’ordine temporale. `chat.projection.interval_text` rappresenta gli estremi anche nelle proposte di serie.

[Blocco A · dipendenze e scadenza](registro.md#regia-dipendenze). `ClauseGraph.affected` visita i dipendenti mediante un indice per origine. `ordered` verifica prerequisiti interni ed esterni alle unità indivisibili. `PresentedView` normalizza la scadenza prima del confronto fra vista e ricevuta.

[Blocco A · garanzie del contesto](registro.md#regia-garanzie). G07 verifica ruoli e ambiti rispetto al testo di origine. G09 riconvalida bisogni, strategie e limiti. G08 controlla il profilo e consegna al trasporto gli stessi byte verificati. G26 distingue percorso, ritiro della revisione, riuso, prenotazione e misura senza acquisire il testo. La contabilità resta in `chat.ledger`.

[Blocco A · stato dei monitoraggi](registro.md#regia-incarichi). G06 e G07 separano una durata impossibile da una durata mancante. G20 e G25 condividono la definizione dell’incarico e dei comandi in `watches/mandates.py`. Il lettore `watches/receipts.py` ricostruisce le istruzioni da revisioni e dati nativi. Lo usano il recupero del comando, il pannello e la verifica prima della ripresa. G27 conserva la distinzione tra lettura e monitoraggio. G09 verifica separatamente l’esposizione della card.

[Blocco A · durate e domande di disponibilità](registro.md#regia-durate). G06 e G07 condividono `intelligence/application/availability_language.py` per ricavare i minuti dalle unità della fonte. `turn_policy.py` risolve il turno locale. `interpretation_routes.py` conserva legame, ordine, qualificatori e modalità interrogativa nel profilo mascherato. G08 verifica la composizione linguistica [Availability 12](registro.md#audit-locale-integrazione), con rendicontazione separata per i tentativi storici. Restano aperte le costruzioni fuori dal profilo.

[Blocco A · fasce e chiarimenti](registro.md#regia-finestre). G06 distingue il segnale di una richiesta incompleta dalla prova per autorizzare la lettura. G07 conserva separatamente i due estremi nel profilo mascherato. In Home, `chat/service.py` verifica il genitore e la revisione sotto blocco. `chat/availability.py` rilegge la ricevuta e ricostruisce la richiesta dal turno originale. `turn_policy.resume_availability` conserva la data e i vincoli, poi G21 rivaluta il calendario corrente. Nessuna ricerca fra conversazioni o dipendenza dalla memoria personale.

[Orari in lettere e ammissione](registro.md#orari-lettere). G06 e G07 risolvono la coppia di orari nella stessa grammatica per la lettura locale, la proiezione mascherata e il recupero mensile. `chat/monthly_language.py` riunisce in ordine le fasce trovate. `chat/interpretation.py` verifica la fonte vincolata al turno e riunisce la destinazione qualificata da G08, la busta e lo stato necessario per la consegna. G30 mantiene le impronte di Availability 9 per le sole ricevute storiche.

[Blocco A · ora civile](registro.md#regia-ora). Il servizio Home distingue il seguito di una lettura generica dalla risposta a un chiarimento di disponibilità. `chat/availability.pending_input` segue solo i genitori consecutivi con ricevuta pertinente. G06 conserva in ordine la fonte, la durata e l’eventuale rettifica di un estremo. La scelta sul termine appartiene alla parte di monitoraggio. G21 verifica gli istanti nella zona dell’agenda. Il pannello mantiene la conferma separata.

`memory/narrative.py` separa l’intenzione temporanea e le circostanze. `chat/personal.py` collega una richiesta relativa al tipo e al luogo dichiarati, poi verifica l’orario quando prepara la risposta. Il riconoscimento di un fatto del giorno non percorre l’ammissione delle abitudini.

`intelligence/application/preference_parts.py` individua componenti e rettifiche del turno P2. `interpretation_routes.py` oscura i valori e verifica la corrispondenza tra relazioni e fonte prima di ricomporre la richiesta. Ogni correzione ha un riferimento locale distinto e deve risalire alla dichiarazione iniziale. La stessa scomposizione è usata da memory.admission per la parte personale delle richieste miste. L’ammissione e l’adozione rimangono a carico del proprietario della conoscenza.

G17–18. Gli [orari abituali](../../../apps/backend/src/dante/modules/memory/habits.py) distinguono i sette giorni ricorrenti nelle nuove dichiarazioni. [Proiezione](../../../apps/backend/src/dante/modules/chat/personal.py), [profilo](../../frontend/app-shell/memory.md) e [persistenza](../../database/dictionary/tables/memory_habit.json) condividono la stessa condizione. Conservare il lettore storico per i puntatori fino alla versione 4.

G06–08. [Lettura per titolo](../../../apps/backend/src/dante/modules/chat/timeline_titles.py) e [confronto dei corsi](../../../apps/backend/src/dante/modules/chat/courses.py) condividono la verifica degli orari. Solo il confronto produce la vista operativa. [Chiarimento](../../../apps/backend/src/dante/modules/chat/clarification.py) recupera invece elenchi di testo sul ramo corrente. [Disponibilità](../../../apps/backend/src/dante/modules/intelligence/application/turn_policy.py) verifica gli intervalli e la durata conservando le ancore. La [prova PK02 e V06](registro.md#corso-e-autorita) separa l’interpretazione dalla facoltà di agire.

[Notifiche e Profilo in Chromium](registro.md#controlli-browser) usano i componenti dell’applicazione con trasporto controllato. Le conferme restano locali alla vista, la ricevuta e la revisione provengono dal titolare. [Navigazione nel Profilo](../../frontend/app-shell/memory.md).

G04, G23, G25 e G27. [Storia incompleta](registro.md#storia-spostamento). La [consultazione storica](../../../apps/backend/src/dante/modules/chat/history.py) confronta la prova di spostamento con la copia in sola lettura. L’accesso dipende dalla base corrente. [Temporal](../../../apps/backend/src/dante/modules/temporal/placement_read.py) sospende la lettura della posizione attuale su quella sessione. La [contabilità](../../../apps/backend/src/dante/modules/chat/billing.py) riconcilia soltanto l’addebito.

G04, G23 e G25. [Home](../../../apps/backend/src/dante/modules/chat/history.py) distingue la proposta storica dalla conferma della singola occorrenza. La ricevuta del titolare deve coincidere per turno, proposta e stato materiale. Una discordanza dà `uncertain`. Il riscontro non conferma, non pubblica e non segna la scheda come letta. [Invio](../../../apps/backend/src/dante/modules/chat/api.py) e [recupero](produttori.md#piano-b11) condividono la decisione di pubblicazione.

G04–05 e G17. [Il proprietario della memoria](../../../apps/backend/src/dante/modules/memory/owner.py) registra l’esito storico della modifica nella medesima transazione con la [220](../../database/dictionary/tables/memory_receipt.json). Il [trasporto](../../../apps/web/src/features/home/ui/ai-surface/remote.ts) permette la rilettura di Memoria anche dopo perdita della risposta. Le modifiche in preparazione conservano la revisione scelta.

G23 · [Piano settimanale](../../../apps/backend/src/dante/modules/chat/week.py). La [grammatica](../../../apps/backend/src/dante/modules/intelligence/application/week_intent.py) lega la condizione alla sola attività esistente. [Temporal](../../../apps/backend/src/dante/modules/temporal/week_solver.py) condivide il tempo di ricerca fra le due ipotesi. La conferma confronta anche i giorni non scelti e conserva gli intervalli mostrati. Per una singola istanza il piano conserva la [proposta di occorrenza](../../../apps/backend/src/dante/modules/chat/occurrence_move.py) dentro ogni alternativa che la sposta. Il comando Temporal e la ricevuta sono gli stessi della conferma diretta. La selezione riferita a una vista attestata resta aperta.

<a id="accettazione-b14"></a>

## Aggiornamento B14 · Confini della consegna

- G12–15, G30. La [risposta HTTP simulata di Gemini](../../../apps/backend/tests/unit/modules/intelligence/test_gemini_http_transport.py) restituisce anche i byte del contenuto. Nessun cambiamento a rotte, tentativi o trasporto reale.
- Access e Home. Le [impostazioni](../../../apps/web/src/features/access/ui/suggestion-settings.tsx) usano il [modulo applicativo](../../../apps/web/src/features/access/application/suggestions.ts) e l’[adattatore](../../../apps/web/src/platform/api/web-suggestions-remote.ts). I tipi del client rimangono al confine. La [prova di riautenticazione](../../../apps/web/e2e/auth/access-auth.spec.ts) attende la rotazione del cookie nella stessa sessione e verifica il ricaricamento senza esporre il valore.
- G23–25. [Creazione ricorrente](../../../apps/backend/src/dante/modules/temporal/recurring_authoring.py) e [Routine](../../../apps/backend/src/dante/modules/temporal/routine.py) acquisiscono la [radice di disponibilità](../../../apps/backend/src/dante/modules/temporal/availability_guard.py) prima dei lock nativi. Per la [modifica locale di un Evento](../../../apps/backend/src/dante/modules/temporal/occurrence_api.py) si acquisisce prima il lock della sorgente, poi la radice. Dopo `40001` o `40P01` si riesegue la transazione con la stessa richiesta e nuovi controlli, fino a tre tentativi totali. Le modifiche successive alla prova interrotta restano [da validare](registro.md#esito-b14).
- G24–27. La [scena PostgreSQL](../../../apps/backend/tests/integration/database/watch_support.py) permette la creazione di uno stato reale prima dell’upgrade. [V32, V46, V48 e V50](produttori.md#conteggi) distinguono dati osservati e ingressi simulati. Nessun nuovo formato, endpoint, client generato o processo di produzione. [Limiti per proprietario](copertura.md#limiti-b14).

<a id="integrazioni-b13"></a>

## Aggiornamento B13 · Confine delle integrazioni

- G12, G14 e G29. [Profili e disponibilità](../../../apps/backend/src/dante/modules/intelligence/application/connector_boundary.py), [contratti](../../../apps/backend/src/dante/modules/intelligence/contracts/connector.py) e [porta calendario](../../../apps/backend/src/dante/modules/intelligence/ports/connector.py). L’inventario predefinito è vuoto. Il profilo sintetico copre lettura delimitata, copia remota e modifica puntuale con riscontro distinto. [V18 e V19](registro.md#recupero-operazioni) aggiungono su attivazione esplicita due porte di prova separate per creazione e annullamento. Importazione nativa e indicizzazione rimangono escluse. Nessun canale del modello, login o server MCP acquisisce questi diritti.
- G03, G25 e G29. [Registro transazionale](../../../apps/backend/src/dante/modules/integrations/journal.py) e [Dictionary](../../database/dictionary/tables/connector_record.json). Il modulo di integrazione controlla epoca, storia, titolare, concessione, destinatario e scopo. Il dominio AI rimane privo di accesso SQL. [Vista](../../../apps/backend/src/dante/modules/integrations/mirror.py) e [sincronizzazione](../../../apps/backend/src/dante/modules/integrations/synchronization.py) possiedono il caricamento durevole. Il lettore limitato alla chiamata B09 rimane separato.
- G27 e G29. [Tentativi](../../../apps/backend/src/dante/modules/integrations/effects.py) distinti da copia, identità nativa e avvisi. [Rientro e quarantena](produttori.md#integrazioni-b13) · [prove e perimetro](registro.md#esito-b13). Nessuna regola installata da una modifica esterna.

## Aggiornamento B12 · Proattività e attenzione

- G28. [Contratto Home e account](../../frontend/home/suggestions.md). [Orientation](../../../apps/web/src/features/home/ui/orientation/suggestions.tsx), [impostazioni](../../../apps/web/src/features/access/ui/suggestion-settings.tsx) e [trasporto](../../../apps/web/src/platform/api/web-suggestions-remote.ts) usano `/api/v1/suggestions`. La campanella conserva le sue operazioni autonome. [Evidenza](registro.md#esito-b12).

- G03 e G28. [Arbitro](../../../apps/backend/src/dante/modules/intelligence/application/attention.py) per titolare, destinatario, causa indipendente, occasione canonica, utilità, quiete e budget. [Origini](../../../apps/backend/src/dante/modules/watches/opportunities.py) distinte per visita, riesame anticipato e scoperta. Lettori locali abilitati dall’host, nessun fornitore configurato per impostazione iniziale.
- G20, G26 e G27. [Visita e controlli](../../../apps/backend/src/dante/modules/watches/suggestions.py) con rilettura Temporal protetta. [Posti](../../../apps/backend/src/dante/modules/watches/attention_budget.py) riservati sulla stessa persona fra processi. [Schema 218](../../database/dictionary/tables/attention_entry.json) separato da H05 e B11. [Interfaccia server](../../../apps/backend/src/dante/modules/watches/api.py) e [client](../../../packages/api-client/src/index.ts). [Condizioni di esercizio e arresto](produttori.md#attenzione-b12).

## Aggiornamento B11 · Piano e comandi di dominio

- G03, G07 e G19. [Interpretazione](../../../apps/backend/src/dante/modules/intelligence/application/turn_policy.py) ricostruisce le clausole. [Home](../../../apps/backend/src/dante/modules/chat/actions.py) verifica la decisione sul turno. [Settimana](../../../apps/backend/src/dante/modules/chat/week.py) lega versione del metodo e revisione del calendario agli orari verificati. La conferma numerata dei piani resta distinta dai due pulsanti della singola occorrenza.
- G21–23. [Corso](../../../apps/backend/src/dante/modules/temporal/course_plan.py) separa generazione, minuti attivi e occupati e verifica. [Controfattuale](../../../apps/backend/src/dante/modules/temporal/week_solver.py) distingue calendario fermo, X fermo ed esclusione della destinazione. [Adozione](../../../apps/backend/src/dante/modules/chat/occurrence_move.py) rilegge la base personale e usa il servizio nativo componibile. Nessuna sostituzione di un protocollo Temporal pendente con un’accettazione diretta.
- G25, G27. [Ricevuta e seguito](../../../apps/backend/src/dante/modules/chat/move_receipt.py) sulla [217](../../database/dictionary/tables/plan_move_receipt.json). [Notifiche](../../../apps/backend/src/dante/modules/watches/api.py) riprende la sola pubblicazione richiesta. [Prove](registro.md#esito-b11) e [rientro](produttori.md#piano-b11).

## Aggiornamento B10 · Stime e adattamento

- G19. [Temporal](../../../apps/backend/src/dante/modules/temporal/recording_evidence.py) legge identità, versioni, tentativi e pause. [Home](../../../apps/backend/src/dante/modules/chat/adaptation.py) ricontrolla permessi, revisione personale e popolazione. [E0/E1](../../../apps/backend/src/dante/modules/intelligence/application/estimates.py) separa dichiarazioni e consuntivo. [Preferenze](../../../apps/backend/src/dante/modules/chat/preferences.py) conserva la risoluzione di B08.
- G19. [Criteri](../../../apps/backend/src/dante/modules/intelligence/application/criteria.py), [episodi e spareggio](../../../apps/backend/src/dante/modules/intelligence/application/choices.py) e [anteprima settimanale](../../../apps/backend/src/dante/modules/chat/week.py). La verifica dei piani precede la numerazione. Solo il confronto controllato usa prove sintetiche di esposizione.
- G30. [Confronti temporali](../../../apps/backend/src/dante/modules/intelligence/application/adaptation_review.py) per errore di durata, sottostime, astensione e confronto appaiato. [Limiti e rientro](produttori.md#stime-b10) · [Evidenza](registro.md#esito-b10).

## Aggiornamento B09 · Ricerca e contesto

- G09. Il [piano di acquisizione](../../../apps/backend/src/dante/modules/chat/context.py) precede la ricerca nel ramo. Il [compositore](../../../apps/backend/src/dante/modules/chat/planner.py) conserva gruppo, limiti e ingombro per rotta. [Ledger](../../../apps/backend/src/dante/modules/chat/ledger.py) e [consegna](../../../apps/backend/src/dante/modules/chat/service.py) ricontrollano le dipendenze.
- G10–11. [Adattatore Search](../../../apps/backend/src/dante/modules/chat/retrieval.py) e [libreria](../../../apps/backend/src/dante/modules/chat/history.py) condividono la fonte canonica. Il GIN della 216 è un indice della tabella del proprietario. [Protezione delle rettifiche](../../../apps/backend/src/dante/modules/intelligence/application/conversation.py) e [prove per bisogno](../../../apps/backend/src/dante/modules/intelligence/application/evidence.py).
- G29. [Lettore simulato](../../../apps/backend/src/dante/modules/intelligence/application/source_pages.py) senza trasporto remoto. [Responsabilità e rientro](produttori.md#ricerca-b09) · [Prove e limiti](registro.md#esito-b09).

## Aggiornamento B08 · Memoria personale

G17–18 e pianificazione settimanale. [AC09-17](../../architecture/ai/43-low-level-design/09-regole.md#fasce-attivita) usa [regole tipizzate](../../../apps/backend/src/dante/modules/memory/rules.py), [lettura e revoca selettiva](../../../apps/backend/src/dante/modules/memory/api.py) e [controlli del titolare](../../../apps/web/src/features/access/ui/memory-settings.tsx). Il percorso di scrittura e di verifica è in [Produttori](produttori.md). Il divieto non crea indisponibilità globali, eventi o sessioni.

G06, G20 e G25 · [Richiesta e incarico](registro.md#incarico-chat). La lettura corrente, la proposta di controllo e l’incarico confermato hanno esiti distinti. Lo stop della risposta agisce sul turno. Lo stop del monitoraggio usa il titolare dell’incarico.

G17–18 · [Elenco privato](registro.md#profilo-pagine). Il cursore di attività dipende anche dalla sessione. Il client confronta le basi prima di unire pagine. Lista e ricevuta sono escluse dalla cache HTTP.

G06–07, G17–18 e G24 · [Preferenze dirette](registro.md#memoria-discreta). Home distingue `DirectPreference` da `ChatApproval`. Il proprietario ricostruisce i campi dal messaggio della persona prima di completare la transazione. La spiegazione collega la revisione alla ricevuta nello stesso turno oppure alla decisione successiva per le proposte. Il profilo è facoltativo. L’anteprima Temporal resta indipendente.

G06–07, G17–18 e G24 · [Comando indipendente e durate](registro.md#ingressi-durata). La regia separa il rifiuto locale, Home usa lo stesso gestore delle azioni e al momento della scelta rilegge il turno di origine. [Contributi](../../../apps/backend/src/dante/modules/memory/contributions.py) distingue stadio, radice, revisione e impiego massimo. Il proprietario personale verifica la dichiarazione sull’attività e Temporal attesta i tempi. Il terzo ingresso ha un produttore simulato, senza collegamento esterno.

G06–07, G18 e G24 · [Ingresso personale](registro.md#ingresso-personale). Home verifica testo ed estratto prima di instradare la richiesta, anche quando il percorso è locale. Il lettore degli orari preesistenti è separato dal riconoscitore corrente.

G18 e G24 · [Autorizzazioni salute](../../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5). Il [proprietario del permesso](../../../apps/backend/src/dante/modules/memory/health_permission.py) serializza le scelte sulla persona corrente. [API](../../../apps/backend/src/dante/modules/memory/api.py) e [profilo](../../../apps/web/src/features/access/ui/memory-settings.tsx) verificano revisione e conferma della revoca. La [prova indipendente](../../../apps/backend/src/dante/modules/memory/evidence.py) copre la decisione corrente. La [229](registro.md#f08-persistenza) collega il [servizio protetto](../../../apps/backend/src/dante/modules/memory/health_store.py) alla revisione della raccolta e alla revoca atomica. Il manifesto v9 comprende voci, ricevute e riferimenti tipizzati di F05.

G17–18 e G24. [H09](registro.md#memoria-h09) aggiunge ai comandi del titolare il controllo delle dichiarazioni. [Profilo → Conoscenza personale](../../../apps/web/src/features/access/ui/account-settings.tsx) e [Memoria](../../../apps/web/src/features/access/ui/memory-settings.tsx) richiedono proiezioni separate. Il controllo della fonte opera anche tra chat isolate. Lo scambio di sintesi resta bloccato per entrambe le direzioni. [Ammissione](../../../apps/backend/src/dante/modules/chat/personal.py), [fonti](../../../apps/backend/src/dante/modules/memory/declarations.py), transizione 223–225 e [gestione privata](../../frontend/app-shell/memory.md).

G17, G18 e G24. [Regole per campo](../../../apps/backend/src/dante/modules/memory/rules.py), [proprietario](../../../apps/backend/src/dante/modules/memory/owner.py), [provenienza e ripristino](../../../apps/backend/src/dante/modules/memory/evidence.py), [accesso privato](../../../apps/backend/src/dante/modules/memory/api.py), [revisione 215](../../../apps/backend/migrations/versions/20261223_215_personal_memory.py). Le sezioni originarie G17–18 descrivono il punto di partenza. [Percorso attuale](produttori.md#memoria-b08) · [Stato H09](registro.md#memoria-h09) · [Esito iniziale B08](registro.md#esito-b08).

## Aggiornamento B07 · Incarico privato

G04–05. La [lettura Home](../../../apps/backend/src/dante/modules/chat/availability.py) compone le clausole con la fonte corrente. La [cronologia](../../../apps/backend/src/dante/modules/chat/history.py) distingue la ricevuta storica dai riscontri aggiornati. I turni precedenti rimangono privi di ricevuta di disponibilità.

G20–21, G25, G27. Il [servizio del pannello](../../../apps/backend/src/dante/modules/watches/panel.py) verifica il titolare e gestisce conferma, elenco, dettaglio, nuova lettura e controlli. La [verifica autonoma](../../../apps/backend/src/dante/modules/watches/availability.py) collega il [worker](../../../apps/backend/src/dante/modules/watches/worker.py) a Temporal. La [barra globale](../../../apps/web/src/app-shell/ui/notifications.tsx) usa il [client](../../../apps/web/src/app-shell/model/notifications.ts) e le [porte autenticate](../../../apps/backend/src/dante/modules/watches/api.py). Il [runtime](../../../apps/backend/src/dante/modules/watches/runtime.py) riceve dall’host le autorizzazioni indipendenti. [Superficie unica](../../frontend/app-shell/notifications.md) · [Prove e rientro](registro.md#centro-notifiche).

## Aggiornamento B06 · Disponibilità personale

G21. Le [fonti native](../../../apps/backend/src/dante/modules/temporal/availability_sources.py) leggono le collocazioni correnti e verificano l’espansione. La [decisione](../../../apps/backend/src/dante/modules/temporal/availability.py) distingue WINDOW, NO_WINDOW, UNKNOWN e DENIED. [Home](../../../apps/backend/src/dante/modules/chat/temporal_gateway.py) trasmette solo l’occupazione. I [controlli di applicazione](../../../apps/backend/src/dante/modules/chat/timeline_checks.py) conservano i rifiuti preesistenti e la transazione del chiamante. Il riferimento alla prova resta interno.

G23. Il [confronto finito](../../../apps/backend/src/dante/modules/temporal/availability_necessity.py) considera le libertà degli altri elementi anche a X fermo. Nessun comando emesso. La verifica del metodo, del dominio generale, delle autorizzazioni e dell’adozione completa resta in B11.

G24–25. [Radici](../../../apps/backend/src/dante/modules/temporal/availability_guard.py), [cicli](../../../apps/backend/src/dante/modules/temporal/availability_cycle.py), [censimento](produttori.md#scrittori-b06) ed [evidenza](registro.md#esito-b06). Il collegamento interno è descritto in B07.

## Aggiornamento B05 · Lavoro privato e recupero

G16, G20, G25. [Comandi e revisioni](../../../apps/backend/src/dante/modules/watches/commands.py) registrano la prima verifica e il riscontro nella transazione proprietaria. [Consumo](../../../apps/backend/src/dante/modules/watches/queue.py) e [worker](../../../apps/backend/src/dante/modules/watches/worker.py) distinguono causa, occasione, generazione, controllo e pubblicazione. [Autorità](../../../apps/backend/src/dante/modules/watches/authority.py) e [verifica di avvio](../../../apps/backend/src/dante/modules/watches/recovery.py) precedono la ripresa. G04, G24. [Lettura del turno](../../../apps/backend/src/dante/modules/chat/history.py) tramite [riscontri](../../../apps/backend/src/dante/modules/watches/receipts.py). [Schema](../../database/dictionary/README.md#private-work) · [207](../../../apps/backend/migrations/versions/20261222_207_durable_work.py) · [208](../../../apps/backend/migrations/versions/20261222_208_chat_charge_proof.py).

G09/G12/G15. La [sintesi locale](../../../apps/backend/src/dante/modules/chat/summaries.py) controlla permessi e versione prima di esporre i temi. La [conferma nativa](registro.md#instradamento-nativo) resta legata alla vista anche senza inferenza. Il [trasporto diretto](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py) gestisce un invio. L’eventuale revisione passa dal gateway e dal registro degli addebiti, con [riscontri separati](registro.md#guasto-fornitore).

G26–27/G29. Il [lettore paginato](../../../apps/backend/src/dante/modules/intelligence/application/source_pages.py) distingue bisogno e tentativo all’interno del budget comune. Il [controllo dello stato](../../../apps/backend/src/dante/modules/integrations/effects.py) conserva nel giornale PostgreSQL una sola verifica in corso per operazione e [l’attesa imposta](registro.md#attesa-riscontro). Le scritture private restano sul connettore interno.

G15/G16/G25/G26. [Quote e prove tardive](registro.md#ripresa-quote) su `66b0ec8d8`. [Coda](../../../apps/backend/src/dante/modules/watches/queue.py) e [comandi](../../../apps/backend/src/dante/modules/watches/commands.py) condividono le protezioni di ambito. Il [motore delle automazioni](../../../apps/backend/src/dante/modules/intelligence/application/automation.py) conta il primo figlio prima del preventivo. La [ricezione contabile](../../../apps/backend/src/dante/modules/chat/billing.py) riconcilia soltanto prove normalizzate. Il [recupero](../../../apps/backend/src/dante/modules/chat/charge_recovery.py) controlla anche i riferimenti mancanti dalla copia contro il catalogo storico locale.

G12/G14/G15/G26. [Uscita Home e diagnosi](registro.md#uscita-e-diagnosi) su `9d8657d0d`. [Mandato e rifiuto](../../architecture/ai/43-low-level-design/20-accesso.md#c20-05) verificati nel gateway, alla presa e nel saldo. [Diagnostica](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-03) e [tempi di fase](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-04) verificati con trasporti controllati. Restano le misure esterne e la qualificazione in esercizio.

G03/G04/G09/G10/G11/G12/G14/G20/G25. [Controllo prima dell’uscita](registro.md#controllo-prima-uscita) su `bc70cf4c8`. [C20](../../architecture/ai/43-low-level-design/20-accesso.md#c20-02) separa l’accesso alla fonte dall’esposizione del risultato. Il pannello verifica sessione e titolare, il pianificatore rivaluta i contributi e la rotta, il giornale verifica le basi locali dopo il commit prima delle sei chiamate interne. Nessuna funzione esterna riceve il ramo da ordinare.

G25/G26. [Riapertura per capacità](registro.md#riapertura-coerente). La valutazione della concessione limita le generazioni concorrenti prima di propagare le dipendenze. Quando l’isolamento tra capacità manca, anche la fase comune deve soddisfare i requisiti delle fonti.

G24/G25. [Catalogo al ripristino](registro.md#catalogo-ripristino). La verifica della base confronta il catalogo osservato con quello atteso sullo stesso ramo fisico. Il rapporto di incidente rifiuta una fine della riconciliazione anteriore a un punto integro usato per provarla.

G18. [Controllo della copia personale](registro.md#riscontro-generazione-personale). La ricostruzione e la verifica finale confrontano gli stessi campi della prova indipendente con il titolare corrente. Il recupero dei ritiri resta separato da qualsiasi nuova concessione.

G21. [Prova di disponibilità](registro.md#integrita-disponibilita). Temporal controlla il censimento degli scrittori mentre detiene la radice e campiona il termine dopo l’ultima verifica di autorità. Il chiamante non può trasformare un inventario incompleto in un calendario libero.

G10/G21. [Inventario personale](registro.md#fonti-personali-calendario). Lo strato dati filtra le occorrenze dirette per persona. Temporal conserva la distinzione tra Event, Routine, Activity e collocazioni e valuta le storie a gruppi. La funzione SQL non autentica la persona.

G12. [Copertura del tentativo](registro.md#copertura-tentativi). La regia mantiene le clausole indipendenti. Il dialogo può fermare la consegna o la correzione se la prova non basta più. Il recupero di nuove prove rimane al proprietario del bisogno.

G26/G12. [Sequenze residenti](registro.md#sequenze-residenti). Il processo di laboratorio possiede le risorse e i client condividono il controllo di ammissione. [Protocolli unari](registro.md#protocolli-unari). Il trasporto controlla i byte, l’adattatore distingue le parti e l’esito terminale, il consumatore valida schema e significato. Un formato corretto non conferisce autorità.

G27/G29. [Letture native](registro.md#ciclo-letture). [Disponibilità](../../../apps/backend/src/dante/modules/integrations/availability.py) apre il [ciclo](../../../apps/backend/src/dante/modules/integrations/read_cycle.py) per una sola decisione. Il catalogo è quello delle porte di lettura interne. La revisione e le autorizzazioni di ogni fonte restano vincolanti fino al rilascio del predicato.

G29/G27. [Rinnovo di accesso](registro.md#rinnovo-accesso). [Journal](../../../apps/backend/src/dante/modules/integrations/journal.py) controlla ogni verbo e le fonti secondarie. [Rinnovo](../../../apps/backend/src/dante/modules/integrations/renewal.py) coordina solo il gestore esplicito, con una presa distinta dalla copia e dalle prove di effetto.

G09/G12/G14/G15. [Profili, quote e rettifiche](registro.md#picchi-rettifiche). Il [selettore](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) esclude le configurazioni prima della composizione e controlla i passaggi tra modelli. Il [registro Home](../../../apps/backend/src/dante/modules/chat/ledger.py) mantiene anche la prova di mancato invio. La [finestra](../../../apps/backend/src/dante/modules/chat/quota.py) esclude soltanto questi tentativi. Le [decisioni oltre termine](../../../apps/backend/src/dante/modules/chat/billing.py) passano per la stessa autorità contabile. I [picchi](../../../apps/backend/src/dante/modules/intelligence/application/exposure.py) appartengono al confronto interno. Nessun secondo proprietario del saldo.

G27/G29. [Profilo e generazione](registro.md#profilo-generazione). L'[inventario](../../../apps/backend/src/dante/modules/intelligence/application/connector_boundary.py) qualifica le sei operazioni del profilo sintetico. La [copia](../../../apps/backend/src/dante/modules/integrations/mirror.py) vincola base, pagine e canale alla stessa versione effettiva. [Sincronizzazione e rinnovo](../../../apps/backend/src/dante/modules/integrations/synchronization.py), [lettura congiunta](../../../apps/backend/src/dante/modules/integrations/availability.py) e [azioni](../../../apps/backend/src/dante/modules/integrations/effects.py) riesaminano le prove ancora necessarie al termine delle attese SQL.

G29. [Riscontri composti](registro.md#esiti-connettore). Il [lettore degli effetti](../../../apps/backend/src/dante/modules/integrations/effects.py) separa l'esito della modifica dalla consegna e dall'errore del gruppo sotto concessione corrente. Solo ricezione su profilo esplicito.

G24. [Passaggio locale](registro.md#passaggio-indici). Il [lanciatore](../../../infra/uat/databases.sh) verifica occupazioni fisiche e stato degli indici prima della selezione. Le due barriere restano indipendenti.

G25/G26. [Decisioni e ripresa](registro.md#prove-ripresa-diagnosi). Il [giornale](../../../apps/backend/src/dante/modules/chat/ledger.py) vincola il contesto alla pubblicazione. [Presentazione](../../../apps/backend/src/dante/modules/chat/presentation.py) e [piano](../../../apps/backend/src/dante/modules/chat/week.py) verificano la pagina confermata dal dispositivo. I [suggerimenti](../../../apps/backend/src/dante/modules/watches/suggestions.py) verificano la versione mostrata. La [classificazione](../../../apps/backend/src/dante/platform/recovery/incident.py) può restringere le fasi del lettore. Il [manifesto](../../../apps/backend/src/dante/platform/recovery/restore_manifest.py) confronta la linea madre del nodo promosso con quella della copia.

G26. [Diagnosi privata](registro.md#diagnosi-controlli). Il [pannello](../../../apps/backend/src/dante/modules/watches/panel.py) e la [ripresa](../../../apps/backend/src/dante/modules/watches/recovery.py) condividono la verifica della griglia. Il [costo del turno](../../../apps/backend/src/dante/modules/chat/cost_diagnosis.py) usa il saldo Home senza caricare domanda e risposta.

G26. [Segnali di servizio](registro.md#segnali-servizio). La [proiezione OTLP](../../../apps/backend/src/dante/platform/observability/projection.py) filtra le tracce prima della coda e le metriche prima dell'invio. Il [calcolo](../../../apps/backend/src/dante/modules/intelligence/application/service_health.py) confronta due finestre, su prove storiche o su un'unica lettura del proprietario. L'[inventario](../../../apps/backend/src/dante/modules/intelligence/application/service_inventory.py) separa tentativi, completamenti e stock. I [produttori di fase](../../../apps/backend/src/dante/platform/observability/phases.py) restano locali. La [lettura privata](../../../apps/backend/src/dante/modules/chat/service_inventory.py) ricava le pendenze dal proprietario. Il [registro degli incidenti](../../../apps/backend/src/dante/modules/intelligence/service_incident.py) conserva le transizioni e concorda il riscontro con il canale tecnico. [Prova isolata](registro.md#produttori-servizio), senza nuove destinazioni attive.

G26. [Inventario e avvio](registro.md#inventario-processi). Il [contratto per processo](../../../apps/backend/src/dante/modules/intelligence/application/process_inventory.py) calcola il picco a regime e con versioni sovrapposte. La [composizione ASGI](../../../apps/backend/src/dante/bootstrap/capacity.py) confronta la dichiarazione del gestore con il lettore installato e i limiti PostgreSQL. Il [ciclo di vita](../../../apps/backend/src/dante/bootstrap/lifespan.py) apre i consumatori dopo i servizi necessari e li chiude prima dei pool. Con inventario esplicito, i lavori privati usano il pool di sottofondo e il [lettore](../../../apps/backend/src/dante/modules/watches/runtime.py) applica concorrenza, attesa e drenaggio locali. Nessun inventario fittizio per gli ambienti privi di configurazione.

G16/G25/G26. [Capacità futura e rientro](registro.md#capacita-futura). La [conferma](../../../apps/backend/src/dante/modules/watches/calendar_capacity.py) serializza sul gruppo la prenotazione [248](../../database/README.md#future-watch-capacity). La presa ricontrolla la capienza rispetto alle altre finestre. Il [lettore](../../../apps/backend/src/dante/modules/watches/runtime.py) separa le fotografie differibili dalle verifiche con termine e limita le sonde dopo un guasto. Il [controllo delle fasi](../../../apps/backend/src/dante/platform/recovery/reopening.py) dipende dal campione dell'autorità esterna. Il [calcolo dell'arretrato](../../../apps/backend/src/dante/modules/intelligence/application/pressure.py) usa capacità residue per risorsa.

G16/G26. [Rotazione](registro.md#rotazione-lettori) nella [presa dei monitoraggi](../../../apps/backend/src/dante/modules/watches/worker.py). La [posizione per account](../../../apps/backend/src/dante/modules/watches/rotation.py) dipende dal [gruppo PostgreSQL](../../database/README.md#shared-watch-rotation) e dal carico misurato al rilascio del posto. [Ripresa](../../../apps/backend/src/dante/modules/watches/resumption.py) con età del lavoro, tempo utile residuo e durata di servizio separati.

G03/G10/G24/G26. [Carico condiviso e isolamento](registro.md#carico-servizi-locali). Il [confronto per famiglia](../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) riceve i campioni fuori dal percorso interattivo. La [lettura](../../../apps/backend/src/dante/modules/temporal/availability.py) protegge anche le identità a snapshot fisso. L’[inventario](../../../apps/backend/src/dante/modules/temporal/availability_sources.py) conserva le collocazioni e limita le sole associazioni univoche.

G16/G24/G26. [Tempi del lettore](registro.md#tempi-lettore). [Limiti e griglia](../../../apps/backend/src/dante/modules/watches/capacity.py) in [offerta](../../../apps/backend/src/dante/modules/watches/panel.py) e [conferma](../../../apps/backend/src/dante/modules/watches/commands.py). [Presa e chiusura](../../../apps/backend/src/dante/modules/watches/worker.py), [lettura](../../../apps/backend/src/dante/modules/watches/availability.py), [arresto](../../../apps/backend/src/dante/modules/watches/runtime.py) e [ripresa](../../../apps/backend/src/dante/modules/watches/resumption.py) rispettano il residuo originale. [Dimensionamento offline](../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) separato dal percorso delle richieste.

G15/G24. [Unità e recupero](registro.md#unita-home). La [conversione](../../../apps/backend/src/dante/modules/intelligence/application/attempts.py) delimita i singoli importi in miliardesimi di USD. [Rettifiche](../../../apps/backend/src/dante/modules/chat/billing.py) e [rilettura del saldo](../../../apps/backend/src/dante/modules/chat/balance.py) richiedono la coincidenza del proprietario. La [verifica della copia](../../../apps/backend/src/dante/modules/chat/charge_recovery.py) comprende anche i dettagli dei token.

G15/G16. [Quote condivise](registro.md#quote-condivise). [Ammissione](../../../apps/backend/src/dante/modules/chat/service.py) e [trasferimento](../../../apps/backend/src/dante/modules/chat/ledger.py) passano per la stessa [politica PostgreSQL](../../../apps/backend/src/dante/modules/chat/quota.py). Il [ripristino](../../../apps/backend/src/dante/modules/chat/charge_recovery.py) controlla anche lo storico tecnico prima della riapertura.

G15/G16/G30. [Quote e monitoraggi](registro.md#conti-profili). Il [gateway](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) distingue la qualifica attuale dal listino storico. Il [profilo dei monitoraggi](../../../apps/backend/src/dante/modules/watches/authority.py) verifica la griglia finanziata prima della lettura e fino alla pubblicazione. Il [confronto dei costi](../../../apps/backend/src/dante/modules/intelligence/application/cost_report.py) riusa la classificazione degli obblighi e mantiene separato il costo locale. Resta interno, senza autorità di spesa.

G16/G24/G25/G26/G28. [Tempo e ripresa](registro.md#tempo-ripristinato). Il [lettore protetto](../../../apps/backend/src/dante/modules/watches/resumption.py) conserva la verifica temporale attraverso Home. Il [worker](../../../apps/backend/src/dante/modules/watches/worker.py) esclude dal prossimo lavoro i tentativi trattenuti nello stesso gruppo. [Misura interna](../../../apps/backend/src/dante/platform/recovery/incident.py) collegata alla valutazione del manifesto per punto e capacità. Nessun permesso di esercizio deriva dal rapporto.

G24/G25/G27. [Ruoli al ripristino](registro.md#ruoli-ripristino) · [Lettura unica](../../../apps/backend/src/dante/platform/recovery/restore_catalog.py) e [confronto dei due riscontri](../../../apps/backend/src/dante/platform/recovery/restore_manifest.py) a parità di punto fisico. I ruoli della base non attestano l’isolamento di rete.

G24/G27. [Isolamento personale](registro.md#isolamento-personale) · [Matrice delle autorizzazioni della conoscenza personale](../../architecture/ai/43-low-level-design/20-accesso.md#c20-08) e [prove del proprietario](../../../apps/backend/tests/integration/database/test_personal_memory.py) su una sola connessione fisica.

G05/G18/G24. [Isolamento delle sessioni](registro.md#isolamento-sessioni). [AppShell](../../../apps/web/src/app-shell/ui/app-shell.tsx) dismette le viste al cambio di account o sessione. Chat e Notifiche annullano il trasporto e scartano gli esiti tardivi. La [classificazione locale](../../../apps/backend/src/dante/platform/credential_material.py) serve ingresso, contesto, pubblicazione, ricerche e log senza conservare il campo. [Ruoli e connessione condivisa](../../architecture/ai/43-low-level-design/20-accesso.md#c20-08) coprono storico, turni e funzione di lettura delle routine.

G11/G18/G26/G29. [Disponibilità aggregata](../../../apps/backend/src/dante/modules/integrations/availability.py) limitata alla superficie autorizzata e [spiegazione degli avvisi](../../../apps/backend/src/dante/modules/chat/move_diagnosis.py) per turno. Il [pannello](../../../apps/backend/src/dante/modules/chat/move_receipt.py) mantiene la propria ricevuta dopo il ritiro. [Prove e limiti](registro.md#spiegazioni-autorizzate) includono la ricostruzione GIN su PostgreSQL e il cambio del modello vettoriale nel solo laboratorio.

G23/G25. [Riconciliazione del pannello](../../../apps/backend/src/dante/modules/chat/move_recovery.py) sulle due famiglie di ricevute. G26 usa il [lettore di diagnosi](../../../apps/backend/src/dante/modules/chat/move_diagnosis.py) e il [prospetto per scadenza](../../../apps/backend/src/dante/modules/intelligence/application/service_report.py). [Prove e limiti](registro.md#consegna-oltre-copia) per copie, generazioni, visualizzazioni e rettifiche contabili.

G25 e G23. Il [manifesto](../../../apps/backend/src/dante/platform/recovery/restore_manifest.py) valuta un punto WAL per volta e le dipendenze esatte dei materiali. G18 verifica la [soppressione della chat](../../../apps/backend/src/dante/modules/chat/restore.py) sulla copia con una prova indipendente. La [prova fisica](registro.md#manifesto-ripristino) confronta anche le ricevute e la collocazione successiva, senza attivare canali.

G25–28. La [ripresa degli incarichi privati](../../../apps/backend/src/dante/modules/watches/resumption.py) collega la prova esterna di continuità al [servizio](../../../apps/backend/src/dante/modules/watches/runtime.py) e al singolo esecutore con la stessa politica. [Prove](registro.md#ripresa-controllata) anche per conferme offline e ricostruzione della vista del connettore interno G29.

G26–27. La [regola di capacità](../../../apps/backend/src/dante/modules/intelligence/application/capacity.py) è comune a processo e [coordinatore PostgreSQL](../../../apps/backend/src/dante/modules/watches/capacity.py). I [controlli nativi](../../../apps/backend/src/dante/modules/watches/worker.py) acquisiscono il permesso insieme al lavoro quando il titolare configura il perimetro di risorse. [Configurazione della 244](../../database/README.md#shared-execution-capacity). Il [runtime](../../../apps/backend/src/dante/modules/watches/runtime.py) raggruppa le richieste concorrenti della stessa fotografia. La [storia certificata](../../../apps/backend/src/dante/modules/watches/progress.py) segue il proprio cursore.

G15, G25–26. Il [registro Home](../../../apps/backend/src/dante/modules/chat/ledger.py) serializza prenotazione e uscita con l’isolamento di progetto. Il [confronto della copia](../../../apps/backend/src/dante/modules/chat/charge_recovery.py) richiede una sessione operativa distinta e un inventario indipendente. Il runtime legge il controllo introdotto dalla [243](../../database/README.md#shared-home-budget-recovery). La scansione globale di recupero ha un lock separato senza attesa. I contatori di processo non dimostrano capacità disponibile su altri nodi. [Riscontri](registro.md#presa-capacita).

G15. [Regolazione economica](../../../apps/backend/src/dante/modules/chat/billing.py) sotto il lock Home con una sola incidenza sul saldo. G26–27. Quote locali per il seguito nativo sotto la radice. Nessun arco automatico installato, nessun invio o polling esterno. Per il successivo raccordo con Temporal e Notifiche vedere B06–07. [Evidenza](registro.md#esito-b05).

## Aggiornamento B04 · Ammissione, spesa e capacità

G12/G14/G26/G30. [Controlli di esecuzione](registro.md#controlli-esecuzione) su `470a9260d`. [Trasporto](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py) e [dialogo](../../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) verificano rispettivamente il termine del trasferimento e la validità della risposta. Il [controllo del profilo](../../../apps/backend/src/dante/modules/intelligence/application/gateway.py) richiede copertura degli obblighi prima della verifica sulla selezione corrente. Il [laboratorio](../../../apps/backend/tooling/ai_lab/transports.py) condivide la capacità per istanza locale.

G08, G12–14. [Home](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) compone gli adattatori e le tariffe dietro la [selezione](../../../apps/backend/src/dante/modules/intelligence/application/gateway.py). Il planner conserva la richiesta e il perimetro di lettura. La composizione concreta duplicata G13 è ritirata. G15. Il [ledger](../../../apps/backend/src/dante/modules/chat/ledger.py) ricontrolla i vincoli alla partenza e possiede l’unica riserva UAT. La [lettura affiancata](../../../apps/backend/src/dante/modules/chat/balance.py) ricostruisce i movimenti senza invio. G26–27, G30. [Capacità](../../../apps/backend/src/dante/modules/intelligence/application/capacity.py) ed [esposizione](../../../apps/backend/src/dante/modules/intelligence/application/exposure.py) verificano localmente i limiti, compresi quelli della radice. Il passaggio durevole resta vincolato a B05. [Riscontri e limiti](registro.md#esito-b04).

## Aggiornamento B03 · Regia senza effetti

G06 · [Avviso indispensabile](registro.md#avviso-indispensabile). La regia mantiene il vincolo sulla lettura. Se manca il canale, la [risposta di disponibilità](../../../apps/backend/src/dante/modules/chat/availability.py) verifica l’identità e restituisce il limite di servizio senza aprire una lettura privata. Nessuna deduzione sul permesso di accesso all’agenda.

G06 raccoglie i [segmenti e le dipendenze](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) prima del [matching](../../../apps/backend/src/dante/modules/intelligence/application/turn_policy.py). Home recupera prima le richieste già ammesse. G07–08 separano [profili](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py), [decodifica](../../../apps/backend/src/dante/modules/intelligence/contracts/bounded_json.py), [legame con la fonte](../../../apps/backend/src/dante/modules/intelligence/application/interpretation.py) e controllo semantico. G09 usa ContextPlan e InformationNeed per le [prove sintetiche](../../../apps/backend/src/dante/modules/intelligence/application/turn_results.py). La [proiezione Chat](../../../apps/backend/src/dante/modules/chat/projection.py) compone gli esiti IT/EN senza modificare il router. G27 limita [radici e archi](../../../apps/backend/src/dante/modules/intelligence/application/automation.py). Restano separati gateway, persistenza, disponibilità reale e conferma della vista. [Riscontri e limiti](registro.md#esito-b03).

## Aggiornamento B02 · Recupero Home

G04 espone [chatTurnOutcome](../../../apps/backend/src/dante/modules/chat/api.py) e rigenera [schema e client](../../../packages/api-client/src/index.ts). G24 mantiene la chiave di turno della [storia](../../../apps/backend/src/dante/modules/chat/history.py) e lo schema 203–206. G05 verifica [contratto e finestra](../../../apps/web/src/features/home/ui/ai-surface/remote.ts), [sessione e bozza](../../../apps/web/src/features/home/ui/ai-surface/conversation.tsx) e [posizione](../../../apps/web/src/features/home/ui/ai-surface/reading.ts). Il vecchio ripiego che attribuiva ogni 422 alla lunghezza è ritirato. G25 resta aperto per ricevute autonome, barriera durevole e manifesti di B05. [Riscontri e rientro](registro.md#esito-b02).

## Aggiornamento B01 · Facoltà e riscontri Home

La mappa B00 sotto conserva le classificazioni iniziali. In G02–03 [Intelligence](../../../apps/backend/src/dante/modules/intelligence/application/private_read.py) decide se la singola operazione può usare il contesto o presentare il risultato. In G01 [Chat](../../../apps/backend/src/dante/modules/chat/access.py) acquisisce lo stato corrente da Access e dal contesto applicativo. [Punti di applicazione](produttori.md#letture-b01) · [Prove e limiti](registro.md#esito-b01).

- G01–03 · [Lettore](../../../apps/backend/src/dante/modules/chat/ask.py) e [adattatore Temporal](../../../apps/backend/src/dante/modules/chat/temporal_gateway.py) separano la disponibilità dai dettagli. Anche il [controllo dei conflitti](../../../apps/backend/src/dante/modules/chat/timeline_checks.py) usa soltanto gli intervalli.
- G25 e G27 · [Origine](../../../apps/backend/src/dante/modules/chat/origin.py) e [ammissione](../../../apps/backend/src/dante/modules/chat/service.py) distinguono il turno dal passo ricondotto alla proposta, dalla ricevuta e dal tentativo. [Azioni](../../../apps/backend/src/dante/modules/chat/actions.py) e [preferenze](../../../apps/backend/src/dante/modules/chat/preferences.py) conservano il controllo sullo stato corrente. Nessuna radice autonoma persistita.
- G14 · [Contabilità e autorizzazione](../../../apps/backend/src/dante/modules/chat/ledger.py) vincolano il tentativo alle rotte ammesse, alla persona e alla decisione iniziale. Il [trasporto](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py) isola il contesto tecnico. Nessuna nuova rotta abilitata.
- G26 · [Segnali Home](../../../apps/backend/src/dante/modules/chat/diagnostics.py) a elenco chiuso, con fase ed esito. [Middleware HTTP](../../../apps/backend/src/dante/platform/observability/middleware.py) conserva il riferimento tecnico del genitore e scarta lo stato libero dei fornitori prima dello span. Le metriche rimangono quelle del [contratto di piattaforma](../../architecture/observability-runtime-contract.md).

## Classificazioni iniziali

Le classificazioni riguardano il destino del codice rispetto a 42 e 43. Nessuna riduce i contratti da realizzare. La classificazione per funzione prevale su quella sintetica di un file che svolge più ruoli. KEEP preserva il comportamento circoscritto, ADAPT estende il confine, REFACTOR sposta responsabilità conservando parti valide, REPLACE cambia l’implementazione della responsabilità indicata, REMOVE elimina la duplicazione dopo il passaggio, NEW copre una lacuna. Tutti gli esiti di accettazione del nuovo sistema restano da dimostrare.

I percorsi partono da [backend](../../../apps/backend/), [sorgente](../../../apps/backend/src/dante/) o radice. C = [Chat](../../../apps/backend/src/dante/modules/chat/), I = [Intelligence](../../../apps/backend/src/dante/modules/intelligence/), T = [Temporal](../../../apps/backend/src/dante/modules/temporal/), S = [Search](../../../apps/backend/src/dante/modules/search/), W = [Home AI](../../../apps/web/src/features/home/ui/ai-surface/). I numeri nelle dipendenze identificano gruppi di questa mappa. I prefissi H, F e B appartengono al progetto. Il primo blocco di preparazione può precedere il blocco proprietario del contratto. Nessuna dipendenza di preparazione richiede di anticipare l’attivazione.

| Gruppo | Valutazione | Blocchi | Famiglie |
|---|---|---|---|
| [01 · Identità e controlli HTTP](#g01) | KEEP | B01 | F14 |
| [02 · Contratti locali e validatori](#g02) | KEEP | B01 | F03 F11 F14 |
| [03 · Mandati, facoltà e prova minima](#g03) | NEW | B01, B11, B12 | F11 F14 |
| [04 · HTTP, cronologia e client](#g04) | ADAPT | B02 | F01 F02 |
| [05 · Vista Home e trasporto](#g05) | ADAPT | B02, B07 | F01 F02 F15 |
| [06 · Regia del turno](#g06) | REPLACE | B03 | F03 |
| [07 · Interpreti nativi e modello](#g07) | REFACTOR | B03, B11 | F03 F04 |
| [08 · Prompt e interpretazione strutturata](#g08) | REPLACE | B03, B04 | F04 |
| [09 · Composizione del contesto](#g09) | REFACTOR | B03, B09 | F05 |
| [10 · Ricerca e navigazione native](#g10) | ADAPT | B09 | F07 |
| [11 · Derivati, ricerca delle prove e indice](#g11) | NEW | B09 | F05 F07 |
| [12 · Gateway e adattatori](#g12) | REFACTOR | B04, B13 | F04 F12 |
| [13 · Composizione concreta duplicata nella chat](#g13) | REMOVE | B04 | F03 F12 |
| [14 · Configurazione e destinazioni](#g14) | ADAPT | B01, B04 | F12 F14 |
| [15 · Autorità contabile per turno](#g15) | REPLACE | B04, B05 | F12 F13 |
| [16 · Esecuzione breve e recupero](#g16) | REFACTOR | B05 | F03 F16 |
| [17 · Preferenze esplicite](#g17) | REFACTOR | B08 | F06 |
| [18 · Memoria B+C e ritiro](#g18) | NEW | B08 | F06 |
| [19 · Stime, scelte e criteri](#g19) | NEW | B10, B11 | F08 F09 |
| [20 · Incarichi, pubblicazione e continuazione](#g20) | NEW | B05, B07 | F02 F10 F13 |
| [21 · Disponibilità e scrittori equivalenti](#g21) | REFACTOR | B06 | F09 F13 |
| [22 · Nucleo CP-SAT e verifica del sottoinsieme](#g22) | KEEP | B11 | F09 |
| [23 · Piani e comandi di dominio](#g23) | REFACTOR | B06, B11 | F09 F11 |
| [24 · Storia PostgreSQL e mappature](#g24) | KEEP | B02, B05, B08 | F13 F17 |
| [25 · Ricevute autonome, epoche e barriera](#g25) | NEW | B01, B05 | F11 F13 F17 |
| [26 · Capacità, diagnosi e infrastruttura](#g26) | REFACTOR | B01, B04, B05, B14 | F12 F14 F16 |
| [27 · Registro operazioni e controllo dei cicli](#g27) | NEW | B01, B03, B04, B05, B11 | F03 F10 F11 F14 |
| [28 · Iniziativa e attenzione](#g28) | NEW | B12 | F10 |
| [29 · Connettori e integrazioni](#g29) | NEW | B09, B13 | F07 F11 F14 |
| [30 · Qualificazione e laboratorio](#g30) | ADAPT | B04, B10, B14 | F16 F17 |

<a id="g01"></a>

## 01 · Identità e controlli HTTP · KEEP

[H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B01](blocchi.md#b01)

**Perimetro** — `auth/dependencies.py, provider_flow.py, bootstrap/app.py, platform/http/problem.py`

Principal, account attivo, CSRF, limiti corpo, errori privati senza cache. Il callback protegge il tempo di autenticazione.

**Intervento** — Mantenere il controllo della sessione della piattaforma. Non trasferire al client la risoluzione di persona o ruolo. Aggiungere le facoltà a valle in 03.

**Dati e dipendenze** — Nessun trasferimento di credenziali. Le correzioni Access restano indipendenti dalla chat.

**Regressioni e prove richieste** — [test_google_account_grant_session](../../../apps/backend/tests/integration/auth/test_google_account_grant_session.py), [test_private_chat](../../../apps/backend/tests/integration/database/test_home_chat.py). Sessione scaduta, stesso nome in altro account e risposte 403 senza dettagli.

**Limite di rientro** — Disabilitare solo l’adattatore nuovo.

<a id="g02"></a>

## 02 · Contratti locali e validatori · KEEP

[H04](../../architecture/ai/43-low-level-design/profili-operativi.md#h04) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B01](blocchi.md#b01)

**Perimetro** — `I/contracts/{work,effects,policy,egress,verification,publication,references,evidence}.py, I/ports/policy.py`

WorkContract con UUIDv7, scadenza, relazione e sola lettura. Effetto limitato a NO_EFFECT. Identità e maturità separate.

**Intervento** — Il confine tipizzato impedisce che una lettura attribuisca potere operativo. Mantenerlo per il profilo esistente. Nuovo mandato distinto in 03.

**Dati e dipendenze** — Nessun backfill o promozione dei riferimenti a comandi.

**Regressioni e prove richieste** — [test_work_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_work_contracts.py), [test_effect_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_effect_contracts.py), [test_policy_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_policy_contracts.py), [test_egress_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_egress_contracts.py). Rifiutare condizioni di approvazione nel profilo storico.

**Limite di rientro** — Lasciare disponibile la sola lettura.

<a id="g03"></a>

## 03 · Mandati, facoltà e prova minima · NEW

[H01](../../architecture/ai/43-low-level-design/profili-operativi.md#h01) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [B01](blocchi.md#b01) · [B11](blocchi.md#b11) · [B12](blocchi.md#b12)

**Perimetro** — `01–02, C/actions.py, C/change_basis.py`

[Autorità e conseguenze](registro.md#autorita-effetti) · [mandate.py](../../../apps/backend/src/dante/modules/intelligence/application/mandate.py) decide sulle conseguenze private di una singola occorrenza e di un controllo su incarico. La versione, il destinatario e la dipendenza dell’eventuale ricevuta fanno parte della decisione. L’adattatore verifica anche la base completa del proprietario. Una simulazione o un’iniziativa non concede questi diritti. [Prove del contratto](../../../apps/backend/tests/unit/modules/intelligence/test_mandate.py). Per gli altri comandi rimangono i controlli dei singoli proprietari. [Delega a risultato](registro.md#quote-delega) · [regole](../../../apps/backend/src/dante/modules/intelligence/application/delegation.py) e [registro transazionale](../../../apps/backend/src/dante/modules/integrations/delegation.py) coprono effetti congiunti, quote e segnali espliciti del servizio. La disponibilità del motore non introduce un emittente in Home.

**Intervento** — Distinguere autorità dell’attore, livello A–D, oggetto, finalità, versione, divieti e facoltà residue. Ricontrollare prima del commit, dell’uscita e della presentazione.

**Dati e dipendenze** — Dipende da 01, 02 e 25. Identità dei mandati nuove. Una vecchia conferma non genera delega.

**Regressioni e prove richieste** — [test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_publication_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_publication_contracts.py). Revoca fra verifica e uso, stop dopo commit.

**Limite di rientro** — Negare soltanto la conseguenza priva di prova.

<a id="g04"></a>

## 04 · HTTP, cronologia e client · ADAPT

[Continuità A e B](registro.md#percorsi-rimanenti) e [due schede reali](registro.md#schede-concorrenti) · Verificare il ramo riaperto e la citazione prima di inviare. Il ritiro interrompe la rilettura. Il tentativo incerto conserva identità e fuso originari. Il riscontro oltre finestra precede la rilettura del testo autorizzato.

[H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H07](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [B02](blocchi.md#b02)

**Perimetro** — `C/api.py, contracts.py, history.py, packages/api-client`

Quattro POST, busta confrontata in admit, percorso a rami, limite pagina e stato del turno. Il replay di send non è una consultazione indipendente.

**Intervento** — Assicurare la lettura delle forme storiche e la compatibilità dei client secondo il 43 durante la transizione. Introdurre chatTurnOutcome e, sulle sole superfici abilitate, chatViewPresented. Separare gli errori per operazione. Rigenerare dalla fonte.

**Dati e dipendenze** — R2, 01 e 24. Conservare request locale a chat, parent, source, quote, testa attesa, lingua e zona. Nessuna fusione per UUID uguale fra chat.

**Regressioni e prove richieste** — [test_private_chat](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_history_pressure](../../../apps/backend/tests/integration/database/test_home_chat.py), [chat-transport.test.ts](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts). Perdere la risposta e uscire dalla prima pagina. Due schede con stessa testa.

**Limite di rientro** — Client precedente sui quattro POST, esiti nuovi esclusi sulle viste incapaci.

<a id="g05"></a>

## 05 · Vista Home e trasporto · ADAPT

**[Versioni presentate](registro.md#versioni-presentate).** `C/presentation.py` ricostruisce la vista del turno, rilegge l’autorizzazione e risolve l’ordine mostrato. `C/courses.py` distingue la citazione da una nuova lettura. `C/timeline_titles.py` collega le attività delle routine alla serie con una sola interrogazione aggiuntiva per giorno quando servono le sorgenti. `C/week.py` conserva la coppia verificabile senza generare un voto.

[Durata delle viste](registro.md#durata-viste) · Per l’acquisizione seguire `presentation.acknowledge` e `access.require_interactive`. La proiezione include la base di `origin.TurnAction`. La revoca fisica sul turno appartiene a `history.change`.

**H08 · presentazione orale futura.** [Il motore](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) ricava le opzioni interamente riprodotte prima dell’interruzione e usa lo stesso controllo dei riferimenti della vista. Se manca la posizione, la ripresa del piano restituisce solo le alternative autorizzate da riproporre. [Prova interna](registro.md#prove-h08-14). L’adattatore vocale resta futuro e le ricevute Web rimangono separate.

**[B15.2 · stato](registro.md#presentazione-home).** [Home](../../frontend/home/chat.md#presentazione-piani) distingue consegna, documento reso disponibile e conferma esplicita. [Il proprietario del riscontro](../../../apps/backend/src/dante/modules/chat/presentation.py) ricava gli stessi riferimenti del calcolo, lega ordine e revisione al turno e alla superficie e rilegge l’autorizzazione. [La rotta](../../../apps/backend/src/dante/modules/chat/api.py) risponde 204 alla presentazione valida. Ripetere lo stesso evento conserva una ricevuta. La cancellazione rimuove i collegamenti. [Dizionario](../../database/dictionary/tables/chat_turn.json) alla 221. Perdita della risposta al riscontro non autorizza il reinvio del comando. Stato di lettura separato.

[Chiarimento](../../../apps/backend/src/dante/modules/chat/clarification.py) · Il selettore conserva i riferimenti candidati. [Contesto](../../../apps/backend/src/dante/modules/chat/context.py) cerca la coppia negli antenati del turno attivo anche oltre la finestra recente. Le risposte testuali riportano solo la voce storica attribuibile. Per i [piani settimanali](../../../apps/backend/src/dante/modules/chat/week.py) la preferenza può usare il riscontro della superficie corrente. La conferma richiede ancora il riferimento esplicito. [Azioni](../../../apps/backend/src/dante/modules/chat/actions.py) distingue ricerca, anteprima e applicazione. Il consenso precedente non si trasferisce alla nuova proposta.

[H03](../../architecture/ai/43-low-level-design/profili-operativi.md#h03) · [H07](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [B02](blocchi.md#b02) · [B07](blocchi.md#b07)

**Perimetro** — `W/remote.ts, conversation.tsx, ai-surface.tsx, controls.tsx, composer.tsx, thread.tsx, markdown.tsx, reading.ts, chat.css, surface-types.ts, home-page.tsx, home-shell.tsx, routes/_app.home.tsx`

Due viste, bozza, lettura paginata, caching circoscritto, BroadcastChannel e polling. remote.ts associa un 422 ignoto a length. Il cambio di vista non deve replicare l’invio.

**Intervento** — Conservare geometria inclusi 840 px del compositore espanso. Tipizzare errori e aggiornamenti per singolo esito. Riancorare elenco, focus, IME e selezione. Validare chiave di sessione e versione presentata.

**Dati e dipendenze** — Dipende da 04. Invalidare dati e citazioni in cache dopo ritiro o cambio identità. Nessuna persistenza aggiuntiva del testo nel browser.

**Regressioni e prove richieste** — [chat-transport.test.ts](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts), [home-page.test.tsx](../../../apps/web/src/features/home/ui/home-page.test.tsx), [home-chat.spec.ts](../../../apps/web/e2e/auth/home-chat.spec.ts). Distinguere 422 temporale, citazione ritirata, due schede e timeout. Serve ispezione reale UI.

**Limite di rientro** — Disabilitare nuova presentazione, conservare rilettura e gestione incarichi dovuti.

<a id="g06"></a>

## 06 · Regia del turno · REPLACE

[Regia P1, P2 e P3](registro.md#regia-percorsi). [Chat](../../../apps/backend/src/dante/modules/chat/service.py) termina i controlli delle continuazioni prima di chiedere a [Intelligence](../../../apps/backend/src/dante/modules/intelligence/application/turn_policy.py) quali parti ammettono interpretazione. [Conoscenza personale](../../../apps/backend/src/dante/modules/memory/admission.py) ricostruisce le due proiezioni di una richiesta mista. [Disponibilità](../../../apps/backend/src/dante/modules/chat/availability.py) confronta la domanda aperta con la ricevuta. La regia applica [la revisione delle sole dipendenze](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) senza riaprire parti ritirate, bloccate o non supportate.

[Riesame della regia](registro.md#regia-copertura-effettiva). La scelta fra grammatica locale e [interpretazione verificata](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) precede il passaggio al dominio. [Protezione](../../../apps/backend/src/dante/modules/chat/protected_content.py) applicata anche alla preparazione. [Quantità](../../../apps/backend/src/dante/modules/chat/quantity_reports.py) distingue una richiesta completa, una incompleta con obiettivo e una possibile continuazione. [Rilettura delle spiegazioni](../../../apps/backend/src/dante/modules/chat/history.py) limita l’uso al campo decisivo. [Composizioni correnti e storiche](registro.md#composizioni-home-attuali).

[Confronto con limiti dichiarati](registro.md#percorsi-rimanenti) · [interpretation_routes](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) distingue il confronto dalla domanda di disponibilità. [availability_language](../../../apps/backend/src/dante/modules/intelligence/application/availability_language.py) mantiene gli orari incompleti fuori dalle letture.

[Regia e referente condiviso](registro.md#revisione-regia) · [home_route](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) applica le condizioni dei percorsi strutturati e del titolo. [coordinated_turn](../../../apps/backend/src/dante/modules/intelligence/application/coordinated_turn.py) registra la dipendenza per l’identità. Calendario e Conoscenza personale usano la stessa [finestra di attività](../../../apps/backend/src/dante/modules/temporal/activity_window.py). Il titolare della conoscenza ripete la verifica prima di salvare.

[Gruppi misti](registro.md#gruppi-misti) · G06, G07, G08, G14, G17 e G18. [coordinated_turn](../../../apps/backend/src/dante/modules/intelligence/application/coordinated_turn.py) delimita le direttive, verifica la proiezione calendario e costruisce il grafo. [admission](../../../apps/backend/src/dante/modules/memory/admission.py) ricostruisce le dichiarazioni personali e verifica il confine del veto. [service](../../../apps/backend/src/dante/modules/chat/service.py) usa l’anteprima nativa singola o di gruppo. [owner](../../../apps/backend/src/dante/modules/memory/owner.py) rivalida la fonte sotto blocco e pubblica una sola revisione personale.

[Durate e parti indipendenti](registro.md#durate-e-parti) · G06, G07, G08, G14, G17 e G18. `duration_language` verifica le quantità complete. `timeline_intent` riconosce le coordinate anticipate e i vincoli sullo spostamento singolo. `change_intent` applica i limiti dell’operazione. `preference_parts` mantiene l’ordine originale della fascia. `turn_policy.exclusion_parts` e `memory.admission` condividono i connettivi. Il veto locale ha precedenza sul salvataggio. La [regia dei modelli](../../architecture/ai/43-low-level-design/regia-modelli.md) distingue le composizioni convalidabili dalle ricevute storiche.

[Copertura delle richieste](registro.md#copertura-richieste) · `turn_graph.py` separa la domanda sul significato da una richiesta diretta. `timeline_intent.qualified` controlla la portata del soggetto anche per preferenze e spostamenti. `interpretation_routes.restricted` può trattenere una richiesta incompleta su più frasi. In `C/service.py` il controllo precede il dialogo anche in modifica e citazione. Solo una proiezione completa può passare a uno dei [tre interpreti a segmenti](../../architecture/ai/43-low-level-design/regia-modelli.md). Per il titolo di una proposta di calendario vedere [G14](#g14).

[Chiarimento locale](registro.md#chiarimento-locale) · In `chat.service.admit` il limite di `interpretation_routes.restricted` conserva la richiesta dei parametri di `timeline_intent.incomplete` per il comando diretto. La risposta locale non apre una delega.

[Vincoli e rettifiche](registro.md#regia-operazioni) · Il grafo propaga l’indisponibilità dei limiti oltre i gruppi. `C/facts.py` espone l’intervallo civile comune a lettura e simulazione. `C/recording_plan.py` riesamina una proposta interna su obiettivo esplicito con il totale K46. L’attivazione in chat resta distinta.

[H01](../../architecture/ai/43-low-level-design/profili-operativi.md#h01) · [H04](../../architecture/ai/43-low-level-design/profili-operativi.md#h04) · [H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H06](../../architecture/ai/43-low-level-design/profili-operativi.md#h06) · [H07](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [B03](blocchi.md#b03)

**Perimetro** — `C/service.py admit/execute/complete, C/planner.py prepare, I/application/dialogue.py, dispatch.py, strategy.py`

Ordine di condizioni e primo Reply utile nel servizio. Dialogue decide per un turno proiettato. Non rappresenta contemporaneamente lettura, correzione, seguito e spesa.

**Intervento** — Una regia Intelligence per clausole, dipendenze, indivisibilità, prove, P1/P2/P3 e riapertura minima. Chat resta proprietaria di ammissione conversazionale e proiezione. Mantenere annullamento, conflitto e limiti.

**Dati e dipendenze** — 03–05, 07–09. Tradurre storico e stati terminali senza riaprire turni o rigiocare comandi.

**Regressioni e prove richieste** — [test_dialogue_turn](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py), [test_dialogue_routing](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py), [test_paired_home_and_laboratory](../../../apps/backend/tests/integration/database/test_home_chat.py). Negazione su un solo ramo, dipendenza irrisolta, ripetizione concorrente.

**Limite di rientro** — Confronto puro senza spesa né effetti. Prima del primo stato non leggibile tornare al percorso precedente, dopo mantenere lettore nuovo.

[Discussione Home](registro.md#dialogo-esempi) · H06. Comando citato, esempio con prefisso negato e riesame di una proposta nativa restano nel dialogo. Prove degli effetti su PostgreSQL e verifica reale del testo su ingressi sintetici.

<a id="g07"></a>

## 07 · Interpreti nativi e modello · REFACTOR

[Obiettivo settimanale](registro.md#obiettivo-settimana) · `weekly_language` compone periodo, traguardo, eventuale aggiunta, soggetto e restrizioni IT/EN. Solo il riferimento verificato in Home determina quali sessioni leggere. La ricerca di tempo libero conserva l’intera durata.

[Spazio libero](registro.md#spazio-settimana) · `availability_language` distingue il tempo richiesto dalla durata che descrive un oggetto. `turn_policy` verifica l’intero turno prima della lettura della settimana o di una durata senza aggettivo entro la fascia. `turn_results` verifica il tempo ancora utilizzabile e le discontinuità. Nessuna estensione del mandato di monitoraggio o del profilo P2.

[H06](../../architecture/ai/43-low-level-design/profili-operativi.md#h06) · [H07](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [H13](../../architecture/ai/43-low-level-design/profili-operativi.md#h13) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [B03](blocchi.md#b03) · [B11](blocchi.md#b11)

**Perimetro** — `I/application/{intent,change_intent,timeline_intent,week_intent}.py, C/ask.py, preferences.py`

Parser IT/EN per forme circoscritte, rifiuto di alcuni incompleti, estrazione di un frame mascherato. Un formato valido non risolve la portata.

**Intervento** — Conservare le regole precise come riconoscitori P1. P2 deve restituire segmenti, provenienza, riferimenti, residui, condizioni e negazioni. Ricostruire sul server la richiesta ammessa e verificare ciò che resta fuori schema.

**Dati e dipendenze** — 06 e 08. Nessuna reinterpretazione operativa retroattiva di cronologia o testo citato.

**Regressioni e prove richieste** — [test_home_dialogue](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners](../../../apps/backend/tests/integration/database/test_home_chat.py). Rettifica a sola anteprima, giorno ambiguo, schema corretto con oggetto inventato.

**Limite di rientro** — In assenza di copertura chiedere il dato indispensabile o limitarsi all’esito ammesso.

[Durata e ora locale](registro.md#tempo-chiarimenti) · H05. La risoluzione temporale di piattaforma distingue ora mancante e ripetuta per fascia e termine. La risposta conserva la lettura indipendente.

<a id="g08"></a>

## 08 · Prompt e interpretazione strutturata · REPLACE

[H07](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B03](blocchi.md#b03) · [B04](blocchi.md#b04)

**Perimetro** — `I/adapters/outbound/model/home.py SYSTEM, I/application/{strategy,structured_output}.py, I/contracts/model_access.py`

Prompt generale nell’adattatore, regole di forma per compiti specifici, validazione strutturale indipendente disponibile. Il prompt non è una politica di autorizzazione.

**Intervento** — Sostituire la costruzione delle istruzioni con manifesto versionato per ruolo, schema, prove e operazioni consentite. Mantenere validatore e controllo semantico separati. Risposta formulata da risultati verificati. REPLACE riguarda la costruzione delle istruzioni e il contratto di interpretazione. Preservare il dialogo testuale autorizzato. Un formato operativo non diventa obbligatorio per una risposta libera.

**Dati e dipendenze** — 07, 09 e 12. Identificare versioni per i tentativi in corso. Non importare testo privato nei log.

**Regressioni e prove richieste** — [test_model_access_runtime](../../../apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py), [test_home_dialogue](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py). Chiavi duplicate, schema non supportato, troncamento e istruzioni in un titolo.

**Limite di rientro** — Rifiuto chiuso o formulazione nativa su fatti già provati.

<a id="g09"></a>

## 09 · Composizione del contesto · REFACTOR

**H08 · [Contesto e fonti](registro.md#contesto-fonti).** Il pianificatore Home verifica gli originali e ricompone una vista parziale se perde un gruppo facoltativo indipendente. Il compositore ricostruisce le garanzie dichiarate. Il registro dei tentativi verifica la versione ammessa del turno e la corrispondenza tra destinatario, vista e manifesto fino al rilascio. Il controllo dei tempi effettivi e di conoscenza precede il confronto delle revisioni. Restano da estendere acquisizione e ricomposizione tra fonti H10/H17 e il passaggio a H09 per le famiglie aperte.

**H08 · cambio di destinatario e riapertura.** [Audience](../../../apps/backend/src/dante/modules/intelligence/application/context_composition.py) richiede piano, fonte canonica e campi autorizzati per la nuova destinazione. Il lettore opera nel perimetro assegnato alla destinazione. La proiezione non abilita l’invio. [Recupero di un ramo](../../../apps/backend/src/dante/modules/chat/retrieval.py) dopo una copia ripristinata in quarantena richiede il riferimento indipendente aggiornato. [Manifesto v3](../../../apps/backend/src/dante/modules/memory/evidence.py) vincola anche la revisione del ramo e le impronte del materiale indicizzato. La ricerca ricontrolla la versione nello stesso comando SQL che ordina i candidati. [Limiti e prove](registro.md#prove-h08-13).

**H08 · conversazioni private.** [Lettura del ramo e ritiro dei contributi](../../../apps/backend/src/dante/modules/chat/history.py) verificano la catena corrente sotto blocco della conversazione. Il ricalcolo usa solo le misure autorizzate rimaste. [Prova di revoca](registro.md#prove-h08-8). [Interazioni Home](../../frontend/home/chat.md) e [riferimenti ai corsi](../../../apps/backend/src/dante/modules/chat/courses.py) collegano le viste di G05 alle letture protette. [Sintesi](../../../apps/backend/src/dante/modules/chat/summaries.py) con consenso di account, isolamento bidirezionale e ricostruzione alla lettura. Il [controllo del ripristino](../../../apps/backend/src/dante/modules/memory/evidence.py) include consenso e perimetro delle conversazioni. Richiede ancora la custodia indipendente del riferimento aggiornato. [Prove](registro.md#prove-h08).

**H08 · disponibilità.** [Interpretazione](../../../apps/backend/src/dante/modules/intelligence/application/interpretation.py) e [proiezione](../../../apps/backend/src/dante/modules/intelligence/application/turn_results.py) legano il profilo di prova alla busta di soli segmenti. La [lettura locale](../../../apps/backend/src/dante/modules/chat/availability.py) richiede il manifesto della base corrente prima di formulare una conclusione. [Evidenza distinta](registro.md#prove-h08-12).

**H08 sul candidato.** [Contesto](../../../apps/backend/src/dante/modules/intelligence/application/context_composition.py) lega lavoro, bisogni, strategie, proiezione e manifesto alle classi di `contracts/context.py`. [Ledger](../../../apps/backend/src/dante/modules/chat/ledger.py) mantiene l’associazione con i tentativi durante il lavoro. Una risposta richiede anche il riscontro del tentativo selezionato. Resta distinto il registro persistente di addebito. Nessuna copia aggiuntiva del prompt nel database. [Letture fattuali](../../../apps/backend/src/dante/modules/chat/facts.py) e [sessioni](../../../apps/backend/src/dante/modules/temporal/recorded_total.py) interrogano Temporal senza passare dal profilo di memoria. [Stato](registro.md#presentazione-home).

[H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H10](../../architecture/ai/43-low-level-design/profili-operativi.md#h10) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B03](blocchi.md#b03) · [B09](blocchi.md#b09)

**Perimetro** — `C/context.py, planner.py, I/application/conversation.py, I/contracts/context.py`

RECENT=24 e MAX_SIGNALS=48, selezione, citazioni e impronte con ricontrollo. Un campione del ramo non dimostra l’assenza di un fatto.

**Intervento** — Piano di prova per bisogno e destinatario. Raggruppare regola, eccezione e rettifica. Calcolare busta serializzata e margini dopo schema e output. Verificare nuovamente prima dell’esposizione.

**Dati e dipendenze** — 04, 10, 11, 12. Invalidare le proiezioni obsolete. Le sintesi non diventano fonti indipendenti.

**Regressioni e prove richieste** — [test_context_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_context_contracts.py), [test_history_pressure](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_context_source_rechecked_before_exposure_and_publication](../../../apps/backend/tests/integration/database/test_home_chat.py). Revoca tra composizione e dispatch, gruppo eccedente il budget.

**Limite di rientro** — Ridurre con proiezione esatta o astenersi. Vietato tagliare un divieto.

<a id="g10"></a>

## 10 · Ricerca e navigazione native · ADAPT

[H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H10](../../architecture/ai/43-low-level-design/profili-operativi.md#h10) · [H17](../../architecture/ai/43-low-level-design/profili-operativi.md#h17) · [B09](blocchi.md#b09)

**Perimetro** — `S/application.py, contracts.py, ports/query.py, public.py, I/contracts/{semantic_query,retrieval}.py, C/history.py library`

Registro SearchFamilyRegistry, garanzie e controllo di eleggibilità. Ricerca conversazioni separata. In Home, `C/retrieval.py` compone `SearchApplication` per R1 nel solo ramo privato. Verifica prima la richiesta invariata e poi l’intero gruppo di riferimenti. `I/application/conversation.py` deduplica prima del limite e conserva le rettifiche. `I/application/source_pages.py` ed `evidence.py` distinguono pagine acquisite, fonti chiuse e permesso di contare.

**[Edizioni e rettifiche](registro.md#ripresa-incarichi).** `I/application/evidence.py` separa l’adozione del titolare dalla revisione tecnica della raccolta. `source_pages.py` blocca la lettura incompleta prima che una rettifica mancante possa generare iniziative. Quando il titolare fornisce un programma strutturato, `chat/plan_method.py` applica le clausole alla revisione del problema. `chat/recording_plan.py` rilegge l'adozione per le simulazioni sul residuo. `watches/opportunities.py` la controlla per le copie della stessa proposta e `watches/suggestions.py` confronta il risultato con il calendario e la decisione corrente. [Programmi e scadenze](registro.md#scelta-programmi) · `chat/programs.py` verifica il ramo e il giorno dei riferimenti forniti dal titolare. `evidence.py` verifica i termini riferiti e le rettifiche. Mancano ancora un produttore installato di programmi e il collegamento al linguaggio libero in Home. Gli ingressi documentali restano rinviati. Il [laboratorio](../../../apps/backend/tooling/ai_lab/retrieval.py) misura separatamente le perdite fra ricerca e risposta.

Per la [lettura congiunta](registro.md#letture-perimetro), `integrations/availability.py` collega piano H08, lettura H17 e decisione circoscritta sulla fascia. Non abilita connettori remoti. In `C/adaptation.py` la stima descrittiva rivalida la concessione e la popolazione prima di consultare le registrazioni. La consegna richiede una nuova lettura.

[Passaggio H10 a H08](registro.md#letture-h10) · [Piano per fonte](../../../apps/backend/src/dante/modules/intelligence/application/proof_plan.py) e [lettura mensile](../../../apps/backend/src/dante/modules/chat/session_proof.py). Verificare insieme `facts.answer`, `monthly_goal.project` e `recording_plan.recompute_month`. Il ricalcolo non concede facoltà di modifica.


**Intervento** — Registrare solo fonti ammesse, conservare identità e garanzie delle famiglie, paginazione e risoluzione proprietaria. Integrare nel piano di prova senza attribuire facoltà di comando.

**Dati e dipendenze** — 09, 11 e 17. Riferimenti stabili. Nessuna copia di testi privati in un nuovo catalogo per default.

**Regressioni e prove richieste** — search/[test_application](../../../apps/backend/tests/unit/modules/search/test_application.py), [test_retrieval](../../../apps/backend/tests/unit/modules/intelligence/test_retrieval.py), [test_semantic_query](../../../apps/backend/tests/unit/modules/intelligence/test_semantic_query.py), [test_reference_resolution](../../../apps/backend/tests/unit/modules/intelligence/test_reference_resolution.py). Omonimi fra account, conteggi e pagine parziali.

**Limite di rientro** — Escludere la fonte, esplicitare la copertura parziale.

<a id="g11"></a>

## 11 · Derivati, ricerca delle prove e indice · NEW

[Proiezioni](registro.md#rientro-proiezioni) · C26-05. Nella ricerca sintetica `advance` interdice subito una popolazione superata. `switch` sostituisce la configurazione sullo stesso insieme autorizzato dopo la verifica della generazione qualificata. In Home rimane attivo il lettore lessicale PostgreSQL.

[Percorsi locali](registro.md#percorsi-locali) · D · Dopo la ricostruzione verificare separatamente il valore e la sua fonte. Un sostegno con radice ritirata non spiega la rettifica.

G11 conserva l’origine delle decisioni obbligate o automatiche anche quando cambia lo stimatore. [Verifica fra versioni](registro.md#continuita-versioni).

[H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H09](../../architecture/ai/43-low-level-design/profili-operativi.md#h09) · [H10](../../architecture/ai/43-low-level-design/profili-operativi.md#h10) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B09](blocchi.md#b09)

**Perimetro** — `I/contracts/retrieval.py, I/application/conversation.py, tooling/ai_lab/retrieval.py`

[Ricostruzione delle proiezioni](registro.md#generazioni-proiezioni) · G11 verifica ramo, sintesi e indice lessicale insieme al riscontro del proprietario personale. G29 verifica anche [copia](../../../apps/backend/src/dante/modules/integrations/mirror.py), [giornale](../../../apps/backend/src/dante/modules/integrations/journal.py) e [ritiro](../../../apps/backend/src/dante/modules/integrations/synchronization.py) sulla stessa transazione. Le ricevute degli effetti restano autonome.

[Ricerca privata e ripristino](registro.md#letture-h10) · Il GIN di PostgreSQL è mantenuto dal titolare, con verifica della generazione nella copia isolata. La selezione per codici usa anche la descrizione prima del limite. Il laboratorio prova la fusione per origine, versione e passaggio. Restano esclusi indici personali esterni e ricerca vettoriale in Home.

**Intervento** — Ricerca esatta e testuale, chiusura delle dipendenze, stato dell’indice per sorgente, generazione, cancellazione e ricostruzione verificabile. Vettori solo nel confronto B se scatta il criterio.

**Dati e dipendenze** — 10, 17–18 e 25. Ricostruire da fonti lecite, invalidare prima della pulizia. Nessun recupero dal testo eliminato.

**Regressioni e prove richieste** — [test_retrieval](../../../apps/backend/tests/unit/modules/intelligence/test_retrieval.py) e [test_dialogue_lab](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py) sono punti di partenza. Provare revoca durante reindicizzazione, ACL su risultati e ranking, ritardo dell’indice.

**Limite di rientro** — Ignorare la proiezione non allineata e consultare il proprietario.

<a id="g12"></a>

## 12 · Gateway e adattatori · REFACTOR

[H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H22](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [B04](blocchi.md#b04) · [B13](blocchi.md#b13)

**Perimetro** — `bootstrap/intelligence.py, I/application/{model_access,cancellation,attempts}.py, I/ports/{model_access,provider_adapter}.py, I/adapters/outbound/model/, I/route_config.py`

Runtime, configurazione identificata, adattatori Responses e Gemini, trasporto Home distinto, cancellazione e controllo dell’uso. Il planner istanzia anche il runtime.

**Intervento** — Un’unica ammissione per capacità, finalità, classe dati, zona e budget. Tenere separati i protocolli. Validare risposta prima della consegna. Ogni ripiego ricostruisce il contesto ammesso.

**Dati e dipendenze** — 03, 08, 09, 13–15. Mantenere impronta della configurazione e lettura delle vecchie ricevute.

**Regressioni e prove richieste** — [test_model_access_runtime](../../../apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py), [test_route_config](../../../apps/backend/tests/unit/modules/intelligence/test_route_config.py), [test_gemini_interactions_adapter](../../../apps/backend/tests/unit/modules/intelligence/test_gemini_interactions_adapter.py), [test_openai_responses_adapter](../../../apps/backend/tests/unit/modules/intelligence/test_openai_responses_adapter.py), [test_provider_transport_boundaries](../../../apps/backend/tests/unit/test_provider_transport_boundaries.py). Rotta dormiente, rifiuto e cancellazione prima dell’uscita.

**Limite di rientro** — Spegnere il binding, nessuna uscita alternativa implicita.

<a id="g13"></a>

## 13 · Composizione concreta duplicata nella chat · REMOVE

[H04](../../architecture/ai/43-low-level-design/profili-operativi.md#h04) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H22](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [B04](blocchi.md#b04)

**Perimetro** — `C/planner.py policy_for.option, riferimenti Home in C/service.py e ledger.py`

La logica della chat seleziona ruoli concreti, istanzia ModelAccessRuntime e usa direttamente tariffa e flag del trasporto.

**Intervento** — Ritirare questa responsabilità dalla chat dopo la parità del punto 12. Conservare il profilo Home isolato e i vincoli specifici. Non eliminare planner, ledger o adattatori in blocco.

**Dati e dipendenze** — 12, 14 e 15. Drenare tentativi e conservare decoder delle revisioni pendenti. Nessuna seconda invocazione di confronto.

**Regressioni e prove richieste** — [test_home_dialogue](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [test_dialogue_routing](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py), [test_paired_home_and_laboratory](../../../apps/backend/tests/integration/database/test_home_chat.py). Vincolo esclusivo Home e nessuna promozione di binding di laboratorio.

**Limite di rientro** — Prima dello scambio una sola factory abilitata. Dopo il ritiro bloccare nuovi invii in caso di divergenza.

<a id="g14"></a>

## 14 · Configurazione e destinazioni · ADAPT

[Percorsi locali](registro.md#percorsi-locali) · F · Verificare che due canali concorrenti riconcilino una sola prova sul tentativo originario, anche dopo il ritiro della chat.

[Composizione Home](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py). I ruoli e il limite di proiezione derivano dalla composizione qualificata. Il catalogo corrente deve corrispondere sia all’ammissione sia all’invio. [Ritiro totale o parziale](registro.md#continuita-versioni).

[H03](../../architecture/ai/43-low-level-design/profili-operativi.md#h03) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H26](../../architecture/ai/43-low-level-design/profili-operativi.md#h26) · [B01](blocchi.md#b01) · [B04](blocchi.md#b04)

**Perimetro** — `config/intelligence/revisions/, I/adapters/outbound/model/{pricing,provider_http,home,openai_sdk,gemini_http}.py, infra/compose/uat-chat.yaml`

Home opt-in con DANTE_UAT_CHAT_ENABLED e percorso di chiave. Responses, ruoli luna/terra/sol, senza strumenti remoti o stato conversazionale provider. Astra nel tariffario non implica attivazione.

[Controllo del trasporto](transizione.md#trasporto-home) · G14 e G30. Dopo la presa e prima del trasferimento ricontrollare librerie, tentativi e validità temporale se prevista. La [prova PostgreSQL](registro.md#qualifica-trasporto) conserva la lettura delle registrazioni pregresse e l’accesso all’agenda.

[Composizione del titolo](registro.md#titolo-vincolato) · G06, G09, G12, G14 e G30. `timeline_intent.Frame.payload` proietta il solo campo `utterance`. `interpretation_profiles.CalendarProfile` separa il titolo dai profili a segmenti. `home_gateway`, `context_composition` e l’adattatore Home condividono il contratto effettivo. `chat.ledger.Job.matches` rilegge la fonte all’invio e alla pubblicazione. [Condizioni di attivazione](../../architecture/ai/43-low-level-design/regia-modelli.md#titolo-calendario).

**Intervento** — Inventario versionato per servizio e trattamento, separazione ambiente e qualificazione per profilo. Preservare nessun retry implicito e trasporto sostituibile. Il supporto ibrido richiede profili qualificati.

**Dati e dipendenze** — 12, 15, 26. Conservare revisioni e scadenze. Nessuna copia di segreti o abilitazione automatica.

**Regressioni e prove richieste** — [test_route_config](../../../apps/backend/tests/unit/modules/intelligence/test_route_config.py), [test_openai_sdk_transport](../../../apps/backend/tests/unit/modules/intelligence/test_openai_sdk_transport.py), [test_gemini_http_transport](../../../apps/backend/tests/unit/modules/intelligence/test_gemini_http_transport.py), [test_uat_tunnel_config](../../../apps/backend/tests/test_uat_tunnel_config.py). Verificare con sostituti credenziale assente e destinazione vietata.

**Limite di rientro** — Disabilitare uscita. Le letture locali ammesse rimangono disponibili.

<a id="g15"></a>

## 15 · Autorità contabile per turno · REPLACE

[Ultimo controllo di uscita](registro.md#riesame-trasversale) · G12/G15/G16. La [quota](../../../apps/backend/src/dante/modules/chat/quota.py) acquisisce anche la generazione di recupero. Il [registro dei tentativi](../../../apps/backend/src/dante/modules/chat/ledger.py) rivalida la presa confermata prima del trasporto. Il controllo esige la stessa revisione e lo stesso tentativo, compresa la seconda chiamata. Nessuna seconda prenotazione.

[H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H22](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [B04](blocchi.md#b04) · [B05](blocchi.md#b05)

**Perimetro** — `C/ledger.py lock_budget, affordable, claim, settle, aggregate, I/application/attempts.py, pricing.py`

Lock monetario globale, SUM dei charge dei turni, limite UAT 10 USD e 0,10 USD per turno. Tariffa e token per attempt. Una somma storica serializzata cresce col volume e non governa lavoro fuori chat.

**Intervento** — Registro economico per ambito, periodo, risorsa e tentativo, riserve atomiche, costo certo e massimo residuo, rettifiche idempotenti. Conservare precisione e divieto di rete sotto lock.

**Dati e dipendenze** — 12, 14, 24. C22-08. Importare dettagli o apertura di saldo per importi senza dettaglio. Mai sommare turno e tentativi. Tenere esposizioni ignote anche dopo delete.

**Regressioni e prove richieste** — [test_provider_accounting_and_restart](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_dialogue_lab](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py). Competizione sull’ultima unità, doppia ricevuta tardiva, cambio periodo e rettifica sopra tetto.

**Limite di rientro** — Fermare nuove spese. Dopo primo costo autonomo solo riconciliazione compatibile e correzione in avanti.

<a id="g16"></a>

## 16 · Esecuzione breve e recupero · REFACTOR

[H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B05](blocchi.md#b05)

**Perimetro** — `C/api.py BackgroundTasks, service.py complete, ledger.py recover/recovery_worker, bootstrap/lifespan.py`

Task dopo ammissione e, in LOCAL e UAT, recupero di turni creati da oltre 90 secondi, fino a 100 per scansione con lock e skip_locked e attesa di 30 secondi fra scansioni. Recupera stati senza ripetere l’invio. Non garantisce una promessa differita.

**Intervento** — Tenere il percorso breve per lavoro locale al turno. Separare proprietà dei tentativi, recupero contabile e lavoro dovuto. Un solo recuperatore autorizzato per generazione.

**Dati e dipendenze** — 15, 20, 25. Drenare task e classificare le prese attive prima dello scambio. Nessuna conversione di pending in incarico.

**Regressioni e prove richieste** — [test_provider_accounting_and_restart](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_dialogue_turn](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py). Arresto fra ammissione, dispatch e pubblicazione. Esito tardivo dopo stop.

**Limite di rientro** — Bloccare nuove prese, mantenere regolazione e stop.

<a id="g17"></a>

## 17 · Preferenze esplicite · REFACTOR

[Riesame degli ingressi](registro.md#audit-ingressi). Chat conserva il turno intero e prepara gli esiti leggibili. Memory ricostruisce le dichiarazioni dalla fonte, controlla proprietario, revisioni e soggetti, poi registra ogni gruppo con una sola ricevuta. I riferimenti relativi alle opzioni restano letture di Chat su dati Temporal. Il valutatore Temporal conserva in esclusiva il conteggio dei candidati e le regole del cambio d’ora.

**[Ingresso personale](registro.md#ammissione-turno).** La [regia](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) verifica la partizione diretta e l’istante. La [proiezione](../../../apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) confronta la vista ricevuta e il turno destinato al proprietario. Il [proprietario](../../../apps/backend/src/dante/modules/memory/owner.py) verifica la fonte ammessa e quella registrata prima di accettare preferenze e orari. La [misura riferita](../../../apps/backend/src/dante/modules/memory/episode_quantities.py) resta un contratto interno.

**[H08 → H09](registro.md#ponte-memoria).** [Ammissione](../../../apps/backend/src/dante/modules/memory/admission.py) ed [esecuzione](../../../apps/backend/src/dante/modules/memory/owner.py) verificano la dichiarazione e la risposta della persona per una sola attività. [Percorso corrente](produttori.md#memoria-b08). La descrizione iniziale sotto rimane la base di confronto.

[H09](../../architecture/ai/43-low-level-design/profili-operativi.md#h09) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B08](blocchi.md#b08)

**Base storica G17.** La revisione 205 sostituiva l’intero livello. Nel [percorso corrente](produttori.md#memoria-b08), la 215 distingue i campi e la 224 aggiunge le esclusioni indipendenti. [Il titolare](../../../apps/backend/src/dante/modules/memory/owner.py) rivalida la proposta o ricostruisce il divieto dalla fonte diretta.

**Intervento** — Lettore compatibile C09-08 e semantica per campo. Un temporaneo mancante eredita. Una base mancante resta non specificata. Conservare persona, zona, periodo e revisione.

**Dati e dipendenze** — 24 e 18. Importazione per account, persona, attività e livello. Nessun MASK inventato. Valore di pausa nullo trattato secondo il lettore storico, senza nuovo consenso.

**Regressioni e prove richieste** — [test_private_memory_declarations_and_civil_week_expiry](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py), [test_live_day_and_confirmed_memory_across_private_branches](../../../apps/backend/tests/integration/database/test_home_chat.py). Correzione parziale, cambio fuso, pausa e scadenza.

**Limite di rientro** — Prima della prima sospensione per campo ripiegare solo se equivalente. Poi lettura compatibile e blocco scritture incompatibili.

<a id="g18"></a>

## 18 · Memoria B+C e ritiro · NEW

[Vincoli e preferenze coordinate](registro.md#vincoli-dichiarati) · G06 e G18. `chat.protected_content` controlla il perimetro di esclusione. `chat.protected_intake` separa la clausola e ammette la dichiarazione solo con permesso e vocabolario locale. `preference_language.DECLARATION_START` indica dove cercare. `memory.admission.independent_declarations` conserva la fonte e conta le eccezioni entro il limite di `memory.claims.Profile`. Il titolare ricostruisce tutte le parti prima di scrivere.

[Consolidamento delle scelte](registro.md#lavoro-fasce) · `chat.service.admit` registra il lavoro nella transazione di una scelta ammissibile. `bootstrap.lifespan` governa `memory.period_work`. Per acquisizione, esame e pubblicazione seguire `claim`, `prepare`, `evaluate` e `publish`. `memory.period_choices` ricontrolla la fonte nelle viste. `memory.owner` verifica nuovamente l’adozione e applica i controlli. `memory.evidence.rebuild` scarta questa proiezione ricostruibile. Schema e accessi in [237](../../database/README.md#deferred-period-review).

[Verifica puntuale](registro.md#presa-fasce) · `period_choices._ASSIGNED_DECISION` richiede la presa corrente e arresta la risalita al turno richiesto. `_DECISIONS` resta il percorso di insieme. Entrambi usano la stessa verifica di generazione e la stessa proiezione della prova.

[Identità delle misure](registro.md#rilettura-episodi) · In G18, `episode_quantities.reconcile` verifica la posizione univoca di ogni osservazione ammessa. `progress.read` usa `measurements.verify_activity_quantity` anche per l’assenza del risultato nelle dimensioni richieste.

[Stime mirate](registro.md#stime-mirate) · G18 usa `period_choices.suggestions` per l’inventario e limita la vista con `target` nel dettaglio della chat e nelle conferme. `MemorySettings` interrompe il riepilogo se la deduzione cambia durante la verifica.

[Soggetto e destinazione del tempo](registro.md#preferenze-personali) · G17 separa nome, predicato e dimensioni in `preference_parts`. La vista mascherata segue `interpretation_routes`. G18 usa `preference_language.native_match` anche per le costruzioni con azione e decorrenza, con un solo controllo delle dimensioni in `memory.admission`. I segnali di cautela orientano il trasporto senza autorizzare il salvataggio.

[Riferimenti di preferenza](registro.md#riferimenti-misti) · G17 distingue il rinvio dal nome. G18 collega la dichiarazione alla ricevuta sul turno padre e verifica supporto, identità e applicabilità sia nella risoluzione sia all’adozione. Il controllo distruttivo e la lettura per titolo non ereditano quel collegamento. La domanda di totale senza titolo segue la stessa classificazione di lettura privata della domanda esplicita.

Per gli [orari con rinvio di preferenza](registro.md#riferimenti-misti), personal.recognize abilita la partizione contestuale quando esiste un turno padre. Solo la parte relativa può usarlo. contributions.habit ricostruisce le dichiarazioni e owner verifica il collegamento prima dell’unica revisione.

Nei [rinvii con parti in ordine variabile](registro.md#riferimenti-misti), preference_parts conserva le posizioni nel testo originale. memory.claims.ordered_evidence verifica segmenti, ruoli e legami fra dichiarazione, rettifiche ed eccezione prima della risoluzione del soggetto. Le citazioni prive di posizione continuano a richiedere un riscontro univoco.

Per le [rettifiche alternate](registro.md#rettifiche-orari) memory.habits.bundle raccoglie tutte le dichiarazioni originali e verifica anteriorità e unicità di ogni bersaglio. Lo stesso metodo si applica al gruppo autonomo e alle parti che accompagnano una preferenza.

Per le [righe autonome](registro.md#dichiarazioni-congiunte) memory.habits.combined consente la separazione su righe diverse soltanto tra parti autonome. Il controllo negativo delle citazioni rimane comune. Le coordinate e le riletture usano la fonte intatta.

La [regia dei qualificatori](registro.md#preferenze-personali) conserva i ruoli contigui per il percorso mascherato e i rinvii locali. Per la [misura riferita](registro.md#misure-home) anche il confronto privato passa da interpret_report prima di ammettere un incremento in attesa.

[Richieste miste](registro.md#atti-misti) · G17 propone i ruoli con le coordinate originali. G18 verifica la partizione e i letterali in `memory.admission` e `memory.claims`. La chat conserva separati il comando, la prova della preferenza e l’effetto dell’esclusione. [Orari rettificati](registro.md#rettifiche-orari) · `memory.habits` conserva la relazione con la proposizione corretta fino alla verifica del titolare. [Direttive residue](registro.md#direttive-residue) · La regia esclude il trasferimento generico quando l’interpretazione della parte personale è incompleta. Il [controllo del titolo](registro.md#preferenza-nel-titolo) usa lo stesso predicato del percorso mascherato.

[Dichiarazioni congiunte](registro.md#dichiarazioni-congiunte) · Home passa i riferimenti di orari e preferenza a memory.owner. La ricevuta comune vincola il ripensamento alle versioni adottate dal turno. Il risolutore ordinario seleziona il valore precedente ancora valido.

**G05 e G18** · [Ritiro delle viste](registro.md#ritiro-viste). La chat risolve la scelta prima di superare il piano. Il processo di pulizia verifica scadenze e sessioni per superficie. La prova autonoma di T2 non è una ricevuta interattiva.

[Recupero Home](registro.md#viste-ripristino) · In quarantena chat.presentation_retention ritira i riscontri importati, memory.evidence verifica l’impronta completa, chat.retrieval controlla il ramo e richiede una decisione finale esterna a transazione conclusa. Interfaccia interna senza riapertura automatica.

[Limite preventivo](registro.md#limite-prossimo) · G17 riconosce l’istruzione in `turn_policy`. Home applica in `service.admit` il limite della testa e lo conserva in `presentation.Record`. G18 lo applica in `memory.owner` e `period_choices`. `week.permits_learning` ferma l’iscrizione. Il canale protetto legge il limite insieme allo stato e la chat web distingue il completamento silenzioso dal fallimento.

[Durate dichiarate](registro.md#durate-dichiarate) · Per l’unità e la quantità seguire `intelligence.application.duration_language`. Per limiti, ordine e prove seguire `preference_language`, `preference_parts` e `interpretation_routes`. `memory.admission` valida e associa la dichiarazione. `chat.series_suggestion` usa il valore solo per proporre uno spazio.

[Eccezioni coordinate](registro.md#eccezioni-collegate) · `preference_language.weekly_exceptions` descrive l’ordine dei campi. `preference_parts` individua il confine interno e ricostruisce le posizioni. `interpretation_routes` verifica il legame. Per le dichiarazioni native indipendenti seguire `memory.admission`.

[Fonti e ammissione](registro.md#fonti-ammissione) · G17 confronta la proiezione con la fonte diretta, G18 rilegge l’identità locale e governa l’effetto. Per la preferenza interpretata seguire `chat.interpretation.binding`, `memory.targets.activities`, `chat.ledger` e `chat.service.complete`. Per quantità e durate seguire `memory.episode_quantities` e `memory.contributions`. Il recupero dei turni non riapre una decisione personale.

[Riuso e motivi](registro.md#riuso-motivi) collega il controllo delle famiglie in `memory/declarations.py`, il confronto privato in `chat/adaptation.py`, la verifica dei campi in `memory/targets.py` e `memory/rules.py` e il ritiro delle proiezioni in `memory/source_derivations.py`. Il calendario verifica separatamente l’esperienza tecnica in `integrations/effects.py`. La proposta di fascia in `memory/period_choices.py` richiede sempre l’adozione esplicita.

**[Continuità del recupero](registro.md#recupero-personale).** `memory/evidence.py` ricontrolla la sequenza durante la lettura del manifesto e ricostruisce le origini per gruppi di bersagli. `memory/owner.py` riconosce i formati storici. Il controllo comune è richiesto anche da `memory/recovery.py` e `chat/retrieval.py`. Per V02 `chat/availability.py` conserva la provenienza dell’offerta. `watches/panel.py` la verifica sia in elenco sia alla conferma. La decisione sull’incarico e il recupero della ricevuta restano ai rispettivi proprietari.

**[Regole civili e provenienza](registro.md#regole-civili).** `memory/targets.py` seleziona le disposizioni visibili prima di paginare. `memory/owner.py` verifica il campo e il termine originale. `access/ui/memory-settings.tsx` distingue la scadenza della voce dal termine di una nuova sospensione. `access/application/memory.ts` rilegge alla transizione. `memory/evidence.py` confronta il tentativo registrato con le identità storiche di `intelligence/home_gateway.py` e la prova di adozione. Nessun recupero dal fornitore durante la lettura.

**[Ritorno dei suggerimenti](registro.md#ritorno-suggerimenti).** `memory/source_derivations.py` riassume le prove ammesse e verifica i rifiuti per significato distinto. `memory/health_store.py` verifica le fonti della selezione in gruppo e alla consegna. Per entrambi i temi `watches/suggestions.py` legge insieme le identità e le revisioni correnti su PostgreSQL. `watches/opportunities.py` esclude i ritorni prima di applicare i limiti e di ordinare. Le copie prive di un riferimento diretto dipendono dalla provenienza fornita alla frontiera del produttore.

**[H09 → H08](registro.md#ponte-memoria).** [Agenda](../../../apps/backend/src/dante/modules/chat/ask.py) e [confronto dei corsi](../../../apps/backend/src/dante/modules/chat/courses.py) applicano l’esclusione per questa risposta prima di recuperare le regole. Il controllo si esaurisce nel turno.

[H08](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [H09](../../architecture/ai/43-low-level-design/profili-operativi.md#h09) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B08](blocchi.md#b08)

**Perimetro** — `C/history.py change, preferences.py, contratti context/retrieval`

**Stato G18.** Per D5 il [controllo sulle finestre](registro.md#f08-tempo) legge anche la [raccolta PostgreSQL](registro.md#f08-persistenza) con dichiarazioni, chiavi e confronti sintetici. Il [servizio Home](../../../apps/backend/src/dante/modules/chat/service.py) distingue il [canale interno](../../../apps/backend/src/dante/modules/chat/protected_intake.py) dal rifiuto ordinario. La [prova D5](registro.md#f08-ingresso) copre autorizzazione, fonte, ricezione in due sessioni e lettura d’agenda autonoma. Restano ingresso pubblico, gestione delle voci nel profilo e consumo qualificato. Il [contenitore impostazioni](../../../apps/web/src/features/access/ui/account-settings.tsx) segue account e sessione anche durante una [decisione in corso](registro.md#profilo-isolamento). Per [D1](chiusura-ai-conoscenza.md#d1) il [titolare degli orari](../../../apps/backend/src/dante/modules/memory/habit_store.py) conserva il valore corrente separato dal rimando. La [ricerca nel profilo](registro.md#ricerca-profilo) passa dal contratto `memoryList` e la [base dell’editor](registro.md#base-editor) resta distinta dalle riletture. La [rettifica concorrente](registro.md#contesa-origine) aggiorna solo la voce corrente. La revisione del rimando segue per cascata, senza riaprire la chat. La cancellazione della chat ritira il collegamento e invalida le proiezioni precedenti. Le regole adottate autonomamente restano gestibili in [Conoscenza personale](../../frontend/app-shell/memory.md). Restano da completare la ricostruzione di tutti i sostegni, il trattamento delle ipotesi e la rettifica transitiva. [Scenari aperti](registro.md#memoria-h09).

**Intervento** — Separare candidato, fatto operativo e regola adottata. Tempo di validità e di conoscenza, sostegni indipendenti, blocco sincrono del riuso e pulizia tracciata. Rispettare oblio esteso.

**Dati e dipendenze** — 17, 20, 24–25. Trasferire solo fonti dimostrabili. Alla cancellazione preservare regole adottate separatamente e obblighi autonomi validi.

**Regressioni e prove richieste** — [test_private_chat](../../../apps/backend/tests/integration/database/test_home_chat.py) e prove memoria esistenti. Aggiungere sostegno unico o indipendente, revoca durante lavoro, ripristino precedente al ritiro.

**Pubblicazione locale concorrente.** Il [controllo Home](../../../apps/backend/src/dante/modules/chat/access.py) acquisisce contesto applicativo e sessione in quest'ordine al termine della lettura. La [prova PostgreSQL](registro.md#ritiro-consegna) verifica l'esito con revoca confermata o annullata durante l'attesa. La [prova di consegna](registro.md#ritiro-finestre) copre autorizzazione al trasporto, proiezione effettiva, ritiro durante la richiesta e prima della pubblicazione, rilettura e conseguenze indirette su Home. Il trasporto di prova è controllato. Il trattamento interno del fornitore resta fuori da questa verifica.

**Limite di rientro** — Bloccare derivati e ricostruire sotto barriera. Mai riaprire da copia obsoleta.

<a id="g19"></a>

## 19 · Stime, scelte e criteri · NEW

[Prove mancanti](registro.md#prove-mancanti) · Il valutatore del mantenimento distingue gli intervalli da verificare dalla parte futura. `Bounds.planning_dose` decide se la quantità è determinata. [recording_plan](../../../apps/backend/src/dante/modules/chat/recording_plan.py) usa la decisione per i minuti attivi accertati. Il calcolo di un margine resta interno, senza estensione del mandato del pianificatore o delle forme ammesse da G07.

[Acquisizione e sostituzioni](registro.md#fonti-stime) · Temporal proietta le origini per le sole richieste di stima. [adaptation](../../../apps/backend/src/dante/modules/chat/adaptation.py) le associa alle versioni prima della descrizione e della rilettura. [estimates](../../../apps/backend/src/dante/modules/intelligence/application/estimates.py) risolve copie e ritiri. [goal_evaluation](../../../apps/backend/src/dante/modules/intelligence/application/goal_evaluation.py) controlla corrispondenze fra popolazioni e unità ammesse. [criteria](../../../apps/backend/src/dante/modules/intelligence/application/criteria.py) mantiene i residui discreti e condivide la conversione razionale con Conoscenza personale.

[Criteri vigenti](registro.md#criteri-vigenti) · `I/application/goal_evaluation.py` valuta revisioni, autorità, dipendenze e misure sulla popolazione consegnata dal titolare. `criteria.py` ordina per classi, confronta pesi espliciti e ricalcola una vista dopo rettifica senza comandi. Gli ingressi di calendario in Home restano quelli ammessi.

[Quantità da simulare](registro.md#basi-piani) · `C/recording_plan.py` distingue totale, aggiunta e necessità di chiarimento sul mandato interno. La domanda tipizzata non estende le formulazioni ammesse in Home.

[H11](../../architecture/ai/43-low-level-design/profili-operativi.md#h11) · [H12](../../architecture/ai/43-low-level-design/profili-operativi.md#h12) · [H25](../../architecture/ai/43-low-level-design/profili-operativi.md#h25) · [B10](blocchi.md#b10) · [B11](blocchi.md#b11)

**Perimetro** — `C/week.py describe/confirm, W/conversation.tsx, Temporal Session e Actual`

[Validità del totale](registro.md#decisione-occorrenza). `I/application/evidence.py` verifica la coerenza di ogni fonte. `I/application/estimates.py` confronta le unità obbligatorie con l’inventario prima di determinare copertura e massimo dei completamenti. La regola vale anche per le letture che non alimentano una simulazione.

[Stime delle registrazioni](registro.md#permesso-stime). Il chiamante interno fornisce al [lettore](../../../apps/backend/src/dante/modules/chat/adaptation.py) una decisione indipendente `RecordingGrant` sulla richiesta esatta. La consegna richiede una decisione corrente con la stessa identità, sessione e generazione. Il lettore verifica l’accesso prima e dopo Temporal. La pausa mai impostata non concede questa autorità. Il profilo storico delle preferenze conserva le [letture giornaliera e puntuale](registro.md#viste-mezzogiorno). Questo ingresso interno non espone nuovi comandi Home.

[Ripristino e misure](registro.md#prove-ripristino). Il costruttore degli identificativi in [week_intent](../../../apps/backend/src/dante/modules/intelligence/application/week_intent.py) è condiviso fra anteprima, presentazione e verifica della coppia in [period_choices](../../../apps/backend/src/dante/modules/memory/period_choices.py). Il [confronto interno](../../../apps/backend/src/dante/modules/intelligence/application/adaptation_review.py) mantiene separati gli esiti di durata e gli accordi E2. Nessuna adozione automatica.

[Revisione dei piani](registro.md#ricerca-piani). Il [valutatore](../../../apps/backend/src/dante/modules/intelligence/application/criteria.py) applica le attribuzioni autorizzate per obiettivo e revisione, le differenze di contatori e i minimi per finestra. Per simulare il residuo esatto la [regia](../../../apps/backend/src/dante/modules/chat/recording_plan.py) richiede una decisione distinta dal permesso di lettura. Il calcolo avviene fuori dalla transazione. Una seconda lettura può invalidarlo. Nessuna simulazione autorizza scritture.

Scelta numerata e fatti di esecuzione non provano libertà o presentazione di tutte le alternative.

**Intervento** — E0 contesto, E1 stime con copertura, E2 spareggio reversibile fra alternative comparabili. Separare metodo, risultato e implementazione. Includere coorti, sensibilità e revisione.

**Dati e dipendenze** — 04, 17–18 e 11. Non dedurre esposizioni storiche da un piano scelto. Ricalcolare dopo ritiro e rettifica.

**Regressioni e prove richieste** — [test_candidate_solver](../../../apps/backend/tests/test_candidate_solver.py) e [test_home_chat](../../../apps/backend/tests/integration/database/test_home_chat.py) non qualificano E2. Provare alternative mai viste, scelta obbligata, duplicato, periodo dominante e confidenza insufficiente.

**Limite di rientro** — Sospendere l’influenza di E2, mostrare incertezza e conservare scelte esplicite.

<a id="g20"></a>

## 20 · Incarichi, pubblicazione e continuazione · NEW

[Percorsi locali](registro.md#percorsi-locali) · C · Ricontrollare la stessa griglia con due lavoratori, un ritardo e una variazione del termine prima dell’arresto.

[Storici e periodi](registro.md#basi-piani) · H05 conserva il proprio contratto di campionamento. Per le verifiche di C14-01/02 il motore G28 accetta una sequenza certificata e un confine civile esplicito. [Ripresa locale](registro.md#fonti-settimana) · Il lettore iniettato attesta la sequenza. PostgreSQL conserva il prefisso verificato di ciascun flusso. Restano esterni il calendario di esecuzione e il collegamento a fonti remote.

[H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H14](../../architecture/ai/43-low-level-design/profili-operativi.md#h14) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B05](blocchi.md#b05) · [B07](blocchi.md#b07)

**Perimetro** — `modules/watches/{commands,queue,worker,receipts,recovery,runtime}.py` e `I/application/automation.py`. L’outbox email appartiene alla piattaforma email.

**[Ripresa degli incarichi](registro.md#ripresa-incarichi).** Il worker interrompe la lettura alla prima scadenza applicabile. La coda ricostruisce la provenienza di una scheda da ricevute e verifica nativa. Il profilo installato vieta ogni nuova attivazione da una pubblicazione.

**Intervento** — T1 ammissione, T2 presa con scadenza, T3 verifica e unica card privata nella transazione, T4 stop/revisione. Termine esclusivo, lacune e inventario indipendente dalla chat.

**Dati e dipendenze** — 03, 04, 15, 21, 24–25 e 27. Nuove chiavi di lavoro, slot e pubblicazione. Mai derivare incarichi dalla cronologia.

**Regressioni e prove richieste** — Nuova prova PostgreSQL e browser. Perdere risposta, chiudere browser, saltare un controllo, anteporre stop, eliminare chat e garantire zero movimenti.

**Limite di rientro** — Chiudere nuove ammissioni, proseguire controlli autorizzati, revoca e riconciliazione degli obblighi validi.

**Candidato · [Ricevute e visibilità](registro.md#monitoraggio-esposizione).** Il criterio di esposizione della scheda è condiviso da ricevuta Home, campanella, elenco e apertura. [Conferme e recupero](registro.md#monitoraggio-riscontro) coprono le revisioni tardive e la perdita della risposta sul client. Il [rifiuto per capacità](registro.md#monitoraggio-capacita) è distinto dall’esito ignoto.

<a id="g21"></a>

## 21 · Disponibilità e scrittori equivalenti · REFACTOR

[H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H13](../../architecture/ai/43-low-level-design/profili-operativi.md#h13) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [B06](blocchi.md#b06)

**Perimetro** — `C/ask.py, timeline_checks.py, T/execution_window.py, session_panel_api.py, session_runtime.py, schedule.py, occurrence.py e inventario scrittori`

Per le [letture mirate](registro.md#consuntivo-routine) `C/facts.py` e `C/activity_time.py` distinguono attività e routine. `T/series_progress.py` confronta le coordinate attese con l’inventario nativo e mantiene le date senza attività. `T/recording_evidence.py` fornisce sessioni e segmenti attivi per la misura personale. Il totale mensile generale delle sessioni conserva una semantica distinta.

La [rilettura delle serie](registro.md#serie-ricostruzione) entra nell’inventario dalla routine attiva anche senza attività. Per due omonime il lettore confronta in un lotto gli inizi della storia nativa e il canale riusa la scelta per data e ora. Una singola lettura degli esiti distingue l’intera attività dalle parti. La verifica di disponibilità in `T/availability_sources.py` consulta i salti di eventi e routine in un solo lotto quando restano coordinate scoperte. Il lettore rifiuta prove incomplete o superate.

[Inventario del periodo](registro.md#piano-intero) · `T/availability.py` costruisce una sola base protetta fra le due mezzanotti civili del periodo, compresi gli impegni già iniziati. `T/availability_sources.py` mantiene l’identità del soggetto accanto a posizione, revisione e occorrenza. La giornata singola usa il medesimo percorso.

Letture giornaliere e di sessione, controlli locali su orari e occupazioni. La modalità joined_serializable verifica isolamento del padre. Non dimostra copertura di ogni scrittore.

**Intervento** — Assess del dominio con WINDOW, NO_WINDOW, UNKNOWN, DENIED. Radice per persona, appartenenza, base ed epoca. Proteggere tutti gli scrittori equivalenti prima di promettere disponibilità.

**Dati e dipendenze** — 20 e 24. Inizializzare guardia sotto protezione, drenare scrittori precedenti. Conservare identità di occorrenza, storico ed entrambe le zone.

**Regressioni e prove richieste** — [test_schedule_forms_precision_dst](../../../apps/backend/tests/integration/temporal/test_schedule_forms_precision_dst.py), [test_session_runtime](../../../apps/backend/tests/integration/temporal/test_session_runtime.py), [test_home_dialogue](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py). Inserimento nel vuoto, eccezione da altro giorno, ora ripetuta e cambio di sessione.

**Limite di rientro** — Escludere dal percorso garantito il perimetro non protetto. L’assenza di prova lascia UNKNOWN.

<a id="g22"></a>

## 22 · Nucleo CP-SAT e verifica del sottoinsieme · KEEP

[H12](../../architecture/ai/43-low-level-design/profili-operativi.md#h12) · [H13](../../architecture/ai/43-low-level-design/profili-operativi.md#h13) · [B11](blocchi.md#b11)

**Perimetro** — `T/week_solver.py, plan_candidate_solver.py, C/week.py snapshot/preview/confirm`

Il [modello a sedute](../../../apps/backend/src/dante/modules/temporal/course_plan.py) distingue vincoli permanenti, ricerca ristretta e congiunta, capacità massima per data civile e varianti su insiemi distinti di date. Il [confronto](registro.md#ricerca-piani) usa la stessa base e lo stesso limite temporale per ciascun metodo. L’anteprima settimanale in Home mantiene il proprio contratto.

Per il [confronto settimanale](registro.md#vincoli-piani) `T/week_solver.py` ricostruisce anche le preparazioni e le precedenze. `T/plan_constraints.py` verifica le capacità e le transizioni fra presenze consecutive. `T/week_repair.py` confronta i fissaggi temporanei senza rimuovere le protezioni. Solo simulazione con questi nuovi dati. Il collegamento alla conferma richiede fonti operative e rilettura protetta.

[Dipendenze](registro.md#basi-piani) · `T/week_repair.py` ricava le espansioni dal cambiamento. `T/course_plan.py` applica minimi e massimi su gruppi di date anche sovrapposti, conserva l’ambito del testimone e distingue i limiti necessari dalla verifica puntuale.

[Clausole settimanali](registro.md#piano-intero) · `C/week.py` confronta il problema compilato con la richiesta tipizzata e l’inventario distinto per posizione prima di utilizzare il risultato. Una soluzione ancora fattibile dopo la perdita di una clausola resta inutilizzabile.

[G21–23 · Fonti personali](registro.md#fonti-settimana) · `memory/targets.py` risolve le nuove attività per posizione in una lettura, `C/week.py` raggruppa i campi per permessi e conserva le clausole civili tipizzate. Confrontare anche gli intervalli da liberare con le posizioni native. Mantenere in simulazione le fonti estese prive di autorità operativa.

Ottimizzazione con opzioni, controllo indipendente e confronto di stabilità e carico. Il solver settimanale distingue ottimo, infattibilità e ricerca incompleta.

**Intervento** — Conservare il nucleo deterministico nell’inviluppo verificato. Il problema completo, la prova con X fisso, il confronto di metodo e la verifica finale vanno imposti dal livello 23.

**Dati e dipendenze** — 19, 21. Nessuna migrazione di proposte come permessi. Versionare input, base e criterio.

**Regressioni e prove richieste** — [test_joint_optimum_matches_an_independent_exhaustive_search](../../../apps/backend/tests/test_candidate_solver.py), [test_compare_stability_and_balance_without_dropping_a_priority](../../../apps/backend/tests/test_candidate_solver.py). Timeout e soluzione peggiore con X fermo.

**Limite di rientro** — Mantenere simulazione perimetrata, negare necessità non dimostrata.

<a id="g23"></a>

## 23 · Piani e comandi di dominio · REFACTOR

[Percorsi locali](registro.md#percorsi-locali) · E · Accettare la nuova alternativa solo con la vista corrente. Ricontrollare il giorno liberato, le altre occorrenze e la ricevuta.

Per la [stabilità dei piani](registro.md#stabilita-concorrente), distinguere la riprova del motore dal controllo finale della revisione e del fuso.

[Confronto per famiglia](registro.md#letture-comparabili) · G19. `intelligence/application/adaptation_review.py` controlla ogni coppia e distingue le esclusioni. [Indice](registro.md#indice-riconciliazione) · `memory/identity_decisions.py` rilegge mandato, popolazione e indice. `memory/source_identity.py` separa attribuzione ed episodio comune. [Attenzione](registro.md#ripresa-attenzione) · G20/G25/G28. `watches/attention_recovery.py` confronta registri e cursori isolati. `attention_budget.py` condivide l’identità dell’esito. `suggestions.py` raggruppa le riletture. `opportunities.py` distingue gli scarti per riga dai conflitti fra occasioni.

[Provenienza](registro.md#origini-scoperta) · G19/G28. `attention.DiscoveryBasis` verifica le ascendenze. `watches/opportunities.py` confronta le dichiarazioni dopo l’applicazione del metodo e prima dell’arbitraggio. [Recupero](registro.md#ripresa-piano) · G20/G25. `watches/receipts.py` lega l’identità della ricevuta agli intervalli. `watches/recovery.py` controlla la copia isolata delle due famiglie.

[Condizione sul piano](registro.md#piano-condizionale) · G20/G21/G23/G28. `watches/plan_watch.py` espone ammissione, campione, consultazione e stop al solo produttore interno. `T/plan_projection.py` collega la lettura autorizzata del calendario al problema sia per questo servizio sia per `C/plan_calendar.py`. [Schema dedicato](../../database/README.md#private-plan-watches). Nessun cambiamento ai comandi di Home e al controllo di un intervallo.

[Dalla misura alla consegna](registro.md#piano-risorse) · G19/G21/G23/G28. `C/recording_plan.py` ricostruisce dose, mandato e varianti. `C/plan_calendar.py` applica la lettura autorizzata del periodo per i due ingressi, consuntivi e rettifica mensile. `T/plan_constraints.py` è condiviso da `T/course_plan.py` e `T/week_solver.py`. Il primo tratta anche inizi e durate variabili, il secondo finestre settimanali e dipendenze. `C/week.py` ricontrolla ogni posizione presentata prima dell’adozione. `watches/opportunities.py` verifica il ritorno del motore e `watches/suggestions.py` aggiorna la versione della scheda in base agli intervalli effettivi. Fonti esplicite nel motore, nessuna nuova prenotazione in Home.

[Proposta settimanale](registro.md#obiettivo-settimana) · `weekly_goal` usa il calcolo di G19 e la verifica di disponibilità del percorso mensile entro il limite civile della settimana. Rileggere la quantità e le fasce prima della consegna. L’ambito e il consenso alla divisione rimangono legati al turno. Nessun comando di agenda.

[H12](../../architecture/ai/43-low-level-design/profili-operativi.md#h12) · [H13](../../architecture/ai/43-low-level-design/profili-operativi.md#h13) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [B06](blocchi.md#b06) · [B11](blocchi.md#b11)

**Perimetro** — `C/actions.py, changes.py, calendar_changes.py, series_changes.py, recording_changes.py, plan_changes.py, temporal_gateway.py, week.py, T/personal_plan.py, personal_changes.py`

**[Conferma e fuso](registro.md#versioni-presentate).** `C/service.py` trasmette l’opzione risolta sul riscontro. `C/actions.py` separa la risposta informativa sul cambio di fuso dal comando. `C/week.py` verifica nuovamente la versione e la posizione. `C/series_windows.py` riusa il calcolo civile del produttore con la stessa impronta di `C/change_basis.py`.

**[Riconsegna della conferma](registro.md#ripresa-incarichi).** `T/plan_admission.py` distingue conferma interattiva e sola rilettura di una decisione. `C/move_receipt.py` condivide la presa non bloccante fra turno e recupero nel pannello privato.

**[Decisione H15](registro.md#autorita-effetti).** `C/occurrence_move.py` confronta l’offerta corrente con quella persistita e ricontrolla la sessione e il primo inizio dopo la scrittura della ricevuta. `watches/worker.py` verifica il permesso di pubblicare prima e dopo l’ultima scrittura. `integrations/effects.py` separa il recupero con accesso corrente dal primo tentativo. `integrations/preparation.py` limita il ritorno condizionato alla lettura.

La [finestra nativa della serie](registro.md#vincoli-piani) è parte della preparazione in `T/recurring_series_edit.py`. Un nuovo fatto o una nuova occorrenza può cambiare l’insieme da riconciliare anche con una regola invariata. In `C/week.py` il percorso Home respinge un piano che dipende da input riservati alla simulazione.

Prima della [restituzione H12](registro.md#basi-piani) `C/recording_plan.py` rilegge l’incarico e invoca `verified_return` sul problema corrente. Una variante scartata o una prova locale presentata come globale impedisce l’uscita.

[Conferma settimanale](registro.md#piano-intero) · `C/changes.py`, `C/calendar_changes.py` e `C/timeline_checks.py` condividono la base solo fra creazioni della stessa anteprima. `C/week.py` rilegge l’intero periodo alla conferma e dopo l’ultima scrittura, ancora entro la transazione. Una divergenza annulla il gruppo.

[Ambiti della preferenza](registro.md#ambiti-personali) · `C/series_preference.py` compone i due ingressi. `C/presentation.py` lega la domanda di ambito alla sessione e l’anteprima alla dichiarazione. `memory/admission.py` separa le clausole. `memory/owner.py` verifica il ramo, il passo applicato, la ricorrenza e la revisione personale anche nella ripresa. `memory/targets.py` distingue le chiavi native per inventario, paginazione e proposta. `C/week.py` risale dall’occorrenza alla routine. `C/history.py` legge il risultato. Vedi anche la [prima integrazione per Activity](registro.md#preferenza-serie).

[Serie esistenti](registro.md#serie-esistenti) · `C/service.py` instrada la domanda esplicita, collega le risposte brevi e protegge la lettura. `C/preferences.py` e `memory/owner.py` risolvono indipendentemente il soggetto tramite `memory/targets.py` prima della scrittura. `memory/admission.py` interpreta il qualificatore e limita la precisazione. `memory/bands.py` mantiene separati i divieti sulle attività. `C/series_suggestion.py` confronta gli inizi ammissibili negli intervalli liberi di `C/availability.py` con le preferenze ancora applicabili. `C/series_changes.py` consente la creazione indipendente di serie omonime e mantiene i controlli sulla gestione delle serie esistenti.

[Misure e prove](registro.md#misure-e-prove) · `C/service.py` conserva il mese, `C/history.py` ricontrolla sessione e fuso e usa `C/facts.py`. `temporal/recorded_total.py` e `platform/time.py` uniscono gli intervalli. Migrazione 234 per le vecchie risposte con mese strutturato. `memory/contributions.py` distingue attesa, svolgimento e presenza. `memory/measurements.py` legge il risultato nativo di un obiettivo e riconcilia campioni versionati. Il produttore di presenza individuale e quelli dei Mondi sono simulati. Non esiste un nuovo ingresso pubblico.

[Obiettivo mensile in Home](registro.md#residuo-mese) · `C/monthly_language.py` usa le unità e le coppie di orari del lettore di disponibilità. `C/monthly_goal.py` rilegge i totali e chiede a Temporal la sola occupazione. `C/presentation.py` conserva i parametri e i riferimenti di continuazione, `C/history.py` riproietta la proposta solo sulla testa autorizzata. La correzione del mese conserva la domanda, azzera gli assensi e lascia intatte le altre proposte. La simulazione di piani in `C/recording_plan.py` resta separata.

[Fonti, identità e rettifiche](registro.md#fonti-identita) · `platform/titles.py` e `platform/database/titles.py` confrontano i titoli in memoria e su PostgreSQL. `C/changes.py` controlla la base di creazione di `C/change_basis.py` tramite `memory/targets.py` sotto blocco Temporal. `memory/linked_sources.py` rilegge l’esecuzione, il contesto dell’evento e il permesso locale D5. `memory/source_identity.py` ricostruisce associazioni autorizzate per richiesta, senza scritture. `intelligence/application/source_pages.py` controlla revisione e interpretazione di ogni contributo.

[Campi, storia e dipendenze](registro.md#campi-tempo) · `memory/open_fields.py` riusa `intelligence/contracts/bounded_json.py` per comandi decimali esatti. `memory/dependencies.py` ordina formule e prove. `memory/source_derivations.py` verifica la dipendenza dalla revisione, le ipotesi rifiutate e la causa di ritorno. `memory/relation_history.py` legge una storia ammessa. `memory/contributions.py` distingue registrazioni e ore riferite. `memory/episode_quantities.py` confronta misure finali tipizzate, incluse quelle lette da `memory/measurements.py`. `memory/evidence.py` confronta anche la base del lavoro pendente in ripresa. I lettori dei produttori futuri sono contratti interni senza endpoint di acquisizione.

[Rilettura personale](registro.md#rilettura-personale) · `memory/declarations.py` limita le voci visibili prima di `habit_store.titles`. `memory/health_store.py` confronta una o più alternative con la stessa regola temporale di `health_constraints.py`. Le prove derivate interrogano la chiusura già calcolata in `source_derivations.py`. `memory/identity_decisions.py` coordina le transazioni di un proprietario tipizzato e ricostruisce le componenti con `source_identity.py`. Il produttore e l’indice di prova vivono solo in `test_identity_decisions.py`. Nessun nuovo endpoint o archivio di prodotto.

[Versioni personali](registro.md#versioni-personali) · `chat/service.complete` scarta il lavoro assegnato a un altro account. `memory/recovery.reconcile` verifica i due manifesti, riproduce solo i ritiri supportati e verifica la ricostruzione prima di lasciare la transazione. Non esiste un endpoint di ripristino. `health_constraints.Snapshot.with_points` esclude le grandezze dal confronto. Nei contratti per produttori futuri `open_fields` valida e proietta righe e calcoli, `relation_history` coordina le letture e individua le finestre interessate, `source_derivations` separa radici e osservazioni.

[Parti e fonti](registro.md#parti-e-fonti) · `chat/protected_intake` separa la lettura autonoma dal controllo sanitario sintetico. `chat/history` vincola `activity_time.project` all’ammissione della lettura. `temporal/recording_evidence.recorded_window` conserva revisioni e copertura. `memory/contributions.session_groups` verifica insieme i tentativi della stima. `memory/rules` risolve le decorrenze in UTC. `memory/episode_quantities` confronta totale e partizione. `memory/identity_decisions.lookup` rilegge l’autorizzazione del ruolo per la risoluzione di prova in `memory/source_identity`. Nessun nuovo produttore esterno.

Per le [quantità riferite](registro.md#regia-significato) `memory/episode_quantities.py` ricostruisce la partizione e i riferimenti del turno. Controlla la misura e l’unità fornite dal proprietario prima di considerare un collegamento. Il contratto rimane interno.

[Confronto Home](registro.md#misure-home) · chat.quantity_reports.compare_quantity riceve l’inventario corrente e la scala dal titolare. Controlla il lavoro e l’origine prima di invocare memory.episode_quantities. Il confronto non sceglie obiettivi e lascia il racconto separato.

Per il [recupero in quarantena](registro.md#viste-ripristino), chat.retrieval.verify_restored_branch controlla il ramo e il manifesto locale anche dopo il riscontro esterno, in una nuova transazione. Per la [transizione](registro.md#fermo-lettori), infra/uat/databases.sh conserva il blocco dell’avvio ordinario prima di iniziare la migrazione. tooling/uat.sh richiede una nuova procedura coordinata fino alla verifica dei metadati.

Nel [recupero comune](registro.md#viste-ripristino) memory.evidence.rebuild verifica anche le discendenze, elimina riferimenti locali e incarichi e conserva gli obblighi esterni. Dopo il riscontro indipendente verify_quarantine rifiuta modifiche al manifesto e nuovi riferimenti o incarichi prima della verifica del ramo.

Per il [lettore locale](registro.md#fermo-lettori), tooling/uat.sh invoca require_home_reader da infra/uat/databases.sh. Il codice in infra/uat/check_home_reader.py usa il grafo e il consumatore installati nell’immagine selezionata.

Per il chiarimento sul totale, service.admit chiama direttamente quantity_reports.clarify_total. ReadOperation.OBJECTIVES autorizza una lettura privata distinta dalla finestra di giornata. Il confronto rilegge l’inventario e limita la scala al singolo obiettivo e alla versione esaminata. Il turno non genera incarichi o adozioni.

Per il calcolo espresso direttamente o dopo chiarimento, history.window verifica la testa attiva sotto il blocco già acquisito da history.owned. I permessi di cronologia, giornata e obiettivi e la sessione si verificano separatamente. quantity_reports.project_total ricostruisce la richiesta originale e la relazione con il totale, rilegge l’inventario e confronta la base al momento della visualizzazione. La proiezione privata usa aritmetica esatta. Alla cronologia resta la richiesta di ricontrollo.

quantity_reports.total_request conserva l’intervallo del racconto separandolo dalla domanda e dall’ambito in tutti gli ordini. La precisazione usa quantity_reports.clarification anche fra frasi dello stesso messaggio. memory.episode_quantities.literal_amount applica la stessa regola decimale e lo stesso confine dell’unità al dato dichiarato e a quello ripetuto. La risposta rimane vincolata al turno e alla fonte riletti da history.window.

La [rettifica della misura](registro.md#misure-home) conserva il tratto originale in quantity_reports. Il titolare usa episode_quantities.report_codes sulla prima misura e interpret_report su entrambe, anche durante il ricontrollo. L’interpretazione della rettifica resta distinta dal controllo di una singola citazione.

intelligence.application.quantity_language propone il ruolo del predicato IT/EN. memory.episode_quantities.interpret_report verifica fonte, segmento, letterale e unità. chat.quantity_reports.Comparison distingue una domanda sulla natura della quantità da una sulla sovrapposizione. La proiezione ricalcola il ruolo. La ripresa implicita acquisisce anche ReadOperation.HISTORY. quantity_reports._prior risale a un confronto esplicito, direttamente o dalla sua risposta di chiarimento. La verifica riusa lo stesso inventario bloccato per entrambe le frasi e confronta le impronte di fonte, sessione e valutazione. Nessuna catena di riferimenti impliciti, nuova copia dei valori o colonna aggiuntiva.

[Fonti e usi](registro.md#fonti-e-usi) · `memory/contributions` distingue il lavoro dal riferimento della fonte e vincola lo scopo degli strumenti simulati. `memory/owner` ricostruisce la dichiarazione sul turno verificato. `memory/targets` limita le dimensioni lette da `chat/preferences`, `chat/week`, `chat/adaptation` e `memory/period_choices`. `memory/linked_sources` verifica la chiave della misura protetta. Le autorizzazioni di presentazione e la decisione D5 restano distinte.

[Lingua dei prompt](registro.md#lingua-prompt) · `intelligence/application/interpretation` definisce le istruzioni comuni, `adapters/outbound/model/home` specializza il compito e delimita il dialogo. `home_gateway` distingue le composizioni attuali dalla contabilità storica usata da `chat/ledger` e `chat/balance`. Il client comunica la lingua di interfaccia. La regia mantiene i segmenti ammessi nella lingua originale.

[Attivazione dei suggerimenti](registro.md#attivazione-personale) · In `watches/suggestions` il controllo `current_catalog` precede sia l’autorizzazione sia l’uso delle fonti. `Panel._scope` e `lock_owner` mantengono il blocco del titolare fino al termine della transazione.

[Controlli della conoscenza](registro.md#controlli-conoscenza) · `memory/contributions` lega la decisione del produttore ai campi e al compito. `measurements` conserva la provenienza e controlla la combinazione, `open_fields` valida proiezione e formula, `linked_sources` ricontrolla la singola osservazione protetta. `memory/owner` confronta il comando normalizzato, `identity_decisions` recupera l’esito storico prima di riaprire la fonte. `watches/suggestions` ritira la preparazione superata anche nelle impostazioni. Il produttore di prova risiede solo in `tests/producer_access.py`.

[Ciclo delle informazioni personali](registro.md#ciclo-conoscenza) · `memory/source_changes` qualifica e rilegge le revisioni dei produttori simulati. `memory/targets` risolve l’insieme ordinato e `memory/api` valida la continuazione. `platform/config/receipts`, `bootstrap/lifespan`, `memory/owner` e `memory/recovery` collegano le chiavi dedicate alla sessione e alla ripresa. `memory/cleanup` e `watches/suggestions` ritirano le preparazioni private. `memory/evidence` conserva la distinzione tra obbligo esterno e riferimento locale in ripristino. [Schema 235](../../../apps/backend/migrations/versions/20261227_235_memory_cleanup.py). Nessuna nuova rotta di esportazione.

[Basi delle proposte](registro.md#basi-proposte) · `chat/series_suggestion.py` confronta l’orario con il primo spazio idoneo. `series_reason.py`, `service.py`, `presentation.py` e `history.py` vincolano e rileggono il motivo su richiesta. `memory/api.py` e `memory-settings.tsx` distinguono pagine ed efficacia. `memory/period_choices.py` controlla la coppia e la pagina mostrate. `temporal/week_solver.py` certifica il confronto a giorno unico quando dimostrabile. `memory/identity_decisions.py` coordina mandato e distacco senza interfaccia. Il proprietario di prova è in `test_identity_decisions.py`.

[Qualifica personale](registro.md#qualifica-personale) · `memory/source_changes.py`, `contributions.py` e `open_fields.py` limitano i permessi alla definizione esatta. `chat/adaptation.py` controlla interruzioni e ordinamento privato di gruppi equivalenti. `intelligence/application/adaptation_review.py` verifica il confronto per famiglia. `memory/progress.py` usa `temporal/series_progress.py`, `recording_evidence.py` e `memory/measurements.py` per gli assi distinti di pianificazione, esecuzione e valutazione corrente. Nessun nuovo endpoint. `memory-settings.tsx` restituisce il focus dopo una modifica concorrente. Verifiche Web isolate in `tests-browser/personal-controls`.

[Esito del Profilo](registro.md#esito-profilo) · `memory/api.py` espone `memoryChangeReceipt` e `healthPermissionReceipt` tramite i lettori di `owner.py` e `health_permission.py`. Il client generato alimenta `web-memory-remote.ts`. Dopo una risposta persa `memory-settings.tsx` distingue la verifica del salvataggio dalla rilettura della proiezione.

[Versioni delle fonti](registro.md#versioni-incrociate) · `memory/progress.py` accetta la base di `temporal/availability_guard.py` e, solo per le parti ammesse, il permesso e l’inventario esatti. `memory/measurements.py` confronta il risultato corrente del proprietario e controlla la validità del produttore anche dopo il rilascio dei campioni. Ingresso interno esercitato da `test_adaptation_sources.py`. Nessun nuovo percorso conversazionale.

[Preferenze verificabili](registro.md#preferenze-verificabili) · `memory/claims.py` ricontrolla la segmentazione autorizzata per `admission.py` e `contributions.py`. `memory/rules.snapshot` restituisce campi, efficacia ed esclusioni per un soggetto. La usano `memory/api.py` e `chat/preferences.py`. Le domande dirette per una dimensione e la proiezione della motivazione passano dai lettori selettivi di `memory/targets.py`. `chat/preference_reason.py` confronta le versioni determinanti sulla risposta o sulla proposta. `series_reason.py` conserva la prova della scelta di orario. `presentation.py`, `service.py` e `history.py` vincolano la risposta al padre nella diramazione corrente.

[Riletture alla consegna](registro.md#verifica-riletture) · `memory/habits.py` conserva separato il lettore storico. `memory/habit_store.py` legge le revisioni richieste e la presenza del collegamento facoltativo. `chat/personal.py` ricontrolla la base al consumo in `chat/history.py`. `bootstrap/lifespan.py` fornisce alla sessione il misuratore di `platform/observability/metrics.py`. `memory/identity_decisions.py` confronta l’intera popolazione e la ricevuta. `memory/recovery.py` e `memory/owner.py` condividono il controllo dei ritiri riproducibili.

[Orari nello stesso turno](registro.md#dichiarazioni-composte) · `memory/habits.py` valida le proposizioni e conserva le posizioni. `memory/contributions.py` verifica il testo diretto. `chat/personal.py` distingue conferma, esclusione e conflitto. `chat/service.py` ferma il ripiego sul dialogo generico in presenza di una dichiarazione diretta interpretata solo in parte. `memory/owner.py` vincola registrazione e ritiro alla ricevuta corretta. `memory/habit_store.py` scrive in blocco. [Schema 236](../../../apps/backend/migrations/versions/20261228_236_habit_origins.py) per l’origine facoltativa condivisa.

[Confine di transazione](registro.md#confine-transazione) · G23 e G25. `C/change_basis.py` collega le sessioni dei produttori al punto di ripristino Home. `C/changes.py` e `C/week.py` ne controllano la validità. `C/actions.py` respinge l’adozione da sessione estranea prima che cambi il ramo. Le ripetizioni autonome di `T/availability.py` e `T/occurrence_api.py` restano distinte dal recupero della ricevuta Home.

[Decisione sulla singola istanza](registro.md#decisione-occorrenza). `C/occurrence_move.py` rivaluta la base di `T/availability.py` prima di applicare la modifica. La protezione dura fino al commit. Una successiva scrittura indipendente conserva la propria identità.

Per le [serie finite](registro.md#serie-native) `C/series_windows.py` usa il valutatore di Temporal per l’anteprima. La creazione su una sola sorgente verifica versione e coordinate di ogni finestra prima dell’esito applicato. La connessione dei produttori viene acquisita entro il punto di ripristino del gruppo.

Ticket, Bundle, conferma su ramo e revisione, transazione serializzabile, passi e verifica delle ricevute. Parte della composizione operativa vive in Chat.

**Intervento** — Dominio responsabile di valutazione e commit. Separare risultato, metodo e collocazione. Verificare problema completo con e senza X, aggiornare basi anche esterne alla fascia. Collegare seguito dovuto nella stessa transazione.

**Dati e dipendenze** — 03, 07, 19, 21–22, 24–25. Conservare ricevute e possibilità d’inversione consentite, invalidare proposte incompatibili. Non confondere evento, attività, routine, regola, occorrenza, schedule, sessione e actual.

**Regressioni e prove richieste** — [test_calendar_edits_verify_every_receipt](../../../apps/backend/tests/integration/database/test_home_chat.py), [test_session_recording_editor](../../../apps/backend/tests/integration/temporal/test_session_recording_editor.py), [test_candidate_solver](../../../apps/backend/tests/test_candidate_solver.py). Esempio oc16, serie immutata, conferma obsoleta e fallimento intermedio.

**Limite di rientro** — Prima del commit ricalcolo o anteprima. Dopo, riconciliare il fatto e usare solo operazione inversa ammessa.

<a id="g24"></a>

## 24 · Storia PostgreSQL e mappature · KEEP

Il [censimento per partizione](registro.md#censimento-seguito) legge in un’unica transazione le ricevute e le azioni successive ancora dovute. Il confronto usa anche la versione minima di lettura. Il [riscontro diretto](registro.md#riscontro-copie) verifica tutte le partizioni dichiarate, anche vuote, con una lettura ripetibile per base.

[Commutazione](registro.md#riesame-partizioni) · Per C26-04 conservare la frontiera e verificare ricevute e assenze con la [lettura per partizione](../../../apps/backend/tooling/receipt_partition.py). Distinguere il recupero del seguito dalla ripetizione del comando.

[Percorsi locali](registro.md#percorsi-locali) · C26-02 · Per il rientro provare ogni formato raggiungibile, inclusa la conservazione dei vincoli alla riscrittura.

[Passaggio di versione](registro.md#passaggio-versione) · Pregresso 217 e passaggio a 253 con effetto nativo, ricevuta V1, ritiro e indice ricostruito.

[Lettore delle occorrenze](../../../apps/backend/src/dante/modules/chat/occurrence_move.py) e [piani settimanali](../../../apps/backend/src/dante/modules/chat/week.py). Confronto semantico separato dai byte che identificano la conferma. [Matrice locale](registro.md#continuita-versioni).

[H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H26](../../architecture/ai/43-low-level-design/profili-operativi.md#h26) · [B02](blocchi.md#b02) · [B05](blocchi.md#b05) · [B08](blocchi.md#b08)

**Perimetro** — `migrations/versions/203–206 per suffisso, platform/database/mappings/, docs/database/dictionary/`

[Permessi delle ricevute](registro.md#permessi-ricevute) · La [revisione 253](../../../apps/backend/migrations/versions/20270113_253_actual_receipt_access.py) rimuove la lettura diretta del migratore. [Matrice PostgreSQL](../../../apps/backend/tests/integration/database/test_recovery_access.py) su tabelle, viste e funzioni, con ruoli, colonne e facoltà di concedere diritti.

Quattro revisioni in catena con grant mirati. Cursori, turni, tentativi e preferenze hanno già identità utilizzabili.

**Intervento** — Preservare immutabilità delle revisioni e compatibilità di lettura. Qualsiasi nuova relazione richiede revisione forward, mapping, Dictionary, ACL e prova di upgrade nella stessa modifica.

**Dati e dipendenze** — R2. Controllare testa reale, null, storici cancellati, unità e popolazioni prima dell’espansione. Nessun downgrade distruttivo.

**Regressioni e prove richieste** — [test_migrations](../../../apps/backend/tests/integration/database/test_migrations.py), [test_current_catalog](../../../apps/backend/tests/integration/database/test_current_catalog.py), [test_database_current_catalog](../../../apps/backend/tests/integration/database/test_database_current_catalog.py) e prove cataloghi. Installazione vuota, evoluzione da 202 e 206, privilegi effettivi.

**Limite di rientro** — Lasciare espansioni inattive. Solo lettori compatibili dopo la prima scrittura nuova.

<a id="g25"></a>

## 25 · Ricevute autonome, epoche e barriera · NEW

Per il cambio di versione verificare [gli avvisi dovuti](registro.md#censimento-seguito) anche se l’effetto principale è già concluso. Il [riesame delle ricevute](transizione.md#controllo-rientro) richiede `--receipts`. Per [controllare le omissioni comuni](registro.md#riscontro-copie) fornire anche `--retained-identity` indipendente.

[Recupero G](registro.md#percorsi-rimanenti) · Impedire la ripresa della copia senza la prova del ritiro, anche se il destinatario autorizzato ha già risolto l’esposizione. Ricontrollare il lettore della prenotazione.

[Percorsi locali](registro.md#percorsi-locali) · C26-03 · Conservare il riferimento originario dei lavori. Per le uscite possibili resta solo la riconciliazione.

[Passaggio di versione](registro.md#passaggio-versione) · V30 e V50 separano autorità sulla pubblicazione, assegnazione e fatto economico tardivo.

[Ripresa dopo assegnazione](../../../apps/backend/src/dante/modules/watches/worker.py). La risposta persa consente soltanto di rileggere una generazione successiva concessa dall’autorità indipendente e verificata sul primario. [Casi di continuità](registro.md#continuita-versioni).

G03/G20/G24/G25. [Chiavi fisiche](registro.md#chiavi-proprietari) verificate sul catalogo e nei lettori dei documenti. Il [motore dei piani](../../../apps/backend/src/dante/modules/watches/plan_watch.py) e il [pannello](../../../apps/backend/src/dante/modules/watches/panel.py) delimitano le attese prima del commit. [Ripetizione](registro.md#identita-monitoraggi) vincolata al mandato e all’autorità corrente. Il calcolo del piano resta fuori dalla transazione.

[Letture con più autorizzazioni](registro.md#acquisizione-congiunta) · G03/G10/G27. [Stato della sessione](../../../apps/backend/src/dante/modules/chat/access.py) comune per fase. Il [servizio](../../../apps/backend/src/dante/modules/chat/service.py) verifica le fonti della proposta prima di consultarle. La [proiezione](../../../apps/backend/src/dante/modules/chat/history.py) verifica le stesse dipendenze dopo il controllo della cronologia.

[Motivi verificabili](registro.md#motivi-piano) · G03/G10/G18/G26. [Rilettura del campo](../../../apps/backend/src/dante/modules/chat/preference_reason.py) al netto delle altre dimensioni. Il [piano](../../../apps/backend/src/dante/modules/chat/week.py) mantiene distinte la prova di lettura e quella per la conferma. La [presentazione](../../../apps/backend/src/dante/modules/chat/presentation.py) limita la diagnosi alle pagine riscontrate nella stessa sessione.

[Esiti da rivedere](registro.md#esiti-da-rivedere) · G26 conserva separatamente i riferimenti opachi di perdite ed esiti da accertare nel rapporto privato. Verifica le attestazioni sul medesimo rapporto e le responsabilità per ciascuna operazione incerta. Lo stato diagnostico non modifica le concessioni di G25.

[Interdizione del primario](registro.md#interdizione-primario) · G25 verifica tutte le barriere esterne al campione delle concessioni prima e dopo la promozione. G26 distingue il riscontro tecnico dalla riapertura di una capacità.

[Ricerca per ambito](registro.md#ricerca-per-ambito) · G01 risolve il titolare corrente anche dopo il cambio di sessione. G10 usa l’indice per titolare e chiave sulla singola conversazione e unisce attive e archiviate prima di paginare i risultati globali.

[Ora della decisione](registro.md#tempo-superfici-private) · G03/G16/G18/G24/G25. [Autorità](../../../apps/backend/src/dante/modules/watches/authority.py) e [pannello](../../../apps/backend/src/dante/modules/watches/panel.py) con la verifica temporale del lettore ripristinato. [Origini e proposte](../../../apps/backend/src/dante/modules/watches/suggestions.py), [posizioni](../../../apps/backend/src/dante/modules/watches/progress.py) e [prenotazioni](../../../apps/backend/src/dante/modules/watches/attention_budget.py) mantengono lo stesso limite dopo le attese. [Ricevute di spostamento](../../../apps/backend/src/dante/modules/chat/move_receipt.py) sotto sessione interattiva propria.

[Perimetro locale della Tappa 4](registro.md#tappa-quattro-locale) · G12/G14/G15/G25. [Home](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) restituisce al [titolare della presa](../../../apps/backend/src/dante/modules/chat/ledger.py) versione e dimensione della richiesta insieme. Il [lettore del consumo](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) distingue la scrittura in cache ignota da quella impossibile. La [lettura contabile OpenAI](../../../apps/backend/tooling/openai_costs.py) resta nel processo dell'operatore, esterno all'applicazione. Il riscontro incrocia il periodo con la [prova del titolare](../../../apps/backend/src/dante/modules/chat/accounting_evidence.py) in sola lettura.

[Confronti della Tappa 4](registro.md#riscontro-congiunto)

- G03/G18/G25 · [Preparazione e rilettura](../../../apps/backend/src/dante/modules/memory/withdrawal_source.py) alla fonte prima della prova firmata. Il titolare della scrittura personale resta invariato.
- G12/G14/G15 · [Ammissibilità](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) delle due versioni e [confronto per periodo](../../../apps/backend/src/dante/modules/chat/project_statement.py) tramite il lettore delle prove contabili. Nessuna chiamata generata dal confronto.
- G03/G10/G24/G25/G26 · [Misura del carico](../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) per arrivo e risorsa. [Approvazioni](../../../apps/backend/src/dante/platform/recovery/endorsements.py) vincolate al manifesto atteso per la revisione del ripristino.
- G29 · [Giornale](../../../apps/backend/src/dante/modules/integrations/journal.py) con controllo dell'ordine temporale fra presa, lettura e pubblicazione.

[Storia dei ritiri](registro.md#segmento-ritiri-personali) · G03/G18/G25. Il [lettore isolato](../../../apps/backend/src/dante/modules/memory/recovery_proof.py) usa [JOSE](../../../apps/backend/src/dante/auth/jose.py) come la contabilità, con formati e concessioni separati. Il [titolare](../../../apps/backend/src/dante/modules/memory/recovery.py) confronta l’impronta delle decisioni prima di applicarle e al termine della ricostruzione. Il [riscontro finale](../../../apps/backend/src/dante/modules/memory/evidence.py) verifica di nuovo la quarantena dopo il commit. Emissione e custodia esterne a carico dell’ambiente operativo.

[Ripetizione dei ritiri](registro.md#ripresa-restrizioni) · G18/G25. [Il proprietario](../../../apps/backend/src/dante/modules/memory/recovery.py) confronta comandi, copertura e ricevute. [Prove contabili](registro.md#tempi-prove-contabili) · G15/G25. La [lettura di progetto](../../../apps/backend/src/dante/modules/chat/charge_recovery.py) include gli istanti e l’esito del tentativo. Il [ricevente](../../../apps/backend/src/dante/modules/chat/accounting_evidence.py) accetta l’inventario v5.

[Prove contabili firmate](registro.md#prove-contabili-firmate) · G15 autentica il fatto e ne controlla l’identità sotto il blocco del saldo. G25 distingue confronto, riapertura e autorizzazione di ricezione in quarantena. La provenienza del documento resta distinta dal potere di eseguire un lavoro.

[Libreria privata](registro.md#costo-elenco-chat) · G10 separa l’elenco indicizzato dalla ricerca nel contenuto. G01 conserva il vincolo sul titolare anche nella ricerca per identificativo. Nessuna nuova cache o modifica dello schema.

[Superfici private](registro.md#superfici-private) · G01/G03/G05/G18/G24. Il middleware e il contratto condividono il perimetro di Chat, Memoria, Notifiche e Suggerimenti. Il client ritira le viste al cambio di identità e non accoda le modifiche in attesa della rete. Il lettore autonomo ricontrolla il titolare e l’incarico sul database anche alla ripresa. La revoca della sessione interattiva resta separata dallo stop.

[Quote e ripresa](registro.md#quote-delega) · Il registro delle deleghe partecipa al commit locale o alla prenotazione del connettore. La diagnosi su richiesta confronta le ricevute con saldi e appartenenze sotto la barriera del titolare. L’attestazione fuori host rimane aperta.

[H05](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H19](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [H26](../../architecture/ai/43-low-level-design/profili-operativi.md#h26) · [B01](blocchi.md#b01) · [B05](blocchi.md#b05)

**Perimetro** — `C/service.py prior, history.py change, ledger.py, infrastruttura recovery`

[Recupero in contesa](registro.md#decisione-occorrenza). `C/api.py` apre una sola transazione di recupero per gli aborti ammessi di [C19-05](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-05). `C/service.py replay_committed` riusa il confronto integrale di `_replay` e la politica di lettura privata. Nessuna nuova ammissione o prenotazione.

[Conferma e commit incerto](registro.md#ripresa-incarichi). `platform/database/runtime.py` qualifica il guasto e controlla la connessione di recupero. `C/api.py` recupera il turno originale. `modules/temporal/plan_admission.py` collega le due operazioni native senza ricreare la richiesta. Sul Web `features/temporal/remote-plan-admission-data-source.ts` controlla la corrispondenza tra proposta, intervallo scelto ed esito. `modules/integrations/synchronization.py` ordina le revisioni per risorsa alla chiusura del caricamento privato. La qualifica del connettore resta locale.

**G23, G25, G27 e G29 · [Decisione e riconciliazione](registro.md#ripresa-incarichi).** `modules/temporal/plan_admission.py` accoglie il partecipante solo in accettazione. `C/move_receipt.py PlanNotice` verifica la sessione e scrive nella stessa transazione. La [238](../../database/README.md#governed-plan-receipts) distingue l’operazione sul passo di piano da quella su una singola occorrenza. La scelta resta interna al motore. `modules/integrations/effects.py` separa l’errore permanente di formato dal conflitto fra prove e riconcilia i riscontri tardivi con autorità attuale. `modules/intelligence/ports/connector.py` espone l’errore tipizzato dell’adattatore. Nessun nuovo profilo esterno attivo.

**[Rilettura e isolamento](registro.md#ripresa-incarichi).** G16 e G23 utilizzano `modules/temporal/placement_read.py` per l’intervallo corrente distinto dalla ricevuta di Home e del piano. In G25, `modules/watches/receipts.py` e `worker.py` verificano il destinatario originale anche prima della pubblicazione. `recovery.py` confronta fotografie isolate con la testa indipendente della famiglia. Nessuna riabilitazione automatica.

**G03 e G29 · [Conseguenze prima della conferma](registro.md#ripresa-incarichi).** `modules/integrations/preparation.py` riusa il piano di disponibilità e restituisce una sola osservazione per la condizione priva di guardia. `effects.py` e `modules/intelligence/application/connector_boundary.py` esigono un metodo senza inviti anche all’invio. Il profilo rimane simulato.

**G03, G16 e G23 · [Serie, preferenze e ritorno](registro.md#ripresa-incarichi).** La decisione locale di `turn_policy.py` invia il controllo collettivo a `C/series_scope.py` tramite lettura privata. Le eccezioni provengono da Temporal. `C/week.py` limita la preferenza confermata all’ordinamento nel perimetro della richiesta. `C/actions.py` e `C/occurrence_move.py` ricostruiscono l’inversa di una singola istanza e riusano la conferma. `C/move_receipt.py` recupera gli avvisi per lotti senza ripetere il movimento.

Identità del turno locale, proposta e ricevuta testuale sul turno. Cancellazione azzera timeline_action. Recovery PostgreSQL non classifica gli effetti nel tratto perduto.

**Intervento** — Busta attestata dal server, epoca, clausola, ricezione, chiave di conseguenza, generazione, uscita e riscontro indipendenti. Interdire vecchi esecutori e riaprire selettivamente.

**Dati e dipendenze** — 01, 03, 15, 24. Importare solo prove univoche. Trattenere minimo di riconciliazione. Non riprodurre da payload assente o backup vecchio.

**Regressioni e prove richieste** — [test_migrations](../../../apps/backend/tests/integration/database/test_migrations.py), [test_private_chat](../../../apps/backend/tests/integration/database/test_home_chat.py) e prove recovery. Due storie con stessa request, doppio commit incerto, revoca dopo backup e dispositivo vecchio.

**Limite di rientro** — Isolare famiglia o epoca. Conservare controllo, lettori e acquisizione lecita delle prove tardive.

<a id="g26"></a>

## 26 · Capacità, diagnosi e infrastruttura · REFACTOR

Il [controllo del gruppo](registro.md#stop-coorte) conserva lo stop per tutta la prova locale. L’arresto coordinato in esercizio resta da verificare.

[Percorsi locali](registro.md#percorsi-locali) · C26-07 · Riesame locale per assegnazione indivisibile, intervalli coperti e arresto anche durante la selezione.

[Passaggio di versione](registro.md#passaggio-versione) · Il [controllo di rientro](transizione.md#controllo-rientro) confronta inventario e riscontro per oggetto. Nessuna decisione ricavata dal silenzio del servizio.

[H03](../../architecture/ai/43-low-level-design/profili-operativi.md#h03) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H22](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B01](blocchi.md#b01) · [B04](blocchi.md#b04) · [B05](blocchi.md#b05) · [B14](blocchi.md#b14)

**Perimetro** — `platform/observability/, bootstrap/lifespan.py, I/contracts/{resource,evidence}.py, I/ports/{runtime_evidence,resource_control}.py, infra/uat/, compose, tooling/uat.sh`

**C26-07.** Il [controllo per obbligo e finestra](../../../apps/backend/src/dante/modules/intelligence/application/gateway.py) precede il confronto dei profili di Home. [Prova di copertura temporale](registro.md#qualifica-integrata) con ora ripetuta. Il [controllo del gruppo](../../../apps/backend/src/dante/modules/intelligence/application/rollout.py) conserva l’arresto di entrambi i profili anche se manca un rapporto valido. Il [riesame delle ripetizioni](registro.md#riesame-trasversale) lascia libero il comando di arresto durante il confronto. Distribuzione progressiva ancora aperta.

Tracce e protezioni di piattaforma, limiti locali, lock e riserve. Nessun inventario unico delle risorse disponibili per incarico e controllo.

**Intervento** — Ammissione equa tra processi, risorse riservate ai controlli e ultimo avvio utile. Distinguere fasi e denominatori per clausola, ritardo e consumo. Esportazione a elenco chiuso.

**Dati e dipendenze** — 03, 12, 15 e 25. Separare destinazioni di log da inferenza. Nessun prompt in telemetria o migrazione di log come memoria.

**Regressioni e prove richieste** — [test_observability_logging](../../../apps/backend/tests/test_observability_logging.py), [test_observability_runtime](../../../apps/backend/tests/test_observability_runtime.py), [test_resource_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_resource_contracts.py), [test_uat_tunnel_config](../../../apps/backend/tests/test_uat_tunnel_config.py). Saturazione, allarme senza testo, stop disponibile e ripresa sotto carico.

**Limite di rientro** — Ridurre lavoro opzionale, isolare export o binding guasto. Preservare stop e recupero.

<a id="g27"></a>

## 27 · Registro operazioni e controllo dei cicli · NEW

[V32](registro.md#quote-delega) · `watches/runtime.py` passa al worker il canale locale configurato dal servizio. Dopo il commit della scheda, `watches/queue.py` ricostruisce il produttore per ogni consegna. Il ritorno alla stessa regola è rifiutato, senza nuovi lavori o invocazioni.

[Letture private](registro.md#regia-operazioni) · `I/application/private_read.py` classifica nove letture. `C/temporal_gateway.py` ammette cinque operazioni giornaliere. `C/ask.py` consuma soltanto il risultato verificato. Per le modifiche della Timeline vedere [effetti e recupero](registro.md#effetti-agenda).

`C/effect_catalog.py` ammette le operazioni native per famiglia e tipo di soggetto. `C/origin.py` lega la proiezione al turno. `C/change_basis.py` associa il nuovo bersaglio alla chiamata. `C/changes.py` confronta il passo, la base e il risultato prima di completare il gruppo. `C/actions.py`, `C/service.py` e `C/history.py` condividono la verifica per ripetizione ed esito. `C/occurrence_move.py` e `C/week.py` conservano anche il gruppo di creazioni associato al movimento. L’ordine e la prova di visualizzazione restano in `C/presentation.py`. Il [bilancio fra titolari](registro.md#bilancio-parti) riunisce i riscontri lasciando a ciascun produttore il proprio registro.

La clausola personale passa da `C/series_preference.py` a `memory/owner.py`. I comandi personali di Home, compresi quelli dell’interprete, confrontano l’esito sotto il blocco del titolare. `C/availability.py` lega la lettura al turno e controlla separatamente l’offerta. `temporal/availability.py` verifica la corrispondenza della base. `watches/availability.py`, `watches/panel.py` e `watches/receipts.py` distinguono proposta iniziale, revisione del comando, stato corrente ed eventuale autorizzazione della card. `C/series_suggestion.py` richiede un bersaglio corrente in `memory/targets.py` anche senza preferenze utilizzabili.

[H06](../../architecture/ai/43-low-level-design/profili-operativi.md#h06) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H16](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [H17](../../architecture/ai/43-low-level-design/profili-operativi.md#h17) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [B01](blocchi.md#b01) · [B03](blocchi.md#b03) · [B04](blocchi.md#b04) · [B05](blocchi.md#b05) · [B11](blocchi.md#b11)

**Perimetro** — `C/actions.py, temporal_gateway.py, I/contracts/policy.py, S/application.py`

Dispatch esplicito, azioni autorizzate localmente. Un registro di famiglie Search non descrive comando, effetto o causalità. Home non abilita tool nativi provider.

**Intervento** — Descrittore per operazione e versione, autorizzazione server, prerequisiti, risultato, costo, retry e riconciliazione. Radice e causa immediata prima di spesa o mutazione. Nessun arco automatico implicito.

**Dati e dipendenze** — 03, 06, 12, 20 e 25. Nessuna conversione di trace in origine. Propagare identità ai derivati anche su strumenti interni.

**Regressioni e prove richieste** — [test_effect_contracts](../../../apps/backend/tests/unit/modules/intelligence/test_effect_contracts.py), [test_provider_transport_boundaries](../../../apps/backend/tests/unit/test_provider_transport_boundaries.py). V31–V50, ritorno diretto, convergenza di due rami e avanzamento finito.

**Limite di rientro** — Disattivare l’arco problematico mantenendo controllo e prosecuzioni dovute.

<a id="g28"></a>

## 28 · Iniziativa e attenzione · NEW

[Risposta persa](registro.md#ricevuta-interruzione) · G20/G28. `settle_attempt` verifica l’esito rispetto alla prenotazione originale. Nessuna autorizzazione di trasporto proviene dalla revisione della ricevuta.

[Prove di provenienza e termine](registro.md#criteri-vigenti) · `I/application/attention.py` separa dichiarazione e segnali dipendenti, campione e intervallo provato. `watches/opportunities.py` verifica la proiezione personale sui due temi. `watches/suggestions.py` verifica anche le ascendenze sulle ricevute del pannello. Dopo la scrittura ricontrollare il termine sia per la scheda sia per `watches/attention_budget.py`.

[Periodi e concorrenza](registro.md#basi-piani) · `I/application/attention.py` verifica sequenze e periodi assegnati. `watches/attention_budget.py` distingue i due passaggi dell’ora locale anche dopo la scrittura. `watches/opportunities.py` isola le occasioni discordanti e controlla il tempo comune al lotto. Per [transizioni e periodi](registro.md#fonti-settimana) `watches/progress.py` verifica l’avanzamento e rivalida la fonte alla prenotazione interna. Nessun trasporto aggiunto.

[Margine utile e arbitraggio](registro.md#tempo-attenzione) · G26 e G28. `I/application/attention.py` riusa `Schedule` per il passaggio garantito e indicizza una volta le prenotazioni per persona e per tema. `watches/attention_budget.py` condivide i controlli fra ingresso singolo, lotto e periodo. Dopo la scrittura il vincitore deve essere ancora valido. In `watches/suggestions.py` verificare attivazione e rinvio anche dopo l’ultima scrittura. Nessuna attivazione di trasporti.

[H14](../../architecture/ai/43-low-level-design/profili-operativi.md#h14) · [H15](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [B12](blocchi.md#b12)

**Perimetro** — `Confine futuro di iniziativa. C/ask.py e session_panel_api.py offrono letture`

Un risultato di disponibilità e un promemoria nativo non autorizzano iniziativa generalizzata.

**Intervento** — Arbitrare tra occasione alla visita, monitoraggio richiesto e interruzione ammessa. Misurare novità, silenzio, scadenza, canale e budget comune.

**Dati e dipendenze** — 19, 20, 23, 26 e 27. Nessuna impostazione di contatto ricavata da vecchia conversazione.

**Regressioni e prove richieste** — Nuove prove su due trigger della stessa causa, visita tardiva, revoca e ritardo di pubblicazione. Non riusare test email come prova.

**Limite di rientro** — Spegnere iniziativa facoltativa, preservare obblighi e ricevute.

G28 · [Ricalcolo e ritiro](registro.md#ritiro-suggerimenti). [Suggestions.review](../../../apps/backend/src/dante/modules/watches/suggestions.py) rimuove la preparazione precedente prima della nuova lettura. Può recuperarla se lo stesso titolare, la stessa autorizzazione, la stessa revisione e le stesse righe sono ancora valide. In preparazione, riuso e visita, dopo l’ultima attesa SQL rilegge [la vista locale](registro.md#ultima-vista) e conserva solo le righe provate ancora ammesse, nel nuovo ordine. I permessi persistenti restano sotto blocco del titolare. La sola esposizione o scadenza non alimenta le preferenze.

<a id="g29"></a>

## 29 · Connettori e integrazioni · NEW

Nel [catalogo locale](registro.md#scadenze-connettori) le versioni hanno termini distinti per invio e ricezione differita. Continuano a valere la scadenza del mandato, i limiti di costo e il legame al destinatario.

[Corrispondenza delle sorgenti](../../../apps/backend/src/dante/modules/integrations/journal.py) prima delle letture e delle nuove uscite. [Riscontri](../../../apps/backend/src/dante/modules/integrations/effects.py) isolati per tentativo quando lo stato autenticato è sconosciuto. [Prove con trasporto locale](registro.md#continuita-versioni).

[H17](../../architecture/ai/43-low-level-design/profili-operativi.md#h17) · [H18](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [H20](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [H24](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [B09](blocchi.md#b09) · [B13](blocchi.md#b13)

**Perimetro** — `Confine Integration Hub, I/ports/provider_adapter.py, auth/provider_flow.py`

Trasporto modello e login esterno esistono. Nessuno dei due dimostra sincronizzazione di un calendario o mandato di scrittura esterno.

[Disponibilità segmentata](registro.md#piano-intero) · `I/contracts/connector.py` e `I/ports/connector.py` ammettono una risposta composta del traduttore sintetico. `I/application/connector_boundary.py` verifica la partizione. `modules/integrations/synchronization.py` richiede la garanzia opzionale e ricontrolla la concessione. `modules/integrations/availability.py` addebita intervalli e byte prima della deduplicazione. Nessuna chiamata in più o capacità di prenotazione.

**Intervento** — Profilo per operazione, cursore e generazione, prova di indipendenza, versioni, esito ambiguo e riconciliazione. Futuri Mondi attraverso lo stesso registro.

**Dati e dipendenze** — 03, 10, 25 e 27. Non riciclare credenziali di login. Importare solo fatti attribuibili. Separare campi locali ed esterni.

**Regressioni e prove richieste** — Nuove prove con connettore disabilitato o simulato. Pagina mista, eco, 202 seguito da stop, callback e polling duplicati.

**Limite di rientro** — Lettura ammessa o quarantena. Nessuna nuova emissione dubbia.

<a id="g30"></a>

## 30 · Qualificazione e laboratorio · ADAPT

[Beneficio del revisore](registro.md#riesame-trasversale) · Il [confronto per popolazione](../../../tooling/ai-evals/evaluation_population.py) richiede un guadagno al primo tentativo per famiglia e sull’insieme delle ripetizioni, per ciascuna classe valutata. Le due letture della stessa storia restano abbinate.

La [raccolta anonima](../../../tooling/ai-evals/blind_calibration.py) separa l’assegnazione privata dalla coppia mostrata, ricompone le due posizioni della risposta e consegna i giudizi a [`calibrate`](../../../tooling/ai-evals/qualification.py). [Prova offline](registro.md#giudizi-ciechi). La provenienza dei voti umani resta responsabilità del titolare.

L’[indice di esecuzione](registro.md#riscontri-ac26) distingue i cataloghi, vincola le identità delle varianti e ricontrolla tutti i gruppi per revisione. Per [AC06–10 e AC20](registro.md#riscontri-regia) confronta anche le esclusioni con i rinvii approvati, separando la copertura eseguibile dal giudizio sul requisito. Per [AC05 e AC11–19](registro.md#riscontri-decisioni) registra, anche nelle esecuzioni comuni, l’identità del tentativo, l’ordine relativo effettivo e i tempi delle tre fasi. Per [AC21–24](registro.md#riscontri-ac23-ac24) tiene separati i riscontri comuni e quelli dei rami condizionali. La verifica locale richiede rapporti provenienti da un esecutore fidato.

[Inventario e ripetizioni](registro.md#prove-ripetibili) · [Piano](../../../tooling/ai-evals/scenario_plan.py) per caso, obbligo e parametro. [Esecuzione](../../../tooling/ai-evals/repeat_trials.py) per gruppo in un processo nuovo, identificativi opachi delle basi di prova, misure delle fasi e giudizi successivi collegati ai tentativi. [Criteri](../../../tooling/ai-evals/qualification.py) per le trasformazioni. [Confronti](../../../tooling/ai-evals/evaluation_population.py) per revisioni disponibili alla decisione e pacchetto di prove. Il riferimento indipendente resta presso il responsabile.

[Protocollo A e osservatori](registro.md#verifica-obblighi) · Per AC25 usare l’[indice delle asserzioni](../../../tooling/ai-evals/execution_index.py) e confrontare entrambe le selezioni sulla stessa revisione. Nel laboratorio tenere separati i riferimenti umani dalle prove sintetiche del criterio. Per il revisore ricostruire le decisioni da tutte le coppie, inclusi i casi non selezionati.

[Catalogo e tentativi](registro.md#catalogo-asserzioni) · Verificare con [acceptance_catalog](../../../tooling/ai-evals/acceptance_catalog.py) l’identità della condizione e delle dipendenze prima di collegare la prova. Mantenere nel rapporto diretto ogni caso selezionato, anche quando il costo impedisce ulteriori invii.

[Riesame G–I e C25](registro.md#percorsi-rimanenti) · Nel [confronto](../../../tooling/ai-evals/evaluation_population.py) conservare inventario, soglie, ripetizioni e giudizi concorrenti. Ricostruire prima le coppie per famiglia e poi i motivi di blocco. Le prove con modelli veri restano limitate alla configurazione effettiva.

[Percorsi locali](registro.md#percorsi-locali) · Distinguere il riscontro PostgreSQL su C–F dalla ricomposizione globale A–I.

Per i protocolli B e C confrontare le [strategie di ricerca](registro.md#confronto-recupero) e i [piani](registro.md#stabilita-concorrente) a parità di limiti sul medesimo problema.

[Passaggio di versione](registro.md#passaggio-versione) · Il gateway accetta solo osservazioni inerti prima del confronto fra profili. Costo, permessi, copertura e trasferimenti incerti restano distinti.

[H21](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [H22](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [H23](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [H25](../../architecture/ai/43-low-level-design/profili-operativi.md#h25) · [H26](../../architecture/ai/43-low-level-design/profili-operativi.md#h26) · [B04](blocchi.md#b04) · [B10](blocchi.md#b10) · [B14](blocchi.md#b14)

**Perimetro** — `tooling/ai-evals/, apps/backend/tooling/ai_lab/, config/intelligence/lab/, tests, docs/development/test-case-registry.json`

[Qualifica integrata](registro.md#qualifica-integrata) con [varianti e rivalutazione](../../../tooling/ai-evals/qualification.py), [campioni e decisioni](../../../tooling/ai-evals/evaluation_population.py) e [ricerca](../../../apps/backend/tooling/ai_lab/retrieval.py). I risultati raccolti possono fermare una valutazione. Non abilitano una destinazione.

Fixture sintetiche, mock, routing, strumenti di costo, corpus e prove di confine. Qualificazione storica limitata alle rispettive versioni.

Le [prove sul piano](../../../apps/backend/tests/unit/modules/intelligence/test_plan_constraints.py) confrontano i costi con l’enumerazione indipendente. Per i risultati del confronto e le [prove di accettazione delle serie](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) vedere [vincoli dei piani](registro.md#vincoli-piani).

**Intervento** — Mantenere casi indipendenti e confronti ripetibili. Separare utilità, sicurezza, costo e latenza. Attestare composizione e scadenza, criteri per popolazione e decisione. Nessuna dipendenza di runtime dagli strumenti.

**Dati e dipendenze** — Tutti i proprietari. Conservare risultati originali, inventariare asserzioni e prove mancanti. Non promuovere gli AC a file di test.

**Regressioni e prove richieste** — [test_dialogue_lab](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py), [test_dialogue_routing](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py), [test_eval_tooling](../../../tooling/ai-evals/tests/test_eval_tooling.py), [test_decision_extension_v4](../../../tooling/ai-evals/tests/test_decision_extension_v4.py). Controllo negativo, riproducibilità e capacità escluse dall’attivazione.

**Limite di rientro** — Nessun rilascio del profilo privo di prova. Tornare solo a una composizione ancora qualificata e leggibile.
