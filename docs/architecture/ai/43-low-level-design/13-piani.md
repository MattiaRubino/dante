# H13 · Pianificazione e ripianificazione · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r08) · [Architettura](../42-high-level-design/13-pianificazione.md) · [Fonti e codice](../42-high-level-design/10-14-evidenze.md#h13) · [Scenari](10-14-accettazione.md#ac13) · [Revisione](10-14-revisione.md)

**22 dicembre 2026 · Contratti logici.** Il risultato contiene distintamente la prova di un piano, la copertura della ricerca e la natura di ogni affermazione ammessa. Le formule seguenti specificano le proprietà richieste nel caso guida. Nessuna invocazione del solver fa parte dello studio.

<a id="c13-01"></a>

## C13-01 · Problema immutabile e controllo di completezza

| Parte di PlanningProblem | Requisito minimo |
|---|---|
| identity | Revisione del problema, lavoro e clausole, titolare, scopo, orologio di riferimento, validità, profilo di calcolo. Una variante ha un nuovo riferimento e conserva il genitore. |
| baseline | Programma, metodologia, obiettivo, calendario, eccezioni, preferenze, registrazioni applicabili, frontiere degli insiemi, revisione di autorizzazione. Distinguere oggetti esistenti, simulati e protetti. |
| work | Unità e quantità residue, divisibilità, prerequisiti, sostituti, obbligatorietà, intervalli ammissibili per blocco, preparazione, pause, recuperi ed eventuali limiti di carico. |
| time_and_resources | Calendari e zone, intervalli semiaperti, risorse con capacità, luoghi, indisponibilità e relazioni di viaggio. Esplicitare quali risorse si possono sovrapporre. |
| freedom | Cambi ammessi in simulazione, vincoli rigidi, parti congelate per ricerca locale, condizioni da dimostrare prima di una futura adozione. |
| objective | Criteri e ordine H12, criteri di diversità, domande di necessità, ottimo o semplice esistenza. Distinguere livelli obbligatori e facoltativi. |
| budget | Limite totale dal ricevimento, margine per verifica e restituzione, dimensioni massime di modello, risorse e varianti. Superamento → esito limitato, mai taglio invisibile. |

Prima della compilazione controllare identità, estremi, unità, domini vuoti, riferimenti mancanti, cicli di prerequisiti e risorse incompatibili. Un input invalido deve restare distinguibile da un problema valido senza soluzione. Attribuire a ogni vincolo un ID di dominio, un responsabile e una delle seguenti coperture.

- **Esatta.** Soluzioni reali e rappresentate coincidono per la proprietà da dimostrare.
- **Rilassata.** Si ammettono più soluzioni. Se persino questo soprainsieme è impossibile, il problema originale è impossibile. Ogni soluzione positiva va verificata e può fallire.
- **Ristretta.** Si esplora un sottoinsieme, per esempio una griglia di 15 minuti o un giorno congelato per convenienza. Una soluzione valida è un testimone. Un esito negativo non basta per il problema completo.
- **Non classificabile.** Vincoli mancanti insieme a restrizioni arbitrarie possono produrre entrambi gli errori. Nessuna dimostrazione globale. Solo i risultati positivi integralmente verificabili per il perimetro reale sono presentabili.

Nel [modello finito](../../../../apps/backend/src/dante/modules/temporal/course_plan.py) un limite superiore si ottiene ignorando i blocchi di orario e i massimali condivisi. Per ciascuna data civile prendere al massimo la migliore capacità consentita, sottratta la preparazione e rispettati minimo e massimo. Se il numero di sedute è fissato, sommare al più quel numero di capacità maggiori. Ogni soluzione reale usa al massimo una seduta per data. Solo un inventario completo con limite inferiore alla dose richiesta prova l’impossibilità per questa via.

Con fissaggi permanenti, per la data bloccata conta solo il valore fissato. Ogni gruppo autorizzato di finestre può porre un minimo e un massimo sui minuti attivi residui, anche fra settimane. Il minimo deve essere raggiungibile nel gruppo. Il totale non può superare il massimo del gruppo più la capacità esterna. Intersecare questi limiti prendendo il più stretto, senza sottrarre due volte una restrizione condivisa. Il superamento dei controlli necessari richiede ancora la collocazione puntuale e la verifica indipendente.

Le proprietà valgono sulla proiezione delle soluzioni nella stessa semantica. Un vincolo rilassato più un altro ristretto non si compensano. Per provare un ottimo è possibile combinare un limite valido del rilassamento con una soluzione reale dello stesso valore, sullo stesso obiettivo.

Nel [profilo settimanale](../../../../apps/backend/src/dante/modules/temporal/week_solver.py) l’inizio è quello dell’occupazione. La preparazione precede il lavoro attivo senza interruzione. Durata occupata, precedenze attive e intervalli di preparazione sono ricostruiti dal verificatore per le sole presenze. L’omissione di un lavoro facoltativo non lascia un intervallo o una dipendenza in vigore.

**[Fonti esplicite](../../../workstreams/44-implementation-plan/registro.md#piano-risorse).** Per decisione di prodotto la qualifica di risorse, preparazione e viaggio avviene nel motore con dati espliciti. Restano separati la prenotazione della risorsa e i collegamenti esterni. Home mantiene le operazioni già abilitate. La [proiezione](../../../../apps/backend/src/dante/modules/chat/plan_calendar.py) del calendario personale richiede un mandato per decisione, lavoro, calendario, account, persona, sessione, primo giorno, durata e scadenza. La fonte di capacità è immutabile e legata a titolare, calendario, metodo, revisione e finestre ordinate. Senza mandato di calendario si possono valutare solo i dati forniti. Una simulazione su questa base non prova la disponibilità attuale dell’agenda.

<a id="c13-02"></a>

## C13-02 · Tempo e disponibilità

Convertire l'intervallo civile richiesto con il servizio temporale. Conservare fuso d'origine e del destinatario, regola di decorrenza, estremi assoluti e revisione delle regole di zona quando disponibile. Una giornata civile può durare 23 o 25 ore. Risolvere orari inesistenti o doppi prima del calcolo secondo le regole del dominio. Se una scelta di offset cambia il risultato, restituire ambiguità. Un evento tutto il giorno conserva il proprio significato civile e la sua effettiva regola di occupazione. Rispettare fusi di partenza e arrivo distinti.

**Confine del candidato.** Il [servizio temporale](../../../../apps/backend/src/dante/modules/temporal/availability.py) costruisce l’intervallo semiaperto fra due mezzanotti locali e conserva gli istanti assoluti delle occupazioni, anche a cavallo del primo estremo. La [verifica V14](../../../workstreams/44-implementation-plan/registro.md#piano-intero) comprende giorni di 23, 24 e 25 ore, un’ora ripetuta con offset espliciti, una transizione di mezz’ora e partenza e arrivo in fusi diversi. Senza disambiguazione di ciascun estremo ripetuto il servizio si ferma. Il [percorso settimanale Home](../../../../apps/backend/src/dante/modules/chat/week.py) mantiene il limite dei giorni da 24 ore e degli orari rappresentabili dal proprio modello. Il rifiuto del profilo lascia aperta la fattibilità del piano.

Per una risorsa indivisibile, includere occupazioni che intersecano il periodo anche se iniziate prima. Recuperare vicini utili oltre il bordo per riposo, viaggio e preparazione. Ordinare, unire gli intervalli bloccanti e sottrarli dalla disponibilità. Due intervalli adiacenti non si sovrappongono, ma un vincolo di transizione può renderli incompatibili. Se la durata occupata è fissa D, una finestra [a,b) ammette partenze da a fino a b−D incluso. Un intervallo non positivo è scartato con il motivo corretto. Per più risorse simultanee intersecare disponibilità. Per capacità maggiori di uno, sottrarre le quantità concorrenti e rispettare il picco istantaneo.

Se il viaggio dipende dalla sequenza, calcolare la transizione fra predecessore e successore effettivi. Per i → j nella sequenza scelta imporre `start_j ≥ end_i + transfer(i,j,departure) + buffer(i,j)`. Un tragitto intermedio può cambiare sede. Non applicare a tutte le coppie un costo che ha significato soltanto per vicini. Se durata e partenza si influenzano, usare fasce conservative documentate o ricontrollare il tragitto sulla soluzione. Un fallimento della stima prudenziale non dimostra l'impossibilità con il viaggio reale.

**Profilo settimanale interno.** Il [motore](../../../../apps/backend/src/dante/modules/temporal/week_solver.py) opera su giorni già risolti di 1.440 minuti esatti. Il proprietario fornisce per ogni data le regole di occupazione civili con revisione. Una voce non bloccante non consuma capacità e non libera altri impegni. Una voce senza politica non è una voce libera. Per una sorgente priva della regola rimane il rifiuto di disponibilità. Il profilo non converte un giorno di 23 o 25 ore in una giornata ordinaria.

I [vincoli aggiuntivi](../../../../apps/backend/src/dante/modules/temporal/plan_constraints.py) esprimono le risorse con quantità intere per lavoro e prenotazioni semiaperte. Ogni domanda vale dalla preparazione alla fine del lavoro. Il controllo indipendente somma le variazioni contemporanee prima di verificare il picco. Nell’itinerario ogni occupazione puntuale fissa ha una sede e deve coincidere con il calendario. Includere i vicini pertinenti oltre i bordi. Per ogni coppia diretta possibile occorre una relazione di viaggio esplicita, anche per costo nullo. Si parte al termine dell’occupazione precedente. Ogni soglia inclusiva cambia il tempo di percorrenza fino alla successiva. Il modello impone un solo percorso cronologico, il verificatore ordina nuovamente le presenze e ricostruisce le transizioni. I lavori assenti non sono tappe.

Il profilo finito ammette fino a sette giorni e dieci lavori. Per le simulazioni con dati aggiuntivi i limiti tecnici sono 32 risorse, 256 prenotazioni per risorsa, 32 tappe complessive e 32 fasce per relazione. Una base fuori perimetro non dimostra l’impossibilità. Le fonti estese non abilitano una nuova operazione in Home.

**Sedute a durata variabile.** Le coordinate di sedi, risorse e prenotazioni sono minuti assoluti rispetto al primo inizio disponibile, anche negativi per le occupazioni anteriori. Conservare gli istanti originali e identificare il giorno nel fuso del problema. Rifiutare residui di secondo. Il titolare include i giorni adiacenti necessari nel mandato. Se è previsto un percorso, una sede esplicita per ogni coppia collocazione e stato deve ricostruire esattamente le tappe fisse. I fusi non identificano sedi. Per la sola occupazione personale usare l’unione degli intervalli. Nell’itinerario settimanale confrontare con ogni giorno solo l’intersezione, poi calcolare i viaggi sugli estremi interi.

Senza vincoli dipendenti dall’inizio si conserva il primo istante ammesso. Altrimenti cercare ogni minuto o tutti i punti della griglia richiesta, mantenendo gli inizi fissati. Applicare risorse e trasferimenti per l’intera durata occupata, solo in caso di presenza. Per una dose D e un picco attivo ottimo P, occorrono almeno ⌈D/P⌉ sedute. Se la soluzione verificata raggiunge il limite, il modello con inizi variabili può evitare la seconda ricerca. Il risolutore riceve come suggerimento iniziale il minimo teorico del picco, dose divisa per il massimo numero di sedute e arrotondata per eccesso, solo se compreso nei limiti del metodo. Un limite di carico o una risorsa possono imporre un picco superiore. Il consumatore controlla che una seduta in meno non possa coprire D. Se la distanza minima tra gli intervalli possibili ordinati copre anche il viaggio più lungo con margine per qualsiasi fascia e coppia di sedi, il circuito è superfluo. Saltare tappe facoltative può solo aumentare questa distanza. Il verificatore ricostruisce ugualmente la sequenza effettiva. La stessa scorciatoia non autorizza una prova globale su inventario parziale.

<a id="c13-03"></a>

## C13-03 · Modello verificabile delle due ore

Settimana 11–17 gennaio 2027, Europe/Rome. Slot consentiti martedì 12 dalle 18.00 alle 19.10, venerdì 15 dalle 16.00 alle 17.10, sabato 16 dalle 10.00 alle 10.50, domenica 17 dalle 10.00 alle 10.40. Preparazione continua all'inizio, esercizio immediatamente successivo. Nessuna sovrapposizione, al massimo una seduta in ciascuno dei quattro giorni, nessuna ulteriore risorsa. Ogni minuto intero è ammesso. In altri problemi la granularità deve essere giustificata dal dominio.

Per ogni finestra i di ampiezza Wᵢ introdurre presenza binaria yᵢ, minuti attivi interi xᵢ, partenza sᵢ e intervallo opzionale.

- `30 yᵢ ≤ xᵢ ≤ 60 yᵢ`, durata occupata `dᵢ = xᵢ + 10 yᵢ`. Se presente, l'occupazione deve stare per intero nella finestra. Se assente, nessun contributo, nessun costo, nessuna precedenza attiva.
- `Σ xᵢ = 120` nel caso esatto. Usare il comparatore corretto di H12 per altri obiettivi. Risorse esclusive con NoOverlap o capacità cumulative per domande multiple. Per un insieme di finestre dello stesso giorno applicare anche il limite giornaliero.
- Per un metodo tra più alternative, selezionare una sola alternativa se richiesta. Vincolare le presenze dei relativi compiti a quella scelta. Un prerequisito obbligatorio per un successore presente deve essere soddisfatto in precedenza o essere già validato. Non farlo scomparire rendendo opzionali entrambi.
- Variabili assenti con valori convenzionali solo se non restringono il problema. Imporre simmetrie esclusivamente fra lavori realmente intercambiabili per predecessori, identità, preferenze ed effetti.
- Per ridurre le serate, collegare un indicatore per giorno all’esistenza di almeno un’occupazione serale. Contare le date, evitando di sommare blocchi nello stesso giorno. Per stabilità confrontare gli oggetti adottati esempio per esempio, distinguendo omissione, sostituzione, spostamento e cambio di durata.

**Verifica manuale di B.** Venerdì 16.00–16.10 preparazione e 16.10–17.00 esercizio. Sabato 10.00–10.10 e 10.10–10.50. Domenica 10.00–10.10 e 10.10–10.40. Lavoro 50 + 40 + 30. Occupazione 60 + 50 + 40. Nelle tre finestre diurne la capacità massima attiva è 60 + 40 + 30. Senza sera con due sedute il massimo è 100. Tre sono necessarie. L'ultima obbliga a 30. Le due precedenti devono totalizzare 90, con la prima fra 50 e 60. Esistono undici ripartizioni intere di durata per quel sottoinsieme di giorni. Il numero di orari possibili è diverso. Se la persona chiede il picco più basso, 50 è il minimo perché le due ultime insieme non superano 70.

**Effetto soglia.** Senza sera e con preparazione di 15 minuti le capacità sono 55, 35, 0 perché nella terza finestra restano 25 minuti, meno dei 30 obbligatori. Prolungare l'ultima finestra di cinque minuti permette 55 + 35 + 30. È il minimo prolungamento di quella sola finestra con gli altri vincoli fissi. Non affermare che servano trenta minuti aggiuntivi di disponibilità. Qualsiasi modifica richiede il mandato pertinente.

<a id="c13-04"></a>

## C13-04 · Ricerca, stabilità e varianti

Nel confronto delle priorità flessibili, per un solo giorno la copertura per rango fissa il numero di giorni liberi. Un ottimo verificato senza preferenze mancate che raggiunge il limite inferiore di carico è ottimo anche invertendo i criteri. Il limite somma l’unione degli impegni, i lavori obbligatori e, per ogni rango, le durate più brevi fino al numero coperto. Se queste condizioni non sono dimostrate, mantenere la seconda ricerca entro il budget originario. Un confronto incompleto non autorizza a presentare due piani come equivalenti.

Nel profilo a sedute `Problem.fixed` conserva la collocazione, la dose e la ragione del blocco. `Neighborhood` contiene solo fissaggi temporanei ed eventuali partenze esplorabili. Per una riparazione di fattibilità accettare il testimone locale verificato, altrimenti riaprire progressivamente le date e i gruppi di carico collegati, poi l’intero problema nel tempo restante. Conservare i fissaggi e la griglia ancora in uso con il risultato locale. Minimi e massimi di lavoro attivo restano vincolanti in ogni passaggio e al ritorno.

Nel [profilo settimanale](../../../../apps/backend/src/dante/modules/temporal/week_repair.py) la modifica individua i lavori di partenza. Includere il giorno liberato, le possibili destinazioni, le precedenze, il rango, le risorse, i tragitti e il recupero fra giorni vicini. Il grafo determina l’ordine dei tentativi. I criteri globali possono ancora collegare parti disgiunte. Conservare il confronto con la ricerca congiunta e il termine iniziale anche per la costruzione del grafo.

La ricerca di varianti esclude le combinazioni di date civili già verificate sul medesimo problema. Conservare nel risultato le combinazioni escluse per circoscrivere anche un esito negativo. Rilevare il tempo al primo testimone verificato. Se il termine scade prima della validazione del secondo livello, mantenere il primo testimone valido con i soli livelli provati.

1. Costruire il grafo di dipendenze attraverso sovrapposizioni possibili, precedenze, risorse, limiti condivisi, scadenze e obiettivi. Anche due giorni disgiunti sono collegati da un massimo settimanale. Espandere dal cambiamento fino ai confini verificabili.
2. Congelare i divieti reali per ogni variante. Marcare separatamente le decisioni bloccate provvisoriamente per risparmiare ricerca. Compilare e tentare la riparazione. Se manca un testimone o il costo supera la soglia richiesta, riaprire legami di confine e poi il problema congiunto entro il budget. Un conflitto locale non autorizza automaticamente un cambio di metodo.
3. Per CP-SAT usare unità intere e controllare limiti aritmetici prima di scalare coefficienti o durate. Per ogni livello prioritario ottimizzare, leggere stato, obiettivo e limite, quindi fissare il valore solo se provato per la precisione richiesta. Se la configurazione ammette tolleranza, verificare che basti per la conclusione esposta. Riservare il tempo residuo ai livelli successivi e al verificatore.
4. Per un’alternativa significativa escludere la firma delle conseguenze già presentate, per esempio insieme dei giorni e metodo, oppure cambiare la precedenza fra criteri flessibili a scopo di confronto. Dichiarare la diversa ipotesi. La seconda ricerca non cambia il significato della prima.
5. Con un orizzonte lungo controllare che le assegnazioni di massima siano collocabili. Se il dettaglio fallisce, aggiungere una restrizione solo se dimostrata valida per tutti i casi che esclude. Altrimenti allargare o riformulare. Registrare le regioni non riaperte.

| Esito del motore | Trattamento |
|---|---|
| OPTIMAL | Verificare problema rappresentato, precisione, livelli e soluzione. Non attesta unicità né validità di assunzioni esterne. |
| FEASIBLE | Possibile anteprima solo se il percorso l’ammette e il verificatore approva. Livelli non conclusi espliciti. |
| INFEASIBLE | Negazione per il modello descritto. Estenderla soltanto con copertura dimostrata. |
| UNKNOWN o termine esterno | Ricerca inconclusa. Un testimone già verificato e ancora valido resta separato. |
| MODEL_INVALID o traduzione incompleta | Errore di preparazione o capacità. Evitare di attribuirlo a impegni della persona. |

<a id="c13-05"></a>

## C13-05 · «Solo se indispensabile»

[Consolidamento · Prove e decisione concorrente](protezione-temporale.md#garanzia)

Fissare il risultato richiesto, il metodo o i metodi autorizzati, la finestra, gli oggetti protetti e l’insieme di modifiche ammissibili. Conservare l'identità di questa base tra le ricerche.

| Affermazione | Obbligo di prova |
|---|---|
| Non occorre toccare il piano | Un testimone valido con tutti gli oggetti esistenti invariati. |
| Serve qualche cambiamento | Incompatibilità provata senza modifiche e almeno una soluzione valida con modifiche ammesse. Se falliscono entrambe, il lavoro può essere impossibile anche cambiando. |
| Serve cambiare X | Fissare solo X oltre alle protezioni reali e lasciare liberi tutti gli altri gradi ammessi. Provare incompatibilità, poi mostrare una soluzione valida che cambia X. |
| Serve esattamente questo spostamento di X | Escludere quella precisa trasformazione, consentendo le altre ammesse. Provare incompatibilità e presentare un testimone della trasformazione. |
| Bastano k modifiche e sono il minimo | Definire unità di costo. Testimone con k e prova che nessun piano ha costo inferiore. Una serie intera non equivale automaticamente a una modifica innocua. |
| Piano unico | Definire equivalenza osservabile ed escludere la firma della soluzione. Dimostrare impossibilità delle altre classi. |

Un insieme di vincoli in conflitto fornisce una spiegazione sufficiente se verificata. Non identifica necessariamente la causa minima o il cambiamento meno oneroso. Nel [volantino R08](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r08-casi), domenica termina alle 17 e il prossimo impegno inizia alle 17.30. Con viaggio di 40 minuti è incompatibile, con 25 restano cinque minuti. Per un margine necessario di dieci fallisce ancora. Se si potrebbe spostare l’impegno della domenica, il solo conflitto del sabato non rende indispensabile spostare proprio il sabato.

Nel motore settimanale il minimo conta le identità esistenti che cambiano partenza. Cercare una soluzione con meno cambiamenti. Per l’unicità di collocazione escludere l’intero vettore per identità, inclusa l’assenza di un lavoro facoltativo. Disattivare le simmetrie che nasconderebbero lo scambio di due identità. Il confronto include tutti i piani fattibili, anche con una diversa copertura delle priorità facoltative. Un’alternativa verificata smentisce la tesi anche su una base parziale. Solo l’incompatibilità su una base completa, con testimone iniziale valido, la dimostra.

<a id="c13-06"></a>

## C13-06 · Verifica indipendente e adozione

Il verificatore ricostruisce dal dominio un piano completo, includendo elementi invariati. Controlla unicità e sostituzioni, quantità, sessioni e subordinazione temporale, compatibilità di metodo, collisioni, giorni civili, prerequisiti, risorse, transizioni, limiti di spostamento, differenze ed effetti indiretti. Ricalcola i valori di H12. Un disaccordo materiale invalida la proposta. Verificare il singolo piano non dimostra da solo che non esistano alternative.

Per una serie risolvere l’ambito reale del comando del proprietario, compresi singola, questa e successive o dalla successiva quando supportato. Preservare occorrenze già registrate, eccezioni, legami di sostituzione, impegni in corso e finestre oltre il bordo. Un orizzonte materializzato finito non prova libertà per tutte le ricorrenze future. Se la revisione cambia sul secondo dispositivo, invalidare la parte dipendente e ricalcolare. Non trasferire una conferma puntuale a un diverso insieme di conseguenze.

La [preparazione nativa](../../../../apps/backend/src/dante/modules/temporal/recurring_series_edit.py) conserva la finestra civile semiaperta che delimita la riconciliazione. La revisione del modello futuro resta distinta dal conteggio delle sostituzioni in quella finestra. L’accettazione ripete la preparazione sulla sorgente corrente. Una nuova registrazione o un ampliamento che altera gli effetti invalida la vecchia conferma. La chat non acquisisce un comando di modifica dell’intera serie.

Per i [piani settimanali di Home](../../../workstreams/44-implementation-plan/registro.md#piano-intero) confrontare richiesta e clausole compilate indipendentemente dal testimone. Validare la proiezione delle occupazioni per identità, revisione, data ed estremi anche nei giorni non scelti. Il confronto include l’eventuale posizione da liberare. Alla conferma ricostruire la base. Dopo l’ultimo passo verificare ancora entro la transazione la corrispondenza esatta fra creazioni, spostamento, posizioni invariate ed effetti attesi nell’orizzonte. L’adozione resta delimitata alle fonti operative qualificate.

**[Clausole derivate](../../../workstreams/44-implementation-plan/registro.md#fonti-settimana).** Il [risolutore dei soggetti](../../../../apps/backend/src/dante/modules/memory/targets.py) conserva la posizione di ogni richiesta anche quando più titoli hanno la stessa forma normalizzata. Per una nuova attività un solo soggetto compatibile può fornire preferenze. Se un omonimo potrebbe essere soggetto a un divieto, sospendere la scelta. Uno spostamento usa l’identità già risolta. Un evento non acquisisce le preferenze di un’attività omonima. Per una serie vale il legame nativo. Limitare la lettura ai campi utilizzabili per quella posizione, rispettare la sospensione e mantenere i divieti espliciti. Nel [piano](../../../../apps/backend/src/dante/modules/chat/week.py) verificare per data sia gli inizi preferiti sia quelli vietati e confrontare la durata derivata con quella ricevuta dal solver. Per liberare una posizione confrontare identità, inizio e durata con l’inventario prima di considerare disponibile l’intervallo.

`PlanProposal` contiene riferimenti a base, metodo e problema, elenco di modifiche prima/dopo, lavoro non coperto, vincoli irrisolti, testimoni, livelli provati, perimetro, costo, scadenza e dipendenze di rilettura. È consultabile senza creare attività. L’adozione, se prevista, deve passare da H15–17 con verifica contro nuove occupazioni anche senza cambiamenti agli ID noti. Per una scrittura multipla separare il caso atomico locale, gli effetti in attesa di riconciliazione e il piano parzialmente applicato. Finché il proprietario non garantisce il comportamento richiesto, offrire solo la proposta.

**[Controllo della consegna](../../../workstreams/44-implementation-plan/registro.md#piano-risorse).** Oltre a ricalcolare le sedute dal dominio, confrontare con la ricerca effettiva testimone, restrizioni temporanee, firme escluse e limiti di obiettivo. Rimuovere una restrizione dall’esito o cambiare un livello dichiarato invalida la consegna anche se la collocazione resta fattibile. La [conferma Home](../../../../apps/backend/src/dante/modules/chat/week.py) verifica l’intero insieme presentato e applica solo i passi dell’opzione scelta. Le fonti estese non autorizzano comandi. Il pannello privato rilegge le finestre effettive e scarta gli itinerari per cui non dispone di una verifica delle sedi.

<a id="c13-07"></a>

## C13-07 · Confronto tecnico residuo

Confrontare riparazione progressiva e ricerca congiunta sullo stesso motore, stessi dati, medesima granularità, obiettivo e budget complessivo. Fra casi piccoli includere esempi con conteggio e limiti dimostrabili a mano. Fra casi complessi includere eccezioni, giorni adiacenti e risorse condivise. Rilevare tempo alla prima soluzione verificata, spostamenti, false impossibilità, quote ignote e livelli provati. Se entrambi sbagliano nello stesso modo controllare prima la compilazione. Nessuna ulteriore piattaforma da confrontare senza un limite osservato.

Il [confronto settimanale](../../../../apps/backend/src/dante/modules/temporal/week_repair.py) esegue tre ricerche indipendenti sulla stessa base. La prima mantiene i fissaggi locali. La seconda li libera per insiemi strettamente decrescenti fino alla ricerca completa. La terza parte direttamente dal problema congiunto. Ogni strategia dispone di un unico termine inclusivo di compilazione, ottimizzazione e verifica. Le restrizioni temporanee non modificano le protezioni effettive. Prima della prova completa una soluzione verificata resta fattibile e il fallimento locale resta inconcluso. Il [registro delle misure](../../../workstreams/44-implementation-plan/registro.md#vincoli-piani) distingue il confronto locale dal protocollo di qualificazione C25-07.

**Raccordo con H19–H22.** Per la protezione delle fasce e delle alternative liberate durante la ricerca consultare [C19-04](19-persistenza.md#c19-04). Il calcolo esteso si svolge fuori dalla transazione di applicazione.
