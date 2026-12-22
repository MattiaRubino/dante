# B00 · Compatibilità, acquisizione del candidato e migrazioni

[Indice 44](README.md) · [Inventario per file](inventario.md) · [Regole di partenza del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/AGENTS.md) · [Baseline del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md)

## 1. Fissare le tre versioni

| Fonte | Identificazione alla revisione | Autorità |
|---|---|---|
| Progetto | docs/ai-research, 41 e 42–44 alla medesima revisione documentale | Scelte concordate, disegno e sequenza. Non contiene il runtime. |
| Main osservato | [950384e7c](https://github.com/MattiaRubino/dante/commit/950384e7c899c0054c5eb50641e62151610f2fac) | Fotografia integrata da ricontrollare sul remoto protetto all’avvio. |
| Candidato AI osservato | [d4ccaf605](https://github.com/MattiaRubino/dante/commit/d4ccaf6051fa393036eed984ce6afce52e7f68d5) su codex/phase-2-ai | Codice e documentazione da valutare. Le prove storiche non certificano la nuova composizione. |

Per lo sviluppo seguire il ramo destinatario previsto dalle regole applicative e dalle istruzioni dell’utente. Per una nuova integrazione la base è il main protetto corrente. Se si continua su un candidato autorizzato registrare lo scarto dalla versione integrata. Non scegliere il ramo Timeline in base a un vecchio handoff. Non fondere la radice orfana di ricerca con la storia del codice.

Dalla radice del worktree applicativo leggere AGENTS.md prima di modificare. Rilevare ramo, stato e differenze senza cancellare interventi esistenti. Verificare handoff, mappa di implementazione, piano attivo e standard di test correnti. [ai-implementation.md](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/workstreams/ai-implementation.md#L1-L9) nel candidato si dichiara storico. Non usarlo come istruzione di ripresa. Per ogni concetto leggere le specifiche pertinenti in docs/domain/concepts, comprese le parti aggiuntive. Per DB leggere anche [Dictionary e procedure](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/README.md) e la materializzazione corrente.

## 2. Cosa esiste nella fotografia

| Perimetro confrontato | File main | File candidato | Identici | Nuovi nel candidato | Diversi nello stesso percorso |
|---|---:|---:|---:|---:|---:|
| Backend modules/chat | 0 | 20 | 0 | 20 | 0 |
| Web Home ai-surface | 1 | 11 | 0 | 10 | 1 |
| Backend modules/intelligence | 34 | 47 | 27 | 13 | 7 |
| Backend modules/temporal | 91 | 95 | 89 | 4 | 2 |
| Migrazioni nominate 203–206 del candidato | 0 | 4 | 0 | 4 | 0 |

Il confronto è statico. Identità di file non implica identità di composizione. In particolare il riuso dei servizi può dipendere da bootstrap, versioni di schema o privilegi diversi. L’assenza di un percorso in main non esclude un’altra implementazione della funzione.

## 3. Recupero dei prerequisiti prima di intervenire sul relativo blocco

Se il percorso è già presente confrontare firma, comportamento e prove, quindi riusarlo. Se è assente, ricomporre i prerequisiti sotto come cambi applicativi separati secondo le procedure del progetto. B00 è inventario e decisione di perimetro. Il recupero avviene nel primo blocco che consuma il requisito. Non dare per disponibile il candidato intero.

| Ordine di acquisizione | Cosa preservare o adattare | Verifica che consente il passo seguente |
|---|---|---|
| R1 · Fondazioni, B01 | Ruoli, autenticazione, bootstrap, WorkContract, EffectOutcome, policy e limiti di ambiente. Confrontare [Work](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/work.py) e [Effects](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/effects.py) col codice destinatario. | La lettura non concede una nuova facoltà di scrittura. Il bootstrap non avvia invii reali per effetto della sola presenza dell’adattatore. |
| R2 · Persistenza preesistente, prima di B02 | Verificare [203](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_203_home_chat.py), [204](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_204_chat_attempts.py), [205](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261221_205_home_knowledge.py), [206](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261222_206_chat_actions.py) nell’ordine dichiarato dalle loro dipendenze, mapping e grant. Se il codice importato legge colonne successive, acquisire la catena necessaria prima di avviarlo. | Superficie/turno, tentativi e campi necessari leggibili. Verificare identità e storico su nuovo DB e su evoluzione della base. |
| R3 · Servizio e client Home, B02 | [API](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/api.py), [contratti](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/contracts.py), [servizio](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py), cronologia, contabilità e dipendenze della composizione. Recuperare API e UI insieme alle importazioni effettive. Se richiedono componenti ulteriori acquisirli come gruppo coerente o tenere la funzionalità esclusa. | Finestra e login isolati, client generato coerente, nessuna nuova esposizione, vecchie risposte leggibili. |
| R4 · Modello e contesto, B03–B04 | Raccordare dispatch, interpreti, adattatori, modelli e contabilità con le porte operative. Conservare limiti e prove del candidato senza importare strumenti del laboratorio nel runtime. | Modalità senza rete riproducibile, errori chiusi, nessun accesso implicito a fornitori. |
| R5 · Temporal, B06 e B11 | Confrontare execution_window, personal_changes, personal_plan e week_solver aggiunti, session_panel_api e session_runtime modificati. Leggere Activity, Event, Schedule, Routine, Recurrence, Occurrence, Session e Actual nella versione corrente. | Regole di dominio preservate, inclusi ambiti della serie, giorno civile, vincoli e registrazioni. L’accesso tramite chat usa il proprietario effettivo. |
| R6 · Preferenze, B08 | Leggere controllo di pausa e preferenze confermate, confronto per proprietà e data. | Reader compatibile prima delle nuove rappresentazioni. Importazione incapace di provare una regola conserva la limitazione invece di inventare il valore. |

## 4. Decisione per tipo di differenza

- **Esistente equivalente.** Conservare e allegare il riferimento all’asserzione pertinente. Il percorso deve superare la verifica sulla nuova composizione.
- **Esistente con semantica diversa.** Scrivere la differenza osservabile e i lettori coinvolti. Se è solo tecnica introdurre traduzione circoscritta e compatibile. Se cambia una regola di prodotto, sospendere quel cambiamento e riportare la precisa divergenza.
- **Assente.** Identificare contratto e proprietario prima del codice. Acquisire il più piccolo insieme coerente di migrazione, configurazione, runtime, client e prova. Se non è disponibile il proprietario di un effetto mantenere l’anteprima o la sola lettura ammessa.
- **Generato.** Modificare la fonte e rigenerare. Nessuna correzione manuale in openapi o src/generated. Documentare la differenza prevista, verificando che API estranee non vengano rimosse accidentalmente.
- **Obsoleto.** Ritirare solo dopo aver verificato lettori residui, formati di ripristino, callback, test sostitutivi e procedure. Conservare il motivo nel documento destinatario.

## 5. Ordine fisico e ultimo punto di ritorno

| Passaggio | Condizione per procedere | Rientro sicuro |
|---|---|---|
| Espansione | Migrazione nuova in avanti, revisioni e dipendenze libere, mapping, Dictionary, indici e privilegi allineati. | Lasciare le strutture additive inattive e ripristinare il lettore precedente se compatibile. |
| Riempimento | Lotti ripetibili con cursore, chiavi stabili e controllo delle variazioni concorrenti. Nessuna inferenza da testo eliminato. | Sospendere e riprendere da un lotto verificato senza doppia importazione. |
| Confronto | Differenze per soggetto, dimensione, effetto e unità chiuse o isolate. Una sola autorità scrive. | Spegnere esclusivamente la nuova proiezione. |
| Commutazione | Bloccare le vecchie partenze, recuperare lavori in corso, verificare ricezione tardiva ed epoca. | Prima della prima scrittura incompatibile tornare solo con equivalenza dimostrata. |
| Dato nuovo incompatibile | Esempi sono incarico senza chat, sospensione per campo e costo fuori turno. | Fermare nuove partenze, mantenere riconciliazione e controllo, utilizzare lettore compatibile e correggere in avanti. |
| Ritiro | Nessun vecchio scrittore, nessun ripristino o obbligo ancora dipendente, rientro qualificato. | Nessun downgrade distruttivo di migrazioni applicate. |

**Uscita B00.** Registrare per ogni capacità inclusa `percorso attuale, proprietario, differenza, dipendenza da recuperare, primo blocco, prova richiesta, limite e ultimo rientro`. Distinguere le informazioni osservate in questa fotografia da quelle verificate nella sessione di sviluppo. Se i due rami evolvono, aggiornare solo le righe coinvolte e ricontrollare i dipendenti.
