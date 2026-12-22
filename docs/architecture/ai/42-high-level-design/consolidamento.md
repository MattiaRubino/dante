# Dante AI · Consolidamento architetturale H01–H26

[Indice 42](README.md) · [Decisioni del 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [Rettifica delle sei voci](convergenza.md#decisioni) · [Evidenze](consolidamento-fonti.md) · [Profili del 43](../43-low-level-design/profili-operativi.md)

**22 dicembre 2026 · Penultima revisione di progetto.** Punto di partenza [710da92be](https://github.com/MattiaRubino/dante/commit/710da92be5b602e5506a0850f96d695c21c3ccf4). Il 41 conserva la scelta del prodotto e i motivi. Per le sei voci rettificate valgono gli indirizzi già concordati. Riferimenti applicativi verificati per questa revisione, [main a 950384e7c](https://github.com/MattiaRubino/dante/commit/950384e7c899c0054c5eb50641e62151610f2fac) e [candidato AI a d4ccaf605](https://github.com/MattiaRubino/dante/commit/d4ccaf6051fa393036eed984ce6afce52e7f68d5). I percorsi del candidato non sono acquisiti automaticamente in main. Questa revisione sceglie i meccanismi iniziali per i percorsi descritti. Il 43 li specifica e conserva i precedenti identificativi di contratto e accettazione. La base applicativa resta da selezionare e qualificare per la consegna.

## Percorso unico

Il server Dante coordina i moduli. La chat è uno degli ingressi. Il proprietario del dato mantiene le sue regole operative. Ogni clausola attraversa solo gli stadi che le servono. Una domanda semplice può terminare alla lettura. La richiesta “sposta questa solo se indispensabile e poi avvisami qui” obbliga invece a distinguere oggetto, risultato del confronto, mandato, applicazione effettiva e seguito. Le diramazioni sotto descrivono questo secondo caso.

```mermaid
flowchart TD
  A["Clausole e correzioni"] --> B["Vista e prove ammesse"]
  B --> C{"Serve una modifica?"}
  C -->|No| D["Esito della lettura"]
  C -->|Sì| E["Piano e controfattuale"]
  E --> F{"Base e potere validi?"}
  F -->|No| G["Chiarimento o limite"]
  F -->|Sì| H["Commit del proprietario"]
  H --> I["Ricevuta nativa"]
  H --> J["Card locale o obbligo"]
  J --> K{"Consegna differita?"}
  J --> M["Risposta per clausola"]
  K -->|Sì| L["Tentativo e riconciliazione"]
  D --> M
  G --> M
  I --> M
  K -->|No| N["Riscontro locale"]
  L --> O["Stato aggiornato"]
  N --> O
```

Il ramo differito può proseguire dopo la risposta iniziale. La risposta distingue obbligo registrato, consegna provata e stato ignoto. Se il mandato richiede una conseguenza indivisibile, concludere entrambe le parti nello stesso commit locale o dichiarare prima il limite. Nessun servizio esterno viene incluso per finzione in una transazione PostgreSQL.

<a id="impatto"></a>

## Tre scelte con costo di cambio elevato

| Punto | Scelta per il progetto | Vincolo che può impedire il rilascio | Passaggio oneroso da evitare |
|---|---|---|---|
| Disponibilità e necessità | [Guardia condivisa per radice e protocollo per le scritture a più commit](../43-low-level-design/protezione-temporale.md). Conservare CAS e isolamento esistenti. | Uno scrittore può modificare la base senza incontrare il controllo comune, oppure la fonte esterna non garantisce il predicato. | Aggiungere dopo il rilascio una protezione soltanto nella chat. Richiederebbe riallineare scrittori, manutenzione, vecchie versioni e competizione fra sessioni. |
| Incarico, effetto e costo | [Identità autonome e transazione del proprietario](../43-low-level-design/incarichi-ricevute.md). Outbox solo per il seguito differibile. Un solo registro autorevole per quota. | Un altro ingresso può confermare senza registrare il seguito, oppure un tentativo non è riconoscibile dopo cancellazione o cambio versione. | Ricostruire a posteriori impegni e spese dalla cronologia o sostituire il registro con lavori in corso senza ricevere le prove tardive. |
| Ripristino selettivo | [Registro indipendente minimo e isolamento conservativo](../43-low-level-design/riapertura.md). Ammessa riapertura parziale. | Mancano copertura fino alla perdita, prova di esclusione del vecchio esecutore o possibilità di interpretare i record. | Installare il registro dopo il guasto. Le informazioni successive al punto recuperato potrebbero essere già perdute. |

**Interazione fra i tre punti.** La revisione Temporal evita di applicare un confronto obsoleto. La ricevuta dimostra cosa è stato applicato nella storia corrente. Il registro indipendente impedisce che una storia ripristinata autorizzi nuovamente un effetto incerto. Nessuna delle tre prove sostituisce le altre. Se la copia precede il commit non si può dedurre lo stato dell’agenda da una fattura o da un avviso.

<a id="capitoli"></a>

## Tracciamento dei 26 capitoli

La prima colonna porta al capitolo HLD. L’ultima apre il profilo tecnico del 43, con contratti, vincoli e comportamento ridotto. Una verifica sul ramo di consegna non equivale a una domanda di prodotto.

| Capitolo | Scelta di progetto | Verifica residua e profilo LLD |
|---|---|---|
| [H01 · Perimetro](01-sistema.md#h01) | Comporre esiti distinti per clausola. | [Verificare il sottoinsieme esposto da ogni superficie.](../43-low-level-design/profili-operativi.md#h01) |
| [H02 · Qualità](01-sistema.md#h02) | Separare invarianti assoluti e misure di servizio. | [Versionare popolazione, ambiente e fonte di ogni misura.](../43-low-level-design/profili-operativi.md#h02) |
| [H03 · Distribuzione](01-sistema.md#h03) | Server autorevole, client sostituibili, destinazioni profilate. | [Inventario effettivo di endpoint, cache e credenziali.](../43-low-level-design/profili-operativi.md#h03) |
| [H04 · Responsabilità](01-sistema.md#h04) | Un proprietario per mutazione nel monolite. | [Associare i moduli logici alle interfacce del ramo di consegna.](../43-low-level-design/profili-operativi.md#h04) |
| [H05 · Incarico](05-lavoro.md) | Ricevuta autonoma e una pubblicazione privata. | [Verificare epoche, presa e disponibilità del pannello.](../43-low-level-design/profili-operativi.md#h05) |
| [H06 · Regia](06-orchestrazione.md) | Dipendenze esplicite e correzione localizzata. | [Inventariare le operazioni native realmente disponibili.](../43-low-level-design/profili-operativi.md#h06) |
| [H07 · Interpretazione](07-comunicazione.md) | Profili chiusi e validazione semantica sul testo originale. | [Qualificare il sottoinsieme di schema di ogni adattatore.](../43-low-level-design/profili-operativi.md#h07) |
| [H08 · Contesto](08-contesto.md) | Vista versionata e budget per destinazione. | [Verificare il rendering del client e il conteggio reale.](../43-low-level-design/profili-operativi.md#h08) |
| [H09 · Memoria](09-memoria.md) | B+C per classi, dipendenze e rettifiche per campo. | [Convalidare migrazione, propagazione e durata per classe.](../43-low-level-design/profili-operativi.md#h09) |
| [H10 · Ricerca](10-ricerca.md) | Accesso nativo e testo prima della ricerca vettoriale. | [Verificare copertura e invalidazione di ogni fonte.](../43-low-level-design/profili-operativi.md#h10) |
| [H11 · Apprendimento](11-apprendimento.md) | E0 ed E1 operano con E2 reversibile e subordinato. | [Calibrare per famiglia solo con episodi confrontabili.](../43-low-level-design/profili-operativi.md#h11) |
| [H12 · Criteri](12-decisioni.md) | Equivalenza osservabile prima di ordinare. | [Definire le unità e i metodi di ciascuna famiglia.](../43-low-level-design/profili-operativi.md#h12) |
| [H13 · Piano](13-pianificazione.md) | Separare calcolo, verifica, necessità e adozione. | [Dimostrare il predicato anche per aggiornamenti concorrenti.](../43-low-level-design/profili-operativi.md#h13) |
| [H14 · Proattività](14-proattivita.md) | Separare suggerimento, avviso dovuto e interruzione. | [Configurare le superfici senza invio implicito.](../43-low-level-design/profili-operativi.md#h14) |
| [H15 · Mandato](15-autorita.md) | Controllare l’impatto materiale sulla versione corrente. | [Mappare capacità, scadenze e inversioni del dominio.](../43-low-level-design/profili-operativi.md#h15) |
| [H16 · Esecuzione](16-esecuzione.md) | Un responsabile dell’avanzamento e un’identità per effetto. | [Dimostrare esiti e recuperabilità a ogni confine.](../43-low-level-design/profili-operativi.md#h16) |
| [H17 · Integrazioni](17-integrazioni.md) | Abilitare per operazione e garanzia verificabile. | [Qualificare versioni, identità remote e finestre di ricerca.](../43-low-level-design/profili-operativi.md#h17) |
| [H18 · Modelli](18-modelli.md) | Selezione ibrida per capacità, costo e destinazione. | [Qualificare la composizione reale e i limiti del provider.](../43-low-level-design/profili-operativi.md#h18) |
| [H19 · Persistenza](19-dati.md) | PostgreSQL canonico e protezione comune per il predicato. | [Chiudere l’inventario SQL e i privilegi sul ramo scelto.](../43-low-level-design/profili-operativi.md#h19) |
| [H20 · Accesso](20-sicurezza.md) | Controlli separati per acquisire, trasformare e mostrare. | [Verificare ruoli e percorsi effettivi inclusi log e backup.](../43-low-level-design/profili-operativi.md#h20) |
| [H21 · Capacità](21-server.md) | Riservare risorse ai controlli e ai figli transazionali. | [Dimensionare sul server effettivo e durante aggiornamenti.](../43-low-level-design/profili-operativi.md#h21) |
| [H22 · Risorse](22-economia.md) | Una sola contabilità per quota e una prova per tentativo. | [Qualificare tariffa e saldo iniziale senza doppi conteggi.](../43-low-level-design/profili-operativi.md#h22) |
| [H23 · Diagnosi](23-diagnosi.md) | Spiegazione da fatti e metriche per obbligo. | [Ispezionare i dati effettivamente esportati e gli allarmi.](../43-low-level-design/profili-operativi.md#h23) |
| [H24 · Continuità](24-continuita.md) | Riaprire per capacità con prove esterne al guasto. | [Qualificare indipendenza, durata e tempi reali di recupero.](../43-low-level-design/profili-operativi.md#h24) |
| [H25 · Qualificazione](25-valutazione.md) | Tre soli confronti condizionali. | [Collegare ogni requisito alle asserzioni esistenti prima di aggiungerne.](../43-low-level-design/profili-operativi.md#h25) |
| [H26 · Evoluzione](26-evoluzione.md) | Un proprietario attivo anche durante la migrazione. | [Verificare il primo dato incompatibile e l’ultimo lettore residuo.](../43-low-level-design/profili-operativi.md#h26) |

<a id="confronti"></a>

## Filtro delle alternative

L’asterisco nella tabella identifica esclusivamente un confronto che richiede evidenza comparativa se il problema emerge. Non avvia prove. Il riferimento storico resta il [filtro del 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#filtro-prove).

| Confronto | Condizione per aprirlo | Confronto controllato e criterio di arresto |
|---|---|---|
| ∗ A · [Comprensione](../43-low-level-design/25-qualificazione.md#c25-05) | La struttura corretta fornita direttamente al sistema funziona, ma il modello continua a perdere clausole, negazioni o portata con evidenze corrette. | Cambiare il solo modello ammesso sullo stesso interprete. Poi misurare, a parità di modello e prima proposta, la revisione mirata con accesso alla clausola originale. Contare correzioni, nuovi errori e costo su tutta la popolazione. Se il problema è nel risolutore o nella vista correggere quello. |
| ∗ B · [Recupero](../43-low-level-design/25-qualificazione.md#c25-06) | Una prova lecita completa esiste e viene persa nel recupero o nel taglio finale. | Accesso esatto e testuale contro aggiunta di vettori esatti e fusione a stesso budget finale. Riordinare solo se il gruppo sufficiente esiste già nei candidati e si perde dopo. Una rettifica obbligatoria va collegata prima del taglio. Nessun rimedio vettoriale per permessi o fonti mancanti. |
| ∗ C · [Piano](../43-low-level-design/25-qualificazione.md#c25-07) | Il verificatore è corretto ma il perimetro di ricerca causa modifiche superflue, instabilità o mancate soluzioni. | Confrontare riparazione locale, espansione progressiva e ricerca congiunta con stesso motore, vincoli, tempo totale e verifica a oggetto fisso. Un esito ignoto non dimostra impossibilità. Conservare il percorso più semplice che soddisfa il criterio prefissato. |

Le [undici alternative condizionate](26-evoluzione.md) non entrano nella configurazione iniziale. DBOS e Temporal/Restate competono per il governo dello stesso avanzamento. Timefold può cambiare il generatore conservando il verificatore. Archivio vettoriale dedicato e HNSW/IVFFlat riguardano rispettivamente isolamento del carico e costo di ricerca. Un grafo dedicato richiede percorsi non sostenibili dalle relazioni attuali. Cedar richiede una divergenza delle decisioni di accesso. Il predittore personale richiede evidenza libera comparabile. Routing appreso, LiteLLM e vLLM/SGLang intervengono su selezione, trasporto e servizio del modello. Un limite in uno di questi tre livelli non giustifica automaticamente gli altri due.

**Qualificazioni ordinarie.** Copertura degli scrittori, deduplica, controllo permessi, funzionamento della migrazione, latenza sul server, ripristino e verifica dei canali sono obblighi di correttezza o esercizio prima di offrire il percorso. Non sono biforcazioni architetturali da scegliere tramite esperimenti.

## Riesame congiunto dei casi

Le [50 varianti](../43-low-level-design/raccordi-casi.md) restano collegate agli scenari originari. La tabella indica i punti che possono produrre risposte contraddittorie attraversando più capitoli. È un esame documentale.

| Varianti | Incrocio | Risoluzione richiesta |
|---|---|---|
| V01–V05 | Chat, ammissione e identità | Conservare lo spazio di identità storico, respingere l’epoca ritirata, ritrovare autonomamente l’incarico. Dichiarare la lettura riuscita separatamente dall’avviso ancora necessario. |
| V06–V08 | Interpretazione, vista, mandato | Rifiutare campi di autorità inventati, rispettare la correzione a sola anteprima e preservare la durata comprensiva di preparazione. |
| V09–V13 | Memoria, diritti e apprendimento | Valore assente distinto da permesso, eccezione applicata solo nel suo intervallo, provenienza indipendente per il riuso e scelta effettiva per E2. |
| V14–V17 | Tempo, esterni e piano | Disambiguare offset, includere eccezioni spostate ed errori parziali, invalidare la necessità anche per alternative fuori dalla destinazione. |
| V18–V21 | Stop e conseguenze remote | Distinguere presa in carico, esito e annullamento. Nuovo controllo dei diritti anche su retry deduplicabile. Risultato distinto per conseguenza. |
| V22–V24 | Tentativi e costo | Una lavorazione remota può avere più componenti di costo. Ricomporre prove, duplicati e rettifiche senza sommarne le versioni. |
| V25–V27 | Tempo e diagnosi | Distinguere scadenze esigibili da letture valide, data del fatto da data di conoscenza e decisione logica da visibilità effettiva. |
| V28–V30 | Continuità e cambio di versione | Prima isolare, poi verificare il lettore e solo dopo riprendere. Una prova tardiva può aggiornare i fatti senza autorizzare il vecchio worker. |
| V31–V50 | [Cicli e continuità](cicli-automazioni.md) | La storia del lavoro attraversa i processi. Un divieto di espansione lascia disponibili controllo, riscontro e seguiti ancora autorizzati. |

**Esito della penultima revisione.** Nessuna delle sei voci richiede una nuova scelta generale del titolare. Restano da qualificare contratti effettivi del ramo destinatario, autorizzazioni e destinazioni configurate, capacità, tariffe, tempi e conservazione per famiglia. Questi limiti sono elencati nel [registro del 43](../43-low-level-design/README.md#dipendenze). La [revisione integrata](architettura-integrata.md) e il [piano 44](../../../workstreams/44-implementation-plan/README.md) sono successivi a questo checkpoint. Nessuna modifica applicativa o prova eseguita nel ramo di ricerca.
