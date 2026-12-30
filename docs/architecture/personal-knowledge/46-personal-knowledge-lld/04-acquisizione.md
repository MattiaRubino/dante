# 46.4 · Specifica di acquisizione e riconciliazione

[HLD](../45-personal-knowledge-hld/04-tre-ingressi.md) · [K01–K12](01-contratti.md) · [Persistenza e ripresa](05-persistenza-ingressi.md) · [Casi](06-casi-ingressi.md)

**Contratti proposti K13–K22** in estensione a K01–K12. Identificatori illustrativi, nessun formato di rete imposto al prodotto. La validazione si applica al contributo di conoscenza senza ostacolare un salvataggio nativo indipendente e consentito.

## K13 · Dichiarare la semantica alla configurazione

Nel [contratto per i produttori](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) la decisione del proprietario deve identificare la configurazione completa. L’uguaglianza della versione di politica e della colonna non basta per autorizzare un nuovo scopo, una definizione diversa o un diverso responsabile. Ripetere il confronto alla proiezione anche se la popolazione è stata già qualificata.

Nel [contratto interno](../../../workstreams/44-implementation-plan/registro.md#ciclo-conoscenza) legare proprietario, definizione, colonna e significato a uso, relazione, trattamento e revisione della politica. Richiedere i riferimenti di conservazione, occorrenza, ripetizione, copertura e reset prima della qualificazione. Il cambio di significato impone una nuova definizione versionata. L’autorizzazione può restringere gli usi della definizione. Il Profilo mantiene le famiglie previste dal prodotto. Per decisione del titolare è escluso un modulo generico per inserire coppie di nomi e valori. La configurazione qui descritta compete al produttore nativo.

Il produttore registra una definizione versionata prima di alimentare un uso nuovo. La definizione identifica il significato della colonna o della misura nel dominio. Un’istanza fornisce il valore e la base materiale. Nel futuro strumento che supporta la configurazione manuale, l’interfaccia del produttore presenta un esempio del secondo inserimento, del risultato in caso di correzione e del perimetro di riuso. Non esporre i codici interni come opzioni del prodotto.

| Campo della definizione | Vincolo | Se assente o incompatibile |
|---|---|---|
| producerKind, definitionRef, fieldRef, version | Chiave immutabile nella famiglia del produttore. La posizione della colonna non è identità | Uso di origine soltanto |
| semanticKind, subjectKind, role | Tipo di quantità o relazione, cosa descrive, ruolo di chi compila. Consentire più campi con ruoli differenti nella stessa riga | Escludere attributi personali con soggetto ignoto |
| stage | Modello, previsto, assegnato, eseguito, osservato, valutato o derivato | Nessun passaggio implicito da previsto a eseguito |
| valueType, unit, scaleRef, precision | Numero decimale finito, quantità, conteggio, durata, stato, appartenenza, testo o riferimento. Scala nominale, ordinale o quantitativa dichiarata | Nessuna conversione fondata sull’etichetta |
| updateMode, timeBasis, resetPolicy | Punto, incremento, contatore, intervallo, stato, movimento o valutazione. Precisare istante, finestra, giorno civile, serie e reset | Non calcolare variazioni o totali ambigui |
| occurrenceKey, repetitionKey, coverage | Grana del dato, identità della singola prova, perimetro completo o parziale | Nessun conteggio di righe ripetute per indice visivo |
| allowedPurposes, sensitivity, retentionClass | Limite massimo stabilito dal proprietario, ulteriormente ristretto dalla decisione personale e dal contesto corrente | Uso nuovo chiuso. L’autore del template non può concedere permessi |
| dependencies, formulaRevision | Sorgenti necessarie, periodo, precisione, funzione, versione e trattamento dei mancanti per un derivato | Vietata la promozione del risultato privo di base |

Un’etichetta può cambiare senza transcodifica. Una conversione esatta e reversibile tra unità dello stesso significato conserva il valore originale e la regola di trasformazione. Il cambio di soggetto, stadio, significato, scala incompatibile o modalità di aggiornamento apre una nuova definizione. Conservare le regole storiche finché ammesse. Nessuna riscrittura retroattiva senza un comando di migrazione esplicito, anteprima e possibilità di interrompere.

### Esempio di definizione risolta dal server

```json
{
  "definitionRef": "reading-log",
  "fieldRef": "pages-read",
  "version": 3,
  "subjectKind": "self",
  "semanticKind": "reading.pages_completed",
  "stage": "observed",
  "valueType": "integer",
  "unit": "page",
  "updateMode": "increment",
  "timeBasis": "episode",
  "occurrenceKey": "readingSessionRef",
  "repetitionKey": "entryRef",
  "coverage": "reported_only",
  "allowedPurposes": ["personal_reading_summary"],
  "sensitivity": "ordinary",
  "retentionClass": "source_bound",
  "role": "reader",
  "resetPolicy": "not_applicable"
}
```

Per una posizione corrente servono un altro campo, il riferimento all’edizione e modalità stato. Due edizioni diverse possono usare numerazioni incompatibili. Dal passaggio da 40 a 80 si conosce uno spostamento della posizione. Per affermare «lette 40 pagine» serve ulteriore evidenza, perché è possibile saltare o rileggere pagine.

## K14 · Identità del contributo

| Identità | Durata e uso |
|---|---|
| requestRef | Un comando e i suoi retry presso il proprietario. Usare K07 |
| deliveryRef | Una notifica con riconsegne. Non identifica un episodio |
| ownerKind + nativeRef | Oggetto stabile corretto tramite il dominio di origine |
| materialRef + ownerRevision | Versione effettivamente letta. Comparare revisioni solo sotto lo stesso ordinamento dichiarato |
| rootRef | Origine indipendente di quel contributo. Una copia eredita la radice e un calcolo può avere più radici |
| episodeRef | Episodio reale quando identificato. Due osservatori indipendenti possono riferirsi allo stesso episodio |
| observationSlot | Dimensione e grana dentro l’episodio, ad esempio distanza finale, singolo giro, ripetizione o misura pre/post |
| viewRef | Vista da cui l’utente ha interagito. Non partecipa al conteggio |
| correlationRef, causationRef | Raggruppano gesti ed effetti per diagnosi e arresto dei cicli. Non sostituiscono le chiavi precedenti |

Tutti i riferimenti devono essere verificati nel perimetro della persona. Una stessa sessione può avere distanza e tempo. Due misure dello stesso tipo nella stessa sessione possono essere legittime, quindi una chiave unica sul solo episodio distruggerebbe informazione. Se manca un’identità condivisa non inventarla tramite hash di titolo, data e valore.

Nel [lettore di prova](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) la radice della misura puntuale comprende produttore, campo, riga, incarnazione della riga, esecuzione e posizione della misura. Verificare anche la revisione attesa prima e dopo l’accesso. Una consegna della vecchia incarnazione non sostituisce la nuova.

## K15 · Ingresso strutturato dai Mondi

Per le nove classi di produttore simulate, compreso l’obiettivo, il cursore attesta un intervallo completo con origine e destinazione. Applicare rettifiche e spostamenti confrontando la revisione precedente, rifiutare i salti e ignorare la ripetizione già attestata. Il risultato conserva riferimenti, intervalli e dipendenze. Recuperare il valore dal proprietario, con nuova verifica dopo la lettura. Ridirigere allo stesso proprietario una richiesta di correzione.

Per [Programma e Percorso](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) il produttore attesta la versione effettivamente assegnata e l’identità dell’esecuzione, oppure tappa, criterio e prova. La sessione si rilegge alla fonte anche dopo una correzione. L’aggiunta o lo spostamento di un appuntamento non modifica un traguardo già attestato senza data. Una misura puntuale sulla persona richiede il soggetto verificato, la versione corrente e lo scopo locale D5. Il solo punto non dimostra un vincolo valido per un intervallo.

Per gli [adattatori dei produttori futuri](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) il proprietario abilita separatamente lettura di durata, misura, proiezione di campo oppure proposta locale protetta. Verificare anche la singola operazione e la versione della definizione. Una voce puntuale protetta deve corrispondere a riga, incarnazione, esecuzione, posizione stabile e revisione attese prima di consultare il produttore. L’attestazione non contiene il valore sanitario.

Per un futuro strumento, il contratto minimo del proprietario espone cinque capacità logiche. Non richiede chiamate HTTP fra moduli dello stesso processo.

1. Descrivere i campi disponibili e le versioni applicabili al caso d’uso. Se lo strumento è in bozza o è una vista, non generare una nuova osservazione personale dal rendering.
2. Risolvere il riferimento al record autorizzato e restituire la versione tipizzata minima. Una formula restituisce dipendenze, non un nuovo voto.
3. Elencare le modifiche dal cursore precedente, comprese rimozioni, spostamenti di finestra e cambi di scopo. Dichiarare la completezza dell’intervallo.
4. Rivalidare la base prima dell’esposizione, incluso il significato del campo. Se manca un lettore storico, dichiararlo invece di applicare lo schema corrente al passato.
5. Rindirizzare modifica e ritiro al proprietario. Se il valore appartiene a un obiettivo Temporal, lo strumento conserva il collegamento. Se è proprio dello strumento, anche l’Inspector deve usare il comando dello strumento.

### Differenze per strumento

| Fonte | Identità minima oltre a U | Evento rilevante | Elaborazione |
|---|---|---|---|
| Registro | registro + voce + revisione | Aggiunta o rettifica | Nuova voce distinta anche se testo identico. Una rettifica sostituisce la versione della stessa voce |
| Misura | serie + campione + definizione | Inserimento, rettifica, reset | Applicare K18 per modalità. Il cambio di unità visualizzata non genera campione |
| Raccolta | oggetto + appartenenza + transizione | Entrata, uscita o cambio di stato | Contare oggetti o transizioni secondo la domanda. Una vista filtrata non cancella elementi |
| Checklist | versione modello + esecuzione + riga stabile | Spunta, annullamento, non applicabile | Ricalcolare numeratore e denominatore della sola esecuzione. Righe opzionali secondo criterio esplicito |
| Scheda | versione assegnata + esecuzione + gruppo + ripetizione + campo | Valore eseguito o correzione | Distinguere ripetizione da edit. L’ordine delle righe è presentazione |
| Movimenti | conto o bene + operazione + gamba | Carico, scarico, trasferimento, rettifica | Valutare unità e perimetro. Una coppia di trasferimento non diventa consumo |
| Programma | versione + voce + occorrenza collegata | Assegnazione, sostituzione o rimozione | Conservare la base effettiva assegnata. L’esecuzione è un riferimento separato |
| Percorso | percorso + tappa + criterio + prova | Avanzamento confermato o riesame | Rispettare criterio e prova. Il solo cambio data non aggiorna l’esito |
| Obiettivo | obiettivo + versione criterio + stato valutato | Risultato, rettifica o rivalutazione | Tenere distinta la misura dal verdetto. Una nuova soglia può cambiare il verdetto a misura invariata |

## K16 · Ingresso dalla chat

**Dichiarazioni indipendenti.** Per più preferenze esplicite nello stesso messaggio verificare la partizione completa della fonte originale e ogni soggetto. Conservare l’eventuale eccezione settimanale con la propria regola. Solo modifiche dirette con soggetti distinti, senza cancellazioni, conferme o riferimenti irrisolti. Se una parte non è verificabile non scrivere un sottoinsieme del gruppo. Il titolare rilegge l’intero turno e verifica tutte le modifiche sotto la stessa revisione prima di scrivere. Una sola generazione e una sola ricevuta comprendono tutti i campi e le rispettive origini. Il ritiro immediato elimina le versioni di quel gesto preservando le correzioni successive e lasciando riemergere le versioni precedenti ancora valide. Una cancellazione della chat segue D1. [Prove con due sessioni](../../../workstreams/44-implementation-plan/registro.md#audit-ingressi).

**[Preferenze coordinate](../../../workstreams/44-implementation-plan/registro.md#vincoli-dichiarati).** Verificare anche più dichiarazioni unite da congiunzioni, con o senza punteggiatura, direttive o soggetto dopo il verbo. Una congiunzione interna al nome o fra due dimensioni non individua da sola una nuova dichiarazione. Il limite di sedici asserzioni di `memory_claim_v1` comprende le eccezioni settimanali. La normalizzazione per il riconoscimento non sostituisce le porzioni originali nella prova.

**[Durata, fascia e destinazione](../../../workstreams/44-implementation-plan/registro.md#durate-e-parti).** Nelle dichiarazioni che indicano quanto tempo dedicare a un soggetto, la fascia può comparire anche fra quantità e destinatario. Conservare posizione e valore di ogni ruolo anche quando intervengono una rettifica o un’eccezione settimanale. Per l’abbinamento all’anteprima di un comando singolo resta necessaria la direttiva esplicita di memoria. Per la creazione di una serie resta necessaria la preferenza dichiarata. La durata dell’operazione non fornisce un valore personale mancante.

**[Dichiarazioni in un turno condiviso con il calendario](../../../workstreams/44-implementation-plan/registro.md#gruppi-misti).** Per più preferenze dirette e indipendenti il titolare ricostruisce una volta il gruppo sull’intero turno originale e mantiene l’ordine delle dichiarazioni anche se intervallate da operazioni di calendario. Ogni dichiarazione richiede la propria direttiva esplicita e un destinatario distinto. Le eventuali eccezioni contano nel limite delle asserzioni. Prima di pubblicare una sola revisione, verificare per ogni comando l’identità della fonte, la destinazione e i campi. Un elemento omesso, sostituito o invertito impedisce di salvare l’intero gruppo. Il testo dell’anteprima non è una fonte personale.

**[Destinatario comune all’interno del turno](../../../workstreams/44-implementation-plan/registro.md#revisione-regia).** Per una preferenza esplicita riferita all’attività di un singolo spostamento precedente nello stesso messaggio, verificare la dipendenza sulla fonte integra. La chat può riusare l’identità dell’anteprima o consultare la vista del giorno se la destinazione è occupata. Il titolare della conoscenza ricostruisce la richiesta e ricontrolla sotto blocco la corrispondenza univoca nella finestra del titolare, con giorno e fuso effettivi. Un omonimo di un’altra data non può sostituirla. Una discordanza impedisce di pubblicare la modifica. Non usare l’ultimo turno, l’ordine degli omonimi o una risposta del modello per completare il bersaglio. La ripresa fra turni conserva la propria prova sul turno padre.

**Esclusione preventiva.** Per [C09-01](../../ai/43-low-level-design/09-ammissione.md#c09-01) la proiezione tecnica del turno conserva `memory_boundary`. Il valore `next` appartiene al comando silenzioso, `excluded` al messaggio coperto. Entrambi escludono la sintesi. Conservare il divieto sulla variante modificata e sulle citazioni della fonte. Verificare anche presso il proprietario prima di registrare orari e preferenze. Per l’apprendimento controllare la proposta e la scelta prima di accodare il lavoro e alla rilettura. Il canale protetto che rifiuta l’acquisizione non crea un messaggio e non consuma il limite. Nessun aggiornamento retroattivo della cronologia.

Usare i [contratti linguistici della regia](../../ai/43-low-level-design/regia-modelli.md#lingua-interpreti). Verificare posizione e citazione sul testo effettivamente esposto, poi risalire al segmento locale della stessa revisione. Mantenere invariati soggetto, condizioni e negazioni. Una traduzione del modello non è evidenza letterale. Il cambio di lingua non modifica permessi, priorità o identità della conoscenza.

Per le [rettifiche indipendenti](../../ai/43-low-level-design/09-ammissione.md#c09-02), rileggere il testo originale e verificare un solo bersaglio. Durata e fascia possono essere corrette nell’uno o nell’altro ordine. Ogni dimensione deve comparire nella base e in una sola rettifica. Preservare le dimensioni non corrette e la validità della base. Adottare il risultato finale una sola volta, senza rendere operative le versioni intermedie. Non applicare questo percorso a due correzioni dello stesso campo, a un cambio di bersaglio o a una nuova condizione. In una richiesta mista mantenere autonomi l’esito di calendario e le rettifiche degli orari abituali.

Nel percorso locale per le preferenze, verificare la dichiarazione intera sia con durata prima della fascia sia nell’ordine inverso. Allineare ruolo, posizione, citazione originale e revisione. Conservare il legame fra regola ed eventuale eccezione. Una domanda, una citazione esterna o una condizione rimasta senza interpretazione non autorizzano il salvataggio. La [prova IT/EN](../../../workstreams/44-implementation-plan/registro.md#preferenze-verificabili) riguarda questa grammatica e non qualifica un interprete di testo libero.

Per [la durata](../../../workstreams/44-implementation-plan/registro.md#durate-dichiarate) ricostruire il valore completo in minuti prima di valutare la preferenza. Applicare lo stesso criterio a cifre, cardinali riconosciuti, frazioni e ore con resto inferiore a sessanta minuti. Una preferenza richiede da 1 a 1440 minuti. Un numero senza unità vale come minuti solo in risposta alla richiesta specifica di durata. La sola lettera «m» è ambigua in una dichiarazione personale. Distinguere il nome di un oggetto da una quantità, senza ricavare un titolo dai residui di una durata incompleta. Nella richiesta di uno spazio aggiuntivo per una serie, la durata esplicita vale per quella ricerca. La preferenza memorizzata e le occorrenze esistenti restano invariate.

Fra bersaglio e verbo di preferenza una validità completa può comparire senza virgola. Ricostruire due ruoli distinti soltanto se la condizione è interamente compresa. Dopo un titolo finale richiedere un separatore esplicito prima della validità. La data di inizio che identifica una serie è parte del bersaglio e non modifica la decorrenza della preferenza. Non usare la porzione finale di una condizione più lunga come se fosse una validità autonoma.

Anche nel [percorso mascherato delle preferenze](../../../workstreams/44-implementation-plan/registro.md#regia-eccezioni) ricostruire sotto il proprietario il valore di durata e la fascia dichiarati, indipendentemente dall’ordine. Il titolo appartiene al primo gruppo e può anche precedere o separare i valori se i confini sono univoci. Una seconda dichiarazione che cambia durata, fascia o entrambe questa settimana richiede la base per ciascuna dimensione variata, lo stesso bersaglio e un solo collegamento dall’eccezione alla base. La prima dichiarazione può comprendere un ordine di memorizzazione o una correzione esplicita, la seconda resta una dichiarazione. Qualunque omissione, trasferimento dell’ordine, inversione o perdita di condizione impedisce l’intera adozione. La scadenza si calcola con istante e fuso del turno.

<a id="eccezioni-coordinate"></a>

**Ambito di un’eccezione coordinata.** Nel percorso mascherato ogni dimensione collegata con `exception_to` deve avere una base nella dichiarazione corrente. Un valore in Profilo non colma un’omissione. Nel percorso diretto, due dichiarazioni esplicite distinte possono riguardare dimensioni diverse. Conservare il solo livello dichiarato per ciascun campo. Per due dichiarazioni separate riconoscere anche il connettivo di contrasto all’inizio della seconda. Entro una sola frase, il percorso mascherato separa una seconda dichiarazione settimanale completa introdotta da una virgola o da un connettivo. Conservare posizione della validità, forma originale e revisione. Ricostruire entrambe le parti prima dell’unica adozione. Escludere condizioni irrisolte, indicazioni a terzi, rettifiche sovrapposte e ulteriori bersagli. [Verifica IT/EN](../../../workstreams/44-implementation-plan/registro.md#eccezioni-collegate).

**[Predicato e bersaglio](../../../workstreams/44-implementation-plan/registro.md#preferenze-personali).** Per una preferenza espressa in prima persona mantenere soggetto e avverbio riconosciuto nella prova del predicato. Applicare gli stessi controlli quando il nome precede il verbo o segue un’azione esplicita. Il verbo non determina il tipo dell’oggetto. Verificare il nome anche per le regole con decorrenza futura. Rifiutare residui di altre dichiarazioni, attribuzioni riportate, limiti irrisolti e valori in conflitto. Un nome che somiglia a una durata senza esprimerne una può essere valido. Verificare anche la quantità che lo segue, senza consumarne l’inizio nella lettura del nome.

Per l’interpretazione mascherata, tenere distinte le posizioni di durata, fascia e nome anche quando manca la virgola prima del valore che precede il predicato. Nel costrutto con tempo dedicato a un bersaglio applicare le stesse regole di unicità dei ruoli della dichiarazione semplice. Una correzione sostituisce le sole dimensioni corrette. La regola settimanale mantiene la propria validità. Una preferenza per una serie non cambia le occorrenze esistenti.

Per i [modificatori prima del predicato](../../../workstreams/44-implementation-plan/registro.md#preferenze-personali) distinguere anche più ruoli adiacenti in ordine libero. Un ruolo duplicato o una condizione residua non diventano parte del titolo. Verificare anche la posizione nella fonte del singolo ruolo. Conservare il vincolo al turno padre quando il titolo è sostituito da un riferimento.

Applicare la stessa [regola sulla settimana](../../../workstreams/44-implementation-plan/registro.md#regia-settimana) nell’ingresso diretto e nell’interpretazione mascherata. Nella proposizione di eccezione la settimana può stare prima del verbo, tra verbo e valori o in coda. La posizione della qualificazione cambia le coordinate delle prove, lasciando intatte la durata e la fascia di base. Se manca l’ancora temporale nella risposta o compare nell’affermazione sbagliata, rifiutare l’intera proposta.

Per la [validità per dimensione](../../../workstreams/44-implementation-plan/registro.md#regia-validita), distinguere la dichiarazione singola con ambito settimanale o decorrenza futura dalla regola ordinaria con eccezione. Nel percorso mascherato la validità della dichiarazione singola può precedere il verbo, seguire i valori prima del bersaglio o essere separata dal titolo finale con una virgola. Riconoscere durata e fascia anche congiunte in entrambi gli ordini. La quantità in minuti può indicare la durata di una sessione o di un blocco, senza implicare una nuova attività. Una seconda validità o un qualificatore temporale rimasto nel titolo impediscono la proiezione. Nel percorso nativo un campo settimanale può esistere anche senza una base. Ogni campo segue il proprio livello e alla fine esclusiva della settimana tornano applicabili solo i valori di base ancora validi. Una richiesta autonoma di agenda può precedere o seguire la direttiva di memoria completa, senza interporsi fra regola ed eccezione. Conservare separatamente adozione della preferenza e decisione sull’anteprima.

Per la [rettifica esplicita](../../../workstreams/44-implementation-plan/registro.md#regia-significato) nello stesso turno, verificare sia le posizioni di origine sia la relazione orientata. Una rettifica sostituisce esclusivamente le dimensioni ripetute e mantiene l’ambito della base. Conflitto irrisolto, bersaglio diverso, condizioni residue, aggiunte senza base e collegamenti invertiti impediscono l’adozione. Nessuna riga intermedia per il dato superato.

In un chiarimento sostituire solo il titolo riconosciuto, anche quando il verbo precede il bersaglio. Controllare nuovamente tutti i campi e la decorrenza rispetto alla dichiarazione iniziale. Una preferenza con due durate su livelli diversi non costituisce una misura singola e non prova tempo svolto.

Per una [ripresa indiretta](../../../workstreams/44-implementation-plan/registro.md#riferimenti-misti) di preferenza verificare sul turno padre la ricevuta di adozione o correzione, i supporti dell’utente e l’identità tipizzata dell’unico soggetto. Rileggere i campi ancora efficaci e l’oggetto attivo prima di applicare il nuovo contributo. Il tipo indicato limita il collegamento. «La stessa attività» esclude le serie, «la stessa serie» ammette routine ed eventi ricorrenti e «la stessa routine» o «lo stesso evento ricorrente» richiedono il tipo preciso. Se il tipo cambia fra due turni, fermare la ripresa. Conservare il percorso specifico di «questa serie» dopo una creazione in calendario. Non convertire il riferimento in un titolo per la ricerca, la modifica di una fascia, l’annullamento programmato o la cancellazione. Se manca il collegamento, conservare i valori personali secondo D1 e fermare la nuova adozione.

Per la [dichiarazione congiunta](../../../workstreams/44-implementation-plan/registro.md#riferimenti-misti), l’orario può precedere o seguire la preferenza e più orari possono racchiuderla. Ricostruire la partizione anche prima dell’adozione, sul turno completo. Verificare separatamente il tipo del soggetto e la compatibilità degli orari. Adottare le parti valide nella stessa revisione. Se la proposta cambia fra risoluzione e scrittura, annullare la transazione.

Per i [riferimenti riordinati](../../../workstreams/44-implementation-plan/registro.md#riferimenti-misti), conservare l’ordine originale e la posizione di ogni ruolo anche quando la forma usata per calcolare i campi è diversa. Due occorrenze dello stesso verbo nello stesso segmento sono distinguibili solo con intervalli distinti e verificati. La citazione priva di posizione mantiene il requisito di unicità. Verificare anche la direzione del legame fra rettifica o eccezione e base. Un rinvio resta soggetto alla verifica del turno padre.

Per [gli orari abituali](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) ammettere anche l’orario anticipato rispetto all’azione e il contesto anticipato nelle domande. Verificare l’intera frase, la prima persona, la precisione dell’ora e la ricorrenza. Un giorno isolato, due ambiti inconciliabili, una condizione non interpretata o un orario ambiguo non autorizzano la nuova scrittura. Il lettore delle vecchie dichiarazioni conserva la grammatica originaria.

Per gli orari, verificare sia le proposizioni sulla fonte ammessa sia la loro provenienza nel turno appena salvato. Anche una riformulazione che lascia invariati i minuti può cambiare la condizione o invalidare le posizioni. Su discordanza annullare la scrittura dell’intero insieme e della relativa ricevuta. Vedi [verifica del proprietario](12-ammissione-famiglie.md).

Per [più orari nello stesso turno](../../../workstreams/44-implementation-plan/registro.md#dichiarazioni-composte) mantenere le posizioni sul testo originale per ogni proposizione completa e ricontrollare il turno diretto sotto il blocco del proprietario. Ogni proposizione deve identificare azione, orario e condizione senza prendere in prestito una qualifica incerta. Lo stesso valore ripetuto nella stessa condizione produce una sola voce. Valori incompatibili nella stessa condizione, compresa una dichiarazione di variabilità contraddetta da un orario fisso, richiedono chiarimento senza registrare il gruppo. Un divieto applicabile impedisce la scrittura composta. Nel solo dialogo irrisolto, una porzione diretta che corrisponde a una dichiarazione abituale può impedire il ripiego su testo integrale. La corrispondenza parziale non può mai autorizzare il salvataggio. Piano giornaliero, domande e citazioni seguono i propri percorsi.

**[Orari e preferenza nello stesso messaggio](../../../workstreams/44-implementation-plan/registro.md#dichiarazioni-congiunte).** Riconoscere la dichiarazione di preferenza prima, fra o dopo proposizioni autonome di orario. Ciascun gruppo deve consumare tutto il proprio testo e conservare le posizioni originali. Una congiunzione nel titolo non basta per separare. Verificare anche la compatibilità fra orari separati dalla preferenza. Una rettifica non può cambiare famiglia per vicinanza. Rispettare il limite preventivo prima di estrarre qualsiasi dato. In caso di conflitto circoscritto, conservare l’esito indipendente verificabile. Nessun aggiornamento quando il significato dipende da una parte che non si riesce a risolvere.

Per il turno diretto ammesso ricostruire sotto blocco la partizione dalla fonte salvata. Se si adottano entrambi i gruppi, una sola ricevuta EDIT lega i campi e gli orari alla stessa revisione nella stessa transazione. Se sono ammessi solo orari, rimane la ricevuta SOURCE. Il [ripensamento immediato](../../ai/43-low-level-design/09-controllo.md#c09-14) verifica revisione e supporto della singola voce. Non rieseguire la frase per decidere quali voci eliminare. Escludere la fonte ritirata dalle nuove sintesi e dalle acquisizioni successive.

Nel gruppo formato da orari abituali e una preferenza, un cambio di riga LF o CRLF può separare dichiarazioni personali complete. Conservare le coordinate della fonte anche con spazi o righe vuote intermedie. La preferenza deve essere completa sulla propria riga. Il separatore non autorizza la ricomposizione di frammenti, una deduzione sul soggetto o un comando di agenda.

Nella [rettifica di orario](../../../workstreams/44-implementation-plan/registro.md#rettifiche-orari) mantenere separati gli estremi della dichiarazione iniziale, del segnale di correzione e del nuovo orario. Una rettifica ridotta al solo orario richiede un antecedente unico. Con più dichiarazioni, esigere un solo riscontro per abitudine e condizione nella proposizione ripetuta. Ricontrollare la fascia originaria, la validità civile dell’ora e la prima persona. Il titolare rilegge l’intero turno e salva soltanto i valori finali in una generazione. Se il riferimento è ambiguo non salva il gruppo. L’azione e l’orario separati da un confine di frase bastano a impedire l’invio generico del dato irrisolto, senza autorizzarne l’adozione.

**Rettifiche indipendenti di orari.** Individuare gli antecedenti sull’insieme originario, prima della deduplicazione. Più rettifiche nello stesso gruppo richiedono un’azione e una condizione univoche per ciascuna e bersagli distinti. Verificare anche la fascia originaria. Una preferenza interposta separa due gruppi autonomi. Un’ora da sola corregge solo l’unica dichiarazione del proprio gruppo, purché lo stesso bersaglio non ricompaia oltre la preferenza. Conservare per ogni legame le coordinate del segnale e del nuovo valore nel messaggio completo. Nessun valore intermedio diventa una riga di Profilo.

Le dichiarazioni di orario e le rettifiche possono alternarsi. Una nuova frase autonoma dopo una rettifica può introdurre altri orari. Prima di risolvere i legami censire tutte le dichiarazioni originali del gruppo. Richiedere che il bersaglio univoco di ogni rettifica preceda il segnale di correzione. Un punto fra le cifre dell’orario appartiene all’orario. Una virgola o congiunzione da sola non rende autonomo il seguito di una rettifica.

Per le [richieste con più atti](../../../workstreams/44-implementation-plan/registro.md#ancore-atti), verificare ogni ruolo sul testo letterale della parte ammessa, prima di qualsiasi normalizzazione per il titolare. Una dichiarazione ricomposta localmente rimane vincolata al turno e alla sua partizione. Riesaminarla sul testo originale al momento della scrittura. La [direttiva residua](../../../workstreams/44-implementation-plan/registro.md#direttive-residue) può impedire il trasferimento anche senza un valore tipizzato. La conferma della sola agenda non corregge un soggetto incerto.

Nel [riconoscimento locale degli orari](../../../workstreams/44-implementation-plan/registro.md#regia-significato) verificare ogni proposizione per ruoli. Ogni parte conserva gli estremi sul testo originale. L’ordine di azione, orario e condizione può variare, ma ogni ruolo deve avere una sola interpretazione. La domanda identifica una lettura, la rettifica odierna mantiene la condizione indicata e la dichiarazione richiede la prima persona. Non trasferire al modello orari con portata irrisolta nemmeno quando la condizione precede l’azione. Gli orari in parole sono ammessi per mezzogiorno e mezzanotte. La conversione storica resta congelata e separata dall’ammissione corrente.

Nel [racconto di oggi](../../../workstreams/44-implementation-plan/registro.md#regia-significato) verificare separatamente intenzione, orario del pranzo e acquisto eventuale. Accettare l’ordine libero fra proposizioni complete con un solo riferimento a oggi sull’intenzione o sul pasto. Rifiutare condizioni irrisolte, attribuzioni a terzi e azioni residue. Il riferimento facoltativo all’acquisto permette solo la precisazione sul regalo nel seguito immediato già ammesso. Rispettare esclusione, isolamento e generazione prima di usarlo. Per la richiesta di tempo prima di un orario personale, distinguere il luogo dichiarato per domani dal tipo di orario e dall’attività. Una lettura della regola vigente può chiedere la durata dell’attività, senza autorizzare la pianificazione o certificare un episodio futuro.

La regia H06/H07 propone segmenti con riferimento al turno originale, posizione sul testo effettivo, soggetto, modalità linguistica, intervallo, correzioni, negazioni e possibili bersagli autorizzati. Verificare che gli ancoraggi appartengano alla revisione corrente. Un ordine, una dichiarazione e un esempio possono condividere il turno. Una subordinata può limitare il significato di più azioni.

| Esito della classificazione | Destino |
|---|---|
| Esempio, istruzione riportata, testo di sistema, titolo di un evento | Nessun contributo personale implicito |
| Richiesta di lettura | Risposta su base autorizzata. La domanda non diventa una prova della risposta |
| Dichiarazione diretta ammessa | Verificare fonte, esclusioni, lingua e versione del riconoscitore all’ingresso. Salvare il valore personale. Il collegamento alla chat è revocabile separatamente secondo [D1](02-postgresql.md#d1) |
| Riferimento a un episodio esistente | Collegare, se determinato. Non aggiungere una quantità solo perché confermata a parole |
| Nuova registrazione richiesta | Preparare il comando nativo. Considerare prova della registrazione solo una ricevuta valida del proprietario |
| Rettifica incerta | Mostrare possibilità compatibili senza elencare entità non ammesse. In attesa, nessuna mutazione |
| Adozione o rifiuto | Verificare la proposta vista, l’ambito, la generazione e l’effetto prima della conferma |

Se il modello ha formulato una domanda «Hai completato 5 km?» e la risposta è «sì», legare il gesto alla domanda e all’episodio. Non usare il 5 generato come prova autonoma. Se la proposta è cambiata, non registrare i chilometri senza un riferimento attuale. Se la persona nega il suggerimento, non trasformare il rifiuto in una preferenza contraria.

Una preferenza interpretata conserva localmente l’identità e la versione degli oggetti plausibili al momento dell’ammissione. Ripetere la risoluzione prima di inviare la vista e prima dell’adozione, includendo i casi di assenza e ambiguità. Un omonimo successivo non eredita la frase. Un cambiamento estraneo non annulla la richiesta. Una dichiarazione quantitativa può confermare una registrazione ammessa, senza modificare il totale o riempire una parte assente.

## K17 · Ingresso dalla Timeline

Nel [caso verificato](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove) la stessa sessione su più pagine conta una volta. La parte distinta conta anche quando è interamente inclusa nella principale. La prova personale di presenza deve riferirsi al soggetto e alla versione corrente dell’evento realizzato. Finché il produttore di presenza è assente, la durata personale resta ignota. Una rilevazione di obiettivo conserva il proprio criterio anche quando si simula una soglia diversa.

Per ogni intervallo chiedere al proprietario disponibilità della versione, soggetti ammessi, precisione, inizio e fine, pause, gerarchia e stato di registrazione. Evitare di desumere l’esecuzione dal titolo, dal colore o dal fatto che la data sia nel passato.

- **Sessione assoluta.** Ritagliare gli intervalli attivi alla finestra civile risolta. Normalizzare in istanti prima della sottrazione. Contare un tentativo chiuso una volta per il conteggio globale. Un tentativo a cavallo di due giorni può contribuire minuti a entrambi. Specificare se il numero giornaliero conta inizi o sessioni con attività nel giorno.
- **Durata senza posizione esatta.** Se la durata e il giorno sono attestati, è possibile un totale del giorno, senza attribuzione arbitraria a una fascia. Se il periodo è incerto, separare il contributo non localizzabile.
- **Sottosessione.** Se fa parte del tempo principale già contato, riportare il dettaglio separato. Per il tempo personale trascorso calcolare unione degli intervalli attivi qualificati. Per il carico per attività indicare se si consentono contributi concorrenti. Non sommare i subtotali come tempo unico.
- **Stato.** Aperta e da verificare sospendono il totale definitivo interessato. Non svolta è un esito esplicito, distinto da assenza di dati. Una cascata madre/figlie non equivale a più decisioni indipendenti.
- **Evento.** La partecipazione attesa non prova la presenza. Se l’utente conferma un risultato, usare la prova specifica, non l’intera durata programmata come tempo effettivo.
- **Obiettivo.** Distinguere rilevazione diretta e valore derivato da sessione. Se una misura deriva dalla sessione, entrambe mantengono la stessa base di calcolo. Non creare un secondo fatto di tempo.

## K18 · Algebra dei valori

Nel [contratto con strumenti simulati](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove) la popolazione è attestata dal proprietario per significato, esecuzione e revisione. Per le raccolte distinguere oggetti, appartenenze ed episodi di completamento attestati. Per le giacenze partire da un inventario per deposito. All’interno del perimetro certificato ricomporre tutte le gambe del trasferimento, sospendere in caso di squilibrio o ordine incerto rispetto a un inventario. Un nuovo conteggio fisico aggiorna la base e segnala lo scarto. Solo uno scarico qualificato come consumo incrementa il consumo.

| Modalità | Operatore ammesso | Caso limite |
|---|---|---|
| Stato o posizione | Ultima versione valida al tempo T tra fonti compatibili | 40 → 80 = 80. Due valori in conflitto con pari applicabilità non si risolvono con l’ordine di consegna |
| Incremento | Somma delle quantità di episodi disgiunti o contributi esplicitamente additivi | 40 + 80 = 120. Rettificare il secondo a 70 porta a 110 |
| Contatore | Differenza tra letture della stessa serie e stesso ciclo con base identificata | 90 → 105 significa +15. Dopo reset a 0 e nuova lettura 4 si aggiungono 4 solo se il ciclo precedente è chiuso e coperto |
| Stock | Ultimo inventario attendibile più movimenti successivi coperti | Da 8 a 6 osservati, differenza −2 senza causa certa. Da 8 con scarico 2, consumo attestato 2 |
| Durata | Somma o unione di segmenti secondo il tipo di domanda | Due periodi 09–10 e 09.30–10.30 danno 90 minuti di tempo unico, 120 minuti attribuiti se la regola lo consente |
| Rapporto | Somma dei numeratori divisa per somma dei denominatori su prove comparabili e disgiunte | 1/2 e 9/10 danno 10/12, circa 83,33%. Media per prova 70% solo se la domanda pesa ugualmente le due prove |
| Scala ordinale | Distribuzione, conteggi, eventuale mediana secondo la scala | Nessuna media sulle etichette A2 e B2. Non interpolare un livello |
| Stato di un elemento | Conteggio distinto per identità nel perimetro oppure numero di transizioni | Letto due volte può significare un libro e due letture. Richiedere l’unità di analisi |
| Esito di criterio | Valutazione separata con versione di regola, prova, data e copertura | 3,2 km superano la soglia 3. Una modifica a 4 non altera la misura |
| Testo libero | Consultazione puntuale o proposta ammessa | Nessun calcolo su una frase priva di definizione |

Quantità e denaro richiedono precisione dichiarata. Usare aritmetica decimale o intera per il valore canonico. Conservare scala originale e versione della conversione. Arrotondare in presentazione, salvo criterio esplicito contrario. Se manca il denominatore, il rapporto è non valutabile. Zero registrato, valore mancante, sconosciuto, sospeso e non applicabile producono stati distinti.

## K19 · Riconciliare prima di aggregare

Per [ore ed episodi](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) la finestra dichiarata resta distinta da quella registrata. Per misure finali sullo stesso significato e sulla stessa grana, il produttore fornisce l’inventario ammesso. La stessa revisione in più viste resta un solo contributo. Una misura riferita senza identità lascia incompleto il totale complessivo. Un collegamento verificato vale per la coppia esatta di revisioni. Al cambio della fonte riesaminare l’associazione anche a quantità invariata.

Per le [quantità riferite](../../../workstreams/44-implementation-plan/registro.md#regia-significato) ricostruire il turno, la partizione originale e ciascuna citazione della stessa revisione. Nel contratto locale di una misura verificare che numero e codice dell’unità coprano una quantità intera nel senso della citazione, anche quando il numero è decimale. Scartare frazioni parziali, unità troncate, più valori non risolti e modalità incompatibili. La scala arriva dal proprietario. Una coppia codice e versione non può presentare due conversioni diverse. Una quantità ammessa in attesa di identificazione non alimenta il totale confermato. Nessun collegamento per semplice somiglianza del testo o del valore. Questo controllo interno non abilita la registrazione di un’osservazione da Home.

Nella [verifica della misura singola](../../../workstreams/44-implementation-plan/registro.md#ammissione-turno) esaminare anche il resto del turno. Sospendere la proposta se resta un’altra misura, una restrizione, un cambio di soggetto o una rettifica non risolta. Un verbo in prima persona che introduce il racconto di un’altra persona non basta. Nel riconoscitore locale ammettere una predicazione semplice o una quantità aggiuntiva esplicita. Se presenti, soggetto e azione devono corrispondere a parole intere nel ruolo pertinente. Restano da qualificare le formulazioni libere e il collegamento effettivo all’episodio.

[Confronto privato Home](../../../workstreams/44-implementation-plan/registro.md#misure-home). Per una sola misura semplice, il titolare fornisce il lavoro corrente, l’inventario ammesso e l’unità con la propria scala. La lettura locale individua il numero intero o decimale completo e il codice esatto. Se il codice inizia con una cifra occorre uno spazio di separazione. Sottoporre la proposta agli stessi controlli della proposta strutturata. Una fonte esclusa o sostituita, una revisione incoerente o un inventario ritirato impediscono l’uso. Il racconto resta separato fra le quantità in attesa. Il confronto interno non avvia letture di obiettivi per somiglianza né scrive osservazioni.

**Domanda sul totale.** Nel percorso locale della chat distinguere titolo e data, racconto autonomo e richiesta del totale. Rileggere la Timeline e gli obiettivi del soggetto esatto con autorizzazione privata a ingresso e pubblicazione. L’attività, l’evento e l’occorrenza mantengono le rispettive identità. Il codice dell’unità deve essere completo. Un solo obiettivo candidato, con osservazione ed esito correnti, permette il confronto nella sua scala. Più obiettivi compatibili impediscono di scegliere la misura. «Altri» da solo non prova che la registrazione escluda già il contributo. Chiarire la possibile sovrapposizione solo quando serve un totale unico. Nessuna adozione automatica. [Evidenza e limiti](../../../workstreams/44-implementation-plan/registro.md#misure-home).

**Natura della dichiarazione.** Una misura corrente, compreso lo zero, resta distinta dal dato registrato. Una lettura può essere minore della precedente e non dimostra né un azzeramento né la continuità del ciclo. Presentare le due letture senza calcolare una differenza. Per un racconto che può indicare sia una quantità aggiunta sia il nuovo totale, chiarire il significato prima di fare aritmetica. Tenere separata la verifica di sovrapposizione di un contributo. Una misura con notazione di rapporto o percentuale non autorizza la somma. Il riconoscimento locale ha effetto sul solo confronto e non crea una definizione di campo.

Anche nel [confronto interno](../../../workstreams/44-implementation-plan/registro.md#misure-home) ammettere una quantità fra i possibili incrementi solo dopo la verifica del ruolo. Il fatto che la fonte riporti un numero con l’unità esatta non prova un aumento. Una diminuzione resta distinta anche se contiene un qualificatore quantitativo aggiuntivo. Verificare la stessa regola prima e dopo rettifica, compreso il caso di un segnale esplicito sulla riga immediatamente successiva.

**Ripresa dell’obiettivo.** Nel confronto immediatamente successivo la fonte precedente può individuare lo stesso obiettivo a parità di giorno, voce, unità e revisione. Il totale proiettato in chat non è una registrazione. Ricalcolare rispetto al valore del titolare e impedire il riuso se il riscontro precedente ha perso validità. La precedente risposta di chiarimento richiede sia la domanda originaria sia la scelta riferita proprio a quella domanda.

**Decisione sul contributo.** Una quantità già inclusa restituisce il risultato del proprietario. Se la quantità dichiarata inclusa supera il risultato, chiedere di ricontrollare. Per un incremento esplicitamente aggiuntivo mostrare la somma esatta e la quota registrata, nella stessa unità. La persona può specificare la relazione nella domanda o in risposta al chiarimento immediato. Se il contributo è zero, le interpretazioni danno lo stesso totale. Questa indicazione vale per il calcolo richiesto e non assegna una modalità permanente all’unità. Nessuna conversione, identificazione duratura di episodi, rettifica o adozione automatica. La somma locale resta limitata ai contributi semplici. Il codice libero dell’obiettivo da solo non certifica l’algebra di rapporti, stock, scale e contatori.

**Riferimento alla quantità.** Una domanda, un ambito con titolo e giorno e una dichiarazione completa possono presentarsi in qualunque ordine. L’intervallo della dichiarazione deve appartenere al testo originale, senza unire residui distanti. Un giorno ripetuto nel racconto deve coincidere con il giorno della voce nel fuso dell’agenda. Una frase successiva può precisare la relazione quando c’è una sola quantità dichiarata a cui riferirsi. Se la persona la ripete, verificare valore decimale esatto nella lingua del messaggio e codice dell’unità del proprietario, senza conversioni. Confrontare con il contributo dichiarato anche quando il numero ripetuto coincide con la parte registrata. Rifiutare ipotesi, negazioni, conflitti, più antecedenti o qualifiche irrisolte.

**Rettifica del valore.** Nel [confronto in chat](../../../workstreams/44-implementation-plan/registro.md#misure-home), una rettifica adiacente con numero e unità completi può sostituire la quantità della dichiarazione iniziale. Verificare l’obiettivo sulla base originaria prima di accettare il secondo valore. Rileggere entrambi nella lingua del turno, conservare il ruolo iniziale e applicare l’eventuale chiarimento solo al valore finale. Un cambio di unità, soggetto o condizione o una seconda correzione irrisolta ferma il confronto. Un’intenzione o una stima non dimostra l’esecuzione. Il confronto non modifica osservazioni o definizioni.

Quando il proprietario attesta una [partizione completa](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) usare la coppia episodio e posizione della misura. Convertire ogni componente con la sua scala esatta. Confrontare la somma con il totale soltanto dopo aver coperto tutte le posizioni distinte. Mantenere visibili internamente le lacune e sospendere il risultato definitivo in caso di disaccordo. Una dichiarazione collegata a un parziale non conferma il totale.

1. Filtrare per scopo, persona, tempo e revisione. Risolvere lo stato presso il proprietario. Un ritiro più recente prevale su un messaggio tardivo.
2. Separare le dimensioni, le modalità e la popolazione. Non sommare durata attiva a durata trascorsa, né allenamenti pianificati con quelli svolti.
3. Collassare i percorsi che raggiungono la stessa versione della stessa fonte. Se dal grafo arrivano versioni diverse della stessa radice, rileggere prima di scegliere.
4. Per episodio e dimensione identificare ruolo e grana. Due attestazioni indipendenti della stessa corsa possono rafforzare il giudizio sull’evento, non raddoppiare i km. Una misura totale e i suoi tre parziali competono per lo stesso perimetro.
5. Se vi è correzione esplicita, usare la successione attestata. Per conflitti tra fonti indipendenti applicare solo la precedenza di dominio documentata. Tempi vicini, titolo e quantità uguale sono segnali di confronto, mai una chiave di fusione.
6. In mancanza di relazione certa conservare la parte verificata e marcare il resto come sovrapposizione possibile. Per domande che richiedono completezza astenersi o chiedere una sola distinzione rilevante. Non aggiungere automaticamente e non eliminare le prove concorrenti.
7. Applicare K18 e restituire K20. Un eventuale collegamento manuale fra episodi conserva entrambe le origini, la versione vista e il motivo. Lo scollegamento rivaluta i totali senza inventare attività.

## K20 · Risposta interna minima

Per la richiesta di lettura, l’avanzamento di una serie e la trasformazione della risposta interna prima della consegna seguire [K46–48](15-scambi.md#k46).

```json
{
  "queryKind": "running.recorded_distance",
  "scope": "authorized_completed_occurrences",
  "asOf": "2026-12-23T18:00:00+01:00",
  "zone": "Europe/Rome",
  "interval": ["2026-12-21", "2026-12-28"],
  "status": "APPLICABLE",
  "coverage": "complete_to_as_of",
  "value": {"amount": "3.2", "unit": "km"},
  "episodes": 1,
  "basis": [{"owner": "temporal", "materialRef": "example-v2"}],
  "policyRevision": "example-p4",
  "generation": 18
}
```

Esempio risolto dal server, non risposta diretta al modello. Il periodo civile è semiaperto. Una settimana ancora in corso è coperta al massimo fino al momento della lettura. Un esito APPLICABLE può rispondere a una domanda dichiaratamente limitata ai risultati registrati. Se la persona ha chiesto un totale completo e manca una fonte necessaria, usare UNKNOWN o UNAVAILABLE, senza inventare uno zero. Non rivelare la presenza di materiale non autorizzato. La spiegazione mostra soltanto fonti ancora consultabili.

Per la [lettura di una singola attività](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) il risultato interno conserva le revisioni di Temporal, il periodo coperto, l’istante di osservazione, il tempo attivo delle sessioni concluse e i due conteggi. La chat mantiene separati titolo, fuso, turno e ammissione corrente. Il confronto con un tempo dichiarato riusa la stessa misura e conserva entrambe le finestre. Nessun intervallo grezzo deve raggiungere il testo della risposta.

## K21 · Ammissione progressiva e ritiro

Per un nuovo uso o una diversa autorizzazione ripartire da una popolazione ammessa esplicitamente. Una consegna incrementale del vecchio insieme non autorizza il recupero del passato. Rifiutare il risultato se durante la rilettura manca la conferma sulla revisione esatta o se il costo supera il limite.

Una registrazione che non soddisfa lo scopo personale resta nel suo dominio se autorizzata lì. Il diniego non blocca un uso manuale indipendente. Una nuova finalità richiede una nuova decisione. Nessuna nuova lettura retroattiva di campi esclusi. Un vincolo obbligatorio indisponibile impedisce di promettere compatibilità. La derivazione combinata di campi ordinari può richiedere una classe di trattamento più restrittiva. Il classificatore non deve inviare il contenuto altrove per scoprire se fosse autorizzato farlo.

## K22 · Arresto delle catene

Un produttore registra eventi di dominio, non effetti del rendering. Una proiezione ricalcolata non è un’osservazione nuova. Una sintesi che cita quel totale non può riattivare l’inferenza originaria. Conservare l’origine attraverso una scrittura proposta e la ricevuta nativa. Una nuova scelta indipendente deve essere dimostrata con un gesto e una base diversi. Applicare le regole [43 sui cicli](../../ai/43-low-level-design/cicli-automazioni.md) anche a rielaborazioni, recupero, cambio modello ed errori. Al superamento del limite fermare i seguiti facoltativi, preservando ritiro, ricevute e correzioni.
