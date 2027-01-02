# Contratti candidati · V01

[Indice](README.md) · [Operazioni logiche di V00](../V00/03-primo-percorso.md) · [Schema delle richieste](richieste.schema.json) · [Esempi](casi.json)

## Trasporto

Proposta sotto `/api/v1/worlds`, corpo JSON UTF-8. Convenzioni di [Access/Auth](../../../architecture/access-auth-m5-persistence-api-contract.md), sessione corrente, CSRF sui POST inclusa la ricerca, nessun token nel percorso. Risposte private con `Cache-Control: no-store`, identificativo di richiesta e problemi RFC 9457. Nessun testo di ricerca, titolo, dati della chat, payload o riferimento di conferma nei log. Soggetto e proprietario si ricavano dal contesto server. Le richieste sono a campi chiusi. I corpi POST includono `version: 1`. I nomi delle operazioni OpenAPI sono distinti da operationId, la chiave di una singola intenzione.

| ID e nome proposto | Metodo e percorso relativo | Corpo dopo la versione | Risposta positiva |
|---|---|---|---|
| W01 listWorlds | POST /search | collection, query, order, limit, cursor opzionale | 200 con items, total, nextCursor nullable |
| W02 getWorld | GET /{worldId} | Nessun corpo. Versione nel percorso API | 200 con world, firstPageId, capabilities |
| W03 createWorld | POST / | operationId, name, icon e color opzionali | 201 con ricevuta, worldId, revision e firstPageId |
| W04 updateWorld | POST /{worldId}/update | operationId, expectedRevision, changes con almeno un campo | 200 con ricevuta, worldId, revision ed esito updated o unchanged |
| W05 previewWorldRemoval | POST /{worldId}/removal-preview | operationId dell'intenzione di eliminare, expectedRevision | 200 con previewRef, expiresAt, revision, impatto autorizzato e politica applicabile |
| W06 removeWorld | POST /{worldId}/remove | stesso operationId di W05, expectedRevision, previewRef | 200 con ricevuta minima ed esito removed |
| W07 setWorldFavorite | POST /{worldId}/favorite | operationId, expectedPreferenceRevision, favorite booleano | 200 con ricevuta, favorite e preferenceRevision |
| W08 recordWorldOpen | POST /{worldId}/open | operationId | 200 con ricevuta e lastOpenedAt UTC |

W07 e W08 estendono W01 per le azioni confermate della barra. Il GET non registra accessi. La preview W05 non occupa la chiave della ricevuta W06. La versione del corpo è applicabile ai POST. Lo schema allegato usa una busta di verifica con op, worldId se nel percorso e body se presente. Non inviare l'intera busta al server. Tradurre il contratto nell'OpenAPI del backend prima di generare i tipi.

## Letture

**W01.** collection vale all, favorites o recent. query vuota accetta tutti i nomi. Ricerca letterale per sottostringa su chiave normalizzata NFC e casefold coerente lato server. Trattare % e _ come caratteri letterali. Proposta di ordine initial per creazione crescente, latest per creazione decrescente, name per chiave di ricerca crescente, recent per ultima apertura decrescente con null in coda. ID come ultimo criterio stabile nella stessa direzione. La raccolta recent esclude i null e forza recent. Non dedurre date dall'ID.

Richiedere 24 elementi come prima pagina, limite proposto da 1 a 60. I gruppi da sei sono un ritaglio visivo. Il cursore opaco è legato ad ambito, raccolta, ricerca, ordinamento, ultimo valore e ID, versione della finestra e scadenza proposta di dieci minuti. Non esporre nomi nel token. Verificare su ogni pagina l'accesso e la validità della finestra. Per V01 si propone una generazione del catalogo per proprietario aggiornata atomicamente con W03, cambi effettivi W04, W06, W07 e W08. Bloccare la riga della generazione in ordine comune, dopo le risorse della mutazione. Leggere generazione, totale e righe dallo stesso snapshot. Rifiutare cursori della generazione precedente e riprendere dalla prima pagina. Misurare il costo delle aperture frequenti prima di separare generazioni per raccolta.

**Proiezione.** Ogni elemento restituisce worldId canonico UUIDv7, name, icon, color, revision, favorite, preferenceRevision, lastOpenedAt nullable e createdAt UTC. Le revisioni sono interi positivi esatti lato client. Niente conteggi di oggetti altrui o statistiche simulate. total è il numero autorizzato dopo i filtri. nextCursor nullo termina la sequenza. Non estendere il risultato con una richiesta di dettaglio per ciascun Mondo.

**W02.** Autorizzare l'ID anche se presente in memoria. firstPageId appartiene allo stesso Mondo. capabilities è una lista chiusa di azioni riconosciute dal client, ad esempio update, remove, favorite. Ignorare azioni future sconosciute. Un simbolo sconosciuto in lettura usa l'icona di ripiego, una modifica del solo nome non lo sostituisce. Un payload privo di identità valida non raggiunge la cache.

## Salvataggi

- **W03.** Trim, normalizzazione NFC, da 1 a 60 punti di codice dopo normalizzazione, niente controlli C0/C1 o separatori U+2028 e U+2029, nome su una riga. Verificare lato client e server anche input composto e incolla. Il limite HTML del mockup usa unità UTF-16, da adeguare per la parità. Nomi uguali ammessi. Default compass e #ff9557 come nel prototipo. Generare in applicazione identità UUIDv7 del Mondo e della prima pagina. Creare le righe insieme a revisione 1.
- **W04.** Aggiornamento parziale dei soli campi presenti. Vietare null, proprietà non consentite e sostituzione di pagine. Inviare solo le differenze dalla base. Se la revisione è superata dare conflitto anche quando il risultato proposto coincide. Se è corrente e l'effetto è identico, confermare senza incrementare. Altrimenti incrementare di uno.
- **W05.** Calcolare con autorizzazione corrente il numero di pagine e componenti coinvolti e l'eventuale presenza di legami. Distinguere cosa viene rimosso e quali fonti restano. Non lasciare dedurre dati protetti dai conteggi. Un impatto non calcolabile blocca la conferma. Collegare il riferimento ad attore, ambito, bersaglio, chiave, revisione, politica e impronta delle dipendenze per cinque minuti proposti. La ripetizione identica durante la validità restituisce lo stesso riferimento se l'impatto è ancora attuale.
- **W06.** Ripetere i controlli in transazione. Ricevuta già confermata prima del controllo di scadenza. Senza ricevuta, anteprima scaduta, politica cambiata o nuove dipendenze impongono nuova anteprima, nuova chiave e nuova conferma. Annulla non invia W06. La cancellazione del Mondo è definitiva e senza cestino. Il client non può estendere la conferma agli originali o alle occorrenze Timeline. Vedere [perimetro ed esiti](eliminazione.md).
- **W07.** Impostare un booleano esplicito, mai invertire alla cieca. Controllare la revisione della sola preferenza. Lasciarla invariata a parità di valore, incrementarla con un cambiamento effettivo. Il titolo non cambia revisione.
- **W08.** Timestamp assegnato dal server durante la prima registrazione confermata. Evitare regressione temporale sotto concorrenza. Un ritento non riporta in testa un elemento superato da aperture successive. Nessun collegamento a sessioni Timeline.

## Ricevute e recupero

Per W03, W04, W06–W08 proporre operationId tecnico UUIDv4 generato una volta alla conferma o, per W06, prima di W05. Chiave unica nell'ambito dell'attore e del titolare. Impronta canonica su operazione, bersaglio, base, valori normalizzati e decisioni rilevanti, inclusa previewRef per la conferma. Applicare i default prima del confronto. L'ordine delle proprietà JSON è irrilevante. Non includere request ID, cursor UI o tempo del ritento.

Ricevuta minima con operationId, outcome e revisioni o riferimenti previsti dalla tabella. Una ripetizione autorizzata già completata risponde 200 con replayed vero e i riferimenti originari ancora consentiti. Una lettura separata restituisce lo stato attuale. Se il Mondo è stato rimosso nel frattempo, non ricrearlo né restituire vecchi dati. Il solo esito di rimozione è leggibile se l'attore è ancora autorizzato alla ricevuta.

Proposta tecnica da confrontare con i limiti del dominio privacy, 24 ore per il ritento della stessa intenzione e 30 giorni per conservare un marcatore minimo di deduplicazione. Dopo la finestra utile restituire un esito di ritento scaduto finché il marcatore esiste. Oltre la conservazione non esiste garanzia di deduplicazione. Vietare replay automatici ritardati. Dopo perdita dello stato locale aggiornare la raccolta prima di una nuova conferma. Per una ripresa garantita dopo chiusura del browser servirà un protocollo di recupero ulteriore, da qualificare prima di prometterla.

| Esito | Azione client |
|---|---|
| 400 formato o 422 campo | Mostrare il campo coinvolto senza riflettere il dato privato. Mantenere la bozza |
| 401 sessione o 403 protezione richiesta | Applicare il percorso di sessione della shell. Niente replay con account diverso |
| 404 assente o non accessibile | Stessa risposta priva di titolo. Rimuovere proiezioni obsolete e offrire il ritorno |
| 409 revision_conflict o preference_conflict | Rileggere la sola base pertinente, preservare la bozza nello stesso contesto |
| 409 operation_mismatch | Fermare il ritento, nessuna generazione automatica di una nuova chiave |
| 409 impact_changed o 410 preview_expired | Rinnovare W05 e ottenere un nuovo consenso |
| 409 cursor_stale o 410 retry_expired | Ripartire dalla prima pagina per il cursore. Per una scrittura riconciliare prima di una nuova intenzione |
| 429 o indisponibilità | Rispettare il tempo di ripresa del servizio. Riprova visibile |
| Timeout o disconnessione dopo invio | Stato incerto. Ripetere solo il comando congelato con la stessa chiave. Se la risposta di salvataggio era già nota, ripetere soltanto la lettura |
