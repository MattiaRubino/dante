# DANTE — Onboarding di una nuova workstation (Windows / WSL2)

**Scopo:** mettere una nuova collaboratrice nelle condizioni di installare, avviare e utilizzare DANTE con Claude Code, senza dipendere dal PC, dai database, dagli account o dalle credenziali di Mattia.
**Tipo:** guida operativa di ingresso, complementare ai runbook canonici; non modifica le regole del progetto.
**Ambito:** ambiente LOCAL persistente per sviluppo Web, backend e database. Mobile, UAT reale e provider esterni sono opzionali.
**Evidenza:** guida predisposta sulla base del repository; installazione end-to-end sulla nuova workstation ancora da eseguire.

## 0. Istruzione per Claude Code

Leggi questo file integralmente. Aiuta la persona a eseguire ogni passaggio, usando il terminale della sua workstation quando disponibile. Procedi in ordine, verifica i risultati e spiega in italiano semplice gli eventuali interventi manuali (installazione Windows, riavvio, autorizzazioni, login). Non limitarti a elencare comandi: esegui quelli consentiti e diagnostica i problemi concreti, senza inventare esiti.

Prima di qualsiasi modifica al repository leggi [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [README.md](README.md), [indice documentazione](docs/README.md), [stato progetto](docs/PROJECT-STATUS.md), [roadmap](docs/ROADMAP.md) e i manuali collegati. Leggi il workstream attivo, le sue fonti e le regole di branching. Se le fonti differiscono, distingui lo stato di main da quello del branch selezionato e risolvi il disallineamento prima di procedere. Questo file non autorizza modifiche al codice, configurazioni condivise, migrazioni, commit, push o nuovi comportamenti applicativi. L'onboarding configura solo la macchina locale.

Non mostrare in chat, output, screenshot o log le password, le API key o i token. Prima di scrivere un file di credenziali verifica che sia ignorato da Git. Non sovrascrivere segreti o dati esistenti, non stampare il contenuto dei file .env.local o dei file *.local. Non disabilitare controlli di sicurezza, non cambiare versioni o lockfile per aggirare un errore, non aprire porte pubbliche, non collegarti a UAT/PROD. Chiedi autorizzazione per operazioni distruttive o accesso a servizi esterni.

## 1. Prima del clone (operazioni dell'utente)

- Crea/usa il tuo account GitHub (non quello del proprietario). Accetta l'invito al repository privato MattiaRubino/dante.
- Verifica Windows 11, virtualizzazione, spazio disponibile e permessi amministrativi quando richiesti. Se la macchina non corrisponde al baseline, segnalalo: non modificare l'architettura per adattarti arbitrariamente.
- Installa WSL2 e Ubuntu 24.04 LTS e Docker Desktop per Windows. Segui [Local Backend Workstation Bootstrap](docs/development/local-backend-workstation-bootstrap.md), sezioni 2–16. Se necessario, prima del clone esegui da PowerShell amministratore:
  
  ```powershell
  wsl --install -d Ubuntu-24.04
  wsl --list --verbose
  ```
  
  Riavvia se richiesto. Scegli un nome utente e una password Linux tuoi. In Docker Desktop abilita il backend WSL2 e l'integrazione con Ubuntu-24.04. Lascia disattivati Windows Containers e Kubernetes. Non installare un secondo daemon Docker in Ubuntu.
- Installa Claude Code seguendo la procedura ufficiale di Anthropic e autenticalo con il tuo account. Per lavorare su DANTE usalo all'interno di WSL, nella cartella del repository. L'accesso a Claude Code e quello alle API AI usate da DANTE sono due cose diverse.
- Editor/IDE a scelta (VS Code con WSL, PyCharm con interprete WSL); un client PostgreSQL come DBeaver è facoltativo.

Se una fase richiede il browser, privilegi amministrativi o il riavvio, pausa e indica all'utente il prossimo passo. Riprendi da quella fase senza reinstallare quanto già verificato.

## 2. Clone e autenticazione GitHub

Nel terminale Ubuntu (non PowerShell):

```bash
sudo apt update
sudo apt install -y git gh curl ca-certificates build-essential rsync unzip openssl
gh auth login --web --git-protocol https
gh auth setup-git
gh auth status
mkdir -p ~/projects
cd ~/projects
gh repo clone MattiaRubino/dante
cd dante
git fetch origin
git switch docs/developer-onboarding
git pull --ff-only
git status
git rev-parse --short HEAD
```

Per una cartella già esistente non clonare di nuovo e non sovrascriverla: verifica prima origine, branch e stato. Registra la tua identità Git (nome ed email GitHub verificati o noreply). Non stampare token. Il clone deve vivere nel filesystem Linux (es. ~/projects/dante), non sotto /mnt/c o /mnt/d. Non creare copie Windows/WSL divergenti.

Ora apri Claude Code nella stessa cartella, mostragli il presente file e chiedigli di procedere dal prossimo passaggio. Per i futuri cloni, usa il branch esplicitamente autorizzato; il branch di onboarding non diventa una linea di integrazione permanente.

## 3. Preparazione degli strumenti e delle dipendenze

Fonti: [bootstrap backend](docs/development/local-backend-workstation-bootstrap.md), [sviluppo frontend](docs/development/frontend-local-development.md), [backend README](apps/backend/README.md), .node-version, package.json, apps/backend/.python-version, apps/backend/pyproject.toml e i lockfile. I pin effettivi del checkout prevalgono sugli esempi storici. Al momento della redazione: Python 3.14.7, Node 24.19.0, pnpm 11.22.0, PostgreSQL 18.6.

- Installa uv con il metodo ufficiale descritto nel bootstrap; usa uv per installare la versione Python del progetto, senza sostituire Python di Ubuntu.
- Installa Node con il gestore previsto dal runbook frontend (fnm) e pnpm nella versione esatta indicata da packageManager. Non usare Node Windows e non aggiornare i lockfile.
- Verifica docker version, docker compose version, docker info e la smoke Docker del runbook. In caso di problemi di integrazione WSL segui il runbook, evitando sudo docker come soluzione permanente.
- Installa il backend:

```bash
cd ~/projects/dante/apps/backend
uv sync --locked
uv lock --check
```

- Installa il frontend e gli strumenti browser:

```bash
cd ~/projects/dante
pnpm install --frozen-lockfile
pnpm --filter @dante/web exec playwright install chromium
pnpm --filter @dante/web exec playwright install-deps chromium
```

Controlla le versioni realmente utilizzate. Mobile e Android emulator sono facoltativi per lo sviluppo Web/backend: segui il runbook frontend se servono.

## 4. Database: ambiente persistente indipendente

Fonti vincolanti: [Database System of Record](docs/database/README.md), [Dictionary](docs/database/dictionary/README.md), [Compose LOCAL](infra/compose/README.md), [bootstrap workstation sezione 18](docs/development/local-backend-workstation-bootstrap.md#18-bootstrap-and-operate-dante-local-postgresql), [backend README](apps/backend/README.md).

Non importare un dump di Mattia o di un altro ambiente. Non installare PostgreSQL direttamente su Windows o Ubuntu. La configurazione Compose e l'immagine del repository creano PostgreSQL e le estensioni richieste (inclusi PostGIS, vector e le estensioni dichiarate in infra/local/postgres/initdb). Le migrazioni materializzano schema, tabelle, viste, routine, trigger, indici, vincoli e ACL. Il database persistente LOCAL deve essere distinto dai database effimeri di test.

### 4.1 Generazione e custodia credenziali

Genera segreti indipendenti sulla nuova macchina, con un generatore crittografico (Python secrets). Per ogni file usa creazione esclusiva, permessi 0600, directory private e non stampare i valori. Prima di creare i file verifica .gitignore e git check-ignore. Non rigenerare un segreto già utilizzato in un database persistente.

- infra/compose/secrets/postgres_password.local: password admin PostgreSQL (nome contrattuale).
- Password indipendenti di migrator, runtime e observer, in file locali ignorati; convenzione suggerita: dante_migrator_password.local, dante_runtime_password.local, dante_observer_password.local.
- App backend: apps/backend/.env.local, creato dal relativo .env.example e dalle impostazioni effettive del codice; contiene esclusivamente le credenziali necessarie al runtime, mai la password admin/migrator.
- Chiavi Auth: pepper, CSRF, OTP e, se si abilita Email Platform, chiave payload separata. Usa materiale distinto per ogni finalità/key ID, in Base64URL canonico senza padding (32 byte casuali o requisito più restrittivo del codice). Controlla il formato nei settings e nei test; non copiare le chiavi fisse del harness E2E.
- Account di sviluppo: password propria, separata da tutte le precedenti, custodita in un file *.local o password manager.
- Eventuali configurazioni Grafana, OAuth, email esterna, API AI e AWS sono opzionali e non devono essere copiate dall'ambiente del proprietario.

Il template backend è apps/backend/.env.example, quello Web apps/web/.env.example, quello osservabilità infra/observability/.env.example. La guida [config e segreti](docs/development/config-and-secrets-v0.md) e i modelli Pydantic in apps/backend/src/dante/platform/config/ sono autoritativi. Ispeziona anche le configurazioni AI ed Email del checkout. Non assumere che il template elenchi ogni variabile aggiornata; identifica quelle obbligatorie e quelle legate a feature opzionali, senza stampare valori locali.

### 4.2 Build e avvio PostgreSQL

Prima verifica che la porta 5432 e il progetto Compose dante-local non appartengano a un'altra installazione. Se esiste già un volume, accertati che sia il database della collaboratrice e conserva dati e credenziali esistenti. Segui la sezione 18.1 del bootstrap per la creazione della password admin.

```bash
cd ~/projects/dante
docker compose -f infra/compose/local.yaml config --quiet
docker compose -f infra/compose/local.yaml build postgres
docker compose -f infra/compose/local.yaml up -d --wait postgres
docker compose -f infra/compose/local.yaml ps
```

Il binding PostgreSQL deve rimanere locale (127.0.0.1); non avviare il profilo observability per errore. Verifica health, versione effettiva, estensioni previste. Non cancellare i volumi se qualcosa non funziona.

### 4.3 Provisioning delle identità database

Dal backend esegui il comando canonico `uv run --locked python -m dante.platform.database.provisioning`. Prima fornisci al solo processo le variabili sotto, leggendo i valori dai file locali (non inserirli letteralmente nel prompt, nella history o negli argomenti del comando):

- DANTE_DATABASE__HOST=127.0.0.1, DANTE_DATABASE__PORT=5432, DANTE_DATABASE__NAME=dante
- DANTE_ADMIN__USER=postgres e DANTE_ADMIN__PASSWORD
- DANTE_MIGRATOR__PASSWORD, DANTE_RUNTIME__PASSWORD, DANTE_OBSERVER__PASSWORD

Il comando crea/verifica le identità dante_owner (NOLOGIN), dante_migrator, dante_runtime e dante_observer secondo i permessi canonici. Evita SQL amministrativo improvvisato, grant generici o l'uso del superuser per il backend Web. Usa il runbook e la sorgente provisioning se il contratto è cambiato. Disattiva shell tracing e rimuovi il contesto amministrativo dopo l'esecuzione.

### 4.4 Migrazioni Alembic

Dal backend, in un processo dedicato con le sole coordinate DB e DANTE_MIGRATOR__PASSWORD lette dal segreto locale:

```bash
uv run --locked alembic heads
uv run --locked alembic upgrade head
uv run --locked alembic current
```

Verifica che current corrisponda al head effettivo del checkout. Non hardcodare una revisione storica, non stamp, non modificare migrazioni già applicate, non creare tabelle a mano. In caso di divergenza o più head inattesi, fermati, verifica le fonti e segnala il problema. Confronta la materializzazione con docs/database/dictionary/scope.json (current_materialization) e le verifiche di catalogo del checkout quando disponibili. Non pretendere che una vecchia conta documentale rappresenti il branch attuale.

### 4.5 Runtime .env.local, utente e dati iniziali

Crea apps/backend/.env.local con DANTE_ENV=local e le impostazioni del template, impostando host/porta/nome locali e DANTE_DATABASE__USER=dante_runtime con la corrispondente password locale; compila le chiavi Auth e canonical_web_origin coerente con il Web LOCAL (template/runbook). Conserva i valori di tuning del repository, senza inventarne altri. Configura eventuale email di sviluppo solo se necessaria e usando un servizio di cattura locale documentato. Non richiedere email esterna reale.

Idoneità account: usa il provisioning LOCAL/DEV documentato in [Dogfood e Personas](docs/development/pre-vertical-dogfood-personas.md) dopo le migrazioni. Esempio dal backend, con file segreti già creati:

```bash
uv run --locked --env-file .env.local python -m tooling.pre_vertical_foundation.dogfood \
  --email developer.local@example.com \
  --password-file ../../infra/compose/secrets/pre_vertical_dogfood_password.local \
  --migrator-password-file ../../infra/compose/secrets/dante_migrator_password.local
```

Verifica il comando effettivo con --help e la sorgente, non divulgare la password. Usa un indirizzo sintetico locale, distinto da account reali. Il seed crea/verifica Account, identità email verificata, credenziale e contesto Person; non è il flusso di registrazione prodotto. In alternativa usa le personas sintetiche documentate; non caricare dati di altre persone. Le personas di base non producono attività, eventi, routine e sessioni della Timeline.

Verifica che i dati/configurazioni di sistema richiesti dal checkout siano popolati dalle migrazioni/bootstrap e che l'utente di sviluppo possa accedere a Home, Timeline e aree disponibili. Se manca un dato necessario, individua il meccanismo ufficiale di bootstrap: segnala le lacune invece di inventare INSERT o copiare il database del proprietario. Dati di prova aggiuntivi si creano tramite UI/API o fixture approvate.

## 5. Avviare DANTE per lo sviluppo quotidiano

PostgreSQL deve essere già avviato e pronto. Usa terminali separati in WSL.

**Backend (terminale 1):**
```bash
cd ~/projects/dante/apps/backend
uv run --locked --env-file .env.local uvicorn dante.bootstrap.app:create_app --factory --reload
```

**Frontend (terminale 2):**
```bash
cd ~/projects/dante
pnpm --filter @dante/web dev
```

Se servono impostazioni frontend, usa le modalità previste da Vite e apps/web/.env.example; nessuna chiave server nel frontend. Il Vite LOCAL usa normalmente http://localhost:5173 e proxy /api/v1 al backend loopback :8000. Usa l'indirizzo canonico coerente con le impostazioni auth e le origini previste. Verifica la readiness reale e accedi con l'account sintetico.

```bash
curl -fsS http://127.0.0.1:8000/health/live
curl -fsS http://127.0.0.1:8000/health/ready
```

Per arrestare usa Ctrl+C nei terminali e, se desiderato, `docker compose -f infra/compose/local.yaml stop postgres` dalla root. Al successivo avvio riutilizza credenziali e volume. Non utilizzare down --volumes: cancella i dati. Per cambiare branch/contenuto verifica stato Git, compatibilità migration head e piano di aggiornamento; non fare downgrade/reset automatici del DB.

## 6. Servizi esterni e modalità di prova

- Claude Code è lo strumento di sviluppo; non richiede una chiave OpenAI di DANTE per modificare il codice.
- L'AI live del prodotto, Google/Apple OAuth, SES, email esterna, Grafana Cloud e altri provider richiedono credenziali/autorizzazioni individuali solo quando la rispettiva funzionalità è oggetto di sviluppo. Per l'onboarding NON attivare servizi cloud, non fare chiamate a pagamento o inviare email reali. Usa i default LOCAL supportati e i meccanismi deterministici previsti. Se una funzione resta non disponibile senza chiave, documentala come non verificata.
- Per signup/recovery o prove browser esistono i harness del repository, ad esempio tooling/serve-access-auth-stack.py e tooling/serve-access-auth-local-uat.py. Leggi il codice e il runbook prima di invocarli. Usano database effimeri separati e possono distruggerli allo shutdown; non sono l'ambiente persistente quotidiano. Non attivare SES/UAT reale. La cattura email locale e il harness test sono preferibili per prove isolate.
- Osservabilità cloud, profili UAT, backup/recovery avanzati, mobile/emulatori sono fuori dal minimo necessario; le guide di infra/compose e i runbook dedicati governano la loro configurazione.

## 7. Verifiche e report di installazione

Prima di dichiarare l'ambiente pronto verifica e annota, senza valori segreti:
- Branch/HEAD, versione strumenti, WSL2, integrazione Docker, pin Python, Node, pnpm, lockfile invariati.
- PostgreSQL healthy, versione ed estensioni; identità/permessi del provisioning, Alembic current=head, catalogo/configurazioni iniziali compatibili con il checkout.
- Backend live/ready, Web raggiungibile, login reale con account locale, Home/Timeline e navigazione base disponibili.
- Una prova di persistenza con dati sintetici controllati (creazione tramite UI/API, riavvio normale, verifica che i dati rimangano). Non eseguire reset distruttivi.
- Segreti e output locali ignorati da Git, nessun servizio esterno attivato per errore, nessuna modifica applicativa non richiesta.
- Smoke e verifiche non mutanti proporzionate all'onboarding:

```bash
cd ~/projects/dante
git diff --check
python3 tooling/testing/verify_test_integrity.py
pnpm --filter @dante/web typecheck
pnpm architecture:check
git status --short
```

Per implementazioni future si applica [testing-standard.md](docs/development/testing-standard.md), incluse regressioni reali, registro test e gate locale. Non sostituire prove end-to-end con semplici check strutturali. Se un check non viene eseguito o fallisce, riportalo come NOT RUN/FAIL/BLOCKED, non come PASS. Non avviare GitHub Actions: la policy attuale è di verifica locale.

Dai all'utente un riepilogo delle fasi riuscite, dei blocchi, delle integrazioni opzionali non configurate e dei comandi per riavviare il giorno dopo. Nel report non includere segreti. Se l'installazione richiede modifiche repository, proponile come scope separato e attendi l'approvazione.

## 8. Collaborare senza interferire con il lavoro degli altri

Il branch docs/developer-onboarding serve per leggere questa guida e installare il codice del suo checkout. Non lavorare direttamente sul branch da cui è stato derivato, e non sviluppare sul branch di onboarding.

Per il primo compito:
1. Concorda con Mattia lo scope (es. avatar, animazione, strumento indipendente, frontend o database).
2. Individua il branch base approvato (normalmente main attuale per un nuovo scope; un branch attivo non integrato solo se esplicitamente necessario e autorizzato).
3. Crea un branch limitato alla funzionalità, verifica il worktree e leggi le fonti del dominio interessato.
4. Applica [regole di sviluppo](docs/development/operating-rules.md), [branching](docs/development/branching-and-environments.md), [test](docs/development/testing-standard.md). Non modificare product behavior o UI senza requisiti approvati, né la Timeline, l'AI, l'auth o altre aree condivise fuori dal perimetro.
5. Le modifiche DB vengono introdotte attraverso revisioni forward e relative mappature/dizionario/test, non attraverso modifiche manuali al database condiviso. I database locali rimangono indipendenti.
6. Commit e push solo quando autorizzati; Pull Request e revisione prima dell'integrazione su main protetto. Non fare force push, non modificare file generati a mano, non cambiare policy/repository settings.

## Riferimenti

- [Bootstrap workstation backend](docs/development/local-backend-workstation-bootstrap.md)
- [Sviluppo frontend locale](docs/development/frontend-local-development.md)
- [Backend README](apps/backend/README.md)
- [Compose LOCAL e persistenza](infra/compose/README.md)
- [Database](docs/database/README.md)
- [Dogfood e Personas](docs/development/pre-vertical-dogfood-personas.md)
- [Configurazione e segreti](docs/development/config-and-secrets-v0.md)
- [AGENTS.md](AGENTS.md)
- [CONTRIBUTING.md](CONTRIBUTING.md)
- [Politica branch e ambienti](docs/development/branching-and-environments.md)
