# Mondi · Roadmap per verticali completi

[Indice](README.md) · [Architettura comune](V00/README.md) · [Decisioni aperte](V00/07-decisioni.md) · [Contratti](V00/contratti.csv) · [Verifiche](V00/08-verifica.md)

**Piano candidato sul branch Mondi.** V00 consegna la progettazione condivisa. V01 è il primo incremento da vedere e usare in Dante. Nessun verticale applicativo è dichiarato completato. Gli studi 11 e 12 sono input. I numeri degli studi identificano documenti, quelli V identificano risultati utilizzabili. Il [piano 44](../../../docs/workstreams/44-implementation-plan/README.md) resta il riferimento per AI e conoscenza personale.

## Come lavoriamo

Ogni incremento ha un percorso utente osservabile, una specifica grafica con stati ed errori, una responsabilità tecnica, una prova di ritorno alla versione precedente. L'anteprima serve a discutere il design dentro Dante. La chiusura richiede che il percorso concordato funzioni realmente in tutti gli strati pertinenti. Una preferenza visiva temporanea può rimanere locale. Un Mondo creato deve sopravvivere al ricaricamento e al cambio di dispositivo.

1. Ricontrollare il candidato e i contratti che governa. Elencare riusi, sostituzioni, limiti e dipendenze in evoluzione.
2. Scrivere il gesto iniziale e il risultato visibile, incluse alternative da tastiera, errore, annullamento, permessi e ritorno. Mostrare una prova grafica realistica prima di rendere costosa una scelta di interfaccia.
3. Decidere con il prodotto gli aspetti ancora aperti. Preparare HLD locale, LLD, contratto, migrazione e verifica per quanto effettivamente coinvolto. Usare [la scheda](V00/scheda-verticale.md).
4. Implementare insieme i livelli necessari per quel gesto. Unire presto le vere letture e scritture. Le simulazioni portano un confine, un responsabile di sostituzione e una prova che ne esclude l'uso involontario.
5. Mostrare il percorso nell'applicazione. Provare persistenza, errori, recupero, concorrenza e regressioni dei verticali precedenti. Registrare le prove realmente eseguite, i limiti e il commit.
6. Aggiornare le fonti autorevoli interessate, il registro del verticale e i collegamenti. Prima del successivo, riesaminare ogni soluzione temporanea ancora in uso.

## Sequenza e dipendenze

| ID | Risultato osservabile | Prerequisito | Uscita verificabile |
|---|---|---|---|
| V00 | Architettura, contratti trasversali e decisioni da discutere | Studi e codice candidato | Ogni confine rinvia a un responsabile, un verticale e una prova |
| V01 | Apro Mondi, creo, ritrovo, apro, rinomino ed elimino un Mondo | V00 e decisioni della pagina | Percorso reale con due account, ricaricamento, risposta persa e ritorno |
| V02 | Organizzo il Mondo su più pagine | V01 | Cambio pagina, salvo, annullo, riapro e recupero un conflitto |
| V03 | Compongo la lavagna | V02 | Disposizione persistita e ripristinata sotto ridimensionamento e apertura pannelli |
| V04 | Trovo e configuro strumenti | V03 | Catalogo derivato dalle capacità disponibili, primo elemento inseribile e riapribile |
| V05 | Uso singoli strumenti e le rispettive fonti | V04, poi dipendenze specifiche | Ogni strumento rilasciato ha un percorso manuale provato da capo a fondo |
| V06 | Parto da modelli configurabili | Capacità V05 richieste dal singolo modello | Due istanze indipendenti, collegamenti intenzionali e nessuna generazione implicita |
| V07 | Analizzo strumento, selezione, pagina e Mondo | V05 con fonti idonee | Risultati spiegabili anche con sovrapposizioni, rettifiche e revoche |
| V08 | Dante propone e assiste sulle funzioni già disponibili | Operazioni manuali qualificate e contratti AI disponibili | Parità degli effetti confermati, annullamento della bozza, isolamento dei contesti |
| V09 | Uso più Mondi insieme senza perdere dati o contesto | Verticali inclusi nel rilascio | Regressioni incrociate, prestazioni, accessibilità, sicurezza e ripristino dimostrati |

V06 e V07 possono iniziare per sottoinsiemi verificati. La qualificazione di un produttore con AI può seguire il suo verticale senza esporre azioni pubbliche anticipate. V09 raccoglie le prove di insieme. I collegamenti essenziali di ogni gesto devono funzionare già al rilascio del verticale che lo introduce.

## V01 · Primo percorso da provare insieme

[Specifica V01](V01/README.md) · [Interfaccia](V01/esperienza.md) · [HLD e LLD](V01/architettura.md) · [Contratti](V01/contratti.md) · [Verifiche](V01/verifica.md)

La prova grafica V01.2 è stata approvata. Il suffisso del file HTML indica la revisione del mockup. Le sigle nella tabella indicano i passi applicativi ancora da realizzare.

La [specifica di confine](V00/03-primo-percorso.md) descrive risoluzione, transazione e recupero. Le righe seguenti identificano dimostrazioni progressive. I numeri ordinano il lavoro, senza autorizzare scelte visive ancora aperte.

| Passo | Cosa si vede | Cosa deve funzionare sotto | Prova di uscita |
|---|---|---|---|
| V01.1 | Apertura di /worlds dentro la shell reale | Lettura autorizzata del catalogo, caricamento, assenza di contenuti, errore e ripresa | Una risposta lenta non mostra uno stato vuoto falso. Gli esempi Home restano separati |
| V01.2 | Barra laterale compatta ed espansa | Ogni comando mostrato ha una destinazione effettiva nella modalità corrente. Focus, tastiera, ritorno e spazio utile | Apertura e chiusura ripetute senza perdita della selezione o pulsanti senza effetto |
| V01.3 · differita | Lasciare invariata la chat attuale. Nessun pannello simulato da costruire | A Home completata integrare la stessa chat completa. Le capacità specifiche Mondi arrivano successivamente | Il rinvio non blocca il percorso manuale. Alla ripresa verificare parità con Home e isolamento dei contesti |
| V01.4a | Creo il primo Mondo e apro il suo interno vuoto | Comando reale, transazione, prima pagina tecnica proposta, navigazione per ID e rilettura | Due invii della stessa intenzione producono un solo Mondo. Il link funziona dopo ricarica |
| V01.4b | Modifico e torno alla panoramica | Revisione, conflitto, aggiornamento coerente di dettaglio ed elenco | Due schede in conflitto non sovrascrivono il lavoro altrui |
| V01.4c | Elimino definitivamente il Mondo, senza cestino | [Impatto e conferma](V01/eliminazione.md), rimozione della struttura e invalidazione dei vecchi link | Ultimo Mondo rimosso, ritorno allo stato vuoto. Un nuovo collegamento invalida l’anteprima |
| V01.5 | Passo tra panoramica normale e Universo | Stessi dati autorizzati, stessa identità, caricamento parziale e destinazioni equivalenti | La vista semplice rimane usabile senza grafo. Ricerca e ritorno conservano il contesto concordato |

Una prima anteprima di V01.1–2 può contenere dati dimostrativi chiaramente identificati. La lettura reale e il ciclo V01.4 sono la priorità appena scelto il layout. Le tre viste sono confermate. Le metriche del prototipo sono sintetiche. Archivio e duplicazione restano fuori dal primo percorso. Il grafo iniziale rappresenta utente e Mondi. Eventuali collegamenti tra pagine o Mondi richiederanno dati reali e una semantica dichiarata.

## V02–V04 · Dall'interno al primo strumento

| Passo | Percorso e prova |
|---|---|
| V02.1 | Apertura diretta sulla pagina iniziale. Il cambio di pagina salva solo la navigazione concordata. Provare URL obsoleto e ritorno |
| V02.2 | Creazione, rinomina e riordino. Salvare come gruppo, uscire senza salvare, riaprire in una nuova sessione |
| V02.3 | Duplicazione e rimozione. Nuove identità visuali, fonti conservate, sostituzione della pagina iniziale e regola dell'ultima pagina |
| V03.1–3 | Coordinate, taglie e collocazione. Stesso intento tramite pulsante e tastiera, stessa proposta sulla stessa base |
| V03.4–6 | Trascinamento, ridimensionamento e collisioni. Verificare annullamento a metà gesto e assenza di spostamenti invisibili |
| V03.7–9 | Proiezioni per chat e pannelli, salvataggio, ripristino e cronologia locale. Riapertura da una larghezza diversa |
| V03.10–11 | Intenti di posizionamento per AI e prove di carico. Il risolutore funziona senza modello. Misurare prima di cambiare tecnologia |
| V04.1 | Rivedere insieme tutte le [54 voci](V00/catalogo.csv) con configurazione, interazione, dimensioni e varianti grafiche. Separare azioni, viste e modelli |
| V04.2 | Ricerca, anteprima, aggiunta, trascinamento e configurazione. Il catalogo pubblico mostra capacità effettivamente disponibili |
| V04.3 | Collegare V04 al primo elemento reale di V05. Dimostrare apertura, modifica, salvataggio e ripristino. I segnaposto di V03 restano nei test |

## V05–V09 · Ordine guidato dalle capacità

| Passo | Ordine di lavoro proposto e punto di revisione |
|---|---|
| V05 · Misura | Primo candidato Peso. Dato puntuale, unità, rettifica e una seconda vista. Verificare prima chi possiede la serie |
| V05 · Registro e Contatore | Distinguere due episodi uguali da un doppio invio. Provare conteggio, storico e recupero |
| V05 · Raccolta, Checklist e Scheda | Identità degli elementi, completamenti, righe e alternative. Provare anche riordino interno rispetto a trascinamento sulla lavagna |
| V05 · Tempo, Obiettivo e Programma | Prima lettura di sessioni, poi collegamento a impegni ordinari, infine contenuto assegnato. Rivedere i casi A–D prima di modificare Temporal |
| V05 · Altri strumenti | Pianificare per prerequisiti della singola voce. Movimenti, saldi, inventario, percorsi e abitudini richiedono prove di dominio specifiche |
| V06 | Provare prima una configurazione di strumento, poi un Mondo multipagina. Rendere esplicita ogni fonte condivisa. Modificare una copia senza alterare l'altra |
| V07 | Dal singolo grafico al comando di analisi del Mondo. Verificare inclusioni, dati mancanti, revoca e ritorno alla selezione di partenza |
| V08 | Prima proposta su bozza, poi configurazione e comandi di dominio consentiti. Il riepilogo scritto usa esclusivamente risultati verificabili |
| V09 | Ripetere i percorsi da account pulito e da versione precedente, con fonti revocate e rete intermittente. Eliminare adattatori provvisori solo dopo prova di equivalenza |

Le famiglie V05 indicano dipendenze, non un numero chiuso di strumenti. Nessun modello o analisi richiede di aspettare tutte le altre famiglie. Un caso complesso può anticipare una prova tecnica isolata quando serve a verificare una scelta difficilmente reversibile.

## Ripresa del lavoro

La prossima attività applicativa è l'ispezione V01 descritta in [ingresso e decisioni](V00/07-decisioni.md). Aggiornare questo piano se cambia una dipendenza. Le prove e gli esiti di implementazione vanno nella scheda del verticale, senza ripresentare il piano come stato di produzione.
