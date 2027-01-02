# 06 · Integrazioni e titolarità delle informazioni

[Indice](README.md) · [Studio 12](../12/README.md) · [API Temporal](../../../../docs/architecture/temporal-api.md) · [Passaggio dalla creazione](../../../../apps/web/src/features/temporal-create/application/temporal-create-handoff.ts)

## 1. Prima distinguere i quattro casi

I quattro casi classificano il rapporto fra azioni e dati. Non sono quattro nuovi tipi di attività. Uno stesso Mondo può usare tutti i casi. La proposta non inserisce un catalogo completo di strumenti nell'editor Timeline.

| Caso | Inizio del percorso | Dove avviene la modifica | Cosa cambia nella Timeline | Quando intervenire |
|---|---|---|---|---|
| A · Solo dato | Registro il peso da Misura | Produttore della serie | Nulla. La periodicità della rilevazione non crea da sola una ricorrenza | V05, primo produttore |
| B · Lettura | Consulto il tempo dedicato all'inglese | Temporal per i fatti. Il Mondo salva solo scelta della fonte e filtri | Nessuna scrittura per visualizzare ore esistenti | Prima vista temporale |
| C · Impegno ordinario | Pianifico una corsa di 3 km con capacità native | Temporal per attività, obiettivo, orario e sessioni. Titolare della relazione da stabilire | Collegamento esplicito a uno o più Mondi, separato dalla Life Area | Prima relazione reale, dopo decisione T01 |
| D · Contenuto assegnato | Preparo un programma e scelgo quali parti pianificare | Il programma possiede le versioni di contenuto. Temporal possiede l'impegno. Il produttore competente registra il risultato | Sezione contestuale per l'esecuzione prevista, se autorizzata e disponibile | Primo Programma qualificato, dopo T02–T04 |

Nel [registro degli handoff](../../../../apps/web/src/features/temporal-create/application/temporal-create-handoff.ts) world è una destinazione differita, con conservazione della bozza. Quel contratto descrive la direzione da Crea verso un altro verticale. Non realizza l'apertura inversa da un programma a Crea e non dimostra l'esistenza di associazioni persistenti.

### Esempi che separano le responsabilità

- **Peso ogni mattina.** La misura esiste anche senza promemoria. L'eventuale promemoria richiede un'azione separata. Il completamento del promemoria non fornisce il numero mancante.
- **Corsa di 3 km.** Un obiettivo compatibile nativo e la sessione possono bastare. Prima di introdurre un nuovo strumento verificare il [contratto obiettivi](../../../../docs/domain/concepts/goal.md), la [vita delle sessioni](../../../../docs/domain/decisions/activity-session-operational-lifecycle-v2.md) e le letture disponibili. I chilometri attesi non diventano automaticamente distanza percorsa.
- **Lezione d'inglese.** Le ore di sessione possono alimentare una lettura B. Un esercizio previsto per quella lezione richiede un'assegnazione D solo se deve essere consultato o registrato in quell'occorrenza.
- **Cena.** La ricetta generale, il pasto previsto per martedì e la variante consumata martedì hanno tre significati distinti. Correggere la variante non aggiorna la ricetta né tutti i martedì successivi.

## 2. Collegamento semplice e assegnazione

Una relazione semplice esprime appartenenza o rilevanza. Un'assegnazione identifica ciò che una specifica esecuzione deve poter consultare o registrare. La prima non implica la seconda. Una relazione con più Mondi non moltiplica sessioni o contributi.

| Punto | Da qualificare nel verticale temporale |
|---|---|
| T01 · Titolare del collegamento | Confrontare relazione governata da Temporal e relazione applicativa autonoma che verifica i due estremi. Un solo originale. Distinguere collegamento all'intera serie, a una singola occorrenza e a un segmento |
| T02 · Chi può pianificare | Abilitare solo le configurazioni con capacità dichiarata, riferimento di esecuzione e ponte con il flusso di creazione esistente. Distinguere Attività ed Evento in base alle loro regole |
| T03 · Contenuto nella Timeline | Proposta M-D04 di un responsabile dell'assegnazione e più contributi compatibili. Stabilire ordine, conflitti, modifica e comportamento quando un contributo manca |
| T04 · Modifiche successive | Stabilire se un pasto spostato oltre il cambio settimana conserva la versione iniziale o adotta il nuovo piano. Rivedere eccezioni e varianti manuali prima di propagare modifiche |

Un collegamento alla serie non autorizza a indovinare le singole occorrenze dal titolo o dall'orario. Rispettare identificativi, regole di espansione, fusi, istanze spostate, serie spezzate e vincoli delle sessioni. Event, Activity, Routine, Recurrence, Schedule, Occurrence, Session e Actual conservano le distinzioni del dominio. Un evento non acquisisce automaticamente i comandi operativi di un'attività.

## 3. Caso D proposto, da convalidare

1. **Comporre.** Salvare nel Mondo il programma e le sue versioni. Il piano può esistere senza alcun impegno. Se richiesto, generare intenzioni per i pasti da pianificare.
2. **Preparare M-C09.** Produrre un'anteprima tramite la capacità Temporal già competente. Esplicitare periodo, fuso, ricorrenza, eccezioni, oggetti esistenti e sovrapposizioni. Confrontare le intenzioni con gli esiti precedenti.
3. **Confermare M-C10.** Vincolare la conferma alla base del programma e all'anteprima temporale valida. Usare identificativi stabili per ciascun intento. Distinguere impegno creato, collegamento riuscito, rifiuto ed esito incerto.
4. **Riaprire M-C11.** Quando si apre l'occorrenza, risolvere la versione del contenuto prevista per quella esecuzione. Rileggere i permessi. Se la fonte manca, l'impegno resta consultabile secondo le sue regole senza inventare dettagli.
5. **Registrare.** Inviare il consuntivo al produttore competente tramite M-C07 o M-C08. Rendere esplicito qualsiasi eventuale comando separato di completamento Temporal. Nessuna corrispondenza implicita tra pasto saltato e stato della sessione.
6. **Cambiare piano.** Calcolare differenze puntuali. Non ricreare l'intera serie alla cieca. Preservare fatti già registrati e varianti esplicite. Far scegliere per gli effetti ambigui e validare la nuova base.

**Recupero.** Se la creazione Temporal è riuscita ma il collegamento è fallito, riconciliare il riferimento dell'impegno esistente. Ritentare solo l'associazione compatibile. Se non si può dimostrare l'esito, sospendere quel singolo intento. Una compensazione distruttiva automatica potrebbe eliminare un impegno già modificato dall'utente.

**Prova di riferimento.** Quattordici giorni per tre pasti producono 42 assegnazioni logiche. Non implicano 42 richieste né 42 serie. Spostare un pranzo sul giorno di un altro, registrare 75 g al posto degli 80 previsti, saltare un altro pasto e aggiornare la seconda settimana. Iniettare perdita della risposta dopo un effetto reale, rifiuto di un'occorrenza e modifica di una serie dal lato Timeline. Verificare che gli impegni confermati non si duplichino e che le varianti non vengano cancellate.

## 4. Informazioni personali e fonti esterne

Usare le [definizioni K23–26](../../../../docs/architecture/personal-knowledge/46-personal-knowledge-lld/07-schema.md), [provenienza](../../../../docs/domain/concepts/provenance.md), [osservazione](../../../../docs/domain/concepts/observation.md) e [ingressi K13–22](../../../../docs/architecture/personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md) nella valutazione del singolo produttore. Le classi già simulate sul ramo AI sono requisiti di interoperabilità. La disponibilità applicativa va provata separatamente.

| Informazione richiesta al produttore | Perché è necessaria |
|---|---|
| Definizione e versione, soggetto, dimensione e unità | Evitare conversioni arbitrarie e misure riferite a persone diverse |
| Identità nativa, revisione, origine indipendente ed eventuale episodio reale | Distinguere due letture della stessa corsa da due corse diverse |
| Istante, giorno locale, zona, periodo di validità e ricezione quando applicabili | Evitare di attribuire al giorno di sincronizzazione una corsa di ieri |
| Stato, copertura e inventario ammesso | Distinguere assenza di registrazioni da un risultato completo pari a zero |
| Titolarità, diritti per finalità e possibilità di rettifica | Permettere una vista senza concedere scrittura, memoria o invio a modelli |
| Semantica del cursore, correzioni, cancellazioni e revoca | Recuperare interruzioni, evitare doppi conteggi e ritirare derivati |

Il futuro adattatore per telefono, orologio o plugin deve descrivere le capacità supportate. Se mancano revisioni ordinate o segnali di ritiro, qualificare una lettura limitata oppure sospendere l'aggregazione. Riconoscere la riconsegna dello stesso elemento della stessa integrazione. Non fondere due fonti sulla sola prossimità di orario e valore. Nessuna integrazione esterna viene attivata da V00.

## 5. Analisi per più strumenti e intero Mondo

La richiesta indica ambito, intervallo, fuso, granularità, metrica, regola di inclusione, base e finalità. Risolvere le viste nei contributi effettivi. Le viste derivate non devono rientrare una seconda volta nell'aggregazione dei loro originali. Se un derivato dipende circolarmente da un altro, rifiutare il ciclo prima del calcolo.

- **Vista singola.** Esplicitare se si applicano i filtri locali, la scala, l'unità e il periodo.
- **Selezione.** Esporre solo confronti compatibili. Distinguere un confronto fra periodi da una somma di popolazioni.
- **Pagina.** Dichiarare trattamento degli elementi nascosti o solo decorativi. Non inferire la popolazione dal DOM attualmente montato.
- **Intero Mondo.** Il comando richiesto deve poter includere più pagine. Proposta, riepilogo per gruppi di metriche compatibili, con copertura, periodo e collegamenti alle fonti autorizzate. Nessun punteggio generale inventato.
- **Più Mondi.** Estensione condizionata alla riconciliazione delle identità e alle autorizzazioni per ogni ingresso.

Esempio dello Studio 11. Una vista ha sessioni da 5, 6 e 7,5 km, una seconda mostra di nuovo la prima. Il totale unificato è 18,5 km. Rettificando 6 in 6,5 si ottengono 19 km, pari al 76% di 25. La seconda vista resta a 5. Due sessioni indipendenti di identico valore devono essere entrambe conteggiate. Una copia da un dispositivo con identità incerta richiede una segnalazione di copertura incompleta.

Per correlazioni future qualificare campione, allineamento temporale, periodi mancanti e significato. Un collegamento dichiarato, una fonte condivisa e un'associazione statistica sono tre informazioni diverse. Non tradurre un'associazione in causalità o in una linea permanente nel grafo.

## 6. Chat, conoscenza personale e modelli

La chat può scrivere una proposta attraverso M-C14. Il contesto minimo include destinazione, pagina, selezione, capacità ammesse e base, con riferimenti di sostegno strettamente pertinenti. L'orchestrazione e la memoria appartengono al [piano 44](../../../../docs/workstreams/44-implementation-plan/README.md) e al [raccordo della conoscenza personale](../../../../docs/architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md). Vietare il trasferimento indiscriminato dell'intera lavagna. Il contesto attivo non equivale a una preferenza durevole.

- Per aggiungere Andamento, l'AI indica un tipo registrato e una fonte compatibile. Se esistono più serie plausibili chiede quale usare. M-C03 trova una posizione deterministica. M-C15 applica la differenza in bozza dopo verifica della base. M-C04 è l'unico salvataggio della composizione.
- Per correggere una misura, rientrare nel contratto del produttore con il fatto e la versione corretti. Un “sì” generico non riutilizza una conferma per un'azione diversa. L'interruzione dello streaming non garantisce l'annullamento di un effetto in corso.
- Per sintetizzare un Mondo, M-C16 usa risultati M-C12 autorizzati per l'invio. Ogni quantità deve essere riconducibile a una base attuale. Se la fonte viene ritirata prima della consegna rivalidare o scartare. La vista manuale può restare utilizzabile anche se il destinatario AI non è ammesso.

## 7. Due livelli di template

Un modello di strumento descrive impostazioni e campi. Un modello di Mondo descrive pagine, elementi, ruoli e collegamenti necessari. Entrambi hanno versione. Un parametro condiviso dello stesso modello può alimentare più viste con una sola nuova fonte. Tra due istanze distinte scegliere esplicitamente se riusare una serie o crearne una nuova.

Non includere misure, ID privati, autorizzazioni, credenziali o assegnazioni personali nell'esportazione di un modello. Risolvere i prerequisiti prima della conferma. Se una fonte opzionale manca, indicare l'elemento da configurare. Se manca un tipo indispensabile, impedire la creazione incompleta oppure proporre una variante esplicita. Un aggiornamento del template non modifica automaticamente le istanze già personalizzate.
