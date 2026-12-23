# H09 · Consolidamento, transazioni e riuso delle prove

[Ammissione](09-ammissione.md) · [Regole](09-regole.md) · [Revoche](09-controllo.md) · [Accettazione](09-accettazione.md)

Il ciclo di vita della memoria comprende operazioni immediate e lavoro differibile. L’obiettivo è consentire acquisizione progressiva, correzioni tempestive e ricostruzione delle proiezioni senza creare una seconda fonte della realtà personale.

<a id="c09-09"></a>

## C09-09 · Identità e indipendenza delle prove

Per ogni famiglia definire una chiave di significato tipizzata e una base di evidenza. Un’asserzione descrive una proprietà, un episodio o una relazione delimitata. Lo stesso soggetto può avere due fotocamere, due corsi chiamati Inglese e più finestre di disponibilità. Un’unica chiave titolare più testo normalizzato perderebbe queste differenze. L’unificazione incerta rimane una proposta, mai una fusione irreversibile.

| Dimensione | Cosa confrontare | Conseguenza |
|---|---|---|
| Identità della fonte | Proprietario, origine, elemento, versione, porzione, modalità ed eventuale copia importata. | Riconoscere il ritentativo di elaborazione e distinguere una rettifica della fonte. |
| Identità dell’episodio | Fatto, soggetto, oggetto, momento o intervallo, riferimento indipendente ove esiste. | Due descrizioni dello stesso evento non valgono due eventi. Due acquisti distinti non vanno fusi perché la descrizione coincide. |
| Significato | Famiglia, soggetto, bersaglio, dimensione, valore normalizzato, forza, condizione e intervallo. | Confrontare equivalenza, estensione, eccezione o incompatibilità. Due famiglie non comparabili restano separate. |
| Discendenza | Origini materiali, relazioni di copia, trasformazioni, versioni e dipendenze condivise. | Una sintesi di una sintesi non genera nuova conferma. |
| Controllo | Ambito del ritiro per fonte, uso, famiglia o inferenza con relativo limite temporale. | La ripubblicazione da un altro modello o indice non supera il controllo. |

**Citazioni esplicite nella chat.** Risalire da ogni estratto alla risposta citata sullo stesso ramo, anche oltre la finestra recente. Ogni collegamento richiede un turno completato anteriore e il passaggio letterale. Un collegamento mancante, incompatibile o oltre il limite di verifica impedisce di usare la catena. Le fonti aggiuntive necessarie al controllo non entrano per questo nel testo inviato al modello. Rivalidare le versioni di tutte le dipendenze selezionate prima dell’invio e della consegna. L’indicizzazione di una risposta o di un suo riassunto lascia invariato il numero delle dichiarazioni personali.

### Regole di consolidamento

1. Ricavare i dati dalle fonti permesse e distinguere affermazioni dirette, ipotesi e materiale riportato. Limitare la ricerca ai candidati compatibili per identità, periodo e scopo.
2. Verificare prima gli identificatori stabili. Somiglianza fra testi, vicinanza vettoriale o relazione suggerita da un modello servono a trovare candidati. Non risolvono autonomamente l’identità della persona o della cosa.
3. Separare le revisioni della stessa origine dagli eventi distinti. Una correzione di una registrazione sostituisce la precedente ai fini del calcolo corrente. Se una fonte è un’aggregazione della prima, usarla come rappresentazione alternativa.
4. Calcolare quali radici informative sono comuni. Se una conclusione deriva da A e B e un’altra da B e C, il supporto combinato non è quattro osservazioni. A, B e C sono al massimo tre radici distinte. Stabilire inoltre se rappresentino davvero fatti indipendenti.
5. Confrontare significato e periodo. Stesso valore e stessa origine producono un riuso idempotente. Stesso valore con prova indipendente può rafforzare la base ammessa. Una nuova versione può sostituire, limitare nel tempo, rettificare o contraddire. Le conclusioni incompatibili conservano provenienze separate fino a riconciliazione.
6. Controllare i divieti e i rifiuti prima dell’ammissione e di nuovo al momento della scrittura. Verificare se il risultato è utile senza essere persistito. Favorire il ricalcolo dagli originali.
7. Collegare ogni derivato sopravvissuto alle sue dipendenze e predisporre controllo, riesame, scadenza e invalidazione. Se manca un percorso affidabile di ritiro, non attivare quel derivato.

**Esempio.** Una corsa registrata da Dante, il suo duplicato sincronizzato, una descrizione in chat e il riassunto settimanale possono riferirsi a un solo episodio. Se la persona dice «la corsa era di 25, non 40 minuti», conservare il contrasto fra dichiarazione e dato registrato. «Correggi la registrazione» richiede un comando Temporal distinto. In assenza di tale comando il riepilogo può segnalare la discrepanza. Non sommare 25 e 40, né aggiornare l’attività con un’operazione sulla memoria.

### Basi estese

Per mille registrazioni usare, quando sufficiente, un riferimento ricostruibile alla popolazione. Conservare proprietario, perimetro di soggetti, predicato e versione, intervallo, esclusioni, regola di conteggio, copertura, riferimento alla revisione coerente, generazione dei controlli e metodo. Il proprietario deve rilevare inserimenti, rimozioni e correzioni che cambiano la popolazione. Una lista di ID precedenti non rileva da sola una nuova registrazione. Un contatore tecnico o un’impronta non diventano MaterialStateRef. Se la base non è riproducibile, limitare il risultato all’osservazione o ricalcolarlo.

<a id="c09-10"></a>

## C09-10 · Scritture, ripetizioni e concorrenza

Ogni scrittura deve avere un proprietario, un’identità logica stabile e una condizione di applicazione verificabile. Il coordinatore non usa un contratto di lettura per modificare una regola. Gli esiti proposti per l’interfaccia sono APPLIED, UNCHANGED, REJECTED, NEEDS_INPUT, REVISION_CONFLICT, OUTCOME_UNKNOWN e, per la sola accettazione di lavoro differito autorizzato, QUEUED. Un riscontro di coda non equivale al salvataggio del ricordo.

| Comando logico | Precondizioni rilevanti | Esito controllabile |
|---|---|---|
| apply_rule_change | Bersaglio esatto, operazioni C09-06, livello, mandato, stato dei controlli, revisioni attese. | Nuova revisione verificata o assenza di modifica. |
| adopt_proposal | Identità e contenuto della versione presentata, ambito, validità, origine della decisione e conseguenze mostrate. | Un’unica adozione. La proposta precedente cessa di operare come autorità autonoma. |
| record_control | Soggetto, famiglia o fonte interessata, azione, durata, usi colpiti e controllo sui poteri dell’attore. | Nuovo confine efficace per invii, letture e usi successivi. |
| evaluate_candidate | Fonte e revisione disponibili, politica attuale, scopo di elaborazione, versione dell’estrattore. | Nessun cambiamento autonomo del dominio. Risultato temporaneo o proposta successiva autorizzabile. |
| publish_projection | Base ricostruibile e attuale, generazione autorizzata, controlli immutati, sopravvivenza giustificata. | Proiezione utilizzabile tramite verifiche correnti oppure risultato scartato. |
| reconcile_projection | Perimetro di verifica, generazione attesa, stato corrente del proprietario. | Copia allineata, esclusa o segnalata per riparazione. Nessuna riabilitazione implicita. |

### T1 · Mutazione esplicita sul proprietario locale

1. Autenticare e circoscrivere il comando. Cercare una ricevuta accessibile mediante titolare, tipo operazione, richiesta e riferimento stabile della clausola. Un retry non crea una nuova intenzione.
2. Confrontare contenuto normalizzato e riferimenti ammessi. Stessa chiave con significato differente produce conflitto. Stessa operazione confermata restituisce ricevuta e stato attuale separati. Se il valore è stato successivamente cancellato, la ricevuta non ne riespone il contenuto ritirato.
3. Leggere con coerenza adeguata versione dell’oggetto, eventuale stato della proposta e controlli pertinenti. Serializzare le modifiche concorrenti sullo stesso oggetto e sul perimetro delle nuove eccezioni. Per due creazioni concorrenti proteggere anche l’assenza iniziale, ad esempio tramite vincolo di unicità appropriato o revisione del contenitore.
4. Verificare l’effetto con il proprietario. Una modifica atomica di durata e fascia deve riuscire interamente oppure lasciare invariata la regola precedente. Se gli oggetti appartengono a domini senza garanzia comune, non promettere atomicità.
5. Nello stesso confine transazionale applicare cambiamento, revisione, eventuale chiusura della proposta, registrazione minima dell’esito e avviso di invalidazione durevole ove necessario. Non mantenere una transazione aperta durante un’inferenza remota.
6. Dopo commit comporre il riscontro dalla regola e dalla vista applicabile attuali. Se la risposta si perde, interrogare il proprietario con la medesima identità. Un timeout non autorizza una seconda creazione.

### T2 · Consolidamento differito sul server

```mermaid
sequenceDiagram
    participant S as Fonte
    participant Q as Coda
    participant W as Esecutore
    participant P as Proprietario
    S->>Q: Riferimento e revisione ammissibili
    Q->>W: Assegnazione con scadenza
    W->>P: Leggi controlli e generazione
    W->>S: Recupera materiale ancora ammesso
    W->>W: Normalizza e verifica la base
    W->>P: Proponi risultato e precondizioni
    alt Base e facoltà ancora valide
        P->>P: Commit e invalidazioni correlate
        P-->>W: Ricevuta
    else Correzione, pausa o ritiro
        P-->>W: Rifiuta il risultato superato
    end
    W->>Q: Avanzamento riconciliato
```

Per una funzione di arricchimento facoltativa non acquisire prima della decisione di trattamento. Mettere in coda, quando ammesso, un riferimento minimale e una revisione verificabile. Un incarico garantito dopo la chiusura della chat deve seguire [H05](05-esecuzione.md#c05-05) e H16. Non definire una promessa di apprendimento per ogni messaggio. Il riferimento a una fonte ritirata non autorizza a ricrearla dal testo in una coda.

**Identità della lavorazione.** Collegare titolare, famiglia, origine e versione, perimetro, versione del metodo e generazione dei controlli. La sostituzione del metodo può richiedere ricalcolo ma non costituisce una nuova prova indipendente. I retry usano lo stesso riferimento logico. Una nuova generazione esclude i risultati della precedente. Il lavoro costoso avviene fuori dalla breve transazione di pubblicazione.

**Posizione di avanzamento.** Usare l’ordine di acquisizione affidabile del proprietario, con discriminante stabile in caso di parità. Avanzare sul prefisso di elementi conclusi o conservare esplicitamente le lacune. Se l’elemento 42 fallisce e 43 riesce, il semplice avanzamento a 43 non deve perdere 42. Dopo una cancellazione, 42 può diventare escluso con esito terminale senza conservarne il contenuto. Gli elementi fuori ordine e le versioni corrette si confrontano con la versione attuale. Un dato importato oggi che racconta un evento di un anno fa ha due date diverse.

**Guasti.** Se il worker cade dopo il commit prima di aggiornare il cursore, la ricevuta evita una seconda scrittura. Se scade l’assegnazione, il vecchio esecutore non può pubblicare sopra il nuovo. Se il riferimento non è accessibile, distinguere indisponibilità temporanea, ritiro definitivo e autorizzazione negata. Ripetere solo un passo ancora utile e ammesso, entro i limiti di servizio. Una coda bloccata non deve rallentare la ricezione di pause o revoche.

### T3 · Adozione e perdita di autorità del derivato

**Criterio approvato per la proposta di fascia.** Nel profilo Home due ripianificazioni di un’attività esistente sono equivalenti quando la sola differenza è l’inizio nella stessa data. Si controllano durata, altri intervalli, vincoli e tutte le misure del piano, compresi spostamento assoluto e spazio libero residuo. Con un solo spostamento a durata invariata, l’unica altra ora a uguale distanza è quella simmetrica rispetto all’ora di origine. Convalidare di nuovo entrambe sotto il blocco del calendario. La posizione iniziale è deterministica e indipendente dalla conoscenza personale. Restano esclusi simulazioni, spostamenti condizionati, nuove attività, serie e scelte prive di riscontro della pagina.

Per la stessa attività e lo stesso fuso, leggere solo decisioni confermate nei 90 giorni precedenti, dal ramo corrente delle conversazioni disponibili. Il consenso riguarda le nuove scelte. Per ciascuna data dell’attività vale al massimo l’ultima decisione. Servono almeno 6 date, decisioni in almeno 3 settimane civili distinte, unanimità sulla fascia di inizio e almeno una coppia di fasce presentata in entrambi gli ordini. La deduzione resta una proposta. Nessuna esposizione se la fascia è vietata, esiste già una regola di fascia applicabile o i controlli lo impediscono. La proiezione richiede attività, fonte, ricevuta della pagina e piano scelto ancora verificabili. Il rifiuto del gruppo impedisce la raccolta e il rientro dei vecchi esempi.

Al momento di adottare ricostruire sotto blocco e confrontare versione della proposta, nome, identità dell’attività, campo e fascia. Se qualcosa cambia, richiedere una nuova lettura. La conferma aggiorna soltanto la fascia di base e ritira i collegamenti di apprendimento per l’attività. Una successiva eliminazione non ricrea la stessa ipotesi. La scelta «No» chiude la proposta corrente lasciando disponibili le prove ammesse.

Una proposta «sembra che tu preferisca studiare al mattino» può essere adottata come regola esplicita. Mostrare proprietà, oggetto, eventuale durata, sostituzione di una regola esistente e autonomia rispetto alla chat. Una volta confermata la scrittura canonica, la precedente ipotesi non influenza una seconda volta il risultato. Se la pulizia è differita, il controllo in lettura deve già escludere la doppia autorità. Un rifiuto della proposta non implica sempre la negazione del contenuto. «Non ora» chiude o rinvia la proposta, «è sbagliato» apre la rettifica, «non inferirlo più» richiede una disposizione di soppressione.

<a id="c09-11"></a>

## C09-11 · Stati separati e rivalutazione

Non rappresentare tutto con un singolo booleano remembered. Le dimensioni seguenti cambiano indipendentemente. Le etichette sono concettuali e vanno mappate agli oggetti dei rispettivi proprietari.

| Asse | Stati o proprietà | Chi decide |
|---|---|---|
| Provenienza | Dichiarato, osservato, inferito, derivato tecnico. | Verificatore della fonte e discendenza. |
| Fondamento | Supportato per lo scopo, insufficiente, contestato, obsoleto o superato. | Verificatore di dominio o famiglia. |
| Adozione | Non proposta, proposta pendente, adottata, rifiutata, ritirata. | Persona o soggetto autorizzato alla decisione specifica. |
| Applicabilità | Fuori periodo, condizione non risolta, applicabile, sospesa, esclusa. | Risolutore al momento della richiesta. |
| Conservazione | Temporanea, ammessa per durata definita, ritiro in corso, rimossa, residuo tecnico governato. | Proprietario e regole di conservazione. |
| Rappresentazione | Da costruire, utilizzabile, da riallineare, esclusa, eliminata. | Servizio derivato con controllo della base corrente. |

Esempio. Una preferenza adottata è ancora valida per il prossimo mese, ma la persona ha sospeso il riuso e l’indice remoto ha una versione vecchia. La voce può apparire nella gestione privata come sospesa. Nessuna sua versione deve influenzare la risposta ordinaria. La fine della pausa non abilita automaticamente l’indice superato.

### Che cosa riapre una conclusione

- Una dichiarazione successiva può porre fine a un periodo o contestare il significato attribuito all’episodio precedente. Riesaminare il contenuto interessato anche quando la fonte originale esiste ancora.
- Una variazione di scopo, persona, disponibilità, calendario o condizione può cambiare l’applicazione senza cambiare la regola memorizzata.
- Una nuova registrazione indipendente può cambiare il denominatore di una stima. Le prove precedenti rimangono vere e la vecchia stima diventa obsoleta.
- Una migrazione di tassonomia, lingua, modello o normalizzatore deve riallineare anche i controlli di equivalenza e i rifiuti. Non consentire a un nuovo nome di famiglia di azzerare una scelta della persona.

<a id="c09-12"></a>

## C09-12 · Riuso con H08, H10, H11 e H14

Il percorso di recupero parte dal bisogno attuale. Il sistema controlla scopo, soggetto, modalità e visibilità. Costruisce l’universo ammissibile prima della ricerca. Interroga riferimenti diretti e fonti appropriate. Rivalida candidati e controlli alla fonte, risolve la regola applicabile, poi consegna a H08 il frammento minimo, con limiti. Una riscrittura linguistica della query non cambia il soggetto, la data o il perimetro. Il testo generato per cercare non costituisce prova.

| Percorso | Ciò che H09 consegna | Ciò che il destinatario deve ancora decidere |
|---|---|---|
| H08 · Risposta a un fatto | Fonte pertinente e autorizzata se la domanda lo richiede. | Verificare copertura e attualità. Per un semplice orario evitare il profilo. |
| H10 · Ricerca del motivo | Riferimenti, revisione, scopo e limiti di accesso del materiale consultabile. | Trovare il passaggio, conservare eccezioni e dichiarare eventuali lacune. |
| H11 E0 · Dichiarazioni | Valori per dimensione, forza, condizione e scadenza. | Applicarli entro l’ambito consentito, anche senza dati storici. |
| H11 E1 · Stima descrittiva | Popolazione verificabile, registrazioni, periodi, esecuzione, interruzione, lacune e metodo. | Stabilire confrontabilità, quantità utile e incertezza. |
| H11 E2 · Spareggio | Alternative praticabili, porzione offerta, decisione della persona, automatismi e contesto. | Riordinare soltanto opzioni ammissibili equivalenti per i criteri prioritari. Incertezza elevata → ordine neutro. |
| H12–13 · Decisione e pianificazione | Vincoli applicabili, preferenze, spiegazioni e limiti delle stime. | Verificare fattibilità, costo opportunità e conseguenze. Una stima non modifica una serie. |
| H14 · Proattività | Motivo corrente e validità del dato, origine, eventuali limiti di contatto. | Stabilire se, quando e dove intervenire. Ritirare suggerimenti pendenti se la base perde validità. |

**Esempio contro l’autoconferma.** Dante propone per dieci volte le 19 perché è l’unica finestra libera. La persona completa otto attività. E1 può riportare otto completamenti su dieci occasioni solo se il denominatore è davvero documentato. Non ci sono otto scelte indipendenti della sera rispetto al mattino. E2 resta neutro. Se una successiva scelta comprende due opzioni realmente offerte e comparabili, è una nuova evidenza potenziale, ancora insufficiente da sola a trasformarsi in regola dichiarata.

**Esperienza tecnica.** Un connettore che in una certa versione restituisce risultati incompleti può motivare una rilettura se esistono riscontri verificati e un contratto applicabile. Una risposta generata che afferma «questo metodo funziona» non giustifica persistenza tecnica. Dopo un aggiornamento del connettore rivalutare il comportamento. Nessuna memoria tecnica può ampliare i permessi di un componente.

Per il connettore di calendario il riscontro tecnico si ricalcola dalla ricevuta autenticata del servizio. Richiedere esito applicato, identificatore dell’operazione, revisione, connessione, concessione, scopo e profilo correnti. Un cambio di versione, un riscontro contraddittorio o la scadenza della finestra di verifica impediscono il riuso della prova tecnica. La ricevuta storica mantiene il proprio significato.

Una sorgente di suggerimenti che utilizza memoria personale deve indicare la generazione della conoscenza consultata. Il proprietario verifica tale generazione e la pausa prima di leggere la fonte, prima di riutilizzare il risultato e nella transazione di pubblicazione. Le sorgenti indipendenti mantengono le proprie autorizzazioni. Una nuova esecuzione deve ricostruire il materiale da sorgenti ammesse.
