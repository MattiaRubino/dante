# 50 · Tecniche di specializzazione per i modelli di Dante

**Ricerca AI · 27 dicembre 2026** · [Indice generale](../README.md) · [48 · Modelli](../48-models-and-specialization/README.md) · [49 · Dati e validazione](../49-datasets-and-validation/README.md)

## Che cosa sceglierei oggi

**Partirei con il recupero delle prove a pesi invariati.** La prima domanda è se una ricerca semantica autorizzata porti al lettore le fonti che altrimenti mancano. Il riordinatore opzionale che esiste nella selezione della chat riceve solo fonti già ammesse e il suo contributo attuale al punteggio è limitato. Specializzarlo prima di controllare l'ingresso e il peso effettivo della graduatoria potrebbe lasciare inalterata ogni risposta.

**Per la comprensione partirei da quanto resta da decidere dopo la proiezione.** Il codice ha già riconosciuto una parte dei ruoli e nascosto i valori. Prima di addestrare un piccolo modello, distinguere quanto può ricavare una regola dalla stessa vista e quanto richiede davvero una capacità linguistica. Le frasi escluse prima della proiezione meritano una misura separata. Insegnare al modello a interpretarle non le farebbe arrivare al modello.

Se resta un errore linguistico ripetibile, sceglierei uno specialista per il compito che fallisce. Un classificatore per etichette chiuse, un estrattore per porzioni e legami, un generatore per proposte composte. Per il primo eventuale adattamento generativo sul PC da 8 GB considererei **Qwen3.5 2B con LoRA BF16**. Terrei **Gemma 4 E2B e Qwen3.5 4B congelati** come confronti di qualità. La scelta del primo candidato fattibile da addestrare è distinta dalla scelta del miglior modello da servire. Se vince il congelato, conservare quello.

## Guida alla lettura

| Sezione | Domanda | Decisione resa possibile |
|---|---|---|
| [50.1 · Confini applicativi](01-confini.md) | Dove sta l'errore nel percorso Dante? | Separare memoria, apprendimento personale e specializzazione condivisa |
| [50.2 · Recupero](02-recupero.md) | Fonte assente, ordinata male o tagliata? | Scegliere fra ricerca ibrida, gruppi, encoder e riordinatore |
| [50.3 · Comprensione](03-interpretazione.md) | Basta una regola, un classificatore o una grammatica? | Identificare quando usare SetFit, GLiNER, FunctionGemma o un generatore |
| [50.4 · Addestramento](04-addestramento.md) | Quali pesi cambiare e quanto può costare in memoria? | SFT, LoRA, QLoRA, alternative, costo dei moduli e dei logit |
| [50.5 · Distillazione](05-distillazione.md) | Come trasferire capacità da un modello più grande? | Uso limitato dei docenti, preferenze, rinforzo e router |
| [50.6 · Componenti](06-componenti.md) | Che cosa riusare e quanto costa cambiare strada? | Framework, compatibilità, distribuzione, ritiro e ritorno di versione |

## Filtro conclusivo

| Opzione | Disposizione proposta | Evidenza che riapre o chiude il bivio |
|---|---|---|
| Accesso per ID e regole native | Conservare | Identità, validità, autorizzazioni e conteggi restano ai proprietari |
| BGE-M3 oppure Qwen3 Embedding 0.6B | Primo confronto semantico, una base per volta | Aumento di gruppi completi e di esiti utili al medesimo budget |
| Fusione e composizione per gruppi | Prima del training | Recupero delle rettifiche senza perdere riferimenti obbligatori |
| Qwen3 Reranker 0.6B | Condizionato alla copertura dei candidati | Deve migliorare il contesto scelto e la risposta finale |
| Adattare l'encoder | Rinviare | Parafrasi perse anche con la migliore ricerca congelata ammessa e disponibilità di esempi distinti |
| Adattare il riordinatore | Rinviare | Insiemi sufficienti presenti ma ordinamento ancora debole dopo la composizione |
| Classificatore o estrattore | Solo sul sottocompito diagnosticato | Risolve il problema a costo complessivo inferiore senza erodere portata e vincoli |
| SFT con LoRA | Prima ipotesi generativa condizionata | Proposte errate nonostante vista sufficiente, base congelata correttamente configurata e dati indipendenti |
| QLoRA | Alternativa per specifiche famiglie | Necessità effettiva di memoria e perdita semantica accettabile dopo esportazione |
| Distillazione offline | Condizionata al docente | Vantaggio misurabile oltre le annotazioni dirette e diritto d'uso dimostrabile |
| Router appreso, più adattatori, DPO e GRPO | Rinviare | Servono problemi residui distinti, confronti appaiati o segnali di preferenza e verifica adeguati |
| Modello da zero o pesi per ciascun utente | Escludere dal percorso attuale | La conoscenza personale deve restare aggiornabile, isolata e ritirabile |

## Cosa rimane da dimostrare

Non conosciamo ancora il numero di decisioni linguistiche distinte che sopravvivono alle proiezioni, il recupero aggiuntivo dei gruppi ammessi, la qualità di un adattatore sui casi inediti, il vero picco sulla macchina di sviluppo o il punto di pareggio sul server. Queste incognite non si risolvono sommando benchmark esterni. Le 32 radici illustrate nel 49 servono a progettare un'indagine iniziale. Non costituiscono un corpus disponibile né la numerosità richiesta per l'addestramento.

La [base di ricerca](https://github.com/MattiaRubino/dante/commit/70e4cd226f123e1f6dfac6074d5ac9f97737de51) è il 49. Il codice è riferito a [beb0127d5](https://github.com/MattiaRubino/dante/commit/beb0127d585d2638877755d006047d4318cf5f2a), con aggiornamento sulle ricevute del Profilo verificato fino a [742c468aa](https://github.com/MattiaRubino/dante/commit/742c468aa89fcdd0b56c32e9d83a0e850436ed80). Le fonti esterne sono collegate nei singoli capitoli. Le cifre tratte dalle guide sono stime dei rispettivi autori. Prima di una prova futura fissare revisioni, condizioni e configurazione effettiva.

Lavoro di sola ricerca su `docs/ai-research`. Nessuna modifica applicativa, installazione, importazione di dati o pesi, prova prestazionale, spesa o addestramento. L'eventuale apertura di AI-15 per il laboratorio resta separata dalla promozione di una capacità in Home. Il prossimo studio proposto è **53 · infrastruttura e sostenibilità**, poi 51 e 52 secondo la sequenza del 48.
