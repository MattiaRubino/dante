# Dante AI · Revisione di convergenza di 41, 42 e 43

[Scelte concordate](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [Mappa H01–H26](README.md#indice) · [Regole comuni del 43](../43-low-level-design/raccordi.md) · [Varianti dei casi](../43-low-level-design/raccordi-casi.md) · [Evidenze e codice](convergenza-fonti.md)

**22 dicembre 2026 · Revisione progettuale.** Base di ricerca [9e2c07458](https://github.com/MattiaRubino/dante/commit/9e2c0745812d0e7c1a48d319e370622250f1b8e5). Il 41 conserva le decisioni approvate e la storia delle alternative. Il 42 stabilisce cosa deve rimanere vero quando si compongono i componenti. Il 43 precisa le regole applicative. Questa revisione non autorizza il rilascio, non sostituisce le fonti di dominio e non introduce il piano 44.

**Aggiornamento.** Il [consolidamento](consolidamento.md) completa questa prima analisi. I profili del 43 specificano ora il meccanismo iniziale per i tre punti ad alto impatto. Per le sei voci vale la [rettifica](#decisioni).

**Giudizio.** Mantengo monolite modulare sul server, PostgreSQL, servizi proprietari del dato, percorsi nativi e inferenza ibrida. I rischi emersi si concentrano nelle transizioni fra due responsabilità. Aggiungere ora un secondo orchestratore, un archivio di verità parallelo o un agente autonomo per ogni capitolo aumenterebbe i punti nei quali un fatto può essere contato, autorizzato o eseguito due volte.

Il disegno copre le famiglie previste. La precisione tecnica varia molto. Per esempio H05 e H07 definiscono un avviso singolo nei dettagli, mentre la pianificazione di un programma intero richiede ancora regole di equivalenza specifiche del metodo adottato. Il 43 è utilizzabile per scomporre il lavoro e riconoscere un comportamento scorretto. Non è ancora una specifica fisica completa di ogni operazione.

<a id="risultati"></a>

## Problemi individuati e risoluzioni proposte

| Punto | Come si rompe | Correzione in questa revisione | Limite residuo |
|---|---|---|---|
| 1 · H05, H06, H07 | Le righe di ammissione di C05-04 si sovrapponevano. Con una semplice domanda e fonte incompleta si poteva confondere UNKNOWN della lettura con UNRESOLVED di un avviso mai chiesto. | [Precedenza del ramo](../43-low-level-design/raccordi.md#ingresso) e correzione della tabella di C05. L’assenza del solo termine è irrilevante se la condizione riconosciuta è già falsa. | Il nuovo compositore deve conservare l’intenzione originaria quando al dominio arriva solo una parte. |
| 2 · H05, H16, H19 | Un identificatore corretto nella chat può essere insufficiente per due conversazioni, una cancellazione o un retry tardivo. | Separati ingresso, clausola, effetto e tentativo. [Due protezioni per le riconsegne tardive](../43-low-level-design/raccordi.md#ingresso) con comportamento chiuso se entrambe mancano. | Scegliere per canale finestra e supporto fisico. Nessuna chiave universale ricavata dallo storico. |
| 3 · H07, H15, H18 | Il profilo di avviso non rappresenta una modifica. L’esempio C18 rimandava a un nome di contratto di movimento senza definirlo nel 43. | [Profilo limitato al movimento singolo](../43-low-level-design/raccordi.md#interpretazione) con campi, cardinalità, fonte, residui e divieti, richiamato nello stesso esempio. | Restano schemi eseguibili per gli altri tipi di azione e adattamenti dei modelli. |
| 4 · H08–H11, H20 | Una sintesi o una nuova indicizzazione potrebbe riutilizzare dati eliminati. Una pausa storica non impostata potrebbe essere letta come consenso a nuovi usi. | [Matrice delle fonti](../43-low-level-design/raccordi.md#fonti), controllo delle basi indipendenti e compatibilità di C09-08. | Scelta per famiglia dei dati ammessi e delle durate. |
| 5 · H09, H12, H13 | Un dato valido a una certa ora può non esserlo per la giornata intera. Un intervallo valido sul quadrante può durare diversamente in tempo trascorso. | Distinte domanda puntuale e giornaliera, [intervalli, ricorrenze e copertura](../43-low-level-design/raccordi.md#tempo). | Il percorso candidato mantiene i rifiuti sui casi non supportati. |
| 6 · H14, H21, H23 | Sette verifiche dovute non implicano sette avvisi. Nessuna finestra osservata non prova che nessuna si sia mai liberata. | [Due denominatori e tempo di conoscenza](../43-low-level-design/raccordi.md#misure). Uno stesso obbligo non viene ricontato all’arrivo della prova. | Cadenza e promessa da comunicare per famiglia. |
| 7 · H16, H17 | Il testo contemplava un lavoro remoto accettato ma il diagramma saltava direttamente a effetto, mancata applicazione o incertezza. | Aggiunto `PendingRemote` a [C16-02](../43-low-level-design/16-ripresa.md#c16-02), con esiti parziali e stop separato. | I riferimenti interrogabili e il loro orizzonte dipendono dal destinatario. |
| 8 · H16–H18, H24 | La ripetizione idempotente poteva essere letta come azione sempre lecita dopo timeout. Se il primo invio non arriva, il secondo potrebbe essere la prima esecuzione. | [Lettura di stato prima di tutto](../43-low-level-design/raccordi.md#uscite). Eccezione circoscritta a protocollo qualificato con autorizzazione e condizioni ancora valide. | Senza prova, sola riconciliazione. |
| 9 · H18, H21–H22 | Un limite sul client non dice quali ripetizioni un intermediario o un servizio differito effettui. | [Unità e responsabilità di conteggio](../43-low-level-design/raccordi.md#risorse). Distinguere verifiche, generazioni, uscite e costi effettivi. | Qualificare ogni composizione reale prima dell’uso. |
| 10 · H21, H24, H26 | “Scartare i lavori scaduti” poteva cancellare la sola prova di un invio possibile. Un nuovo worker potrebbe far ripartire un incarico su una storia incompleta. | Corretto [C21-05](../43-low-level-design/21-capacita.md#c21-05). La perdita di storia richiede H24 prima del trasferimento H26 e della ripresa H16. | Servono protezione indipendente oppure isolamento più ampio e riapertura assistita. |

**Riscontro sul catalogo.** I 180 identificatori dei contratti C05–C26 sono distinti e compaiono nel materiale di accettazione, anche nelle tabelle di raccordo. I 484 ID di caso sono distinti. Le 30 nuove varianti precisano 29 casi esistenti. La presenza di un riferimento non dimostra l’adeguatezza dell’asserzione futura. La qualificazione di un’implementazione richiede la mappa alle prove reali del ramo destinatario.

Queste conclusioni includono divergenze fra disegno e candidato intenzionalmente circoscritto. Non rappresentano dieci difetti riprodotti in produzione. Per ogni questione è disponibile una [variante che renderebbe osservabile la differenza](../43-low-level-design/raccordi-casi.md).

<a id="struttura"></a>

## Come semplificare senza togliere capacità

### Quale percorso serve davvero

| Richiesta | Percorso sufficiente | Cosa si evita |
|---|---|---|
| «Quanto tempo ho libero?» con parametri già risolti | Lettura nativa del dominio, copertura e risposta tipizzata. | Nessun lavoro durevole, solver generale o ricerca vettoriale obbligatoria. |
| «Se non c’è spazio, controlla fino alle 14» | Stessa lettura. Solo con condizione vera, capacità e scelta valida, ammissione di un monitoraggio. | Nessuna inferenza ripetuta a ogni controllo della fascia e nessun canale esterno implicito. |
| «Sposta solo questa» | Identità dalla vista, controllo dell’ambito, differenze, eventuale conferma e servizio nativo. | Nessuna elaborazione dell’intero programma se non vi sono dipendenze o richieste di necessità. |
| «Dimmi se sto migliorando» | Chiarire il criterio solo se cambia l’esito. Dati di sessione, copertura e stima comparabile. | Nessun aggiornamento automatico delle preferenze dalla sola analisi. |
| «Non usarlo più» | Comando di controllo sul bersaglio risolto, blocco e propagazione. | Nessun modello o budget a pagamento necessario per esercitare un controllo già identificato. |
| «Riorganizza la settimana con queste regole» | Piano candidato, analisi delle alternative, validatore indipendente, mandato ed effetti autorizzati. | Nessun solver separato per ogni fase e nessuna promozione da testo generato a comando. |

### Cosa unificare e cosa deve rimanere separato

| Argomenti dei capitoli | Un solo punto di responsabilità | Separazione indispensabile |
|---|---|---|
| H05, H06, H16 | Regia per le dipendenze logiche e un solo responsabile dell’avanzamento durevole quando serve. La lettura conclusa nel turno resta leggera. | Stato del turno, promessa e conseguenze. Un turno fermato può avere una spesa incerta. |
| H07, H08, H18 | Un contratto semantico per compito, adattato al provider. Un’unica proiezione finale controllata al confine. | Regole di validità del modello, verità del dominio e facoltà di mostrare la risposta. |
| H08, H09, H10, H19 | Identità e revisioni delle fonti riusate nella ricerca, consolidamento, ritiro e ricostruzione. Un indice è derivato. | Le fonti conservano i proprietari originari. Una sintesi non acquisisce autorità propria. |
| H11, H12, H13 | Un criterio versionato dal dominio e un verificatore riusabile dai generatori di piani. | Evidenza statistica, valore per la persona, vincolo rigido e autorizzazione. |
| H14, H15, H20 | Un controllo dell’occasione di contatto, con decisioni di accesso riusabili e verifica finale sulla superficie. | Una card nel pannello, una notifica invasiva e una divulgazione a terzi hanno conseguenze diverse. |
| H16, H17, H18, H22 | Riferimenti correlabili alle uscite e ai tentativi, un solo proprietario del consumo per dimensione. | Un invio verso il modello non è un’operazione di calendario. Un costo non è una ricevuta dell’effetto. |
| H21, H23–H26 | Stessa identità di composizione per capacità, misurazione, qualifica e rientro. | Il monitoraggio non sostituisce la ricevuta. Una configurazione nota non è necessariamente qualificata. |

Non creare una tabella universale con lo stato di tutto, una transazione per ogni passaggio logico, un motore di workflow parallelo o un secondo archivio contenente tutte le chat. Iniziare con funzioni e moduli separabili. Rendere durevoli i fatti necessari a onorare un impegno, contenere un rischio o dare seguito a un controllo richiesto.

<a id="copertura"></a>

## Esame iniziale dei 26 capitoli

La tabella conserva il quadro della prima revisione. Per le risposte introdotte nel giro successivo e i soli vincoli ancora da qualificare consultare il [tracciamento dei 26 capitoli](consolidamento.md#capitoli). H01–H04 sono riuniti nel documento di sistema. I contratti numerati del 43 iniziano da H05.

| Capitolo | Vincolo da conservare | Oggetto individuato nella prima revisione |
|---|---|---|
| H01 | Conclusione riferita all’incarico effettivo | Elenco delle capacità offerte dalla prima versione e delle relative promesse, in particolare esito parziale. |
| H02 | Dieci requisiti trasversali | Criteri osservabili per ambiente, profilo, stadio e popolazione. Non assegnare percentuali ad accessi indebiti accettabili. |
| H03 | Client, server e terzi distinti | Inventario delle destinazioni reali, identità di servizio, limiti dei dispositivi e delle proiezioni offline. |
| H04 | Responsabilità di dominio | Mappa definitiva dei package e confini transazionali nel ramo scelto, con un unico proprietario per mutazione. |
| H05 | Impegno autonomo, interrogabile e arrestabile | Supporto materiale della ricevuta e durata della protezione delle richieste tardive per ciascun ingresso. |
| H06 | Clausole, rettifiche e dipendenze | Tabella delle capacità effettivamente supportate e itinerario per rami non risolvibili. |
| H07 | Risposta del modello validata, senza facoltà operative | Schemi eseguibili e versionati per le famiglie ammesse, incluse cardinalità e casi di rifiuto. |
| H08 | Vista presentata, contesto e limiti | Protocollo reale di revisione della vista fra dispositivi e budget effettivo di ogni configurazione. |
| H09 | Acquisizione B+C, regole adottate e ritiro | Politiche per classe, migrazione di pausa e proprietà parziali, propagazione misurabile e durata. |
| H10 | Accesso esatto prima della ricerca aperta | Lettori e prova di copertura per fonte. Allegati abilitabili solo con isolamento e ciclo di vita completo. |
| H11 | E0, E1 ed E2 con evidenza di scelta libera | Politiche di campione, obsolescenza e sospensione per famiglia. E2 resta neutro in assenza. |
| H12 | Criteri espliciti e incertezza | Regole di confronto, equivalenza e unità per ciascun obiettivo attivato. |
| H13 | Generatore separato dal verificatore | Traduzione delle regole effettive del metodo, granularità temporale e controllo dei casi limite del dominio. |
| H14 | Un’occasione, un destinatario e un canale ammessi | Default per superfici, quiete e frequenza, con significato verificabile del termine. |
| H15 | Conferma puntuale diversa dalla delega | Matrice iniziale per operazione e impatti indiretti, con scadenza e controlli di annullamento. |
| H16 | Un solo esecutore valido per avanzamento | Vincoli persistenti, acquisizione, esaurimento della coda e procedura di riconciliazione. |
| H17 | Profilo per operazione e fornitore | Per ciascuna API, capacità di lettura, idempotenza, versione, cursore, ritardo, prova e revoca. |
| H18 | Gateway sostituibile, ammissione per capacità | Configurazione risolta e qualifica per modello, strumenti, destinazione e livello di dati. |
| H19 | PostgreSQL canonico, coerenza su ogni scrittore | Dictionary destinatario, vincoli e indici, ordine dei lock, inventario degli scrittori e migrazioni espandibili. |
| H20 | Diritti attuali alle frontiere | Mappa dei ruoli effettivi e delle autorizzazioni per finalità, trasferimento, divulgazione e recupero. |
| H21 | Server dimensionato sul carico e comandi di controllo protetti | Profilo reale di concorrenza, budget di connessioni, code, memoria e limiti di servizio. |
| H22 | Costo, capacità e diritti distinti | Tariffe, precisione, riconciliazione e passaggio dalla contabilità aggregata del candidato. |
| H23 | Spiegazioni da fatti, telemetria minima | Verifica dei campi realmente esportati e delle metriche per coorte, titolarità e destinatari degli alert. |
| H24 | Interdire riapparizione e doppie uscite | Tolleranza di perdita per classe, tempi di riapertura, protezione indipendente e procedura sullo schema scelto. |
| H25 | Criteri di promozione e danni bloccanti | Collegamento alle asserzioni esistenti, casi riservati, soglia utile prima dei soli confronti necessari. |
| H26 | Compatibilità di significato e proprietario unico | Inventario dei lettori residui, formati recuperabili, prima scrittura incompatibile e ultima via sicura di rientro. |

<a id="scelte"></a>

## Quali bivi cambiano davvero l’architettura

**Tre punti di forte impatto tecnico.** La tabella registra l’analisi iniziale. Il [profilo scelto per ciascun punto](consolidamento.md#impatto) precisa quale strada seguire e cosa impedirà l’attivazione. Nessuno riapre da solo la scelta del monolite o del server.

| Punto | Come procederei | Quando cambierei soluzione | Costo del passaggio |
|---|---|---|---|
| Protezione della disponibilità e necessità H13/H19 | Conservare i controlli nativi. Censire prima tutti gli scrittori. Se non è dimostrabile una disciplina serializzabile comune, adottare la protezione per ambito di C19-04, condivisa da ogni scrittore pertinente. | Se la copertura esistente è sufficiente, non aggiungere una riga di controllo. Se l’ambito genera contesa, partizionare solo dimostrando sovrapposizione per ogni conflitto. | Alto. Richiede coordinamento tra accessi nativi, import, worker, manutenzione e versioni vecchie. |
| Conseguenze autonome e ricevute H05/H16/H22 | Proprietari applicativi distinti, transazione PostgreSQL comune per effetti locali componibili, uscita durevole per quelli differibili. Usare il registro Home come precedente entro il suo ambito. | Se il dominio non espone un’operazione componibile, il proprietario deve registrare il seguito nello stesso commit o rifiutare l’indivisibilità. | Alto. Una scrittura già confermata non viene avvolta a posteriori da un’altra transazione. Migrare chiavi e riscontri prima di eliminare le vecchie letture. |
| Ripristino selettivo H20/H24 | Protezione indipendente minima per divieti e rischio di invio dove è richiesta riapertura selettiva automatica. Se non disponibile, isolamento del perimetro dubbio e riapertura su prova. | Quando si fissano attese e perdite tollerabili, confrontare archiviazione e replica, tempi, costo e dipendenze reali. | Alto. Le prove perse nell’intervallo non si ricostruiscono installando un componente dopo il guasto. |

**Undici alternative condizionate.** Resta valida la [matrice di H26](26-evoluzione.md). DBOS e Temporal/Restate competono sul proprietario dell’avanzamento. Timefold interviene sul generatore. Archivio vettoriale dedicato e HNSW/IVFFlat risolvono problemi distinti. Cedar riguarda la coerenza delle politiche. Routing appreso, LiteLLM e vLLM/SGLang operano rispettivamente su scelta, trasporto e servizio di inferenza. Il predittore personale e il grafo richiedono evidenze differenti. Non sono undici scelte da fare adesso. Conservare il costo di uscita come criterio per riaprirle.

**Tre soli confronti esplorativi già selezionati.** [Comprensione](../43-low-level-design/25-qualificazione.md#c25-05) se l’errore persiste avendo fonti e stato corretti, [recupero](../43-low-level-design/25-qualificazione.md#c25-06) se si perde la prova lecita, [piano](../43-low-level-design/25-qualificazione.md#c25-07) se il limite nasce dallo spazio esplorato. Il censimento dei lock e la verifica di un ripristino futuro sono prove di correttezza o esercizio della soluzione scelta. Non ampliano la lista degli esperimenti comparativi.

<a id="decisioni"></a>


## Sei applicazioni di decisioni già prese

**Rettifica del 22 dicembre.** La prima revisione classificava erroneamente come scelte di prodotto da riaprire sei gruppi di dettagli attuativi. La fonte delle decisioni resta il [41, punti 2.1–2.7](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#indirizzi-prodotto) con le [tre regole e l’architettura concordata](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata). L’ultima colonna è il profilo tecnico iniziale del 42/43. I valori operativi ancora da qualificare non costituiscono nuove approvazioni del titolare.

| Ambito | Indirizzo vincolante | Applicazione iniziale e limite locale |
|---|---|---|
| Memoria · 2.1, 2.5 | B+C, riconoscimento automatico e conoscenza personale progressiva. Regole adottate distinte dalle ipotesi. | [H09–11](../43-low-level-design/profili-operativi.md#h09). Consultare un archivio su richiesta non abilita estrazione continua. Ammissione per classe e finalità. In assenza di regola specifica escludere nuova profilazione sensibile o di terzi. |
| Autonomia · 2.2 | A–D, proposta, conferma puntuale, delega circoscritta e iniziativa autorizzata. | [H15](../43-low-level-design/profili-operativi.md#h15). Comando chiaro e già sufficiente nel suo ambito senza secondo clic di rito. Un nuovo destinatario o un impatto fuori mandato blocca quella conseguenza. |
| Proattività · 2.3 | A–D, risposta, suggerimento alla visita, analisi anticipata e scoperta. | [H14](../43-low-level-design/profili-operativi.md#h14). Pannello privato per H05, una pubblicazione verificabile. Nessuna interruzione implicita. Scoperta separata dalla consegna dovuta. |
| Pianificazione · 2.4, 2.5 | A–D, orario, distribuzione, metodo, strategia. E0, E1 ed E2 complementari. | [H12–13](../43-low-level-design/profili-operativi.md#h12). Esplorare tutti i livelli. Applicare nei margini del mandato. E2 spareggia solo alternative equivalenti e reversibili, mai una scelta obbligata. |
| Dati e servizio · 2.6, 2.7 | C ibrido, dominio Dante, modelli sul server e servizi esterni ammessi. Qualità e risorse configurabili per attività. | [H18–22](../43-low-level-design/profili-operativi.md#h18). Ogni rotta richiede una destinazione ammessa. Un profilo superiore può consentire risorse maggiori, senza ampliare i diritti. PC di sviluppo, server di esercizio. |
| Continuità e durata · regole trasversali del 41 | Eliminazione selettiva, incarichi autonomi visibili e arrestabili, apprendimento da scelta documentata. | [H24](../43-low-level-design/riapertura.md). Conservazione e obiettivi di ripristino per famiglia. Nessuna presunzione di perdita zero. Bloccare solo ciò di cui mancano le prove, allargando il blocco se il perimetro è incerto. |

I tempi contrattuali, i listini, l’avatar e il trattamento documentale esteso restano fuori da questa rettifica. Il [consolidamento](consolidamento.md) distingue parametri, prerequisiti e confronti sperimentali.

## Criterio di passaggio verso il piano 44

**Aggiornamento.** Il [44](../../../workstreams/44-implementation-plan/README.md) traduce i criteri seguenti in condizioni di ingresso e attivazione per blocco. La [fotografia iniziale](../../../workstreams/44-implementation-plan/compatibilita.md) va riconciliata con la base al momento della consegna.

Per ciascuna capacità scelta serviranno una base di consegna verificata, l’autorità che governa ogni fatto, le differenze dai contratti esistenti, i profili attuativi delle decisioni confermate e una condizione di accettazione controllabile. Il [44](../../../workstreams/44-implementation-plan/README.md) ordina la consegna di capacità circoscritte nel disegno completo. Non avviare un percorso che dipende da un altro ancora indefinito senza stabilire il comportamento ridotto.

Prima di chiedere a Codex di implementare la prima capacità, completare per essa le firme definitive e i risultati negativi, la mappa dei percorsi applicativi, i vincoli fisici, lo schema di autorizzazione, la politica temporale e il criterio di rientro. Il [registro tecnico](../43-low-level-design/README.md#dipendenze) resta aperto per le parti indicate. Nessuna progettazione di dettaglio qui presentata viene scambiata per una migrazione eseguita o per una decisione commerciale.
