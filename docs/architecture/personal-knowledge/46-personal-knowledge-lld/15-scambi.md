# 46.15 · Dalla fonte al risultato verificabile

[Confini](../45-personal-knowledge-hld/11-confini.md) · [K01–12](01-contratti.md) · [K13–22](04-acquisizione.md) · [PostgreSQL](02-postgresql.md) · [Casi e stato del codice](../47-personal-knowledge-integration/07-revisione.md)

Contratti applicativi interni del disegno. Servono a collegare i tipi esistenti senza richiedere un’API pubblica, un bus o una tabella universale. Gli identificativi negli esempi sono simbolici. La sola descrizione di una capacità non la abilita.

<a id="k43"></a>

## K43 · Comporre un candidato da tre tipi di ingresso

Il chiamante dichiara operazione e scopo. Il server ricava persona, account, diritti e generazione dai controlli correnti. Per ciascuna parte ammessa costruire un candidato transitorio con l’origine K02 e le chiavi K14 già note. La famiglia definitiva viene assegnata solo dopo la verifica K44. La stessa prova può avere impieghi diversi. Non introdurre una scrittura obbligatoria di staging.

| Produttore | Riferimenti minimi verificabili | Quale parte si può interpretare | Cosa scartare |
|---|---|---|---|
| Chat, K16 | Conversazione, ramo, turno, revisione, segmenti, lingua, autore e atto | Testo diretto con qualificatori, limiti e rettifiche. C06 e C09-02 rimangono nel 43 | Testo generato preso come prova, citazione attribuita all’autore sbagliato, esito di un comando solo proposto |
| Temporal, K17 | Tipo nativo, ID, revisione, stato, riferimenti di esecuzione e perimetro di lettura | Solo il significato garantito dal produttore. Acquisire separatamente piano, tentativo e valutazione | Durata prevista usata come consuntivo o data passata usata come completamento |
| Strumento futuro, K15 | Strumento e versione, campo, riga, identità dell’esecuzione, autore e soggetto, stadio e unità | Valore ammesso dalla definizione K23. Un campo locale rimane locale finché manca una mappatura qualificata per quello scopo | Etichetta come identità, posizione come chiave, importazione di un intero Mondo |

Per la chat distinguere una richiesta di comando da un contributo. «Metti Inglese ogni lunedì» produce una possibile operazione Temporal. «Per Inglese preferisco la mattina» produce un possibile campo personale. Se le due parti sono condizionate l’una all’altra, C06 governa la dipendenza. Una conferma relativa al calendario non adotta anche una preferenza. Se la serie viene creata, il suo riferimento proviene dalla ricevuta del produttore o da una rilettura autorizzata. La frase non certifica l’esito.

**Durate e rifiuto circoscritto.** Il contributo conserva per il lavoro corrente la radice del produttore e la revisione. Nel testo diretto bastano i riferimenti ai segmenti e all’eventuale attività risolta. Un intervallo prenotato resta pianificato. Un tentativo aperto resta privo di totale definitivo. Per il tempo registrato, unire solo gli intervalli attivi attestati dalle sessioni chiuse. Due revisioni della stessa radice richiedono una rilettura. Il campo simulato è vincolato a persona, account, lavoro, generazione, definizione e versione. Anche quando documenta una quantità svolta, da solo non aggiunge una sessione né abilita una scrittura personale.

Nelle [parti personali](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) tenere insieme le modifiche espresse dalla stessa dichiarazione. Una fascia può essere l’unico campo. Durata, fascia di base ed eccezione possono condividere il turno mantenendo livelli e decorrenze distinti. Un ritiro resta un comando. Un orario abituale segue il proprio controllo di tipo e contesto. Una regola riferita a un’attività non può migrare su una serie omonima.

Se una persona rifiuta la memoria facoltativa per il turno, valutare il comando completo indipendente con i normali controlli e conservare il rifiuto quando si rilegge l’origine dopo una revisione del piano. Escludere la scelta fra alternative dall’apprendimento. Nessuna modifica delle impostazioni permanenti. In caso di dipendenza irrisolta, sospendere l’azione.

<a id="k44"></a>

## K44 · Classificazione, autorizzazione e destinazione

Per [campi e misure](../../../workstreams/44-implementation-plan/registro.md#controlli-conoscenza) il produttore qualifica la famiglia di ogni dimensione e il trattamento massimo sia singolo sia congiunto. Esigere una decisione esatta sull’insieme prima di combinarlo. Una singola decisione sullo stesso campo può coprire più letture di quel campo se la base è ancora ammessa. Scopi distinti per durata, misura, proiezione e proposta protetta. Gli ingressi locali restano limitati al compito, senza autorizzare l’apprendimento. Una proposta protetta richiede una singola osservazione F08 della persona, il percorso locale dedicato e il permesso D5 corrente. Una combinazione protetta o vietata non passa al calcolo ordinario anche se le singole componenti sono ammesse. Il riferimento della politica non sostituisce la verifica corrente del proprietario.

Il procedimento applica il [criterio di ammissione C09-03](12-ammissione-famiglie.md#c09-03). Riutilizzare lo stesso vocabolario per tutti i produttori. Separare le seguenti decisioni anche se vengono eseguite nella stessa transazione.

1. Verificare che l’acquisizione sia lecita prima di espandere il contenuto. Risolvere soggetto e ruolo con K27–30. Bloccare un uso vietato prima di generare candidati di ricerca o invocare un modello.
2. Identificare predicato, oggetto, natura della prova, stadio, grana, eventuale negazione, tempo T e limiti. Una pluralità di significati ammessi genera letture collegate alla stessa radice. Se la differenza cambia l’effetto e non è risolvibile, chiedere la minima distinzione.
3. Identificare la famiglia per dimensione. Una quantità di pratica ricade in PK.F02, una valutazione di capacità in PK.F03 e una preferenza in PK.F05. La stessa unità «minuti» può descrivere tutti i giorni una preferenza di durata e oggi un singolo consuntivo. Priorità a definizione e stato nativi per i fatti propri. Il punteggio di un modello non abilita la famiglia.
4. Verificare schema, uso, destinatario, controlli correnti, scadenze e sensibilità anche per combinazioni di campi. Se manca una definizione abilitata, mantenere la sola funzione nativa permessa. Nessun recupero retroattivo implicito.
5. Confrontare con revisioni, veti, prove indipendenti e duplicati. Un aggiornamento della stessa versione consegnato due volte è inerte. Una correzione cambia la revisione e le dipendenze. Una nuova esecuzione distinta può avere identico valore. K19 decide se aggregare.
6. Restituire per parte un esito, l’uso massimo, la base minima accessibile, la revisione e i motivi interni strettamente necessari. Senza permessi restituire al consumatore soltanto il comportamento neutro previsto da K04.

| Esito concettuale | Persistenza massima ammessa da questo passaggio | Prossimo responsabile |
|---|---|---|
| Nessun contributo o solo impiego nel compito | Nessuna nuova memoria durevole | Chiamante conclude o chiede chiarimento |
| Fatto già nativo | Riferimento lecito se necessario, altrimenti rilettura | Produttore governa ogni correzione |
| Dichiarazione personale ammessa | Valore tipizzato presso il proprietario, riferimento conversazionale facoltativo | Dominio personale verifica la voce e i permessi. Solo per mostrare il testo verifica anche il turno |
| Regola da adottare | Proposta temporanea se consentita. Nuova regola solo con gesto e ricevuta previsti | Proprietario della regola |
| Calcolo o ipotesi | Ricalcolo alla richiesta. Proiezione soltanto con bisogno, versioni e ritiro dimostrati | Lettore o derivazione autorizzata |
| Revoca, blocco o rettifica | Disposizione minima e invalidazione della base pertinente | Comando del proprietario, K09 e C09-15–17 |

<a id="k45"></a>

## K45 · Scrittura e rilettura senza copie concorrenti

Nella [rettifica di un campo](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) di attività, routine o evento ricorrente, controllare il bersaglio prima di leggere le dimensioni interessate. Riutilizzare le righe lette sotto il blocco del proprietario per la verifica della decorrenza, del divieto pertinente e dell’esito. Una modifica della sola fascia conserva i minuti senza consultarli. La modifica della sola durata non richiede la preferenza di fascia.

Usare la [mappa fisica di 46.2](02-postgresql.md) e le [condizioni di 46.5](05-persistenza-ingressi.md). La tabella seguente indica la direzione applicativa. I campi fisici sono definiti nel Dictionary.

| Esempio | Stato che fa fede | Base di rilettura e invalidazione |
|---|---|---|
| Turno che propone una serie | Stato della proposta e della presentazione in chat | Conferma sul ramo, attore, zona e revisione mostrati. Dopo applicazione rileggere il proprietario per lo stato corrente |
| Routine accettata | Routine e regola Temporal, occorrenze e relativi collegamenti | ID del produttore e stati materiali. Una cancellazione del racconto non annulla la serie |
| Sessione corretta | Tentativo e pause nativi, legame con la pianificazione se presente | La correzione può spostare la finestra, la grana o l’esito anche se la durata totale rimane identica |
| «In ufficio pranzo alle 12» ammesso | Valore F06 per persona, tipo e condizione. [D1](02-postgresql.md#d1) | Leggere la revisione personale anche se la chat è eliminata. Il testo resta accessibile solo finché esiste ed è autorizzato |
| Preferenza accettata per un’attività o una serie identificata | Regola per campo, eventuali supporti e ricevuta di modifica | Distinguere il ritiro di una prova da quello della regola secondo l’autonomia effettivamente acquisita |
| Campo di uno strumento futuro | Valore e definizione presso lo strumento | Nessun turno fittizio. K26 per evoluzione, K30 per separazione, K34 per invalidazione |

Per scritture locali applicare [C09-10](14-consolidamento-ritiro.md#c09-10). Il retry verifica identità della richiesta, impronta, versione e diritto di ricevere l’esito. Non ripetere una mutazione per riparare una risposta persa. Fra proprietari distinti usare il contratto di effetto esistente, conservare l’esito per parte e leggere di nuovo prima di riprovare. Un aggiornamento nativo confermato seguito da un fallimento della derivazione mantiene l’esito nativo. Sospendere la derivazione e recuperarla per revisione, senza una seconda esecuzione. Per una richiesta esplicitamente atomica priva di supporto rifiutare prima del primo effetto.

<a id="serie-lunghe"></a>

### K45 e K47 · Dalla conferma della serie al riferimento per la lettura

Nella [creazione da Home](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) verificare anche la base delle serie omonime. Per ogni coppia tipo e titolo della richiesta, conservare un’impronta delle identità ordinate e delle revisioni di ricorrenza correnti della persona, incluso l’insieme vuoto. Ricontrollare sotto il blocco del proprietario prima della prima scrittura del gruppo. Una base diversa o assente nella vecchia proposta richiede un’altra anteprima. Richieste nuove possono creare omonimi. Il controllo non altera le regole native su quantità, durata o date.

[Analisi e casi PK123–127](../47-personal-knowledge-integration/07-revisione.md#serie-lunghe). Specifica interna per il percorso autorizzato. Nessuna nuova API pubblica è presupposta.

1. **Interpretazione.** Separare intervallo di ricorrenza, numero di occorrenze, termine civile esclusivo e durata della singola seduta. Il campo storico `minutes` trasporta qui un conteggio. Convertirlo esplicitamente al confine. Una durata in anni non è un numero fisso di settimane. Chiarire eventuali ambiguità su tipo di oggetto, partenza, fine e zona prima dell’anteprima.
2. **Anteprima.** Usare lo stesso valutatore di Temporal per regola, ancoraggio, fuso, politica su ora mancante o ripetuta, eccezioni ammesse e limite dell’orizzonte. Per conteggio determinare l’ultima data valida. Per termine civile non spostare il limite per compensare date saltate. Se il calcolo eccede i limiti mostrare solo l’estensione dimostrabile oppure rifiutare prima di scrivere. Vincolare la conferma all’attore, versione mostrata, qualificatori e specifica effettiva. Un mutamento rilevante richiede una nuova anteprima.
3. **Creazione.** Una richiesta, una sola operazione idempotente e un solo produttore nativo. Verificare la ricevuta di creazione con tipo proprietario, riferimento reale alla serie e stato materiale. Legare la risposta applicata al risultato anche dopo retry. Prima di aggiungere dati al contratto Home verificare se basta la ricevuta nativa. Il titolo, il testo generato o l’impronta dell’anteprima non identificano la serie.
4. **Materializzazione.** Se il dominio consente la generazione su richiesta e garantisce le invarianti necessarie, distinguere regola confermata e grado di materializzazione. Se la creazione richiede tutte le istanze, pianificare finestre contigue semiaperte entro i limiti nativi, sulla sola serie e con identità deterministica per operazione, stato e finestra. Non spezzare la serie. Non usare la variante che attraversa tutte le fonti della persona. Verificare conteggi e unicità delle coordinate, limiti di scansione, numero di risultati e costo cumulato. In modalità conteggio il valutatore può ripartire dall’origine a ogni finestra.
5. **Errore.** Per il contratto atomico provare il rollback della creazione, delle occorrenze e della ricevuta di successo se fallisce una finestra. Non introdurre commit parziali o transazioni senza limite. Se non si può garantire il contratto, rifiutare prima di mutare. Qualsiasi passaggio a completamento differito richiederebbe stato esplicito, ripresa e requisiti separati. Alla perdita della risposta riconciliare il comando originario prima di riprovare.
6. **Nuova chat.** Risolvere il riferimento da una selezione autorizzata o dal lettore nativo con disambiguazione. La ricevuta del comando non conferisce accesso permanente. Verificare appartenenza, stato, revisioni e collegamenti fra segmenti prima di K47. K48 riceve soltanto il risultato pertinente. Cancellare la chat di creazione lascia intatta la serie. Dimenticare un’abitudine personale non annulla sessioni o appuntamenti.

**Serie e conoscenza personale · PK123.** [Decisione e prove](../../../workstreams/44-implementation-plan/registro.md#confine-transazione). La sola creazione, anche se ripetuta, non alimenta la conoscenza personale. Per questo percorso occorre una preferenza chiara e autonoma nello stesso messaggio. Quando sono plausibili sia l’attività sia la serie chiedere quale sia il bersaglio. Un titolo uguale non identifica un oggetto. Non usare una Routine o un Evento come chiave di una preferenza per Activity.

**Risoluzione.** La domanda di ambito non crea alcun oggetto. Una risposta diretta sullo stesso ramo nella stessa sessione, giornata locale e zona può chiarire attività o serie. Mostrare poi l’anteprima. Per la serie appena creata ricavare tipo, ID e stato di ricorrenza dal passo applicato, verificando proprietario, versione, dichiarazione e conferma. Per l’attività occorre un’identità attiva univoca. Nel Profilo trasmettere il tipo anche per modifica, cancellazione e confronto di revisioni. Consultare [46.13](13-regole-personali.md#c09-05) per l’uso in proposta.

Prima del commit di Home applicare il punto 5. Se la serie è stata creata e fallisce il salvataggio personale, ritentare soltanto la preferenza dopo aver verificato di nuovo fonte, diritti, bersaglio, revisione, validità e assenza di una ricevuta incompatibile. Se anche il tentativo automatico fallisce con esito certo, mostrare «Serie creata. Non ho salvato la preferenza. Puoi ripetere solo la preferenza.» Una risposta perduta da sola non prova il fallimento. D1 resta applicabile alle preferenze già acquisite.

**Riscontro del salvataggio.** La prova della preferenza mostrata è parte dell’anteprima vincolata al turno. Il titolare verifica la corrispondenza del proprio comando e del suo risultato con la ricevuta persistita, inclusa la revisione applicata. La conferma della serie conserva separatamente l’esito personale e i tentativi tecnici. Dopo un fallimento temporaneo il secondo tentativo ha una propria identità e la stessa operazione logica. Una risposta mancante o di altra revisione dentro il punto di ripristino annulla solo il salvataggio personale. Un errore che rende incerta l’intera transazione si risolve a livello di Home. La rilettura di un’adozione storica non richiede che sia ancora la preferenza attiva.

**Ambito della regola.** L’attività è identificata dal suo proprietario. Per la richiesta con una serie, [ancorare la preferenza](../../../workstreams/44-implementation-plan/registro.md#preferenza-serie) all’identità e alla revisione mostrate. Prima di salvarla rileggere il testo della proposta, la conferma applicata come successore diretto e il riferimento nativo. Il riscontro dell’anteprima da solo non autorizza il salvataggio. Se si intende la serie, distinguere Routine ed Evento ricorrente e mostrare «Serie · [titolo]» nel Profilo. Durata e fascia guidano soltanto proposte sulla stessa serie. Nessuna modifica alle date fissate, nessuna propagazione ad attività o serie omonime.

**Dopo la creazione.** Una nuova dichiarazione autonoma accede direttamente al proprietario delle preferenze. Per «questa serie» subito dopo la conferma, verificare il turno precedente dello stesso ramo, account, persona, sessione, fuso, unico passo di creazione applicato, tipo, riferimento e revisione della ricorrenza. Una richiesta autonoma per titolo usa invece le ricorrenze correnti autorizzate. Ricostruire il comando dal testo d’origine anche dopo una precisazione e verificare di nuovo destinatario e campi sotto blocco. Una nuova dichiarazione non riapre la creazione.

**Sessione aggiuntiva in sola lettura.** Temporal deve attestare la copertura della giornata nel fuso dell’agenda. Separare intervalli certamente liberi, indisponibilità e prova incompleta. Una durata personale non completa un impegno privo di termine. Fra gli inizi possibili, considerare solo quelli per cui entra l’intera durata richiesta o, in sua assenza, quella personale applicabile all’inizio. Preferire gli inizi nella fascia scelta e ammettere gli altri se necessario. Misurare i minuti trascorsi sulla linea temporale anche nei cambi d’ora. Una richiesta di proposta non consuma l’orario e non produce un’istanza, una sessione registrata o un comando da confermare.

<a id="k46"></a>

## K46 · Instradare una lettura per domanda

Per attività e routine l’autorizzazione interna include la base corrente di Temporal. Identificare la quantità con la versione dell’osservazione e la valutazione con la versione del giudizio. Se entrambe sono richieste, convalidarle entrambe. Il lettore rilegge l’osservazione dopo la seconda decisione anche se mancava alla prima lettura e verifica il produttore delle eventuali parti dopo l’ultima attesa. Distinguere il disaccordo fra misure valide dalla perdita di un’autorizzazione o di una revisione. Nel secondo caso interrompere la consegna. [Controprove](../../../workstreams/44-implementation-plan/registro.md#versioni-incrociate).

Se nel frattempo è arrivato il risultato, interrompere la consegna e ripartire su una base aggiornata. Quando entrambe le dimensioni dell’obiettivo sono escluse, omettere anche la rilettura. Il tempo registrato rimane consultabile indipendentemente. [Verifica della base](../../../workstreams/44-implementation-plan/registro.md#rilettura-episodi).

Nella [lettura incrociata](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) la richiesta è privata e di sola lettura. Il servizio riceve dal chiamante autorizzato uno scopo, un destinatario, la sessione, il soggetto, la generazione, il lavoro, le revisioni per dimensione, le esclusioni e il limite. Le misure di esecuzione usano giorni civili conclusi nel fuso dell’agenda. Le occorrenze seguono la pianificazione. Quantità e valutazione sono quelle correnti della singola osservazione e non attestano un risultato nel mese. Restituire solo le dimensioni ammesse, mai le righe elementari. Un conflitto con le parti verificate sospende la misura composta e la relativa valutazione, lasciando disponibili le misure indipendenti. Nessuna lettura del produttore escluso. Rifiutare autorizzazione scaduta, base cambiata o copertura oltre limite. Al rilascio del blocco occorre una nuova lettura per un altro utilizzo.

Per il [totale mensile personale](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove) applicare K17 anche fra attività diverse. Rileggere la fonte alla riapertura dell’ultimo turno autorizzato nel fuso della richiesta. Memorizzare il riferimento civile e il messaggio di indisponibilità usato per le attività. La cronologia non ripubblica minuti o conteggi precedenti. I turni privi di riferimento strutturato non si riconoscono per somiglianza del testo.

Nella [rettifica del mese in Home](../../../frontend/home/chat.md#orario-e-tempo-registrato) il mese civile di un totale generale e l’ambito di una singola attività o routine sono alternative distinte. Per quest’ultimo cambiare solo il periodo, mantenere identificativi, base della scelta e ambiguità residue e ricontrollare la fonte alla consegna. Per un totale generale eseguire una nuova lettura delle registrazioni. La proiezione della conversazione non conserva il valore calcolato come premessa riutilizzabile. Se il riferimento manca, è incompatibile o è stato ritirato non ripiegare sull’intera agenda.

Specializzare K04 con una richiesta interna che indica esattamente **che cosa** misurare. Il server stabilisce la vista autorizzata. Le espressioni in linguaggio naturale e i riferimenti interni provengono da percorsi distinti.

| Campo logico | Vincolo |
|---|---|
| purpose, recipient, operation | Riepilogo, spiegazione, pianificazione o altro scopo abilitato. Una lettura non conferisce diritto di comando |
| targetKind, targetRef, scope | Distinguere attività, occorrenza, serie, argomento e obiettivo. Un ID proposto dal modello non è un bersaglio verificato |
| dimensions, unitOfCount | Per esempio minuti attivi per persona, sessioni concluse, occorrenze con esito o avanzamento di un obiettivo. Esporre il denominatore pertinente |
| interval, timeAxis, zone, asOf | Intervallo semiaperto. Dichiarare se si raggruppa per pianificazione, esecuzione o data di valutazione. Rispettare K31 per la conoscenza storica |
| completeness, exclusions, workLimit | Specificare quando sono sufficienti i dati registrati e quando occorre la popolazione completa. Applicare limiti di costo, pagine e tempo del chiamante |
| sourceRevisions, policyGeneration | Risolte dal server. Ricontrollare prima della pubblicazione e dell’uso nel piano |

Se basta un solo proprietario, chiedere direttamente a quel lettore. Se occorre collegare prove di domini diversi, il lettore personale restituisce per ogni dimensione il risultato minimo K20 e le condizioni di K04. H10 governa la ricerca di ulteriori prove necessarie alla domanda AI. Il limite di un produttore non viene eluso mediante una ricerca in conversazioni non ammesse.

Una pagina troncata senza prosecuzione verificabile rende indisponibile il totale che la richiede. Un inventario completo con due registrazioni irrisolte può invece sostenere un conteggio delle sole concluse e una misura esplicita di incompletezza. Non usare la stessa etichetta per questi due casi. La copertura va sempre riferita al perimetro consentito. Se persino il numero dei mancanti rivela una fonte riservata, ometterlo.

**Due routine con lo stesso titolo.** Identificare tutte le corrispondenze autorizzate prima di offrire una scelta. Per due serie attive ricavare insieme le prime coordinate valide dalla storia delle regole. Scartare quelle sostituite ed applicare le regole del calendario, compresi i cambi d’ora. Una data di efficacia può precedere la prima occorrenza. Il primo appuntamento visibile può essere successivo. Convertire nel fuso dell’agenda e offrire le due opzioni solo con data e ora dimostrate e diverse alla precisione mostrata. Se la fonte manca, coincide o eccede la copertura, chiedere un dettaglio senza esporre un totale.

Legare l’offerta a titolare, fuso, identità, revisioni, inizi e testi. Il canale verifica turno, ramo e sessione. Rileggere l’insieme alla selezione e alla pubblicazione. Conservare il mese richiesto e interrogare soltanto la serie scelta per il consuntivo. Per le [opzioni di Home](../../ai/43-low-level-design/08-continuita.md#c08-09) il titolo e le etichette non sostituiscono le chiavi del produttore.

<a id="k47"></a>

## K47 · Avanzamento di una serie di attività

Per il [raccordo con un obiettivo](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) dimostrare la relazione fra la singola attività e una delle occorrenze dovute nel periodo. Verificarla sullo stesso inventario della lettura e prima di interrogare l’obiettivo. Escludere attività omonime, giorni saltati e riferimenti fuori insieme. Dopo una modifica dei segmenti distinguere la rilettura di un vecchio turno dalla nuova domanda. Se la nuova coda manca, attendere il completamento esplicito di Temporal. Rileggere poi entrambi i segmenti mantenendo i salti validi. La risposta precedente rimane superata.

Il lettore delle serie è di Temporal. Il servizio personale interviene per la relazione con un argomento, una valutazione o altre fonti. Per una lettura su una singola serie già identificata è sufficiente il lettore nativo. Contratto di destinazione da qualificare con il proprietario.

1. Risolvere l’ambito autorizzato e le revisioni della serie. Una singola attività omonima e un’altra routine rimangono estranee. Una serie modificata «questa e successive» richiede la relazione nativa fra segmenti prima di estendere lo storico. Dichiarare l’ambito qualora il collegamento non sia dimostrabile.
2. Enumerare le occorrenze effettive dal produttore, tenendo conto di esclusioni, sostituzioni, spostamenti, sospensione e fine. Una serie aperta ha un orizzonte calcolabile, non un totale finale presunto. Una porzione materializzata non certifica da sola l’intera serie. Non materializzare nuove occorrenze come effetto implicito della domanda.
3. Collegare le occorrenze alle istanze di attività e agli eventuali riferimenti di pianificazione. Un’occorrenza senza istanza non va persa con una giunzione interna. L’assenza di un tentativo non prova «non svolta». Tenere distinti salto di occorrenza, esito esplicito, attività ancora aperta e registrazione da verificare.
4. Per il conteggio pianificato fissare una sola occorrenza per chiave nativa al taglio. Usare l’esito di completamento solo se definito dal dominio. In sua assenza dire «con almeno una sessione conclusa» quando dimostrabile. Una sessione conclusa non certifica il raggiungimento di un obiettivo. Separare gli insiemi sovrapponibili, per esempio un tentativo concluso e uno aperto sullo stesso oggetto. Evitare percentuali su categorie che non formano una partizione.
5. Per il tempo effettivo selezionare tentativi ammessi per istante di esecuzione. Ritagliare sull’intervallo richiesto, sottrarre le pause valide una volta, deduplicare per identificativo e revisione, calcolare l’unione degli intervalli se si misura il tempo personale. K17 governa sottosessioni e misure senza posizione. Una sessione libera può contribuire alla pratica sull’argomento senza chiudere una specifica occorrenza.
6. Rileggere lo stato degli obiettivi e l’eventuale valutazione nella loro unità. Restituire separatamente fatto registrato, dichiarazione personale e risultato verificato. Se il periodo è diverso non combinare i valori senza una trasformazione ammessa.
7. Per finestre lunghe suddividere per chiave stabile e intervallo con la stessa base di lettura. Per i conteggi distinti deduplicare anche tra pagine. Per i minuti unire i segmenti ritagliati senza contare due volte le frontiere. Se cambia la revisione, invalidare l’insieme coinvolto e riprendere solo con una nuova lettura coerente entro il budget. Niente somma cieca di totali mensili o richieste per ogni card della UI.

La [rilettura nel candidato](../../../workstreams/44-implementation-plan/registro.md#serie-ricostruzione) parte da un membro corrente della routine, anche saltato e senza attività. Il membro serve a individuare l’inventario. La prova richiede anche il confronto con le coordinate previste nel periodo. La revoca di un lettore interrompe la proiezione. Al ripristino ripetere la lettura autorizzata, senza rieseguire la creazione. Questa misura richiesta sul momento non produce una voce personale permanente.

**Esempio controllabile.** Trenta occorrenze dovute, tutte leggibili. Ventiquattro con almeno una sessione chiusa, quattro esplicitamente non svolte e due da verificare, disgiunte in questo esempio. Venticinque sessioni concluse per 1.080 minuti attivi distinti. Una delle ventiquattro occorrenze ha due tentativi. Sono dimostrabili 18 ore e 24 occorrenze con registrazioni concluse. La competenza linguistica rimane indeterminata. Se la settima pagina manca, il totale esatto non è disponibile. Se due sessioni coincidono temporalmente e appartengono alla stessa persona, ricalcolare l’unione prima di riferire il tempo personale.

<a id="k48"></a>

## K48 · Dal risultato al consumatore

La forma interna K20 mantiene riferimenti, controlli e generazioni per il server. Ogni dimensione ha un esito K04 autonomo. La proiezione destinata all’utente o al modello è distinta. Per l’esempio K47, una possibile proiezione autorizzata è la seguente.

```json
{
  "scope": "serie Inglese selezionata",
  "window": "dall’inizio della serie al momento della lettura",
  "dueOccurrences": 30,
  "withClosedSessions": 24,
  "explicitlyNotPerformed": 4,
  "pendingReview": 2,
  "closedSessions": 25,
  "distinctActiveMinutes": 1080,
  "coverage": "inventario completo, due esiti da verificare"
}
```

Per una risposta numerica esatta preferire il rendering locale. Per una spiegazione linguistica, C10-04 lega ciascuna asserzione alle prove. C08 seleziona valore, unità, perimetro, incertezza e restrizioni inseparabili. Prima dell’invocazione H18 verificare destinazione e contenuti consentiti. Se non c’è spazio per un limite indispensabile ridurre le asserzioni oppure rispondere localmente. Non inviare identificativi di account o ricevuta, intere trascrizioni, inventari o titoli estranei. Il testo generato non diventa prova di esecuzione.

Prima della consegna rileggere le generazioni rilevanti. Una revoca durante la generazione impedisce la pubblicazione dipendente. Eventuali obblighi relativi a dati già trasmessi seguono i controlli del fornitore e K09. Per diagnosi conservare solo esiti e contatori autorizzati. Verificare la mancata influenza anche su ordinamento, cache, sintesi e lavori successivi.
