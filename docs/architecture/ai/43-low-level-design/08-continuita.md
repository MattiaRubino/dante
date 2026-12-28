# H08 · Continuità, esposizione, revoca e ripresa

[HLD](../42-high-level-design/08-contesto.md) · [Contratti](08-contratti.md) · [Composizione](08-composizione.md) · [Accettazione](08-accettazione.md)

<a id="c08-09"></a>

## C08-09 · Identificare ciò che la persona ha visto

La selezione «la seconda» si risolve nell’universo delle opzioni presentate su quella vista. Le alternative calcolate, quelle offerte, quelle effettivamente rese disponibili e quelle scelte sono insiemi diversi. La ricevuta del client documenta un evento di presentazione entro i limiti tecnici del canale. Non dimostra che la persona abbia letto, compreso o approvato.

| Dato logico della vista | Fonte proposta | Regola |
|---|---|---|
| Superficie, ramo, riferimento del lavoro, destinatario, revisione dell’elenco e relativo ordine | Server che emette la vista | Legare ogni posizione alla revisione che l’ha prodotta. Una nuova versione crea una nuova mappa. |
| Opzione, versione dell’oggetto, origine, eventuale gruppo o pagina e base di calcolo | Proprietario della proposta | Usare identificatori stabili. Un’etichetta ripetuta o tradotta non basta. |
| Porzione presentata e relativo ordine locale | Riscontro della superficie riferito alla versione emessa | Accettare solo sottoinsiemi e ordinamenti verificabili. Specificare se la numerazione è globale o relativa alla pagina. |
| Selezione, testo citato, risposta a domanda pendente | Azione corrente del canale | Controllare compatibilità con attore, ramo, versione e scopo. Il dato client è un’indicazione da verificare. |
| Stato corrente, diritto di lettura e possibilità di modifica | Servizio proprietario al nuovo turno | Un riferimento valido storicamente può essere inutilizzabile oggi. |
| Motivo e intervallo di conservazione | Regola del servizio e vita del lavoro | Per un elenco effimero bastano riferimenti temporanei. Per una proposta riprendibile conservare ordine e legami minimi nel perimetro ammesso. |

**Risoluzione proposta.**

In Home il riscontro appartiene a una superficie, una sessione e una versione della proposta. La lettura sotto blocco usa identità e stato della conversazione, versione del turno e campi necessari a ricostruire la base mostrata. Escludere titolo della chat, contabilità del modello e ricevute di operazioni estranee. La ripetizione del riscontro richiede ancora l’accesso interattivo. [Validità e conservazione](19-persistenza.md#ricevute-home).

**Fine della disponibilità.** Ritirare la ricevuta operativa quando la proposta non è più utilizzabile. Per i piani Home, risolvere la scelta sulla versione corrente prima del cambio di revisione. Nella stessa transazione ritirare tutte le presentazioni di quel piano, anche se la risposta successiva sceglie una sola alternativa. Un annullamento della transazione conserva la vista precedente. Una lista consultabile per citazione conserva il proprio ordine per superficie e sessione, senza autorizzare comandi. L’archiviazione ritira anche questi riscontri. La perdita di accesso impedisce subito la risoluzione. La [pulizia](19-persistenza.md#ricevute-home) procede anche senza un altro turno.

1. Identificare il perimetro autorizzato del turno e le eventuali citazioni o selezioni esplicite. Un riferimento esplicito a una lista precedente può essere diverso da ciò che è aperto sullo schermo. Una selezione ambientale non sovrascrive una citazione intenzionale.
2. Ricostruire gli universi candidati dalla selezione, dalla domanda ancora aperta, dall’elenco del lavoro e solo se necessario dalla cronologia ammessa. Eliminare i riferimenti incompatibili con tipo di oggetto, revisione e visibilità. La somiglianza testuale può suggerire candidati, senza certificarli.
3. In presenza di due indicazioni intenzionali incompatibili, chiedere quale usare. Per una conferma o un effetto esigere identità risolta e base esatta secondo il dominio. Per orientamento può bastare UNIQUE_IN_SCOPE se l’insieme delimitato è davvero coperto. Si applicano i [requisiti sui riferimenti](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/references.py#L11-L30).
4. Risolvere l’ordinale sulla vista originale. Se l’ordine era filtrato o personalizzato sul client e non è ricostruibile, ripresentare le opzioni consentite. Se l’oggetto è scomparso, nessuna sostituzione per posizione. Se è stato aggiornato, distinguere quale opzione era stata offerta e che cosa è possibile oggi.
5. Rileggere condizioni correnti e invalidare approvazioni legate a versione o contenuto cambiati. Applicare [C06-04](06-regia.md#c06-04). In caso di ambiguità residua chiedere una sola distinzione utile, evitando di nominare opzioni che il soggetto non può vedere.

**Ripresentazione nella Home privata.** La prova tecnica identifica turno, revisione, superficie, pagina, sessione e ordine. Al riscontro rileggere il ramo e il turno sotto blocco, anche se la sessione applicativa li ha già caricati. Una preferenza ambigua non sposta il consenso sulla vista più recente. Per un elenco di calendario ripetuto, solo una data e un fuso comuni permettono di rileggerne il contenuto attuale senza ulteriore selezione. Non riportare annotazioni o prezzi del vecchio ordine. Per una variante esplicita, individuare prima l’opzione nella vista citata sulla superficie che l’ha ricevuta. Per il piano settimanale ripetere la verifica di tutte le alternative ancora ammissibili. Se cambia l’ordine, chiedere una nuova scelta senza assegnare un voto alla precedente.

### Esempio ridotto di passaggio fra dispositivi

Alias sintetici. Il telefono ha ricevuto la revisione 7, il browser mostra la revisione 8. La persona risponde dal telefono al messaggio della revisione 7. Le strutture illustrano relazioni logiche interne, senza definire una rotta pubblica.

```json
{
  "shown": [
    {"view": "v7", "positions": ["individuale", "laboratorio"], "presented": [1, 2]},
    {"view": "v8", "positions": ["laboratorio", "individuale"], "presented": [1, 2]}
  ],
  "reply_to": "v7",
  "ordinal": 2,
  "resolved_option": "laboratorio",
  "changed_field": "day",
  "keep": ["no_move", "course_identity"],
  "invalidate": ["availability", "collisions", "old_approval"]
}
```

La corrispondenza resta «laboratorio». Se il telefono ha inviato soltanto «la seconda» e nessun elemento consente di scegliere fra le due viste, l’esito diventa AMBIGUOUS_TARGET. Se il telefono era offline, rifiutare una conferma basata su una versione superata e proporre la rilettura. Il collegamento alla vista recupera l’intenzione. L’esecuzione usa i diritti e le versioni correnti.

### Stato della conversazione

- **Cambio di ramo.** La discendenza selezionata determina gli scambi disponibili per il seguito normale. Un ramo parallelo non eredita per prossimità gli scambi avvenuti dopo la biforcazione. Una regola adottata separatamente può avere ambito più ampio della chat.
- **Riferimento ad altra chat.** Risolvere l’oggetto della ricerca, verificarne il perimetro e recuperare i passaggi indispensabili. Se il riferimento è ambiguo, chiedere una scelta ammessa. Se la fonte manca per un limite tecnico, accettare un brano fornito lecitamente dalla persona soltanto quando il trattamento è consentito. Se esiste un diniego, rispettarlo anche nelle modalità alternative. Un recupero a solo scopo di orientamento non riattiva le attività.
- **Correzione e modifica storica.** Una nuova versione di un messaggio invalida i derivati dipendenti. Le azioni già compiute conservano le proprie ricevute. Una modifica del messaggio non esegue l’operazione inversa.
- **Voce e streaming.** Distinguere generato, trasmesso, presentato e interrotto. Una seconda alternativa generata ma mai riprodotta non fornisce un referente affidabile. Per l’audio serve una posizione di riproduzione associata al contenuto. Se manca, riproporre le alternative. Nessuna trascrizione provvisoria autorizza un effetto.
- **Modalità temporanea.** Applicare separatamente impostazioni di lettura della memoria, scrittura della memoria, salvataggio della cronologia e continuità autorizzata del lavoro. Se il profilo temporaneo esclude una di queste operazioni, non riprodurla tramite sintesi, strumenti o cache. I controlli necessari all’autorità rimangono in vigore.

**Routine omonime in Home.** Per il [consuntivo](../../../frontend/home/chat.md#tempo-registrato-per-una-routine), il turno corrente può offrire l’inizio di due serie distinguibili secondo [K46](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k46). Il pulsante e la risposta scritta seguono la stessa risoluzione. La data da sola vale solo se univoca. Una terza omonima invalida l’intera scelta, anche quando il testo selezionato sembra ancora corretto. Le pagine precedenti non espongono i pulsanti né riutilizzano il risultato come fonte.

<a id="c08-10"></a>

## C08-10 · Compressione e riuso

La continuità proposta combina stato applicativo essenziale e passaggi recuperabili quando consentito. Una sintesi facoltativa registra finalità, fonti e revisioni, punti esclusi, copertura, trasformazione e limitazioni. Può orientare una ricerca. Per una citazione esatta, un divieto, il termine di un incarico, una conferma o la versione di un oggetto, usare un riferimento affidabile alla fonte autorizzata o il dato indipendente adottato dal proprietario.

Per le sintesi tra chat di Home conservare soltanto il vincolo alla versione della fonte e la risposta di ripiego. Verificare nuovamente proprietario, permesso, isolamento, ramo e versione prima della proiezione. Durante il ricalcolo una risposta breve che dipende da quella sintesi perde il proprio sostegno insieme alla sintesi, anche se il turno resta leggibile. Una chat nuova con lo stesso titolo non sostituisce la fonte. La sintesi per argomenti non trasporta una proposta né permette di confermarla da un’altra chat. Vedi [V11](raccordi-casi.md) e [ritiro selettivo](09-controllo.md).

Nella cronologia del ramo, verificare ogni citazione sull’originale anche quando è annidata, indicizzata o rappresentata da un estratto. Se il passaggio compare in più contesti, l’attribuzione è ambigua anche quando le occorrenze si sovrappongono. La pura ripetizione dello stesso passaggio senza altro contenuto non crea un secondo contesto. Una rettifica non autorizza a riattribuire l’estratto a un punto diverso.

| Oggetto riusato | Condizioni minime | Invalidazione o ripiego |
|---|---|---|
| Prefisso del modello | Configurazione e regime di trattamento compatibili, stesso contenuto riusabile. Preferire parti statiche senza dati personali. | Se la politica di isolamento o conservazione è incompatibile, escludere quella configurazione. Il risparmio di calcolo non certifica attualità. |
| Vista o risultato di lettura | Stessa finalità e compartimento, autorizzazioni attuali, soggetto, perimetro, versione, semantica temporale, copertura, trasformazione e validità sufficienti. | Nuova lettura se cambiano calendario, criteri, autorizzazioni o coerenza. Per una fascia includere anche le aggiunte prima assenti. |
| Estratto, sintesi, vettore o indice | Linea di derivazione, versione della rappresentazione, dipendenze, esclusioni e regole di ritiro applicabili. | Inibire subito l’uso e ricostruire dalle sole fonti ammesse. Se il contenuto è misto e inseparabile invalidare l’intera unità. |
| Sessione o compattazione remota | Trattamento ammesso, collegamento affidabile a fonti e ambito, capacità di escludere dati ritirati e di preservare obblighi decisivi. | Se non dimostrabile, ripartire con una vista fresca da Dante. Nessun recupero di diritti tramite ID della conversazione remota. |
| Decisione o ricevuta | Identità dell’operazione e diritto di lettura correnti. | Le decisioni superate sono storiche. Le ricevute non si eliminano per autorizzare una ripetizione. Consultare lo stato corrente separatamente. |

Una chiave corretta riduce gli scambi accidentali, ma non basta come verifica di autorizzazione. Prima di ogni riuso confrontare dipendenze e generazioni correnti. Una scadenza temporale è un limite superiore al riuso. Non protegge da una revoca avvenuta prima. Se non esiste una versione attendibile per una conclusione ad alto impatto, rileggere il proprietario o astenersi.

**Passaggio a un secondo modello.** Verificare che il primo tentativo non abbia prodotto un effetto da riconciliare. Ricalcolare necessità, trasferibilità, formato, costo marginale, tempo residuo e trattamento cumulativo. Creare un nuovo ConsumerContext e un nuovo tentativo con storia dei precedenti riferimenti. Nessun trasferimento automatico di prompt grezzi, ragionamento interno, risultati esclusi, riferimenti remoti opachi o memorie proprie di un altro destinatario. Se il secondo provider non può ricevere la condizione decisiva, non può prendere quella decisione.

<a id="c08-11"></a>

## C08-11 · Dal controllo d’accesso al riscontro

Tre domande vanno mantenute separabili. «Dante può acquisire il dato per questo scopo?», «questo destinatario tecnico può ricevere questa rappresentazione?» e «la persona finale può conoscere questa conclusione?». L’eventuale effetto ha un controllo aggiuntivo. I confini del codice sono [CONTEXT_EXPOSURE, MODEL_EGRESS, EFFECT e PUBLICATION](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/policy.py#L18-L24). Il filtro iniziale di acquisizione usa inoltre i diritti del proprietario. Non si aggiunge un valore inventato all’enumerazione.

### Esempio di tre registrazioni diverse

Nel caso H05, il compositore prepara i segmenti a, b e c per un interprete esterno ammesso. La disponibilità viene calcolata in Dante. Il pannello riceve soltanto la finestra quando si verifica la condizione.

| Domanda | Registrazione da consultare | Limite |
|---|---|---|
| Che cosa era previsto per l’interprete? | ConsumerContext e sua sequenza di rappresentazioni. | Una vista pronta può non essere mai inviata. |
| Quali dati potrebbero aver lasciato il confine e verso chi? | ContextManifest collegato al tentativo EgressAttempt, incluse limitazioni e trasformazioni note. | L’accettazione esterna non dimostra l’attenzione del modello a ogni elemento. |
| Da quali premesse dipende «non hai 45 minuti»? | BasisManifest della conclusione, con configurazione di occupazione, intervallo, lettura, copertura e versioni pertinenti. | I dati di agenda possono aver fondato la risposta senza essere usciti verso l’interprete. |

Per un modello opaco, trattare come potenzialmente influenti i dati materiali che gli sono stati esposti nel contesto pertinente se non si riesce a escluderne l’influenza. La mancata citazione non dimostra indipendenza. Una prova calcolata localmente può invece essere ripetuta su fonti ammesse per separare la dipendenza dalla formulazione generata.

### Stati compatibili con main

I valori sono quelli di [EgressAttempt](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/egress.py#L123-L152). Gli esempi non introducono uno stato UNKNOWN in ExposureState. L’incertezza sul contenuto effettivamente elaborato oltre il confine è una limitazione esplicita, distinta dall’osservazione dell’invio.

| Evento | Invio | Accettazione | Esposizione | Esito |
|---|---|---|---|---|
| Controllo fallito prima dell’invio | NOT_STARTED oppure FAILED_BEFORE_SEND | NOT_APPLICABLE | NOT_SENT | NOT_DISPATCHED |
| Richiesta uscita, poi timeout senza riscontro affidabile | DISPATCHED | POSSIBLE | POSSIBLE | TIMED_OUT |
| Accettazione confermata, risposta completata | CONFIRMED_SENT | ESTABLISHED | ESTABLISHED | COMPLETED |
| Accettazione confermata, elaborazione poi interrotta | CONFIRMED_SENT | ESTABLISHED | ESTABLISHED | CANCELLED se accertato, altrimenti UNKNOWN |

Un manifesto NOT_SENT ha elenco di frammenti esposti vuoto. Un tentativo inviato richiede decisione ALLOW e ammissione ADMITTED correnti. Un errore di trasporto successivo non cancella la precedente esposizione. Separare le disposizioni per ogni destinazione, compresi servizi di conteggio, selezione, ricerca, valutazione ed eventuale riassunto. Le trasformazioni opache non possono generare un elenco inventato dei contenuti effettivamente visti.

In Home verificare la versione della richiesta ammessa prima dell’invio e del rilascio, inclusi lingua, fuso, collegamenti e presentazione del turno. Il confronto è transitorio. Per NOT_SENT lasciare vuoti anche fonti esposte e riferimenti alle trasformazioni del materiale. Per pubblicare, riscontrare la vista del consumatore e il manifesto dell’ultimo tentativo con esposizione accertata. Verificare revisioni del lavoro e del piano, valutazione, scopo, compartimento, destinatario, frammenti ordinati, fonti, trasformazioni, limitazioni e istanti. Se manca il riscontro trattenere la risposta e riconciliare il costo del tentativo già effettuato. Un invio incerto resta possibile anche in assenza di risposta.

<a id="c08-12"></a>

## C08-12 · Revoca, rettifica ed eliminazione durante il lavoro

Ogni proprietario mette a disposizione un controllo corrente della revisione o della generazione pertinente. La proiezione conserva le dipendenze necessarie al confronto. Un segnale asincrono accelera lo sgombero di copie e indici. La correttezza non deve dipendere dal fatto che arrivi prima dell’uso successivo.

```mermaid
sequenceDiagram
    participant P as Proprietario
    participant D as Regia
    participant G as Gateway
    participant R as Destinatario
    P-->>D: Fonte e generazione ammesse
    D->>G: Vista e dipendenze
    G->>P: Ricontrollo prima della consegna
    P-->>G: Decisione corrente
    G->>R: Invio autorizzato
    P-->>D: Revoca o cambio della base
    D->>G: Interrompi se possibile
    R-->>G: Eventuale risposta tardiva
    G-->>D: Esito ed esposizione osservata
    D->>P: Verifica prima di riuso o pubblicazione
    P-->>D: Base precedente inammissibile
    D->>D: Invalida e rivaluta le parti
```

| Punto della variazione | Azione necessaria | Cosa preservare |
|---|---|---|
| Prima del recupero | Filtrare alla fonte e impedire che il dato escluso condizioni il riordinamento. | Eventuale risposta indipendente. |
| Durante la composizione | Scartare proiezione e derivati interessati, comprese sintesi, scelte di ranking e alternative condizionate. | Parti indipendenti solo dopo nuova verifica. |
| In coda prima del trasferimento | Riesaminare il mandato al prelievo e prima del confine di consegna. Revoca precedente alla decisione finale blocca l’invio. | Evidenza corretta dell’assenza di invio se dimostrabile. |
| Dopo la consegna o durante lo streaming | Interrompere dove possibile. Bloccare nuovi invii e frammenti da pubblicare. Valutare ritiro presso il fornitore se supportato e dovuto. | Riscontro storico onesto di quanto già comunicato. |
| Prima di una scrittura locale | Verificare la versione e la facoltà nella decisione atomica del proprietario. Una generazione superata non può scrivere. | Esiti già confermati ed eventuale necessità di riconciliare. |
| Dopo la pubblicazione | Rivedere visibilità e accessi futuri, invalidare derivati e avvisi pendenti. | Non promettere il richiamo di informazioni già viste. |

**Intervallo fra decisione e rete.** Evitare transazioni database aperte durante la chiamata remota. Definire nel servizio d’invio il punto in cui il messaggio viene affidato al trasporto e l’ordine rispetto alle revoche locali. Se la revoca corre con un invio che potrebbe essere già partito, registrare l’incertezza e bloccare riuso e pubblicazione incompatibili. Non promettere esclusione istantanea presso un terzo. Se una classe di dato richiede una garanzia che quel confine non offre, escluderne il trasferimento.

**Lettura finale concorrente.** Per pubblicare un risultato locale, acquisire la revisione del contesto applicativo prima del blocco della sessione, nello stesso ordine degli scrittori della memoria. Leggere la sessione con un nuovo comando SQL. Una query che attende solo il blocco della sessione può conservare la revisione del contesto precedente al commit di una revoca concorrente. Tenere entrambi i blocchi fino al termine della breve transazione di pubblicazione. [La controprova su PostgreSQL](../../../workstreams/44-implementation-plan/registro.md#ritiro-consegna) distingue revoca confermata e rollback.

**Ritiro selettivo e riavvio.** Collegare un derivato alle revisioni che l’hanno prodotto. Quando la fonte cambia, rendere non utilizzabili le versioni impattate e impedire che un worker precedente le ripubblichi. Per un azzeramento di ambito, proteggere anche le nuove elaborazioni da una rilettura della storia precedente al limite di ritiro. Usare l’ordine affidabile di acquisizione della fonte, separato dalla data del fatto raccontato. Se il sistema non può distinguere il materiale ammissibile, sospendere quel riuso. Dopo un ripristino riallineare prima le revoche e ricostruire indici e proiezioni secondo le versioni correnti.

**Chat eliminata.** Applicare l’[accordo del 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata). Un’ipotesi sostenuta solo dalla chat perde il diritto di riuso. Una stima con prove indipendenti si ricalcola. Una regola adottata separatamente, un evento confermato o un incarico autonomo seguono la propria autorità e rimangono gestibili. Se la fonte era indispensabile bloccare la fase dipendente. Per H05 il ritiro del mandato produce REVOKED come previsto da [C05-05](05-esecuzione.md#c05-05). La semplice indisponibilità temporanea della fonte segue la disciplina della copertura. H08 non aggiunge uno stato al ciclo di H05.

<a id="c08-13"></a>

## C08-13 · Osservabilità e passaggio a H09

Per la domanda sul motivo ripetere la selezione con i permessi correnti prima di recuperare i valori. Unire solo le premesse che hanno determinato la risposta e verificare le loro revisioni nella stessa diramazione. Dopo una revoca omettere il motivo non più dimostrabile anche alla riapertura. La misura di verifica della spiegazione distingue famiglia ed esito. Escludere testo, ora, riferimenti personali e identità della fonte dalle etichette.

| Scopo | Conservare nel perimetro ammesso | Da evitare |
|---|---|---|
| Prestazioni | Fase, classe di fonte, profilo, intervalli di quantità, durata, riduzioni, stima e uso osservato. | Testi, dettagli del calendario e identificativi personali come etichette delle metriche. |
| Diagnosi protetta | Riferimenti opachi, revisione, motivo codificato, copertura, trasformazione e decisione al confine. | Copia automatica del prompt, hash isolati di testi personali facilmente riconoscibili, cache diagnostica indiscriminata. |
| Spiegazione alla persona | Fonti ancora visibili, decisione o proprietà che hanno influenzato il risultato, limiti e possibilità di correzione. | Rivelare risorse di terzi o attribuire certezza causale alla semplice presenza di un dato. |
| Apprendimento | Riferimento al risultato, opzioni offerte, disponibilità nota, eventuale scelta esplicita e condizioni. Solo se il trattamento è ammesso. | Trattare un’esposizione, un vincolo imposto o l’esecuzione automatica come preferenza. |

H09 riceve solo eventuali candidati autorizzati alla valutazione di memoria, con origine, autore, soggetto, stato di affermazione o ipotesi, scopo, periodo, eccezioni, limiti, versione e dipendenze di ritiro. L’uso nel turno non comporta iscrizione automatica. La decisione B+C consente l’individuazione autonoma di valore entro gli ambiti ammessi. [C09-01–04](09-ammissione.md) disciplinano l’ammissione. [C09-12](09-consolidamento.md#c09-12) restituisce a H08 il materiale applicabile. [C09-14–17](09-controllo.md#c09-14) precisano le differenze fra pausa, ritiro e protezione dalla ricostruzione. Il consumatore H08 richiede comunque pertinenza e autorizzazione attuali al riuso.
