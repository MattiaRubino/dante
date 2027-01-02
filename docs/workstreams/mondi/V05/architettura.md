# Architettura dei dati degli strumenti

[Indice](README.md) · [Schede](schede.md) · [Esempi di contratto](esempi.json)

## 01 · Un dato, più strumenti

La proposta per V05 parte da ciò che la persona vuole registrare. La domanda determinante è chi ha l’autorità di dire che il risultato è vero e di correggerlo. Da quella risposta dipendono il modulo, la persistenza e l’analisi.

**La prova decisiva**　Una persona registra 72,4 kg in Benessere, mostra la stessa serie in Corsa e cambia il quadrante in curva. Esistono un campione, una serie e due viste. Una correzione a 72,1 kg aggiorna entrambe le letture. La rimozione della curva lascia disponibile l’altra vista. Aggiungere una misura per un secondo soggetto richiede invece una fonte distinta.

**Il confine del catalogo**　Le 54 voci comprendono 17 strumenti autonomi, 11 configurazioni, 11 viste, 10 azioni interne, 3 comandi Timeline e 2 rinvii. Sono componibili le 39 voci delle prime tre categorie. Questa classificazione descrive ciò che si può aggiungere alla lavagna. Il tipo di operazione sul dato va deciso separatamente.

**Cosa significa per il prodotto**　Una misura richiede un valore. Il widget conosce già unità e soggetto. Una ricetta richiede righe, quantità, varianti e utilizzi. Un saldo richiede una fonte di movimenti. Progettare i gesti minimi per questi casi e consentire la personalizzazione progressiva. Evitare di chiedere alla persona di costruire uno schema di database.

**Cosa significa per lo sviluppo**　Riutilizzare i domini di Dante e aggiungere i produttori mancanti per piccoli verticali. L’interfaccia di uno strumento può cambiare forma senza migrare lo storico. Le fonti devono poter servire altre pagine e altri Mondi nei limiti del permesso accordato.

**Stato delle decisioni**　Sono acquisiti il percorso manuale indipendente, le pagine, i widget con forme alternative, il riuso della Timeline e la rimozione definitiva del Mondo. Le assegnazioni di responsabilità, le politiche sulle fonti e gli esempi di contratto di questo documento sono proposte da qualificare. Le schermate precedenti restano prove con dati sintetici.

## 02 · Componenti e responsabilità

Seguire il percorso di una misura dal pulsante al risultato. I codici M-H e M-C richiamano V00. Sono confini logici dentro Dante. Una distribuzione in servizi separati richiederebbe una motivazione ulteriore.

**M-H01 e M-H02  /  Composizione**　Lo spazio conserva identificativi, pagine, riferimenti e disposizione pubblicata. L’editor prepara una bozza e ne calcola l’ingombro con M-C03. M-C04 salva solo le modifiche della composizione. M-C05 verifica il collegamento alla fonte. Un cambio di posizione non partecipa alla revisione di una misura.

**M-H03  /  Produttore del dato**　Determina tipo, soggetto, dimensione, cardinalità, regole di modifica e autorizzazioni. Riceve una registrazione M-C07 o una correzione M-C08. Valida, scrive una sola volta e restituisce l’identità e la revisione attestata. Per un originale preesistente delega al dominio competente.

**M-H04  /  Temporal**　Conserva i propri impegni, serie, eccezioni, sessioni e consuntivi. M-C09 prepara le intenzioni, M-C10 conferma gli effetti e M-C11 risolve il contenuto ammesso nel punto di utilizzo. Una nota di programma non applica direttamente modifiche alla serie.

**M-H05  /  Letture e analisi**　M-C12 chiede a fonti compatibili contributi con provenienza. Il servizio produce valori, copertura e rimandi. Per la consultazione ordinaria servono anche letture puntuali o pagine di record. M-C13 ritira l’uso in caso di revoca e coinvolge anche i derivati.

**M-H06  /  Chat e conoscenza**　M-C14 e M-C15 permettono di proporre e applicare una modifica alla bozza. Per registrare un fatto serve l’operazione del titolare. M-C16 riassume risultati verificabili. Ogni canale deve poter distinguere comprensione, proposta, conferma, salvataggio e rilettura.

## 03 · Il contratto di uno strumento

Prima di aggiungere una voce al menu dichiarare che cosa richiede, quali gesti sostiene e quali risultati fornisce. Il catalogo è un registro di capacità testate. Non serve un interprete di interfacce arbitrarie.

**Definizione di catalogo**　Identificativo e versione, categoria, configurazioni pronte, produttori ammessi, azioni supportate e requisiti delle viste. Ogni rappresentazione dichiara dimensione minima, unità necessaria e comportamento senza dati. Il server ammette solo combinazioni riconosciute.

**Istanza configurata**　Collega il tipo al soggetto e alla fonte. Distingue parametri del dominio come la scala da preferenze di lettura come il periodo. Se un campo è in comune con altri strumenti, mostrarne l’impatto prima della modifica. Un riferimento interrotto rimane visibile come problema recuperabile senza esporre dati.

**Vista sulla pagina**　Ha un proprio ID, titolo, forma, posizione e filtri. Quando si sceglie una seconda visualizzazione consentire di riusare i dati o creare una fonte distinta. La scelta «usa lo storico» agisce sul filtro o sulla fonte selezionata. «Inizia da oggi» non autorizza la cancellazione dei record precedenti.

**Ingresso operativo**　Il gestore del modulo compone campi riconosciuti, per esempio numero con unità, data locale, riferimento autorizzato, scelta, testo o righe. Le capacità più specifiche usano un editor dedicato. Il comando porta l’identità del bersaglio e la sua revisione pertinente. Il server rivalida tutto.

**Risultato da visualizzare**　La risposta di lettura specifica valore, unità, finestra, stato di aggiornamento e azioni ora consentite. Un grafico può ridurre i punti per disegnarli ma calcola i totali dai fatti. Se una forma non è applicabile, come un arco senza denominatore, proporre il valore semplice.

## 04 · Come entrano i dati

Le tre superfici richieste sono sufficienti. L’adozione di un quarto canale esterno rimane futura. Il canale di ingresso può cambiare senza cambiare chi possiede il fatto.

**Dal widget**　Il pulsante precompila fonte, contesto, momento e unità ammessi. Un solo campo quando basta. Per un dato complesso mostrare prima i campi obbligatori, poi opzioni e riferimenti. Una nuova registrazione può essere identica a un’altra. La correzione richiede la selezione del record preciso.

**Dalla Timeline**　Un collegamento semplice indica che un impegno appartiene al Mondo. Serve un’assegnazione compatibile per offrire un modulo contestuale. Risolvere l’occorrenza effettiva, mostrare il previsto e chiedere ciò che manca. Se esiste già l’esito nativo, l’azione apre la correzione nel titolare.

**Dalla chat**　«Ieri ho corso 5 km» identifica una proposta di episodio. Risolvere ieri nella zona corretta, cercare tra gli impegni ammessi e chiarire se la corsa è nuova o già registrata. Non dedurre durata e dislivello. «Erano 6» richiede un bersaglio univoco. La prova dell’effetto è la ricevuta seguita dalla rilettura.

**Dai dispositivi, in prospettiva**　Usare l’identità della connessione e del record originale con revisione, eventuale annullamento, unità e istanti. Separare provenienza e momento di importazione. Gli aggiornamenti tardivi rivedono l’originale. Prima di attivare un adattatore servono permessi, criteri di riconciliazione, recupero e prove di disconnessione.

**Quando due ingressi si incontrano**　La stessa chiave e lo stesso contenuto identificano un ritento. Lo stesso ID esterno identifica una versione di quell’originale. La somiglianza tra distanza e orario suggerisce soltanto una possibile corrispondenza. Non unire automaticamente. In presenza di ambiguità mostrare le alternative autorizzate e spiegare quali valori entrano nel totale.

## 05 · Persistenza e identità

Usare PostgreSQL come riferimento per la persistenza applicativa. I gruppi descritti sotto sono famiglie di informazioni da modellare nei verticali. La scelta delle tabelle, degli indici e delle migrazioni segue la verifica del codice e del Dictionary.

**Composizione e semantica**　Il Mondo conserva pagine, istanze configurate, legami e viste. La definizione della fonte governa soggetto, tipo di dato, cardinalità, unità e versione semantica. La configurazione grafica può usare un documento validato e versionato. I valori su cui si fanno calcoli o vincoli richiedono campi tipizzati e indicizzabili.

**Fatti e stato**　Un episodio è identificato dal titolare e dal riferimento nativo nel perimetro autorizzato. La revisione del fatto cambia con una rettifica. Per quantità decimali conservare precisione e unità. Per valute separare importo, valuta e verso. Per uno stato conservare le transizioni solo quando la ricostruzione storica è una necessità esplicita.

**Modelli, versioni e utilizzi**　Una scheda pubblicata ha versioni identificabili. L’assegnazione riferisce il contenuto effettivamente previsto. L’utilizzo registra esito e scostamenti pertinenti. Se una versione necessaria non può essere mantenuta, definire il minimo storico consentito prima di attivare l’assegnazione. Evitare copie dell’intera pagina.

**Tempo e assenza**　Distinguere istante del fatto, giorno civile, zona e istante di ricezione. Per periodi usare inizio incluso e fine esclusa, calcolati prima nel calendario scelto. Un giorno locale non equivale sempre a 24 ore. Richiedere disambiguazione per un’ora ripetuta. Zero, assente, saltato, non applicabile e non accessibile hanno esiti differenti.

**Indice e vincoli da provare**　Ricerca per ambito, fonte, tempo effettivo e ID. Unicità della richiesta nel suo ambito. Vincolo aggiuntivo per i campi con una risposta per esecuzione. Riferimenti inversi da fonte a viste per impatti e revoche. Verificare che un collegamento non possa cambiare soggetto o account per effetto di un ID fornito dal client.

## 06 · Scritture e correzioni

La conferma della composizione, la registrazione di un risultato e la pianificazione hanno effetti e possibilità di recupero differenti. Mostrare il successo solo per l’operazione che il titolare ha effettivamente confermato.

**1   Controllare l’intenzione**　Il server ricava attore e ambito dalla sessione, risolve fonte e permessi, ammette la versione dei campi e valida il comando. Conservare una chiave per la stessa intenzione anche attraverso un ritento. Una richiesta cambiata con la stessa chiave è un conflitto. L’attore non può essere scelto nel corpo dei dati.

**2   Riconciliare prima di riscrivere**　Riconoscere un ritento già riuscito prima di controllare la revisione attesa, ma sempre dopo aver controllato i permessi. Una ricevuta già emessa attesta l’operazione all’epoca. Se nel frattempo il fatto è cambiato, rileggere il corrente senza farlo retrocedere nel widget.

**3   Confermare nel titolare**　Per un produttore locale proporre fatto, revisione, ricevuta ed eventuale richiesta di invalidazione nella stessa transazione. Una chiave univoca risolve i doppi invii simultanei. Per una rettifica condizionare la scrittura alla revisione letta. Se è superata proporre confronto e ripresa del testo locale.

**4   Gestire più titolari**　Per una corsa con esito Temporal e misure aggiuntive locali, non promettere una transazione unica senza averla dimostrata. Risolvere prima il fatto nativo, poi gli attributi locali mancanti. Una risposta parziale espone quali contributi sono confermati e quali richiedono intervento. Mai risalvare i riusciti.

**5   Rileggere e recuperare**　Conferma persa dopo il salvataggio, chiave invariata e verifica dello stato. Esito incerto, identificativo dell’operazione e riconciliazione prima del ritento. Errore di campo, nessun effetto parziale nascosto. Permesso revocato, ritiro del contenuto. Dato confermato e grafico in ritardo, indicare aggiornamento senza ripetere l’inserimento.

## 07 · Quattro rapporti con la Timeline

La presenza di un Mondo tra i collegamenti di un’attività non determina automaticamente cosa può essere registrato. La capacità concreta dipende dal tipo di dato e dall’operazione supportata.

**A   Dato autonomo**　Peso è una misura. La frequenza desiderata può suggerire un promemoria, ma la rilevazione resta possibile senza agenda. Contrassegnare il promemoria come completato non fornisce i chilogrammi.

**B   Lettura nativa**　Le ore di inglese arrivano dalle sessioni qualificate. La vista conserva filtri e origine. Un giorno senza sessioni può essere uno zero solo con copertura nota. Aprire il risultato nativo per rettificare. Il completamento di una tappa segue un criterio diverso.

**C   Impegno collegato**　Per una corsa con risultato previsto provare prima i contratti nativi. Distinguere il Goal persistente della persona dall’obiettivo operativo di una specifica attività o evento. Un collegamento conserva portata di serie, segmento o occorrenza. Life Area rimane indipendente. Nessun nuovo tipo speciale di evento necessario in questa proposta.

**D   Contenuto assegnato**　Dal programma inviare a Crea avanzata le intenzioni selezionate con contenuti e versioni. Mostrare duplicati e impatti, confermare per intento, collegare gli ID restituiti. Per un pranzo offrire consultazione del piano e consuntivo del giorno. Il contenuto rimane modificabile nel suo Mondo.

**Punti T01–T04 da qualificare**　Proposta di relazione applicativa unica con convalida dei due estremi. Limitare la generazione a capacità esplicite. Un responsabile per assegnazione può coordinare contributi diversi. Se un impegno viene spostato, mantenere la versione assegnata e proporre un riallineamento quando cambia il ciclo. Non sostituire una variante locale tacitamente.

## 08 · Letture e statistiche

L’analisi di un intero Mondo deve partire dagli originali compatibili. Il totale dei numeri visibili sulla lavagna non ha un significato affidabile. Lo stesso episodio può alimentare quattro widget e comparire in più pagine.

**Definire la domanda**　Indicare metrica, soggetto, livello di dettaglio, periodo, zona, filtri, unità e finalità. Distinguere giorni, occorrenze, episodi e misure. Una distanza si somma per esecuzione. Un peso si osserva per istante. Una posizione assoluta si confronta con una precedente compatibile.

**Risolvere i contributi**　Risalire alla provenienza originale dei fatti autorizzati. Per una stessa metrica considerare una sola volta il contributo originale e la sua revisione valida. Due episodi distinti con valori uguali restano due. Se più rilevazioni competono sullo stesso campo di un episodio, applicare una scelta attestata o segnalare l’ambiguità.

**Comporre le uscite**　Restituire valore e unità, estremi effettivi, copertura, versione del calcolo, istante di aggiornamento e accesso alle evidenze consentite. Per le medie usare somme e popolazioni originali. Per un obiettivo senza denominatore valido omettere la percentuale. Una correlazione osservata non dimostra causalità.

**Aggiornare alla fonte**　Una correzione fornisce identità e revisione cambiate, vecchia e nuova finestra quando necessario. Ricalcolare le viste dipendenti, anche in altri Mondi. Una revoca invalida letture, anteprime ed eventuali riepiloghi persistiti. Non divulgare né contare in risposta elementi nascosti da permessi.

**Prestazioni prima delle ottimizzazioni**　Partire dalle letture su richiesta e raggruppare query identiche per fonte e perimetro autorizzato. Mostrare prima gli elementi visibili. Misurare pagine con 1, 12 e 100 widget, numero di richieste, tempo al primo dato e dopo correzione. Introdurre viste precalcolate solo dove giustificato e sempre ricostruibili.

## 09 · Rimozione e riuso dello storico

La decisione di eliminare un Mondo è definitiva. Prima di confermarla occorre chiarire a quali dati si applica. La cancellazione di un fatto, la rimozione di una vista e la revoca dell’accesso hanno conseguenze diverse.

**Vista e fonte**　Rimuovere la vista ritira posizione e preferenze locali. Altri collegamenti restano validi. Proposta M-D02 per l’ultima vista di una serie personale, mantenere la fonte gestibile da Aggiungi → Dati esistenti, anche prima di salvare un nuovo Mondo. Rendere raggiungibile da lì anche la cancellazione autorizzata dello storico.

**Contenuto riutilizzabile**　Per ricette, piani e note offrire un salvataggio intenzionale. Libreria è un nome di lavoro. Preferire un originale indipendente con riferimento quando serve sincronizzazione e una copia esplicita per ripartire separatamente. Specificare se include gli allegati. Se il salvataggio richiesto fallisce fermarsi prima di eliminare.

**Impegni e storico**　Passato e sessioni iniziate si conservano. Le attività e gli eventi futuri restano se è collegato un altro Mondo. Alla perdita dell’ultimo legame chiedere se mantenere o eliminare i futuri idonei. Per un impegno precedente al Mondo rendere riconoscibile la provenienza. Un elemento con esecuzione reale non si elimina solo perché la data risulta futura.

**Riesame al momento della conferma**　Ricalcolare ID, revisioni, orari effettivi, eccezioni, utilizzi ed eventuali nuove associazioni. Se cambiano gli effetti chiedere una nuova conferma. Un impegno mantenuto deve restare comprensibile anche se il contenuto locale scompare. W05 e W06 di V01 non conferiscono da soli poteri di cancellazione in Temporal.

**Prova e costi**　8 passati, 1 in corso, 12 futuri esclusivi e 2 futuri condivisi. Con Mantieni restano 23. Con Elimina i futuri idonei ne restano 11. Misurare separatamente dati, allegati, versioni, indici e copie tecniche. Non estendere alle letture continue una politica pensata per pochi inserimenti manuali.

## 10 · Esempio completo  /  Peso

Primo verticale consigliato dopo il percorso manuale V01–V04. Riduce il numero di dipendenze e obbliga a provare creazione, scrittura, rettifica, propagazione, autorizzazioni e recupero. Valori e riferimenti sono sintetici.

**Aggiunta e primo ingresso**　Scegliere Misura e poi Peso. Se esiste una serie compatibile, offrire Mostra anche qui oppure Crea serie distinta. Prima di salvare una nuova fonte mostrare la bozza. Confermare definizione e collegamento secondo il confine transazionale deciso. Se il collegamento fallisce, offrire la fonte già creata al ritento.

**Registrazione  /  M-C07**　La persona inserisce 72,4 kg. Il cliente normalizza la virgola in un decimale esatto. L’operazione op_101 su peso_1 indica mass, versione 1 e istante 30 dicembre alle 08:10 con offset +01:00. Il titolare restituisce misura_85, revisione 1. Un secondo invio identico con la stessa chiave ritrova la ricevuta.

**Rettifica  /  M-C08**　Il giorno dopo si registrano 72,0 kg. Poi op_102 corregge misura_85 da 72,4 a 72,1 con revisione attesa 1. Una risposta persa viene riconciliata alla revisione 2. Un’altra richiesta basata sulla revisione 1 segnala conflitto. L’ultima misura continua a essere quella del giorno dopo.

**Uscite  /  M-C12**　Peso mostra 72,0 kg. La curva mostra 72,1 e 72,0. Il confronto restituisce −0,1 kg. Nello storico ci sono due misure valide. La rettifica appartiene alle revisioni della prima. Nessuna somma dei pesi e nessuna modifica alle posizioni dei widget.

**Criterio di uscita**　Ricaricare entrambe le pagine e verificare gli stessi riferimenti. Rimuovere una vista, ricollegare lo storico e verificare un altro account. Provare due schede del browser concorrenti e un ritento dopo la perdita della risposta. Nessuna chat, serie Temporal o notifica necessaria per completare il caso.

## 11 · Esempio completo  /  Programma

Il pranzo mette alla prova confini diversi dalla singola misura. Una modifica può interessare la ricetta, il programma futuro, l’occorrenza di oggi o ciò che è stato effettivamente mangiato. Ogni azione deve indicare il proprio bersaglio.

**Preparazione**　Creare una scheda con 90 g di pasta per porzione e un’alternativa. La versione 3 viene inclusa nella settimana tipo di un programma. L’utente salva. Esistono programma e collegamenti. La Timeline è ancora invariata. Il modello non contiene risultati personali.

**Pianificazione**　Due settimane con tre fasce per sette giorni producono 42 intenzioni se tutte selezionate. Il titolare verifica date, tipo, conflitti, fuso e riferimenti preesistenti. Dopo anteprima e conferma, 39 risultano eseguite, 2 rifiutate e 1 incerta. Cercare l’esito di quest’ultima prima di riprovare. Rispettare la granularità dei comandi realmente disponibili.

**Uso dal pranzo**　L’occorrenza apre l’assegnazione della v3. Per due porzioni mostra 180 g previsti. L’utente indica 160 g effettivi. Salvare nell’uso corrente con riferimento alla riga. L’orario rimane in Temporal. Nessuna uscita di magazzino, valutazione nutrizionale o conferma di altre righe viene dedotta.

**Cambi successivi**　Il nuovo modello v4 indica 100 g a porzione. Il pranzo passato rimane a 180 g previsti e 160 effettivi. Per i futuri proporre quali versioni aggiornare, preservando eccezioni manuali. Se uno spostamento supera il confine della settimana, verificare la proposta T04 prima di riallineare il contenuto.

**Analisi e casi incompleti**　Per quella riga lo scarto è −20 g. Se è stata scelta un’alternativa incompatibile, mostrare la sostituzione senza produrre un confronto numerico improprio. Se il pasto non è stato registrato, esporre previsto e dato mancante. L’assenza di una risposta non equivale a zero consumato.

## 12 · Contratti ancora da completare

Le sedici operazioni logiche di V00 costituiscono la base. I seguenti punti richiedono specifiche locali prima di implementare i rispettivi verticali. Le denominazioni descrivono intenzioni, senza introdurre nuove rotte o rinumerare i contratti esistenti.

**Cercare, definire e ritrovare una fonte**　M-C05 convalida il legame. Per creare la serie servono identità di tipo, soggetto, definizione e chiave di operazione. Restituire fonte e revisione. Per ritrovarla servono filtri autorizzati, compatibilità, periodo disponibile e cursore. Selezionare un riferimento non deve copiare i campioni.

**Leggere gli originali e ritirare un fatto**　Separare la richiesta delle righe, filtrate e paginate, dal calcolo M-C12. Rimuovere un dato è un comando distinto da M-C06 e M-C13. Specificare chi può chiedere cancellazione, quale anteprima è necessaria, vincoli storici e trattamento delle revisioni. Evitare uno storico parallelo irraggiungibile.

**Pubblicare contenuti e aprire utilizzi**　Per schede e programmi definire passaggio da bozza a versione, base attesa e righe stabili. Un utilizzo richiede versione e contesto, restituisce un ID recuperabile. Precisare quando una ripetizione riprende un uso e quando ne crea uno distinto. L’impegno nativo rimane una scelta separata.

**Operazioni con più effetti**　Lo spostamento di fondi richiede due lati inseparabili. Un incasso può avere più attribuzioni con limiti concorrenti. Una transizione di stato deve rispettare le regole del soggetto. Non ridurre questi comandi a una sequenza libera di aggiornamenti di campo.

**Convergenza tra domini**　Stabilire chi conserva le relazioni e come si recuperano operazioni interrotte. Per ogni modifica significativa fornire origine, revisione, ambito e dipendenze necessarie alla rilettura. Una notifica tecnica può ripetersi. I consumatori scartano aggiornamenti obsoleti e possono ricostruire lo stato dalla fonte.

## 13 · Dipendenze e prossimi verticali

Questo studio anticipa la progettazione dei dati V05. Mantiene l’ordine di consegna della roadmap. Le famiglie di responsabilità servono a riusare i contratti e non riducono le 54 voci del catalogo.

**Prima della prima registrazione**　Confermare M-D01 e M-D02 su titolarità e riuso. Verificare ingresso, pagina e composizione reali V01–V04. Definire nel primo verticale chi crea la fonte e come recuperarla dopo un collegamento fallito. Lasciare aperte le scelte sui programmi che non incidono su questa prova.

**Primo nucleo  /  03, 47, 50**　Provare Peso con curva e lettura dello storico. Poi 01, 04 e 08 per distinguere episodio ripetibile, incremento e risposta singola. Ogni passo include interfaccia manuale, contratto, validazione, persistenza, rilettura e isolamento. Le viste successive possono estendere il primo percorso.

**Elementi e contenuti  /  10, 11, 19**　Qualificare identità condivise, spunte, sezioni, righe e utilizzi prima dei template. Verificare che due istanze nate da un modello siano indipendenti salvo collegamenti intenzionali. Provare prima le varianti con un pasto e poi con una scheda di esercizi.

**Timeline e risorse**　Procedere dalla lettura 09 al legame 42, poi al caso assegnato 37. Verificare prima obiettivi e risultati nativi per 40 e 41. Separatamente provare 28 e 33 prima di introdurre budget, trasferimenti e incassi. Inventario e rettifica richiedono un caso dedicato di riconciliazione.

**Lavoro in parallelo**　Il gruppo Mondi stabilisce comandi, dati e prove manuali. Il gruppo AI può usare esempi sintetici di proposta, ambiguità, diniego e ricevuta. Alla convergenza rivedere revisioni e titolari, migrazioni e client generato. Qualificare gli adattatori sulle operazioni disponibili. Il riuso della chat Home resta separato dall’abilitazione delle operazioni Mondi.

## 14 · Come leggere il catalogo

Ogni scheda successiva descrive una voce dal punto di vista del dato. Le frecce logiche indicano dipendenze possibili. Nessuna relazione proposta crea automaticamente effetti sullo strumento collegato.

**Lettura della scheda**　Il numero è l’ID storico del catalogo. Il tipo stabilisce se la voce si aggiunge alla lavagna. Il blocco Ingresso spiega il gesto e ciò che il sistema deve conoscere. Persistenza riguarda l’originale o le sole preferenze della vista. Uscita distingue risultato e calcolo. Recupero descrive gli effetti di una modifica. In fondo si trovano un caso concreto e una verifica da progettare.

**Riferimenti di progetto  /  Mondi**　Ramo codex/world-layout, base c69b70a2dd07. Riferimenti principali in docs/workstreams/mondi. V00 per responsabilità e contratti, 12 per M-C07 e M-C08, V01 per la rimozione, V04 per catalogo, viste e lavagna. Il catalogo V00 è la fonte per nomi, ID, classi e verifiche ereditate.

**Riferimenti di progetto  /  AI e Temporal**　Ramo codex/phase-2-ai, base a427b6ee358e. Piano 44, documento di chiusura AI e conoscenza, raccordo 47.2, concetto Goal e contratto temporal-api. Il piano 44 colloca gli strumenti tra i produttori futuri. L’ammissione di un dato in memoria e l’uso in chat richiedono verifiche distinte dalla facoltà di mostrarlo nel Mondo.

**Ipotesi di progetto da riesaminare**　I casi numerici descrivono risultati attesi per la revisione. Non attestano un backend esistente. Ogni verticale dovrà collegare i nomi logici a moduli, API, test, Dictionary e migrazioni della revisione effettiva. Restano da fissare politica di conservazione per fonte, capacità di allegato, semantica dei singoli obiettivi e gestione dei conflitti fra origini.

**Materiali complementari**　La cartella V05 contiene la versione testuale, il catalogo in formato CSV e casi di ingresso e risposta in JSON. La classificazione delle responsabilità è tecnica. La soluzione grafica resta la lavagna a widget con disposizione e rappresentazione indipendenti.
