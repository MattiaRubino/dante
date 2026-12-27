# 48.1 · Responsabilità e prove Dante

[Indice](README.md) · [Confronti del 42](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/42-high-level-design/consolidamento.md#confronti) · [Contratti di qualificazione](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/25-qualificazione.md) · [Riesame 47](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md)

## Cosa fa già il codice e cosa rimane una scelta

Nel percorso ispezionato esistono due distinzioni che evitano di progettare un secondo orchestratore.

**Percorso di lavoro.** [C06](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/06-regia.md) distingue copertura nativa P1, proposta linguistica P2 e rivalutazione delle sole dipendenze invalidate P3. Sono modalità di gestione del turno. «Anzi, solo in anteprima» cambia la conseguenza di una frase precedente. Classificare le due frasi in isolamento e affidarle a due esecutori può creare un effetto già ritirato. Si mantiene una sola interpretazione coerente delle parti collegate e si procede separatamente solo sulle parti dimostrabilmente indipendenti.

**Capacità e instradamento.** In [dispatch.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/dispatch.py) il percorso di sola lettura ha quattro tipi di lavoro (dialogo, estrazione, analisi, vincoli). La politica può chiarire o astenersi prima della selezione. Le opzioni sono ordinate e filtrate per identità, abilitazione, tipo di lavoro, località, uscita e budget. Una revisione richiede una coppia esplicita. In [strategy.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/strategy.py) vi sono segnali bilingui e controlli sulla forma. La presenza di un campo JSON che dice di aver eseguito qualcosa non concede alcun potere operativo.

**Conseguenza pratica.** In [home_gateway.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/home_gateway.py) la costruzione del manifesto di interpretazione usa la configurazione `luna`, profilo, lingua, costituenti mascherati e validatore degli ancoraggi. La qualifica controlla anche il digest abilitato. In quel ramo `policy_for` ammette una destinazione fissata senza revisione, escludendo storia precedente e materiale citato come input aggiuntivo. Il catalogo ordinario segue un percorso diverso. In [Option](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/dispatch.py) Home ammette `openai-home`, mentre `llama.cpp` è tra i fornitori ammessi per il laboratorio. Cambiare soltanto il nome del modello nel file JSON non rende utilizzabile un modello locale in Home. L'eventuale promozione richiede composizione, adattatore, politica di destinazione e qualificazione separati. La facoltà generale di revisione del disegno non attiva da sola un secondo tentativo.

### I tre contratti che riducono la necessità di inventare nuovi dataset

| Profilo reale in [interpretation_profiles.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py) | Cosa deve saper fare il modello | Cosa rimane al server |
|---|---|---|
| `availability_watch_v1` | Riportare segmenti e citazioni, distinguere domanda, durata continua, finestra, condizione di avviso, divieto e rispettiva portata | Risolvere orario, verificare disponibilità, mandato di controllo futuro, canale e unicità |
| `single_move_interpretation_v1` | Legare bersaglio, singola occorrenza, nuovo inizio, condizione, tutela della serie e sola anteprima | Identificare la versione corretta, calcolare conflitti, produrre anteprima o esito ammesso |
| `memory_claim_v1` | Distinguere genere e atto, collegare citazioni a soggetto, valore, periodo, eccezione e negazione, esprimere correzioni e restrizioni | Verificare ancoraggi e titolarità, classificare ogni dimensione, scegliere proprietario e trattamento corrente |

Il terzo schema contiene anche collegamenti fra dichiarazioni. Un estrattore che trova «martedì» e «giovedì» può ancora sbagliare quale dei due corregge l'altro. Il primo obiettivo è ricostruire il significato completo. Per l'uscita verso un fornitore il codice converte alcuni costrutti dello schema, tra cui `const` in un'enumerazione. Ogni altro adattatore deve dichiarare esplicitamente le trasformazioni e conservare il controllo semantico indipendente.

## Mappa delle responsabilità

Le righe sono unità di decisione. Più righe possono condividere il medesimo processo o la medesima inferenza. Il numero di righe non determina il numero di modelli.

| ID e riferimento | Prima soluzione | Valore aggiunto eventuale | Errore discriminante |
|---|---|---|---|
| 01 · H05–06 ingresso | Sessione, versione, idempotenza e replay | Nessuno | Secondo invio dopo risposta persa duplica un effetto |
| 02 · H06 intento | Controlli nativi e regole P1 | SetFit per segnali ripetitivi ambigui | Instradare a scrittura una domanda su come fare |
| 03 · H06 clausole | Conservare segmenti, riferimenti e dipendenze | LLM piccolo con schema congiunto | Perdere «anzi» o propagare un divieto alla parte sbagliata |
| 04 · H07 strumenti | Registro ristretto delle capacità ammissibili | Specialista che propone soltanto una funzione o l'astensione | Funzione giusta senza mandato, argomento inventato |
| 05 · H07 formato | Parser, schema, citazioni e riferimenti locali | Decodifica vincolata | JSON valido con una citazione inesistente |
| 06 · H08 riferimenti | Vista, revisione e scelta esplicita | Comprendere riferimenti indiretti | «La seconda» dopo un riordino |
| 07 · H08 sintesi | Selezione degli originali e riduzione estrattiva | Sintesi verificabile in contesti lunghi | Riassunto che omette la rettifica |
| 08 · H09/K43 estrazione | Ingresso tipizzato o profilo linguistico | GLiNER per soggetto, valore e relazioni | «Mia sorella» attribuito all'utente |
| 09 · K44 classificazione | Regole comuni di famiglia, scopo e autorità | Segnali semantici per campi liberi ammessi | Una combinazione protetta sfugge al controllo congiunto |
| 10 · K45 identità | Chiavi stabili del produttore e versione | Similarità solo per suggerire candidati | Due persone omonime fuse |
| 11 · K44–45 contraddizioni | Validità, rettifiche e successione | Modello per ambiguità residue | Preferenza feriale scambiata per revoca globale |
| 12 · K46–48 avanzamento | Lettura mirata del proprietario Temporal | Rendere naturale il risultato documentato | Contare il piano futuro come eseguito |
| 13 · H10 ricerca | Codice preciso, ricerca testuale, ramo ammesso | Embedding in parallelo se manca copertura | La parafrasi non entra nei candidati |
| 14 · H10 ordine | Regole di validità e fusione per rango | Reranker solo su candidati leciti già coperti | Documento annullato più simile di quello vigente |
| 15 · H11 adattamento | Conteggi con opportunità e vincoli | Modello statistico se migliora su periodi successivi | Orario imposto visto come preferenza |
| 16 · H12 decisione | Confrontare alternative ammissibili | Ranking contestuale dopo evidenza sufficiente | Confondere assenza di scelta e rifiuto |
| 17 · H13 calendario | Risolutore temporale, fusi, ricorrenze e intervalli | NLP solo per interpretare «dopo cena» | Durata errata vicino al cambio d'ora |
| 18 · H13 pianificazione | Algoritmo del dominio, poi solver se necessario | LLM per esprimere vincoli e spiegare alternative | Piano elegante ma impossibile |
| 19 · H14 iniziativa | Mandato, scadenze, deduplicazione e limiti | Priorità tra proposte già ammesse | Avviso ripetuto o circolo tra automazioni |
| 20 · H15–17 effetti | Proprietario, conferma richiesta, versione e ricevuta | Nessuna facoltà di concedere diritti al modello | Successo dichiarato su tentativo incerto |
| 21 · H18 conversazione | Testo nativo per esiti chiusi, modello qualificato per testo libero | Confronto locale/esterno per lingua e rischio | Cambiano data o impegno passando fra modelli |
| 22 · H18–26 gestione | Politiche di accesso, costo, coda, protezione, ripresa e rilascio | Classificatore di rischio o difficoltà come segnale aggiuntivo | Degrado invia fuori dati locali o salta una revoca |

### Un caso che attraversa i tre ingressi

**Chat.** «Vorrei correre il martedì, anzi solo il giovedì. Questa settimana mostrami gli spazi liberi, senza spostare niente». Conservare la correzione, la finestra limitata alla domanda e il divieto. Una richiesta di vedere spazi non crea una serie. Se resta dubbio sulla durata della preferenza, produrre una risposta utile sulla parte chiara e lasciare irrisolta quella dubbia.

**Timeline.** Se la persona crea poi una serie settimanale di due anni, la serie confermata e le sue modifiche appartengono a Temporal. Per «come sto andando?» risolvere la serie, distinguere versione e periodo, chiedere le occorrenze attese fino alla data e le registrazioni valide. Esporre separatamente eseguite, non svolte, annullate, future e prive di riscontro secondo le categorie del dominio. Chiedere quale serie se l'identità rimane ambigua. Mai stimare il totale moltiplicando settimane per frequenza.

**Mondo futuro.** Uno strumento registra distanza e durata con unità e identità stabili. Solo la mappatura ammessa può collegare la misura alla sessione. Una riga di 5 km non prova da sola che l'occorrenza prevista sia stata completata. Evitare di sommare lo stesso risultato riportato anche in chat. La fonte tipizzata può entrare direttamente da K43 senza un interprete.

**Persistenza.** [45](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/personal-knowledge/45-personal-knowledge-hld/README.md), [46.12](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/personal-knowledge/46-personal-knowledge-lld/12-ammissione-famiglie.md) e [46.15](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md) separano candidato, fatto adottato e uso. Cancellare la chat conserva il fatto già adottato dal titolare e impedisce di recuperare il testo eliminato attraverso un indice o una sintesi. Cancellare il fatto lascia la chat secondo il suo ciclo e impedisce una nuova adozione automatica dagli stessi vecchi riferimenti. L'uso di informazioni protette resta subordinato a F08/D5. Nessun esempio personale entra nei pesi del modello.

## Dove si è persa informazione nelle prove precedenti

Fonte comune [laboratorio](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) e [H18](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/42-high-level-design/18-modelli.md). Dati riportati dagli autori del progetto, su materiale sintetico.

| Percorso con Luna e prompt v4 | Gruppi con fonti presenti | Risposte esatte | Token di ingresso complessivi |
|---|---:|---:|---:|
| Selezione e sintesi | 14/18 | 13/18 | 10.544 |
| Storia integrale nei limiti | 18/18 | 16/18 | 53.310 |
| Selezione con BGE locale | 18/18 | 16/18 | 10.298 |
| Soli originali attesi, controllo ridotto | 6/6 | 6/6 | 3.727 |

Stesse sei domande spostate in tre posizioni di storie da 52 scambi. L'ultima riga è un controllo separato. Il risparmio di ingresso è 43.012 token rispetto alla storia integrale, pari all'80,7%. Rispetto alla selezione esistente il calo è di soli 246 token, circa 2,3%. Il motivo interessante per introdurre BGE nel secondo confronto è recuperare fonti. La mediana locale di embedding e ordinamento riportata è 257 ms. Nessuna di queste misure incorpora il costo di un server condiviso.

Un altro giro locale con Qwen3.5-4B e 12 casi riporta 8 risposte esatte con storia intera, 5 con sintesi e 5 con sintesi e BGE. Sono inclusi due chiarimenti. Cambiano condizioni, modello e compito. Il risultato impedisce di assumere che un ordinamento semantico migliori sempre il testo finale.

Nel percorso PostgreSQL e browser, due parafrasi centrali erano già assenti dopo SQL, altre due iniziali sono state escluse dopo. Delle risposte, 12 letterali e una equivalente. Nel codice osservato [retrieval.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/chat/retrieval.py) controlla persona, ramo, scopo e destinatario, distingue identificatori e termini e restituisce una ricerca a copertura limitata. [conversation.py](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/conversation.py) ammette un `PassageRanker` opzionale e considera al più i primi tre riferimenti restituiti in quel passaggio, sempre intersecati con le fonti ammesse. Questo limite riguarda il contributo del riordinatore, non il totale delle fonti. L'esistenza dell'interfaccia non prova che BGE sia attivo.

**Implicazione.** Prima localizzare la perdita sulla revisione corrente. [C10-07](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/10-prove.md#c10-07) distingue esclusione legittima, indice arretrato, fonte assente, errore di recupero, gruppo incompleto, ordinamento, taglio e lettura infedele. Le osservazioni precedenti giustificano la priorità dell'indagine. Non dimostrano che il difetto esista ancora.
