# V01 · Persistenza del catalogo personale

[Indice Mondi](../README.md) · [Specifica V01](architettura.md) · [Operazioni W01–W08](contratti.md) · [Eliminazione](eliminazione.md) · [Dizionario](../../../database/dictionary/README.md)

La revisione candidata [20270114_254](../../../../apps/backend/migrations/versions/20270114_254_world_catalog.py) segue `20270113_253`. Aggiunge sei tabelle vuote nello schema `dante`. Nessuna importazione dei Mondi dimostrativi, riscrittura dello storico o modifica alle tabelle esistenti. I [mapping](../../../../apps/backend/src/dante/platform/database/mappings/worlds.py) sono righe private di persistenza. La presenza dei file nel branch non attesta l'aggiornamento di una specifica installazione.

## Dati e responsabilità

| Relazione | Invariante PostgreSQL | Responsabilità del futuro servizio |
|---|---|---|
| [world](../../../database/dictionary/tables/world.json) | Identità UUIDv7 nel contesto personale, titolo NFC da 1 a 60 caratteri, icona e colore V01, revisione positiva, pagina iniziale propria | Normalizzare il titolo e derivare insieme la chiave di ricerca. Applicare i valori iniziali e controllare la revisione sulle modifiche. I nomi possono ripetersi |
| [world_page](../../../database/dictionary/tables/world_page.json) | Pagina UUIDv7 collegata al Mondo, posizione non negativa e unica nel Mondo, formato positivo | Creare la prima pagina vuota in posizione 0 con formato 1. Gestire l'ordine in transazione. Titoli di pagina, lavagna e widget vengono con i rispettivi verticali |
| [world_personal_state](../../../database/dictionary/tables/world_personal_state.json) | Una sola riga possibile per Mondo, revisione preferito indipendente, ultima apertura assente o finita | Creare la riga insieme al Mondo con `false`, revisione 1 e apertura nulla. W07 imposta il valore desiderato, W08 registra l'apertura senza regressione. Una lettura W02 è priva di effetti |
| [world_catalog_generation](../../../database/dictionary/tables/world_catalog_generation.json) | Al massimo un contatore positivo per contesto | La riga assente rappresenta il catalogo iniziale. Incrementare solo per cambi visibili, nella stessa transazione. Conservare il contatore dopo l'ultima eliminazione per invalidare anche i vecchi cursori |
| [world_operation](../../../database/dictionary/tables/world_operation.json) | UUIDv4 dell'intenzione unico per contesto, impronta di 32 byte, combinazione chiusa per W03, W04, W06, W07 o W08 | Autorizzare nuovamente il ritento e confrontare l'impronta. Una ricevuta confermata non permette di ricreare un Mondo, recuperare il titolo o saltare l'autorizzazione |
| [world_removal_preview](../../../database/dictionary/tables/world_removal_preview.json) | Anteprima UUIDv4 opaca distinta dall'intenzione, unica per intenzione nel contesto, bersaglio esistente, revisione e impatto con scadenza | W05 prepara la conferma. W06 ricontrolla diritto, bersaglio, revisione, operazione, validità e impatto prima della rimozione |

La [revisione 255](timeline.md) estende il catalogo 254 con la disponibilità degli impegni. Il runtime può leggere solo le colonne identificative e grafiche di world e gestire le associazioni nella nuova relazione. I confini seguenti descrivono la revisione 254.

## Confini di sicurezza

L'attore V01 è il titolare del catalogo personale. La coppia `account_ref` e `self_person_ref` proviene dal contesto applicativo autenticato. La chiave esterna usa `uq_context_owner_person`. Per le righe figlie la chiave comprende anche `world_ref`. Una pagina di un altro Mondo dello stesso utente non può essere la pagina iniziale.

I vincoli garantiscono la coerenza dei riferimenti. La lettura autorizzata richiederà il servizio. La revisione revoca l'accesso diretto a `PUBLIC`, `dante_runtime` e al login di migrazione sulle sei tabelle. Solo il ruolo proprietario opera nella prova di integrità. Prima dell'API introdurre in una revisione successiva i privilegi o le funzioni strettamente necessari e le prove con due sessioni autenticate. Non usare il ruolo proprietario nel runtime. Un'eventuale delega con attore diverso dal titolare richiederà un contratto esplicito.

La palette e le icone corrispondono allo [schema richieste V01](richieste.schema.json). Estendere prima i vincoli di scrittura se il catalogo cambia. Il formato non impone regole grafiche per i 54 strumenti.

## Transazioni da realizzare

1. **W03.** Ricavare il contesto dal server, verificare l'intenzione e preassegnare gli UUIDv7. Inserire Mondo, pagina e stato, aggiornare la generazione e registrare l'esito in un'unica transazione. La FK `fk_world_initial_page` è differita al commit. La FK inversa è immediata. Un fallimento annulla l'intero inserimento.
2. **W04, W07 e W08.** Controllare soltanto la revisione pertinente. Evitare scritture e incrementi artificiali a parità di valore. Restituire il risultato originale in caso di replay valido. Invalidare le proiezioni solo dopo il commit.
3. **Concorrenza.** La tabella operazioni contiene soltanto risultati completi. Serializzare l'intenzione prima di mutare, ad esempio tramite blocco transazionale per contesto e operazione. Ricontrollare la ricevuta dopo l'attesa. Il vincolo univoco è l'ultima difesa. Un conflitto deve annullare tutta la transazione. Vietare impegni esterni prima del commit.
4. **W05 e W06.** W05 non consuma la chiave W06. Per una conferma nuova bloccare il bersaglio, verificare nuovamente l'impatto ed eliminare esplicitamente le anteprime del bersaglio, lo stato, le pagine e il Mondo. Aggiornare il contatore e conservare la ricevuta tecnica nella stessa transazione. Nessun cestino. La ricevuta dipende dal contesto, senza FK verso contenuti rimossi. Una conferma già riuscita si verifica tramite ricevuta prima di cercare l'anteprima consumata.
5. **Scadenze.** Il servizio calcolerà impronte protette su input canonico con separazione per tipo e gestione delle chiavi. `replay_until` limita il riuso del risultato, `expires_at` delimita la deduplicazione. I tempi definitivi, l'eventuale riduzione a marcatore e il processo di pulizia restano da qualificare prima dell'attivazione. Nessun titolo o testo libero nelle ricevute. La chiusura del contesto richiede pulizia esplicita, anche di contatori e prove tecniche.

## Limite del verticale

Nessuna FK, scrittura, pianificazione o regola di cancellazione verso Timeline, attività, eventi, sessioni o obiettivi. I criteri discussi in [Eliminazione](eliminazione.md) restano proposte operative per il successivo collegamento. Non esiste un payload generico in cui anticipare quel contratto. Nessuna dipendenza da chat, memoria, Home o fonti esterne.

## Verifica e rilascio

- [Prove PostgreSQL](../../../../apps/backend/tests/integration/database/test_world_catalog.py) per integrità al commit, isolamento dei riferimenti, nome, preferenze, rimozione, ricevute, accessi e casi negativi.
- Delta previsto di 6 tabelle, 13 indici fisici inclusi quelli di chiave, 7 FK e 21 CHECK. La topologia candidata diventa `292|5|285|222|613|509|733`. Nessuna nuova routine, vista, policy o trigger applicativo.
- Verificato in isolamento su PostgreSQL 18.6 con prerequisiti ridotti, funzione di bootstrap della revisione 18 e chiave composta del contesto. Sei test verdi. Verificati anche la registrazione dei 292 mapping e i nuovi oggetti del dizionario. Questa prova non certifica l'intera catena Alembic o un'installazione utente.
- Prima della consegna applicativa eseguire il percorso standard del progetto su database dedicato, sia vuoto sia aggiornato dalla 253, includendo `test_migrations.py`, `test_database_current_catalog.py`, `test_current_catalog.py`, `test_world_catalog.py` e `test_database_dictionary_scope.py`. Verificare che un aggiornamento fallito non pubblichi una revisione parziale. Per un rollback applicativo lasciare le relazioni in sede. La migrazione rifiuta il downgrade distruttivo.
