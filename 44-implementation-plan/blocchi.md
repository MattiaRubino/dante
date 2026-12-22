# Schede esecutive di consegna

[Ingresso 44](README.md) · [Compatibilità](compatibilita.md) · [Tracciabilità](copertura.md) · [Verifiche e ripresa](verifiche.md)

B00–B14 sono blocchi locali al piano 44. Non sostituiscono le fasi della roadmap né la numerazione dei workstream applicativi. I collegamenti ai test identificano file da leggere nel candidato, non dimostrano copertura o esecuzione. Dove mancano i nuovi comportamenti aggiungere l’asserzione appropriata sul confine che ne possiede la prova. Per ciascuna scheda applicare anche [il protocollo comune](verifiche.md#ciclo).

<a id="b00"></a>

## B00 · Base di consegna e differenze

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Ricostruire gli ingressi che possono riattivare un produttore e censire i punti di commit con la [scheda di inventario](cicli-automazioni.md#inventario).

**Prerequisiti.** Inizio del piano. Nessuna modifica applicativa. **Profili.** [H01](../43-low-level-design/profili-operativi.md#h01), [H02](../43-low-level-design/profili-operativi.md#h02), [H03](../43-low-level-design/profili-operativi.md#h03), [H04](../43-low-level-design/profili-operativi.md#h04).

**Obiettivo.** Fissare la revisione dei documenti e il codice destinatario. Consultare lo stato reale, selezionare le fonti autorevoli e classificare ogni riga della matrice.

**Punti di intervento.** Nessun file applicativo da cambiare in B00. Produrre nel passaggio di consegne la tabella delle differenze, comprese proposte che hanno bisogno di una decisione UI.

**Sequenza di lavoro**

1. Registrare SHA, worktree, modalità di integrazione e fase effettiva.
2. Confrontare moduli, API, schema, ruoli e prove del candidato con la base.
3. Per ogni comportamento distinguere già presente, assente, incompatibile o non dimostrato.
4. Collegare proprietario e documentazione.
5. Rilevare migrazioni applicate e numerazione corrente dal Dictionary.

**Specifica operativa.** [Compatibilità](compatibilita.md)

**Prove da esaminare.** [test_migrations.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_migrations.py) · [test_work_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_work_contracts.py)

**Uscita verificabile.** Se su main è presente solo la lettura, nessuna scrittura viene considerata già disponibile. Produrre il prospetto di B00 e programmare il recupero dei prerequisiti secondo la matrice di compatibilità prima dei blocchi che li consumano.

**Limite e rientro.** Mancano il proprietario o il ramo effettivo, oppure due fonti autorevoli si contraddicono. Fermare il solo percorso coinvolto e riportare la differenza puntuale.

<a id="b01"></a>

## B01 · Identità, facoltà e prova minima

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Stabilire chi può attestare un gesto indipendente e collegare conferma, correzione o ripresa all’operazione originaria.

**Prerequisiti.** [B00](#b00). **Profili.** [H15](../43-low-level-design/profili-operativi.md#h15), [H20](../43-low-level-design/profili-operativi.md#h20), [H23](../43-low-level-design/profili-operativi.md#h23).

**Obiettivo.** Costruire il confine comune tra richiesta, soggetto, attore, destinatario, scopo e prove. Privilegiare un percorso in sola lettura.

**Punti di intervento.** Intelligence contracts/work, policy, egress, effects, publication e verification. Adattatori di sessione e servizio chat. Preservare READ_ONLY e NO_EFFECT sul contratto storico.

**Sequenza di lavoro**

1. Inventariare le facoltà effettive per operazione e superficie.
2. Risolvere l’ambito dal server.
3. Separare stati di turno, proposta ed effetto.
4. Fornire decisioni tipizzate, versione del diritto e causa minimizzata.
5. Aggiungere al contratto di diagnostica le fasi osservabili e il filtro dati prima dell’export.

**Specifica operativa.** [15-mandati](../43-low-level-design/15-mandati.md) · [regia-modelli · confini](../43-low-level-design/regia-modelli.md#confini) · [23-osservabilita](../43-low-level-design/23-osservabilita.md)

**Prove da esaminare.** [test_egress_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_egress_contracts.py) · [test_effect_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_effect_contracts.py) · [test_publication_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_publication_contracts.py) · [test_policy_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_policy_contracts.py)

**Uscita verificabile.** Due identità, stessa etichetta visibile e risorse differenti. Una revoca fra lettura e presentazione toglie il dettaglio. Assenza di testo privato in tracce e metriche.

**Limite e rientro.** In assenza di prova dell’ambito negare la capacità. Il lettore preesistente resta sul proprio contratto. Nessuna espansione implicita di privilegi.

<a id="b02"></a>

## B02 · Contratto Home e recupero

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Conservare la ricevuta al retry. Mostrare sul lavoro esistente un esito parziale rilevante senza generare un contatto dalla diagnostica.

**Prerequisiti.** [B01](#b01). **Profili.** [H05](../43-low-level-design/profili-operativi.md#h05), [H07](../43-low-level-design/profili-operativi.md#h07), [H08](../43-low-level-design/profili-operativi.md#h08), [H23](../43-low-level-design/profili-operativi.md#h23).

**Obiettivo.** Rendere osservabile il ciclo del turno attraverso il client esistente senza ancora introdurre effetti autonomi.

**Punti di intervento.** chat/contracts.py, api.py, service.py, history.py. Client generato, ai-surface/remote.ts, conversation.tsx, thread.tsx e rendering. Non riscrivere il pannello.

**Sequenza di lavoro**

1. Prima preservare i quattro ingressi e le finestre.
2. Mappare problemi per codice e operazione.
3. Aggiungere l’outcome autenticato per richiesta con parti inizialmente vuote sui dati storici.
4. Generare client e schemi.
5. Collegare alla vista il recupero oltre la finestra e la gestione delle risposte tardive.
6. Attivare il riscontro di presentazione solo dopo il supporto di B05.

**Specifica operativa.** [chat-home](../43-low-level-design/chat-home.md) · [05-contratti · c05-04](../43-low-level-design/05-contratti.md#c05-04)

**Prove da esaminare.** [chat-transport.test.ts](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) · [home-chat.spec.ts](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts) · [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py)

**Uscita verificabile.** Perdita della ricevuta e turno uscito dalla prima pagina. Due schede allo stesso head, cambio identità, rigenerazione, citazione ritirata. Un 422 temporale non segnala lunghezza. Nessun secondo invio.

**Limite e rientro.** Se il nuovo lettore non è disponibile mantenere il recupero attuale. Disattivare solo le rappresentazioni nuove. Mai ricostruire effetti dalla prosa.

<a id="b03"></a>

## B03 · Regia e interpretazione senza effetti

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Validare identità e grafo finito. Impedire che il modello costruisca una causa indipendente o un passaggio implicito.

**Prerequisiti.** [B01](#b01), [B02](#b02). **Profili.** [H06](../43-low-level-design/profili-operativi.md#h06), [H07](../43-low-level-design/profili-operativi.md#h07), [H08](../43-low-level-design/profili-operativi.md#h08).

**Obiettivo.** Introdurre clausole, profili e controlli locali su esempi sintetici, con esecuzione operativa esclusa.

**Punti di intervento.** intelligence/application/structured_output.py, conversation.py, timeline_intent.py, dispatch.py e dialogue.py. chat/context.py, ask.py e service.py.

**Sequenza di lavoro**

1. Separare la raccolta dei segmenti dal matching nativo.
2. Realizzare il grafo e la revisione P3.
3. Aggiungere la decodifica prima della mappa JSON e verificare la copertura semantica.
4. Usare il percorso conversazionale per esempi e riportati.
5. Comporre i risultati localizzati da prove sintetiche.
6. Confrontare col comportamento del candidato sulle forme IT/EN.

**Specifica operativa.** [regia-modelli · regia](../43-low-level-design/regia-modelli.md#regia) · [07-contratti · c07-02](../43-low-level-design/07-contratti.md#c07-02) · [profili-operativi · h07](../43-low-level-design/profili-operativi.md#h07)

**Prove da esaminare.** [test_dialogue_routing.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py) · [test_dialogue_turn.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py) · [test_home_dialogue.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) · [test_context_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_context_contracts.py)

**Uscita verificabile.** Chiavi duplicate, troncamento, correzione a sola anteprima, «la seconda» su vista superata, comando indipendente e clausola irrisolta. Il risultato del modello non conferma nulla.

**Limite e rientro.** Mantenere P1 sui soli percorsi coperti. Profilo incompleto produce chiarimento o indisponibilità locale. Ripristinare la versione precedente degli interpreti prima di abilitarli a effetti.

<a id="b04"></a>

## B04 · Gateway, costo e capacità

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Prenotare entro i limiti condivisi prima di invocare un modello. Un ramo negato non deve consumare una chiamata.

**Prerequisiti.** [B01](#b01), [B03](#b03). **Profili.** [H18](../43-low-level-design/profili-operativi.md#h18), [H21](../43-low-level-design/profili-operativi.md#h21), [H22](../43-low-level-design/profili-operativi.md#h22).

**Obiettivo.** Introdurre ammissione per capacità e un solo responsabile dell’esposizione economica. Distinguere fase di calcolo e partenza effettiva.

**Punti di intervento.** intelligence/ports, application/attempts.py, model_access.py e adattatori outbound/model. chat/ledger.py, servizio di ammissione e configurazione del runtime.

**Sequenza di lavoro**

1. Costruire manifesto e selezione delle rotte.
2. Adattare contatori e tariffe in unità esatte.
3. Leggere in affiancamento il saldo aggregato e le prove dei tentativi, senza secondo invio.
4. Controllare budget di connessioni e invocazioni.
5. Prima dell’abilitazione reale usare anche B05 per epoche, recupero e riscontri.
6. Conservare limiti di ambiente.

**Specifica operativa.** [regia-modelli · rotte](../43-low-level-design/regia-modelli.md#rotte) · [incarichi-ricevute · passaggio](../43-low-level-design/incarichi-ricevute.md#passaggio) · [21-capacita · c21-02](../43-low-level-design/21-capacita.md#c21-02)

**Prove da esaminare.** [test_route_config.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_route_config.py) · [test_model_access_runtime.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py) · [test_openai_responses_adapter.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_openai_responses_adapter.py) · [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py)

**Uscita verificabile.** Saldo ereditato senza dettagli, ricevute duplicate, passaggio di periodo, timeout a costo ignoto, rettifica oltre massimale. Verificare che un profilo superiore non trasferisca dati su una nuova destinazione.

**Limite e rientro.** Nessun invio esterno senza composizione e budget qualificati. Prima del passaggio interrompere il lettore nuovo. Dopo spese non rappresentabili mantenere il nuovo riconciliatore.

<a id="b05"></a>

## B05 · Persistenza, esecutore e recupero

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Prima del primo produttore automatico dimostrare la [transazione di consumo](../43-low-level-design/cicli-automazioni.md#transazioni), la concorrenza sull’ultimo posto e la ripresa senza riaddebito.

**Prerequisiti.** [B01](#b01), [B02](#b02), [B04](#b04). **Profili.** [H16](../43-low-level-design/profili-operativi.md#h16), [H19](../43-low-level-design/profili-operativi.md#h19), [H24](../43-low-level-design/profili-operativi.md#h24), [H26](../43-low-level-design/profili-operativi.md#h26).

**Obiettivo.** Costruire le garanzie condivise necessarie alle promesse durevoli prima di attivare il primo incarico.

**Punti di intervento.** Proprietari applicativi, Dictionary, mapping, nuove migrazioni, ruoli runtime e worker, controllo dell’avvio. Il registro email esistente conserva il suo formato.

**Sequenza di lavoro**

1. Adottare solo le relazioni richieste dalla prima capacità.
2. Introdurre epoca, chiavi, ricevute, vincoli e ACL.
3. Separare presa e conclusione.
4. Rendere interrogabile il riscontro in B02.
5. Registrare le barriere indipendenti dove la riapertura le richiede, altrimenti attivare isolamento conservativo.
6. Dimostrare lettura storica e blocco dei vecchi esecutori.

**Specifica operativa.** [incarichi-ricevute · dati](../43-low-level-design/incarichi-ricevute.md#dati) · [dati-personali · schema](../43-low-level-design/dati-personali.md#schema) · [riapertura · registro](../43-low-level-design/riapertura.md#registro)

**Prove da esaminare.** [test_migrations.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_migrations.py) · [test_suppression_ledger.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/platform/recovery/test_suppression_ledger.py) · [test_recovery_email_reopen.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_recovery_email_reopen.py) · [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py)

**Uscita verificabile.** Arresti prima e dopo commit, doppia presa, vecchia generazione, backup anteriore a revoca e uscita, terminale senza riscontro, riutilizzo di vecchia epoca da dispositivo offline.

**Limite e rientro.** In mancanza di prova limitarsi alle letture sicure. Nessuna riapertura automatica dei casi dubbi. Non eliminare una struttura necessaria al recupero.

<a id="b06"></a>

## B06 · Disponibilità e scrittori Temporal

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Verificare che gli scrittori equivalenti conservino la causa, anche su serie e invalidazioni. Rispettare l’ordine di acquisizione intermodulo.

**Prerequisiti.** [B01](#b01), [B05](#b05). **Profili.** [H13](../43-low-level-design/profili-operativi.md#h13), [H19](../43-low-level-design/profili-operativi.md#h19).

**Obiettivo.** Dimostrare i predicati di disponibilità e necessità nel dominio prima di farci affidamento in chat.

**Punti di intervento.** Temporal authoring, schedule, occurrence, recurring, session_runtime, temporal_constraint, plan_admission, personal_plan. chat/temporal_gateway.py e timeline_checks.py.

**Sequenza di lavoro**

1. Seguire fino al commit ogni scrittore e ruolo, inclusi SQL, import e manutenzione.
2. Introdurre la radice condivisa, inizializzare le esistenti, proteggere appartenenza, revisioni e cicli ambigui.
3. Verificare ordine dei lock, pool genitore/figlio e rientro.
4. Esporre assess con copertura, fascia e limite.

**Specifica operativa.** [protezione-temporale · scrittori](../43-low-level-design/protezione-temporale.md#scrittori) · [protezione-temporale · multicommit](../43-low-level-design/protezione-temporale.md#multicommit) · [13-piani · c13-02](../43-low-level-design/13-piani.md#c13-02)

**Prove da esaminare.** [test_schedule_forms_precision_dst.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_schedule_forms_precision_dst.py) · [test_occurrence_checkpoint.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_occurrence_checkpoint.py) · [test_session_runtime.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_session_runtime.py) · [test_schedule_hard_constraint_guard.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_schedule_hard_constraint_guard.py)

**Uscita verificabile.** Inserimento concorrente in fascia vuota, eccezione da altro giorno, intervalli adiacenti, ora doppia, modifica di sessione senza variazione della fascia e checkpoint interrotto.

**Limite e rientro.** Se manca uno scrittore non dichiarare l’assenza. Disabilitare la conclusione forte prima di ritirare una guardia. Conservare le regole del dominio.

<a id="b07"></a>

## B07 · Prima capacità completa, avviso privato

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Dimostrare V45 con la griglia H05, senza abilitare archi fra regole. Distinguere il contratto di verifica dall’apertura di nuovi avvisi.

**Prerequisiti.** [B02](#b02), [B03](#b03), [B04](#b04), [B05](#b05), [B06](#b06). **Profili.** [H05](../43-low-level-design/profili-operativi.md#h05), [H14](../43-low-level-design/profili-operativi.md#h14), [H16](../43-low-level-design/profili-operativi.md#h16), [H23](../43-low-level-design/profili-operativi.md#h23).

**Obiettivo.** Collegare la domanda di disponibilità H05 al solo monitoraggio condizionale e alla singola pubblicazione privata.

**Punti di intervento.** Servizio incarichi e worker, porta Temporal, compositore Home e proprietario pannello. La via server non dipende dalla presenza del browser.

**Sequenza di lavoro**

1. Eseguire prima la sola lettura.
2. Poi ammissione NO_WINDOW, presa con scadenza, verifica, stop e cambio termine, infine pubblicazione e riscontro nello stesso commit.
3. Completare lettore per esiti, lista degli incarichi e protezione dopo cancellazione della chat.
4. Usare solo una superficie autorizzata.

**Specifica operativa.** [05-esecuzione · concorrenza](../43-low-level-design/05-esecuzione.md#concorrenza) · [incarichi-ricevute · comandi](../43-low-level-design/incarichi-ricevute.md#comandi) · [operazioni · contatto](../43-low-level-design/operazioni.md#contatto)

**Prove da esaminare.** [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py) · [home-chat.spec.ts](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts) · [test_schedule_reminder.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_schedule_reminder.py)

**Uscita verificabile.** Sequenza delle 12 con sette scadenze prima delle 14, una saltata. Competizione fra stop e card, refresh, cancellazione e perdita di fonte. Zero movimenti e massimo una pubblicazione.

**Limite e rientro.** Se mancano pannello, controllo indipendente o fonte idonea mantenere la sola risposta di disponibilità. Non accettare lavoro che la persona non può ritrovare e fermare.

<a id="b08"></a>

## B08 · Memoria personale e ritiro

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Conservare la discendenza della proposta e propagare il ritiro senza creare una nuova evidenza di scelta.

**Prerequisiti.** [B02](#b02), [B03](#b03), [B05](#b05). **Profili.** [H09](../43-low-level-design/profili-operativi.md#h09), [H20](../43-low-level-design/profili-operativi.md#h20), [H24](../43-low-level-design/profili-operativi.md#h24).

**Obiettivo.** Rendere le conoscenze B+C selettive per fonte, dimensione e finalità, con controllo personale effettivo.

**Punti di intervento.** chat/preferences.py, context.py, history.py, proprietario del profilo, activity_preference e account_application_context. Migrazioni solo in avanti.

**Sequenza di lavoro**

1. Partire dalle preferenze confermate, confrontare lettura vecchia e nuova per campo e data.
2. Introdurre provenienza e controllo prima dell’acquisizione automatica.
3. Collegare correzione, sospensione e invalidazione al ciclo di vita della chat e alle proiezioni.
4. Verificare accesso autonomo alle regole adottate.

**Specifica operativa.** [dati-personali · memoria](../43-low-level-design/dati-personali.md#memoria) · [dati-personali · ritiro](../43-low-level-design/dati-personali.md#ritiro) · [09-controllo · c09-14](../43-low-level-design/09-controllo.md#c09-14)

**Prove da esaminare.** [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py) · [test_migrations.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_migrations.py) · [test_context_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_context_contracts.py)

**Uscita verificabile.** Pausa nulla, temporaneo senza durata, cambio retroattivo, affermazione con dipendenza unica o indipendente, cancellazione e reimportazione da copia precedente.

**Limite e rientro.** Escludere famiglie prive di politica o ritiro. Dopo una sospensione non rappresentabile impedire al vecchio scrittore di sostituirla con una regola più permissiva.

<a id="b09"></a>

## B09 · Ricerca e contesto integrati

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Una reindicizzazione non genera una nuova iniziativa. Non attribuire una lettura mista al primo produttore trovato.

**Prerequisiti.** [B03](#b03), [B04](#b04), [B08](#b08). **Profili.** [H08](../43-low-level-design/profili-operativi.md#h08), [H10](../43-low-level-design/profili-operativi.md#h10), [H17](../43-low-level-design/profili-operativi.md#h17).

**Obiettivo.** Fornire alla regia gruppi di prove aggiornati e autorizzati, preservando la copertura anche durante la ricostruzione.

**Punti di intervento.** Intelligence contracts/retrieval, context, references, semantic_query. Lettori e proiezioni dei proprietari, costruttore del contesto, cache e query Home.

**Sequenza di lavoro**

1. Legare lettori nativi a bisogni e versioni.
2. Introdurre testo PostgreSQL per le famiglie necessarie.
3. Applicare filtri prima di risultati ed estratti.
4. Includere smentite e rettifiche prima del taglio.
5. Aggiornare in affiancamento le generazioni dell’indice e proteggere lo scambio.

**Specifica operativa.** [dati-personali · ricerca](../43-low-level-design/dati-personali.md#ricerca) · [regia-modelli · contesto](../43-low-level-design/regia-modelli.md#contesto) · [10-prove · c10-03](../43-low-level-design/10-prove.md#c10-03)

**Prove da esaminare.** [test_retrieval.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_retrieval.py) · [test_reference_resolution.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_reference_resolution.py) · [test_semantic_query.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_semantic_query.py)

**Uscita verificabile.** Omonimi, vendita dopo acquisto, pagina mancante, revoca fra ricerca e consegna, fonte ritirata durante reindicizzazione. Una finestra corta non elimina la negazione.

**Limite e rientro.** Se proiezione arretrata usare accesso canonico sostenibile o dichiarare il limite. Nessun vettore, reranker o allegato obbligatorio per chiudere questo blocco.

<a id="b10"></a>

## B10 · Stime e adattamento

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Escludere auto-rinforzo da copie, esposizioni e suggerimenti. Verificare anche la scelta indipendente successiva.

**Prerequisiti.** [B08](#b08), [B09](#b09). **Profili.** [H11](../43-low-level-design/profili-operativi.md#h11), [H12](../43-low-level-design/profili-operativi.md#h12), [H25](../43-low-level-design/profili-operativi.md#h25).

**Obiettivo.** Applicare E0 ed E1 e rendere E2 disponibile solo per gruppi equivalenti con dati qualificati.

**Punti di intervento.** Proiezioni delle registrazioni, episodio di scelta, valutatore dei criteri e ordinamento delle alternative. Riutilizzare la vista di B02.

**Sequenza di lavoro**

1. Separare fattibilità, presentazione e selezione, includere versione della vista.
2. Conteggiare un episodio per scelta indipendente.
3. Calcolare stime con unità e denominatore dichiarati.
4. Introdurre l’ordine neutro deterministico e l’astensione.
5. Collegare stop dell’apprendimento e ricalcolo dopo ritiro.

**Specifica operativa.** [dati-personali · scelta](../43-low-level-design/dati-personali.md#scelta) · [12-criteri · c12-05](../43-low-level-design/12-criteri.md#c12-05)

**Prove da esaminare.** [test_session_recording_editor.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_session_recording_editor.py) · [test_home_dialogue.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py)

**Uscita verificabile.** Scelta obbligata, tutte le alternative in seconda pagina mai mostrata, episodio duplicato, rettifica e periodo dominante. Escludere sessioni non verificate dal conteggio delle complete.

**Limite e rientro.** In mancanza di politica qualificata mantenere E2 neutro. Un dato descrittivo non autorizza modifica di metodo o nuovi contatti.

<a id="b11"></a>

## B11 · Piano e comandi di dominio

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Separare e1, e2 e proposta di nuovo piano. Una scrittura prodotta dal piano non autorizza il pianificatore a riavviarsi.

**Prerequisiti.** [B03](#b03), [B05](#b05), [B06](#b06), [B09](#b09), [B10](#b10). **Profili.** [H12](../43-low-level-design/profili-operativi.md#h12), [H13](../43-low-level-design/profili-operativi.md#h13), [H15](../43-low-level-design/profili-operativi.md#h15), [H16](../43-low-level-design/profili-operativi.md#h16).

**Obiettivo.** Integrare simulazione e adozione garantendo identità, permanenza della prova e rispetto dei limiti del servizio.

**Punti di intervento.** chat/actions.py, plan_changes.py, series_changes.py, recording_changes.py, week.py. Temporal schedule_move, plan_admission e personal_plan.

**Sequenza di lavoro**

1. Prima riprodurre le forme native e la simulazione senza scrittura.
2. Separare generatore, verificatore e controfattuale.
3. Collegare consenso e commit su una singola occorrenza.
4. Estendere per famiglia solo con supporto effettivo, inclusi eventuali gruppi atomici e seguito.
5. Ricontrollare oggetti e conseguenze indirette.

**Specifica operativa.** [operazioni · piano](../43-low-level-design/operazioni.md#piano) · [operazioni · strumenti](../43-low-level-design/operazioni.md#strumenti) · [incarichi-ricevute · commit](../43-low-level-design/incarichi-ricevute.md#commit)

**Prove da esaminare.** [test_candidate_solver.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/test_candidate_solver.py) · [test_plan_admission.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_plan_admission.py) · [test_governed_schedule_move.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/temporal/test_governed_schedule_move.py) · [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py)

**Uscita verificabile.** oc16 con preparazione, modifica esterna alla fascia, piano alternativo con X fermo, proposta numero errato, cambio di ramo, sessione aperta, e1 confermato ed e2 differito.

**Limite e rientro.** Mantenere sola simulazione sul ramo senza proprietario componibile o mandato. Non disfare uno spostamento riuscito per compensare automaticamente una notifica fallita.

<a id="b12"></a>

## B12 · Proattività e attenzione

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Verificare causa, novità e attenzione separatamente. Isolare sorgenti in raffica preservando stop e incarichi validi.

**Prerequisiti.** [B07](#b07), [B08](#b08), [B10](#b10), [B11](#b11). **Profili.** [H14](../43-low-level-design/profili-operativi.md#h14), [H15](../43-low-level-design/profili-operativi.md#h15), [H21](../43-low-level-design/profili-operativi.md#h21), [H23](../43-low-level-design/profili-operativi.md#h23).

**Obiettivo.** Estendere la singola occasione H05 a proposte alla visita, analisi anticipata e scoperta secondo policy.

**Punti di intervento.** Servizio incarichi, arbitro di attenzione e pannello condiviso. Nessun avatar o nuovo canale necessario.

**Sequenza di lavoro**

1. Separare obblighi espliciti da suggerimenti.
2. Identificare causa, novità, scopo e canale.
3. Applicare silenzio, rinvio, rifiuto, quiete e budget.
4. Rileggere lo stato alla presentazione.
5. Misurare utilità e disturbo senza apprendere dalla sola mancata risposta.

**Specifica operativa.** [operazioni · contatto](../43-low-level-design/operazioni.md#contatto) · [14-contatto · c14-05](../43-low-level-design/14-contatto.md#c14-05)

**Prove da esaminare.** [home-chat.spec.ts](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts) · [test_resource_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_resource_contracts.py)

**Uscita verificabile.** Due trigger della stessa causa, visita dopo scadenza, occasione già pubblicata, canale disabilitato, arretrato e stop durante inferenza.

**Limite e rientro.** Nessuna interruzione implicita. Disattivare le iniziative facoltative senza perdere gli obblighi richiesti ancora validi.

<a id="b13"></a>

## B13 · Confine delle integrazioni

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Qualificare correlazione e attribuzione per capacità. Applicare [rientri e pagine miste](../43-low-level-design/cicli-automazioni.md#rientro) anche al cambio di connessione.

**Prerequisiti.** [B04](#b04), [B05](#b05), [B09](#b09), [B11](#b11). **Profili.** [H17](../43-low-level-design/profili-operativi.md#h17), [H18](../43-low-level-design/profili-operativi.md#h18), [H20](../43-low-level-design/profili-operativi.md#h20), [H24](../43-low-level-design/profili-operativi.md#h24).

**Obiettivo.** Verificare il contratto di un adattatore senza rendere obbligatoria la connessione ad alcun servizio esterno.

**Punti di intervento.** Porte e adattatori tipizzati, inventario destinazioni, riscontri e quarantena. Le integrazioni reali restano subordinate a caso d’uso e autorizzazione.

**Sequenza di lavoro**

1. Separare identità del collegamento, cursore, autorizzazioni e prove di effetto.
2. Definire capacità per verbo e versione.
3. Per un provider effettivamente scelto qualificare letture e riconciliazione prima di ogni scrittura.
4. Prevedere sostituti senza accesso di rete per i casi deterministici.

**Specifica operativa.** [17-connettori](../43-low-level-design/17-connettori.md) · [operazioni · strumenti](../43-low-level-design/operazioni.md#strumenti)

**Prove da esaminare.** [test_egress_contracts.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_egress_contracts.py) · [test_provider_transport_boundaries.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/test_provider_transport_boundaries.py) · [test_openai_sdk_transport.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_openai_sdk_transport.py)

**Uscita verificabile.** Errore parziale, scadenza cursore, 202 seguito da stop, callback e polling duplicati, revoca fra richiesta e risposta.

**Limite e rientro.** Chiudere la consegna locale anche con tutti i connettori esterni disabilitati. Se una funzione li richiede omettere quella funzione e dichiararne il limite.

<a id="b14"></a>

## B14 · Accettazione, migrazione e passaggio di consegne

**[Cicli fra automazioni](cicli-automazioni.md#sequenza).** Raccogliere gli esiti di V31–V50 e verificare [arresto, migrazione e rientro](cicli-automazioni.md#rilascio) sulla revisione effettiva.

**Prerequisiti.** [B07](#b07), [B08](#b08), [B09](#b09), [B10](#b10), [B11](#b11), [B12](#b12), [B13](#b13). **Profili.** [H21](../43-low-level-design/profili-operativi.md#h21), [H22](../43-low-level-design/profili-operativi.md#h22), [H23](../43-low-level-design/profili-operativi.md#h23), [H24](../43-low-level-design/profili-operativi.md#h24), [H25](../43-low-level-design/profili-operativi.md#h25), [H26](../43-low-level-design/profili-operativi.md#h26).

**Obiettivo.** Raccogliere una prova coerente per ogni capacità inclusa, decidere l’attivazione per perimetro e consegnare lo stato verificabile.

**Punti di intervento.** Proprietari di tutte le capacità attivate, registro delle prove, runbook e handoff. Non modificare la cronologia della ricerca.

**Sequenza di lavoro**

1. Riconciliare contratti, scenari ed evidenze sulla stessa versione.
2. Verificare arresto e ripristino, limiti e cambio di epoca, soglie di servizio e classi escluse.
3. Applicare le regole di accettazione del progetto.
4. Aggiornare i documenti destinatari e archiviare solo materiali realmente sostituiti.

**Specifica operativa.** [Verifiche](verifiche.md) · [riapertura · obiettivi](../43-low-level-design/riapertura.md#obiettivi) · [26-compatibilita · c26-08](../43-low-level-design/26-compatibilita.md#c26-08)

**Prove da esaminare.** [test_recovery_material_state_retirement.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_recovery_material_state_retirement.py) · [test_suppression_ledger.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/platform/recovery/test_suppression_ledger.py) · [test_home_chat.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py) · [home-chat.spec.ts](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts)

**Uscita verificabile.** Controllo sulla build candidata effettiva, ritiro e rollback provato per i profili qualificati. Confronto fra obblighi e prove, incluse esclusioni motivate.

**Limite e rientro.** Nessuna promozione generale per il solo esito di un sottoinsieme. Prima di una scrittura incompatibile consentire il ritorno solo se dimostrabile, altrimenti congelare le nuove partenze e correggere in avanti.
