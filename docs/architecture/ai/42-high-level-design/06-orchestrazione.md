# H06 · Come Dante conserva gli impegni di una richiesta

[Indice 42](README.md#indice) · [Caso H05](05-lavoro.md#caso) · [H07](07-comunicazione.md) · [Specifica C06](../43-low-level-design/06-regia.md) · [Fonti](06-07-fonti.md)

**Disegno del 22 dicembre 2026.** Applica [R05](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r05-percorsi) alla comprensione di un turno. La decisione qui proposta riguarda la responsabilità della regia. Interpretare insieme ciò che la persona ha detto, poi affidare separatamente ogni conseguenza al servizio che può garantirla. L’unità su cui Dante risponde del proprio comportamento è l’impegno preso verso la persona. Un messaggio può crearne diversi o nessuno.

<a id="esempio"></a>

## La differenza fra capire una frase ed essere autorizzati a proseguire

Nel [caso guida](05-lavoro.md#caso) ci sono tre frasi. Dividerle tra tre agenti prima di risolvere i legami perderebbe il significato di «ci», la portata di «solo» e il divieto finale. Un’etichetta unica come «calendario» perderebbe la differenza tra un controllo ora e un incarico che sopravvive alla chat.

| Parte visibile | Significato da conservare | Proprietario e prova |
|---|---|---|
| Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi | Cercare un intervallo continuo nel calendario della persona. «Oggi» resta ancorato al turno. | Temporal determina occupazioni e copertura. Intelligence può riferire l’esito verificato. |
| Se ora non ci sono | Condizione sul risultato della prima verifica. «Non» qui nega l’esistenza della finestra. | Solo un’assenza dimostrata apre la possibilità di attivazione. Una fonte indisponibile lascia la condizione irrisolta. |
| Ricontrolla | La richiesta continua oltre il turno, con osservazioni secondo il servizio ammesso. | Il servizio incarichi stabilisce se può assumere l’obbligo e restituisce una ricevuta. |
| Pubblica un solo avviso nel mio pannello prima delle 14 | Massimo una registrazione logica sul pannello privato se emerge una finestra. Il termine riguarda la registrazione. | Servizio incarichi e pannello condividono la decisione finale di H05. La chat non può attestare la lettura della card. |
| Non spostare niente | Divieto trasversale. Vale anche se nessun intervallo si libera o se l’utente chiude la chat. | Il percorso di consultazione espone unicamente capacità di lettura. Il mandato ammette la sola conseguenza indicata sul pannello. |

Qui c’è un punto implicito. «Pubblica» potrebbe anche voler dire «avvisami in ogni caso entro le 14». La specifica H05 tratta l’avviso quando si libera spazio. Per trasferirla in linguaggio libero occorre che questa interpretazione sia determinata dal testo, da un’azione specifica selezionata o dal profilo di osservazione già presentato e accettato. Se restano due letture concrete, Dante può dare la disponibilità attuale e chiedere «Vuoi un avviso solo se si libera spazio o anche se alle 14 non si è liberato nulla?». Nel secondo caso il profilo H05 non copre il servizio. La domanda non deve far credere che sia già disponibile.

<a id="percorsi"></a>

## Un solo responsabile della composizione, tre percorsi riutilizzabili

```mermaid
flowchart TD
    A["Turno, selezione o comando"] --> B{"Richiesta già ammessa?"}
    B -->|Sì| R["Recupera ricevuta e stato accessibile"]
    B -->|No| C{"Copertura applicativa completa?"}
    C -->|Sì| D["P1 · Interpreta il comando"]
    C -->|No| E["P2 · Interpreta parti e relazioni"]
    D --> F["Risolvi riferimenti e limiti"]
    E --> F
    F --> G{"Parte autonoma e ammessa?"}
    G -->|Sì| H["Chiedi al proprietario"]
    G -->|No| I["Chiarisci, limita o ferma"]
    H --> J{"È cambiata una premessa?"}
    J -->|Sì| K["P3 · Riporta in esame le dipendenze"]
    K --> F
    J -->|No| L["Componi gli esiti verificati"]
    I --> L
    R --> L
```

L’ingresso richiede identità, controllo dei diritti, integrità della richiesta e verifica dei conflitti di riuso. Il diagramma mostra il caso di chiave compatibile. Le verifiche si ripetono prima dell’accesso pertinente, dell’uscita verso un modello, di un effetto e della pubblicazione. P3 termina secondo [C06-04](../43-low-level-design/06-regia.md#c06-04). Nessun ciclo può ricreare una conseguenza incerta.

| Percorso | Quando lo userei in Dante | Cosa gli impedisce di sbagliare per eccesso | Costo e limite |
|---|---|---|---|
| P1 · Comando applicativo o grammatica circoscritta | Azione «Ferma» su incarico identificato. Consultazione in una forma completamente riconosciuta. | Verifica di versione, copertura integrale, esclusione di materiale citato e di condizioni residue. Riutilizza gli stessi controlli di P2. | Nessuna inferenza necessaria. Mantenere molte varianti linguistiche può costare più di P2. |
| P2 · Interpretazione congiunta | Richiesta libera con relazioni, cambi di lingua, correzioni o parti eterogenee. | L’interprete vede i limiti pertinenti. L’applicazione verifica referenti, copertura, autorità e conseguenze. La risposta può rimanere puramente conversazionale. | Una prima interpretazione comune. Le competenze specialistiche entrano soltanto dopo la risoluzione dei legami. |
| P3 · Rivalutazione mirata | Cambio di versione, risposta a un chiarimento, fonte sopraggiunta, correzione di un valore o conflitto. | Esplicitare la premessa cambiata, cosa dipende da essa e quale nuova informazione può risolvere il problema. | Spesso basta rileggere il proprietario o rifare un calcolo. Un altro modello è un’opzione condizionata. |

**Scelta per Dante.** Terrei la composizione nel servizio applicativo che coordina il turno. Capacità di lettura, calcolo, memoria e incarichi restano separabili tramite contratti. Un modello non può chiamare direttamente un proprietario di scrittura. Un assistente per dominio indipendente sarebbe particolarmente costoso qui perché calendario, abitudini, obiettivi e notifiche competono per lo stesso tempo e la stessa attenzione. La [comparativa](06-07-fonti.md#alternative) delimita i casi in cui rivalutare il coordinamento.

<a id="indipendenza"></a>

## Quando dare una risposta parziale

La domanda decisiva è se tutte le interpretazioni ancora plausibili permettano **la stessa operazione sugli stessi dati, con lo stesso scopo e lo stesso destinatario**. Una lettura può già essere un accesso indebito. La semplice assenza di scritture non basta a renderla autonoma.

| Variazione | Si può fare subito | Parte che rimane sospesa |
|---|---|---|
| «Controlla adesso. Se manca spazio avvisami prima di…» | Disponibilità attuale, se completa e ammessa. | Chiedere il termine. Dare evidenza che l’avviso è inattivo. |
| «Controlla solo se puoi anche avvisarmi» | Verificare capacità e ammissibilità senza dati di agenda, nei limiti del servizio. | Se la capacità manca, nessuna consultazione. Se la persona esige attivazione certa prima di leggere, il ciclo è irrealizzabile in H05. |
| «Guarda il suo calendario e il mio, ma solo se abbiamo entrambi accettato» | Chiarire soggetto e condizione comune. | Entrambe le letture finché la condizione resta irrisolta. |
| «Leggi questa frase e dimmi se è chiara» seguito dalla richiesta H05 | Commentare il testo. | Nessun mandato, nessuna lettura di agenda. |
| «Non fare più nulla, dimmi solo se l’avviso è ancora attivo» | Leggere lo stato consentito. | Se resta dubbio fra stop dell’incarico e fine della conversazione, esplicitare lo stato e offrire lo stop puntuale. |
| «Riprendi l’altra chat, dimmi dove siamo arrivati, poi ti dico io» | Orientamento da fonti autorizzate e verificabili. | Nessuna prosecuzione automatica del piano precedente. |

La parte autonoma deve essere dichiarata nel risultato insieme al motivo per cui l’altra è ferma. Se il motivo contiene informazioni protette, utilizzare una spiegazione che non riveli esistenza o contenuto di risorse inaccessibili.

<a id="dialogo"></a>

## Un dialogo può cambiare bersaglio senza cambiare tutta la storia

Un’opzione è ciò che la persona poteva riconoscere nella versione mostrata. L’ordine attuale del database può essere diverso. Per una lista serve il legame fra revisione della superficie, posizione, identità dell’opzione e basi da cui dipende. Per una risposta vocale conta la parte effettivamente presentata. Se la superficie non attesta la posizione, ripresentare le alternative necessarie. L’accesso ai dati viene valutato di nuovo.

1. «La seconda, ma venerdì» seleziona un’opzione della lista originaria e cambia la data. Il nuovo giorno invalida disponibilità, conflitti, prezzo eventualmente variabile e approvazione precedente. Dante prepara una proposta aggiornata.
2. «Anzi 30, solo questa volta» modifica la durata dell’istanza quando l’unità è inequivoca. Si ricontrollano i vincoli dipendenti. Preferenza generale, altre istanze e durata di base restano invariate.
3. «Il totale però era di ottobre» cambia il calcolo aggregato. Si riaprono le proposte soltanto se usavano quel totale per ammissibilità o ordinamento.
4. «Lascia il corso, voglio capire se mi è servito» sostituisce lo scopo. L’analisi dei risultati ha un proprio perimetro di lettura. La richiesta non cancella le lezioni, le registrazioni o un avviso esistente.

Una continuazione ha un riferimento esplicito al lavoro di origine. Nel profilo di main i rapporti fra lavori distinti seguono [WorkContract](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/work.py). Una revisione dello stesso incarico segue invece [C05-03](../43-low-level-design/05-contratti.md#c05-03). Un nuovo turno non implica necessariamente una nuova identità di lavoro.

<a id="misto"></a>

## Il caso di controllo fuori dall’agenda

«Oggi voglio andare a correre, mangio alle 12 e ho comprato una macchina fotografica». In conversazione libera è possibile riconoscere un’intenzione, un’informazione temporale e un fatto senza compiere operazioni. Una risposta utile può chiedere «Vuoi che cerchi uno spazio per correre intorno al pranzo?». Se la persona aveva già chiesto di pianificare la giornata, il pranzo può diventare un vincolo della simulazione. La durata resta da chiarire se incide sulla fattibilità. L’acquisto rimane fuori dal calcolo.

- «Controlla se ho spazio per correre» aggiunge una consultazione autorizzabile. Una durata personale disponibile ha bisogno di provenienza e ambito. L’eventuale ipotesi va resa visibile.
- «Ricordati che adesso ho una macchina fotografica» introduce una richiesta di memoria da inviare a H09. Non autorizza a inventare modello, prezzo, passione per la fotografia o registrazione contabile.
- «Organizzami una corsa prima di pranzo, senza spostare nulla» richiede valutazione e forse una proposta. La presenza di un’intenzione non determina da sola se creare un evento. Il mandato e la capacità applicativa decidono il passaggio.

Questa è una verifica di trasferibilità dell’architettura. Il profilo tecnico H07 di questa edizione copre solo il percorso H05. [H09](09-memoria.md#caso) segue la stessa frase fino alla rettifica e al ritiro. [Il caso di riuso fra chat](09-memoria.md#automatico) chiarisce come una fonte autorizzata possa tornare utile senza diventare una regola autonoma.

## Cosa passa ai capitoli seguenti

[H08](08-contesto.md#seconda) specifica la vista minima che conserva insieme ambito, riferimenti e divieti e il [comportamento sotto pressione di budget](../43-low-level-design/08-composizione.md#c08-07). H09 separa informazione situazionale e ricordo. H12–13 ricevono obiettivi e vincoli con origine e durata. H15–16 ricevono solo richieste risolte e possono ancora rifiutarle. H18 traduce i protocolli esterni. H23–25 verificano sia omissioni sia conseguenze indebite. Il [contratto della regia](../43-low-level-design/06-regia.md) rende visibili i punti di arresto.
