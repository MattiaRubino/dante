# Dante · Mondi · Studio 11 · Fase 1


## 01 · Decisione di fondo — Che cosa rimane quando elimino un Mondo?


> Creo Peso in Benessere, lo mostro anche in Corsa ed elimino Benessere. La proposta mantiene la serie in Corsa. Se rimuovo anche l’ultima vista, posso ritrovarla da Aggiungi → Dati esistenti, finché la fonte la conserva e autorizza la lettura.


### Il principio architetturale


Il Mondo possiede la composizione. Il produttore competente custodisce i fatti. Il collegamento stabilisce quali fatti possono essere richiesti per una vista. Il produttore verifica ogni uso. La nascita di una fonte dentro un Mondo non la rende dipendente per sempre da quel contenitore.

|Domanda|Risposta operativa proposta|
|---|---|
|Se cambio il colore del grafico?|Cambia soltanto quella vista.|
|Se correggo 72,4 in 72,1 kg?|La rettifica raggiunge il proprietario. Ogni vista autorizzata rilegge la stessa osservazione.|
|Se elimino il grafico?|Si rimuovono posizione e impostazioni della vista. Le misure rimangono.|
|Se voglio cancellare anche le misure?|Apro la gestione della fonte, vedo l’impatto autorizzato e confermo una distinta operazione del titolare.|
|Se la fonte è di Timeline?|Il recupero e le correzioni rimangono in Timeline. Mondi può riproporne il collegamento.|

### Confine di questa consegna


Studio 11 della fase 1. Copre struttura, identità, versioni, condivisione, composizione, template e rimozione. Anticipa i vincoli dati, tempo, analisi e AI necessari alla base comune. Le scelte di prodotto restano proposte fino a decisione esplicita.


> Revisione 1 · 30 dicembre 2026. Il pacchetto tecnico include contratti logici, matrici, modello eseguibile e prove sintetiche. Nessuna modifica applicativa, migrazione o attivazione.


## 01 · Decisione di fondo — Perché separare fonti e composizione

|Opzione|Vantaggio|Problema rilevante per Dante|
|---|---|---|
|A · Dati interni al Mondo|Creazione e rimozione sembrano semplici per un uso isolato.|Mostrare lo stesso peso in due Mondi obbliga a copiare o scegliere quale dei due debba sopravvivere. Il Mondo diventa titolare di sessioni già gestite altrove.|
|B · Tutto globale e sincronizzato|Un solo oggetto condiviso aggiorna automaticamente ogni pagina.|Cambiare filtri, disposizione o scala in Corsa rischia di alterare anche Benessere. Ogni modifica richiede di capire l’intero grafo.|
|C · Fonti stabili e viste locali|Le correzioni raggiungono un originale. Ogni pagina può interrogare e rappresentare i dati a modo proprio.|Servono riferimenti durevoli, gestione delle fonti non più mostrate e un’anteprima affidabile delle dipendenze.|

### Scelta raccomandata · C


Il [contratto di prodotto esistente](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/frontend/home/world-focus-product-contract.md) consente alla stessa realtà di contribuire a più contesti. Per le nuove misure la prima scrittura va qualificata con un produttore specifico. Per un risultato già presente occorre riusare l’identità del record originario.


### Due costi da accettare consapevolmente


Una pagina può rimanere parzialmente leggibile dopo la revoca di una singola fonte. Inoltre, un originale senza viste deve restare gestibile. Il catalogo interno mostra solo fonti ammesse, distingue dati esistenti da modelli e offre l’apertura del proprietario. Nessun nuovo pannello generale di inserimento fuori da Mondi.


> Condivisione fra Mondi significa riuso entro il perimetro consentito alla stessa persona. Collaborazione fra account, deleghe nuove e diffusione esterna richiedono decisioni ulteriori.


## 02 · Base verificata — Dove il progetto attuale incontra la proposta


> Confronto GitHub effettuato sul candidato. codex/world-layout è a 988804ba38 e codex/phase-2-ai a ec1285249e. Il [confronto](https://github.com/MattiaRubino/dante/compare/988804ba38ccbcb6a4be180fb2d946b4bd1d7329...ec1285249ec00b5bb4bd8fb86e36c146a3f3c707) mostra 20 commit di avanzamento AI e zero commit esclusivi del ramo layout. Fra i 100 percorsi restituiti non risultano file sotto apps/web.

|Riscontro sul codice|Scarto e decisione proposta|
|---|---|
|[Identità](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-identity.ts) · il descrittore richiede ID, nome e descrizione non vuoti.|La creazione con solo nome richiede un tipo di bozza che consenta descrizione assente. Rendere esplicito il passaggio al descrittore. Evitare descrizioni inventate per superare la validazione.|
|[Fixture](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-fixtures.ts) · dieci ID di esempio.|Conservare come dati sintetici per prove. Un nuovo Mondo riceve un’identità persistente distinta dagli esempi e dal nome visualizzato.|
|[Configurazione v1](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-composition-config.ts) · visibilità, blocco di importanza, prominenza e revisione frontend.|Il nuovo layout richiede pagine, posizioni, fonti e revisioni server. Un elemento fissato per importanza non è necessariamente bloccato nelle coordinate.|
|[Compositore](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-composition-plan.ts) · ampiezze 4, 6 e 12, priorità e budget.|Separare la selezione delle proposte adattive dal posizionamento degli elementi scelti. La griglia a 24 colonne è un’ipotesi da collaudare.|
|[Host](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/ui/world-focus-workspace-host.tsx) e [stato di interazione](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-workspace.ts)|Conservare proprietario della superficie, aspettative di stato, cursore ed Esc. Verificare che un cambio pagina non rimonti per errore la bozza.|

> La lettura riguarda il candidato, senza attestare lo stato di main. [Checkpoint M4/R3](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/frontend/home/world-focus-current-checkpoint.md) documenta un percorso locale. La persistenza reale dei nuovi Mondi e l’attivazione M5 richiedono una consegna distinta.


## 02 · Base verificata — Quattro vincoli che cambiano la progettazione


### 1 · La nuova lavagna ha un perimetro


Il [contratto strutturale](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/frontend/home/world-focus-structural-contract.md) attribuisce la barra superiore all’AppShell e individua un’area rettangolare per il contenuto persistente. Inserire pagine, barra interna e strumenti in questa regione. Il rapporto con la cornice e con la geometria esistente va verificato prima di intervenire sul frontend.


### 2 · Una selezione non è una concessione


Il [tipo di contesto attuale](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-context-reference.ts) distingue un riferimento principale e fino a quattro di supporto per impostazione iniziale. Per “Analizza Mondo” proporrei un riferimento a un ambito risolto e verificato dal servizio. Evitare sia il taglio silenzioso dopo cinque elementi sia il passaggio indiscriminato di tutti i record.


### 3 · Riprendi e Da verificare hanno precedenti utili


Le [primitive frontend](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-work-primitives.ts) distinguono continuità, attenzione, confronto e traiettoria. N01 e N02 dello Studio 10.1 possono partire da queste semantiche. Verificare cosa manca per offrire un vero comando di ripresa e una lista di anomalie risolvibili. La [proiezione](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/world-focus/model/world-focus-continuity.ts) esistente va valutata come lettura.


### 4 · I produttori hanno già un contratto di raccordo


[K15](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/architecture/personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md) descrive produttori futuri per nove classi. Le [istruzioni di completamento AI](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/workstreams/44-implementation-plan/chiusura-ai-conoscenza.md) tengono separata la loro simulazione dalla disponibilità degli strumenti reali. Lo Studio 11 specifica la composizione che li consuma, lasciando intatte le regole del proprietario.


> Il [contratto di piattaforma](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/frontend/home/world-focus-platform-contract.md) distingue elementi stabili, adattivi ed effimeri. La chat non può sostituire o riordinare implicitamente una composizione scelta dalla persona.


## 03 · Modello logico — Una fonte, tre rappresentazioni


![Responsabilità e riferimenti](schema11.jpg)


### Come leggere il disegno


Le linee continue indicano appartenenza alla composizione. Quelle tratteggiate indicano riferimenti alla stessa fonte. La vista del valore, la curva e il confronto possono avere periodi diversi. La correzione è indirizzata alla registrazione indicata dal produttore.

|Azione|Identità conservata|Identità nuova|
|---|---|---|
|Mostra anche in Corsa|Fonte e osservazioni.|Vista, posizione e impostazioni locali.|
|Sposta la curva|ID della vista e fonte.|Destinazione aggiornata, con nuova revisione della composizione.|
|Crea da modello|Definizione di partenza e versione del modello.|Mondo, pagine e viste. Fonti nuove solo dove richieste.|
|Correggi una misura|ID del fatto e del produttore.|Revisione del fatto e derivati ricalcolati.|

> Una vista può dipendere da più fonti, come un confronto. Le dipendenze appartengono alla configurazione della vista. La condivisione di una fonte non sincronizza colori, ordine o filtri.


## 03 · Modello logico — Le entità che servono davvero

|Oggetto|Identità e contenuto|Invariante|
|---|---|---|
|Mondo|worldId, nome, scopo facoltativo, stato, pagina iniziale, revisione.|Il nome è modificabile. L’ID non dipende dal nome, dalla categoria o dal template.|
|Pagina|pageId, worldId, titolo, ordine e configurazione del layout.|Una sola appartenenza. Ogni Mondo pubblicato ha almeno una pagina iniziale valida.|
|Elemento della pagina|viewId, pageId, voce di catalogo, variante, posizione e parametri.|L’elemento può essere operativo, come Contatore, o prevalentemente visivo. Conserva l’ID quando viene spostato.|
|Collegamento|viewId, ruolo, riferimento tipizzato, versione della definizione e regola temporale.|È esplicito per ciascun ingresso di una vista. Non contiene concessioni permanenti.|
|Fonte|Proprietario, riferimento stabile nel suo ambito, soggetto e definizione.|Può esistere senza viste. Il servizio custode resta responsabile di lettura, correzione e ritiro.|
|Record|ID assegnato dal produttore, revisione, tempo, autore e provenienza.|Due rappresentazioni dello stesso fatto mantengono lo stesso riferimento. Il valore non è un identificatore.|
|Modello|templateId, versione, struttura e slot dichiarati.|Nessun riferimento privato o dato reale precompilato in un modello generico.|
|Assegnazione|ID occorrenza, contenuto assegnato, versione, esecuzione e stato.|Spostare un impegno non ricalcola implicitamente il contenuto dal nuovo giorno.|

> Proposta di semplificazione · non introdurre subito una seconda entità globale “istanza di strumento” per ogni elemento. Una definizione riusabile con identità propria si giustifica quando ha storia o configurazione condivisa, come un programma o un criterio.


## 03 · Modello logico — Il catalogo non determina lo schema del database


> Lo Studio 10.1 propone 17 strumenti autonomi, 11 configurazioni e 11 viste. Le altre 15 voci comprendono 10 azioni, 3 comandi Timeline e 2 rinvii. Nel pacchetto ogni ID storico mantiene la propria classificazione proposta.

|Esempio|Cosa si crea|Chi possiede il cambiamento|
|---|---|---|
|04 · Contatore|Una vista operativa con passo e una serie di incrementi scelta o nuova.|Il produttore registra i tocchi. Cambiare da +1 a +10 vale solo per i tocchi successivi.|
|13 · Elementi con stato|Una Raccolta con una Bacheca collegata come prima vista.|La raccolta governa la transizione. Trascinare una scheda in una colonna è una scrittura. Spostare la bacheca sulla pagina è layout.|
|30 · Inventario|Un insieme di beni, flussi pertinenti e riconciliazione.|La rettifica usa il saldo verificato. Una conta da sola non spiega il motivo di una differenza.|
|36 · Da incassare|Vista su crediti, movimenti e attribuzioni fra i due.|Serve qualificare il titolare dell’assegnazione. Un pagamento di 350 € ripartito in 200 e 150 non può coprire altri 100 €.|
|48 · Confronto|Due ingressi o due periodi su una stessa fonte.|L’analisi calcola e conserva riferimenti. Nessun nuovo fatto viene pubblicato dal grafico.|

### Quando aprire un nuovo contratto di dominio


Se una configurazione introduce una nuova identità, un vincolo transazionale o una correzione con conseguenze proprie, il solo riuso visivo non basta. Esempi prioritari sono l’attribuzione degli incassi e la riconciliazione delle scorte.


> [Register v0](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/domain/checkpoints/register-v0-validation.md) è stato respinto come primitiva universale. Il Registro resta un’interazione di prodotto. La scelta di usare [Observation](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/domain/concepts/observation.md) dipende dal significato del fatto e dagli altri titolari disponibili.


## 04 · Ciclo di vita — Creare, entrare, mettere in pausa


### Creazione manuale minima


1. Da Mondi scegliere “Nuovo Mondo”. Nome richiesto, descrizione facoltativa proposta. Creare una bozza con una pagina vuota. Nessuna serie, registrazione o attività reale.


2. Scegliere pagina vuota, modello o collegamento a fonti esistenti. Se si salta il catalogo consentire comunque di salvare un Mondo vuoto.


3. Prima della pubblicazione verificare identità, struttura, permessi, slot e possibili effetti. Il riepilogo separa la composizione dalle intenzioni sulla Timeline.


4. Alla riapertura caricare la pagina scelta e le sole proiezioni autorizzate. Nessuna attesa obbligatoria di una risposta del modello.

|Dimensione|Stati proposti|Effetto|
|---|---|---|
|Revisione|Bozza, in convalida, pubblicata, conflitto.|Una bozza di modifica può convivere con l’ultima versione pubblicata. Scartarla non modifica i dati già registrati.|
|Visibilità|Attivo, archiviato, rimosso.|Archiviare nasconde dalla raccolta attiva e mantiene i legami. Ripristinare rivalida le fonti.|
|Scopo|Continuativo, fino a una data, completato.|Una data raggiunta propone una revisione. Nessun arresto automatico di programmi o cancellazione.|
|Disponibilità|Completa, parziale, momentaneamente non disponibile.|Dipende da ciascuna fonte. Il guasto di una singola lettura non deve svuotare le pagine indipendenti.|

> Una persona può terminare la preparazione alla maratona e continuare a consultare le uscite. Lo stato “completato” non implica che ogni obiettivo sia stato raggiunto.


## 04 · Ciclo di vita — Comandi simili con effetti diversi

|Comando proposto|Copia o spostamento|Cosa rimane invariato|
|---|---|---|
|Mostra anche qui|Nuova vista collegata alla fonte scelta. Copiare soltanto le impostazioni compatibili.|L’originale e il suo layout.|
|Duplica pagina|Nuovi ID di pagina e viste. Ricostruire i rimandi interni con una mappa vecchio → nuovo.|Le fonti esistenti restano condivise, salvo scelta esplicita di nuova struttura vuota.|
|Sposta|Stesso ID di vista. Aggiornare origine e destinazione insieme. Se una revisione cambia, fermare entrambe.|Record, autore e storico. La destinazione non acquisisce diritti aggiuntivi.|
|Crea una copia vuota|Nuovo produttore o contenitore compatibile quando disponibile. Riapplicare schema e preferenze ammesse.|Nessuna registrazione, spunta o esecuzione pregressa.|
|Salva come modello|Esportare struttura e ruoli astratti. Verificare anche titoli e testi liberi che potrebbero contenere dati personali.|I dati, i permessi, la chat e le occorrenze non entrano nel modello.|
|Rimuovi dalla pagina|Eliminare la configurazione locale della vista dopo il controllo delle dipendenze.|Le correzioni già confermate presso il proprietario.|

### Caso limite · spostamento che cambia il significato


Una vista “Totale di questo Mondo” spostata da Corsa a Benessere può cambiare il totale. Prima di procedere chiedere se conservare l’ambito Corsa o adottare Benessere. Un riferimento esplicito a una fonte rimane invece puntato allo stesso oggetto.


> La sincronizzazione di configurazioni grafiche fra pagine è rinviata. Due viste indipendenti sulla stessa fonte coprono il riuso iniziale con effetti comprensibili.


## 04 · Ciclo di vita — Ultima vista e rimozione del Mondo


### M-C06 · prima vedere gli effetti


Il servizio calcola l’impatto autorizzato su pagine, viste, fonti ancora usate, fonti che resterebbero senza viste, bozze, contenuti assegnati e impegni futuri. La conferma è legata a utente, destinazione, revisione e versione delle dipendenze. Non accettare un elenco arbitrario costruito dal client.

|Caso|Comportamento proposto|
|---|---|
|Ultima vista locale|In “Dati esistenti” rendere rintracciabile la fonte senza viste. Funzioni minime per riaprire, ricollegare o richiedere cancellazione al titolare.|
|Ultima vista su dati Timeline|Rimuovere il legame. Le sessioni restano consultabili in Timeline. Non crearne una copia locale per facilitarne il recupero.|
|Ultima pagina|Offrire “Svuota pagina” o “Elimina Mondo”. Se si rimuove la pagina iniziale fra più pagine, assegnare la nuova nello stesso salvataggio.|
|Impegno futuro con contenuto|Fermare la rimozione finché non è chiaro come rendere ancora consultabile il contenuto o come modificarlo tramite Temporal. Offrire l’archiviazione.|
|Fonte non più accessibile|Nessun nome o valore riservato. Se il servizio può provare che la rimozione riguarda solo la presentazione, permettere lo scollegamento cieco. Altrimenti bloccare e consentire nuova verifica.|
|Impatto superato|Mostrare una nuova anteprima. Cambiare anche un altro Mondo può cambiare il numero di fonti rimaste senza viste.|

> Nel modello eseguibile l’assenza di autorizzazione blocca prudenzialmente la rimozione. Lo scollegamento cieco richiede una verifica di sola struttura che il modello non implementa. La cancellazione definitiva dei fatti è fuori dal contratto M-C06.


## 05 · Template e composizione — Da modello a Mondo senza copie accidentali


> Un modello è una ricetta di configurazione versionata. Il grafico e il quadrante che usano la stessa distanza richiamano lo stesso slot. La risoluzione di quello slot avviene una sola volta nella creazione.


### Modello di strumento


“Peso mattutino” propone una misura assoluta, kg e ultima lettura. Se esiste già una serie compatibile e visibile, offrire “Usa questa serie” e “Nuova serie”. Il nome uguale da solo non prova l’identità. Una misura protetta richiede i controlli previsti per soggetto, campo e uso.


### Modello di Mondo


“Preparazione 10 km” descrive pagine, viste, fonti richieste e opzioni. Lo slot distanza alimenta curva e obiettivo. Il programma può essere escluso. Una scelta obbligatoria ancora irrisolta resta in bozza. Una fonte opzionale può essere omessa insieme alla vista dipendente previa anteprima.

|Evento|Esito richiesto|
|---|---|
|Il modello viene aggiornato|Le istanze preesistenti restano sulla configurazione adottata. Un aggiornamento futuro richiede differenze leggibili.|
|Un campo è stato ritirato|Non sostituirlo con una colonna omonima. Chiedere una fonte equivalente verificata o mantenere il segnaposto non operativo.|
|Invio ripetuto|Una sola istanza per operazione nello stesso ambito. Con una nuova intenzione si può creare un altro Mondo identico.|
|Creazione parziale del produttore|Separare la preparazione dalla pubblicazione. Riconciliare la creazione per chiave. Non eliminare una fonte che ha già ricevuto dati.|

> Il modello locale dimostra il riuso di uno slot e la separazione fra due ambienti di prova. Persistenza condivisa, versioni e recupero dopo errori di rete devono ancora essere qualificati.


## 05 · Template e composizione — La lavagna ha due compiti diversi


### Disporre quello che la persona ha scelto


Per una vista persistente salvare identità, ordine di lettura, posizione di riferimento e dimensione logica. L’editor verifica limiti, occupazione, taglia minima e blocchi. Una vista nascosta rimane gestibile dal pannello di modifica. Una fonte vuota conserva un ingresso chiaro per la prima registrazione.


### Adattare lo spazio disponibile


L’apertura di chat, catalogo o analisi produce una proiezione temporanea. La chiusura ripristina la disposizione primaria. Se la persona sposta uno strumento in modalità stretta, accettare soltanto una traduzione univoca oppure proporre un comando relativo, come “Dopo Diario”.

|Passaggio dalla v1|Conversione proposta|Cosa evitare|
|---|---|---|
|Ampiezze 4, 6, 12 su 12|Su 24 diventano 8, 12, 24 come semplice equivalenza di larghezza.|Inventare x, y o altezza quando il dato non li contiene.|
|Ordine e riga del piano calcolato|Conservare il diverso significato di preferenza e risultato del calcolo.|Trattare il piano adattivo dell’ultima apertura come scelta deliberata.|
|Pinned e lead|Preservare priorità e prominenza come metadati.|Trasformarli automaticamente in un blocco geometrico.|
|Tipo sconosciuto o versione futura|Mantenerne il riferimento, aprire la parte compatibile e bloccare salvataggi distruttivi.|Eliminare una vista perché il renderer non è disponibile.|

> Lo Studio 09.1 propone ordine stabile nella proiezione intermedia. Le 24 colonne restano un’opzione tecnica. Il formato di archivio dovrà includere la base di calcolo e la versione dell’algoritmo.


## 06 · Contratti logici — M-C01–06 · Apertura e modifica


> Il catalogo dei contratti dello Studio 10 resta la base. Il file contratti.csv specifica per ogni operazione logica chi la riceve, ciò che deve essere verificato, l’esito e il recupero. Non fissa ancora rotte HTTP.

|ID|Operazione e dato di ingresso|Garanzia verificabile|
|---|---|---|
|M-C01|Elenca o apri con identità autenticata, filtri, cursore ed eventuale destinazione.|Restituire solo contenuto ammesso. Se un link non è più disponibile, nessuna informazione sull’esistenza di dati privati.|
|M-C02|Crea da zero, copia vuota o modello con slot e versione.|La bozza è riprendibile secondo la politica scelta. Nessuna attività implicita. I riferimenti locali non si confondono con ID pubblicati.|
|M-C03|Proponi posizione su revisione, destinazione, taglia e vincoli.|Stessi parametri producono la stessa anteprima. I comandi manuali e assistiti usano il medesimo risolutore.|
|M-C04|Salva il gruppo di cambiamenti con revisione attesa per ogni Mondo coinvolto.|Aggiornare tutte le composizioni locali interessate oppure nessuna. Una ripetizione della medesima operazione non duplica il gruppo.|
|M-C05|Collega una fonte a un ruolo della vista con campo, soggetto e finalità.|Risoluzione tipizzata, verifica di compatibilità e diritti. Nessuna copia delle osservazioni. Nuova verifica all’uso.|
|M-C06|Valuta impatto, poi rimuovi con conferma corrente.|Verificare il perimetro reale al commit. Le rimozioni della composizione non cancellano i dati altrui.|

> Ogni mutazione richiede un’identità dell’operazione nel contesto autorizzato. La visibilità di una ricevuta viene rivalidata anche in caso di ripetizione. La chiave tecnica non sostituisce il permesso.


## 06 · Contratti logici — M-C04 · Una modifica concorrente, passo per passo


### Situazione iniziale


Benessere è alla revisione 12 e Corsa alla 8. La vista V mostra la curva settimanale della fonte P. Dalla pagina Storico voglio spostare V in Preparazione senza copiare la serie. Mentre scelgo la destinazione, un altro dispositivo cambia la pagina Corsa.


1. Il client propone origine e destinazione, ID della vista, ordine richiesto e revisioni 12 e 8. L’identità del soggetto e le autorizzazioni provengono dal contesto verificato.


2. Il servizio riconosce l’operazione, verifica l’accesso a entrambi i Mondi e acquisisce le basi in ordine stabile. La destinazione è passata alla 9. Risponde “Destinazione cambiata” senza togliere V dall’origine.


3. Il client rilegge soltanto ciò che è autorizzato. Conserva la bozza, mostra la nuova posizione possibile e richiede conferma se cambia l’effetto. Il nuovo intento usa una chiave nuova.


4. Su basi 12 e 9, la transazione locale verifica collegamenti e ordine, sposta V, scrive le revisioni 13 e 10 e registra l’esito. La fonte P conserva identità e revisione.


5. Se la risposta si perde, riesaminare la chiave originale prima di creare un’altra operazione. Una risposta tardiva non sposta il focus sulla pagina precedente.


### Quando non basta riprovare


Se V è stata rimossa, il destinatario è archiviato o il campo è stato ritirato, non ricostruire V da dati memorizzati nella chat. L’utente deve scegliere una nuova destinazione o fonte.


> Prove locali P12 e P13 verificano la modifica congiunta e la revisione superata. La prova reale richiederà transazioni PostgreSQL concorrenti, perdita della risposta dopo commit e riapertura da un’altra sessione.


## 07 · Dati e sicurezza — La fonte risponde per uno scopo preciso


### Quattro oggetti separati fin dall’apertura


1. Identità e scopo del Mondo. “Benessere” è il nome scelto dalla persona.


2. Regole di pertinenza e collegamenti. La pagina vuole leggere un andamento del peso.


3. Stato d’interazione. Il punto selezionato è quello di mercoledì.


4. Contesto autorizzato. Il servizio determina quali dati possono essere consultati adesso e quali possono essere usati dalla chat per quella finalità.

|Momento|Controllo proposto|
|---|---|
|Collegamento|Verificare proprietario, soggetto, campo, versione, modalità, unità e scopo. Il nome non stabilisce l’equivalenza.|
|Lettura|Richiedere la porzione minima. Separare tempo, quantità e valutazione. Non leggere il dato se basta conoscere la geometria.|
|Cambio di base|Riconciliare revisioni e dipendenze. Se una misura o un giudizio cambiano durante l’attesa, rivalutare prima di esporre.|
|Ritiro|Bloccare nuove letture, invalidare proiezioni e riepiloghi dipendenti, eliminare valori visibili non più consentiti. Conservare solo i riferimenti ammessi.|
|Rettifica|Rinviare al titolare. Una lettura storica richiede il significato valido allora e un’autorizzazione attuale.|

> Riferimenti · [K13–K22](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/architecture/personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md), [definizioni K23–26](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/architecture/personal-knowledge/46-personal-knowledge-lld/07-schema.md), [letture K46](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md), [confini D1 e D5](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md). Un’autorizzazione locale alla vista di una misura personale non abilita automaticamente profilo, sintesi AI o apprendimento.


## 07 · Dati e sicurezza — Persistenza logica e confini transazionali

|Aggregato proposto|Vincolo minimo|Accesso da verificare|
|---|---|---|
|Mondo e pagine|Identità stabile nell’ambito autorizzato. La pagina iniziale appartiene al Mondo. Ordine univoco dopo commit.|Elenco attivi e archivio per utente, apertura diretta e paginazione coerente.|
|Viste e collegamenti|ID di vista unico, una pagina, ruoli tipizzati e schema versionato. Vietare riferimenti privi di significato.|Lettura per pagina e indice inverso per fonte, necessario al riepilogo di impatto.|
|Bozza e versione pubblicata|Revisione persistente separata dal contatore locale. Conservare base e stato di validazione.|Ripresa dopo interruzione e rilevamento della revisione concorrente.|
|Operazione ed esito|Unicità per ambito, autore e chiave. Legare la chiave al contenuto normalizzato.|Recupero dopo timeout senza esporre una ricevuta non più autorizzata.|
|Assegnazione temporale|Riferimento ad attore, occorrenza, versione e responsabile del contenuto.|Andata e ritorno dall’Inspector. Riconciliazione degli intenti parzialmente riusciti.|

### Cosa deve restare insieme


Composizione, controllo di revisione ed esito locale appartengono alla stessa transazione proposta. Per uno spostamento tra Mondi verificare entrambi i lati. Per una chiamata al proprietario esterno registrare l’intenzione e riconciliare il suo risultato. Nessuna promessa di commit distribuito.


### Cosa richiede ancora il database reale


Confrontare con [Dictionary e regole DB](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/docs/database/README.md) e migrazioni prima di fissare tabelle e indici. Verificare chiavi fra ambiti, cancellazioni a cascata, piani di interrogazione, contesa, limiti, conservazione e aggiornamento progressivo. PostgreSQL è il riferimento del progetto.


> Il modello locale usa strutture Python in memoria. Questa tabella specifica requisiti per il progetto fisico. Non descrive tabelle già installate.


## 08 · Contratto frontend — La pagina deve poter essere interrotta

|Superficie|Stato che deve sopravvivere|Comportamento di ritorno|
|---|---|---|
|U01 · Globale|Ricerca, filtri, vista ed elemento selezionato.|Ripristinare selezione e scorrimento. Se il Mondo è sparito portare il focus al successivo elemento disponibile.|
|U02 · Mondo|ID pagina, vista scelta e posizione.|Un collegamento obsoleto torna alla pagina ammessa più vicina. Non mostrare informazioni su altri utenti.|
|U03 · Modifica|Revisione iniziale, operazioni della bozza, gesto in corso e cronologia locale.|Esc annulla prima il gesto. Chiudendo l’editor distinguere salva, scarta e resta. Una proiezione responsive non sporca la bozza.|
|U04 · Esecuzione|Record, esecuzione, testo grezzo, cursore e stato della richiesta.|“72,” sopravvive al cambio di pannello. Un permesso ritirato interrompe l’operazione e oscura i dati interessati.|
|U05 · Analisi|Ambito, periodo, grana ed evidenza selezionata.|Una rettifica ricalcola solo i derivati interessati. Il ritorno non perde il giorno selezionato.|
|U06 · Chat|Conversazione, riferimenti fissati al messaggio, destinazione e versione della proposta.|Una risposta per Corsa non deve scrivere in Benessere. Offrire il ritorno esplicito.|

### Criteri di prova comuni


Per ogni superficie coprire caricamento, vuoto, pronto, parziale, obsoleto, rifiuto, errore e recupero pertinenti. Tastiera, tocco e lettore di schermo devono consentire la stessa operazione. Verificare testi lunghi, italiano e inglese, zoom e animazione ridotta.


> Riutilizzare [AI Surface](https://github.com/MattiaRubino/dante/blob/ec1285249ec00b5bb4bd8fb86e36c146a3f3c707/apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) dove compatibile. Lo stato di conversazione non equivale alla memoria personale né alla bozza del Mondo. Il comportamento visuale finale richiede prove in Dante.


## 08 · Contratto frontend — Una sola modifica per mano e chat


### Esempio · “Mostra la curva anche in Corsa”


La persona può selezionare la curva e scegliere “Mostra anche qui”, oppure chiedere lo stesso risultato dalla chat. Il comando produce una nuova vista con riferimento alla stessa serie. Identità della richiesta, scopo e autorità vengono verificati indipendentemente dal canale.

|Passo|Manuale|Assistito|
|---|---|---|
|Scelta della fonte|L’utente seleziona la serie dal catalogo interno.|La selezione fissata al messaggio indica la candidata. Se ci sono più serie, chiedere quale.|
|Scelta della pagina|Selezione esplicita di Corsa e Preparazione.|Il riferimento viene risolto a un ID. Un omonimo non viene scelto arbitrariamente.|
|Posizione|Pulsante +, gesto diretto o comando da tastiera.|La proposta indica l’ancora e la taglia. Il motore fornisce la posizione ammissibile.|
|Conferma|Inserimento in bozza con annullamento.|Anteprima con origine, destinazione e conseguenze. Accettare inserisce il gruppo nella stessa bozza.|
|Pubblicazione|Salvataggio con base attesa.|Lo stesso contratto conferma il risultato. L’assistente dichiara solo lo stato ricevuto.|

### Parità e differenze necessarie


La parità riguarda le capacità manuali. Un comando manuale può essere ammesso anche quando il dato non può essere inviato al modello. Se il servizio AI è indisponibile, restano consultazione, modifica manuale e salvataggio entro le autorizzazioni.


> Se cambia la pagina mentre arriva la proposta, verificare la revisione e mostrare le differenze. L’annullamento deve preservare modifiche successive indipendenti. Se toccano lo stesso elemento, serve una scelta prima di rimuoverlo.


## 09 · Tre casi di prova — Peso · Un originale e più punti di accesso


> Una persona vuole vedere il peso di oggi in Benessere, l’andamento in Preparazione e confrontare mesi diversi senza inserire due volte la misura.


### Dal primo uso al recupero


1. Da Benessere seleziona Misura, nome Peso, unità kg. Il comando crea o seleziona una serie compatibile. Quando esiste una serie omonima, mostra periodo, unità e origine consentiti. Lascia scegliere se iniziarne una distinta.


2. Aggiunge Andamento nella pagina Storico. L’editor propone la serie già selezionata. Cambiare il periodo del grafico non modifica la frequenza delle rilevazioni.


3. In Preparazione sceglie Dati esistenti → Peso. La vista appena aggiunta ha impostazioni proprie. Una rettifica della misura si riflette in entrambe dopo rilettura.


4. Elimina Benessere. Il riepilogo segnala l’uso in altri contesti autorizzati. Preparazione continua a mostrare l’andamento. Eliminando anche questa vista rimane il percorso di recupero.


### La domanda scomoda


Se la persona voleva cancellare ogni traccia del peso, “Elimina Mondo” sarebbe un nome ambiguo. Prima della conferma mostrare “Le misure resteranno disponibili in Dati esistenti”. Offrire un collegamento separato a Gestisci dati, aperto nel contesto della fonte.


> Prove P01–P16. Il modello simula i riferimenti e la rimozione del contenitore finale. Restano da verificare la ricerca con nomi uguali, il testo di conferma e il diritto di cancellazione presso il produttore.


## 09 · Tre casi di prova — Corsa · Quale distanza sto sommando?


> In Corsa vedo tre sessioni. In Salute vedo solo la prima. Se chiedo il totale nel perimetro combinato, la prima sessione deve contribuire una volta sola.

|Sessione|Corsa|Salute|Contributo al totale|
|---|---|---|---|
|1|5 km|5 km|5 km|
|2|6 km|Assente|6 km|
|3|7,5 km|Assente|7,5 km|
|Totale|18,5 km|5 km|18,5 km · 74% di 25|

### Una correzione cambia anche l’analisi


La sessione 2 viene rettificata a 6,5 km. Il totale sale a 19 km, pari al 76% di 25. Nella stessa finestra temporale il progresso aumenta di 2 punti percentuali. La seconda vista continua a riportare soltanto 5 km.


Se la sessione 1 ha due distanze discordanti, chiedere la versione corrente al titolare. Finché il conflitto resta aperto, sospendere quel totale e indicare il problema. Due sessioni diverse di 5 km devono invece valere 10.


### Quando mancano le chiavi


Il modello usa produttore, soggetto e ID del fatto per una sola metrica. Il contratto reale deve verificare l’ambito di unicità degli ID, il campo e l’unità. Una corsa registrata da orologio e Timeline con chiavi diverse resta un possibile duplicato finché manca una corrispondenza affidabile.


> C01–C09 verificano aggregazione locale, correzione, ritento, conflitto, revoca e dato assente. Obiettivo e intervallo sono fissati nell’esempio. Lo Studio 14 dovrà definire finestre, copertura e denominatori dinamici.


## 09 · Tre casi di prova — Alimentazione · La cena resta quella di ieri


> Un piano di due settimane propone colazione, pranzo e cena. Quarantadue assegnazioni logiche possono corrispondere a serie e relative eccezioni. Il numero di oggetti da creare in Timeline è una decisione distinta.

|Azione|Effetto ammesso|Ciò che va preservato|
|---|---|---|
|Creo la struttura|Il programma mostra 14 giorni × 3 pasti.|Nessuna registrazione di consumo, nessuna generazione implicita.|
|Sposto un pasto|La stessa occorrenza cambia giorno. Il giorno di arrivo contiene quattro pasti.|Il pasto già presente e l’identità di quello spostato.|
|Registro una variante|Giorno 2, pranzo previsto 80 g, effettivo 75 g.|Il valore pianificato e quello consumato restano distinguibili.|
|Salto un pasto|Giorno 3, pranzo esplicitamente saltato.|Distinzione da un pasto ancora da registrare.|
|Aggiorno la seconda settimana|Nella simulazione i 21 pasti aperti passano alla versione 2 con 90 g.|Le evidenze della prima settimana e la versione del piano originario.|
|Rimuovo il Mondo|Se ci sono dipendenze future, sospendo la rimozione fino a risoluzione.|Nessuna cancellazione automatica delle attività.|

### Limite da mettere alla prova nel progetto di Timeline


Uno spostamento a cavallo della settimana può cambiare la versione applicabile. Nel laboratorio conta il giorno pianificato aggiornato. Per le serie vere occorre decidere quando prevalgono posizione originale, data spostata o variante fissata dalla persona.


> A01–A05. I grammi usano un solo ingrediente dimostrativo. La simulazione non genera serie, prescrizioni o eventi reali. Lo Studio 13 deve includere anche annullamento parziale e rigenerazione.


## 10 · Verifica — Che cosa dimostrano le trenta prove

|Gruppo|Proprietà controllata in memoria|Passaggio successivo|
|---|---|---|
|P01–06|Indipendenza dei modelli, duplicazione e recupero dei dati autorizzati.|Prova con due account, nomi uguali e cache ripristinata.|
|P07–09|Una nuova dipendenza o una rettifica invalida il riepilogo. Archivio in sola lettura.|Due transazioni reali modificano i collegamenti durante la conferma.|
|P10–14|Pagina iniziale valida, spostamento indivisibile, conflitto e unicità delle viste.|Errore tra le due scritture, rollback e verifica dopo riavvio.|
|P15–16|Revoca tardiva e soggetto incompatibile.|Revoca durante esportazione, analisi e consegna alla chat.|
|C01–04|Unicità della sessione, correzione e ripetizione del comando.|Verificare il perimetro delle chiavi con il servizio titolare.|
|C05–09|Totale protetto, letture discordanti, provenienza, assenza e unità.|Ritardi, unità convertibili, cambio fuso e confini di settimana.|
|A01–05|Assegnazioni, eccezioni e dipendenze future.|Esecuzione su serie vere con modifica singola e successive.|

### Come riprodurre


Estrarre il pacchetto ed eseguire python -B prove.py nella cartella che contiene modello.py. Ogni prova è associata alla sua ipotesi in prove.csv. Il file esito.txt riporta il risultato della sessione locale.


> 30 prove superate su 30. Le prove sono esempi deterministici con dati artificiali. Non misurano prestazioni, accessibilità, sicurezza di produzione o compatibilità del codice attuale. Le simulazioni di concorrenza eseguono modifiche in sequenza.


## 10 · Verifica — Quali errori bloccherebbero il rilascio

|Priorità|Prova nell’applicazione reale|Criterio per procedere|
|---|---|---|
|Bloccante|Salvo una composizione con due Mondi. Il database interrompe la seconda scrittura.|Dopo riapertura entrambi mostrano il prima o il dopo. Nessuno stato intermedio.|
|Bloccante|Revoco una fonte mentre una risposta è in viaggio. Torno indietro nel browser.|Valori, titoli riservati, riepiloghi e suggerimenti della fonte sono inaccessibili.|
|Bloccante|Un comando è già riuscito ma la risposta si perde.|La stessa chiave ritrova l’esito consentito. Nessuna osservazione o attività doppia.|
|Bloccante|Elimino l’ultima vista con dati e una pianificazione futura.|Recupero verificabile delle fonti autorizzate e decisione esplicita sul futuro.|
|Alta|Apro chat e catalogo, sposto uno strumento e chiudo i pannelli.|Scelta preservata, nessuna sovrapposizione, ordine da tastiera coerente e focus recuperato.|
|Alta|Riapro una vecchia composizione importata e la modifico.|Confronto automatico prima e dopo, ripristino dimostrato e nessuna perdita silenziosa.|

### Misure prima della grafica definitiva


Registrare il tempo per aprire un Mondo, aggiungere una vista, correggere una misura e riprendere una bozza. Separare tempi rete, calcolo e rendering. Provare anche molte pagine e il catalogo intero. Fissare i limiti dopo una misura ripetibile sulla versione di riferimento di Dante.


> Se il recupero dei dati fallisce, sospendere le operazioni di rimozione. Se l’anteprima diverge dal salvataggio, mantenere la bozza e sospendere l’applicazione automatica. Un errore di chat lascia operativo il percorso manuale.


## 11 · Decisioni e seguito — Sei decisioni da tenere esplicite


> Proposte per la revisione di prodotto. La loro presenza in questo studio o nel modello di prova non equivale ad approvazione.

|ID|Scelta consigliata|Conseguenza da accettare|
|---|---|---|
|M-D01|Una fonte conserva l’originale. Mostra anche qui aggiunge una vista. Copia indipendente richiede una scelta espressa.|Correggere un originale cambia tutte le viste autorizzate. La UI deve renderlo riconoscibile.|
|M-D02|Dopo l’ultima vista recuperare la serie da Dati esistenti, anche durante la creazione di un nuovo Mondo.|Serve un percorso visibile per cancellare davvero gli originali, con regole proprie del titolare.|
|M-D03|Salvare il Mondo e confermare la pianificazione sono azioni distinguibili.|Il Mondo può risultare salvato con pianificazione ancora da attivare.|
|M-D04|Per ogni assegnazione temporale individuare un solo responsabile e ammettere più contributi.|Due strumenti non possono riscrivere autonomamente la stessa assegnazione.|
|M-D05|La chat propone modifiche che entrano in bozza come gruppo annullabile.|Occorre gestire dipendenze con modifiche manuali successive.|
|M-D06|Mantenere una disposizione primaria. Usare proiezioni temporanee quando cambia lo spazio.|Una disposizione distinta per ogni taglia richiederebbe una funzione dedicata.|

### Il primo bivio


Decidere insieme M-D01 e M-D02. Suggerisco che i dati senza viste rimangano recuperabili nella scelta delle fonti. Un filtro “Senza viste” li rende visibili senza aprire un nuovo centro dati in Dante. Le fonti esterne seguono comunque le proprie regole di disponibilità.


> La conferma di rimozione dovrebbe mostrare separatamente ciò che scompare, ciò che resta disponibile e ciò che richiede un’altra azione. Non mostrare dettagli su collegamenti ai quali la persona non ha accesso.


## 11 · Decisioni e seguito — Dove prosegue la fase 1

|Studio|Contratti da approfondire|Criterio di uscita|
|---|---|---|
|11 · Fondamenta|M-C01–06 · Composizione, fonti, editor e impatto.|Confronto sulle scelte M-D01 e M-D02. Identificare i titolari reali dei primi dati prima di abilitare scritture.|
|12 · Informazioni personali|M-C07–08 · Osservazioni, tipi, unità, soggetti, correzione, provenienza e riuso.|La stessa misura può essere registrata e corretta dai canali autorizzati senza duplicazione. Gestire anche revoca e dati storici.|
|13 · Timeline|M-C09–11 · Collegamenti, assegnazioni, occorrenze ed eccezioni.|Simulare i 42 pasti con errore intermedio, modifica della serie, mantenimento dello storico e ripresa.|
|14 · Analisi|M-C12–13 · Strumento, selezione, pagina e Mondo.|Ogni risultato indica base, periodo, copertura e trattamento dei duplicati. Nessun doppio conteggio fra pagine.|
|15 · AI|M-C14–16 · Proposta, applicazione e riepilogo.|Ripetere lo stesso compito manualmente e via proposta, con confronto degli effetti e revoca prima della consegna.|

### Revisione trasversale prima di procedere


Riconciliare le revisioni dei due branch, ricontrollare i confini con chat e memoria e legare ogni regola a un contratto, uno stato dell’interfaccia e una prova. Le 54 voci rimangono nel perimetro di controllo. Il dettaglio di ciascuno strumento segue nei verticali.


> Consegna di progettazione. La fase 1 rimane aperta. Il prototipo grafico isolato, l’implementazione delle fondamenta, i verticali e le integrazioni applicative seguono in momenti distinti.
