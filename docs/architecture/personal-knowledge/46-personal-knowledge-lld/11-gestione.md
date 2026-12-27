# 46.11 · Contratto di consultazione, modifica e ritiro

[HLD](../45-personal-knowledge-hld/10-gestione.md) · [K07–12](01-contratti.md) · [PK110–119](../47-personal-knowledge-integration/06-prove.md)

## K39 · Separare inventario, dettaglio e spiegazione

Nel Profilo mantenere insieme i campi della stessa attività o serie, con la regola efficace prima della rispettiva base. L’ordine di presentazione non modifica le revisioni né il destinatario dei comandi. Le dichiarazioni e le deduzioni che accompagnano la prima pagina non si ricalcolano né si ripetono nelle continuazioni. La motivazione di un orario appartiene alla decisione della chat, separata dai dati oggi consultabili.

[memory/api.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/api.py#L117-L216) espone le operazioni memoryList e memoryApply. Il lettore delle attività richiede 26 elementi per mostrarne fino a 25 e sapere se esiste un seguito. Il limite di 100 campi del riepilogo in chat è un’altra unità. Non riciclare il conteggio della chat per selezionare voci da rimuovere. Conservare il contratto esistente per i client correnti. Per la copertura estesa specificare prima le seguenti proiezioni logiche, senza imporre nuovi endpoint.

| Proiezione | Ingresso minimo | Risposta e limiti |
|---|---|---|
| Elenco | Ambito autorizzato, testo facoltativo, famiglia, stato, uso, fonte, periodo con asse esplicito, ordine e cursore | ID opaco, revisione, tipo, titolo e sintesi leciti, stato, validità, controlli consentiti, seguito e copertura. Totale esatto solo se disponibile |
| Dettaglio | ID, revisione nota, data di interesse | Valore sottostante ed effettivo, storia ammessa, dipendenze pertinenti, comandi consentiti e ragioni visibili |
| Spiegazione | Riferimento autorizzato alla decisione e impiego | Elementi realmente usati distinguibili da quelli disponibili oggi. Se la prova non è disponibile non mostrare estratti obsoleti |
| Anteprima | Operazione, bersagli espliciti o selezione fissata, ambito, revisioni | Effetti separati per dominio, dipendenze da invalidare, elementi conservati e conferma legata all’insieme |
| Modifica | Operazione, base attesa, scelta e chiave di ripetizione | Ricevuta minimale, stato verificato, nuova revisione e indicazione di rilettura. La ricevuta non concede accessi ulteriori |

Il server ricava account, persona e autorizzazioni dalla sessione verificata. Un controllo visibile indica una possibilità al momento della lettura. Ogni comando rivalida il diritto e lo stato. Consentire il diritto di rimozione dove previsto anche se l’uso personalizzato è sospeso.

## K40 · Ricerca, ordinamento e scala

Per la [lista nativa](../../../workstreams/44-implementation-plan/registro.md#ciclo-conoscenza) calcolare nel database un’impronta dell’insieme autorizzato ordinato dopo la ricerca e prima della pagina. Includere identità, tipo di bersaglio, stato di ritiro e titolo. Il cursore v6 lega anche questa impronta. Se un titolo cambia fuori pagina, verificare sia i cambi di appartenenza ai risultati sia i cambi di testo visibile. Un titolo estraneo all’insieme prima e dopo la modifica lascia valida la continuazione. Per misurare il costo considerare l’insieme filtrato completo anche con risposte da 25 voci.

**Perimetro approvato.** La [decisione su Cerca](../45-personal-knowledge-hld/10-gestione.md) rinvia filtri e selezione multipla anche per K41–42. Il campo facoltativo `search` di `memoryList` è ammesso solo per la vista personale. Usare il corpo della richiesta privata, fino a 120 caratteri come nella ricerca conversazioni. Confrontare il nome dell’attività autorizzata per sottostringa letterale, ignorando maiuscole e spazi ripetuti. Applicare la ricerca prima del limite di pagina e vincolare la continuazione al termine normalizzato. Conservare l’ordine nativo delle attività. Nessun recupero di messaggi o ricerca nei titoli delle chat.

Le dichiarazioni di orario e le deduzioni sono proiezioni di profilo già disponibili sulla prima pagina. Il client confronta le etichette localizzate e l’orario mostrato. Il termine non entra nella chiave della cache condivisa. Cambiando termine si riparte dalla prima pagina. Una risposta tardiva non può popolare la vista successiva. Le azioni generali restano nella vista completa, fuori dai risultati.

Per la vista estesa proporre ordinamento stabile per ultima modifica decrescente e ID stabile crescente a parità. Dopo (m,i) cercare modifica minore di m oppure uguale con ID maggiore di i. Mantenere l’ordine nativo delle attività sul percorso esistente. Per la lista nativa includere nel cursore il primo istante successivo di attivazione o scadenza delle regole della persona, anche fuori dalla pagina corrente. Legare il cursore a vista, soggetto, filtro normalizzato, ordinamento, revisione, generazione dei diritti, fuso e confini temporali pertinenti. Scadenza di una regola durante la lettura rende obsoleta una pagina filtrata per stato anche senza scritture. Ricaricare dalla prima pagina e conservare i filtri ancora leciti.

Autorizzare prima di generare frammenti, conteggi, suggerimenti, faccette e nomi di fonti. Evitare query personali in URL, telemetria e cache condivise. Ricerca esatta su chiavi e campi autorizzati prima degli alias. Applicare K28 anche ai risultati di ricerca. Per la lista tenere il dettaglio delle prove fuori dal caricamento iniziale e recuperare i riferimenti in gruppi. Indici candidati per soggetto, ambito e chiave di scorrimento, per fonte e per relazione inversa di invalidazione. Scegliere ulteriori indici solo misurando selettività, costo di aggiornamento, latenza e dimensione alle cardinalità reali. Se un indice secondario è arretrato, non attestare completezza né consentire «tutti i risultati» su quella base.

## K41 · Modifica singola e operazioni estese

Per [decisione del proprietario](../45-personal-knowledge-hld/10-gestione.md) distinguere gli stati della pulizia nel servizio e riprenderla senza intervento dell’utente. Nell’esercizio sintetico di esportazione la preparazione registra soltanto un riferimento temporaneo. Alla consegna rileggere le preferenze ordinarie efficaci della sola persona, con unità, fuso, provenienza e validità. Verificare tutte le pagine e la stessa base prima di consumare il riferimento una sola volta. Nessuna esportazione pubblica o trasmissione effettiva.

1. Come in [memory-settings](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/web/src/features/access/ui/memory-settings.tsx#L74-L105) legare l’editor alla base d’apertura. Una rilettura concorrente lascia la bozza distinta e richiede confronto prima di applicare. Secondo la scelta del titolare, nello stesso avviso di [conflitto in Profilo](../../../frontend/app-shell/memory.md#sincronizzazione-con-la-chat) affiancare alla modifica proposta il valore corrente della stessa voce dopo la rilettura autorizzata. Vale anche se il conflitto del comando precede la sincronizzazione. Per gli orari abbinare abitudine e condizione, per le preferenze identificativo attività, dimensione e ambito temporale, compresa la data per i cambi programmati. In caso di ritiro, ambito incompatibile o lettura non disponibile omettere entrambi i valori. La ricarica richiede una nuova scelta e non ripete il comando. Per «questa settimana» mostrare confini e fuso originali. Se superati, richiedere nuova scelta.
2. Una selezione indica ID espliciti oppure insieme fissato dal server, con revisioni, scadenza e perimetro. Il cambio di filtri non estende la selezione. Se non è possibile fermare l’insieme consentire solo ID espliciti. Nessun ciclo client sulla lista viva per cancellare tutto.
3. Alla conferma ricontrollare insieme, influenze, generazioni e accessi. Se mutati, nessun effetto nuovo prima della riapprovazione. Ripetere una richiesta smarrita con la stessa chiave. Non riusare la chiave per un corpo diverso.
4. Per ritiro esteso garantire prima il blocco di lettura e riuso dell’intero insieme nel perimetro controllato. Pulizia per lotti ripetibili con progresso e riconciliazione K09/K12. Se domini esterni richiedono comandi indipendenti, esplicitarli separatamente. Non promettere atomicità distribuita. Distinguere «Uso interrotto», «Pulizia in corso», «Serve un intervento» e «Completato».
5. Annullamento mediante nuovo comando solo per modifica reversibile con base ancora valida. Nessun recupero di contenuto cancellato per realizzare un pulsante «Annulla». Un’eventuale esportazione richiede nuovo controllo sia alla preparazione sia alla consegna, perimetro visibile, unità, fuso, versione e provenienza lecita. Invalidare il pacchetto in attesa dopo una revoca.

## K42 · Stati dell’interfaccia e accessibilità

Il client Web mantiene il comando in memoria per la sola operazione in corso. In caso di risposta persa, scaduta, illeggibile o di errore del server verifica una volta la ricevuta della medesima richiesta. I due percorsi POST di sola lettura sono `/api/v1/memory/change/receipt` e `/api/v1/memory/health/permission/receipt`. Usano il corpo del comando corrispondente e gli stessi controlli di sessione e CSRF. Niente ripetizione del comando o copia persistente nel browser. Su rifiuto esplicito, incluso un conflitto, seguire direttamente la gestione dell’errore. Se la prova è disponibile confrontarla con la vista corrente prima di dichiarare il salvataggio. Se manca o non è più verificabile richiedere la rilettura. [Evidenza](../../../workstreams/44-implementation-plan/registro.md#esito-profilo).

In caso di conflitto attendere il completamento della richiesta e della rilettura prima di portare il focus al comando di ricarica. Se una pagina aggiuntiva fallisce, separare l’errore dall’elenco vuoto e consentire la ripresa dalla prima pagina. Su riconnessione una rilettura ordinaria non sottrae il focus alla ricerca.

Distinguere caricamento iniziale, lista vuota, filtri senza risultati, aggiornamento in corso, parzialità, sessione scaduta, conflitto e indisponibilità. Una risposta tardiva deve corrispondere a sessione, vista e richiesta correnti. Dopo cambio account svuotare dati, selezione, bozze, messaggi, cronologia locale del pannello e richieste sospese. Dopo un segnale di sincronizzazione dalla chat rileggere, senza trattare il segnale come contenuto.

Su schermo stretto aprire il dettaglio a pagina intera con ritorno all’elemento e ai filtri. Su schermo largo mantenere lo stesso ordine logico. Preferire «Carica altre» accessibile alla virtualizzazione precoce. Esporre stato e quantità aggiunta anche senza colore. Un aggiornamento ordinario viene annunciato senza spostare il focus. Una conferma distruttiva riceve nome accessibile, riepilogo leggibile, focus iniziale sicuro, navigazione confinata, uscita da tastiera prima dell’invio e ritorno al controllo originario o alla riga successiva disponibile. Chiudere una finestra dopo l’invio non annulla un comando già accettato. Rendere ritrovabile lo stato della richiesta senza ripeterla.

### Errori e ripresa visibili alla persona

| Condizione interna | Comportamento del client | Ripresa sicura |
|---|---|---|
| Cursore scaduto o generazione diversa | «L’elenco è cambiato. Aggiorno i risultati» | Ripartire dall’inizio una volta. Se cambia di continuo, offrire aggiornamento manuale |
| Fonte non disponibile | «Non posso aprire questa fonte» senza titolo ricostruito | Mantenere i soli comandi di gestione ancora ammessi |
| Versione modificata in un altro dispositivo | «Questa voce è cambiata mentre la modificavi» | Affiancare le sole differenze leggibili. Nessuna sovrascrittura automatica |
| Conferma arrivata al server, esito di rete incerto | «Sto verificando se la modifica è stata salvata» | Consultare l’esito legato alla chiave originale prima di consentire un altro invio |
| Anteprima scaduta o effetti diversi | «Ricontrolla cosa verrà modificato» | Invalidare la conferma precedente. Generare un nuovo riepilogo con gli effetti effettivi |
| Pulizia parziale | Nessun avviso di avanzamento. Ripresa automatica in silenzio | Conservare lo stato tecnico per superficie. Riprendere le sole operazioni pendenti senza dichiarare la rimozione esterna |
| Perdita di sessione | Chiudere il dettaglio e rimuovere i dati personali dalla vista | Richiedere una nuova lettura autenticata senza conservare il contenuto dell’editor in una cache comune |
