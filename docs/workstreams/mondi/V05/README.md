# V05 · Architettura dei dati degli strumenti

[Indice Mondi](../README.md) · [Roadmap](../ROADMAP.md) · [V00](../V00/README.md) · [Informazioni personali](../12/README.md) · [Lavagna e catalogo](../V04/README.md) · [Rimozione](../V01/eliminazione.md)

**2 gennaio 2027 · HLD candidato.** Studio anticipato per discutere gli strumenti prima del merge. Mantiene l’ordine dei verticali. Nessun produttore, percorso HTTP, schema SQL, collegamento Temporal o adattatore AI viene attivato da questi documenti.

| Materiale | Scopo |
|---|---|
| [Documento PDF](Dante-Mondi-Architettura.pdf) | Indici alle pagine 2 e 3, 14 sezioni di architettura e una scheda per ciascuna delle 54 voci |
| [Architettura](architettura.md) | Percorsi dei dati, persistenza, correzioni, Timeline, AI, analisi, cancellazione e confini da definire |
| [Schede](schede.md) | Ingresso, responsabilità, salvataggio, risposta, modifica, esempio e prova da progettare per ogni singola voce |
| [Matrice](matrice.csv) | 54 righe e 18 colonne per confrontare configurazioni, dati effettivi, rapporti possibili e riferimenti V00. Importare gli ID come testo |
| [Esempi di contratto](esempi.json) | 11 passaggi correlati per Peso e 5 casi indipendenti. Le risposte sono esiti attesi su dati sintetici |

## Chi possiede il dato

```mermaid
flowchart TD
    A["Gesto manuale"] --> B{"Che cosa cambia?"}
    B -->|Disposizione| C["M-H02 · Bozza"]
    C -->|M-C04| D["M-H01 · Composizione"]
    B -->|Fatto locale| E["M-H03 · Fonte competente"]
    B -->|Impegno o risultato nativo| F["M-H04 · Temporal"]
    D -->|Riferimenti| G["M-H05 · Lettura autorizzata"]
    E -->|Dati e revisioni| G
    F -->|Evidenze native| G
    G --> H["Widget e analisi"]
    G -->|Solo se ammesso| I["M-H06 · Sintesi AI"]
```

Il diagramma segue il percorso manuale. Un inserimento contestuale nella Timeline può passare a M-H03 per il solo dato di competenza della fonte. Una proposta AI indica lo stesso bersaglio dell’operazione manuale e segue i relativi controlli. La visibilità in una vista non dà da sola il permesso di inviare valori alla chat o alla memoria.

## Come trasformare l’HLD in verticali

| Decisione da discutere | Proposta | Evidenza richiesta |
|---|---|---|
| M-D01 e M-D02 | Fonte indipendente, riutilizzabile anche se nessun widget la espone | [03](schede.md#s03) in due Mondi, fonte nuova con nome uguale, revoca e gestione dell’ultima vista |
| Creazione di fonte e collegamento | Verificare se possono essere atomici. Altrimenti riusare l’identità della fonte già creata durante il recupero | Interruzione a metà senza fonte duplicata o irraggiungibile |
| M-D03 e M-D04 | Distinguere pubblicazione del programma e conferma degli impegni. Un responsabile per assegnazione | [37](schede.md#s37) con 42 intenzioni, eccezioni, risultato incerto e rettifica selettiva |
| M-D05 e M-D06 | Bozza AI annullabile e coordinate indipendenti dalle proiezioni | Cambiare pagina e aprire la chat senza mutare i fatti. Rifiutare una proposta basata su una revisione superata |
| Obiettivo e abitudine | Verificare prima cosa rappresentano Goal, obiettivo operativo e risultato di attività o evento | [40](schede.md#s40) e [41](schede.md#s41) con esito già registrato, frequenza su giorni distinti e assenze |
| Conservazione | Separare gli originali personali dagli elementi esclusivi della composizione | Applicare la [regola sugli impegni futuri](../V01/eliminazione.md) e definire per fonte il minimo necessario al recupero |

Per ogni verticale usare la [scheda V00](../V00/scheda-verticale.md). Fissare prima del codice i campi obbligatori e facoltativi, le precisioni, le regole di accesso per operazione, gli errori, il titolare della transazione e la politica di ritento. Definire le interfacce fisiche nel relativo LLD. La [matrice dei contratti V00](../V00/contratti.csv) resta il riferimento. Le operazioni mancanti elencate nella sezione 12 dell’HLD non ricevono qui numeri ufficiali.

## Fonti e limiti del confronto

- Mondi sul ramo [codex/world-layout alla base dello studio](https://github.com/MattiaRubino/dante/tree/c69b70a2dd07e3528e49dc9e7663b2399d8b8c6f/docs/workstreams/mondi). Il [catalogo](../V00/catalogo.csv) determina gli ID e la classificazione. La matrice V04 è il riferimento di configurazione. Il piano della chat aggiornato in roadmap prevale sulle precedenti prove di chat simulate.
- Sul candidato AI [piano 44 e completamento congiunto](https://github.com/MattiaRubino/dante/blob/a427b6ee358e63b967009329d6294814164162c4/docs/workstreams/44-implementation-plan/chiusura-ai-conoscenza.md), [raccordo 47.2](https://github.com/MattiaRubino/dante/blob/a427b6ee358e63b967009329d6294814164162c4/docs/architecture/personal-knowledge/47-personal-knowledge-integration/02-raccordo.md), [Goal](https://github.com/MattiaRubino/dante/blob/a427b6ee358e63b967009329d6294814164162c4/docs/domain/concepts/goal.md) e [contratto Temporal](https://github.com/MattiaRubino/dante/blob/a427b6ee358e63b967009329d6294814164162c4/docs/architecture/temporal-api.md). Il piano colloca gli strumenti fra i produttori futuri. Rileggere i riferimenti aggiornati prima del merge.
- I raggruppamenti di responsabilità del catalogo sono concettuali. Le sigle storiche nella matrice non descrivono servizi installati. La forma e il colore del widget possono cambiare senza cambiare la proprietà dei dati.

## Verifiche editoriali

Verificate 54 identità e classi in ordine rispetto a V00 con 39 voci componibili. Verificati 71 fogli PDF, indici, rimandi di ritorno e 212 rimandi tematici tra le schede. Controllata la coerenza della sequenza sintetica di Peso, dei conteggi del programma, dello scarto sul pasto e delle due parti del trasferimento. Le prove di accettazione indicate nelle schede sono da progettare ed eseguire sul prodotto.
