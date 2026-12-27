# 49.1 · Dove servono dati e dove basta il contratto

[Indice](README.md) · [Inventario delle fonti esterne](02-fonti.md)

## 1. Baseline riproducibile

Il [48](../48-models-and-specialization/01-dante.md) descrive un laboratorio storico e una revisione precedente. Qui la lettura statica riguarda [a00343278](https://github.com/MattiaRubino/dante/commit/a0034327860ef29f3d78f7f1b5760a9e055f7a44), inclusi i controlli silenziosi sull'identità e la validità delle prove di una preferenza. La base di ricerca è [ddcb6c32d](https://github.com/MattiaRubino/dante/commit/ddcb6c32d49bc3aa1bb52164dddef23df3d01114). Una modifica a proiezione, scopo, profilo, algoritmo di selezione o contratto del proprietario richiede di verificare quali attese siano rimaste valide.

Ho ricavato dal [registro del 44](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/workstreams/44-implementation-plan/registro.md#L2472) un [indice di provenienza](06-tracciabilita.csv). Il conteggio considera una volta ogni ID nelle tabelle del registro. I rinvii nelle sezioni narrative rimangono riferimenti. Lo stato è quello dichiarato in quella revisione. Il CSV non certifica un'esecuzione.

| Tipo | VERIFIED | IMPLEMENTED | IN PROGRESS | TODO | Totale | Utilizzo nel 49 |
|---|---:|---:|---:|---:|---:|---|
| C, contratti AI | 6 | 0 | 160 | 14 | 180 | Condizioni e invarianti |
| AC, accettazioni AI | 280 | 0 | 101 | 103 | 484 | Copertura di comportamenti osservabili |
| V, varianti | 22 | 0 | 24 | 4 | 50 | Dipendenze fra blocchi, origine AC |
| A–I, percorsi | 0 | 2 | 7 | 0 | 9 | Composizioni e stato finale |
| K, contratti personali | 33 | 0 | 15 | 0 | 48 | Autorità, temporalità, uso |
| PK, scenari personali | 133 | 0 | 1 | 1 | 135 | Transizioni e regressioni |
| Totale | 474 | 2 | 308 | 122 | 906 | Riferimenti documentali |

Il campo `riferimento` conserva gruppi per C, contratti per AC, origine per V, nome per percorso, titolo per K e vincoli K per PK. `riga_44` e `fonte` consentono di consultare il dettaglio originario. Per aggiornare, estrarre di nuovo le sei tabelle dalla revisione scelta, verificare unicità e cambi di testo anche a stato invariato, riesaminare i casi collegati, pubblicare un nuovo inventario datato. Mai sommare una V al caso AC di origine come se fornisse una seconda osservazione indipendente.

**Conseguenza pratica.** Le 906 voci comprendono regole, percorsi e scenari già conosciuti. Non indicano la numerosità di un dataset. [PK112 e PK115](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/47-personal-knowledge-integration/06-prove.md) includono rispettivamente un filtro per stato e una selezione multipla rinviati. Addestrare il modello a prometterli trasformerebbe un rinvio di prodotto in comportamento errato. Distinguere sempre previsto, disponibile, verificato nel perimetro descritto e utilizzabile per lo scopo corrente.

## 2. Sequenza di responsabilità

| Domanda | Proprietario e dato minimo | Cosa misurare | Addestramento ipotizzabile |
|---|---|---|---|
| Posso procedere su questo ramo? | Chat, turno precedente, versione, modalità, persona e mandato | Turno ammesso, bloccato o superato | Nessuno |
| Che parte del testo ha un significato eseguibile? | Regia, segmenti e contesto ammessi | Diretto, citato, ipotetico, consultazione, divieti e condizioni | Solo se l'errore è linguistico e l'informazione è visibile |
| Quale profilo ha ricevuto il modello? | Proiezione e schema vincolato | Profilo scelto, copertura e collisioni dopo la mascheratura | Eventuale proposta strutturata |
| Cosa posso acquisire? | K43–K45, famiglia, origine e validità | Candidato, rifiuto, riesame, adozione, deduplica | Suggerire una categoria ammessa quando serve linguaggio |
| Cosa devo recuperare? | C10 e K46–K48 con domanda, istante e perimetro | Presenza di almeno un insieme sufficiente nel contesto | Eventuale rappresentazione o riordinamento |
| Come procede una serie? | Temporal, identità, periodo, eccezioni e registrazioni | Conteggi, copertura, assenze e limiti | Nessuno per il calcolo |
| Come rispondere? | Composizione con fatti minimi e ricevute | Affermazioni supportate, omissioni, astensione, lingua | Solo per errori residui con prove già corrette |
| Quale modello, costo e permesso? | H18, capacità, vincoli e versione qualificata | Destinazione, budget, ammissibilità, arresto | Un router richiederebbe risultati comparabili per più candidati sulla stessa domanda |

Fonti applicative [regia](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/06-regia.md), [prove](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/10-prove.md), [gateway](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/18-gateway.md), [scambi della conoscenza personale](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md). Il 49 non attribuisce al modello le funzioni dell'orchestratore. Un log che mostra solo quale modello fu scelto non dice come sarebbero andate le alternative.

## 3. La distinzione decisiva in Home

La [chat](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/chat/service.py) e il [confine di interpretazione](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/chat/interpretation.py) verificano condizioni di percorso, abilitazione e validità della proposta. [build e _pieces](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) riconoscono forme delimitate, assegnano già ruoli, posizione e portata, preparano una frase canonica e sostituiscono valori con segnaposto. [prepare_view e interpretazione](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/application/interpretation.py) producono la vista, legano la risposta ai segmenti e verificano gli ancoraggi. [Gli schemi](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py) descrivono lo spazio sintattico più ampio.

| Profilo | Elementi già individuati dal percorso | Risultato da confrontare | Errore di valutazione da evitare |
|---|---|---|---|
| `availability_watch_v1` | Richiesta di finestra continua con estremi e durata, eventuali divieto e sorveglianza | Ruolo e portata per parte, separare query, watch e vincoli comuni | Premiare la creazione di un avviso quando era richiesto un controllo |
| `single_move_interpretation_v1` | Forma di spostamento singolo, obiettivo, orario, protezioni e seguito. Precedenza al riconoscimento nativo previsto | Ancoraggi completi e portata. Registrare a parte il recupero conservativo della sola anteprima separata | Confondere una proposta con una modifica eseguita, o insegnare a omettere il vincolo |
| `memory_claim_v1` | Preferenza diretta per attività con durata o periodo, senza coda né domanda nel ramo considerato | Una dichiarazione di preferenza con riferimenti locali e senza relazioni | Considerare già attivi tutti gli atti rappresentabili dallo schema |

Una correzione può essere esprimibile nello schema e tuttavia inammissibile in questo ramo. Il controllo finale ricostruisce la proiezione, convalida i legami col turno, confronta ruoli, estratti, posizioni e ambiti dopo l'ordinamento e solo allora permette il rientro nel dominio. [Home gateway](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/home_gateway.py) e [dispatch](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/application/dispatch.py) separano le composizioni. Un esito di laboratorio non apre autonomamente un'altra destinazione in Home.

### Un esempio che cambia il fabbisogno di dati

A parità di lingua di interfaccia e composizione, considerare due segmenti diretti isolati, «Preferisco 35 minuti la sera per acquerello» e «Preferisco 50 minuti al mattino per chitarra». Applicando la forma della proiezione di memoria, il contenuto visibile al modello è identico. Esempio dedotto dal codice, subordinato agli altri controlli di ammissione.

```json
{"profile":"memory_claim_v1","segments":[
  {"segment":"s1","text":"Preferisco"},
  {"segment":"s2","text":"[amount] minutes"},
  {"segment":"s3","text":"[time of day]"},
  {"segment":"s4","text":"[activity]"}
]}
```

Una proposta di riferimento per questa vista, con identificatore locale convenzionale, è la seguente.

```json
{"profile":"memory_claim_v1","claims":[
  {"local":"p","kind":"preference","act":"declare","anchors":[
    {"segment":"s1","quote":"Preferisco","role":"attitude"},
    {"segment":"s2","quote":"[amount] minutes","role":"duration"},
    {"segment":"s3","quote":"[time of day]","role":"period"},
    {"segment":"s4","quote":"[activity]","role":"target"}
  ]}
],"links":[]}
```

I valori originari restano lato applicazione. Scambiare le due durate al rientro darebbe due proposte strutturalmente corrette e due fatti errati. Serve un controllo applicativo con entrambe le storie, mentre duplicare questa coppia ingresso–uscita mille volte distorcerebbe il campione linguistico.

## 4. Quattro denominatori per ogni profilo

1. **Turni originali.** Quante richieste supportate arrivano al percorso giusto, quante sono risolte nativamente, quante sono escluse correttamente, quante sono perse prima dell'inferenza? Includere anche gli ingressi che non dovrebbero provocare chiamate.
2. **Viste effettive.** Contare proiezioni uniche sotto la stessa istruzione, lingua di interfaccia, schema e versione di pre-elaborazione. Conservare una firma del contenuto e una distinta della composizione per separare i cambi di modello. Riportare frequenza per vista e media a peso uniforme per vista.
3. **Generalizzazione linguistica.** Testare separatamente nuove formulazioni realmente visibili. Una futura lettura di testo libero richiede un contratto di minimizzazione dedicato, un profilo autorizzato e una qualificazione propria. Nessun ampliamento del testo trasmesso per comodità di ricerca.
4. **Esito applicativo.** Dal turno alla risposta e allo stato finale, includendo domande, omissioni, tentativi indebiti, recuperi conservativi, rettifiche e ricevute. Contare sia errore proposto sia effetto effettivamente sfuggito.

Se due ingressi visibili identici richiedono risposte incompatibili, cercare prima etichetta sbagliata, informazione nascosta o un compito assegnato al livello sbagliato. Se il valore nascosto è necessario solo per il proprietario, la proposta deve rimanere uguale. Se la decisione linguistica richiede una distinzione assente, fermare quella classe e rivedere il confine. Ripetere l'addestramento non restituisce l'informazione perduta.

## 5. Perché iniziare dal recupero

Nelle [misure storiche distinte del 48](../48-models-and-specialization/01-dante.md) il percorso PostgreSQL perse due riferimenti già in ricerca e altri due dopo. Con un corpus sintetico direttamente disponibile, BGE raggiunse 18/18 gruppi e 16/18 risposte esatte. Erano sei domande spostate in tre posizioni. Le differenze di perimetro impediscono di attribuire un effetto causale a BGE nel percorso reale.

Partire da [ricerca nella chat](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/chat/retrieval.py) e [composizione](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/apps/backend/src/dante/modules/intelligence/application/conversation.py). Prima isolare la perdita per stadio, poi decidere se servano dati di rappresentazione, di ordinamento, di lettura o soltanto una correzione al codice. La verifica di una serie mediante Temporal appartiene a un altro percorso. Indicizzare indiscriminatamente tutta la Timeline cambierebbe il problema e aumenterebbe il materiale esposto.
