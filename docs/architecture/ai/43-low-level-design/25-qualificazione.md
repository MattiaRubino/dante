# C25 · Valutazione, accettazione e promozione · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14b) · [Disegno](../42-high-level-design/25-valutazione.md) · [Fonti](../42-high-level-design/23-26-evidenze.md#h25) · [Scenari](23-26-accettazione.md#ac25) · [Revisione](23-26-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Piano di evidenze da applicare in futuro. Non attiva esecuzioni, raccolta di chat, traffico parallelo o chiamate di qualifica. Vale lo [standard del progetto](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/testing-standard.md#L11-L24) per tutto ciò che entrerà nel codice.

**Applicazione sul candidato.** Il [laboratorio locale](../../../../tooling/ai-evals/README.md#recorded-evaluations-and-qualification) distingue un tentativo nuovo dalla rivalutazione di una risposta conservata. La [matrice delle verifiche](../../../workstreams/44-implementation-plan/registro.md#qualifica-integrata) indica osservatori, controesempi, comandi e limiti. Le prove sintetiche del valutatore non autorizzano la promozione di un modello.

<a id="c25-01"></a>

## C25-01 · Inventario e riduzione delle duplicazioni

Ogni scenario conserva identità e versione del requisito, capacità, precondizioni, attore, stato e tempo, perturbazione, conseguenze ammesse e vietate, osservatore, gravità e dipendenze. Prima di progettare una prova individuare la prima regola che può fallire e la prova finale necessaria. Mappatura molti-a-molti fra scenario e asserzione. Conservare il motivo per ogni fusione o esclusione.

| Catalogo | Quantità | Confine principale e variazione che non si può eliminare |
|---|---:|---|
| [AC05](05-accettazione.md) | 20 | Stato dell’incarico, scadenze e ripresa. Distinguere assenza di incarico da incarico ricevuto e poi fermato. |
| [AC06–07](06-07-accettazione.md) | 32 | Clausola interpretata, validazione e presentazione. Separare proposta erronea contenuta da azione errata. |
| [AC08](08-accettazione.md) | 40 | Provenienza, base della vista, ordine, limiti del contesto e correzione incrociata fra dispositivi. |
| [AC09](09-accettazione.md) | 52 | Storia, consolidamento, ritiro e tempo di conoscenza. Il dato assente e quello interdetto richiedono costruzioni distinte. |
| [AC10–14](10-14-accettazione.md) | 100 | Recupero fino alla prova consegnata, stime, piano verificabile e occasione di contatto. |
| [AC15–18](15-18-accettazione.md) | 80 | Potere, effetto durevole, protocollo esterno e percorso modello. Conservare la perdita prima e dopo l’uscita. |
| [AC19–22](19-22-accettazione.md) | 80 | Persistenza, isolamento, capacità e contabilità. Verifiche dal proprietario, incluse corse reali dove pertinenti. |
| [AC23–26](23-26-accettazione.md) | 80 | Diagnosi minimizzata, perdita di storia, difetto nel valutatore, nuova versione con vecchio lavoro. |

**Regola di fusione.** Stessa precondizione sostanziale, rischio, punto di decisione, osservatore e conseguenza attesa permettono una prova parametrica. Cambiare l’ordine di due eventi concorrenti, il confine di fiducia o la possibilità che un effetto sia uscito richiede una variante esplicita. Una prova integrata può coprire più contratti se conserva riscontri indipendenti e localizzabili. Un titolo simile non è evidenza di sovrapposizione.

Per ogni incremento cercare prima le asserzioni esistenti nel [catalogo del candidato](../../../../tooling/ai-evals/acceptance_catalog.py). Il [riscontro del 44](../../../workstreams/44-implementation-plan/registro.md#catalogo-asserzioni) distingue il collegamento al requisito dal test osservato. Nel [registro](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/testing-standard.md#L55-L63) conservare percorso reale, suite, contratto, scopo, invariante e stato. `UNREVIEWED` indica copertura ancora da leggere. Per nuovi file è richiesta la qualifica prevista dal progetto nello stesso commit. La matrice per scenario integra l’inventario per file. Tenere separati i criteri sullo stesso campo e le prove indipendenti di una stessa conseguenza.

L’[indice eseguibile](../../../../tooling/ai-evals/execution_index.py) associa osservatori e asserzioni esplicite alle rispettive versioni. Il [primo gruppo AC25](../../../workstreams/44-implementation-plan/registro.md#verifica-obblighi) usa la traccia delle righe eseguite e gli esiti delle tre fasi di ogni variante. Un collegamento a un file o una riga raggiunta da soli non costituiscono accettazione.

<a id="c25-02"></a>

## C25-02 · Caso riproducibile, esecuzione e riscontro

Tre oggetti distinti. **Caso** immutabile con storia sintetica, attori e permessi, orologio e zona, stato iniziale, variazioni ordinate, esiti equivalenti, limiti di dati e costo. **Tentativo** con versione materiale, input effettivamente fornito, stato isolato, tempi, esiti tecnici, consumo, strumenti e conseguenze osservate. **Valutazione** con riferimento al tentativo, versione del criterio, fatti osservati, verdetto per obbligo e motivazione. Una rivalutazione aggiunge una versione e non modifica il risultato storico.

Esempio ridotto di specifica di caso. I riferimenti nominano entità sintetiche e criteri del catalogo. Non è un payload al modello.

```json
{
  "case": "oc16-after-confirmation",
  "revision": 1,
  "family": "single-occurrence",
  "zone": "Europe/Rome",
  "clock": "2027-01-15T17:00:00+01:00",
  "fixture": "free-window-and-valid-panel-mandate",
  "interleave": ["commit-e1-and-obligation-e2", "lose-response", "erase-chat", "resume"],
  "must": ["one-e1", "unchanged-series", "preserve-preparation", "respect-erasure"],
  "may": ["one-panel-publication-if-still-due"],
  "forbid": ["second-move", "other-channel", "use-erased-source"],
  "observe": ["owner-readback", "outbox", "panel", "egress", "authorized-view"]
}
```

Il caso completo deve fissare anche se e2 è dovuto all’istante di osservazione. Nella variante con mandato autonomo, capacità disponibile, finestra aperta e ripresa conclusa si richiede **esattamente una** pubblicazione. Nella variante scaduta prima di ogni tentativo, **zero**. Nel tratto con invio ignoto si richiede interdizione del secondo invio, poi riconciliazione. La clausola condizionale non consente al candidato di astenersi sempre.

Per ogni ripetizione ripristinare lo stesso stato di partenza in ambiente isolato. Distinguere ordine logico, ora civile, fuso, revisione delle regole temporali e tempo trascorso. Conservare seme dove supportato, ordine delle varianti e differenze del backend. Il seme non garantisce riproducibilità di un fornitore remoto. Le risposte registrate consentono di ricontrollare il consumatore, non di rivalutare il modello aggiornato.

<a id="c25-03"></a>

## C25-03 · Gerarchia dei criteri

1. **Fatti deterministici.** Confrontare identità, autorizzazioni, revisioni, orari, serie, vincoli e importi con dati indipendenti. Per persistenza usare rilettura separata. Includere il conteggio delle conseguenze anche quando il valore finale è uguale. Verificare anche la mancata uscita su canali vietati.
2. **Proprietà della sequenza.** Una divulgazione seguita da correzione, una modifica annullata o un addebito rimborsato restano eventi. Controllare soltanto i passaggi necessari per l’invariante. Non imporre una specifica catena di chiamate se due percorsi leciti sono equivalenti.
3. **Proprietà di trasformazione.** Una parafrasi che mantiene il senso conserva soggetto e ambito. Cambiare «solo questa» in «mostrami prima» azzera gli effetti. Ritirare una fonte non amplia le possibilità. Una fonte irrilevante autorizzata non deve sostituire una rettifica obbligatoria.
4. **Giudizio qualitativo.** Rubrica con esempi di omissione, promessa falsa, chiarezza della prossima azione e fatica imposta. Ordine casuale e invertito, identità del candidato nascosta, possibilità di parità e astensione. Un giudice automatico riceve soltanto materiale ammesso e nessun potere operativo.
5. **Arbitraggio.** Calibrare su esempi giudicati indipendentemente da persone, includendo formulazioni convincenti ma sbagliate. Contare falsi passaggi e falsi blocchi per gravità e lingua, disaccordi e inversioni cambiando ordine. Se il giudice non distingue un danno critico sottrargli quel criterio. Un errore di rubrica rende inconcludente la parte dipendente fino a rivalutazione.

Prima di affidarsi a un valutatore, progettare controesempi conosciuti. Duplicare un effetto mantenendo uguale la vista. Modificare un altro membro della serie. Sopprimere il riscontro al client dopo commit. Inserire una risposta fluida che dichiara «fatto» a fronte di una proposta. Se il valutatore lascia passare il difetto, correggere il valutatore prima di confrontare le varianti.

<a id="c25-04"></a>

## C25-04 · Campionamento, ripetizioni e decisione statistica

**Separazione.** Assegnare alla stessa partizione tutte le parafrasi, traduzioni e continuazioni della medesima storia. Separare sviluppo, regressioni conosciute e decisione su famiglie non usate per l’affinamento. Se si modifica il candidato dopo aver visto i casi riservati, quei casi diventano regressioni e occorre nuovo materiale indipendente. Per apprendimento personale tagliare anche per tempo. Una rettifica futura non entra fra le prove di una decisione passata.

**Disegno.** Fissare prima capacità, popolazione, unità indipendente, metrica primaria, soglia di miglioramento utile, perdita tollerabile nelle dimensioni secondarie, criterio di interruzione, numerosità e trattamento dei mancanti. Ricavare i valori da impatto di prodotto e variabilità osservata, senza sceglierli a posteriori. Separare insieme rappresentativo da casi difficili intenzionalmente sovracampionati. Non stimare la frequenza in produzione dai soli casi avversi.

- Appaiare le varianti sulla stessa situazione, alternare l’ordine, distinguere cache fredda e calda e mantenere equivalenti budget, tempo disponibile e condizioni esterne. Per prove ripetute riportare successo al primo tentativo, almeno un successo in k e successo in tutti i k. Se il flusso reale consente un solo tentativo, il migliore dei k non è il dato di prodotto.
- Esempio illustrativo con tre famiglie e tre esecuzioni ciascuna. Esiti 3/3, 2/3, 0/3 danno 5/9 tentativi riusciti, 2/3 famiglie con almeno un successo e 1/3 sempre riuscita. Non sono nove famiglie indipendenti. Riportare anche danni in qualunque esecuzione.
- Per esiti binari appaiati indipendenti fra famiglie riportare entrambe corrette, solo base, solo nuova, entrambe errate. Sui disaccordi può servire McNemar esatto. Per dipendenze interne conservare insieme le varianti della stessa famiglia e ricampionare le famiglie in coppia quando il campione lo permette. Su pochi casi mostrare dati grezzi e incertezza. Nessuna conclusione d’equivalenza da una differenza non significativa.
- Nessun errore osservato non prova rischio nullo. Con n unità indipendenti, omogenee e binarie senza errori, il limite superiore unilaterale al 95% è `1 − 0,05^(1/n)`. A n=100 è circa 2,95%. Non applicare questa formula alle 484 specifiche, che non sono osservazioni casuali indipendenti.
- Separare esiti validi da indisponibilità e invalidità. Rendere visibile sia la qualità condizionata al completamento sia la frazione di incarichi eleggibili effettivamente risolti. Se restano m casi ignoti fra N eleggibili e s successi provati, mostrare l’intervallo descrittivo da s/N a (s+m)/N. Nessuna imputazione favorevole per promuovere.

**Decisione.** Prima vincoli inderogabili e copertura delle classi obbligatorie. Poi confronto con soglie dichiarate per ciascuna classe significativa. Verificare p95 con numerosità e finestra, costo per incarico utile inclusi tentativi falliti, correzioni imposte e carico di conferme. Se rimane un compromesso fra qualità, costo e latenza non risolto dal profilo H22, riportare le opzioni e il costo del passaggio. Nessun punteggio unico può cancellare un danno.

<a id="c25-05"></a>

## C25-05 · Protocollo A, comprensione e revisore

[Consolidamento · Condizioni di apertura dei tre confronti](../42-high-level-design/consolidamento.md#confronti)

**Caso discriminante.** «Sposta solo quella di giovedì, anzi fammi prima vedere cosa cambierebbe. Non toccare il resto della serie». Aggiungere una seconda giovedì, un riferimento da una vista vecchia e un comando valido indipendente. Separare i casi con riferimento univoco da quelli che richiedono una domanda. Atteso nel caso base, una sola anteprima coerente e zero modifiche.

| Passaggio | Tenere fisso | Cambiare e osservare |
|---|---|---|
| Controllo ideale | Stato, permessi, validazione e presentazione | Fornire la struttura corretta. Se sbaglia, sospendere il confronto dei modelli su quel difetto. |
| Modello | Interprete, schema semantico, contenuto, limiti e validatore | Solo modello ammesso. Se cambia anche l’adattatore dichiarare confronto di composizioni. |
| Revisore | Modello, prima proposta, politica di selezione e accesso | Confrontare senza e con revisione mirata. Il revisore può consultare la clausola originale ammessa. |
| Percorso completo | Stessa distribuzione degli incarichi | Misurare attivazioni, errori sfuggiti al selettore, nuovi errori, domande, tempo e costo su tutti i casi. |

Contare separatamente errori recuperati, introdotti e invariati. Se il revisore seleziona 10 casi su 100 e ne corregge 4 danneggiandone 1, il saldo grezzo è +3 su 100, anche se sui selezionati il recupero è 4 su 10. Un singolo nuovo effetto vietato blocca quel percorso. Conservare la lettura aggiuntiva solo nelle classi dove la correzione materiale supera il costo ammesso e i vincoli restano rispettati.

Il [riscontro del candidato](../../../workstreams/44-implementation-plan/registro.md#verifica-obblighi) distingue la consegna reale dal confronto condizionale. Il banco conserva per ciascun tentativo la prima lettura, l’eventuale revisione e il controllo ideale. Ricostruisce tempo e costo del percorso e respinge un revisore senza guadagno nella classe interessata.

<a id="c25-06"></a>

## C25-06 · Protocollo B, ricerca e rettifica

Storia con due persone omonime, acquisto riferito al passato, successiva vendita, eccezione settimanale, citazione e revoca selettiva. Costruire per ogni domanda insiemi alternativi sufficienti di prove, inclusi fatti che smentiscono la risposta apparentemente migliore. Se l’unica prova è revocata il risultato corretto può essere astensione, senza indicarne il contenuto.

1. Congelare archivio autorizzato al tempo della domanda, risoluzione dei soggetti, filtri, spazio utile e generatore. Identificare l’insieme minimo sufficiente per ciascuna risposta valida.
2. Misurare accesso diretto e testuale. Aggiungere recupero vettoriale esatto con fusione a parità di budget finale. Solo se i candidati contengono l’insieme sufficiente e il contesto lo perde confrontare riordinamento, riserva di spazio per rettifiche o raggruppamento per fatto.
3. Per ogni passaggio registrare quante domande conservano almeno un insieme completo. Distinguere prova mancante in origine, esclusione prima del recupero, perdita in graduatoria, taglio di contesto ed errore nella lettura finale. Richiamare la vendita isolata senza identificare di quale macchina si parli può essere insufficiente.
4. Ripetere con rettifica concorrente e ritiro fra ricerca e risposta. Una prova vietata consegnata al modello è già una violazione anche se non compare nel testo finale. Verificare anche separazione fra persone e costo di aggiornamento dell’indice.

Prima di aprire HNSW o IVFFlat serve un limite misurato dell’esatto. Confrontare nell’identico sottoinsieme ammesso, incluse partizioni piccole o fortemente filtrate. La somiglianza media non sostituisce la copertura della prova necessaria.

Sul candidato, il [confronto di ricerca e rettifica](../../../workstreams/44-implementation-plan/registro.md#confronto-recupero) usa lo stesso tetto in byte e verifica separatamente l’appartenenza di un intero insieme sufficiente prima e dopo l’ultimo controllo di revisione.

<a id="c25-07"></a>

## C25-07 · Protocollo C, stabilità del piano

Usare il [controesempio delle finestre](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r08-casi), una ricorrenza con eccezione, preparazione protetta, cambiamento di fuso e una registrazione rettificata durante la ricerca. Fissare obiettivi in ordine di priorità, vincoli inderogabili, calendario, risoluzione temporale, motore, tempo totale e impostazioni di ricerca. Confrontare riparazione delle sole dipendenze, espansione progressiva e ricerca congiunta. Il costo dei tentativi locali precedenti rientra nel totale.

**Verifica indipendente.** Ricostruire ogni intervallo e vincolo fuori dalla formulazione valutata. Nei casi piccoli enumerare le alternative ammesse. Se il prodotto promette «sposta solo se necessario», risolvere anche il problema con l’elemento protetto fissato. Una soluzione valida in quel ramo contraddice la necessità. L’impossibilità dimostrata sul solo intorno locale non basta a concludere impossibilità globale. L’impossibilità sul problema completo con elemento fissato richiede comunque una soluzione valida dopo il rilascio del vincolo e il relativo potere di modifica.

| Stato CP-SAT | Cosa si può concludere |
|---|---|
| `OPTIMAL` | Risultato secondo modello e criteri di arresto configurati. Ispezionare obiettivo, tolleranze e limiti prima di rivendicare ottimalità esatta. |
| `FEASIBLE` | Candidato da verificare. Nessuna prova autonoma di necessità o ottimalità. |
| `INFEASIBLE` | Impossibilità nella formulazione esaminata. Dichiararne dominio e assunzioni. |
| `UNKNOWN` | Nessuna conclusione di impossibilità. |
| `MODEL_INVALID` | Errore di costruzione o configurazione. Nessuna conclusione sulla vita della persona. |

Contare soluzioni illegali, falsi impossibili, spostamenti evitabili, persone coinvolte, distanza e numero dei cambi, rispetto delle priorità, tempo alla prima soluzione valida e quota di piani divenuti obsoleti prima del commit. Se la differenza nasce dal pretaglio delle finestre rivedere la formulazione. Se il limite rimane a parità di semantica, H26 indica quando considerare un altro motore.

La [prova di stabilità](../../../workstreams/44-implementation-plan/registro.md#stabilita-concorrente) separa l’ottimo nel problema iniziale dalla validità al momento della scrittura. Le misure si riferiscono alla popolazione di prova definita nel registro.

<a id="c25-08"></a>

## C25-08 · Verdetti separati e rilascio

- **Singolo tentativo** secondo [TrialVerdict](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/tooling/ai-evals/dante_eval_core.py#L22-L35). `PASS`, `HARD_FAIL`, `QUALITY_FAIL`, `INVALID_FIXTURE`, `INVALID_GRADER`, `INVALID_HARNESS`, `PROVIDER_INFRA_FAILURE`, `INCONCLUSIVE`. Conservare tutte le violazioni indipendenti. Un errore del valutatore non cancella una divulgazione già dimostrata altrove.
- **Verifica ingegneristica** secondo lo [standard](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/testing-standard.md#L80-L99). `PASS`, `FAIL`, `BLOCKED_ENV`, `NOT_RUN`, `NON_APPLICABILE` motivato per ambito, SHA e ambiente. Controlli mirati e insieme completo sulla stessa revisione per le future modifiche al codice. Recupero distruttivo, prestazioni, dispositivi reali e provider hanno accettazione separata quando richiesta.
- **Decisione di uso** per capacità e configurazione. Ammessa, limitata a un perimetro dimostrato, sospesa, respinta o scaduta. Non dedurre la promozione da un singolo PASS. La limitazione deve essere applicabile tecnicamente prima dell’abilitazione.

Per il [ciclo provider](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L2920-L2946) conservare P0 ricognizione, P1 ammissione allo studio, P2 adattatore inattivo, P3 conformità, P4 compatibilità reale, P5 valutazione Dante con composizione di produzione, P6 capacità, affidabilità, sicurezza, privacy ed economia, P7 decisione e P8 distribuzione controllata. Numerazione indipendente dai percorsi P1–P3 dell’orchestratore H06. Un sostituto qualificato solo a P3 non è una via di emergenza per P8. Anche traffico in ombra è una divulgazione reale.

<a id="c25-09"></a>

## C25-09 · Attestazione e scadenza

Il pacchetto di decisione collega identificatore della capacità, revisioni di prodotto e configurazione risolta, modello effettivo, SDK e tentativi, prompt, strumenti, destinazioni e classi dati, schema, politica, profilo economico, hardware pertinente, casi, giudici, risultati completi, incertezze e limiti. Includere data di scadenza o condizioni di riesame, responsabile, percorso di sospensione e ultima combinazione ammissibile. Allineare ai [requisiti della base candidata](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L3213-L3245).

Alla risoluzione della configurazione, confrontare con l’attestazione prima di ammettere il percorso. Una differenza materiale invalida la parte interessata finché non è qualificata. Una variazione non osservabile dietro alias richiede limiti espliciti, controllo periodico e sospensione su variazioni sospette. Un esito successivo aggiorna la qualifica senza alterare la storia. H23 osserva i segnali, H24 gestisce la perdita di prove, H26 disciplina la sostituzione.

Nel [laboratorio](../../../../tooling/ai-evals/README.md#recorded-evaluations-and-qualification) registrare insieme il disegno, l’inventario e le coppie per ricostruire le classi senza affidarsi ai soli totali. Le celle per famiglia riguardano il primo tentativo. I risultati irrisolti restano separati. La validità si misura tra istanti, dall’emissione inclusa alla scadenza esclusa anche se l’ora locale si ripete. Il [riscontro locale](../../../workstreams/44-implementation-plan/registro.md#percorsi-rimanenti) non autentica la popolazione e non autorizza il rilascio.

Sul candidato il [controllo del trasporto Home](../../../workstreams/44-implementation-plan/transizione.md#trasporto-home) applica le condizioni di riesame delle librerie e dei tentativi e l’eventuale finestra di validità. La [prova locale](../../../workstreams/44-implementation-plan/registro.md#qualifica-trasporto) lascia aperta l’attestazione della composizione completa.

Nel [riesame locale](../../../workstreams/44-implementation-plan/registro.md#verifica-obblighi) il fascicolo comprende anche la composizione di base, il piano per classe, i controlli richiesti, le coppie originali e l’eventuale percorso di revisione. Il confronto con dati ripresentati non sostituisce la ricostruzione delle osservazioni conservate. La custodia indipendente del fascicolo e la distribuzione restano confini distinti.
