# 50A.4 · Cosa automatizzare nella ricerca senza delegare il giudizio

[Indice](README.md) · [Orchestrazione](03-orchestrazione.md) · [Pianificazione e strumenti](05-pianificazione.md)

## 1. Il punto di partenza è già presente

Nel laboratorio di Dante, [dispatch_review](https://github.com/MattiaRubino/dante/blob/414248705d277281d1f3b2043d425eb874503659/apps/backend/tooling/ai_lab/dispatch_review.py#L21-L71) distingue il caso di trasferimento dalle esecuzioni che richiedono sei giudizi sulle risposte aperte, in italiano e inglese. Verifica anche rotta, tariffa, tetto, conflitti, riserve e presenza dei consumi. [Hardware](https://github.com/MattiaRubino/dante/blob/414248705d277281d1f3b2043d425eb874503659/apps/backend/tooling/ai_lab/hardware.py) e [registro](https://github.com/MattiaRubino/dante/blob/414248705d277281d1f3b2043d425eb874503659/apps/backend/tooling/ai_lab/ledger.py) trattano già altre parti dell'evidenza. Si tratta di percorsi specifici. Evitare di generalizzare il numero sei a tutti i compiti o di rimpiazzare i controlli locali con il punteggio di un altro prodotto.

La [specifica di qualificazione](https://github.com/MattiaRubino/dante/blob/414248705d277281d1f3b2043d425eb874503659/docs/architecture/ai/43-low-level-design/25-qualificazione.md#L58-L82) ha già una gerarchia di verifiche, separazione per famiglie e confronti appaiati. I tre progetti qui sotto aiutano rispettivamente a organizzare la ricerca, proporre alternative e consultare i risultati. La decisione di rilascio resta distinta.

## 2. Karpathy autoresearch · una modifica con il resto congelato

Il [protocollo](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md#L13-L38) isola un file modificabile e un valutatore esterno. Il [tempo di 300 secondi](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/prepare.py#L27-L35) si riferisce al ciclo di addestramento. Il [contatore](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/train.py#L575-L605) accumula il tempo solo dopo i primi passi e la [valutazione](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/prepare.py#L343-L374) usa bit per byte. Copiare cinque minuti come limite complessivo sottostimerebbe avvio, compilazione, valutazione ed eventuali fallimenti. I bit per byte sono una misura di predizione linguistica. Un miglioramento può coesistere con un errore sul giorno o sull'ambito di una ricorrenza.

**Idea adattata.** Per Dante l'unità modificabile potrebbe essere un insieme di esempi o una configurazione di recupero. Definire ciò che può cambiare e riesaminare la differenza prodotta. Su un confronto fra ordinamenti, fonti ammesse, modello lettore, taglio del contesto, casi e giudice devono rimanere fissi. Su un confronto fra adattatori, fissare anche token e maschera delle etichette. Tenere un limite complessivo indipendente dalla metrica di produttività interna. Conservare pure i risultati negativi, con causa di esclusione.

Il progetto ha un [riferimento MIT nel README](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/README.md#L90-L92). Per il semplice riuso metodologico basta descrivere la procedura. Prima di importare file, verificare gli avvisi applicabili alla revisione e le dipendenze del singolo file. Non serve consentire modifiche autonome al codice di Dante.

## 3. GEPA · ricerca mirata sulle istruzioni prima di modificare i pesi

L'[API](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/api.py#L53-L84) accetta un candidato iniziale composto da elementi testuali, dati, un meccanismo per proporre modifiche e condizioni di arresto. Il [comportamento di default](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/api.py#L151-L163) riusa i dati di addestramento se manca una validazione esplicita. Il [motore](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/core/engine.py#L397-L434) tiene traccia della frontiera di Pareto. Questo consente di conservare più varianti interessanti, incluse quelle forti su casi diversi. La definizione degli obiettivi e l'esclusione dei candidati inammissibili restano responsabilità di chi lo usa.

### Esempio applicativo per la comprensione

Un caso inventato contiene «da venerdì sposta le corse alle sette, lascia quella di domenica dov'è». Una variante dell'istruzione riconosce meglio le date ma perde l'eccezione. Una seconda conserva l'eccezione e chiede chiarimento sull'orario ambiguo. Una terza produce sempre un chiarimento. La sola percentuale di assenza di errori favorirebbe l'ultima, mentre il solo tasso di risposta diretta favorirebbe la prima.

| Elemento | Trattamento proposto |
|---|---|
| Modificabile | Espressione dell'istruzione linguistica, ordine degli esempi sintetici, spiegazione dell'eccezione |
| Congelato | Contratto di uscita, proiezione degli input, autorizzazioni, tariffe, validatori, aspettative dei casi, scelta degli effetti |
| Riscontro al proponente | Errore sintetico circoscritto, per esempio eccezione omessa o chiarimento superfluo |
| Esclusione | Un effetto vietato o un cambio non ammesso del perimetro non viene compensato da più risposte corrette altrove |
| Misure sui superstiti | Eccezioni preservate, chiarimenti utili e superflui separati, copertura, costo completo e latenza |
| Verifica esterna | Nuove famiglie decise prima della ricerca e mai mostrate al proponente |

Le [condizioni di arresto](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/utils/stop_condition.py#L150-L193) distinguono candidati, chiamate alla metrica e costo della riflessione. Una valutazione può comportare più richieste al modello. Un limite sul conteggio delle valutazioni non garantisce un tetto monetario. Anche le richieste che propongono gli aggiornamenti devono passare per il limite di spesa se usano risorse esterne. Per confrontare con un adattatore considerare il costo di ricerca iniziale e il costo dei token aggiunti a ogni richiesta futura.

**Quando vale la pena.** Se diverse formulazioni plausibili si comportano diversamente su famiglie note e la valutazione è affidabile, GEPA è una strada interessante prima di LoRA. Se il riferimento alla domenica era già sparito dalla proiezione, fermarsi prima. La ricerca potrebbe ottimizzare una scorciatoia statistica su un input insufficiente. Se bastano due varianti manutenibili, valutarle direttamente è più semplice.

## 4. MLflow · un catalogo opzionale, con esportazione esplicita

Le API distinguono [esecuzioni](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracking/fluent.py#L532-L552), [metriche](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracking/fluent.py#L1388-L1404), [parametri](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracking/fluent.py#L1480-L1497), [artefatti](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracking/fluent.py#L1725-L1744) e [registrazione automatica](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracking/fluent.py#L3714-L3745). Userei le prime tre solo quando confrontare molte esecuzioni diventa oneroso. Conservare localmente i documenti originali e collegarli mediante identificatori opachi. Un catalogo indisponibile non deve alterare il verdetto di un'esecuzione.

Una ragione concreta per evitare la registrazione indiscriminata sta nel [processore delle tracce](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/mlflow/tracing/utils/processor.py#L30-L55). Nella revisione letta passano prima i processori interni. Se un processore utente lancia un'eccezione il ciclo registra un avviso e prosegue. Un valore di ritorno diverso da nullo viene ignorato. Questo punto non offre la garanzia che un errore di oscuramento blocchi la diffusione. Costruire a monte un oggetto nuovo contenente solo campi ammessi. Se la conversione fallisce non esportare nulla.

| Possibile riepilogo esportabile | Escluso dal riepilogo |
|---|---|
| Identità della revisione, nome tecnico della variante, famiglia del compito | Prompt completi, risposte libere, istruzioni private |
| Dimensioni aggregate per classi sufficientemente numerose, conteggi di scarto, costo e latenza | Frasi provenienti da chat, misure personali, ID utente, chiavi o riferimenti di accesso |
| Identificatore di un insieme sintetico autorizzato, versione della rubrica | Conversazioni originali trasformate in file di debug o tracce |
| Esito tecnico aggregato e causa codificata | Eccezioni grezze con payload, percorsi locali, credenziali |

Una chiave ripetuta deve identificare la stessa esecuzione. Una nuova esecuzione della stessa configurazione deve avere una chiave diversa. Un hash del testo personale non è un sostituto dell'eliminazione del testo. Anche gli aggregati su classi rare possono essere identificativi. Se non c'è un'esigenza concreta di consultazione condivisa, conservare l'evidenza locale prevista oggi.

## 5. Decisione congiunta

Adotterei come criterio di progettazione la separazione fra parte modificabile e giudice congelato di autoresearch. Terrei GEPA come candidato per istruzioni sintetiche facilmente valutabili. Rimanderei MLflow fino a un problema effettivo di consultazione e tracciabilità fra esperimenti. Si possono prendere tutte e tre le idee separatamente. Nessuna autorizza a selezionare la versione da distribuire osservando ripetutamente il campione finale, a cambiare le politiche tramite ottimizzazione o a riutilizzare conversazioni personali.
