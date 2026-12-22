# Fonti di progetto, evidenze e passaggio alla nuova architettura

[Indice 42](README.md) · [Specifiche 43](../43-low-level-design/README.md) · [Studio 41 alla revisione di partenza](https://github.com/MattiaRubino/dante/blob/d5c4ad4ae4151fd815aa494194184babcd9fa881/41-architettura-ai-dante.md#architettura-concordata)

Per H06 e H07 consultare anche [comparativa, innesti sul codice e costo delle alternative](06-07-fonti.md).

Per H08 consultare [studi sulla qualità, prodotti, codice pubblico e basi Dante](08-evidenze.md) e la [matrice dei 33 invarianti AI-03A](../43-low-level-design/08-accettazione.md#invarianti).

Per H09 consultare [prodotti, studi e innesti sulla base applicativa](09-evidenze.md) e la [matrice AI-03B e AI-03C](../43-low-level-design/09-accettazione.md#invarianti).

Per H10–14 consultare [alternative, studi e codice verificato](10-14-evidenze.md) e [revisione H01–H14](../43-low-level-design/10-14-revisione.md).

Per H15–18 consultare [fonti primarie e confronti con il codice](15-18-evidenze.md), [scenari](../43-low-level-design/15-18-accettazione.md) e [revisione H01–H18](../43-low-level-design/15-18-revisione.md#insieme).

Per H19–22 consultare [ricerca e riconciliazione dei riferimenti di database](19-22-evidenze.md), [scenari](../43-low-level-design/19-22-accettazione.md) e [revisione H01–H22](../43-low-level-design/19-22-revisione.md#insieme).

Per H23–26 consultare [fonti primarie e codice](23-26-evidenze.md), [scenari](../43-low-level-design/23-26-accettazione.md), [catalogo completo](../43-low-level-design/25-qualificazione.md#c25-01) e [revisione H01–H26](../43-low-level-design/23-26-revisione.md#insieme). Le prove storiche di ripristino e valutazione conservano il perimetro delle revisioni citate.

Per la revisione di convergenza consultare [confronto dei rami e riscontri esterni](convergenza-fonti.md), [decisioni e limiti](convergenza.md) e [raccordi fra contratti del 43](../43-low-level-design/raccordi.md).

## Quale fonte risponde a quale domanda

Riferimenti riletti il 22 dicembre 2026. Gli URL GitHub bloccano le revisioni osservate. Una fonte esistente può cambiare dopo questo controllo. L’analisi del codice è statica.

| Fonte | Uso nel disegno | Limite |
|---|---|---|
| [Stato di main](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/PROJECT-STATUS.md), [roadmap](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/ROADMAP.md) e [North Star](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/product/product-identity-and-north-star.md) | Distinguere prodotto, stato integrato e obiettivo futuro. | La presenza delle fondamenta tecniche non qualifica l’uso in produzione con dati privati. |
| [ADR-005](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-005-ai-gateway.md), [ADR-010](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-010-postgresql-persistence-constitution.md), [ADR-012](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-012-email-delivery-platform.md) | Gateway sostituibile, proprietà delle transazioni e precedente per i riscontri esterni. | L’outbox email ha un proprio contratto. Nessuna estensione automatica al pannello. |
| [Baseline main](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-implementation-baseline-final.md) §§ 10, 21, 23, 24 e 27 e [amendamento Search](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md) | Richiesta limitata, controlli per confine, tentativi e attivazione separata della persistenza. | Il primo percorso in sola lettura resta tale. |
| [Authority](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/authority.md), [Consent](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/consent.md), [Proposal](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/proposal.md), [Decision](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/decision.md), [Evidence](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/evidence.md), [Plan](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/domain/concepts/plan.md) | Definire chi può decidere, in base a cosa e cosa sia stato adottato. | I nomi tecnici dei record proposti nel 43 non introducono nuove radici universali di dominio. |
| [Architettura del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/README.md) e [baseline del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) | Recuperare assunzioni, contratti del turno, risultati storici e punti d’innesto. | Il percorso nel repository ha lo stesso nome di quello su main, con contenuto e ruolo differenti. |
| [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) | Obblighi accettati sul futuro sistema. | I confronti proposti e i rami con asterisco restano ipotesi o alternative condizionali. |

## Riscontri tecnici sul primo problema

Le fonti pubbliche sotto sono state consultate il 22 dicembre 2026. Per guide vive senza revisione fissata, il collegamento indica il meccanismo osservato. Prima di scegliere una dipendenza si verificheranno versione e compatibilità concrete. Questi riferimenti non costituiscono benchmark di Dante.

| Fonte e contesto | Cosa trasferiamo nel progetto | Limite o differenza |
|---|---|---|
| [Anthropic, Managed Agents](https://www.anthropic.com/research/managed-agents) | Separare persistenza della sessione, logica ed esecuzione per rendere possibile la ripresa. | La memorizzazione estesa di un agente tecnico richiederebbe una diversa politica di trattamento per Dante. |
| [FastAPI, Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) e [Microsoft, Asynchronous Request-Reply](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply) | Distinguere la risposta di presa in carico dall’esito consultabile. | Una callback registrata nel processo web e un codice HTTP di accettazione non provano che il lavoro sia recuperabile. |
| [AWS Builders’ Library, tentativi idempotenti](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) | Identificatore fornito dal chiamante associato alla sua intenzione. Rifiutare il riuso incompatibile e gestire le richieste tardive. | L’uguaglianza del testo da sola non determina identità dell’operazione. |
| [PostgreSQL 18, SELECT](https://www.postgresql.org/docs/18/sql-select.html#SQL-FOR-UPDATE-SHARE) | SKIP LOCKED è utile a più consumatori di una coda. | Offre una vista incompleta. È escluso nel controllo dell’assenza di impegni. |
| [AWS, transactional outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) e [Temporal, Activity Definition](https://docs.temporal.io/activity-definition) | Persistenza congiunta di stato e intenzione di consegna quando si attraversano sistemi. Consumatore idempotente. | La ripubblicazione è possibile. Una card locale nella stessa transazione evita questo attraversamento. |
| [DBOS Python, aggiornamenti](https://docs.dbos.dev/python/tutorials/upgrading-workflows) e [LangGraph, compatibilità](https://docs.langchain.com/oss/python/langgraph/backward-compatibility) | Identificare la versione che sa riprendere uno stato e verificare le esecuzioni pendenti prima di ritirarla. | Né l’uno né l’altro motore è stato selezionato. |
| [arc42](https://arc42.org/overview/), [C4](https://c4model.com/diagrams), [Kubernetes KEP](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md) | Viste di contesto ed esecuzione, rischi, evidenza, rilascio e ripristino. | Si adottano gli elementi utili al progetto. Il processo di rilascio resta quello di Dante. |

## Confini già osservabili nel codice

| Punto verificato | Cosa conservare | Cosa resta da progettare |
|---|---|---|
| [work.py](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/work.py) ed [effects.py](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/effects.py) | WorkContract immutabile, collegamento fra lavori, READ_ONLY e NO_EFFECT, maturità distinta da esecuzione. | Contratto persistente separato e servizio autorizzato per ammetterlo. |
| [schedule_reminder.py](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/schedule_reminder.py) e [relativo dizionario](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/database/dictionary/tables/schedule_reminder.json) | Esiste una responsabilità specifica per ScheduleReminder. | Un controllo condizionale di disponibilità senza schedulazione di riferimento non va inserito automaticamente in questa famiglia. Verificare il confine nel modello di dominio prima dello schema fisico. |
| [ChatSend e ChatReceipt](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/contracts.py#L81-L108), [ammissione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py#L53-L165) | Controllo di titolare, ramo, versione, correlazione della richiesta e confronto del contenuto. | Una ricevuta del turno non promette il monitoraggio. Per lo stesso turno possono esserci più obiettivi. |
| [API chat](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/api.py#L57-L74), [completamento](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py#L394-L424), [recupero](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L239-L297) | Il candidato limita l’ambiente, avvia lavoro dopo l’ammissione e registra stati incerti senza rilanciare alla cieca. | L’interruzione di una richiesta e la ripresa di un incarico sono problemi diversi. Non trasferire al monitoraggio i timeout o i blocchi di budget UAT. |
| [week.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/week.py#L328-L360) e [changes.py](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/changes.py#L110-L126) | Conferma della scelta effettivamente vista, verifica di attore e versione. | Una chiave ricavata da turno e indice del passo non identifica una pubblicazione che sopravvive al turno. |

<a id="passaggio"></a>

## Come sostituire la baseline senza perdere decisioni

Nel candidato il [registro di destinazione](../fonti-precedenti.md) documenta il passaggio. Per ripeterlo su una revisione diversa, aggiornare i due riferimenti Git e inventariare i contenuti correnti. Per ciascun contratto, decisione, evidenza, difetto noto e attività aperta assegnare una destinazione e un responsabile. Registrare eventuali conflitti in modo visibile e risolverli prima di indicare il nuovo riferimento come vigente.

| Materiale di origine | Destinazione futura | Verifica necessaria |
|---|---|---|
| Visione, requisiti, confini e decisioni | HLD con riferimenti agli ADR e al dominio | Ogni responsabilità ha un solo titolare. Una divergenza dagli ADR richiede una decisione esplicita nella sede corretta. |
| Contratti e specifiche tecniche | LLD collegato ai requisiti | Corrispondenza con codice, vincoli e copertura di accettazione. |
| Ordine di consegna e attività ancora valide | [Piano 44](../../../workstreams/44-implementation-plan/README.md) | Individuare mantenimento, modifica, sostituzione o ritiro per ogni componente candidato. |
| Misure ed esiti storici | Evidenze con versione e condizioni di esecuzione | Nessuna promozione automatica a risultato di una configurazione nuova. |
| Istruzioni superate | Cronologia Git o archivio motivato | Aggiornare insieme indici, rimandi e indicazioni per gli agenti. |

Il primo inventario sopra riguarda soltanto H05. La [politica sul ciclo documentale](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/documentation-lifecycle-policy.md) e le [regole di handoff](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/documentation-and-handoff.md) disciplinano il passaggio. Il ramo di ricerca è indipendente. Nessun merge diretto del suo storico nel prodotto.
