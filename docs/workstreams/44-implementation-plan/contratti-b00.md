# B00 · Confronto con i contratti del 43

[Audit](b00.md) · [Componenti e prove richieste](componenti.md) · [Scenari, varianti e blocchi proprietari](copertura.md) · [Profili trasversali](../../architecture/ai/43-low-level-design/profili-operativi.md)

H01–H04 e i dieci AI-REQ sono valutati in [B00](b00.md). Per H05–H26 ogni riga rinvia al testo integrale del contratto e al gruppo che possiede la differenza. Le sigle S (riscontro statico circoscritto), P (parziale), A (incompatibile nel ruolo indicato), N (funzione mancante nel perimetro esaminato) e U (non dimostrabile dalla sola ispezione) riguardano il contratto complessivo. Una funzione locale può essere mantenuta pur soddisfacendo solo parte del contratto. I 484 scenari e le 50 varianti sono tutti da dimostrare sulla nuova composizione. La colonna AC è una guida alla lettura. Per H05–H09 le associazioni ai 144 casi sono ricostruite in questo audit dal comportamento richiesto e possono ripetersi fra contratti. Per H10–H26 si conservano i riferimenti espliciti dei 340 casi del catalogo. Le [varianti](../../architecture/ai/43-low-level-design/raccordi-casi.md) seguono il caso di origine. Il gruppo collega a file, proprietario, dipendenze, intervento, regressioni e limite di rientro. Per le relazioni da recuperare vedere la [mappa dei dati](riscontri-b00.md#relazioni). Nessuno scenario è qualificato con questa matrice.

## [H05 · Incarico](../../architecture/ai/43-low-level-design/profili-operativi.md#h05)

Una fascia leggibile non costituisce una promessa server. Servono le transazioni T1–T4.

[AC05-01–AC05-20](../../architecture/ai/43-low-level-design/05-accettazione.md#casi) · [B02](blocchi.md#b02), [B07](blocchi.md#b07)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C05-01 · Richiesta risolta](../../architecture/ai/43-low-level-design/05-contratti.md#c05-01) | P | [G07](componenti.md#g07) · [G06](componenti.md#g06) | admit distingue zona e citazione. Non risolve insieme intervallo, durata continua, divieti e termine dell’avviso. | AC05-01, AC05-02, AC05-17 |
| [C05-02 · Lettura di disponibilità](../../architecture/ai/43-low-level-design/05-contratti.md#c05-02) | A | [G21](componenti.md#g21) · [G20](componenti.md#g20) | ask_day risponde per giorno. Il suo testo non può valere come WINDOW o NO_WINDOW su tutti i predicati e le fonti della richiesta. | AC05-01, AC05-04, AC05-05 |
| [C05-03 · Comandi e letture del servizio incarichi](../../architecture/ai/43-low-level-design/05-contratti.md#c05-03) | N | [G20](componenti.md#g20) | Le quattro POST di Chat non ammettono, elencano o fermano un incarico con ricevuta indipendente. | AC05-03 (V01, V02), AC05-07, AC05-13, AC05-16, AC05-19 (V25), AC05-20 |
| [C05-04 · Riscontro composito e pubblicazione](../../architecture/ai/43-low-level-design/05-contratti.md#c05-04) | N | [G20](componenti.md#g20) | ChatReceipt descrive il turno. Mancano esito della condizione, esito di ammissione e identità della card privata unica. | AC05-04, AC05-09, AC05-14, AC05-15 |
| [C05-05 · Proprietà e stati](../../architecture/ai/43-low-level-design/05-esecuzione.md#c05-05) | N | [G25](componenti.md#g25) | chat_turn non conserva mandato, griglia, lacune e avanzamento separati dalla chat. | AC05-06 (V45), AC05-08, AC05-10, AC05-11, AC05-18, AC05-19 (V25) |
| [C05-06 · Transazioni e protezione dai risultati tardivi](../../architecture/ai/43-low-level-design/05-esecuzione.md#concorrenza) | N | [G25](componenti.md#g25) | Il commit di send e la ripresa del turno non realizzano T1–T4 con generazione e controllo finale concorrente. | AC05-03 (V01, V02), AC05-05, AC05-06 (V45), AC05-07, AC05-09, AC05-10, AC05-11, AC05-12, AC05-13, AC05-20 |

## [H06 · Regia](../../architecture/ai/43-low-level-design/profili-operativi.md#h06)

La decisione è vincolata al turno e alla prima risposta locale. Mancano dipendenze persistibili tra clausole.

[AC06-01–AC06-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac06) · [B03](blocchi.md#b03)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C06-01 · Ammettere il turno](../../architecture/ai/43-low-level-design/06-regia.md#c06-01) | P | [G06](componenti.md#g06) | admit lega busta, account e ramo. Manca il legame della singola parte con versione e comando indipendente. | AC06-03, AC06-08, AC06-13, AC06-14 |
| [C06-02 · Rappresentazione delle parti](../../architecture/ai/43-low-level-design/06-regia.md#c06-02) | A | [G06](componenti.md#g06) | La precedenza reading, action, preference, frame, dialogo seleziona un esito. Può perdere divieti e parti residue se usata come grafo. | AC06-03, AC06-04, AC06-05, AC06-06, AC06-07, AC06-08, AC06-15 |
| [C06-03 · Copertura e scelta del percorso](../../architecture/ai/43-low-level-design/06-regia.md#c06-03) | P | [G06](componenti.md#g06) | Riconoscitori e dispatch specializzati non verificano la copertura di ogni parte prima di scegliere P1, P2 o P3. | AC06-01, AC06-02 (V05), AC06-04, AC06-06, AC06-07, AC06-08, AC06-15 |
| [C06-04 · P3 e correzioni concorrenti](../../architecture/ai/43-low-level-design/06-regia.md#c06-04) | A | [G06](componenti.md#g06) | Sostituire la testa del ramo non rettifica le sole dipendenze operative né protegge una revisione ACTIVE contesa. | AC06-09, AC06-10, AC06-11, AC06-12, AC06-13 |
| [C06-05 · Passaggio al dominio e al turno successivo](../../architecture/ai/43-low-level-design/06-regia.md#c06-05) | P | [G06](componenti.md#g06) | Il seguito giornaliero risale ai turni precedenti. Manca un passaggio tipizzato che rispetti anche lo stop dopo il riepilogo. | AC06-01, AC06-02 (V05), AC06-05, AC06-11, AC06-12, AC06-14, AC06-16 |

## [H07 · Interpretazione](../../architecture/ai/43-low-level-design/profili-operativi.md#h07)

Il frame specializzato non copre il profilo completo di domanda più avviso. Il gateway non concede effetti.

[AC07-01–AC07-16](../../architecture/ai/43-low-level-design/06-07-accettazione.md#ac07) · [B02](blocchi.md#b02), [B03](blocchi.md#b03)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C07-01 · Vista di interpretazione](../../architecture/ai/43-low-level-design/07-contratti.md#c07-01) | P | [G09](componenti.md#g09) | context e frame limitano il testo. Mancano segmenti ammessi con ruolo, origine e portata per la domanda composta. | AC07-08, AC07-09, AC07-15 |
| [C07-02 · Schema proposto per una domanda e al massimo un avviso](../../architecture/ai/43-low-level-design/07-contratti.md#c07-02) | A | [G07](componenti.md#g07) | L’estrazione Timeline mascherata ha un altro schema. Non rappresenta insieme domanda e avviso condizionale. | AC07-01, AC07-05, AC07-06 (V06) |
| [C07-03 · Vincoli semantici oltre lo schema](../../architecture/ai/43-low-level-design/07-contratti.md#c07-03) | P | [G07](componenti.md#g07) | frame.resolve vincola la singola operazione. Manca la verifica di ruoli temporali, negazioni e traccia delle parti H05. | AC07-01, AC07-02, AC07-03, AC07-04, AC07-09 |
| [C07-04 · Costruzione della richiesta interna](../../architecture/ai/43-low-level-design/07-contratti.md#c07-04) | P | [G07](componenti.md#g07) | Il server costruisce ChatSend e rilegge l’identità. Manca la normalizzazione verificata del mandato a partire dai segmenti. | AC07-02, AC07-03, AC07-04, AC07-15, AC07-16 |
| [C07-05 · Adattatore e controlli in ordine](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-05) | A | [G08](componenti.md#g08) | safe_answer e il parser dell’operazione corrente non realizzano la catena di controlli specifica di H05. | AC07-05, AC07-06 (V06), AC07-07, AC07-08 |
| [C07-06 · Richieste di strumento e risultati fuori ordine](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-06) | N | [G27](componenti.md#g27) | La corrispondenza fra risposta e attempt in complete non correla letture concorrenti di strumenti e revisioni. | AC07-10, AC07-11 (V04), AC07-12 |
| [C07-07 · Comporre la risposta](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-07) | P | [G06](componenti.md#g06) | complete pubblica una risposta o la trattiene. Mancano esiti distinti di lettura, ammissione e recupero dopo stop. | AC07-07, AC07-11 (V04), AC07-12, AC07-13 (V03), AC07-14 |
| [C07-08 · Diagnosi minima e dipendenze da H08](../../architecture/ai/43-low-level-design/07-esecuzione.md#c07-08) | P | [G26](componenti.md#g26) | Esiti e latenza di turno non spiegano per parte quale prova o autorizzazione sia mancata. | AC07-07, AC07-08, AC07-14, AC07-16 |

## [H08 · Contesto](../../architecture/ai/43-low-level-design/profili-operativi.md#h08)

Impronta del ramo e selezione autorizzata sono riutilizzabili. Vista presentata, revoca transitiva e prova completa per destinatario mancano.

[AC08-01–AC08-40](../../architecture/ai/43-low-level-design/08-accettazione.md#casi) · [B02](blocchi.md#b02), [B03](blocchi.md#b03), [B09](blocchi.md#b09)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C08-01 · Dal lavoro al fabbisogno](../../architecture/ai/43-low-level-design/08-contratti.md#c08-01) | P | [G09](componenti.md#g09) | context seleziona storia per il dialogo. Non esprime bisogni distinti per fatto, consiglio e registrazione. | AC08-06, AC08-08, AC08-11, AC08-12, AC08-13 |
| [C08-02 · Dichiarare la prova necessaria](../../architecture/ai/43-low-level-design/08-contratti.md#c08-02) | P | [G09](componenti.md#g09) | La richiesta giornaliera ha data e zona. Mancano requisiti espliciti su copertura, tempo di conoscenza e scenario. | AC08-10, AC08-13, AC08-14, AC08-15, AC08-16, AC08-17 |
| [C08-03 · Acquisizione, verifica e conflitti](../../architecture/ai/43-low-level-design/08-contratti.md#c08-03) | P | [G09](componenti.md#g09) | unchanged confronta le origini usate. Non chiude intervalli vuoti, discendenze comuni e conflitti fra fonti. | AC08-05, AC08-10, AC08-17, AC08-18, AC08-19, AC08-20 |
| [C08-04 · Quando si può procedere](../../architecture/ai/43-low-level-design/08-contratti.md#c08-04) | P | [G09](componenti.md#g09) | I rifiuti locali non valutano per singola conclusione se la lacuna sia decisiva. | AC08-02, AC08-06, AC08-15, AC08-16, AC08-17, AC08-20 |
| [C08-05 · Sequenza applicativa](../../architecture/ai/43-low-level-design/08-composizione.md#c08-05) | P | [G09](componenti.md#g09) | Preparazione e verifica prima dell’uscita non governano acquisizioni parallele, progresso e budget cumulativo. | AC08-07, AC08-08, AC08-29, AC08-30 |
| [C08-06 · Unità indivisibili, selezione e ordine](../../architecture/ai/43-low-level-design/08-composizione.md#c08-06) | P | [G09](componenti.md#g09) | La storia limitata non prova che eccezioni, divieti e coppie chiamata–risultato rimangano indivisibili. | AC08-09, AC08-21, AC08-22, AC08-26 |
| [C08-07 · Verifica del budget effettivo](../../architecture/ai/43-low-level-design/08-composizione.md#c08-07) | P | [G09](componenti.md#g09) | I massimi Home non provano il costo serializzato di ogni destinazione né autorizzano un contatore remoto. | AC08-21, AC08-22, AC08-23, AC08-25, AC08-28 |
| [C08-08 · Ultima verifica e protezione dai tagli successivi](../../architecture/ai/43-low-level-design/08-composizione.md#c08-08) | P | [G09](componenti.md#g09) | Il controllo di origine non confronta le prove necessarie con quanto resta dopo ogni proiezione o cambio di rotta. | AC08-09, AC08-24, AC08-25, AC08-27 |
| [C08-09 · Identificare ciò che la persona ha visto](../../architecture/ai/43-low-level-design/08-continuita.md#c08-09) | A | [G05](componenti.md#g05) | Testa, quote e ordine del piano non attestano su quale superficie e in quale ordine siano apparse le opzioni. | AC08-01, AC08-02, AC08-03, AC08-04, AC08-05, AC08-07 |
| [C08-10 · Compressione e riuso](../../architecture/ai/43-low-level-design/08-continuita.md#c08-10) | P | [G09](componenti.md#g09) | Il riuso della storia è limitato. Mancano dipendenze verificabili di sintesi, prefissi e generazioni derivate. | AC08-08, AC08-09, AC08-26, AC08-36, AC08-37 |
| [C08-11 · Dal controllo d’accesso al riscontro](../../architecture/ai/43-low-level-design/08-continuita.md#c08-11) | P | [G09](componenti.md#g09) | La sessione e l’ammissibilità Home non coprono l’effetto congiunto di frammenti, strumenti e destinatari. | AC08-27, AC08-28, AC08-31, AC08-32, AC08-33, AC08-34, AC08-35 |
| [C08-12 · Revoca, rettifica ed eliminazione durante il lavoro](../../architecture/ai/43-low-level-design/08-continuita.md#c08-12) | P | [G18](componenti.md#g18) | Stop, delete e controllo degli stamp non propagano il ritiro lungo tutti i derivati e le uscite forse partite. | AC08-07, AC08-18, AC08-35, AC08-36, AC08-37, AC08-38 |
| [C08-13 · Osservabilità e passaggio a H09](../../architecture/ai/43-low-level-design/08-continuita.md#c08-13) | N | [G26](componenti.md#g26) | Manca il riscontro minimo per distinguere contenuto disponibile, realmente usato, esposto e scelto. | AC08-38, AC08-39, AC08-40 |

## [H09 · Memoria](../../architecture/ai/43-low-level-design/profili-operativi.md#h09)

Il protocollo di sostituzione del record non è una patch per campo. Mantenere il significato delle omissioni e nessuna promozione a consenso.

[AC09-01–AC09-52](../../architecture/ai/43-low-level-design/09-accettazione.md#casi) · [B08](blocchi.md#b08)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C09-01 · Separare le decisioni](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-01) | P | [G17](componenti.md#g17) · [G18](componenti.md#g18) | preference tratta comandi espliciti. Manca la separazione fra elaborazione temporanea, conservazione, uso e mutazione operativa. | AC09-01, AC09-04, AC09-11, AC09-12 |
| [C09-02 · Da testo libero a candidato verificabile](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-02) | P | [G17](componenti.md#g17) · [G18](componenti.md#g18) | declaration e titolo univoco non distinguono tutte le modalità, i soggetti e le fonti della frase mista. | AC09-01, AC09-02, AC09-03, AC09-07, AC09-08, AC09-09 |
| [C09-03 · Ammissione per famiglia](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-03) | N | [G17](componenti.md#g17) · [G18](componenti.md#g18) | La sola activity_preference non offre regole di ammissione per le diverse famiglie di conoscenza. | AC09-01, AC09-05, AC09-08, AC09-09, AC09-10, AC09-12 |
| [C09-04 · Quando chiedere e come rispondere](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-04) | P | [G17](componenti.md#g17) · [G18](componenti.md#g18) | La conferma prima del salvataggio è specifica dell’attività. Non decide per famiglia quando chiarire, agire o astenersi. | AC09-05, AC09-06, AC09-07, AC09-11, AC09-12 |
| [C09-05 · Identità, dimensione e tempo](../../architecture/ai/43-low-level-design/09-regole.md#c09-05) | P | [G17](componenti.md#g17) · [G18](componenti.md#g18) | Attività, zona e intervallo sono presenti. Mancano identità per campo e storia separata di validità e conoscenza. | AC09-13 (V10), AC09-18, AC09-20, AC09-21, AC09-22, AC09-23, AC09-24 |
| [C09-06 · Modifica parziale e sospensione](../../architecture/ai/43-low-level-design/09-regole.md#c09-06) | A | [G17](componenti.md#g17) · [G18](componenti.md#g18) | DELETE e INSERT sostituiscono il livello intero. Un valore omesso ricade sulla base e non esprime sospensione. | AC09-13 (V10), AC09-14, AC09-15, AC09-16, AC09-17 |
| [C09-07 · Applicabilità e precedenza](../../architecture/ai/43-low-level-design/09-regole.md#c09-07) | P | [G17](componenti.md#g17) · [G18](componenti.md#g18) | applicable combina i campi per giorno. Mancano prevalenza degli ambiti sovrapposti e conflitti alla specifica occorrenza. | AC09-17, AC09-18, AC09-19, AC09-20, AC09-21, AC09-22 |
| [C09-08 · Compatibilità con il candidato e percorso di evoluzione](../../architecture/ai/43-low-level-design/09-regole.md#c09-08) | A | [G17](componenti.md#g17) · [G18](componenti.md#g18) | Una riga combinata storica non identifica una patch. Importarla come modifica selettiva cambierebbe la regola. | AC09-13 (V10), AC09-14, AC09-16, AC09-23, AC09-24 |
| [C09-09 · Identità e indipendenza delle prove](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-09) | N | [G18](componenti.md#g18) | Manca il legame fra fonte, radice ed episodio che distingue copie, eventi distinti e scelte forzate. | AC09-29, AC09-30, AC09-31, AC09-34 (V46) |
| [C09-10 · Scritture, ripetizioni e concorrenza](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-10) | P | [G18](componenti.md#g18) | memory_revision e replay del turno proteggono il ramo locale. Mancano ricevuta per campo e avanzamento riconciliabile. | AC09-06, AC09-25, AC09-26, AC09-27, AC09-28, AC09-35 |
| [C09-11 · Stati separati e rivalutazione](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-11) | N | [G18](componenti.md#g18) | Non esiste un ciclo separato per ipotesi, adozione verificata, applicabilità e rivalutazione. | AC09-03, AC09-32, AC09-33, AC09-35, AC09-36 |
| [C09-12 · Riuso con H08, H10, H11 e H14](../../architecture/ai/43-low-level-design/09-consolidamento.md#c09-12) | P | [G18](componenti.md#g18) | La lettura combinata usa regole esplicite. Non rivaluta sostegni e scopo per ricerca, stima e iniziativa. | AC09-05, AC09-10, AC09-31, AC09-32, AC09-34 (V46), AC09-38 |
| [C09-13 · Cosa deve poter vedere e cambiare la persona](../../architecture/ai/43-low-level-design/09-controllo.md#c09-13) | P | [G18](componenti.md#g18) | L’ispezione legge fino a 101 record e ne mostra 100. Manca un inventario riprendibile con prova di completezza. | AC09-23, AC09-24, AC09-39 (V09), AC09-51, AC09-52 |
| [C09-14 · Significato dei comandi](../../architecture/ai/43-low-level-design/09-controllo.md#c09-14) | P | [G18](componenti.md#g18) | Pausa e oblio per attività non distinguono esclusione del singolo uso, divieto di acquisizione e ritiro per campo. | AC09-04, AC09-15, AC09-16, AC09-37, AC09-38, AC09-39 (V09), AC09-46 |
| [C09-15 · Impedire che una deduzione rifiutata ritorni](../../architecture/ai/43-low-level-design/09-controllo.md#c09-15) | N | [G18](componenti.md#g18) | Nessun blocco semantico separa una deduzione respinta da una nuova dichiarazione autonoma. | AC09-40, AC09-41, AC09-42 |
| [C09-16 · Ritiro selettivo e prove alternative](../../architecture/ai/43-low-level-design/09-controllo.md#c09-16) | N | [G18](componenti.md#g18) | Mancano dipendenze per asserzione per ricalcolare solo quanto ancora sostenibile dopo il ritiro. | AC09-43, AC09-44, AC09-45 (V11), AC09-46, AC09-47 |
| [C09-17 · Ricostruzione, migrazioni e recupero](../../architecture/ai/43-low-level-design/09-controllo.md#c09-17) | N | [G18](componenti.md#g18) | Nessuna barriera di riapertura di memoria e indice ricostruiti da una copia precedente alla cancellazione. | AC09-35, AC09-48, AC09-49, AC09-50, AC09-51 |

## [H10 · Ricerca](../../architecture/ai/43-low-level-design/profili-operativi.md#h10)

Famiglie di ricerca e selezione di testo non certificano la completezza di una fonte. Integrazioni documentali restano condizionali.

[AC10-01–AC10-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac10) · [B09](blocchi.md#b09)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C10-01 · Piano di prova per bisogno](../../architecture/ai/43-low-level-design/10-prove.md#c10-01) | P | [G10](componenti.md#g10) | SearchFamilyRegistry delimita famiglie ammissibili. Manca un EvidencePlan che richieda tutte le fonti necessarie o alternative sufficienti, comprese le eccezioni. | AC10-01, AC10-02 |
| [C10-02 · Traduzione verso le fonti e chiusura](../../architecture/ai/43-low-level-design/10-prove.md#c10-02) | P | [G10](componenti.md#g10) | Le garanzie dichiarate dalla famiglia non misurano la copertura ottenuta in ogni SourceSlice. Un cursore perso impedisce di chiudere l’assenza. | AC10-03, AC10-04, AC10-05, AC10-06, AC10-07, AC10-08 |
| [C10-03 · Ricerca libera riproducibile](../../architecture/ai/43-low-level-design/10-prove.md#c10-03) | P | [G11](componenti.md#g11) | Ricerca nella libreria e ranking di conversazione non realizzano R1 riproducibile sull’universo ammesso. R2 resta condizionato al confronto B. | AC10-09, AC10-10, AC10-11 |
| [C10-04 · Asserzioni e passaggio a H08](../../architecture/ai/43-low-level-design/10-prove.md#c10-04) | P | [G11](componenti.md#g11) | I riferimenti di retrieval non attestano per ogni asserzione versione, eccezioni e compatibilità della prova consegnata al contesto. | AC10-12, AC10-13 |
| [C10-05 · Ciclo di vita dell’indice](../../architecture/ai/43-low-level-design/10-prove.md#c10-05) | N | [G11](componenti.md#g11) | Nessuna generazione attiva dell’indice personale con controllo di revisione, lacune e ritiro alla lettura. | AC10-14, AC10-15, AC10-16 |
| [C10-06 · Fonti documentali condizionali](../../architecture/ai/43-low-level-design/10-prove.md#c10-06) | N | [G11](componenti.md#g11) | Il testo della chat non offre ingestione documentale autorizzata, isolamento e copertura delle parti. Rispettare le condizioni di attivazione. | AC10-17, AC10-18, AC10-19 |
| [C10-07 · Diagnosi per il confronto già previsto](../../architecture/ai/43-low-level-design/10-prove.md#c10-07) | N | [G11](componenti.md#g11) | Il laboratorio non registra nel percorso reale le cause di mancato recupero necessarie per aprire il confronto B. | AC10-20 |

## [H11 · Apprendimento](../../architecture/ai/43-low-level-design/profili-operativi.md#h11)

Una preferenza dichiarata offre parte del contesto E0. Mancano popolazione confrontabile e prova delle scelte.

[AC11-01–AC11-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac11) · [B10](blocchi.md#b10)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C11-01 · Osservazioni ammissibili](../../architecture/ai/43-low-level-design/11-stime.md#c11-01) | N | [G19](componenti.md#g19) | Session e Actual attestano fatti nativi. Manca una decisione sulla loro ammissibilità come osservazioni per una stima. | AC11-01, AC11-02, AC11-03, AC11-04 |
| [C11-02 · Contratto di confronto](../../architecture/ai/43-low-level-design/11-stime.md#c11-02) | N | [G19](componenti.md#g19) | Né la scelta numerata né il piano memorizzano popolazione, controparte e criteri di comparabilità dell’esperienza. | AC11-05, AC11-06, AC11-07, AC11-08, AC11-09 |
| [C11-03 · E0 ed E1](../../architecture/ai/43-low-level-design/11-stime.md#c11-03) | P | [G19](componenti.md#g19) | Le preferenze esplicite alimentano una lettura circoscritta. Manca E1 con misura, denominatore, mancanti ed esclusioni. | AC11-10, AC11-11, AC11-12 |
| [C11-04 · E2 come spareggio reversibile](../../architecture/ai/43-low-level-design/11-stime.md#c11-04) | N | [G19](componenti.md#g19) | La conferma non dimostra due alternative equivalenti, fattibili, effettivamente offerte e scelte liberamente. In assenza di prova lo spareggio resta neutro. | AC11-13 (V13), AC11-14, AC11-15 |
| [C11-05 · Fasi temporali, invalidazione e riuso](../../architecture/ai/43-low-level-design/11-stime.md#c11-05) | N | [G19](componenti.md#g19) | Manca la gestione delle fasi di validità di una stima e dei sostegni invalidati dopo un cambiamento. | AC11-16, AC11-17, AC11-18 |
| [C11-06 · Scoperta e prova di utilità](../../architecture/ai/43-low-level-design/11-stime.md#c11-06) | N | [G19](componenti.md#g19) | Nessun percorso separa scoperta e valutazione successiva dell’utilità su osservazioni indipendenti. | AC11-19, AC11-20 |

## [H12 · Criteri](../../architecture/ai/43-low-level-design/profili-operativi.md#h12)

Le opzioni settimanali sono un confronto ristretto. Si devono distinguere metodo, obiettivo e sensibilità.

[AC12-01–AC12-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac12) · [B10](blocchi.md#b10), [B11](blocchi.md#b11)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C12-01 · Identità del criterio e base di calcolo](../../architecture/ai/43-low-level-design/12-criteri.md#c12-01) | N | [G19](componenti.md#g19) | La funzione obiettivo settimanale non registra un criterio personale versionato e la sua base per famiglia. | AC12-01, AC12-02, AC12-03, AC12-04 |
| [C12-02 · Risultati per famiglia](../../architecture/ai/43-low-level-design/12-criteri.md#c12-02) | P | [G19](componenti.md#g19) | Il piano confronta carico e stabilità nel suo dominio. Mancano esiti distinti per gli altri tipi di decisione. | AC12-05, AC12-06, AC12-07, AC12-08, AC12-09 |
| [C12-03 · Informazione mancante e domanda minima](../../architecture/ai/43-low-level-design/12-criteri.md#c12-03) | P | [G07](componenti.md#g07) | I chiarimenti sui parametri Timeline non isolano la sola informazione capace di cambiare l’ordine delle alternative. | AC12-10, AC12-11, AC12-12, AC12-13 |
| [C12-04 · Passaggio al pianificatore e ritorno](../../architecture/ai/43-low-level-design/12-criteri.md#c12-04) | P | [G23](componenti.md#g23) | snapshot e preview legano una proposta ai dati nativi. Manca lo scambio esplicito tra criteri, fattibilità e costi di opportunità. | AC12-14, AC12-15 |
| [C12-05 · Ordinamento e sensibilità](../../architecture/ai/43-low-level-design/12-criteri.md#c12-05) | P | [G19](componenti.md#g19) | L’ordinamento del solver è circoscritto. Manca la verifica di dominanza, equivalenza e sensibilità a ipotesi diverse. | AC12-16, AC12-17, AC12-18 |
| [C12-06 · Pubblicazione e revisione dell’esito](../../architecture/ai/43-low-level-design/12-criteri.md#c12-06) | P | [G23](componenti.md#g23) | La conferma rivaluta un piano. La risposta non separa tutte le dimensioni dell’esito e il loro riesame successivo. | AC12-19, AC12-20 |

## [H13 · Piano](../../architecture/ai/43-low-level-design/profili-operativi.md#h13)

Il controllo indipendente locale è utile. Manca la prova generale della necessità su perimetro completo e attuale.

[AC13-01–AC13-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac13) · [B06](blocchi.md#b06), [B11](blocchi.md#b11)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C13-01 · Problema immutabile e controllo di completezza](../../architecture/ai/43-low-level-design/13-piani.md#c13-01) | P | [G23](componenti.md#g23) | Lo snapshot è limitato a fascia ripetuta, lavori e mosse supportati. Non certifica la completezza di un problema più ampio. | AC13-01, AC13-02, AC13-03 |
| [C13-02 · Tempo e disponibilità](../../architecture/ai/43-low-level-design/13-piani.md#c13-02) | P | [G21](componenti.md#g21) | I controlli su giorno, zona e occupazione non proteggono ogni alternativa rilevante fino al commit. | AC13-04, AC13-05 (V14), AC13-06, AC13-07 |
| [C13-03 · Modello verificabile delle due ore](../../architecture/ai/43-low-level-design/13-piani.md#c13-03) | P | [G22](componenti.md#g22) | Il solver con verifica indipendente copre un sottoinsieme. Una discretizzazione restrittiva non dimostra impossibilità sul dominio continuo. | AC13-08, AC13-09, AC13-10, AC13-11 |
| [C13-04 · Ricerca, stabilità e varianti](../../architecture/ai/43-low-level-design/13-piani.md#c13-04) | P | [G22](componenti.md#g22) | Stabilità e carico sono già confrontabili. Mancano le garanzie su varianti e copertura fuori dall’inviluppo settimanale. | AC13-12, AC13-13, AC13-14 |
| [C13-05 · «Solo se indispensabile»](../../architecture/ai/43-low-level-design/13-piani.md#c13-05) | N | [G23](componenti.md#g23) | Manca la coppia sul medesimo dominio fra testimone positivo e infattibilità controfattuale. Necessità di una mossa, di X, della trasformazione precisa e del minimo k sono tesi distinte. | AC13-15, AC13-16, AC13-17 |
| [C13-06 · Verifica indipendente e adozione](../../architecture/ai/43-low-level-design/13-piani.md#c13-06) | P | [G23](componenti.md#g23) | confirm ricontrolla la proposta. Non protegge l’intero insieme delle alternative che potrebbero smentire la necessità fino all’adozione. | AC13-18, AC13-19 |
| [C13-07 · Confronto tecnico residuo](../../architecture/ai/43-low-level-design/13-piani.md#c13-07) | N | [G30](componenti.md#g30) | Il confronto esaustivo ristretto non attua il confronto condizionale C sul problema esteso. | AC13-20 |

## [H14 · Proattività](../../architecture/ai/43-low-level-design/profili-operativi.md#h14)

Promemoria di dominio e polling di chat non realizzano il ciclo di osservazione e attenzione.

[AC14-01–AC14-20](../../architecture/ai/43-low-level-design/10-14-accettazione.md#ac14) · [B07](blocchi.md#b07), [B12](blocchi.md#b12)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C14-01 · Contratto di osservazione](../../architecture/ai/43-low-level-design/14-contatto.md#c14-01) | N | [G20](componenti.md#g20) | Il recuperatore Chat non conserva predicato, mandato, frequenza, termine e canale di un’osservazione. | AC14-01, AC14-02, AC14-03 |
| [C14-02 · Identità, revisione e novità](../../architecture/ai/43-low-level-design/14-contatto.md#c14-02) | N | [G20](componenti.md#g20) | Manca un’identità dell’occasione stabile fra segnali, revisioni e superfici. | AC14-04, AC14-05, AC14-06 |
| [C14-03 · Esempio di profilo successivo a H05](../../architecture/ai/43-low-level-design/14-contatto.md#c14-03) | N | [G28](componenti.md#g28) | Nessun profilo two_daytime_sessions. Non estendere implicitamente l’avviso singolo H05 a questa iniziativa. | AC14-07, AC14-08, AC14-09 |
| [C14-04 · Quando vale ancora la pena agire](../../architecture/ai/43-low-level-design/14-contatto.md#c14-04) | N | [G28](componenti.md#g28) | La scadenza del turno non misura l’utilità residua del contatto al momento della consegna. | AC14-10, AC14-11, AC14-12 (V27) |
| [C14-05 · Arbitraggio e budget](../../architecture/ai/43-low-level-design/14-contatto.md#c14-05) | N | [G28](componenti.md#g28) | Nessun arbitraggio tra occasioni concorrenti con budget di attenzione e silenzio per persona. | AC14-13, AC14-14, AC14-15 |
| [C14-06 · Effetto e recupero](../../architecture/ai/43-low-level-design/14-contatto.md#c14-06) | N | [G20](componenti.md#g20) | La pubblicazione in chat non offre commit di contatto, deduplica fra canali e recupero dopo esito dubbio. | AC14-16, AC14-17, AC14-18 |
| [C14-07 · Risposta della persona e governo dell’attenzione](../../architecture/ai/43-low-level-design/14-contatto.md#c14-07) | N | [G28](componenti.md#g28) | La lettura di un turno non è risposta al suggerimento. Mancano controlli di attenzione e sospensione per ambito. | AC14-19, AC14-20 |

## [H15 · Mandato](../../architecture/ai/43-low-level-design/profili-operativi.md#h15)

La conferma vincolata alla proposta non si estende per delega. Verificare tutte le conseguenze ammesse.

[AC15-01–AC15-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac15) · [B01](blocchi.md#b01), [B11](blocchi.md#b11), [B12](blocchi.md#b12)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C15-01 · Soggetto, capacità e perimetro](../../architecture/ai/43-low-level-design/15-mandati.md#c15-01) | P | [G03](componenti.md#g03) | Access e session_active vincolano la richiesta. Manca la capacità per singola conseguenza, attore delegato e perimetro. | AC15-01, AC15-02 |
| [C15-02 · Espansione delle conseguenze](../../architecture/ai/43-low-level-design/15-mandati.md#c15-02) | P | [G03](componenti.md#g03) | I gruppi di modifiche enumerano passi nativi. Manca l’espansione preventiva di tutti gli effetti, incluso il seguito. | AC15-03 (V08), AC15-04 (V07), AC15-05, AC15-06 |
| [C15-03 · Proposta e conferma della versione mostrata](../../architecture/ai/43-low-level-design/15-mandati.md#c15-03) | P | [G23](componenti.md#g23) | Il ticket verifica ramo e base. Manca una prova generale della versione mostrata e dell’accettazione distinta di una proposta nativa pendente. | AC15-07, AC15-08, AC15-09, AC15-10 |
| [C15-04 · Delega a risultato e iniziativa](../../architecture/ai/43-low-level-design/15-mandati.md#c15-04) | N | [G03](componenti.md#g03) | Nessun mandato a risultato con limiti, durata e iniziativa separata dai permessi sul dominio. | AC15-11, AC15-12, AC15-13 |
| [C15-05 · Verifica finale e scelta di percorso](../../architecture/ai/43-low-level-design/15-mandati.md#c15-05) | P | [G03](componenti.md#g03) | Le simulazioni locali sono distinte. Il registro deve impedire che PREVIEW_ONLY raggiunga request_schedule_move se può applicare o creare una proposta azionabile. | AC15-14, AC15-15 |
| [C15-06 · Quando una condizione è realmente garantibile](../../architecture/ai/43-low-level-design/15-mandati.md#c15-06) | N | [G23](componenti.md#g23) | Nessuna garanzia comune conserva condizione e alternative fino all’effetto. Il solo controllo del bersaglio lascia aperte altre modifiche. | AC15-16, AC15-17, AC15-18 |
| [C15-07 · Stop, correzione e operazioni inverse](../../architecture/ai/43-low-level-design/15-mandati.md#c15-07) | P | [G23](componenti.md#g23) | Lo stop sul running e l’inversione locale hanno ambiti ridotti. Occorrono identità e facoltà proprie per l’effetto inverso. | AC15-19, AC15-20 |

## [H16 · Esecuzione](../../architecture/ai/43-low-level-design/profili-operativi.md#h16)

Identità conversazionale, tentativi e salvataggio atomico locale coprono soltanto parti del ciclo. Mancano le ricevute autonome.

[AC16-01–AC16-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac16) · [B05](blocchi.md#b05), [B07](blocchi.md#b07), [B11](blocchi.md#b11)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C16-01 · Identità e vincoli di unicità](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-01) | P | [G25](componenti.md#g25) | Request scoped alla chat, chiavi dei passi e attempt non identificano la stessa conseguenza attraverso percorsi diversi. | AC16-01, AC16-02, AC16-03 |
| [C16-02 · Macchine a stati separate](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-02) | A | [G25](componenti.md#g25) | Lo stato unico del turno non rappresenta incarico, presa, effetto, uscita e riscontro indipendenti. | AC16-04 (V18), AC16-05, AC16-06 |
| [C16-03 · Ammissione, prenotazione e scadenza della presa](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-03) | N | [G20](componenti.md#g20) | Il claim dell’inferenza non prende un lavoro a scadenza con generazione e autorità revocabile. | AC16-07, AC16-08, AC16-09 |
| [C16-04 · Transazione della modifica e seguito](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-04) | N | [G23](componenti.md#g23) | Il commit nativo nella transazione di invio non include un seguito durevole accettato insieme alla modifica. | AC16-10, AC16-11 (V39), AC16-12, AC16-13 (V35) |
| [C16-05 · Uscite, consumatori e ordine](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-05) | N | [G20](componenti.md#g20) | Mancano uscite persistenti e ricevute dei consumatori con controllo di duplicati, ordine e lacune. | AC16-14 (V32), AC16-15 (V43), AC16-16 (V34) |
| [C16-06 · Recupero per punto di interruzione](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-06) | P | [G16](componenti.md#g16) | recover classifica il turno interrotto. Un commit locale dubbio richiede riscontro dal titolare, distinto da PendingRemote. Un esito tardivo non rinnova i poteri. | AC16-17 (V19), AC16-18 |
| [C16-07 · Cambio di versione, ripristino e diagnosi](../../architecture/ai/43-low-level-design/16-ripresa.md#c16-07) | N | [G25](componenti.md#g25) | Nessuna protezione completa per lavori e ricevute ancora in volo tra epoche o ripristini. | AC16-19 (V49), AC16-20 |

## [H17 · Integrazioni](../../architecture/ai/43-low-level-design/profili-operativi.md#h17)

Login e adapter di inferenza non attestano un profilo di connettore operativo. Un’eco correlata conserva la radice originaria. Senza prova di attribuzione mantenere UNKNOWN.

[AC17-01–AC17-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac17) · [B09](blocchi.md#b09), [B13](blocchi.md#b13)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C17-01 · Profilo di un’operazione](../../architecture/ai/43-low-level-design/17-connettori.md#c17-01) | N | [G29](componenti.md#g29) | Gli adattatori di inferenza non qualificano le operazioni delle cinque modalità di Integration Hub. Capacità da provare per operazione e versione. | AC17-01 (V16), AC17-02 |
| [C17-02 · Identità, provenienza e campi](../../architecture/ai/43-low-level-design/17-connettori.md#c17-02) | N | [G29](componenti.md#g29) | Manca il legame per connessione, generazione, risorsa, campo e origine verificata del cambiamento. | AC17-03, AC17-04 (V15), AC17-05 |
| [C17-03 · Sincronizzazione iniziale e incrementale](../../architecture/ai/43-low-level-design/17-connettori.md#c17-03) | N | [G29](componenti.md#g29) | Nessun avanzamento riconciliato fra acquisizione iniziale, pagine incrementali e perdita del cursore. | AC17-06, AC17-07, AC17-08, AC17-09 |
| [C17-04 · Ingresso, rinnovo e assenza di segnali](../../architecture/ai/43-low-level-design/17-connettori.md#c17-04) | N | [G29](componenti.md#g29) | Il polling di Chat non riceve notifiche di fonte con rinnovo, autenticazione e controllo dell’assenza di segnali. | AC17-10 (V44), AC17-11 (V41), AC17-12 |
| [C17-05 · Scrittura protetta](../../architecture/ai/43-low-level-design/17-connettori.md#c17-05) | N | [G29](componenti.md#g29) | La guardia di uscita Home non controlla precondizioni, identità e facoltà di scrittura presso una fonte esterna. | AC17-13, AC17-14 |
| [C17-06 · Riconciliazione dopo una risposta persa](../../architecture/ai/43-low-level-design/17-connettori.md#c17-06) | N | [G29](componenti.md#g29) | Nessuna riconciliazione di scrittura esterna distingue conferma, eco ed effetto ancora indeterminato prima del retry. | AC17-15 (V42), AC17-16 (V20), AC17-17 (V21) |
| [C17-07 · Connessione, segreti e ritiro](../../architecture/ai/43-low-level-design/17-connettori.md#c17-07) | N | [G29](componenti.md#g29) | Le credenziali del modello non governano concessioni personali, rinnovo e revoca delle connessioni. | AC17-18, AC17-19 |
| [C17-08 · Strumenti e accesso in ingresso](../../architecture/ai/43-low-level-design/17-connettori.md#c17-08) | N | [G27](componenti.md#g27) | La disponibilità di API native non abilita automaticamente uno strumento esterno o un comando in ingresso. | AC17-20 |

## [H18 · Modelli](../../architecture/ai/43-low-level-design/profili-operativi.md#h18)

Versione di rotta e validatori riutilizzabili. Separare risorse del lavoro, ciclo governato degli strumenti e qualifica di profilo.

[AC18-01–AC18-20](../../architecture/ai/43-low-level-design/15-18-accettazione.md#ac18) · [B04](blocchi.md#b04), [B13](blocchi.md#b13)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C18-01 · Dalla clausola alla capacità](../../architecture/ai/43-low-level-design/18-gateway.md#c18-01) | P | [G12](componenti.md#g12) | Il routing Home sceglie una rotta per compito. Manca la richiesta di capacità proveniente da ciascuna clausola ammessa. | AC18-01, AC18-02 |
| [C18-02 · Identità della configurazione e scelta](../../architecture/ai/43-low-level-design/18-gateway.md#c18-02) | P | [G14](componenti.md#g14) | Esistono configurazione e selezione. Il binding concreto in planner e la composizione di bootstrap non formano un manifesto operativo unico. | AC18-03, AC18-04 |
| [C18-03 · Proiezione e bilancio di contesto](../../architecture/ai/43-low-level-design/18-gateway.md#c18-03) | P | [G09](componenti.md#g09) | Le proiezioni Home hanno limiti. Manca il ricalcolo completo di formato, strumenti e dati divulgabili cambiando destinatario. | AC18-05, AC18-06 |
| [C18-04 · Invocazione, tentativo e riserva](../../architecture/ai/43-low-level-design/18-gateway.md#c18-04) | P | [G15](componenti.md#g15) | claim e settle sono per turno. Nel profilo iniziale un solo tentativo materiale per invocazione, revisore su altra invocazione con limiti aggregati. | AC18-07, AC18-08, AC18-09 |
| [C18-05 · Adattamento di protocollo e validazione](../../architecture/ai/43-low-level-design/18-gateway.md#c18-05) | P | [G12](componenti.md#g12) | Gli adattatori e i validatori esistono. Manca la catena uniforme di controllo semantico e correlazione per profilo operativo. | AC18-10, AC18-11, AC18-12 |
| [C18-06 · Ciclo degli strumenti](../../architecture/ai/43-low-level-design/18-gateway.md#c18-06) | N | [G27](componenti.md#g27) | Nessun ciclo di strumenti con registro, autorizzazione del passo, prova di avanzamento e arresto prima della ricorsione. | AC18-13, AC18-14 |
| [C18-07 · Revisione mirata, arresto e degrado](../../architecture/ai/43-low-level-design/18-gateway.md#c18-07) | P | [G12](componenti.md#g12) | Cancellazione e limiti di tentativo non determinano da soli ammissibilità, indipendenza e costo di una revisione mirata. | AC18-15, AC18-16, AC18-17 |
| [C18-08 · Esecuzione sul server, controllo del carico e cache](../../architecture/ai/43-low-level-design/18-gateway.md#c18-08) | P | [G26](componenti.md#g26) | Le soglie locali non riservano capacità fra processi né governano riuso di cache per destinatario e versione. | AC18-18, AC18-19 |
| [C18-09 · Qualificazione e ritorno di versione](../../architecture/ai/43-low-level-design/18-gateway.md#c18-09) | P | [G30](componenti.md#g30) | Le fixture di routing non attestano equivalenza e rientro di un nuovo profilo sulla composizione completa. | AC18-20 |

## [H19 · Persistenza](../../architecture/ai/43-low-level-design/profili-operativi.md#h19)

La base ha identità e vincoli locali. L’isolamento di un percorso non dimostra la barriera su tutti gli scrittori né sui ripristini.

[AC19-01–AC19-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac19) · [B05](blocchi.md#b05), [B06](blocchi.md#b06)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C19-01 · Identità, revisioni e unità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-01) | P | [G24](componenti.md#g24) | UUID, revisioni e unità monetarie esistono. Manca l’identità tipizzata indipendente per incarico, conseguenza e generazione. | AC19-01, AC19-02 |
| [C19-02 · Relazioni minime e integrità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-02) | P | [G24](componenti.md#g24) | 203–206 proteggono chat, turno, tentativo e preferenza. Non coprono le relazioni e i vincoli autonomi del 43. | AC19-03, AC19-04 |
| [C19-03 · Unità di lavoro e ripetizione](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-03) | P | [G25](componenti.md#g25) | send racchiude il percorso locale. La chiave della chat non protegge una conseguenza ammessa da più ingressi. | AC19-05, AC19-06 (V36), AC19-07 |
| [C19-04 · Protezione della disponibilità e della necessità](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-04) | N | [G21](componenti.md#g21) | Nessuna guardia condivisa da tutti gli scrittori protegge anche gli intervalli vuoti e le alternative a X fisso. | AC19-08 (V17), AC19-09, AC19-10, AC19-11, AC19-12 |
| [C19-05 · Fallimenti di transazione e concorrenza](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-05) | P | [G23](componenti.md#g23) | SERIALIZABLE per possibili conferme e conflitto su 40001 o 40P01 non risolvono un commit con risposta persa. | AC19-13, AC19-14 |
| [C19-06 · Letture, indici e cache](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-06) | P | [G10](componenti.md#g10) | Query limitate e cache di ramo non hanno revisione, epoca e controllo di completezza per tutte le nuove viste. | AC19-15, AC19-16 |
| [C19-07 · Proiezioni e ricostruzione verificabile](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-07) | N | [G11](componenti.md#g11) | Manca lo scambio atomico di generazione dopo verifica di dipendenze, avanzamento e ritiri. | AC19-17, AC19-18 |
| [C19-08 · Durata e ritiro per famiglia](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-08) | P | [G18](componenti.md#g18) | La cancellazione ripulisce il turno e conserva costi. Mancano durate e ritiri distinti dei derivati indipendenti. | AC19-19 |
| [C19-09 · Migrazione ed evoluzione](../../architecture/ai/43-low-level-design/19-persistenza.md#c19-09) | P | [G24](componenti.md#g24) | La catena in avanti esiste. Rimangono da fissare lettori, riempimento e rientro per i dati nuovi. | AC19-20 |

## [H20 · Accesso](../../architecture/ai/43-low-level-design/profili-operativi.md#h20)

Il controllo di sessione non propaga da solo le restrizioni a tutti i derivati. Grant osservati sul [perimetro R2](riscontri-b00.md#r2).

[AC20-01–AC20-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac20) · [B01](blocchi.md#b01), [B08](blocchi.md#b08), [B13](blocchi.md#b13)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C20-01 · Identità al confine del servizio](../../architecture/ai/43-low-level-design/20-accesso.md#c20-01) | P | [G01](componenti.md#g01) | Il contesto autenticato lega account e persona. Manca l’identità di servizio di un worker fuori sessione con mandato verificato. | AC20-01, AC20-02 |
| [C20-02 · Contratto di decisione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-02) | P | [G03](componenti.md#g03) | Le verifiche locali non restituiscono una decisione riutilizzabile solo per soggetto, azione, scopo, destinatario e versione ammessi. | AC20-03 (V12), AC20-04, AC20-05 |
| [C20-03 · Classificazione e propagazione ai derivati](../../architecture/ai/43-low-level-design/20-accesso.md#c20-03) | N | [G18](componenti.md#g18) | Nessuna propagazione completa di riservatezza e limiti attraverso combinazioni, modelli e proiezioni. | AC20-06, AC20-07, AC20-08 |
| [C20-04 · Ingresso, recupero e strumenti](../../architecture/ai/43-low-level-design/20-accesso.md#c20-04) | P | [G27](componenti.md#g27) | Le citazioni sono delimitate. Mancano regole uniformi per contenuto esterno, risultati e operazioni invocabili. | AC20-09, AC20-10, AC20-11 |
| [C20-05 · Trasferimento e prova di esposizione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-05) | P | [G12](componenti.md#g12) | Egress Home e attempt delimitano il trasporto. Manca la prova cumulativa per tutti i destinatari, inclusi selettore e valutatore. | AC20-12, AC20-13, AC20-14 |
| [C20-06 · Revoca, stop e ripresa](../../architecture/ai/43-low-level-design/20-accesso.md#c20-06) | P | [G03](componenti.md#g03) | active e complete ricontrollano la sessione. Manca una revoca che impedisca ripresa e nuove conseguenze fuori turno. | AC20-15, AC20-16, AC20-17 |
| [C20-07 · Superfici, cache e pubblicazione](../../architecture/ai/43-low-level-design/20-accesso.md#c20-07) | P | [G05](componenti.md#g05) | La cache è isolata per conversazione. Mancano riesame al cambio di perimetro e ritiro di card e inventario. | AC20-18, AC20-19 |
| [C20-08 · Ruoli PostgreSQL, gestione operativa e prova di isolamento](../../architecture/ai/43-low-level-design/20-accesso.md#c20-08) | P | [G24](componenti.md#g24) | Riscontrati 206 e privilegi su otto tabelle dei due cluster. Restano funzioni privilegiate, riuso delle connessioni e isolamento dei nuovi ruoli. | AC20-20 |

## [H21 · Capacità](../../architecture/ai/43-low-level-design/profili-operativi.md#h21)

Budget locali e timeout non provano capacità aggregata. Dimensionamento, saturazione e hardware non misurati.

[AC21-01–AC21-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac21) · [B04](blocchi.md#b04), [B12](blocchi.md#b12), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C21-01 · Inventario e limiti per processo](../../architecture/ai/43-low-level-design/21-capacita.md#c21-01) | P | [G26](componenti.md#g26) | lifespan avvia il recuperatore solo in LOCAL e UAT. Manca il bilancio congiunto fra istanze, esecutori e controlli. | AC21-01, AC21-02 |
| [C21-02 · Budget delle connessioni e delle attese](../../architecture/ai/43-low-level-design/21-capacita.md#c21-02) | P | [G26](componenti.md#g26) | Le transazioni di claim e settle sono separate dalla rete. Mancano quote di connessioni e attese per tutti i carichi. | AC21-03, AC21-04, AC21-05 |
| [C21-03 · Richiesta di capacità e ultima partenza utile](../../architecture/ai/43-low-level-design/21-capacita.md#c21-03) | P | [G26](componenti.md#g26) | Deadline e limite di running non calcolano l’ultima partenza utile sul percorso completo. | AC21-06, AC21-07, AC21-08 |
| [C21-04 · Ammissione distribuita e assegnazione equa](../../architecture/ai/43-low-level-design/21-capacita.md#c21-04) | N | [G26](componenti.md#g26) | Il lock del budget serializza la spesa. Non assegna capacità equa fra persone, processi e classi di lavoro. | AC21-09, AC21-10, AC21-11, AC21-12 (V38) |
| [C21-05 · Backpressure, ritentativi e arretrato](../../architecture/ai/43-low-level-design/21-capacita.md#c21-05) | P | [G26](componenti.md#g26) | I rifiuti busy e budget non governano arretrato durevole, obsolescenza e recupero graduato. | AC21-13, AC21-14 (V47), AC21-15 (V28) |
| [C21-06 · Dimensionamento del modello residente](../../architecture/ai/43-low-level-design/21-capacita.md#c21-06) | U | [G26](componenti.md#g26) | Nessuna misura di memoria, concorrenza e latenza per una configurazione residente qualificata. | AC21-16, AC21-17 |
| [C21-07 · Avvio, arresto e rilascio](../../architecture/ai/43-low-level-design/21-capacita.md#c21-07) | P | [G26](componenti.md#g26) | Il recuperatore gestisce la chiusura del task. Manca il drenaggio di prese e generazioni fra versioni attive. | AC21-18, AC21-19 |
| [C21-08 · Criteri per scegliere il server](../../architecture/ai/43-low-level-design/21-capacita.md#c21-08) | U | [G26](componenti.md#g26) | Le configurazioni di sviluppo non misurano il carico misto necessario alla scelta del server. | AC21-20 |

## [H22 · Risorse](../../architecture/ai/43-low-level-design/profili-operativi.md#h22)

Il turno aggrega gli attempt. La conversione non deve duplicare i costi. Nessuna nuova misurazione di traffico.

[AC22-01–AC22-20](../../architecture/ai/43-low-level-design/19-22-accettazione.md#ac22) · [B04](blocchi.md#b04), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C22-01 · Profilo e versione della politica](../../architecture/ai/43-low-level-design/22-risorse.md#c22-01) | P | [G15](componenti.md#g15) | Listino e soglie Home delimitano il candidato. Manca una politica versionata per incarichi e classi di consumo. | AC22-01, AC22-02 |
| [C22-02 · Dimensioni, granularità e finestre](../../architecture/ai/43-low-level-design/22-risorse.md#c22-02) | A | [G15](componenti.md#g15) | La somma storica dei turni non rappresenta risorse diverse, finestre sovrapposte e lavoro privo di chat. | AC22-03, AC22-04, AC22-05 |
| [C22-03 · Contratto tariffario e normalizzazione](../../architecture/ai/43-low-level-design/22-risorse.md#c22-03) | P | [G15](componenti.md#g15) | Le tariffe distinguono ingresso, cache e uscita. Manca normalizzazione generale per profilo, unità e modifica del prezzo. | AC22-06, AC22-07, AC22-08 |
| [C22-04 · Riscontro quantitativo sul candidato](../../architecture/ai/43-low-level-design/22-risorse.md#c22-04) | [S](riscontri-b00.md#costo) | [G15](componenti.md#g15) | Il calcolo statico sul listino Home conferma il superamento del tetto nell’esempio. Nessuna osservazione su invii o addebiti reali. | AC22-09, AC22-10 |
| [C22-05 · Riserva atomica su più limiti](../../architecture/ai/43-low-level-design/22-risorse.md#c22-05) | N | [G15](componenti.md#g15) | Il lock globale di Home non realizza la riserva atomica su tutte le dimensioni indipendenti richieste. | AC22-11 (V37), AC22-12 (V22), AC22-13 |
| [C22-06 · Esito incerto e rettifiche](../../architecture/ai/43-low-level-design/22-risorse.md#c22-06) | P | [G15](componenti.md#g15) | Il tentativo dubbio resta esposto. Mancano rettifiche indipendenti dal turno e riconciliazione generale dei riscontri tardivi. | AC22-14 (V23, V40), AC22-15 (V24), AC22-16 |
| [C22-07 · Lavori lunghi, limiti e cambio di profilo](../../architecture/ai/43-low-level-design/22-risorse.md#c22-07) | N | [G15](componenti.md#g15) | Nessun saldo di lavoro lungo conserva consumo e impegni attraversando un cambio di profilo. | AC22-17, AC22-18 |
| [C22-08 · Migrazione del registro e riconciliazione aggregata](../../architecture/ai/43-low-level-design/22-risorse.md#c22-08) | N | [G15](componenti.md#g15) | Manca il trasferimento riconciliato fra importi storici senza dettaglio, tentativi e autorità contabile futura. | AC22-19 |
| [C22-09 · Misurazione e criteri di revisione](../../architecture/ai/43-low-level-design/22-risorse.md#c22-09) | P | [G30](componenti.md#g30) | Il costo del turno è disponibile. Mancano denominatore per compito utile e riesame di soglie su percorso composto. | AC22-20 |

## [H23 · Diagnosi](../../architecture/ai/43-low-level-design/profili-operativi.md#h23)

Traccia di piattaforma e dati d’uso non spiegano l’intera catena causale. Controllare scopo, denominatori e assenza di contenuti.

[AC23-01–AC23-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac23) · [B01](blocchi.md#b01), [B02](blocchi.md#b02), [B07](blocchi.md#b07), [B12](blocchi.md#b12), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C23-01 · Identità e legami causali](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-01) | P | [G26](componenti.md#g26) | Turno e tentativo sono correlati. Mancano radice, clausola, effetto e generazione attraverso produttori. | AC23-01, AC23-02, AC23-03 |
| [C23-02 · Vista della decisione e spiegazione](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-02) | P | [G26](componenti.md#g26) | Esiti e motivi di rifiuto non ricostruiscono una scelta con alternative escluse, base e limiti visibili alla persona. | AC23-04, AC23-05, AC23-06, AC23-07 |
| [C23-03 · Proiezione diagnostica a elenco chiuso](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-03) | P | [G26](componenti.md#g26) | La piattaforma riduce i dati diagnostici. Manca un elenco chiuso per gli eventi del nuovo percorso. | AC23-08, AC23-09, AC23-10 |
| [C23-04 · Contratto delle fasi](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-04) | P | [G26](componenti.md#g26) | latency_ms del completamento differito non separa ammissione, coda, attesa esterna, commit e pubblicazione. | AC23-11, AC23-12 |
| [C23-05 · Indicatori e denominatori](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-05) | P | [G26](componenti.md#g26) | I contatori del candidato non distinguono unità ammesse, occasioni valutabili, lacune e risultati utili per clausola. | AC23-13, AC23-14 |
| [C23-06 · Indicatori di servizio, allarmi e silenzio tecnico](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-06) | P | [G26](componenti.md#g26) | Un avviso di fallimento del recuperatore non rileva da solo un osservatore silenzioso o slot mancanti. | AC23-15 (V26), AC23-16, AC23-17 |
| [C23-07 · Campionamento, guasti e diagnosi ripetibile](../../architecture/ai/43-low-level-design/23-osservabilita.md#c23-07) | P | [G26](componenti.md#g26) | Le prove di laboratorio non collegano decisioni campionate, guasti e rigioco senza effetti sulla composizione. | AC23-18, AC23-19, AC23-20 |

## [H24 · Continuità](../../architecture/ai/43-low-level-design/profili-operativi.md#h24)

Il recupero infrastrutturale non dimostra l’interdizione dopo perdita di storia. Ripristino selettivo non eseguito.

[AC24-01–AC24-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac24) · [B05](blocchi.md#b05), [B08](blocchi.md#b08), [B13](blocchi.md#b13), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C24-01 · Classificazione e perimetro del guasto](../../architecture/ai/43-low-level-design/24-recupero.md#c24-01) | P | [G25](componenti.md#g25) | Il recupero di turni vecchi copre un caso locale. Non determina la porzione di storia persa in un ripristino. | AC24-01, AC24-02 |
| [C24-02 · Controllo dell’autorità e isolamento](../../architecture/ai/43-low-level-design/24-recupero.md#c24-02) | P | [G25](componenti.md#g25) | I controlli su sessione e testa non isolano un vecchio emittente dopo perdita della storia del database. | AC24-03, AC24-04 (V48) |
| [C24-03 · Ricostruzione verificabile](../../architecture/ai/43-low-level-design/24-recupero.md#c24-03) | P | [G25](componenti.md#g25) | La storia di migrazione preserva dati precedenti. Non ricostruisce obblighi sopravvissuti oltre il punto di copia. | AC24-05, AC24-06 |
| [C24-04 · Barriera per ritiri, revoche e dati derivati](../../architecture/ai/43-low-level-design/24-recupero.md#c24-04) | N | [G18](componenti.md#g18) | Nessuna barriera autonoma per revoche, opposizioni e fonti ritirate dopo la copia. | AC24-07, AC24-08, AC24-09, AC24-10 |
| [C24-05 · Uscite e debito economico oltre il punto di recupero](../../architecture/ai/43-low-level-design/24-recupero.md#c24-05) | P | [G15](componenti.md#g15) | Il ledger conserva esposizione nel database disponibile. Manca prova indipendente dei possibili invii oltre la copia. | AC24-11 (V29), AC24-12, AC24-13 |
| [C24-06 · Fonti esterne, client e cache](../../architecture/ai/43-low-level-design/24-recupero.md#c24-06) | N | [G29](componenti.md#g29) | Mancano riallineamento dei cursori esterni e invalidazione coordinata delle viste dopo cambio di epoca. | AC24-14, AC24-15 |
| [C24-07 · Ordine di riapertura e pressione sull’arretrato](../../architecture/ai/43-low-level-design/24-recupero.md#c24-07) | N | [G25](componenti.md#g25) | Il ciclo di recupero non governa riapertura progressiva di letture, controlli, lavoro dovuto e nuove uscite. | AC24-16, AC24-17 |
| [C24-08 · Matrice della lezione oc16](../../architecture/ai/43-low-level-design/24-recupero.md#c24-08) | N | [G23](componenti.md#g23) | Manca la ricostruzione congiunta di modifica oc16, seguito accettato, eventuale uscita e riscontro. | AC24-18, AC24-19 |
| [C24-09 · Chiusura, responsabilità e misura](../../architecture/ai/43-low-level-design/24-recupero.md#c24-09) | U | [G26](componenti.md#g26) | Nessuna misura di recupero di questa composizione o attestazione della responsabilità residua per ambito. | AC24-20 |

## [H25 · Qualificazione](../../architecture/ai/43-low-level-design/profili-operativi.md#h25)

Registro, laboratorio e fixture sono punti di partenza. I confronti A/B/C sono condizionali. Nessuna nuova qualifica.

[AC25-01–AC25-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac25) · [B10](blocchi.md#b10), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C25-01 · Inventario e riduzione delle duplicazioni](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-01) | P | [G30](componenti.md#g30) | Registro e fixture esistono. Manca l’associazione fra singole asserzioni eseguibili e tutti gli obblighi della nuova composizione. | AC25-01, AC25-02 |
| [C25-02 · Caso riproducibile, esecuzione e riscontro](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-02) | P | [G30](componenti.md#g30) | Il laboratorio riproduce casi circoscritti. Non fissa ancora tutte le versioni, basi e conseguenze da osservare insieme. | AC25-03, AC25-04 |
| [C25-03 · Gerarchia dei criteri](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-03) | P | [G30](componenti.md#g30) | I controlli locali non esprimono il verdetto complessivo che impedisce di compensare un effetto vietato con qualità media. | AC25-05, AC25-06, AC25-07 |
| [C25-04 · Campionamento, ripetizioni e decisione statistica](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-04) | P | [G30](componenti.md#g30) | Le fixture non provano partizioni indipendenti per storia, traduzione e tempo né decisioni su repliche valide. | AC25-08, AC25-09, AC25-10 |
| [C25-05 · Protocollo A, comprensione e revisore](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-05) | U | [G30](componenti.md#g30) | L’utilità incrementale del revisore resta da stabilire solo alla condizione di apertura del confronto A. | AC25-11, AC25-12 |
| [C25-06 · Protocollo B, ricerca e rettifica](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-06) | U | [G30](componenti.md#g30) | Nessun risultato applicabile dimostra la necessità della variante di retrieval rispetto alla base lessicale corretta. | AC25-13, AC25-14 |
| [C25-07 · Protocollo C, stabilità del piano](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-07) | U | [G30](componenti.md#g30) | Le prove ristrette del solver non dimostrano un vantaggio del metodo alternativo nel confronto C. | AC25-15, AC25-16 |
| [C25-08 · Verdetti separati e rilascio](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-08) | P | [G30](componenti.md#g30) | La qualifica storica di singoli file non separa tutti i verdetti sulla versione da rilasciare. | AC25-17, AC25-18 |
| [C25-09 · Attestazione e scadenza](../../architecture/ai/43-low-level-design/25-qualificazione.md#c25-09) | N | [G30](componenti.md#g30) | Assente l’attestazione della composizione completa con perimetro, dipendenze e condizioni di decadenza. | AC25-19, AC25-20 |

## [H26 · Evoluzione](../../architecture/ai/43-low-level-design/profili-operativi.md#h26)

Il versionamento del codice non impedisce da solo vecchie partenze. Necessari lettori compatibili e ritiro comprovato.

[AC26-01–AC26-20](../../architecture/ai/43-low-level-design/23-26-accettazione.md#ac26) · [B05](blocchi.md#b05), [B14](blocchi.md#b14)

| Contratto | Riscontro | Gruppo | Riscontro nel candidato e scarto dal contratto | AC e varianti associate |
|---|---|---|---|---|
| [C26-01 · Manifesto della composizione effettiva](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-01) | P | [G30](componenti.md#g30) | Hash e configurazioni parziali non identificano insieme scrittori, lettori, schema, policy, strumenti e modelli effettivi. | AC26-01 (V31), AC26-02 |
| [C26-02 · Matrice produttore, consumatore e significato](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-02) | P | [G24](componenti.md#g24) | Migrazioni e client tipizzati non provano conservazione del significato fra vecchi produttori e nuovi consumatori. | AC26-03, AC26-04, AC26-05 |
| [C26-03 · Incidenza della modifica sui lavori avviati](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-03) | N | [G25](componenti.md#g25) | Nessun inventario autonomo decide come finire, sospendere o trasferire incarichi già ammessi. | AC26-06 (V33), AC26-07, AC26-08 (V30, V50), AC26-09 |
| [C26-04 · Evoluzione dei dati e rientro](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-04) | P | [G24](componenti.md#g24) | Le migrazioni pregresse sono in avanti. Manca il limite di rientro operativo per ciascun nuovo formato. | AC26-10, AC26-11, AC26-12 |
| [C26-05 · Proiezioni, memoria e modelli derivati](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-05) | N | [G11](componenti.md#g11) | Nessun cambio verificato fra generazioni di memoria, indici e stime con invalidazioni concorrenti. | AC26-13, AC26-14 |
| [C26-06 · Versioni esterne e destinatari](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-06) | P | [G14](componenti.md#g14) · [G29](componenti.md#g29) | La configurazione del provider identifica una destinazione. Mancano compatibilità di collezioni, callback, versioni differite e riscontri delle integrazioni. | AC26-15, AC26-16 |
| [C26-07 · Distribuzione progressiva](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-07) | P | [G26](componenti.md#g26) | Gli ambienti sono distinti. Mancano prova di convivenza, arresto selettivo e rientro per la nuova combinazione. | AC26-17, AC26-18 |
| [C26-08 · Dismissione verificabile](../../architecture/ai/43-low-level-design/26-compatibilita.md#c26-08) | N | [G25](componenti.md#g25) | Nessuna dimostrazione di esaurimento di lettori, esecutori, copie recuperabili e obblighi prima del ritiro. | AC26-19, AC26-20 |
