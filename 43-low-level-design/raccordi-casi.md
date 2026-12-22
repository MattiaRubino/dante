# 43 · Varianti trasversali del catalogo

[Quadro della revisione](../42-high-level-design/convergenza.md) · [Specifiche](raccordi.md) · [Criteri di qualifica](25-qualificazione.md#c25-01)

**22 dicembre 2026 · 30 varianti proposte.** Ogni riga varia uno scenario esistente. Manteniamo 484 ID di accettazione, senza contare due volte le famiglie riutilizzate. Le sigle V servono a indicare una variazione in questa pagina. Nessuna esecuzione o nuova registrazione nella suite applicativa. I valori sono costruzioni di progetto.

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
