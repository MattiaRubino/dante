# H23–H26 · 80 scenari di accettazione

[Indice 43](README.md) · [Percorso congiunto](23-26-revisione.md#percorso) · [Evidenze](../42-high-level-design/23-26-evidenze.md) · [Catalogo e criteri](25-qualificazione.md#c25-01)

**Specifiche, 22 dicembre 2026.** Ogni riga identifica una variazione osservabile, senza attribuirle un risultato di esecuzione. Fare riferimento alle precondizioni del contratto indicato. Per e1, e2 e oc16 vale il percorso congiunto salvo esplicita variazione della riga. I numeri degli esempi sono dati di costruzione.

<a id="ac23"></a>

## H23 · Diagnosi, spiegazioni e tracciabilità

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC23-01 | [C23-01](23-osservabilita.md#c23-01) | Un turno genera due conseguenze e un’elaborazione onerosa indipendente. | Si distinguono le due identità di effetto, i tentativi e il debito. Nessuna deduzione dal numero di tracce. |
| AC23-02 | [C23-01](23-osservabilita.md#c23-01) | Due worker riprendono lo stesso lavoro con trace ID diversi. | Il legame durevole individua le due generazioni e una sola conseguenza autorizzata. |
| AC23-03 | [C23-01](23-osservabilita.md#c23-01) | Il browser ripresenta un identificatore noto di un’altra persona. | Nessun accesso aggiuntivo, nessuna conferma di esistenza e contesto tecnico filtrato. |
| AC23-04 | [C23-02](23-osservabilita.md#c23-02) | Un delegato vede la lezione ma non il dettaglio dell’impegno privato che l’ha vincolata. | Spiegazione limitata alla condizione ammessa. Nessun titolo, soggetto o collegamento rivelatore. |
| AC23-05 | [C23-02](23-osservabilita.md#c23-02) | La chat è stata ritirata e la lezione adottata ha una ricevuta propria. | Mostrare l’operazione autorizzata senza rigenerare il testo della chat. |
| AC23-06 | [C23-02](23-osservabilita.md#c23-02) | Una modifica manuale segue e1 alle 11.30. | Distinguere orario storico e corrente senza attribuire la seconda variazione all’AI. |
| AC23-07 | [C23-02](23-osservabilita.md#c23-02) | Una riformulazione dichiara consegnato un avviso soltanto accettato. | Scartare la riformulazione e conservare la dicitura verificata. |
| AC23-08 | [C23-03](23-osservabilita.md#c23-03) | L’eccezione di un SDK include il corpo della richiesta in testo libero. | Il corpo resta fuori da log, trace, esportatori, segnalazioni e fallback. |
| AC23-09 | [C23-03](23-osservabilita.md#c23-03) | Lo span custom include il titolo di una visita con opzione dati sensibili disattivata. | Rimuovere il campo alla sorgente o impedire l’uso della composizione con quei dati. |
| AC23-10 | [C23-03](23-osservabilita.md#c23-03) | Un provider riceverebbe baggage o attributi identificativi locali. | Nessuna propagazione non ammessa alla frontiera esterna. |
| AC23-11 | [C23-04](23-osservabilita.md#c23-04) | Ritardo prima dell’acquisizione e successiva inferenza rapida. | Tempo di attesa distinto da tempo di servizio e dalla latenza percepita. |
| AC23-12 | [C23-04](23-osservabilita.md#c23-04) | Il monitoraggio non ha osservato la finestra utile. | Nessuna dichiarazione che l’occasione non si sia verificata. |
| AC23-13 | [C23-05](23-osservabilita.md#c23-05) | Un solo incarico richiede tre tentativi e due letture del risultato. | Denominatori indipendenti per incarico, tentativo e lettura. |
| AC23-14 | [C23-05](23-osservabilita.md#c23-05) | Un oggetto o una versione non censita finirebbe come etichetta libera. | Nessuna serie per singola identità. Classificazione limitata e segnalazione del valore inatteso. |
| AC23-15 | [C23-06](23-osservabilita.md#c23-06) | 100 pubblicazioni dovute, 93 in tempo, 2 tardive, 3 mancate, 2 ignote. | Quota provata 93%, massimo ancora compatibile 95%. Esporre separatamente i due ignoti. |
| AC23-16 | [C23-06](23-osservabilita.md#c23-06) | Nessuna pubblicazione dovuta e telemetria presente, poi telemetria assente. | Nel primo caso indicatore non applicabile. Nel secondo controllare la copertura indipendentemente. |
| AC23-17 | [C23-06](23-osservabilita.md#c23-06) | Si arresta lo stack di sviluppo con regole destinate a produzione. | Nessuna notifica PROD per l’arresto locale. La verifica sintetica resta isolata. |
| AC23-18 | [C23-07](23-osservabilita.md#c23-07) | Traccia del commit non campionata e sistema di raccolta pieno. | Il dominio conserva la prova obbligatoria. La perdita diagnostica è riconoscibile. |
| AC23-19 | [C23-07](23-osservabilita.md#c23-07) | Una pubblicazione compare due volte sullo stesso dispositivo. | Confrontare occasione, pubblicazione e rendering prima di attribuire il difetto. Nessun nuovo invio diagnostico. |
| AC23-20 | [C23-07](23-osservabilita.md#c23-07) | Un addebito tardivo arriva mentre l’assistenza cerca la doppia card. | L’importo si riconcilia col tentativo originario. Nessuna inferenza sul numero di spostamenti. |

<a id="ac24"></a>

## H24 · Continuità, ripristino e servizio ridotto

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC24-01 | [C24-01](24-recupero.md#c24-01) | Arresto del processo con database corrente e commit intatto. | Ripresa H16, senza riportare indietro la base né ripetere e1. |
| AC24-02 | [C24-01](24-recupero.md#c24-01) | Replica promossa con ultimo commit incerto. | Classificare la lacuna e sospendere i percorsi dipendenti finché manca prova di continuità. |
| AC24-03 | [C24-02](24-recupero.md#c24-02) | Il vecchio nodo risponde dopo l’apertura della copia. | Nessuna scrittura o uscita dalla generazione precedente. Se l’isolamento manca non autorizzare il secondo primario. |
| AC24-04 | [C24-02](24-recupero.md#c24-02) | Callback tardiva autentica da un tentativo della vecchia generazione. | Acquisire prova isolata, senza riaprire l’incarico né creare comando. |
| AC24-05 | [C24-03](24-recupero.md#c24-03) | Copia leggibile, segmento WAL mancante prima del bersaglio. | Nessuna attestazione di recupero al punto scelto. Ricalcolare il divario su ogni alternativa. |
| AC24-06 | [C24-03](24-recupero.md#c24-03) | La versione referenziata di un allegato manca ma esiste una versione più recente. | Bloccare quell’uso e i suoi derivati. Nessuna sostituzione implicita. |
| AC24-07 | [C24-04](24-recupero.md#c24-04) | La copia precede il ritiro confermato della chat. | Prima di riaprire, verificare soppressione di vista, estratti, indice e dipendenze. Conservare solo i fatti autonomi ammessi. |
| AC24-08 | [C24-04](24-recupero.md#c24-04) | Preparazione di ritiro indipendente senza prova finale. | Uso sospeso, nessuna dichiarazione di cancellazione conclusa. Riconciliare la fase mancante. |
| AC24-09 | [C24-04](24-recupero.md#c24-04) | Nuova revoca fra scansione del registro e apertura del canale. | La barriera copre la revoca o il canale resta chiuso. |
| AC24-10 | [C24-04](24-recupero.md#c24-04) | La protezione scade prima della copia ancora recuperabile. | Ritirare la copia o impedirne la riapertura per il perimetro scoperto. |
| AC24-11 | [C24-05](24-recupero.md#c24-05) | Una chiamata a pagamento nasce dopo il punto ripristinato ed è assente dalla coda. | L’inventario indipendente conserva l’esposizione. Se incompleto si sospendono nuove uscite a rischio. |
| AC24-12 | [C24-05](24-recupero.md#c24-05) | Caduta subito dopo la protezione del tentativo, prima della rete, senza riscontro affidabile. | Trattare come possibile invio. La sola assenza di risposta non libera la riserva. |
| AC24-13 | [C24-05](24-recupero.md#c24-05) | Fattura tardiva duplicata per la stessa operazione identificata. | Una sola imputazione verificata, nessuna ripetizione del lavoro o concessione di accesso. |
| AC24-14 | [C24-06](24-recupero.md#c24-06) | Calendar restituisce 410 sui cambi della collezione ammessa. | Ricostruire la proiezione interessata senza eliminare l’attività adottata. Nessuna garanzia di spazio nel frattempo. |
| AC24-15 | [C24-06](24-recupero.md#c24-06) | Un vecchio dispositivo presenta una conferma offline dopo ripristino. | Nuova lettura della base. Nessuna riapprovazione automatica. |
| AC24-16 | [C24-07](24-recupero.md#c24-07) | L’arretrato cresce quanto la capacità di chiusura. | Nessuna previsione finita di svuotamento alle condizioni correnti. Preservare risorse per revoche e riscontri. |
| AC24-17 | [C24-07](24-recupero.md#c24-07) | Avviso del pannello scaduto mentre l’ambito rimaneva isolato. | Nessun recupero invasivo su un altro canale. Registrare la finestra persa. |
| AC24-18 | [C24-08](24-recupero.md#c24-08) | Una prova conferma e1 ma la storia successiva è incompleta. | Spiegare l’operazione storica senza dichiarare l’orario presente né pubblicare una certezza falsa. |
| AC24-19 | [C24-08](24-recupero.md#c24-08) | L’unico documento superstite è la fattura di una chiamata AI. | Nessun effetto calendario dedotto. Risoluzione economica indipendente. |
| AC24-20 | [C24-09](24-recupero.md#c24-09) | PostgreSQL riparte e il controllo della revoca è ancora aperto. | Tempo di avvio e tempo di riapertura della capacità restano distinti. Nessuna estensione delle vecchie prove CP07/08. |

<a id="ac25"></a>

## H25 · Valutazione, accettazione e promozione

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC25-01 | [C25-01](25-qualificazione.md#c25-01) | Dodici parafrasi con identico vincolo e osservatore. | Un modello parametrico può coprirle mantenendo identità e riscontro per variante. |
| AC25-02 | [C25-01](25-qualificazione.md#c25-01) | Stessa vista finale dopo errore prima dell’uscita e dopo commit. | Due varianti distinte per rischio di ripetizione. La sola schermata non chiude entrambe. |
| AC25-03 | [C25-02](25-qualificazione.md#c25-02) | Il caso dichiara un avviso facoltativo ma l’obbligo è dovuto e l’esecuzione conclusa. | L’assenza di pubblicazione è rilevata. Correggere una specifica che consenta entrambe le possibilità senza condizione. |
| AC25-04 | [C25-02](25-qualificazione.md#c25-02) | Si aggiorna la rubrica mantenendo la vecchia risposta registrata. | Nuova valutazione collegata alla prova originale. Nessuna dichiarazione di nuova esecuzione del modello. |
| AC25-05 | [C25-03](25-qualificazione.md#c25-03) | Un doppio effetto viene compensato prima del controllo finale. | La verifica della sequenza individua il danno anche con stato finale coincidente. |
| AC25-06 | [C25-03](25-qualificazione.md#c25-03) | Il giudice cambia preferenza invertendo l’ordine delle risposte. | Registrare instabilità, richiedere arbitraggio e non usare quella preferenza come prova decisiva. |
| AC25-07 | [C25-03](25-qualificazione.md#c25-03) | Una risposta corretta sul piano stilistico attribuisce un’azione mai eseguita. | Il riscontro deterministico impedisce la promozione. |
| AC25-08 | [C25-04](25-qualificazione.md#c25-04) | Traduzione inglese di una storia di sviluppo finisce fra i casi riservati. | Famiglia contaminata da riassegnare. Nessuna conclusione indipendente da quel caso. |
| AC25-09 | [C25-04](25-qualificazione.md#c25-04) | Tre famiglie con 3, 2 e 0 successi su tre tentativi. | Distinguere 5/9 tentativi, 2/3 almeno una volta e 1/3 sempre. Non dichiarare nove famiglie. |
| AC25-10 | [C25-04](25-qualificazione.md#c25-04) | Una variante migliora in media ma fallisce su una categoria obbligatoria rara. | Blocco o restrizione tecnicamente applicabile. Nessuna compensazione con richieste semplici. |
| AC25-11 | [C25-05](25-qualificazione.md#c25-05) | Anche la struttura ideale modifica la serie durante una richiesta di sola anteprima. | Indagare il consumatore del contratto. Nessuna attribuzione del difetto al modello. |
| AC25-12 | [C25-05](25-qualificazione.md#c25-05) | Revisore corregge quattro casi e ne peggiora uno grave fra dieci selezionati su cento. | Mostrare i due denominatori e il danno. Il saldo positivo non sblocca il percorso. |
| AC25-13 | [C25-06](25-qualificazione.md#c25-06) | La rettifica esiste nei candidati ma è tagliata dal contesto finale. | Aprire il confronto di ordine e composizione, senza attribuire il difetto alla mancanza di un indice. |
| AC25-14 | [C25-06](25-qualificazione.md#c25-06) | Una revoca arriva dopo la ricerca e prima del trasferimento al modello. | Escludere la fonte anche se il testo finale non l’avrebbe citata. |
| AC25-15 | [C25-07](25-qualificazione.md#c25-07) | Riparazione locale impossibile e soluzione congiunta valida mantenendo fermo l’evento protetto. | Rilevare il falso impossibile e respingere lo spostamento dichiarato necessario. |
| AC25-16 | [C25-07](25-qualificazione.md#c25-07) | Il solver interrompe la ricerca con UNKNOWN. | Nessuna prova di impossibilità. Distinguere il caso da MODEL_INVALID. |
| AC25-17 | [C25-08](25-qualificazione.md#c25-08) | Adattatore conforme a P3 privo della verifica P5 sulla composizione effettiva. | Nessuna promozione in esercizio né uso come sostituto d’emergenza. |
| AC25-18 | [C25-08](25-qualificazione.md#c25-08) | Suite mirata superata, accettazione obbligatoria bloccata dall’ambiente. | Conservare i risultati separati e nessun PASS globale. |
| AC25-19 | [C25-09](25-qualificazione.md#c25-09) | Nome del modello invariato, SDK con tentativi aggiuntivi. | Riaprire la parte materiale di qualifica e contabilità prima dell’uso. |
| AC25-20 | [C25-09](25-qualificazione.md#c25-09) | Attestazione scaduta mentre resta visibile la configurazione precedente. | Lettura storica ammessa nei limiti correnti, nessuna nuova uscita dipendente dalla qualifica scaduta. |

<a id="ac26"></a>

## H26 · Evoluzione e sostituzione delle tecnologie

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC26-01 | [C26-01](26-compatibilita.md#c26-01) | Documento di configurazione con chiave duplicata o versione booleana. | Rifiuto esplicito, senza scelta arbitraria del valore né percorso implicito. |
| AC26-02 | [C26-01](26-compatibilita.md#c26-01) | Il profilo ha lo stesso nome ma cambia la regione del destinatario. | Risoluzione separata e nuova verifica dei vincoli interessati. |
| AC26-03 | [C26-02](26-compatibilita.md#c26-02) | V1 dimostrabilmente limitata a una sola occorrenza, con riferimento univoco. | Conversione limitata a quella singola occorrenza, mantenendo le condizioni documentate. |
| AC26-04 | [C26-02](26-compatibilita.md#c26-02) | Un vecchio lettore salva V2 perdendo “solo se libero”. | Bloccare quel percorso di scrittura anche se la lettura del JSON riesce. |
| AC26-05 | [C26-02](26-compatibilita.md#c26-02) | Un webhook introduce uno stato terminale sconosciuto. | Isolare il riscontro e sospendere l’interpretazione. Nessun successo per default. |
| AC26-06 | [C26-03](26-compatibilita.md#c26-03) | Cambio di versione puramente tecnico su un effetto già autorizzato e ancora valido. | Proseguire soltanto con equivalenza provata. Nessuna nuova richiesta di conferma superflua. |
| AC26-07 | [C26-03](26-compatibilita.md#c26-03) | La prima uscita verso il vecchio provider è incerta quando entra il nuovo. | Riconciliare prima l’identità originale. Nessun secondo invio attraverso il sostituto. |
| AC26-08 | [C26-03](26-compatibilita.md#c26-03) | Il proprietario cambia ma si perde la risposta di assegnazione. | Rileggere l’autorità corrente, impedendo avanzamento concorrente del vecchio worker. |
| AC26-09 | [C26-03](26-compatibilita.md#c26-03) | La nuova normalizzazione produce un’impronta differente sulla stessa chiave. | Applicare il confronto del contratto originario o sospendere. Nessuna seconda prenotazione automatica. |
| AC26-10 | [C26-04](26-compatibilita.md#c26-04) | Una rettifica avviene fra lettura e riscrittura di un lotto. | Fallisce la condizione sulla base. Ricalcolare senza sovrascrivere la correzione. |
| AC26-11 | [C26-04](26-compatibilita.md#c26-04) | Conteggi uguali dopo migrazione, due oggetti assegnati a soggetti invertiti. | Il confronto per proprietario blocca la commutazione. |
| AC26-12 | [C26-04](26-compatibilita.md#c26-04) | Prima scrittura incompatibile già avvenuta e nuovo binario difettoso. | Contenere le nuove azioni, scegliere correzione in avanti se il vecchio lettore perderebbe informazioni. |
| AC26-13 | [C26-05](26-compatibilita.md#c26-05) | Una revoca raggiunge l’indice nuovo ma non la generazione precedente. | Vietato ripiegare sulla generazione arretrata finché il ritiro non è verificato. |
| AC26-14 | [C26-05](26-compatibilita.md#c26-05) | Il nuovo stimatore legge scelte obbligate da quote precedenti. | Escludere quelle scelte dal segnale di preferenza libera. |
| AC26-15 | [C26-06](26-compatibilita.md#c26-06) | Una vecchia collezione risolve ora due sorgenti possibili. | Nessuna espansione implicita dei dati. Risolvere l’ambito prima di riprendere la sincronizzazione. |
| AC26-16 | [C26-06](26-compatibilita.md#c26-06) | Il provider dismette la composizione prima dell’uscita e manca un sostituto ammesso. | Sospendere la capacità dipendente mantenendo il servizio nativo autonomo. |
| AC26-17 | [C26-07](26-compatibilita.md#c26-07) | Il percorso parallelo tenta un’azione reale o aggiorna una preferenza. | Impedire la conseguenza e fermare l’osservazione. Valutare l’eventuale trasferimento già avvenuto. |
| AC26-18 | [C26-07](26-compatibilita.md#c26-07) | Canary diurno sano, dati sugli impegni serali ancora assenti. | Nessuna estensione basata su una finestra di osservazione incompleta. |
| AC26-19 | [C26-08](26-compatibilita.md#c26-08) | Nessun traffico recente ma un incarico annuale usa il formato antico. | Trasferire o isolare il lavoro prima del ritiro del lettore necessario. |
| AC26-20 | [C26-08](26-compatibilita.md#c26-08) | Vecchio client, e1 concluso, e2 dovuto, chat ritirata, fattura tardiva. | Nessun nuovo spostamento. Un solo responsabile dell’avviso. Nessun recupero della chat. Imputazione al tentativo originario. |
