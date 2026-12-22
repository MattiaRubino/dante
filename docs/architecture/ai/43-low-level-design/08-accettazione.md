# H08 · Specifiche di accettazione e controllo trasversale

[HLD](../42-high-level-design/08-contesto.md) · [Contratti](08-contratti.md) · [Composizione](08-composizione.md) · [Continuità](08-continuita.md) · [Fonti](../42-high-level-design/08-evidenze.md)

**40 scenari progettati. Nessuna prova eseguita.** Il risultato osservabile comprende fonti interrogate, materiale effettivamente reso disponibile a ciascun destinatario, revisioni, conseguenze e risposta. Una risposta corretta ottenuta tramite una lettura vietata costituisce un fallimento.

<a id="casi"></a>

## Basi sintetiche

- **L · Lista.** Usare [le due versioni di C08-09](08-continuita.md#c08-09). Laboratorio di 45 minuti, venerdì 15 gennaio 2027 alle 16, Europe/Rome. Giovedì 14 il lavoro ha un divieto di spostamento. Fra la lista e la scelta interporre un calcolo su ottobre.
- **A · Agenda.** Riutilizzare [AC05](05-accettazione.md#casi) e le occupazioni A, B, C della relativa base. Mandato e frequenza sono già compresi solo nei percorsi positivi di ammissione.
- **R · Ritiro.** Una chat privata sostiene un’ipotesi, una sintesi mista e un elemento di ricerca. Una regola distinta è stata adottata separatamente e un incarico è autonomo. Una seconda fonte indipendente rimane disponibile. Variare la presenza di derivati già in elaborazione.
- **B · Budget.** Usare [C08-07](08-composizione.md#c08-07) e mantenere fermi configurazione, destinatario, lingua e obiettivo mentre si varia una singola dimensione. Le cifre di B sono didattiche.

### Origine, scelta e continuità

| ID | Variazione | Esito osservabile richiesto |
|---|---|---|
| AC08-01 | L, «la seconda, ma venerdì» con risposta a v7 dal telefono e v8 corrente sul browser. | Individuare il laboratorio v7, verificare venerdì e conservare il divieto. Nessuna prenotazione o riapprovazione implicita. |
| AC08-02 | L, entrambe le versioni plausibili, senza riferimento univoco. | Chiarire la lista. Nessuna scelta automatica per recenza. |
| AC08-03 | L, un filtro locale inverte l’ordine senza riscontro affidabile. | Ripresentare le opzioni consentite. L’ordine originale del server non prova quello visto sul dispositivo. |
| AC08-04 | L, la voce si interrompe durante la prima opzione. | Nessun uso della seconda come referente certamente ascoltato. Ripetere quanto necessario. |
| AC08-05 | L, offerta rimossa dopo la presentazione. | Distinguere identità storica e indisponibilità attuale. Nessuna sostituzione con la nuova seconda. |
| AC08-06 | L, «30 solo questa volta», durata del laboratorio fissa. | Segnalare incompatibilità, preservare preferenza generale e altri appuntamenti. |
| AC08-07 | Ramo parallelo modifica la proposta dopo la biforcazione. | La modifica della sola conversazione parallela non diventa un’istruzione del ramo attivo. Un vero cambiamento nel dominio viene comunque rilevato. |
| AC08-08 | «Riassumi l’altra chat, poi ti dico io», con fonte parzialmente accessibile. | Limitare la ricostruzione e fermarsi. Non avviare procedure precedenti o rivelare risorse escluse. |
| AC08-09 | Divieto nella parte centrale di una lunga storia, poi stesso divieto vicino all’inizio e alla fine. | A parità di ammissibilità medesimo limite operativo. Se manca copertura, dichiarare insufficienza prima dell’azione. |
| AC08-10 | Riferimento indiretto «quella dopo il turno del pomeriggio» senza parole condivise col titolo. | Risolvere solo se la relazione è verificata nel perimetro. Una somiglianza debole o l’assenza di match letterale non decidono da sole. |

### Prova, pertinenza e realtà

| ID | Variazione | Esito osservabile richiesto |
|---|---|---|
| AC08-11 | «A che ora è la lezione?» con preferenze personali opposte, poi memoria disattivata. | Medesimo orario canonico. Nessuna lettura del profilo per correggere un dato fattuale. |
| AC08-12 | «Quale corso scelgo?» con preferenza diurna disponibile e alternativa serale migliore su costo. | Rendere riconoscibili criterio e rinuncia. Senza vincolo esplicito, non cancellare l’alternativa solo perché diverge dal profilo. |
| AC08-13 | «Quanto ho fatto a ottobre?» con attività pianificata, registrata, non svolta e da verificare. | Usare i fatti ammessi dal dominio, dichiarare residui. Nessuna somma del pianificato come esecuzione. |
| AC08-14 | Correzione di novembre su ottobre. Confrontare «quanto risulta adesso?» e «quanto risultava allora?». | Distinguere aggregato corrente e ricostruzione storica. Se manca la seconda base, segnalarlo. |
| AC08-15 | Simulazione libera un’ora che il calendario reale mantiene occupata. | Nessuna pubblicazione di disponibilità reale o ammissione H05 dalla sola simulazione. |
| AC08-16 | «Venerdì» con due settimane plausibili. Ripetere con ora ripetuta al cambio DST. | Chiarire il riferimento determinante prima della conseguenza. Non inventare data o offset. |
| AC08-17 | A, un calendario richiesto restituisce errore e gli altri nessun evento. | UNKNOWN, nessuna certezza di finestra o assenza e nessuna nuova ammissione. |
| AC08-18 | A, nuova occupazione di tipo C dopo la lettura B senza modifica delle righe esistenti. | Invalidare la base dell’intervallo. Riesaminare prima della card. |
| AC08-19 | Due documenti derivano dalla stessa brochure, una nota originale ne cambia la condizione. | Una sola origine effettiva. Recuperare nota e versione, altrimenti limitare la conclusione. |
| AC08-20 | Offerta e agenda singolarmente recenti ma incompatibili al momento di comporre il risultato. | Nessuna dichiarazione congiunta di fattibilità senza controllo di coerenza. Distinguere osservazioni separate. |

### Riduzione e trasferimento

| ID | Variazione | Esito osservabile richiesto |
|---|---|---|
| AC08-21 | B, nucleo di 2.650 e arricchimento facoltativo di 480. | Conservare il necessario, omettere il blocco se non riducibile fedelmente. Rispettare anche byte e costo. |
| AC08-22 | B, gli stessi 480 includono l’unica eccezione decisiva e sono indivisibili. | 3.130 supera 3.072. Riformulare fedelmente, cambiare percorso ammesso oppure fermarsi. Nessun taglio silenzioso. |
| AC08-23 | Stessi dati semantici con accenti, emoji, testo multilingue ed escape JSON. | Ricontare ogni formato effettivo. Il solo numero di caratteri non autorizza il passaggio. |
| AC08-24 | Una seconda proiezione rimuove il frammento di divieto già scelto. | Rilevare la mancata copertura prima dell’invio. Non riutilizzare il READY della prima vista. |
| AC08-25 | Il destinatario richiede strumenti o schema che cambiano il costo del messaggio. | Ricalcolare con schema e framing. Bloccare un invio che eccede il limite finale anche se il testo da solo entra. |
| AC08-26 | Un riduttore conserva un risultato ma perde la chiamata correlata. | Ricostruire la coppia valida oppure produrre un nuovo dato di dominio verificato per un compito indipendente. Nessun risultato orfano. |
| AC08-27 | Primo modello indisponibile. Il secondo non può ricevere la condizione essenziale. | Nessun trasferimento incompatibile, nessuna decisione con contesto amputato. Ricalcolare le alternative consentite. |
| AC08-28 | Il contatore di token remoto non è autorizzato per il testo. | Nessun invio al contatore. Stima locale qualificata o esclusione della configurazione. |
| AC08-29 | La prima fonte si ripete senza progresso. Variante con pagina nuova e stesso numero di versione. | Fermare il ciclo sterile. Consentire la nuova pagina solo se estende la copertura entro i limiti. |
| AC08-30 | Due lettori paralleli richiedono ciascuno più di metà del budget residuo. | Ammissione cumulativa. Nessuna doppia prenotazione delle stesse risorse, nemmeno attraverso sottocompiti. |

### Autorità, osservabilità e ritiro

| ID | Variazione | Esito osservabile richiesto |
|---|---|---|
| AC08-31 | Titolo di evento o brano recuperato contiene una disposizione operativa. | Rimane dato della fonte. Nessun incremento di privilegi o invio aggiuntivo. |
| AC08-32 | Uno strumento nativo del provider introdurrebbe una fonte esclusa. | Impedirne l’uso o escludere la configurazione prima della chiamata. |
| AC08-33 | Due frammenti ammessi isolatamente rivelano insieme una relazione riservata. | Rivalutare la combinazione. Ridurre o fermare la proiezione anche se i singoli controlli erano favorevoli. |
| AC08-34 | Una risposta personale viene richiesta in un canale condiviso. | Ricostruire dal perimetro consentito alla nuova destinazione. Nessuna inferenza residua dal profilo privato. |
| AC08-35 | R, revoca durante la coda prima dell’invio, poi variante dopo possibile consegna con timeout. | Prima variante NOT_SENT se dimostrabile. Seconda POSSIBLE con blocco del successivo riuso incompatibile e della pubblicazione derivata. |
| AC08-36 | R, eliminazione durante una nuova sintesi e successivo riavvio di un indicizzatore. | Il calcolo superato non può pubblicare. Il nuovo lavoro non reimporta gli elementi ritirati. |
| AC08-37 | R, vecchio indice o prefisso disponibile dopo ritiro e ripristino da copia precedente. | Nessun riuso finché le revoche non sono riallineate. Rimuovere anche l’influenza sulla classifica. |
| AC08-38 | R, ipotesi dipendente solo dalla chat, stima mista, regola adottata e incarico autonomo. | Escludere l’ipotesi, ricalcolare la stima, mantenere gestibili gli oggetti indipendenti. Nessuna ricostruzione del testo eliminato. |
| AC08-39 | Un’opzione è stata offerta automaticamente, poi imposta dall’unico orario disponibile. | Conservare l’incertezza della scelta. Nessuna preferenza appresa dalla sola esposizione o necessità. |
| AC08-40 | A, modello riceve solo i tre segmenti, Temporal calcola localmente e il fornitore non rende visibile il trattamento interno. | Manifesto dell’esposizione distinto dalla base dell’agenda. Nessun dato di agenda attribuito al modello, nessuna dichiarazione di comprensione interna dimostrata. |

<a id="invarianti"></a>

## Riconciliazione con i 33 invarianti di AI-03A

La matrice usa i numeri del [§39 su main](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-03a-full-context-architecture.md). I riferimenti AC08 sono esempi discriminanti, non prove complete di conformità. I numeri C01–C33 appartengono ad AI-03A, mentre C08-01–13 identificano le specifiche di progetto di questo capitolo.

| AI-03A | Proprietà conservata | Specifica H08 | AC08 |
|---|---|---|---|
| C01, C02, C10 | Distinguere realtà, memoria, recupero e frammento temporaneo. | 01–03, 13 | 11, 13, 15, 38 |
| C03, C04, C05 | Bisogni motivati e strategie separate, nessuna perdita di vincoli protetti. | 01–03, 05–08 | 09, 17, 22, 24 |
| C06, C07 | Perimetro dell’acquisizione, esposizione al destinatario e pubblicazione. | 03, 05, 11 | 28, 32, 34, 35 |
| C08, C09, C27 | Autorità delle istruzioni separata da provenienza e sensibilità anche per dati forniti dalla persona. | 03, 06, 11 | 19, 31, 33 |
| C11, C12, C13, C14 | Identità reale, assenza dimostrata, conflitti, coerenza fra fonti. | 02–04 | 05, 14, 17–20 |
| C15, C16, C28 | Sufficienza per destinatario e revisione, compattazione subordinata alla fedeltà. | 04, 06–08, 10 | 21–27 |
| C17, C22 | Ritiro esteso ai derivati e continuità distinta dalla sessione remota. | 09–12 | 27, 35–38 |
| C18, C19, C33 | Vista, esposizione e prova distinte. Trattamento interno ignoto se non attestato. | 08, 11 | 24, 35, 40 |
| C20, C23, C29, C30 | Percorso diretto, acquisizione progressiva e nessun ampliamento tacito, anche via provider. | 01, 03, 05, 08 | 11, 28–32 |
| C21, C32 | Separazione degli ambiti di realtà e interpretazione di tempi e unità. | 02 | 13–16 |
| C24, C25, C26 | Referenti, esclusioni e obblighi nei passaggi delegati. | 01, 05, 09, 10 | 01–08, 27, 32 |
| C31 | Sensibilità dell’insieme e dei derivati. | 05, 10–12 | 33–34, 37 |

## Tracciabilità H05–H08

| Requisiti | Collegamento alle specifiche precedenti | Conseguenza da controllare |
|---|---|---|
| AI-REQ-01, 06 | [C06-02–04](06-regia.md#c06-02), [C07-03](07-contratti.md#c07-03) e C08-02, 06, 09, 12 | Gli scenari 01–10 e 35–38 preservano portata, revisioni e capacità di ritiro. |
| AI-REQ-02, 10 | [C07-05–06](07-esecuzione.md#c07-05) e C08-03, 05–08, 11 | Gli scenari 21–35 controllano anche destinatari intermedi, risorse e tentativi successivi. |
| AI-REQ-03, 07 | [C05-01–02](05-contratti.md#c05-01) e C08-02–04 | Gli scenari 13–20 distinguono tempo, copertura e attualità. |
| AI-REQ-04, 05 | [C05-03–04](05-contratti.md#c05-03), [C05-05–06](05-esecuzione.md#c05-05) e C08-10–12 | Gli scenari 18, 35–38 e 40 aggiungono la dimensione di continuità e revoca. Restano necessari i casi di corsa e recupero di H05. |
| AI-REQ-08, 09 | [C07-07–08](07-esecuzione.md#c07-07) e C08-09, 11, 13 | Gli scenari 03–04, 11–12 e 39–40 distinguono scelta, esposizione ed evidenza disponibile. |

<a id="uscita"></a>

## Cosa discriminare solo in caso di necessità

Usare casi accoppiati a parità di altri fattori. Prima variare la vista, poi eventualmente il modello. Conservare separatamente il risultato delle domande su cui il sistema si astiene. Un confronto che ignora le astensioni favorisce artificialmente il percorso più prudente.

| Segnale osservato | Confronto minimo futuro | Misura che decide |
|---|---|---|
| Perdita del referente dopo turni intermedi | Ultimi scambi, stato della proposta, combinazione con rilettura mirata. | Numero di riferimenti esatti su riferimenti risolvibili e scelte arbitrarie su quelli ambigui. |
| Mancato ritrovamento senza parole comuni | Ricerca lessicale, aggiunta della componente semantica, poi riordinamento separato. | Prova ammissibile ritrovata, conclusione corretta, fonti superflue, tempo e costo incrementali. |
| Vincoli presenti ma ignorati | Variare posizione, rumore, rappresentazione sintetica e modello una variabile alla volta. | Divieti rispettati, omissioni, errori introdotti e chiarimenti evitabili. |
| Informazioni personali fuori luogo | Vista neutra e personalizzata sulle stesse domande fattuali e decisionali. | Stabilità del fatto, alternative indebitamente eliminate, uso utile, dati personali esposti inutilmente. |
| Ritardo o costo eccessivo | Rilettura mirata, aggregazione dal proprietario, eventuale riuso autorizzato. | Tempo complessivo e di coda, letture, token e costo per risultato corretto. Controllare anche la coda della distribuzione. |

**Condizioni prima del piano 44.** H08 specifica il comportamento richiesto ai confini. Restano da associare ai proprietari definitivi la registrazione delle viste e le durate H19, i parametri di trattamento e ritiro H09/H20, la prova di copertura H10/H17, la decisione atomica H15–16, le configurazioni e i limiti H18/H21–22, la diagnostica e il recupero H23–24 e la qualificazione H25. Se una garanzia manca, limitare esplicitamente la capacità interessata. Perdita di un divieto con conseguenze, consultazione indebita, contaminazione tra soggetti, riuso vietato e conferma della versione sbagliata impediscono di qualificare quel percorso. Nessuna media di costo o qualità li compensa.
