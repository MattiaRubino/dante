# 48.5 · Architetture, incompatibilità e decisioni da portare avanti

[Indice](README.md) · [Componenti](04-componenti.md) · [Filtro del 42](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/42-high-level-design/consolidamento.md#confronti) · [Contratti di qualificazione](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/25-qualificazione.md)

## 1. Le sette alternative rispondono a domande diverse

La lettera identifica qui una composizione di ricerca. I tre protocolli A, B e C di C25 mantengono il significato ufficiale di comprensione, recupero e piano. Le lettere delle composizioni non sostituiscono quei protocolli.

| Composizione | Cosa condivide | Vantaggio da verificare | Costo del passaggio e condizione di scarto |
|---|---|---|---|
| A · Un generalista esterno | Un servizio per i compiti ammessi | Riferimento semplice senza GPU di generazione dedicata | Non copre inferenze obbligatoriamente locali. Passaggio moderato se cambia protocollo o destinazione. Tenere come controllo per classe. |
| B · Un generalista interno | Una base sul server per il linguaggio | Controllo dell'inferenza, riuso della memoria dei pesi | Capacità e latenza condivise fra richieste di difficoltà diversa. Alto costo operativo se si dimensiona tutto sul caso raro. |
| C · Un modello interno adattato a più compiti | Pesi e addestramento comuni | Un solo caricamento, possibili benefici incrociati | Una nuova specializzazione può degradare le altre. Rilascio legato alla regressione dell'intero insieme. |
| D · Più specialisti indipendenti | Solo contratti e infrastruttura comune | Encoder e generatore ottimizzati separatamente, aggiornamenti indipendenti | Più processi, risorse, versioni e code. Eliminare lo specialista che non migliora il risultato marginale. |
| E · Base comune e adattatori | Pesi di base più varianti per compito | Ridurre duplicazione fra due o più capacità compatibili | Vincolo alla stessa base, moduli, precisione e runtime. La sostituzione della base impone riqualifica congiunta. |
| F · Nativo, specialisti mirati e API ammesse | Unico governo delle destinazioni | Aggiungere solo la capacità con vantaggio verificato | Due ambienti di esecuzione e politiche dati diverse. Alto rischio se l'alternativa esterna è implicita. |
| G · Selezione adattiva | Politica di scelta tra destinazioni ammissibili | Ridurre il costo sui casi semplici senza peggiorare le classi critiche | Richiede esempi comparabili e monitoraggio. Una scelta appresa aggiunge rischio di deriva e lavoro di calibrazione. |

**Tre assi indipendenti.** A, B e F descrivono soprattutto la collocazione. C, D ed E descrivono come si distribuisce la specializzazione. G descrive la selezione. Si può usare F con un encoder indipendente secondo D e una politica deterministica per compito. Se due compiti richiedessero LoRA sulla stessa base, E potrebbe sostituire due generatori di D. Non sostituirebbe automaticamente l'encoder, che ha un altro obiettivo.

## 2. Scelta consigliata per Dante

Conservare il disegno ibrido di H18. Come primo confronto usare **F nella versione minima**, con selezione applicativa deterministica, attivando un solo intervento alla volta. Un generalista qualificato serve da confronto sui contenuti ammessi. Per il recupero valutare un solo encoder alla volta. Per le proposte strutturate confrontare un generatore alla volta. Nessuna chiamata preliminare obbligatoria di classificazione, nessun invio al cloud in parallelo per precauzione.

```mermaid
flowchart TD
    I["Turno e riferimenti"] --> V["Verifica di scopo, diritti e versione"]
    V --> N{"Copertura nativa sufficiente?"}
    N -->|Sì| D["Proprietario del dominio"]
    N -->|No| Q{"Che cosa manca?"}
    Q -->|Fatto o riferimento| R["Ricerca mirata ammessa"]
    R --> X{"Prove sufficienti?"}
    X -->|No| C["Chiarimento o astensione"]
    X -->|Sì| D
    X -->|Serve interpretazione| G["Selezione H18"]
    Q -->|Significato| G
    G -->|Profilo locale qualificato| L["Specialista o generatore locale"]
    G -->|Profilo esterno ammesso| A["Modello esterno"]
    G -->|Nessuna destinazione| C
    L --> P["Verifica di forma, contenuto e portata"]
    A --> P
    P -->|Proposta valida| D
    P -->|Esito irrisolto| C
    D --> S["Risposta su prove e ricevute correnti"]
```

Il diagramma mostra il caso operativo semplificato. Nella conversazione libera l'output passa ai controlli di pubblicazione senza simulare una mutazione. Una richiesta mista conserva la dipendenza fra le clausole. Una revisione, se ammessa, resta interna alla singola capacità e segue [C18-07](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/18-gateway.md). Un fatto mancante non diventa vero cambiando fornitore.

### Esempi di capacità consumate

| Situazione | Percorso atteso | Contributo potenziale del modello |
|---|---|---|
| «Confermo» su proposta univoca valida con forma ammessa | Riesame nativo e proprietario | Zero inferenze se il controllo riconosce esattamente il comando |
| «Quanto ho corso questa settimana?» con fonte identificata | Lettura aggregata di sessioni ammesse | Eventuale disambiguazione fra durata e distanza. Nessuna ricostruzione dalla cronologia |
| «Non martedì, intendevo solo questo giovedì, fammi vedere» | Vista, interpretazione se necessaria, anteprima | Identificare correzione, portata e sola anteprima. Mai eseguire per somiglianza con uno spostamento |
| «Mio fratello ha venduto la sua macchina fotografica, la mia ce l'ho ancora» | K43–K44 per i frammenti ammissibili | Individuare due soggetti e due oggetti senza trasferire la vendita al proprietario sbagliato |
| «Come chiamavo il progetto di cui parlavamo a giugno?» | Cercare fonti ammesse, risolvere eventuali revisioni | Encoder solo se la ricerca libera necessita della parafrasi, poi eventuale generazione |
| Uno strumento futuro registra un valore tipizzato | K43 con mappatura ammessa e chiave produttore | Zero inferenze per associare un campo già qualificato |
| «Se la sala si libera avvisami qui, non cambiare nulla» | Separare verifica attuale, condizione futura, canale e divieto | Proposta di interpretazione. Nessun avviso dichiarato attivo senza accettazione del titolare |

## 3. Decisioni che costano di più da cambiare

| Cambio | Impatto previsto | Come limitare il rischio |
|---|---|---|
| Sostituire pesi dietro lo stesso contratto | Medio | Nuova impronta, compatibilità, qualifica per lingua, riferimento precedente conservato |
| Passare da esterno a locale per P2 Home | Medio–alto | Nuova destinazione e adattatore qualificato, controlli di zona, costo locale, arresto, motivi di chiusura e disponibilità. Il codice attuale distingue laboratorio e Home. |
| Da un generatore unico a più specialisti per clausole | Alto | Mantenere grafo e responsabilità della regia. Vietare la scomposizione di correzioni e condizioni inseparabili. |
| Cambiare encoder dopo aver persistito i vettori | Alto e proporzionale al volume | Generazioni parallele dell'indice, ricostruzione dai soli originali ammessi, verifica di copertura, ritiro e rollback senza riaprire sorgenti vietate |
| Passare da pesi separati a base condivisa con LoRA | Medio–alto | Mappare compatibilità, cache, versione e regressioni per adattatore. Prevedere ritorno a pesi indipendenti. |
| Politica statica verso selettore appreso | Medio, alto se prende potere sui permessi | Limitare l'apprendimento all'ordinamento delle opzioni già ammesse e mantenere una scelta fissa ripristinabile |
| Scrivere fatti personali nei pesi condivisi | Incompatibile con questa proposta | Conservare i fatti nei proprietari aggiornabili e revocabili. Nessun addestramento su chat o profili reali nel ciclo qui proposto. |

## 4. Perché la scelta adattiva resta interessante ma condizionata

Il [confronto H18](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/42-high-level-design/18-modelli.md) del candidato storico contava 48 turni di sviluppo e 32 aggiunti, una sola esecuzione per caso e configurazione. Il costo è una stima API complessiva per quel set. I p95 sono i due gruppi nell'ordine sviluppo e aggiunte.

| Configurazione storica | Conformi su 80 | USD stimati | p95 in secondi |
|---|---:|---:|---|
| Luna | 68 | 0,0048707 | 2,95 / 1,49 |
| Terra | 74 | 0,0270710 | 2,90 / 1,92 |
| Sol | 78 | 0,0326800 | 1,80 / 1,11 |
| Adattiva | 78 | 0,0204633 | 1,96 / 1,38 |

Adattiva e Sol hanno lo stesso totale ma risultati diversi nei due gruppi, 47+31 e 48+30. La prima riduce la stima di circa il 37,4% rispetto a Sol e ha attese p95 superiori. Il vantaggio economico rispetto a Sol non è un vantaggio rispetto a Luna. L'evidenza riguarda una strategia applicativa e una distribuzione specifica di esempi. Non dimostra che un router addestrato produrrebbe un ulteriore guadagno, né che un server dedicato costerebbe meno.

**Regola economica da portare nel 53.** Calcolare per periodo il costo totale di capacità riservata, energia, servizio, manutenzione, addestramento ammortizzato, chiamate esterne, tentativi e correzioni. Dividere per incarichi validi conclusi, distinguendo gli esiti di chiarimento dovuti dalle richieste di chiarimento evitabili. Se i costi fissi aggiuntivi sono F e il risparmio marginale netto per incarico eleggibile è s, la soglia teorica è F/s solo quando s è positivo e la capacità basta. Con un nuovo scaglione GPU ricalcolare. Non dividere per gli utenti registrati.

**Concorrenza.** La stima di carico per capacità dipende da richieste per secondo, quota che usa la capacità e numero medio di tentativi condizionato all'uso. Aggiungere attività in background e picchi. Stimare tempi di prefill e decodifica, memoria del contesto, isolamento e annullamento. Un'unica replica può condividere i pesi tra richieste distinte. L'eventuale replica ulteriore o la divisione di un modello fra dispositivi risolvono problemi diversi. Non progettare un processo o una LoRA per utente. Il PC di sviluppo non dimensiona il server.

## 5. Che cosa dovrebbe aprire un esperimento

Applicare la [qualificazione C25](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/25-qualificazione.md), mantenendo separate prove di correttezza, confronto tra alternative e via libera al prodotto. Nessuna esecuzione è stata avviata nel 48.

### Priorità 1 · recupero, protocollo B

- Riprendere il difetto storico su revisione corrente con soggetti omonimi, rettifica, acquisto e vendita, citazione, revoca selettiva e varianti temporali. Costruire gli insiemi alternativi sufficienti prima di osservare la risposta.
- Se il materiale autorizzato si perde in ricerca iniziale, confrontare lessicale ed esatto con aggiunta di BGE, poi sostituire solo l'encoder con Qwen3 Embedding. Bloccare la dimensione finale del contesto e il generatore. Riordinare solo se necessario.
- Per ogni passaggio rilevare la quota di bisogni per cui resta almeno un insieme completo. Contare a parte le informazioni indisponibili, gli errori di soggetto, le prove obsolete e le esclusioni corrette. Una fuga di dati prima della risposta è già un fallimento.
- Se il risultato è errato anche consegnando tutte le prove giuste, fermare l'ottimizzazione del recupero su quel difetto. Se una regola di validità lo corregge, conservarla. Se resta un problema linguistico passare alla comprensione.

### Priorità 2 · significato, protocollo A

- Iniettare la proposta corretta nel solo ambiente di valutazione futuro. Se il proprietario o il validatore sbaglia, il confronto fra modelli non risolve il difetto.
- Per le occorrenze con errore linguistico vero confrontare il riferimento già qualificato con Qwen3.5 2B, Gemma 4 E2B e Qwen3.5 4B senza training. A parità di contenuto e controlli, dichiarare confronto di composizioni se cambia pure l'adattatore.
- Misurare correttezza congiunta di atto, soggetto, ancoraggi, portata e legami, oltre alla forma. Separare rifiuto, mancata chiamata, chiamata indebita, chiarimento, troncamento e versione superata. Una sola azione vietata osservata blocca il percorso interessato.
- Aprire GLiNER solo sugli errori di estrazione ripetitivi. Aprire FunctionGemma solo quando il contratto ristretto è traducibile in una funzione senza perdere prove. Aprire una LoRA solo quando i difetti residui sono ripetibili, gli esempi validabili e il beneficio atteso supera i costi di mantenerla.
- La revisione mirata è un'alternativa della politica, non una seconda chance gratuita. Misurare esiti corretti persi e recuperati sull'intera distribuzione. Non aggiungerla al ramo Home fissato senza cambiare e qualificare il contratto operativo.

### Priorità condizionata · piano, protocollo C

Si apre solo se, con interpretazione e verificatore corretti, il piano è instabile, produce cambi superflui o manca soluzioni. Variare il perimetro di ricerca a motore e tempo costanti prima di sostituire il solver. Questo problema non fornisce un motivo per addestrare un modello di dialogo.

## 6. Passaggio al 49 e criteri per chiudere la ricerca

Il 49 deve poter preparare due famiglie di dati indipendenti. La prima contiene piccole storie complete con grafo delle fonti, revisione, ritiro e insiemi sufficienti. La seconda contiene enunciati e contesto minimo ammesso con strutture dei tre profili. Una sola storia può collegare le due famiglie ma deve mantenere la stessa partizione per prevenire contaminazione.

| Campo da progettare | Scopo |
|---|---|
| Identità della famiglia, lingua di origine, variante, data simulata, zona | Separare casi indipendenti da traduzioni e continuazioni |
| Stato iniziale, persona sintetica, ramo, versione, mandato e scopo | Riprodurre il problema e riconoscere ciò che non va esposto |
| Prove ammesse, controprove, riferimenti esclusi, gruppi sufficienti alternativi | Attribuire la perdita allo stadio corretto |
| Frammenti, legami, profilo e risultato atteso, varianti equivalenti | Valutare la semantica senza imporre una singola frase |
| Effetti richiesti, consentiti e vietati, ricevuta e stato finale attesi | Verificare anche la mancata esecuzione e la deduplica |
| Generatore, revisore, diritti d'uso, versione e partizione | Scartare casi ambigui e impedire che il test riservato diventi training |

Usare [MASSIVE](https://arxiv.org/abs/2204.08582) come confronto per intenzioni e slot multilingui e [APIGen](https://arxiv.org/abs/2406.18518) come metodo di verifica. Valutare separatamente diritti e compatibilità di ogni dataset. Nessun corpus esterno sostituisce le regole su sessioni, rami e cancellazioni di Dante.

Separare sviluppo, regressioni note e famiglie riservate. Le traduzioni e le correzioni della stessa storia restano insieme. Definire le soglie e la numerosità solo dopo aver stabilito il miglioramento utile e la variabilità, come prescrive C25-04. Non fissare un fabbisogno di migliaia di chat a priori. Valutare la curva di apprendimento per famiglie indipendenti esclusivamente dopo l'autorizzazione alla fase sperimentale.

**Esito dello screening.** Nessuna decisione di prodotto è necessaria per progettare il 49. Rimangono aperti il vantaggio incrementale del recupero semantico, la capacità minima per i tre profili e il punto di pareggio del servizio. Ritornare sull'addestramento da zero, sul router appreso o su più adattatori solo se le alternative semplici lasciano un difetto misurato. L'ordine successivo proposto resta 49, 50, 53, 51, 52. Il 48 non attiva alcuna di queste fasi.
