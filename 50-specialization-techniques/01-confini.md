# 50.1 · Dove può intervenire un modello in Dante

[Indice](README.md) · [Recupero e riordinamento](02-recupero.md)

## 1. Lettura del progetto

Lo studio si innesta su [48.5](../48-models-and-specialization/05-architetture.md) e [49.5](../49-datasets-and-validation/05-quantita.md). La lettura tecnica è fissata alla revisione [beb0127d5](https://github.com/MattiaRubino/dante/commit/beb0127d585d2638877755d006047d4318cf5f2a) del ramo applicativo. Il [confronto con la revisione del 49](https://github.com/MattiaRubino/dante/compare/a0034327860ef29f3d78f7f1b5760a9e055f7a44...beb0127d585d2638877755d006047d4318cf5f2a) comprende due commit e 27 file. Cambiano anche le prove dell'adattamento personale, la gestione dei campi, la lettura delle serie e la documentazione del perimetro del profilo. Le proiezioni di Home analizzate nel 49 restano invariate nel confronto. L'inventario CSV del 49 rimane una fotografia di quella data e revisione.

Occorre distinguere tre operazioni che in una conversazione possono tutte essere chiamate «imparare».

| Operazione | Che cosa cambia | Quando | Come si corregge |
|---|---|---|---|
| Conoscenza personale | Fatti, relazioni, preferenze, validità, provenienza e usi ammessi di una persona | Dopo verifica della fonte e applicazione delle regole del dominio | Rettifica o ritiro selettivo e invalidazione di quanto ne dipende |
| Adattamento del comportamento | Una stima, una proposta o un confronto fra opzioni per quella persona | Quando la storia è sufficiente e il contratto consente quello specifico impiego | Riesame delle basi, arresto, ritorno alla politica neutra |
| Specializzazione del modello | Parametri condivisi, piccoli adattatori o una testa di classificazione | Offline, su una versione controllata di dati generali, solo se si apre la fase | Sostituzione dell'artefatto, eventuale ricostruzione dalla base, nuova qualificazione |

La prima e la seconda funzionano anche senza aggiornare parametri neurali. Un assistente può diventare più utile per una persona senza creare un modello per quella persona. La convenienza di uno specialista condiviso dipende dal volume di uno stesso compito e dalla ripetibilità dei difetti.

## 2. Traccia tecnica di una richiesta

| Punto del percorso | Dato che esiste già | Possibile specializzazione e suo confine |
|---|---|---|
| [Chat](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/chat/service.py) e [regia](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/06-regia.md) | Ramo, modalità del testo, validità del turno, capacità disponibili | Separare richieste native, discussioni, ambiguità e chiamate ammissibili. Un classificatore potrebbe suggerire un atto dove il significato è incerto |
| [Costruzione della vista](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py) | Segmenti, ruoli individuati, sostituzioni di valori, portata e rappresentazione canonica | Se la domanda si perde qui, un modello successivo non la riceve. Misurare l'ammissione prima della qualità dell'interprete |
| [Profili](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py) e [ancoraggi](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation.py) | Schema, lingua, contemporaneità, prove letterali, cardinalità, relazioni | Generatore o estrattore propone una struttura limitata. Il server ricontrolla copertura e significato ammesso |
| [Rientro in chat](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/chat/interpretation.py) | Collegamento al turno e al proprietario, restrizioni di applicazione | Contare le proposte accettabili, quelle corrette dal sistema e quelle da respingere. Nessun aggiornamento diretto dal modello |
| [Ricerca nella conversazione](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/chat/retrieval.py) | Titolare, ramo, destinatario, termini, identificatori e limiti di ricerca | Un encoder può aumentare la copertura semantica solo se dispone di una via autorizzata per proporre ulteriori candidati |
| [Composizione](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/conversation.py) | Fonti disponibili, eccezioni, precedenti necessari, vincoli e budget | Riordinare o raggruppare prove ammesse. Misurare il contesto effettivamente composto |
| [Scambio fra fonti e conoscenza](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md) | Chat, eventi tipizzati e futuro ingresso da strumenti, con impiego e soggetto | Il linguaggio può richiedere estrazione. Il dominio assegna la famiglia, risolve lo stato e decide l'uso |
| [Gateway](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/home_gateway.py) e [specifiche C18](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/18-gateway.md) | Identità della composizione, profilo, lingua, autorizzazioni e preventivo | Una scelta di modello opera solo fra configurazioni ammesse. Aggiungere un adattatore cambia la composizione da qualificare |

Lettura da applicare a un incidente. Se una persona scrive «quanto inglese ho fatto questa settimana?» e la risposta omette una sessione, provare concettualmente a sostituire ogni passaggio con il suo risultato corretto. Se il riferimento della serie è errato occorre risolvere l'identità. Se il conteggio è errato a riferimento corretto, verificare la lettura temporale. Se il risultato contiene un limite di copertura tagliato nel passaggio al modello, intervenire sul budget. Solo se la vista contiene risultato e limitazioni corretti ma la risposta li deforma si apre un problema di resa linguistica.

### Quello che il modello sa già indirettamente

[49.1](../49-datasets-and-validation/01-dante.md) mostra la collisione fra preferenze con valori diversi dopo la mascheratura. Per ciascuna firma della vista produrre tre conteggi separati.

1. Numero di storie e di richieste originali rappresentate.
2. Numero di proposte semanticamente diverse richieste per la stessa vista, dopo aver eliminato differenze irrilevanti come un identificatore locale rinominato.
3. Numero di stati finali diversi dopo il ripristino dei valori lato server.

Se il secondo conteggio è uno e il terzo è alto, la varietà esercita soprattutto la ricostruzione applicativa. Se il secondo è maggiore di uno, chiedersi se siano alternative equivalenti, un disaccordo di etichetta o una decisione impossibile con le informazioni visibili. Non ampliare automaticamente i dati in uscita.

**Controllo economico proposto.** Per le proiezioni che contengono già i ruoli, ricavare in laboratorio la proposta ideale dai pezzi conosciuti e passarla attraverso gli stessi controlli. Tenere separati due confronti. L'oracolo con informazioni interne stima il massimo ottenibile a valle. Un controllo deterministico che utilizza soltanto la vista del modello misura quanto resti da imparare. Confondere i due favorirebbe il codice dotato di informazioni privilegiate. Nessuna rimozione dell'interprete qualificato in Home segue da questo studio.

## 3. Adattamento personale già presente come problema autonomo

Il caso delle fasce è istruttivo. [K35–K38](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/personal-knowledge/46-personal-knowledge-lld/10-apprendimento.md) disciplinano popolazione, proposta, confronto e riesame. Nel caso verticale di K36 si controllano entrambe le alternative esposte, equivalenza del comando salvo lo spostamento previsto, distanza, durata, provenienza e validità della scelta. Fra le condizioni ci sono almeno sei date distinte, scelte residue tutte concordi e almeno tre settimane ISO distinte dell'atto di scelta. Sei date pianificate in una sola seduta non bastano. Soddisfare i controlli consente una proposta di fascia. L'adozione è un passaggio distinto.

Esempio. Sei volte la persona ha scelto la prima voce, sempre al mattino. Senza alternare l'ordine non è possibile separare preferenza per la fascia e preferenza per la prima opzione. Un adattatore addestrato sui soli click potrebbe rendere sistematico l'errore. Per il confronto fra politiche occorre conservare alternative effettivamente visibili, posizione, fattibilità, esito e periodo. Una scelta forzata non è un'etichetta di preferenza libera.

[adaptation_review.py](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/adaptation_review.py) distingue fra previsione, astensione, confronto delle durate, scelte appaiate e stati delle proposte. Verifica anche le radici usate nel confronto. Una mancata osservazione e un'astensione esplicita hanno significati differenti. Un'accettazione, un rifiuto, una correzione, una proposta ignorata e una ancora pendente vanno trattate separatamente. Le soglie di riesame non conferiscono autorità di promuovere un modello.

| Situazione | Componente pertinente | Perché escluderla dal fine-tuning personale |
|---|---|---|
| La persona corregge il proprio nome e poi elimina la chat | [Consolidamento e ritiro](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md), [cambi di fonte](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/memory/source_changes.py) | Il fatto adottato ha un ciclo autonomo. Il testo eliminato non è recuperabile come scorciatoia. Il ritiro del fatto deve rimanere selettivo |
| Tempo stimato sistematicamente basso | [C11](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/11-stime.md) e riesame delle previsioni | Verificare unità, popolazione, copertura e sottostime sulle stesse situazioni. Il parametro deve essere ricalcolabile |
| Attività con tentativi multipli e sottosessioni | [Lettura personale](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/memory/progress.py) e [serie Temporal](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/temporal/series_progress.py) | L'identità delle occorrenze e i tempi appartengono al dominio |
| Una futura misura «peso» in due strumenti diversi | [Campi aperti](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/memory/open_fields.py) e K43–K44 | Unità, definizione, autore e soggetto possono divergere. La somiglianza del nome non autorizza la fusione |
| Richiesta di modificare in massa il profilo | [Gestione personale](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/personal-knowledge/46-personal-knowledge-lld/11-gestione.md) | Filtri e selezione multipla rinviati. Un esempio di training che promette questa capacità sarebbe errato |

## 4. Decisione di perimetro

Resta il confine di [AI-15 descritto nel 10](../10-fine-tuning-distillation-synthetic-data.md). La ricerca considera eventuali pesi controllabili e riproducibili internamente. Anche stimare un classificatore, apprendere pesi di fusione o calibrare una soglia su esiti etichettati introduce un elemento appreso da versionare. Il tuning gestito da un fornitore resta escluso dal percorso proposto. La disponibilità di inferenza presso un fornitore è un problema separato.

L'ordine è quello di [C25](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/25-qualificazione.md). Per B controllare prima le fonti e le perdite. Per A verificare prima l'esito con una proposta ideale. Per C aprire un confronto di pianificazione soltanto se l'instabilità sopravvive all'interpretazione e alla verifica corrette. Uno studio di specializzazione non modifica i comportamenti di prodotto.
