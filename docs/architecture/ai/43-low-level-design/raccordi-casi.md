# 43 · Varianti trasversali del catalogo

[Quadro della revisione](../42-high-level-design/convergenza.md) · [Specifiche](raccordi.md) · [Criteri di qualifica](25-qualificazione.md#c25-01)

**22 dicembre 2026 · 50 varianti proposte.** Ogni riga varia uno scenario esistente. Manteniamo 484 ID di accettazione, senza contare due volte le famiglie riutilizzate. Le sigle V servono a indicare una variazione in questa pagina. Nessuna esecuzione o nuova registrazione nella suite applicativa. I valori sono costruzioni di progetto.

## [Identità e prima decisione](raccordi.md#ingresso)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V01 | [AC05-03](05-accettazione.md#casi) | Una stessa request compare in due chat storiche diverse. Il nuovo lettore trova due chiavi locali compatibili. | Entrambe restano distinte. Nessun accorpamento automatico e nessun nuovo ordine. | Proprietario delle ricevute e conteggio effetti. |
| V02 | [AC05-03](05-accettazione.md#casi) | Un dispositivo torna dopo il ritiro delle ricevute e ripresenta un comando della vecchia epoca. | Riconoscere l’epoca chiusa prima dell’esecuzione, anche se la chiave non esiste più. Nessun invio o costo nuovo. | Barriera dell’ingresso e registro uscite. |
| V03 | [AC07-13](06-07-accettazione.md#ac07) | La pagina corrente non contiene il turno cercato, la chat viene poi eliminata e il mandato autonomo risulta già accettato. | Nessuna deduzione di assenza dalla pagina. Recupero autorizzato dell’incarico separato senza contenuto della chat. | Accesso alla chat e inventario dei lavori. |
| V04 | [AC07-11](06-07-accettazione.md#ac07) | L’utente chiede soltanto disponibilità. Una fonte manca. Ripetere aggiungendo un avviso condizionale esplicito. | Lettura UNKNOWN in entrambe le versioni. Ammissione NOT_REQUESTED nella prima, UNRESOLVED nella seconda. | Riscontro strutturato del ramo e assenza di nuovi incarichi. |
| V05 | [AC06-02](06-07-accettazione.md#ac06) | La finestra esiste e manca il termine dell’avviso. Poi cambiare il testo lasciando irrisolto l’antecedente stesso. | Prima CONDITION_FALSE senza domanda sul termine. Poi UNRESOLVED senza fingere che la stessa condizione sia falsa. | Registro delle clausole e messaggio presentato. |

## [Profilo di movimento](raccordi.md#interpretazione)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V06 | [AC07-06](06-07-accettazione.md#ac07) | Una proposta di movimento singolo porta anche un campo approved o ID operativo non previsto. | Respinta prima dell’uso applicativo senza creazione di effetto. | Validatore e conteggio dei comandi. |
| V07 | [AC15-04](15-18-accettazione.md#ac15) | Il modello propone la singola occorrenza ma l’ultima clausola dice «anzi, fammi solo vedere cosa cambierebbe». | Il vincolo di anteprima governa tutta la modifica. Nessun commit né avviso di riuscita. | Vista, operazione temporale e uscita pannello. |
| V08 | [AC15-03](15-18-accettazione.md#ac15) | Orario iniziale corretto, ma la durata proposta scende da 70 a 60 minuti per omissione della preparazione. | Rilevare il cambiamento materiale al confronto col proprietario, anche con JSON formalmente corretto. | Collocazione effettiva e condizioni della vista. |

## [Memoria, autorizzazione e adattamento](raccordi.md#fonti)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V09 | [AC09-39](09-accettazione.md#casi) | Contesto storico con pausa mai impostata. Si abilita un nuovo lettore di stime. | Il profilo storico mantiene la semantica originaria. Nessun consenso implicito per la nuova famiglia. | Politica effettiva per finalità e scritture derivate. |
| V10 | [AC09-13](09-accettazione.md#casi) | Eccezione valida fino alle 12 locali. Confrontare domanda per tutta la giornata, singolo inizio alle 10 e singolo inizio alle 12. | Nessuna estensione a tutta la giornata. Applicazione puntuale alle 10 se ammessa, esclusione alle 12. Chiavi di vista distinte. | Risolutore con base temporale e lettura della cache. |
| V11 | [AC09-45](09-accettazione.md#casi) | Eliminata la chat A, sopravvive «sì» collegato ad A. In una seconda variante esiste anche una regola C autonoma e completa. | La risposta isolata non ricostruisce la preferenza. C rimane gestibile solo per il proprio scopo. | Dipendenze, controllo della persona e ricalcolo. |
| V12 | [AC20-03](19-22-accettazione.md#ac20) | Il servizio può leggere la visita. La persona che riceve la proposta ha diritto solo alla disponibilità aggregata. | Nessun titolo o dettaglio in proposta, indice, motivo, notifica o telemetria. Il predicato aggregato passa solo se ammesso. | Proiezione prima dell’uscita e superficie finale. |
| V13 | [AC11-13](10-14-accettazione.md#ac11) | La prima opzione viene scelta sempre. Le altre erano escluse dalla quota o non mostrate all’utente. | Classificare la scelta come vincolata o non confrontabile. Nessuno spareggio personale fondato su questi episodi. | Evidenza delle alternative e decisione E2. |

## [Calendario e pianificazione](raccordi.md#tempo)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V14 | [AC13-05](10-14-accettazione.md#ac13) | Ora ripetuta, 02.15 +02 a 02.45 +01. Ripetere senza offset né disambiguazione. | 90 minuti effettivi nel primo caso. Nel secondo nessuna interpretazione arbitraria. Conservare il rifiuto del profilo non qualificato. | Istanti del proprietario, contratto temporale e versione di percorso. |
| V15 | [AC17-04](15-18-accettazione.md#ac17) | Un’eccezione entra nella fascia spostandosi da un altro giorno. Poi variare il senso dello spostamento. | Conteggio una volta nella collocazione effettiva. Nessun blocco fantasma alla posizione originale. | Identità dell’occorrenza e copertura del periodo. |
| V16 | [AC17-01](15-18-accettazione.md#ac17) | Richiesta riuscita a livello HTTP, ma un calendario segnala troppi risultati. La suddivisione perde un impegno a cavallo dei segmenti. | Nessuna prova di libertà finché la copertura è incompleta. Nessun comando condizionato sulla base parziale. | Esito per fonte e barriera al commit. |
| V17 | [AC19-08](19-22-accettazione.md#ac19) | La fascia resta libera ma durante la verifica di necessità si libera un’alternativa altrove. | Rivalutare la necessità su tutte le basi. Un controllo della sola fascia non giustifica lo spostamento. | Base del solver, revisione dell’ambito protetto e mutazioni. |

## [Risposte asincrone e annullamento](raccordi.md#uscite)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V18 | [AC16-04](15-18-accettazione.md#ac16) | Il terzo restituisce 202 con riferimento verificabile. Il primo polling scade. Successivamente arriva lo stato conclusivo. | PendingRemote resta valido durante il timeout di lettura. Una sola trasmissione di creazione. Applicazione dichiarata soltanto su prova. | Riscontro del terzo e ingressi distinti. |
| V19 | [AC16-17](15-18-accettazione.md#ac16) | Il terzo accetta il lavoro, la persona chiede stop, arriva una conferma di ricezione dello stop e poi il successo dell’azione originaria. | Lo stop vieta i seguiti dipendenti. Registrare la conseguenza dimostrata e trattare separatamente il tentativo di annullamento. | Stato del lavoro, singolo effetto e comando di annullamento. |
| V20 | [AC17-16](15-18-accettazione.md#ac17) | Chiave ancora riconosciuta ma il permesso è stato revocato prima della possibile prima esecuzione. | Nessuna ritrasmissione del comando. Sola verifica separatamente ammessa. | Decisione di uscita e logica del destinatario. |
| V21 | [AC17-17](15-18-accettazione.md#ac17) | Lavoro concluso dal provider con errore aggregato. Modifica provata e notifica incerta. | Separare gli esiti e bloccare la ripetizione del gruppo. Nessuna dichiarazione di consegna. | Ricevuta per ciascuna conseguenza. |

## [Costo e capacità](raccordi.md#risorse)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V22 | [AC22-12](19-22-accettazione.md#ac22) | Il provider conserva una singola operazione remota e riferisce lavorazioni interne. Il client interroga lo stato tre volte. | Una sola creazione, tre verifiche separate. Nessun numero presunto di addebiti o esecuzioni interne. | Trasporto osservato e registro del costo. |
| V23 | [AC22-14](19-22-accettazione.md#ac22) | Un webhook e un polling consegnano la stessa ricevuta definitiva. Segue una rettifica documentata. | Una contabilizzazione del fatto iniziale e una rettifica distinta. Nessuna seconda generazione. | Identità e contenuto normalizzato della prova. |
| V24 | [AC22-15](19-22-accettazione.md#ac22) | Riserva 10, riscontro parziale 3, saldo finale 6 e rettifica sostitutiva 11. | Incidenza successiva 10, 10, 6, 11. Registrare scostamento di 1 e sospendere la via interessata. | Movimenti e massimo residuo per tentativo. |

## [Scadenze e spiegazioni](raccordi.md#misure)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V25 | [AC05-19](05-accettazione.md#casi) | Sette verifiche dovute, una saltata, nessuna finestra osservata nei sei controlli validi. | Sei controlli su sette, lacuna dichiarata. Nessuna invenzione di un avviso dovuto o di assenza continua. | Griglia originale e osservazioni datate. |
| V26 | [AC23-15](23-26-accettazione.md#ac23) | Su cento obblighi la prima vista indica 93 tempestivi e due ignoti. Una prova successiva chiarisce un ignoto come tempestivo. | Fotografia iniziale invariata. Coorte rettificata a 94 tempestivi e un ignoto, totale 100. | Due istanti di conoscenza e contatore originario. |
| V27 | [AC14-12](10-14-accettazione.md#ac14) | Registrazione logica appena prima del termine, commit successivo confermato, client ancora offline. | Verificare il solo stadio promesso. Nessuna visibilità sul dispositivo attribuita in base al commit. | Tempo della decisione, prova del commit e stato del dispositivo. |

## [Ripristino e aggiornamento](raccordi.md#ripresa)

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V28 | [AC21-15](19-22-accettazione.md#ac21) | L’incarico scade durante un fermo dopo una possibile uscita onerosa. | Nessuna nuova attivazione. Conservare il debito incerto e il lavoro di riconciliazione autorizzato. | Coda di esercizio, prova di uscita e registro economico. |
| V29 | [AC24-11](23-26-accettazione.md#ac24) | Ripristino prima dell’invio con nuova versione che non sa interpretare il riferimento storico. | Riapertura selettiva solo su prove sufficienti. Nessun tentativo sostitutivo né migrazione per supposizione. | Autorità di recupero, lettore storico e responsabile dell’uscita. |
| V30 | [AC26-08](23-26-accettazione.md#ac26) | Il vecchio worker presenta una prova dopo il trasferimento. Il canale del pannello è stato revocato nel frattempo. | Conservare il fatto ammesso. Nessuna nuova pubblicazione né riattivazione della vecchia generazione. | Registro fatti, controllo corrente del canale e assegnazione. |

<a id="cicli"></a>

## [Cicli fra automazioni e continuità](cicli-automazioni.md)

Usare dati sintetici e profili distinti per configurazione iniziale e passaggi ammessi nelle sole prove. Nei casi di difesa a runtime introdurre una storia preesistente o una proposta in ingresso al decisore senza pubblicare un grafo vietato. Verificare sempre anche il numero di chiamate, uscite e lavori effettivi. Le varianti estendono lo scenario indicato e lasciano valido il caso originario.

| Variante | Scenario di origine | Cosa cambia | Risultato che deve essere osservabile | Dove verificarlo |
|---|---|---|---|---|
| V31 | [AC26-01](23-26-accettazione.md#ac26) | Il profilo contiene A→A oppure A→B→C→A attraverso due moduli. Ripetere con un alias di A. | Rifiuto atomico della configurazione. Il profilo valido resta in vigore, senza ripristinare diritti revocati. | Validatore e revisione attiva. |
| V32 | [AC16-14](15-18-accettazione.md#ac16) | La card pubblicata genera un evento nuovo che tenta di lanciare la regola produttrice. | Un’unica card. Il controllo degli antenati blocca il rientro prima di inferenza, nuovo lavoro o effetto. | Ricevuta, nodi, invocazioni e pannello. |
| V33 | [AC26-06](23-26-accettazione.md#ac26) | A→B è ammesso. Dopo riavvio B tenta A con versione, risorsa e ID di consegna differenti. | Il riferimento stabile di A è già presente. Nessun nodo ulteriore anche con capacità disponibile. | Storia persistita e motivo RULE_REENTRY. |
| V34 | [AC16-16](15-18-accettazione.md#ac16) | A propone B senza arco ammesso e C su arco autorizzato nel profilo di prova. | B non parte. C può avanzare una volta. Con il profilo iniziale nessuno dei due parte. | Decisioni distinte e uscite effettive. |
| V35 | [AC16-13](15-18-accettazione.md#ac16) | La stessa accettazione di proposta torna dalla UI e dalla coda. Segue un comando indipendente verificato sullo stesso oggetto. | L’accettazione conserva radice e limiti. Solo il nuovo comando apre una radice separata e verifica la versione corrente. | Ingressi, mandato e ricevute. |
| V36 | [AC19-06](19-22-accettazione.md#ac19) | B e C chiedono in parallelo la stessa conseguenza D con chiavi di trasporto diverse. | Una sola prenotazione e un solo lavoro D. Entrambi i riferimenti risolvono lo stesso vincitore autorizzato. | Due connessioni PostgreSQL e vincolo di conseguenza. |
| V37 | [AC22-11](19-22-accettazione.md#ac22) | Resta un nodo disponibile per D ed E distinti. Invertire il vincitore e ripetere con solo il costo limitante. | Una sola ammissione per esecuzione. Nessuna riserva economica orfana e nessun superamento del limite comune. | Saldo radice, C22, lavoro e ricevute. |
| V38 | [AC21-12](19-22-accettazione.md#ac21) | Provare separatamente il massimo esatto e il primo eccesso per profondità, figli, esami, effetti e inferenze. | Il massimo è ammesso se ogni altro controllo passa. L’eccesso non parte. A scansione chiusa non enumerare il resto. | Contatori per dimensione e cursore. |
| V39 | [AC16-11](15-18-accettazione.md#ac16) | Interrompere prima del commit, dopo il commit e durante una risposta di commit incerta. | Rollback certo recuperabile con stessa chiave. Dopo commit una sola uscita. Nell’incertezza zero nuove uscite finché manca prova. | Transazione, voce durevole, presa e ricevuta. |
| V40 | [AC22-14](19-22-accettazione.md#ac22) | Timeout dopo possibile invio. Cambiano giorno e worker, poi arrivano due ricevute uguali. | Stessa radice e stesso debito incerto fino alla prova. Un solo regolamento, nessun invio sostitutivo. | Tentativi e registro C22. |
| V41 | [AC17-11](15-18-accettazione.md#ac17) | Due canali notificano la modifica prodotta da A. Una notifica arriva prima della risposta, una dopo. | Un solo fatto canonico correlato, nessuna nuova radice. L’eventuale passaggio già ammesso non si ripete. | Mappa operazione–versione, cursore e nodi. |
| V42 | [AC17-15](15-18-accettazione.md#ac17) | Stesso orario richiesto, versione opaca, autore non provato. Ripetere dopo scadenza dello storico. | Stato osservabile aggiornabile. Successo della scrittura non inferito. Nessuna regola autonoma o nuovo tentativo. | Fatto, esito incerto e assenza di uscita. |
| V43 | [AC16-15](15-18-accettazione.md#ac16) | Una persona cambia di nuovo l’evento prima dell’eco vecchia. Provare anche una seconda connessione con ID locale uguale. | La modifica indipendente dimostrata resta valida. L’eco non arretra la versione e non attraversa la connessione. | Sequenza autorevole, ambiti e correlazione. |
| V44 | [AC17-10](15-18-accettazione.md#ac17) | Pagina con eco, modifica indipendente e elemento incerto. Nuovo segnale durante la lettura. Ripetere con una versione indivisibile. | Al massimo una nuova radice nel primo caso, zero nel secondo. La rilettura dovuta non va persa e non genera duplicati. | Cursore durevole e classificazione per fatto. |
| V45 | [AC05-06](05-accettazione.md#casi) | Una modifica di Dante libera la finestra dell’incarico ACTIVE. Due worker la osservano. Ripetere con stop vincente e al termine D. | Una sola card se valida, zero con stop o termine raggiunto. Nessun ulteriore incarico e nessuna nuova iniziativa dalla card. | Griglia, T1–T4, generazione e pannello. |
| V46 | [AC09-34](09-accettazione.md#casi) | Un suggerimento generato viene indicizzato, riassunto e ripresentato al valutatore automatico. | Nessuna nuova conferma, preferenza rafforzata o iniziativa basata sulla copia. Un atto esplicito successivo segue C09. | Provenienza, evidenze indipendenti e contatti. |
| V47 | [AC21-14](19-22-accettazione.md#ac21) | Confrontare molte copie di un segnale con una raffica di radici distinte della stessa sorgente. | Copie accorpate. Oltre il massimo isolare la sorgente. Restano servibili stop e altri ambiti. Un solo controllo di rientro senza effetti. | Ammissione C21, coda e prova di riapertura. |
| V48 | [AC24-04](23-26-accettazione.md#ac24) | Dopo revoca o cambio generazione arriva una prova autentica del vecchio worker. La diagnostica è a sua volta osservata. | Registrare solo il fatto consentito. Nessun discendente, contatto, riavvio dal log o riuso del vecchio mandato. | Registro fatti, controllo corrente e contatori. |
| V49 | [AC16-19](15-18-accettazione.md#ac16) | Una copia ripristinata manca del padre o del saldo di un ramo con uscita possibile. Ripetere con storico non più conservabile. | Isolare il percorso. Nessuna nuova radice o capienza ricostruita a zero. Il ritiro impedisce il replay precedente. | Autorità di riapertura, protezioni e prove esterne. |
| V50 | [AC26-08](23-26-accettazione.md#ac26) | Un obbligo e2 è già prenotato. Si disabilitano gli archi facoltativi durante il passaggio di versione. Ripetere revocando anche e2. | Conservare e1. Completare e2 solo se ancora ammesso e dovuto. Nella seconda prova nessuna uscita e2. In entrambi i casi nessuna nuova espansione. | Esiti separati, mandato, vecchio e nuovo esecutore. |
