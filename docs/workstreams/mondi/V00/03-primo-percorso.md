# 03 · Da /worlds al primo Mondo persistente

[Indice](README.md) · [Decisioni di prodotto](07-decisioni.md) · [Esempi di comandi](esempi/casi.json)

## 1. Scenario di riferimento

Una persona apre Mondi senza dati, osserva lo spazio disponibile, apre e richiude la chat, crea “Inglese”, entra nel Mondo, ricarica, torna alla panoramica, rinomina e infine lo elimina. Il risultato deve dipendere dal backend e dall'account. Il percorso deve poter essere ripetuto con il servizio AI disattivato. In V01 l'interno è volutamente vuoto e identificabile. La gestione di più pagine arriva in V02.

### Dal punto di vista della persona

| Momento | Comportamento richiesto | Stato anomalo da progettare |
|---|---|---|
| Apertura | Leggere i Mondi autorizzati una volta per base pertinente | Finché la risposta è in attesa, nessuna deduzione sul primo accesso |
| Nessun Mondo | Mostrare un ingresso di creazione raggiungibile da tastiera | Distinguere archivio vuoto, ricerca senza risultati e servizio non disponibile |
| Creazione | Salvare il minimo approvato. Mostrare errore accanto al campo senza cancellare il testo | Doppio click, interruzione, nome vuoto dopo normalizzazione |
| Conferma | Ricevere ID e revisione. Passare alla destinazione concordata solo se il contesto è ancora attivo | Risposta dopo cambio account o navigazione, esito ambiguo |
| Apertura diretta | Ricaricare da ID mediante risoluzione autorizzata anche senza elenco precedente | Nome cambiato, link vecchio, assenza di accesso, timeout |
| Rinomina | Riflettere il dato salvato nella panoramica e nel titolo del dettaglio | La seconda scheda conserva la bozza se la base è cambiata |
| Eliminazione | Indicare ciò che scompare e ciò che resta. Richiedere conferma riferita all'impatto attuale | Annullamento, nuovo legame, conferma scaduta, vecchio link |
| Ritorno | Mantenere filtro e posizione quando possibile. Se manca il precedente elemento attivo, spostare il focus in modo prevedibile | Ultimo elemento della pagina, ultimo risultato del filtro o ultimo Mondo |

## 2. Risoluzione degli URL e convivenza

L'attuale [route figlia](../../../../apps/web/src/routes/_app.worlds.$worldId.tsx) usa un insieme chiuso di fixture. Il token è un dato non fidato. La proposta mantiene la sintassi /worlds/$worldId e distingue gli identificativi dimostrativi da quelli assegnati dal backend mediante insiemi disgiunti.

1. Validare il formato e il limite di lunghezza prima di interrogare il backend. Riservare esplicitamente le identità storiche finché esistono link Home che le usano.
2. Un riferimento storico segue solo il percorso dimostrativo consentito. Nessuna scrittura personale viene indirizzata a una fixture. Il catalogo dell'account esclude gli esempi. Un nome utente come “Music” non influenza il ramo scelto.
3. Un riferimento reale passa dal risolutore autorizzato anche se lo si è già visto nella griglia. Un diniego non ripiega su un esempio con un nome simile. Un ID errato non crea implicitamente un Mondo.
4. Distinguere errore transitorio da indisponibilità definitiva senza rivelare la presenza di oggetti altrui. Evitare sia il redirect infinito sia un falso stato di prima creazione.
5. Il ritorno usa la provenienza verificabile della navigazione corrente. Se manca una destinazione interna sicura, usare /worlds. Il rettangolo d'ingresso può scadere prima della risposta.
6. Rimuovere il ramo storico solo dopo censimento dei chiamanti, scelta sul comportamento Home, aggiornamento consapevole delle prove ed evidenza su URL precedenti.

**Alternativa aperta.** Un percorso dimostrativo distinto è possibile se si accetta di migrare i chiamanti e i link. Decidere prima di assegnare gli ID reali. Il prefisso degli esempi di contratto non è un vincolo definitivo sul database.

## 3. Sequenza di creazione

```mermaid
sequenceDiagram
    actor P as Persona
    participant UI as Editor Mondi
    participant A as Applicazione
    participant DB as PostgreSQL
    P->>UI: Conferma la bozza
    UI->>A: Crea con operationId stabile
    A->>A: Autentica, autorizza, valida
    A->>DB: Apri transazione e riserva chiave
    alt Intento nuovo
      A->>DB: Inserisci Mondo e pagina iniziale
      A->>DB: Registra riferimento di esito e commit
    else Ritento identico
      DB-->>A: Recupera riferimento del primo esito
    else Chiave già usata per contenuto diverso
      A-->>UI: Conflitto senza nuova scrittura
    end
    opt Operazione confermata e ancora accessibile
      A-->>UI: Identità, revisione e riferimento alla pagina
      UI->>A: Rileggi dettaglio autorizzato
      A-->>UI: Stato corrente
      UI-->>P: Mostra il Mondo se ancora selezionato
    end
```

La chiave nasce quando si conferma un'intenzione completa. Disabilitare il pulsante durante l'invio aiuta l'utente ma non garantisce l'unicità. Se il salvataggio riesce e la lettura seguente fallisce, riprovare la lettura. Non ricreare il Mondo. Se la persona è già altrove, riconciliare il catalogo autorizzato senza forzare la navigazione.

## 4. Operazioni logiche di V01

| Dettaglio | Raccordo | Ingresso e controlli | Risposta minima e ripresa |
|---|---|---|---|
| W01 · Elencare | M-C01 | Contesto autenticato, filtro e ordinamento ammessi, cursore opaco associato alla query | Proiezioni autorizzate e cursore successivo. Su cursore non valido ripartire conservando il filtro |
| W02 · Aprire | M-C01 | worldId e, da V02, pageId facoltativo verificato come appartenente al Mondo | Identità, revisione, pagina iniziale e capacità disponibili. Un pannello non necessario può fallire isolatamente |
| W03 · Creare | M-C02 e M-C04 | Bozza minima validata, operationId e versione del formato. Attore derivato dalla sessione | ID veri, base pubblicata, riferimento di esito. Durante un ritento distinguere creazione precedente e stato attuale |
| W04 · Rinominare | M-C04 | worldId, expectedRevision, nome proposto e operationId | Revisione successiva o invariato. Se la base è vecchia, rileggere prima di proporre il confronto |
| W05 · Calcolare impatto | M-C06 | Destinazione ammessa, base e dipendenze verificate dal server | Riepilogo filtrato e riferimento opaco, vincolato a operazione, attore, oggetto e validità |
| W06 · Rimuovere | M-C06 | worldId, expectedRevision, riferimento all'impatto e operationId | Esito riconciliabile. Se il perimetro cambia, nuova anteprima e nuova scelta |

Le firme logiche evitano di inventare un endpoint per ogni riga. L'LLD V01 fisserà rotte, DTO, errori pubblici, normalizzazione, limiti, durata delle ricevute e mapping con il runtime esistente. W03 non espone un secondo comando pubblico per la pagina tecnica.

## 5. Forma del comando e limiti della verifica

Lo [schema dimostrativo](esempi/comando.schema.json) copre W03, W04 e W06 con proprietà chiuse e campi obbligatori diversi. I [vettori](esempi/casi.json) distinguono una forma accettabile da un effetto autorizzato. Gli ID sono simbolici. Le stringhe di tipo e la sintassi sono proposte locali alla verifica.

- L'esempio W03 usa il solo nome per provare il minimo. Se P01 richiede una descrizione obbligatoria, modificare schema, modulo e prove insieme prima dell'implementazione.
- L'esempio W06 contiene un riferimento opaco. Il server ricalcola l'impatto e verifica che la conferma sia valida. Il client non imposta un flag di autorizzazione, il soggetto proprietario o il numero di dipendenze.
- La validazione strutturale non verifica esistenza, accesso, revisione corrente, scadenza, equivalenza semantica o riuso della chiave. Un payload valido può quindi richiedere conflitto, negazione o recupero.

## 6. Elenco, griglia e Universo

Condividere identità, query e selezione. Una variazione di vista non crea copie dell'elenco. Il grafo esprime inizialmente la relazione tra la persona e i suoi Mondi. Un nodo “aggiungi” è un comando e non un oggetto salvato. Una linea fra due Mondi richiederà una relazione attestata, con una spiegazione accessibile e permessi su entrambi i lati.

Con risultati paginati il grafo deve indicare se mostra solo un insieme parziale. Valutare una proiezione leggera di soli nodi se le dimensioni lo giustificano. Nessuna richiesta a tutti gli strumenti di ogni Mondo per disegnare la prima schermata. Scegliere l'ordinamento stabile con chiave di parità e cursore coerente. Dopo una rinomina che cambia l'ordine, invalidare le finestre interessate ed evitare doppioni per ID.

In presenza di molte entità misurare fluidità, comprensibilità delle etichette e gestione da tastiera. Il passaggio alla vista semplice mantiene selezione e filtro. Le metriche dinamiche appartengono alle fonti disponibili, con unità e periodo. Nessun esempio statico diventa una statistica personale.

## 7. Dimostrazione che chiude il verticale

Partire con account A privo di Mondi e aprire il catalogo. Creare due Mondi distinti, aggiornare il secondo, ricaricare il primo in una sessione nuova e aprirlo direttamente. Simulare una conferma persa e mostrare che resta una sola creazione. Aprire con B un link di A senza rivelare titolo o dettagli. Tornare ad A, annullare una rimozione, poi confermarla e ricaricare il vecchio URL. Chiudere con il ritorno al catalogo vuoto e una verifica del percorso Home preesistente. Conservare prove senza dati personali reali.
