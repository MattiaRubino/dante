# 46.1 · Contratti logici per la conoscenza personale

[Indice](README.md) · [Persistenza](02-postgresql.md) · [Accettazione](03-accettazione.md)

Proposta di specifica. K01–K12 identificano obblighi per la revisione, non endpoint già disponibili. I nomi logici indicano dati che devono poter essere ricostruiti, senza imporre che viaggino insieme o che vengano duplicati. I riferimenti interni non passano automaticamente al client o al modello.

## K01 · Identità e ammissione

Il server deriva dalla sessione principal, account, persona collegata, ambiente e autorizzazioni. Verifica proprietario, oggetto e compartimento nella stessa lettura. Il chiamante seleziona un caso d’uso previsto, mai uno scopo arbitrario capace di aumentare l’accesso. Una frase su un altro soggetto non entra nel profilo personale. Una risorsa altrui e una inesistente producono la stessa risposta pubblica priva di metadati.

Le [letture interne collegate](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) verificano sessione, account, persona e generazione prima della fonte. Durante il calcolo il titolare può ancora uscire. Controllare nuovamente la sessione prima della consegna e trattenere il blocco finale fino al termine della transazione. Una rettifica della fonte richiede anche il controllo della sua versione.

L’ammissione considera in ordine funzione disponibile, autorizzazione al trattamento, famiglia consentita, modalità del turno, soggetto, ruolo linguistico, precisione, utilità, validità e controllo richiesto. Rifiutare prima del trattamento interessato quando manca un prerequisito. Se manca soltanto la facoltà di conservazione, un eventuale uso transitorio deve avere titolo autonomo. Nessun recupero retroattivo alla riattivazione.

## K02 · Busta della fonte

Per le [misure incrociate](../../../workstreams/44-implementation-plan/registro.md#versioni-incrociate) collegare la decisione al destinatario personale, alla base Temporal e alle versioni native ammesse. Fra registrazioni, osservazione e valutazione non scambiare gli identificativi. Se si impiegano parti di un produttore esterno, richiedere la politica e lo stesso inventario di righe e revisioni che il produttore ha effettivamente letto. Al momento della consegna il produttore deve confermare ancora tale base. L’autorizzazione congiunta da sola non prova la validità dei singoli ingressi.

Per le [preferenze verificabili](../../../workstreams/44-implementation-plan/registro.md#preferenze-verificabili) ricostruire sul testo autorizzato la sequenza dei segmenti con identificatore, posizione e revisione. Ripetere la verifica nel proprietario del dato. Per spiegare un valore portare fino al consumo il riferimento tipizzato, lo stato della serie quando applicabile, il turno, la sessione, la persona, il fuso e la versione della sola dimensione interessata. Il riferimento alla prova non conferisce accesso.

Per le [proiezioni di Home](../../../workstreams/44-implementation-plan/registro.md#regia-eccezioni) ricostruire la segmentazione dal turno diretto prima dell’esposizione. Confrontare anche il contenuto effettivo della vista mascherata prima della consegna. L’identificatore prodotto dall’interprete ha valore solo nella risposta. Associare ogni gruppo alla fonte originale attraverso posizione, ruolo e riferimento esatto. Una permutazione coerente delle etichette locali conserva il significato, un cambio di gruppo lo invalida.

Per gli [orari abituali](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) ricavare tipo e condizioni dal turno diretto. Verificare identità, versione, generazione, stato del collegamento facoltativo e permesso per la lettura congiunta delle sole voci necessarie. Ogni richiesta deve restare vincolata al turno, alla sessione e al fuso. Al cambio di un riferimento facoltativo scartare la vecchia proiezione. Una nuova domanda accede ancora al valore personale secondo D1.

All’[ingresso dalla chat](../../../workstreams/44-implementation-plan/registro.md#ammissione-turno) trasportare la fonte ammessa fino alla scrittura. Il confronto include l’istante di accettazione, anche quando il fuso ripete l’ora. Una conversione in UTC conserva l’istante. Cambiare l’occorrenza dell’ora ripetuta lo modifica. La prova della scrittura non introduce un obbligo di conservare la conversazione dopo l’adozione.

Per una configurazione di strumento, vincolare alla decisione la definizione completa del produttore e ricontrollarla prima di ammettere i singoli contributi. Per le interruzioni finali dichiarate dal proprietario, usare la stessa richiesta di lettura, le stesse revisioni delle registrazioni e un permesso con decorrenza e scadenza proprie. Una nuova versione richiede una nuova lettura.

Per un produttore di campi, associare alla base nativa una decisione del proprietario limitata al compito. Legare account, persona, generazione, lavoro, destinatario, scopo, revisione della politica, riferimento della decisione e scadenza. Allegare la classificazione di ogni campo identificato da produttore, versione, colonna, stadio e unità e quella dell’insieme. La decisione segue la misura e il calcolo locale con le rispettive basi. Un confronto di revisioni conserva le due basi distinte. Nessun diritto di conservare i valori oltre il compito o inoltrarli. Per le [integrazioni simulate](../../../workstreams/44-implementation-plan/registro.md#controlli-conoscenza) fornire la decisione dal lato del proprietario, mai nel testo dell’utente.

| Campo logico | Vincolo | Esempio |
|---|---|---|
| owner, subject, scope, family | Derivati e verificati dal server. Famiglia ammessa dal proprietario | Persona corrente, Inglese identificato da riferimento stabile |
| sourceKind, nativeRef, materialRef, schemaVersion | Tipo e revisione esatti. Se il valore muta cambia la base | Osservazione di un obiettivo e stato della valutazione |
| assertedBy, capturedBy, origin, parentRefs | Distinguere autore, trascrittore, origine e trasformazioni | Trascrizione di un risultato raccontato dalla persona |
| nature, dimension, typedValue, unit, precision | Validazione per famiglia. Assenza, sconosciuto, sospeso e cancellato distinti | 200 ore dichiarate con periodo parziale |
| effective, observedAt, recordedAt, acceptedAt, supersededAt | Intervallo o punto, zona e precisione, sequenza di conoscenza | Decorrenza del lunedì confermata sabato |
| purpose, visibility, restrictions, policyVersion | Separare consultazione, personalizzazione, spiegazione, invio e iniziativa | Dato utilizzabile localmente, testo della fonte escluso dall’invio |
| decisionRef, revision, generation | Versione di accettazione e invalidazione, indipendenti dall’identità | Conferma della sola durata |
| retentionClass, withdrawal, dependencies | Distinguere dipendenza necessaria, sostegno alternativo e spiegazione facoltativa | Perdere la chat toglie il rinvio al testo. La dichiarazione già salvata resta una fonte personale |

Riferimenti a fonti non tipizzate, scopi sconosciuti, payload non finiti, duplicati JSON e unità incompatibili sono rifiutati. Un hash del testo non è un identificatore sicuro di indipendenza né una tecnica sufficiente di anonimizzazione.

Per i [contributi della chat](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) la base di lavoro lega persona, account, generazione, operazione, conversazione, turno, richiesta, revisione, istante accettato, lingua e zona. Ricostruire gli intervalli sul testo della parte autorizzata. Confrontare riferimenti, posizioni, modalità e revisione. Mantenere separati i controlli sulla testa del ramo e sul soggetto risolto dal proprietario. Per le misure native ricavare identità, stadio e uso massimo dalla fonte verificata.

Per le quantità dichiarate legare la lettura alla richiesta, al ramo, alla revisione, all’istante UTC, al fuso, alla lingua, al tipo di dichiarazione, all’atto e alle posizioni dei ruoli originali. Confrontare anche il contenuto esatto tramite impronta transitoria, senza registrarla nei log né usarla come permesso. La stessa quantità alle stesse posizioni può riguardare un’altra data o azione. Conservare separatamente il riferimento nativo dell’osservazione, l’obiettivo e la valutazione. Una conferma riguarda la coppia esatta di letture nello stesso perimetro. Il titolare la ricontrolla al calcolo e prima del rilascio. Se manca all’ingresso, la dichiarazione resta irrisolta e la misura indipendente può ancora valere. Se viene meno durante il calcolo, scartare il risultato composto. Per le durate ricontrollare il produttore anche dopo aver raccolto le righe e quando si consuma il valore.

<a id="k03"></a>

## K03 · Proposta e scrittura

Il proprietario accetta soltanto un comando tipizzato. L’estrattore identifica segmenti di una versione del testo e possibili relazioni tra clausole. Il server riconvalida riferimenti, ordine, negazioni, soggetto, provenienza e compatibilità. Una risposta del modello che contiene «confermato» non costituisce un gesto dell’utente.

**Dichiarazione diretta.** Per una preferenza esplicita, il turno stesso può essere la fonte e l’atto di adozione. Sotto il controllo del proprietario verificare la testa del ramo, la sessione, la versione della persona, il bersaglio univoco e la corrispondenza esatta dei campi al testo. Scrittura, ricevuta tecnica e collegamento esplicativo condividono la transazione. La ricevuta identifica la singola operazione anche dopo una correzione. Nessuna conferma sintetica. Una vecchia proposta ancora valida mantiene il legame con il successivo turno di decisione. Entrambe le prove devono appartenere al campo e alla versione esatti. Il ritiro della fonte lascia il dato personale ammesso secondo D1.

| Operazione logica | Richiede | Esito |
|---|---|---|
| Registra dichiarazione personale | Famiglia ammessa, fonte primaria valida nella linea attiva al salvataggio, controllo corrente | Scrittura tipizzata presso il proprietario e ricevuta. La chat resta origine esplicativa facoltativa. Nessuna voce se l’ammissione fallisce |
| Aggiungi osservazione | Identificatore di rilevazione, data e precisione, metodo, unità e soggetto | Nuovo episodio anche se il valore coincide con ieri |
| Rettifica | Riferimento allo stato errato, versione attesa, contenuto rettificato e intervallo interessato | Nuova versione della stessa informazione e ricalcolo dei dipendenti |
| Varia da data | Chiave della dimensione, decorrenza civile risolta, ambito e conferma ove prevista | Nuovo segmento. Campi omessi invariati |
| Adotta | Proposta ancora valida, destinatario, differenza mostrata e gesto associato | Regola autonoma con supporto separato. Nessun effetto Temporal implicito |
| Maschera, termina, rimuovi eccezione | Stato visualizzato, livello, dimensione e termine se richiesto | Maschera senza eredità, chiusura o ritorno alla base rispettivamente |
| Rifiuta deduzione, blocca famiglia, ritira fonte, dimentica | Bersaglio esatto ed eventuale conferma distruttiva | Disposizione semantica, interdizione futura e pulizia selettiva secondo K09 |

Modifiche dipendenti presentate insieme hanno un unico esito atomico presso il proprietario. Se la seconda clausola cambia il senso della prima, un’ambiguità blocca entrambe. Azioni di più proprietari richiedono esiti separati e visibili, salvo un protocollo atomico già qualificato. Un fallback non amplia il mandato.

<a id="lettura-scopo"></a>

## K04 · Lettura per scopo

Per [misure, proiezioni e calcoli](../../../workstreams/44-implementation-plan/registro.md#controlli-conoscenza) richiedere uguaglianza fra campi necessari e autorizzati. Nella formula verificare prima l’intera dipendenza, poi ciascun ingresso e il risultato. L’ora limite è esclusa anche se raggiunta durante il controllo finale. Il riscontro del proprietario deve essere esplicitamente positivo per quella decisione e la versione della fonte. Le letture di un singolo campo non ereditano automaticamente un permesso congiunto.

Nelle [impostazioni dei suggerimenti](../../../workstreams/44-implementation-plan/registro.md#attivazione-personale) verificare la dipendenza dalla conoscenza personale anche al salvataggio, sia per la prima attivazione sia per la modifica delle origini. Un catalogo personale richiede la generazione corrente della persona e l’assenza di pausa. Svolgere il controllo prima di scrivere il permesso, senza leggere i contenuti del catalogo. La disattivazione resta possibile.

Nella [lettura facoltativa](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) controllare la persona, la pausa e la generazione insieme ai campi letti, anche se la sessione possiede già una versione del profilo. La pausa mai impostata consente la lettura ordinaria. Un orario escluso rende inapplicabile la preferenza di quella fascia senza rimuovere la durata indipendente. Durante la pausa il pianificatore continua a rispettare le esclusioni esplicite. Un confronto facoltativo non deve mostrare né preferenze né esclusioni. Per una proposta chiedere soltanto le dimensioni ancora libere.

Ingresso interno minimo — caso d’uso, bersaglio, dimensioni richieste, intervallo di applicazione T, eventuale tempo di conoscenza K, zona, destinatario, esclusioni del turno e limite di lavoro. Il server associa la revisione delle politiche, il ramo necessario e la versione della vista ove pertinente.

1. Determinare prima i controlli necessari. Separare le preferenze facoltative dai vincoli indispensabili al compito. Se un controllo indispensabile non può essere eseguito, fornire solo un risultato ridotto esplicitamente qualificato.
2. Autorizzare prima di contare, cercare, ordinare o creare snippet. Vietare deduzioni equivalenti già rifiutate anche su input in altra lingua.
3. Raccogliere stati ammissibili a K e validi per T. Controllare la visibilità attuale della risorsa effettivamente usata. Per una dichiarazione salvata leggere la revisione personale anche senza chat sorgente. Per mostrare il testo originario richiedere separatamente un ramo accessibile.
   Per il titolo di origine di un orario e la disponibilità della fonte di una preferenza verificare separatamente il ramo corrente. Una chat archiviata, una fonte occupata o un turno eliminato lungo il percorso rendono indisponibile la spiegazione interessata. Alla riapertura o al rilascio del blocco ricontrollare la catena. Se la decisione richiedeva due turni, verificare sia la proposta sia l’assenso effettivo. Una dichiarazione diretta può assolvere entrambi i ruoli. Questi controlli non modificano valore, revisione o validità della voce adottata.
4. Includere rettifiche, termini, revoche e controprove nello stesso gruppo. Se manca una pagina essenziale, non promuovere il gruppo incompleto.
5. Risolvere per singola dimensione. Una condizione più specifica prevale solo se la famiglia definisce la relazione. Due condizioni non ordinate in conflitto producono disaccordo.
6. Ridurre al minimo la risposta. Al pianificatore consegnare valori ammessi, limiti e validità. Alla superficie personale aggiungere provenienza consultabile. Al modello solo la forma autorizzata per quella destinazione.
7. Ricontrollare la base prima di inviare, pubblicare, confermare o avviare un seguito. Un cambio rilevante invalida il risultato già calcolato. Se il destinatario ha già ricevuto il dato non promettere un richiamo impossibile. Applicare gestione incidente e obblighi di ritiro previsti.

| Esito interno | Significato | Risposta del consumatore |
|---|---|---|
| APPLICABLE | Fonte e copertura valide per il compito | Usa solo il valore o il limite richiesto |
| HISTORICAL | Valore pertinente soltanto al passato | Rispondi a domanda storica, escludi dall’azione attuale |
| UNKNOWN | Termine, copertura, fonte o condizione incerti | Richiedi il minimo chiarimento utile oppure astieniti |
| CONFLICT | Interpretazioni ammissibili incompatibili | Chiarisci la dimensione decisiva, preserva i limiti |
| RESTRICTED | Scopo o destinatario escluso | Risposta neutra, senza presenza, conteggio o motivo riservato |
| STALE | Revisione, vista o autorizzazione cambiata | Rilettura consentita entro budget, altrimenti nuova proposta |
| UNAVAILABLE | Lock, indisponibilità o pagina incompleta | Nessun aggiornamento negativo o azzeramento. Non presentare una cache come attuale |

## K05 · Tempo e sovrapposizioni

Per versioni accettate selezionare quelle con accettazione ≤ K e superamento assente o successivo a K. Ordinare i pari istante per revisione monotona del proprietario, senza usare l’ordine casuale degli UUID. Per un intervallo noto [a,b) e proposta [s,e) verificare tre predicati distinti.

- Inizio preferito — a ≤ s < b.
- Occupazione vietata — s < b ed e > a. Un minuto basta.
- Copertura totale — a ≤ s ed e ≤ b.

Un termine ignoto non si converte meccanicamente in infinito. Registrare modalità puntuale, delimitata, continuativa dichiarata, intermittente o fine ignota. Gli stati intermittenti richiedono episodi o regola esplicita più eccezioni. Se manca una regola, non interpolare. Per una settimana usare confini locali nel fuso salvato. Un’ora inesistente o ambigua richiede risoluzione esplicita secondo Temporal. Conservare il bersaglio risolto prima della conferma. Un replay dopo mezzanotte non ricalcola «domani».

## K06 · Prove e indipendenza

Nel [lettore delle dipendenze](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) solo una radice originale con episodio e dimensione attestati può fornire un’osservazione indipendente. La validità della prova da sola non basta. Prima verificare tutti i requisiti di ciascuna alternativa, poi visitare una sola volta le dipendenze comuni alle alternative superstiti. Nessun identificativo è ricavato da un titolo o dal valore.

Una conclusione può avere più gruppi alternativi. Tutti i riferimenti necessari dentro un gruppo devono restare ammissibili. Almeno un gruppo deve bastare da solo. Esempio — il pranzo comune richiede casa **e** ufficio concordi. Togliendo casa cade la deduzione. Una dichiarazione generale autonoma può invece restare leggibile secondo le proprie condizioni. Una conferma di lettura non crea un secondo gruppo.

Un episodio copiato, tradotto o indicizzato conta una volta. Con indipendenza incerta escluderlo dal conteggio aggiuntivo. Una scelta obbligata, una seconda alternativa mai presentata o un suggerimento dell’assistente non sono segnali indipendenti. Il [criterio di fascia del candidato](../47-personal-knowledge-integration/01-inventario.md) appartiene alla sola fascia di attività.

## K07 · Concorrenza e ripetizione

Per un esito incerto usare la [consultazione della ricevuta](../../../workstreams/44-implementation-plan/registro.md#esito-profilo) in sola lettura. Verificare anche la sessione prima della restituzione. Il percorso ordinario confronta il comando normalizzato, l’origine e la chiave storica. Restituisce la revisione applicata e quella corrente. Per le autorizzazioni salute interrogare solo la decisione ancora corrente, con identici richiesta, base, scopo, versione informativa, scelta e conferma della cancellazione. Una ricevuta assente o incompatibile non dimostra l’annullamento.

Le [ricevute con chiave](../../../database/README.md#private-copy-retirement) legano il formato e la versione della chiave al comando normalizzato. Verificare sempre con il formato originale, anche se la chiave corrente è cambiata. Una versione ignota o non disponibile blocca il riscontro. Per la ripresa trasferire nel flusso attestato solo il riferimento al formato. Preservare separatamente le chiavi. Le autorizzazioni D5 restano soggette alla decisione corrente.

Per i [comandi personali ordinari](../../../workstreams/44-implementation-plan/registro.md#controlli-conoscenza) ordinare le modifiche per ambito e dimensione e ricondurre gli istanti a UTC mantenendo zona civile, origine e coordinate dell’eventuale proposta. La rappresentazione storica resta confrontabile solo per ricevute storiche. Una ricevuta del proprietario dell’identità si verifica entro la sessione autorizzata prima di riaprire la popolazione. Un riscontro identico segnala soltanto che la decisione era già stata applicata. Non attesta che la relazione sia attiva ora. Per il perimetro protetto preservare i vincoli specifici di [D5](02-postgresql.md).

Identità logica della richiesta — account verificato, persona, proprietario e identificatore della richiesta. L’impronta del comando normalizzato lega azione, bersaglio, versione vista, proposta, intervallo già risolto, zona e valori tipizzati. Versionare normalizzazione e chiave dell’impronta. Non registrare il corpo nei log.

1. Validare l’accesso e acquisire nell’ordine già stabilito dal percorso nativo. Evitare di attendere una seconda conversazione sotto il lock del proprietario.
2. Cercare una ricevuta. Stessa chiave e stessa impronta restituiscono l’esito storico minimale, anche se la versione è poi avanzata. Stessa chiave e corpo differente producono conflitto. Un replay dopo ritiro non riproduce valori.
3. Su nuova richiesta verificare revisione attesa, base della proposta, scadenza, fondamento e permessi sotto protezione. Rifiutare la conferma superata anche se il valore visibile è tornato identico.
4. In una transazione scrivere effetto, nuova revisione, ricevuta e invalidazione durevole. Un arresto precedente al commit non lascia esiti parziali. Dopo commit recuperare tramite ricevuta. Nessun invio al provider nella transazione.
5. Pubblicare solo dopo commit. Se la rete cade, rileggere la ricevuta con la stessa richiesta. Un retry tecnico richiede abort certo e nuova verifica dei presupposti.

## K08 · Dipendenze e copie

Ogni derivato riusabile deve conservare riferimenti alle revisioni necessarie e alla politica. Se il proprietario non offre una revisione verificabile, calcolo effimero con rilettura o rinuncia. Le invalidazioni viaggiano con origine, generazione, famiglia e identificatori opachi. Lavorare per chiave idempotente. Il ricalcolo non genera un nuovo episodio, una proposta proattiva o una conferma. A ogni salto si applicano i limiti già progettati in [43](../../ai/43-low-level-design/cicli-automazioni.md).

## K09 · Ritiro

Il [ciclo delle copie](../../../workstreams/44-implementation-plan/registro.md#ciclo-conoscenza) deriva lo stato pendente dalla generazione, dalla pausa e dalla scadenza di ogni riferimento. Riprendere in silenzio anche senza una visita. Il servizio può eliminare la propria preparazione identificata e i riferimenti locali ai pacchetti superati. Non dichiarare rimossa la copia di un’altra istanza o destinazione. Un riscontro esterno deve corrispondere esattamente a persona, copia, destinatario, politica e generazione.

I [lettori e le preparazioni locali](../../../workstreams/44-implementation-plan/registro.md#controlli-conoscenza) rilasciano le righe alla fine della lettura anche se fallisce una pagina, manca l’osservazione nativa o il proprietario nega la consegna. Per un suggerimento invalidare la preparazione alla verifica di impostazioni superate, al riesame negato e alla visita negata. Una verifica fallita non deve eliminare una preparazione successiva di un’altra operazione. La verifica locale alla prima occasione non attesta la pulizia delle altre istanze.

Bloccare subito il riuso nel proprietario e avanzare la generazione. Invalidare risultati in corso, indici, cache, sintesi, stime e suggerimenti dipendenti. Distinguere prova indispensabile, prova alternativa e spiegazione facoltativa. Registrare stato di bonifica per superficie. Se una proiezione non ha provenienza sufficiente, disabilitarla e ricostruirla integralmente. Vietata la sola rimozione dell’estratto visibile.

Il ritiro della chat agisce sul dialogo e sui riferimenti ad esso. Le dichiarazioni già registrate, le loro rettifiche, gli eventi eseguiti e le regole adottate restano indipendenti. Il ritiro della voce personale opera sulla sua identità anche in assenza della chat. [Protocollo D1](02-postgresql.md#d1). La cancellazione dell’intero perimetro personale deve includere anche le adozioni interessate. Una richiesta di soppressione di categoria deve dichiarare esplicitamente le eccezioni preservate. Nuovo consenso o sblocco non ricostruiscono automaticamente il materiale escluso.

## K10 · Spiegazione e diagnosi

Per una nuova sessione proposta su una serie esistente motivare solo su domanda esplicita nella stessa diramazione. Confrontare il primo intervallo idoneo con quello scelto a parità di durata e disponibilità. Attribuire la scelta alla fascia soltanto se cambia l’inizio. Vincolare la prova al turno, alla sessione, alla persona, al fuso, allo stato della serie e alle sole revisioni determinanti. Rivalidare anche nella cronologia. In caso di perdita della base non sostituirla con le preferenze correnti e non riproporre un motivo superato.

Per la domanda successiva sulla durata o sulla fascia, usare esclusivamente il campo effettivo che ha determinato la risposta. Una durata esplicita nella domanda esclude l’attribuzione alla preferenza anche a parità di valore. Nella proposta usare l’inizio proposto come istante di efficacia. Nella consultazione corrente rileggere il campo applicabile ora. Un valore richiesto diverso da quello dimostrabile, la perdita di accesso o una revisione determinante diversa rendono il motivo indisponibile. La sola correzione di un altro campo non lo invalida. Nella spiegazione breve omettere la regola di base se è stata usata l’eccezione. Conservare il dettaglio nel Profilo. [Evidenza](../../../workstreams/44-implementation-plan/registro.md#preferenze-verificabili).

Per un orario abituale citare solo l’orario pertinente e le condizioni applicabili. Un’ora diversa nella domanda, un conflitto fra due condizioni o una rettifica della base impediscono la spiegazione. Una modifica estranea non rimuove la motivazione. Per le [riletture alla consegna](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) la metrica `dante.personal.explanation.duration` aggrega conteggio e ritardo per famiglia e verifica della versione. Escludere identificatori di traccia, generazioni individuali, dettagli sanitari, titoli, orari e testo. L’assenza di telemetria lascia invariati i controlli.

Restituire alla persona il valore consentito, la natura della fonte, la data, l’uso determinante e il controllo disponibile. Esempio — «Ho proposto martedì mattina perché la tua preferenza di questa settimana vale fino a lunedì prossimo. La durata resta 45 minuti». Rendere il motivo solo se effettivamente determinante. Nessuna motivazione generata da un elenco di dati non utilizzati. Telemetria aggregata per famiglia autorizzata, tipo di esito, ritardo e generazione. Escludere testo, titoli, valori e dettagli identificativi dalle metriche.

**Applicazione in Home.** La domanda sulla singola fascia usa soltanto il campo dimostrabile, anche se la durata era stata adottata nella stessa proposta. Controllare ancora la scadenza dopo la lettura. Come deciso per la chat, nella risposta breve mostrare il solo valore determinante. Origine consultabile, validità e comandi restano nel [Profilo](11-gestione.md). Per le anteprime settimanali il [controllo interno](../../../workstreams/44-implementation-plan/registro.md#motivi-piano) distingue la durata ereditata da quella esplicita, anche se identiche. A parità di lavori e spostamenti confrontare solo due alternative verificate. Neutralizzare insieme le occorrenze della stessa versione della fascia. Attribuire l’effetto soltanto se si inverte il confronto principale. La prima posizione, una parità o una proposta unica non bastano. La famiglia diagnostica `week_plan` usa le stesse due dimensioni aggregate delle altre spiegazioni.

**Istante di consultazione.** Prima di usare le preferenze correnti nei percorsi di consultazione diretta, proposta di serie e piano settimanale, verificare che la [ricevuta della generazione osservata](../../../database/dictionary/tables/memory_receipt.json) sia disponibile e già nota all’istante di lettura. La generazione iniziale non ha ricevuta. Se il controllo fallisce, interrompere la consultazione corrente o rendere indisponibile la spiegazione. Non sostituire una versione precedente, non anticipare un cambio futuro e non spostare artificialmente l’orologio. Le interrogazioni storiche mantengono il proprio istante di conoscenza. Con la memoria in pausa la ricerca di una sessione aggiuntiva resta possibile sulla sola agenda con durata esplicita.

## K11 · Paginazione e sincronizzazione

Per il [profilo](../../../workstreams/44-implementation-plan/registro.md#ciclo-conoscenza) legare il cursore anche all’insieme ordinato e autorizzato di riferimenti, tipi, titoli e stati di ritiro nel filtro corrente. Una rinomina fuori pagina può cambiare l’insieme senza alterare la revisione personale. Una voce priva di preferenze o esclusa dal filtro prima e dopo non invalida la lettura. Non esporre al client l’impronta interna della popolazione.

Cursore opaco legato a soggetto, scopo, ordinamento stabile, ultima chiave, revisione ed esclusioni. Se cambia la base chiedere ricaricamento senza fondere pagine incompatibili. Il segnale Home invita alla rilettura autenticata. Se la prima pagina è ancora in volo al momento del segnale, interrompere quella lettura e ricominciare. Nessuna risposta superata può riempire la cache dopo la nuova lettura. Un editor già aperto resta ancorato alla versione iniziale. Il cambio account svuota stato, cursori e bozze pertinenti. Una risposta tardiva della vecchia sessione non aggiorna la nuova.

## K12 · Ripresa

Prima della riapertura confrontare generazione e ritiri con un riferimento indipendente dal backup. Se manca, escludere personalizzazione e ricostruzione delle proiezioni interessate. Riallineare divieti, fonti lecite, regole autonome e poi derivati. Una vecchia coda non deve riavviare azioni. Consentire il ritorno a un lettore precedente solo se rispetta tutte le esclusioni più recenti. In caso contrario congelare e correggere in avanti.

Per la [ripresa isolata](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) accettare anche i comandi confermati del Profilo che rimuovono le preferenze di un’attività, di una routine, di un evento ricorrente o dell’intero ambito ordinario. La cancellazione collettiva di quest’ultimo resta distinta dalle autorizzazioni salute. Rivalidare la struttura del comando, la revisione attesa, il formato della ricevuta e il manifesto completo di destinazione. Applicare i ritiri nell’ordine attestato. Una modifica di valore o una prova mancante lascia la copia in quarantena. La procedura presuppone la custodia indipendente del riferimento e l’esclusività del ripristino.

**Riscontro finale sulla copia.** Prima della ricostruzione e dopo l’attesa dell’attestazione verificare con lo stesso [controllo del titolare](../../../../apps/backend/src/dante/modules/memory/evidence.py) stato confermato, account, persona, generazione intera, revisione e impronta. Variare la sola intestazione deve invalidare la prova anche a impronta identica. Una [revoca sanitaria riprodotta](../../../../apps/backend/src/dante/modules/memory/recovery.py) richiede una decisione valida per lo scopo e la versione dell’informativa, la revisione del permesso precedente e una conferma esplicita di cancellazione. Non convertire una pausa in cancellazione. [Verifiche](../../../workstreams/44-implementation-plan/registro.md#riscontro-generazione-personale).

**Ordine e ripetizione.** La [riconciliazione](../../../../apps/backend/src/dante/modules/memory/recovery.py) richiede gli identificativi ordinati delle operazioni confermate dal registro indipendente. Non ricavarli dai comandi ricevuti o dalle righe della copia. Verificare anche la continuità delle generazioni e delle revisioni ordinarie. La salute ha una sequenza distinta. Una pausa conserva le dichiarazioni e sospende l’uso. Una revoca richiede conferma ed elimina le dichiarazioni. Dopo una revoca verificare la decisione terminale senza ricreare informazioni cancellate. Se la copia coincide con la destinazione, verificare ugualmente ricevute e decisione terminale prima del riscontro finale. Un lotto con operazioni e senza indice di copertura resta sospeso.

**K12 · Origine della sequenza.** Per ogni restrizione il [riscontro sul primario](../../ai/43-low-level-design/riapertura.md#segmento-personale) separa preparazione, decisione del titolare e rilettura dopo il commit. Un valore finale uguale non dimostra l'ordine delle decisioni. Confrontare ciascuna prova con la sequenza indipendente e verificare la continuità dell'intero segmento anche dopo una risposta persa.

**Prova di ogni decisione.** Per K12 confrontare anche l’impronta dell’intera sequenza con quella chiusa alla fonte. È obbligatoria per ogni lotto non vuoto nel motore e sempre per il [riscontro firmato](../../ai/43-low-level-design/riapertura.md#segmento-personale). Una modifica alla pausa precedente invalida la prova anche se l’ultima revoca resta identica. Non reintrodurre ricevute sanitarie cancellate. [Prove su copia anteriore e allineata](../../../workstreams/44-implementation-plan/registro.md#segmento-ritiri-personali).

Per i comandi del Profilo applicare soltanto rimozioni senza nuovi valori, annullamento di modifiche future, blocchi di gruppo, rifiuto delle deduzioni e sospensioni. Valgono le stesse conferme del titolare ordinario. La disattivazione delle sintesi riguarda le chat. La disattivazione dell’uso sanitario resta autonoma. Escludere qualsiasi riattivazione, rimozione di un divieto, inserimento o sostituzione. [Casi e limiti](../../../workstreams/44-implementation-plan/registro.md#ripresa-restrizioni).

## Traccia completa · una decisione, tre revisioni e una fonte che sparisce

Esempio sintetico di K02–K12. Gli identificativi indicano oggetti distinti. Non richiedono un’API nuova.

| Istante logico | Ingresso e stato ammissibile | Scrittura e lettura osservabile |
|---|---|---|
| t0 | Nel ramo A il turno T1 dichiara «In ufficio pranzo alle 12». Nessun blocco, titolare U, revisione r0 | Salvataggio P1 alle 12, ricevuta e collegamento facoltativo a T1. A r1 il profilo legge P1 senza rileggere il testo. Nessuna modifica dell’agenda |
| t1 | Nell’altra chat isolata T2 dichiara «A casa pranzo alle 12» | P2 e r2. La richiesta autorizzata sull’orario comune può derivare 12 da P1 e P2. Zero sintesi tra chat |
| t2 | Dal profilo si corregge P1 alle 13, su r2. Un secondo client tenta una diversa correzione su r2 | Prima scrittura valida a r3, seconda in conflitto. L’ipotesi comune non è più sostenuta. P1 vale 13 per ufficio indipendentemente da T1 |
| t3 | Il primo client ripete esattamente il comando dopo perdita della risposta | Recupero ricevuta, nessuna nuova versione. Un cambio a 14 sulla stessa chiave resta conflitto |
| t4 | Si elimina la chat di T1 mentre un lavoro conserva la base r2 | Il collegamento a T1 cessa. P1 vale 13 in ufficio, P2 vale 12 a casa. La vecchia generazione non può pubblicare 12 come orario comune |
| t5 | Una proiezione costruita a r2 viene ripristinata da copia | Verificare revoche e revisioni prima di leggere. Ricostruire da P1 corretto e P2 se disponibili e autorizzati. Mai recuperare T1 o la versione r2 di P1 |
| t6 | L’utente rimuove P1 dal profilo e ritenta la correzione di t2 | Nessun orario per ufficio. La ricevuta del vecchio comando non ripubblica 13. P2 resta e non prova un orario comune |

Ripetere senza t2 e t3. Dopo t4 P1 vale ancora 12 e la deduzione comune è possibile se autorizzata. Invertire poi i ritiri. Rimuovere P1 lascia T1 in cronologia fino alla cancellazione della chat. La ricerca di contesto, una sintesi e un lavoro tardivo non ricostruiscono P1.
