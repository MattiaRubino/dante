# 49 · Dati, generazione sintetica e validazione per Dante

**Ricerca AI · 27 dicembre 2026** · [Studio precedente](../48-models-and-specialization/README.md) · [Indice generale](../README.md)

## Risultato per Dante

Partirei con **zero chat reali e zero esempi di fine-tuning**. Il primo investimento utile è costruire una valutazione che mostri dove si perde l'informazione. Il numero di utenti non determina il numero di esempi da raccogliere. Un modello condiviso può imparare il compito generale, mentre le informazioni di ciascuna persona rimangono nel dominio che ne controlla aggiornamento, accesso e cancellazione.

Il punto nuovo emerso dalla lettura del codice è che **due richieste diverse possono diventare lo stesso ingresso del modello**. Nel percorso Home di dichiarazione di preferenza la proiezione può nascondere attività, durata e periodo dopo che il server li ha riconosciuti. Mille combinazioni di questi valori possono esercitare bene la ricostruzione dell'informazione senza aggiungere una sola nuova forma da imparare. Prima di investire in un adattatore occorre contare quante decisioni linguistiche diverse restano davvero a carico del modello.

| Priorità | Preparare | Domanda che decide la strada |
|---|---|---|
| 1 · B, recupero | Storie sintetiche con variazioni nel tempo, prove alternative e controprove, ramo, versione e ritiro | La prova manca già dai candidati, viene persa nel contesto o viene letta male? |
| 2 · A, comprensione | Richiesta originale sintetica, vista effettiva dei tre profili, proposta corretta e stato finale | Un modello diverso può correggere il difetto con le informazioni che riceve realmente? |
| Controllo comune | Risultato ideale, diritti, ricevute, versioni e limiti | Anche dando al sistema l'ingresso corretto l'effetto resta sbagliato? Se sì, intervenire prima sul sistema |
| Condizionata · C, piano | Solo se l'instabilità sopravvive a interpretazione e verifiche corrette | Il difetto è nella ricerca della soluzione o nel significato assegnato alla richiesta? |

## Percorso di lettura

| Documento | Contenuto operativo |
|---|---|
| [49.1 · Codice e contratti](01-dante.md) | Responsabilità, censimento del 44, esempio JSON di mascheratura, quattro denominatori |
| [49.2 · Dataset e aziende](02-fonti.md) | Fonti IT/EN, azioni, memoria, metodi presi da Notion, Google, Shopify e ricerca aperta, riuso e limiti |
| [49.3 · Progettazione dei dati](03-generazione.md) | Scheda della famiglia, due metodi di scrittura, tre storie ragionate e criteri per i negativi difficili |
| [49.4 · Validazione](04-validazione.md) | Separazione, controlli per lingua, valutazione delle prove e degli effetti, giudici e strumenti |
| [49.5 · Numerosità e convenienza](05-quantita.md) | Primo lotto ipotetico, costo umano, incertezza, curve di apprendimento e scelta della specializzazione |
| [49.6 · Indice di tracciabilità](06-tracciabilita.csv) | 906 riferimenti univoci alle sei tabelle del registro, con stato, relazione principale e collegamento alla riga sorgente |

## Confini e consegna

Il primo lotto ipotizzato per lo sviluppo comprende 16 storie di recupero e 16 di comprensione, fino a 96 osservazioni collegate nel disegno illustrativo. Si parte dalle prime 16. Il preventivo per l'intero esempio è di 21 ore-persona con le ipotesi dichiarate nel 49.5. Le storie non sono state prodotte come corpus. La stima non comprende la futura valutazione riservata e non indica la quantità necessaria per addestrare un modello.

La fonte tecnica è [codex/phase-2-ai alla revisione a00343278](https://github.com/MattiaRubino/dante/tree/a0034327860ef29f3d78f7f1b5760a9e055f7a44), confrontata con il [48 alla revisione ddcb6c32d](https://github.com/MattiaRubino/dante/tree/ddcb6c32d49bc3aa1bb52164dddef23df3d01114/48-models-and-specialization). Restano autorevoli le specifiche applicabili del prodotto, in particolare [C25](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/25-qualificazione.md) e [K43–K48](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md). Il CSV è una fotografia del registro, non una seconda fonte dello stato corrente.

**Passaggio al 50.** Studiare per ciascun difetto quale intervento minimo abbia senso fra regole, output vincolato, modelli congelati, classificatori, encoder, riordinatori e adattatori supervisionati. Confrontare anche il costo di mantenimento e di ritorno alla soluzione precedente. Il 49 non seleziona un vincitore. Resta la sequenza proposta nel [48.5](../48-models-and-specialization/05-architetture.md) con 50, 53, 51 e 52.

Solo documentazione. Nessun uso di conversazioni private come dati, importazione di corpus, esecuzione di prove applicative, modifica di Home, addestramento o chiamata a pagamento.
