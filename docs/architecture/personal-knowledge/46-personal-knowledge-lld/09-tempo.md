# 46.9 · Letture temporali deterministiche

[HLD](../45-personal-knowledge-hld/08-tempo.md) · [K05 e K09](01-contratti.md) · [PK90–99](../47-personal-knowledge-integration/06-prove.md)

## K31 · Coordinate di una lettura

Nel [lettore coordinato](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) associare a ogni relazione il taglio del produttore e la revisione attesa. A parità di persona e scopo serve una prova di sincronizzazione a inizio e fine lettura. Una lacuna dentro una popolazione coerente è diversa da una popolazione incompleta. Un mese noto solo come mese usa i confini civili del mese e di quello seguente, senza fissare il giorno.

Nelle [regole delle attività e delle serie](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) sia T sia K sono istanti. Risolvere prima il giorno nel fuso civile. Normalizzare in UTC decorrenze, accettazioni e termini prima di confrontarli o di raggruppare le frontiere. A K fissato applicare le versioni ordinate a ciascuna frontiera. La scadenza di una sostituzione non ripristina una vecchia eccezione. I livelli settimanali e le esclusioni rimangono indipendenti.

Richiesta interna con chiave semantica, istante o finestra di validità T, limite della conoscenza K, uso e livello di completezza richiesto. Risolvere adesso i diritti. Se K è omesso, fissare una revisione coerente all’inizio della lettura. Non permettere a un chiamante ordinario di scegliere arbitrariamente un passato privilegiato. Se più produttori non condividono una revisione, conservare le rispettive posizioni e dichiarare incompleto un calcolo che richiede sincronizzazione non ottenuta.

Per i nuovi fatti rettificabili conservare versione, validità, precisione, registrazione immutabile del server, revisione di accettazione, revisione di superamento eventuale e base autorizzata. Un evento registrato in ritardo conserva la data nativa. Il server non retrodata l’ammissione. Ordinare i pari istante secondo K05. Il tempo di esecuzione del lavoro derivato serve a misurare ritardo, mai a decidere quale fatto prevale.

Intervalli civili per giorni interi e fuso IANA della decisione, istanti con offset risolto per esecuzioni. Acquisire le due mezzanotti locali separatamente. Una giornata può durare 23 o 25 ore. L’ora locale ripetuta richiede l’occorrenza scelta e quella inesistente richiede nuova risoluzione. Per una data al solo mese mantenere la precisione mensile. Non attribuire l’evento al primo giorno. Una richiesta più precisa può restituire «possibile» senza autorizzare l’azione.

## K32 · Applicare il risolutore competente

In [memory/rules.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/rules.py#L250-L325) limitare a un bersaglio autorizzato. Escludere le righe EXCLUDE dalla scelta di livello e applicarle nel loro percorso. Fra regole confermate entro K e iniziate entro T scegliere per coppia settimanale/dimensione il massimo lessicografico di (massimo tra decorrenza e conferma, generazione). **Controllare la scadenza dopo la scelta**. Filtrare prima le scadute può far rinascere una vecchia eccezione. La maschera settimanale è una decisione. Il ripiego sulla base avviene solo senza livello settimanale applicabile. Una fascia esclusa non si seleziona. Non estendere tale precedenza a nuove famiglie senza semantica equivalente.

Per finestre spezzare ai confini noti, risolvere sul bordo sinistro e ricomporre solo porzioni equivalenti anche per prova se si deve spiegare l’uso. [chat/week.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/chat/week.py#L155-L183) richiede un’unica durata utilizzabile nei tratti candidati per quel lavoro quando deve ricavarla dalla memoria. Una durata mancante in un tratto e 30 negli altri richiedono esplicitazione. L’ultimo controllo di fattibilità resta di Temporal.

## K33 · Rettificare un tratto

Il [contratto di scrittura](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) richiede al proprietario di confrontare e sostituire la revisione dell’intera relazione nella sua transazione. Una replica del comando già accettato restituisce il numero della revisione originaria senza ripubblicare i valori. Il proprietario è simulato finché non viene attivata la famiglia.

Nel [lettore per relazione](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) la revisione del produttore disambigua accettazioni allo stesso istante. Il taglio autorizzato identifica la popolazione di versioni leggibili. La ricostruzione usa una ricerca sui tempi di accettazione, poi una sui segmenti ordinati della versione. La mancanza di copertura non attesta un diniego. Il controllo attuale si applica anche a una versione già in memoria.

Per una relazione rettificabile su [1,12) e rettifica esplicita [5,7) al tempo K2, chiudere la visibilità della vecchia versione a K2 e registrare nella stessa unità [1,5), [5,7), [7,12). I due segmenti residui conservano la base, il tratto centrale la nuova decisione. Un semplice ritiro della copertura centrale crea una lacuna. Evitare segmenti vuoti. Una correzione oltre i limiti della fonte richiede titolo per i tratti aggiuntivi. Non ricostruire porzioni vietate per oblio.

Validare revisione dell’intera chiave coinvolta, suddividere tutte le sovrapposizioni pertinenti e verificare vincoli sul risultato. Conflitto tra due editor richiede rilettura. Il replay dello stesso comando restituisce l’esito originale ancora lecito. Proteggere solo le proiezioni esclusive correnti con vincoli per proprietario, relazione, granularità e intervallo. Conservare separatamente supporti discordanti. Una rettifica della fonte non riscrive il calendario già eseguito.

## K34 · Invalidare la regione effettivamente toccata

Per una [rettifica con perdita di copertura](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) includere anche le prove precedenti sovrapposte, persino quando la nuova versione è una lacuna. Le finestre civili usano le due mezzanotti locali. L’equivalenza cumulativa deve essere dimostrata dopo tutte le modifiche pertinenti. Senza traccia sospendere anche le proposte già preparate.

Propagare unione dei vecchi e nuovi intervalli, chiavi precedenti e nuove, gruppi di identità, basi e dimensioni consumate. Una finestra mobile di ampiezza W che termina in t e osserva (t−W,t] è toccata dall’evento x per x ≤ t < x+W. Per finestre civili calcolare i confini nel fuso dichiarato. Per dipendenze cumulative invalidare fino al primo stato dimostrabilmente equivalente o fino al presente, includendo proposte future pendenti. Se manca la traccia, sospendere l’intera proiezione interessata.

Per il [ricalcolo del residuo](../../ai/43-low-level-design/12-criteri.md#c12-04) rileggere anche le finestre che hanno perso l’ultima sessione. La precedente autorizzazione alla lettura descrittiva non abilita la simulazione. Mantenere distinti revisione dell’algoritmo, istanti delle fonti e data della lettura autorizzata. Se la traccia originale manca, una nuova soluzione qualifica solo la simulazione corrente.

Prima di mostrare o eseguire rileggere generazione, diritti e disponibilità. Un lavoro vecchio non ripubblica un risultato dopo il ritiro. Una traccia passata può restare consultabile solo se ammessa. Nessun recupero dal registro tecnico per colmare una cancellazione. Per una proposta già diventata impegno, distinguere avviso di riesame e modifica effettiva, soggetta al normale comando Temporal.
