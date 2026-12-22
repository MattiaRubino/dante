# Verifiche, rilascio e ripresa per Codex

[Indice 44](README.md) · [Schede](blocchi.md) · [Matrice](copertura.md) · [Standard di test del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/testing-standard.md) · [Regole operative](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/AGENTS.md)

Le attività qui descritte sono istruzioni per la futura fase applicativa. Nella revisione documentale non sono stati eseguiti test applicativi, migrazioni, confronti di modelli o invii reali.

<a id="ciclo"></a>

## 1. Ciclo di ogni blocco

1. Confermare la revisione dei documenti e le differenze di B00. Rileggere lo standard di test sulla versione effettiva, il codice, le regole del dominio e le prove che possiedono il comportamento. Non usare l’ultimo messaggio di una chat come unico handoff.
2. Scrivere il delta previsto in termini osservabili. Per un difetto identificare la regressione e quando possibile dimostrarla prima della correzione. Per una nuova capacità definire caso positivo, rifiuto o limite e interazione rischiosa con la capacità confinante.
3. Introdurre prima i contratti compatibili e la lettura. Per i dati eseguire il piano di migrazione applicabile, poi i comandi e il componente UI autorizzato. Mantenere escluso il percorso non pronto. Non collegare un nuovo endpoint a una superficie che ne interpreta male gli errori.
4. Aggiornare le prove nel punto più piccolo che osserva davvero il requisito. Collegare i nuovi file a [test-case-registry.json](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/test-case-registry.json) e alle procedure di esecuzione secondo lo standard corrente. Non registrare gli scenari di ricerca come test superati.
5. Eseguire i controlli mirati pertinenti. A fine blocco indicare esito locale, verifiche mancanti, dipendenze aperte e rientro. Per accettazione complessiva seguire la procedura del ramo su un’unica versione coerente. Non attribuire a una nuova build prove raccolte su un’altra revisione.
6. Aggiornare documentazione di progetto, mappa attiva e handoff nei rispettivi proprietari. Riportare lavoro completato e successivo punto sicuro. Le istruzioni Git della sessione e del repository governano pubblicazione e integrazione.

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
| D · Memoria | Base 45 minuti di sera, eccezione mattina, rettifica, ritiro della chat e ricostruzione indice con un secondo sostegno prima dipendente e poi indipendente. | Valori per campo, scadenza corretta nella zona, nessun rinforzo da sintesi. La regola adottata resta gestibile. |
| E · Piano | Spostamento condizionato di oc16. Liberare un’alternativa altrove e cambiare anche lo stato della sessione in una seconda variante. | Il server blocca la conferma superata. Nessuna riduzione della preparazione o modifica della serie. Una soluzione a X fisso smentisce la necessità. |
| F · Costo | Presa ammessa, esito esterno ambiguo, cancellazione del turno, riscontro tardivo identico da due vie, poi rettifica. | Nessun retry cieco. Registrare un solo effetto contabile per prova. Mantenere il rischio fino alla sua risoluzione. |
| G · Recupero | Copia anteriore a ritiro, comando e possibile invio. Vecchia generazione in ritardo. Nuova versione senza lettore compatibile. | Interdizione prima della riapertura, quarantena e saldo prudente. Nessun invio da vecchia epoca. Solo la prova lecita può essere acquisita tardivamente. |
| H · Dati e destinatario | Due account, risultati con titoli uguali e fonti con platee diverse. Variare i permessi durante l’inferenza. | Isolamento su risultati, conteggi, cache e telemetria. Nessuna seconda rotta dopo un divieto. |
| I · Qualità e risorse | Configurazione economica e più capace sullo stesso incarico, quota insufficiente e indisponibilità locale. | Le facoltà restano identiche. Limiti dichiarati, nessuna uscita esterna non ammessa. Controlli di stop e ritiro disponibili senza il modello. |

Per i casi temporali ripetere dove pertinente in fusi diversi e ai confini DST. Per i casi conversazionali verificare le forme IT/EN con citazione, rettifica e frase riportata. Una sessione simulata non dimostra l’esito su database reale. Le prove esterne su provider, UAT, ripristino o hardware richiedono il rispettivo ambiente autorizzato.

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

La [configurazione principale](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/playwright.config.ts) esclude auth. Usare la [configurazione autenticata](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/playwright.auth.config.ts) che nel candidato dichiara chromium con un worker. Ricontrollare le configurazioni sul ramo effettivo. Per accettazione integrale seguire lo [standard vigente](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/testing-standard.md#L80-L107) e tutti i gruppi della procedura completa sulla stessa revisione e impronta del worktree.

```bash
bash tooling/verify-all-current-tests-local.sh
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
