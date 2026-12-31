# C19 · Dati, proprietari e migrazioni · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#costo-cambiamento) · [Disegno](../42-high-level-design/19-dati.md) · [Fonti](../42-high-level-design/19-22-evidenze.md#h19) · [Scenari](19-22-accettazione.md#ac19) · [Revisione](19-22-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Nomi delle relazioni proposti per discutere vincoli e transazioni. Nessun nome riserva un nuovo oggetto di dominio. [ADR-010](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-010-postgresql-persistence-constitution.md#L44-L114) e [CP6-02](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/backend-cp6-02-postgresql-persistence-constitution.md#L906-L970) prevalgono su questa proposta. Prima di introdurre una relazione verificare se il contratto è già posseduto da un servizio e dal relativo Dictionary.

<a id="c19-01"></a>

## C19-01 · Identità, revisioni e unità

- Identità stabile di oggetto Dante indirizzabile con `uuid` e criterio UUIDv7 del progetto. L’ordine temporale usa istanti ed eventi pertinenti. Una riga di dettaglio locale può essere indirizzata dal proprietario e dalla propria chiave nel suo ambito.
- Conservare `NativeRef` per oggetti nativi, `MaterialStateRef` per una versione semantica, `ScopedRecordRef` per un record nel suo proprietario, `ExternalRef` per una risorsa del fornitore. FK diretta per destinazioni omogenee. Per famiglie eterogenee ammesse usare l’integrità nativa delimitata o relazioni separate. Vietata la risoluzione applicativa di una coppia arbitraria tipo e UUID come unico vincolo.
- Revisioni intere positive per concorrenza di lavoro e configurazione. Il cambio di proprietario della presa incrementa la generazione di esecuzione. Ritiro e riconnessione modificano la generazione di accesso. La rigenerazione di un indice cambia la versione di proiezione. Questi contatori hanno domini distinti. Una ripresa non crea una nuova intenzione.
- [Tempo](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/backend-cp6-02-postgresql-persistence-constitution.md#L566-L588). Istanti assoluti `timestamptz`, date giornaliere `date`, orario civile futuro con data e zona IANA. Conservare separatamente fusi di partenza e arrivo quando pertinenti, istante risolto e regola applicata se decisivi. Intervalli reali semiaperti `[inizio,fine)` e margini dichiarati. Per tutta la giornata convertire i confini locali successivi nella zona pertinente. Un cambio di ora legale può produrre 23 o 25 ore. Risoluzione ambigua o inesistente affidata al dominio temporale.
- Importi monetari esatti con `numeric` e valuta esplicita, scarto di arrotondamento tracciabile. Interi tecnici con unità e limiti dichiarati per token, quantità, conteggi e lettura delle ricevute storiche. Ignoto, assente, costo nullo e uso incluso sono esiti diversi.

<a id="c19-02"></a>

## C19-02 · Relazioni minime e integrità

Ogni scrittura riceve il perimetro applicativo dal servizio. Per righe private collegate verificare anche la coincidenza del proprietario, mediante chiave candidata composta e relativa FK dove l’identità è omogenea. Se la relazione attraversa proprietari distinti, usare un vincolo specifico di delega o condivisione verificata. Non aggiungere un generico `tenant_id` per sostituire la semantica del dominio.

| Relazione logica | Granularità e riferimenti obbligatori | Vincolo determinante |
|---|---|---|
| Incarico e revisione | Identità dell’incarico, titolare ammesso, obiettivo tipizzato, versione, stato, mandato, termine e formato. Origine conversazionale opzionale. | Un riferimento esplicito alla revisione corrente esistente dello stesso incarico. Vecchia revisione conservata nei limiti del suo scopo. |
| Occorrenza e presa | Incarico, passo stabile, occasione logica, base materiale e termine. Generazione, assegnatario e scadenza per presa. | Occasione unica nel perimetro C16-01, con avanzamento condizionato sulla generazione corrente. Nessun riuso di una presa scaduta. |
| Proposta, vista, decisione | Autorità della proposta, revisione, opzione, destinatario, differenze e stato. | La scelta riferisce la revisione mostrata e l’opzione appartenentevi. Una decisione terminale vincente per quella revisione. |
| Effetto e associazione Temporal | Conseguenza immutabile, ruolo, intento, bersaglio, chiave nativa di richiesta, eventuale chiave di accettazione, ricevuta. | Un solo effetto per identità logica. Una proposta pendente non possiede una ricevuta di modifica finale. |
| Uscita e tentativo | Effetto, canale, destinatario vincolato, esecutore, stato. Singoli tentativi numerati con prova e tempi. | Unicità della consegna logica. Unicità di ordinale per uscita. Le prove tardive non cambiano l’identità. |
| Memoria ed evidenze | Famiglia tipizzata, soggetto, dimensione, intervallo di validità, fonte, revisione, base di indipendenza, disponibilità e politica. | Una correzione ricollega le prove pertinenti. La preferenza adottata ha propria decisione di adozione. Non significa che tutto il testo di origine sia conservabile. |
| Collegamento e ciclo di importazione | Connessione, generazione, raccolta, finestra, filtri, versione del traduttore e posizione opaca. | Nuovo ambito invalida il cursore. Un solo ciclo pubblicato per ambito, con checkpoint consistente e stato di completezza. |
| Riserva e movimento risorse | Famiglia di limite, finestra, ammissione, unità, tentativo, importo e fonte della misura. | Un movimento logico contribuisce una volta a ciascuna dimensione pertinente. Prove contraddittorie restano distinguibili. Vedi C22. |

Decisione e ricevuta devono rimanere interpretabili senza conservare il prompt. Il riferimento facoltativo a una chat cancellata può essere reciso o reso non navigabile secondo la regola di ritiro, senza cancellazione a cascata di effetti indipendenti. Nessuna tabella universale che definisca ogni oggetto tramite JSON.

<a id="c19-03"></a>

## C19-03 · Unità di lavoro e ripetizione

Per effetti capaci di generare altro lavoro estendere i vincoli di ricevuta e conseguenza con le [chiavi causali](cicli-automazioni.md#dati). Acquisire radice e padre nella fase di protezione dei lavori, prima di limiti e guardie temporali. [Ordine e recupero](cicli-automazioni.md#transazioni).

Il responsabile applicativo apre la transazione. Lo stesso `AsyncSession` viene passato agli adattatori compatibili, usati in sequenza. Non condividere la sessione ORM fra attività concorrenti. Adattatori e repository possono eseguire flush. Commit e rollback spettano all’operazione applicativa. Non tenere la transazione durante inferenza, attesa dell'utente o comunicazione remota.

| Operazione | Cosa deve essere indivisibile | Cosa può seguire |
|---|---|---|
| Accettare una promessa | Prenotazione della chiave, identità dell’incarico, mandato, budget dovuto, passo risvegliabile e prova per il chiamante | Risveglio dello scheduler. Una scansione deve ritrovare il lavoro se il segnale si perde. |
| Cambiare la lezione | Verifica protetta di C19-04, decisione, consumo dell’autorità, nuovo stato del proprietario, ricevuta e seguito obbligatorio | Solo per profilo differibile, pubblicazione tramite voce durevole univoca. |
| Accettare una proposta pendente | Decisione attuale, verifica di base e guardie, effetto e seguito come sopra | Consultazione della ricevuta. La vecchia attesa non autorizza il commit. |
| Preparare un invio | Mandato e revisione correnti, prenotazione, tentativo esclusivo e destinazione | Rete fuori transazione. Rientro con prova correlata anche se il client è scomparso. |
| Ritirare una fonte | Limite di riuso immediatamente efficace, nuova generazione, dipendenze identificabili e obbligo di propagazione | Pulizia di copie e indici, ciascuna con prova. Se non è possibile isolare i derivati bloccare la famiglia più ampia. |

Chiave di idempotenza univoca su ambito operativo e chiave del chiamante. Il confronto normalizzato e versionato comprende conseguenze e vincoli materiali. Evitare di conservare dati sensibili per la sola comparazione. Una collisione concorrente attende in modo limitato la decisione vincente o ritorna stato irrisolto. Dopo il commit leggere la ricevuta con permesso attuale. Se la versione del confronto non è più interpretabile sospendere il replay.

**Innesto.** [ScheduleMove](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/schedule_move.py#L225-L341) offre operazioni nella sessione. I [metodi esterni](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/schedule_move.py#L352-L391) e [PlanAdmission](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/plan_admission.py#L145-L178) mostrano invece per quali percorsi verificare chi apre la transazione. Una seconda transazione nel chiamante non avvolge un commit già eseguito. Per il piano revisionato conservare le verifiche di [B12-C](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/migrations/versions/20260929_93_b12_c_reviewed_single_move.py#L35-L143). Prima di aggiungere il seguito indivisibile occorre un ingresso componibile che le preservi oppure un’uscita durevole prodotta dallo stesso proprietario. Vietato passare a una funzione meno vincolata per comodità.

**Gruppi Home.** Collegare i produttori nativi alla connessione della sessione che possiede il punto di ripristino attivo. Verificare sia la costruzione del gruppo sia il primo accesso fisico di ogni sessione figlia. Il rilascio del punto di ripristino del produttore non conclude la transazione di Home. Vietare la sostituzione della connessione e il riuso della fabbrica in un altro perimetro. La creazione della sorgente, le finestre richieste e il turno che ne attesta l’esito diventano visibili insieme. Un errore prima del commit non lascia una serie da ricostruire per titolo. [Prove con Evento ricorrente e Routine](../../../workstreams/44-implementation-plan/registro.md#confine-transazione).

Per la [preferenza dichiarata insieme alla serie](../../../workstreams/44-implementation-plan/registro.md#ambiti-personali), il turno applicato è ancora provvisorio nella transazione di Home. Isolare la scrittura personale in un punto di ripristino successivo alla creazione. Un conflitto di significato o un diniego locale non dà luogo a ripetizione. Un `55P03` locale, dopo rollback riuscito del solo punto di ripristino e verifica dell’autorità, ammette un solo nuovo tentativo personale con la medesima chiave. Non assorbire aborti della transazione principale o perdita di connessione. Dopo il commit la richiesta identica consulta la ricevuta.

<a id="c19-04"></a>

## C19-04 · Protezione della disponibilità e della necessità

[Consolidamento · Censimento, ordine dei lock e transazioni separate](protezione-temporale.md)

**Scelta iniziale proposta.** Una riga durevole di controllo per insieme interno stabile di occupazione, con chiave del proprietario di quell’insieme e revisione monotona. L’insieme identifica le risorse che condividono la decisione di disponibilità. Un filtro di visualizzazione, il dispositivo o l’account che osserva non lo definiscono. Se due viste leggono lo stesso calendario devono incontrare la medesima riga. Proteggere anche appartenenza e versione della regola che definisce gli insiemi. Un'agenda appena creata riceve il controllo prima di ammettere scritture. Per agende esistenti, inizializzare e verificare la copertura prima di abilitare l’azione.

| Scrittore da censire | Cambiamenti da includere |
|---|---|
| Creazione, spostamento, drag, modifica, replica, eliminazione o ripristino di attività ed eventi | Vecchio e nuovo insieme, intervalli e margini. Uno spostamento fra risorse blocca entrambe in ordine stabile. |
| Serie, eccezioni, prolungamento, cambio zona o regola giornaliera | Modello e finestre interessate, comprese occorrenze ancora da espandere. Distinguere materializzazione puramente tecnica da cambiamento di disponibilità. |
| Sessione iniziata, registrata, corretta o classificata non svolta | Stato materiale richiesto dalla guardia di movimento. Aggiornare la revisione di occupazione quando muta anche la copertura. |
| Vincoli, politica, preparazione e disponibilità del metodo | Riferimenti materiali e revisione della regola applicabile. Una modifica può invalidare la fattibilità senza cambiare la fascia nominale. |
| Importazioni e integrazioni, processi pianificati, manutenzione, vecchi client | Stesso protocollo a livello del servizio o dell’operazione DB, indipendente dal chiamante. Una sorgente esterna può garantire solo la condizione attestata da H17. |

**Compatibilità con il percorso che esiste già.** [Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py#L63-L86) imposta `SERIALIZABLE` quando identifica una possibile applicazione. [actions.apply](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/actions.py#L201-L226) ricalcola l’opzione e [personal_plan.move](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/personal_plan.py#L127-L145) usa la sessione per il comando e la verifica. [check_free](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/calendar_changes.py#L25-L33) legge le fasce. Le [varianti 2.4](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L343-L362) allargano il censimento a sessioni, ricorrenze e operazioni multiple. Non abbassare l’isolamento di queste operazioni. Verificare prima se tutte le famiglie concorrenti stanno già sostenendo il predicato con protocollo sufficiente. Se sì, riusarlo. La proposta di una riga di controllo risponde ai percorsi misti per i quali tale copertura non sia provabile. Nessuna dichiarazione di difetto riprodotto.

Per uno scrittore serializzabile che interagisce con la nuova guardia usare scrittura o aggiornamento comparato sulla stessa riga e rilevazione di conflitto rispetto allo snapshot. In caso di stato superato o aborto ripartire dall’intera decisione quando consentito. Una nuova SELECT dentro quella stessa transazione non rinnova lo snapshot come in READ COMMITTED. Evitare scrittori che prendono solo il lock senza aggiornare la revisione all’effettivo mutamento del predicato.

**Protocollo per i percorsi a READ COMMITTED.** La prima lettura calcola un insieme candidato di chiavi. Accedere solo dopo autorizzazione. L’ordine intermodulo sotto è una proposta, da riconciliare con i lock interni esistenti prima dell'attivazione.

1. Prenotare la chiave di comando, bloccare in ordine deterministico i riferimenti di autorità, lavoro e limiti coinvolti. Stabilizzare la regola di appartenenza, poi acquisire in ordine di chiave le righe dell’insieme prima delle mutazioni proprietarie. Se una riga obbligatoria manca, sospendere. Evitare la lettura di un insieme vuoto come meccanismo di lock.
2. **Dopo** avere ottenuto i lock, in un nuovo comando SQL sulla stessa transazione, rileggere insieme, configurazioni, stato e occupazioni correnti comprese le espansioni necessarie. Uno snapshot preso prima di un’attesa potrebbe non riflettere il concorrente appena concluso. Se cambia l’insieme da proteggere, annullare e ricominciare con tutte le chiavi. Nessuna acquisizione tardiva in ordine inverso.
3. Per la sola disponibilità controllare tutte le sovrapposizioni significative di `[11.30,12.40)` escludendo soltanto il bersaglio che si sta sostituendo. Per la necessità confrontare la base completa di H13, comprese opportunità liberate fuori fascia. Se serve un solver costoso interrompere, ricalcolare fuori transazione, quindi rivalidare la base completa. Non mantenere i lock durante il solver.
4. Rivalidare sotto protezione stato materiale, politica, decisione e scadenza. Eseguire il comando nativo conservando i suoi controlli. Se muta l'occupazione, incrementare le revisioni pertinenti nella stessa transazione. Registrare ricevuta e seguito secondo C19-03. Solo al commit diventano visibili insieme.
5. Tutti gli scrittori che possono invalidare un predicato devono competere sulle stesse protezioni, inclusi quelli che cancellano o liberano. Uno scrittore già avviato prima della migrazione deve essersi esaurito. Una singola via non coperta rende indisponibile la garanzia su quell’insieme.

**Argomento di correttezza e limite.** Se l’altro inserimento prende la guardia prima, il nuovo comando vede la sua occupazione dopo il commit. Se la prende dopo, e1 era legittimo al proprio punto di decisione. La protezione non vieta cambiamenti futuri. Se entrambi modificano risorse sovrapposte, l’ordine totale riduce i cicli. La revisione serve anche per scartare proposte obsolete ma il solo confronto prima di acquisire la protezione è insufficiente. I [lock nativi](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/database/locking.py#L16-L76) e i [controlli di accettazione](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/migrations/versions/20260919_39_b04_schedule_move_accept_replay_fix.py#L92-L169) non certificano, da soli, la copertura di questa nuova guardia.

**Candidato personale.** La [verifica del censimento](protezione-temporale.md#protocollo) copre i 111 collegamenti attesi, gli argomenti, gli eventi e l’assenza di filtri di riga o colonna. Controllare anche linguaggio, modalità di esecuzione, percorso di ricerca e corpo della funzione di invalidazione alla revisione 210, normalizzando i terminatori di riga. In caso di difformità non attestare disponibilità o necessità e non riusare una prova precedente. La manutenzione richiede comunque la sospensione preventiva delle decisioni forti e, se necessario, la riconciliazione delle revisioni. [Riscontri](../../../workstreams/44-implementation-plan/registro.md#integrita-disponibilita).

<a id="c19-05"></a>

## C19-05 · Fallimenti di transazione e concorrenza

| Evento | Comportamento |
|---|---|
| Revisione materiale o approvazione superata | Conflitto semantico. Ripresentare le differenze se lecito. Nessuna ripetizione automatica dell’intento corretto dal sistema. |
| `40001` o `40P01` con aborto attestato | Ripartire dall’operazione completa con stessa identità, nuova lettura, attesa limitata e budget residuo. Se una parte era già uscita, riconciliare quella prima. |
| `23505` | Distinguere il vincolo violato. Solo una collisione comprovata sulla chiave di idempotenza apre la lettura della ricevuta pertinente dopo la chiusura della transazione fallita. |
| Lock scaduto, annullamento di query o tempo insufficiente | Determinare se la transazione si è chiusa senza commit. Con aborto certo indicare indisponibilità temporanea, con incertezza passare alla ricerca di esito. |
| Connessione persa mentre il commit poteva riuscire | Cercare sul proprietario autorevole. Un’assenza su replica o durante un failover non prova mancata applicazione. Niente nuova identità di effetto. |

Nel profilo Home di [C16-01](16-ripresa.md#c16-01), dopo un aborto certo per `40001` o `40P01` è ammessa una sola ricerca della ricevuta sul primario, in una transazione nuova. Verificare di nuovo sessione, titolare, conversazione accessibile e identità completa della richiesta, inclusi ramo, lingua, citazione, fuso e vista presentata. Il recupero non ammette comandi. Se la ricevuta manca, la richiesta diverge o la seconda transazione incontra ancora contesa, conservare il conflitto. Un diniego di accesso impedisce la restituzione. Un eventuale seguito già autorizzato mantiene la propria identità.

**Commit senza riscontro.** [Prove con disconnessione](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi). In Home e nell’ammissione del passo di piano, una connessione invalidata o `08007` o `40003` all’uscita della transazione dopo il lavoro applicativo apre una sola verifica in una nuova transazione. Prima della lettura accertare nella medesima transazione che PostgreSQL sia fuori ripristino e ammetta scritture. La configurazione dell’ambiente deve comunque indicare il proprietario autorevole. Il controllo locale non certifica l’elezione di un primario durante una partizione.

Con prova mancante o connessione in sola lettura mantenere l’incertezza. Evitare sia una nuova mutazione sia una segnalazione di proposta scaduta. Su Plan interrogare soltanto la fase interessata con `replay_only`. Su Home ripetere i controlli di accesso e di identità. Il lavoro originale ancora da avviare può partire soltanto per il proprio turno confermato in esecuzione. La ricevuta opzionale usa l’obbligo già registrato. Una ripetizione esplicita conserva la chiave originaria.

Il limite operativo iniziale più prudente, finché manca una classe qualificata, è zero ripetizioni automatiche. Il profilo può abilitare un numero finito di ripetizioni entro il termine originario. Le attese di pool, lock, query e transazione consumano lo stesso tempo utile.

**Profili Temporal.** [Verifiche di ripresa](../../../workstreams/44-implementation-plan/registro.md#confine-transazione). Per la lettura autonoma di disponibilità mantenere domanda, identità e termine. Ripetere l’intera lettura in una nuova transazione, compreso il controllo di accesso, al massimo tre tentativi in totale. Per la modifica locale di un Evento ricorrente mantenere comando, chiave e revisione attesa. Una revisione concorrente impedisce di applicare il comando originario anche dopo un aborto certo. Il limite di tre tentativi del produttore non abilita la ripetizione del comando Home.

<a id="c19-06"></a>

## C19-06 · Letture, indici e cache

Per paginare una chat, risalire dalla testa del ramo fino a provare l’appartenenza del cursore. Fermarsi a quel punto per i turni successivi, oppure dopo i soli antenati richiesti per la pagina precedente. Risolvere prima le identità e leggere i contenuti soltanto della pagina autorizzata. [Verifica PostgreSQL](../../../workstreams/44-implementation-plan/registro.md#audit-ingressi).

| Bisogno | Accesso candidato | Verifica necessaria |
|---|---|---|
| Dettaglio o esito | Prima chiave di proprietario e ID, poi versione. Unicità per comando e per effetto. | Lettura dopo scrittura sull’autorità corrente. Su replica eventuale attendere almeno il punto richiesto o tornare al primario entro budget. |
| Lavori pronti | Indice parziale per stato statico pronto, classe, istante utile e chiave stabile. Indice separato per prese scadute. | Confrontare con l’ora nella query. Non incorporare il passare del tempo nel predicato dell’indice. |
| Dipendenze della memoria | Accessi separati fonte → derivati e derivato → prove, con versione e stato. | Una ricerca per somiglianza non sostituisce la chiusura transitiva di un ritiro. |
| Intervalli | Valutare GiST per sovrapposizione di intervalli reali e B-tree per proprietario e ordinamento. | Misurare sulle letture native, inclusa espansione delle ricorrenze. Escludere duplicazioni di indici già presenti. |
| Controllo spesa | Riga della finestra di limite e movimenti numerati, con chiave di deduplica della sorgente. | Il saldo veloce deve essere riconciliabile con i singoli movimenti. |

Chiave minima di una cache privata composta da ambito autorizzativo, soggetto, computazione, scopo, destinatario, parametri normalizzati, revisioni delle fonti e degli accessi, formato, modello e trasformazioni quando pertinenti. Non includere contenuti identificativi nelle chiavi osservabili. Mancanza di una generazione necessaria → cache non utilizzabile. Una voce negativa come «nessun conflitto» deve cadere anche su inserimento. Una durata breve limita il tempo di utilizzo di una copia, senza sostituire una revoca o la guardia al commit.

**Agenda personale.** Conservare anche per un intervallo vuoto la revisione della radice dell’agenda. Verificare di nuovo l’intera base prima del riuso, anche se il primo orario libero è invariato. Il monitoraggio ricalcola l’esito sotto protezione prima della pubblicazione. Una risposta storica conserva la propria data di osservazione. Ogni nuova lettura privata ha bisogno di autorità propria per il soggetto, lo scopo e il destinatario. [Casi di riuso](../../../workstreams/44-implementation-plan/registro.md#confine-transazione).

**Disponibilità su più calendari.** Il [controllo delle fonti](../../../../apps/backend/src/dante/modules/integrations/journal.py) raggruppa le chiavi per titolare e persona e legge le barriere di tutte le connessioni in una sola interrogazione. Dalla copia estrae solo ambito e stato di ritiro. Dallo stato di accesso verifica la presa tecnica. Le due verifiche comuni affiancano quelle individuali prima e dopo ciascun contatto. Usare la chiave primaria già presente. [Misura e limiti](../../../workstreams/44-implementation-plan/registro.md#ciclo-letture).

**Serie personali.** Per le collocazioni dirette partire dalle [occorrenze della persona](../../../database/dictionary/routines/list_self_scheduled_occurrences.json). Una selezione sul solo intervallo di generazione perderebbe le eccezioni spostate. Conservare tutte le collocazioni correnti e trattare il superamento del limite come inventario incompleto. Per verificare l’espansione, [leggere le storie](../../../../apps/backend/src/dante/modules/temporal/availability_sources.py) di Event e Routine a gruppi di 64 fonti, mantenendo distinti i due lettori e l’ordinamento interno a ogni storia. Non scartare una fonte priva di righe. [Misura e perimetro](../../../workstreams/44-implementation-plan/registro.md#fonti-personali-calendario).

<a id="c19-07"></a>

## C19-07 · Proiezioni e ricostruzione verificabile

Creare una generazione isolata con fotografia coerente o meccanismo equivalente del proprietario e posizione di ripresa che non perda modifiche concorrenti. Copiare per lotti ripetibili. Propagare correzioni, cancellazioni e revoche sopraggiunte. Non usare il massimo UUID o un timestamp assegnato prima del commit come prova di aver osservato tutti i commit precedenti. In assenza di cursore affidabile prevedere una breve esclusione dei cambiamenti per la riconciliazione finale o mantenere la proiezione indisponibile.

Prima di scambiare il riferimento alla generazione attiva confrontare appartenenza, versioni, quantità per ambito, esclusioni, campioni semantici, stato delle dipendenze e punto di avanzamento. Ripetere i controlli di accesso anche sui risultati. La ricerca approssimata con filtro può restituire meno candidati del necessario. Usare scansione esatta entro il perimetro ammesso se sostenibile oppure dichiarare copertura parziale. Nessuna inferenza di assenza. Il ritorno alla generazione precedente è lecito solo se riceve ancora aggiornamenti e ritiri ed è compatibile con le regole attuali.

**Ricerca attiva.** Il GIN lessicale di `chat_turn` usa il protocollo di sostituzione concorrente di PostgreSQL. La [prova di ricostruzione](../../../../apps/backend/tests/integration/database/test_chat_retrieval.py) mantiene una fotografia precedente alla validazione. Una transazione con ID già assegnato modifica il testo soltanto quando il costruttore attende le vecchie fotografie. Controllare il risultato prima e dopo lo scambio, il cambio di OID, le tre condizioni di validità e il piano di lettura. La visibilità degli elementi candidati richiede comunque la [rilettura del ramo autorizzato](10-prove.md#c10-05).

**Solo laboratorio.** Nel [controllo vettoriale esatto](../../../../apps/backend/tooling/ai_lab/retrieval.py) ogni cambio della revisione del titolare sospende la lettura. Identità e versione dei passaggi, perimetro della domanda, permesso, modello, dimensione e normalizzazione vincolano i lotti. Un ritiro durante la scansione richiede una nuova costruzione. Confrontare l’insieme completo prima della pubblicazione locale e l’identità della generazione dopo il calcolo. Restituire gruppi di elementi a pari merito senza distanze. Nessun indice vettoriale persistente è attivo in Home.

<a id="c19-08"></a>

## C19-08 · Durata e ritiro per famiglia

| Dato | Quando inizia o finisce la validità d’uso | Azione alla fine |
|---|---|---|
| Input effimero, buffer e contesto composto | Vita del passo autorizzato | Scartare al termine o ritiro. Per riprendere rigenerare da fonti valide. Evitare copia in log, coda o eccezione. |
| Conversazione e sintesi | Regola della chat e dipendenze | Bloccare subito il riuso e propagare la rimozione. Distinguere archivio, pausa, cancellazione e oblio esteso di [C09-14](09-controllo.md#c09-14). |
| Ipotesi o preferenza appresa | Scopo, evidenze ancora valide e limite di obsolescenza della famiglia | Sospendere, ricalcolare su basi indipendenti o ritirare. Una regola adottata separatamente segue il proprio comando. |
| Mandato, scelta e incarico | Termine, revoca, esaurimento o nuova versione | Fermare i passi dipendenti. Conservare l’esito minimo e la facoltà di chiarire un’uscita incerta nei limiti ammessi. |
| Ricevuta e deduplica | Orizzonte effettivo di nuove consegne, riconciliazione e recupero | Prima di eliminare assicurare che un vecchio comando non possa sembrare nuovo. Se indispensabile trattenere una barriera minima autorizzata o disabilitare il vecchio ingresso. |
| Costo e prove tecniche | Periodo di riconciliazione autorizzato per quella finalità | Disaccoppiare dal contenuto. Scartare i collegamenti personali non più necessari. Una richiesta di cancellazione non genera un rimborso implicito. |
| Indice, replica e copie di recupero | Vincoli delle fonti, finestra di recupero e procedura di ritiro | Interdire l’uso prima della pulizia. Dopo ripristino applicare le disposizioni più recenti prima di riaprire accesso e code. |

La politica di ogni famiglia dichiara responsabile, inizio, durata massima, cause di riduzione, criterio di rinnovo, prova di eliminazione, eventuale base autonoma e comportamento sulle copie. Vietato il rinnovo automatico per sola lettura tecnica. In assenza di politica approvata niente nuova conservazione facoltativa durevole. Per obblighi essenziali la capacità rimane chiusa se durata e ritiro non sono compatibili. Nessun numero di giorni inventato per risolvere una scelta di prodotto o giuridica.

<a id="ricevute-home"></a>

**Riscontro della vista Home.** Per [C08-09](08-continuita.md#c08-09) il proprietario è la chat. La presentazione inizia con il riscontro accettato sul turno corrente. A parità di evento il nuovo invio non estende la sessione e non riscrive il turno. Sono ammessi al massimo 64 eventi distinti per proposta, con verifica sotto blocco anche per l’ultimo posto. Al limite conservare i precedenti, riconoscere una ripetizione valida e respingere un evento ulteriore. Un riscontro storico non autorizza una nuova conferma su un’altra revisione o dopo la perdita dell’accesso. L’archiviazione inibisce l’uso della vista. La cancellazione della chat elimina la rappresentazione dal turno e lascia intatte le informazioni adottate separatamente secondo D1. La prova di scelta resta soggetta alla finestra più stretta di [T2](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#lavoro-fasce). Il limite numerico non stabilisce un termine di conservazione fisica delle copie. [Verifica e residui](../../../workstreams/44-implementation-plan/registro.md#durata-viste).

Eliminare gli eventi della proposta superata insieme al cambio di revisione. Per le liste citabili verificare la sessione originale per ogni superficie. L’archiviazione ritira anche gli eventi delle liste. Per revoca, inattività o scadenza assoluta, il controllo dell’accesso è immediato. In LOCAL, DEV e UAT il processo Home esamina per chiave al massimo 512 turni per transazione, ripassa sulle conversazioni occupate al giro successivo e riparte dall’inizio dopo 30 secondi a fine scansione. Questo intervallo non è un limite massimo per completare il ritiro. Preservare messaggi, ricevute dei comandi, dati personali autonomi e calendario.

Per una scelta equivalente già ammessa in T2 la prova separata sul turno della proposta esclude la superficie. Può comprovare la decisione precedente, senza consentire la risoluzione di una posizione. Prima del rilascio arrestare i lettori precedenti che rifiutano campi sconosciuti. Il nuovo lettore accetta anche le righe precedenti. Il recupero richiede un solo collegamento autorizzato alla decisione e un solo evento corrispondente. Non unire mai due rappresentazioni. [Prove e limiti per copie e ripristino](../../../workstreams/44-implementation-plan/registro.md#ritiro-viste).

**Copia isolata Home.** Una sessione letta dalla copia non attesta il diritto attuale. Prima di recuperare il ramo privato ritirare le presentazioni interattive della persona nella copia in quarantena. Preservare gli altri campi, incluso il riscontro T2 autonomo. Una rappresentazione mista o ignota, una divergenza dall’impronta indipendente dopo il ritiro o una citazione conversazionale senza originale esatto impediscono il recupero. Annullare la trasformazione locale se la verifica fallisce. Solo dopo il commit chiedere all’autorità indipendente la decisione serializzata per epoca, ramo e stato verificato. Il diniego lascia la copia ripulita in quarantena. Il controllo interno non apre servizi. [Prove e limiti](../../../workstreams/44-implementation-plan/registro.md#viste-ripristino).

Dopo il riscontro esterno controllare che il ramo locale sia ancora quello verificato e che il manifesto dell’intero proprietario sia invariato, inclusi i controlli sulle altre chat. Un cambiamento locale durante l’attesa lascia la copia in quarantena. Questo controllo non sostituisce la serializzazione delle revoche presso l’autorità indipendente.

Per il controllo comune con il Profilo applicare [C09-17](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-17) prima di percorrere gli antenati. Al rientro dalla verifica esterna controllare prima il manifesto e lo stato locale escluso dal manifesto, poi la versione del ramo. Il riscontro su una copia che ha ripreso lavori o preparazioni non è utilizzabile.

La stabilità della copia durante il riscontro esterno non garantisce la disponibilità delle chiavi del lettore. Alla ripresa, sotto il blocco del titolare, ricontrollare anche la leggibilità delle ricevute storiche. Mantenerne le chiavi fuori dal manifesto. [Prova di rotazione](../../../workstreams/44-implementation-plan/registro.md#viste-ripristino).

**Confronto delle quantità.** Nello stato di presentazione del turno, quantity_basis identifica la base di un chiarimento e quantity_reply il confronto da ripetere sull’ultima risposta. Sono UUID facoltativi omessi se assenti. La base vincola identità, generazione, sessione, turno, testo e istante d’origine, fuso, soggetto, obiettivo, osservazione, revisione, valore e unità. Per la risposta breve verificare anche la coppia di turni e il testo della scelta. Sono controlli di corrispondenza privati, privi di autorità. Rileggere sempre i dati alla fonte dopo aver verificato gli accessi. Conservare come risposta di cronologia solo la richiesta di ricontrollo. Il messaggio originale mantiene la quantità detta dall’utente. Il rilascio coordinato richiede il ritiro dei lettori incompatibili come per gli altri campi facoltativi.

**Applicazione al monitoraggio privato.** Alla prima adozione bloccare in lettura la conversazione e il turno originali dell’account e verificare la richiesta. Ricontrollare anche se l’involucro era stato emesso prima del ritiro. La sola esistenza della chiave non autorizza il primo avvio. Per un comando già adottato la revisione prova l’esito precedente. Il titolare può ancora controllare l’incarico con la propria autorità corrente, senza recuperare il testo. [Prova di ritiro](../../../workstreams/44-implementation-plan/registro.md#ripresa-quote).

<a id="c19-09"></a>

## C19-09 · Migrazione ed evoluzione

1. **Riconciliare.** Identificare ramo destinatario, revisione Alembic e Dictionary effettivi. Separare oggetti già integrati, candidato Home e nomi proposti. Un solo grafo e una sola testa prevista. Nessuna modifica di una migrazione applicata.
2. **Espandere.** Aggiungere strutture compatibili e lettori in grado di distinguere l’assenza di dati storici. Isolare DDL non transazionale, trattare esplicitamente indici non validi e lock di validazione. Non assegnare consensi o mandati di default agli storici.
3. **Popolare.** Lotti ordinati e riavviabili, protezione dalle correzioni concorrenti, punto di ripresa, controllo del carico e proprietario unico delle scritture. Tenere l’emissione reale disabilitata sul percorso in affiancamento.
4. **Verificare.** Confrontare relazioni e invarianti, chiavi orfane, saldi per tentativo, casi di cancellazione, permessi effettivi e compatibilità di produttori e lettori N e N−1. La parità del conteggio totale è insufficiente.
5. **Commutare.** Registrare versione attiva per famiglia. Drenare vecchi scrittori prima di affidarsi alla nuova guardia. Trasferire il possesso dei tentativi pendenti con chiavi immutate. Una sola autorità può inviare.
6. **Contrarre.** Rimuovere la vecchia rappresentazione solo esauriti lettori, recuperi e necessità di riconciliazione. Se il formato precedente non può rappresentare nuove decisioni, correggere in avanti o sospendere la funzione. Nessun downgrade che riattivi uscite, permessi o testi cancellati.

**Passaggio locale coordinato.** Nel [lanciatore](../../../../infra/uat/databases.sh), sotto il blocco dell'ambiente, verificare prima e dopo la migrazione che non restino connessioni o transazioni preparate del ruolo applicativo, turni in esecuzione o occupazioni fisiche. Una presa scaduta non autorizza il subentro. Richiedere la conferma della cessazione al titolare del permesso esatto. Su entrambe le basi controllare il [catalogo](../../../../infra/uat/check_release_indexes.sql) anche a revisioni e schemi uguali. Finché manca una delle prove non selezionare la nuova versione. Dopo un'interruzione ripetere i controlli, senza rimuovere il marcatore a mano. [Prova di passaggio](../../../workstreams/44-implementation-plan/registro.md#passaggio-indici). La commutazione fra macchine e l'isolamento delle code esterne richiedono prove separate.
