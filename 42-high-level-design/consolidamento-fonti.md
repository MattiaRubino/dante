# Verifiche aggiuntive per il consolidamento

[Decisioni e criteri](consolidamento.md) · [Confronto precedente](convergenza-fonti.md) · [Specifiche](../43-low-level-design/profili-operativi.md)

**22 dicembre 2026.** Le fonti esterne documentano comportamenti di singole interfacce, limiti o meccanismi. Le conseguenze per Dante sono scelte di questo disegno. Le pagine ufficiali possono cambiare. Per il codice sono riportati commit specifici. Le versioni esterne consultate non costituiscono un aggiornamento delle dipendenze del progetto.

<a id="tempo"></a>

## Tempo, concorrenza e pianificazione

| Riscontro | Implicazione nel progetto e limite |
|---|---|
| PostgreSQL 18, [coerenza applicativa](https://www.postgresql.org/docs/18/applevel-consistency.html), [isolamento](https://www.postgresql.org/docs/18/transaction-iso.html), [lock espliciti](https://www.postgresql.org/docs/18/explicit-locking.html) | La condizione di assenza può cambiare per un nuovo inserimento. Nei percorsi misti occorre che lettori e scrittori pertinenti si incontrino sul medesimo protocollo. A READ COMMITTED la lettura successiva all’attesa può usare un nuovo snapshot. Un percorso con snapshot fisso deve trattare il conflitto come tale. |
| PostgreSQL, [ripetizione degli aborti](https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html), [constraint](https://www.postgresql.org/docs/18/ddl-constraints.html), [SELECT](https://www.postgresql.org/docs/18/sql-select.html) e [orologio](https://www.postgresql.org/docs/18/functions-datetime.html) | Ripetere l’intera decisione se l’annullamento è certo. Un vincolo su fasce incompatibili può essere utile nel suo dominio, ma non dimostra l’assenza di alternative. SKIP LOCKED è adatto al prelievo dalla coda. Usarlo sulle occupazioni potrebbe nascondere una fascia impegnata. Leggere il tempo corrente dopo l’attesa. |
| SQLAlchemy, [sessione asincrona e concorrenza](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), e Dante, [gate per sorgente](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/routine_occurrence_materialization.py#L1036-L1066) | Task concorrenti richiedono sessioni separate. Una sessione figlia non eredita la transazione del padre. Per l’attuale materializzazione bisogna evitare attese circolari applicative e dimensionare anche le connessioni annidate. |
| Google OR-Tools, [definizione di CpSolverStatus](https://github.com/google/or-tools/blob/9b2b777646c5e0447a31e4f95778a0d98ba83002/ortools/sat/cp_model.proto#L729-L758) | Il codice distingue mancata conclusione, modello invalido, soluzione fattibile e impossibilità. OPTIMAL è usato anche per pura fattibilità o per il raggiungimento del gap configurato. La prova della necessità di spostare X richiede un problema controfattuale completo e una soluzione positiva nel problema autorizzato. |

Il [censimento di Dante](../43-low-level-design/protezione-temporale.md#scrittori) collega ciascuna famiglia al codice osservato e marca il limite di copertura. L’esistenza del rischio di attesa non equivale alla riproduzione di un guasto nel candidato.

<a id="effetti"></a>

## Ricevute e integrazioni

| Riscontro | Conseguenza per Dante |
|---|---|
| [AWS Transactional Outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html), [Idempotent Consumer](https://microservices.io/patterns/communication-style/idempotent-consumer.html), [River InsertTx](https://github.com/riverqueue/river/blob/8c5872cab9e69f7832eac75f58e87ec551a51cd6/client.go#L1929-L1946), [PostgreSQL NOTIFY](https://www.postgresql.org/docs/18/sql-notify.html) | River mostra concretamente come inserire un lavoro insieme ai dati nella transazione chiamante. Il consumatore deve riconoscere riconsegne. Una notifica può anticipare il controllo della coda. Per il pannello locale non occorre aggiungere un confine asincrono. Nessuna adozione di River. |
| [Stripe, chiavi idempotenti](https://docs.stripe.com/api/idempotent_requests) | La documentazione distingue il riuso della chiave dopo il ritiro dal replay ancora riconosciuto. La durata del contratto remoto non coincide necessariamente con quella di un dispositivo offline. Da qui l’epoca di ingresso verificabile in Dante. Nessun termine di Stripe viene adottato come valore di Dante. |
| [Google Calendar, versioni delle risorse](https://developers.google.com/workspace/calendar/api/guides/version-resources), [FreeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) e [sincronizzazione incrementale](https://developers.google.com/workspace/calendar/api/guides/sync) | La versione protegge la risorsa interessata. Gli errori di un singolo calendario richiedono attenzione anche con una risposta complessiva ricevuta. Un cursore invalido richiede ricostruzione. Nessuna di queste API da sola offre una transazione fra tutti i calendari. |
| [Microsoft Graph, risorsa event](https://learn.microsoft.com/en-us/graph/api/resources/event?view=graph-rest-1.0) | transactionId è documentato per mitigare POST duplicati in creazione. Registrare la capacità per operazione e chiedere una prova per l’esito di effetti collaterali o altri verbi. |

Per il [passaggio da Home](../43-low-level-design/incarichi-ricevute.md#passaggio) la fonte primaria rimane il modello dati del candidato. L’outbox risolve la perdita fra modifica e registrazione del seguito nella medesima storia. Da sola non risolve la perdita della storia stessa.

## Modelli, prove e destinatari

| Riscontro | Conseguenza per Dante |
|---|---|
| OpenAI, [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) e [Background mode](https://developers.openai.com/api/docs/guides/background) | Gestire il rifiuto prima di consumare la struttura. La modalità in background documenta conservazione temporanea anche con store disattivato. Verificare la specifica modalità prima del trasferimento. Un incarico Dante può rimanere sul server senza delegare il suo ciclo di vita al servizio del modello. |
| Anthropic, [tipi del messaggio e motivo di arresto nello SDK Python](https://github.com/anthropics/anthropic-sdk-python/blob/2cadad6b88c0abbf225e30b9ae880b1cdb776515/src/anthropic/types/message.py#L86-L107) | Distinguere limite di token, richiesta di strumenti e rifiuto. Il gateway deve conservare il significato specifico dell’esito e il relativo costo prima di offrire un risultato alla regia. |
| Notion, [Custom Agents e visibilità dei risultati da Slack](https://www.notion.com/help/custom-agents) | La documentazione avverte che persone con accesso all’agente possono vedere risultati anche senza accesso al canale privato originale. Per Dante controllare separatamente il diritto della sorgente, del processo e del destinatario della singola uscita. |
| PostgreSQL, [indici testuali](https://www.postgresql.org/docs/18/textsearch-indexes.html) e [pg_trgm](https://www.postgresql.org/docs/18/pgtrgm.html), pgvector [ricerca esatta](https://github.com/pgvector/pgvector/blob/8229cb11e4bd0b7a2f8b4a495f68619182718d68/README.md#L195-L202) e [filtri](https://github.com/pgvector/pgvector/blob/8229cb11e4bd0b7a2f8b4a495f68619182718d68/README.md#L438-L470) | Prima cercare in modo esatto o testuale nel perimetro ammesso. La similarità suggerisce candidati. Un indice approssimato filtrato può perdere risultati. Confrontare con la ricerca esatta sul sottoinsieme corretto prima di cambiare l’indice. |
| OpenTelemetry, [trattamento dei dati sensibili](https://opentelemetry.io/docs/security/handling-sensitive-data/) | La rimozione di attributi nel Collector è una difesa aggiuntiva. Per Dante limitare già i dati emessi ed evitare che una perdita di configurazione esporti testo o identificatori personali. |

<a id="recupero"></a>

## Continuità

| Riscontro | Conseguenza per Dante |
|---|---|
| PostgreSQL, [archiviazione continua e timeline](https://www.postgresql.org/docs/18/continuous-archiving.html), [standby](https://www.postgresql.org/docs/18/warm-standby.html) e [livelli di conferma](https://www.postgresql.org/docs/18/runtime-config-wal.html) | Ogni ripristino può generare una storia distinta. Specificare quale replica attende il commit e quale stato conferma. La conferma di applicazione su una replica sincrona non include la consegna a un soggetto terzo e non protegge da sola dalla corruzione logica. |
| Google SRE, [Data Integrity](https://sre.google/sre-book/data-integrity/), e AWS, [strategie di disaster recovery](https://aws.amazon.com/blogs/architecture/disaster-recovery-dr-architecture-on-aws-part-ii-backup-and-restore-with-rapid-recovery/) | La disponibilità di una copia, il tempo necessario al recupero e la prova della sua correttezza sono aspetti diversi. Definire obiettivi per famiglia e misurare la riapertura effettiva. I dati dei casi aziendali non sono soglie trasferibili a Dante. |
| Dante, [runbook](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/operations/postgres-recovery-runbook.md#L180-L236), [soppressioni](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/recovery/suppression_ledger.py#L34-L62), [email](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/recovery/email_post_restore.py#L46-L82) | Riutilizzare la separazione fra preparazione, modifica, rilettura e chiusura e il principio di quarantena. Le nuove famiglie di incarichi e tentativi richiedono un’interfaccia propria e prove di completezza. |

**Limite comune.** Le fonti aiutano a scegliere invarianti e punti d’integrazione. Non forniscono carico, tariffa effettiva, popolazione degli errori, disponibilità del server o tempi di ripristino di Dante. Restano condizionati i soli [tre confronti](consolidamento.md#confronti).
