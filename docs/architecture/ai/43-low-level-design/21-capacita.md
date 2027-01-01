# C21 · Server, concorrenza e capacità · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-locale) · [Disegno](../42-high-level-design/21-server.md) · [Fonti](../42-high-level-design/19-22-evidenze.md#h21) · [Scenari](19-22-accettazione.md#ac21) · [Revisione](19-22-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Nessuna capacità numerica del server è stata qualificata. Tutti i conti illustrativi usano ipotesi dichiarate. I dati del PC sono separati dai calcoli.

<a id="c21-01"></a>

## C21-01 · Inventario e limiti per processo

Definire per ogni ruolo un manifesto di processo versionato. Identità e ambiente, configurazioni compatibili, repliche ordinarie e durante aggiornamento, CPU, memoria, thread interni, spazio temporaneo, pool DB, pool HTTP, massimi in volo, code, timeout, capacità degradabili, telemetria, segnali di avvio e arresto. Per inferenza aggiungere dispositivo, formato, revisione del modello, runtime, precisione, template, tokenizer, dimensioni di contesto e modalità di cache. Un processo riceve solo le credenziali necessarie alla propria famiglia.

**Perimetro iniziale.** API autenticata e servizi applicativi con accesso ai soli endpoint interni autorizzati. Worker avviato esplicitamente con famiglie ammesse e propria vita operativa. Scheduler senza segreti dei provider se svolge solo selezione. Calcolo isolato riceve input ridotto e restituisce un candidato. Gateway unico responsabile delle uscite verso modelli. Connettori mantengono credenziali distinte per servizio. Il server di inferenza riceve le sole richieste ammesse, senza accesso diretto a Internet, segreti del backend o volumi delle fonti. Installazione e aggiornamento di modelli sono operazioni separate dal trattamento di una richiesta.

Non eseguire un ciclo di lavoro globale privo di coordinamento all’avvio di ciascuna replica HTTP. Per il [recupero Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L239-L287) verificare numero di processi, partecipazione alle prese e costi di scansione prima di estenderlo. Un evento può ridurre la latenza del risveglio ma il lavoro persistito deve essere ritrovabile anche dopo perdita dell’evento.

**Scansione globale Home.** Una replica tenta il lock transazionale PostgreSQL `(126581, 204)` senza attendere. Le repliche concorrenti cedono il ciclo. Commit o rollback liberano la presa. Il recupero dedicato a un account conserva il proprio percorso. Contare per processo tentativi, contese, scansioni, righe, errori e durata senza identificativi personali. I cicli successivi possono ancora trovare zero righe. [Prova su tre connessioni](../../../workstreams/44-implementation-plan/registro.md#presa-capacita).

**Inventario di avvio del candidato.** L'[inventario](../../../../apps/backend/src/dante/modules/intelligence/application/process_inventory.py) copre un'allocazione di host e un gruppo PostgreSQL. Riferire ogni processo a un nome univoco nella revisione, al ruolo, alla versione del software e alla build. Dichiarare risorse per replica in millesimi di CPU, byte di memoria e spazio temporaneo, numero di thread, dimensioni di ciascun pool, massimi HTTP, attività simultanee, attese e termini, telemetria, classi facoltative e famiglie di credenziali ammesse. Per l'inferenza servono anche dispositivo e identità del profilo. Il manifesto non contiene i segreti.

Il gestore passa `Deployment` a [create_app](../../../../apps/backend/src/dante/bootstrap/app.py) prima di inizializzare il servizio. Usare voci distinte per versioni che richiedono risorse diverse. Le repliche transitorie contano nel picco di aggiornamento. Verificare anche la configurazione che rimarrà dopo il loro ritiro. Per ogni famiglia pendente richiedere su almeno un lettore attivo la stessa coppia di versioni di lavoro e risultato. Per il lettore privato attuale la coppia è `private-watch` 1/1. Una dichiarazione senza lettore installato o con formato diverso blocca l'avvio qualificato. Il controllo di epoca, generazione, autorità e formato resta obbligatorio per ciascuna presa.

L'inventario descrive il perimetro affidato dal gestore. La scoperta di processi estranei, l'isolamento delle credenziali e l'imposizione fisica delle quote di host e rete rimangono responsabilità di esercizio. Senza inventario conservare il percorso esistente e non dichiarare verificato il dimensionamento dell'ambiente.

<a id="c21-02"></a>

## C21-02 · Budget delle connessioni e delle attese

Il [runtime SQLAlchemy](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/database/runtime.py#L75-L110) possiede un engine per processo nella composizione descritta. [DatabaseSettings](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/config/database.py#L21-L33) ha valori predefiniti 5 connessioni di pool e 10 aggiuntive, attesa 30 s. Verificare sempre override, numero di engine reali e processi. Non scambiare la capacità potenziale con le connessioni effettivamente aperte.

```text
peak_app_connections = sum(max_live_processes_per_role × sum(pool_size + max_overflow per engine))
available_for_app = max_connections
                  - reserved_for_privileged_access
                  - maintenance_and_non_app_clients
                  - emergency_margin
peak_app_connections <= available_for_app
```

Le voci sottratte devono essere disgiunte. Contare esplicitamente servizi email, scheduler, task di migrazione, diagnostica e job una tantum. Riservare anche capacità effettiva di CPU e I/O PostgreSQL. Un numero di socket sotto il massimo non garantisce latenza accettabile.

**Esempio puramente aritmetico.** 3 processi web, 2 esecutori e 1 scheduler con un engine identico ciascuno possono chiedere 90 connessioni. Due processi temporanei aggiuntivi portano il massimo a 120. Con un budget disponibile ipotetico di 80, entrambe le configurazioni falliscono. Un esempio alternativo con massimi 8 per web, 4 per esecutore e 2 per scheduler richiede 34 a regime e 50 con due web aggiuntivi. Verificare le attese prima di considerarlo sostenibile. Nessuno di questi numeri costituisce la configurazione di produzione.

Ogni acquisizione consuma il residuo della richiesta. Se il passo ammette 800 ms residui, non aspettare il timeout predefinito da 30 s. Separare tempo per ottenere la connessione, bloccare, interrogare e chiudere. Rilasciare prima dell’I/O remoto, del solver e della generazione. Se il pool è esaurito, limitare l’ingresso e preservare la corsia di controllo con risorse realmente partizionate. Non creare un engine estemporaneo. Per PgBouncer riesaminare stato di sessione, impostazioni di transazione, statement preparati, ascolto notifiche, lock, DDL, diagnostica e reset tra soggetti.

**Verifica sulla composizione attiva.** Il [controllo PostgreSQL](../../../../apps/backend/src/dante/bootstrap/capacity.py) confronta ogni pool con la dichiarazione di dimensione e overflow e scarta motori duplicati. In LOCAL, DEV e UAT con inventario esplicito il primo pool serve il percorso interattivo e il secondo le scansioni e i lettori in background. In PROD rimane solo il primo, senza avviare i lettori privati. Il secondo pool eredita destinazione, identità, chiavi di ricevuta e strumenti di misura dal primo. Esaurirlo lascia disponibile la capacità del primo. Le richieste interattive competono ancora tra loro.

Prima di ammettere il servizio, usare un unico termine monotono per verificare sui collegamenti effettivi identità, percorso di ricerca, database, scrivibilità, colonne richieste e privilegi di lettura senza acquisire righe personali. Confrontare il tetto configurato con quello osservato, proteggere il maggiore tra riserva dichiarata e posti privilegiati del server, rispettare anche i limiti di database e ruolo. Sottrarre una volta gli altri client e il margine di emergenza. La capienza residua prevista può essere zero. Un limite negativo o una verifica incompleta fermano l'avvio. I dati sono una fotografia di ammissione.

Il [lettore](../../../../apps/backend/src/dante/modules/watches/runtime.py) elimina le concessioni duplicate e verifica la somma di posti e attese prima di avviare i controlli. Con limiti espliciti, la verifica delle ricevute è concorrente entro il tetto locale e precede la prima presa. L'attesa locale consuma il termine utile senza trattenere una connessione o un posto condiviso. Il limite locale non prolunga la concessione e non sostituisce la decisione PostgreSQL.

<a id="c21-03"></a>

## C21-03 · Richiesta di capacità e ultima partenza utile

Un passo dichiara identità di lavoro, revisione, classe, scadenza con significato, tempo minimo residuo per le fasi successive, volume massimo, stima di servizio per profilo, intervallo di validità delle fonti, configurazioni ammesse e costo massimo autorizzabile. Le fasi parallele indipendenti consumano tempo lungo il percorso critico, ma sommano le risorse contemporanee. Non sommare i percentili dei singoli componenti presentandoli come percentile del percorso.

```text
latest_start = deadline_of_required_stage
             - bounded_work_after_start
             - safety_margin
slack = latest_start - authoritative_now - expected_wait_under_current_commitments
```

Per una promessa vincolante usare limiti e capacità riservati coerenti con il livello dichiarato. Una stima media o un percentile empirico da solo ammette solo un servizio con rischio esplicito, non una garanzia assoluta. Se lo slack è negativo escludere la via. Al bordo ammettere solo se la politica include l'istante finale e il margine è già interamente contabilizzato.

**Variante di H14.** Occasione alle 09.20, scadenza dell’azione 09.30, quattro minuti alla persona e uno per chiudere. La visibilità deve avvenire entro le 09.25. Supponendo 90 s di lavoro residuo, 20 s di margine e 15 s per rendere visibile la card, l’ultima partenza è 09.22.55. Alle 09.22.00 con 70 s di attesa prevista il passaggio è in ritardo di 15 s. Un percorso verificato di 35 s al posto di 90 rende lo slack positivo di 40 s a pari condizioni. Se il pannello attesta solo pubblicazione e manca una garanzia di visibilità, questi tempi non autorizzano la promessa di lettura.

Per il [profilo temporale di H14](14-contatto.md#c14-04) verificare lo scarto fra gli orologi anche dopo la ripresa della lettura. Il suo valore assoluto deve rientrare nel margine già riservato. Se la misura manca o cambia durante la prenotazione sospendere la decisione. La ripresa da un cursore non rinnova il termine. La [prova locale](../../../workstreams/44-implementation-plan/registro.md#tempo-attenzione) riguarda un nuovo lettore sullo stesso database. La riapertura di un’epoca ripristinata richiede le prove indipendenti di H24. Per il [monitoraggio privato](24-recupero.md#c24-04) confrontare anche il tempo della lettura della protezione con PostgreSQL prima e dopo il conteggio dell’arretrato. Una misura assente, il ritorno indietro dell’orologio o uno scarto assoluto oltre margine impediscono la ripresa.

Scadenze persistite come istanti autorevoli con semantica civile di origine. Tempo trascorso nel processo con orologio monotono. Dopo una ripresa ricalcolare il residuo da scadenza e fonte temporale affidabile. In caso di deriva incompatibile con il margine, sospendere le promesse temporali interessate.

**Applicazione al monitoraggio ripreso.** Il [controllo di autorità](../../../../apps/backend/src/dante/modules/watches/authority.py) fornisce al [lettore protetto](../../../../apps/backend/src/dante/modules/watches/resumption.py) il tempo PostgreSQL già acquisito. Il passaggio attraverso il servizio Home conserva lo stesso controllo. A ogni verifica nella transazione confrontare quel tempo con una lettura locale aggiornata della protezione, indipendentemente dallo scarto dichiarato. Misurare in UTC e accettare l’uguaglianza al margine. Un arretramento di uno dei due orologi, anche entro il margine, o una differenza oltre limite chiude il lettore fino a un nuovo esame. Verificare anche la scadenza della protezione rispetto al più avanzato dei due istanti. La [prova su copia fisica](../../../workstreams/44-implementation-plan/registro.md#tempo-ripristinato) riguarda il veto temporale sul termine originale. Nessuna autorizzazione di riapertura proviene da tale confronto.

**Monitoraggio privato con tempi dichiarati.** La [configurazione di capacità](../../../../apps/backend/src/dante/modules/watches/capacity.py) lega alla stessa revisione i limiti di lavoro, chiusura e margine. Usare limiti coerenti su tutti i lettori. I valori nulli conservano il profilo locale privo di stime qualificate. Il termine è escluso. Calcolare in UTC l'ultimo controllo della griglia prima della scadenza, senza enumerare i controlli. Dalla data più avanzata fra quel controllo e l'istante corrente deve restare più della somma dei tre limiti sia entro la scadenza sia entro la validità dell'autorità. Ripetere alla conferma e alla revisione. Non accorciare la griglia per ottenere l'ammissione. Ripetizione di un comando già acquisito e stop restano accessibili.

Alla presa, il [lettore](../../../../apps/backend/src/dante/modules/watches/worker.py) restringe il termine anche all'epoca e alla concessione di lavoro. Filtrare i controlli tardivi prima di scegliere il primo, riesaminare dopo le attese e prima delle letture. Lasciare alla chiusura il suo tempo e il margine. L'orologio monotono limita le attese locali anche sul pool e sul titolare. Solo il tempo autorevole consente l'effetto. La [verifica](../../../workstreams/44-implementation-plan/registro.md#tempi-lettore) riguarda l'eseguibilità della lettura con limiti dichiarati, senza garanzia di consegna o di visibilità.

<a id="c21-04"></a>

## C21-04 · Ammissione distribuita e assegnazione equa

All’ammissione dei rami applicare anche [massimi per radice e padre](cicli-automazioni.md#limiti). Per molte radici apparentemente distinte usare [isolamento della sorgente](cicli-automazioni.md#esercizio) senza penalizzare i controlli necessari sugli altri lavori.

1. Prima della coda verificare H20, possibilità del profilo e capienza del lavoro completo H22. Tenere separati tetto economico, riserva di occasione futura e capacità di esecuzione immediata. Un avviso per domani non blocca un thread o una GPU oggi.
2. Vincolare le prenotazioni condivise alla classe, al perimetro di risorse, al lavoro e alla finestra pertinente. Proposta iniziale di coordinamento tramite transazioni brevi PostgreSQL con controllo di revisione e ordinamento stabile delle righe di limite. Un semaforo locale limita il singolo processo, senza provare il tetto globale. Separare contatori duraturi da limiti interni all’esecutore.
3. In ogni ciclo selezionare solo lavori pronti e ancora utili. Tenere la capacità minima di controllo fuori dalla distribuzione ordinaria. Proteggere le quote già impegnate per termini. Fra titolari della stessa classe usare rotazione con credito limitato, costo stimato di servizio e addebito successivo dello scarto. Evitare che richieste lunghe monopolizzino l’esecutore o siano escluse per sempre.
4. Per il singolo titolare e classe scegliere prima l’ultima partenza più vicina e poi ordine stabile. Applicare limite di attesa e promozione controllata ai lavori differibili, senza sottrarre capacità vincolata. Se un singolo lavoro supera la capacità ammissibile per ciclo, spezzarlo su confini verificabili oppure instradarlo in una classe dedicata limitata. Mai saltarlo indefinitamente.
5. Ottenere la presa [C16-03](16-ripresa.md#c16-03) e i permessi di capacità immediata con durata limitata. Prima del dispatch riesaminare termine, facoltà, prove, stato del circuito e riserva. Se non disponibili rilasciare le risorse non consumate e riprogrammare solo entro termine. Nessun blocco trattenuto in attesa di un'altra coda.
6. Dopo un guasto distinguere scadenza del diritto di avanzare e cessazione del consumo fisico. Un processo esterno può ancora usare GPU o quota. Rendere di nuovo disponibile lo slot solo con riscontro o meccanismo che limiti realmente la vecchia esecuzione. Riconciliare separatamente l’esposizione monetaria.

Per anticipare promesse periodiche usare un calendario di capacità per classe e intervallo con quote già occupate, margine e calendario di manutenzione. Controllare i picchi simultanei, non soltanto il totale giornaliero. Per durata indefinita concordare una politica di rinnovo e dichiarare limiti di servizio. Rifiutare impegni impossibili da ammettere.

**Capacità locale.** A limiti invariati, soltanto `BUSY` indica che un rilascio può consentire una nuova presa. Distinguere lavoro troppo grande, scaduto e duplicato. Verificare figli, memoria, token, titolare e margine riservato ai controlli con contatori aggiornati nella stessa sezione critica. Confrontare gli istanti in UTC anche nelle ore locali ripetute. La scadenza logica da sola non restituisce capacità fisica. Il coordinatore condivide la stessa regola di ammissione.

**Controlli nativi con profilo condiviso.** Con la [244](../../../database/README.md#shared-execution-capacity) il titolare configura per ogni gruppo di risorse un’identità e una revisione comuni. La composizione fornisce `WatchRuntime.execution_boundary` a tutti i processi coinvolti. Senza configurazione resta il percorso locale preesistente. Se la configurazione è richiesta, profilo assente, superato o senza posti ordinari impedisce l’avvio del lettore.

La [presa](../../../../apps/backend/src/dante/modules/watches/worker.py) blocca prima il lavoro e poi il limite. Se quest’ultimo è occupato, cede il ciclo senza cambiare la generazione del lavoro. Il [coordinatore](../../../../apps/backend/src/dante/modules/watches/capacity.py) aggrega le sole occupazioni del gruppo, comprese quelle scadute. Il contatore di serializzazione avanza sia alla presa sia alla restituzione. Il tempo speso per acquisire e confermare la presa consuma il residuo. Prima di accettare il risultato verificare di nuovo revisione, identità del permesso, titolare, esecutore, lavoro e termine esclusivo. Una presa coordinata non si rinnova separatamente dal permesso.

La conclusione verificata della lettura permette la restituzione anche dopo lo stop. Un’interruzione senza riscontro mantiene l’occupazione. Per restituirla dopo una perdita del processo occorre provare la cessazione o il contenimento di quella esecuzione. La [prova su processi indipendenti](../../../workstreams/44-implementation-plan/registro.md#capacita-condivisa) copre gli ingressi immediati e uno stop con connessione riservata. La rotazione dei controlli nativi è descritta qui sotto. Restano separate le prenotazioni future e la qualifica del dimensionamento.

**Scelta tra più controlli.** Nella [presa coordinata](../../../../apps/backend/src/dante/modules/watches/worker.py) un tentativo con posto fisico ancora occupato nel gruppo resta predecessore per il suo incarico. Escluderlo prima di selezionare il primo candidato, lasciando concorrere gli altri incarichi in ordine di scadenza. La chiave è la coppia gruppo e tentativo, anche dopo la scadenza logica. La lettura non libera posti né sostituisce la prenotazione serializzata. Se cambia il gruppo durante la selezione, interrompere la presa.

**Rotazione dei monitoraggi privati.** La [247](../../../database/README.md#shared-watch-rotation) consente [una posizione per account e gruppo](../../../../apps/backend/src/dante/modules/watches/rotation.py) sotto lo stesso blocco PostgreSQL della presa. Registrare un'attesa solo per un controllo candidato. I nuovi tentativi aggiornano il riferimento al lavoro dell'account e conservano il turno ancora valido. Il blocco del gruppo già occupato fa cedere il ciclo senza attendere. I controlli di integrità restano separati.

Confrontare prima il credito e poi l'ordine di ingresso. Riservare al più un'opportunità per concorrente idoneo. Se restano posti liberi, gli altri lettori possono usarli. Riesaminare revisione, epoca, mandato, primo controllo, occupazione e limite per titolare. Un'attesa vale al massimo due intervalli di interrogazione del lettore e termina prima se si esaurisce la concessione o il tempo utile. Solo la presa effettiva consuma il turno. Un comando di stop o una revisione che supera il controllo escludono subito quel concorrente dal calcolo.

Una lettura anticipa un'unità di servizio. Chi attende e può procedere matura al massimo un'unità. Per i profili con stima, al rilascio fisico esatto correggere una sola volta il saldo con la differenza tra durata prevista e occupazione effettiva, rapportata alla durata prevista. Escludere il margine di sicurezza dal costo stimato. Limitare credito e debito a un turno ciascuno, con precisione al milionesimo. Senza stima usare turni omogenei. La [prova](../../../workstreams/44-implementation-plan/registro.md#rotazione-lettori) riguarda la classe nativa a termine. Promozione di altri lavori e calendario delle prenotazioni future restano distinti.

**Calendario del lettore privato.** Con una durata qualificata, la [248](../../../database/README.md#future-watch-capacity) lega ciascuna nuova promessa al gruppo, alla revisione e al tempo di lavoro, chiusura e margine. Una sola cadenza per gruppo. Le posizioni partono dalla prima scadenza periodica dopo l'ancora UTC e terminano prima del limite esclusivo. Escludere le manutenzioni anche se toccano una sola posizione. Due intervalli adiacenti sono compatibili. Confrontare i picchi complessivi e per account sulle prime due finestre. A parità di periodo, dalla seconda finestra le altre serie sono già iniziate e le sovrapposizioni possono soltanto ripetersi o cessare. Il [calcolo](../../../../apps/backend/src/dante/modules/intelligence/application/future_capacity.py) evita di espandere tutte le ripetizioni.

Una pagina di proposte condivide una lettura. Alla conferma o revisione [serializzare il confronto](../../../../apps/backend/src/dante/modules/watches/calendar_capacity.py) sul gruppo, escludendo solo l'incarico sostituito. Il fallimento annulla insieme prenotazione e comando. Uno stop rimane possibile e libera le posizioni future. L'eventuale occupazione fisica segue la propria regola di rilascio. Alla presa dare precedenza alla finestra prenotata corrente e verificare anche la durata di un recupero tardivo prima della rotazione. Le promesse precedenti prive di durata restano distinguibili. Per estenderle con copertura temporizzata occorre una nuova ammissione.

**Letture facoltative.** Il gestore può dedicare alle [fotografie aggiornabili](../../../../apps/backend/src/dante/modules/watches/deferred.py) un contingente locale limitato per concorrenza, account, coda e tempo. Tra richieste idonee alternare i titolari e promuovere in ordine di arrivo chi supera l'attesa configurata. Questa coda non usa i posti riservati ai controlli con termine. Il gestore dimensiona la somma dei contingenti locali.

<a id="c21-05"></a>

## C21-05 · Backpressure, ritentativi e arretrato

| Risorsa in pressione | Prima risposta | Cosa proteggere |
|---|---|---|
| DB o disco | Ridurre letture di massa e ricostruzioni, abbassare concorrenza, isolare query costose. | Decisioni di stop, integrità e ricevute. Se il proprietario non è disponibile astenersi da nuove conseguenze. |
| CPU | Limitare solver concorrenti e thread per istanza, interrompere calcoli fuori tempo. | Nessun piano parziale presentato come ottimo o necessario. |
| GPU o memoria | Sospendere batching aggressivo e lavori facoltativi. Rifiutare sequenze oltre profilo. | Nessun taglio di clausole per fare spazio, nessuna uscita esterna automatica. |
| Provider | Applicare tetto per progetto, modello ed endpoint. Rispettare attese indicate e circuito per destinazione. | Le altre destinazioni rimangono indipendenti. Nessuna seconda spesa incerta. |
| Connettore arrestato | Accorpare richieste di fotografia compatibili. Tenere distinti eventi necessari alla storia. | Non attestare continuità in una finestra non osservata. |
| Utente molto attivo | Limite di coda, costo e richieste concorrenti sul soggetto di consumo. | Un altro titolare mantiene opportunità di servizio. Un clic duplicato consulta lo stesso stato. |

**Aggiornamenti simultanei.** Per una lettura dello stato attuale, raggruppare solo richieste con la stessa base, autorità, fonte e composizione. Una notifica successiva all’inizio della lettura richiede un altro passaggio. Per la storia certificata restano obbligatorie tutte le posizioni del [prefisso continuo](14-contatto.md#c14-02). [Prove con raffiche e interruzioni](../../../workstreams/44-implementation-plan/registro.md#raffiche-letture).

**Conto dell’arretrato.** Capacità di servizio disponibile 12 unità omogenee/minuto, ingresso ordinario 9, arretrato 180. Con condizioni stabili servono almeno 60 minuti per assorbire la coda, prima di ogni nuova perdita. Se gli arrivi salgono a 12 non si recupera più. Con lavori eterogenei misurare secondi di lavoro per risorsa, età del più vecchio, slack minimo e impegni già scaduti. Un backlog di due job lunghi può essere peggiore di cento brevi.

**Monitoraggi nativi.** Nella [fotografia di ripresa](24-recupero.md#c24-07) riportare attesa massima, margine minimo e lavoro stimato per il lettore del gruppo. Non trasformare il saldo in una previsione di consegna. Per un gruppo senza durata dichiarata, conservare distinta l'assenza di stima dalla coda vuota.

**Ritorno del servizio.** Interdire subito i nuovi effetti dei lavori scaduti e revocati. Scartare solo calcoli sostituibili o uscite certamente mai partite. Conservare obblighi e prove di uscite possibili anche dei lavori appena interdetti secondo [C24-05](24-recupero.md#c24-05). Dare precedenza alla riconciliazione rispetto ai nuovi invii dipendenti, poi riattivare le classi a velocità limitata. Le ripetizioni idonee hanno unico responsabile, limite cumulativo, intervalli crescenti con dispersione e scadenza originale. Il circuito passa dalla sospensione a poche sonde innocue e riapertura progressiva. Evitare sonde che eseguono vere operazioni utente o generano spesa fuori budget. Un 429 non distingue da solo quota applicativa, saturazione o limite del fornitore.

Per lo stato delle operazioni del [connettore interno](17-connettori.md#c17-06), conservare l’istante minimo di ripresa comunicato dall’adattatore, normalizzato in UTC. Prima di tale istante restituire lo stato in sospeso senza nuova uscita o consumo. Alla scadenza esclusiva, o esauriti i controlli, segnalare al chiamante che non resta un tentativo utile. Una restrizione osservata durante l'attesa può ridurre il residuo. Un aumento successivo non riapre quello già perso. Nessuna ripetizione automatica del comando. Un riscontro indipendente conclusivo prevale sull’attesa tardiva.

**Ripresa del lettore privato.** In caso di errore transitorio riconosciuto il [lettore](../../../../apps/backend/src/dante/modules/watches/runtime.py) sospende l'ammissione. Per ciascuna concessione nel processo un solo ciclo può verificare di nuovo il database e le ricevute. Al massimo tre sonde entro 45 secondi monotoni dal primo errore, con attese di 5, 10 e 20 secondi più una dispersione indipendente inferiore a 2,5 secondi per attesa. Il tempo delle sonde consuma lo stesso limite. Solo dopo un ciclo sano si azzera il conto. Un cambio di autorità, un profilo incompatibile o il termine dei tentativi richiedono un nuovo avvio esplicito. La verifica non ripete comandi o letture utente e non prolunga le scadenze. Applicare i [limiti progressivi](24-recupero.md#c24-07) anche al rientro.

Per le prove del calendario, della pressione e delle code consultare il [registro](../../../workstreams/44-implementation-plan/registro.md#capacita-futura).

<a id="c21-06"></a>

## C21-06 · Dimensionamento del modello residente

| Configurazione storica | Avvio s | Primo frammento caldo ms | Richiesta lunga s | Picco campionato MiB |
|---|---:|---:|---:|---:|
| Qwen3.5-2B | 5,9 | 32 | 1,50 | 1.642 |
| Qwen3.5-4B | 12,8 | 74 | 3,55 | 3.408 |
| Gemma 4 E4B | 19,5 | 53 | 2,51 | 3.496 |
| Qwen3.5-9B | 22,2 | 99 | 5,82 | 5.698 |

Fonte [laboratorio del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L220-L243) su RTX 5070 Laptop in WSL. Misure dirette con profilo a 16K. Il dialogo a 4K e gli esperimenti API sono serie diverse. Questi valori non dimensionano il futuro server, non dimostrano esecuzione parallela e non vanno sommati alla cache già inclusa nel picco.

- Tenere Qwen3.5-4B come riferimento intermedio del [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-locale), 2B come controllo economico, 9B per beneficio aggiuntivo, Gemma E4B come confronto di famiglia. Un solo profilo residente iniziale quando la qualità richiesta è dimostrata. Evitare cambi di modello per turno se il caricamento consuma la scadenza.
- Per attenzione completa con cache classica, `byte_KV_per_token = 2 × strati_attivi × teste_KV × dimensione_testa × byte_per_elemento`. Il fattore 2 conta chiavi e valori. Per l’esempio 8 × 4 × 256 con due byte e due tensori si ottengono 32.768 byte per token. Una sequenza di 16.384 token richiede 512 MiB per quella sola componente. Quattro sequenze distinte richiedono 2.048 MiB. Gli altri stati del modello ibrido sono esclusi da questo conto.
- Budget fisico per dispositivo composto da pesi residenti, stati aggiuntivi, cache allocata per blocchi, buffer temporanei, contesto del runtime, eventuali grafi e margine. Separare RAM host e trasferimenti. Misurare il massimo simultaneo alle lunghezze e al parallelismo ammessi. Non dedurre il numero di utenti dividendo VRAM per dimensione del file.
- Per llama.cpp qualificare contesto utile per slot, parallelismo, quantizzazione, offload e prove a cache fredda e calda. Per vLLM distinguere sequenze concorrenti, token per ciclo, prefill e decodifica, memoria KV e ricomputazioni. Batching solo fra richieste compatibili per trattamento e con attesa sostenibile. Riuso dei prefissi privati escluso fra ambiti senza isolamento dimostrato.
- Una cancellazione del client richiede propagazione al runtime. Se la generazione continua, il costo di occupazione rimane. A esaurimento memoria isolare la configurazione, conservare gli esiti applicativi e interrompere nuovi dispatch finché il processo non è verificato.

**Esecuzione locale del candidato.** Il [controllo del processo](../../../../apps/backend/src/dante/modules/intelligence/application/capacity.py) conserva le occupazioni nel gruppo condiviso anche quando una configurazione viene isolata. La cancellazione toglie subito la facoltà di usare il risultato. Solo la cessazione confermata restituisce capacità. Un processo sostitutivo non può liberare le prese del precedente.

Nel [laboratorio](../../../../apps/backend/tooling/ai_lab/hardware.py) la registrazione sul socket privato segue il controllo del server e del contesto. [Tutti i client](../../../../apps/backend/tooling/ai_lab/transports.py) della stessa istanza condividono le disponibilità del processo. Il profilo ordinario mantiene una sequenza. Verificare il termine prima di preparazione, tokenizzazione e generazione. Se la risposta completa arriva fuori tempo, conservare il consumo verificato e trattenere il testo. Con esito fisico incerto isolare il processo. La chiusura del proprietario disattiva anche i client esistenti. [Evidenza e limiti](../../../workstreams/44-implementation-plan/registro.md#controlli-esecuzione).

**Sequenze parallele di laboratorio.** La [sonda](../../../../apps/backend/tooling/ai_lab/resident_load.py) avvia esplicitamente una sola istanza. Per il dialogo il contesto individuale può essere 4.096, 8.192 o 16.384 token, con totale massimo di 16.384. Controllare identità, numero e capienza effettiva di ogni slot a processo pronto. Disabilitare la cache dei prefissi e la KV unificata in parallelo. Riservare lo slot preallocato e controllare il prompt formattato e il massimo di uscita prima di generare. Verificare anche i consumi restituiti. Per accettare la misura richiedere almeno 1.024 MiB di margine sul picco campionato. [Configurazioni misurate e limiti](../../../workstreams/44-implementation-plan/registro.md#sequenze-residenti).

<a id="c21-07"></a>

## C21-07 · Avvio, arresto e rilascio

**Avvio.** Validare identità, schema compatibile, configurazione, classe di risorse e accesso alle dipendenze necessarie. Distinguere processo vivo, avvio completato, capacità pronta e degradazione per rotta. Non riavviare tutto il backend perché un provider opzionale è lento. Una lettura già autorizzata dello storico può restare disponibile anche a inferenza spenta.

**Arresto programmato.** Togliere disponibilità per nuove assegnazioni, impedire nuove prese, completare o sospendere il lavoro in corso entro il tempo di drenaggio. Rilasciare le riserve certamente non usate, registrare incertezze, chiudere pool e risorse. Se l’arresto è brusco riprendere da ricevute e generazioni. Nessun comando riparte solo perché manca una risposta HTTP.

**Versione nuova.** Il worker espone i formati di lavoro e di esito che sa trattare. Il selettore evita assegnazioni incompatibili. Lasciare capacità per i formati ancora in coda o migrare con verifica. Il passaggio graduale richiede tetti condivisi fra vecchie e nuove repliche. Affiancare valutazioni solo con dati e spesa ammessi, senza mandare doppie azioni ai servizi. Il rollback non annulla effetti già applicati.

**Arresto del lettore Home.** Il [servizio](../../../../apps/backend/src/dante/modules/watches/runtime.py) rifiuta l'avvio quando i limiti non entrano nella concessione. Al segnale di arresto chiude le nuove ammissioni e prese. Concede al lavoro già preso al più la durata della concessione, senza rinnovare il termine originale. Se il lettore prova di non aver iniziato può restituire la capacità. Un'interruzione con esito incerto mantiene invece l'occupazione fino alla riconciliazione. Il cambio di configurazione sospende la presa senza passaggio implicito all'esecuzione locale.

**Ordine del ciclo di vita.** In tutte le composizioni [inizializzare prima i servizi necessari](../../../../apps/backend/src/dante/bootstrap/lifespan.py), compresa l'autenticazione. Avviare poi le attività ammesse nell'ambiente. All'uscita chiudere per primo il lettore, poi le altre attività e infine i servizi e i pool. Un limite di drenaggio più breve può interrompere un'osservazione. Il posto fisico resta trattenuto se la cessazione non è provata. Una versione precedente del database priva delle colonne richieste impedisce l'avvio con inventario. La verifica di compatibilità del lettore riguarda il contratto interrogato e non certifica l'intero schema. [Prove](../../../workstreams/44-implementation-plan/registro.md#inventario-processi).

<a id="c21-08"></a>

## C21-08 · Criteri per scegliere il server

Per ogni famiglia rilevare tasso di arrivo a picco e ordinario, durata di servizio per risorsa, coda, distribuzione di token in ingresso e uscita, quota nativa, annullamenti, percentuale di riconciliazioni, temperatura del modello e concentrazione per titolare. Su finestre stabili la concorrenza media occupata è tasso di completamento per durata media di servizio. Per includere le attese usare il tempo totale. I rapporti medi non bastano a qualificare una coda a scadenza.

| Carico futuro da caratterizzare | Confronto richiesto | Decisione consentita |
|---|---|---|
| Timeline e comandi senza AI, poi insieme a richieste AI | Latenza e fallimenti del percorso nativo, pool in attesa, CPU e I/O | Identificare quanta capacità isolare prima di attivare carico condiviso. |
| Interazione breve e contesto lungo simultanei | Primo contenuto utile, completamento verificato, p50/p95/p99 con numerosità e scarti, memoria e ricomputazioni | Scegliere limiti per sequenza, runtime e profilo residente. |
| Avvisi concentrati al cambio di giorno o fuso | Partenze in tempo, visibilità effettivamente misurabile, età e occasioni perse | Stabilire margini, numero di worker e capacità da riservare. |
| Arresto provider e ritorno con coda | Tempo di recupero, quota di ripetizioni e consumo irrisolto | Tarare circuito, drenaggio e ripresa. |
| Distribuzione con versioni sovrapposte | Picco di connessioni e memoria, lavori recuperabili e compatibilità | Autorizzare o rifiutare il tipo di rilascio. |

Tenere distinti tempi del modello e tempi percepiti. Aggregare distribuzioni compatibili prima dei quantili. Esporre fallimenti, esclusioni, cancellazioni e saturazioni accanto ai percentili dei completamenti. Le misure locali sulle sequenze documentano solo il modello residente. Per scegliere il server serve ancora la prova con il carico dei servizi.

**Strumento locale per confronti ripetibili.** Il [calcolo offline](../../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) accetta finestre complete per ambiente, famiglia e configurazione. La ripetizione identica di un caso conta una sola volta. Rifiutare ripetizioni discordanti e confronti fra casi, titolari, arrivi, permessi, famiglie o ambienti diversi. Variare la configurazione a parità di popolazione. Calcolare tassi ordinari e di picco, concentrazione, esiti, stato del modello, saturazioni, riconciliazioni e distribuzioni p50/p95/p99 per rango. Per le risorse pesare la media sulla finestra intera e trattare intervalli contigui come disgiunti. I campioni sintetici della [prova](../../../workstreams/44-implementation-plan/registro.md#tempi-lettore) verificano il calcolo. Scelta della macchina e qualificazione sotto carico restano aperte.

**Carico condiviso.** Per [confrontare più famiglie](../../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) riprodurre le stesse richieste native con identità di caso univoche nell’intera esecuzione, lavoro richiesto, titolari e permessi invariati. Usare un asse degli arrivi comune e includere il ritardo di avvio nel tempo trascorso. Ogni famiglia aggiunta deve avere almeno una richiesta contemporanea al carico nativo. Il contatto tra fine e inizio non conta. Riportare la numerosità delle sovrapposizioni e calcolare i picchi complessivi dalle singole occupazioni simultanee. La compresenza in coda non dimostra l’uso simultaneo di due connessioni. Mantenere separati i tempi per famiglia, i relativi insuccessi e gli scarti per caso qualificato in entrambe le configurazioni. Nella [prova locale](../../../workstreams/44-implementation-plan/registro.md#carico-servizi-locali) distinguere il tempo fino alla consegna della connessione, inclusa la verifica del collegamento, dal tempo di possesso. I dati del processo Python e dei piani SQL descrivono dimensioni diverse del costo.

Nel [confronto accoppiato](../../../../apps/backend/src/dante/modules/intelligence/application/sizing.py) conservare lo stesso lavoro nativo per ciascun arrivo anche con una sola famiglia. Contare le transizioni fra esiti e le consegne entro termine perse o guadagnate. Un totale costante può nascondere la perdita di una richiesta compensata da un'altra. Per ciascuna risorsa distinguere il picco di unità complessive e il tempo durante il quale entrambi i gruppi la occupano. Contare ogni intervallo comune una sola volta, indipendentemente da quante unità o richieste siano attive. Due usi contigui non si sovrappongono.
