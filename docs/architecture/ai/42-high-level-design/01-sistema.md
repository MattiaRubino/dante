# H01–H04 · Sistema, qualità e confini

[Indice 42](README.md#indice) · [Caso H05](05-lavoro.md) · [Base documentale](fonti.md)

<a id="h01"></a>

## H01 · Obiettivo e perimetro

La [North Star di Dante](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/product/product-identity-and-north-star.md) lega le intenzioni ai risultati realmente perseguibili. Il calendario è una delle fonti. Un’ora libera può essere insufficiente se occorrono spostamenti, una preparazione indivisibile o una risorsa indisponibile. Il compito dell’assistente è ricostruire la domanda, verificare ciò che può e distinguere il risultato trovato dalla decisione che spetta ancora alla persona.

**Unità di progettazione.** Un lavoro ha obiettivo, scopo, soggetti, limiti, fonti necessarie, termine e destinatario. Uno stesso turno può contenere più lavori. Una risposta può concludere una parte e lasciare un’altra in attesa. Ogni parte deve essere spiegabile con lo stato effettivo e la relativa evidenza. Un’ipotesi conserva il proprio grado di incertezza anche se il modello la ripete in tre conversazioni.

| Famiglia di richieste dello [studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#rev-f-casi) | Chi determina il risultato | Cosa deve distinguere la risposta | Capitoli |
|---|---|---|---|
| Ricostruire una conversazione e fermarsi | Cronologia autorizzata, selezione del ramo e verifica delle fonti | Decisioni, ipotesi e parte della storia mancante. Nessuna riattivazione implicita. | H05–10, H20 |
| Leggere un programma e mostrarne l’interpretazione | Lettore della fonte, risoluzione di edizione e relazioni | Alternativa fra turni, prerequisiti, lacune e stato di bozza. | H07–10, H15, H17 |
| Decidere se iniziare | Dominio dei risultati, stime e pianificatore | Beneficio, rinunce, settimane critiche e margine di incertezza. | H11–13 |
| Spostare solo se indispensabile | Pianificatore, verificatore e servizio temporale | Necessità dimostrata con oggetto bloccato, ricerca incompleta o esito ignoto. | H12–17 |
| Segnalare una compatibilità entro un termine | Incarico, fonte temporale e pubblicazione | Impegno attivo, stato osservato, disponibilità al controllo e visione effettiva. | H05, H14–17, H24 |
| Capire se si sta migliorando | Registrazioni e criteri di risultato confrontabili | Lavoro previsto, svolto, risultato e sostenibilità. | H09, H11–13, H23 |

Il perimetro comprende dialogo, interpretazione, contesto, memoria, apprendimento, decisioni, pianificazione, proattività e funzionamento del servizio. Mondi esclusi. La predisposizione di allegati, avatar e profili commerciali conserva i punti d’innesto senza impegnare la prima consegna. L’incarico H05 utilizza esclusivamente dati temporali interni e un pannello privato ipotizzato.

<a id="h02"></a>

## H02 · Requisiti verificabili dell’architettura

I requisiti valgono anche per processi pianificati e per risposte ottenute senza un modello. La colonna finale collega il primo esempio osservabile. Un caso locale copre una parte dell’invariante generale.

| ID | Invariante | Segnale di violazione | Primo riscontro progettato |
|---|---|---|---|
| AI-REQ-01 | Conservare il perimetro di ogni clausola, i divieti e la versione del bersaglio. | Un esempio produce un impegno, una correzione locale riscrive tutta una serie. | [AC05-01 e 02](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-02 | Verificare scopo, titolare, soggetto, attore, destinatario e autorità al confine pertinente. | Un riferimento noto o una vecchia sessione consente una nuova operazione. | [AC05-07 e 13](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-03 | Legare ogni conclusione alla copertura reale delle fonti e alle dipendenze correnti. | Un risultato incompleto è presentato come assenza certa. | [AC05-04 e 05](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-04 | Dichiarare un incarico accettato soltanto quando il server ne può ricostruire obblighi e termine. | Dopo un riavvio il lavoro promesso è perso o duplicato. | [AC05-03, 06 e 11](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-05 | Separare identità dell’effetto, tentativi e riscontro. | Un secondo tentativo genera un’altra conseguenza o una conferma infondata. | [AC05-06, 09 e 12](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-06 | Applicare correzioni, revoche e limiti di riuso alle dipendenze. | Una copia ritirata ritorna tramite un’attività in coda. | [AC05-07 e 08](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-07 | Rispettare il termine utile e il canale ammesso. | Un avviso scaduto o una superficie diversa interrompe la persona. | [AC05-10 e 14](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-08 | Tenere distinta l’azione scelta dalla persona da quella obbligata o automatizzata. | Una scelta di sistema rafforza automaticamente il profilo. | [AC05-15](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-09 | Distinguere possibilità, risultato verificato, conseguenza applicata e informazione presentata. | Un salvataggio nel pannello viene dichiarato letto. | [AC05-09 e 14](../43-low-level-design/05-accettazione.md#casi) |
| AI-REQ-10 | Rispettare ammissione delle risorse e perimetro dei dati anche in caso di ripiego. | Un errore autorizza impropriamente un provider esterno. | [AC05-16](../43-low-level-design/05-accettazione.md#casi) |

**Qualità operativa.** Latenza interattiva dall’ingresso alla prima risposta utile e al completamento, distribuita per capacità e carico. Per i lavori differiti misurare ritardo rispetto al controllo dovuto, lacune di osservazione e pubblicazioni in tempo. Per l’inferenza calcolare costo dell’intero lavoro, inclusi tentativi incerti separati. Per le proposte osservare correzioni, cambi evitabili ed errori per classe, separando omessa utilità da azioni vietate. Una violazione di autorità non si compensa con una buona media. Soglie di servizio e dimensionamento richiedono dati rappresentativi del server. I numeri degli esempi sono requisiti del singolo caso.

<a id="h03"></a>

## H03 · Contesto e distribuzione

```mermaid
flowchart TD
    U["Persona"] --> C["Client Dante"]
    C --> A["API e identità"]
    A --> D["Applicazione modulare"]
    W["Worker sul server"] --> D
    D --> P["PostgreSQL di Dante"]
    P -->|"Lavori dovuti"| W
    D --> G["Gateway dei modelli"]
    D --> I["Adattatori di integrazione"]
    G --> S["Inferenza sul server"]
    G -->|"Se ammesso"| E["Fornitori AI esterni"]
    I -->|"Per operazione"| X["Servizi esterni"]
```

Le frecce indicano uso o passaggio di informazioni. Il worker preleva i lavori dal database. Il disegno non impone un processo per modulo. Il server di produzione mantiene il servizio anche a client chiuso. L’ambiente di sviluppo attuale sul PC è distinto dal dimensionamento operativo. Il client può perdere la connessione dopo un salvataggio riuscito. In tal caso la ricevuta si recupera dal server con la medesima identità.

**Confini da proteggere.** Il client fornisce intenzione e riferimenti, il server deriva il contesto autenticato e verifica l’accesso. Un processo fuori sessione agisce con identità di servizio e mandato corrente per uno scopo definito. In mancanza di un’autorità applicabile l’operazione si ferma. Ogni passaggio a un destinatario esterno, inclusi selettore, valutatore e indicizzatore, richiede una decisione sulla divulgazione. Il modello non può accedere direttamente alle tabelle operative.

<a id="h04"></a>

## H04 · Responsabilità e flusso

La [revisione di convergenza](convergenza.md#struttura) specifica quali responsabilità possono vivere nello stesso processo e quali decisioni richiedono prove distinte. La numerazione dei capitoli non implica altrettanti componenti da installare.

| Componente logico | Decide e restituisce | Confine da preservare |
|---|---|---|
| Canali e dialogo | Stato mostrato, ramo, versione, riferimenti e risposta accessibile. | Una selezione dipende dalle opzioni realmente mostrate. |
| Coordinamento | Parti del lavoro, loro dipendenze, correzioni, limite di esecuzione e stato finale per parte. | P1 solo per copertura completa o parte provatamente indipendente. P2 interpreta le relazioni. P3 riapre dipendenze specifiche. |
| Contesto e ricerca | Esigenze informative, fonti ammesse, risultati e limiti della prova. | Un riferimento diretto può evitare Search. Un indice suggerisce candidati, il proprietario stabilisce validità e copertura. |
| [Memoria](09-memoria.md) e adattamento | Informazioni riusabili, origini, eccezioni, stime e motivi di astensione. | L’uso per rispondere non autorizza da solo un salvataggio. Una stima non è una delega. |
| Criteri e pianificazione | Fattibilità, metodi, alternative, costo dei cambiamenti e garanzie ottenute. | Confrontare prima gli obblighi. Ordinare personalmente solo alternative confrontabili. |
| Servizi di dominio | Stato riconosciuto, invarianti, comandi verificati, transazioni e riscontri. | La Timeline mantiene identità e vincoli di eventi, attività, sessioni e serie. Nessuna seconda agenda AI. |
| Controlli di accesso e conseguenze | Scopo, consenso ove pertinente, facoltà di intervenire, versione della conferma e limiti consumabili. | L’applicazione fa rispettare l’esito vicino alla lettura, al trasferimento, all’effetto e alla pubblicazione. |
| Incarichi e iniziativa | Impegno persistente, verifiche dovute, rilevanza temporale e coordinamento del contatto. | Pannello, riepilogo ed eventuale avatar condividono l’identità dell’occasione. |
| Gateway e risorse | Percorsi ammessi, configurazione, costo, tentativi e fallimenti. | L’abbonamento può incidere sulle risorse. Non attribuisce poteri sul calendario. |
| Verifica e pubblicazione | Evidenza, maturità, destinazione e rappresentazione finale consentita. | Se la rappresentazione cambia, va rivalutata. Un canale perso non consente di sceglierne un altro senza titolo. |
| Diagnosi e qualità | Correlazione minima, regressioni per capacità, esiti ignoti e ritiro di versioni. | Evitare copie integrali di prompt, memorie e calendari nei log. |

### Esempio di richiesta composta

«Dimmi se posso studiare venerdì. Se non c’è spazio, tieni d’occhio il pomeriggio. Non spostare niente». Il coordinamento conserva il divieto anche sul ramo futuro. Se manca la durata, può descrivere le fasce libere qualificate e chiedere la durata per il monitoraggio. Se una fonte è incompleta, non traduce il dubbio in «non c’è spazio». Se la disponibilità è verificabile ma il monitoraggio è disabilitato, la risposta dà l’esito della consultazione e segnala che il controllo futuro è inattivo. I due esiti hanno riscontri diversi.

### Dipendenze e direzione delle chiamate

Il dominio è consumato attraverso servizi pubblici. Non importa DTO dei provider, configurazioni dei modelli o lo stato della chat. Il coordinatore usa interfacce applicative. Gli adattatori traducono contratti esterni verso tali interfacce. Un cambiamento di dominio può rendere dovuta una nuova verifica, ma non scatena direttamente una chiamata AI o una notifica. Si interrompe così anche il ciclo in cui una proposta di Dante viene osservata come una nuova preferenza indipendente.

Il [capitolo successivo](05-lavoro.md) stabilisce precisamente quando un ramo sopravvive alla conversazione.
