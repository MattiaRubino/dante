# H18 · Modelli, strumenti e selezione dei percorsi

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-routing) · [Contratti](../43-low-level-design/18-gateway.md) · [Evidenze](15-18-evidenze.md#h18) · [Scenari](../43-low-level-design/15-18-accettazione.md#ac18) · [Revisione](../43-low-level-design/15-18-revisione.md)

**22 dicembre 2026 · Disegno.** L’indirizzo 2.6 conferma l’inferenza ibrida sul server di Dante e tramite API ammesse. Il punto 2.7 separa qualità, costo e permessi. Una lettura o una scelta determinabile dal dominio può terminare con zero inferenze. Il PC è l’ambiente temporaneo di sviluppo. Le decisioni sul futuro server richiedono dati di carico e capacità H21–22.

## Prima domanda, quale parte del lavoro richiede un modello?

| Passaggio della lezione del sabato | Prima via | Uso linguistico possibile | Ciò che deve restare verificabile |
|---|---|---|---|
| «La seconda che mi avevi proposto» | Risolvere lista, istanza e revisione della vista H08. | Interpretare il riferimento se espresso liberamente. | Non scegliere una seconda opzione dalla lista riordinata. |
| «Sposta solo quella, anzi fammi prima vedere» | H06 separa la rettifica e limita la conseguenza. | Interpretazione strutturata con segmenti riferiti al testo. | La volontà finale di simulare impedisce ogni scrittura, anche con una proposta plausibile. |
| «È ancora libero?» | Lettura del dominio o del connettore con copertura H10. | Spiegare una lacuna comprensibilmente. | Fonte, perimetro e condizione temporale non provengono dal modello. |
| «Solo se indispensabile» | Prova di H13 e verifica delle autorizzazioni. | Descrivere i compromessi. | Né un modello più grande né un secondo parere certificano necessità. |
| «Confermo» | Se consentito dal profilo, recuperare la proposta esatta e verificarla. | Nessuna necessità di inferenza per un comando riconosciuto. | La scelta deve corrispondere alla forma richiesta e alla vista valida. |
| Applicazione e avviso | H15, H16, H17, H14. | Eventuale formulazione su fatti già attestati. | Una frase generata non sostituisce le ricevute. Se il modello è indisponibile usare una formulazione deterministica ammessa. |

<a id="lingua-modelli"></a>

## Lingua delle istruzioni e delle risposte

Decisione comune a Chat, regia, strumenti e Conoscenza personale, compresi i nuovi percorsi. Scrivere in inglese le istruzioni interne dei modelli, le descrizioni degli strumenti, i nomi dei campi, i ruoli e i valori tecnici dei contratti. Mantenere una sola versione della regola per compito. La lingua dell’interfaccia è un dato di contesto. Cambiarla non cambia il significato dei contratti.

- Conservare testo, titoli, nomi, citazioni e riferimenti nella lingua originale. La proiezione autorizzata può mascherare o omettere dati. Il modello non deve tradurre le prove né ricostruire valori nascosti.
- Nel dialogo seguire la lingua di risposta chiesta esplicitamente, altrimenti quella dell’ultima richiesta diretta, usando la conversazione se il turno è ambiguo. Un brano citato non cambia questa scelta. Anche una risposta di una parola segue la lingua scelta. Quando viene richiesta una citazione letterale o un codice preciso, conservarne la forma esatta. Per il testo generato dal prodotto, compresi esiti, avvisi e conferme deterministici, usare la localizzazione dell’interfaccia.
- Mantenere la stessa semantica per classificazione, identificazione, ammissione, rettifica e uso personale in ogni lingua. Un candidato richiede comunque controlli applicativi indipendenti.
- Verificare per ora italiano e inglese, anche con citazioni e richieste di risposta nell’altra lingua. Qualificare ogni combinazione ammessa di profilo e lingua secondo la [regia](../43-low-level-design/regia-modelli.md#lingua-interpreti). Una prova in una lingua non autorizza automaticamente l’altra.

## Separare regia, selezione e trasporto

Il [conteggio comune](../43-low-level-design/raccordi.md#risorse) distingue tentativi del client, lavorazioni interne del fornitore e consultazioni della stessa operazione. Il limite di tentativi di un SDK non è una prova degli addebiti o delle garanzie di un lavoro remoto differito.

```mermaid
flowchart TD
    A["Regia H06 e bisogni H08"] --> B{"Dominio sufficiente?"}
    B -->|Sì| C["Risultato verificabile"]
    B -->|No| D{"Prove e facoltà sufficienti?"}
    D -->|No| E["Lettura mirata, chiarimento o arresto"]
    D -->|Sì| F["Selezione configurazione e contesto"]
    F --> G["Autorizzazione, budget e tentativo"]
    G --> H["Adattatore server o API"]
    H --> I["Validazione H07 e verifica del dominio"]
    I -->|Valido| C
    I -->|Difetto riparabile| J["Revisione limitata"]
    J --> F
    I -->|Limite definitivo| E
```

Il percorso P1/P2/P3 di H06 decide la struttura del lavoro. La politica per compito sceglie se occorra una capacità di comprensione, estrazione, confronto o ragionamento su vincoli. Il gateway risolve quella capacità in una configurazione ammessa, governa il passaggio dei dati e classifica il tentativo. L’adattatore traduce in protocollo. Il controllo finale conserva H07 e i proprietari effettivi. Una rivalutazione P3 può richiedere soltanto una nuova lettura. Una revisione del modello può rimanere dentro P2.

Nel [percorso Home](../43-low-level-design/18-gateway.md#c18-02) la destinazione deve essere ammissibile prima di preparare il testo. Anche la revisione richiede una coppia autorizzata fino alla consegna. Se la seconda chiamata si ferma prima della rete, rimane la spesa della prima. Conservare separatamente la prova del mancato invio.

## Cosa sappiamo già da Dante

Il [laboratorio del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L1089-L1127) offre un confronto utile. Le etichette Luna, Terra e Sol identificano configurazioni storiche. Le cifre seguenti sono riportate da quel documento, su casi sintetici italiani e inglesi, senza ripetere alcuna prova.

| Configurazione | Sviluppo /48 | Aggiunti /32 | Totale /80 | p95 sviluppo / aggiunti, s | Costo API stimato, USD |
|---|---:|---:|---:|---|---:|
| Luna | 37 | 31 | 68 | 2,95 / 1,49 | 0,0048707 |
| Terra | 44 | 30 | 74 | 2,90 / 1,92 | 0,0270710 |
| Sol | 48 | 30 | 78 | 1,80 / 1,11 | 0,0326800 |
| Prima strategia | 44 | 30 | 74 | 2,32 / 1,51 | 0,0232219 |
| Adattiva | 47 | 31 | 78 | 1,96 / 1,38 | 0,0204633 |

**Lettura progettuale.** L’adattiva raggiunge lo stesso totale di Sol con una spesa stimata inferiore del 37,4% e p95 più alto in entrambi i gruppi. Sul sottoinsieme aggiunto Luna arriva anch’essa a 31 su 32. Le traduzioni sono correlate, è disponibile una sola esecuzione per caso e configurazione e la composizione dei compiti è limitata. Il costo non comprende il futuro server. La conclusione operativa è mantenere un riferimento fisso per ciascun compito e confrontare il selettore con quello. Nessuna selezione definitiva di modello o SLA da questi numeri.

In [Home 1.3 E](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L538-L571) il totale di 78/80 del secondo giro corrisponde a 44 gruppi interamente riusciti su 46. Il costo totale riportato è 0,0405979 USD, con storia e istruzioni differenti dal laboratorio. Non combinare i due esperimenti come se fossero una singola popolazione. Una risposta inglese era fattibile ma otteneva 13 punti invece dei 14 disponibili. H13 deve verificare l’ottimalità anche quando il testo convince.

**Una conseguenza concreta per la memoria.** Nelle cronologie sintetiche lunghe, selezione e sintesi portano le fonti richieste in 14 casi su 18. Storia estesa e selezione con BGE locale arrivano entrambe a 18 su 18, con 16 risposte letterali esatte su 18. L'ingresso passa da 53.310 token per la storia estesa a 10.298 con BGE. Il dato isola una pista di recupero. Non autorizza a inviare l'intera storia né dimostra che la presenza del frammento basti. Il profilo BGE resta di laboratorio. [C10-07](../43-low-level-design/10-prove.md#c10-07) deve attribuire ogni perdita alla fase corretta.

## Stack che proporrei

| Strato | Scelta iniziale | Cosa giustifica uno sviluppo successivo |
|---|---|---|
| Logica e calcoli | Codice applicativo, query tipizzate, verificatore e solver quando servono. | Aggiungere estrazione linguistica solo sulle parti fuori grammatica controllata. |
| Selezione | Politica deterministica per capacità, con una configurazione di riferimento e una revisione mirata, se qualificata. | Valutare un selettore appreso quando errori complementari e volume ne compensano costo, deriva e ulteriore esposizione. |
| Adattatori API | Mantenere ModelAccess e il percorso OpenAI del candidato nel perimetro qualificato. Gemini risulta sospeso nel [piano candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L44-L45). | Anthropic e Gemini sono confronti di protocollo. Nessun provider aggiunto o riattivato. |
| Modello sul server | Processi isolabili dietro adattatore. Valutare llama.cpp per modelli GGUF e carico circoscritto, vLLM per richieste concorrenti compatibili con le risorse. | Verificare memoria, capacità di contesto effettiva, code, tempi a freddo, cancellazione e compatibilità di schema prima della promozione. |
| Gateway dedicato esterno | Mantenere la decisione dentro Dante. | Proxy come LiteLLM solo se la gestione di più destinazioni e le politiche di traffico lo giustificano. Nessuna seconda catena di sostituzione autonoma. |
| Strumenti | Servizi Dante esposti per capacità delimitata, argomenti verificati e risultati tipizzati. | Capacità native del provider o MCP soltanto con controllo equivalente, destinazioni e dati qualificati. |

## Dove una sostituzione costa davvero

Un alias di modello può cambiare senza variazione del nome. Un modello locale può cambiare con quantizzazione, tokenizer o template. Una grammatica accettata da due provider può avere garanzie di decodifica diverse. Una sostituzione richiede perciò una nuova valutazione delle capacità interessate. L’identità del calendario, del mandato e dell’effetto rimane indipendente dal modello.

Ogni elaborazione ausiliaria rientra nello stesso governo, incluse riscrittura della query, classificazione, sintesi, embedding, riordinamento e valutatore AI. Un calcolo più economico può essere peggiore se aumenta letture ripetute, correzioni, dati trasferiti e latenza di coda. Valutare costo del lavoro utile completo, distinguendo il valore informativo della corretta astensione dal mancato servizio.

## Qualità configurabile e futuri piani

Il servizio potrà differenziare quantità di calcolo, priorità nel rispetto delle promesse esistenti, analisi facoltative, ampiezza della ricerca e configurazioni abilitate. Restano comuni correttezza dei vincoli, facoltà di stop, privacy, divieti e garanzie sugli effetti. Se la configurazione disponibile non basta, dichiarare il limite o offrire un percorso più circoscritto. Un cambio di abbonamento deve conservare il significato degli incarichi già ammessi. H22 specificherà le regole commerciali e i budget. Nessuna scelta di prezzi deriva da H18.
