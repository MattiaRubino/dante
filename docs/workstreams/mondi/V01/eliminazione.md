# Eliminazione del Mondo e destino dei dati

[Indice V01](README.md) · [W05 e W06](contratti.md) · [Integrazioni A–D](../V00/06-integrazioni.md) · [Concorrenza](../V00/04-persistenza.md)

## Decisione confermata

Dopo la conferma il Mondo viene eliminato definitivamente. Nessun cestino o recupero del Mondo. Si può annullare prima della conferma. Gli impegni passati restano nella Timeline. Per quelli futuri verificare tutti i Mondi collegati dopo la rimozione.

- Se rimane almeno un altro Mondo, conservare l’impegno e scollegare solo il Mondo eliminato. Nessuna scelta di eliminazione su quell’impegno.
- Se si perde l’ultimo legame, chiedere «Vuoi mantenere nella Timeline le attività e gli eventi futuri?» e mostrare quanti sono interessati. Con «Mantieni» scollegare, con «Elimina anche gli impegni» eliminare solo i futuri idonei. Nessun effetto distruttivo senza scelta e conferma. La provenienza va mostrata, anche per impegni associati dopo la creazione.
- Se non ci sono futuri idonei, omettere la domanda. Confermare comunque la rimozione del Mondo. Le protezioni del dominio Temporal restano valide.

Questa è la regola di prodotto per il momento in cui i legami saranno disponibili. I comandi V01 non acquistano il diritto di cancellare oggetti Temporal.

Con la [revisione 255](timeline.md) il primo legame memorizza la disponibilità manuale. La rimozione fisica pulisce le associazioni. La scelta sulle eliminazioni future richiede ancora il comando di rimozione del Mondo e i controlli Temporal.

## Stato verificato nel repository

[Controllo esteso dei sorgenti e delle migrazioni](inventario-db.md)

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
| Obiettivi indipendenti, impegni passati, sessioni e risultati | Scollegare. Mantenere oggetto nativo, Life Area, storico e altri Mondi | Stabilire la prova minima dell’eseguito se dipende da una versione del programma |
| Attività ed eventi futuri | Applicare la scelta solo alla perdita dell’ultimo legame. Fermare le generazioni del Mondo rimosso | Temporal protegge esecuzioni, eccezioni e serie. Gli impegni mantenuti conservano la pianificazione nativa |
| Promemoria e suggerimenti | Ritirare quelli appartenenti soltanto al Mondo. Conservare quelli degli impegni superstiti | Un lavoro già in coda deve rivalidare la destinazione prima di produrre effetti |

Cancellando Alimentazione, un pranzo futuro legato anche a Famiglia resta. Una cena esclusiva entra nel riepilogo della scelta sui futuri. Se quel pranzo dipende da una ricetta locale, verificare che rimanga leggibile prima di procedere. Quando verrà eliminato anche Famiglia, ricalcolare la situazione del pranzo in quel momento.

## Passato e futuro · direzione richiesta e casi da chiudere

Per gli strumenti, la proposta è conservare i fatti registrati, fermare la produzione futura di piani esclusivi e offrire «Salva in Libreria» per contenuti scelti, per esempio una ricetta o una scheda di allenamento. Libreria è un nome di lavoro. Dichiarare se si salva una copia o un riferimento indipendente, verificare allegati e permessi e mostrare l’esito prima dell’eliminazione. Se il salvataggio richiesto fallisce, mantenere il contenuto e chiedere come procedere. Nessuna copia automatica del Mondo. L’ambito dello storico riutilizzabile rimane da validare per fonte.

Usare un istante del server mostrato nel riepilogo. Per una voce con orario, verificare l'inizio effettivamente pianificato dopo spostamenti ed eccezioni. Per tutto il giorno usare la data civile nel fuso dell'occorrenza. Se un elemento ha cambiato classe fra anteprima e conferma, ricalcolare e chiedere una nuova conferma. Non dedurre il futuro dalla data di inserimento o dalla posizione nella serie.

| Situazione al momento della conferma | Regola proposta |
|---|---|
| Terminata o passata, anche senza consuntivo | Conservare e scollegare. Nessuna registrazione inventata |
| Ora di inizio successiva, nessuna esecuzione, ultimo Mondo collegato | Includere nella scelta fra mantenere ed eliminare. Eliminare gli avvisi dipendenti solo se viene rimosso anche l’impegno |
| Già iniziata, inclusa la giornata corrente per tutto il giorno | Conservare l’occorrenza. Non interrompere una sessione. Valutare singolarmente le successive rispetto all’insieme selezionabile |
| Registrazione reale presente anche se il calendario indica il futuro | Proteggere il fatto. Riesaminare il piano senza cancellare la registrazione |
| Condivisa con almeno un altro Mondo | Mantenere e scollegare solo il Mondo eliminato |
| Senza data o con appartenenza ambigua | Escludere dalla cancellazione dei futuri. Richiedere chiarimento in caso di dipendenze irrisolte |
| Serie con episodi passati e futuri | Proteggere il passato. Se si sceglie di eliminare, limitare l’effetto ai futuri idonei e impedirne la rigenerazione. Controllare le eccezioni in entrambi i versi |

Il corpo del riepilogo distingue cosa viene eliminato, cosa rimane e quali generazioni si fermano. Evitare una domanda separata per ogni evento. La conferma deve riferirsi all'impatto combinato. Un invio W06 privo del contratto Temporal qualificato non elimina attività o eventi.

**Esempio di accettazione.** Su 8 allenamenti passati, 1 in corso, 12 futuri esclusivi e 2 futuri condivisi, «Mantieni» lascia 23 allenamenti. «Elimina anche gli impegni» ne lascia 11. La sessione continua in entrambi i casi. Verificare assenza di rigenerazione dei 12 eliminati, tutela delle due eccezioni condivise, perdita successiva dell’ultimo legame, impegno associato dopo la creazione, cambio di fuso, attività spostata da domani a ieri e viceversa, nuova sessione concorrente e risposta persa.

## Storico riutilizzabile · proposta

Conservare una sola volta valori, unità, istanti, provenienza e la minima versione necessaria a interpretare il passato. I dati non devono dipendere dall'esistenza della vista. Un programma riutilizzabile, una ricetta, note libere e allegati richiedono una politica esplicita. Nessuna ricostruzione automatica del Mondo da copie integrali.

Alla creazione di uno strumento compatibile offrire «Usa lo storico» oppure «Inizia da oggi». Mostrare prima l'intervallo, la fonte e il numero di registrazioni accessibili. Iniziare da oggi limita la vista senza distruggere lo storico. Se ci sono più serie compatibili richiedere la scelta della fonte. Non fondere automaticamente dati omonimi o esporli ad AI e chat. Prevedere anche la gestione e cancellazione esplicita dello storico senza dover ripristinare il Mondo.

**Ordine di grandezza, non misura di Dante.** Con 10 registrazioni al giorno per 365 giorni e 10 anni, a 1 KiB ipotetico per registrazione si ottengono 35,6 MiB logici per persona. A una misura al minuto si arriva a circa 5 GiB nelle stesse condizioni. Misurare separatamente dati, indici, allegati, versioni, log e backup prima di decidere la conservazione per fonte. Non estendere automaticamente alle letture continue dei dispositivi una scelta fatta per l'inserimento manuale.

## Verifiche prima di introdurre il primo legame

- Distinguere provenienza, semplice associazione e dipendenza necessaria. Registrare l'identità di serie, segmento o occorrenza. Un nome uguale o un orario coincidente non dimostra l'origine.
- Ricontrollare l'insieme dei riferimenti al momento della conferma. Provare una sostituzione a conteggio invariato, una sessione iniziata dopo l'anteprima e una nuova associazione concorrente. Tutti richiedono un nuovo calcolo prima di un effetto incompatibile.
- Usare i [comandi e controlli Temporal](../../../architecture/temporal-api.md#famiglia-5) per gli effetti sugli impegni. Un consenso alla rimozione del Mondo da solo non autorizza la cancellazione di una serie o delle sessioni.
- Se mancano permessi, una fonte è indisponibile o un impegno rimarrebbe inutilizzabile, non eseguire una cancellazione parziale silenziosa. Stabilire atomicità o recupero verificabile prima di esporre un comando combinato.
