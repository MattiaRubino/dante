# Mondi · Inventario DB e codice prima del primo verticale

[Indice V01](README.md) · [Architettura proposta](architettura.md) · [Eliminazione e storico](eliminazione.md)

## Perimetro verificato

| Candidato esaminato | File Python sotto apps/backend/src/dante | File Alembic sotto migrations/versions | Tabelle nel registro SQLAlchemy |
|---|---:|---:|---:|
| [Mondi 63ef290](https://github.com/MattiaRubino/dante/tree/63ef290786dfd9bea3780915d2977419fe20a57d/apps/backend) | 448 | 242, fino alla 240 | 278 |
| [AI 05dc7b0](https://github.com/MattiaRubino/dante/tree/05dc7b0391d1409306c34ee3b072e1e68a774f46/apps/backend) | 465 | 246, fino alla 244 | 282 |

Verifica statica degli alberi Git, connettore GitHub. I 242 file Alembic del ramo Mondi risultano presenti con lo stesso contenuto sul ramo AI. Esaminati i 246 file per occorrenze di world senza distinzione di maiuscole, nessuna corrispondenza. Il numero di file non coincide con l'ultimo suffisso perché la storia contiene revisioni parallele. Nella stessa ricerca sui sorgenti Python sono stati usati i 465 file AI e le 87 versioni ulteriori del ramo Mondi, riutilizzando i blob comuni. Esaminati percorsi, riferimenti trovati e modelli affini. Nessuna istanza PostgreSQL interrogata o migrazione applicata.

Il [registro dei mapping](../../../../apps/backend/src/dante/platform/database/mappings/__init__.py) e il [Dictionary](../../../database/dictionary/scope.json) concordano nei conteggi. Non risulta un aggregato persistente per il Mondo personale, una pagina, il relativo layout o l'associazione fra Mondo e Timeline. Non risulta un servizio backend per il ciclo di vita manuale del catalogo. La ricerca di termini non esclude ogni possibile astrazione generale riutilizzabile. Le tabelle proposte in V01 sono ancora da materializzare.

## Lavoro preesistente che può spiegare il ricordo

| Area | Cosa è disponibile | Limite per V01 |
|---|---|---|
| [World Focus M3/M4](../../../frontend/home/world-focus-current-checkpoint.md) | Modelli frontend, configurazione, composizione adattiva, proiezioni, proposta e ricevuta locali. [Transazione di personalizzazione](../../../../apps/web/src/features/world-focus/application/world-focus-composition-customization.ts) | Una revisione del client non dimostra un commit PostgreSQL. Il checkpoint esplicita il confine prima del backend |
| [Identità native](../../../../apps/backend/src/dante/platform/database/mappings/identity.py) | PossibilityRow, GoalRow e PlanRow hanno ciascuna un riferimento nativo e vincoli UUIDv7 | Il solo riferimento identifica un oggetto del suo dominio. Manca il contratto di proprietà e composizione di un Mondo |
| [Life Area](../../../../apps/backend/src/dante/platform/database/mappings/life_area_assignment.py) | Assegnazioni di attività ed eventi e relative operazioni | Studiare le garanzie di coerenza, preservare la classificazione indipendente quando si collega un Mondo |
| [Timeline](../../../../apps/backend/src/dante/modules/temporal/objective_measurements.py) | Regole per misure numeriche degli obiettivi e misure delle sessioni | Verificare chi possiede il fatto prima di introdurre strumenti che potrebbero duplicarlo |
| [Crea](../../../../apps/web/src/features/temporal-create/application/temporal-create-handoff.ts) | Destinazione world differita, bozza conservata | Nessuna relazione persistente derivabile dalla selezione |
| [Misure AI](https://github.com/MattiaRubino/dante/blob/05dc7b0391d1409306c34ee3b072e1e68a774f46/apps/backend/src/dante/modules/memory/measurements.py) e [programmi](https://github.com/MattiaRubino/dante/blob/05dc7b0391d1409306c34ee3b072e1e68a774f46/apps/backend/src/dante/modules/chat/programs.py) | Calcoli su misure nel contesto della richiesta e proiezioni di programmi in sola lettura | Nessun archivio generico di misure nei due moduli. I simboli OPEN_WORLD della componente Intelligence descrivono il contesto informativo. Riconoscere la parola Mondi in un intento non crea né salva un Mondo |

## Vincolo emerso sulla cancellazione

Il [contratto di cancellazione](../../../../apps/backend/src/dante/modules/temporal/reality_objective_api.py) espone activity_instance, activity_series, event_once, event_instance ed event_series. Il [selettore delle modifiche](../../../../apps/backend/src/dante/modules/temporal/occurrence_edit_scope.py) gestisce only_this, this_and_following e from_next. Queste ultime opzioni non autorizzano di per sé la cancellazione selettiva del futuro.

I [test di eliminazione](../../../../apps/backend/tests/integration/temporal/test_temporal_hard_deletion.py) includono una rimozione confermata che coinvolge una sessione aperta. Evitare l'eliminazione dell'intera serie per implementare il taglio al presente. Prima del primo collegamento qualificare con Temporal la selezione delle occorrenze, la conservazione delle registrazioni e lo [stop ai rinnovi](../../../../apps/backend/src/dante/modules/temporal/open_recurrence_allowance.py). I test citati sono stati letti, non eseguiti.
