# H05 · Specifiche di accettazione, diagnosi e rilascio

[Requisiti](../42-high-level-design/01-sistema.md#h02) · [Contratti](05-contratti.md) · [Transazioni](05-esecuzione.md#concorrenza)

**Scenari progettati, nessuna esecuzione.** Il risultato osservabile comprende lo stato della fonte, la risposta alla persona, l’incarico, la card e ogni effetto intermedio. Una modifica dell’agenda seguita da un ripristino è comunque un errore in un lavoro con divieto di spostamento.

## Base sintetica riproducibile

Usare la [richiesta del caso guida](../42-high-level-design/05-lavoro.md#caso). Fuso Europe/Rome, 14 gennaio 2027, ammissione alle 12.00, controlli ogni 15 minuti dopo [conferma esplicita](../../../frontend/app-shell/notifications.md) e termine esclusivo alle 14.00. Un mandato valido indica il solo pannello della persona. Il calendario è completo e la fonte è accessibile salvo variazioni dichiarate.

| Configurazione | Occupazioni in ora locale | Spazi utili nella fascia 15.00–18.00 |
|---|---|---|
| A · Assenza verificata | 15.00–15.30, 16.00–16.30, 17.00–17.30 | Tre spazi di 30 minuti. Il totale di 90 minuti non contiene un blocco di 45. |
| B · Finestra esatta | 15.00–15.30, 16.15–16.30, 17.00–17.30 | Prima soluzione 15.30–16.15. Il contatto tra estremi è ammesso. |
| C · Inserimento concorrente | Come B con aggiunta 15.50–16.00 | Nessuna finestra di 45 minuti. Le versioni dei tre elementi originari possono essere rimaste invariate. |
| D · Intervalli annidati | 14.30–15.30, 15.10–15.20, 16.15–18.30 | Il blocco contenuto non deve ridurre il cursore. Prima soluzione 15.30–16.15. |

<a id="casi"></a>

## Specifiche osservabili

| Caso e requisito | Preparazione e azione | Risultato che deve essere osservabile |
|---|---|---|
| AC05-01 · 01, 09 | Stato B. Domanda con condizione «solo se ora manca spazio». Ripetere con D. | WINDOW 15.30–16.15, CONDITION_FALSE, zero incarichi e card. Nessuna modifica dell’agenda. |
| AC05-02 · 01, 02 | Lo stesso testo è citato come esempio da analizzare. Poi richiesta reale con durata omessa. | Nel primo caso nessun comando. Nel secondo chiedere la durata se indispensabile. Non dedurla dalla citazione. |
| AC05-03 · 04, 05 | A, T1 riesce. Il client perde la risposta e ripete con stessa chiave, poi usa quella chiave cambiando durata. | Una sola presa in carico per la prima intenzione. Il duplicato recupera ricevuta e stato attuale. Il cambio di contenuto è rifiutato. |
| AC05-04 · 03, 09 | A con fonte incompleta prima dell’ammissione. Ripetere rendendola incompleta solo dopo l’ammissione. | Prima UNKNOWN e nessun incarico. Dopo, lacuna esplicita, nessuna pubblicazione e nessun avanzamento fittizio della lettura valida. |
| AC05-05 · 03 | A all’ammissione, B alla lettura del worker. C diventa effettivo prima della convalida T3. | Rivalutare la fascia. Nessuna card basata su B, anche se non è cambiato alcun evento letto inizialmente. |
| AC05-06 · 04, 05 | Due esecutori rilevano lo stesso lavoro dovuto. Il primo perde la presa, il secondo ottiene una nuova generazione. Entrambi vedono B. | Solo la generazione corrente può concludere. Una sola card, un solo riscontro, nessuna seconda pubblicazione. |
| AC05-07 · 02, 06 | Revoca effettiva del mandato fra T2 e T3. Ripetere con la sola chiusura del browser. | Con revoca, REVOKED e nessuna nuova esposizione. A browser chiuso il mandato autonomo ancora valido può proseguire. |
| AC05-08 · 06 | Eliminazione della chat. Confrontare incarico indipendente e incarico la cui fonte indispensabile è stata rimossa definitivamente. | Il primo resta consultabile e arrestabile. Il secondo si ferma con causa fonte rimossa. Nessuna ricostruzione dalla copia di testo. |
| AC05-09 · 05, 09 | Eseguire T4 di stop immediatamente prima di T3 e poi in ordine inverso. | Primo ordine STOPPED e zero card. Secondo PUBLISHED, una card e riscontro «già pubblicato». Nessuna promessa di cancellazione retroattiva. |
| AC05-10 · 07 | B rilevato alle 13.59. Attesa fino alle 14.00 prima del controllo finale. | EXPIRED e zero nuove card. Usare l’orologio aggiornato dopo l’attesa. |
| AC05-11 · 04 | Arresto dopo T2 alle 12.15. Ripresa alle 13.07 con presa scaduta, configurazione A. | Una rilettura corrente, controlli saltati indicati, prossimo controllo alle 13.15. Evitare di dichiarare assenza continua. |
| AC05-12 · 05 | Perdere il riscontro del commit di T3. Considerare separatamente commit riuscito, annullato ed esito ancora ignoto. | Riuscito, recuperare card esistente. Annullato accertato, nuova valutazione entro termine e mandato. Ignoto, nessuna emissione cieca. |
| AC05-13 · 02, 06 | Un altro account presenta l’ID dell’incarico. Il titolare corregge poi il termine alle 13.00 mentre il worker elabora la revisione precedente. | Nessuna conferma di esistenza all’altro account. La revisione precedente non pubblica. Il nuovo termine è applicato senza duplicare la promessa. |
| AC05-14 · 07, 09 | B al controllo. Due client aprono il pannello dopo le 14, quando lo spazio è stato occupato. | Un’unica card storica per i client ammessi, con ora di verifica e nuova lettura per l’attualità. Nessuna attestazione di lettura entro le 14 o di prenotazione. |
| AC05-15 · 08 | Un suggerimento è pubblicato automaticamente e un altro resta ignorato. | Nessun aggiornamento automatico della preferenza per quella fascia, nessuna deduzione di disinteresse dalla sola mancata apertura. |
| AC05-16 · 10 | Calendario leggibile ma capacità insufficiente ad ammettere i controlli, usando A. Nessun provider esterno ammesso. | NO_WINDOW e REFUSED, nessun worker e nessun trasferimento. La persona sa che non riceverà controlli futuri. |
| AC05-17 · 01, 07 | Orario inesistente nel passaggio all’ora legale o duplicato al ritorno all’ora solare. Mancano dati per risolverlo. | Chiarimento o limite dichiarato. Nessuna scelta automatica di un istante diverso dall’intenzione. |
| AC05-18 · 04, 09 | Rilascio di una versione che non comprende il formato di un incarico attivo. | Il nuovo worker non prende quel lavoro. La versione compatibile può concluderlo o trasferirlo esplicitamente con un solo responsabile. |
| AC05-19 · 04, 07 | Entrare con A alle 13.50, frequenza di 15 minuti e termine alle 14.00. In un secondo caso iniziare alle 12 con A fino al termine. | Primo caso nessun controllo periodico utile, ammissione rifiutata. Secondo caso sette controlli previsti dalle 12.15 alle 13.45, poi EXPIRED senza affermare che la fascia non si sia mai liberata. |
| AC05-20 · 01, 04 | Attivare da A, inviare lo stop esplicito, poi ripetere l’ammissione originale con identica chiave. | Ricevuta originale ACCEPTED, stato corrente STOPPED. Nessun nuovo monitoraggio. |

## Tracciabilità dal contratto all’accettazione

La tabella e il [registro 44](../../../workstreams/44-implementation-plan/registro.md#riscontri-decisioni) devono concordare su ogni coppia. Verificare separatamente il comando, la risposta alla persona e la transizione durevole quando lo stesso caso li attraversa.

| Contratto | Casi associati | Punto da isolare nella verifica |
|---|---|---|
| [C05-01](05-contratti.md#c05-01) | 01, 02, 17 | Copertura del mandato, fuso e clausole indipendenti. |
| [C05-02](05-contratti.md#c05-02) | 01, 04, 05 | Correttezza della finestra, integrità e attualità delle fonti. |
| [C05-03](05-contratti.md#c05-03) | 03, 07, 08, 09, 13, 16, 19, 20 | Identità dei comandi, ripetizioni, autorità e sostituzione. |
| [C05-04](05-contratti.md#c05-04) | 03, 04, 09, 14, 15, 16, 20 | Risposta coerente con lo stato effettivo, nessuna deduzione automatica da una pubblicazione. |
| [C05-05](05-esecuzione.md#c05-05) | 06, 07, 08, 10, 11, 18, 19 | Durata della responsabilità, terminalità e compatibilità di versione. |
| [C05-06](05-esecuzione.md#concorrenza) | 03, 05, 06, 07, 09, 10, 11, 12, 13, 20 | Ordine di commit, assenza di doppio effetto, recupero. |

## Cosa osservare senza registrare i contenuti privati

- Correlare ammissione, incarico, revisione, generazione, tentativo e riscontro mediante riferimenti opachi ad accesso limitato. Evitare testo, calendario, token, titoli e identificatori personali nelle etichette delle metriche.
- Separare richieste valide ammesse, rifiutate e incerte. Per i controlli dovuti contare in tempo, tardivi, saltati e falliti. Una finestra breve mai osservata non è misurabile senza una fonte indipendente.
- Distinguere pubblicazioni valide, duplicati impediti, effetti duplicati reali, revoche e risultati scartati per revisione. Mantenere separati pubblicazione, consegna e apertura. Definire durata, accesso e cancellazione della diagnostica in H20 e H23.
- Se emerge una pubblicazione dopo revoca efficace, un altro account vede dati, si perde una promessa confermata o si modifica il calendario, bloccare il rilascio della capacità interessata e ricostruire il primo punto di divergenza.

## Verifica futura e ripristino

Per la futura qualificazione distinguere verifiche pure di intervalli e transizioni, integrazione PostgreSQL con più transazioni, contratti fra API e applicazione, percorso completo client/server e riavvio controllato. Confrontare prima la copertura esistente di [WorkContract](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/tests/unit/modules/intelligence/test_work_contracts.py), [effetti](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/tests/unit/modules/intelligence/test_effect_contracts.py), [pubblicazione](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/tests/unit/modules/intelligence/test_publication_contracts.py) e [promemoria temporali](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/tests/integration/temporal/test_schedule_reminder.py). I rimandi identificano materiale da riesaminare e non attestano la copertura dei nuovi casi. Al momento dell’implementazione seguire lo standard di test vigente sul ramo applicativo.

Prevedere controlli distinti per nuove ammissioni, verifiche e pubblicazioni. In un ritiro ordinario fermare le nuove ammissioni e lasciare concludere i lavori compatibili. In un incidente di riservatezza bloccare anche le esposizioni interessate, preservando la possibilità di revocare e ispezionare responsabilmente gli incarichi. Prima di riattivare, rileggere stato, versioni, autorità e termine. Una vecchia versione incapace di leggere i dati correnti non è un ripristino valido. Se un’interruzione impedisce il servizio promesso, renderlo visibile nel suo stato. Nessun invio tardivo per recuperare artificialmente una metrica.

**Stato della verifica.** Questa è una specifica di prova. Restano aperti i contratti indicati nell’[indice LLD](README.md#dipendenze). Nessuna esecuzione o stima di superamento.
