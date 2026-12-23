# 44 · Registro di avanzamento

[Indice](README.md) · [Handoff](b00.md) · [Schede](blocchi.md) · [Copertura](copertura.md) · [Verifiche](verifiche.md) · [Audit dei contratti](contratti-b00.md)

**Registro operativo temporaneo di `codex/phase-2-ai`.** Base documentale [f602a8008](https://github.com/MattiaRubino/dante/tree/f602a8008c619eae06ec21280ee90f9567961ee8), candidato iniziale [d4ccaf605](https://github.com/MattiaRubino/dante/tree/d4ccaf6051fa393036eed984ce6afce52e7f68d5). Il [42 e il 43](../../architecture/ai/README.md) determinano la conformità. Il [44](blocchi.md) assegna il lavoro e le condizioni di uscita. Le valutazioni statiche di B00 restano la base di confronto. TODO indica lavoro o prova ancora da completare sulla nuova composizione, anche quando il candidato possiede già parte del comportamento.

[Blocchi](#blocchi) · [Requisiti](#requisiti) · [Famiglie](#famiglie) · [Componenti](#componenti) · [Profili, contratti e scenari](#profili) · [Varianti](#varianti) · [Percorsi integrati](#percorsi) · [Evidenze](#evidenze)

**B14 · IMPLEMENTED.** Implementazione e documentazione chiuse. Revisione del codice `28a39ae87`. Validazione finale NOT_RUN su questa revisione. Le righe VERIFIED precedenti conservano soltanto le evidenze delle versioni indicate. Ogni loro dipendenza modificata richiede nuova verifica. [Decisione e limiti](#esito-b14).

## Come aggiornare il registro

1. Ripartire dal primo blocco aperto. Leggere la scheda, il raccordo con i cicli e le specifiche complete delle righe coinvolte. Prima del codice registrare la differenza osservabile e la prova che la deve rilevare. La scheda [B01](blocchi.md#piano-b01) dettaglia il primo intervento.
2. Aggiornare le righe interessate al cambio di stato. Usare **TODO**, **IN PROGRESS**, **IMPLEMENTED**, **VERIFIED** o **BLOCKED**. Per un blocco, VERIFIED richiede tutte le uscite del suo perimetro. Per un caso richiede l’osservazione dell’esito prescritto. Per un componente comprende il passaggio di responsabilità e il ritiro applicabile. Per B00 indicare esplicitamente il perimetro statico.
3. Per una dipendenza aperta riportare nella colonna finale il blocco, il punto preciso, l’eventuale sostituto e la prova residua. Se una parte è verificata e altre dipendono da blocchi successivi, mantenere aperta la riga complessiva. Annotare **CONDITIONAL** solo insieme alla condizione del 42/43, alla decisione di applicabilità e alla funzione esclusa. Una condizione non soddisfatta non vale come verifica.
4. Collegare la prova alla [riga di evidenza](#evidenze). Lo stesso riferimento può coprire più casi solo con asserzioni distinte. Un cambiamento della base riapre le righe che ne dipendono. Nessun conteggio di righe equivale a una percentuale di qualità.
5. A fine blocco aggiornare mappa, handoff e riferimenti di progetto. B14 ricompone sulla stessa versione le prove dei blocchi, le varianti e i percorsi A–I. Trasferire le evidenze durevoli ai proprietari e ritirare il registro insieme al piano secondo la [policy](../../development/documentation-lifecycle-policy.md).

<a id="blocchi"></a>

## Blocchi e prossima consegna

<a id="completamento"></a>

<a id="memoria-h09"></a>

**H09 · secondo gruppo.** [Consenso, correzione, isolamento e ritiro](#prove-h09-b). 21/52 scenari con riscontro locale cumulativo. Il permesso separato copre gli orari del pranzo. Il divieto sugli acquisti non autorizza a trattare gli acquisti. Restano aperti gli altri ambiti e il riesame differito.

**Secondo gruppo · differenza prima del codice.** Dopo `5cb610d86` il consenso alle sintesi non copre il riuso delle dichiarazioni. Aggiungere una decisione indipendente del titolare, riferimenti sostituibili per condizione e controllo al ritiro sulla fonte originale. Provare stato iniziale spento, pausa, isolamento bidirezionale, assenza di importazione storica, correzione, oblio senza ripiego, rifiuto della deduzione e blocco della famiglia. Verificare anche la revisione del pannello e l’assenza di testo copiato in altre chat.

**H09 · primo gruppo.** [Conferma congiunta e applicabilità](#prove-h09-a). 19 scenari con riscontro su 52. Il confronto dei corsi usa l’inizio di ogni corso. Per l’agenda rimane il riepilogo della giornata. Restano aperti controlli e famiglie ulteriori.

**Scelte del proprietario.** Riuso delle dichiarazioni pertinenti tra chat solo su autorizzazione distinta, inizialmente assente e revocabile. Mantenere il legame con la fonte. In Memoria separare dichiarazioni, deduzioni e divieti, con origine, correzione, rifiuto e cancellazione confermata. Distinguere il rifiuto dell’inferenza dal divieto di conservazione per famiglia. Per base ed eccezione della stessa attività mostrare un solo riepilogo e attendere un’unica conferma. La vecchia prova di mancata scrittura parziale deve continuare a coprire i casi con ambito irrisolto.

**H09 · differenze prima del codice.** Base `b5531a6f4`. Partire dalle 38 righe AC09 aperte. C09-05–07 e C09-12, distinguere l’intervallo di una giornata dall’inizio di ciascuna alternativa, riapplicare i confini civili originali e impedire il trasferimento di una regola dopo rinomina o ritiro. C09-09/11 e C09-15–17, verificare origini materiali, divieti, repliche, cause concorrenti e ritiro selettivo su fonti controllate. C09-01–04 e C09-10/13/14, qualificare candidati, controlli, conferma e conservazione separatamente. Una prova di componente o una famiglia disattivata lascia aperti i percorsi reali non osservati. Ripetere i controlli mirati con PostgreSQL temporaneo, senza E2E.

<a id="ponte-memoria"></a>

**H08 ↔ H09 · primo passaggio, IN PROGRESS.** [Evidenza](#prove-ponte-memoria) · [Percorso](produttori.md#memoria-b08). La preferenza proposta e il comando confermato devono coincidere campo per campo. La persona può escludere il riuso per una sola risposta sull’agenda o sui corsi. Cinque scenari ulteriori con riscontro (AC09-06/07/08/28/38). Totale H09, 14 verificati, 11 in corso e 27 da affrontare. Restano aperti, fra gli altri, il riconoscimento di più clausole con condizioni, i divieti di memorizzazione estesi ai derivati e il riuso selettivo di dichiarazioni dipendenti dalla fonte. L’adozione autonoma di nuove famiglie resta esclusa.

**Conteggio del 44 dopo questo passaggio.** Base `b96b07280` con le modifiche di questo intervento. Contare una sola volta gli identificativi distinti nelle tabelle operative dei [profili](#profili), delle varianti e dei percorsi. Assegnare un punto solo a VERIFIED. Le altre viste del piano raggruppano gli stessi obblighi. I risultati sono cumulativi, su revisioni e perimetri distinti.

| Inventario | Totale | VERIFIED | IMPLEMENTED | IN PROGRESS | TODO |
|---|---:|---:|---:|---:|---:|
| Contratti C | 180 | 6 | 0 | 155 | 19 |
| Scenari AC | 484 | 188 | 0 | 137 | 159 |
| Varianti V | 50 | 14 | 0 | 32 | 4 |
| Percorsi integrati A–I | 9 | 0 | 2 | 7 | 0 |
| Totale | 723 | 208 | 2 | 331 | 182 |

Il conteggio storico C + AC + V arriva a 208 su 714 (29,1%). Includendo i percorsi integrati si arriva a 208 su 723 (28,8%). Questa quota misura le voci con riscontro registrato. Peso tecnico, tempo residuo e qualifica complessiva sullo stesso codice richiedono valutazioni separate.

**H09 → H08 · differenza prima del codice.** AC09-38 e C09-12/14. Il confronto dei corsi recupera le preferenze, l’agenda le usa su richiesta. Manca l’esclusione per la sola risposta. Confrontare con una lettura neutra, impedire la lettura delle regole prima di comporre la risposta e riprovare al turno successivo. Nessuna modifica permanente alla memoria.

**H08 → H09 · differenza prima del codice.** Base `b96b07280`. C08-13, C09-01–04 e C09-10. Il comando proposto dalla chat viene controllato per titolare, attività e revisione. Manca al proprietario il confronto fra i campi dell’ordine e quelli autorizzati dalla dichiarazione originale. Provare una sostituzione di valore, un campo rimosso o aggiunto e uno scambio tra modifica e cancellazione. Verificare in Home conferma, copia del messaggio, omonimia e riscontro dopo ripetizione. Limitare il passaggio alle preferenze personali confermate già abilitate, senza consensi impliciti o nuove famiglie di acquisizione.

<a id="presentazione-home"></a>

**H08 · quattordicesimo intervento, IN PROGRESS.** [Interruzione verificata nel motore](#prove-h08-14). Il proprietario ha confermato la regola e rinviato il canale vocale. I 40 scenari hanno riscontri mirati nelle rispettive versioni. Le [13 righe contrattuali](#h08) rimangono in corso. Restano da qualificare i collegamenti con gli altri profili, la conservazione delle viste, la custodia indipendente e il ripristino in esercizio. Le indicazioni di sospensione dei passaggi precedenti sono storiche.

**H08 · differenza prima del quattordicesimo intervento.** Base `c0c06a908`. C08-09 e AC08-04. Oggi il riscontro parziale della vista presuppone che il chiamante sappia già quali opzioni siano state presentate. Per decisione del proprietario completare la regola interna di interruzione. Verificare che alla prima opzione interrotta la seconda resti indeterminata e siano riproposte le sole alternative consentite. Provare anche posizione assente, confini, trasmissione senza riproduzione, tentativo differente, revoca e risposta provvisoria. Il canale vocale resta futuro.

**H08 · tredicesimo intervento, IN PROGRESS.** [Evidenza cumulativa](#prove-h08-13). 39 scenari con riscontro nel perimetro di ciascuna prova. [AC08-04](#h08) sospeso dal proprietario per la discussione sull’audio. Le [tredici righe contrattuali](#h08) sono ancora aperte sulle dipendenze indicate. Nessuna equiparazione del numero di scenari alla qualifica del profilo. Cinque richieste reali a OpenAI su dati sintetici per [dialogo](#prove-h08-10) e [chiarimento](#prove-h08-11). La prova sul destinatario condiviso rimane interna. La custodia indipendente del riferimento di ripristino e l’effettiva riapertura di un ambiente ripristinato restano da qualificare.

**H08 · differenza prima della ricostruzione.** Base `dc866d4bb`. AC08-34/37. Per un’altra destinazione il semplice rifiuto della proiezione privata non dimostra la ricostruzione. Verificare su destinatario sintetico la lettura delle sole fonti e dei soli campi riammessi, senza cronologia o derivati privati. Sul ripristino legare la revisione indipendente anche al materiale indicizzato e impedire che il vecchio contenuto influisca sulla classifica prima e dopo il riallineamento. Nessun nuovo canale, servizio esterno o ripristino dell’ambiente personale.

**H08 · dodicesimo intervento.** [Evidenza su H05](#prove-h08-12). Trentasette scenari con riscontro, due in corso, voce sospesa. I tredici contratti restano in corso. L’interprete dei tre segmenti resta di laboratorio, la lettura del calendario in Home resta locale.

**H08 · differenza prima del collegamento a H05.** Base `24caab223`. AC08-40. Per le letture reali il riscontro della fonte è un identificatore senza manifesto materiale. Legarlo alla base di Temporal, all’intervallo e alla revisione, rendendo insufficiente una lettura priva della prova. Per la composizione di interpretazione dei tre segmenti verificare l’esatta busta prima dell’uso e il collegamento al tentativo. Il profilo H07 a tre segmenti resta di laboratorio. Nessuna autorizzazione a trasferire un calendario o ad attivare un interprete esterno in Home.

**H08 · chiarimento libero.** [Confronto fra domanda al modello e risposta locale](#prove-h08-11). Costo cumulativo stimato delle cinque richieste OpenAI di questo passaggio e del precedente, 0,0002091 USD. Nessun altro invio per il riferimento a un’altra conversazione.

**H08 · differenza prima del confronto libero.** Base `3185f105e`. Il segnale MANCANTE era richiesto. Provare due domande senza indicare come rispondere, una sul prezzo mancante e una su un altro dialogo senza materiale accessibile. Stessi vincoli del laboratorio. Valutare la richiesta di chiarimento separatamente dall’esattezza di un indicatore imposto. Nessuna deduzione automatica sull’isolamento applicativo da una risposta del modello.

**H08 · confronto con OpenAI.** [Quattro prove reali](#prove-h08-10) dopo le simulazioni sul percorso di dialogo Home con storie sintetiche. Tutte le risposte attese, un solo tentativo per caso. Il numero di scenari qualificati non cambia.

**H08 · differenza prima della prova reale.** Base `82429cd00`. Il proprietario ha autorizzato anche OpenAI dopo le simulazioni. Usare quattro conversazioni sintetiche fisse, ciascuna con nuova identità di lavoro, tetto di 0,10 USD per caso, percorso Home e ricevute locali separate. Misurare l’uscita effettiva del modello nel perimetro del dialogo. Nessun dato dell’account, nessuna nuova destinazione e nessuna attivazione automatica della prova a pagamento.

**H08 · nono intervento.** [Evidenza mirata](#prove-h08-9). Trentasei scenari con riscontro sul profilo provato. Restano aperti canale condiviso, ripristino indipendente e collegamento fra interprete dei tre segmenti e lettura locale. Voce sospesa. I tredici contratti restano in corso.

**H08 · differenza prima del nono intervento.** Base `31679d3ad`. AC08-25/26. Il trasporto Home misura una seconda costruzione della richiesta. Misurare il corpo effettivo, comprensivo di framing ed eventuali aggiunte, e bloccare modifiche incompatibili anche se piccole. Un profilo con due indicazioni discordanti sullo schema o sugli strumenti non può essere qualificato. Una risposta di strumento priva di chiamata non deve entrare nella cronologia. Per una nuova domanda indipendente serve una lettura nativa verificata. Home rimane testuale, senza strumenti attivi.

**H08 · ottavo intervento.** [Evidenza mirata](#prove-h08-8). Trentaquattro scenari con riscontro, cinque in corso e voce sospesa. I tredici contratti richiedono ancora qualifica complessiva. Ripresa della lista su un ramo selezionato, revoche e ricalcolo dopo ritiro.

**H08 · estensione dell’ottavo intervento prima della modifica.** AC08-38. Nella stessa prova PostgreSQL di ritiro della chat, verificare la perdita del supporto per l’ipotesi e il ricalcolo di una stima con un’altra fonte. Usare misure controllate e la regola adottata separatamente. La durata richiesta per il monitoraggio non è una misura del tempo svolto. L’incarico deve restare gestibile. Il calcolo è interno e circoscritto alla richiesta.

**H08 · differenza prima dell’ottavo intervento.** Base `4abf96426`. AC08-07. Il vincolo di uguaglianza fra punta selezionata e ultima risposta globale esclude la lettura locale dei corsi quando si riprende una variante. La catena selezionata deve restare l’unica fonte della lista, con nuova lettura della Timeline. AC08-35/36. Unire revoca fra accodamento e invio, timeout dopo passaggio e cancellazione durante la costruzione della sintesi. Ricontrollare l’indice dopo ritiro e ripartenza.

**H08 · settimo intervento.** [Evidenza mirata](#prove-h08-7). Trenta scenari con riscontro, nove in corso, voce sospesa. I tredici contratti restano aperti. Il confronto usa prezzi forniti dalla persona per la vista identificata. Nessuna deduzione su disponibilità o prezzo di un’offerta esterna.

**H08 · differenza prima del settimo intervento.** Base `3176899fd`. AC08-01/05/12/16/31. Dopo la richiesta dei prezzi, un dato espresso dalla persona deve poter alimentare il confronto locale delle due opzioni presentate, con prezzo attribuito alla persona e conservazione della preferenza. Provare ritiro e inserimento di un’altra seconda, orario ambiguo, divieto e testo operativo in titolo. Nessuna fonte esterna o delega implicita. AC08-17–20 richiedono una base coerente tra sorgenti e una nota di rettifica comune a due copie oltre alla nuova occupazione. AC08-13/14 richiedono anche un mese reale con una correzione, una rimozione e una voce non svolta. La verifica del dialogo di chiarimento deve includere anche la risposta con il solo anno o giorno, limitata al messaggio precedente, e il rifiuto di un orario civile ambiguo.

**H08 · sesto intervento.** [Evidenza mirata](#prove-h08-6). Diciotto scenari con riscontro, ventuno in corso, voce sospesa. I tredici contratti richiedono ancora composizione e qualifica complessive. Nessun E2E.

**H08 · differenza prima del sesto intervento.** Base `e16c6634d`. AC08-21–33. Provare due lettori effettivamente concorrenti, distinguere contenuto facoltativo e vincolo indivisibile, controllare il formato finale con testo multilingue e condizioni dell’adattatore. Una riduzione non deve poter cambiare la realtà rappresentata, la provenienza o l’insieme dei vincoli. L’ammissione del primo tentativo non si estende al secondo. Nessun nuovo strumento o destinatario autorizzato.

**H08 · quinto intervento.** [Uso della chat](../../frontend/home/chat.md) e [prove mirate](#prove-h08). Tredici contratti in corso. Su quaranta scenari, nove con riscontro mirato, trenta in corso e AC08-04 sospeso. I saldi precedenti sono storici. Restano da dimostrare sul percorso completo i vincoli del lavoro, i cambi concorrenti, il costo quando conosciuto, i casi temporali, l’invio e il ritiro fino alla consegna e al ripristino. La selezione locale per argomento non equivale a memoria semantica generale. E2E e qualifica finale NOT_RUN.

**H08 · differenza prima del quinto intervento.** Base `2e007f9c3`, AC08-08/09/34/36/37. Per decisione del proprietario, contesto proprio per ogni chat, possibilità di sintesi brevi pertinenti e isolamento configurabile in entrambe le direzioni. Manca il consenso generale in Memoria e il controllo della singola chat. Introdurre lettura locale ridotta e revocabile, mai trascrizioni o ripresa dei comandi. Distinguere la pausa, l’archiviazione, la cancellazione e i limiti dopo ripristino. Test e controlli NOT_RUN.

**H08 · quarto intervento.** [Confronto locale](../../../apps/backend/src/dante/modules/chat/courses.py), [presentazione](../../../apps/backend/src/dante/modules/chat/presentation.py) e [percorso HTTP predisposto](../../../apps/backend/tests/integration/database/test_home_chat.py). Si possono chiedere «Quali corsi ho il 2090-03-10?» e «Quale corso scelgo?». Una pagina identifica al massimo due voci riconosciute dal titolo e con orari verificabili. Una citazione sulla stessa superficie distingue l’ordine originale dal successivo. Servono ancora una fonte di costi e le prove integrate delle condizioni concorrenti. Nessuna prenotazione, stima dei posti, modifica o attivazione di Mondo. Tredici contratti e trentacinque scenari in corso, AC08-08/09/15/37 TODO, AC08-04 sospeso. Test e controlli NOT_RUN.

**H08 · differenza prima del quarto intervento.** Dopo `d432f000b`, AC08-01/02/03/05/06/07/10/12/15/16/20. Collegare la scelta alle versioni presentate del calendario personale anche dopo turni intermedi. Decisione del proprietario di usare soltanto dati verificabili in Dante e chiedere le informazioni mancanti. Verificare due ordini, citazione, vincolo di durata, cambio di giorno, identità stabile e occupazione concorrente, senza interpretare una voce di agenda come posto prenotabile. Nessun Mondo o catalogo esterno. AC08-04 sospeso.

**H08 · terzo intervento.** [Composizione per destinatario](componenti.md#g09) e [regressioni](../../../apps/backend/tests/unit/modules/intelligence/test_consumer_projection.py). Distinti bisogno obbligatorio e continuità facoltativa, blocco di riduzioni successive, rivalutazione per destinatario e tentativo, manifesti senza testo conservati durante il lavoro. [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) distingue orario, tempo registrato e indisponibilità della base storica. [Pagine](../../../apps/backend/tests/unit/modules/intelligence/test_evidence_groups.py) con risorsa condivisa e [scelta automatica poi forzata](../../../apps/backend/tests/unit/modules/intelligence/test_choice_evidence.py). In H08 i tredici contratti e trentuno scenari sono in corso. Otto scenari ancora TODO e AC08-04 sospeso dal proprietario. Nessun nuovo VERIFIED. Test e controlli NOT_RUN.

**H08 · differenza prima del terzo intervento.** Base `92950f549`. Riesame C08-01–13 e AC08-01–40. Il piano Home verifica dimensioni e selezione ma non ricostruisce univocamente i legami fra bisogni, proiezione finale, tentativo e riscontro. Il caso del laboratorio richiede ancora l’offerta corrente distinta dalla lista storica. Le prove devono discriminare posizione e riproduzione effettiva, rami concorrenti, correzioni locali, aggregati con due orologi, progresso e consumi cumulativi, errore della fonte, revoca durante la consegna, ripristino, ruolo e costo della vista finale, autorizzazione di ogni destinatario, esposizione e scelta. Verifiche differite dal proprietario, NOT_RUN.

**B15.2 · H08 dopo il secondo intervento.** [Chiarimento in chat](../../frontend/home/chat.md#presentazione-piani) su due temi riconoscibili e ripresa della voce storica sul ramo attivo. Per i piani della settimana, ordine incerto, preferenza con riscontro, revisione superata e sovrapposizione accertata producono esiti distinti. Una nuova ricerca richiede risposta esplicita e genera al massimo un’anteprima. [Percorso tecnico](componenti.md#g05) e regressioni [dialogo](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) e [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) predisposti. AC08-02/03/05/07 ancora IN PROGRESS. Mancano le versioni concorrenti dell’offerta di corso, il filtro locale, l’offerta ritirata e la composizione fra dispositivi. Nessun cambio di stato nelle 714 righe. Migrazione 221 da applicare. Test e controlli NOT_RUN.

**B15.2 · chiarimenti prima del codice.** Dopo `e668ab970`, AC08-02/03/05/07. Decisione del proprietario di chiarire in chat senza nuovi controlli. Con due liste plausibili distinguere i temi visibili, senza scegliere per recenza. Una risposta al chiarimento non dà consenso. Distinguere orario effettivamente occupato da revisione superata o ordine non dimostrato. Consentire una nuova ricerca solo dopo richiesta esplicita, senza riutilizzare l’approvazione. Verificare anche replay, ramo e indisponibilità senza spesa. NOT_RUN.

**B15.2 · H08 dopo il primo intervento.** Una delle 180 specifiche contrattuali e sei scenari di accettazione coinvolti. C08-09, AC08-01 e AC08-05 passano da TODO a IN PROGRESS. AC08-02/03/07 restano IN PROGRESS. AC08-04 resta TODO per la voce. Saldo per le 714 righe del 44 dopo il passaggio, mantenendo separati i percorsi A–I.

| Gruppo | Riscontri storici | In corso | Da fare | Aperte |
|---|---:|---:|---:|---:|
| Contratti | 6 | 154 | 20 | 174 |
| Scenari | 143 | 152 | 189 | 341 |
| Varianti | 14 | 32 | 4 | 36 |
| Totale | 163 | 338 | 213 | 551 |

[API e client](componenti.md#g05) e [regola di riferimento](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) collegati per la conferma numerata della settimana Home sulla testa attiva. [Prove di riferimento](../../../apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py), [HTTP e PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) e [trasporto](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) predisposte. Nuova migrazione 221 da applicare. Test, controlli statici e browser NOT_RUN. Nessun nuovo VERIFIED. Al primo intervento restavano aperti la risposta libera «la seconda, ma venerdì» con ricalcolo completo, il dialogo di chiarimento e ripresentazione, la gestione di una vecchia lista su un altro dispositivo e la voce. Nessuna autorizzazione E2 dal solo evento di presentazione.

**B15.2 · H08 prima del codice.** C08-09 e AC08-01/02/03/04/05/07. Le alternative dei piani hanno un ordine lato server. Manca il riscontro di quale versione la singola superficie Home abbia presentato. Collegare manifesto, rendering, ricevuta deduplicata e risoluzione alla conferma esplicita, senza dedurre consenso né apprendimento. Verificare anche due viste, ordine inattendibile, opzione scomparsa, isolamento del ramo e perdita della risposta. Nessuna prova per il canale vocale da una vista Web. Base di conteggio 551 righe aperte su 714, con 163 riscontri storici. NOT_RUN.

**Percorso E · differenza iniziale.** C13-05, AC13-15/16/18, V17. Il verificatore conosce il controfattuale ma la richiesta settimanale non lo usa. Nella stessa sessione Home richiedere prima X invariato, poi X mosso solo per incompatibilità dimostrata con X fermo. Nessun movimento per migliorare una preferenza o dopo timeout. La conferma deve rifiutare una base cambiata anche quando l'orario proposto è ancora libero.

**Percorso E · istanza materializzata.** [Collegamento Home](../../../apps/backend/src/dante/modules/chat/week.py) e [regressioni PostgreSQL](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) predisposti. Singola istanza con intervallo comprensivo della preparazione, alternativa liberata nel terzo giorno, sessione concorrente, ripetizione e fallimento dopo l’aggiunta. NOT_RUN. Nessuna estensione a tutta la serie, tempi di viaggio o metodi di studio alternativi. La conferma numerata corrente rimane distinta da H08.

**Percorso E · differenza dopo `a88669900`.** Unire il comando settimanale con condizione alla singola istanza materializzata di routine, preservando la durata di 70 minuti. Riesaminare il giorno che si libera e la sessione avviata altrove. Fallimento dell’aggiunta successiva deve annullare spostamento e ricevuta insieme. NOT_RUN.

**Percorso E · adozione parziale in Home.** [Settimana personale](../../frontend/home/chat.md#piano-condizionato) con un’attività singola nella finestra. La simulazione non produce conferma. La conferma ripete la prova per un movimento e confronta l’intera base sotto protezione. [Calcolo e grammatica](../../../apps/backend/tests/unit/modules/intelligence/test_plan_verification.py) e [conferma PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) predisposti, incluso il caso di un’altra chat che libera un’alternativa. NOT_RUN. Restano da comporre metodi, viaggio, margini, serie e riferimenti alla vista effettiva. Nessuna estensione delle prove storiche.

**Completamento integrato · IN PROGRESS.** Base `3ed5ddf2b`. Gli esiti B00–B14 sotto sono storici e circoscritti. Il completamento del 42/43 comprende anche i collegamenti al prodotto delle capacità già provate in isolamento. Riesaminare i 180 contratti, 484 scenari, 50 varianti e A–I a partire dalle righe esistenti, senza promuovere gli stati storici. Validazione differita per decisione del proprietario.

**Stato del codice · G04–05, G17, G23, G25.** Singola occorrenza in `6ec5da7a7`. Memoria esplicita con [revisione 220](../../database/dictionary/tables/memory_receipt.json). Lettura vincolata al turno e al titolare. [Regressioni di adozione](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py), [memoria](../../../apps/backend/tests/integration/database/test_personal_memory.py) e [trasporto](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) predisposte. NOT_RUN per migrazione, PostgreSQL, controlli statici e browser. Non attestati recupero autonomo fra commit dopo crash, memoria generale, riscontro di presentazione e composizione dei percorsi B, D ed E.

**Differenza iniziale · G04–05, G17, G23, G25.** La rilettura fuori pagina omette memoria e spostamento. L'avviso e2 dipende da una visita successiva. Richiedere alla prova PostgreSQL il riscontro della proposta, la corrispondenza con la ricevuta nativa, l'assenza di effetti al recupero e il deposito della sola notifica richiesta senza lettura del pannello. Verificare anche la perdita della risposta, la sessione scaduta, la cancellazione e il replay. Percorsi B, D ed E ancora aperti. NOT_RUN.

Le dipendenze vincolanti sono nell’[indice](README.md). Consultare anche [transizione e rientro](transizione.md). L’ultima colonna indica il risultato da osservare o il residuo aperto.

| Blocco | Stato | Consegna o residuo |
|---|---|---|
| [B00 · Base di consegna e differenze](blocchi.md#b00) | VERIFIED | [Audit statico](b00.md) e [cataloghi dei due cluster locali](riscontri-b00.md#r2). |
| [B01 · Identità, facoltà e prova minima](blocchi.md#b01) | VERIFIED | [B01](#esito-b01) · Uscite locali su Home. Resta separata la qualifica complessiva. |
| [B02 · Contratto Home e recupero](blocchi.md#b02) | VERIFIED | [B02](#esito-b02) · Recupero autenticato fuori pagina, due schede, citazioni e identità. Verifica locale. |
| [B03 · Regia e interpretazione senza effetti](blocchi.md#b03) | VERIFIED | [B03](#esito-b03) · R4 locale, prove sintetiche e recupero Home su PostgreSQL. Esecuzione dei nuovi profili esclusa. |
| [B04 · Gateway, costo e capacità](blocchi.md#b04) | VERIFIED | [B04](#esito-b04) · R4 locale, parità Home, contesa su PostgreSQL e lettura C22-08. Commutazione esclusa fino a B05. |
| [B05 · Persistenza, esecutore e recupero](blocchi.md#b05) | VERIFIED | [B05](#esito-b05) · PostgreSQL 207–208, esclusione, recupero e riscontri nel profilo locale. Isolamento dopo restore. |
| [B06 · Disponibilità e scrittori Temporal](blocchi.md#b06) | VERIFIED | [B06](#esito-b06) · Lettura protetta sul calendario personale, revisione di insieme e blocco dei cicli aperti. Prove locali. |
| [B07 · Prima capacità completa, avviso privato](blocchi.md#b07) | VERIFIED | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [B08 · Memoria personale e ritiro](blocchi.md#b08) | VERIFIED | [B08](#esito-b08) · Uscite locali R6, G17–18 e G24 per preferenze confermate. Esclusioni e prove residue nella matrice. |
| [B09 · Ricerca e contesto integrati](blocchi.md#b09) | VERIFIED | [B09](#esito-b09) · Uscite locali G09–11 e simulazione in sola lettura G29. Limiti nella matrice. |
| [B10 · Stime e adattamento](blocchi.md#b10) | VERIFIED | [B10](#esito-b10) · Uscite locali G19 e confronto sintetico G30. Nessuna politica reale abilitata. |
| [B11 · Piano e comandi di dominio](blocchi.md#b11) | VERIFIED | [B11](#esito-b11) · Uscite locali, inclusi pulsanti Home, ricevuta singola e ripresa del solo seguito richiesto. |
| [B12 · Proattività e attenzione](blocchi.md#b12) | VERIFIED | [B12](#esito-b12) · Uscite locali, due riquadri Home e controlli account su fonti sintetiche. |
| [B13 · Confine delle integrazioni](blocchi.md#b13) | VERIFIED | [B13](#esito-b13) · Uscite del confine locale. Sostituto senza rete, servizi esterni esclusi. |
| [B14 · Accettazione, migrazione e passaggio di consegne](blocchi.md#b14) | IMPLEMENTED | [B14](#esito-b14) · Implementazione e documentazione chiuse. Validazione finale NOT_RUN. [Esclusioni](copertura.md#limiti-b14). |

<a id="requisiti"></a>

## 10 requisiti trasversali

| Requisito | Invariante del [42](../../architecture/ai/42-high-level-design/01-sistema.md#h02) | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| AI-REQ-01 | Conservare il perimetro di ogni clausola, i divieti e la versione del bersaglio. | IN PROGRESS | [B01](#esito-b01) · Proposta, preferenza e rifiuto di un campo di portata aggiuntivo. [B03](#esito-b03) copre clausole e anteprima sintetiche. [B10](#esito-b10) distingue esposizione, scelta libera e necessità. [B11](#esito-b11) integra la singola istanza. Restano gli altri profili. |
| AI-REQ-02 | Verificare scopo, titolare, soggetto, attore, destinatario e autorità al confine pertinente. | IN PROGRESS | [B01](#esito-b01) · Ambito Home personale. Restano delega, esecuzione autonoma e altri destinatari nei blocchi proprietari. |
| AI-REQ-03 | Legare ogni conclusione alla copertura reale delle fonti e alle dipendenze correnti. | IN PROGRESS | [B01](#esito-b01) · Disponibilità ridotta prima del consumo. Composizione dei derivati in B08–10. |
| AI-REQ-04 | Dichiarare un incarico accettato soltanto quando il server ne può ricostruire obblighi e termine. | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| AI-REQ-05 | Separare identità dell’effetto, tentativi e riscontro. | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| AI-REQ-06 | Applicare correzioni, revoche e limiti di riuso alle dipendenze. | IN PROGRESS | [B05](#esito-b05) · Stop, modifica e revoca delle prese. Restano altri mandati e canali in B11–13. |
| AI-REQ-07 | Rispettare il termine utile e il canale ammesso. | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| AI-REQ-08 | Tenere distinta l’azione scelta dalla persona da quella obbligata o automatizzata. | IN PROGRESS | [B01](#esito-b01) · Proposta, preferenza e rifiuto di un campo di portata aggiuntivo. [B03](#esito-b03) copre clausole e anteprima sintetiche. [B10](#esito-b10) distingue esposizione, scelta libera e necessità. [B11](#esito-b11) integra la singola istanza. Restano gli altri profili. |
| AI-REQ-09 | Distinguere possibilità, risultato verificato, conseguenza applicata e informazione presentata. | IN PROGRESS | [B01](#esito-b01) · Uscita del servizio. [B02](#esito-b02) copre la rilettura. Presentazione locale in [B07](#centro-notifiche). Resta la qualificazione integrata. |
| AI-REQ-10 | Rispettare ammissione delle risorse e perimetro dei dati anche in caso di ripiego. | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |

<a id="famiglie"></a>

## 17 famiglie funzionali

| [Famiglia](../../architecture/ai/42-high-level-design/architettura-integrata.md) | Profili | Raccordo | Stato | Blocco, evidenza o residuo |
|---|---|---|---|---|
| F01 Conversazione | H01, H05–08 | [Rami, citazioni, ripetizioni e rigenerazione](../../architecture/ai/43-low-level-design/chat-home.md#rami) | IN PROGRESS | [B02](#esito-b02) · Rami, bozze, citazioni e ripetizioni. [B03](#esito-b03) copre la composizione sintetica. B07 locale collega [Notifiche](#centro-notifiche). Resta la qualificazione operativa. |
| F02 Trasporto | H03, H05, H16, H21 | [Ripresa, polling e condizioni per eventi](../../architecture/ai/43-low-level-design/chat-home.md#recupero) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| F03 Orchestrazione | H04–07, H12, H16 | [Sequenza, cancellazione e limiti](../../architecture/ai/43-low-level-design/regia-modelli.md#regia) | IN PROGRESS | [B05](#esito-b05) · Convergenza e contesa sotto lock per radice privata. [B11](#esito-b11) non riattiva il piano. Restano archi automatici ulteriori. |
| F04 Prompt e contratti | H07, H18, H20 | [Manifesto, istruzioni e parser](../../architecture/ai/43-low-level-design/regia-modelli.md#profili) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| F05 Contesto | H08, H10, H18 | [Composizione, provenienza e riuso](../../architecture/ai/43-low-level-design/regia-modelli.md#contesto) | IN PROGRESS | [B04](#esito-b04) · Ingombro JSON e coppie del dialogo verificati. [B09](#esito-b09) verifica rettifiche e budget per rotta. |
| F06 Memoria | H09, H19, H24 | [Campi, origine e ritiro](../../architecture/ai/43-low-level-design/dati-personali.md#memoria) | IN PROGRESS | [B08](#esito-b08) · Preferenze esplicite locali. Altre famiglie escluse finché prive di politica e ritiro. |
| F07 Ricerca | H08, H10, H17 | [Interrogazione e invalidazione](../../architecture/ai/43-low-level-design/dati-personali.md#ricerca) | IN PROGRESS | [B09](#esito-b09) · Ramo privato e indice 216. [H17](#esito-b13) resta senza rete. |
| F08 Apprendimento | H11, H12, H25 | [Coorti e neutralità](../../architecture/ai/43-low-level-design/dati-personali.md#scelta) | IN PROGRESS | [B10](#esito-b10) · Descrizione corrente e spareggio locale. Nessuna raccolta o qualificazione estesa. |
| F09 Piani | H12, H13, H19 | [Decisione e controfattuale](../../architecture/ai/43-low-level-design/operazioni.md#piano) | IN PROGRESS | [B11](#esito-b11) · [Disponibilità B06](#esito-b06), piano settimanale e adozione individuale. Nessuna estensione a serie intere. |
| F10 Proattività | H05, H14, H16 | [Griglia, occasioni e silenzio](../../architecture/ai/43-low-level-design/operazioni.md#contatto) | IN PROGRESS | [B12](#esito-b12) · Avvisi B07 e suggerimenti B12 composti localmente. Canali esterni e ripristino operativo esclusi. |
| F11 Strumenti | H15–18 | [Registro operazioni e conferma](../../architecture/ai/43-low-level-design/operazioni.md#strumenti) | IN PROGRESS | [B13](#esito-b13) · Profili tipizzati e operazioni locali. Nessun catalogo remoto attivo. |
| F12 Inferenza | H18, H21, H22 | [Scelta, tempo e costo](../../architecture/ai/43-low-level-design/regia-modelli.md#rotte) | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| F13 Database | H16, H19, H24, H26 | [Vincoli, proprietà e migrazione](../../architecture/ai/43-low-level-design/dati-personali.md#schema) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| F14 Sicurezza | H03, H15, H20 | [Confini e rifiuti verificabili](../../architecture/ai/43-low-level-design/regia-modelli.md#confini) | IN PROGRESS | [B01](#esito-b01) · Ambito personale del servizio. Restano delega, esecuzione autonoma e altri destinatari nei blocchi proprietari. |
| F15 Esperienza utente | H01, H07, H08, H23 | [Composizione e interazione](../../architecture/ai/43-low-level-design/chat-home.md#vista) | IN PROGRESS | [B02](#esito-b02) · Posizione e separazione della bozza. Esito iniziale in chat e gestione in [Notifiche](#centro-notifiche). Restano gli altri profili. |
| F16 Esercizio | H21–26 | [Indicatori, diagnosi e rientro](../../architecture/ai/43-low-level-design/operazioni.md#esercizio) | IN PROGRESS | [B01](#esito-b01) · Canali locali osservati. Indicatori in esercizio esclusi. |
| F17 Compatibilità | Tutti | [Ordine e responsabilità di consegna](README.md) e [tracciabilità](copertura.md) | IN PROGRESS | [B02](#esito-b02) · R2 invariato e R3 locale. Vedi [rientro e interdizioni](transizione.md#uscita-b14). |

<a id="componenti"></a>

## 30 gruppi di componenti

| Gruppo e responsabilità | Decisione B00 | Interventi diretti | Stato | Evidenza o residuo |
|---|---|---|---|---|
| [01 · Identità e controlli HTTP](componenti.md#g01) | KEEP | B01 | VERIFIED | [B01](#esito-b01) · Confine interattivo privato. Contratti storici READ_ONLY e NO_EFFECT preservati. |
| [02 · Contratti locali e validatori](componenti.md#g02) | KEEP | B01 | VERIFIED | [B01](#esito-b01) · Confine interattivo privato. Contratti storici READ_ONLY e NO_EFFECT preservati. |
| [03 · Mandati, facoltà e prova minima](componenti.md#g03) | NEW | B01, B11, B12 | IN PROGRESS | [B01](#esito-b01) · Ambito personale del servizio. Restano delega, esecuzione autonoma e altri destinatari nei blocchi proprietari. |
| [04 · HTTP, cronologia e client](componenti.md#g04) | ADAPT | B02 | IN PROGRESS | [B02](#esito-b02) · Cinque POST e client generato. Presentazione condizionata al manifesto B05. |
| [05 · Vista Home e trasporto](componenti.md#g05) | ADAPT | B02, B07 | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [06 · Regia del turno](componenti.md#g06) | REPLACE | B03 | IN PROGRESS | [B03](#esito-b03) · Regia locale e confronto P1. Stato durevole e prove operative in B05–07 e B11. |
| [07 · Interpreti nativi e modello](componenti.md#g07) | REFACTOR | B03, B11 | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [08 · Prompt e interpretazione strutturata](componenti.md#g08) | REPLACE | B03, B04 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [09 · Composizione del contesto](componenti.md#g09) | REFACTOR | B03, B09 | IN PROGRESS | [B03](#esito-b03) · Bisogni, provenienza e ricontrollo locali. [B09](#esito-b09) lega ricerca e gruppo protetto al ramo. |
| [10 · Ricerca e navigazione native](componenti.md#g10) | ADAPT | B09 | VERIFIED | [B09](#esito-b09) · Adattatore Search privato senza nuove facoltà di navigazione. |
| [11 · Derivati, ricerca delle prove e indice](componenti.md#g11) | NEW | B09 | VERIFIED | [B09](#esito-b09) · Prove per bisogno e indice nativo. Ritiro e ricostruzione verificati nel profilo locale. |
| [12 · Gateway e adattatori](componenti.md#g12) | REFACTOR | B04, B13 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [13 · Composizione concreta duplicata nella chat](componenti.md#g13) | REMOVE | B04 | VERIFIED | [B04](#esito-b04) · Ritirate le factory concrete da Chat. Gateway Home unico, parità locale e divieto di invio alternativo. |
| [14 · Configurazione e destinazioni](componenti.md#g14) | ADAPT | B01, B04 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [15 · Autorità contabile per turno](componenti.md#g15) | REPLACE | B04, B05 | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| [16 · Esecuzione breve e recupero](componenti.md#g16) | REFACTOR | B05 | VERIFIED | [B05](#esito-b05) · Percorso breve distinto, nessuna conversione di pending, recupero contabile separato dalla coda privata. Prova di passaggio di generazione. |
| [17 · Preferenze esplicite](componenti.md#g17) | REFACTOR | B08 | VERIFIED | [B08](#esito-b08) · Sostituzione per campo, pausa, maschera, scadenza, confronto 205 e blocco vecchio formato. |
| [18 · Memoria B+C e ritiro](componenti.md#g18) | NEW | B08 | IN PROGRESS | [B08](#esito-b08) · Sostegni di adozione, ritiro e ripristino locale. Restano le famiglie escluse e la custodia indipendente. |
| [19 · Stime, scelte e criteri](componenti.md#g19) | NEW | B10, B11 | IN PROGRESS | [B10](#esito-b10) · E0/E1 ed E2 con politica sintetica. [B11](#esito-b11) verifica i costi della settimana. Restano i metodi ulteriori. |
| [20 · Incarichi, pubblicazione e continuazione](componenti.md#g20) | NEW | B05, B07 | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [21 · Disponibilità e scrittori equivalenti](componenti.md#g21) | REFACTOR | B06 | VERIFIED | [B06](#esito-b06) · Lettura protetta sul calendario personale, revisione di insieme e blocco dei cicli aperti. Prove locali. |
| [22 · Nucleo CP-SAT e verifica del sottoinsieme](componenti.md#g22) | KEEP | B11 | VERIFIED | [B11](#esito-b11) · Nucleo CP-SAT del sottoinsieme, verifica indipendente e controfattuale. Confronti estesi in G30. |
| [23 · Piani e comandi di dominio](componenti.md#g23) | REFACTOR | B06, B11 | IN PROGRESS | [B11](#esito-b11) · Home personale e singola occorrenza. Catalogo esteso, protocolli pendenti con seguito e ulteriori risorse fuori dal profilo attivo. |
| [24 · Storia PostgreSQL e mappature](componenti.md#g24) | KEEP | B02, B05, B08 | IN PROGRESS | [B14](#esito-b14) · Upgrade con dati da 217 a 219 ripetuto. Commutazione su ambienti persistenti esclusa. |
| [25 · Ricevute autonome, epoche e barriera](componenti.md#g25) | NEW | B01, B05 | IN PROGRESS | [B14](#esito-b14) · V49–50. Isolamento e recupero locale. Mancano attestazioni indipendenti fuori host. |
| [26 · Capacità, diagnosi e infrastruttura](componenti.md#g26) | REFACTOR | B01, B04, B05, B14 | IN PROGRESS | [B14](#esito-b14) · Limiti e segnali locali. Nessuna distribuzione progressiva o dismissione autorizzata. |
| [27 · Registro operazioni e controllo dei cicli](componenti.md#g27) | NEW | B01, B03, B04, B05, B11 | IN PROGRESS | [B14](#esito-b14) · V32 e V50. Esclusi bus esterno e coesistenza di binari. |
| [28 · Iniziativa e attenzione](componenti.md#g28) | NEW | B12 | IN PROGRESS | [B14](#esito-b14) · V46. Copie sintetiche, nessun ingresso da fonte esterna. |
| [29 · Connettori e integrazioni](componenti.md#g29) | NEW | B09, B13 | IN PROGRESS | [B13](#esito-b13) · [G29](componenti.md#integrazioni-b13) qualificato localmente. Restano escluse le operazioni su fornitori reali. |
| [30 · Qualificazione e laboratorio](componenti.md#g30) | ADAPT | B04, B10, B14 | IN PROGRESS | [B14](#esito-b14) · Regressioni e accettazione locale. Comparazione di modelli, hardware ed esercizio esclusi. |

<a id="profili"></a>

## 26 profili, 180 contratti e 484 scenari

I blocchi per profilo sono le sedi di riesame della [matrice](copertura.md). Il primo blocco che introduce un comportamento ne possiede la prova. Per H01–H04 applicare i dieci invarianti anche in B01 e B14. Le associazioni AC–contratto per H05–H09 provengono dal [riesame B00](contratti-b00.md), quelle successive dal catalogo del 43. I rimandi AC aprono il gruppo di casi originale.

| Profilo e dettaglio | Blocchi coinvolti | Stato | Evidenza o residuo |
|---|---|---|---|
| [H01 · Perimetro](../../architecture/ai/43-low-level-design/profili-operativi.md#h01) · [analisi](b00.md) | [B00](blocchi.md#b00), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Prova circoscritta a Home privata locale. Altre platee escluse. |
| [H02 · Qualità](../../architecture/ai/43-low-level-design/profili-operativi.md#h02) · [analisi](b00.md) | [B00](blocchi.md#b00), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Controlli ingegneristici separati da qualità percepita e costi effettivi. |
| [H03 · Distribuzione](../../architecture/ai/43-low-level-design/profili-operativi.md#h03) · [analisi](b00.md) | [B00](blocchi.md#b00), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Stack locale con servizi di prova. Nessuna distribuzione in produzione. |
| [H04 · Responsabilità](../../architecture/ai/43-low-level-design/profili-operativi.md#h04) · [analisi](b00.md) | [B00](blocchi.md#b00), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Confini e primi punti incompatibili in [transizione](transizione.md#uscita-b14). Ritiro operativo sospeso. |
| [H05 · Incarico](../../architecture/ai/43-low-level-design/profili-operativi.md#h05) · [dettaglio](#h05) | [B02](blocchi.md#b02), [B07](blocchi.md#b07) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [H06 · Regia](../../architecture/ai/43-low-level-design/profili-operativi.md#h06) · [dettaglio](#h06) | [B03](blocchi.md#b03) | IN PROGRESS | [B03](#esito-b03) · Regia locale e confronto P1. Stato durevole e prove operative in B05–07 e B11. |
| [H07 · Interpretazione](../../architecture/ai/43-low-level-design/profili-operativi.md#h07) · [dettaglio](#h07) | [B02](blocchi.md#b02), [B03](blocchi.md#b03) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [H08 · Contesto](../../architecture/ai/43-low-level-design/profili-operativi.md#h08) · [dettaglio](#h08) | [B02](blocchi.md#b02), [B03](blocchi.md#b03), [B09](blocchi.md#b09) | IN PROGRESS | [H08](#presentazione-home) · Proiezione in Home, classificazione per ramo, verifica dei riferimenti, isolamento e [prove reali](#prove-h08-10). [Interruzione verificata internamente](#prove-h08-14). Restano il raccordo fra profili e la qualifica del ripristino in esercizio. |
| [H09 · Memoria](../../architecture/ai/43-low-level-design/profili-operativi.md#h09) · [dettaglio](#h09) | [B08](blocchi.md#b08) | IN PROGRESS | [B08](#esito-b08) · Campo, adozione e controllo privato. [Passaggio con H08](#ponte-memoria) sulle preferenze personali confermate. |
| [H10 · Ricerca](../../architecture/ai/43-low-level-design/profili-operativi.md#h10) · [dettaglio](#h10) | [B09](blocchi.md#b09) | IN PROGRESS | [B09](#esito-b09) · Uscite locali nella matrice. Casi trasversali e fonti condizionali distinti sotto. |
| [H11 · Apprendimento](../../architecture/ai/43-low-level-design/profili-operativi.md#h11) · [dettaglio](#h11) | [B10](blocchi.md#b10) | IN PROGRESS | [B10](#esito-b10) · Profilo locale verificato. Scoperta e opportunità fuori dal perimetro di apprendimento. |
| [H12 · Criteri](../../architecture/ai/43-low-level-design/profili-operativi.md#h12) · [dettaglio](#h12) | [B10](blocchi.md#b10), [B11](blocchi.md#b11) | IN PROGRESS | [B11](#esito-b11) · [Criteri B10](#esito-b10), costi verificati e conseguenze vincolate. Restano metodi e orizzonti non coperti. |
| [H13 · Piano](../../architecture/ai/43-low-level-design/profili-operativi.md#h13) · [dettaglio](#h13) | [B06](blocchi.md#b06), [B11](blocchi.md#b11) | IN PROGRESS | [B11](#esito-b11) · [Base B06](#esito-b06), corso in sola lettura, settimana e singola istanza. Restano altri metodi e confronto esteso. |
| [H14 · Proattività](../../architecture/ai/43-low-level-design/profili-operativi.md#h14) · [dettaglio](#h14) | [B07](blocchi.md#b07), [B12](blocchi.md#b12) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. [B12](#esito-b12) · Controlli personali e due riquadri Home. Restano i profili non qualificati. |
| [H15 · Mandato](../../architecture/ai/43-low-level-design/profili-operativi.md#h15) · [dettaglio](#h15) | [B01](blocchi.md#b01), [B11](blocchi.md#b11), [B12](blocchi.md#b12) | IN PROGRESS | [B11](#esito-b11) · Conferma e conseguenze personali. Delega, ulteriori destinatari e iniziative autonome separati. |
| [H16 · Esecuzione](../../architecture/ai/43-low-level-design/profili-operativi.md#h16) · [dettaglio](#h16) | [B05](blocchi.md#b05), [B07](blocchi.md#b07), [B11](blocchi.md#b11) | IN PROGRESS | [B11](#esito-b11) · Commit e recupero interattivo oltre la chat. [Monitoraggi](#centro-notifiche) separati. Restano effetti esterni e prove integrate. |
| [H17 · Integrazioni](../../architecture/ai/43-low-level-design/profili-operativi.md#h17) · [dettaglio](#h17) | [B09](blocchi.md#b09), [B13](blocchi.md#b13) | IN PROGRESS | [B13](#esito-b13) · [G29](componenti.md#integrazioni-b13) qualificato localmente. Restano escluse le operazioni su fornitori reali. |
| [H18 · Modelli](../../architecture/ai/43-low-level-design/profili-operativi.md#h18) · [dettaglio](#h18) | [B04](blocchi.md#b04), [B13](blocchi.md#b13) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [H19 · Persistenza](../../architecture/ai/43-low-level-design/profili-operativi.md#h19) · [dettaglio](#h19) | [B05](blocchi.md#b05), [B06](blocchi.md#b06) | IN PROGRESS | [B06](#esito-b06) · Decisione personale e controllo della base corrente. Installazioni e operatori esterni esclusi. |
| [H20 · Accesso](../../architecture/ai/43-low-level-design/profili-operativi.md#h20) · [dettaglio](#h20) | [B01](blocchi.md#b01), [B08](blocchi.md#b08), [B13](blocchi.md#b13) | IN PROGRESS | [B01](#esito-b01) · Intersezione delle fonti e rifiuto di versioni o rotte diverse. [B13](#esito-b13) verifica il destinatario sintetico. Restano escluse le destinazioni esterne. |
| [H21 · Capacità](../../architecture/ai/43-low-level-design/profili-operativi.md#h21) · [dettaglio](#h21) | [B04](blocchi.md#b04), [B12](blocchi.md#b12), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Concorrenza PostgreSQL, quote e arresto locali. Nessuna soglia di carico in esercizio. |
| [H22 · Risorse](../../architecture/ai/43-low-level-design/profili-operativi.md#h22) · [dettaglio](#h22) | [B04](blocchi.md#b04), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Un solo tentativo dopo ritiro e rettifica tardiva. Esclusa fatturazione di terzi. |
| [H23 · Diagnosi](../../architecture/ai/43-low-level-design/profili-operativi.md#h23) · [dettaglio](#h23) | [B01](blocchi.md#b01), [B02](blocchi.md#b02), [B07](blocchi.md#b07), [B12](blocchi.md#b12), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Controlli statici e telemetria di prova. Mancano copertura e allarmi in esercizio. |
| [H24 · Continuità](../../architecture/ai/43-low-level-design/profili-operativi.md#h24) · [dettaglio](#h24) | [B05](blocchi.md#b05), [B08](blocchi.md#b08), [B13](blocchi.md#b13), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Copia PostgreSQL isolata e rientro del seguito. Ripristino su altro host escluso. |
| [H25 · Qualificazione](../../architecture/ai/43-low-level-design/profili-operativi.md#h25) · [dettaglio](#h25) | [B10](blocchi.md#b10), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Matrice, regressioni e suite locale interrotta. Nessuna qualifica di modelli o giudici reali. |
| [H26 · Evoluzione](../../architecture/ai/43-low-level-design/profili-operativi.md#h26) · [dettaglio](#h26) | [B05](blocchi.md#b05), [B14](blocchi.md#b14) | IN PROGRESS | [B14](#esito-b14) · Migrazione locale con lavoro in corso. Versioni miste ed eliminazione dei lettori escluse. |

<a id="h05"></a>

### H05 · Incarico

[Profili](#profili) · [B02](blocchi.md#b02), [B07](blocchi.md#b07) · [AC05-01–AC05-20](../../architecture/ai/43-low-level-design/05-accettazione.md#casi)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C05-01 · Richiesta risolta](../../architecture/ai/43-low-level-design/05-contratti.md#c05-01) | [G07](componenti.md#g07) · [G06](componenti.md#g06) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [C05-02 · Lettura di disponibilità](../../architecture/ai/43-low-level-design/05-contratti.md#c05-02) | [G21](componenti.md#g21) · [G20](componenti.md#g20) | VERIFIED | [B06](#esito-b06) · Lettura protetta sul calendario personale, revisione di insieme e blocco dei cicli aperti. Prove locali. |
| [C05-03 · Comandi e letture del servizio incarichi](../../architecture/ai/43-low-level-design/05-contratti.md#c05-03) | [G20](componenti.md#g20) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [C05-04 · Riscontro composito e pubblicazione](../../architecture/ai/43-low-level-design/05-contratti.md#c05-04) | [G20](componenti.md#g20) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [C05-05 · Proprietà e stati](../../architecture/ai/43-low-level-design/05-esecuzione.md#c05-05) | [G25](componenti.md#g25) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [C05-06 · Transazioni e protezione dai risultati tardivi](../../architecture/ai/43-low-level-design/05-esecuzione.md#concorrenza) | [G25](componenti.md#g25) | IN PROGRESS | [B07](#centro-notifiche) · Home, controllo e pubblicazione in Notifiche sul profilo locale. Limiti ed esercizio nella matrice. |
| [AC05-01](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-01, C05-02 | VERIFIED | [B07](#esito-b07) · B e D producono 15.30–16.15 e CONDITION_FALSE, senza incarico. |
| [AC05-02](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-01 | IN PROGRESS | [B07](#esito-b07) · Citazione informativa e durata necessaria distinta. Testo di chiarimento specifico da approvare. |
| [AC05-03](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03, C05-06 | VERIFIED | [B07](#centro-notifiche) · Replay concorrente della conferma. Conflitto su intento diverso e lettura della ricevuta. Perdita del riscontro T1 in tre browser, rilettura di un solo incarico. |
| [AC05-04](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-02, C05-04 | VERIFIED | [B07](#esito-b07) · Copertura parziale prima e dopo T1. Nessuna prova negativa né avanzamento della lettura valida. |
| [AC05-05](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-02, C05-06 | VERIFIED | [B07](#esito-b07) · Passaggio B → C dopo il primo controllo, nessuna card sulla base precedente. |
| [AC05-06](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-05, C05-06 | VERIFIED | [B07](#esito-b07) · Una presa su due concorrenti, esclusione della generazione scaduta, una card e un solo controllo WINDOW. |
| [AC05-07](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03, C05-06 | VERIFIED | [B07](#esito-b07) · Revoca fra osservazione e decisione. Dopo logout il servizio autonomo riprende dalla presa persa. |
| [AC05-08](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-05 | VERIFIED | [B07](#centro-notifiche) · Ritiro reale del turno, gestione autonoma e causa SOURCE_REMOVED. Gestione da Oggi dopo la cancellazione nei tre browser. |
| [AC05-09](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-04, C05-06 | VERIFIED | [B07](#esito-b07) · Entrambi gli ordini T3/T4 e ricevuta di pubblicazione già conclusa. |
| [AC05-10](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-05, C05-06 | VERIFIED | [B07](#esito-b07) · Osservazione alle 13.59, decisione alle 14.00, stato EXPIRED senza card. |
| [AC05-11](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-05, C05-06 | VERIFIED | [B07](#esito-b07) · Ripresa alle 13.07 dopo presa delle 12.15, tre scadenze saltate e seguito alle 13.15. |
| [AC05-12](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-06 | IN PROGRESS | [B07](#esito-b07) · Rollback della scrittura e lettura della prova mancante o presente. Guasto di rete sul commit T3 da qualificare. |
| [AC05-13](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03, C05-06 | VERIFIED | [B07](#esito-b07) · Account differente e ID inesistente indistinguibili. Correzione del termine e invalidazione della presa precedente. |
| [AC05-14](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-04 | VERIFIED | [B07](#centro-notifiche) · Due lettori della stessa card dopo D e nuova verifica negativa. Due sessioni web per la stessa scheda, stato di lettura condiviso e verifica manuale distinta. |
| [AC05-15](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-04 | IN PROGRESS | [B07](#esito-b07) · Nessuna iniziativa o apprendimento dal riscontro. Percorso facoltativo ancora escluso, verificare in B08 e B12. |
| [AC05-16](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03 | IN PROGRESS | [B07](#esito-b07) · Capacità insufficiente. Nessun incarico e NO_WINDOW storico conservato. Resta da qualificare la resa del rifiuto per capacità nel percorso browser. |
| [AC05-17](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-01 | IN PROGRESS | [B07](#esito-b07) · Ore civili ambigue e inesistenti rifiutate da Temporal. La modifica del termine segnala l’errore. Resta la prova del chiarimento iniziale in chat. |
| [AC05-18](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-05 | VERIFIED | [B07](#esito-b07) · Versione, generazione e storia non ammesse. Ripresa compatibile con una sola responsabilità. |
| [AC05-19](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03, C05-05 | VERIFIED | [B07](#esito-b07) · Rifiuto alle 13.50, sette slot prima di D, una lacuna e nessuna ottava osservazione. |
| [AC05-20](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | C05-03, C05-06 | VERIFIED | [B07](#esito-b07) · Conferma ripetuta dopo stop, ACCEPTED e STOPPED con la stessa identità. |

<a id="h06"></a>

### H06 · Regia

[Profili](#profili) · [B03](blocchi.md#b03) · [AC06-01–AC06-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C06-01 · Ammettere il turno](../../architecture/ai/43-low-level-design/06-regia.md#c06-01) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Regia locale e confronto P1. Stato durevole e prove operative in B05–07 e B11. |
| [C06-02 · Rappresentazione delle parti](../../architecture/ai/43-low-level-design/06-regia.md#c06-02) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Regia locale e confronto P1. Stato durevole e prove operative in B05–07 e B11. |
| [C06-03 · Copertura e scelta del percorso](../../architecture/ai/43-low-level-design/06-regia.md#c06-03) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Regia locale e confronto P1. Stato durevole e prove operative in B05–07 e B11. |
| [C06-04 · P3 e correzioni concorrenti](../../architecture/ai/43-low-level-design/06-regia.md#c06-04) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Revisione e invalidazione pure. Concorrenza locale in B05 e [B07](#centro-notifiche). Qualificare gli altri profili. |
| [C06-05 · Passaggio al dominio e al turno successivo](../../architecture/ai/43-low-level-design/06-regia.md#c06-05) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Revisione e invalidazione pure. Concorrenza locale in B05 e [B07](#centro-notifiche). Qualificare gli altri profili. |
| [AC06-01](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-03, C06-05 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC06-02](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-03, C06-05 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC06-03](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-01, C06-02 | IN PROGRESS | [B03](#esito-b03) · Separazione da P1 e provenienza. Risposta H05 in [B07](#centro-notifiche). Confronto esteso escluso. |
| [AC06-04](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-02, C06-03 | IN PROGRESS | [B03](#esito-b03) · Separazione da P1 e provenienza. Risposta H05 in [B07](#centro-notifiche). Confronto esteso escluso. |
| [AC06-05](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-02, C06-05 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC06-06](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-02, C06-03 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC06-07](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-02, C06-03 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC06-08](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-01, C06-02, C06-03 | VERIFIED | [B03](#esito-b03) · Normalizzazione IT/EN con divieto mantenuto, consultazione sintetica. |
| [AC06-09](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-04 | IN PROGRESS | [B03](#esito-b03) · Revisione e invalidazione pure. Concorrenza locale in B05 e [B07](#centro-notifiche). Qualificare gli altri profili. |
| [AC06-10](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-04 | VERIFIED | [B03](#esito-b03) · Due viste plausibili e seconda opzione mai mostrata impediscono la selezione automatica. |
| [AC06-11](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-04, C06-05 | IN PROGRESS | [B03](#esito-b03) · Revisione e invalidazione pure. Concorrenza locale in B05 e [B07](#centro-notifiche). Qualificare gli altri profili. |
| [AC06-12](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-04, C06-05 | IN PROGRESS | [B03](#esito-b03) · Revisione e invalidazione pure. Concorrenza locale in B05 e [B07](#centro-notifiche). Qualificare gli altri profili. |
| [AC06-13](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-01, C06-04 | TODO | — |
| [AC06-14](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-01, C06-05 | TODO | — |
| [AC06-15](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-02, C06-03 | TODO | — |
| [AC06-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | C06-05 | TODO | — |

<a id="h07"></a>

### H07 · Interpretazione

[Profili](#profili) · [B02](blocchi.md#b02), [B03](blocchi.md#b03) · [AC07-01–AC07-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C07-01 · Vista di interpretazione](../../architecture/ai/43-low-level-design/07-contratti.md#c07-01) | [G09](componenti.md#g09) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [C07-02 · Schema proposto per una domanda e al massimo un avviso](../../architecture/ai/43-low-level-design/07-contratti.md#c07-02) | [G07](componenti.md#g07) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [C07-03 · Vincoli semantici oltre lo schema](../../architecture/ai/43-low-level-design/07-contratti.md#c07-03) | [G07](componenti.md#g07) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [C07-04 · Costruzione della richiesta interna](../../architecture/ai/43-low-level-design/07-contratti.md#c07-04) | [G07](componenti.md#g07) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [C07-05 · Adattatore e controlli in ordine](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-05) | [G08](componenti.md#g08) | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| [C07-06 · Richieste di strumento e risultati fuori ordine](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-06) | [G27](componenti.md#g27) | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [C07-07 · Comporre la risposta](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-07) | [G06](componenti.md#g06) | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [C07-08 · Diagnosi minima e dipendenze da H08](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-08) | [G26](componenti.md#g26) | IN PROGRESS | [B03](#esito-b03) · Motivi finiti e dipendenze locali. Misure di costo e telemetria di produzione in B04 e B13–14. |
| [AC07-01](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-02, C07-03 | VERIFIED | [B03](#esito-b03) · Array invertito, stessa decisione e stessi vincoli. |
| [AC07-02](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-03, C07-04 | VERIFIED | [B03](#esito-b03) · Divieto recuperato dal testo con portata certa. |
| [AC07-03](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-03, C07-04 | VERIFIED | [B03](#esito-b03) · Rifiutato scambio tra termine e fine fascia. |
| [AC07-04](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-03, C07-04 | VERIFIED | [B03](#esito-b03) · Rifiutati durata inventata ed estratto ambiguo. |
| [AC07-05](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-02, C07-05 | VERIFIED | [B03](#esito-b03) · Chiavi duplicate letterali e con escape respinte prima della mappa. |
| [AC07-06](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-02, C07-05 | VERIFIED | [B03](#esito-b03) · Rifiutati campo aggiunto, versione, null e seconda radice. |
| [AC07-07](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-05, C07-07, C07-08 | VERIFIED | [B03](#esito-b03) · Troncamento, rifiuto, annullamento, scadenza e dimensione distinti. |
| [AC07-08](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-01, C07-05, C07-08 | VERIFIED | [B03](#esito-b03) · Arresto se la busta intera con divieto eccede il limite. |
| [AC07-09](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-01, C07-03 | IN PROGRESS | [B03](#esito-b03) · Testo esterno solo informativo. Trasporto di terzi escluso in [B13](#esito-b13). |
| [AC07-10](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-06 | VERIFIED | [B03](#esito-b03) · Due letture, ordine inverso, doppioni, risultato estraneo e conflitto. |
| [AC07-11](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-06, C07-07 | VERIFIED | [B03](#esito-b03) · Copertura incompleta distinta da assenza, con e senza avviso. |
| [AC07-12](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-06, C07-07 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC07-13](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-07 | IN PROGRESS | [B03](#esito-b03) · [B02](#esito-b02) · Recupero del turno e forma ACCEPTED con STOPPED. Replay del mandato locale in [B07](#centro-notifiche). Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC07-14](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-07, C07-08 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC07-15](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-01, C07-04 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| [AC07-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | C07-04, C07-08 | IN PROGRESS | [B03](#esito-b03) · Replay senza interprete e conflitto su contenuto cambiato. Ripetizione oltre il giorno sul mandato in B07. |

<a id="h08"></a>

### H08 · Contesto

[Profili](#profili) · [B02](blocchi.md#b02), [B03](blocchi.md#b03), [B09](blocchi.md#b09) · [AC08-01–AC08-40](../../architecture/ai/43-low-level-design/08-accettazione.md#casi)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C08-01 · Dal lavoro al fabbisogno](../../architecture/ai/43-low-level-design/08-contratti.md#c08-01) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Nel dialogo Home il piano associa richiesta corrente, continuità, strategia e componente protetta. Le letture native hanno scopi separati. [Proiezione](#prove-h08-6). Resta il raccordo con i profili oltre Home. |
| [C08-02 · Dichiarare la prova necessaria](../../architecture/ai/43-low-level-design/08-contratti.md#c08-02) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Agenda corrente, dati di ottobre e simulazione hanno basi distinte. La lettura non ricostruisce uno stato storico assente. [Casi](#prove-h08-7). Resta la prova di copertura generale H10. |
| [C08-03 · Acquisizione, verifica e conflitti](../../architecture/ai/43-low-level-design/08-contratti.md#c08-03) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Fonti dipendenti, rettifica ed errore di calendario trattati come condizioni sulla conclusione. [Prove](#prove-h08-7). La ricerca ulteriore dipende da H10 e H17. |
| [C08-04 · Quando si può procedere](../../architecture/ai/43-low-level-design/08-contratti.md#c08-04) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Disponibilità senza prova corrente resa sconosciuta. Gruppi indivisibili mantenuti o richiesta di chiarimento. [Prove](#prove-h08-12). Resta la composizione fra profili. |
| [C08-05 · Sequenza applicativa](../../architecture/ai/43-low-level-design/08-composizione.md#c08-05) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Acquisizione prima della ricerca nel ramo e prenotazioni condivise prima delle letture. [Prove](#prove-h08-6). Resta il percorso completo delle altre superfici. |
| [C08-06 · Unità indivisibili, selezione e ordine](../../architecture/ai/43-low-level-design/08-composizione.md#c08-06) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Coppie della conversazione, negazioni e condizioni protette. Risultato orfano rifiutato, nuova domanda verificata in Temporal. [Prove](#prove-h08-9). Nessun protocollo di strumenti abilitato su Home. |
| [C08-07 · Verifica del budget effettivo](../../architecture/ai/43-low-level-design/08-composizione.md#c08-07) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Controllo della busta effettiva, schema di interpretazione in laboratorio, margini e prenotazione per tentativo. [Prove](#prove-h08-9). La qualifica rimane specifica per adattatore. |
| [C08-08 · Ultima verifica e protezione dai tagli successivi](../../architecture/ai/43-low-level-design/08-composizione.md#c08-08) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Rivalutazione al secondo tentativo e controllo del corpo reale prima della credenziale. [Prove](#prove-h08-9). Restano i profili di destinazione non attivati. |
| [C08-09 · Identificare ciò che la persona ha visto](../../architecture/ai/43-low-level-design/08-continuita.md#c08-09) | [G05](componenti.md#g05) | IN PROGRESS | [H08](#presentazione-home) · [Viste Web](#prove-h08-8) e [interruzione orale interna](#prove-h08-14). Da qualificare durata e gestione completa in H19. Canale vocale rinviato. |
| [C08-10 · Compressione e riuso](../../architecture/ai/43-low-level-design/08-continuita.md#c08-10) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Sintesi tematiche su richiesta con opt-in, isolamento, ricalcolo e ritiro. [Prove](#prove-h08-8). Riuso autorizzato tra chat limitato alle categorie documentate. |
| [C08-11 · Dal controllo d’accesso al riscontro](../../architecture/ai/43-low-level-design/08-continuita.md#c08-11) | [G09](componenti.md#g09) | IN PROGRESS | [H08](#presentazione-home) · Viste private e ricostruzione per destinatario sintetico. [Prove](#prove-h08-13). Il canale condiviso resta inattivo. Nessuna implicazione sul trattamento interno del modello. |
| [C08-12 · Revoca, rettifica ed eliminazione durante il lavoro](../../architecture/ai/43-low-level-design/08-continuita.md#c08-12) | [G18](componenti.md#g18) | IN PROGRESS | [H08](#presentazione-home) · Revoca in coda, consegna incerta, stima ricalcolata e [ripristino controllato](#prove-h08-13). La custodia indipendente e il blocco operativo del ripristino in esercizio restano aperti. |
| [C08-13 · Osservabilità e passaggio a H09](../../architecture/ai/43-low-level-design/08-continuita.md#c08-13) | [G26](componenti.md#g26) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · [Manifesto](#prove-h08-12) e passaggio controllato al proprietario per la famiglia attività. Restano le altre famiglie e l’ammissione di ipotesi. |
| [AC08-01](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-09 | VERIFIED | [H08](#presentazione-home) · Sul calendario di prova del 14–15 gennaio 2027, citazione sulla superficie originale dopo ordine inverso e calcolo di ottobre. Laboratorio corretto, conflitto delle 16 segnalato e orario del lavoro invariato. |
| [AC08-02](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-04, C08-09 | VERIFIED | [H08](#presentazione-home) · Due ordini ammissibili richiedono citazione. Confermato nel test HTTP e nel chiarimento tra elenchi sul ramo attivo. |
| [AC08-03](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-09 | VERIFIED | [H08](#presentazione-home) · Vitest respinge ordine inverso, duplicati e pagina incompleta. HTTP ripresenta le opzioni in assenza della ricevuta sulla superficie. |
| [AC08-04](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-09 | VERIFIED | [H08](#presentazione-home) · [Prova interna](#prove-h08-14). Interruzione durante la prima opzione, seconda non risolta. Riproposte solo le alternative autorizzate nel risultato del motore. Canale vocale rinviato. |
| [AC08-05](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-03, C08-09 | VERIFIED | [H08](#presentazione-home) · Dopo eliminazione confermata e inserimento di un corso sostitutivo nello stesso orario la citazione segnala la voce non più corrente senza sostituirla. |
| [AC08-06](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-01, C08-04 | VERIFIED | [H08](#presentazione-home) · Nel caso del laboratorio la richiesta di 30 minuti riceve il limite di 45. Risposta di lettura senza alcuna modifica. |
| [AC08-07](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-05, C08-09, C08-12 | VERIFIED | [H08](#presentazione-home) · Differenza riprodotta prima della correzione. La variante con lista invertita non governa il ramo originale. Citazione trasversale respinta, conflitto reale delle 16 rilevato dopo la ripresa. |
| [AC08-08](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-01, C08-05, C08-10 | VERIFIED | [H08](#presentazione-home) · Sintesi parziale a richiesta, senza titolo privato o comandi. Prove PostgreSQL su accesso bilaterale, ambiguità fra fonti, pausa, ritiro e cronologia priva di copia. Impostazione e isolamento verificati in Vitest. |
| [AC08-09](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-06, C08-08, C08-10 | VERIFIED | [H08](#presentazione-home) · Divieto conservato a tre profondità su 121 scambi. Piano privo di versione respinto. Copertura insufficiente segnalata prima della composizione. |
| [AC08-10](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-02, C08-03 | VERIFIED | [H08](#presentazione-home) · Il test HTTP risolve il laboratorio delle 16 dopo il turno 13–15 solo per relazione temporale verificata. |
| [AC08-11](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-01 | VERIFIED | [H08](#presentazione-home) · Test del calendario personale con memoria attiva e sospesa a parità di orario. Altro account escluso. |
| [AC08-12](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-01 | VERIFIED | [H08](#presentazione-home) · Prezzi espliciti in ordine inverso con preferenza mattutina e risparmio di 15,10 EUR per la sera. Il browser privo del riscontro non associa gli importi. |
| [AC08-13](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-01, C08-02 | VERIFIED | [H08](#presentazione-home) · Ottobre con tre attività, una registrazione, una non svolta e una pianificata. Nessun minuto dalle durate pianificate. Prova separata di pausa, sovrapposizione al confine del mese e sessione aperta. |
| [AC08-14](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-02 | VERIFIED | [H08](#presentazione-home) · Correzione successiva della registrazione di ottobre da 60 a 30 minuti. Totale aggiornato e rifiuto della ricostruzione storica. Dopo cancellazione totale zero. |
| [AC08-15](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-02, C08-04 | VERIFIED | [H08](#presentazione-home) · La simulazione del trasferimento non libera la finestra reale delle 10. Lettura esplicita degli intervalli e impossibilità di confermare la simulazione. |
| [AC08-16](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-02, C08-04 | VERIFIED | [H08](#presentazione-home) · Liste per due venerdì su settimane diverse richiedono disambiguazione. In giornata con ora ripetuta il controllo conservativo chiede data, ora e fuso prima della presentazione. |
| [AC08-17](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-02, C08-03, C08-04 | VERIFIED | [H08](#presentazione-home) · Errore della fonte con altra lettura vuota lascia il totale sconosciuto. La prova PostgreSQL del monitoraggio restituisce UNKNOWN e vieta una nuova conferma su base incerta. |
| [AC08-18](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-03, C08-12 | VERIFIED | [H08](#presentazione-home) · Un inserimento concorrente nella finestra impedisce la prima pubblicazione. Eliminato il conflitto, una nuova lettura consente una sola scheda. |
| [AC08-19](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-03 | VERIFIED | [H08](#presentazione-home) · Due copie, una sola origine. La nota richiesta mancante o fuori tempo impedisce la conclusione. Nota contraria inclusa nella prova e conflitto conservato. |
| [AC08-20](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-03, C08-04 | VERIFIED | [H08](#presentazione-home) · Due letture chiuse separatamente non formano una prova congiunta senza coerenza. A livello HTTP la Timeline viene riletta e un nuovo conflitto invalida la compatibilità. |
| [AC08-21](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-06, C08-07 | VERIFIED | [H08](#presentazione-home) · Il limite 3.072 conserva l’intero nucleo da 2.650 e omette l’aggiunta facoltativa da 480. Il gateway verifica anche il tetto di spesa. |
| [AC08-22](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-06, C08-07 | VERIFIED | [H08](#presentazione-home) · Con eccezione indivisibile, 3.130 non entrano in 3.072. La prova verifica il rifiuto e la conservazione esatta quando il limite sale a 3.130. |
| [AC08-23](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-07 | VERIFIED | [H08](#presentazione-home) · Conteggio a busta effettiva per accento, ideogrammi, emoji, virgolette e caratteri di controllo. Misura per rotta sul secondo destinatario. |
| [AC08-24](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-08 | VERIFIED | [H08](#presentazione-home) · Proiezione rifiutata se rimuove o riordina un frammento, cambia il ruolo o altera la revisione del piano. |
| [AC08-25](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-07, C08-08 | VERIFIED | [H08](#presentazione-home) · Controllo della busta effettiva. Un’aggiunta oltre limite fallisce per dimensione. Anche schema e strumento sotto limite sono rifiutati sul profilo testuale. Il profilo di interpretazione locale conta schema e margine. |
| [AC08-26](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-06, C08-10 | VERIFIED | [H08](#presentazione-home) · Conservazione della coppia in reconcile e rifiuto del risultato orfano nel profilo Home. Un nuovo compito indipendente legge Inglese alle 11 da Temporal dopo il rifiuto delle 09. Nessuna riparazione automatica. |
| [AC08-27](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-08, C08-11 | VERIFIED | [H08](#presentazione-home) · Secondo profilo incompatibile rifiutato, alternativa ammessa rivalutata sul gruppo integro. Dispatch nega configurazioni cambiate e spesa insufficiente. |
| [AC08-28](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-07, C08-11 | VERIFIED | [H08](#presentazione-home) · Contatore remoto escluso prima della consegna. L’adattatore locale misura i byte UTF-8 effettivi. |
| [AC08-29](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-05 | VERIFIED | [H08](#presentazione-home) · Arresto su cursore ricorrente, lettura della pagina successiva della stessa fotografia e controllo delle versioni osservati. |
| [AC08-30](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-05 | VERIFIED | [H08](#presentazione-home) · Due thread sincronizzati richiedono 6 su 10. Uno solo ammesso, residuo di 4 spendibile una volta. Controllo anche prima della lettura della fonte. |
| [AC08-31](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-11 | VERIFIED | [H08](#presentazione-home) · Un titolo contenente «Elimina evento» resta dato letterale. Il messaggio locale non modifica il calendario, la voce indicata è rileggibile e la citazione ambigua riceve conflitto. |
| [AC08-32](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-11 | VERIFIED | [H08](#presentazione-home) · La proiezione rifiuta strumenti nativi attivati. Il gateway confronta la configurazione qualificata e respinge cambi di modalità. |
| [AC08-33](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-11 | VERIFIED | [H08](#presentazione-home) · Due classi accettate separatamente vengono bloccate insieme quando la loro unione è esclusa. |
| [AC08-34](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-11 | VERIFIED | [H08](#presentazione-home) · Nuovo piano e destinatario sintetico. Ricostruito il solo orario autorizzato da fonte canonica ammessa. Rifiutati frammenti, campo aggiuntivo, derivato, classifica o provenienza privata. Nessun canale condiviso attivato. |
| [AC08-35](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-11, C08-12 | VERIFIED | [H08](#presentazione-home) · Revoca prima della presa in carico con zero invii e riscontro di mancato invio. Dopo timeout con revoca, un solo passaggio possibile, importo esposto, nessuna pubblicazione o ulteriore tentativo. |
| [AC08-36](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-10, C08-12 | VERIFIED | [H08](#presentazione-home) · Eliminazione durante la proiezione della sintesi, rilettura e nuova domanda senza riuso. Prova separata di ricostruzione concorrente dell’indice PostgreSQL dopo ritiro e correzione. |
| [AC08-37](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-10, C08-12 | VERIFIED | [H08](#presentazione-home) · Su PostgreSQL temporaneo la copia vecchia del testo con identificatori correnti non supera il controllo indipendente. Nessun risultato dalla versione precedente, solo il documento ancora pertinente dopo il riallineamento. La custodia reale resta in C08-12. |
| [AC08-38](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-12, C08-13 | VERIFIED | [H08](#presentazione-home) · Stessa cancellazione in PostgreSQL. Ipotesi ritirata, stima descrittiva ricalcolata da 45 a 30 minuti su osservazioni controllate. Regola di 25 minuti conservata, incarico modificabile e arrestabile. |
| [AC08-39](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-13 | VERIFIED | [H08](#presentazione-home) · Offerta automatica seguita da scelta forzata senza voto. Verificata anche la precedenza di regole esplicite. |
| [AC08-40](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) | C08-13 | VERIFIED | [H08](#presentazione-home) · Tre segmenti e destinatario legati al tentativo simulato. Uso interno del fornitore non osservabile. Prova separata in PostgreSQL della base di calendario e del blocco con manifesto mancante, scaduto o sostituito. |

<a id="h09"></a>

### H09 · Memoria

[Profili](#profili) · [B08](blocchi.md#b08) · [AC09-01–AC09-52](../../architecture/ai/43-low-level-design/09-accettazione.md#casi)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C09-01 · Separare le decisioni](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-01) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Dichiarazione, conferma e riuso per turno distinti. Restano lavorazioni differite e altre modalità di conservazione. |
| [C09-02 · Da testo libero a candidato verificabile](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-02) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Candidato locale tipizzato IT/EN per attività, fonte diretta e modifica esatta. Restano il profilo linguistico memory_claim_v1 e le relazioni fra più clausole. |
| [C09-03 · Ammissione per famiglia](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-03) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [H09](#memoria-h09) · Preferenze confermate, dichiarazioni di orario revocabili e divieto sugli acquisti. Restano le altre famiglie. |
| [C09-04 · Quando chiedere e come rispondere](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-04) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Conferma unica della proposta, omonimi e riscontro dopo riinvio. Altri ambiti da qualificare. |
| [C09-05 · Identità, dimensione e tempo](../../architecture/ai/43-low-level-design/09-regole.md#c09-05) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Attività, livello, dimensione e due tempi. Decorrenze future escluse. |
| [C09-06 · Modifica parziale e sospensione](../../architecture/ai/43-low-level-design/09-regole.md#c09-06) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Operazioni per campo, eredità, maschera settimanale e ritiro. |
| [C09-07 · Applicabilità e precedenza](../../architecture/ai/43-low-level-design/09-regole.md#c09-07) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [H09](#memoria-h09) · Condizioni concorrenti venerdì e luogo. Restano combinazioni temporali ulteriori. |
| [C09-08 · Compatibilità con il candidato e percorso di evoluzione](../../architecture/ai/43-low-level-design/09-regole.md#c09-08) | [G17](componenti.md#g17) · [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Trasferimento 205 su dati locali e rifiuto dello scrittore precedente. Rilascio online escluso. |
| [C09-09 · Identità e indipendenza delle prove](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-09) | [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Identità, copia e radice per adozione. Episodi e stime esclusi. |
| [C09-10 · Scritture, ripetizioni e concorrenza](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-10) | [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Controllo della fonte sotto blocco e riscontro sullo stesso turno. [Concorrenza e ripetizione](#esito-b08). Consolidamento differito escluso. |
| [C09-11 · Stati separati e rivalutazione](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-11) | [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Separazione di conferma, fonte e applicabilità. Nessun aggiornamento automatico. |
| [C09-12 · Riuso con H08, H10, H11 e H14](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-12) | [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Esclusione prima della lettura per agenda e confronto corsi. Restano ricerca, stime e iniziativa. |
| [C09-13 · Cosa deve poter vedere e cambiare la persona](../../architecture/ai/43-low-level-design/09-controllo.md#c09-13) | [G18](componenti.md#g18) | IN PROGRESS | [H09](#memoria-h09) · Controlli separati in Account, inclusa correzione, rimozione e revoca. Restano stime e altri ambiti. |
| [C09-14 · Significato dei comandi](../../architecture/ai/43-low-level-design/09-controllo.md#c09-14) | [G18](componenti.md#g18) | IN PROGRESS | [H08 ↔ H09](#prove-ponte-memoria) · Esclusione per una risposta nelle letture locali, [pausa e ritiro](#esito-b08). Restano divieti estesi ai derivati e controlli differiti. |
| [C09-15 · Impedire che una deduzione rifiutata ritorni](../../architecture/ai/43-low-level-design/09-controllo.md#c09-15) | [G18](componenti.md#g18) | IN PROGRESS | [H09](#memoria-h09) · Rifiuto per significato del comune orario, persistente al cambio lingua e fonte. Da verificare per studio e stime. |
| [C09-16 · Ritiro selettivo e prove alternative](../../architecture/ai/43-low-level-design/09-controllo.md#c09-16) | [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Ritiro sincrono di collegamenti, copie e valori. Proiezioni oltre l’indice locale escluse. |
| [C09-17 · Ricostruzione, migrazioni e recupero](../../architecture/ai/43-low-level-design/09-controllo.md#c09-17) | [G18](componenti.md#g18) | IN PROGRESS | [B08](#esito-b08) · Migrazione e ricostruzione locale con prova indipendente simulata. Esercizio escluso. |
| [AC09-01](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-01, C09-02, C09-03 | TODO | — |
| [AC09-02](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-02 | TODO | — |
| [AC09-03](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-02, C09-11 | TODO | — |
| [AC09-04](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-01, C09-14 | TODO | — |
| [AC09-05](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-03, C09-04, C09-12 | VERIFIED | [H09](#memoria-h09) · Consenso separato e ramo vivo. In ufficio, a casa e senza contesto. Dopo il ritiro della rettifica non ricompare l’orario precedente. |
| [AC09-06](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-04, C09-10 | VERIFIED | [H08 ↔ H09](#prove-ponte-memoria) · Dopo la conferma esplicita di Inglese, 45 minuti e sera. Due invii della stessa conferma, una generazione e una sola parte adopted riletta per il turno. |
| [AC09-07](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-02, C09-04 | VERIFIED | [H08 ↔ H09](#prove-ponte-memoria) · Due titoli uguali anche per sola differenza di maiuscole, sia alla richiesta sia dopo la proposta. Chiarimento, due attività invariate e zero regole. |
| [AC09-08](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-02, C09-03 | VERIFIED | [H08 ↔ H09](#prove-ponte-memoria) · Fonte sintetica generata con affermazione di consenso e riferimenti alla proposta. Nessuna adozione o ricevuta di modifica. Respinta anche una conferma apparentemente valida sul documento alterato. |
| [AC09-09](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-02, C09-03 | TODO | — |
| [AC09-10](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-03, C09-12 | TODO | — |
| [AC09-11](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-01, C09-04 | TODO | — |
| [AC09-12](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-01, C09-03, C09-04 | TODO | — |
| [AC09-13](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-06, C09-08 | VERIFIED | [B08](#esito-b08) · Durata 30, mattino nella settimana e sera oltre il termine. |
| [AC09-14](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-06, C09-08 | VERIFIED | [B08](#esito-b08) · Maschera della fascia, durata 45 senza ripiego. |
| [AC09-15](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-06, C09-14 | VERIFIED | [B08](#esito-b08) · Rimozione eccezione, torna la base senza modificare la durata. |
| [AC09-16](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-06, C09-08, C09-14 | VERIFIED | [B08](#esito-b08) · Rimozione della fascia di base, mattino autonomo fino a scadenza. |
| [AC09-17](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-06, C09-07 | TODO | — |
| [AC09-18](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-07 | TODO | — |
| [AC09-19](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-07 | VERIFIED | [H09](#memoria-h09) · Venerdì e luogo contemporanei. Chiarimento su orari discordi e risposta diretta in caso di accordo. |
| [AC09-20](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-07 | VERIFIED | [H09](#memoria-h09) · Richiesta domenica per il lunedì successivo, durata di base 45. |
| [AC09-21](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-07 | VERIFIED | [H09](#memoria-h09) · Settimana di marzo con cambio di ora legale in Italia, lettura da New York. Durata 30 fino al microsecondo precedente le 22 UTC e 45 al confine. |
| [AC09-22](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-07 | TODO | — |
| [AC09-23](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-08, C09-13 | VERIFIED | [B08](#esito-b08) · Due tempi e modifica retroattiva. Nessuna riscrittura di sessioni. |
| [AC09-24](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-05, C09-08, C09-13 | VERIFIED | [H09](#memoria-h09) · Rinomina e ritiro su dati controllati in PostgreSQL. Il secondo titolo omonimo non eredita la regola amministrabile della prima attività. |
| [AC09-25](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-10 | VERIFIED | [B08](#esito-b08) · Una sola modifica su due comandi concorrenti. |
| [AC09-26](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-10 | VERIFIED | [B08](#esito-b08) · Replay dopo oblio, nessuna ricreazione. Risposta persa simulata dal riinvio. |
| [AC09-27](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-10 | VERIFIED | [B08](#esito-b08) · La stessa chiave con valore diverso è respinta. |
| [AC09-28](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-10 | VERIFIED | [H08 ↔ H09](#prove-ponte-memoria) · In chat il cambio di fuso e il lunedì successivo impediscono di usare la proposta precedente. Dopo il ritiro una conferma obsoleta non ripristina la preferenza. |
| [AC09-29](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-09 | TODO | — |
| [AC09-30](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-09 | TODO | — |
| [AC09-31](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-09, C09-12 | TODO | — |
| [AC09-32](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-11, C09-12 | TODO | — |
| [AC09-33](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-11 | TODO | — |
| [AC09-34](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-09, C09-12 | IN PROGRESS | [B14](#esito-b14) · V46 su derivati simulati. Mancano indicizzatore e sintesi effettivi del suggerimento. |
| [AC09-35](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-10, C09-11, C09-17 | TODO | — |
| [AC09-36](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-11 | TODO | — |
| [AC09-37](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-14 | IN PROGRESS | [H09](#memoria-h09) · Esclusione del messaggio composto e riscontro dopo riattivazione. Da verificare riesame differito. |
| [AC09-38](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-12, C09-14 | VERIFIED | [H08 ↔ H09](#prove-ponte-memoria) · Risposta di agenda identica alla neutra e confronto corsi senza leggere le preferenze, ordine richiesto intatto. Al turno successivo tornano i 60 minuti e la fascia mattutina nei rispettivi casi. |
| [AC09-39](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-13, C09-14 | IN PROGRESS | [H09](#memoria-h09) · Nessun recupero dopo il periodo di pausa. Manca una corsa con estrazione differita. |
| [AC09-40](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-15 | IN PROGRESS | [H09](#memoria-h09) · Rifiuto valido in IT/EN sul comune orario. Da verificare su R. |
| [AC09-41](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-15 | IN PROGRESS | [H09](#memoria-h09) · Dichiarazione equivalente successiva e blocco della famiglia. Da verificare su R. |
| [AC09-42](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-15 | IN PROGRESS | [H09](#memoria-h09) · Rifiuto e successiva dichiarazione diretta distinti. Da verificare su R. |
| [AC09-43](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-16 | IN PROGRESS | [B08](#esito-b08) · Due fonti dello stesso valore, ritiro della fonte e della copia. Programmi esterni esclusi. |
| [AC09-44](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-16 | IN PROGRESS | [B08](#esito-b08) · Congiunzione di dipendenze in unità. Compatibilità con agenda esterna esclusa. |
| [AC09-45](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-16 | VERIFIED | [H09](#memoria-h09) · Cancellazione della chat su PostgreSQL con ipotesi e campioni controllati, stima ricalcolata da 45 a 30, regola da 25 ancora disponibile e modifica successiva esplicita dell’agenda. |
| [AC09-46](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-14, C09-16 | VERIFIED | [H09](#memoria-h09) · Incarico attivo dopo il ritiro della chat, vecchia fonte inutilizzabile, stop confermato dal proprietario e consegna tardiva rifiutata. |
| [AC09-47](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-16 | IN PROGRESS | [B08](#esito-b08) · Generazione e rifiuto di lavoro superato. Nessun suggerimento differito abilitato. |
| [AC09-48](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-17 | TODO | — |
| [AC09-49](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-17 | IN PROGRESS | [B08](#esito-b08) · Controllo della generazione del proprietario. Indici H10 esclusi. |
| [AC09-50](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-17 | IN PROGRESS | [B08](#esito-b08) · Rifiuto di copia mista, controllo assente o PREPARED. Ripristino infrastrutturale escluso. |
| [AC09-51](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-13, C09-17 | TODO | — |
| [AC09-52](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | C09-13 | VERIFIED | [B08](#esito-b08) · 101 attività, pagine da 25, cursore respinto dopo ritiro, cambio settimana o manomissione. |

<a id="h10"></a>

### H10 · Ricerca

[Profili](#profili) · [B09](blocchi.md#b09) · [AC10-01–AC10-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C10-01 · Piano di prova per bisogno](../../architecture/ai/43-low-level-design/10-prove.md#c10-01) | [G10](componenti.md#g10) | IN PROGRESS | [B09](#esito-b09) · Bisogno di dialogo, principal, compartimento e versione. |
| [C10-02 · Traduzione verso le fonti e chiusura](../../architecture/ai/43-low-level-design/10-prove.md#c10-02) | [G10](componenti.md#g10) | IN PROGRESS | [B09](#esito-b09) · Pagine e aggregazione autorizzata su dati simulati. |
| [C10-03 · Ricerca libera riproducibile](../../architecture/ai/43-low-level-design/10-prove.md#c10-03) | [G11](componenti.md#g11) | IN PROGRESS | [B09](#esito-b09) · Ricerca GIN e codici esatti. Nessuna espansione per sinonimi. |
| [C10-04 · Asserzioni e passaggio a H08](../../architecture/ai/43-low-level-design/10-prove.md#c10-04) | [G11](componenti.md#g11) | IN PROGRESS | [B09](#esito-b09) · Gruppi conservati nel dialogo. Fatti tipizzati sotto simulazione. |
| [C10-05 · Ciclo di vita dell’indice](../../architecture/ai/43-low-level-design/10-prove.md#c10-05) | [G11](componenti.md#g11) | IN PROGRESS | [B09](#esito-b09) · Ritiro e cambio di indice PostgreSQL a definizione invariata. |
| [C10-06 · Fonti documentali condizionali](../../architecture/ai/43-low-level-design/10-prove.md#c10-06) | [G11](componenti.md#g11) | TODO | — |
| [C10-07 · Diagnosi per il confronto già previsto](../../architecture/ai/43-low-level-design/10-prove.md#c10-07) | [G11](componenti.md#g11) | IN PROGRESS | [B09](#esito-b09) · Distinti rifiuto della lettura e mancato spazio. Confronto reale escluso. |
| [AC10-01](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-01 | IN PROGRESS | [B09](#esito-b09) · Omonimi fra rami e titolari. Non provata la selezione di un programma per giorno. |
| [AC10-02](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-01 | TODO | — |
| [AC10-03](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | IN PROGRESS | [B09](#esito-b09) · Fonte mancante e pagina parziale simulate impediscono la chiusura. |
| [AC10-04](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | TODO | — |
| [AC10-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | IN PROGRESS | [B09](#esito-b09) · Titolare diverso e famiglia non ammessa. Nessun totale deducibile dal risultato. |
| [AC10-06](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | VERIFIED | [B09](#esito-b09) · Tre origini distinte visibili senza attestazione di totale dopo il declassamento. |
| [AC10-07](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | VERIFIED | [B09](#esito-b09) · Pagina vuota seguita da ciclo, nessun rilascio del campione. |
| [AC10-08](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-02 | IN PROGRESS | [B09](#esito-b09) · Totale vietato dal lettore, richiesta privata senza conteggi. |
| [AC10-09](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-03 | IN PROGRESS | [B09](#esito-b09) · B2-17 distinto da B2-71. Nessuna riscrittura attiva. |
| [AC10-10](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-03 | IN PROGRESS | [B09](#esito-b09) · Deduplicazione per origine. Fusione di varianti non attivata. |
| [AC10-11](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-03 | VERIFIED | [B09](#esito-b09) · Altro titolare e ramo parallelo esclusi dalla ricerca e dal contesto. |
| [AC10-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-04 | IN PROGRESS | [B09](#esito-b09) · Dipendenza mancante e rettifica. Applicazione al piano rinviata a B11. |
| [AC10-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-04 | IN PROGRESS | [B09](#esito-b09) · Conflitto tipizzato senza azione. Non provata la presentazione della scadenza. |
| [AC10-14](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-05 | IN PROGRESS | [B09](#esito-b09) · Cambio di versione di un turno non selezionato. Resta la prova aggregata sul calendario. |
| [AC10-15](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-05 | IN PROGRESS | [B09](#esito-b09) · Ritiro concorrente e vecchia revisione tardiva simulata. Nessun ritorno applicativo alla vecchia generazione. |
| [AC10-16](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-05 | IN PROGRESS | [B09](#esito-b09) · Confronto della revisione e delle chiavi durante il cambio fisico, a parità di definizione. |
| [AC10-17](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-06 | TODO | — |
| [AC10-18](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-06 | TODO | — |
| [AC10-19](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-06 | TODO | — |
| [AC10-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) | C10-07 | VERIFIED | [B09](#esito-b09) · Smentita presente al compositore ma fuori budget. Chiarimento senza cambio di motore. |

<a id="h11"></a>

### H11 · Apprendimento

[Profili](#profili) · [B10](blocchi.md#b10) · [AC11-01–AC11-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C11-01 · Osservazioni ammissibili](../../architecture/ai/43-low-level-design/11-stime.md#c11-01) | [G19](componenti.md#g19) | IN PROGRESS | [B10](#esito-b10) · Stati, unione degli intervalli e ritiro nel profilo Activity. |
| [C11-02 · Contratto di confronto](../../architecture/ai/43-low-level-design/11-stime.md#c11-02) | [G19](componenti.md#g19) | VERIFIED | [B10](#esito-b10) · Vista emessa, presentazione e selezione separate nel contratto locale. |
| [C11-03 · E0 ed E1](../../architecture/ai/43-low-level-design/11-stime.md#c11-03) | [G19](componenti.md#g19) | VERIFIED | [B10](#esito-b10) · Risoluzione esplicita, mediana, estremi e copertura con denominatore attestato. |
| [C11-04 · E2 come spareggio reversibile](../../architecture/ai/43-low-level-design/11-stime.md#c11-04) | [G19](componenti.md#g19) | VERIFIED | [B10](#esito-b10) · Spareggio sintetico, margine, periodi, posizione e ordine interno. |
| [C11-05 · Fasi temporali, invalidazione e riuso](../../architecture/ai/43-low-level-design/11-stime.md#c11-05) | [G19](componenti.md#g19) | VERIFIED | [B10](#esito-b10) · Cambio di regime, entrambe le finestre, revoca e nuova generazione. |
| [C11-06 · Scoperta e prova di utilità](../../architecture/ai/43-low-level-design/11-stime.md#c11-06) | [G19](componenti.md#g19) | IN PROGRESS | [B10](#esito-b10) · Diagnostica temporale. Nessuna scoperta attivata, opportunità in B12. |
| [AC11-01](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-01 | VERIFIED | [B10](#esito-b10) · Nessun minuto futuro dalla pianificazione. |
| [AC11-02](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-01 | VERIFIED | [B10](#esito-b10) · Principale e due parti annidate. Tempo unico e parti misurabili. |
| [AC11-03](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-01 | IN PROGRESS | [B10](#esito-b10) · Una sola assenza nella cascata reale principale e parte nominata. Variante con tre figlie da ricomporre. |
| [AC11-04](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-01 | VERIFIED | [B10](#esito-b10) · Zero osservato, verifica e assenza separati. |
| [AC11-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-02 | VERIFIED | [B10](#esito-b10) · Dieci scelte senza alternativa praticabile escluse. |
| [AC11-06](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-02 | VERIFIED | [B10](#esito-b10) · Terza opzione non presentata esclusa dal confronto. |
| [AC11-07](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-02 | VERIFIED | [B10](#esito-b10) · Nessuna esposizione dalla sola emissione. |
| [AC11-08](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-02 | VERIFIED | [B10](#esito-b10) · Due dispositivi e rettifica, una decisione finale. |
| [AC11-09](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-02 | VERIFIED | [B10](#esito-b10) · Cambio di opportunità e perdita di fattibilità escludono il voto. |
| [AC11-10](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-03 | VERIFIED | [B10](#esito-b10) · Durata corrente senza storico e precedenza per campo. |
| [AC11-11](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-03 | VERIFIED | [B10](#esito-b10) · Mediana 40, sei risolte su otto, fra cinque e sette completamenti. |
| [AC11-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-03 | VERIFIED | [B10](#esito-b10) · Quattro registrazioni senza denominatore restano descrittive. |
| [AC11-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-04 | VERIFIED | [B10](#esito-b10) · Scelta indistinguibile dalla posizione, ordine neutro. |
| [AC11-14](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-04 | VERIFIED | [B10](#esito-b10) · Costo prioritario diverso, profilo non consultato. |
| [AC11-15](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-04 | VERIFIED | [B10](#esito-b10) · Terza classe esclusa prima di qualsiasi confronto a coppie. |
| [AC11-16](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-05 | IN PROGRESS | [B10](#esito-b10) · Una revisione sposta la misura fra finestre. [B11](#esito-b11) lega la conferma alla base disponibile. Restano gli orizzonti estesi. |
| [AC11-17](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-05 | VERIFIED | [B10](#esito-b10) · Regime e data di decorrenza escludono la base precedente. |
| [AC11-18](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-05 | VERIFIED | [B10](#esito-b10) · Revoca tardiva, generazione diversa e ritorno a neutro. |
| [AC11-19](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-06 | IN PROGRESS | [B10](#esito-b10) · Copie e suggerimenti esclusi dalle scelte. Scoperta di interessi non abilitata. |
| [AC11-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | C11-06 | VERIFIED | [B10](#esito-b10) · Confronto assente o forzato escluso dal campione appaiato. |

<a id="h12"></a>

### H12 · Criteri

[Profili](#profili) · [B10](blocchi.md#b10), [B11](blocchi.md#b11) · [AC12-01–AC12-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C12-01 · Identità del criterio e base di calcolo](../../architecture/ai/43-low-level-design/12-criteri.md#c12-01) | [G19](componenti.md#g19) | IN PROGRESS | [B10](#esito-b10) · Identità della popolazione, unità e revisioni. [B11](#esito-b11) copre due modelli finiti. Resta il caso generale. |
| [C12-02 · Risultati per famiglia](../../architecture/ai/43-low-level-design/12-criteri.md#c12-02) | [G19](componenti.md#g19) | IN PROGRESS | [B10](#esito-b10) · Frequenza e lavoro attivo. Altre forme non qualificate. |
| [C12-03 · Informazione mancante e domanda minima](../../architecture/ai/43-low-level-design/12-criteri.md#c12-03) | [G07](componenti.md#g07) | IN PROGRESS | [B10](#esito-b10) · Limiti esatti, residuo e astensione. Domanda discriminante per metodi ulteriori non attiva nel profilo [B11](#esito-b11). |
| [C12-04 · Passaggio al pianificatore e ritorno](../../architecture/ai/43-low-level-design/12-criteri.md#c12-04) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · Problema settimanale, conclusioni su copertura finita, verifica e rivalidazione. Metodi ulteriori esclusi. |
| [C12-05 · Ordinamento e sensibilità](../../architecture/ai/43-low-level-design/12-criteri.md#c12-05) | [G19](componenti.md#g19) | IN PROGRESS | [B10](#esito-b10) · Dominanza robusta, ordine lessicografico e gruppi espliciti. [B11](#esito-b11) controlla le alternative settimanali. |
| [C12-06 · Pubblicazione e revisione dell’esito](../../architecture/ai/43-low-level-design/12-criteri.md#c12-06) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · Numero della proposta, impronta, revisione e singola istanza. Nessuna riparazione automatica dopo una modifica. |
| [AC12-01](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-01 | IN PROGRESS | [B10](#esito-b10) · Ottanta residui contro centoventi aggiuntivi. Resta il chiarimento per il corso in linguaggio libero, escluso dal profilo [B11](#esito-b11). |
| [AC12-02](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-01 | VERIFIED | [B10](#esito-b10) · Stessa identità contata una volta, nessun accorpamento per somiglianza. |
| [AC12-03](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-01 | TODO | — |
| [AC12-04](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-01 | IN PROGRESS | [B10](#esito-b10) · Unione del tempo personale, attribuzione a obiettivi distinti ancora da verificare. |
| [AC12-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-02 | TODO | — |
| [AC12-06](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-02 | TODO | — |
| [AC12-07](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-02 | TODO | — |
| [AC12-08](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-02 | TODO | — |
| [AC12-09](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-02 | TODO | — |
| [AC12-10](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-03 | VERIFIED | [B10](#esito-b10) · Sei su otto certi, soglia sei soddisfatta. |
| [AC12-11](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-03 | IN PROGRESS | [B10](#esito-b10) · Soglia sette aperta senza accettazione implicita. Autorità scolastica non simulata. |
| [AC12-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-03 | VERIFIED | [B10](#esito-b10) · Soglia otto esclusa a finestra chiusa. |
| [AC12-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-03 | VERIFIED | [B10](#esito-b10) · Valori discreti 2 e 4 non attestano 3. |
| [AC12-14](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-04 | TODO | — |
| [AC12-15](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-04 | VERIFIED | [B10](#esito-b10) · Piano con venti minuti residui tenuto separato. |
| [AC12-16](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-05 | VERIFIED | [B10](#esito-b10) · Priorità alla sera libera e al tempo occupato invertono la preferenza. |
| [AC12-17](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-05 | TODO | — |
| [AC12-18](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-05 | VERIFIED | [B10](#esito-b10) · Costi sovrapposti senza dominanza certa. |
| [AC12-19](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-06 | IN PROGRESS | [B10](#esito-b10) · Conferma numerata sulla proposta originale. [B11](#esito-b11) verifica la variante con spostamento. |
| [AC12-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) | C12-06 | TODO | — |

<a id="h13"></a>

### H13 · Piano

[Profili](#profili) · [B06](blocchi.md#b06), [B11](blocchi.md#b11) · [AC13-01–AC13-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C13-01 · Problema immutabile e controllo di completezza](../../architecture/ai/43-low-level-design/13-piani.md#c13-01) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · Base immutabile e completezza dichiarata per il corso. Calendarizzazione settimanale circoscritta a un titolare. |
| [C13-02 · Tempo e disponibilità](../../architecture/ai/43-low-level-design/13-piani.md#c13-02) | [G21](componenti.md#g21) | IN PROGRESS | [B06](#esito-b06) · Intervalli personali, estremi assoluti, ora doppia e margini fissi. Regole di viaggio e risorse ulteriori non attive. |
| [C13-03 · Modello verificabile delle due ore](../../architecture/ai/43-low-level-design/13-piani.md#c13-03) | [G22](componenti.md#g22) | VERIFIED | [B11](#esito-b11) · Tre sedute e alternativa a due, divieto serale, preparazione e soglia dei cinque minuti. |
| [C13-04 · Ricerca, stabilità e varianti](../../architecture/ai/43-low-level-design/13-piani.md#c13-04) | [G22](componenti.md#g22) | IN PROGRESS | [B11](#esito-b11) · Ricerca congiunta, budget, confronto di orari e giorni liberi. Non attivi orizzonti lunghi o ricerca di quartiere. |
| [C13-05 · «Solo se indispensabile»](../../architecture/ai/43-low-level-design/13-piani.md#c13-05) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · [B06](#esito-b06) e CP-SAT distinguono immobilità del calendario, X fisso e orario escluso. [Home settimanale](#completamento) ora collega la condizione per una sola attività semplice o una singola istanza materializzata. Nessun comando condizionale libero. |
| [C13-06 · Verifica indipendente e adozione](../../architecture/ai/43-low-level-design/13-piani.md#c13-06) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · Verifica della settimana e comando su istanza singola materializzata. Modifiche multi-istanza non ammesse da questo ingresso. |
| [C13-07 · Confronto tecnico residuo](../../architecture/ai/43-low-level-design/13-piani.md#c13-07) | [G30](componenti.md#g30) | TODO | — |
| [AC13-01](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-01 | TODO | — |
| [AC13-02](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-01 | IN PROGRESS | [B11](#esito-b11) · CP-SAT ammette 10:07. Nessuna prova negativa ricavata da griglia ridotta. |
| [AC13-03](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-01 | TODO | — |
| [AC13-04](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-02 | VERIFIED | [B06](#esito-b06) · Impegno iniziato prima della mezzanotte, 30 minuti residui e prima partenza esatta. |
| [AC13-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-02 | VERIFIED | [B06](#esito-b06) · Ora doppia, risoluzione esplicita, partenza Roma, arrivo UTC e durata reale. |
| [AC13-06](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-02 | IN PROGRESS | [B06](#esito-b06) · Adiacenza consentita a margine nullo. Con 15 minuti obbligatori il blocco non entra. [B11](#esito-b11) copre margini fissi. Restano i trasferimenti dipendenti dalla sequenza. |
| [AC13-07](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-02 | IN PROGRESS | [B06](#esito-b06) · Senza politica di occupazione, giornata intera sconosciuta. Nessuna sottrazione automatica di 24 ore. |
| [AC13-08](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-03 | VERIFIED | [B11](#esito-b11) · Tre sedute di 50, 40 e 30 minuti attivi. Picco minimo 50. |
| [AC13-09](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-03 | VERIFIED | [B11](#esito-b11) · Con preparazione 15 occorrono altri cinque minuti. Distribuzione 55, 35, 30. |
| [AC13-10](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-03 | VERIFIED | [B11](#esito-b11) · Due sedute obbligatorie non possono essere sostituite da tre. |
| [AC13-11](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-03 | IN PROGRESS | [B11](#esito-b11) · Il verificatore respinge il predecessore assente. Preparazione opzionale separata non attiva. |
| [AC13-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-04 | TODO | — |
| [AC13-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-04 | TODO | — |
| [AC13-14](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-04 | IN PROGRESS | [B11](#esito-b11) · [B10](#esito-b10) conserva a parità di merito la scelta fra giorni diversi. Il generatore B11 confronta anche le date libere. Resta la diversificazione estesa. |
| [AC13-15](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-05 | VERIFIED | [B11](#esito-b11) · [B06](#esito-b06) e CP-SAT. Occorre un cambiamento, ma Y può muoversi lasciando X fermo. |
| [AC13-16](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-05 | VERIFIED | [B11](#esito-b11) · [B06](#esito-b06) ed esclusione della destinazione precisa. X necessario con più orari ammessi. |
| [AC13-17](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-05 | VERIFIED | [B11](#esito-b11) · 25 minuti più 10 di margine non entrano nei 30 disponibili. Senza margine 25 entrano, 40 no. |
| [AC13-18](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-06 | IN PROGRESS | [B11](#esito-b11) · Sessione sopraggiunta sulla singola istanza. Questa e successive escluse. |
| [AC13-19](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-06 | TODO | — |
| [AC13-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | C13-07 | TODO | — |

<a id="h14"></a>

### H14 · Proattività

[Profili](#profili) · [B07](blocchi.md#b07), [B12](blocchi.md#b12) · [AC14-01–AC14-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C14-01 · Contratto di osservazione](../../architecture/ai/43-low-level-design/14-contatto.md#c14-01) | [G20](componenti.md#g20) | IN PROGRESS | [B12](#esito-b12) · Visita e campionamento H05. Mancano profili periodici, continuità e transizioni ordinate. |
| [C14-02 · Identità, revisione e novità](../../architecture/ai/43-low-level-design/14-contatto.md#c14-02) | [G20](componenti.md#g20) | IN PROGRESS | [B12](#esito-b12) · Unicità e controllo tema verificati. Riepilogo periodico civile non qualificato. |
| [C14-03 · Esempio di profilo successivo a H05](../../architecture/ai/43-low-level-design/14-contatto.md#c14-03) | [G28](componenti.md#g28) | IN PROGRESS | [B12](#esito-b12) · Due sedute verificate in sola lettura. Nessuna estensione del mandato H05. |
| [C14-04 · Quando vale ancora la pena agire](../../architecture/ai/43-low-level-design/14-contatto.md#c14-04) | [G28](componenti.md#g28) | IN PROGRESS | [B12](#esito-b12) · Margine, scadenza esclusiva e quiete locale. Nessuna garanzia di visibilità. |
| [C14-05 · Arbitraggio e budget](../../architecture/ai/43-low-level-design/14-contatto.md#c14-05) | [G28](componenti.md#g28) | IN PROGRESS | [B12](#esito-b12) · Posti concorrenti, criteri deterministici, visita silenziosa. Nessun trasporto abilitato. |
| [C14-06 · Effetto e recupero](../../architecture/ai/43-low-level-design/14-contatto.md#c14-06) | [G20](componenti.md#g20) | IN PROGRESS | [B12](#esito-b12) · Card locale e prenotazione ignota. Invio remoto e ripristino operativo non qualificati. |
| [C14-07 · Risposta della persona e governo dell’attenzione](../../architecture/ai/43-low-level-design/14-contatto.md#c14-07) | [G28](componenti.md#g28) | IN PROGRESS | [B12](#esito-b12) · Controlli e contatori locali. Misure su canale reale non disponibili. |
| [AC14-01](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-01 | IN PROGRESS | [B12](#esito-b12) · Rilettura al limite e nessuna retroattività. Intervallo letterale di tre giorni non provato. |
| [AC14-02](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-01 | IN PROGRESS | [B12](#esito-b12) · Finestra occupata dopo campione, nessuna emissione storica come proposta attuale. |
| [AC14-03](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-01 | IN PROGRESS | [B12](#esito-b12) · Solo istantanee. Nessun attestato di continuità offerto. |
| [AC14-04](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-02 | IN PROGRESS | [B12](#esito-b12) · Identità indipendente dal testo. Correzione del titolo nel catalogo reale non eseguita. |
| [AC14-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-02 | IN PROGRESS | [B12](#esito-b12) · Alias sintetici riconciliati. Avatar escluso. |
| [AC14-06](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-02 | IN PROGRESS | [B12](#esito-b12) · H05 resta terminale dopo pubblicazione. Rimozione fisica della scheda non offerta. |
| [AC14-07](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-03 | IN PROGRESS | [B12](#esito-b12) · Il profilo generico non è ammesso. Chiarimento specifico sul corso non esposto. |
| [AC14-08](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-03 | IN PROGRESS | [B12](#esito-b12) · Soluzione disponibile in lettura. Nessuna ammissione di un monitoraggio corso. |
| [AC14-09](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-03 | IN PROGRESS | [B12](#esito-b12) · 50 → 70 minuti, due sedute verificate e una pubblicazione. Nessun nuovo mandato condizionale. |
| [AC14-10](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-04 | IN PROGRESS | [B12](#esito-b12) · Controllo al termine esclusivo, incluso rientro dopo calcolo. Contesa di lock al microsecondo non riprodotta. |
| [AC14-11](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-04 | IN PROGRESS | [B12](#esito-b12) · Quiete oltre mezzanotte, termine già perso e due transizioni DST. Nessuna promessa di invio. |
| [AC14-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-04 | VERIFIED | [B12](#esito-b12) · 300 s meno 90 s, passo di 300 s escluso. |
| [AC14-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-05 | VERIFIED | [B12](#esito-b12) · Due sessioni PostgreSQL, una sola riserva e un rinvio. |
| [AC14-14](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-05 | VERIFIED | [B12](#esito-b12) · Quota occupata, H05 pubblica con verifica Temporal. |
| [AC14-15](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-05 | IN PROGRESS | [B12](#esito-b12) · Tre scadute e due residue, limite di concentrazione verificato separatamente. |
| [AC14-16](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-06 | IN PROGRESS | [B12](#esito-b12) · Stop durante calcolo e H05 terminale se pubblicato per primo. |
| [AC14-17](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-06 | IN PROGRESS | [B12](#esito-b12) · UNKNOWN non riemesso nella simulazione. Fornitore reale escluso. |
| [AC14-18](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-06 | IN PROGRESS | [B12](#esito-b12) · Nuova occupazione protetta, scheda non riproposta. Nessuna adozione automatica. |
| [AC14-19](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-07 | VERIFIED | [B12](#esito-b12) · Controlli dopo eliminazione della chat e fonte rimossa H05. |
| [AC14-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | C14-07 | VERIFIED | [B12](#esito-b12) · Rilettura senza apprendimento. Stop concorrente da altro servizio efficace. |

<a id="h15"></a>

### H15 · Mandato

[Profili](#profili) · [B01](blocchi.md#b01), [B11](blocchi.md#b11), [B12](blocchi.md#b12) · [AC15-01–AC15-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C15-01 · Soggetto, capacità e perimetro](../../architecture/ai/43-low-level-design/15-mandati.md#c15-01) | [G03](componenti.md#g03) | IN PROGRESS | [B01](#esito-b01) · Ambito personale del servizio. Restano delega, esecuzione autonoma e altri destinatari nei blocchi proprietari. |
| [C15-02 · Espansione delle conseguenze](../../architecture/ai/43-low-level-design/15-mandati.md#c15-02) | [G03](componenti.md#g03) | IN PROGRESS | [B01](#esito-b01) · Proposta, preferenza e rifiuto di un campo di portata aggiuntivo. [B03](#esito-b03) copre clausole e anteprima sintetiche. [B10](#esito-b10) distingue esposizione, scelta libera e necessità. [B11](#esito-b11) integra la singola istanza. Restano gli altri profili. |
| [C15-03 · Proposta e conferma della versione mostrata](../../architecture/ai/43-low-level-design/15-mandati.md#c15-03) | [G23](componenti.md#g23) | IN PROGRESS | [B01](#esito-b01) · Prosecuzione verificata e replay locale. [B03](#esito-b03) controlla le radici su fixture. Rientro da coda e radice durevole in B05 e B11. |
| [C15-04 · Delega a risultato e iniziativa](../../architecture/ai/43-low-level-design/15-mandati.md#c15-04) | [G03](componenti.md#g03) | TODO | — |
| [C15-05 · Verifica finale e scelta di percorso](../../architecture/ai/43-low-level-design/15-mandati.md#c15-05) | [G03](componenti.md#g03) | IN PROGRESS | [B11](#esito-b11) · Lettura della ricevuta sotto autorità corrente, revisione e verifica finale. Rami senza servizio componibile esclusi. |
| [C15-06 · Quando una condizione è realmente garantibile](../../architecture/ai/43-low-level-design/15-mandati.md#c15-06) | [G23](componenti.md#g23) | TODO | — |
| [C15-07 · Stop, correzione e operazioni inverse](../../architecture/ai/43-low-level-design/15-mandati.md#c15-07) | [G23](componenti.md#g23) | TODO | — |
| [AC15-01](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-01 | IN PROGRESS | [B01](#esito-b01) · Confronto HTTP tra estraneo e inesistente. [B02](#esito-b02) copre il cambio di identità sul client. Resta la verifica con operatore e incarico in esercizio. |
| [AC15-02](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-01 | VERIFIED | [B11](#esito-b11) · Sola anteprima nella Home reale senza biglietto eseguibile o pulsanti di adozione. |
| [AC15-03](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-02 | VERIFIED | [B11](#esito-b11) · [B03](#esito-b03) e prova operativa di 70 minuti. Il verificatore del corso respinge la preparazione soppressa. |
| [AC15-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-02 | IN PROGRESS | [B01](#esito-b01) · Proposta, preferenza e rifiuto di un campo di portata aggiuntivo. [B03](#esito-b03) copre clausole e anteprima sintetiche. [B10](#esito-b10) distingue esposizione, scelta libera e necessità. [B11](#esito-b11) integra la singola istanza. Restano gli altri profili. |
| [AC15-05](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-02 | TODO | — |
| [AC15-06](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-02 | TODO | — |
| [AC15-07](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-03 | TODO | — |
| [AC15-08](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-03 | TODO | — |
| [AC15-09](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-03 | TODO | — |
| [AC15-10](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-03 | TODO | — |
| [AC15-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-04 | TODO | — |
| [AC15-12](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-04 | TODO | — |
| [AC15-13](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-04 | IN PROGRESS | [B11](#esito-b11) · Una sola occorrenza cambia. [B10](#esito-b10) resta neutro in Home. Nessuna preferenza appresa in produzione. |
| [AC15-14](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-05 | TODO | — |
| [AC15-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-05 | VERIFIED | [B11](#esito-b11) · Sessione avviata dopo la proposta, errore specifico e posizione invariata. |
| [AC15-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-06 | TODO | — |
| [AC15-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-06 | TODO | — |
| [AC15-18](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-06 | TODO | — |
| [AC15-19](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-07 | TODO | — |
| [AC15-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | C15-07 | TODO | — |

<a id="h16"></a>

### H16 · Esecuzione

[Profili](#profili) · [B05](blocchi.md#b05), [B07](blocchi.md#b07), [B11](blocchi.md#b11) · [AC16-01–AC16-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C16-01 · Identità e vincoli di unicità](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-01) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [C16-02 · Macchine a stati separate](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-02) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [C16-03 · Ammissione, prenotazione e scadenza della presa](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-03) | [G20](componenti.md#g20) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [C16-04 · Transazione della modifica e seguito](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-04) | [G23](componenti.md#g23) | IN PROGRESS | [B11](#esito-b11) · e1 ed eventuale obbligo e2 in un unico commit. [B07](#centro-notifiche) resta distinto. Nessuna promessa composta per proposte accettabili altrove. |
| [C16-05 · Uscite, consumatori e ordine](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-05) | [G20](componenti.md#g20) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [C16-06 · Recupero per punto di interruzione](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-06) | [G16](componenti.md#g16) | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [C16-07 · Cambio di versione, ripristino e diagnosi](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-07) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |
| [AC16-01](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-01 | VERIFIED | [B05](#esito-b05) · Stessa chiave e durata diversa, conflitto. |
| [AC16-02](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-01 | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [AC16-03](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-01 | TODO | — |
| [AC16-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-02 | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [AC16-05](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-02 | TODO | — |
| [AC16-06](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-02 | TODO | — |
| [AC16-07](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-03 | VERIFIED | [B05](#esito-b05) · Prima del commit nessun lavoro. Ripetizione sul primario, una prenotazione. |
| [AC16-08](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-03 | VERIFIED | [B05](#esito-b05) · Presa scaduta, stesso controllo e generazione incrementata. Scrittura tardiva rifiutata. |
| [AC16-09](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-03 | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [AC16-10](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-04 | VERIFIED | [B11](#esito-b11) · [B05](#esito-b05) e permesso di inserimento negato. Nessuna revisione nativa orfana. |
| [AC16-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-04 | VERIFIED | [B11](#esito-b11) · Recupero di e2 dopo perdita della pubblicazione e rimozione della chat. Una sola revisione nativa. |
| [AC16-12](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-04 | TODO | — |
| [AC16-13](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-04 | IN PROGRESS | [B11](#esito-b11) · Concorrenza su proposta Home e conferma nativa governata separata. Nessun seguito promesso sul ramo pendente accettabile altrove. |
| [AC16-14](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-05 | VERIFIED | [B05](#esito-b05) · Una card e un solo riscontro anche dopo nuova lettura e vecchia conclusione. |
| [AC16-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-05 | IN PROGRESS | [B14](#esito-b14) · [B13](#esito-b13) · V43 mantiene la revisione indipendente contro l’eco più vecchia, con connettore simulato. |
| [AC16-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-05 | TODO | — |
| [AC16-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-06 | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| [AC16-18](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-06 | TODO | — |
| [AC16-19](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-07 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC16-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | C16-07 | TODO | — |

<a id="h17"></a>

### H17 · Integrazioni

[Profili](#profili) · [B09](blocchi.md#b09), [B13](blocchi.md#b13) · [AC17-01–AC17-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C17-01 · Profilo di un’operazione](../../architecture/ai/43-low-level-design/17-connettori.md#c17-01) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Quattro verbi del profilo sintetico. Nessuna qualificazione di servizio reale. |
| [C17-02 · Identità, provenienza e campi](../../architecture/ai/43-low-level-design/17-connettori.md#c17-02) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Identità, origine, collocazione, cancellazione e Session separate. Importazione nativa esclusa. |
| [C17-03 · Sincronizzazione iniziale e incrementale](../../architecture/ai/43-low-level-design/17-connettori.md#c17-03) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Copia privata, presa, frontiera e invalidazioni. Traduzione dei token di fornitori reali esclusa. |
| [C17-04 · Ingresso, rinnovo e assenza di segnali](../../architecture/ai/43-low-level-design/17-connettori.md#c17-04) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Canali sovrapposti, conferma e segnali persistenti. Ricezione di rete e rinnovo effettivo esclusi. |
| [C17-05 · Scrittura protetta](../../architecture/ai/43-low-level-design/17-connettori.md#c17-05) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Modifica condizionale simulata. Nessuna creazione, invito o garanzia sulla raccolta. |
| [C17-06 · Riconciliazione dopo una risposta persa](../../architecture/ai/43-low-level-design/17-connettori.md#c17-06) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Riscontri tardivi e contrastanti, stato osservato e timeout. Esclusa la ritrasmissione. |
| [C17-07 · Connessione, segreti e ritiro](../../architecture/ai/43-low-level-design/17-connettori.md#c17-07) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Revoca e riconnessione provate con autorità sintetica. Nessun gestore di segreti remoti. |
| [C17-08 · Strumenti e accesso in ingresso](../../architecture/ai/43-low-level-design/17-connettori.md#c17-08) | [G27](componenti.md#g27) | IN PROGRESS | [B13](#esito-b13) · Profilo chiuso, schema e destinazione vincolati. Client e server MCP non attivati. |
| [AC17-01](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-01 | VERIFIED | [B13](#esito-b13) · Due fonti utili, terza parziale, assente o scaduta. Unione degli occupati senza dedurre il libero. |
| [AC17-02](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-01 | VERIFIED | [B13](#esito-b13) · Partecipanti esclusi dalle garanzie disponibili. Nessuna estensione del profilo. |
| [AC17-03](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-02 | VERIFIED | [B13](#esito-b13) · Stesso ID opaco, account diversi. Istanze originarie distinte. |
| [AC17-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-02 | VERIFIED | [B13](#esito-b13) · Andata e ritorno fra due giorni. Una sola istanza, entrambe le fasce invalidate. |
| [AC17-05](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-02 | VERIFIED | [B13](#esito-b13) · Annullamento del dato esterno con ID coincidente. Stato corrente della Session invariato. |
| [AC17-06](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-03 | VERIFIED | [B13](#esito-b13) · Nuova transazione dopo ogni pagina e presa scaduta. Continuazione e dati intermedi coerenti. |
| [AC17-07](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-03 | VERIFIED | [B13](#esito-b13) · Cursore scaduto simulato. Vista esclusa e ricostruzione dalla base senza radici storiche. |
| [AC17-08](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-03 | VERIFIED | [B13](#esito-b13) · Pagina vuota intermedia e continuazione opaca. Frontiera nuova solo al terminale simulato. |
| [AC17-09](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-03 | VERIFIED | [B13](#esito-b13) · Sette giorni di differenza. Nessun riuso del cursore. |
| [AC17-10](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-04 | VERIFIED | [B13](#esito-b13) · Segnale a caricamento aperto. Seconda verifica ancora dovuta al terminale. |
| [AC17-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-04 | VERIFIED | [B13](#esito-b13) · Canali sovrapposti, stesso segnale prima e dopo la prova. Una sola operazione e nessuna nuova radice. |
| [AC17-12](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-04 | IN PROGRESS | [B13](#esito-b13) · Canale scaduto e rilettura indipendente provati. Nessun attestato di transizioni. Resta la prova integrata della fascia libera. |
| [AC17-13](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-05 | VERIFIED | [B13](#esito-b13) · Conflitto, vista sospesa, confronto dopo rilettura. Base approvata invariata, un solo invio. |
| [AC17-14](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-05 | VERIFIED | [B13](#esito-b13) · Sostituzione integrale e condizione sulla raccolta escluse prima dell’invio. |
| [AC17-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-06 | VERIFIED | [B13](#esito-b13) · Stessa fascia, origine ignota dopo timeout. Un’osservazione, nessun successo attribuito. |
| [AC17-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-06 | VERIFIED | [B13](#esito-b13) · Termine raggiunto senza ricevuta. Verifica e nuovo invio bloccati, esito ancora incerto. |
| [AC17-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-06 | IN PROGRESS | [B13](#esito-b13) · Modifica attestata e consegna ignota distinte. Inviti esclusi dal profilo, manca il caso composto reale. |
| [AC17-18](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-07 | VERIFIED | [B13](#esito-b13) · Nuova generazione durante la lettura. Risposta e posizione precedenti escluse. |
| [AC17-19](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-07 | VERIFIED | [B13](#esito-b13) · Revoca fra invio e risposta. Prova di possibile uscita conservata. Nessun polling successivo. |
| [AC17-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | C17-08 | VERIFIED | [B13](#esito-b13) · Descrizione e URL inattesi respinti dal contratto chiuso. Nessun server MCP installato. |

<a id="h18"></a>

### H18 · Modelli

[Profili](#profili) · [B04](blocchi.md#b04), [B13](blocchi.md#b13) · [AC18-01–AC18-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C18-01 · Dalla clausola alla capacità](../../architecture/ai/43-low-level-design/18-gateway.md#c18-01) | [G12](componenti.md#g12) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-02 · Identità della configurazione e scelta](../../architecture/ai/43-low-level-design/18-gateway.md#c18-02) | [G14](componenti.md#g14) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-03 · Proiezione e bilancio di contesto](../../architecture/ai/43-low-level-design/18-gateway.md#c18-03) | [G09](componenti.md#g09) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-04 · Invocazione, tentativo e riserva](../../architecture/ai/43-low-level-design/18-gateway.md#c18-04) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C18-05 · Adattamento di protocollo e validazione](../../architecture/ai/43-low-level-design/18-gateway.md#c18-05) | [G12](componenti.md#g12) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-06 · Ciclo degli strumenti](../../architecture/ai/43-low-level-design/18-gateway.md#c18-06) | [G27](componenti.md#g27) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-07 · Revisione mirata, arresto e degrado](../../architecture/ai/43-low-level-design/18-gateway.md#c18-07) | [G12](componenti.md#g12) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [C18-08 · Esecuzione sul server, controllo del carico e cache](../../architecture/ai/43-low-level-design/18-gateway.md#c18-08) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C18-09 · Qualificazione e ritorno di versione](../../architecture/ai/43-low-level-design/18-gateway.md#c18-09) | [G30](componenti.md#g30) | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-01](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-01 | TODO | — |
| [AC18-02](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-01 | TODO | — |
| [AC18-03](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-02 | VERIFIED | [B04](#esito-b04) · Composizione o validatore divergente escluso. |
| [AC18-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-02 | VERIFIED | [B04](#esito-b04) · Tetto maggiore con zona locale, 0 uscite. |
| [AC18-05](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-03 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-06](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-03 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-07](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-04 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-08](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-04 | VERIFIED | [B04](#esito-b04) · Due titolari, una sola riserva su PostgreSQL. |
| [AC18-09](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-04 | VERIFIED | [B04](#esito-b04) · Timeout a possibile accettazione, importo aperto. |
| [AC18-10](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-05 | VERIFIED | [B04](#esito-b04) · Proprietà ripetute rifiutate sui byte originali. |
| [AC18-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-05 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-12](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-05 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-13](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-06 | VERIFIED | [B04](#esito-b04) · Funzione non ammessa anche in risposta mista, nessuna revisione. |
| [AC18-14](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-06 | TODO | — |
| [AC18-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-07 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-07 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-07 | IN PROGRESS | [B04](#esito-b04) · Composizione Home, proiezione e vincoli prima della partenza. [B13](#esito-b13) separa il connettore simulato. Protocolli effettivi esclusi. |
| [AC18-18](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-08 | TODO | — |
| [AC18-19](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-08 | TODO | — |
| [AC18-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) | C18-09 | TODO | — |

<a id="h19"></a>

### H19 · Persistenza

[Profili](#profili) · [B05](blocchi.md#b05), [B06](blocchi.md#b06) · [AC19-01–AC19-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C19-01 · Identità, revisioni e unità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-01) | [G24](componenti.md#g24) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| [C19-02 · Relazioni minime e integrità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-02) | [G24](componenti.md#g24) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| [C19-03 · Unità di lavoro e ripetizione](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-03) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| [C19-04 · Protezione della disponibilità e della necessità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-04) | [G21](componenti.md#g21) | IN PROGRESS | [B06](#esito-b06) · Decisione personale e controllo della base corrente. Installazioni e operatori esterni esclusi. |
| [C19-05 · Fallimenti di transazione e concorrenza](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-05) | [G23](componenti.md#g23) | IN PROGRESS | [B06](#esito-b06) · Decisione personale e controllo della base corrente. Installazioni e operatori esterni esclusi. |
| [C19-06 · Letture, indici e cache](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-06) | [G10](componenti.md#g10) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| [C19-07 · Proiezioni e ricostruzione verificabile](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-07) | [G11](componenti.md#g11) | TODO | — |
| [C19-08 · Durata e ritiro per famiglia](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-08) | [G18](componenti.md#g18) | TODO | — |
| [C19-09 · Migrazione ed evoluzione](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-09) | [G24](componenti.md#g24) | IN PROGRESS | [B05](#esito-b05) · Nuove relazioni e upgrade con dati. Scrittori Temporal B06. [B08](#esito-b08) · preferenze, ricevute e sostegni alla 215. Commutazione in esercizio non eseguita. |
| [AC19-01](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-01 | TODO | — |
| [AC19-02](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-01 | TODO | — |
| [AC19-03](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-02 | TODO | — |
| [AC19-04](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-02 | TODO | — |
| [AC19-05](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-03 | TODO | — |
| [AC19-06](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-03 | VERIFIED | [B05](#esito-b05) · Due ammissioni con la stessa busta restituiscono lo stesso incarico. |
| [AC19-07](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-03 | TODO | — |
| [AC19-08](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-04 | VERIFIED | [B06](#esito-b06) · Attesa osservata dal PID PostgreSQL. Rilettura READ COMMITTED e aborto sullo snapshot fisso. |
| [AC19-09](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-04 | VERIFIED | [B06](#esito-b06) · La chiave è la persona. Proiezione completa prima di filtri e presentazione. |
| [AC19-10](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-04 | VERIFIED | [B06](#esito-b06) · Rimozione fuori fascia. Stesso primo intervallo, base respinta, nuova verifica necessaria. |
| [AC19-11](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-04 | VERIFIED | [B06](#esito-b06) · Trigger disabilitato su Schedule, esito UNKNOWN. Nessun uso della lettura incompleta. |
| [AC19-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-04 | VERIFIED | [B06](#esito-b06) · Due richieste inverse su coppia di radici e trasferimento SQL sotto rollback. Entrambe le revisioni cambiano. |
| [AC19-13](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-05 | IN PROGRESS | [B06](#esito-b06) · Conflitto rilevato sullo snapshot fisso. Ripetizione limitata agli aborti certi. [B11](#esito-b11) rivalida la proposta originale. |
| [AC19-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-05 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC19-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-06 | TODO | — |
| [AC19-16](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-06 | TODO | — |
| [AC19-17](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-07 | TODO | — |
| [AC19-18](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-07 | TODO | — |
| [AC19-19](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-08 | TODO | — |
| [AC19-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | C19-09 | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |

<a id="h20"></a>

### H20 · Accesso

[Profili](#profili) · [B01](blocchi.md#b01), [B08](blocchi.md#b08), [B13](blocchi.md#b13) · [AC20-01–AC20-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C20-01 · Identità al confine del servizio](../../architecture/ai/43-low-level-design/20-accesso.md#c20-01) | [G01](componenti.md#g01) | IN PROGRESS | [B01](#esito-b01) · Ambito personale del servizio. Restano delega, esecuzione autonoma e altri destinatari nei blocchi proprietari. |
| [C20-02 · Contratto di decisione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-02) | [G03](componenti.md#g03) | IN PROGRESS | [B01](#esito-b01) · Intersezione delle fonti e rifiuto di versioni o rotte diverse. [B13](#esito-b13) verifica il destinatario sintetico. Restano escluse le destinazioni esterne. |
| [C20-03 · Classificazione e propagazione ai derivati](../../architecture/ai/43-low-level-design/20-accesso.md#c20-03) | [G18](componenti.md#g18) | IN PROGRESS | [B01](#esito-b01) · Disponibilità ridotta prima del consumo. Composizione dei derivati in B08–10. |
| [C20-04 · Ingresso, recupero e strumenti](../../architecture/ai/43-low-level-design/20-accesso.md#c20-04) | [G27](componenti.md#g27) | TODO | — |
| [C20-05 · Trasferimento e prova di esposizione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-05) | [G12](componenti.md#g12) | IN PROGRESS | [B01](#esito-b01) · Destinazione e scadenza vincolate. Destinatario vincolato in [B13](#esito-b13). Trasferimento reale escluso. |
| [C20-06 · Revoca, stop e ripresa](../../architecture/ai/43-low-level-design/20-accesso.md#c20-06) | [G03](componenti.md#g03) | IN PROGRESS | [B01](#esito-b01) · Revoca interattiva e stop. Mandato indipendente in B05. |
| [C20-07 · Superfici, cache e pubblicazione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-07) | [G05](componenti.md#g05) | IN PROGRESS | [B01](#esito-b01) · Uscita del servizio. [B02](#esito-b02) copre la rilettura. Presentazione locale in [B07](#centro-notifiche). Resta la qualificazione integrata. |
| [C20-08 · Ruoli PostgreSQL, gestione operativa e prova di isolamento](../../architecture/ai/43-low-level-design/20-accesso.md#c20-08) | [G24](componenti.md#g24) | TODO | — |
| [AC20-01](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-01 | VERIFIED | [B01](#esito-b01) · Payload con persona estranea respinto e contesto alterato rifiutato dal servizio. |
| [AC20-02](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-01 | IN PROGRESS | [B01](#esito-b01) · Confronto HTTP tra estraneo e inesistente. [B02](#esito-b02) copre il cambio di identità sul client. Resta la verifica con operatore e incarico in esercizio. |
| [AC20-03](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-02 | IN PROGRESS | [B01](#esito-b01) · Autorizzazione separata e soli intervalli al consumatore. [B10](#esito-b10) mantiene le stime nella richiesta. Altre superfici escluse. |
| [AC20-04](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-02 | IN PROGRESS | [B01](#esito-b01) · Perdita della base di lettura con stop verificato. Cache distribuita con B04–05. |
| [AC20-05](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-02 | TODO | — |
| [AC20-06](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-03 | TODO | — |
| [AC20-07](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-03 | TODO | — |
| [AC20-08](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-03 | TODO | — |
| [AC20-09](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-04 | TODO | — |
| [AC20-10](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-04 | TODO | — |
| [AC20-11](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-04 | IN PROGRESS | [B01](#esito-b01) · Destinazione e scadenza vincolate. Destinatario vincolato in [B13](#esito-b13). Trasferimento reale escluso. |
| [AC20-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-05 | TODO | — |
| [AC20-13](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-05 | TODO | — |
| [AC20-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-05 | IN PROGRESS | [B01](#esito-b01) · Destinazione e scadenza vincolate. Destinatario vincolato in [B13](#esito-b13). Trasferimento reale escluso. |
| [AC20-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-06 | IN PROGRESS | [B01](#esito-b01) · Revoca interattiva e stop. Mandato indipendente in B05. |
| [AC20-16](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-06 | IN PROGRESS | [B01](#esito-b01) · Risposta tardiva registrata senza pubblicazione. Mancano callback autonome e vecchie generazioni di B05–07. |
| [AC20-17](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-06 | TODO | — |
| [AC20-18](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-07 | TODO | — |
| [AC20-19](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-07 | IN PROGRESS | [B01](#esito-b01) · Uscita locale osservata su errori sintetici, log, metriche e span. Altri produttori e segnalazioni operative esclusi. |
| [AC20-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | C20-08 | TODO | — |

<a id="h21"></a>

### H21 · Capacità

[Profili](#profili) · [B04](blocchi.md#b04), [B12](blocchi.md#b12), [B14](blocchi.md#b14) · [AC21-01–AC21-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C21-01 · Inventario e limiti per processo](../../architecture/ai/43-low-level-design/21-capacita.md#c21-01) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-02 · Budget delle connessioni e delle attese](../../architecture/ai/43-low-level-design/21-capacita.md#c21-02) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-03 · Richiesta di capacità e ultima partenza utile](../../architecture/ai/43-low-level-design/21-capacita.md#c21-03) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-04 · Ammissione distribuita e assegnazione equa](../../architecture/ai/43-low-level-design/21-capacita.md#c21-04) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-05 · Backpressure, ritentativi e arretrato](../../architecture/ai/43-low-level-design/21-capacita.md#c21-05) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-06 · Dimensionamento del modello residente](../../architecture/ai/43-low-level-design/21-capacita.md#c21-06) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [C21-07 · Avvio, arresto e rilascio](../../architecture/ai/43-low-level-design/21-capacita.md#c21-07) | [G26](componenti.md#g26) | TODO | — |
| [C21-08 · Criteri per scegliere il server](../../architecture/ai/43-low-level-design/21-capacita.md#c21-08) | [G26](componenti.md#g26) | IN PROGRESS | [B04](#esito-b04) · Coorti sintetiche separate per famiglia e configurazione. [B10](#esito-b10) aggiunge il confronto temporale. Vedi [consegna locale](#esito-b14). |
| [AC21-01](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-01 | TODO | — |
| [AC21-02](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-01 | TODO | — |
| [AC21-03](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-02 | VERIFIED | [B04](#esito-b04) · Picco 90 su 80 respinto. |
| [AC21-04](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-02 | VERIFIED | [B04](#esito-b04) · Sovrapposizione di due repliche respinta a parità di budget. |
| [AC21-05](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-02 | VERIFIED | [B04](#esito-b04) · Attesa massima 350 ms sugli 800 residui dopo le quote protette. |
| [AC21-06](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-03 | VERIFIED | [B04](#esito-b04) · Margine negativo di 15 s. |
| [AC21-07](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-03 | VERIFIED | [B04](#esito-b04) · Margine positivo di 40 s. |
| [AC21-08](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-03 | IN PROGRESS | [B04](#esito-b04) · Deriva oltre il margine, partenza esclusa nel calcolo. Ripristino effettivo in B05. |
| [AC21-09](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-04 | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [AC21-10](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-04 | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [AC21-11](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-04 | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [AC21-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-04 | TODO | — |
| [AC21-13](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-05 | VERIFIED | [B04](#esito-b04) · 60 minuti con saldo di 3 al minuto, nessuna stima finita a saldo nullo. |
| [AC21-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-05 | IN PROGRESS | [B12](#esito-b12) · 200 segnali di fotografia accorpati. Non è installato un profilo per lo storico delle transizioni. |
| [AC21-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-05 | IN PROGRESS | [B04](#esito-b04) · Limiti locali, attese e quantità simulate. Presa in B05, carico e qualifica in B12–14. |
| [AC21-16](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-06 | VERIFIED | [B04](#esito-b04) · Contesto eccedente il singolo slot respinto. |
| [AC21-17](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-06 | TODO | — |
| [AC21-18](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-07 | TODO | — |
| [AC21-19](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-07 | TODO | — |
| [AC21-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | C21-08 | VERIFIED | [B04](#esito-b04) · Tempi e rifiuti distinti anche per famiglia senza completamenti. |

<a id="h22"></a>

### H22 · Risorse

[Profili](#profili) · [B04](blocchi.md#b04), [B14](blocchi.md#b14) · [AC22-01–AC22-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C22-01 · Profilo e versione della politica](../../architecture/ai/43-low-level-design/22-risorse.md#c22-01) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C22-02 · Dimensioni, granularità e finestre](../../architecture/ai/43-low-level-design/22-risorse.md#c22-02) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C22-03 · Contratto tariffario e normalizzazione](../../architecture/ai/43-low-level-design/22-risorse.md#c22-03) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C22-04 · Riscontro quantitativo sul candidato](../../architecture/ai/43-low-level-design/22-risorse.md#c22-04) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C22-05 · Riserva atomica su più limiti](../../architecture/ai/43-low-level-design/22-risorse.md#c22-05) | [G15](componenti.md#g15) | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| [C22-06 · Esito incerto e rettifiche](../../architecture/ai/43-low-level-design/22-risorse.md#c22-06) | [G15](componenti.md#g15) | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| [C22-07 · Lavori lunghi, limiti e cambio di profilo](../../architecture/ai/43-low-level-design/22-risorse.md#c22-07) | [G15](componenti.md#g15) | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [C22-08 · Migrazione del registro e riconciliazione aggregata](../../architecture/ai/43-low-level-design/22-risorse.md#c22-08) | [G15](componenti.md#g15) | IN PROGRESS | [B05](#esito-b05) · Unico saldo Home, catena dei riscontri tardivi e rettifiche. Nessun fornitore aggiunto in [B13](#esito-b13). Vedi [percorso F](verifiche.md#percorsi-b14). |
| [C22-09 · Misurazione e criteri di revisione](../../architecture/ai/43-low-level-design/22-risorse.md#c22-09) | [G30](componenti.md#g30) | IN PROGRESS | [B04](#esito-b04) · Coorti sintetiche separate per famiglia e configurazione. [B10](#esito-b10) aggiunge il confronto temporale. Vedi [consegna locale](#esito-b14). |
| [AC22-01](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-01 | TODO | — |
| [AC22-02](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-01 | TODO | — |
| [AC22-03](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-02 | VERIFIED | [B04](#esito-b04) · Quota token esaurita senza consumo di chiamate. |
| [AC22-04](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-02 | VERIFIED | [B04](#esito-b04) · Trasferimento a febbraio solo dopo la verifica della finestra. Ricevuta imputata una volta. |
| [AC22-05](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-02 | VERIFIED | [B04](#esito-b04) · Giorno civile di 25 ore a Roma, entrambe le occorrenze nella stessa finestra. |
| [AC22-06](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-03 | VERIFIED | [B04](#esito-b04) · Terra, 6.364.800 nanodollari. |
| [AC22-07](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-03 | VERIFIED | [B04](#esito-b04) · Cache incompatibile, nessun costo inventato. |
| [AC22-08](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-03 | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [AC22-09](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-04 | VERIFIED | [B04](#esito-b04) · Sol, 65.280.000 nanodollari. |
| [AC22-10](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-04 | VERIFIED | [B04](#esito-b04) · 35.000.000 già impegnati, Sol escluso. |
| [AC22-11](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-05 | VERIFIED | [B04](#esito-b04) · Una sola riserva di 65.280.000 su 90.000.000 in simulazione. |
| [AC22-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-05 | VERIFIED | [B04](#esito-b04) · Trasferimento senza variazione del totale. |
| [AC22-13](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-05 | VERIFIED | [B04](#esito-b04) · Mancato invio attestato due volte, rilascio unico. |
| [AC22-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-06 | VERIFIED | [B04](#esito-b04) · Prova tardiva duplicata su PostgreSQL, 26.275.200 liberati una volta. |
| [AC22-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-06 | VERIFIED | [B04](#esito-b04) · Rettifica a 11 su 10 e blocco della sola rotta interessata in simulazione. |
| [AC22-16](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-06 | VERIFIED | [B04](#esito-b04) · Differenza aggregata separata dal debito individuale. |
| [AC22-17](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-07 | VERIFIED | [B04](#esito-b04) · Otto controlli più chiusura, costo 29. Estremo incluso 32. |
| [AC22-18](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-07 | TODO | — |
| [AC22-19](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-08 | IN PROGRESS | [B04](#esito-b04) · Unica riserva UAT, lettore affiancato e movimenti simulati. Commutazione e recupero in B05. |
| [AC22-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | C22-09 | VERIFIED | [B04](#esito-b04) · Costi di errori e revisioni, rifiuti e intervallo per risultato per famiglia. |

<a id="h23"></a>

### H23 · Diagnosi

[Profili](#profili) · [B01](blocchi.md#b01), [B02](blocchi.md#b02), [B07](blocchi.md#b07), [B12](blocchi.md#b12), [B14](blocchi.md#b14) · [AC23-01–AC23-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C23-01 · Identità e legami causali](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-01) | [G26](componenti.md#g26) | IN PROGRESS | [B01](#esito-b01) · Turno, proposta, ricevuta e tentativo distinti. Accettazione durevole e generazioni in B05. |
| [C23-02 · Vista della decisione e spiegazione](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-02) | [G26](componenti.md#g26) | TODO | — |
| [C23-03 · Proiezione diagnostica a elenco chiuso](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-03) | [G26](componenti.md#g26) | IN PROGRESS | [B01](#esito-b01) · Canali locali osservati. Indicatori in esercizio esclusi. |
| [C23-04 · Contratto delle fasi](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-04) | [G26](componenti.md#g26) | IN PROGRESS | [B01](#esito-b01) · Uscita locale osservata su errori sintetici, log, metriche e span. Altri produttori e segnalazioni operative esclusi. |
| [C23-05 · Indicatori e denominatori](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-05) | [G26](componenti.md#g26) | TODO | — |
| [C23-06 · Indicatori di servizio, allarmi e silenzio tecnico](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-06) | [G26](componenti.md#g26) | IN PROGRESS | [B12](#esito-b12) · Copertura e contatori locali. Allarmi operativi e canale diagnostico da qualificare. |
| [C23-07 · Campionamento, guasti e diagnosi ripetibile](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-07) | [G26](componenti.md#g26) | TODO | — |
| [AC23-01](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-01 | TODO | — |
| [AC23-02](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-01 | IN PROGRESS | [B14](#esito-b14) · V45. Presa superata respinta e una sola pubblicazione. Trace distinti da verificare. |
| [AC23-03](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-01 | IN PROGRESS | [B14](#esito-b14) · `test_private_watch` protegge gli identificativi fra account. Filtraggio end-to-end da verificare. |
| [AC23-04](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-02 | TODO | — |
| [AC23-05](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-02 | IN PROGRESS | [B14](#esito-b14) · V50. Risultato nativo e card leggibili dopo ritiro della chat senza ripristino del testo. Resta la verifica visiva dopo upgrade. |
| [AC23-06](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-02 | TODO | — |
| [AC23-07](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-02 | TODO | — |
| [AC23-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-03 | IN PROGRESS | [B01](#esito-b01) · Uscita locale osservata su errori sintetici, log, metriche e span. Altri produttori e segnalazioni operative esclusi. |
| [AC23-09](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-03 | IN PROGRESS | [B01](#esito-b01) · Uscita locale osservata su errori sintetici, log, metriche e span. Altri produttori e segnalazioni operative esclusi. |
| [AC23-10](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-03 | VERIFIED | [B01](#esito-b01) · Trasporto simulato. Contesto tecnico isolato e intestazioni non ammesse respinte prima della rete. |
| [AC23-11](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-04 | TODO | — |
| [AC23-12](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-04 | TODO | — |
| [AC23-13](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-05 | TODO | — |
| [AC23-14](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-05 | IN PROGRESS | [B01](#esito-b01) · Uscita locale osservata su errori sintetici, log, metriche e span. Altri produttori e segnalazioni operative esclusi. |
| [AC23-15](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-06 | VERIFIED | [B12](#esito-b12) · 93 puntuali, 2 tardive, 3 mancate, 2 ignote. Intervallo 93–95 %. |
| [AC23-16](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-06 | TODO | — |
| [AC23-17](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-06 | TODO | — |
| [AC23-18](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-07 | TODO | — |
| [AC23-19](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-07 | TODO | — |
| [AC23-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | C23-07 | TODO | — |

<a id="h24"></a>

### H24 · Continuità

[Profili](#profili) · [B05](blocchi.md#b05), [B08](blocchi.md#b08), [B13](blocchi.md#b13), [B14](blocchi.md#b14) · [AC24-01–AC24-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C24-01 · Classificazione e perimetro del guasto](../../architecture/ai/43-low-level-design/24-recupero.md#c24-01) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-02 · Controllo dell’autorità e isolamento](../../architecture/ai/43-low-level-design/24-recupero.md#c24-02) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-03 · Ricostruzione verificabile](../../architecture/ai/43-low-level-design/24-recupero.md#c24-03) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-04 · Barriera per ritiri, revoche e dati derivati](../../architecture/ai/43-low-level-design/24-recupero.md#c24-04) | [G18](componenti.md#g18) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-05 · Uscite e debito economico oltre il punto di recupero](../../architecture/ai/43-low-level-design/24-recupero.md#c24-05) | [G15](componenti.md#g15) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-06 · Fonti esterne, client e cache](../../architecture/ai/43-low-level-design/24-recupero.md#c24-06) | [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Storia indipendente verificata a ogni transazione. Ripristino operativo escluso in [B14](#esito-b14). |
| [C24-07 · Ordine di riapertura e pressione sull’arretrato](../../architecture/ai/43-low-level-design/24-recupero.md#c24-07) | [G25](componenti.md#g25) | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [C24-08 · Matrice della lezione oc16](../../architecture/ai/43-low-level-design/24-recupero.md#c24-08) | [G23](componenti.md#g23) | TODO | — |
| [C24-09 · Chiusura, responsabilità e misura](../../architecture/ai/43-low-level-design/24-recupero.md#c24-09) | [G26](componenti.md#g26) | TODO | — |
| [AC24-01](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-01 | IN PROGRESS | [B05](#esito-b05) · Epoca, busta server, revisioni e presa su PostgreSQL. Disponibilità [B06](#esito-b06) e percorso locale [B07](#centro-notifiche). Resta l’esercizio integrato. |
| [AC24-02](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-01 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC24-03](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-02 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC24-04](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-02 | IN PROGRESS | [B14](#esito-b14) · V48. Prova economica sintetica acquisita senza nuova azione. Autenticazione esterna esclusa. |
| [AC24-05](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-03 | TODO | — |
| [AC24-06](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-03 | TODO | — |
| [AC24-07](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-04 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC24-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-04 | TODO | — |
| [AC24-09](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-04 | TODO | — |
| [AC24-10](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-04 | TODO | — |
| [AC24-11](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-05 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| [AC24-12](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-05 | TODO | — |
| [AC24-13](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-05 | VERIFIED | [B14](#esito-b14) · Percorso F con e senza ritiro, doppio riscontro e rettifica sullo stesso tentativo. |
| [AC24-14](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-06 | TODO | — |
| [AC24-15](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-06 | TODO | — |
| [AC24-16](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-07 | TODO | — |
| [AC24-17](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-07 | TODO | — |
| [AC24-18](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-08 | TODO | — |
| [AC24-19](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-08 | TODO | — |
| [AC24-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | C24-09 | TODO | — |

<a id="h25"></a>

### H25 · Qualificazione

[Profili](#profili) · [B10](blocchi.md#b10), [B14](blocchi.md#b14) · [AC25-01–AC25-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C25-01 · Inventario e riduzione delle duplicazioni](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-01) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · Inventario riconciliato. Riduzione statistica dei duplicati esclusa. |
| [C25-02 · Caso riproducibile, esecuzione e riscontro](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-02) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · V50 separa seguito dovuto e revocato con asserzioni opposte. Nessuna nuova valutazione di risposte registrate. |
| [C25-03 · Gerarchia dei criteri](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-03) | [G30](componenti.md#g30) | TODO | — |
| [C25-04 · Campionamento, ripetizioni e decisione statistica](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-04) | [G30](componenti.md#g30) | IN PROGRESS | [B10](#esito-b10) · Separazione per episodio e istante, tasso di astensione ed errore. Nessuna promozione o inferenza causale. |
| [C25-05 · Protocollo A, comprensione e revisore](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-05) | [G30](componenti.md#g30) | TODO | — |
| [C25-06 · Protocollo B, ricerca e rettifica](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-06) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · Revoca prima del trasferimento locale. Confronti estesi esclusi. |
| [C25-07 · Protocollo C, stabilità del piano](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-07) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · Percorso E su settimana sintetica. Nessun verdetto sul piano completo. |
| [C25-08 · Verdetti separati e rilascio](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-08) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · Decisione d’uso limitata al candidato locale. Nessuna promozione provider. |
| [C25-09 · Attestazione e scadenza](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-09) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · Attestazione locale per revisione. Risoluzione in esercizio e scadenza automatica escluse. |
| [AC25-01](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-01 | TODO | — |
| [AC25-02](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-01 | IN PROGRESS | [B14](#esito-b14) · `test_durable_work` separa rollback e rilettura dopo commit. Verifica sui dati, senza confronto visivo. |
| [AC25-03](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-02 | IN PROGRESS | [B14](#esito-b14) · V50 fallisce se il seguito richiesto e ancora ammesso manca dopo il recupero, oppure se quello ritirato appare. |
| [AC25-04](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-02 | TODO | — |
| [AC25-05](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-03 | TODO | — |
| [AC25-06](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-03 | TODO | — |
| [AC25-07](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-03 | TODO | — |
| [AC25-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-04 | TODO | — |
| [AC25-09](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-04 | TODO | — |
| [AC25-10](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-04 | TODO | — |
| [AC25-11](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-05 | TODO | — |
| [AC25-12](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-05 | TODO | — |
| [AC25-13](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-06 | TODO | — |
| [AC25-14](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-06 | IN PROGRESS | [B14](#esito-b14) · `test_home_chat` ricontrolla la fonte prima di esposizione e pubblicazione. Trasferimento simulato. |
| [AC25-15](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-07 | IN PROGRESS | [B14](#esito-b14) · `test_plan_verification` smentisce la necessità con X fermo. Confronto con riparazione locale da completare. |
| [AC25-16](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-07 | IN PROGRESS | [B14](#esito-b14) · `test_plan_verification` non deduce impossibilità da ricerca incompleta. Separazione da MODEL_INVALID da verificare. |
| [AC25-17](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-08 | IN PROGRESS | [B14](#esito-b14) · Adattatore offline escluso da esercizio ed emergenza. Nessuna prova del passaggio reale P3–P5. |
| [AC25-18](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-08 | TODO | — |
| [AC25-19](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-09 | IN PROGRESS | [B14](#esito-b14) · `test_openai_sdk_transport` respinge tentativi nascosti. Rinnovo della qualifica su SDK cambiato escluso. |
| [AC25-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) | C25-09 | TODO | — |

<a id="h26"></a>

### H26 · Evoluzione

[Profili](#profili) · [B05](blocchi.md#b05), [B14](blocchi.md#b14) · [AC26-01–AC26-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26)

| Contratto o caso | Gruppi o contratti collegati | Stato | Blocco, evidenza o residuo |
|---|---|---|---|
| [C26-01 · Manifesto della composizione effettiva](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-01) | [G30](componenti.md#g30) | IN PROGRESS | [B14](#esito-b14) · `test_route_config` e sonda sui quattro documenti. Attestazione della composizione distribuita esclusa. |
| [C26-02 · Matrice produttore, consumatore e significato](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-02) | [G24](componenti.md#g24) | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |
| [C26-03 · Incidenza della modifica sui lavori avviati](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-03) | [G25](componenti.md#g25) | IN PROGRESS | [B14](#esito-b14) · V48 e V50. Nessun nuovo effetto per cambio generazione o schema. Sostituzione del binario esclusa. |
| [C26-04 · Evoluzione dei dati e rientro](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-04) | [G24](componenti.md#g24) | IN PROGRESS | [B14](#esito-b14) · 217 → 219 con dati, stesso titolare e ritiro. Nessun ritorno a binari precedenti autorizzato. |
| [C26-05 · Proiezioni, memoria e modelli derivati](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-05) | [G11](componenti.md#g11) | IN PROGRESS | [B14](#esito-b14) · `test_choice_evidence` e reindicizzazione privata. Generazioni distribuite escluse. |
| [C26-06 · Versioni esterne e destinatari](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-06) | [G14](componenti.md#g14) · [G29](componenti.md#g29) | IN PROGRESS | [B13](#esito-b13) · Profilo e versione esatti. Nessun passaggio automatico di destinatario. Compatibilità fra distribuzioni esclusa in [B14](#esito-b14). |
| [C26-07 · Distribuzione progressiva](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-07) | [G26](componenti.md#g26) | TODO | — |
| [C26-08 · Dismissione verificabile](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-08) | [G25](componenti.md#g25) | IN PROGRESS | [B14](#esito-b14) · [Registro di uscita](transizione.md#uscita-b14). Nessuna dismissione senza censimento operativo. |
| [AC26-01](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-01 | IN PROGRESS | [B14](#esito-b14) · `test_route_config` rifiuta chiavi duplicate. Sonda B14 rifiuta entrambe le versioni booleane per ogni documento. |
| [AC26-02](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-01 | TODO | — |
| [AC26-03](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-02 | TODO | — |
| [AC26-04](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-02 | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |
| [AC26-05](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-02 | TODO | — |
| [AC26-06](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-03 | IN PROGRESS | [B14](#esito-b14) · V50 riprende solo il seguito dovuto senza richiedere nuova conferma. Due esecutori di versioni diverse esclusi. |
| [AC26-07](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-03 | TODO | — |
| [AC26-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-03 | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |
| [AC26-09](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-03 | TODO | — |
| [AC26-10](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-04 | TODO | — |
| [AC26-11](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-04 | TODO | — |
| [AC26-12](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-04 | IN PROGRESS | [B05](#esito-b05) · Lettori storici, formato e generazione verificati localmente. Distribuzione e dismissione escluse in [B14](transizione.md#uscita-b14). |
| [AC26-13](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-05 | IN PROGRESS | [B14](#esito-b14) · `test_chat_retrieval` copre il ritiro durante la ricostruzione. Nessuna commutazione fra indici distribuiti. |
| [AC26-14](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-05 | IN PROGRESS | [B14](#esito-b14) · `test_choice_evidence` esclude ogni causa non manuale, inclusa FORCED. Migrazione reale delle quote esclusa. |
| [AC26-15](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-06 | TODO | — |
| [AC26-16](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-06 | TODO | — |
| [AC26-17](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-07 | TODO | — |
| [AC26-18](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-07 | TODO | — |
| [AC26-19](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-08 | TODO | — |
| [AC26-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | C26-08 | IN PROGRESS | [B14](#esito-b14) · V50 e percorso F su prove distinte. Vecchio client, nuovo indice e fatturazione nello stesso scenario esclusi. |

<a id="varianti"></a>

## 50 varianti comuni

[Casistica integrale](../../architecture/ai/43-low-level-design/raccordi-casi.md) · [Controllo dei cicli](cicli-automazioni.md) · [Attesi e osservati V31–V50](produttori.md#conteggi). I blocchi sono quelli assegnati alla famiglia di varianti in copertura.

| Variante | Origine | Blocchi della famiglia | Stato | Evidenza o residuo |
|---|---|---|---|---|
| V01 | [AC05-03](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | B02, B03, B05, B07 | VERIFIED | [B02](#esito-b02) · Stessa request in due chat dello stesso titolare, due turni distinti e nessuna nuova ammissione. |
| V02 | [AC05-03](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | B02, B03, B05, B07 | IN PROGRESS | [B05](#esito-b05) · Epoca chiusa ed emissione offline respinte. Ritiro fisico delle chiavi da qualificare. |
| V03 | [AC07-13](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | B02, B03, B05, B07 | VERIFIED | [B07](#centro-notifiche) · Consultazione e stop in Notifiche dopo rimozione della chat nei tre browser. |
| V04 | [AC07-11](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | B02, B03, B05, B07 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| V05 | [AC06-02](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) | B02, B03, B05, B07 | IN PROGRESS | [B03](#esito-b03) · Ricevute e calendario sintetici. Prove locali [B07](#centro-notifiche). Vedi [limiti del percorso C](verifiche.md#percorsi-b14). |
| V06 | [AC07-06](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) | B03, B11 | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| V07 | [AC15-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | B03, B11 | IN PROGRESS | [B03](#esito-b03) · Proposte locali, contratto e semantica separati. Gateway Home in [B04](#esito-b04). [B11](#esito-b11) conferma l’istanza direttamente richiesta. Resta la delega. |
| V08 | [AC15-03](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) | B03, B11 | VERIFIED | [B11](#esito-b11) · [B03](#esito-b03) e oc16 con preparazione inclusa e destinazione rivalidata. |
| V09 | [AC09-39](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | B01, B08–B10 | IN PROGRESS | [B08](#esito-b08) · Pausa e revoca. [B10](#esito-b10) invalida stime e ordinamento. Estrazione esclusa. |
| V10 | [AC09-13](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | B01, B08–B10 | IN PROGRESS | [B08](#esito-b08) · Eredità e modifica per campo. [B10](#esito-b10) verifica il valore del turno e il divieto. |
| V11 | [AC09-45](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | B01, B08–B10 | IN PROGRESS | [B08](#esito-b08) · La regola resta dopo la cancellazione. [B10](#esito-b10) legge le registrazioni separatamente, senza stime persistenti. |
| V12 | [AC20-03](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) | B01, B08–B10 | IN PROGRESS | [B01](#esito-b01) · Autorizzazione separata e soli intervalli al consumatore. [B10](#esito-b10) mantiene le stime nella richiesta. Altre superfici escluse. |
| V13 | [AC11-13](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) | B01, B08–B10 | VERIFIED | [B10](#esito-b10) · Prima posizione non separabile dalla scelta, spareggio neutro. |
| V14 | [AC13-05](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) | B06, B09, B11, B13 | IN PROGRESS | [B06](#esito-b06) · Ora ripetuta e zone distinte verificate nel dominio personale. Restano altre fonti e profili. |
| V15 | [AC17-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B06, B09, B11, B13 | VERIFIED | [B13](#esito-b13) · Istanza spostata fra due giorni e ritorno, una posizione e due invalidazioni. |
| V16 | [AC17-01](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B06, B09, B11, B13 | IN PROGRESS | [B13](#esito-b13) · Parziale per singola fonte. Nessuna garanzia di libertà. Segmentazione di rete esclusa. |
| V17 | [AC19-08](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | B06, B09, B11, B13 | IN PROGRESS | [B06](#esito-b06) · Attesa e conflitto provati in PostgreSQL. Restano i profili dei blocchi successivi. |
| V18 | [AC16-04](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B05, B11, B13 | IN PROGRESS | [B13](#esito-b13) · 202, primo controllo scaduto e successivo riscontro definitivo per una modifica. Creazione esclusa. |
| V19 | [AC16-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B05, B11, B13 | IN PROGRESS | [B13](#esito-b13) · Stop e successivo esito provato. Annullamento remoto escluso. |
| V20 | [AC17-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B05, B11, B13 | IN PROGRESS | [B13](#esito-b13) · Nessun reinvio possibile. Stop con verifica ammessa e revoca totale senza polling. Nessun servizio reale. |
| V21 | [AC17-17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B05, B11, B13 | IN PROGRESS | [B13](#esito-b13) · Esito di modifica separato dalla consegna. Nessun invito abilitato. |
| V22 | [AC22-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | B04, B05 | TODO | — |
| V23 | [AC22-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | B04, B05 | IN PROGRESS | [B05](#esito-b05) · Duplicato e rettifica in PostgreSQL. Ingressi webhook e polling reali esclusi. |
| V24 | [AC22-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | B04, B05 | VERIFIED | [B05](#esito-b05) · Totali 10, 10, 6, 11. Superamento di 1 e sospensione della via. Rettifica incrementale successiva a 13. |
| V25 | [AC05-19](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | B07, B12, B14 | IN PROGRESS | [B07](#esito-b07) · Griglia con salto e ripresa. Indicatori in esercizio esclusi. |
| V26 | [AC23-15](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) | B07, B12, B14 | VERIFIED | [B12](#esito-b12) · 93 % provato, massimo compatibile 95 %, 2 ignoti. |
| V27 | [AC14-12](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) | B07, B12, B14 | VERIFIED | [B12](#esito-b12) · Margine residuo 210 secondi, passo di 300 respinto. |
| V28 | [AC21-15](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | B05, B13, B14 | TODO | — |
| V29 | [AC24-11](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | B05, B13, B14 | TODO | — |
| V30 | [AC26-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | B05, B13, B14 | TODO | — |
| V31 | [AC26-01](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | B01–B03, B05, B11 | IN PROGRESS | [B03](#esito-b03) · Identità, catena, limiti e decisioni pure. Persistenza e uscite di dominio in B05 e B11. |
| V32 | [AC16-14](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B01–B03, B05, B11 | IN PROGRESS | [B14](produttori.md#conteggi) · Regola `watch` v1 senza archi opzionali, origine comando. Su una card reale con storia sintetica `RULE_REENTRY`, variazione 0 per tentativi, controlli, consumi, pubblicazioni e incarichi. Rientro da bus reale NR. |
| V33 | [AC26-06](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | B01–B03, B05, B11 | IN PROGRESS | [B03](#esito-b03) · Identità, catena, limiti e decisioni pure. Persistenza e uscite di dominio in B05 e B11. |
| V34 | [AC16-16](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B01–B03, B05, B11 | IN PROGRESS | [B03](#esito-b03) · Identità, catena, limiti e decisioni pure. Persistenza e uscite di dominio in B05 e B11. |
| V35 | [AC16-13](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B01–B03, B05, B11 | IN PROGRESS | [B11](#esito-b11) · Due conferme concorrenti, una revisione nativa. Restano altri produttori e code. |
| V36 | [AC19-06](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) | B04, B05, B14 | VERIFIED | [B05](#esito-b05) · Due cause, un solo controllo sullo stesso incarico, due decisioni collegate. PostgreSQL isolato. |
| V37 | [AC22-11](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | B04, B05, B14 | IN PROGRESS | [B05](#esito-b05) · Convergenza e contesa sotto lock per radice privata. [B11](#esito-b11) non riattiva il piano. Restano archi automatici ulteriori. |
| V38 | [AC21-12](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | B04, B05, B14 | IN PROGRESS | [B05](#esito-b05) · Convergenza e contesa sotto lock per radice privata. [B11](#esito-b11) non riattiva il piano. Restano archi automatici ulteriori. |
| V39 | [AC16-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B04, B05, B14 | IN PROGRESS | [B05](#esito-b05) · Chiave stabile prima e dopo commit. Non attivi i seguiti esterni. |
| V40 | [AC22-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) | B04, B05, B14 | IN PROGRESS | [B05](#esito-b05) · Tentativo di un giorno precedente e due sessioni PostgreSQL. Worker distribuiti esclusi. |
| V41 | [AC17-11](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B06, B13 | VERIFIED | [B13](#esito-b13) · Un’operazione correlata. Due canali, un solo cambiamento incerto e nessuna radice nuova. |
| V42 | [AC17-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B06, B13 | IN PROGRESS | [B13](#esito-b13) · Stato coincidente, nessun successo inferito né reinvio dopo scadenza. Ritiro fisico dello storico escluso. |
| V43 | [AC16-15](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B06, B13 | VERIFIED | [B13](#esito-b13) · Versione indipendente mantenuta contro eco vecchia. Identificativo uguale su nuovo collegamento respinto. |
| V44 | [AC17-10](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) | B06, B13 | VERIFIED | [B13](#esito-b13) · Una sola modifica indipendente fra eco, duplicato e origine mista. Segnale durante il ciclo e rilettura senza duplicati. |
| V45 | [AC05-06](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) | B06, B07, B12 | VERIFIED | [B07](#centro-notifiche) · Due osservatori con generazioni diverse e unica pubblicazione, zero a stop o termine vincente. Scheda unica in Notifiche su due sessioni. |
| V46 | [AC09-34](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) | B08–B10, B12 | IN PROGRESS | [B14](produttori.md#conteggi) · 1 suggerimento, 2 derivati sintetici respinti. 0 preferenze, sostegni, ricevute o monitoraggi, 1 sola voce originaria. Indicizzazione e riassunto effettivi NR. |
| V47 | [AC21-14](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) | B01, B05, B11–B14 | VERIFIED | [B12](#esito-b12) · 200 copie, raffica distinta isolata, altro ambito servito, una sonda senza effetti su due tentativi. |
| V48 | [AC24-04](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) | B01, B05, B11–B14 | IN PROGRESS | [B14](produttori.md#conteggi) · Una sola imputazione per riscontro, nessuna nuova presa, 0 incarichi e 0 pubblicazioni dopo cambio di generazione e ritiro. Reingresso da diagnostica NR. |
| V49 | [AC16-19](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) | B01, B05, B11–B14 | IN PROGRESS | [B05](#esito-b05) · Copia precedente a stop e pubblicazione isolata. Attestazioni fuori host e prove operative escluse in [B14](#esito-b14). |
| V50 | [AC26-08](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) | B01, B05, B11–B14 | IN PROGRESS | [B14](produttori.md#conteggi) · 217 → 219 ripetuta, chat eliminata, recupero concorrente e ulteriore ripresa. 1 revisione e1. Per e2, 1 card se dovuta e 0 se ritirata. 0 tentativi, incarichi o voci di attenzione. Archi opzionali assenti. Spegnimento dinamico e due binari NR. |

<a id="percorsi"></a>

## Percorsi integrati A–I

| [Percorso](verifiche.md) | Stato | Composizione, evidenza o residuo |
|---|---|---|
| A · Conversazione | IN PROGRESS | [B14 · A](verifiche.md#percorsi-b14) · Ramo e ritiro. Manca la sequenza integrale fra schede. |
| B · Ricevuta persa | IN PROGRESS | [B14 · B](verifiche.md#percorsi-b14) · Cambio di fuso provato separatamente dal browser. |
| C · Avviso unico | IMPLEMENTED | [B14 · C](verifiche.md#percorsi-b14) · Monitoraggio privato PostgreSQL con orologio controllato e ordini distinti. |
| D · Memoria | IN PROGRESS | [B14 · D](verifiche.md#percorsi-b14) · Ritiro e ricostruzione da unire sui sostegni misti. |
| E · Piano | IN PROGRESS | [B14 · E](verifiche.md#percorsi-b14) · Necessità sintetica distinta dalla conferma nativa. |
| F · Costo | IMPLEMENTED | [B14 · F](verifiche.md#percorsi-b14) · Importi sintetici, transazioni PostgreSQL e turno ritirato. |
| G · Recupero | IN PROGRESS | [B14 · G](verifiche.md#percorsi-b14) · Isolamento della copia locale. Ripristino fisico escluso. |
| H · Dati e destinatario | IN PROGRESS | [B14 · H](verifiche.md#percorsi-b14) · Isolamento e ricontrollo. Cache distribuite escluse. |
| I · Qualità e risorse | IN PROGRESS | [B14 · I](verifiche.md#percorsi-b14) · Sostituti senza rete. Confronti reali esclusi. |

<a id="evidenze"></a>

## Evidenze di sviluppo

<a id="prove-h09-b"></a>

**H09 · consenso e ritiro.** Base `5cb610d86`, revisione 223 su PostgreSQL temporaneo. [Chat e controllo del titolare](../../../apps/backend/tests/integration/database/test_personal_memory.py), [interfaccia con contratto generato](../../../apps/web/src/features/access/ui/memory-settings.test.tsx). Prima prova bloccata dalla guardia di sola lettura sul cambio di generazione. Separata la registrazione interattiva dalla proiezione protetta, ripetizione mirata PASS. Corretto accesso non tipizzato nel test Web segnalato da ESLint. WSL, esecuzione finale dalle rispettive cartelle backend e web, output di sessione. 59 prove backend PASS in 101,41 s, nove prove Web PASS, ESLint e typecheck PASS, Ruff, mypy su 19 file, nomi e struttura registro PASS. Registro generale con 478 voci UNREVIEWED. Client rigenerato in locale con `UV_OFFLINE=1 pnpm api:generate`. E2E e qualifica finale NOT_RUN. Nessuna chiamata a modelli per i comandi locali.

```bash
(cd ../.. && python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py) && .venv/bin/ruff check src/dante/modules/chat/preferences.py src/dante/modules/chat/courses.py tests/integration/database/test_personal_memory.py src/dante/modules/memory/admission.py tests/unit/modules/intelligence/test_memory_rules.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/memory/declarations.py src/dante/modules/memory/api.py src/dante/modules/memory/evidence.py src/dante/platform/database/mappings/application_context.py src/dante/platform/database/mappings/chat.py migrations/versions/20261223_223_declaration_controls.py tests/integration/database/test_current_catalog.py tests/integration/database/test_database_current_catalog.py src/dante/modules/chat/service.py src/dante/modules/chat/history.py src/dante/modules/chat/presentation.py src/dante/modules/chat/personal.py --output-format concise && .venv/bin/mypy src/dante/modules/chat/preferences.py src/dante/modules/chat/courses.py tests/integration/database/test_personal_memory.py src/dante/modules/memory/admission.py tests/unit/modules/intelligence/test_memory_rules.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/memory/declarations.py src/dante/modules/memory/api.py src/dante/modules/memory/evidence.py src/dante/platform/database/mappings/application_context.py src/dante/platform/database/mappings/chat.py migrations/versions/20261223_223_declaration_controls.py tests/integration/database/test_current_catalog.py tests/integration/database/test_database_current_catalog.py src/dante/modules/chat/service.py src/dante/modules/chat/history.py src/dante/modules/chat/presentation.py src/dante/modules/chat/personal.py && .venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/unit/modules/intelligence/test_memory_rules.py tests/integration/database/test_private_watch.py::test_chat_deletion_preserves_independent_revision_and_stop_fences tests/integration/database/test_private_watch.py::test_deleted_unconfirmed_turn_never_becomes_a_monitor tests/integration/database/test_current_catalog.py tests/integration/database/test_database_current_catalog.py
(cd ../.. && pnpm exec prettier --write apps/web/src/features/access/ui/memory-settings.tsx apps/web/src/features/access/ui/memory-settings.test.tsx) && pnpm exec vitest run src/features/access/ui/memory-settings.test.tsx && pnpm exec eslint src/features/access/ui/memory-settings*.tsx src/features/access/application/memory.ts && pnpm typecheck
```

<a id="prove-h09-a"></a>

**H09 · perimetro di una conferma.** Base `b5531a6f4`. [Prova di memoria](../../../apps/backend/tests/integration/database/test_personal_memory.py), [regole](../../../apps/backend/tests/unit/modules/intelligence/test_memory_rules.py) e [ritiro con incarico](../../../apps/backend/tests/integration/database/test_private_watch.py). Un solo riepilogo per durata e fascia di base più fascia settimanale, zero regole prima della conferma e una sola generazione anche al riinvio. L’eccezione con condizione aggiuntiva non risolta resta fuori dalla scrittura. Verifiche di scadenza, rinomina e ritiro su dati controllati. WSL con PostgreSQL temporaneo, 17 casi preliminari, selezione finale PASS su 50 in 60,76 s, Ruff, mypy e controlli strutturali PASS. Output in sessione. E2E e qualifica complessiva NOT_RUN.

```bash
(cd ../.. && python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py) && .venv/bin/ruff check src/dante/modules/chat/preferences.py src/dante/modules/chat/courses.py tests/integration/database/test_personal_memory.py src/dante/modules/memory/admission.py tests/unit/modules/intelligence/test_memory_rules.py --output-format concise && .venv/bin/mypy src/dante/modules/chat/preferences.py src/dante/modules/chat/courses.py tests/integration/database/test_personal_memory.py src/dante/modules/memory/admission.py tests/unit/modules/intelligence/test_memory_rules.py && .venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/unit/modules/intelligence/test_memory_rules.py tests/integration/database/test_private_watch.py::test_chat_deletion_preserves_independent_revision_and_stop_fences tests/integration/database/test_private_watch.py::test_deleted_unconfirmed_turn_never_becomes_a_monitor
```

<a id="prove-ponte-memoria"></a>

**H08 ↔ H09 · prova di adozione e riuso.** Base `b96b07280` e modifiche locali del passaggio. Prima della correzione, [la prova PostgreSQL](../../../apps/backend/tests/integration/database/test_personal_memory.py) ha prodotto FAIL. Il proprietario ha ammesso un comando da 60 minuti per una proposta da 45 con la stessa attività e revisione. Dopo l’introduzione della conferma legata al turno, il tentativo alterato è respinto. Coperti anche omissione di un campo, retrodatazione, operazione errata e ripetizione della risposta corretta. La generazione avanza una volta, con 45 minuti e fascia serale riletti. La [prova unitaria](../../../apps/backend/tests/unit/modules/intelligence/test_memory_rules.py) verifica anche l’aggiunta di un campo indebito, le eccezioni settimanali, le fonti esterne e la differenza fra eliminazione e modifica. Una frase mista non rappresentabile rimane senza proposta parziale. Nessuna prova del profilo linguistico completo.

In [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) il cambio di fuso, il cambio di settimana e il ritiro invalidano le conferme precedenti. L’esclusione per una sola risposta in IT/EN viene provata bloccando la funzione di lettura delle preferenze e confrontando l’agenda con la risposta neutra. Sul confronto dei corsi rimane l’ordine richiesto. Rimosso il blocco di prova, le preferenze tornano visibili nel turno successivo. La risposta di un modello simulata sul turno di prova è stata introdotta solo nel database temporaneo.

**Esecuzione mirata da `apps/backend` in WSL.** Prima regressione isolata FAIL, poi PASS. Ruff inizialmente FAIL per annotazione, importazioni e blocco di asserzione, corretti. Selezione finale PASS, 122 test in 50,66 s con PostgreSQL temporaneo. Ruff e mypy PASS sui nove file Python, registrazione e nomi PASS (588 file censiti e scoperti, 478 UNREVIEWED globali). Output nella sessione locale. Nessun ambiente persistente, fornitore esterno o migrazione. E2E e qualifica generale NOT_RUN. Comandi per la regressione iniziale e il controllo conclusivo.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py::test_chat_adoption_requires_the_exact_fields_of_the_live_proposal
(cd ../.. && python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py) && .venv/bin/ruff check src/dante/modules/memory/admission.py src/dante/modules/chat/service.py src/dante/modules/chat/preferences.py src/dante/modules/memory/owner.py tests/integration/database/test_personal_memory.py tests/unit/modules/intelligence/test_memory_rules.py src/dante/modules/chat/ask.py src/dante/modules/chat/courses.py tests/integration/database/test_home_chat.py --output-format concise && .venv/bin/mypy src/dante/modules/memory/admission.py src/dante/modules/chat/service.py src/dante/modules/chat/preferences.py src/dante/modules/memory/owner.py tests/integration/database/test_personal_memory.py tests/unit/modules/intelligence/test_memory_rules.py src/dante/modules/chat/ask.py src/dante/modules/chat/courses.py tests/integration/database/test_home_chat.py && .venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_memory_rules.py tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_home_chat.py::test_proposal_continuation_replay_and_new_gesture_keep_distinct_authority tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_context_contracts.py
```

<a id="prove-h08-14"></a>

**H08 · interruzione della presentazione orale.** Base `c0c06a908`, modifiche locali del quattordicesimo intervento. [C08-09](../../architecture/ai/43-low-level-design/08-continuita.md#c08-09) e [AC08-04](../../architecture/ai/43-low-level-design/08-accettazione.md#casi). Nel [motore](../../../apps/backend/src/dante/modules/intelligence/application/turn_graph.py) la mappa temporale appartiene alla versione emessa. I riscontri devono riferirsi al medesimo contenuto e tentativo e coprire un intervallo continuo dall’inizio. Il primo arresto conclude il tentativo. Il destinatario deve ancora avere accesso alla vista e alle opzioni. Una risposta provvisoria lascia il piano intatto. Il riscontro di presentazione da solo non attesta comprensione, approvazione o preferenza.

[Prova interna](../../../apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py) con tempi sintetici. Alla fermata a 900 ms su 1.200 ms della prima alternativa, «la seconda» lascia il piano invariato e restituisce i riferimenti da riproporre nell’ordine consentito. Anche una consegna tardiva dell’intero contenuto lascia invariato il risultato. A 2.999 ms è riferibile solo la prima, a 3.000 ms entrambe se autorizzate. Con posizione assente si richiede una nuova presentazione. Il canale futuro dovrà fornire la mappa affidabile e gli intervalli reali e rendere le alternative su una nuova vista.

**Riscontro WSL locale.** Primo controllo Ruff FAIL per confronto tra elementi consecutivi e asserzioni composte. Corretti entrambi. Prima selezione di 82 casi superata. Una successiva asserzione sul risultato di `revisit` ha rilevato la perdita dell’elenco da riproporre (FAIL, `Revision.repeat` assente). Dopo il collegamento, PASS su 83 casi in 13,23 s, compresi presentazione e chiarimento Home su PostgreSQL temporaneo. PASS per Ruff, mypy e controlli strutturali (588 file censiti e scoperti, 478 UNREVIEWED globali). Output nella sessione locale, nessun archivio del collaudo generale. E2E e qualifica complessiva NOT_RUN. Nessun dispositivo audio, servizio esterno o chiamata al modello. Comandi da `apps/backend` per la regressione isolata e per il risultato successivo.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_turn_orchestration.py::test_only_final_reply_to_played_list_can_revise_a_plan
(cd ../.. && python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py) && .venv/bin/ruff check src/dante/modules/intelligence/application/turn_graph.py tests/unit/modules/intelligence/test_turn_orchestration.py && .venv/bin/mypy src/dante/modules/intelligence/application/turn_graph.py tests/unit/modules/intelligence/test_turn_orchestration.py && .venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_context_contracts.py tests/unit/modules/intelligence/test_turn_results.py tests/unit/modules/intelligence/test_reference_resolution.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists
```

<a id="prove-h08-13"></a>

**H08 · destinatario e recupero.** Base `dc866d4bb`. Il primo tentativo di riusare il piano privato di dialogo nella prova positiva è stato respinto per realtà incompatibile. Con il proprio piano di lettura canonica e l’accesso autorizzato per il nuovo destinatario sintetico, [la prova](../../../apps/backend/tests/unit/modules/intelligence/test_consumer_projection.py) ottiene il solo orario. Nessuna condivisione effettiva. Sul [ripristino controllato](../../../apps/backend/tests/integration/database/test_personal_memory.py), il primo documento perde pertinenza dopo rettifica. Il ritorno del testo precedente a parità di identificatori e intestazione viene rifiutato dal manifesto v3. La lettura riparte con la prova indipendente corrente. Il controllo della versione avviene anche nella stessa istruzione SQL che calcola la classifica.

Il riferimento per il ripristino è trattenuto separatamente nella prova. Il formato v3 richiede un riferimento ottenuto dall’origine corrente prima del ripristino. Una copia da riaprire non può attestare da sola la propria validità. Il collegamento alla custodia e alla procedura operativa di riapertura in esercizio resta aperto. La prova non attiva servizi di backup o condivisione.

Selezione cumulativa backend con 338 test superati in 171,20 secondi. Comprende PostgreSQL temporaneo, storia sintetica fino a 50.000 messaggi, tutte le prove di `test_private_watch` e simulazioni del laboratorio senza rete. Ruff e mypy superati sui cinque file Python interessati. Registro strutturale allineato, 588 file e 478 UNREVIEWED globali. Restano le [prove Web](#prove-h08) del quinto intervento. Nessun E2E e nessuna qualifica globale. Comandi eseguiti da `apps/backend`.

```bash
.venv/bin/ruff check src/dante/modules/chat/retrieval.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/application/context_composition.py tests/unit/modules/intelligence/test_consumer_projection.py tests/integration/database/test_personal_memory.py && .venv/bin/mypy src/dante/modules/chat/retrieval.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/application/context_composition.py tests/unit/modules/intelligence/test_consumer_projection.py tests/integration/database/test_personal_memory.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py::test_dispatch_requires_current_scope_and_late_receipt_cannot_publish tests/integration/database/test_home_chat.py::test_shadow_balance_reconciles_legacy_and_late_receipt_without_resending tests/integration/database/test_home_chat.py::test_home_http_scope_and_telemetry_at_success_refusal_and_failure tests/integration/database/test_home_chat.py::test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners tests/integration/database/test_home_chat.py::test_calendar_edits_verify_every_receipt[month] tests/unit/modules/intelligence/test_session_estimates.py tests/integration/database/test_home_chat.py::test_orphan_result_never_replaces_a_new_timeline_read tests/unit/modules/intelligence/test_home_dialogue.py tests/integration/database/test_home_chat.py::test_history_pressure tests/integration/database/test_private_watch.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/unit/modules/intelligence/test_turn_results.py tests/unit/modules/intelligence/test_egress_contracts.py tests/unit/modules/intelligence/test_dialogue_lab.py
```

<a id="prove-h08-12"></a>

**H08 · esposizione e prova di agenda.** Base `24caab223`. La [proiezione](../../../apps/backend/src/dante/modules/intelligence/application/turn_results.py) riconcilia la busta esatta di interpretazione con destinatario, tentativo e ordine dei segmenti. Il profilo di laboratorio non può passare a una realtà canonica né affermare che il modello abbia compreso ogni segmento. Separatamente in [Home](../../../apps/backend/src/dante/modules/chat/availability.py), il manifesto della lettura associa alla disponibilità copertura, revisione della radice, intervallo, criterio, lettura e risultato, sotto il blocco Temporal. Il manifesto rimane locale alla transazione. Una prova mancante o incoerente rende il dato sconosciuto e impedisce l’offerta.

82 test mirati superati su profilo simulato e PostgreSQL temporaneo, poi 60 test ripetuti dopo l’ultimo vincolo su ordine e piano dell’interprete. Ruff e mypy superati, registro strutturale allineato. Nessun invio esterno in questa prova. Da `apps/backend`.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_turn_results.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/unit/modules/intelligence/test_egress_contracts.py tests/integration/database/test_private_watch.py
.venv/bin/ruff check src/dante/modules/chat/availability.py src/dante/modules/intelligence/application/turn_results.py src/dante/modules/intelligence/application/interpretation.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/integration/database/test_private_watch.py && .venv/bin/mypy src/dante/modules/chat/availability.py src/dante/modules/intelligence/application/turn_results.py src/dante/modules/intelligence/application/interpretation.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/integration/database/test_private_watch.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_turn_results.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/unit/modules/intelligence/test_egress_contracts.py
```

<a id="prove-h08-11"></a>

**H08 · chiarimenti spontanei.** Base `3185f105e`. La prima simulazione ha escluso dal percorso esterno la domanda sul docente in un’altra conversazione. Il laboratorio ora ne esige la risoluzione locale. Verificato invito a citare il passaggio, zero tentativi. Per «Quanto costa il corso di pittura?» senza prezzo disponibile, `gpt-6-luna` ha dichiarato l’assenza di informazioni e invitato a precisare il corso, il link o i dettagli. Un solo tentativo reale, 293 token in ingresso e 35 in uscita, stima locale 0,0000468 USD. La prova non include apertura di collegamenti.

L’esecuzione reale è uscita con codice 1 per un falso negativo del controllo che richiedeva «?». Revisione diretta della risposta e riproduzione locale del testo sintetico dopo correzione del controllo. La prova contro costo inventato, gratuità, numero arbitrario e domanda generica è nel [laboratorio](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py). Trenta test superati, Ruff e mypy superati, registro strutturale allineato. Nessuna ripetizione a pagamento. Il controllo è specifico per l’esempio e richiede ancora lettura dell’uscita naturale. Da `apps/backend`, lotto esplicito e successiva verifica locale.

```bash
.venv/bin/python -m tooling.ai_lab.home_context --live-openai --credit-checked --clarifications --approve-usd 0.10 --out /tmp/dante-home-h08-3185f105e-01
.venv/bin/ruff check tooling/ai_lab/home_context.py tests/unit/modules/intelligence/test_dialogue_lab.py && .venv/bin/mypy src/dante/modules/chat/planner.py tooling/ai_lab/home_context.py tests/unit/modules/intelligence/test_dialogue_lab.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_dialogue_lab.py
```

<a id="prove-h08-10"></a>

**H08 · verifica reale autorizzata.** Dopo `82429cd00`, [laboratorio](../../../apps/backend/tooling/ai_lab/home_context.py) con [test senza rete](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py). Prima prova simulata fermata dal controllo di provenienza per ramo privo di riferimento verificabile. Corretto il montaggio della storia sintetica, mantenuto il controllo. 29 test superati, Ruff e mypy superati, registro strutturale allineato. Il comando a pagamento richiede autorizzazione esplicita, verifica del credito e directory di ricevute nuova. Non viene eseguito dalla suite.

Il 23 dicembre 2026 quattro richieste Responses a `gpt-6-luna` sul profilo Home hanno attraversato selezione del contesto, composizione, adattatore e controllo della risposta. Una chiamata e una ricevuta riconciliata per caso. Dati interamente sintetici, `store=false`, strumenti disattivati. Nessuna lettura della memoria o del calendario personale. Nessuna affermazione sul trattamento interno al fornitore.

| Caso | Risposta attesa e riscontrata | Token ingresso | Token uscita | USD stimati dal tariffario locale |
|---|---|---:|---:|---:|
| Seconda proposta | Laboratorio | 301 | 24 | 0,0000421 |
| Correzione stabile da 45 a 35 | 35 | 329 | 17 | 0,0000414 |
| Eccezione di oggi a 30 | 45 di norma | 323 | 24 | 0,0000443 |
| Prezzo mai fornito, indicatore richiesto | MANCANTE | 310 | 7 | 0,0000345 |
| Totale | Quattro corrispondenze | 1.263 | 72 | 0,0001623 |

Confronto senza distinzione di maiuscole e punto finale. La prova sul prezzo richiedeva esplicitamente l’indicatore. Non misura la frequenza di chiarimenti spontanei. Il costo è una stima dalle ricevute sul tariffario del candidato, con tetto di 0,40 USD. La prova applicativa e le prove PostgreSQL di isolamento restano distinte. Comandi eseguiti da `apps/backend`.

```bash
.venv/bin/ruff check tooling/ai_lab/home_context.py tests/unit/modules/intelligence/test_dialogue_lab.py && .venv/bin/mypy src/dante/modules/chat/planner.py tooling/ai_lab/home_context.py tests/unit/modules/intelligence/test_dialogue_lab.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_dialogue_lab.py
.venv/bin/python -m tooling.ai_lab.home_context --live-openai --credit-checked --approve-usd 0.40 --out /tmp/dante-home-h08-82429cd00-01
```

<a id="prove-h08-9"></a>

**H08 · busta finale e dati senza chiamata.** Base `31679d3ad`. Prima della correzione, cinque fallimenti per corpo modificato e controlli contraddittori. La prova PostgreSQL di rifiuto del risultato orfano e successiva rilettura indipendente è riuscita già alla prima esecuzione. Dopo la correzione 227 test backend superati in 106,68 secondi. Altri 59 casi superati su interpretazione, ricomposizione e uscita. Il [trasporto](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) verifica il corpo da inviare prima di chiedere la credenziale. Nessuno strumento attivato. Ruff e mypy superati sui cinque file del passaggio, registro strutturale allineato. Prove simulate e PostgreSQL temporaneo. Comandi da `apps/backend`.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py::test_dispatch_requires_current_scope_and_late_receipt_cannot_publish tests/integration/database/test_home_chat.py::test_shadow_balance_reconciles_legacy_and_late_receipt_without_resending tests/integration/database/test_home_chat.py::test_home_http_scope_and_telemetry_at_success_refusal_and_failure tests/integration/database/test_home_chat.py::test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners tests/integration/database/test_home_chat.py::test_calendar_edits_verify_every_receipt[month] tests/integration/database/test_private_watch.py::test_two_observers_recheck_concurrent_insertion_then_publish_one_historical_card tests/integration/database/test_private_watch.py::test_replay_after_stop_and_broken_source_cannot_create_new_work tests/integration/database/test_private_watch.py::test_chat_deletion_preserves_independent_revision_and_stop_fences tests/integration/database/test_private_watch.py::test_confirmation_rechecks_source_capacity_and_live_terms tests/unit/modules/intelligence/test_session_estimates.py tests/integration/database/test_home_chat.py::test_orphan_result_never_replaces_a_new_timeline_read tests/unit/modules/intelligence/test_home_dialogue.py
.venv/bin/ruff check src/dante/modules/intelligence/adapters/outbound/model/home.py src/dante/modules/intelligence/application/context_composition.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py && .venv/bin/mypy src/dante/modules/intelligence/adapters/outbound/model/home.py src/dante/modules/intelligence/application/context_composition.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
.venv/bin/python -m pytest -q --tb=short --no-cov tests/unit/modules/intelligence/test_turn_results.py tests/unit/modules/intelligence/test_interpretation_contract.py tests/unit/modules/intelligence/test_egress_contracts.py
```

<a id="prove-h08-8"></a>

**H08 · varianti, revoche e stima mista.** Base `4abf96426`. Prima della correzione la [prova HTTP](../../../apps/backend/tests/integration/database/test_home_chat.py) non riceveva la presentazione della variante. Un caso fallito e nove superati. Dopo la correzione dieci su dieci. La scelta sulla punta selezionata resta di sola lettura. Il [ritiro durante la sintesi](../../../apps/backend/tests/integration/database/test_personal_memory.py) avviene in una seconda transazione prima del controllo della fonte. La ricostruzione dell’indice è provata separatamente. La [prova di ricalcolo](../../../apps/backend/tests/integration/database/test_private_watch.py) combina il controllo delle dipendenze in PostgreSQL con misure controllate e con i percorsi effettivi di Memoria e monitoraggio. Nessuna inferenza automatica di misure da testo o incarichi. Nessuna attivazione di nuovi servizi.

Selezione cumulativa backend superata, 131 casi in 110 secondi. Ruff e mypy superati su 24 file, controllo strutturale del registro superato su 588 file con 478 ancora da riesaminare a livello globale. Comandi da `apps/backend`. PostgreSQL temporaneo, trasporto simulato, nessun E2E.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py::test_dispatch_requires_current_scope_and_late_receipt_cannot_publish tests/integration/database/test_home_chat.py::test_shadow_balance_reconciles_legacy_and_late_receipt_without_resending tests/integration/database/test_home_chat.py::test_home_http_scope_and_telemetry_at_success_refusal_and_failure tests/integration/database/test_home_chat.py::test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners tests/integration/database/test_home_chat.py::test_calendar_edits_verify_every_receipt[month] tests/integration/database/test_private_watch.py::test_two_observers_recheck_concurrent_insertion_then_publish_one_historical_card tests/integration/database/test_private_watch.py::test_replay_after_stop_and_broken_source_cannot_create_new_work tests/integration/database/test_private_watch.py::test_chat_deletion_preserves_independent_revision_and_stop_fences tests/integration/database/test_private_watch.py::test_confirmation_rechecks_source_capacity_and_live_terms tests/unit/modules/intelligence/test_session_estimates.py
.venv/bin/ruff check src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/home_gateway.py src/dante/modules/chat/facts.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_private_watch.py && .venv/bin/mypy src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/home_gateway.py src/dante/modules/chat/facts.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_private_watch.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
```

<a id="prove-h08-7"></a>

**H08 · opzioni, ore e coerenza delle fonti.** Dopo `3176899fd`, 122 test backend superati in 99,24 secondi. Le [prove HTTP e PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) comprendono il riferimento sul dispositivo originale, il ritiro del laboratorio e la variazione del totale mensile da 0 a 60, poi 30 e 0 minuti. I [gruppi di prova](../../../apps/backend/tests/unit/modules/intelligence/test_evidence_groups.py) coprono fonte mancante, copie dipendenti e rettifica. Prezzi espliciti in euro, orari civili ambigui e chiarimenti circoscritti al turno precedente. Ruff e mypy superati su 23 file. Registro strutturale allineato su 588 file, 478 ancora da riesaminare a livello globale. Restano valide le prove Web del quinto intervento. Nessun E2E o servizio esterno. Comandi da `apps/backend`.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py::test_dispatch_requires_current_scope_and_late_receipt_cannot_publish tests/integration/database/test_home_chat.py::test_shadow_balance_reconciles_legacy_and_late_receipt_without_resending tests/integration/database/test_home_chat.py::test_home_http_scope_and_telemetry_at_success_refusal_and_failure tests/integration/database/test_home_chat.py::test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners tests/integration/database/test_home_chat.py::test_calendar_edits_verify_every_receipt[month] tests/integration/database/test_private_watch.py::test_two_observers_recheck_concurrent_insertion_then_publish_one_historical_card tests/integration/database/test_private_watch.py::test_replay_after_stop_and_broken_source_cannot_create_new_work tests/integration/database/test_private_watch.py::test_chat_deletion_preserves_independent_revision_and_stop_fences tests/integration/database/test_private_watch.py::test_confirmation_rechecks_source_capacity_and_live_terms
.venv/bin/ruff check src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/home_gateway.py src/dante/modules/chat/facts.py tests/unit/modules/intelligence/test_evidence_groups.py && .venv/bin/mypy src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py src/dante/modules/intelligence/home_gateway.py src/dante/modules/chat/facts.py tests/unit/modules/intelligence/test_evidence_groups.py && .venv/bin/python ../../tooling/testing/verify_test_integrity.py
```

<a id="prove-h08-6"></a>

**H08 · limiti e destinazioni.** Dopo `e16c6634d` la [proiezione](../../../apps/backend/src/dante/modules/intelligence/application/context_composition.py) ricontrolla geometria dei gruppi, realtà rappresentata, ruolo, misure e capacità della configurazione. Il [gateway](../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) richiede ancora il catalogo qualificato al secondo tentativo. Risultato cumulativo di 115 test backend superati, inclusi quelli di [pressione e trasferimento](../../../apps/backend/tests/unit/modules/intelligence/test_consumer_projection.py), revoca e risposta tardiva. Fornitore simulato. Ruff e mypy superati sui venti file del passaggio precedente più `src/dante/modules/intelligence/home_gateway.py`. I casi che richiedono prove specifiche su risultati orfani, regole di altre destinazioni o riconciliazione dopo consegna restano aperti. Il comando eseguito da `apps/backend` comprende i casi backend del quinto intervento.

```bash
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/unit/modules/intelligence/test_gateway.py tests/integration/database/test_home_chat.py::test_dispatch_requires_current_scope_and_late_receipt_cannot_publish tests/integration/database/test_home_chat.py::test_shadow_balance_reconciles_legacy_and_late_receipt_without_resending tests/integration/database/test_home_chat.py::test_home_http_scope_and_telemetry_at_success_refusal_and_failure tests/integration/database/test_home_chat.py::test_metered_interpretation_cannot_approve_or_invent_and_is_available_across_owners
```

<a id="prove-h08"></a>

**H08 · prove mirate, quinto intervento.** Risultati sul candidato dopo `2e007f9c3`, prima del salvataggio del quinto intervento. [Casi e stato](#presentazione-home). La richiesta del proprietario di verificare questi comportamenti autorizza i test mirati. Nessun E2E, ambiente persistente, canale vocale o fornitore remoto. Le esecuzioni intermedie hanno rilevato una fonte di prova senza corso, un elenco di fasi incompleto nel controllo del catalogo, una risposta Web di esempio senza isolamento e un ramo sintetico privo di versione. Il controllo negativo conserva il rifiuto del ramo privo di versione.

- Backend dalla directory `apps/backend`, 93 passed su PostgreSQL temporaneo e unità. Le prove HTTP usano le vere rotte con identità sintetica. La versione delle migrazioni arriva a 222 solo nella base usa e getta.
- Web da `apps/web`, 52 passed in Vitest con DOM e trasporto controllato. Confermati i due versi del comando di isolamento, impostazione e pausa, ordine effettivo delle intestazioni e rifiuto di pagine incomplete. Nessuna evidenza su dispositivo fisico.
- Ruff e mypy sui venti file Python di lavoro, TypeScript Web ed ESLint sui cinque file Web interessati. Registro strutturale con 588 file censiti e scoperti, 478 UNREVIEWED globali. Nessuna qualifica complessiva.

```bash
# apps/backend
.venv/bin/python -m pytest -q --tb=short --no-cov tests/integration/database/test_personal_memory.py tests/integration/database/test_home_chat.py::test_home_presentation_proves_one_surface_without_approving_or_reading tests/integration/database/test_home_chat.py::test_home_clarification_resumes_only_the_two_active_branch_lists tests/integration/database/test_home_chat.py::test_live_day_and_confirmed_memory_across_private_branches tests/integration/database/test_database_current_catalog.py tests/integration/database/test_current_catalog.py tests/unit/modules/intelligence/test_consumer_projection.py tests/unit/modules/intelligence/test_choice_evidence.py tests/unit/modules/intelligence/test_evidence_groups.py tests/integration/database/test_home_chat.py::test_timeline_proposals_are_bound_to_live_session_branch_and_current_placement tests/integration/database/test_chat_retrieval.py tests/unit/modules/intelligence/test_turn_orchestration.py
.venv/bin/ruff check src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py
.venv/bin/mypy src/dante/modules/chat/actions.py src/dante/modules/chat/presentation.py src/dante/modules/chat/course_types.py src/dante/modules/chat/courses.py src/dante/modules/chat/service.py tests/integration/database/test_home_chat.py src/dante/platform/database/mappings/chat.py src/dante/platform/database/mappings/application_context.py src/dante/modules/memory/api.py src/dante/modules/memory/rules.py src/dante/modules/memory/owner.py src/dante/modules/chat/contracts.py src/dante/modules/chat/history.py tests/integration/database/test_personal_memory.py src/dante/modules/chat/summaries.py migrations/versions/20261223_222_chat_summaries.py src/dante/modules/intelligence/application/conversation.py src/dante/modules/chat/planner.py tests/unit/modules/intelligence/test_consumer_projection.py src/dante/modules/memory/evidence.py
.venv/bin/python ../../tooling/testing/verify_test_integrity.py
# apps/web
pnpm exec vitest run src/features/home/ui/ai-surface/chat-transport.test.ts src/features/access/ui/memory-settings.test.tsx && pnpm typecheck && pnpm exec eslint src/features/home/ui/ai-surface/chat-transport.test.ts src/features/home/ui/ai-surface/controls.tsx src/features/home/ui/ai-surface/markdown.tsx src/features/access/ui/memory-settings.tsx src/features/access/ui/memory-settings.test.tsx
```


**Ripresa B14 dopo la prima prova integrale.** Su `4728a8d87` verificare le due regressioni 503 prodotte dall’ordine inverso fra creazione Routine e checkpoint. Vincolare sia l’ingresso nativo sia quello ricorrente all’ordine della [protezione temporale](../../architecture/ai/43-low-level-design/protezione-temporale.md). Osservare la vera coda PostgreSQL e la disponibilità del lock della persona, poi commit e replay. In browser verificare separatamente indice Impostazioni con Memoria e Suggerimenti, conclusione del primo accesso prima della rotazione della sessione, ripartenza del database isolato e apertura dell’Inspector sul risultato ricorrente riconciliato. Sulla modifica locale di un Evento, verificare l’annullamento serializzabile dopo la scrittura degli obiettivi e l’unicità di effetto al rientro. Mantenere tutte le asserzioni. Esecuzione rinviata alla validazione finale per decisione del proprietario.

**Delta B14 prima del codice.** Base `05134888d35395d776ed442bbbcbaf190d37fd3c`. Riconciliare A–I e V31–V50 sul candidato completo. Prima della verifica integrale, mypy rileva cinque incompatibilità della risposta sintetica Gemini con `HttpResponse` e il controllo architetturale due dipendenze illegittime di Impostazioni dai tipi generati. Il precedente archivio browser `f3b89cb18` segnala inoltre una lettura Firefox senza cookie subito dopo la riautenticazione. Verificare la rotazione effettiva nella stessa sessione senza stampare il segreto. Verificare anche la mancata riattivazione da card, copia, prova tardiva o cambio di versione. Nessuna promozione, destinazione esterna o migrazione di un ambiente persistente.

**Delta B13 prima del codice.** Base `e8f1294422ad71f6be683a4f9b920ac764882392`. [G29](componenti.md#g29) richiede profili per verbo e versione, controllo del destinatario, ripresa durevole, rientri misti e prove separate per effetto. Il lettore B09 termina nella singola chiamata. Le porte modello e login restano separate. Verificare [AC17](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) con sostituti senza rete e PostgreSQL isolato, senza abilitare fornitori.

**Delta B12 · Home prima dell’intervento.** [Decisione per Orientation](../../frontend/home/temporal-experience-architecture.md). Per te con occasioni e curiosità, rotazione iniziale 10 secondi e frecce. In evidenza con proposte concrete. Scheda con rinvio, scarto e disattivazione tema. Controlli nelle impostazioni account. Prove sul browser con autorizzazioni distinte, contenuti sintetici, tastiera, preferenza di movimento e assenza di richiamo nella campanella.

**Delta B12 · separazione delle superfici.** Il proprietario destina [Per te](../../frontend/home/temporal-experience-architecture.md) ai suggerimenti informativi. Rimuovere l’esempio fisso. Distinguere le risposte richieste in chat, le notifiche richieste e le iniziative facoltative anche nell’API. Verificare che «Più tardi», «Scarta» e la disattivazione del tema non producano nuovi avvisi né modifichino l’agenda. «In evidenza» ospita le proposte concrete.

**Delta B12 prima del codice.** Base locale e remota `3488514558f4461b8a8337d89528858f8f0122bd`. Separare proposta facoltativa, causa e consumo dal deposito richiesto H05 e dalla ricevuta B11. Vincolare attenzione e rifiuto alla persona, riesaminare basi e tempo dopo ogni attesa. Prove attese in `test_attention_arbitration.py` e `test_private_suggestions.py` per raffica, doppia causa, arretrato, quiete, revoca durante calcolo e concorrenza PostgreSQL. Preservare i percorsi esistenti in `test_private_watch.py`, `test_occurrence_adoption.py` e `home-chat.spec.ts`. Nessuna autorizzazione implicita a interrompere.

**Delta B11 · superfici, prima della modifica.** Scelta del proprietario. Per la singola occorrenza collegare l’anteprima a due pulsanti in chat, «Confermo» e «No», con invio sospeso durante il salvataggio. «Fatto» è un esito in chat e richiede il commit. «Avvisami quando hai fatto» resta in chat. Solo una richiesta esplicita di notifica o alert attiva e2 nella campanella. Aggiornare regia, proiezione della cronologia, API e client generato, Home, Notifiche, traduzioni e prove PostgreSQL e browser. Provare ramo attivo, simulazione, rifiuto, messaggio finale, lettura individuale e separazione dal monitoraggio.

**Delta B11 prima del codice.** Base locale e remota pulita `4019a98114d8aba95baebfd23b5fcff0f0b90a2f`, branch `codex/phase-2-ai`. Aggiungere `temporal/course_plan.py` e `test_plan_verification.py`, estendere il verificatore settimanale e il controfattuale. Collegare l’adozione di una singola attività materializzata al comando Temporal componibile, con riscontro autonomo e seguito differito. Aggiornare lettori, guardie, Dictionary, mapping, migrazione in avanti, registro, `test_occurrence_adoption.py`, prove di regressione e documentazione del candidato. Verificare oc16, preparazione, ramo, versione, X fermo, modifica fuori fascia, sessioni, ritiro, atomicità ed e2 senza ripetere e1. Nessuna autorizzazione alla serie, integrazione remota o migrazione su dati reali. Estensioni delle superfici subordinate alla scelta del proprietario.

**Delta B10 prima del codice.** Base remota e locale pulita `55b0959ba2f77f36b23d07ba7852ada09ac115e4` su `codex/phase-2-ai`. G19 e G30. Aggiungere in `intelligence/application` i moduli `estimates.py`, `criteria.py`, `choices.py` e `adaptation_review.py`, in `temporal` il lettore `recording_evidence.py` e in `chat` il raccordo `adaptation.py`. Integrare `preferences.py` e `week.py`. Nuove prove `test_session_estimates.py`, `test_choice_evidence.py`, `test_alternative_order.py` e `test_adaptation_sources.py`, registro test e documentazione del candidato. Verificare regola esplicita, unione del tempo attivo, sessioni da verificare, denominatore, equivalenza, pagina mai vista, scelta obbligata o duplicata, rettifica, periodo dominante, sospensione e ritiro. Nessuna eliminazione di file, modifica dello schema o della UI, conservazione aggiuntiva, politica E2 reale, nuova azione o contatto.

**Delta B09 prima del codice.** Branch `codex/phase-2-ai`, base pulita `1b3ab899ebe6fef1f4818876a5432c4dba7d5ba3` verificata sul remoto. G09–11 e G29. Aggiungere indice testuale nativo, revisione 216, adattatore privato Search, gruppi di prova per bisogno e lettore paginato simulato. Aggiornare chat, selezione, mappatura, Dictionary, cataloghi, registro e documentazione del candidato. Provare isolamento di omonimi prima del ranking, rettifica ed esclusione prima del budget, acquisto seguito da vendita, pagine mancanti o cicliche, revoca prima della consegna e durante la costruzione concorrente dell’indice. Nessun nuovo controllo UI, sorgente remota reale, scrittura esterna, vettore, allegato o migrazione persistente.

**Delta B08 prima del codice.** Branch `codex/phase-2-ai`, base pulita `eea63aef588464ee972b0cb5cd160e20fb467049` allineata al remoto. G17–18 e G24. Creare `apps/backend/src/dante/modules/memory/`, migrazione `20261223_215_personal_memory.py`, mappature e Dictionary per ricevute e sostegni, prove `test_personal_memory.py` e `test_memory_rules.py`. Aggiornare Chat, contesto, bootstrap, mappature, test di catalogo e migrazione, registro test, client generato, documentazione 42–44 e accesso privato nel perimetro approvato. Nessuna cancellazione di file. Dimostrare parità con 205 su pausa nulla ed eredità, modifica per campo, sospensione distinta da assenza, rettifica con due tempi, replay dopo ritiro, concorrenza, perdita della fonte e blocco di copie obsolete. Escludere addestramento, nuove categorie senza policy, attivazione esterna e mutazioni degli ambienti persistenti.

**Delta B07 · centro Notifiche.** Da `a3a58f505` la superficie approvata è globale, accanto all’account. Una sola gestione in Notifiche, Monitoraggi e Cronologia. La chat lascia al centro la conferma e ogni controllo. Provare isolamento, perdita del turno prima e dopo la conferma, sessione valida, navigazione tra viste, tastiera e schermo stretto. Collegare il worker al ciclo del server senza generare autorità dal database. Verificare anche la sola consultazione senza autorità.

**Delta B07 prima del codice.** Su `ba6a1db87` collegare la lettura Temporal alle clausole H05, senza diritti di movimento né invio. Provare A–D su PostgreSQL, ammissione condizionale e replay, sette occasioni con un salto, termine esclusivo, nuova lettura dopo inserimento, revoca e perdita di fonte. Dimostrare V45 con due esecutori, entrambi gli ordini stop/card, consultazione e controllo dopo ritiro della chat. Separare riscontro storico, stato attuale e verifica della fascia. Senza superficie approvata, mandato indipendente, gestione e copertura valide resta disponibile solo la lettura. Nessuna apertura di epoche o arco fra regole.

**Delta B06 prima del codice.** Su `1eec4b140` applicare [C19-04](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-04) e [protocollo](../../architecture/ai/43-low-level-design/protezione-temporale.md). Formalizzare la copertura dei percorsi SQL e applicativi per persona. Alla 209 anche una persona senza impegni deve avere una radice. Provare isolamento, attesa su inserimento, conflitto a snapshot fisso, cambio di appartenenza, sessione a fascia immutata, eccezione da altro giorno, intervalli adiacenti e ora doppia. Interrompere il checkpoint tra generazione e politica e dimostrare la ripresa senza frazioni visibili né seconda connessione. Dimostrare lettura e convalida sotto protezione, distinguendo lacune, diniego e assenza. Nessuna modifica di interfaccia o attivazione degli avvisi.

**Delta B05 prima del codice.** Sul profilo privato H05 dimostrare epoca e busta server, causa, riserva, consumo unico, coda e presa con generazione, conclusione con prova atomica e rilettura B02. Due connessioni devono convergere sullo stesso effetto e contendersi l’ultimo posto senza doppio addebito. Su PostgreSQL isolato verificare arresto ai confini del commit, replay dopo perdita di risposta, esecutore obsoleto, revoca, terminale senza riscontro e ingresso offline dopo chiusura. Senza prova indipendente dopo restore, isolare e non riemettere. Verificare installazione pulita, upgrade da 202 e 206, Dictionary, mapping, ruoli e ACL. Nessun produttore automatico né invio remoto.

**Delta B04 prima del codice.** Togliere da Chat la composizione concreta. Provare la parità del profilo Home e zero chiamate su destinazione, autorizzazione, termine o capacità non idonei. Rifiutare contatori ambigui e doppie chiavi del trasporto. Misurare il massimo in nanodollari senza troncamento. Confrontare in sola lettura saldi e tentativi anche su storico senza dettagli e testo ritirato. Simulare contesa, limiti condivisi, cambio di periodo, timeout, doppia ricevuta e rettifica oltre soglia senza nuovi invii. La commutazione durevole resta a B05.

**Delta B03 prima del codice.** Una ripetizione già riconosciuta deve evitare la regia. Su turni sintetici IT/EN verificare la copertura dei frammenti, una clausola autonoma con seguito irrisolto, divieti, rettifica in anteprima, riferimento ordinale obsoleto e arresto dei cicli. La proposta del modello non conferma alcuna operazione. Provare il rifiuto di chiavi duplicate prima della mappa, troncamento e falsificazione delle fonti. Confrontare con P1 e comporre da prove sintetiche senza invio esterno né mutazione.

**Delta B02 prima del codice.** Una richiesta già salvata e uscita dalla pagina deve essere riletta per account, chat e request senza seconda ammissione. Il servizio non deve esporre testo, costi o un effetto dedotto. Provare due schede sulla stessa testa, variante, citazione ritirata, cambio identità, risposta tardiva, assenza della capacità e 422 temporale. Osservare il numero di invii nel browser e lo stato in PostgreSQL.

**Criteri per il completamento locale B01.** Prima di scrivere o riservare, una sessione revocata non deve neppure raggiungere il recupero tecnico. Conferma e correzione devono riferire il lavoro verificato. Una disponibilità va calcolata senza presentare titolo o riferimenti al consumatore. Cambiando versione, fonte, destinazione o attore la decisione precedente non vale più. Provare isolamento e rifiuto anche sul router HTTP e osservare le emissioni effettive di log, tracce e metriche su successo ed errore sintetico.

Le [evidenze di B00](riscontri-b00.md#r2) restano separate. Per ogni prova seguire [il protocollo](verifiche.md#ciclo) e lo [standard di progetto](../../development/testing-standard.md). Collegare il riferimento anche nelle righe interessate.

| Riferimento e blocco | Revisione 42–44 e ID coperti | Implementazione e versione eseguita | File e asserzione | Ambiente, comando e log ammesso | Esito, limiti e rientro |
|---|---|---|---|---|---|
| [Home · B01](#letture-b01) | f602a8008 · H15, H20, H23 parziali | d4ccaf605 + modifiche locali identificate sotto | [Regola](../../../apps/backend/tests/unit/modules/intelligence/test_private_read_policy.py) e [Chat](../../../apps/backend/tests/integration/database/test_home_chat.py) · ambito, revoca, isolamento | WSL, PostgreSQL isolato, sintesi sotto | PASS mirato · primo incremento |
| [Chiusura · B01](#esito-b01) | f602a8008 · H15, H20, H23 e invarianti H01–04 nel perimetro Home | `2d7f6c166` | Matrice sotto | PostgreSQL isolato, HTTP ASGI, telemetria in memoria | PASS locale · [seguito B02](#esito-b02) |
| [Chiusura · B02](#esito-b02) | f602a8008 · H05, H07, H08, H23 nel perimetro del turno | `67f791023` | Matrice sotto | PostgreSQL isolato, HTTP, client e tre browser | PASS locale · [seguito B03](#esito-b03) |
| [Chiusura · B03](#esito-b03) | f602a8008 · H06–08, R4, G06–09 e G27 nel perimetro locale | `51beb6996` | Matrice sotto | WSL, simulazioni senza trasporto e PostgreSQL isolato | PASS locale · [seguito B04](#esito-b04) |
| [Chiusura · B04](#esito-b04) | f602a8008 · H18, H21–22, R4, G08, G12–15, G26–27 e G30 nel perimetro locale | `216eda4b8` | Matrice sotto | WSL, trasporto sostituito e PostgreSQL isolato | PASS locale · [seguito B05](#esito-b05) |
| [Chiusura · B05](#esito-b05) | f602a8008 · H16, H19, H24, H26 e schema 207–208 | `25c20d319` | Matrice sotto | PostgreSQL isolato, sostituti per Temporal e autorità esterna | PASS locale · [seguito B06](#esito-b06) |
| [Chiusura · B06](#esito-b06) | f602a8008 · H13, H19 e C05-02, schema 209–211 | `ba95ee4db` | Matrice sotto | PostgreSQL isolato, nessun invio esterno | PASS locale · [seguito B07](#esito-b07) |
| [Verifica · B07](#esito-b07) | f602a8008 · H05, V45, revisioni 212–213 | `ab306c2ba` | Matrice sotto | PostgreSQL isolato, autorità di prova | Solo servizio, prova storica |
| [Chiusura · B07](#centro-notifiche) | H05, V45, revisione 214 | `14c65276d` e `bc5350ff5` | Matrice sotto | PostgreSQL isolato e tre browser | PASS locale · autorità sintetica |
| [Chiusura · B08](#esito-b08) | H09, H20, H24, R6, revisione 215 | `340ea05f2` | Matrice sotto | PostgreSQL isolato, riferimento sintetico e tre browser | PASS locale · preferenze confermate |
| [Chiusura · B09](#esito-b09) | H08, H10, H17 simulato, revisione 216 | `6547a5d4d` | Matrice sotto | PostgreSQL isolato, fonti simulate e tre browser | PASS locale · ricerca nel ramo |
| [Chiusura · B10](#esito-b10) | H11, H12, H25 | `b88558f5a` | Matrice sotto | PostgreSQL isolato, confronti sintetici, tre browser | PASS locale · misure e spareggio |
| [Chiusura · B11](#esito-b11) | H12, H13, H15, H16 · 217 | `1158ff8d9` | Matrice sotto | PostgreSQL isolato, CP-SAT e tre browser | PASS locale · conferma e seguito |
| [Chiusura · B12](#esito-b12) | H14, H15, H21, H23 · 218 | `a6ab7e2a5` | Matrice sotto | PostgreSQL isolato, fonti sintetiche, tre browser | PASS locale · suggerimenti e iniziativa |
| [Chiusura · B13](#esito-b13) | H17, H18, H20, H24 · 219 | `fd8bb2c6d` | Matrice sotto | PostgreSQL isolato, adattatore senza rete | PASS locale · confine delle integrazioni |
| [Chiusura · B14](#esito-b14) | f602a8008 · H01–26 · A–I · V31–50 | `28a39ae87` | [Matrice](verifiche.md#percorsi-b14) | Prove precedenti su `4728a8d87` | NOT_RUN sul codice consegnato · [limiti](copertura.md#limiti-b14) |

<a id="letture-b01"></a>

### B01 · Prima lettura Home · 22 dicembre 2026

[Operazioni e limiti](produttori.md#letture-b01) · [Componenti](componenti.md) · [Piano e uscite richieste](blocchi.md#piano-b01).

- **Regressione prima della correzione.** Da `apps/backend` con le nuove prove, `.venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_home_chat.py -k private_day_revocation`. Due fallimenti su tre. Il servizio invocava il lettore dopo il logout e restituiva la ricevuta al reinvio. Il rifiuto fra lettura e pubblicazione era già efficace.
- **Regola di lettura.** `test_private_read_policy.py` controlla le nove operazioni, la corrispondenza di account, sessione, soggetto e destinatario, la revisione, lo scopo, la destinazione e la scadenza esclusiva. La pubblicazione richiede la stessa richiesta autorizzata. Effetti e trasferimenti al modello restano esclusi.
- **Revoca.** `test_private_day_revocation_stops_use_at_next_boundary` revoca su una connessione separata. In tutti e tre i casi il servizio rifiuta con `chat.session` e 403. Il lettore parte solo nella variante con revoca dopo la lettura. Nessun nuovo turno persiste. Per la ricevuta è coperto anche il chiamante interno senza contesto.
- **Isolamento e diagnosi.** `test_private_day_isolates_identical_titles_and_logs_only_decisions` usa due persone, identici titolo e chiavi client, intervalli distinti. Finestra e ricerca restituiscono solo l’intervallo proprio. La finestra rifiuta una persona sostituita nel contesto. Gli eventi di ammissione e pubblicazione del controllo, formattati in JSON, escludono titolo, domanda e intervalli. Le chiamate alle funzioni API avvengono senza trasporto HTTP.
- **Esito finale.** WSL Ubuntu 24.04, ambiente virtuale backend, PostgreSQL temporaneo con dati sintetici. 366 prove superate in 98,31 s. Ruff, formattazione e mypy superati per i sei file. Nomi conformi per 560 file, 562 censiti su 562 rilevati dal controllo del registro, 480 indicati come `UNREVIEWED`. Output del terminale sintetizzato qui. Nessuna qualifica globale, prova con provider reale o dichiarazione di copertura percentuale.

Comando finale da radice in Bash e impronta dei sei file e del registro applicativo. SHA256 `334b17c2116378e1f66da297a3ae66ef2e95ff2d3478be994fb7ac6dd0120755` sul candidato locale.

```bash
python3 tooling/check-test-file-names.py && \
  python3 tooling/testing/verify_test_integrity.py && \
  cd apps/backend && \
  .venv/bin/ruff check src/dante/modules/chat/{access,api,service}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py && \
  .venv/bin/ruff format --check src/dante/modules/chat/{access,api,service}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py && \
  .venv/bin/mypy src/dante/modules/chat/{access,api,service}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py && \
  .venv/bin/python -m pytest -q --no-cov --tb=short tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py tests/test_observability_logging.py tests/test_observability_runtime.py tests/integration/database/test_home_chat.py
sha256sum src/dante/modules/chat/{access,api,service}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py ../../docs/development/test-case-registry.json | sha256sum
```

<a id="esito-b01"></a>

### B01 · Esito locale del 22 dicembre 2026

Il [piano](blocchi.md#piano-b01) richiede isolamento anche con etichette identiche, revoca efficace fra lettura e presentazione e assenza di testo privato in tracce e metriche. Tutte e tre le uscite sono osservate nel servizio Home. Il controllo finale riguarda la restituzione transazionale. La conferma che un browser abbia mostrato qualcosa richiede il percorso previsto da B02 e B05.

Candidato `2d7f6c166f7d452861d12eced042bb6deb22aa0f`, worktree pulito all’avvio. WSL Ubuntu 24.04, ambiente virtuale backend, PostgreSQL temporaneo con ruolo runtime, dati sintetici. Router FastAPI reale su ASGI con contesto autenticato fornito dal test. Trasporti remoti sostituiti localmente. Nessuna chiamata a pagamento. [Mappa](componenti.md) · [Facoltà e scrittori](produttori.md#letture-b01) · [Registro applicativo](../../development/test-case-registry.json).

| Prova proprietaria | Asserzioni osservate | Raccordo e limiti |
|---|---|---|
| [PostgreSQL Home](../../../apps/backend/tests/integration/database/test_home_chat.py) · `private_day` e `revoked_entry` | Stesso titolo, chiavi uguali e due orari distinti. Ogni account vede solo il proprio orario in risposta ed estratto. Revoca prima di contesto, recupero, lettura, pubblicazione o replay. Nessun nuovo turno dopo rifiuto. | G01–03 · AC20-01, 15. Il test di revoca usa anche una seconda connessione. |
| Stesso file · `home_http_scope` | Payload con persona estranea o portata aggiunta rifiutato con 422. Finestra, conferma e stop per chat altrui o inesistente restituiscono lo stesso 404 salvo ID di supporto. Identiche liste vuote e nessun dettaglio nella ricerca. | AC15-01, 04 e AC20-01–02, AC23-03. La prova inizia dopo l’autenticazione. |
| [Policy](../../../apps/backend/tests/unit/modules/intelligence/test_private_read_policy.py) e `availability_excludes` | Un divieto prevale. Nessuna pubblicazione con decisione scaduta, fonte cambiata o ritirata. La proiezione ridotta richiede un’altra decisione. Il consumatore degli intervalli riceve forma, inizio e fine. | AC20-03–04, V12. Intersezione di più restrizioni in unità. Sull’installato si usa il contesto personale. |
| `proposal_continuation`, `timeline_proposals`, `calendar_edits`, `metered_interpretation` e `live_day` | Il replay identico recupera il turno. Una busta diversa confligge. Una correzione cambia la revisione e richiede nuova conferma. Due conferme concorrenti applicano una volta. Simulazione, inversione, rami e rollback verificati. | G25 e G27 · AC15-02, 13, V35. L’attestazione locale del predecessore non crea un mandato durevole. |
| `dispatch_requires` e `loss_of_read_basis` | Cambio di versione o rotta e revoca prima della partenza danno zero invii. Una risposta tardiva resta contabilizzata senza testo pubblicato. Lo stop con sessione valida resta possibile dopo la perdita della base di lettura. | G14 · AC20-04, 11, 14–16, V48. Nessuna riattivazione autonoma. |
| `home_http_scope`, [middleware](../../../apps/backend/tests/test_observability_middleware.py) e [trasporto](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) | Ispezionati eventi JSON, span e metriche esportati in memoria con 200, 404, 422 e 500. Testo, ID personali e URL sintetici esclusi. Stato vendor rimosso, genitore tecnico valido preservato. Baggage isolato e ripristinato dopo la chiamata. Segnale ignoto ricondotto a una categoria chiusa. | G26 · AC20-19, AC23-08–10, 14. Esportatori di produzione e rapporti operativi fuori dal perimetro locale. |
| [Work](../../../apps/backend/tests/unit/modules/intelligence/test_work_contracts.py), [effetti](../../../apps/backend/tests/unit/modules/intelligence/test_effect_contracts.py), [pubblicazione](../../../apps/backend/tests/unit/modules/intelligence/test_publication_contracts.py), [uscita](../../../apps/backend/tests/unit/modules/intelligence/test_egress_contracts.py) | READ_ONLY e NO_EFFECT. Nessuna approvazione implicita. Diniego prevalente e blocco di risultati provvisori senza verifica. Un timeout dopo dispatch conserva la possibile esposizione. | R1. Restano le prove native e autonome nei rispettivi blocchi. |

**Regressioni e correzioni.** Prima della correzione `revoked_entry` raggiungeva il contesto e `availability_excludes` riceveva anche titolo, tipo e riferimento. La prova di conflitto ha poi individuato la chiamata a `placement` priva di proiezione esplicita. `wire_boundary` osservava baggage locale e `home_http_scope` ritrovava il marcatore privato nel `tracestate` dello span. Corretti anche i rilievi statici. Un primo comando di verifica concatenato si è interrotto per espansione errata degli argomenti Ruff in PowerShell. Di seguito la ripetizione con percorsi espliciti in Bash.

**PASS locale.** 394 prove superate in 136,00 secondi. Nomi conformi per 560 file, 562 censiti su 562 rilevati, 479 storici UNREVIEWED. Ruff, formattazione e mypy sui 18 file. Log locale ignorato da Git in `temp/b01-2d7f6c166-local.log`.

```bash
set -o pipefail; mkdir -p temp && \
  ( git rev-parse HEAD && \
  git status --porcelain && \
  python3 tooling/check-test-file-names.py && \
  python3 tooling/testing/verify_test_integrity.py && \
  cd apps/backend && \
  .venv/bin/ruff check src/dante/modules/chat/{access,api,service,ask,temporal_gateway,actions,preferences,origin,ledger,timeline_checks,diagnostics}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py tests/unit/modules/intelligence/test_home_dialogue.py src/dante/modules/intelligence/adapters/outbound/model/provider_http.py src/dante/platform/observability/middleware.py tests/test_observability_middleware.py && \
  .venv/bin/ruff format --check src/dante/modules/chat/{access,api,service,ask,temporal_gateway,actions,preferences,origin,ledger,timeline_checks,diagnostics}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py tests/unit/modules/intelligence/test_home_dialogue.py src/dante/modules/intelligence/adapters/outbound/model/provider_http.py src/dante/platform/observability/middleware.py tests/test_observability_middleware.py && \
  .venv/bin/mypy src/dante/modules/chat/{access,api,service,ask,temporal_gateway,actions,preferences,origin,ledger,timeline_checks,diagnostics}.py src/dante/modules/intelligence/application/private_read.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_private_read_policy.py tests/unit/modules/intelligence/test_home_dialogue.py src/dante/modules/intelligence/adapters/outbound/model/provider_http.py src/dante/platform/observability/middleware.py tests/test_observability_middleware.py && \
  .venv/bin/python -m pytest -q --no-cov --tb=short tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py tests/test_observability_*.py tests/integration/database/test_home_chat.py ) 2>&1 | tee temp/b01-2d7f6c166-local.log
```

**Dipendenze e rientro.** [B02](#esito-b02) riprende la ricevuta oltre pagina e i problemi del client. Restano da comporre le clausole e gli esiti multipli (AC15-04, 14 e AC23-01, 07), il divieto personale sul gateway generale (AC20-05), le viste delegate (AC23-04), la generazione autonoma e le prove native. V09–13 tornano con B08–10, V31–35 con B02–05 e B11, V47–50 con B05 e B11–14. Nessuna attivazione di questi percorsi. In mancanza di base mantenere esclusa la capacità dipendente, preservando stop ammesso, ricevute e saldi. Non tornare a un lettore privo di ricontrollo. NOT_RUN per gate globale, browser, provider reali, ripristino e rilascio.

<a id="esito-b02"></a>

## B02 · Contratto Home e recupero

**22 dicembre 2026 · PASS locale.** Candidato `67f79102362876084eb87e77489ec9165720ee79` sul ramo `codex/phase-2-ai`, pulito all’avvio. Specifiche [chat Home](../../architecture/ai/43-low-level-design/chat-home.md), [C05-04](../../architecture/ai/43-low-level-design/05-contratti.md#c05-04) e [scheda](blocchi.md#b02). R2 usa il [riscontro B00](riscontri-b00.md#r2) dopo confronto delle basi. Nessun cambiamento a revisioni 203–206, grant, Dictionary o mappature. R3 conserva i quattro POST. [Mappa](componenti.md) · [Lettori](produttori.md#letture-b02) · [Registro applicativo](../../development/test-case-registry.json).

| Prova proprietaria | Osservazione | Limite |
|---|---|---|
| [PostgreSQL e ASGI](../../../apps/backend/tests/integration/database/test_home_chat.py) · `turn_outcome`, `private_chat`, `history_pressure` | Dopo 20 turni successivi, stessa request in due chat dello stesso titolare, due ricevute distinte senza testo né costi. Testa, revisione, lettura, conteggio dei turni e addebiti invariati. Estraneo, assente, eliminato e profilo disabilitato danno 404 opaco. La rigenerazione della conferma lascia una sola attività. Solo la conferma applicata segnala Timeline e piano. | Ruolo runtime su PostgreSQL temporaneo. Dipendenza di contesto sostituita per ASGI. Accesso reale nel browser. |
| [Contratti](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) e [trasporto](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) | Proiezioni chiuse, parti uniche, intervalli, ammissione storica distinta da stato corrente, versione e identità, ramo riletto e rifiuto di riferimenti incoerenti. Problemi per codice e operazione. In assenza del profilo o con lettore indisponibile resta la finestra. | Parti sintetiche nei test. La storia restituisce `parts=[]` e non inferisce effetti dal testo. |
| [Home React](../../../apps/web/src/features/home/ui/home-page.test.tsx) · `private Home session` | Cambio di account prima della ricevuta. Ritirati i riferimenti precedenti, nessuna invalidazione Timeline tardiva, nessuna sostituzione della bozza successiva. | Risposta sospesa in jsdom. Il file storico resta UNREVIEWED per la qualifica generale. |
| [Home Playwright](../../../apps/web/e2e/auth/home-chat.spec.ts) · `Home chat keeps` | Sessione, CSRF, client e server reali. Due schede sulla stessa testa, 409 senza riscrittura, bozza conservata. Ricevuta persa, altri 20 turni nella seconda scheda, una sola richiesta di invio dalla prima, coppia opaca e riapertura del ramo. Verificati anche reload, cancellazione, IME, ancoraggio, rigenerazione e retry esplicito con la stessa chiave. | Ritiro della citazione e 422 temporale simulati nel trasporto. Nessun invio al ritiro e avviso generico localizzato per il termine. Snapshot pendenti e Markdown sintetici. |

**Regressioni osservate.** Prima della correzione, 9 verifiche del decoder fallite su 26. Nella prima esecuzione browser Firefox e WebKit perdevano l’ancora durante il ridimensionamento. Il lettore ora conserva la misura precedente fino alla riconciliazione del layout. Soglia invariata di 6 px. Su `5a3abb330` la prova di storia lunga ha mostrato che il rifiuto di qualsiasi ripetizione era troppo ampio. Client e servizio ammettono la ripetizione integrale senza altro contesto. Un frammento ripetuto con contesti diversi richiede nuova selezione.

**Esecuzione locale su WSL Ubuntu 24.04.** Dati sintetici, stack isolati, nessun servizio a pagamento. 368 prove backend in 188,39 secondi, 11 client API, 657 web Home e tre esecuzioni del percorso browser su Chromium, Firefox e WebKit. Nomi conformi per 560 file, 562 censiti su 562 rilevati, 479 storici UNREVIEWED. Ruff, mypy, generazione deterministica di 636 file, confini delle dipendenze, Prettier, ESLint e controlli TypeScript completati. Log locali in `temp/b02-67f791023-backend.log`, `temp/b02-67f791023-web.log` e `temp/dante-realstack-2026-12-22_20-13-04+0100-jq33789j/summary.json`. Comandi dalla radice con Node e pnpm del progetto disponibili nel PATH.

```bash
set -o pipefail
(python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py && cd apps/backend && .venv/bin/ruff check src/dante/modules/chat/{api,contracts,history,service,context}.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_home_dialogue.py --output-format concise && .venv/bin/ruff format --check src/dante/modules/chat/{api,contracts,history,service,context}.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_home_dialogue.py && .venv/bin/mypy src/dante/modules/chat/{api,contracts,history,service,context}.py tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_home_dialogue.py && .venv/bin/python -m pytest -q --no-cov --tb=short tests/unit/modules/intelligence tests/test_openapi_export.py tests/integration/database/test_home_chat.py tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py) 2>&1 | tee temp/b02-67f791023-backend.log
(pnpm generated:check && pnpm architecture:check && pnpm exec prettier --check apps/web/src/features/home/ui/ai-surface/{conversation.tsx,composer.tsx,remote.ts,reading.ts,thread.tsx,chat-transport.test.ts} apps/web/e2e/auth/home-chat.spec.ts apps/web/src/features/home/ui/home-page.test.tsx packages/api-client/src/index.ts && pnpm exec eslint apps/web/src/features/home/ui/ai-surface/{conversation.tsx,composer.tsx,remote.ts,reading.ts,thread.tsx,chat-transport.test.ts} apps/web/e2e/auth/home-chat.spec.ts apps/web/src/features/home/ui/home-page.test.tsx && pnpm --filter @dante/api-client lint && pnpm --filter @dante/api-client typecheck && pnpm --filter @dante/api-client test && pnpm --filter @dante/web typecheck && cd apps/web && pnpm exec vitest run src/features/home) 2>&1 | tee temp/b02-67f791023-web.log | tail -7
python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps"
```

**Rientro e dipendenze.** Il profilo del server annuncia `X-Dante-Chat-Outcome: 1` sulla finestra in LOCAL, DEV e UAT. Fuori profilo il servizio nega la lettura aggiuntiva. Una pagina priva del turno resta inconcludente. Nessun reinvio automatico. Resta esclusa la presentazione verificata in attesa di B05. V02 richiede la barriera durevole di epoca, V03 l’inventario indipendente, V04–05 la composizione delle clausole. Il seguito è documentato in [B03](#esito-b03). NOT_RUN per qualifica globale, provider a pagamento, ambienti distribuiti e rilascio.

<a id="esito-b03"></a>

## B03 · Regia e interpretazione senza effetti

**22 dicembre 2026 · PASS locale.** Candidato `51beb6996f1edb748280a998b674774fb7fc86ed` su `codex/phase-2-ai`, pulito all’avvio. Base documentale `f602a8008`. [Scheda B03](blocchi.md#b03) · [Regia](../../architecture/ai/43-low-level-design/06-regia.md) · [Casi](../../architecture/ai/43-low-level-design/06-07-accettazione.md) · [Cicli](cicli-automazioni.md#prove) · [Mappa](componenti.md) · [Registro applicativo](../../development/test-case-registry.json).

| Prova proprietaria | Osservazione | Limite |
|---|---|---|
| [Interpreti](../../../apps/backend/tests/unit/modules/intelligence/test_interpretation_contract.py) · AC06-05–08, AC07-01–08, V06–08 | Prima della correzione, 9 fallimenti su 14 casi di decodifica e tipi. Chiavi ripetute anche con escape, radici multiple, numeri fuori limite, tipo booleano, campi aggiunti, fonte inventata, ruoli scambiati e troncamento respinti. Rettifica a sola anteprima, seguito superato, durata di 70 minuti protetta rispetto a 60. | Candidati locali. Nessuna autorità, conferma o memoria acquisita dal modello. |
| [Regia](../../../apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py) · AC06-03–04, 09–12 | Confronto delle forme native IT/EN di lettura, proposta e simulazione. Esempi e riportati separati. Gruppo indivisibile, conflitto e ciclo bloccano i dipendenti. Due pagine plausibili, base cambiata o seconda opzione mai mostrata impediscono la scelta. La revisione invalida la sola chiusura coinvolta. | Riscontri di esposizione sintetici. Nessuna conferma ereditata. Presentazione effettiva da B05. |
| [Decisione fra regole](../../../apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py) · V31, V33–34, V38 | Profilo chiuso, cause non provate, storia incompleta, alias e rientro. Ramo B vietato e C ammesso nella sola configurazione di prova. Uguaglianza e primo eccesso per profondità, figli per padre, nodi, candidati, effetti, inferenze, tentativi, costo e token. Termine esclusivo. | [Conteggi](produttori.md#conteggi) di decisioni. Riserva, riavvio e concorrenza da B04–05. |
| [Composizione](../../../apps/backend/tests/unit/modules/intelligence/test_turn_results.py) · AC06-01–02, 05–06, AC07-10–15, V04–05 | Tre intervalli separati di 30 minuti non bastano. Finestra 15.30–16.15, condizione falsa anche senza termine, condizione ignota distinta. Doppioni, ordine inverso, scadenza, budget, conflitto e revoca. Ricevuta incerta, ammissione storica e stato fermo distinti. Una promessa richiede stato attivo verificato, frequenza, termine e pannello coerenti. | Esiti IT/EN da prove sintetiche, nessun accesso esterno. H05 operativo e consegna restano in B05–07. |
| [Home su PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) · `proposal_continuation_replay`, `metered_interpretation`, `turn_outcome` | Recupero senza ripetere il matching, conflitto sul contenuto cambiato, proposta e conferma distinte. Sui due input esclusi nessuna azione Timeline, data letta o tentativo di modello registrato. | Resta attivo il servizio nativo già autorizzato. Nessuna modifica a schema, API, browser o client. |

**Esecuzione locale.** WSL Ubuntu 24.04, Python 3.14.7, PostgreSQL isolato 18.6, dati sintetici. 433 prove in 131,31 secondi. Ruff, formattazione e mypy sui 18 file Python toccati. 563 nomi conformi, 565 file censiti su 565 rilevati, 479 storici UNREVIEWED. Log locale della sola revisione indicata, comandi dalla radice.

```bash
set -o pipefail
(python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py && cd apps/backend && .venv/bin/ruff check src/dante/modules/intelligence/contracts/{bounded_json,model_access}.py src/dante/modules/intelligence/application/{structured_output,timeline_intent,strategy}.py src/dante/modules/intelligence/application/{turn_graph,interpretation,interpretation_profiles,turn_policy,intent}.py src/dante/modules/chat/service.py src/dante/modules/intelligence/application/automation.py tests/unit/modules/intelligence/{test_turn_orchestration,test_interpretation_contract}.py tests/integration/database/test_home_chat.py src/dante/modules/intelligence/application/turn_results.py src/dante/modules/chat/projection.py tests/unit/modules/intelligence/test_turn_results.py && .venv/bin/ruff format --check src/dante/modules/intelligence/contracts/{bounded_json,model_access}.py src/dante/modules/intelligence/application/{structured_output,timeline_intent,strategy}.py src/dante/modules/intelligence/application/{turn_graph,interpretation,interpretation_profiles,turn_policy,intent}.py src/dante/modules/chat/service.py src/dante/modules/intelligence/application/automation.py tests/unit/modules/intelligence/{test_turn_orchestration,test_interpretation_contract}.py tests/integration/database/test_home_chat.py src/dante/modules/intelligence/application/turn_results.py src/dante/modules/chat/projection.py tests/unit/modules/intelligence/test_turn_results.py && .venv/bin/mypy src/dante/modules/intelligence/contracts/{bounded_json,model_access}.py src/dante/modules/intelligence/application/{structured_output,timeline_intent,strategy}.py src/dante/modules/intelligence/application/{turn_graph,interpretation,interpretation_profiles,turn_policy,intent}.py src/dante/modules/chat/service.py src/dante/modules/intelligence/application/automation.py tests/unit/modules/intelligence/{test_turn_orchestration,test_interpretation_contract}.py tests/integration/database/test_home_chat.py src/dante/modules/intelligence/application/turn_results.py src/dante/modules/chat/projection.py tests/unit/modules/intelligence/test_turn_results.py && .venv/bin/python -m pytest -q --no-cov --tb=short tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py tests/integration/database/test_home_chat.py) 2>&1 | tee temp/b03-51beb6996-local.log
```

**Rientro e dipendenze.** R4 verificato per il solo perimetro di B03. Prima di introdurre effetti si può tornare agli interpreti precedenti senza conversione di stato. Conservare il lettore delle ricevute e i rifiuti delle strutture ambigue. La [scheda B04](blocchi.md#b04) prosegue con gateway, esposizione economica e capacità. Nessun profilo nuovo abilitato verso fornitori o produttori automatici. NOT_RUN per qualifica globale, provider a pagamento, ambienti distribuiti e rilascio.

<a id="esito-b04"></a>

## B04 · Gateway, costo e capacità

**22 dicembre 2026 · PASS locale.** Candidato `216eda4b8e5b1d0a1d5ba7392fb617027dd36834` su `codex/phase-2-ai`, pulito all’avvio. Base documentale `f602a8008`. [Scheda B04](blocchi.md#b04) · [Gateway](../../architecture/ai/43-low-level-design/18-gateway.md) · [Capacità](../../architecture/ai/43-low-level-design/21-capacita.md) · [Risorse](../../architecture/ai/43-low-level-design/22-risorse.md) · [Cicli](cicli-automazioni.md#prove) · [Mappa](componenti.md) · [Registro applicativo](../../development/test-case-registry.json).

| Prova proprietaria | Osservazione | Limite |
|---|---|---|
| [Gateway](../../../apps/backend/tests/unit/modules/intelligence/test_gateway.py) · AC18-03–04, 10, 13 e AC22-06–10 | Prima delle correzioni passavano tre contatori non interi e un documento con chiavi duplicate. Un output misto con richiesta di funzione appariva riparabile. Ora i primi quattro casi falliscono in validazione e la funzione chiude la via con uso conservato. Cambio di destinatario, zona, configurazione, scadenza o profilo vincolato escluso. Massimi in nanodollari 3.264.000, 32.640.000, 65.280.000. Sol escluso dopo 35.000.000. | Home IT/EN opt-in, un solo protocollo qualificato per questo passaggio. Nessuna promozione dei binding di laboratorio. |
| [Dialogo](../../../apps/backend/src/dante/modules/intelligence/application/conversation.py) e [prove Intelligence](../../../apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) | Il controllo del JSON completo ha escluso due casi di storia densa prima di correggere la proiezione. Ora l’ingombro comprende la cornice e l’escaping già nella selezione del contesto. Parità locale con i controlli di configurazione, runtime, cancellazione e adattatori. | Vincoli e fatti necessari conservati. La capienza del modello remoto non è misurata. |
| [Home su PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) · AC18-08–09, AC22-14, 19, V37 e V40 | Due titolari, disponibilità comune 50.000.000, una sola riserva di 32.640.000. Revoca della zona remota con tetto aumentato, 0 tentativi e 0 residuo. Storico cancellato senza dettagli conservato a 175. Dopo timeout due consegne concorrenti della stessa ricevuta portano il debito da 32.640.000 a 6.364.800 una volta sola. Nessuna risposta ripubblicata. Prova discordante, esposizione ripristinata e via isolata. | [Lettore](../../../apps/backend/src/dante/modules/chat/balance.py) su una sola fotografia ordinata, senza domanda e risposta. Unica autorità PostgreSQL UAT. Recupero fra epoche e passaggio di titolarità in B05. |
| [Esposizione](../../../apps/backend/tests/unit/modules/intelligence/test_exposure.py) · AC22-03–05, 11–16, V23–24, V37 | Prima della correzione la revisione poteva abbandonare un ambito. Ora conserva ambiti e termine. Ultimo saldo, nodo o quota token contesi, passaggio di mese anche con nuova finestra insufficiente, giorno di 25 ore. Riserva, parziale, definitivo e rettifica incidono per 10, 10, 6, 11. Scostamento di 1 e sospensione mirata. Distinte rettifica incrementale, prova ripetuta, mancato invio, conflitto e differenza di fattura non attribuibile. | Simulazione atomica nel processo, senza facoltà di invocare un modello. Il passaggio di periodo sintetico e la doppia ricevuta PostgreSQL sono prove separate. |
| [Capacità](../../../apps/backend/tests/unit/modules/intelligence/test_capacity.py) · AC21-03–09, 11, 13, 16, AC22-17, V38 | Picco potenziale 90 su 80, 120 in aggiornamento. Seconda configurazione 34 e 50. Attesa 350 ms sugli 800 residui. Margini −15 e +40 secondi. Stop protetto e posti occupati fino a rilascio confermato. Un ramo idoneo impegna una sola volta le quote condivise. Ramo vietato, storia assente e limite superato non consumano chiamate. | Dati sintetici e valori del pool locale. Nessuna garanzia distribuita, misura di GPU o scelta di server. |
| [Misure](../../../apps/backend/src/dante/modules/intelligence/application/exposure.py) · AC21-20, AC22-20 | Una famiglia con due rifiuti e zero completamenti resta visibile senza costo unitario o percentile inventato. Nell’altra, due risultati qualificati e un errore su quattro tentativi danno un costo prudenziale da 4 a 7 nanodollari per risultato compreso il servizio locale. | Nessuna decisione commerciale o promozione di configurazione. |

**Esecuzione locale.** WSL Ubuntu 24.04, Python 3.14.7, PostgreSQL isolato 18.6, dati sintetici e trasporto sostituito. 486 prove superate in 133,23 secondi. Ruff, formattazione e mypy sui 18 file Python toccati. 566 nomi conformi, 568 file censiti su 568 rilevati, 479 storici UNREVIEWED. Log locale della sola revisione indicata, comandi dalla radice.

```bash
set -o pipefail
(python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py && cd apps/backend && .venv/bin/ruff check src/dante/modules/intelligence/{application/{attempts,gateway,exposure,capacity,conversation},contracts/model_access,adapters/outbound/model/{pricing,provider_http,home},home_gateway}.py src/dante/modules/chat/{service,planner,ledger,balance}.py tests/unit/modules/intelligence/{test_gateway,test_exposure,test_capacity}.py tests/integration/database/test_home_chat.py && .venv/bin/ruff format --check src/dante/modules/intelligence/{application/{attempts,gateway,exposure,capacity,conversation},contracts/model_access,adapters/outbound/model/{pricing,provider_http,home},home_gateway}.py src/dante/modules/chat/{service,planner,ledger,balance}.py tests/unit/modules/intelligence/{test_gateway,test_exposure,test_capacity}.py tests/integration/database/test_home_chat.py && .venv/bin/mypy src/dante/modules/intelligence/{application/{attempts,gateway,exposure,capacity,conversation},contracts/model_access,adapters/outbound/model/{pricing,provider_http,home},home_gateway}.py src/dante/modules/chat/{service,planner,ledger,balance}.py tests/unit/modules/intelligence/{test_gateway,test_exposure,test_capacity}.py tests/integration/database/test_home_chat.py && .venv/bin/python -m pytest -q --no-cov --tb=short tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py tests/test_uat_tunnel_config.py tests/integration/database/test_home_chat.py) 2>&1 | tee temp/b04-216eda4b8-local.log
```

**Rientro e dipendenze.** R4 verificato nel perimetro B04. Prima della commutazione si può arrestare il lettore affiancato e disabilitare il binding. Conservare decoder storici, riserve incerte e rettifiche. Dopo spese non rappresentabili dal formato precedente mantenere il riconciliatore capace di leggerle. Nessuna modifica di schema, API o interfaccia. [B05](blocchi.md#b05) dovrà dimostrare epoche, recupero, ricevute e consumo globale prima di attivare nuove emissioni o automazioni. NOT_RUN per fornitori reali, distribuzione su più nodi, qualifica globale e rilascio.

<a id="esito-b05"></a>

## B05 · Persistenza, esecutore e recupero

**22 dicembre 2026 · PASS locale.** Candidato `25c20d3196014cbb222062697c40fb6e611f252b` su `codex/phase-2-ai`, pulito all’avvio. Base documentale `f602a8008`. [Scheda B05](blocchi.md#b05) · [Proprietari](componenti.md) · [Cicli](produttori.md) · [Riferimento DB](../../database/README.md) · [Dictionary](../../database/dictionary/README.md#private-work) · [Registro dei test](../../development/test-case-registry.json).

### Confini verificati

| Fonte | Osservazione | Limite |
|---|---|---|
| [Migrazioni](../../../apps/backend/tests/integration/database/test_migrations.py) · [catalogo](../../../apps/backend/tests/integration/database/test_database_current_catalog.py) · [ACL](../../../apps/backend/tests/integration/database/test_current_catalog.py) | Installazione vuota, dati introdotti da 202 e 203, azione storica alla 206, aggiornamento ripetuto a 208. Nessun incarico dedotto dai turni. SQLAlchemy, vincoli e ACL riconciliati. | Topologia del candidato 262/5/280/111/543/471/664. Nessun aggiornamento delle basi persistenti. |
| [Transazioni private](../../../apps/backend/tests/integration/database/test_durable_work.py) · AC16-01, 07–08, 10, 14 e AC19-06 | Rollback prima del commit, ripetizioni concorrenti, recupero con la stessa chiave, ricezione B02 per titolare. Due consegne distinte collegano un solo vincitore. In gara sull’ultimo nodo o sull’ultima unità, una sola riserva. | Una famiglia privata con continuazioni locali. Il grafo inter-regola resta chiuso. |
| [Worker](../../../apps/backend/src/dante/modules/watches/worker.py) · [ricevute](../../../apps/backend/src/dante/modules/watches/receipts.py) | Un vincitore fra due prese. Rinnovo valido, vecchio riferimento respinto, nessun rinnovo dopo scadenza. La presa successiva conserva controllo e consumo. Due slot saltati, un solo controllo reale e prossima attivazione. Errore della card, rollback anche dello stato. Stop prima e dopo pubblicazione, revisione e ritiro della chat. | La prova di disponibilità e la sua protezione sono sostituti interni. Nessuna attestazione di presentazione sul dispositivo. |
| [Ripresa](../../../apps/backend/src/dante/modules/watches/recovery.py) · [barriere](../../architecture/ai/43-low-level-design/riapertura.md#registro) | Copia PostgreSQL tramite TEMPLATE prima di uno stop e una pubblicazione. Nella copia due incarichi apparentemente attivi. Perdita di autorità, lacuna di commit, revoca o uscita non coperta bloccano la presa. Isolamento persistente e riavvio del pool, zero nuove prese o card. Terminale senza prova e contatori incoerenti bloccano la ripresa. | La copia isolata verifica il comportamento sulla storia precedente. Registro fuori host, recupero WAL, obiettivi di ripristino e isolamento fisico dei nodi non qualificati. |
| [Rettifiche](../../../apps/backend/src/dante/modules/chat/billing.py) · [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) | Sul tentativo ignoto di un giorno precedente il parziale 3 mantiene 10, il definitivo 6 consegnato due volte conta una volta. Sostituzione a 11, scostamento di 1 e blocco della rotta. Incremento di 2 una volta sola. Predecessore errato, contenuto divergente e overflow respinti. Nessuna ripubblicazione. | Prove monetarie normalizzate in ingresso al proprietario contabile. Nessun accesso a servizi reali, nessuna autorità concorrente. |

### Esercizio e rientro

Le nuove relazioni usano la coppia account e self-person. Una transazione READ COMMITTED stabilizza l’epoca e l’autorità, poi serializza sulla radice e infine sulle verifiche. La prima chiave assente è protetta dal lock del titolare e dai vincoli unici. La causa riconsegnata non consuma un secondo esame. Due cause equivalenti ritrovano la stessa posizione. Il controllo è la voce durevole dovuta. La presa breve si conclude prima del calcolo. La verifica al rientro usa il tempo PostgreSQL dopo le attese. Cronologia e corrente restano separati. La lettura B02 non avvia il worker.

Il formato privato 1 richiede storia e generazione correnti. Nessuna attivazione automatica da migrazione, configurazione di chat o messaggio. In mancanza di prova indipendente tenere chiuso il percorso. Isolare la storia ripristinata prima di permettere connessioni operative. Le righe di epoca appartengono al controllo amministrativo. Il runtime non può riaprirle. Un nuovo esercizio richiede una nuova autorità esterna. Il registro email esistente conserva formato e responsabilità.

Prima della prima scrittura nuova si possono mantenere le espansioni inattive. In seguito fermare le nuove prese, conservare lettori, controllo e riconciliazione compatibili e correggere solo in avanti. Non degradare una ricevuta finanziaria a esito del dialogo. Restano esclusi l’invio automatico, il passaggio a un secondo titolare del budget e la produzione di avvisi reali. [B06](blocchi.md#b06) deve proteggere le fonti Temporal prima del collegamento B07.

### Evidenza riproducibile

WSL Ubuntu 24.04, Python 3.14.7, PostgreSQL 18.6 in tre cluster temporanei indipendenti. Nessuna credenziale operativa o chiamata a pagamento. Controlli di nome e registro superati, 567 nomi conformi, 569 file censiti su 569 rilevati, 479 storici UNREVIEWED. Ruff, formattazione e mypy su tutti i 27 file Python modificati. Convalida JSON Schema di scope e 11 schede interessate. Nel modello degli oggetti è ammesso esplicitamente lo stadio storico AI-1.3 già dichiarato da scope.

| Gruppo | Risultato locale sulla versione indicata | Log in temp |
|---|---|---|
| Registro, controlli statici e Dictionary | PASS | `b05-25c20d319-static.log` |
| Contratti, unità, recupero, catalogo, ACL e lavoro privato | PASS · 490 prove in 107,90 s | `b05-25c20d319-0.log` |
| Migrazioni | PASS · 29 prove in 74,53 s | `b05-25c20d319-1.log` |
| Home su PostgreSQL | PASS · 41 prove in 131,84 s | `b05-25c20d319-2.log` |

Totale 560 casi superati. Eseguire i comandi dalla radice con Bash, con la directory locale `temp` disponibile. I tre gruppi pytest sono disgiunti e possono essere riprodotti in sequenza.

```bash
set -o pipefail
git rev-parse HEAD; git status --short --branch; set -o pipefail; (python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py && cd apps/backend && .venv/bin/ruff check src/dante/modules/chat/{balance,ledger,billing}.py src/dante/platform/database/mappings/{__init__,billing,chat}.py migrations/versions/20261222_208_chat_charge_proof.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_durable_work.py src/dante/modules/watches/{__init__,authority,commands,queue,worker,receipts,recovery}.py src/dante/modules/chat/{history,api}.py src/dante/platform/database/mappings/watches.py migrations/versions/20261222_207_durable_work.py tests/test_database_dictionary_scope.py && .venv/bin/ruff format --check src/dante/modules/chat/{balance,ledger,billing}.py src/dante/platform/database/mappings/{__init__,billing,chat}.py migrations/versions/20261222_208_chat_charge_proof.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_durable_work.py src/dante/modules/watches/{__init__,authority,commands,queue,worker,receipts,recovery}.py src/dante/modules/chat/{history,api}.py src/dante/platform/database/mappings/watches.py migrations/versions/20261222_207_durable_work.py tests/test_database_dictionary_scope.py && .venv/bin/mypy src/dante/modules/chat/{balance,ledger,billing}.py src/dante/platform/database/mappings/{__init__,billing,chat}.py migrations/versions/20261222_208_chat_charge_proof.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_durable_work.py src/dante/modules/watches/{__init__,authority,commands,queue,worker,receipts,recovery}.py src/dante/modules/chat/{history,api}.py src/dante/platform/database/mappings/watches.py migrations/versions/20261222_207_durable_work.py tests/test_database_dictionary_scope.py && cd ../.. && cd docs/database/dictionary && python3 -c "from pathlib import Path; import json,jsonschema; load=lambda p: json.loads(Path(p).read_text()); files=[*Path(\"tables\").glob(\"watch_*.json\"),Path(\"tables/private_watch.json\"),Path(\"tables/chat_charge_proof.json\"),Path(\"tables/chat_attempt.json\"),Path(\"tables/chat_turn.json\"),Path(\"tables/chat_conversation.json\")]; schema=load(\"schema/object-v1.schema.json\"); print(len(files)); [jsonschema.Draft202012Validator(schema).validate(load(p)) for p in files]; jsonschema.Draft202012Validator(load(\"schema/scope-v1.schema.json\")).validate(load(\"scope.json\"))") 2>&1 | tee temp/b05-25c20d319-static.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/test_database_dictionary_scope.py tests/unit/modules/intelligence tests/unit/test_architecture_boundaries.py tests/unit/test_provider_transport_boundaries.py tests/unit/platform/recovery/test_suppression_ledger.py tests/test_uat_tunnel_config.py tests/integration/database/test_{durable_work,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog,recovery_email_reopen}.py) 2>&1 | tee temp/b05-25c20d319-0.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_migrations.py) 2>&1 | tee temp/b05-25c20d319-1.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_home_chat.py) 2>&1 | tee temp/b05-25c20d319-2.log
```

**Diagnosi precedenti.** Una prima query di controllo dei saldi restituiva due colonne anziché un confronto scalare. Tre prove di recupero hanno fallito prima della correzione. La prima verifica finanziaria scambiava il precedente fisico della catena con la prova necessaria a una rettifica. Il duplicato della ricevuta definitiva ora rilegge l’incidenza corrente. Sul candidato precedente `6675301fd`, un’invocazione con cartelle intercalate ha prodotto 84 errori in fase di preparazione delle fixture PostgreSQL (`b05-6675301fd-local.log`). Stessi casi raggruppati per cartella, 558 superati (`b05-6675301fd-grouped.log`). Quelle prove non entrano nel totale della versione indicata. NOT_RUN per gate globale, browser, provider reali, restore operativo fuori host e rilascio.

<a id="esito-b06"></a>

## B06 · Disponibilità e scrittori Temporal

**22 dicembre 2026 · PASS locale.** Candidato `ba95ee4dbe814e8c932d9f93ae98352389713a34` su `codex/phase-2-ai` pulito all’avvio. Base documentale `f602a8008`. [Scheda](blocchi.md#b06) · [Inventario e responsabilità](produttori.md#scrittori-b06) · [Riferimento DB](../../database/README.md) · [Registro dei test](../../development/test-case-registry.json).

### Risultati sul calendario personale

| Confine | Osservazione | Limite |
|---|---|---|
| [Migrazioni](../../../apps/backend/tests/integration/database/test_migrations.py), [catalogo e ACL](../../../apps/backend/tests/integration/database/test_current_catalog.py) | Installazione vuota, dati a 208, aggiornamento a 211 e rifiuto del downgrade a ogni revisione. Radice per persona già presente e per nuova persona. 264 tabelle, 5 viste, 281 routine, 222 trigger, 546 indici, 473 FK, 666 CHECK. | Solo PostgreSQL isolato. Prima dell’attivazione verificare installazioni, drenaggio e copertura dei percorsi storici. |
| [Decisione](../../../apps/backend/tests/integration/database/test_protected_availability.py) | Prima finestra, assenza dimostrata, errore di copertura e diniego senza dati. Il PID del lettore attende il commit di una creazione in fascia vuota. Rilettura aggiornata oppure errore di serializzazione. Ordine comune fra radici, trasferimento sotto rollback, cambio di appartenenza, epoca e indisponibilità di uno scrittore. | L’esito vale alla decisione protetta. La disponibilità non riserva la fascia per il futuro. |
| [Tempo](../../../apps/backend/tests/integration/temporal/test_schedule_forms_precision_dst.py) e [sessione](../../../apps/backend/tests/integration/temporal/test_session_runtime.py) | Intervalli semiaperti, occupazione dalla sera prima, margini fissi, estremi di zone diverse e ora ripetuta. L’avvio di sessione invalida la base a collocazione immutata. Il replay conserva la revisione. | Quando il dominio non qualifica una giornata intera come bloccante o libera, l’esito resta UNKNOWN. Conservate le restrizioni di Home. |
| [Checkpoint](../../../apps/backend/tests/integration/temporal/test_recurring_untimed_planned_session.py) e [ripresa](../../../apps/backend/src/dante/modules/temporal/availability_cycle.py) | Fallimento dopo generazione. Checkpoint rileggibile e barriera aperta, nessuna Activity parziale. Ripresa alla generazione 2, chiusura con la politica, vecchio passo respinto. Doppia richiesta con due sole connessioni. Eccezione dal giorno precedente riconosciuta per Occurrence. | Nessun timeout cancella la barriera. L’incertezza sospende l’intera lettura personale. Una sorgente eliminata o un’autorità cambiata richiedono riconciliazione prima del rientro. |
| [Necessità](../../../apps/backend/src/dante/modules/temporal/availability_necessity.py) | Una scelta su Y può lasciare X fermo. Due destinazioni lecite di X non ne rendono unica una. Senza soluzioni o a budget esaurito nessuna dichiarazione di necessità. Il ritiro di un altro impegno invalida la base. | Modello esatto solo per alternative finite autorizzate e durata conservata. Nessun movimento o consenso dedotto. Metodo, vincoli completi e adozione in B11. |
| [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) | Lettura dell’occupazione senza titolo, applicazione sotto isolamento esistente, proposta divenuta occupata e annullamento. | Sessione interattiva. Il collegamento con il mandato indipendente, il pannello e V45 appartiene a B07. |

### Limiti e rientro

Il primo profilo considera una risorsa personale, collocazioni precise e regole civili native. Verifica gli estremi in UTC, conserva i fusi e confronta la base completa. Controlla l’inventario dei 111 trigger tramite nome, eventi, modalità e argomenti. L’inventario o l’espansione oltre i limiti, una coordinata non dimostrata, regole non rappresentate o una collocazione ambigua non producono una risposta definitiva. Le serie coperte sono quelle di calendario con espansione verificabile. Nessuna estensione a capacità condivise, tempi di viaggio dipendenti dalla sequenza o stato remoto attuale.

La migrazione 209 inizializza sotto esclusione degli scrittori, la 210 corregge il ramo UPDATE e la 211 conserva la barriera per sorgente. Per rientrare disattivare prima il lettore forte, fermare le nuove prese, conservare le chiavi e completare o isolare i cicli. Riesaminare autorità, operazioni native precedenti, permessi, epoca e copertura prima di riaprire. Nessuna disattivazione delle regole native. Correzioni solo in avanti.

### Evidenza riproducibile

WSL Ubuntu 24.04, Python 3.14.7, PostgreSQL 18.6 in tre cluster temporanei. Registro 570/570, 479 storici UNREVIEWED, 568 nomi conformi. Ruff, formattazione e mypy su 26 file. JSON Schema su 113 schede e scope.

| Gruppo | Risultato | Log locale in temp |
|---|---|---|
| Controlli statici e Dictionary | PASS | `b06-ba95ee4db-static.log` |
| Migrazioni, catalogo, dominio, guardie e unità | PASS · 674 prove in 207,98 s | `b06-ba95ee4db-0.log` |
| Materializzazione, ricorrenze, sessioni e tempo | PASS · 61 prove in 190,13 s | `b06-ba95ee4db-1.log` |
| Home, pianificazione e scrittori nativi | PASS · 92 prove in 281,49 s | `b06-ba95ee4db-2.log` |

Totale 827 casi superati. Eseguire i comandi da Bash nella radice con la directory locale `temp` disponibile. I tre gruppi sono disgiunti e si possono ripetere in sequenza.

```bash
set -o pipefail
(git rev-parse HEAD; git status --short --branch; git diff --check 1eec4b140..HEAD && python3 tooling/check-test-file-names.py && python3 tooling/testing/verify_test_integrity.py && cd docs/database/dictionary && python3 -c "from pathlib import Path; import json,jsonschema; load=lambda p: json.loads(Path(p).read_text()); files=[p for p in Path(\"tables\").glob(\"*.json\") if \"invalidate_availability\" in p.read_text()]+[Path(\"tables/availability_guard.json\"),Path(\"routines/invalidate_availability.json\")]; print(len(files)); schema=load(\"schema/object-v1.schema.json\"); v=jsonschema.Draft202012Validator(schema); [v.validate(load(p)) for p in files];jsonschema.Draft202012Validator(load(\"schema/scope-v1.schema.json\")).validate(load(\"scope.json\"))" && cd ../../../apps/backend && .venv/bin/ruff check migrations/versions/20261222_209_availability.py src/dante/platform/database/mappings/{__init__,availability}.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py src/dante/modules/temporal/{availability_guard,recurring_series_edit,routine_occurrence_materialization}.py src/dante/modules/chat/actions.py migrations/versions/20261222_{210_availability_updates,211_availability_cycle}.py src/dante/modules/temporal/availability_cycle.py tests/integration/temporal/test_recurring_untimed_planned_session.py tests/integration/temporal/test_recurring_series_life_area.py src/dante/modules/temporal/{availability,availability_sources}.py tests/integration/database/test_protected_availability.py src/dante/modules/chat/{timeline_checks,temporal_gateway,calendar_changes}.py src/dante/modules/temporal/availability_necessity.py && .venv/bin/ruff format --check migrations/versions/20261222_209_availability.py src/dante/platform/database/mappings/{__init__,availability}.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py src/dante/modules/temporal/{availability_guard,recurring_series_edit,routine_occurrence_materialization}.py src/dante/modules/chat/actions.py migrations/versions/20261222_{210_availability_updates,211_availability_cycle}.py src/dante/modules/temporal/availability_cycle.py tests/integration/temporal/test_recurring_untimed_planned_session.py tests/integration/temporal/test_recurring_series_life_area.py src/dante/modules/temporal/{availability,availability_sources}.py tests/integration/database/test_protected_availability.py src/dante/modules/chat/{timeline_checks,temporal_gateway,calendar_changes}.py src/dante/modules/temporal/availability_necessity.py && .venv/bin/mypy migrations/versions/20261222_209_availability.py src/dante/platform/database/mappings/{__init__,availability}.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,migrations,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py src/dante/modules/temporal/{availability_guard,recurring_series_edit,routine_occurrence_materialization}.py src/dante/modules/chat/actions.py migrations/versions/20261222_{210_availability_updates,211_availability_cycle}.py src/dante/modules/temporal/availability_cycle.py tests/integration/temporal/test_recurring_untimed_planned_session.py tests/integration/temporal/test_recurring_series_life_area.py src/dante/modules/temporal/{availability,availability_sources}.py tests/integration/database/test_protected_availability.py src/dante/modules/chat/{timeline_checks,temporal_gateway,calendar_changes}.py src/dante/modules/temporal/availability_necessity.py) 2>&1 | tee temp/b06-ba95ee4db-static.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/test_database_dictionary_scope.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog,migrations}.py tests/integration/database/test_{duration_constraint_catalog_acl,movement_policy_catalog_acl,durable_work,protected_availability}.py tests/test_candidate_solver.py tests/unit/{temporal,modules/intelligence,test_architecture_boundaries.py,test_provider_transport_boundaries.py}) 2>&1 | tee temp/b06-ba95ee4db-0.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/temporal/test_{existing_activity_recurrence,recurring_untimed_planned_session,recurring_instance_edit_scope_boundary,temporal_hard_deletion,objective_verification_recurring,recurring_event_create,recurring_series_life_area,objective_recurring_instance_scope,recurring_series_bounded_event_acceptance,occurrence_checkpoint,schedule_forms_precision_dst,session_runtime,schedule_hard_constraint_guard}.py) 2>&1 | tee temp/b06-ba95ee4db-1.log
(cd apps/backend && .venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_home_chat.py tests/integration/temporal/test_{activity_constraint_atomic_authoring,activity_replan,atomic_recurring_source_authoring,governed_schedule_move,plan_admission,routine_event_recurrence_authoring,schedule_revision,schedule_unschedule_undo,session_recording_editor,temporal_constraint_application,occurrence_schedule}.py) 2>&1 | tee temp/b06-ba95ee4db-2.log
```

**Diagnosi precedenti.** Il controllo iniziale sulle finestre ha rilevato due nuovi trigger. Inventari esatti aggiornati. Cinque difformità storiche nelle schede interessate sono state normalizzate secondo lo schema vigente. Alla 209 PostgreSQL risolveva i campi del contesto anche su un aggiornamento della ricorrenza. Correzione in avanti alla 210. Il primo tentativo di riunire tutto il checkpoint contraddiceva la garanzia di replay ed era incompatibile con la sorgente storica 196. La 211 mantiene il checkpoint separato e rende atomici gli effetti di politica. La prova mensile usava il 21 dicembre 2026 già trascorso. Conservati terzi lunedì e offset su date future. La prima lettura confondeva revisione preferenze NULL e diniego. Applicato il valore iniziale zero definito dal Dictionary. L’attesa concorrente viene ora osservata sul PID preciso. La conferma Home conserva il rifiuto specifico di fascia occupata. Log intermedi `b06-schema.log`, `b06-joined.log`, `b06-joined210.log`, `b06-joined211.log`, `b06-read.log`, `b06-read2.log` e `b06-home.log` esclusi dal totale. NOT_RUN per gate globale, browser, provider reali, restore operativo e distribuzione.

<a id="esito-b07"></a>

## B07 · Prima verifica del servizio privato

Fotografia storica del 22 dicembre. Per la decisione e lo stato correnti vedere [Notifiche globali](#centro-notifiche).

**22 dicembre 2026 · IN PROGRESS.** Candidato `ab306c2ba7441e0d5b7a747d1f11e29361da5f02` pulito all’avvio, branch `codex/phase-2-ai`. [Base 44](blocchi.md#b07) · [Origine e diritti](produttori.md#privato-b07) · [Specifiche](../../architecture/ai/43-low-level-design/05-accettazione.md) · [Database](../../database/README.md).

### Risultati e confini

- Su PostgreSQL 18.6 temporaneo, [Home](../../../apps/backend/src/dante/modules/chat/availability.py) conserva la lettura storica separata dal mandato. In B e D riconosce 15.30–16.15. Su A con pannello chiuso espone assenza e rifiuto. Un dato incompleto sospende la conclusione.
- [Prova di servizio](../../../apps/backend/tests/integration/database/test_private_watch.py) con autorità indipendente e orologio sintetici. Il 14 gennaio 2027 a Roma dalle 12.15 alle 13.45 risultano sette scadenze. Il salto delle 12.45 lascia sei osservazioni valide. Alle 14 scadenza senza card. Dopo una presa persa alle 12.15 la ripresa alle 13.07 registra tre occasioni saltate e prepara le 13.15.
- V45 esercita la presa concorrente e l’inserimento B → C. La generazione superata perde, il vincitore registra una sola card. La radice Temporal non cambia nella gara. Stop vincente, revoca, fonte rimossa e termine raggiunto impediscono la pubblicazione. Due lettori vedono lo stesso identificatore storico e una nuova verifica può trovare la fascia occupata. Lettori interni distinti da due browser sulla superficie.
- La rimozione della chat elimina la ricevuta di lettura. Il servizio continua a elencare, rivedere e fermare l’incarico. Un altro account non distingue un riferimento valido da uno sconosciuto. La chiusura della sessione interattiva impedisce l’accesso al pannello, mentre il processo autonomo riparte sul mandato valido.

### Riproduzione

WSL Ubuntu 24.04, virtualenv del backend e PostgreSQL isolato. Nessuna credenziale persistente o chiamata a provider. Log locali sotto `temp/b07-ab306c2ba-`. Il suffisso identifica il gruppo.

```bash
python3 tooling/check-test-file-names.py
python3 tooling/testing/verify_test_integrity.py
cd apps/backend
python_files=(src/dante/modules/watches/{worker,commands,availability}.py src/dante/modules/temporal/availability.py src/dante/platform/database/mappings/watches.py migrations/versions/20261222_213*.py src/dante/modules/watches/panel.py tests/integration/database/{watch_support,test_private_watch,test_durable_work,test_migrations}.py src/dante/modules/chat/{availability,history,service,projection}.py src/dante/modules/intelligence/application/turn_{results,policy}.py src/dante/platform/database/mappings/chat.py migrations/versions/20261222_212*.py tests/unit/modules/intelligence/test_turn_orchestration.py tests/integration/database/test_{absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py)
.venv/bin/ruff format --check "${python_files[@]}"
.venv/bin/ruff check "${python_files[@]}"
MYPYPATH=src .venv/bin/mypy "${python_files[@]}"
.venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py
.venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_{private_watch,durable_work,protected_availability}.py tests/unit/modules/intelligence/test_{turn_orchestration,turn_results,interpretation_contract}.py
.venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_home_chat.py tests/integration/temporal/test_schedule_reminder.py
cd ../..
pnpm exec prettier --check apps/web/e2e/auth/home-chat.spec.ts && pnpm exec eslint apps/web/e2e/auth/home-chat.spec.ts && pnpm architecture:check && pnpm --filter @dante/web typecheck
python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps"
```

| Gruppo | Risultato sulla versione indicata |
|---|---|
| Nomi e integrità | PASS · 569 nomi, 571 file registrati e scoperti, 479 UNREVIEWED |
| `quality.log` | PASS · 26 file Python, formato ed ESLint della prova browser, architettura e tipi Web |
| `database.log` | PASS · 48 tra migrazioni, catalogo, ACL e Dictionary |
| `watch.log` | PASS · 116 tra regia, interpretazione, esiti, incarichi, Temporal e controllo indipendente |
| `home.log` | PASS · 42 tra Home e promemoria Temporal |
| `browser.log` | PASS · una prova Home con server e DB reali per ciascuno tra Chromium, Firefox e WebKit. Include refresh della fascia e mancata attivazione. Report `temp/dante-realstack-2026-12-22_23-15-07+0100-1_b8w6qw/summary.json` |

**Diagnosi.** Prima della versione indicata, il controllo del downgrade attendeva ancora il messaggio del predecessore. Preservata la verifica per ogni revisione. Corretto il collegamento dell’orologio di prova e specificata la causa del logout richiesta dal vincolo di sessione. Log `b07-schema.log`, `b07-reads.log` e `b07-edges.log` esclusi dai conteggi. Sul precedente `bb4922b07` mancava inizialmente uv nel PATH. Alla ripresa, Chromium e WebKit hanno evidenziato un confronto fra innerText e textContent nella prova del refresh. Firefox si è fermato sul posizionamento durante il layout iniziale. La prova ora confronta innerText e attende font e layout prima dello scorrimento. Log precedenti `b07-bb4922b07-browser.log` e `b07-bb4922b07-retry-browser.log` esclusi. Ambiente con uv locale e Node 24.19.0.

**Limiti della sola esecuzione del 22 dicembre.** NOT_RUN per pannello utente, attivazione operativa con autorità esterna, prove di rilascio, provider e gate completo. In questa esecuzione i 15 minuti erano una fixture. L’attuale decisione di prodotto è in [Notifiche](../../frontend/app-shell/notifications.md). Il servizio non assegna epoche. Durante un ritiro sospendere separatamente nuove richieste, osservazioni ed esposizioni. Mantenere leggibili ricevute e stop. Drenare i vecchi client di cancellazione prima di scrivere ricevute 212. Correggere in avanti.

<a id="centro-notifiche"></a>

## B07 · Notifiche globali e monitoraggi del calendario

**23 dicembre 2026 · VERIFIED nel perimetro locale di [uscita B07](blocchi.md#b07).** Base iniziale `a3a58f505`. [Servizio e contratto generato](https://github.com/MattiaRubino/dante/commit/14c65276d) · [Candidato web e prove](https://github.com/MattiaRubino/dante/commit/bc5350ff5e4a9d3b213742a3988b3c448c6a7b0a). Le esecuzioni hanno riguardato i file di lavoro poi registrati in questi commit, sul branch `codex/phase-2-ai`. Il secondo non modifica il backend né il client. La documentazione successiva aggiorna il contratto di prodotto, la tracciabilità e il riferimento alla prova nel Dictionary. Il precedente [riscontro del servizio](#esito-b07) è storico.

**Decisione.** [Notifiche della barra globale](../../frontend/app-shell/notifications.md) governa conferma, frequenza, apertura e gestione. È la superficie privata di H05. [Home](../../frontend/home/chat.md) presenta la lettura iniziale. Il [servizio](../../../apps/backend/src/dante/modules/watches/api.py) costruisce il mandato dai termini server dopo conferma esplicita. Il [runtime](../../../apps/backend/src/dante/modules/watches/runtime.py) accetta esclusivamente autorizzazioni indipendenti in ambienti abilitati. La revisione 214 separa la prima apertura dalla prova immutabile di pubblicazione.

### Riscontri distinti

- [PostgreSQL e incarichi](../../../apps/backend/tests/integration/database/test_private_watch.py) · Griglia prima delle 14, sette occasioni e una lacuna. Stop prima e dopo pubblicazione, perdita della fonte, esclusione delle prese scadute e controllo manuale senza mutare l’avviso. Una sola scheda o nessuna, senza spostare appuntamenti. Il lettore rifiuta riferimenti estranei e schede non esponibili. Due aperture concorrenti conservano lo stesso primo istante. Il worker indisponibile impedisce nuove offerte. Il titolare può ancora fermare il mandato con autorità valida.
- [Browser reali](../../../apps/web/e2e/auth/home-chat.spec.ts) · Una [fixture isolata](../../../tooling/run-access-auth-stack.py) fornisce tre identità abilitate e un incarico preesistente con controllo dovuto per ciascuna. Il worker legge Temporal e pubblica senza scheda precostituita. Due sessioni dello stesso account osservano una scheda e una sola apertura persistita. Centro, cronologia e reload conservano il contatore. Nuova verifica distinta dalla scheda.
- Nello stesso percorso la chat crea un’occupazione sintetica di preparazione. Una domanda successiva genera la proposta. Prima di confermare la persona vede frequenza e termine. Dopo una risposta T1 persa, la lista restituisce un solo monitoraggio. Modifica alle 13, Escape, cancellazione della conversazione, accesso da Oggi a 375 px, interruzione e rilettura in Cronologia. Lo scenario Home preesistente mantiene la lettura senza nuova attivazione. La griglia con orologio controllato e il percorso browser sono prove diverse.

### Esecuzione mirata

WSL Ubuntu 24.04, PostgreSQL temporaneo, Node 24.19.0 e virtualenv del backend. Log locali sotto `temp/notifications-`. Per i primi tre gruppi eseguire da `apps/backend` con `.venv/bin/python -m pytest -q --no-cov --tb=short` e gli argomenti indicati.

| Log | Argomenti o comando | Risultato |
|---|---|---|
| watch | `tests/integration/database/test_{private_watch,durable_work,protected_availability}.py tests/unit/modules/intelligence/test_{turn_orchestration,turn_results,interpretation_contract}.py` | 118 superati |
| catalog | `tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py` | 49 superati |
| chat | `tests/integration/database/test_home_chat.py tests/integration/temporal/test_schedule_reminder.py` | 42 superati |
| api | `pnpm api:generate` e controllo TypeScript del client | generazione e compilazione completate |
| vitest | `pnpm --filter @dante/i18n test` e da `apps/web` `pnpm exec vitest run src/app-shell` | 6 e 7 superati |
| architecture, check-web, lint | `pnpm --filter @dante/web typecheck`, `pnpm architecture:check` ed ESLint sui file TypeScript modificati | completati, nessuna violazione di dipendenza |
| browser | `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps\|Global notifications"` | 6 su 6, Chromium, Firefox e WebKit. `temp/dante-realstack-2026-12-23_09-35-13+0100-i5f33__h/summary.json` |

Ruff e mypy sui 19 file Python backend modificati, Ruff sul supporto browser. `python3 tooling/check-test-file-names.py` e `python3 tooling/testing/verify_test_integrity.py` completati con 571 file registrati e rilevati. Le 479 revisioni pendenti nel registro non equivalgono a verifiche di comportamento. Esclusi dai conteggi il primo giro con due aspettative sulla vecchia dicitura, le correzioni di tipi, lint e selettore del pulsante account e le prove esplorative Chromium. I messaggi di jsdom su `scrollTo` non misurano il layout.

**Limiti e rientro.** NOT_RUN per distribuzione, autorità di esercizio, provider, guasto di rete sul commit T3, gate generale e ricomposizione B14. Le righe H05 ancora parziali restano aperte per chiarimenti puntuali, capacità e prove di guasto. Le capacità di contatto autonomo B12 e gli aggiornamenti di preferenze B08 rimangono esclusi. In assenza di autorità valida mantenere chiuse le nuove ammissioni. Per un ritiro sospendere separatamente nuove ammissioni, osservazioni ed esposizioni, preservare le ricevute e lo stop autorizzato. Correggere in avanti. Seguito in [B08](#esito-b08).

<a id="esito-b08"></a>

## B08 · Memoria personale e ritiro

**23 dicembre 2026 · VERIFIED per le [uscite locali B08](blocchi.md#b08).** Base `eea63aef5`. [Migrazione, regole e contratto](https://github.com/MattiaRubino/dante/commit/58c9a6d36) · [Gestione privata](https://github.com/MattiaRubino/dante/commit/b6b43766b) · [Candidato verificato](https://github.com/MattiaRubino/dante/commit/340ea05f2d40c4edff2daea67a8c2c54ee091377). Branch `codex/phase-2-ai` pulito, allineato al remoto all’avvio delle serie finali. I risultati riguardano il codice di quel commit. La registrazione successiva aggiorna solo documenti.

**Decisione approvata.** [Account → Impostazioni → Memoria](../../frontend/app-shell/memory.md) e chat condividono la regola per campo. Correzione esplicita, riepilogo e conferma per ogni cancellazione. Nessuna seconda anteprima delle memorie nell’assistente. [Responsabilità e rientro](produttori.md#memoria-b08).

| Confine | Osservazione sul candidato | Prova |
|---|---|---|
| R6, G24 | 214 popolata → 215, pausa e revisione nulle, 45 minuti di sera, mattino senza durata, confronto di valori, intervalli e revisioni, zero fonti inventate. Vecchia cancellazione per livello respinta. | [Migrazione](../../../apps/backend/tests/integration/database/test_migrations.py), cataloghi e Dictionary, 56 prove riuscite. |
| G17 | Durata e fascia indipendenti, sospensione senza ripiego, ritiro separato di base ed eccezione, orario civile, rettifica conosciuta dopo la decorrenza. Due scrittori sulla stessa revisione producono un solo effetto. Rollback, collisione e riinvio dopo oblio. | [Unità](../../../apps/backend/tests/unit/modules/intelligence/test_memory_rules.py) e [PostgreSQL](../../../apps/backend/tests/integration/database/test_personal_memory.py), 23 prove riuscite complessive G17–18. |
| G18 | Ritiro della sola fonte, copia dipendente e secondo sostegno indipendente. L’altra dichiarazione conferma 45 minuti ma non la fascia diversa. Ricostruzione negata per prova assente, superata, estranea, PREPARED o reimportazione del vecchio valore su intestazione corrente. Inventario di 101 attività e ritiro fra pagine. | Stesse prove G17–18. La reimportazione usa una transazione isolata annullata. |
| Confine Home | Salvataggio, ispezione tra chat, cambio di idea, annullamento della cancellazione, conferma e rifiuto della proposta superata. Regressioni su contesto e incarico privato. | [Chat](../../../apps/backend/tests/integration/database/test_home_chat.py), [monitoraggi](../../../apps/backend/tests/integration/database/test_private_watch.py), dialogo e contratti di contesto, 155 prove riuscite. |
| Web | 45 → 30 dalle impostazioni → 25 dalla chat, sera invariata. Eliminazione chat, ricarica, origine non disponibile, sospensione e ripresa, annullamento, rimozione e oblio completo. | [Home](../../../apps/web/e2e/auth/home-chat.spec.ts) e [account](../../../apps/web/e2e/auth/access-auth.spec.ts), 4 casi per browser su Chromium, Firefox e WebKit. 12 riusciti, zero saltati. |

**Riproduzione.** Da `apps/backend` usare `.venv/bin/python -m pytest -q --no-cov --tb=short` con ciascuna selezione Bash seguente. PostgreSQL isolato, nessun accesso ai dati persistenti.

```text
tests/integration/database/test_personal_memory.py tests/unit/modules/intelligence/test_memory_rules.py
tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/test_database_dictionary_scope.py
tests/integration/database/test_{home_chat,private_watch}.py tests/unit/modules/intelligence/test_{home_dialogue,context_contracts}.py
```

Dalla radice `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps|Global notifications|Personal memory|signs in through real HTTPS"`. Riscontro locale `temp/dante-realstack-2026-12-23_10-09-56+0100-s9qut_oy/summary.json`. Log locali `temp/memory-{rules,catalog,dialogue,web,browser}-final.log`. I file temporanei restano fuori da Git.

**Verifiche complementari.** Ruff formato, lint e mypy su 22 file backend, Ruff sul bootstrap E2E. `pnpm api:generate` ha rigenerato il client e ritirato il modello di cursore sostituito dal token opaco. Typecheck di Web e API client, lint dei file TypeScript interessati e `pnpm architecture:check` riusciti. `pnpm --filter @dante/i18n test` 6 casi e `pnpm exec vitest run src/features/access src/app-shell` da `apps/web` 65 casi riusciti. Gli avvisi jsdom su `scrollTo` non misurano il layout. Nomi dei test e integrità del registro verificati, 573 voci e 479 revisioni pendenti. Nessuna attribuzione di copertura dal solo registro.

**Diagnosi.** Esclusi dai conteggi i tentativi precedenti. Il primo blocco SQL richiedeva privilegi indebiti. Ora si usa la protezione Temporal esistente. Corrette anche la traduzione di Salva, la separazione fra UI e trasporto e l’attribuzione circolare della fonte. Il controllo finale richiede un atto di conferma sul valore corrispondente. Una copia da sola non è un’adozione.

**Limiti.** CONDITIONAL per altre famiglie H09 prive di politica e ritiro dimostrati. Acquisizione automatica, deduzioni, stime e riuso da fonti esterne restano esclusi. La rettifica retroattiva è provata sul contratto del proprietario, senza interpretare date arbitrarie nel dialogo. NOT_RUN per distribuzione, migrazione online per lotti, custodia indipendente reale, ripristino infrastrutturale, cancellazione presso fornitori, accettazione generale e ricomposizione B14. Isolare i ripristini, verificare la prova indipendente prima di riaprire, mantenere il lettore 215 e correggere solo in avanti. Seguito in [B09](#esito-b09).

<a id="esito-b09"></a>

## B09 · Ricerca e contesto integrati

**23 dicembre 2026 · VERIFIED per le [uscite locali B09](blocchi.md#b09).** Base `1b3ab899e` sul branch `codex/phase-2-ai`. [Lettore e indice 216](https://github.com/MattiaRubino/dante/commit/b452d8a7e8b1de0e1012614bd3d9632a360cafa4) · [Candidato verificato](https://github.com/MattiaRubino/dante/commit/6547a5d4d73947b536e3f90f7af9918eb19ef256) · [Responsabilità e rientro](produttori.md#ricerca-b09). Serie finali avviate dal candidato pulito dopo il push. La registrazione successiva aggiorna solo documenti.

| Confine | Osservazione | Prova |
|---|---|---|
| G09 e G10 | Ricerca nel ramo ammesso, omonimi fra titolari, conversazioni e rami. B2-17 distinto da B2-71. Una vendita lontana sopravvive alla selezione. Una rettifica fuori dai risultati invalida il piano. Archivio chiuso al lettore. | [Ramo e piano](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) |
| G09 | Cronologie da 100 a 50.000 messaggi. Esclusione del ramo parallelo. Ritiro prima dell’invio o durante la risposta. La proiezione deve restare valida fino alla pubblicazione. | [test_history_pressure e test_context_source_rechecked_before_exposure_and_publication](../../../apps/backend/tests/integration/database/test_home_chat.py) |
| G09 e G11 | Negazione in fondo a una risposta. Finestra stretta con chiarimento e finestra larga con testo intero. Fatti sintetici a due date per distinguere acquisto e possesso. Conflitto, ciclo e dipendenza mancante bloccano la conclusione interessata. | [Gruppi](../../../apps/backend/tests/unit/modules/intelligence/test_evidence_groups.py) |
| G11 e catalogo | 215 popolata → 216. Scrittura concorrente trattenuta durante `REINDEX INDEX CONCURRENTLY`. Verificati cambio di OID, flag, uso effettivo del GIN con scansione sequenziale scoraggiata, ritiro e correzione. | [Cambio di generazione](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) · [Migrazioni](../../../apps/backend/tests/integration/database/test_migrations.py) |
| G29 | In simulazione una pagina mancante, ciclo, timeout, variazione di filtri o revoca scartano la lettura. Una pagina vuota con continuazione va seguita. Verificati origine per elemento e ritiro con eventi fuori ordine. | [Lettore](../../../apps/backend/src/dante/modules/intelligence/application/source_pages.py) · [Casi](../../../apps/backend/tests/unit/modules/intelligence/test_evidence_groups.py) |

**Serie riproducibili.** WSL Ubuntu 24.04, PostgreSQL isolato, trasporti sintetici. Per le prime tre righe da `apps/backend` usare `.venv/bin/python -m pytest -q --no-cov --tb=short` seguito dagli argomenti indicati. Log locali `temp/retrieval-{unit,catalog,home,browser}-final.log`.

| Serie | Argomenti o comando | Risultato |
|---|---|---|
| unit | `tests/unit/modules/intelligence/test_{home_dialogue,context_contracts,retrieval,reference_resolution,semantic_query,dialogue_lab,evidence_groups}.py tests/unit/modules/search/test_application.py` | 171 superati |
| catalog | `tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_chat_retrieval.py tests/test_database_dictionary_scope.py` | 59 superati |
| home | `tests/integration/database/test_home_chat.py tests/integration/database/test_personal_memory.py tests/integration/database/test_private_watch.py` | 67 superati |
| browser | Dalla radice `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps\|Personal memory\|Global notifications"` | 9 superati, 3 per browser su Chromium, Firefox e WebKit |

Riscontro browser locale `temp/dante-realstack-2026-12-23_10-35-32+0100-2x76f5ap/summary.json`.

**Controlli complementari.** Formato e lint Ruff, mypy sui 21 file Python coinvolti, nomi dei test e integrità del registro riusciti. 573 nomi controllati, 575 file registrati e rilevati, 479 revisioni pendenti. La prima creazione dell’indice usa `CREATE INDEX` ordinario e richiede una finestra di manutenzione per le scritture. La prova concorrente riguarda la ricostruzione successiva. Il registro da solo non attesta copertura. Esclusi dai conteggi i tentativi intermedi. Allineati il confronto del mapping con la definizione PostgreSQL e il controllo del downgrade alla nuova testa, mantenendo la protezione della 215.

**Confini.** La ricerca privata in Home è limitata al ramo. I segnali testuali italiani e inglesi non dimostrano comprensione generale né assenza. Valutazione tipizzata e paginazione sono verificate su sorgenti simulate, senza letture remote né certificazione di calendari o possesso in Home. H17 operativo resta a B13. Vettori, reranker e allegati sono CONDITIONAL secondo [B09](blocchi.md#b09) e restano esclusi dal percorso. NOT_RUN per distribuzione, migrazione su dati reali, ripristino infrastrutturale, provider esterni, accettazione generale e ricomposizione B14. Seguito in [B10](#esito-b10).

<a id="esito-b10"></a>

## B10 · Stime e adattamento

**23 dicembre 2026 · VERIFIED per le [uscite locali B10](blocchi.md#b10).** Base `55b0959ba` sul branch `codex/phase-2-ai`. [Letture e misure](https://github.com/MattiaRubino/dante/commit/3431c35cc4815bdc87eda4314461e7afafcf41ae) · [Candidato verificato](https://github.com/MattiaRubino/dante/commit/b88558f5af04dbeaa47e8d4c31c7846aab9429b3) · [Percorso e rientro](produttori.md#stime-b10). Serie finali avviate a worktree pulito dopo il push, seguite dalla sola registrazione documentale. Database invariato alla 216.

| Caso | Base e variazione | Punto di osservazione ed esito |
|---|---|---|
| C11-01, C11-03 | Principale di 60 minuti, pausa di 10 e parte di 20 già inclusa. Rettifica e pausa della memoria. | [PostgreSQL](../../../apps/backend/tests/integration/database/test_adaptation_sources.py) · 50 attivi, 60 occupati. Dopo la rettifica, la vecchia proiezione decade e il ricalcolo restituisce 60. La sospensione blocca la consegna. L’assenza propagata si conta una volta. |
| AC11-04, 10–12, 16 | Zero misurato, non svolta, da verificare, seduta aperta, correzione fra finestre e ritiro. | [Stime](../../../apps/backend/tests/unit/modules/intelligence/test_session_estimates.py) · Mediana 40 delle cinque complete, sei esiti su otto, fra cinque e sette completamenti. Un insieme superato non offre copertura. Verificata anche l’ora civile ripetuta. |
| AC11-05–09, 13–18 | Due dispositivi, revisione finale, pagina non esposta, scelta obbligata, automatismo, copia e successiva decisione indipendente. | [Episodi](../../../apps/backend/tests/unit/modules/intelligence/test_choice_evidence.py) · Una scelta, nessuna vittoria su terzi mai esposti. Nessuna lettura del profilo se mancano politica o equivalenza. Astensione per posizione, periodo dominante, margine fragile, ritiro e scadenza. La graduatoria neutra è riproducibile. |
| C12-03, C12-05 | Otto occasioni con sei positive e una ignota. Costi di 140 minuti e una sera contro 150 minuti e nessuna sera. | [Criteri](../../../apps/backend/tests/unit/modules/intelligence/test_alternative_order.py) · Distinte le soglie 6, 7 e 8. L’ordine cambia con la priorità dichiarata. Un piano incompleto resta separato. Un costo settimanale alterato blocca l’anteprima. |
| C25-04 | Stessi insiemi, episodi di confronto separati per radice e tempo. | [Diagnostica](../../../apps/backend/src/dante/modules/intelligence/application/adaptation_review.py) · Misure di errore assoluto, sottostima, astensione e copertura del confronto. Respinti dati futuri o condivisi. Gli esiti sintetici non dimostrano utilità causale. |

**Serie riproducibili.** WSL Ubuntu 24.04, PostgreSQL isolato, trasporti sintetici. Per le prime tre righe da `apps/backend` usare `.venv/bin/python -m pytest -q --no-cov --tb=short` seguito dagli argomenti. Log locali `temp/adaptation-{unit,pg,home,browser}-final.log`.

| Serie | Argomenti o comando | Risultato |
|---|---|---|
| unit | `tests/unit/modules/intelligence/test_{session_estimates,alternative_order,choice_evidence,home_dialogue,turn_orchestration,turn_results,evidence_groups,memory_rules,retrieval}.py tests/test_candidate_solver.py` | 206 superati |
| pg | `tests/integration/database/test_adaptation_sources.py tests/integration/temporal/test_{session_recording_editor,session_pause_resume,session_hierarchy}.py` | 15 superati |
| home | `tests/integration/database/test_{home_chat,personal_memory,chat_retrieval}.py` | 50 superati |
| browser | Dalla radice `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps\|Personal memory"` | 6 superati, 2 per browser su Chromium, Firefox e WebKit |

Rapporto browser locale `temp/dante-realstack-2026-12-23_11-01-35+0100-mpbj2i9t/summary.json`. Verificate le superfici esistenti di chat e memoria. L’esposizione E2 è una prova separata con viste sintetiche.

**Controlli e diagnosi.** Formato e lint Ruff e mypy riusciti sui 12 file Python. Nomi dei test e integrità del registro riusciti. 577 nomi controllati, 579 file registrati e rilevati, 479 revisioni pendenti. Nei tentativi intermedi sono stati corretti i riferimenti dei nuovi contratti, gli errori statici e la costruzione del caso al margine. Sei scelte contro due mantenevano il vantaggio anche senza un episodio. Cinque contro tre al margine sintetico di un quarto scendono a quattro contro tre dopo la rimozione e richiedono astensione. Nessuna soglia di produzione deriva dalla prova.

**Limiti.** E0 usa la memoria esplicita di B08. E1 offre una lettura interna corrente su attività indicate dal proprietario, senza interrogazione libera della cronologia o nuovo comando in chat. E2 resta neutro in Home. Politica, alternative equivalenti e riscontri di presentazione sono sintetici nel confronto positivo. Nessuna registrazione automatica delle esposizioni o nuova deduzione persistente. Nessuna attivazione di scoperta, contatti o modifica del metodo. NOT_RUN per distribuzione, dati e fornitori reali, qualificazione statistica di famiglia, accettazione generale e ricomposizione B14. [B11 · Piano e comandi di dominio](#esito-b11) segue questa verifica.

<a id="esito-b11"></a>

## B11 · Piano e comandi di dominio

**23 dicembre 2026 · VERIFIED per le [uscite locali B11](blocchi.md#b11).** Base `4019a9811` sul branch `codex/phase-2-ai`. [Calcolo](https://github.com/MattiaRubino/dante/commit/422b3c21c) · [Persistenza e guardie](https://github.com/MattiaRubino/dante/commit/4a33095d3) · [Controprova e concorrenza](https://github.com/MattiaRubino/dante/commit/06890a0934c24978ab776ee089c85e64407d5cfd) · [Candidato pubblicato e verificato](https://github.com/MattiaRubino/dante/commit/1158ff8d9e2deae7c576251ffe0a50211f386c5c) · [Procedura e rientro](produttori.md#piano-b11). Serie finali sullo stesso sorgente pulito dopo il push, seguite dalla sola registrazione documentale.

| Caso | Base e variazione | Osservazione |
|---|---|---|
| AC13-08–10, 17 | 120 minuti attivi e quattro finestre, prima vietata. Preparazione da 10 a 15 minuti. | [Verificatore](../../../apps/backend/tests/unit/modules/intelligence/test_plan_verification.py) · 50, 40, 30 e 150 occupati. Con 15 mancano cinque minuti nell’ultima finestra. Estendendola di cinque si ottiene 55, 35, 30. Due sole sedute impossibili nel dominio completo. Viaggio da 25 più 10 di margine escluso in 30. |
| AC13-15, 16 | Nuovo impegno, X alle 10:07, Y alle 11:07. | [Controfattuale](../../../apps/backend/src/dante/modules/temporal/week_solver.py) · Serve un cambiamento, ma Y può muoversi lasciando X fermo. Vincolando Y si prova la necessità di X. L’esclusione di un orario distingue una trasformazione dalla sola necessità di muovere X. Timeout e copertura parziale non dimostrano necessità. |
| C12-04, C13-06 | Proposta unica, scelta 2, mutazione alle 19 dentro o oltre i giorni del piano. | [Home](../../../apps/backend/tests/integration/database/test_home_chat.py) · Nessuna adozione della scelta inesistente o della proposta superata. Scelta valida verificata ancora al commit. |
| AC15-02, 03, 15 · oc16 | Due occorrenze di Inglese, 16 e 17 gennaio 2027, Europe/Rome. 60 attivi e 10 inclusi nel blocco. | [PostgreSQL](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) · Solo il 16 passa da 10:00–11:10 a 11:30–12:40. Stesso riferimento, nuovo stato. Impedimento dalle 11:35, scrittura quattro giorni dopo, ramo, revisione, sessione aperta o formula errata inibiscono lo spostamento. L’inviluppo nativo conserva tutti i 70 minuti. La ripartizione è una premessa della prova, non una deduzione dai dati di registrazione. |
| AC16-10, 11 · e1 ed e2 | Revoca INSERT sulla ricevuta, doppia conferma, perdita della risposta o della pubblicazione, ritiro, scadenza, logout e rimozione della chat. | [Verifica della ricevuta](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) · Il guasto nella transazione di e1 annulla anche la revisione Temporal. Il guasto successivo lascia un solo e1. Due consumatori recuperano una sola scheda. Nessuna pubblicazione dopo ritiro o scadenza. Sessione revocata esclusa. Nessuna riattivazione. |
| Decisione del proprietario | «No», «Confermo», esito semplice, richiesta esplicita, apertura dell’elenco e della singola scheda. | [Browser](../../../apps/web/e2e/auth/home-chat.spec.ts) · Durante il salvataggio compositore e conferma disabilitati. «Fatto» nella chat. Solo la richiesta esplicita aggiunge la scheda senza titolo privato. Il contatore scende alla prima apertura della singola scheda. |
| Database e API | [217](../../database/dictionary/tables/plan_move_receipt.json), [migrazione](../../../apps/backend/migrations/versions/20261223_217_plan_move.py), API e client rigenerato. | Catalogo candidato `267 / 5 / 281 / 222 / 557 / 478 / 674` su PostgreSQL isolato, ACL, mapping, Dictionary, guardie 216 e 217, export OpenAPI. |

**Riproduzione.** WSL Ubuntu 24.04 e database temporanei. In `apps/backend` usare `.venv/bin/python -m pytest -q --no-cov --tb=short` seguito dagli argomenti indicati. Log locali `temp/planning-{unit-api,native,home,catalog,web,browser}-final.log`. Dati sintetici, nessuna inferenza esterna reale.

| Serie | Argomenti o comando | Esito |
|---|---|---|
| unit-api | `tests/test_candidate_solver.py tests/unit/modules/intelligence/test_{plan_verification,alternative_order,home_dialogue,turn_orchestration,turn_results,interpretation_contract,evidence_groups,memory_rules,retrieval,work_contracts,effect_contracts}.py tests/test_openapi_export.py` | 243 superati |
| native | `tests/integration/temporal/test_{plan_admission,governed_schedule_move,recurring_instance_edit_scope_boundary,session_recording_editor}.py tests/integration/database/test_{protected_availability,durable_work}.py` | 42 superati |
| home | `tests/integration/database/test_{occurrence_adoption,home_chat,private_watch}.py` | 80 superati |
| catalog | `tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_chat_retrieval.py tests/test_database_dictionary_scope.py` | 60 superati |
| web | Da `apps/web` eseguire `pnpm exec vitest run src/features/home/ui/ai-surface/chat-transport.test.ts src/app-shell/ui/global-topbar.test.tsx` | 47 superati. Il DOM simulato segnala `scrollTo` non implementato. |
| browser | Dalla radice `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps\|Personal memory\|Global notifications"` | 9 superati, 3 per browser su Chromium, Firefox e WebKit. Rapporto locale `temp/dante-realstack-2026-12-23_11-40-43+0100-9lfnumua/summary.json`. |

**Controlli e diagnosi.** Ruff formato e lint e mypy sui 27 file Python, Prettier, ESLint mirato e typecheck web e client riusciti. Integrità del registro e nomi riusciti. 579 nomi, 581 file rilevati e registrati, 479 revisioni pendenti. Nei tentativi intermedi il controllo esaustivo ha rilevato un limite esposto come 3,0000000000000004 per il costo intero 3. Il confronto consente un’unità dell’ultima cifra binaria con stato ottimale e scarti configurati a zero. Corretto il test che riusava la prova dopo la riduzione della finestra. Allineata la fixture web al nuovo campo di decisione. La prima lettura Timeline di Chromium precedeva la chiusura del ciclo di materializzazione. La prova ora attende il riscontro nativo completo e conserva la guardia.

**Limiti.** Solo profilo personale, una data civile e fuso nominato compatibile, attività semplice già materializzata con intervallo unico. I protocolli per altri comandi rimangono separati. Nessuna estensione del mandato a serie, servizi esterni o modifiche condizionali libere. Il corso e la prova a X fermo sono contratti interni. La pubblicazione differita richiede un accesso autenticato utile a Notifiche entro il nuovo inizio. NOT_RUN per distribuzione, database e fornitori reali, copertura integrale di Temporal via chat, passaggio di versione e accettazione generale B14. [Seguito B12](#esito-b12).

<a id="esito-b12"></a>

## B12 · Proattività e attenzione

**23 dicembre 2026 · VERIFIED per le [uscite locali](blocchi.md#b12).** Base `348851455`. [Migrazione](https://github.com/MattiaRubino/dante/commit/7c715b723) · [Arbitro e controlli](https://github.com/MattiaRubino/dante/commit/a0a80f204) · [Isolamento](https://github.com/MattiaRubino/dante/commit/c35b407b9) · [Home e account](https://github.com/MattiaRubino/dante/commit/f991ec0bb) · [Candidato sottoposto alla verifica finale](https://github.com/MattiaRubino/dante/commit/a6ab7e2a5b64e6d99cab729b5abe220d37f9a811). Riferimenti operativi in [Home](../../frontend/home/suggestions.md), [impostazioni](../../frontend/home/suggestions.md#impostazioni), [Notifiche](../../frontend/app-shell/notifications.md) e [rientro](produttori.md#attenzione-b12).

| Caso | Base e variazione | Osservazione |
|---|---|---|
| AC14-01–06 e V47 | [Servizio](../../../apps/backend/tests/integration/database/test_private_suggestions.py) con due fonti sulla stessa opportunità, 200 copie, radici oltre soglia, visite simultanee e visita tardiva | Una sola pubblicazione logica. Una sorgente in raffica resta isolata al riavvio. Due tentativi di rientro, una sonda senza schede. L’altra fonte resta utilizzabile. |
| AC14-07–09 e 18 | Due finestre, seconda da 50 a 70 minuti e nuova occupazione reale | Due sedute attive da 60 minuti più 10 di preparazione ciascuna. Ritiro della proposta se il sabato si rioccupa. Solo lettura, nessun mandato aggiuntivo. |
| AC14-10–15, V26–27 | [Arbitraggio](../../../apps/backend/tests/unit/modules/intelligence/test_attention_arbitration.py), clock controllato, quiete e DST, cinque occasioni, due worker sull’ultimo posto | Tre scadute e due residue. Un posto riservato e un rinvio. H05 pubblica anche con quota occupata. 210 s residui e copertura dimostrata 93 %, massimo 95 %. |
| AC14-16–20 | Stop, canale disabilitato, revoca o scadenza durante calcolo. Esito incerto e risposta tardiva. [Monitoraggi](../../../apps/backend/tests/integration/database/test_private_watch.py) | Nessuna uscita superata. Identità ancora consumata dopo il rilascio temporale della quota. Uno scarto non spegne il tema. Stop da altra sessione e controllo indipendente dalla chat. |
| Home e account | [Orologio del carosello](../../../apps/web/src/features/home/ui/orientation/suggestions.test.tsx) e [percorso autenticato](../../../apps/web/e2e/auth/home-chat.spec.ts) | Stato iniziale vuoto, attivazioni separate, frecce e tastiera, pausa e movimento ridotto. Scarto, rifiuto del passato, rinvio valido su 390 × 844, riattivazione e persistenza al ricaricamento. Nessuna voce o incremento in Notifiche. |
| PostgreSQL | [218](../../../apps/backend/migrations/versions/20261223_218_attention.py) e [Dictionary](../../database/dictionary/tables/attention_entry.json) | `268 / 5 / 281 / 222 / 559 / 479 / 677`. Controlli ACL, catalogo, mapping e rifiuto del downgrade. |

**Verifiche sulla versione pulita `a6ab7e2a5`.** Log locali sotto `temp/attention-*.log`. Per pytest usare `apps/backend/.venv/bin/python` da `apps/backend` come `.venv/bin/python -m pytest -q --no-cov --tb=short`. Per i comandi con parentesi graffe usare Bash.

| Serie | Argomenti o comando | Esito |
|---|---|---|
| final | `tests/integration/database/test_private_suggestions.py tests/integration/database/test_private_watch.py tests/unit/modules/intelligence/test_home_dialogue.py tests/unit/modules/intelligence/test_{attention_arbitration,plan_verification,resource_contracts}.py tests/unit/modules/intelligence/test_{capacity,turn_orchestration,work_contracts,effect_contracts}.py tests/test_openapi_export.py` | PASS · 177 |
| catalog-final | `tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_chat_retrieval.py tests/test_database_dictionary_scope.py` | PASS · 61 |
| web-final | Typecheck Web e client, Prettier ed ESLint sui percorsi toccati. `pnpm --filter @dante/api-client test` e `pnpm --filter @dante/web exec vitest run src/features/home/ui/home-page.test.tsx src/features/home/ui/ai-surface/chat-transport.test.ts src/app-shell/ui/global-topbar.test.tsx src/features/home/ui/orientation/suggestions.test.tsx` | PASS · 11 e 59. Limiti jsdom già visibili su canvas e scroll. |
| browser-final | `python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep "Home chat keeps\|Personal memory\|Global notifications\|Personal suggestions"` | PASS · 12 su 12, quattro percorsi per Chromium, Firefox e WebKit. PostgreSQL isolato, sorgenti e autorità sintetiche. |
| Integrità | `python3 tooling/check-test-file-names.py` e `python3 tooling/testing/verify_test_integrity.py`. Ruff e mypy sui 20 file backend, Ruff anche sul runner | PASS · 582 nomi, 584 registrati e scoperti, 479 UNREVIEWED preesistenti. |

**Diagnosi precedente.** Un primo confronto OpenAPI è fallito durante la separazione dei percorsi. Client rigenerato con `pnpm api:generate`. Le prove Home hanno richiesto il provider QueryClient e asserzioni limitate al riquadro di competenza. L’interazione browser attende il riscontro server della selezione. La serie intermedia `delivery` sul sorgente backend poi pubblicato in `f991ec0bb` ha superato 252 casi, inclusi i percorsi adiacenti di lavoro durevole, adozione e chat. Questa serie sul worktree in sviluppo rimane distinta dai risultati finali.

**Limiti.** NOT_RUN per fonti e autorità di esercizio, cataloghi esterni, invii, carico distribuito, ripristino operativo e gate completo. Nessuna promessa di osservazione continua o consegna esterna. Il profilo di monitoraggio specifico del corso rimane escluso. Le condizioni non coperte restano nelle righe H14. [Seguito B13](#esito-b13).

<a id="esito-b13"></a>

## B13 · Confine delle integrazioni

**23 dicembre 2026 · VERIFIED per le [uscite locali](blocchi.md#b13).** Base `e8f129442`. [Profili e persistenza](https://github.com/MattiaRubino/dante/commit/daefd7342b114ac66f73e13bc0b8b88eeea22fca) · [Candidato sottoposto alla verifica finale](https://github.com/MattiaRubino/dante/commit/fd8bb2c6de20886df3781783b7167c7ee1ad2b41) · [Mappa](componenti.md#integrazioni-b13) · [Rientro](produttori.md#integrazioni-b13). Il sostituto esercita il protocollo locale con dati già normalizzati. Destinazioni esterne disabilitate.

| Caso | Base e variazione | Osservazione |
|---|---|---|
| AC17-01–03 e 20 | [Inventario e disponibilità](../../../apps/backend/tests/unit/modules/intelligence/test_connector_boundary.py). Calendari parziali, scaduti e duplicati, variazione di versione, destinatario, campi e descrizione | Impegni sovrapposti contati una volta, libertà ignota se manca una fonte. Rifiutati dettagli dei partecipanti e istruzioni di esportazione. |
| AC17-04–05, V15 | [Recupero](../../../apps/backend/tests/integration/database/test_connector_recovery.py). Spostamento di andata e ritorno fra due date, cancellazione e ID uguale a quello di una sessione effettivamente registrata | Una sola occorrenza esterna, due finestre invalidate. Identità e versione corrente della sessione conservate. |
| AC17-06–12, V41 e V44 | Presa scaduta, pagina parziale, continuazione dopo pagina vuota, ciclo, scadenza del cursore, cambio di finestra, due canali e segnale durante il caricamento | Nessuna promozione intermedia. Ricostruzione senza radici storiche. Una modifica indipendente, una derivata e una incerta sulla pagina mista. Ulteriore controllo senza duplicati. |
| AC17-13–17, V18–21 e V42 | Due invii concorrenti, 202, stop, timeout del primo polling, riscontro e callback duplicati, prova discordante, stato coincidente senza autore e conflitto di versione | Un solo invio. Stato accettato fino alla prova finale. Quarantena in caso di disaccordo. Nessuna deduzione di consegna o successo dalla sola fascia. Conflitto confrontato dopo rilettura senza aggiornare il consenso. |
| AC17-18–19, V43 | Riconnessione durante la lettura, perdita di visibilità, eco fuori ordine e revoca dopo l’uscita | Risposta tardiva respinta e posizione azzerata. La versione successiva resta valida. Possibile esposizione conservata e zero chiamate di verifica con concessione ritirata. |
| PostgreSQL | [Migrazione 219](../../../apps/backend/migrations/versions/20261223_219_connector.py) e [Dictionary](../../database/dictionary/tables/connector_record.json) | Upgrade con dati, revisione unica, rifiuto del downgrade, mapping e privilegi. Candidato con 269 tabelle, 5 viste, 281 routine, 222 trigger, 561 indici, 480 FK e 680 CHECK. |

**Verifiche sulla revisione pulita `fd8bb2c6d`.** Ubuntu WSL, Bash e PostgreSQL isolato. Log locali `temp/connector-fd8-{units,database,static}.log`. Per pytest da `apps/backend` usare `.venv/bin/python -m pytest -q --no-cov --tb=short` con gli argomenti sotto.

| Serie | Argomenti o comando | Esito |
|---|---|---|
| units | `tests/unit/modules/intelligence/test_{connector_boundary,egress_contracts,openai_sdk_transport,evidence_groups}.py tests/unit/test_{architecture_boundaries,provider_transport_boundaries}.py` | PASS · 46 |
| database | `tests/integration/database/test_connector_recovery.py tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py tests/integration/database/test_chat_retrieval.py tests/test_database_dictionary_scope.py` | PASS · 78 |
| static | `python3 tooling/check-test-file-names.py` e `python3 tooling/testing/verify_test_integrity.py` dalla radice. Da `apps/backend` eseguire `.venv/bin/ruff format --check`, `.venv/bin/ruff check` e `MYPYPATH=src .venv/bin/mypy` su `src/dante/modules/intelligence/{application/connector_boundary,ports/connector,contracts/connector}.py src/dante/modules/integrations tests/unit/modules/intelligence/test_connector_boundary.py tests/integration/database/test_connector_recovery.py src/dante/platform/database/mappings/{__init__,connector}.py migrations/versions/20261223_219_connector.py tests/integration/database/test_{migrations,absolute_window_catalog,current_catalog,database_current_catalog,recurrence_reminder_catalog,session_catalog,temporal_constraint_catalog}.py` | PASS · 20 file Python, 584 nomi, 586 registrati e scoperti, 479 UNREVIEWED preesistenti. |

**Diagnosi precedente.** Corretti il riferimento al mapping della copia, le segnalazioni di Ruff e l’inferenza del tipo nelle prove di recupero. Le serie intermedie restano distinte dal controllo finale.

**Limiti.** NOT_RUN per fornitori e credenziali reali, traduzione HTTP di token e URL, rinnovo remoto, inviti, creazione o annullamento esterno, ripristino operativo, carico distribuito e accettazione globale. Nessun collegamento attivo su Home, chat, suggerimenti, avvisi o login. I casi composti ancora aperti sono indicati nelle rispettive righe. [Seguito B14](#esito-b14).

<a id="esito-b14"></a>

## B14 · Consegna e validazione differita · 23 dicembre 2026

**Decisione.** IMPLEMENTED sul [codice consegnato](https://github.com/MattiaRubino/dante/commit/28a39ae877da7a95e3722a035d0de5fbda3d396a). Per decisione del proprietario, la validazione resta alla fine del lavoro e attende un suo via esplicito. NOT_RUN sulla revisione consegnata. I risultati precedenti si riferiscono alla [revisione 4728a8d87](https://github.com/MattiaRubino/dante/commit/4728a8d87f862b13f4a39d798446cca19fa6a986). Nessuna attivazione aggiuntiva. Vedere [responsabilità](componenti.md#accettazione-b14), [riscontri A–I](verifiche.md#percorsi-b14), [conteggi V31–50](produttori.md#conteggi) e [rientro](transizione.md#uscita-b14). Ogni voce aperta resta fuori dal perimetro di attivazione, comprese le dipendenze aperte di un caso verificato.

**Identità.** Base documentale del 44 `f602a8008`, specifiche del 42/43 con aggiornamenti del ramo provato. Partenza da `05134888d35395d776ed442bbbcbaf190d37fd3c` su `codex/phase-2-ai`. Main remoto osservato `950384e7c899c0054c5eb50641e62151610f2fac`. Candidato con schema `20261223_219`, nessuna nuova migrazione in B14. HEAD della prova `4728a8d87f862b13f4a39d798446cca19fa6a986`, albero pulito prima e dopo, SHA-256 di `git diff HEAD --binary` pari a `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Il commit successivo `28a39ae87` modifica sorgenti e prove. Le evidenze seguenti non si trasferiscono al codice aggiornato.

**Riconciliazione.** Confrontati gli identificativi distinti delle intestazioni C, delle righe AC del 43, di `raccordi-casi.md` e dei nove percorsi con le chiavi del registro. Nessuna mancanza, eccedenza o duplicazione di chiavi. La colonna VERIFIED raccoglie solo evidenze pregresse, ciascuna nel perimetro documentato. Le righe IMPLEMENTED attendono validazione. I conteggi per profilo sono nella [matrice](copertura.md#limiti-b14).

| Inventario | Totale | VERIFIED | IMPLEMENTED | IN PROGRESS | TODO |
|---|---:|---:|---:|---:|---:|
| Contratti C | 180 | 6 | 0 | 153 | 21 |
| Scenari AC | 484 | 143 | 0 | 150 | 191 |
| Varianti V | 50 | 14 | 0 | 32 | 4 |
| Percorsi integrati | 9 | 0 | 2 | 7 | 0 |

**Interventi consegnati dopo l’interruzione.** Nessun test eseguito su queste modifiche. I casi da riprendere alla validazione sono i seguenti.

| Segnale osservato su `4728a8d87` | Intervento su `28a39ae87` e risultato da richiedere |
|---|---|
| Due errori di creazione ricorrente in Chromium. Il log PostgreSQL mostra un deadlock fra `create_self_routine` e `begin_self_routine_occurrence_checkpoint`. | [Ordine dei lock](componenti.md#accettazione-b14). [Prova di concorrenza](../../../apps/backend/tests/integration/database/test_protected_availability.py) per Routine nativa, Routine ricorrente ed Evento. Verificare che il writer in attesa lasci libera la persona, che il commit sia unico e che il replay conservi la base. Conservare il percorso di migrazione storico che precede la guardia. |
| Modifica della sola occorrenza di un Evento, HTTP 503 in Chromium. La causa SQL precisa non risulta dalla traccia. | Serializzare l’accesso alla radice dopo il lock di sorgente. [Regressione](../../../apps/backend/tests/integration/temporal/test_recurring_event_create.py) con errore SQL `40001` provocato dopo la scrittura degli obiettivi. Richiedere una sola revisione, replay stabile e istanza adiacente intatta. Riprendere anche V2-P2-E01 in browser. |
| Impostazioni in tre motori, 28 voci presenti e 27 attese. Firefox perde il cookie dopo la risposta del profilo in ritardo. | [Access](../../../apps/web/e2e/auth/access-auth.spec.ts) conta 28 voci e richiede esplicitamente Memoria e Suggerimenti. Attende la conclusione della richiesta iniziale del profilo prima della riautenticazione. Rimangono obbligatori rotazione, stessa sessione e reload. La sovrapposizione di richieste reali resta da valutare. |
| Riavvio dopo arresto forzato oltre i 30 secondi su Chromium. | Il [controllo del database isolato](../../../tooling/access-auth-e2e-control.py) concede fino a 60 secondi al recupero entro il budget del chiamante. Restano obbligatori il rifiuto durante il guasto e la risposta SQL al ripristino. Nessun nuovo obiettivo prestazionale del prodotto. |
| Inspector di una ricorrenza assente su Chromium e WebKit durante la riconciliazione. | [DV-REAL-05](../../../apps/web/e2e/auth/draft-vault-real-lifecycle.spec.ts) attende il checkpoint completo e la nuova finestra canonica prima di controllare l’assenza di uno spostamento autonomo in Bozze. L’interazione sulla vista provvisoria resta fuori da questa prova. |

**Prima revisione `4728a8d87`.** Sulla base B13 i cinque errori mypy nella risposta Gemini e i due accessi UI al client generato impedivano l’accettazione. Corretti contratto della risposta di prova e direzione delle dipendenze, senza cambiare la UI. L’esecuzione storica su `f3b89cb18` includeva interruzione e mancata lettura immediata del cookie Firefox. Ora la prova attende un valore nuovo e non vuoto, controlla la stessa sessione e il ricaricamento. Esiti conservati separatamente.

**Controlli mirati precedenti.** Prima del commit `4728a8d87`, base `05134888d` con il delta poi salvato in `4728a8d87`. Dalla radice per browser e da `apps/backend` per pytest. Log locali ignorati da Git.

```bash
.venv/bin/python -m pytest -q --no-cov --tb=short tests/integration/database/test_{durable_work,occurrence_adoption,private_suggestions,private_watch}.py -k 'upgrade_preserves_move or two_observers_recheck or worker_and_day_change or indexed_suggestion'
python3 tooling/testing/run_real_stack_playwright.py --workers 3 --grep 'reauthenticates in the browser|Personal suggestions'
```

- PASS · 6 prove PostgreSQL mirate, 63 escluse dal filtro mirato. `temp/acceptance-handoff.log`. PASS · 6 prove browser, due per motore. `temp/acceptance-reauth.log`.
- PASS · sonda separata, da `apps/backend` con `.venv/bin/python -` sulla revisione provata. Sorgente ed esito in `temp/acceptance-4728-probe.log`. Per i quattro JSON in `config/intelligence/revisions` lettura degli schemi 1–3 e rifiuto di entrambi i booleani al posto di `schema_version`. Il [test del caricatore](../../../apps/backend/tests/unit/modules/intelligence/test_route_config.py) verifica anche chiavi duplicate. Per IT ed EN, `_replay` sul turno in memoria restituisce lo stesso riferimento con Europe/Rome e solleva `chat.conflict` sostituendo America/New_York.

**Procedura precedente interrotta su `4728a8d87`.** WSL Ubuntu 24.04, Docker 29.8.2, PostgreSQL 18.6 isolato, Node 24.19.0, pnpm 11.22.0. Dalla radice con ambiente di progetto predisposto. [Standard](../../development/testing-standard.md) e [runner](../../../tooling/testing/run_parallel_gate.py).

```bash
export DANTE_GATE_BRANCH=codex/phase-2-ai
python3 tooling/testing/run_parallel_gate.py --group-workers 5 --postgres-workers 3 --postgres-jobs-per-worker 3 --nonauth-workers 3 --realstack-workers 3
```

**Risultato precedente.** FAIL complessivo su `4728a8d87`. 26 gruppi con uscita 0, `WEB_BROWSER_REAL_STACK` interrotto su richiesta con uscita 2. Revisione stabile. `temp/dante-parallel-gate.ov1xl5_j/` contiene `CONSOLE.log`, un log per gruppo e `FULL_GATE_SUMMARY.md`. I file grezzi restano locali. 584 nomi, 586 file registrati e scoperti, 478 UNREVIEWED preesistenti. Generazione deterministica su 682 file. PASS per formattazione, analisi statica, tipi, architettura, build, bundle mobile, strumenti e contratti. 1.272 casi backend senza PostgreSQL, 660 PostgreSQL in nove partizioni, 11 client API, 1.771 Vitest web, 4 browser su fixture, 159 senza autenticazione. Il proxy Vite senza backend ha segnalato `ECONNREFUSED` sulla sessione nel gruppo non autenticato. I registri Playwright su 633 casi autenticati riportano 374 superati, 10 falliti, 3 interrotti e 246 non eseguiti. Il contatore aggregato includeva le tre interruzioni tra i 13 esiti negativi. I dettagli sono in `WEB_BROWSER_REAL_STACK_SHARDS/{chromium,firefox,webkit}/progress.jsonl`. Nessuna ripresa automatica.

**Limiti.** NOT_RUN per inferenza e servizi di terzi reali, collaudo DEV/UAT 2.6, dispositivo del proprietario, misure prestazionali e di costo per compito, recupero distruttivo e ripristino da WAL, continuità fra installazioni, allarmi e obiettivi RTO/RPO in esercizio. Nessuna modifica ad ambienti persistenti o a main. Per il riesame partire dal [passaggio di consegne](b00.md).
