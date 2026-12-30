# Eliminazione del Mondo e destino dei dati

[Indice V01](README.md) · [W05 e W06](contratti.md) · [Integrazioni A–D](../V00/06-integrazioni.md) · [Concorrenza](../V00/04-persistenza.md)

## Decisione confermata

Dopo la conferma il Mondo viene eliminato definitivamente. Nessun cestino, periodo di recupero o comando di ripristino. Annulla è disponibile prima della conferma. La decisione riguarda il Mondo. Il trattamento degli originali e degli impegni collegati resta da concordare.

## Stato verificato nel repository

Nel [registro Mondi](https://github.com/MattiaRubino/dante/blob/0d970d0bdfb221bf80d73e425ec813a7af7e0fcc/apps/backend/src/dante/platform/database/mappings/__init__.py) e nel [registro AI](https://github.com/MattiaRubino/dante/blob/05dc7b0391d1409306c34ee3b072e1e68a774f46/apps/backend/src/dante/platform/database/mappings/__init__.py) le 278 e 282 tabelle registrate rispettivamente corrispondono ai conteggi dei due Dictionary. Non risultano mapping dedicati a Mondi, pagine o legami con la Timeline. Esistono Goal e assegnazioni Life Area. Il [passaggio da Crea](../../../../apps/web/src/features/temporal-create/application/temporal-create-handoff.ts) registra world come destinazione differita che conserva la bozza. Il [modello V01](architettura.md) è progettato. Questa verifica è sul codice e non attesta il contenuto di un database in esecuzione.

## Perimetro V01 da provare

W05 riepiloga il Mondo e le dipendenze autorizzate. In questo verticale ci sono la pagina iniziale, lo stato preferito e recente, gli eventuali riferimenti tecnici e la struttura del Mondo. W06 verifica nuovamente identità, revisione e impatto. Rimuove la struttura, la pagina e lo stato personale nella stessa transazione. Ritira le anteprime del Mondo, aggiorna la generazione del catalogo, invalida le letture pendenti e rimuove i dettagli dalla cache. Il vecchio URL restituisce l'esito neutro di risorsa non disponibile.

L'eventuale ricevuta minima serve a riconciliare il ritento dopo una risposta persa. Non deve conservare titolo, contenuto, snapshot o altri dati sufficienti a ricostruire il Mondo. Le finestre tecniche in discussione per le ricevute non permettono il recupero del Mondo. Verificare che un ritento di creazione precedente non ricrei un Mondo eliminato. Il ripristino operativo del database deve rispettare anche le rimozioni confermate.

## Proposta per i verticali successivi, da discutere

| Oggetto | Trattamento proposto | Caso limite |
|---|---|---|
| Pagine, disposizione, configurazioni locali e grafici derivati | Eliminare le componenti possedute solo dal Mondo e invalidare i calcoli dipendenti | Una vista condivisa può perdere solo il riferimento locale |
| Misura o registrazione mostrata in più Mondi | Rimuovere il legame al Mondo eliminato. Lasciare valido l'originale e aggiornare le altre viste | Verificare che non cambi il totale negli altri Mondi a parità di fatti |
| Ultima vista di una serie personale | Conservare lo storico se ritrovabile e gestibile dalla scelta della fonte in un altro strumento | Decidere prima del primo produttore se offrire cancellazione separata e come recuperare il dato senza un nuovo pannello generale |
| Contenuto scritto soltanto qui, ad esempio appunti o ricette | Dichiarare esplicitamente se è contenuto locale eliminabile o un originale indipendente | Nessun dato conservato ma irraggiungibile. Non dedurre la titolarità dal numero di viste |
| Attività, eventi e obiettivi già esistenti, sessioni e risultati passati | Scollegare. Mantenere l'oggetto nativo, Life Area, storico e altri Mondi | Se il dettaglio storico dipende da una versione del programma, stabilire prima la prova minima dell'eseguito |
| Impegni futuri generati dal Mondo | Interrompere nuove generazioni e proporre se mantenere o rimuovere i futuri esclusivi non iniziati | Un comando Temporal distinto governa la cancellazione. Escludere attività condivise, già registrate, in corso o con eccezioni da riesaminare |
| Promemoria e suggerimenti | Ritirare quelli appartenenti soltanto al Mondo. Conservare quelli degli impegni superstiti | Un lavoro già in coda deve rivalidare la destinazione prima di produrre effetti |

Esempio. Cancellando Alimentazione, un evento Pranzo già esistente perde il collegamento. Le registrazioni dei pasti passati restano leggibili secondo la politica da confermare. Per le cene future generate dal programma verificare se possono vivere autonomamente. Se richiedono una ricetta che sparirebbe, presentare una soluzione prima della cancellazione. Nessuna copia automatica di tutto il programma.

## Verifiche prima di introdurre il primo legame

- Distinguere provenienza, semplice associazione e dipendenza necessaria. Registrare l'identità di serie, segmento o occorrenza. Un nome uguale o un orario coincidente non dimostra l'origine.
- Ricontrollare l'insieme dei riferimenti al momento della conferma. Provare una sostituzione a conteggio invariato, una sessione iniziata dopo l'anteprima e una nuova associazione concorrente. Tutti richiedono un nuovo calcolo prima di un effetto incompatibile.
- Usare i [comandi e controlli Temporal](../../../architecture/temporal-api.md#famiglia-5) per gli effetti sugli impegni. Un consenso alla rimozione del Mondo da solo non autorizza la cancellazione di una serie o delle sessioni.
- Se mancano permessi, una fonte è indisponibile o un impegno rimarrebbe inutilizzabile, non eseguire una cancellazione parziale silenziosa. Stabilire atomicità o recupero verificabile prima di esporre un comando combinato.
