# 07 · Registro delle decisioni e avvio di V01

[Indice](README.md) · [Roadmap](../ROADMAP.md) · [Ricognizione](01-base.md)

## 1. Perimetro acquisito

| Decisione | Effetto sul lavoro |
|---|---|
| Procedere per verticali completi e visibili | Presentare progressivamente il risultato nel contesto Dante, dimostrare la persistenza per ogni dato durevole |
| Partire dalla pagina dedicata | La Home conserva il suo percorso. Le integrazioni successive richiedono un perimetro esplicito |
| Creazione manuale indipendente dall'AI | Nessuna attesa di un modello per aprire il Mondo, creare e gestire le proprie pagine |
| Chat a sinistra richiamabile dalla barra | Integrazione differita. Attendere la chat Home completa, riusarla e in seguito aggiungere le funzioni Mondi |
| Uso quotidiano distinto dalla composizione | Il catalogo degli strumenti appare nel contesto di modifica. In uso prevalgono lettura e registrazione |
| Più pagine e più rappresentazioni | Una seconda vista può leggere la stessa fonte senza farne una copia |
| Analisi estesa | Prevedere analisi di strumento, insiemi e intero Mondo. Eventuale sintesi scritta successiva |
| Catalogo completo da discutere | Conservare i 54 riferimenti. Nessun limite artificiale a nove strumenti |
| Integrazione Timeline da delimitare insieme | Nessun nuovo editor generico di strumenti in Timeline autorizzato da V00 |

## 2. Scelte da mostrare nella prima revisione grafica

Le raccomandazioni seguenti sono proposte. Per evitare un questionario teorico, presentare opzioni nel contesto di una prova grafica con lo stesso contenuto.

| ID | Domanda | Raccomandazione e compromesso | Quando va decisa |
|---|---|---|---|
| P01 | Qual è il minimo per creare? | Solo nome con aspetto predefinito modificabile. Riduce l'attrito, richiede un tipo che gestisca descrizione assente. Alternativa con scopo obbligatorio per distinguere Mondi omonimi | Prima del modulo e del contratto W03 |
| P02 | Dove si arriva dopo Crea? | Aprire il Mondo appena creato. Tornare alla griglia agevola chi ne crea molti in sequenza | Prima della navigazione V01.4 |
| P03 | Come appare la panoramica al primo ingresso? | Proporre la vista semplice come accesso stabile e Universo selezionabile. Provare entrambe per 0, 1, 6 e molti Mondi prima di stabilire il default | Prima di fissare la gerarchia di V01.5 |
| P04 | Cosa contiene la barra in ogni modalità? | Panoramica con navigazione e creazione, interno con pagine, modifica con catalogo, chat richiamabile in basso. Confrontare barra persistente e apertura temporanea | Prima dei comandi V01.2 e di ogni estensione |
| P05 | Come agisce Elimina? | Decisione confermata. Eliminazione definitiva del Mondo dopo conferma, senza cestino. [Dati e impegni](../V01/eliminazione.md) hanno decisioni distinte | V01.4c per la struttura. Prima del relativo collegamento per ogni fonte |
| P06 | Quali proprietà personalizzare subito? | Provare nome, icona e colore come candidati. Dimensioni, palette e visibilità dei dati vanno mostrate nel contesto reale | Prima di salvare proprietà grafiche |
| P07 | Come convivono esempi Home e Mondi personali? | Mantenere i percorsi storici distinti dagli ID reali durante la transizione. In alternativa migrare Home con un proprio perimetro e prove | Prima della risoluzione V01 |
| P08 | Quali cambiamenti toccano WF0? | Iniziare dentro il workspace. Se lo spazio risulta insufficiente portare una variante misurata con i vincoli specifici che cambierebbero | Prima di modificare una regione protetta nel dettaglio |

## 3. Decisioni condivise ereditate dagli studi

| ID | Proposta | Alternativa e costo | Ultimo momento utile |
|---|---|---|---|
| M-D01 | Il Mondo possiede la composizione. Le fonti conservano gli originali | Copie indipendenti automatiche richiedono riconciliazione e moltiplicano le correzioni | Prima del primo legame persistente e delle garanzie di rimozione |
| M-D02 | Rendere ricollegabile una fonte senza viste dal flusso di creazione, senza un pannello esterno | Cancellazione contestuale richiede una decisione distinta e controllo delle altre dipendenze | Presentare il principio in V01.4c e attuarlo prima delle fonti reali |
| M-D03 | Salvataggio della composizione distinto dalla conferma temporale | Un comando unico richiede riepilogo separato, stato parziale e recupero intelligibile | Prima di qualsiasi generazione temporale |
| M-D04 | Un responsabile per assegnazione con eventuali contributi multipli | Responsabili multipli richiedono regole di precedenza e risoluzione dei conflitti | Prima del caso D |
| M-D05 | La proposta AI modifica una bozza annullabile | Applicazione immediata richiede regole per effetto, consenso e compensazione | Prima della gestione gruppi in V03 e della sua esposizione a V08 |
| M-D06 | Una disposizione primaria e proiezioni temporanee | Layout autonomi per taglia aumentano il lavoro di sincronizzazione | Prima di fissare formato e semantica del layout in V03 |

La proposta di una prima pagina tecnica atomica deriva dall'invariante dello Studio 11. Non implica una pagina aggiuntiva visibile nel primo modulo. Verificare insieme il nome iniziale, la modifica dell'ultima pagina e il comportamento di una bozza lasciata a metà. Per T01–T04 usare la [scheda Timeline](06-integrazioni.md). Nessuna scelta di quel gruppo serve a bloccare la prima panoramica.

## 4. Decisioni tecniche da chiudere nei verticali

| Argomento | Scelta iniziale proposta | Evidenza necessaria per cambiarla |
|---|---|---|
| Unità di revisione | Una revisione della composizione per Mondo, indipendente dai fatti | Conflitti frequenti fra pagine indipendenti. Dimostrare vantaggio di basi separate senza indebolire gli spostamenti atomici |
| Prima pagina | Nascita nella transazione di creazione | Un'alternativa deve dimostrare apertura diretta valida e recupero senza Mondi incompleti |
| Editor | Bozza isolata e pubblicazione di differenze tipizzate | Salvataggio automatico solo dopo aver distinto recupero di bozza e pubblicazione |
| Griglia | Risolutore deterministico con ordine leggibile | Prove con strumenti differenti e proiezioni strette prima della scelta definitiva di 24 colonne |
| Grafo | Proiezione di sola navigazione sulla stessa base della vista semplice | Connessioni aggiuntive solo con tipo di relazione dichiarato e leggibile |
| Materializzazione degli aggregati | Lettura dalle fonti qualificate, poi ottimizzazione mirata | Misura di costo e prova del ritiro dei derivati prima di introdurre cache persistenti |
| Collegamento chat | Nessuna modifica in questa fase. Dopo il completamento in Home integrare la chat completa prima della specializzazione | Compatibilità di focus, credenziali, stili e percorso Home prima del riuso reale |

## 5. Prima sessione V01

1. Rileggere i due candidati. Censire le route e le chiamate delle fixture, la gestione del ritorno e il contratto dell'account. Eseguire i controlli di partenza pertinenti.
2. Acquisire tre riferimenti reali dallo stesso ambiente, con dati sintetici. Panoramica attuale, dettaglio Home e chat Home aperta. Annotare viewport, zoom, lingua e revisione.
3. Preparare sulla pagina dedicata una prova con area vuota, un solo Mondo, più Mondi e titolo lungo, quindi barra espansa e chat aperta. Mostrare insieme vista normale e Universo prima di decidere la veste definitiva.
4. Concordare P01–P08 progressivamente. Nessuna domanda sulla futura dieta o sui connettori esterni è necessaria per decidere come si crea il primo Mondo.
5. Scrivere LLD V01 e prova di persistenza con prerequisiti reali, poi chiudere i percorsi verticali della roadmap. Tenere traccia separata delle approvazioni visive e degli esiti tecnici.

Per ogni decisione successiva riportare identificativo, opzioni considerate, esito esplicito, motivazione, documenti impattati, prova da aggiornare e criterio per riconsiderarla. Se cambia una decisione, aggiornare il documento operativo e usare la cronologia Git per ricostruire il precedente.
