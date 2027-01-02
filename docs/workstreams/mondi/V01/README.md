# V01 · I miei Mondi

[Indice Mondi](../README.md) · [Roadmap](../ROADMAP.md) · [Fondamenta V00](../V00/README.md) · [Mockup approvato](Dante-Mondi-V01.2.html)

**Stato** — riferimento grafico approvato, specifica tecnica candidata. La route reale e la persistenza devono ancora essere implementate. La versione 1.2 del prototipo è indipendente dai numeri delle tappe V01.1–V01.5.

[Disponibilità degli elementi della Timeline nei Mondi](timeline.md) copre il primo collegamento persistente e i percorsi manuali di creazione e modifica.

## La prima dimostrazione dentro Dante

Con un account vuoto apro Mondi e attendo la risposta. Creo «Inglese B2» con il solo nome. Accedo al suo spazio vuoto, aggiorno il browser, copio il link e lo riapro con lo stesso account. Torno al catalogo e ritrovo la stessa identità nelle tre viste. Un altro account non può leggerla. Il percorso deve funzionare a servizio AI spento.

La seconda dimostrazione cambia nome, icona e colore da due schede, prova Preferiti e Recenti, annulla una rimozione e poi la conferma. La pagina torna allo stato vuoto, il vecchio URL resta sicuro. Completare entrambe prima di iniziare le pagine di V02.

| Per lavorare su | Riferimento |
|---|---|
| Inventario backend, migrazioni e parti riutilizzabili | [Ricognizione DB e codice](inventario-db.md) |
| Interazione, accessibilità, adattamento, grafica e P01–P08 | [Esperienza](esperienza.md) |
| Confini, dipendenze, stato, persistenza e ripristino | [HLD e LLD](architettura.md) |
| Operazioni W01–W08 e gestione degli esiti | [Contratti](contratti.md) |
| Forma dei comandi e prove offline | [Schema](richieste.schema.json) · [Casi](casi.json) |
| Ordine di consegna, regressioni ed evidenze | [Verifica](verifica.md) |

## Come usare il riferimento grafico

Scaricare l'HTML e aprirlo nel browser. Provare 0, 1, 6 e 24 dal selettore inferiore. Con 24 confrontare i gruppi e «Mostra tutti» su desktop. Il comando accanto ai numeri simula attesa, errore e ripristino. Le modifiche restano nella memoria della pagina. Il file è autonomo e contiene le licenze degli elementi incorporati. La sua impronta è nel [manifesto](../SHA256SUMS).

L'approvazione riguarda l'aspetto e le interazioni mostrate. I dati sintetici, l'iniziale M, la navigazione esterna simulata, i pulsanti di scenario, la risposta locale della chat e il dettaglio provvisorio non diventano dati di prodotto. La shell reale continua a gestire la propria testata. Nessun caricamento dell'HTML dentro l'app.

## Decisioni che incidono sul codice

- P05 confermata. Eliminazione definitiva senza cestino. [Impatto su dati e Timeline](eliminazione.md) distingue la struttura dalle dipendenze ancora da decidere.
- V01.3 differita. Non implementare la chat dimostrativa. Lasciare la situazione attuale fino alla disponibilità della chat completa della Home, poi integrarla e solo dopo aggiungere le funzionalità Mondi.
- La vista iniziale del prototipo è Universo. Si propone di mantenere l'ultima vista manuale per il contesto attivo. La persistenza tra dispositivi della preferenza rimane da decidere.
- Il nome è sufficiente. La frase sullo scopo orienta la persona. Aggiungere un campo Scopo richiede una decisione successiva.
- Durate tecniche, formato delle richieste, paginazione e salvataggio dei recenti sono proposte da integrare con i contratti del candidato effettivo. Il documento non autorizza modifiche a Home, Timeline, AI o memoria.
