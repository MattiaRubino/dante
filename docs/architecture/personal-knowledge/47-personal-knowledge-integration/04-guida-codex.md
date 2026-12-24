# 47.4 · Guida per Codex e criteri di consegna dei tre ingressi

[Spiegazione di prodotto](../45-personal-knowledge-hld/00-come-funziona.md) · [HLD](../45-personal-knowledge-hld/04-tre-ingressi.md) · [LLD](../46-personal-knowledge-lld/04-acquisizione.md) · [Persistenza](../46-personal-knowledge-lld/05-persistenza-ingressi.md) · [Casi](../46-personal-knowledge-lld/06-casi-ingressi.md)

Questa guida prepara l’implementazione successiva e integra la [consegna precedente](03-consegna.md). La presente guida non attesta esecuzione dei casi PK. Mantenere un solo piano di avanzamento nel 44 del candidato. L’adozione delle specifiche nel candidato non abilita automaticamente le estensioni.

Per la sede attuale dei contratti e i limiti di copertura iniziare da [47.7](07-revisione.md). Leggere anche il [complemento sui cinque approfondimenti](05-guida-integrata.md) e i [casi trasversali PK70–119](06-prove.md). Il caso del §4 prosegue in 47.5 §3.

## 1. Contratto iniziale

Quando il proprietario darà il via, leggere il commit indicato dei gruppi 45–47, poi riesaminare sul branch operativo AGENTS.md, standard delle prove, registro, documenti di dominio e Dictionary. Verificare sempre la differenza dal riferimento **e03d12949**. Usare i gruppi 45–47 già presenti nel candidato e [la mappa di integrazione](07-revisione.md). Non reimportare il ramo orfano o sovrascrivere i contratti correnti con le versioni di ricerca.

La persona arricchisce la propria conoscenza da tre ingressi. I Mondi producono dati attraverso strumenti configurabili, la chat contiene dichiarazioni e richieste, Temporal governa attività, eventi, sessioni e risultati. Conservare il proprietario nativo del dato. Un comando manuale deve funzionare anche con AI disabilitata. Una fonte strutturata non deve passare per una chat sintetica. Nessun permesso di leggere il profilo viene concesso a uno strumento perché è in grado di contribuire.

## 2. Mappa sul codice esaminato

| Confine | Ispezionare prima di cambiare | Cosa mantenere e cosa estendere |
|---|---|---|
| Regia Home | [chat/service.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/chat/service.py) · [chat/personal.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/chat/personal.py) · [memory/admission.py](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/admission.py) | Conservare risoluzione di turno, ramo e ripetizione. Separare proposta narrativa, riferimento a episodio e comando di registrazione |
| Dichiarazioni e controllo | [declarations](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/declarations.py) · [owner](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/owner.py) · [evidence](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/evidence.py) | Rispettare provenienza e versione della politica. Non agganciare una misura senza turno a memory_support tramite una chat fittizia |
| Pratica e sessioni | [recording_evidence](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/recording_evidence.py) · [recorded_total](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/recorded_total.py) · [ritiro](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/session_recording_deletion.py) | Riutilizzare letture native e revisione. Aggiungere solo se manca la grana necessaria a distinguere contributi e sovrapposizioni |
| Obiettivi e misure | [unità](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/objective_measurements.py) · [API](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/reality_objective_api.py) · [storia](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/temporal_objective_evaluation_current_history.json) | Leggere lo stato effettivo e la base. Il nome dell’obiettivo non è un’unità. Verificare correzioni e casi sulle singole ricorrenze |
| Apprendimento | [scelte](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/period_choices.py) · [B10 e B09](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/produttori.md#L51-L80) | Le sole scelte ammissibili contribuiscono. Rileggere alternative visibili e indipendenza. Nessun voto da un Programma imposto |
| Lavori e cicli | [WorkContract](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/intelligence/contracts/work.py) · [produttori del candidato](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/produttori.md) · [specifica dei cicli](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/43-low-level-design/cicli-automazioni.md) | Verificare origine, effetti, generazione, ripresa e stop. Il contratto di lavoro non dimostra l’esistenza di una coda universale riusabile |
| Profilo e chat | [guida utente](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/frontend/app-shell/memory.md) · [separazione delle viste](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/web/src/features/access/ui/memory-settings.test.tsx) | Conservare operazioni native, menu separati, riapertura delle fonti e autorizzazioni per scopo |
| Strumenti futuri | HLD 45.4 §3 e K13–K15 | Nessuna integrazione produttiva dimostrata. Definire casi di contratto e produttore sintetico solo nella fase autorizzata. Evitare tabelle o endpoint di produzione presuntivi |

## 3. Sequenza nel piano già esistente

I numeri indicano dipendenze di lavoro. Non rappresentano nuovi blocchi concorrenti.

| Passaggio, responsabilità | Contratto e condizioni d’ingresso | Evidenza d’uscita richiesta |
|---|---|---|
| 1 · B00/B14 inventario | Riconciliare 45–47 con 42 H06–14, H16, H19–26, 43 C08–16 e controllo dei cicli. Applicare [D1, D5 e i limiti D2–D4](03-consegna.md#perimetro-operativo). Iniziare dal passaggio D1 del [44](../../../workstreams/44-implementation-plan/chiusura-ai-conoscenza.md#d1) prima della sessione | Per ogni dato, indicare origine, comando, lettore, chiave di revisione, permesso, revoca e test proprietario. Segnalare le lacune senza rinominare i requisiti |
| 2 · B01/B04/B05 identità e accesso | K01–04, K07, K13–14. Nessuna tabella aggiunta per comodità | Rifiuto di riferimenti incrociati e di payload incoerenti. Ripetizione sicura, controlli al cambio di politica. Nessun invio esterno |
| 3 · B06/B08/B09 primo percorso reale | K17–20. Usare una sessione esistente e un risultato nativo, partendo in sola lettura | Dimostrare periodo, tempo attivo, versione corretta e spiegazione. PK47 con le sole fonti reali disponibili, PK51–58. Dichiarare esattamente le parti simulate |
| 4 · B02/B03/B08 chat e profilo | K03, K11, K16, K19. Stessa sessione del passo 3 | Una citazione non raddoppia il totale. Correzione passa al proprietario. Conferma scaduta respinta, una ricevuta. PK48–50 e regressioni H09 |
| 5 · B08/B09 contratto strumenti | K13–15 e K18. Utilizzare soltanto un produttore controllato finché manca il modulo reale | PK34–46, PK59 e PK69 distinti per simulazione e integrazione reale. Verificare che un cambio di vista non cambi il dato |
| 6 · B09–B12 influenza | K06, K08, K20–22. Riutilizzare la base qualificata. Limitare l’uso al compito consentito | Primo esempio di proposta spiegabile, revoca prima della consegna e nessun ritorno come prova autonoma. PK64–66, AC09-31–34 e V31–50 pertinenti |
| 7 · B05/B13/B14 ripresa e uscita | K07–12. Prima decidere se la proiezione persistente è necessaria | PK60–63/67–68, verifica da copia precedente, confronto integrale-incrementale e ripresa sotto generazione. Aggiornare A–I e obblighi trasversali interessati |

Se uno strumento è assente, proseguire con i passi indipendenti. La capacità «Mondo reale → conoscenza» rimane aperta fino alla prova sul primo produttore effettivo. Il suo stato non blocca un percorso autonomo Chat + Timeline già qualificato.

## 4. Prima consegna verticale consigliata

**Domanda** — «Quanto ho studiato Inglese questa settimana?». Preparare una sessione di 45 minuti con pausa di 10, una seconda occorrenza programmata e ancora priva di registrazione e un altro account con la stessa etichetta. Poi aggiungere una vista simulata che referenzia la sessione e una chat che ne parla.

1. Sul proprietario identificare l’attività senza scegliere per solo titolo. Rendere distinguibile un secondo oggetto omonimo dello stesso account in una variante.
2. Controllare che la risposta di base conti 35 minuti registrati e distingua l’altro impegno. Verificare il risultato senza modello generativo.
3. Duplicare la vista e raccontare la stessa attività in chat. Verificare ancora 35, zero sessioni aggiunte e nessuna nuova preferenza di durata.
4. Correggere la pausa a 5 minuti nel percorso nativo. Verificare 40. Ripresentare un risultato obsoleto e assicurarsi che 35 non torni come dato corrente.
5. Ritirare la chat. La sessione resta. Ritirare poi la registrazione secondo il proprietario. Una copia della vista o una sintesi non ripristina i minuti.
6. Ripetere con sessanta minuti **dichiarati** sull’intera settimana e copertura parziale. Mostrare separatamente registrato e riferito. Non produrre 100 minuti.

Questo percorso esercita regia, dati strutturati, correzione, autorizzazione, provenienza e controllo dei derivati. Non prova ancora la gestione delle competenze, dei prestiti o di tutte le forme di dato configurabile.

## 5. Confini di test da estendere

| Casi | Test esistenti da esaminare | Prova nuova quando manca |
|---|---|---|
| PK34–46/59/69 | [unità](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/unit/temporal/test_objective_measurements.py) e [risultati](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_objective_verification.py) solo per parti native | Suite di conformità del produttore con dati sintetici e, separatamente, futuro strumento effettivo |
| PK47–50 | [memoria](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/database/test_personal_memory.py) · [regia](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py) · [chat](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/database/test_home_chat.py) | Associazione esplicita, doppio racconto, riconciliazione e controllo dei contributi |
| PK51–56 | [gerarchia](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_session_hierarchy.py) · [pause](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_session_pause_resume.py) · [editor](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_session_recording_editor.py) · [piano](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_planned_session_execution_link.py) | Intervalli attraversati, misure non localizzabili e basi incomplete |
| PK57–58 | [ambito ricorrenza](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_objective_recurring_instance_scope.py) · [rettifica](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/temporal/test_objective_verification_recurring.py) | Confrontare due periodi dopo spostamento e derivazioni equivalenti |
| PK60–68 | [suggerimenti](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/integration/database/test_private_suggestions.py) · [controlli](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/tests/unit/modules/intelligence/test_memory_rules.py) · [browser](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/web/e2e/auth/home-chat.spec.ts) | Contesa PostgreSQL, generazioni, revoche e ricostruzione dell’intero percorso. Nessun esito esteso per analogia |

## 6. Registro della decisione prima di implementare

[D1 e D5 sono decise per il prodotto, D2–D4 rimangono condizionate](03-consegna.md#perimetro-operativo). La precisazione sui tre ingressi fissa la direzione. Non rende automaticamente ammissibili tutti i campi. Per evitare nuove decisioni implicite applicare queste proposte conservative in fase di revisione.

- Un campo con significato non riconosciuto resta utile nel proprio strumento. L’eventuale passaggio a un uso personale va reso comprensibile nella configurazione.
- L’uso di una misura nel riepilogo autorizzato non rende la misura una preferenza durevole. La trasformazione segue D1/D2 e la famiglia pertinente.
- L’associazione incerta tra due uscite o due risorse non viene decisa automaticamente dalla somiglianza. La persona può distinguerle o collegarle quando l’esito cambia un risultato.
- Categorie protette, importazioni e destinazioni aggiuntive rimangono escluse dalle nuove attivazioni finché non qualificate. Non inserire un livello AI obbligatorio per i dati strutturati.
- Scegliere lettura diretta o proiezione in base al costo misurato e alla capacità di ritiro. Non riaprire una selezione di tecnologie per il solo fatto che esiste una libreria.

## 7. Formula di consegna al prossimo incarico

> Verifica la revisione effettiva di Dante e il perimetro approvato. Usa 45 per il significato, 46 per i contratti e 47 per il raccordo. Parti dal primo percorso verticale del §4 e dalla relativa mappa di test. Per ogni incremento traccia origine, proprietario, versione, stato autorizzativo, aggregazione, correzione e ritiro. Distingui lettore reale da produttore simulato. Aggiorna il registro esecutivo del 44 con prova, ambiente e primo limite. Non segnare completato l’ingresso Mondi fino all’integrazione con uno strumento effettivo. Non ampliare i permessi né introdurre copie canoniche di dati nativi.

La formula diventa operativa solo quando il proprietario avvia la fase di implementazione.
