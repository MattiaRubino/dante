# H18 · Modelli, strumenti e selezione dei percorsi · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-routing) · [Architettura](../42-high-level-design/18-modelli.md) · [Evidenze](../42-high-level-design/15-18-evidenze.md#h18) · [Scenari](15-18-accettazione.md#ac18) · [Revisione](15-18-revisione.md)

**22 dicembre 2026 · Contratti logici.** Specifiche per la regia ibrida. [ModelAccessPort](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-implementation-baseline-final.md#L944-L968) resta il confine applicativo. L'esistenza di un tipo o di un adattatore nel repository non attiva una destinazione. Gli esempi sono profili interni illustrativi, privi di dati reali, nomi commerciali o autorizzazioni operative.

<a id="c18-01"></a>

## C18-01 · Dalla clausola alla capacità

`classify(work_revision, clauses, evidence_state, consumer, limits) → Native | Acquire | Clarify | ModelNeed | Unavailable`. Il classificatore usa dati del lavoro e categorie di evidenza. Se la classificazione stessa richiede un modello, trattarla come capacità limitata con ingresso minimo e percorso fisso per evitare una selezione ricorsiva. La prima proposta privilegia regole deterministiche.

| Domanda | Decisione prima dell'inferenza |
|---|---|
| Un comando o calcolo già risolto restituisce tutto il necessario? | Percorso nativo. Una spiegazione facoltativa non deve ritardare un avviso o bloccare una ricevuta. |
| Manca una prova acquisibile? | Tornare a H10, con bisogno specifico e budget. Non passare a un modello più costoso per supplire alla fonte. |
| Manca una scelta della persona? | Chiarire la differenza decisiva mantenendo le clausole indipendenti. |
| Occorre interpretare testo libero? | Profilo di estrazione o analisi con schema, radici delle citazioni e controllo dei divieti H07. |
| Occorre confrontare alternative? | Trasferire solo le differenze verificate di H12–13. Un confronto testuale non genera un nuovo piano adottato. |
| La capacità non è qualificata nel perimetro permesso? | Percorso ridotto effettivamente utile, esplicitato, o indisponibilità. |

Nel candidato [Task](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dispatch.py#L20-L52) distingue DIALOGUE, EXTRACTION, ANALYSIS e CONSTRAINTS. [ModelTarget](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/model_access.py#L15-L22) distingue STRUCTURED_INTERPRETATION, GENERAL_REASONING e DEEP_REASONING. Non assumere una corrispondenza uno a uno. Il [percorso Dialogue](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dialogue.py#L510-L568) prepara anche la richiesta di testo su GENERAL_REASONING. Una nuova capacità strutturata deve essere qualificata sul protocollo effettivamente usato.

Nel percorso Home un comando su una vista verificata conserva il vincolo alla presentazione corrente anche con il modello indisponibile. Il recupero dei prerequisiti usa il budget del bisogno. Una dipendenza obbligatoria assente lascia la prova incompleta. Solo una lettura ammessa che include la dipendenza può chiuderla.

**Riesame della copertura.** Il [pianificatore Home](../../../../apps/backend/src/dante/modules/chat/planner.py) distingue la risoluzione nativa dal bisogno di un modello prima dell’ammissione. Il [dialogo](../../../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) riesamina il prerequisito della politica prima della consegna e dopo il tentativo, anche se manca un testo completo. Se la decisione non è più valida, trattenere la risposta e impedire una revisione, conservando il consumo attestato. Una ripetizione interna non può usare il turno ripetuto o quelli successivi come prova di sé stessa. Il solo controllo lessicale degli stessi dati immutabili può essere condiviso nella singola proiezione Home. [Prove](../../../workstreams/44-implementation-plan/registro.md#copertura-tentativi).

<a id="c18-02"></a>

## C18-02 · Identità della configurazione e scelta

Applicare la [regola H18](../42-high-level-design/18-modelli.md#lingua-modelli). Al cambio di istruzioni ricalcolare l’identità della composizione e rivalutare il budget. Per gli interpreti richiedere un’abilitazione esplicita per la nuova impronta e lingua. Il riscontro di una ricevuta storica conserva l’identità originaria, il modello, la tariffa e il massimale senza abilitare nuovi invii.

Per ogni capacità legare alla revisione del percorso almeno i seguenti elementi.

- **Modello e servizio.** Provider o runtime del server, endpoint ammesso, regione, livello di servizio, famiglia di protocollo, modello richiesto, versione risolta se disponibile, limiti di dati e conservazione. Per inferenza gestita da Dante includere pesi, quantizzazione, tokenizer, template e motore di decodifica.
- **Comportamento.** Versioni delle istruzioni, formato della storia, profilo di input, schema e dialetto, strumenti visibili, parametri di generazione, criteri di completamento, validatore e copertura linguistica.
- **Esercizio.** Capacità attive, percorso di revisione ammesso, limiti di concorrenza, timeout, costo massimo, tariffario e requisiti di qualificazione. Separare profilo di sviluppo, profilo abilitato e destinazione inattiva.
- **Basi.** Politica di selezione, visibilità, destinatario, H08, stato dell’indice e del lettore pertinenti. Ogni revisione deve poter dire quali garanzie erano richieste. Non inserire testo personale nel catalogo delle configurazioni.

Ordine di selezione. Prima escludere le configurazioni impossibili per facoltà o affidabilità, poi ordinare le superstiti per il profilo di servizio. Rispettare la configurazione fissata quando richiesta. In caso di indisponibilità di quella configurazione il vincolo resta tale. Un piano commerciale può allargare il catalogo tecnico previsto, senza cambiare la base autorizzativa.

```text
if native result is sufficient: return native
if required facts are missing: resolve the gap before ranking models
freeze the policy revision and the bounded objective
for each configured option in deterministic priority order:
    reject inactive, unqualified or incompatible bindings
    enforce pinned route, local-only, recipient and data eligibility
    compile the permitted context for that destination
    verify schema, features, tokenizer budget and deadline
    estimate maximum admissible resource usage
    if admissible: return selected option and its projection
return no eligible route
```

Il piano è una selezione preliminare. L’uscita concreta richiede una nuova verifica di attualità e una prenotazione concorrente valida. Una configurazione già fissata non prevale su un blocco di emergenza.

**Controllo Home.** Il [selettore](../../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) confronta compiti, tariffa e configurazione dell'opzione con il catalogo qualificato. Una politica può restringere le coppie di revisione. Non può costruire un salto di ruolo. Escludere prima della serializzazione le destinazioni incompatibili per mandato, ruolo, termine o costo. Misurare il corpo per ciascuna via rimasta e ricontrollare il termine su istanti UTC. Alla presa e dopo l'attesa, ripetere il controllo di idoneità della destinazione e del passaggio fra ruoli. Il controllo finale dei byte e la prenotazione economica restano distinti. [Riscontri](../../../workstreams/44-implementation-plan/registro.md#picchi-rettifiche).

<a id="c18-03"></a>

## C18-03 · Proiezione e bilancio di contesto

Il gateway riceve una proiezione ammessa per quel destinatario. Calcolare lo spazio effettivo dopo serializzazione includendo istruzioni, delimitatori di protocollo, storia, testo, schemi, definizioni di strumenti, allegati ammessi, risultati e spazio d’uscita. Nei protocolli con vincoli combinati verificare `input_bound + output_reserve + overhead_non_incluso ≤ combined_limit`. Per limiti distinti controllare separatamente ingresso e uscita. Trattare i token di ragionamento secondo le unità della specifica configurazione. Non sommarli due volte quando sono già inclusi nell’uscita.

Una stima deve avere un limite prudente giustificato per il formato o comportare riduzione del lavoro. Quando il contesto eccede, eliminare prima materiale facoltativo conservando gruppi inscindibili, negazioni, citazioni decisive e revisione della vista. In mancanza di spazio riacquisire una proiezione più precisa o fermare la conclusione interessata. Cambiare provider richiede ricomposizione e riesame di trasferimenti cumulativi. Anche un breve riassunto può rivelare dati che la nuova destinazione non è autorizzata a ricevere.

Esempio sintetico di decisione prima del dispatch. I numeri non fissano i limiti di produzione.

```json
{
  "v": 1,
  "work": "w31",
  "revision": 3,
  "clause_refs": ["move_intent","scope_limit","panel_condition"],
  "task": "extraction",
  "profile": "intent_it_v2",
  "allowed_zone": "dante_server",
  "history_projection": "ctx-9",
  "output_contract": "single_move_interpretation_v1",
  "tools": [],
  "provider_attempts_per_invocation": 1,
  "max_invocations_for_step": 1,
  "allow_external_fallback": false,
  "effect_authority": "none"
}
```

Il profilo sintetico sopra richiede comprensione congiunta di più clausole. Il [frame semplice del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/timeline_intent.py#L166-L203) estrae solo operazione e titolo da un perimetro ristretto. Non estendere implicitamente quel frame al nuovo profilo. Se manca un modello sul server idoneo, il vincolo sulla destinazione impedisce l’invio esterno.

La sintesi tra chat in Home resta una proiezione locale. Al momento della lettura verificare titolare, conversazioni, ramo sorgente, revisione, generazione dei permessi e versione della politica sui temi. La riattivazione delle sintesi richiede una nuova richiesta. Il testo visualizzato non entra nella storia predisposta per il modello.

<a id="c18-04"></a>

## C18-04 · Invocazione, tentativo e riserva

L’esempio di C18-03 usa il [profilo di interpretazione del movimento singolo](raccordi.md#interpretazione). `intent_it_v2` identifica il profilo del compito. Il contratto di uscita ha una versione propria. Il precedente nome illustrativo `move_candidate_v2` non costituiva uno schema definito né una versione attiva da migrare. La [regola di conteggio](raccordi.md#risorse) distingue invocazione, chiamata del trasporto, operazione remota e verifica di stato.

La regia mantiene `work → step → invocation → provider_attempt`. Il primo profilo conserva un solo tentativo per invocazione. Una revisione ammessa apre un’altra invocazione con proprio tentativo. Eventuali comandi di dominio hanno le identità di C16-01, indipendenti dagli ID del modello.

1. Preparare l’identità della configurazione e l’elenco delle fonti della vista. Verificare che versione del lavoro, destinatario, profilo dati e termine corrispondano al passo atteso. Includere il costo preventivo delle elaborazioni ausiliarie.
2. Calcolare il massimo impegnabile con tariffa versionata e unità pertinenti. Non contare su sconti di cache futuri. Se una modalità di costo non è rappresentabile con un limite attendibile, escluderla dal profilo a spesa vincolata.
3. Per uscite a consumo riservare in una transazione breve contro i limiti applicabili e registrare il tentativo prima dell'invio. Un solo titolare dell’ordinale per lavoro e revisione. Costo già prenotato all'ammissione del turno da trasferire al primo tentativo senza doppio addebito.
4. Subito prima del passaggio ricontrollare accesso, blocchi, contesto, scadenza, cancellazione e corrispondenza del payload finale. Nessuna transazione di business aperta sulla rete. Se l'uscita viene evitata, registrare il mancato invio dimostrabile.
5. Conciliare riscontro, modello, configurazione, identità di tentativo e tariffario. Contatori mancanti, incompatibili e nulli sono tre situazioni distinte. Se costo ignoto o in conflitto conservare un impegno prudente e bloccare l’ulteriore spesa dipendente secondo politica. La ricevuta tardiva può chiarire la spesa senza riaprire un turno chiuso.
6. Verificare l’output su una revisione ancora corrente. Separare validità della risposta, facoltà di mostrarla, certezza dell'esposizione e costo. Una risposta scartata può essere stata elaborata e fatturata. Una rinuncia dell’utente non dimostra che il provider abbia interrotto il calcolo.

Il [budget del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/attempts.py#L85-L150) opera nel proprio event loop. Il [registro Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L127-L194) aggiunge presa transazionale e controlli fra processi. Per un futuro servizio condiviso identificare un unico proprietario durevole del consumo. Gli altri controlli possono restringere l’uso, senza costituire contabilità indipendenti da sommare.

Dalla [revisione 250](../../../database/README.md#proven-non-dispatch), se il profilo o la revisione vengono ritirati dopo la presa, il manifesto locale di mancato invio consente di chiudere il tentativo senza consumare quota tecnica. Conservare il tentativo e il massimo originario. Un rifiuto HTTP o una risposta persa rimangono distinti. Nessun recupero automatico di quota a partire dal solo importo zero.

<a id="c18-05"></a>

## C18-05 · Adattamento di protocollo e validazione

La risposta normalizzata deve conservare motivo terminale, modello effettivo se attestabile, parti di contenuto, eventuale rifiuto, oggetto strutturato, richieste di strumenti, limiti del provider, uso, tempi e certezza di accettazione. Non appiattire un risultato misto in una singola stringa di testo.

| Profilo | Richiesta ammessa | Esito da evitare |
|---|---|---|
| Testo conversazionale | Testo selezionato e proiezione autorizzata. | Trattare un oggetto JSON incollato nella prosa come comando. |
| Output strutturato | Versione di schema qualificata e contratto applicativo chiuso. | Applicare un risultato troncato o usare un campo mancante come consenso. |
| Chiamata strumento | Catalogo minimo qualificato e ID di correlazione. | Accettare una mutazione solo perché il provider ha prodotto una chiamata ben formata. |
| Embedding e riordinamento | Modello e rappresentazione compatibili, insieme ammesso, scopo di ricerca. | Riutilizzare vettori fra spazi incompatibili o esporre candidati esclusi al riordinatore. |
| Stream futuro | Parti ordinate, completamento attestato e regola di esposizione progressiva. | Mostrare un esito operativo, applicare una chiamata parziale o far passare contenuti non verificati a una superficie non revocabile. |

Prima della conversione a mappa accettare una sola radice completa, limiti di dimensione e profondità, chiavi uniche anche annidate dopo decodifica e numeri finiti. Poi validare tipi, enumerazioni, proprietà richieste, campi estranei e corrispondenza semantica agli estratti originali. Se un SDK restituisce un oggetto già deserializzato e ha perso le chiavi duplicate, richiedere evidenza di un controllo equivalente a monte oppure escludere il profilo che pretende tale garanzia. Vedi [C07-05](07-esecuzione.md#c07-05).

**Punto preciso di integrazione.** [strategy.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/strategy.py#L22-L50) usa una funzione sulle coppie di chiavi per uno dei controlli JSON. [structured_output.py](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/application/structured_output.py#L235-L242) e [timeline_intent.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/timeline_intent.py#L176-L200) usano in quei punti una deserializzazione ordinaria. Non dedurre una garanzia uniforme dall'esistenza del solo primo controllo. Verificare il percorso completo dal contenuto ricevuto alla validazione. Questo è un requisito di compatibilità individuato dalla lettura del codice. Questa osservazione storica precede le prove del candidato riportate sotto.

**Confine unario del candidato.** [Trasporto Home](../../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py), SDK Responses, Gemini HTTP e socket del laboratorio controllano il risultato HTTP prima di interpretare l’oggetto. Accettare solo stato 200, nessun intervallo parziale, tipo JSON se dichiarato e fine regolare. Su Home un oggetto apparentemente concluso seguito dalla perdita del termine del trasferimento produce `incomplete_transfer`. L’accettazione rimane possibile e la spesa incerta. Lo stato incompleto dichiarato dal modello in una risposta completa conserva il proprio significato. Nessuna modalità progressiva abilitata. [Prove](../../../workstreams/44-implementation-plan/registro.md#controlli-esecuzione).

**Ordine dei controlli.** Applicare la [decodifica limitata](../../../../apps/backend/src/dante/modules/intelligence/contracts/bounded_json.py) ai byte prima della conversione del fornitore e di nuovo al testo strutturato. Verificare le parti consentite per il protocollo. Con strumenti disabilitati una chiamata insieme al testo impedisce la promozione del risultato. Un esito Responses incompleto mantiene i consumi attestabili e non fornisce alcun candidato strutturato. Conservare il controllo di schema e delle fonti nel consumatore. [Evidenza e ambienti](../../../workstreams/44-implementation-plan/registro.md#protocolli-unari).

<a id="c18-06"></a>

## C18-06 · Ciclo degli strumenti

`ToolProfile` dichiara nome logico e versione, schema di argomenti e risultato, servizio proprietario, natura dell'operazione, costo, idempotenza, dati visibili, dipendenze, max chiamate e risposta ammessa su errore. L’adattatore mantiene una mappa fra ID del protocollo, chiamata logica e tentativo. Il modello non assegna ID di dominio, autorità o chiave di effetto.

- Accettare solo richieste del catalogo esposto in quella specifica invocazione. Controllare duplicati e legame con la revisione. Per risultati fuori ordine ricomporre per riferimento. Un ID sconosciuto o ambiguo impedisce il riuso.
- Risolvere i bersagli attraverso H07–10. Il servizio applica i controlli correnti anche se lo strumento risulta già ammesso dal catalogo. Non trasferire al modello credenziali o errori tecnici integrali.
- Eseguire in parallelo soltanto letture indipendenti, con budget comune, limiti di copertura e coerenza di base. Se una risposta dipende da una modifica, rileggere il proprietario dopo il commit. Non parallelizzare automaticamente due mutazioni perché sono presenti nello stesso messaggio.
- Per un effetto produrre una richiesta governata da H15. Se serve conferma, fermare il ciclo e identificare la proposta. Non tenere occupato un worker in attesa della persona. Riprendere da decisioni e prove, senza replicare un invio già effettuato.
- Ridurre il risultato a una vista autorizzata prima di una nuova inferenza. Il contenuto di un documento o di una risposta di strumento non può estendere il catalogo né assegnare nuovi poteri.
- Interrompere su ripetizione equivalente senza nuove prove, limite di costo o chiamate, scadenza, revoca o conflitto irrisolto. Nessuno strumento può ricreare un secondo orchestratore che aggiri i limiti.

Nel profilo iniziale gli strumenti nativi del provider restano disattivati. Un eventuale strumento eseguito interamente dal provider richiede capacità di controllare all'origine trasferimento, effetto e riscontro. Se manca il controllo prima dell'azione, escludere le operazioni conseguenti e usare un adattatore di Dante.

Nel [lettore interno di pagine](../../../../apps/backend/src/dante/modules/intelligence/application/source_pages.py) la chiave del lavoro comprende titolare, soggetto, scopo, predicato, tempi, filtri, interpretazione, edizione e dipendenze richieste. A parità di raccolta, fotografia e cursore, cambiare identificativo, ordine di presentazione o generazione del permesso non costituisce progresso. Rivalidare comunque l’accesso prima della prenotazione. Una fotografia nuova consuma il residuo comune. La chiave vive solo nel budget dell’operazione e non autorizza il riuso dei risultati.

**Calendari nel profilo isolato.** [BusyCycle](../../../../apps/backend/src/dante/modules/integrations/read_cycle.py) associa alla singola invocazione il lavoro e la revisione, una chiamata logica per fonte, un identificativo del protocollo locale e un tentativo. Il servizio risolve la destinazione e il perimetro da ciascuna concessione. Il profilo `busy` di [C17-01](17-connettori.md#c17-01) riceve un ambito verificato e produce una disponibilità tipizzata. Una sola lettura per ambito, nessuna ritrasmissione. Il proprietario limita chiamate, intervalli, byte e termine. Un errore di trasporto lascia la fonte incompleta. Un’associazione ambigua invalida l’insieme. La divulgazione richiede la decisione separata sul predicato. Nessun identificativo o intervallo privato è consegnato al modello.

L’esecuzione ordinaria resta sequenziale. Un chiamante interno può assegnare più lettori solo a connessioni e adattatori indipendenti. Attendere la chiusura dei lettori anche in caso di annullamento. Verificare tutte le fonti e la revisione dopo l’ultima risposta. Le mutazioni passano da C15–16 con le loro conferme e prove indipendenti. [Prove del ciclo](../../../workstreams/44-implementation-plan/registro.md#ciclo-letture).

<a id="c18-07"></a>

## C18-07 · Revisione mirata, arresto e degrado

| Condizione | Passaggio ammesso |
|---|---|
| Nessun invio, rotta indisponibile | Se la politica permette una selezione alternativa prima del dispatch, ricomporre la vista per la configurazione idonea. Rispettare i vincoli di destinazione fissata. |
| Risposta troncata o difetto di formato circoscritto | Nuova invocazione solo se prevista, costo chiarito, accesso e tempo validi, difetto riparabile e correzione con utilità plausibile. |
| Incongruenza semantica o fonte mancante | Riaprire la singola dipendenza o chiedere il dato decisivo. Nessuna promozione automatica al modello più costoso. |
| Rifiuto, revoca o blocco di policy | Fermare il percorso interessato. Non cambiare provider per aggirare il limite. |
| Accettazione possibile e costo ignoto | Conservare il tentativo, avviare solo riconciliazione ammessa e inibire nuova spesa dipendente. |
| Revoca o cambio di revisione durante l'inferenza | Richiedere cancellazione se disponibile. Ignorare il risultato superato per effetti e pubblicazione. Gestire l’esposizione e l’uso già avvenuti. |
| Chiamata locale in coda oltre la scadenza utile | Annullare se possibile e liberare risorse secondo il riscontro. Non spostare dati verso un provider esterno per liberare la coda. |

Nel [candidato Dialogue](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dialogue.py#L380-L442) il ciclo ha al massimo due passaggi e controlla motivo, spesa e stop. In [ModelAccess](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/model_access.py#L353-L395) la singola invocazione ammette un solo tentativo. Il limite complessivo non si moltiplica per retry di SDK o proxy. Per un nuovo profilo iniziare con una singola invocazione e abilitare la revisione solo sulla coppia qualificata. Una nuova invocazione ricostruisce la vista e non inserisce nella storia il testo scartato.

Home usa il trasporto HTTP diretto con ripetizioni, reindirizzamenti automatici e proxy d’ambiente disabilitati. Una risposta illeggibile dopo l’invio lascia il costo incerto. Un rifiuto esplicito interrompe la clausola. Un secondo passaggio di dialogo ammesso per una risposta troncata ha una propria invocazione e un proprio costo, collegati allo stesso turno e alla stessa politica. I tre interpreti a destinazione singola escludono questo secondo passaggio.

<a id="c18-08"></a>

## C18-08 · Esecuzione sul server, controllo del carico e cache

Per il ramo gestito da Dante identificare hardware, runtime, precisione dei pesi, costo di caricamento, memoria per pesi e contesto, richieste simultanee e margine per i servizi interattivi. Stimare capacità con il formato effettivo. Il fatto che i pesi entrino nella GPU non dimostra che due conversazioni lunghe possano coesistere. Limitare ammissione per token e memoria oltre al numero di richieste. Lavori di embedding o consolidamento interrompibili cedono risorse secondo politica. Se un carico è già partito la capacità ritorna disponibile quando il runtime conferma il rilascio, non alla sola chiusura del browser.

Per llama.cpp verificare compatibilità del modello GGUF, template di chat, grammatica e divisione del contesto fra richieste. Per vLLM verificare backend di output strutturato, tokenizer, parallelismo, gestione della memoria e propagazione dello stop. Un endpoint con formato simile a OpenAI non garantisce identico trattamento di uso, rifiuto, cache, schema o strumenti. Distinguere freddo, caldo e coda nella misurazione di H21.

Separare cache di prefisso, risultati di lettura, vettori, risposta e ricevute. Una cache di prefisso non autorizza mantenimento o riuso fra soggetti. Richiedere isolamento e retention compatibili con la destinazione. Il risparmio è attestato dai contatori pertinenti, senza classificare una voce mancante come zero certo. Nessuna cache di risposta generata è prova del completamento di un'azione. Non usare contenuti ritirati durante la ricostruzione di una vista.

**Condivisione del risultato nel motore.** Il [dialogo](../../../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) distingue chi aspetta la stessa esecuzione da chi chiede un risultato già concluso. Durante un cambio del selettore i primi seguono l’operazione già ammessa, finché restano validi accesso, revisione della politica di accesso, fonti, configurazione applicata e validatore. Per il riuso successivo verificare anche la politica di selezione corrente. Una variazione di autorità interrompe entrambi i percorsi. Nessuna nuova generazione automatica. Home mantiene il regime di ricevute esterne e la proiezione per richiesta, senza cache condivisa dei testi.

Per il profilo GGUF locale seguire il [dimensionamento per sequenza](21-capacita.md#c21-06). Il laboratorio verifica contemporaneità osservata, formato libero e vincolato, rifiuto della richiesta eccedente e arresto del lavoro interrotto. Nessuna selezione automatica per Home.

<a id="c18-09"></a>

## C18-09 · Qualificazione e ritorno di versione

Unità di promozione proposta, capacità × configurazione × perimetro dei dati × profilo di uscita. A ogni revisione associare differenze, lingue e famiglie coinvolte, scenario di controllo, limiti conosciuti, configurazione precedente ancora ammissibile e meccanismo per fermare nuove chiamate. Una nuova tariffa può cambiare l’ammissione anche senza variazione del modello. Una nuova versione del template può cambiare l’interpretazione pur con pesi identici.

Nel confronto concordato isolare inizialmente la configurazione di modello a parità di vista e validatore. Successivamente confrontare a modello fissato l’aggiunta di un revisore mirato. Separare casi con evidenza ideale da casi con fonti reali autorizzate. Valutare per clausola e per lavoro intero perdita dei divieti, correzioni, risposta utile, astensione, costo inclusi scarti, latenza di coda e p95. Non riutilizzare le stesse traduzioni come osservazioni indipendenti.

In caso di deriva o revoca disabilitare le nuove selezioni del profilo coinvolto, rivalutare le richieste in corso e instradare solo su un percorso già qualificato e consentito. Un ritorno di versione non revoca retroattivamente esposizioni precedenti, non riapre effetti e non cancella le riserve ancora incerte.

**Controllo interno di una revisione.** Il [riesame](../../../../apps/backend/src/dante/modules/intelligence/application/gateway.py) richiede controlli predeterminati per scenario, lingua e obbligo. Ogni controllo deve comparire una volta in ciascuna configurazione confrontata. Un divieto perso, un riscontro assente o duplicato o un costo invalido fermano la candidatura. Per la promozione [Home](../../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) verifica prima di preparare il materiale che sia il riferimento sia il candidato siano ancora ammessi dal mandato e coincidano con i descrittori qualificati, comprese istruzioni, tariffa e validatore. Ripete la selezione per ciascuna destinazione vincolata e ricontrolla entrambe le versioni dopo la preparazione. Il ritorno esplicito richiede soltanto il riferimento ancora autorizzato. La revoca del candidato non lo deve impedire. Il controllo può respingere un candidato. La pubblicazione di una configurazione e la qualificazione delle infrastrutture rimangono separate.

**Raccordo con H19–H22.** Per capacità del modello, preventivo, spesa incerta e conguaglio consultare [C21-06](21-capacita.md#c21-06) e [C22-04](22-risorse.md#c22-04).
