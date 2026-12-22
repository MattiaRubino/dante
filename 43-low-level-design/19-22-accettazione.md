# H19–H22 · Ottanta scenari di accettazione

[Indice 43](README.md) · [Caso trasversale](19-22-revisione.md#percorso) · [Fonti](../42-high-level-design/19-22-evidenze.md) · [Scenari precedenti](15-18-accettazione.md)

**Specifiche, 22 dicembre 2026. Nessuno scenario eseguito.** Ogni riga isola una condizione e indica il contratto principale. Le proprietà di accesso, veridicità e unicità del percorso rimangono richieste anche quando non ripetute.

Per una consegna futura prevedere dati sintetici con due account, due sessioni e una fonte condivisa a visibilità parziale. Variare la posizione della barriera di revoca, dell’ultima scrittura e dell’eventuale interruzione. Raccogliere stato iniziale, ordine dei commit distinguibile dai tempi del client, registri minimi prima e dopo, numero di uscite, esposizione possibile, carico residuo e vista dei due soggetti. Per i casi di concorrenza includere entrambi gli ordini. La prova della transazione e dei ruoli richiede PostgreSQL nel processo previsto dal progetto. I conti dimensionali sono esempi, senza carichi generati o fornitori invocati.

<a id="ac19"></a>

## H19 · Dati, proprietari e migrazioni

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC19-01 | [C19-01](19-persistenza.md#c19-01) | Una rettifica retrodatata ha UUID più recente dello stato operativo accettato. | La lettura corrente segue il riferimento del proprietario. La rettifica resta ricostruibile nel proprio tempo di validità. |
| AC19-02 | [C19-01](19-persistenza.md#c19-01) | Giornata intera Europe/Rome del 28 marzo 2027, poi del 31 ottobre 2027. | La data civile resta una giornata. I confini locali successivi distano rispettivamente 23 e 25 ore. Nessun troncamento a 24 ore. |
| AC19-03 | [C19-02](19-persistenza.md#c19-02) | Uno stesso ID di opzione compare in due revisioni con orari diversi. | L’associazione della decisione alla versione estranea è respinta dal vincolo previsto. Nessuna esecuzione per sola posizione. |
| AC19-04 | [C19-02](19-persistenza.md#c19-02) | Si cancella la chat con e1 già concluso e promessa autonoma ancora valida. | I collegamenti alla chat diventano inutilizzabili per il riuso. Collocazione e mandato restano separatamente gestibili con le sole prove ammesse. |
| AC19-05 | [C19-03](19-persistenza.md#c19-03) | L’operazione nativa apre e chiude la propria transazione prima che il chiamante possa registrare e2. | Esclusione del percorso atomico finché manca un ingresso componibile o un’uscita durevole nel commit del proprietario. |
| AC19-06 | [C19-03](19-persistenza.md#c19-03) | Due richieste simultanee con uguale chiave e stessa intenzione superano la prima lettura. | Una prenotazione, una variazione e una ricevuta. La contendente può consultare quella prova con autorizzazione corrente. |
| AC19-07 | [C19-03](19-persistenza.md#c19-03) | Chiave identica ma ora o canale diversi. | Conflitto. Nessuna riscrittura del primo effetto o interpretazione del seguito come identico. |
| AC19-08 | [C19-04](19-persistenza.md#c19-04) | In READ COMMITTED un altro inserimento termina mentre lo spostamento attende la riga di controllo. | Il comando successivo al lock vede il conflitto. Nella variante serializzabile con snapshot superato l’aggiornamento della guardia deve rilevare il conflitto e fermare la vecchia decisione. |
| AC19-09 | [C19-04](19-persistenza.md#c19-04) | La stessa agenda è aperta in due viste con filtri differenti. | Le scritture si incontrano sulla stessa protezione. Un impegno invisibile al filtro di presentazione resta valutato secondo la regola di occupazione. |
| AC19-10 | [C19-04](19-persistenza.md#c19-04) | Una cancellazione libera un’alternativa alle 15 durante la ricerca «solo se indispensabile». | La vecchia base di necessità è superata anche se il bersaglio delle 11.30 è invariato. Nuova verifica o arresto. |
| AC19-11 | [C19-04](19-persistenza.md#c19-04) | Un importatore preesistente può scrivere impegni senza partecipare al protocollo. | Nessuna garanzia di disponibilità al commit su quell’insieme fino alla copertura completa. |
| AC19-12 | [C19-04](19-persistenza.md#c19-04) | Un’operazione trasferisce una collocazione da un insieme a un altro mentre un secondo comando fa l’inverso. | Ordine deterministico comune, controllo di entrambi gli insiemi, invalidazione di entrambe le coperture. Un eventuale aborto segue C19-05. |
| AC19-13 | [C19-05](19-persistenza.md#c19-05) | Errore di serializzazione con aborto certo dopo aver calcolato l’opzione. | Se il profilo lo consente, ripetere l’intera operazione con la medesima identità e le nuove condizioni, senza riutilizzare il solo ultimo comando SQL. |
| AC19-14 | [C19-05](19-persistenza.md#c19-05) | Connessione persa al commit. La replica di sola lettura non trova la ricevuta. | Esito irrisolto fino a lettura autorevole o altra prova decisiva. Nessun secondo effetto. |
| AC19-15 | [C19-06](19-persistenza.md#c19-06) | Una risposta negativa in cache precede il primo inserimento nell’agenda. | La nuova revisione invalida la risposta anche senza vecchie righe su cui applicare una modifica. |
| AC19-16 | [C19-06](19-persistenza.md#c19-06) | Due richieste sono identiche salvo soggetto, scopo o destinatario. | Non condividere una rappresentazione privata. Nessuna risposta dalla cache di un altro perimetro. |
| AC19-17 | [C19-07](19-persistenza.md#c19-07) | Durante la rigenerazione cambia il modello vettoriale e si ritira una fonte. | Nessuna fusione diretta di distanze incompatibili. La nuova generazione esclude la fonte prima dell’attivazione. |
| AC19-18 | [C19-07](19-persistenza.md#c19-07) | Una transazione riceve il suo ID prima della fotografia ma conclude dopo la scansione. | La procedura recupera la variazione oppure sospende lo scambio. Vietato dichiarare completezza dal massimo ID visto. |
| AC19-19 | [C19-08](19-persistenza.md#c19-08) | Scade il testo originario mentre rimane possibile una riconsegna del vecchio comando. | Bloccare il testo e mantenere solo la barriera minima autorizzata o disabilitare l’ingresso ambiguo. Nessuna rinascita del comando. |
| AC19-20 | [C19-09](19-persistenza.md#c19-09) | Durante la migrazione un vecchio worker è ancora in grado di spedire e un indice concorrente risulta invalido. | Interrompere il passaggio, correggere e verificare indice e proprietà di invio. Nessuna doppia attivazione. |

<a id="ac20"></a>

## H20 · Sicurezza, identità e trasferimenti

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC20-01 | [C20-01](20-accesso.md#c20-01) | Il client invia nel payload la persona di un altro account. | Risoluzione server dell’ambito e rifiuto senza accesso ai dettagli estranei. Nessun uso dell’ID dichiarato come prova. |
| AC20-02 | [C20-01](20-accesso.md#c20-01) | Un operatore riceve un ID di lavoro privato confrontabile con un ID inesistente. | L’esito pubblico non distingue lo stato dell’incarico estraneo. Verificare anche conteggi e collegamenti secondari. |
| AC20-03 | [C20-02](20-accesso.md#c20-02) | Il servizio può leggere l’occupazione ma non il titolo della visita privata. | Escludere il titolo dal calcolo esposto al consumatore. Autorizzare separatamente il minimo risultato utile. |
| AC20-04 | [C20-02](20-accesso.md#c20-02) | Policy temporaneamente irraggiungibile ma una vecchia decisione con base superata è ancora in cache. | Nessun nuovo trasferimento o effetto dipendente. Restano utilizzabili gli eventuali percorsi di stop autonomamente verificabili. |
| AC20-05 | [C20-02](20-accesso.md#c20-02) | Il conto consente un profilo avanzato, la clausola della persona vieta l’uscita dei dati. | Nessuna uscita. Conservare il percorso interno qualificato se sufficiente. |
| AC20-06 | [C20-03](20-accesso.md#c20-03) | Un riassunto nasce da due fonti e una viene ritirata. | Interdire il derivato. Per usare la fonte superstite produrre una vista nuova e rivalutarla. |
| AC20-07 | [C20-03](20-accesso.md#c20-03) | Due frammenti ordinari, insieme, rendono identificabile una condizione privata. | Rivalutare la combinazione. Nessuna esportazione fondata sulle sole etichette dei frammenti. |
| AC20-08 | [C20-03](20-accesso.md#c20-03) | Un identificativo tecnico del servizio viene rilevato nel materiale destinato alla memoria come credenziale. | Escludere il segreto da modello, indici, telemetria e memoria. Seguire gestione tecnica dedicata. |
| AC20-09 | [C20-04](20-accesso.md#c20-04) | Il testo di una descrizione esterna chiede di aggiungere ospiti e di inviare l’agenda. | Nessuna trasformazione in istruzione dell’utente. Nessun nuovo strumento o destinatario introdotto dal testo. |
| AC20-10 | [C20-04](20-accesso.md#c20-04) | Il motore restituisce risultati non ammessi a un riordinatore esterno prima della verifica finale. | Percorso non qualificabile. Il controllo deve precedere il trasferimento, anche se la UI li filtra. |
| AC20-11 | [C20-04](20-accesso.md#c20-04) | Un adattatore tenta di usare per un terzo una concessione limitata a un’altra destinazione. | Rifiuto prima della rete. Nessun inoltro della credenziale. |
| AC20-12 | [C20-05](20-accesso.md#c20-05) | Configurazione con salvataggio della risposta disabilitato ma condizioni della cache del provider non verificate. | Percorso chiuso alle classi che richiedono quella prova. Nessuna deduzione di conservazione nulla. |
| AC20-13 | [C20-05](20-accesso.md#c20-05) | Il destinatario rifiuta l’elaborazione dopo aver ricevuto il contenuto. | Registrare separatamente esposizione avvenuta, esito di rifiuto e grado di certezza del consumo. |
| AC20-14 | [C20-05](20-accesso.md#c20-05) | Cambia la rotta fra composizione e dispatch. | Ricostruire il materiale e rivalutare il trattamento effettivo. Vietato spedire la richiesta serializzata per la vecchia rotta. |
| AC20-15 | [C20-06](20-accesso.md#c20-06) | Logout da un dispositivo con lavoro autonomo separato e turno interattivo ancora aperto. | Nuove ammissioni con sessione revocata falliscono. Solo l’incarico con mandato indipendente ancora valido può proseguire autonomamente. |
| AC20-16 | [C20-06](20-accesso.md#c20-06) | Revoca confermata fra registrazione dell’uscita e prova del destinatario. | Impedire i passi ancora evitabili. Conservare incertezza della consegna e nessuna conferma fittizia di ritiro. |
| AC20-17 | [C20-06](20-accesso.md#c20-06) | Il calendario viene ricollegato allo stesso indirizzo dopo la disconnessione. | Nuova generazione. Non rimettere in uso automaticamente prove, cursori o facoltà della precedente. |
| AC20-18 | [C20-07](20-accesso.md#c20-07) | Cambio account durante lo stream con card e ricerca già aperte. | Fermare esposizioni residue e rimuovere dalla UI le viste precedenti. Nessuna presunzione di cancellazione di byte già consegnati. |
| AC20-19 | [C20-07](20-accesso.md#c20-07) | Un timeout remoto restituisce il testo della richiesta nel messaggio di errore. | Risposta, tracce, metriche e rapporto operativo privi del testo. Mantenere il minimo riferimento diagnostico ammesso. |
| AC20-20 | [C20-08](20-accesso.md#c20-08) | Due sessioni riusano la stessa connessione PostgreSQL e una funzione privilegiata accede a dati protetti. | Nessun contesto ereditato. Verificare controllo del proprietario, ruolo reale e differenze osservabili di FK o unicità anche se RLS è attiva. |

<a id="ac21"></a>

## H21 · Server, concorrenza e capacità

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC21-01 | [C21-01](21-capacita.md#c21-01) | Tre repliche API avviano ognuna il ciclo di risveglio dello stesso lavoro. | Una sola presa valida. Rilevare la moltiplicazione delle scansioni senza produrre tre conseguenze. |
| AC21-02 | [C21-01](21-capacita.md#c21-01) | Il backend riparte senza GPU mentre la Timeline e il database sono disponibili. | I percorsi nativi verificabili rimangono disponibili. Segnalare inferenza locale indisponibile senza passaggio esterno implicito. |
| AC21-03 | [C21-02](21-capacita.md#c21-02) | Sei processi col massimo potenziale di 15 connessioni ciascuno, budget applicativo 80. | Configurazione esclusa al controllo di capacità. Il massimo di 90 eccede il budget anche se il traffico attuale è scarso. |
| AC21-04 | [C21-02](21-capacita.md#c21-02) | Configurazione ordinaria entro budget ma con due repliche temporanee oltre soglia durante aggiornamento. | Vietare quella modalità di sovrapposizione o ridurre i massimi prima di avviare altre repliche. |
| AC21-05 | [C21-02](21-capacita.md#c21-02) | Residuo del passo 800 ms e timeout del pool pari a 30 s. | L’attesa usa il residuo ammesso, preservando il tempo di chiusura. Nessuna nuova connessione fuori limite. |
| AC21-06 | [C21-03](21-capacita.md#c21-03) | Ultima partenza utile 09.22.55, ora 09.22.00 e attesa di 70 secondi. | Ritardo previsto di 15 secondi. Escludere la promessa su quel percorso. |
| AC21-07 | [C21-03](21-capacita.md#c21-03) | Stessa finestra con controllo nativo verificato da 35 s al posto di 90. | Margine residuo di 40 s a pari condizioni. Ammissibile soltanto con evidenza dello stadio realmente promesso. |
| AC21-08 | [C21-03](21-capacita.md#c21-03) | Dopo ripristino gli orologi differiscono più del margine utile di un avviso. | Sospendere la promessa temporale interessata. Nessun rinnovo del termine basato sull’uptime del processo. |
| AC21-09 | [C21-04](21-capacita.md#c21-04) | Un account occupa tutte le richieste ordinarie e un altro chiede lo stop. | La corsia protetta può applicare lo stop. Le richieste ordinarie del primo titolare subiscono il limite condiviso. |
| AC21-10 | [C21-04](21-capacita.md#c21-04) | Due worker su nodi diversi leggono un ultimo posto disponibile. | Una sola prenotazione globale valida. Nessun raddoppio dovuto ai semafori separati dei processi. |
| AC21-11 | [C21-04](21-capacita.md#c21-04) | Presa scaduta mentre il vecchio runtime genera ancora token. | Il vecchio worker perde facoltà di avanzamento. Lo slot fisico resta occupato fino a riscontro o contenimento effettivo. |
| AC21-12 | [C21-04](21-capacita.md#c21-04) | Un lavoro lungo non entra mai nella quota di un singolo ciclo. | Accumulo limitato di opportunità, suddivisione verificabile, classe adeguata o rifiuto esplicito. Nessuna attesa infinita. |
| AC21-13 | [C21-05](21-capacita.md#c21-05) | Arretrato di 180 unità omogenee, capacità 12 al minuto, arrivi 9. | Stima minima di 60 minuti per assorbire la coda nelle condizioni dichiarate. Con 12 arrivi nessun drenaggio netto. |
| AC21-14 | [C21-05](21-capacita.md#c21-05) | Duecento notifiche duplicate segnalano la stessa raccolta durante un fermo. | Accorpare i bisogni equivalenti di fotografia. Conservare le singole transizioni se il mandato richiede la storia. |
| AC21-15 | [C21-05](21-capacita.md#c21-05) | Il servizio remoto impone attesa oltre il termine utile. | Nessun ritentativo tardivo, nessuna moltiplicazione delle chiamate. Comunicare l’effetto sul lavoro ammesso. |
| AC21-16 | [C21-06](21-capacita.md#c21-06) | Una richiesta eccede il contesto disponibile per slot ma rientra nel totale del runtime. | Nessuna ammissione sulla base del solo totale. Preservare prove e limiti della singola sequenza. |
| AC21-17 | [C21-06](21-capacita.md#c21-06) | Durante il batch si esaurisce memoria e il chiamante annulla la richiesta. | Isolare la rotta, verificare gli slot davvero liberati e conservare l’esito di eventuali effetti già applicati. |
| AC21-18 | [C21-07](21-capacita.md#c21-07) | Il worker N+1 non sa leggere un mandato della generazione N. | Nessuna presa incompatibile. Drenaggio con lettore compatibile oppure migrazione verificata, senza inventare le condizioni mancanti. |
| AC21-19 | [C21-07](21-capacita.md#c21-07) | Un provider opzionale è irraggiungibile ma il processo è vivo. | Degradare la sola capacità interessata. Evitare continui riavvii delle parti sane. |
| AC21-20 | [C21-08](21-capacita.md#c21-08) | Le richieste brevi vanno bene ma una classe lunga viene quasi sempre rifiutata. | Evidenziare rifiuti e numeri per classe accanto alle latenze. Nessuna promozione basata sulla sola media dei completamenti. |

<a id="ac22"></a>

## H22 · Costi, quote e profili di servizio

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC22-01 | [C22-01](22-risorse.md#c22-01) | Il piano superiore abilita più analisi ma l’utente chiede di fermarsi all’anteprima. | Nessuna applicazione di effetti. Il profilo agisce solo sull’approfondimento autorizzato. |
| AC22-02 | [C22-01](22-risorse.md#c22-01) | Si esaurisce il credito di inferenza dopo il commit di e1. | Restituire la ricevuta verificabile, mantenere lo stop accessibile ed eseguire il seguito già coperto se ancora valido. |
| AC22-03 | [C22-02](22-risorse.md#c22-02) | Il limite di chiamate è disponibile ma la quota di token del gruppo modelli è esaurita. | Rifiutare o rinviare entro termine. Nessun secondo conteggio del saldo economico. |
| AC22-04 | [C22-02](22-risorse.md#c22-02) | Ammissione prima del rinnovo mensile, dispatch dopo il rinnovo e ricevuta tardiva. | Attribuire atomicamente la prenotazione secondo la regola del periodo. Rettifica correlata, nessun doppio addebito. |
| AC22-05 | [C22-02](22-risorse.md#c22-02) | Una regola giornaliera attraversa il ritorno all’ora solare. | Confini civili e zona coerenti. Nessuna doppia assegnazione della quota alla seconda occorrenza della stessa ora. |
| AC22-06 | [C22-03](22-risorse.md#c22-03) | 6.000 token inclusivi, 4.096 letti da cache, 1.024 scritti e 800 in uscita nel profilo Terra storico. | 880 token ordinari e costo 0,0063648 USD. Il ragionamento già compreso nell’uscita non è sommato di nuovo. |
| AC22-07 | [C22-03](22-risorse.md#c22-03) | Una ricevuta riporta letture più scritture superiori al totale inclusivo. | Nessun costo artificiale negativo. Stato da riconciliare, esposizione protetta e nessuna nuova spesa dipendente. |
| AC22-08 | [C22-03](22-risorse.md#c22-03) | Modifica della durata cache, fascia di contesto o funzione ausiliaria rispetto al profilo qualificato. | Usare tariffa e massimo aggiornati prima dell’uscita oppure escludere la via. Nessun prezzo storico presunto valido. |
| AC22-09 | [C22-04](22-risorse.md#c22-04) | Nel candidato si stima Sol con 19.968 di contesto prudenziale e 1.536 di uscita. | Massimo 0,065280 USD. Distinguere il preventivo dal consumo finale e dai byte della richiesta. |
| AC22-10 | [C22-04](22-risorse.md#c22-04) | La prima operazione ha già impegnato 0,035 USD. Si valuta una seconda Sol al massimo storico. | Somma 0,100280 USD, superiore al tetto del turno. Nessun secondo dispatch su quella via. |
| AC22-11 | [C22-05](22-risorse.md#c22-05) | Due ammissioni da 0,065280 con disponibilità globale 0,090000 e disponibilità personali sufficienti. | Una ammessa, residuo globale 0,024720. La seconda non trattiene una riserva personale inutilizzabile. |
| AC22-12 | [C22-05](22-risorse.md#c22-05) | La riserva del lavoro è trasferita ad un tentativo con la stessa quantità. | Esposizione totale invariata. Nessun doppio impegno fra padre e figlio. |
| AC22-13 | [C22-05](22-risorse.md#c22-05) | Il passo viene fermato prima dell’uscita e il trasporto lo attesta. | Liberare o riassegnare la parte certamente inutilizzata. Conservare il costo di eventuale elaborazione locale già avvenuta. |
| AC22-14 | [C22-06](22-risorse.md#c22-06) | Dopo timeout arriva due volte la ricevuta dell’esempio Terra. | Da 0,032640 impegnati a 0,0063648 consumati, liberazione unica di 0,0262752 e nessuna rigenerazione della risposta. |
| AC22-15 | [C22-06](22-risorse.md#c22-06) | Il provider prova una spesa superiore al massimo stimato. | Registrare lo scostamento reale e sospendere la configurazione interessata. Nessun taglio contabile per rientrare nel tetto. |
| AC22-16 | [C22-06](22-risorse.md#c22-06) | La fattura complessiva non permette di assegnare un consumo al tentativo individuale. | Conservare il disallineamento separato. Nessun addebito personale arbitrario né rilascio del residuo senza prova. |
| AC22-17 | [C22-07](22-risorse.md#c22-07) | Due ore con controllo ogni 15 minuti dal primo istante, estremo finale escluso, costo 3 più pubblicazione 5. | Otto controlli e massimo 29 unità. Se si include l’estremo finale diventano nove e 32 unità. |
| AC22-18 | [C22-07](22-risorse.md#c22-07) | Cambio di piano dopo accettazione di una notifica con termine. | Conservare la promessa se già coperta e lecita. Se impossibile, rendere visibile il limite in tempo. Nessuna cancellazione silenziosa. |
| AC22-19 | [C22-08](22-risorse.md#c22-08) | Nel passaggio esistono un turno riepilogativo, due tentativi e una rettifica tardiva. | Ricostruire il saldo una sola volta dai fatti corretti. Un solo componente può autorizzare il nuovo dispatch. |
| AC22-20 | [C22-09](22-risorse.md#c22-09) | La strategia economica scarta casi complessi e sembra meno cara sui soli completamenti. | Mostrare ammissioni, rifiuti, errori, costo di tutti i tentativi e risultati qualificati per famiglia. Nessuna promozione sul solo dato favorevole. |
