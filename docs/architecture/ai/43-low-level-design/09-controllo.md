# H09 · Ispezione, correzione, oblio e recupero

[HLD](../42-high-level-design/09-memoria.md) · [Regole](09-regole.md) · [Transazioni](09-consolidamento.md) · [Revoca H08](08-continuita.md#c08-12) · [Accettazione](09-accettazione.md)

<a id="c09-13"></a>

## C09-13 · Cosa deve poter vedere e cambiare la persona

La vista privata [Account → Profilo → Conoscenza personale](../../../frontend/app-shell/memory.md) resta raggiungibile anche senza la chat originale. Le modifiche nella vista e in chat usano lo stesso proprietario e la stessa revisione. Una modifica preserva le dimensioni omesse e supera il solo valore concorrente nello stesso ambito. Un’eccezione temporanea conserva la propria scadenza. La cancellazione di una voce adottata richiede riepilogo e conferma esplicita sul perimetro mostrato. Il ripensamento immediato su una dichiarazione segue [C09-14](#c09-14).

**Account → Impostazioni → Memoria** gestisce le sintesi tra chat. L’apertura di questa vista non deve richiedere l’inventario personale. Il permesso per le sintesi riguarda soltanto la proiezione degli argomenti ammessi. [C09-01](09-ammissione.md#c09-01) distingue la chat isolata dalla conversazione temporanea.

| Domanda | Fonti della vista e contenuto richiesto |
|---|---|
| «Che cosa ricordi di me?» | Inventario delle famiglie riusabili accessibili, distinte fra regole adottate, dichiarazioni, osservazioni e stime. Mostrare ambito, data, stato e presenza di ulteriori risultati. Una sintesi generata è orientativa. |
| «Che cosa applichi per inglese venerdì?» | Vista risolta per dimensione, giorno, condizione, priorità e provenienza. Rendere distinguibile una sospensione dall’assenza di una regola. |
| «Perché mi hai suggerito quell’orario?» | Base della decisione quando disponibile e ancora accessibile. Distinguere opzioni praticabili, offerte, preferenza, vincolo, stima e criterio di spareggio. |
| «Dove è usata questa informazione?» | Ambiti autorizzati, dipendenze operative note, suggerimenti pendenti e destinazioni tecniche ricostruibili. Non promettere visibilità interna su un elaboratore remoto opaco. |
| «Che cosa rimane se elimino questa chat?» | Ipotesi dipendenti, stime da ricalcolare, regole autonome, oggetti operativi, eventuali incarichi e loro dipendenze. Non rivelare risorse private altrui. |
| «Posso correggerlo o toglierlo?» | Azioni per la famiglia, conseguenza, periodo, eventuali altri oggetti coinvolti e stato dell’operazione richiesta. |

Ogni voce riusabile presenta valore comprensibile, tipo, soggetto, scopo, provenienza ancora consultabile, data di validità, eventuale conflitto e controllo. Una stima riporta l’incertezza in termini significativi, ad esempio «basata su tre sessioni confrontabili, due registrazioni incomplete». Non introdurre percentuali prive di calibrazione. Distinguere «questa fonte era disponibile al modello» da «questa regola ha determinato il risultato».

**Inventario e paginazione.** Una domanda esaustiva usa un elenco completo nel perimetro dichiarato, con cursore opaco legato a titolare, filtri, ordinamento e versione. Una pagina parziale dichiara che esistono altre voci. Una revoca invalida il permesso di mostrare le relative voci anche a metà navigazione. Riesaminare il cursore su una vista nuova se il vecchio perimetro non è più valido. Una pagina vuota a causa di un guasto non equivale a «non ricordo niente». L’esportazione, se disponibile, deve rispettare lo stesso controllo sui contenuti e sulle eventuali copie presso altri sistemi.

**Durante la pausa** restano accessibili l’ispezione e la rimozione delle preferenze. Mostrare lo stato sospeso e impedire che un intervento amministrativo riattivi la personalizzazione. Le dichiarazioni personali dirette restano soggette ai propri controlli di pertinenza, origine e ritiro. I divieti orari già adottati continuano a vincolare le proposte settimanali.

<a id="c09-14"></a>

## C09-14 · Significato dei comandi

**Decisione del titolare.** «Anzi, non salvare questo» riferito senza ambiguità alla dichiarazione immediatamente precedente ritira il collegamento senza conferma. Serve la stessa fonte diretta, ancora attiva, mai corretta e disponibile alla testa del ramo. Nessun recupero di dichiarazioni superate. La cancellazione di un comportamento già adottato richiede invece riepilogo e conferma.

| Espressione | Perimetro da risolvere | Conseguenza |
|---|---|---|
| «Non memorizzare quello che sto per dirti» | Nuova acquisizione, eventuale limite alla conversazione o alla categoria. | Escludere dal profilo e dai lavori futuri di estrazione, anche se la chat resta disponibile per altri usi ammessi. |
| «Per questa risposta non tenerne conto» | Singolo uso, inclusi ricerca e ordinamento. | Ricomporre senza il dato. La regola rimane per le richieste successive ammesse. |
| «Isola chat» | Sintesi in entrata e in uscita per la sola chat. | Tenere il dialogo separato. Le informazioni personali ammesse restano disponibili anche fra due chat isolate. |
| «Sospendi la memoria» | Sintesi, uso e salvataggio di preferenze, apprendimento e lavorazioni differite interessate dalla pausa. | Bloccare le nuove dipendenze in questo perimetro. Riesaminare il lavoro in corso prima della pubblicazione. Conservare i controlli, le dichiarazioni personali ammesse e i divieti espliciti. Gli incarichi autonomi mantengono il proprio ciclo di vita. |
| «Riattiva memoria» | Usi sospesi ancora validi. | Verificare di nuovo diritti, scadenze e rifiuti. Non importare materiale escluso, riaprire proposte scadute o attivare sintesi prive del relativo permesso. |
| «Quella conclusione è sbagliata» | Affermazione, ambito e base respinta. | Ritirare l’inferenza e impedire una sua riproposizione equivalente dalla medesima base. Non cancellare sessioni veritiere. |
| «Non ricavare mai dai miei orari quando preferisco studiare» | Famiglia di inferenza e fonti indicate. | Escludere anche nuove basi entro quel perimetro finché il divieto opera. Restano possibili conteggi per uno scopo ammesso. |
| «Annulla il cambio di durata per Inglese da lunedì» | Attività, campo e data del cambio ancora futuro. | Mostrare il valore e la decorrenza. Dopo conferma rimuovere soltanto quel cambio, comprese le sue correzioni. Preservare valore corrente, altri campi e altre date. |
| «Dimentica la preferenza di inglese» | Una proprietà, eccezione o insieme identificato. | Rimuovere la voce richiesta e bloccare la sua ricostruzione dalla stessa origine. Se base ed eccezione hanno conseguenze diverse, risolvere il perimetro prima della rimozione ampia. |
| «Dimentica tutto quello che sai su questo argomento» | Oggetto, famiglie, fonti, derivati, usi ed eventuali destinazioni. | Rendere visibile il perimetro esteso. Applicare ritiro e protezione dalla ricostruzione. Distinguere esplicitamente le fonti operative ancora esistenti. |
| «Elimina la chat» | Conversazione selezionata e derivati dipendenti. | Cancellazione della fonte secondo il proprietario. Ricalcolo selettivo. Nessuna cancellazione automatica di appuntamenti o regole indipendenti. |
| «Ferma anche l’avviso» | Incarico identificato e revisione. | Usare stop_watch e riferire lo stato effettivo secondo [C05-03](05-contratti.md#c05-03). |

La [matrice delle fonti e degli scopi](raccordi.md#fonti) precisa la differenza tra sospensione della memoria, esclusione puntuale e ritiro della fonte, inclusa la ricostruzione delle giustificazioni alternative. L’archiviazione di una chat non equivale automaticamente a ritiro. L’applicazione deve precisare le fonti ancora consultabili nella modalità scelta. Un comando ambiguo di larga portata non deve causare una cancellazione indiscriminata. Quando si riconosce con certezza una richiesta restrittiva, bloccare intanto l’uso interessato nel lavoro corrente e chiedere la sola distinzione necessaria per l’effetto permanente.

<a id="c09-15"></a>

## C09-15 · Impedire che una deduzione rifiutata ritorni

Un’ipotesi rifiutata può riapparire perché rimangono veri i fatti di partenza. Memorizzare il testo «non preferisco la sera» come esempio aggiuntivo in un indice semantico potrebbe persino renderlo più facile da recuperare. Il controllo deve operare sulla decisione di inferire o usare, anche prima dell’ingresso nel modello.

**Decisione di prodotto sui gruppi.** La singola voce offre correzione e rimozione. Il gruppo «Preferenze di fascia oraria delle attività» abbraccia tutte le attività. «Non dedurlo più» impedisce l’uso della comparazione per dedurre una preferenza di fascia, anche cambiando lingua, modello o popolazione. Una dichiarazione volontaria resta possibile. «Non memorizzare» richiede conferma, ritira tutte le revisioni di fascia, incluse le eccezioni settimanali, e impedisce nuove scritture nel gruppo. Le durate, le fasce escluse esplicitamente e gli episodi leciti per conteggi rimangono distinti. Alla riattivazione la nuova base per l’apprendimento parte dal momento della scelta. Il gruppo «Orari abituali» copre insieme tutti gli orari personali. Le vecchie esclusioni parziali restano consultabili e la loro rimozione richiede conferma.

### Controllo minimo proposto

| Campo logico | Funzione |
|---|---|
| Soggetto, compartimento e titolare verificati | Impedire che il controllo di una persona si applichi ad altri o riveli informazioni fra account. |
| Famiglia e versione del significato, riferimento al bersaglio e dimensione | Identificare cosa non deve riapparire, anche se cambia la lingua o il modo di descriverlo. |
| Tipo di disposizione | Fonte inammissibile, uso vietato, significato corretto, ipotesi respinta su una base, inferenza futura esclusa, ritiro della conservazione. |
| Base e portata | Riferimenti minimi alle origini o popolazione ricostruibile, periodo, eventuale limite di acquisizione, scopi e destinatari. |
| Efficacia, termine e revisione del controllo | Stabilire se un nuovo comando esplicito può modificare la disposizione e quale versione deve verificare un lavoro già avviato. |
| Trattamento del controllo | Visibilità, durata, procedura di rimozione e motivazione minima, senza ricopiare il contenuto da dimenticare. |

Anche il controllo minimale può essere sensibile. Evitare il testo originale o un’impronta facilmente riconducibile alla frase. Preferire un’esclusione per famiglia e oggetto quando sufficiente. Se la richiesta impedisce di mantenere un marcatore specifico, applicare una restrizione più ampia ammessa o disabilitare quella ricostruzione e rendere chiaro il limite. Non conservare segretamente una copia del fatto per ricordare di dimenticarlo.

### Equivalenza della base

1. Ricondurre il candidato alla famiglia tipizzata. Per una preferenza di orario, «ama studiare tardi», «serale» ed «evening preference» possono designare lo stesso valore entro un vocabolario supportato. Non estendere automaticamente il rifiuto a un’attività diversa.
2. Verificare se il controllo riguarda fonte, uso, inferenza o significato. Un divieto di inferenza assoluto entro un ambito copre anche dati nuovi. Un rifiuto relativo a una vecchia base ha portata più limitata.
3. Risalire alle origini materiali. Una traduzione, un nuovo modello, un indice ricostruito, il cambio di ordine, la rimozione di qualche riga o l’aggiunta di una copia non costituiscono novità sostanziale. Una popolazione che riusa gli stessi episodi non ottiene una nuova autorizzazione cambiando di poco l’intervallo.
4. Per il rifiuto circoscritto valutare se rimane una base realmente indipendente e sufficiente escludendo il contributo contestato. Un singolo episodio aggiuntivo non riabilita da solo una vecchia inferenza. Nel profilo iniziale mantenere la conclusione respinta esclusa dall’adattamento automatico finché manca una nuova decisione esplicita o una politica di nuova valutazione qualificata per la famiglia.
5. Se l’equivalenza non può essere risolta in modo affidabile, fermare l’inferenza nel perimetro interessato. Un classificatore facoltativo può individuare somiglianze da verificare. Non può concedere il riuso. Una dichiarazione successiva «adesso preferisco davvero la sera» è un possibile nuovo atto esplicito. Se esiste anche un divieto di conservarla, occorre risolvere quel limite prima di salvarla.

**Rischio di influenza indiretta.** Anche se il testo respinto non compare tra i frammenti finali, potrebbe avere escluso un’alternativa durante la ricerca, orientato una query o condizionato una sintesi. Ricostruire selezione, ordinamento, alternative e risultati dalla base consentita. Se un modello vede ancora la storia originale e potrebbe ricostruire proprio l’ipotesi vietata, usare un’aggregazione neutra o un percorso che non trasferisca quelle premesse. Un’istruzione testuale di ignorarle non basta come garanzia.

<a id="c09-16"></a>

## C09-16 · Ritiro selettivo e prove alternative

Usare la struttura di [R01](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r01-ritiro). A è il programma del corso, B una conferma indipendente del docente, C la copertura corrente dell’agenda, D una vecchia sintesi del programma A. Si assume che A e B siano ciascuna sufficiente per l’orario quando ammessa.

| Conclusione | Dipendenza minima | Ritiro di A |
|---|---|---|
| «Nel programma era scritto 18» | A e il passaggio esatto. | Nessuna citazione recuperata da D. |
| «La lezione è alle 18» | A oppure B, attuale e sufficiente. | Nuova verifica su B. Il testo generato con A non diventa indipendente cambiando soltanto la citazione. |
| «La lezione è compatibile con il calendario» | Una fonte sufficiente per l’orario insieme a C, con durata e condizioni coerenti. | Ricalcolare con B e C. Se manca C resta possibile parlare solo dell’orario. |
| «Il corso è il migliore fra tutti quelli disponibili» | Insieme di confronto coperto, criteri, dati e versioni pertinenti. | Riesaminare universo e ordinamento. Un’alternativa prima esclusa può cambiare il risultato. |
| «La persona si è iscritta» | Ricevuta o rilettura del servizio competente. | Nessuna combinazione di A, B, C e D dimostra l’effetto. |

Distinguere supporti alternativi, requisiti congiunti e dipendenze di popolazione. Per conteggi, negazioni e graduatorie conservare anche il perimetro da cui dipendono omissioni e assenze. Non usare una formula di provenienza per query positive come se risolvesse da sola giudizi, negazioni, permessi o conoscenza generata.

**Perimetro Timeline.** La lettura autorizzata del singolo orario usa la collocazione corrente, risolvendo gli intervalli locali mobili nel fuso dell’agenda. Per valutare una sovrapposizione serve anche la copertura della giornata della stessa persona, sessione e zona. Identità della pianificazione, versione e intervallo devono coincidere in una sola registrazione. Se manca questa seconda prova, sospendere il confronto. Le due letture della stessa pianificazione hanno una radice comune. L’importazione del programma e la conferma autonoma del docente restano rinviate.

### Eliminare una correzione non equivale a ripristinare il vecchio valore

Se un orario è stato superato e successivamente si elimina la fonte che indicava il nuovo valore, distinguere tre casi. Una sospensione a termine lascia tornare la base ancora valida alla propria scadenza. Una rettifica che aveva invalidato il vecchio significato non lo rende di nuovo vero con la sua eliminazione. Una revoca esplicita di tutte le preferenze non deve riattivare una versione precedente o una copia. Quando è lecito conservare la sola condizione di superamento, usarla per impedire il ripiego. Se manca una base affidabile per ricostruire il valore corrente, lasciare il campo ignoto e risolverlo solo quando serve.

### Sequenza di ritiro

1. **Rendere efficace la disposizione.** Il proprietario registra il perimetro e cambia la generazione pertinente. Da quel confine ogni operazione successiva deve verificare il controllo corrente. Se manca un riscontro di commit, non dichiarare completato il ritiro.
2. **Bloccare gli usi.** Escludere da accesso diretto pertinente, ricerca, composizione H08, estrattori, riordinamento, profili, stime, proposte e uscite pendenti. Interrompere il lavoro superato dove possibile. Un destinatario che ha già ricevuto il dato richiede trattamento storico onesto.
3. **Classificare i derivati.** Eliminare o rendere indisponibili copie e sintesi dipendenti. Ricalcolare su fonti residue sufficienti le proiezioni miste. Se non separabili, mantenerle escluse. Verificare la base autonoma di oggetti e incarichi prima di lasciarli attivi.
4. **Rimuovere le copie governate.** Ogni archivio registra responsabilità, generazione, stato del tentativo e riscontro. Comprendere indici, vettori, cache, copie tecniche, materiale esportato verso destinatari governabili e ubicazioni note dei dati. La possibilità di cancellazione presso un terzo dipende dalle sue capacità e dal contratto ammesso.
5. **Riconciliare.** Una verifica ripetibile individua derivati ormai inammissibili anche se un evento è perso. Verificare nuove generazioni, indicizzatori riavviati e ripristini. L’assenza da una ricerca approssimata non ne certifica la cancellazione.
6. **Restituire l’esito.** Distinguere riuso bloccato, pulizia in corso, rimozione confermata nel perimetro verificato, oggetti autonomi rimasti, eventuali limitazioni e azioni separate. Una conferma di cancellazione logica non garantisce da sola la scomparsa istantanea da tutte le copie.

Nel connettore di calendario il ritiro chiude la generazione e svuota la vista locale, il caricamento intermedio e i canali locali. Le ricevute degli effetti restano separate. La mancanza di una capacità attestata di cancellazione remota lascia l’esito remoto non confermato. Ripetere il ritiro non riapre la sessione.

### Esempio di riscontro consentito

> Ho escluso questa informazione dai suggerimenti. La rimozione delle copie di ricerca è ancora in corso. L’attività di venerdì e la regola che avevi salvato separatamente restano disponibili. Puoi gestirle dalle rispettive schede.

Usare questo messaggio solo se ogni affermazione è verificata e le schede esistono. In caso di ritiro esteso che include la regola autonoma, indicare il suo esito effettivo. L’utente non deve ricorrere alla ricerca testuale nelle vecchie chat per correggere un oggetto oggi autonomo.

<a id="c09-17"></a>

## C09-17 · Ricostruzione, migrazioni e recupero

| Guasto o variazione | Protezione necessaria | Criterio di ripresa |
|---|---|---|
| Worker già in volo al momento dell’oblio | Confrontare versione e generazione nel confine di commit. Se superate, scartare. | Una nuova elaborazione è ammessa solo sulla base superstite. |
| Nuovo job riparte dalla storia grezza | Rispettare esclusioni per elemento e limite storico di azzeramento anche sul contesto precedente usato dall’estrattore. | Nessuna porzione ritirata rientra come materiale ausiliario. |
| Purga interrotta o evento di invalidazione perso | Stato tecnico riprendibile e riconciliazione indipendente dalla consegna singola. | Copia esclusa finché verificata o rimossa. L’assenza di messaggi in coda non basta. |
| Indice ricostruito con nuovo modello | Costruire una nuova generazione isolata, recuperare modifiche e soppressioni intervenute, verificare copertura e commutare atomicamente il riferimento attivo. | Ogni richiesta usa una sola generazione coerente. Non ripiegare su quella vecchia se non rispetta i controlli attuali. |
| Backup anteriore a una cancellazione | Ripristinare prima le autorità, riconciliare i ritiri successivi con una base indipendente affidabile, poi riallineare derivati e code. | Bloccare il servizio interessato se non si può dimostrare la corretta applicazione delle esclusioni. |
| Provider remoto opaco o non raggiungibile | Rendere indisponibile la vecchia sessione, evitare il reinvio, seguire la procedura di rimozione prevista. | Nuova vista da fonti correnti. Non dichiarare cancellazione remota priva di conferma. |
| Sostituzione dell’algoritmo di normalizzazione | Migrare anche regole di equivalenza, controlli, rifiuti e corrispondenze tra famiglie. | La nuova versione non deve permettere un significato precedentemente vietato. |

**Percorso PostgreSQL del candidato.** La ricerca privata richiede una catena viva fino alla radice prima di ammettere risultati e contesto adiacente. Una cancellazione intermedia interrompe anche la scansione degli argomenti per le sintesi. La costruzione concorrente dell’indice usa la visibilità delle righe canoniche, indipendentemente da una notifica applicativa. La [riapertura locale](../../../../apps/backend/src/dante/modules/memory/evidence.py) verifica un riscontro indipendente sullo stato delle fonti e sui controlli. La versione 5 comprende identità e titolo della conversazione, dati di ammissione del turno e bersaglio della proposta. I riscontri precedenti non autorizzano la riapertura. La custodia indipendente e il ripristino operativo restano da qualificare.

Il [registro di recupero presente in main](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/recovery/suppression_ledger.py#L1-L32) è dedicato alla riconciliazione in caso di disastro e alla famiglia MaterialStateRef. Non assumerlo automaticamente come registro dei controlli di memoria. H19, H20 e H24 devono precisare quali controlli necessitano di sopravvivenza indipendente al ripristino, con quale proprietario e per quali copie. In assenza di tale meccanismo una famiglia che non può prevenire il ritorno di dati ritirati resta esclusa dalla persistenza.

La memoria qui progettata agisce sui dati applicativi e sui loro derivati. Non introduce addestramento sui contenuti personali. Un futuro uso dei dati per addestramento aprirebbe un problema di trattamento e ritiro ulteriore che non può essere dichiarato risolto dalla cancellazione di un indice.

**Raccordo con H19–H22.** Per la propagazione dei ritiri, il ciclo di vita dei dati e la ripresa dopo revoca consultare [C19-08](19-persistenza.md#c19-08) e [C20-06](20-accesso.md#c20-06).
