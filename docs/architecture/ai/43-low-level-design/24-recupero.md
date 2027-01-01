# C24 · Continuità, ripristino e servizio ridotto · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-stato) · [Disegno](../42-high-level-design/24-continuita.md) · [Fonti](../42-high-level-design/23-26-evidenze.md#h24) · [Scenari](23-26-accettazione.md#ac24) · [Revisione](23-26-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Modello di recupero per H16–H22. I nomi seguenti descrivono obblighi logici. Le strutture fisiche, il supporto indipendente e le sue procedure di disponibilità richiedono qualifica dedicata. L’operatore non invia manualmente le righe della coda né modifica a mano la storia per far tornare i conteggi.

<a id="c24-01"></a>

## C24-01 · Classificazione e perimetro del guasto

**Ingresso.** Segnale, prima anomalia nota, ultimo stato sano attestato, domini coinvolti, possibilità di scritture concorrenti, perdita o corruzione, uscita verso terzi, stato delle chiavi. Se l’inizio è ignoto, allargare la finestra all’ultima prova utile. Ogni ipotesi conserva fonte e incertezza.

| Classe | Condizione minima | Procedura |
|---|---|---|
| Processo | Base corrente integra, autorità unica, nessuna perdita di commit | Ripresa H16. Scadenza della concessione e acquisizione di nuova generazione prima del lavoro. |
| Dipendenza | Base valida, limite circoscritto dimostrabile | Restringere capacità, conservare arresti, revoche e riconciliazioni. Tenere un limite unico ai tentativi su tutti gli strati. |
| Storia divergente | Replica arretrata o copertura incerta, copia ripristinata, divergenza fra oggetti e righe | Isolamento completo del perimetro. C24-02–09. |
| Compromissione | Identità di controllo, origini o credenziali non affidabili | Ambiente pulito e autorità ripristinata indipendentemente prima di dare fiducia a copie e prove. Coinvolgere la gestione incidenti di H20. |

**Unità di chiusura.** Dipendenza, partizione di dati, insieme di persone, credenziale condivisa, canale e sua generazione. Se non è possibile delimitare le persone coperte da una chiave o dal buco nel registro, interdire tutto l’insieme superiore. La disponibilità di una vista filtrata non dimostra l’isolamento dei dettagli, degli export o dei job in background.

**Contenimento sul candidato.** Per ciascun segnale conservare riferimento, fonte, ultima prova sana, prima anomalia e rilevazione. Se manca anche la prova sana, lasciare aperto l'estremo iniziale. Il [classificatore](../../../../apps/backend/src/dante/platform/recovery/incident.py) applica le restrizioni cumulativamente. La perdita di fiducia prevale sulla continuità apparente. Copia ripristinata, esclusività o storia non provate bloccano gli ambiti coinvolti. In caso di dipendenza circoscritta o possibile uscita restano al massimo le fasi già ammesse fino alla conciliazione. Il [grafo](../../../../apps/backend/src/dante/platform/recovery/reopening.py) propaga i limiti. Se manca la prova di separazione o una generazione non coincide, chiudere l'intero insieme superiore fornito dal responsabile. L'assenza di ulteriori limitazioni non emette una concessione.

<a id="c24-02"></a>

## C24-02 · Controllo dell’autorità e isolamento

1. Un responsabile del servizio apre un episodio con identificatore opaco, motivo, perimetro, tempo osservato e responsabile di riapertura. Il registro di controllo deve sopravvivere al ritorno della base alla copia scelta.
2. Interdire ingressi mutanti, scheduler, consumo code, invii, refresh di credenziali e scritture da vecchi processi. Bloccare anche email di servizio, esportazioni, strumenti AI e processi periodici estranei all’incarico sullo stesso ripristino. Conservare separatamente il minimo per ricevere un ulteriore divieto se possibile.
3. Isolare vecchio nodo e credenziali ai confini reali di database e rete. Produrre prova dell’esclusione. Se manca, nessun secondo primario. Un contatore nel database riportato indietro non può da solo escludere un processo sopravvissuto.
4. Assegnare una nuova generazione di esercizio, distinta da revisione dell’incarico, generazione del worker e versione dell’oggetto. Ammettere scritture solo se generazione attiva, concessione valida e precondizioni locali sono tutte correnti. Per un terzo incapace di riconoscere la generazione, impedire l’accesso dal vecchio ambiente. Quanto era già in transito resta da riconciliare.
5. Le callback tardive entrano come evidenza autenticata in un ingresso isolato, se disponibile. Nessun aggiornamento diretto del lavoro vecchio e nessuna callback trattata come nuovo comando. Se la ricezione non è durevole, dichiarare il buco e richiedere riallineamento alla fonte.

**Invariante.** Un solo soggetto tecnico può far avanzare una conseguenza. L’identità economica e quella dell’effetto sopravvivono al cambio di generazione. Includere la generazione nella chiave di deduplicazione esterna creerebbe una seconda operazione.

**Unicità nel campione del responsabile.** Per segmento, account e persona controllare tutte le concessioni che attestano almeno la fase isolata all’istante di verifica. Se coesistono due storie, epoche o generazioni, impedire la riapertura di entrambe. Per lo stesso gruppo di esecuzione esigere anche una sola revisione. Gruppi distinti possono avere revisioni proprie sulla stessa storia, epoca e generazione. Un’interdizione del segmento non risolve il conflitto a favore di un’altra generazione. Richiedere una nuova attestazione. Il [controllo locale](../../../workstreams/44-implementation-plan/registro.md#riapertura-coerente) non prova la cessazione di un nodo fuori dal campione.

**Prova contabile di generazione precedente.** Per callback e interrogazioni la [concessione](22-risorse.md#c22-06) può indicare esplicitamente una quarantena successiva. La firma resta vincolata al contesto di origine. Sotto il blocco del saldo controllare il riferimento e la generazione di destinazione e richiedere l’isolamento ancora attivo. Un secondo ripristino o la fine dell’isolamento invalidano questo passaggio. Per l’inventario e la riapertura richiedere poteri separati riferiti alla generazione corrente, all’impronta completa, all’esaustività e all’interdizione dei vecchi esecutori. La firma attesta chi ha reso la dichiarazione. La [prova del ricevente](../../../workstreams/44-implementation-plan/registro.md#prove-contabili-firmate) non certifica l’effettiva interdizione del nodo.

**Sostituzione controllata di un primario.** Il [controllo del passaggio](../../../../apps/backend/src/dante/platform/recovery/cutover.py) richiede dall’operatore un inventario indipendente fissato prima della raccolta. Coprire tutti i punti che possono accettare scritture sulla sorgente, accessi alla copia o uscite di rete, inclusi i percorsi dei servizi ausiliari. Per ciascuno servono la fonte attesa e due riscontri correnti, esclusione delle nuove connessioni e delle sessioni già aperte. Legare ogni prova allo stesso episodio, responsabile, bersaglio precedente, successore e prima decisione di isolamento. La generazione aumenta. Un cambio di storia richiede anche una nuova epoca. Un gruppo di processi può restare identico. Il destinatario verifica l’identità completa ad ogni consegna.

Il responsabile serializza il passaggio, vincola l’istanza fisica e mantiene le interdizioni. `Cutover.promote` non invoca la promozione senza la catena corrente. Un esito assente, estraneo o incerto richiede un riscontro indipendente prima di decidere il seguito. Dopo il ritorno ricontrollare tutte le barriere. Perdita della prova o arretramento del tempo impongono contenimento. L’esito positivo riguarda soltanto la copia isolata. La [prova tecnica](../../../workstreams/44-implementation-plan/registro.md#interdizione-primario) non abilita lavoratori applicativi o ingressi pubblici.

<a id="c24-03"></a>

## C24-03 · Ricostruzione verificabile

Il manifesto di recupero lega copia, identificatore del cluster, linea temporale PostgreSQL, punto di arresto richiesto ed effettivo, inventario WAL, versione PostgreSQL ed estensioni, revisioni di schema e applicazione compatibili, insieme di oggetti e generazioni delle chiavi. Conservare riferimenti e verifiche con accesso ristretto. I valori segreti risiedono fuori dal manifesto.

| Passo | Criterio di avanzamento | Se manca |
|---|---|---|
| Scegliere il bersaglio | Definire transazione dannosa e inclusione o esclusione. Una stringa oraria locale ambigua richiede ulteriori prove | Nessuna scelta automatica del “più recente” tra storie divergenti. |
| Ricostruire in rete isolata | Copia verificata, segmento iniziale disponibile, catena fino al bersaglio sulla linea corretta, arresto effettivo documentato | Tornare a un punto raggiungibile solo ricalcolando intervallo mancante e perimetro. |
| Leggere con versione compatibile | Controllare catalogo, head di migrazione, vincoli e letture del dominio con il lettore appropriato | Vietato fare upgrade automatico all’avvio per superare una mancata compatibilità. H26. |
| Verificare allegati e chiavi | Oggetto e versione corrispondono al riferimento autorizzato, integrità verificata | Nessuna sostituzione con l’ultima versione dell’oggetto. Contenuto e derivati inaccessibili. |
| Ispezionare storia e confini | Ultima prova per registro, ricevute, fonti, credenziali, ritiri e canali confrontata con prove indipendenti | Catalogare intervalli scoperti. Nessun confronto diretto fra numeri di sequenza di archivi diversi. |

La prova di leggibilità del backup e l’avvio di PostgreSQL costituiscono due passaggi. La riapertura applicativa richiede i successivi. Non collegare una copia di diagnosi a code, autorizzazioni e destinazioni di produzione. Alla chiusura dell’episodio distruggere le copie laterali secondo H19–20, incluse estrazioni temporanee.

**[Incarichi privati](../../../workstreams/44-implementation-plan/registro.md#ripresa-piano).** Dalla revisione 242 il [lettore isolato](../../../../apps/backend/src/dante/modules/watches/recovery.py) include gli incarichi sui piani. La versione corrente `watch-cut-v3` include anche il [registro dell’attenzione](../../../workstreams/44-implementation-plan/registro.md#ripresa-attenzione) e i cursori ordinati per tipo e riferimento. Le precedenti attestazioni sugli intervalli o sui soli intervalli e piani non coprono questo inventario. Verificare anche la famiglia, la base di ammissione, il progresso monotono e la corrispondenza della ricevuta alle collocazioni. Un effetto terminale resta immutabile. Per riaprire servono comunque la custodia e le prove operative previste da H24.

**Punto nominato su una linea verificata.** Il [manifesto di recupero](../../../../apps/backend/src/dante/platform/recovery/restore_manifest.py) distingue i byte coperti dalla copia verificata da quelli necessari per raggiungere il termine del record scelto. Al primo segmento mancante espone il suffisso WAL ancora da dimostrare in byte. Il numero di operazioni perdute non è deducibile da tale misura. Per ogni altro punto ripetere il confronto con l’inventario della stessa copia. Controllare anche l’effettiva posizione raggiunta, le versioni di PostgreSQL ed estensioni, lo schema e il lettore. Una linea divergente richiede una catena dimostrata separatamente.

Per ogni rappresentazione, il titolare fornisce l’identità esatta di oggetto, versione, rappresentazione e generazione della chiave, con integrità e accesso verificati. La provenienza esplicitamente vuota identifica una radice. Una provenienza sconosciuta o ciclica sospende il ramo e i suoi dipendenti, anche se i loro byte sono presenti. I rami indipendenti restano valutabili. La verifica del punto precede ogni uso.

**Controlli privati.** La [ripresa](../../../../apps/backend/src/dante/modules/watches/recovery.py) e la ricostruzione isolata usano lo stesso [controllo per revisione](../../../../apps/backend/src/dante/modules/watches/sampling.py) del pannello. Per ogni osservazione esigere la posizione esatta rispetto all'origine e alla cadenza, la revisione autorizzata, il termine esclusivo e l'istante osservato prima della posizione successiva. Un controllo in ritardo può comprovare solo la posizione effettivamente osservata. Conservare i buchi precedenti. Una corrispondenza richiede la pubblicazione verificabile dello stesso mandato. In caso di incoerenza fermare la ricostruzione. [Prove sul candidato](../../../workstreams/44-implementation-plan/registro.md#diagnosi-controlli).

**Verifica dopo promozione.** Il nome richiesto appartiene alla configurazione del ripristino. Verificare separatamente identificatore del cluster, ultima posizione del replay e punto di diramazione nella storia della linea promossa. Il genitore immediato deve essere la linea della copia. Una linea incontrata soltanto fra gli antenati non basta. Nella [prova fisica isolata](../../../../apps/backend/tests/integration/database/test_restore_manifest.py) confrontare anche i segmenti interi con gli originali e i vincoli applicativi del catalogo, senza aggiornare la copia. [Perimetro e limiti](../../../workstreams/44-implementation-plan/registro.md#prove-ripresa-diagnosi).

**Ruoli del servizio.** Il [controllo sul database](../../../../apps/backend/src/dante/platform/recovery/restore_catalog.py) legge in una sola istruzione il catalogo e un secondo riscontro sulle condizioni tecniche di accesso. Il manifesto richiede entrambi i valori da una fonte indipendente e li confronta con quelli del ripristino. Una prova mancante o difforme impedisce di attestare la copia. I manifesti privi del secondo valore devono essere ricostruiti da evidenze della sorgente, mai completati usando il risultato della copia. Verificare anche la [matrice degli oggetti](20-accesso.md#c20-08) e l’effettiva interdizione della vecchia macchina. [Prova fisica isolata](../../../workstreams/44-implementation-plan/registro.md#ruoli-ripristino).

**Catalogo della stessa linea fisica.** Verificare che la linea sorgente fosse già iniziata alla fine della copia. Acquisire separatamente l’impronta del [catalogo](../../../../apps/backend/src/dante/platform/recovery/restore_catalog.py) atteso al punto richiesto e quella osservata dopo il replay. Fissare lo stesso percorso di ricerca e la stessa versione di PostgreSQL. L’impronta include riferimenti fisici e non è trasferibile a un caricamento logico. Se manca o cambia, il [manifesto](../../../../apps/backend/src/dante/platform/recovery/restore_manifest.py) non attesta la base né le sue rappresentazioni. Un indice non valido, non pronto o dismesso sospende la verifica. Mantenere separati i controlli sulle identità e sulle concessioni effettive [C20-08](20-accesso.md#c20-08). [Evidenza](../../../workstreams/44-implementation-plan/registro.md#catalogo-ripristino).

<a id="c24-04"></a>

## C24-04 · Barriera per ritiri, revoche e dati derivati

[Consolidamento · Registro indipendente, formati e chiusura del rischio](riapertura.md#registro)

**Preesistente.** Il [runbook](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/operations/postgres-recovery-runbook.md#L180-L236) prevede una preparazione indipendente, modifica canonica, riscontro e chiusura. Lo [schema v1](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/infra/local/postgres/recovery/recovery-suppression-record-v1.schema.json#L12-L33) copre specifiche facce dello stato temporale. Non allargare informalmente il significato di un record v1.

**Estensione proposta.** Definire famiglie distinte per ritiro di fonte o frammento, interruzione di incarico, revoca di conferma o delega, disconnessione di account e cancellazione di soggetto. Ogni famiglia ha un interprete responsabile e un ambito risolvibile anche quando l’oggetto non è più presente. La registrazione indica operazione, soggetto opaco e perimetro, versione interessata, limite di validità, sequenza del registro, fase e versione del formato. Nessuna motivazione libera. Anche identificatori pseudonimi richiedono protezione e una durata giustificata.

| Evidenza indipendente | Stato ripristinato | Trattamento |
|---|---|---|
| Divieto confermato | Dato o potere nuovamente presente | Prima chiudere ogni proiezione, poi applicare la soppressione mediante il proprietario e leggere da una transazione separata. |
| Divieto confermato | Oggetto assente | Preservare l’interdizione di reimportazione e controllare discendenti, cache e processi già preparati. |
| Sola preparazione | Qualunque | Interdire l’ambito, accertare commit o annullamento autorevole. Vietato dichiarare avvenuta la cancellazione sulla sola preparazione. |
| Registro incompleto, formato ignoto, duplicato anomalo o conflitto | Qualunque | Bloccare l’ambito coperto dal dubbio. Non applicare “vince l’ultima data”. |
| Concessione successiva | Vecchia autorizzazione | Riabilitare solo in presenza di prova corrente per la specifica capacità. Nessun recupero automatico di dati già cancellati. |

**Sequenza durante un guasto.** Il blocco d’uso è immediato ove possibile. Un’interdizione preparata ma non conclusa resta sospensiva. Se manca il supporto indipendente, conservare il blocco locale e comunicare soltanto la fase verificata. Qualora anche il blocco puntuale sia impossibile, chiudere il servizio interessato. La riapertura legge il registro fino a una soglia nota e si aggancia al flusso successivo senza lacune. Una revoca fra scansione e apertura deve dominare l’apertura. Occorre un punto di serializzazione verificabile o mantenere il blocco.

**Versione della conoscenza personale.** Al termine dell’attesa esterna ricontrollare con [K12](../../personal-knowledge/46-personal-knowledge-lld/01-contratti.md) l’intestazione e l’impronta sulla copia sotto blocco del titolare, anche quando il contenuto è invariato. Un ritiro sanitario deve superare la validazione della scelta originaria. [Prove in quarantena](../../../workstreams/44-implementation-plan/registro.md#riscontro-generazione-personale).

**Chiusura delle derivazioni.** Dal riferimento ritirato seguire contesti materializzati, estratti, indici testuali e vettoriali, memorie, aggregati di apprendimento, spiegazioni, proposte e notifiche. Se la provenienza è incompleta ricostruire l’intera partizione da fonti ammesse. Un oggetto adottato con titolo proprio conserva i fatti operativi legittimi eliminando i collegamenti rivelatori. La durata del registro copre ogni copia tuttora ripristinabile e la sua propagazione. Se la protezione scade prima, ritirare la copia o impedirne la riapertura in quel perimetro.

**Incarichi privati.** La [riammissione](../../../../apps/backend/src/dante/modules/watches/resumption.py) accetta soltanto un perimetro di cui il titolare abbia già verificato la continuità. Alla storia, epoca e generazione collega il flusso di protezione, la sequenza, l’identità del segmento e le preparazioni ancora aperte. L’host garantisce la serializzazione, la continuità del flusso e l’esclusione del primario precedente. Una lacuna, una preparazione irrisolta o una protezione più breve della recuperabilità delle copie sospende l’uso. Se la testa cambia dopo la scansione, anche durante una lettura, occorre una nuova valutazione. Una riconnessione da sola non riabilita il lettore.

**Chat ritirata.** Confrontare in una transazione distinta il [controllo di soppressione](../../../../apps/backend/src/dante/modules/chat/restore.py) con il ritiro confermato fuori dalla copia. Devono coincidere account, persona, identità interna e client della chat e revisione. Verificare anche la rimozione dei testi interrogabili, degli estratti, dello stato di presentazione, delle origini e dei lavori dipendenti. La ricerca e le sintesi attuali leggono le righe canoniche. Un eventuale indice autonomo richiederebbe una verifica separata. In assenza di prova mantenere chiuso l’ambito, anche se il recupero fisico ha raggiunto il punto richiesto. Resta valida D1 per i fatti personali già autonomi.

<a id="c24-05"></a>

## C24-05 · Uscite e debito economico oltre il punto di recupero

Per un’operazione già accettata ma non conclusa distinguere [PendingRemote e Uncertain](raccordi.md#uscite). In caso di recupero su una versione differente applicare [l’ordine H24, H26, H16](raccordi.md#ripresa). Una richiesta di annullamento non cancella la necessità di verificare l’esito originario.

L’outbox transazionale copre il rapporto fra dato e obbligo nella stessa storia. Quando si perde anche quella storia occorre confrontare l’unione delle identità presenti nella copia, nelle prove successive indipendenti e nei riscontri esterni. Esaminare soltanto la coda ripristinata perderebbe i tentativi nati dopo la copia.

**Protocollo per un’uscita a rischio.** Conservare l’obbligo canonico di H16. Prima della prima possibile trasmissione proteggere fuori dal perimetro di perdita l’identità stabile di effetto e tentativo, destinazione opaca, finestra, riferimento della chiave, tetto economico applicabile e stato “può essere partito”. Alternativa ammessa solo con inventario equivalente esaustivo e consultabile. Riaccertare generazione, diritto, arresto, scadenza, payload vincolato e disponibilità del costo immediatamente prima dell’invio. Registrare riscontro o incertezza. Una caduta fra protezione e invio può introdurre un falso sospetto. Accettiamo la sospensione al posto di un doppio effetto. La prova esterna non contiene un ordine eseguibile.

| Cosa si sa | Decisione consentita | Condizione che vieta il seguito |
|---|---|---|
| Mai inviato con prova completa | Riprendere il medesimo obbligo dopo le verifiche correnti | Intento, mandato, base o finestra non ricostruiti. |
| Possibile invio | Cercare riscontro sullo stesso account, effetto e versione. Tenere impegnata l’esposizione | Timeout, semplice assenza dal primo elenco, chiave scaduta o tentativo non identificabile. |
| Ricevuto dal terzo | Registrare il livello provato, verificare gli ulteriori passaggi separatamente | Una presa in carico non prova visualizzazione, esecuzione o prezzo finale. |
| Mancato effetto dimostrato | Riprovare solo se storia completa, esito ripetibile, medesima intenzione valida e politica H16–18 favorevole | Chiave cambiata, base mutata o ordine nel frattempo arrestato. |
| Fattura tardiva anche senza lavoro locale | Legare la voce verificata al tentativo o mantenerla sospesa e deduplicata nel registro economico | Nessuna riapertura della chat, ripetizione del lavoro o compensazione automatica della lezione. |

Per profili a tetto condiviso ricostruire consumo confermato più massima esposizione residua per tentativo distinto. Se il tetto di un tentativo è irrecuperabile, chiudere le nuove uscite a rischio sul budget coinvolto. Una voce tardiva sostituisce la relativa riserva secondo H22. Vietato sommarle due volte. In caso di discordanza conservare entrambe le prove, bloccare la liquidazione contestata e rendere esplicita la differenza.

**Procedura Home per la copia ripristinata.** La [revisione 243](../../../database/README.md#shared-home-budget-recovery) introduce un controllo di progetto. Una copia può riportarlo aperto. Tenere il progetto escluso dal traffico, impedire il riavvio dei vecchi processi e completare la migrazione prima di accedere alla copia. L’operatore usa una sessione privilegiata separata. Il ruolo applicativo può soltanto leggere il controllo.

1. Registrare e confermare in una transazione propria `isolate` con riferimento nuovo e generazione attesa. Conservare il riferimento e la generazione risultante. Ammissione a pagamento, primo invio e revisioni verificano il controllo sotto lo stesso lock del saldo. Un controllo assente blocca le nuove uscite.
2. Acquisire separatamente la storia completa di progetto dal [registro indipendente](riapertura.md#registro). L’operatore verifica provenienza, copertura e arresto dei processi precedenti prima di formare l’attestazione, legata a generazione, riferimento, impronta e termine. Nessun input utente o valore della copia può costituire questa attestazione.
3. [Confrontare](../../../../apps/backend/src/dante/modules/chat/charge_recovery.py) con `reconcile_copy`. Il resoconto distingue tentativi mancanti, pendenti e contestati. Una rettifica estende la catena. Divergenza, prova scaduta o storia incompleta lasciano chiusa l’uscita. Il confronto non ripara righe né ripete comandi.
4. Dopo il riallineamento richiedere una nuova verifica con approvazione esplicita e `release=True`. Occorrono proiezioni coincidenti senza lavoro attivo, prenotazioni, pendenze, contestazioni o tentativi illeggibili. L’impronta interna `home-charges:v4:usd_nano` vincola il riferimento opaco a politica, rotta, modello e tariffa. Include anche lo storico ordinato delle [quote Home](22-risorse.md#c22-05), le condizioni effettive del turno e dei singoli tentativi, gli istanti UTC e i contatori tecnici. La componente `home-quotas:v2` include per singolo tentativo ingresso, uscita, lettura e scrittura della cache e ragionamento. Distinguere il valore mancante dallo zero osservato. Ricalcolare il riscontro anche sulla fonte indipendente e non riusare attestazioni v3. Due saldi identici con finestre o consumi diversi impediscono la riapertura. Acquisire una nuova attestazione indipendente per questa versione, anche per dati migrati. Per ogni tentativo nell’inventario indipendente, anche assente dalla copia o già saldato, controllare che il catalogo storico locale riconosca il riferimento e lo stesso massimale. Un riferimento sconosciuto resta in `unreadable` e impedisce la riapertura del progetto a pagamento. Non dedurre la tariffa dalla fattura. [Verifica su due basi](../../../workstreams/44-implementation-plan/registro.md#ripresa-quote). Ricontrollare la validità dopo la scrittura prima del commit. La [prova interna](../../../workstreams/44-implementation-plan/registro.md#ripresa-costi) usa un’autorità di prova. Restano separati la custodia fuori host e il ripristino operativo.

<a id="c24-06"></a>

## C24-06 · Fonti esterne, client e cache

- Riconfermare identità, concessione, collezione, filtri e versione del contratto prima di usare un cursore. Un token revocato non si “ripara” mediante credenziali recuperate dalla copia.
- Se il cursore non è più valido, separare proiezione esterna e fatti adottati. Ricostruire la prima in una generazione nuova. Per Calendar gestire il 410 del protocollo di sincronizzazione sul solo perimetro interessato. Per Graph seguire i collegamenti opachi e gestire cambi ripetuti, ordine e ritardi. Non convertire una pagina parziale in cancellazioni.
- Applicare i ritiri anche alla ricostruzione. Pubblicare la nuova generazione solo dopo copertura verificata, controllo delle autorizzazioni correnti e passaggio senza perdita delle variazioni concorrenti. Documentare freschezza e limiti. Se il terzo non offre una prenotazione atomica, una sincronizzazione completa non la crea.
- Invalidare sessioni e cache della vecchia generazione. Il client riconnesso scarica una base nuova. Un vecchio comando offline è una richiesta da rivalutare separatamente, mai una seconda conferma automatica. Una vecchia notifica già consegnata può essere fuori dal controllo di Dante. Il collegamento riapre una vista autorizzata oggi.

**Copia del calendario dopo il passaggio di servizio.** Verificare la [generazione della copia](19-persistenza.md#c19-07) anche quando connessione e identificativo della concessione restano uguali. Scartare pagine e cursori incompatibili. Una pagina in volo della vecchia esecuzione non può completare il nuovo caricamento. Se il tempo autorizzato precede la prima registrazione, bloccare la ripresa. Per una vista successiva all'istante ammesso, richiedere una nuova fotografia.

**Cambio di profilo.** Una copia con profilo assente o diverso non consente il riuso della posizione, nemmeno se versione nominale e titolare sono invariati. [Ricostruire dalla prima pagina](17-connettori.md#c17-03). Verificare anche la base della modifica prima di ammetterla. Il giornale degli effetti è indipendente.

**Confine locale.** Il [traduttore](../../../../apps/backend/src/dante/modules/intelligence/ports/connector.py) riconosce 410 soltanto se l’adattatore attesta l’invalidità del token per una lettura incrementale. La [sincronizzazione](../../../../apps/backend/src/dante/modules/integrations/synchronization.py) convalida anche le pagine già costruite dall’adattatore. Una catena malformata decade sotto la sua presa. Una pagina parziale lascia in sospeso la ricostruzione. Per gli incarichi privati una vecchia conferma non migra di storia. Il riuso dello stesso riferimento non produce una nuova conferma. [Evidenza locale](../../../workstreams/44-implementation-plan/registro.md#ripresa-controllata).

**Accesso dopo il passaggio.** Prima del riuso confrontare anche storia, epoca e generazione di esercizio della presa. Al cambio di generazione interdire sia il materiale disponibile sia il controllo di una rotazione incerta precedente. Il ritiro locale può precedere una nuova connessione autorizzata. [Prove sul connettore](../../../workstreams/44-implementation-plan/registro.md#ciclo-letture). Questo controllo locale da solo non isola il vecchio nodo dalla rete.

**Riconnessione del client web.** Per i comandi di [Notifiche](../../../../apps/web/src/app-shell/ui/notifications.tsx) e [Suggerimenti](../../../../apps/web/src/features/home/ui/orientation/suggestions.tsx) eseguire un solo tentativo al gesto. Disabilitare anche l’attesa automatica della rete prima del primo invio. Alla riconnessione è consentito aggiornare la vista autorizzata. La [prova del client](../../../workstreams/44-implementation-plan/registro.md#superfici-private) non attesta la revoca della generazione precedente su dispositivi o nodi esterni.

<a id="c24-07"></a>

## C24-07 · Ordine di riapertura e pressione sull’arretrato

Prima di riprendere una [catena sospesa](cicli-automazioni.md#esercizio) riconciliare causa, ricevute, conseguenze e saldi. Isolare i rami con storia insufficiente. Non trasformare il recupero dell’arretrato in una nuova serie di iniziative.

Ogni passaggio produce una decisione per capacità con prove, generazione, limite di validità e autorità responsabile. L’apertura è una concessione revocabile. Qualunque regressione richiude i soli dipendenti dimostrabilmente isolati, altrimenti il perimetro superiore.

| Fase | Verifica positiva necessaria | Cosa resta interdetto |
|---|---|---|
| Isolata | Autorità unica, copie e software compatibili | Tutto il traffico utente interessato. |
| Protetta | Identità e ritiri verificati, segreti e ambiti validi, nuovo blocco immediatamente efficace | Contenuti non ricostruiti o protetti solo parzialmente. |
| Leggibile | Versioni, provenienza e completezza sufficienti per quella vista | Comandi, conclusioni su lacune e invii. |
| Nativa | Invarianti del proprietario, ricevute, concorrenza e copertura delle modifiche dimostrate | Worker e integrazioni il cui esito è ancora incerto. |
| Conciliazione controllata | Accesso di sola verifica per account ammessi, limiti e risorse protetti | Invii ordinari, repliche di callback, proattività. |
| Operativa per capacità | Tentativi classificati, limiti ripristinati, scadenze rivalutate, canale e versione qualificati | Singole operazioni sospese con vincolo verificabile contro la ripetizione. |

Una lettura esterna necessaria a stabilire la base può precedere la riapertura nativa come intervento isolato e autorizzato. La tabella esprime prerequisiti per l’uso ordinario. La validità di un ambito non si propaga per analogia agli altri.

**Coda di ritorno.** Trattare prima arresti, ritiri e verifiche di possibili danni. Scartare proposte obsolete, raggruppare lavori derivati sostituiti, riesaminare avvisi scaduti e conservare gli obblighi ancora dovuti. Riservare capacità alle richieste nuove e alle riconciliazioni. Con arretrato B omogeneo, arrivi λ e capacità effettiva μ nella stessa unità, il tempo ideale di svuotamento è B/(μ−λ) solo se μ supera λ. A 600 elementi, 5 arrivi e 7 chiusure al minuto sono 300 minuti teorici. Un avviso utile per altri dieci minuti richiede valutazione immediata di fattibilità, senza cambiare canale. Esempio aritmetico, nessuna misura di Dante.

**Misura per il monitoraggio privato.** Alla riapertura distinguere l’istante di disponibilità del database da quello del primo esecutore riammesso. Per ciascun incarico attivo contare al massimo il primo controllo dovuto e riprendibile. Contare a parte le finestre già scadute. Il calcolo di svuotamento usa la capacità ordinaria residua dopo le riserve di controllo. Una presa scaduta non libera il posto fisico di chi potrebbe ancora lavorare.

Per la [ripresa del monitoraggio](../../../../apps/backend/src/dante/modules/watches/resumption.py) separare le finestre scadute, i primi controlli dovuti senza occupazione residua e quelli ancora trattenuti dalla precedente esecuzione. Considerare solo la revisione corrente. Un controllo con presa ancora valida non è arretrato recuperabile. Finché rimangono esecuzioni trattenute senza termine di cessazione dimostrato, non comunicare un tempo finito di smaltimento dell’intero insieme. Dopo la liberazione verificata ripetere la misura.

**Pressione sui monitoraggi privati.** Alla [ripresa](../../../../apps/backend/src/dante/modules/watches/resumption.py) misurare separatamente i controlli scaduti e quelli ancora entro il termine per cui non resta tempo sufficiente con i [limiti dichiarati](21-capacita.md#c21-03). In presenza di lavoro tardivo o capacità trattenuta non indicare un tempo finito di smaltimento. I controlli ancora utili restano candidabili.

**Ripresa dopo contesa.** Una [posizione di attesa](21-capacita.md#c21-04) non prova la cessazione di un'esecuzione né concede la facoltà di riprenderla. Nella stessa fotografia PostgreSQL dei controlli dovuti, misurare l'età del più vecchio e il minimo scarto dall'ultima partenza utile, anche negativo. Escludere le esecuzioni trattenute e le finestre scadute. Senza elementi osservabili i due valori sono assenti. Sommare lavoro e chiusura solo per i controlli ancora eseguibili. Il saldo di lavoro è zero a coda utile vuota e ignoto su coda utile senza stima.

**Concessione del lettore ripristinato.** L'autorità indipendente fornisce la [sequenza delle sei decisioni](../../../../apps/backend/src/dante/platform/recovery/reopening.py) per segmento, titolare, persona, storia, epoca, generazione, gruppo e revisione. Richiedere ogni prova, con riferimento alla precedente, in ordine e ancora valida, sia sul campione dell'autorità sia sull'ora del database. Un prerequisito mancante limita anche i dipendenti. Un ciclo non giustifica l'apertura. In assenza di separazione dimostrata vale la fase più restrittiva. All'interruzione riesaminare esplicitamente la protezione prima di riprendere.

**Dipendenze senza separazione.** Una riduzione comune può far scendere una fonte sotto il livello richiesto da un’altra capacità. Scegliere la fase comune massima che non supera le singole concessioni e rispetta ogni prerequisito anche dopo tale riduzione. Per ogni soglia richiesta conservare il limite più severo da applicare se la soglia viene persa. Attraversare le sei soglie in ordine decrescente, senza riesaminare l’intero grafo per ogni riduzione. [Prova su tutte le coppie di fasi](../../../workstreams/44-implementation-plan/registro.md#riapertura-coerente).

**Pressione per risorsa.** Dallo stesso istante di misura raccogliere coorti disgiunte. Un duplicato identico conta una volta. Rifiutare campioni divergenti per la stessa coorte. Per ogni risorsa sommare il lavoro in microsecondi e sottrarre alla capacità al minuto le riserve di controllo, riconciliazione, richieste interattive e arrivi ordinari. Il [tempo minimo teorico](../../../../apps/backend/src/dante/modules/intelligence/application/pressure.py) è il massimo dei rapporti tra lavoro e capacità residua. Se manca un costo o una misura necessaria, la risorsa è satura o restano esecuzioni trattenute o già troppo tardive, lasciare il tempo indeterminato. Mantenere visibili separatamente età, margine e scaduti.

Un piano di rientro autorizzato può aumentare a gradini il tetto ordinario, a partire da zero. Ogni presa ricontrolla il tetto, le occupazioni fisiche e le riserve sul gruppo PostgreSQL. Il trascorrere del tempo da solo non apre una fase. [Evidenze locali](../../../workstreams/44-implementation-plan/registro.md#capacita-futura).

<a id="c24-08"></a>

## C24-08 · Matrice della lezione oc16

| Storia dimostrabile | Esito dell’agenda | Pannello e dialogo |
|---|---|---|
| Riavvio dopo e1, e2 ancora dovuto, fonte ritirata | Conservare la modifica e la serie | Usare solo il mandato autonomo se ancora valido e la ricevuta minima ammessa. |
| Copia dopo e1 ma prima dell’eliminazione della chat | Prima reimporre il ritiro. Confermare la collocazione corrente con il proprietario | La chat resta fuori da viste e ricerca. Riconciliare e2 anche se appare pendente. |
| Copia prima di e1, prova successiva del commit e storia integralmente ricostruibile | Recuperare tramite procedura del proprietario verificando anche le modifiche intervenute. Evitare un nuovo comando di spostamento | Se e2 è già pubblicato, conservare l’identità originaria. Eventuale stato corrente differente spiegato separatamente. |
| Prova del vecchio commit ma storia successiva lacunosa | L’operazione storica è provata. La collocazione presente resta incerta | Nessun avviso di orario corrente. Segnalare ciò che è verificabile e chiedere una nuova scelta soltanto sulla base stabilizzata. |
| Manca e1 e compare solo un costo o una card | Tenere l’ambito in conflitto. Nessuna deduzione di commit | Separare la riconciliazione contabile e quella di consegna. |
| Un altro dispositivo presenta un’approvazione precedente | Rifiutare la base superata | Aggiornare la vista senza riaprire l’invio. |

**Consultazione durante l’isolamento.** Per una storia successiva lacunosa il titolare fornisce al [lettore delle ricevute](../../../../apps/backend/src/dante/modules/chat/move_receipt.py) la prova nativa già verificata indipendentemente. Confrontare account, persona, operazione, proposta, stato materiale risultante, collocazione, eventuale occorrenza e istante del commit. Nella diagnosi della copia l’assenza di riscontro o una discordanza lascia l’esito incerto. Il solo istante divulgabile per lo spostamento provato è quello del commit. Nessun orario corrente, invito a sincronizzare, pulsante di conferma, deposito o apertura di una notifica. Per la consultazione privata in chat [verificare sulla base corrente](../../../../apps/backend/src/dante/modules/chat/history.py) identità e accessibilità del turno anche alla restituzione. Una chat eliminata non torna disponibile. La ricevuta autonoma resta distinta dal testo.

**Riconciliazione economica.** Una fattura può correggere solo il tentativo a cui il titolare contabile sa associarla. Un mancato abbinamento resta da chiarire presso quel titolare. Né la fattura né la successiva correzione forniscono una prova di modifica o di consegna. [Evidenze e limiti](../../../workstreams/44-implementation-plan/registro.md#storia-spostamento).

**Storia completa sulla stessa linea.** Se la copia precede e1, ricostruire dalla catena WAL anche il deposito di e2, la sua eventuale lettura, le ulteriori modifiche e il ritiro. Confrontare l’identità del risultato di ciascun commit con la collocazione corrente riletta. Conservare separatamente identità e stato di lettura della prima notifica. Una copia intermedia con e2 pendente resta isolata finché non si riconcilia la storia successiva. [Prova su PostgreSQL temporaneo](../../../workstreams/44-implementation-plan/registro.md#manifesto-ripristino).

**Consegna provata oltre il punto recuperato.** [Confronto del pannello](../../../../apps/backend/src/dante/modules/chat/move_recovery.py) da operatore sulla base isolata, dopo l’esclusione dei produttori. L’origine della storia e l’attestazione della testa finale arrivano separatamente dalla copia. La versione `move-panel-v1` copre titolare, storia, epoca, generazione, identità dell’operazione, impronta delle condizioni immutabili, stato di consegna, identificatore, pubblicazione e prima apertura. Non è compatibile con l’inventario dei monitoraggi.

L’inventario confronta tutte le ricevute del titolare, comprese quelle prive di avviso. L’operazione mancante richiede prima il recupero nativo. Una ricevuta pendente può raggiungere il solo esito finale attestato. Una già pubblicata può acquisire la prima apertura mancante, conservando identità e istante della pubblicazione. Scarto, scadenza, prima lettura e mancata richiesta non sono reversibili. Rifiutare regressioni e incongruenze. Rivalidare la testa indipendente e il termine dopo i blocchi e dopo la rilettura. La procedura non sposta nulla, non invia l’avviso e non riapre il servizio. [Prove e limiti](../../../workstreams/44-implementation-plan/registro.md#consegna-oltre-copia).

<a id="c24-09"></a>

## C24-09 · Chiusura, responsabilità e misura

Il responsabile operativo attesta punto effettivo, isolamento, copertura temporale e rischi residui. Ciascun proprietario attesta integrità e capacità riapribili. L’autorità di accesso verifica ritiri e generazione corrente. L’operatore può sospendere o restringere, non creare una delega per conto dell’utente.

Registrare separatamente inizio stimato dell’impatto, rilevazione, contenimento, ultimo punto integro, prima lettura affidabile, prima scrittura verificata, riapertura delle uscite e fine della riconciliazione. Riportare lacuna massima possibile e numero di operazioni accertate come perse o ancora ignote. La differenza fra due orologi non è da sola un conteggio di dati persi. Se l’inizio è incerto pubblicare l’intervallo.

Per qualificare una configurazione servirà un recupero isolato sulla stessa catena di migrazioni e stesse classi di volume e dipendenze, con revoca post-copia, vecchio worker, invio dubbio e riscontro indipendente per famiglia. [CP07](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/infra/local/postgres/recovery/cp07-whole-recovery-rehearsal.sh#L9-L10) e [CP08](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/infra/local/postgres/recovery/cp08-email-application-reopen-rehearsal.sh#L9-L10) forniscono precedenti distinti. Non trasferire i loro esiti alle nuove revisioni. Un episodio può uscire dall’emergenza con singoli effetti esplicitamente isolati, responsabile e prossima revisione assegnati. Non dichiarare riconciliazione completa finché restano ignoti.

**Misura per singola capacità.** Il [rapporto interno](../../../../apps/backend/src/dante/platform/recovery/incident.py) associa le osservazioni del responsabile al punto esatto del [manifesto](../../../../apps/backend/src/dante/platform/recovery/restore_manifest.py). Un punto diverso o un replay incompleto non attesta la disponibilità del database. La promozione può precedere il contenimento. La prima lettura ordinaria richiede entrambi. La prima scrittura, la riapertura delle uscite e la fine della riconciliazione conservano i propri istanti. Esprimere ogni durata rispetto a entrambi gli estremi dell’inizio stimato, su istanti UTC. Uno stadio non osservato resta sconosciuto.

Per la lacuna temporale massima confrontare l’estremo più tardo dell’impatto con il punto integro più antico fra le fonti richieste. Se manca una fonte, lasciare la misura indeterminata. Mantenere separati i riferimenti opachi delle perdite accertate e degli esiti ignoti. Con inventario incompleto i conteggi sono minimi accertati. Rifiutare la chiusura con esiti ignoti, fonti mancanti, dipendenze bloccate o inventario incompleto. Nessun punto integro usato come prova può essere successivo alla chiusura attestata. Confrontare anche le fonti che non determinano la lacuna massima. La misura resta diagnostica. Attestazioni, custodia, assegnazione delle responsabilità e concessione operativa rimangono in capo ai rispettivi titolari.

**Valutazione per capacità.** Il [controllo interno](../../../../apps/backend/src/dante/platform/recovery/handover.py) confronta episodio, bersaglio, punto di recupero, fonti e responsabilità con un inventario indipendente dell’operatore. Il rapporto privato conserva le posizioni temporali di tutte le fonti e gli insiemi distinti di perdite accertate ed esiti incerti. I conteggi derivano dagli insiemi. Non inoltrare i riferimenti alla telemetria.

Fornire solo attestazioni attuali già autenticate, una per ciascun responsabile previsto e per ciascun compito. Il responsabile operativo attesta punto, isolamento, copertura e rischi, i proprietari l’integrità delle capacità, l’autorità di accesso la verifica di ritiri e generazione. Verificare che ogni attestazione copra lo stesso rapporto e le stesse assegnazioni, e che segua tutte le osservazioni usate. Cambiare anche una sola fonte o operazione a saldi invariati richiede un nuovo riscontro.

- `BLOCKED` mantiene l’emergenza per prove mancanti, revocate, scadute o discordanti. Vale anche se è ripartito soltanto PostgreSQL.
- `SUPERVISED` distingue gli effetti ancora incerti. Ognuno ha una prova di isolamento, un responsabile e una revisione futura. Alla scadenza riesaminare il caso.
- `RECONCILED` richiede la fine della riconciliazione verificata e nessun esito ignoto. Restano visibili le perdite accertate.

Nessuno dei tre esiti autorizza autonomamente scritture, invii o riattivazioni. [Prove del candidato e limite operativo](../../../workstreams/44-implementation-plan/registro.md#esiti-da-rivedere).
