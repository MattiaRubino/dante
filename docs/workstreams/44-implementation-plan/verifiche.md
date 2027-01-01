# Verifiche, rilascio e ripresa per Codex

[Indice 44](README.md) · [Schede](blocchi.md) · [Matrice](copertura.md) · [Standard di test del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/testing-standard.md) · [Regole operative](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/AGENTS.md)

Il piano originario è documentale. Per le prove eseguite sul ramo vedere il [registro](registro.md#evidenze) e i [riscontri B14](#percorsi-b14).

**Dopo B14 · E.** Il [caso integrato](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) prepara due lezioni consecutive di 70 minuti e un impegno il terzo giorno. Verificare che liberare quel giorno renda possibile tenere ferma la prima lezione e invalidi il piano precedente anche con destinazione ancora disponibile. A parte, avviare una sessione sulla lezione o provocare il fallimento dell’ultima creazione. Confrontare orari, identità delle due istanze, ricevuta e ripetizione dello stesso turno. [Stato corrente](registro.md#completamento). Le evidenze B14 sotto restano storiche.

<a id="ciclo"></a>

## 1. Ciclo di ogni blocco

1. Confermare la revisione dei documenti e le differenze di B00. Rileggere lo standard di test sulla versione effettiva, il codice, le regole del dominio e le prove che possiedono il comportamento. Non usare l’ultimo messaggio di una chat come unico handoff.
2. Scrivere il delta previsto in termini osservabili. Per un difetto identificare la regressione e quando possibile dimostrarla prima della correzione. Per una nuova capacità definire caso positivo, rifiuto o limite e interazione rischiosa con la capacità confinante.
3. Introdurre prima i contratti compatibili e la lettura. Per i dati eseguire il piano di migrazione applicabile, poi i comandi e il componente UI autorizzato. Mantenere escluso il percorso non pronto. Non collegare un nuovo endpoint a una superficie che ne interpreta male gli errori.
4. Aggiornare le prove nel punto più piccolo che osserva davvero il requisito. Collegare i nuovi file a [test-case-registry.json](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/test-case-registry.json) e alle procedure di esecuzione secondo lo standard corrente. Non registrare gli scenari di ricerca come test superati.
5. Eseguire i controlli mirati pertinenti. A fine blocco indicare esito locale, verifiche mancanti, dipendenze aperte e rientro. Per accettazione complessiva seguire la procedura del ramo su un’unica versione coerente. Non attribuire a una nuova build prove raccolte su un’altra revisione.
6. Aggiornare documentazione di progetto, mappa attiva e handoff nei rispettivi proprietari. Riportare lavoro completato e successivo punto sicuro. Le istruzioni Git della sessione e del repository governano pubblicazione e integrazione.

<a id="generalita"></a>

### Copertura delle regole

Applicare lo [standard di copertura](../../development/testing-standard.md#rule-coverage) a tutte le famiglie 42–47, anche in riesame. Per ogni regola riportare nel [registro](registro.md#generalita) gli ingressi raggiungibili, le dimensioni variate, gli effetti verificati e i residui. Separare comprensione del turno, decisione di dominio e risultato persistito. Una costante derivata da un esempio richiede un riferimento al vincolo di dominio oppure la sua rimozione. Se l’ID riguarda uno scenario specifico, mantenere aperto il contratto generale finché restano lacune.

## 2. Punti di partenza verificati nel candidato

| Fonte | Dove cercare la prova già esistente | Cosa deve aggiungere il nuovo percorso se assente |
|---|---|---|
| [Chat PostgreSQL](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py#L90-L408) | Conversazione privata, storia lunga e varianti. | Esito per request anche fuori finestra, due schede, perdita di risposta e separazione della ricevuta autonoma. |
| [Tentativi e ripartenza](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py#L410-L681) | Contabilità del provider e recupero nel candidato. | Prenotazione non duplicata, esposizione incerta oltre chat, rettifica e trasferimento di autorità. |
| [Contesto e preferenze](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py#L800-L1060) | Verifica delle fonti prima di esporre e preferenze confermate. | Cessione del sostegno, sospensione per campo e nessuna riapparizione dopo ricostruzione. |
| [Proposte e azioni](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py#L1061-L1375) | Sessione, ramo, stato effettivo, interpretazione e verifica della ricevuta. | Composizione con incerta necessità, rigenerazione e seguito obbligatorio. |
| [Trasporto Web](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) | Rilettura del turno e condizioni di trasporto. | Errori tipizzati per operazione, timestamp inattendibile, chiusura del canale senza stop dell’incarico. |
| [Home in browser](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts) | Percorso fra viste, ricarica e rimozione. | Verificare anche focus, IME, scorrimento, resa degli esiti e due sessioni ove rilevante. Evitare la duplicazione della stessa navigazione se basta una nuova asserzione. |
| [Ripristino](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_recovery_email_reopen.py) e [soppressioni](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/platform/recovery/test_suppression_ledger.py) | Prove precedenti su famiglie diverse. | Aggiungere prove AI con formati e proprietari propri. Il risultato email non vale come accettazione AI. |

## 3. Scenari integrati da dimostrare sulla versione candidata

**Cicli fra automazioni.** Eseguire nelle fasi proprietarie le [prove di causalità e continuità](cicli-automazioni.md#prove) e riunire in B14 i risultati [V31–V50](../../architecture/ai/43-low-level-design/raccordi-casi.md#cicli). Per i rifiuti verificare anche la mancanza di effetti, invocazioni e nuove prenotazioni. Per il percorso positivo verificare che rimangano disponibili l’avviso richiesto, il riscontro e lo stop. Documentare separatamente le capacità esterne ancora escluse.

| Percorso | Preparazione e sequenza | Osservazioni obbligatorie |
|---|---|---|
| A · Conversazione | Generare due rami da una domanda. Riaprire il primo, citare una risposta, eliminare la fonte da un’altra scheda. | Solo antenati del ramo selezionato. Nessuna nuova spesa di navigazione. La citazione ritirata non entra nel contesto o nella pubblicazione. |
| B · Ricevuta persa | Ritardare la risposta dopo commit e leggere una finestra che non contiene il turno. Presentare di nuovo la stessa busta, poi stessa chiave con fuso diverso. | Una sola accettazione, stesso riscontro, conflitto sulla variante incompatibile. Nessun recupero di testo dopo eliminazione. |
| C · Avviso unico | Data, zona e clock controllati. Integrare NO_WINDOW, sette slot, un buco, due worker, stop e cambio termine. Eseguire entrambi gli ordini di stop e pubblicazione. | Una sola occasione. Nessun falso storico sullo slot mancante. Se vince lo stop, nessuna card. Se vince il deposito, stato già pubblicato. |
| D · Memoria | Base 45 minuti di sera, eccezione mattina, rettifica, ritiro della chat e ricostruzione indice con un secondo sostegno prima dipendente e poi indipendente. | Valori per campo, scadenza corretta nella zona, nessun rinforzo da sintesi. La regola adottata e l’orario personale salvato restano gestibili senza chat. Provare anche oblio separato e ritiro inverso secondo [D1](chiusura-ai-conoscenza.md#d1). |
| E · Piano | Spostamento condizionato di oc16. Liberare un’alternativa altrove e cambiare anche lo stato della sessione in una seconda variante. | Il server blocca la conferma superata. Nessuna riduzione della preparazione o modifica della serie. Una soluzione a X fisso smentisce la necessità. |
| F · Costo | Presa ammessa, esito esterno ambiguo, cancellazione del turno, riscontro tardivo identico da due vie, poi rettifica. | Nessun retry cieco. Registrare un solo effetto contabile per prova. Mantenere il rischio fino alla sua risoluzione. |
| G · Recupero | Copia anteriore a ritiro, comando e possibile invio. Vecchia generazione in ritardo. Nuova versione senza lettore compatibile. | Interdizione prima della riapertura, quarantena e saldo prudente. Nessun invio da vecchia epoca. Solo la prova lecita può essere acquisita tardivamente. |
| H · Dati e destinatario | Due account, risultati con titoli uguali e fonti con platee diverse. Variare i permessi durante l’inferenza. | Isolamento su risultati, conteggi, cache e telemetria. Nessuna seconda rotta dopo un divieto. |
| I · Qualità e risorse | Configurazione economica e più capace sullo stesso incarico, quota insufficiente e indisponibilità locale. | Le facoltà restano identiche. Limiti dichiarati, nessuna uscita esterna non ammessa. Controlli di stop e ritiro disponibili senza il modello. |

Per i casi temporali ripetere dove pertinente in fusi diversi e ai confini DST. Per i casi conversazionali verificare le forme IT/EN con citazione, rettifica e frase riportata. Una sessione simulata non dimostra l’esito su database reale. Le prove esterne su provider, UAT, ripristino o hardware richiedono il rispettivo ambiente autorizzato.

**Prove di sviluppo successive per C–F.** Per ripetere i [percorsi locali](registro.md#percorsi-locali) usare la stessa base migrata, due lavoratori distinti, gli ordini inversi di cancellazione e pubblicazione, entrambe le origini della durata e il limite civile dell’eccezione. Per il piano verificare il contenuto della nuova conferma a bersaglio fermo e le due collocazioni originarie. Per il costo tenere fissi tentativo e invocazione fra i canali e ricontrollare il saldo dopo il ritorno della prova superata. Le righe storiche sotto conservano il perimetro del primo B14. La riunione finale A–I attende ancora il via.

**Prove di sviluppo successive per A, B, G, H e I.** Usare i [comandi e i risultati del registro](registro.md#percorsi-rimanenti). In A separare il ritiro prima dell’invio da quello successivo all’esposizione. In B attendere il commit, avanzare di una finestra intera e cambiare la zona della vista. Controllare la busta originale, la variante incompatibile e il ritiro. Il via per [A e B locali](registro.md#schede-concorrenti) è limitato a questi due casi. La validazione globale rimane separata.

In G affiancare alla prova di ripristino fisico locale una copia che precede sia il ritiro sia lo stop. Anche dopo una ricevuta verificata la storia mancante impedisce la ripresa. Per H usare chiavi e titoli uguali su due account e ritirare prima una sessione, poi l’altra, in prove distinte. Per I confrontare le stesse domande tra profili autorizzati e verificare separatamente il diniego per risorse. Non ripetere chiamate a pagamento per il solo aggiornamento dei conteggi.

<a id="percorsi-b14"></a>

### B14 · Riscontri sulla revisione precedente `4728a8d87`

Le lettere corrispondono alla tabella precedente. L’esecuzione browser è stata interrotta. La tabella riassume i casi osservati e le asserzioni disponibili. La revisione successiva `28a39ae87` resta da validare alla fine, su richiesta esplicita del proprietario. Ogni riga rinvia all’asserzione proprietaria. [Revisione e comandi](registro.md#esito-b14) · [Decisione per profilo](copertura.md#limiti-b14).

| Percorso | Osservazione e limite |
|---|---|
| A · Conversazione | [Home](../../../apps/web/e2e/auth/home-chat.spec.ts) e [chat privata](../../../apps/backend/tests/integration/database/test_home_chat.py) verificano ramo, continuità e ritiro. [Ricerca](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) controlla la perdita della fonte. [Sequenza unica verificata](registro.md#schede-concorrenti) con ritiro concorrente da un’altra scheda durante la citazione e controllo di spesa e pubblicazione. |
| B · Ricevuta persa | [Due schede](../../../apps/web/e2e/auth/home-chat.spec.ts) e [turn_outcome_scopes_request_beyond_window_without_replaying](../../../apps/backend/tests/integration/database/test_home_chat.py) coprono risposta persa, turno oltre finestra, riscontro per richiesta, conflitto e ritiro. La sonda IT/EN sul fuso è separata. [Cambio di zona verificato](registro.md#schede-concorrenti) nella stessa sequenza browser oltre la finestra dei venti turni. |
| C · Avviso unico | [Monitoraggio privato](../../../apps/backend/tests/integration/database/test_private_watch.py) e [presa e pubblicazione](../../../apps/backend/tests/integration/database/test_durable_work.py) coprono sette posizioni con un buco, stop prima del deposito, stop successivo, revisione del termine, scadenza, due osservatori e ricontrollo. Con inserimento concorrente 0 card, poi 1 col nuovo titolare. Gli ordini sono forzati in casi distinti. |
| D · Memoria | [Regole e sostegni](../../../apps/backend/tests/integration/database/test_personal_memory.py), [fonti](../../../apps/backend/tests/integration/database/test_adaptation_sources.py) e [indice](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) verificano correzione per campo, scadenza, ritiro e indipendenza delle conferme. Resta la ricostruzione congiunta di indice e sostegni nella stessa storia dopo l’eccezione. |
| E · Piano | [Occorrenza](../../../apps/backend/tests/integration/database/test_occurrence_adoption.py) blocca la base superata e preserva la singola decisione. [Controfattuale](../../../apps/backend/tests/unit/modules/intelligence/test_plan_verification.py) distingue soluzione a X fisso, necessità e ricerca incompleta su settimana sintetica. Esclusa la composizione fra richiesta condizionale, piano reale, alternativa liberata e sessione cambiata. |
| F · Costo | [worker_and_day_change_do_not_duplicate_a_late_charge_or_a_correction](../../../apps/backend/tests/integration/database/test_durable_work.py) usa due transazioni e un solo tentativo anche con turno eliminato. Da 10 si passa a 3 confermati e 7 esposti, due finali identici danno 6, una rettifica porta a 11, un incremento a 13 anche dopo replay. Generazione superata respinta, 0 nuovi incarichi o card. [Saldo affiancato](../../../apps/backend/tests/integration/database/test_home_chat.py) verifica l’assenza di reinvio. Ricevute sintetiche. |
| G · Recupero | [Copia PostgreSQL](../../../apps/backend/tests/integration/database/test_durable_work.py) anteriore a stop e pubblicazione isolata, vecchia generazione e lettore incompatibile respinti. [Ritiro](../../../apps/backend/tests/integration/database/test_personal_memory.py) e [riconciliazione](../../../apps/backend/tests/integration/database/test_connector_recovery.py) hanno controlli propri. Mancano recupero fisico da WAL e attestazione indipendente dopo perdita dell’host. |
| H · Dati e destinatario | [Due account e revoca](../../../apps/backend/tests/integration/database/test_home_chat.py) verifica titoli identici, log e ricontrolli prima di esposizione e pubblicazione. [Accesso](../../../apps/backend/tests/unit/modules/intelligence/test_private_read_policy.py) e [ricerca](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) limitano i risultati. Restano cache distribuite e cambi di destinatario reale durante l’inferenza. |
| I · Qualità e risorse | [Rotte](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py), [capacità](../../../apps/backend/tests/unit/modules/intelligence/test_capacity.py), [laboratorio](../../../apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py) e [invio](../../../apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py) coprono quote, rifiuto e tentativi su sostituti. [Stop](../../../apps/backend/tests/integration/database/test_private_watch.py) resta indipendente dal modello. Mancano confronto su compito reale, hardware e profili economici misurati. |

## 4. Comandi di riferimento per la fase di sviluppo

Usare le versioni e gli ambienti previsti dal ramo destinatario. Questi esempi si riferiscono agli script verificati sul candidato. Eseguire solo i gruppi pertinenti nella fase mirata, conservando la procedura integrale per l’accettazione. La generazione del client modifica artefatti e va usata solo quando cambia la fonte del contratto.

Dalla radice del progetto applicativo, controlli strutturali e dipendenze.

```bash
python3 tooling/check-test-file-names.py
python3 tooling/testing/verify_test_integrity.py
pnpm architecture:check
```

Per variazioni API, dopo aver preparato la composizione richiesta dal generatore.

```bash
pnpm api:generate
pnpm generated:check
pnpm --filter @dante/api-client typecheck
pnpm --filter @dante/web typecheck
```

Esempi di controlli specifici da apps/backend con ambiente del progetto attivo e PostgreSQL di test già predisposto per il secondo comando.

```bash
python -m pytest tests/unit/modules/intelligence/test_home_dialogue.py
python -m pytest -m postgres tests/integration/database/test_home_chat.py
```

Aggiungere Ruff e mypy sui percorsi modificati secondo lo standard. Per Web dalla radice con configurazione della sessione richiesta dalla suite.

```bash
pnpm --filter @dante/web exec vitest run src/features/home/ui/ai-surface/chat-transport.test.ts
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts e2e/auth/home-chat.spec.ts --project=chromium --workers=1
```

La [configurazione principale](../../../apps/web/playwright.config.ts) esclude auth. La [configurazione autenticata](../../../apps/web/playwright.auth.config.ts) dichiara Chromium, Firefox e WebKit con un worker per istanza. L’esempio mirato seleziona Chromium. Per l’accettazione integrale usare lo [standard vigente](../../development/testing-standard.md) sulla stessa revisione e impronta, indicando il ramo candidato. Vedi [comando parallelo eseguito](registro.md#esito-b14).

```bash
DANTE_GATE_BRANCH=codex/phase-2-ai python3 tooling/testing/run_complete_gate.py
```

## 5. Consegna a una sessione successiva

| Campo | Contenuto richiesto |
|---|---|
| Fonti | SHA documentale, ramo applicativo, SHA iniziale e finale, stato della copia di lavoro, confronto con main. |
| Ambito | Blocco, funzioni incluse, limiti espliciti, requisiti e AC interessati. |
| Modifiche | File proprietari e generati, eventuale migrazione, configurazione, versione dei lettori e differenze rispetto alla specifica. |
| Evidenze | Comandi effettivamente eseguiti, ambiente, risultato, percorso dei log ammessi. Distinguere verificato, fallito, bloccato e non eseguito. |
| Stato operativo | Capacità abilitate, dati scritti, obblighi in corso, primo punto incompatibile, via sicura di rientro. |
| Ripresa | Primo passo non concluso, prerequisito mancante, autore competente ed eventuale scelta di prodotto circoscritta. |

La chiusura richiede che ogni obbligo nel perimetro sia verificato o esplicitamente escluso dall’attivazione. Un controllo incompleto non si trasforma in un risultato positivo perché è finita la sessione.
