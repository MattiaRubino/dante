# C26 · Evoluzione e sostituzione delle tecnologie · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#alternative-condizionate) · [Disegno](../42-high-level-design/26-evoluzione.md) · [Fonti](../42-high-level-design/23-26-evidenze.md#h26) · [Scenari](23-26-accettazione.md#ac26) · [Revisione](23-26-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Contratti di compatibilità per introdurre una nuova combinazione senza cambiare il significato delle operazioni accettate. Le sigle V1 e V2 seguenti sono esempi locali. Sono distinte dalle versioni effettive della configurazione del candidato.

**Applicazione sul candidato.** Nella [selezione di Home](../../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) verificare l’appartenenza ai profili ammessi prima di usare i campi di una destinazione. Gli obblighi con finestra richiedono osservazione continua sull’intero intervallo trascorso, confrontando gli istanti in UTC. [Prove locali e limiti](../../../workstreams/44-implementation-plan/registro.md#qualifica-integrata) per regione, versione, rientro e finestre ritardate.

<a id="c26-01"></a>

## C26-01 · Manifesto della composizione effettiva

Una versione applicativa può ospitare più composizioni. Una capacità è risolta dal server a partire da un manifesto immutabile e da vincoli correnti che possono solo restringere l’uso già ammesso. La configurazione effettiva include valori risolti e dipendenze indirette. Un riferimento generico a “latest” o al nome del piano non identifica la versione eseguita.

| Gruppo | Identità da legare | Evento che richiede riesame |
|---|---|---|
| Prodotto | Capacità, semantica del comando, perimetro di serie, versione della vista, regole temporali e dei risultati | Cambia il significato di una scelta o di un’assenza. |
| Stato | Revisione applicativa e Alembic, formati di lavoro, evento, ricevuta, chiave e procedura di lettura | Un lettore potrebbe saltare un divieto, duplicare un effetto o interpretare male una prova. |
| Decisione | Interprete, schema, prompt, strumenti effettivamente offerti, controlli, regole, memoria, indice, stime, solver e limiti | Cambiano informazioni visibili, soluzioni ammesse o modalità di verifica. |
| Esecuzione | Adattatore, SDK, endpoint e regione, modello risolto, versione API, capacità, politiche di timeout e tentativi anche intermedi | Nuova destinazione, protocollo, trattamento dei dati o possibile costo. |
| Esercizio | Profilo di carico, prezzi, risorse, controlli, indicatori, attestazioni H25, scadenze e opzione di rientro | Mancano prove valide o il rientro non è più disponibile. |

L’archivio conserva il riferimento minimo consentito per decisione e tentativo, separato dai valori riservati. Segreti, prompt contenenti dati personali e copie del contesto non entrano nel manifesto generale. Se il fornitore non espone l’identità effettiva, dichiarare il limite, restringere durata e ambito della qualifica e sospendere i casi che richiedono una garanzia non ottenibile.

La [configurazione candidata](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/route_config.py#L284-L327) rifiuta chiavi duplicate e costanti JSON improprie, distingue interi e booleani e seleziona i campi per versioni 1, 2 e 3. Conservare queste proprietà. Una versione leggibile non attesta equivalenza di comportamento. Documentare per ciascun valore di default se è neutro per il consumatore antico, se esprime assenza o se deve impedire l’esecuzione.

**Applicazione locale.** La [matrice di continuità](../../../workstreams/44-implementation-plan/registro.md#continuita-versioni) riporta i percorsi verificati e le esclusioni. Per lo spostamento di una singola occorrenza, il produttore conserva `materialized-envelope/v1` finché sono raggiungibili lettori storici. Il lettore confronta il significato con `materialized-envelope/v2` solo se l’identità è presente, l’ambito è singolo e l’intervallo deve rimanere libero. Le condizioni esplicite della V2 non possono essere perse al salvataggio. La verifica riguarda anche il passo di un piano settimanale. Per l’impronta della ricevuta resta autorevole la rappresentazione accettata.

<a id="c26-02"></a>

## C26-02 · Matrice produttore, consumatore e significato

Per ogni formato inventariare scrittori e lettori attivi, client sospesi, processi pianificati, messaggi trattenuti, callback ritardate, esportazioni, strumenti di assistenza e copie recuperabili. Verificare tutte le combinazioni ancora raggiungibili, non soltanto l’ultima coppia di versioni consecutive.

| Scrittore → lettore | Criterio | Se il criterio fallisce |
|---|---|---|
| V1 → V1 | Il comportamento storico rimane sicuro con i vincoli odierni | Interdire anche il vecchio percorso se la sicurezza non è garantita. |
| V1 → V2 | Ricostruzione non ambigua del significato e delle condizioni mancanti | Lettura storica limitata o richiesta di revisione. |
| V2 → V1 | Il lettore antico conserva divieti, significato, cardinalità e valore al successivo salvataggio | Installare prima lettori idonei, bloccare scrittori incompatibili o impedire l’esposizione del nuovo formato. |
| V2 → V2 | Coerenza completa, incluse correzioni, fallimenti e ripresa | Arrestare l’estensione. Nessuna promozione sulla sola lettura dei vecchi esempi. |

**Esempio.** V1 consente una singola occorrenza per costruzione. Una V2 introduce `scope` e supporta anche “da questa in poi”. Una V1 autenticamente limitata può essere letta come singola solo provando quel vincolo storico. Una V2 multi-occorrenza non attraversa un lettore V1 che ignora il campo. Nemmeno una V2 singola passa se V1 perde la condizione “solo se libero” al salvataggio. Se nelle vecchie righe manca anche la prova di quale occorrenza fosse selezionata, serve nuova risoluzione e, se materiale, accettazione.

**Ingressi.** Separare comando dell’utente, proposta di modello, configurazione, evento e ricevuta esterna. Per i primi tre ammettere il formato dichiarato e campi previsti, distinguere assente, nullo, vuoto e falso. Per eventi esterni isolare campi aggiuntivi innocui soltanto se il protocollo permette di ignorarli. Un nuovo stato terminale, valuta, unità di tempo o significato del destinatario richiede sospensione dell’interpretazione. Conservare il minimo per riconciliare senza eseguire.

<a id="c26-03"></a>

## C26-03 · Incidenza della modifica sui lavori avviati

Conservare identità stabile e consumi attraverso il cambio di versione. Verificare [politica originaria e attuale](cicli-automazioni.md#ammissione) prima di espandere. Un esecutore incapace di interpretare i limiti non è eleggibile per il lavoro.

Conservare per ciascun lavoro il riferimento al contratto accettato. Per ogni nuova fase rivalutare prima interruzioni e accesso, poi compatibilità, fatti e condizioni correnti, infine risorse e qualifica. Una revisione tecnica non crea un nuovo intento. Una revisione dell’intento non cancella le conseguenze già uscite.

| Stato al cambio | Comportamento ammesso | Da escludere |
|---|---|---|
| Bozza non presentata | Ricalcolo su base valida con versione nuova e provenienza aggiornata | Riutilizzare inferenze di una fonte ritirata. |
| Anteprima in attesa | Conservare vista e rileggere condizioni. Se l’effetto differisce, produrre un nuovo confronto | Applicare con un’altra opzione o estendere il mandato tramite conversione. |
| Confermato senza uscita | Proseguire con lettore compatibile e condizioni correnti oppure sospendere con motivazione | Richiedere conferma per un cambio puramente tecnico equivalente. |
| Invio possibile o risposta persa | Riconciliare la stessa identità con il vecchio contratto di riscontro | Rispedire con il nuovo provider o creare una chiave diversa per sbloccare. |
| e1 concluso, e2 pendente | Preservare e1. Valutare il solo e2 con destinatario, mandato e termine originari | Ricalcolare l’intero incarico con il nuovo modello. |
| Terminato o ritirato | Leggere ricevute storiche con diritti correnti e filtri di ritiro | Riaprire lavoro per completare campi nuovi o rigenerare testo eliminato. |

**Trasferimento di responsabilità.** Chiudere nuove acquisizioni sul vecchio responsabile, attendere il confine sicuro, registrare ultima posizione confermata e tentativi incerti, escludere il vecchio esecutore, assegnare la nuova generazione con confronto sulla posizione prevista e rileggere. Se si interrompe prima dell’assegnazione si resta senza nuovo esecutore fino a recupero verificato. Se si interrompe dopo e si perde la risposta, rileggere il proprietario effettivo. Il vecchio processo tardivo può consegnare prove, non avanzare lo stato.

Il [contratto di idempotenza](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-010-postgresql-persistence-constitution.md#L78-L114) separa ambito e chiave dall’impronta dell’operazione. Conservare la versione della normalizzazione usata originariamente. Una richiesta ripetuta si confronta con le regole del contratto che l’ha accettata. Una diversa impronta non produce automaticamente una prenotazione nuova. Se la vecchia rappresentazione non è più interpretabile, fermare la ripetizione e cercare la ricevuta.

<a id="c26-04"></a>

## C26-04 · Evoluzione dei dati e rientro

Per il [riesame locale del passaggio](../../../workstreams/44-implementation-plan/registro.md#riesame-partizioni) usare la [procedura di commutazione](../../../workstreams/44-implementation-plan/transizione.md#controllo-rientro) anche in presenza di inventari incompleti. Il ritiro di un solo lato non dimostra la continuità.

Estendere [C19-09](19-persistenza.md#c19-09). Il destinatario va identificato di nuovo prima di numerare qualunque migrazione. Le versioni osservate su main e sul candidato non sono una sequenza applicata a un database verificato.

1. **Espansione.** Introdurre lo spazio additivo, lettori compatibili e indicatori di coesistenza. Mantenere un solo significato autorevole per fatto. Una nuova colonna inizialmente nulla non autorizza valori per default favorevoli.
2. **Allineamento scrittori.** Assicurare che ogni scrittore pertinente mantenga invarianti e protezioni. Se servono due rappresentazioni dello stesso fatto native, derivarle da una sola decisione nella stessa transazione ove possibile. Per proiezioni separate usare la consegna di H16 e misurare il ritardo. Nessun doppio invio all’esterno.
3. **Ricostruzione.** Lotti limitati con posizione, versione sorgente e stato di ritiro verificati. Scrittura condizionata alla base letta. Una modifica concorrente rende il lotto da ricalcolare per la riga interessata. Un ritiro prevale anche fra lettura e pubblicazione. Conservare errori e copertura senza copie di payload personali.
4. **Confronto.** Per partizione verificare completezza, unicità, riferimenti, orari, cardinalità, accesso, versioni e identità economiche. Due insiemi dello stesso numero di righe possono riferirsi a persone diverse. Verificare cancellazioni e assenze oltre alle corrispondenze.
5. **Commutazione.** Registrare la prima scrittura non rappresentabile dalla vecchia versione come limite di rientro. Spostare letture e produzione con ordine motivato e condizioni di arresto. Una scrittura concorrente precedente alla barriera deve terminare o essere respinta prima della nuova autorità.
6. **Contrazione.** Rimuovere il vecchio supporto soltanto dopo esaurimento dei consumatori, scadenza verificabile dei percorsi residui e disponibilità di una procedura per copie precedenti. Il supporto storico può restare come lettore isolato senza capacità di invio.

**Tre rientri distinti.** Spegnere una capacità ferma nuove richieste. Tornare al binario precedente richiede dati ancora leggibili e stessi vincoli correnti. Una correzione in avanti serve quando il vecchio binario perderebbe significato. Nessuna di queste operazioni annulla e1. Un’eventuale compensazione è una nuova azione del dominio autorizzata. La [migrazione candidata 206](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261222_206_chat_actions.py#L5-L17) dichiara precisamente la necessità di una migrazione in avanti per il suo downgrade.

<a id="c26-05"></a>

## C26-05 · Proiezioni, memoria e modelli derivati

Nel [laboratorio](../../../workstreams/44-implementation-plan/registro.md#rientro-proiezioni) distinguere il ritiro immediato per modifica del perimetro dalla sostituzione a parità di fonti ammesse. Anche il ritorno alla formulazione precedente richiede una nuova generazione esaminata sui dati correnti.

**Indice.** Ogni generazione indica sorgenti, criterio di segmentazione, embedding, dimensione e metrica, regole di accesso, normalizzazione e copertura degli aggiornamenti. Non confrontare distanze provenienti da spazi diversi come se avessero la stessa scala. Costruire la nuova proiezione da una base nota, recuperare variazioni concorrenti, applicare i ritiri anche alla vecchia e rivalidare ogni fonte al consumo. Un cambio di puntatore è reversibile solo se la proiezione di rientro è rimasta corrente, autorizzata e qualificata.

**Memoria.** Distinguere affermazione esplicita, proposta, stima e derivazione. Un estrattore nuovo può produrre una nuova ipotesi da una fonte ancora ammessa. Non può retrodatare una preferenza, riportare in vita un ricordo rifiutato o cambiare l’autore di un fatto. Una correzione della persona conserva precedenza e provenienza. Se non è possibile ricostruire la dipendenza mantenere il derivato fuori uso.

**Stime.** Conservare per ogni versione popolazione ammessa, definizione di esito, finestra, regole di esclusione e fonte delle osservazioni. Una decisione automatica del vecchio sistema o una scelta obbligata dal budget non diventa preferenza libera per il nuovo. Se il ritiro coinvolge dati già aggregati, applicare il criterio di H11/H19 per ricalcolo o sospensione. Un nuovo predittore non modifica lo storico delle ragioni usate in passato.

**Solver.** La nuova formulazione riceve lo stesso insieme di vincoli e restituisce un candidato. Il validatore indipendente controlla preparazione, eccezioni, confini delle serie e revisione. Una differenza nella definizione di durata o nella precedenza degli obiettivi è un cambiamento di prodotto, anche con lo stesso solver.

<a id="c26-06"></a>

## C26-06 · Versioni esterne e destinatari

Per ogni integrazione inventariare versione in uscita, formato dei ritorni, versione degli eventi differiti, identità dell’account e della collezione, privilegi, copertura, cursori, politica delle chiavi, finestra dei ritentativi e data di dismissione. Aggiornare separatamente richiesta, callback e strumenti di verifica. Il nuovo lettore può dover riconoscere vecchi riscontri molto dopo lo spegnimento del vecchio scrittore.

Caso guida ispirato alla distinzione Notion fra database e sorgenti dati. Se un identificatore che indicava una collezione ora può rappresentarne molte, la prima collezione restituita non equivale a quella consentita. Recuperare corrispondenza univoca con prova, riconfermare privilegi e ricostruire la sincronizzazione nel perimetro giusto. In caso di ambiguità sospendere e richiedere selezione mirata. In nessun caso allargare automaticamente la lettura a tutte.

Un modello dismesso o un cambio di regione richiede rivalutazione H18/H20/H22/H25. Se la composizione precedente scade fra autorizzazione e invio, verificare l’esistenza di un sostituto già qualificato e coperto dalle stesse condizioni prima di ogni nuova uscita. Se la prima uscita può essere avvenuta si applica prima H24. Senza sostituto sicuro resta disponibile il percorso nativo indipendente.

**Applicazione locale.** Il [catalogo dei connettori](../../../workstreams/44-implementation-plan/registro.md#scadenze-connettori) associa al profilo esatto due termini esclusivi. Dopo il primo non si avviano altri invii. Fino al secondo si può ancora ricevere un riscontro autorizzato dell’operazione originale. La persistenza delle prove precedenti non prolunga nessuno dei due termini.

<a id="c26-07"></a>

## C26-07 · Distribuzione progressiva

| Passaggio | Condizione positiva | Interruzione |
|---|---|---|
| Inattivo | Manifesto, lettori, evidenze, versione precedente e procedura di arresto disponibili | Manca una dipendenza rilevante o un criterio di confronto. |
| Confronto isolato | Casi sintetici e stessa composizione materiale, nessun accesso alle destinazioni reali | Violazione di confine o valutatore incapace di distinguerla. |
| Osservazione in parallelo facoltativa | Trasferimento ammesso, costo e capacità separati, strumenti senza conseguenze, nessun apprendimento o avviso dal candidato | Qualunque conseguenza indebita o conflitto con servizio ordinario. |
| Gruppo limitato | Un solo percorso responsabile, assegnazione stabile e gruppo di confronto comparabile | Evento bloccante, peggioramento oltre limite, misura mancante o volume insufficiente. Distinguere danno da inconcludenza. |
| Estensione | Copertura di classi e finestre ritardate, contabilità riconciliata e rientro ancora valido | Divergenza fra configurazione attestata ed effettiva o perdita di capacità di controllo. |
| Ritiro | C26-08 soddisfatto | Esistono ancora lavori o prove senza lettore compatibile. |

**Unità di assegnazione.** Un singolo incarico, una serie condivisa o un insieme che scrive nella stessa partizione può richiedere assegnazione congiunta. Evitare che la stessa conversazione salti casualmente fra due semantiche a ogni turno. Congelare la composizione dove la continuità lo richiede, rivalutando sempre le interdizioni. La scelta del gruppo non entra come etichetta individuale nella telemetria.

**Condizioni di arresto.** Effetto proibito, fonte oltre il perimetro o doppia conseguenza confermata impongono contenimento immediato. Incertezza statistica o assenza di dati impediscono l’estensione. Se il monitoraggio è essenziale alla sicurezza sospendere anche l’esposizione già attiva. Le percentuali e le durate vanno derivate da rischio, traffico e lunghezza dei lavori. Un canary mattutino non dimostra l’esito di un avviso serale.

**Configurazione indisponibile.** Un controllo di distribuzione non concede un diritto. Per capacità non provata o interruttore critico senza valore affidabile, nessuna nuova uscita. Usare l’ultima configurazione valida solo entro durata, perimetro e controlli correnti dimostrabili. Continuare a ricevere prove e arresti dove consentito. Spegnere il nuovo percorso non libera riserve già esposte.

**Verifica sul candidato.** Il [controllo locale](../../../workstreams/44-implementation-plan/transizione.md#controllo-rientro) distingue rientro del binario e riesame dei lettori. Le [prove del passaggio](../../../workstreams/44-implementation-plan/registro.md#passaggio-versione) distinguono osservazione inerte, assegnazione, seguito già dovuto e riconciliazione economica. L’osservatore riceve solo dati dal processo isolato. L’isolamento del processo e l’attualità delle prove di esercizio restano da verificare nella distribuzione.

**Applicazione locale.** Il [controllo del gruppo](../../../workstreams/44-implementation-plan/registro.md#stop-coorte) arresta la singola prova anche in caso di esito avverso tardivo. Non sostituisce un’autorità distribuita.

<a id="c26-08"></a>

## C26-08 · Dismissione verificabile

Il registro di uscita elenca produttori e consumatori residui, versioni minime, lavori attivi e sospesi, code di errore, tentativi incerti, acquisizioni, mandati, client dormienti, eventi esterni, copie e procedura di recupero. Ogni voce richiede esaurimento provato, trasferimento verificato, lettore storico isolato oppure interdizione esplicita con procedura di rientro. Una finestra senza traffico non dimostra l’assenza di un incarico annuale.

Ritirare prima la possibilità di scrivere, quindi credenziali e destinazioni inutili, infine i lettori non più necessari. Una credenziale che consente invio non va mantenuta per la sola possibilità di leggere una ricevuta. Prevedere se possibile accesso separato di riconciliazione. Eliminare proiezioni, copie di confronto e autorizzazioni temporanee secondo H19–20. Conservare il minimo per spiegare decisioni, versioni e restrizioni residue.

**Caso finale.** Vecchio client con vista V1, e1 già concluso, e2 ancora dovuto, chat ritirata, nuovo modello e nuovo indice. Il client può riconoscere il risultato della propria conferma se ancora autorizzato. La nuova generazione dell’indice non reintroduce la chat. Il nuovo modello non rilegge il sabato. Il solo responsabile assegnato a e2 usa la prova minima dell’operazione e il mandato originale ancora valido. La vecchia risposta economica aggiorna esclusivamente il tentativo relativo. Una seconda card non si giustifica con il cambio di versione.

**Applicazione locale.** Il [censimento delle ricevute](../../../workstreams/44-implementation-plan/registro.md#censimento-seguito) vincola il seguito a ogni partizione letta. L’accordo fra i due inventari non basta se entrambi omettono un avviso pendente.
