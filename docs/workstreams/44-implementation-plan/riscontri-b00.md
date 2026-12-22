# B00 · Evidenze statiche e limiti

[Handoff](b00.md) · [Componenti](componenti.md) · [Contratti](contratti-b00.md) · [Revisione importata](https://github.com/MattiaRubino/dante/tree/f602a8008c619eae06ec21280ee90f9567961ee8)

## Provenienza e limiti del riesame

Lettura integrale nel worktree dei 39 documenti del 42, dei 53 del 43 e dei 13 del 44. Dei 13, sette provengono dal ramo di ricerca e sei sono pagine locali del primo audit. Le correzioni di autorità negli indici e nelle diciture di stato dei capitoli, la precisazione dell’esempio C18-03 e i riferimenti di sezione nel 42 sono successivi all’importazione. La matrice dei contratti ora esplicita il motivo di ogni classificazione. I primi 144 casi sono associati per contenuto, gli altri 340 secondo il catalogo. Non si aggiungono casi o qualifiche.

Al riesame risultavano già 165 percorsi documentali locali rispetto a HEAD, inclusi 107 non tracciati. Riesaminati riferimenti remoti, stato e differenze del ramo, percorsi applicativi, Dictionary e sorgenti delle prove. Nessun test eseguito. La tabella seguente conserva i controlli documentali effettuati durante la prima acquisizione. La copia pulita, i conteggi di collegamenti e le equivalenze testuali si riferiscono a quel momento.

## Metodo e risultati dell’acquisizione

Ispezione di sorgenti e Markdown su worktree WSL Ubuntu 24.04, Git locale e remoto, elaborazione statica dei file UTF-8. Nessun caricamento dell’applicazione. I comandi Git indicano gli oggetti da confrontare. Quando si ripete il controllo usare gli SHA di [B00](b00.md) per riprodurre la fotografia e confrontarli con i nuovi riferimenti.

| Controllo eseguito | Esito osservato e limite |
|---|---|
| `git branch --show-current`, `git --no-optional-locks status`, `git diff --stat`, `git ls-remote origin refs/heads/main refs/heads/codex/phase-2-ai refs/heads/docs/ai-research` | Copia pulita all’ingresso, candidato e remoto d4ccaf605. Nessuna mutazione dei ref applicativi. |
| `git rev-list --left-right --count origin/main...HEAD`, `git log`, `git ls-tree -r --name-only`, `git diff --name-status origin/main HEAD` | Dopo riscontro degli SHA remoti, 0/40. Confrontati 173 percorsi e stati con l’inventario, 106 A e 67 M. La coincidenza dei percorsi non qualifica i comportamenti. |
| `git grep` sui Markdown del candidato e sulle dipendenze in `apps/backend/src` | Ricerca di AI, Intelligence, Dialogue e Chat, rinvii alle baseline, regia, composizione e recupero. Separati i semplici riferimenti di prodotto, le prove storiche, le autorità attive e la documentazione tecnica. [Disposizioni](../../architecture/ai/fonti-precedenti.md). |
| `git ls-tree -r HEAD` e `sha256sum 42-*/*.md 43-*/*.md 44-*/*.md` sulla copia isolata a f602a8008 | 39 + 53 + 7 file, 1.577.659 byte originali. Confronto di tutti i testi con trasformazione dei percorsi, separando gli avvisi di stato e la colonna di audit. Nessun taglio tecnico. Escluse le directory Git della ricerca. |
| Confronto con `git show HEAD:docs/architecture/dante-ai-implementation-baseline-final.md` | Conservate le righe originali 119–731, 956–1262 e 1625–1649, inclusi esempi, difetti, risultati e limiti. Verificata uguaglianza del corpo dopo normalizzazione dei rimandi. Decisioni e contratti precedenti restano raggiungibili per revisione. |
| Destinazioni Markdown e ancore | Risoluzione statica di percorsi, ID HTML e slug di intestazione nelle pagine importate, modificate e aggiunte. 199 riferimenti relativi agli studi resi immutabili. Confrontati i percorsi GitHub alle due revisioni applicative con gli alberi Git. Controllate anche le revisioni storiche esplicite. |
| Intervalli di codice con `git show SHA:percorso` | Ricontrollati 291 intervalli del candidato e 131 di main. Sei estremi oltre l’ultima riga corretti a parità di riferimento iniziale. `chat/contracts.py` 109 → 108 in tre pagine, `mappings/chat.py` 189 → 187, `structured_output.py` 255 → 242, `chat/api.py` 83 → 74. |
| Riferimenti esterni di ricerca | 353 richiami a fonti esterne al repository, 282 destinazioni distinte. Controllata la forma degli URL. Nessuna certificazione di disponibilità HTTP, contenuto aggiornato o accesso alle pubblicazioni di terzi. |
| Integrità del catalogo | 26 profili, 180 contratti distinti confrontati con le righe B00, 484 AC distinti con intervalli coerenti, 50 varianti con scenario di origine esistente. Per 340 casi H10–26 è disponibile l’associazione diretta al contratto nel catalogo. Confrontati i prerequisiti di 15 schede con l’indice e verificato che ciascuno preceda il consumatore. |
| Migrazioni come testo, Dictionary, mapping, grant | Dichiarazioni revision e down_revision lette senza importare i moduli. 204 revisioni nel main, 208 nel candidato. Inclusa la convergenza di `20260830_09` e `20260904_16` in `20260904_17`. Una radice `20260820_01`, un’unica testa per albero, nessun genitore mancante. [Dettaglio](b00.md). |
| `git diff --check` e `git --no-optional-locks status --short --branch --untracked-files=all` | Verifica dello spazio bianco per modifiche tracciate e inventario dei percorsi, compresi i nuovi Markdown. Nessun file applicativo, generato, di test, configurazione, migrazione o Dictionary compreso nella modifica. |

<a id="costo"></a>

## C22-04 · Controllo indipendente degli importi

[Home](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) fissa 18.432 e 1.536 token. Il [planner](../../../apps/backend/src/dante/modules/chat/planner.py) usa 19.968 come limite prudenziale di ingresso e 1.536 di uscita. Applicando il massimo fra le tariffe di ingresso, lettura e scrittura del [listino congelato](../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py), più l’uscita, con aritmetica decimale si ottengono 0,003264 USD per Luna, 0,032640 per Terra e 0,065280 per Sol. Il [ledger](../../../apps/backend/src/dante/modules/chat/ledger.py) confronta il totale con il tetto di turno. Con 0,035000 USD già impegnati, Sol al massimo porterebbe il totale a 0,100280 USD, superiore al limite di 0,10. Riscontro numerico circoscritto alla configurazione del candidato, senza traffico né misura di consumo. Nella lettura di `Ledger.claim`, il primo tentativo confronta modello e massimo con la riserva ammessa. Il secondo richiede esito precedente `completed` o `incomplete`, rispetto del tetto di turno e nuova capienza globale. La lista degli ID già acquisiti deve coincidere con quella del worker. Un terzo tentativo viene negato. L’assenza di un secondo invio nell’esempio resta da provare in esecuzione.

## Prove da conservare

- [WorkContract](../../../apps/backend/tests/unit/modules/intelligence/test_work_contracts.py) verifica UUIDv7, scadenze con zona, relazione fra lavori e rifiuto di poteri di approvazione nel contratto locale. [Migrazioni](../../../apps/backend/tests/integration/database/test_migrations.py) copre tra l’altro upgrade da 202, preservazione dell’account e rifiuto dei downgrade. Nessuno dei due file dimostra i nuovi incarichi.
  - In `test_work_contracts.py`, `test_first_vertical_work_is_read_only_and_has_no_approval_conditions` rifiuta l’approvazione. `test_request_execution_scope_preserves_runtime_not_domain_state` distingue esecuzione locale e risultato provvisorio. La relazione CONTINUATION fra ID distinti non è una presa di servizio. Conservare il percorso READ_ONLY e NO_EFFECT.
  - In `test_migrations.py`, `test_chat_upgrade_preserves_existing_account_and_is_replayable` descrive un account su 202 e un turno su 203. Dopo due upgrade a head si attendono testa, testo e addebito 230 conservati, lingua e testa attesa nulle, nessuna preferenza o tentativo creato, campi Timeline e proposta nulli. È un vincolo di compatibilità con lo storico, senza attestazione sull’installato.
- [Chat PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) distingue isolamento, pressione sullo storico, costo e riavvio, riprova dell’origine, preferenze, proposte e verifica di ricevute. [Solver](../../../apps/backend/tests/test_candidate_solver.py) comprende il confronto esaustivo indipendente nel perimetro ristretto. I nuovi casi di concorrenza richiedono transazioni concorrenti reali.
- La [registrazione AI-DIALOGUE](../../development/test-case-registry.json) comprende sette file con stato QUALIFIED per il rispettivo ambito originario. Preservare l’evidenza. Usare [le regole vigenti](../../development/testing-standard.md) quando cambierà il comportamento. I numeri del progetto non sono asserzioni eseguibili.

Durante la sola acquisizione documentale, nessun test applicativo, benchmark, confronto modelli, generazione client, avvio di stack, accesso a DB installati, prova di ripristino o chiamata a pagamento. Per le osservazioni successive vedere [R2](#r2) e il [registro di B01](registro.md#letture-b01).

<a id="relazioni"></a>

## Relazioni logiche e proprietari nel candidato

I nomi del 43 identificano responsabilità e vincoli. Le 28 righe seguenti confrontano tre viste dello stesso sistema con il [Dictionary](../../database/dictionary/tables/). Non sono una prescrizione di 28 nuove tabelle. Per l’identità privata ripartire da `account_application_context` e dai riferimenti nativi. Risolvere prima le corrispondenze univoche. Conservare gli importi storici privi di dettaglio senza generare tentativi, origini o diritti fittizi.

### [Incarichi, effetti e ricevute](../../architecture/ai/43-low-level-design/incarichi-ricevute.md#dati)

| Relazione | Riscontro e lacuna rispetto al vincolo | Responsabilità |
|---|---|---|
| Ingresso, epoca | `chat_conversation` risolve account e client_ref. Manca l’unica epoca emittente per ingresso. | B02, B05 · ingresso |
| Comando, ricevuta | `chat_turn` riconosce request nella chat. Manca l’identità per ambito, tipo e clausola che sopravvive alla rimozione della chat. | B02, B05 · comando |
| Incarico corrente | `status` del turno non lega mandato, revisione, termine, destinatario e versione di formato. | B05, B07 · incarichi |
| Avanzamento | Manca una presa per incarico con prossima verifica, generazione, assegnatario e scadenza. | B05 · esecutore |
| Osservazione | `timeline_day` non identifica slot né copertura e motivo di una lacuna. | B06–07 · osservatore |
| Pubblicazione | `read_ref` è la testa letta. Manca l’unicità di card per incarico indipendente dalla generazione. | B07 · pannello |
| Legame nativo | [Richiesta di movimento](../../database/dictionary/tables/schedule_move_request_operation.json) e [accettazione](../../database/dictionary/tables/schedule_move_accept_operation.json) hanno operation_id e impronta propri. Legare proposta, accettazione e seguito senza fondere le ricevute. | B05, B11 · Temporal ed effetti |
| Uscita differibile | BackgroundTasks non persiste un’uscita unica per effetto, destinazione e ruolo di consegna. | B05 · uscita |
| Tentativo e ricezione | `chat_attempt` conosce turno, ordinal, invocation_ref ed esito. Manca il legame per effetto autonomo e operazione remota. | B04–05, B13 · gateway e connettore |
| Contabilità | `reserved` e `charge` sono sul turno e sul tentativo. Evitare la somma doppia. Mancano saldi per dimensione e rettifica riferita alla spesa originale. | B04–05 · C22 |

### [Dati personali](../../architecture/ai/43-low-level-design/dati-personali.md#schema)

| Relazione | Riscontro e lacuna rispetto al vincolo | Responsabilità |
|---|---|---|
| Turno e conseguenza | `timeline_action` è testo eliminabile. Manca il riferimento tipizzato per parte, ordine e prova. | B02, B05 · Chat |
| Vista e opzione | `head_ref` e numero di piano non attestano superficie, ordine presentato e versione vista. | B02 · Home e Chat |
| Origine ammessa | `source_ref` riguarda la variante conversazionale. Non identifica radice, revisione d’uso e ritiro di una fonte. | B08–09 · titolare della fonte |
| Asserzione | La preferenza confermata non conserva un’ipotesi revisionata con tempo di conoscenza e validità distinti. | B08 · memoria |
| Valore per famiglia | `minutes` e `period` sono tipizzati per attività. Manca il legame per dimensione alla specifica revisione. | B08 · memoria e dominio |
| Sostegno | La citazione del turno non lega una prova versionata a una singola asserzione per ruolo e radice. | B08 · memoria |
| Regola adottata | `activity_preference` distingue base e temporaneo. Preservare sostituzione storica, inizio, termine e zona. Mancano operazione per campo e sospensione esplicita. | B08 · regole personali |
| Blocco di riuso | `memory_paused` e `memory_revision` non distinguono scopo, campo e revoca selettiva. Preservare anche il valore nullo storico. | B08 · controllo |
| Unità di ricerca | La ricerca nella libreria non identifica unità per versione di fonte, proiezione e generazione verificata. | B09 · ricerca |
| Episodio di scelta | Una conferma non prova il legame a vista esposta, criterio, causa e possibilità concreta di scegliere diversamente. | B10 · apprendimento |
| Proiezione di stima | Le registrazioni native non conservano coorte, metodo, revisione delle prove ed esclusioni per stima. | B10 · stime |

### [Cicli tra automazioni](../../architecture/ai/43-low-level-design/cicli-automazioni.md#dati)

| Relazione | Riscontro e lacuna rispetto al vincolo | Responsabilità |
|---|---|---|
| Causa | `parent_ref` è genealogia del dialogo. Non rappresenta evento immutabile, padre causale e radice verificata. | B03, B05 · regia |
| Ingresso | La request storica non identifica occorrenza nativa o fatto esterno indipendente. | B01–03, B05 · ingresso |
| Attivazione | Non emerge un nodo persistito con antenati, regola stabile e revisione della politica. | B03, B05 · regia |
| Ricevuta di decisione | Manca il riscontro per evento canonico, destinatario stabile ed effetto richiesto anche in caso di diniego. | B03, B05 · decisione |
| Conseguenza | Una chiave di passo relativa al turno non elegge un solo vincitore per radice e conseguenza di dominio. | B05–07, B11 · titolare dell’effetto |
| Limiti | Il totale economico Home non conserva termine e contatori condivisi fra fratelli sullo stesso lavoro. | B04–05 · capacità e C22 |
| Rientro esterno | Un tentativo del modello non lega connessione, generazione, raccolta, operazione e versione della risorsa per riconoscere un’eco. | B13 · connettore |

<a id="r2"></a>

## Chiusura B00 · R2 sul PC di sviluppo

22 dicembre 2026, WSL Ubuntu 24.04, `codex/phase-2-ai` a `d4ccaf605`, modifiche documentali locali. Riconfermati con `git ls-remote origin` i tre SHA della [fotografia](b00.md). Avviati i soli database sui volumi esistenti, con il lock del launcher e senza inizializzazione, provisioning, tunnel o migrazione.

| Riscontro | DEV/UAT · `dante_uat` | PROD locale · `dante_prod` |
|---|---|---|
| PostgreSQL / `dante.alembic_version` | 18.6 / `20261222_206` | 18.6 / `20261222_206` |
| `bash tooling/uat.sh db-check` | PASS · identità e volume attesi | PASS · identità distinta, volume atteso e riferimento privo di account |
| Privilegi di tabella e colonna | 16 coppie ruolo–tabella concordanti | 16 coppie ruolo–tabella concordanti |

Schema SHA256 comune `fc6a7f51decb8ffad2804098f3f814332df3d99ae6257f966b212e62304c26c7`. Il [controllo di coppia](../../../infra/uat/databases.sh) include anche proprietari, grant ed estensioni. Confermata la testa del grafo 203–206 del candidato. La revisione 202 resta quella del main alla data del confronto.

Su ogni cluster, `psql -XAt -v ON_ERROR_STOP=1` in transazione `READ ONLY` con `ROLLBACK`. Consultati versione, `pg_roles`, `pg_class`, `pg_attribute`, `pg_get_userbyid`, `has_schema_privilege`, `has_table_privilege` e `has_column_privilege`. Confrontati proprietario e insiemi delle operazioni effettive, incluse colonne senza concessione sull’intera tabella, con `security.expected_grants` del [Dictionary](../../database/dictionary/tables/). Titolare `dante_owner`. Nessun superuser, CREATEROLE o BYPASSRLS fra i quattro ruoli Dante esaminati. Runtime con USAGE senza CREATE sullo schema. Observer senza USAGE né diritti sulle otto tabelle.

| Tabelle | Operazioni effettive del runtime |
|---|---|
| `account` e `auth_session` | SELECT su entrambe, INSERT su quattro colonne account, INSERT su tutta la tabella delle sessioni e UPDATE su sei colonne. |
| `account_application_context`, `activity_intention` | SELECT su entrambe. UPDATE su otto colonne del contesto, comprese pausa e revisione. |
| `chat_conversation`, `chat_turn`, `chat_attempt` | SELECT, INSERT e UPDATE limitato rispettivamente a 8, 18 e 8 colonne. |
| `activity_preference` | SELECT, INSERT, DELETE. |

Riscontro limitato ai cataloghi e alle due installazioni locali. Restano ai blocchi proprietari le verifiche di concorrenza, funzioni privilegiate, nuove identità e scrittori equivalenti. Nessuna lettura dei contenuti delle chat. Riportati i due servizi allo stato inattivo, conservati i volumi. Output della sessione sintetizzato qui, nessun dump archiviato. Ripetere se cambia la base prima di consumare R2.
