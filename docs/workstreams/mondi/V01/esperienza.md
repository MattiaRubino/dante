# Esperienza · V01

[Indice V01](README.md) · [P01–P08 originarie](../V00/07-decisioni.md) · [Prototipo](Dante-Mondi-V01.2.html)

## Decisioni sul percorso

| ID | Trattamento per V01 | Limite |
|---|---|---|
| P01 | Nome obbligatorio. Icona e colore preimpostati modificabili. Esempio «Correre i miei primi 10 km» | Nessuna descrizione, categoria, data o AI obbligatoria |
| P02 | Crea apre il Mondo confermato. Il ritorno conduce alla panoramica | Se la persona è già altrove, evitare di riprendere il controllo della navigazione |
| P03 | Universo, Griglia, Elenco sempre raggiungibili. Universo come prima vista del riferimento | Una vista resta disponibile se un'altra fallisce. La scelta automatica per numero di Mondi non è prevista |
| P04 | Barra sotto il titolo fino al bordo inferiore. Compatta, temporanea o fissata. Chat in fondo | Pagine, catalogo strumenti ed editor della lavagna iniziano in verticali successivi |
| P05 | Riepilogo, Annulla, conferma esplicita. Il Mondo sparisce dalla raccolta attiva | Da decidere la conservazione fisica. Nessuna cancellazione in cascata di fonti esterne |
| P06 | Nome, simbolo e colore visibili nel modulo e nell'anteprima, modificabili senza cambiare ID | Palette e simboli censiti nello schema. Nessun caricamento di HTML o SVG dall'utente |
| P07 | La Home conserva i suoi esempi. /worlds mostra i record dell'account | Verificare ingresso storico diretto e ritorno |
| P08 | Usare la shell attuale. Il dettaglio personale vuoto mostra identità e azioni di gestione | Nessuna riscrittura di WF0 o della topbar |

«Mondi» indica lo spazio. Un obiettivo può essere al suo interno, così come un progetto senza scadenza o una passione. Al primo ingresso usare il testo del prototipo. Nella creazione chiedere «Quale obiettivo, progetto o passione vuoi seguire?». La domanda introduce il nome. Nessuna seconda risposta da memorizzare.

## Geometria e comportamento

Usare le misure del file come riferimento visivo alla dimensione provata. Allineare il titolo al bordo sinistro della barra. Contatore accanto al titolo. A destra, Universo, Griglia, Elenco e Nuovo Mondo. La shell esistente riserva la propria altezza. Se la riga va a capo, misurare il fondo dell'intera intestazione prima di ancorare la barra. L'estremo inferiore coincide con quello dell'area di lavoro anche con zero risultati.

| Elemento | Riferimento del prototipo | Regola da mantenere |
|---|---|---|
| Barra | 66 px compatta, 208 estesa, 45 compatta su schermi fino a 650 px | Altezza piena disponibile. Pulsante chat separato in basso. Se lo spazio verticale è insufficiente, tutte le azioni restano raggiungibili con scorrimento |
| Espansione | Oltre 1100 px, mouse fermo sulla barra per 230 ms. Apertura in circa 200 ms | Passaggio temporaneo in sovrapposizione, senza ridisporre i nodi. Uscita o Esc chiude. Doppia freccia fissa la barra e riserva lo spazio. Secondo clic la riduce |
| Touch e tastiera | Comando esplicito, sotto o a 1100 px barra estesa sovrapposta | Non richiedere hover. Il pulsante mantiene il focus. Esc e sfondo richiudono il pannello sovrapposto. Non oscurare il controllo attivo |
| Chat | A sinistra della barra. Fino a 960 px pannello sopra il contenuto | Una sola istanza. Restituire focus al pulsante, ripristinare posizione e selezione. Non inviare messaggi al backend. Svuotare la conversazione dimostrativa al cambio di account e isolare il destinatario al cambio di Mondo |
| Controlli del grafo | Pausa, riduzione, percentuale, ingrandimento, ricentra | Zoom e trascinamento locali. Nessuna modifica dell'ordinamento o dei record. Evitare di catturare lo scorrimento della pagina fuori dal grafo |

Ordine della barra dall'alto verso il basso, dopo l'espansione, «Tutti i Mondi», «Preferiti», «Recenti», «Cerca», «Nuovo Mondo», «Chat Dante». L'azione Cerca apre un campo con ordinamento e azzeramento. Un filtro ricerca nel sottoinsieme scelto. Cambiare vista mantiene query e ordine. Cambiare raccolta rimuove la ricerca come nel prototipo. La stella rimossa in Preferiti sposta il focus sul vicino o sul messaggio di raccolta vuota.

## Rappresentazioni dello stesso risultato

| Dati | Universo | Griglia ed Elenco |
|---|---|---|
| Zero reale | Invito a creare il primo Mondo, senza grafo dimostrativo | Medesimo primo ingresso |
| Uno | Utente e unico nodo. Il + segue la verticale dell'utente anche se decentrato | Un elemento con azioni, senza riempitivi |
| Da due a sei | Nodi radiali con nome e simbolo. Il + resta sopra l'utente | Un elemento per ID, stessa destinazione |
| Più di sei | Gruppi da sei, intervallo visibile e totale. Su spazio sufficiente e insieme completo, panoramica densa provata con 24 | Scorrimento, ricerca e ordine sulla raccolta autorizzata |
| Risultato parziale | Nessun «Mostra tutti» finché mancano dati. Non limitare la ricerca alla pagina in memoria | Distinguere totale disponibile e righe caricate. Riprovare la pagina fallita senza scartare le precedenti valide |

Il prototipo offre la vista densa con area larga almeno 925 px e altezza area più piede di almeno 545 px. In produzione proporre la verifica di collisione e leggibilità prima di estenderla oltre i 24 provati. Con spazio ridotto conservare il gruppo del nodo attivo. Il + non conta come Mondo. I raggi descrivono appartenenza all'utente. Nessun legame fra due Mondi si deduce dalla vicinanza dei nodi.

Rendere i nodi come pulsanti accessibili. Usare il livello grafico per connessioni e sfondo decorativo. Misurare il contenitore reale con chat e barra aperte, coordinare gli aggiornamenti in un frame e conservare il focus per ID. Fermare animazioni in background e con movimento ridotto. Evitare un ciclo di rendering continuo per uno sfondo statico. I grafici e i dati a rotazione sono esempi. Nascondere il dato non disponibile e i controlli privi di effetto. Uno zero richiede una misura reale.

## Stati, recupero e accessibilità

| Situazione | Comportamento e ritorno |
|---|---|
| Prima attesa | Intestazione stabile, regione occupata. Niente invito alla creazione finché la raccolta vuota non è confermata |
| Errore o filtro senza risultati | Errore con Riprova sullo stesso criterio. Se la ricerca è vuota offrire azzeramento. Distinguerla da Preferiti e Recenti vuoti |
| Apertura modale | Focus al nome o ad Annulla nel dialogo distruttivo. Tab confinato, Esc annulla prima dell'invio. Ripristinare il pulsante originario quando esiste |
| Salvataggio | Conservare bozza e colore, errore vicino al campo, impedire doppio invio. Dopo conferma aggiornare titolo e viste dalla rilettura. Il fallimento della sola rilettura ripete la lettura |
| Conflitto | Conservare i valori locali nell'account corrente. Mostrare base aggiornata e differenze. Richiedere una nuova conferma prima di applicare |
| Eliminazione | Indicare il Mondo e l'impatto attuale. Dopo conferma tornare all'elemento vicino, alla pagina precedente se necessario o all'invito iniziale. Il vecchio link non mostra il titolo |
| Rientro da dettaglio | Riprendere vista, filtro, posizione e gruppo per ID. Se la rinomina esclude il Mondo dalla ricerca, azzerare la query come nel prototipo e annunciare il cambiamento. Dopo la creazione ripartire da Tutti.|
| Logout, accesso ritirato | Rimuovere immediatamente dati, grafica, bozze, selezione, errori privati e conversazione. Scartare risposte tardive anche se il router torna allo stesso URL |

Usare le traduzioni IT/EN di Dante. I nomi scelti restano invariati. Etichette accessibili anche con icone sole, stato attivo percepibile senza colore, nome completo accessibile anche se troncato. A 200% di zoom le azioni restano disponibili. Il cambio periodico delle metriche non deve essere annunciato continuamente. Segnalare invece esito di salvataggio, rimozione e cambio dei risultati.
