# 12 · Informazioni personali nei Mondi

**Stato** — Fase 1, prima proposta tecnica per M-C07 e M-C08. Le scelte di prodotto restano aperte. Le regole relative alla conoscenza personale sono state confrontate con il candidato AI identificato nelle [fonti](../11/fonti.json). Questo lavoro non estende da solo il piano operativo 44.

## 1. Decisioni da discutere per prime

| Operazione | Effetto consigliato | Conseguenza per chi usa Dante |
|---|---|---|
| Aggiungo Peso per la prima volta | Una fonte distinta, con soggetto e unità dichiarati | Inserisco la misura nel Mondo |
| Mostro Peso in Corsa | Un riferimento alla stessa serie | La correzione è visibile ovunque sia ammessa |
| Creo un'altra serie Peso | Identità nuova anche se il nome coincide | Si parte senza storico. Scelta esplicita nella configurazione |
| Rimuovo l'ultima vista | Resta la fonte autorizzata, senza vista attiva | Da Aggiungi → Dati esistenti posso ricollegarla anche al primo Mondo nuovo |
| Cancello le misure | Operazione distinta nel dominio competente | Prima di confermare vedo periodo, portata e dipendenze visibili |
| Revoco il collegamento | Interrompo gli usi coperti dal permesso | Non devo vedere valori, suggerimenti o titoli riservati in una vecchia anteprima |

**M-D01.** Raccomando una sola fonte per serie intenzionalmente condivisa. La duplicazione automatica dello storico evita l'effetto visibile di una rettifica su più Mondi, ma crea versioni discordanti e conteggi ambigui. Per separare due periodi basta un filtro. Per seguire due persone servono soggetti e autorizzazioni diversi.

**M-D02.** Raccomando il recupero dal selettore interno dei Mondi. Una cancellazione automatica dell'ultimo riferimento farebbe dipendere la conservazione di un dato da un gesto di impaginazione. Un archivio separato aggiungerebbe una nuova superficie di gestione. Il selettore è sufficiente se è raggiungibile anche durante la creazione del primo Mondo e se permette di raggiungere la gestione della fonte.

**Caso limite.** Se la persona elimina tutti i Mondi e intende cancellare i dati senza ricrearne uno, deve poter raggiungere la gestione dal flusso di creazione, prima di salvare. Per un originale Timeline si apre il percorso nativo. Per un riferimento esterno scaduto la disponibilità dipende dal titolare. Nessuna promessa di recupero indefinito. Il periodo di conservazione rimane da definire per ogni dominio.

## 2. Percorsi di inserimento

| Canale | Cosa sa già | Cosa può chiedere | Risultato |
|---|---|---|---|
| Strumento aperto | Fonte, campo, soggetto ammesso, unità e periodo | Valore e data modificabile, eventuali campi necessari | Registrazione presso la fonte |
| Attività o evento collegato | Occorrenza concreta, assegnazione ed eventuale contenuto | Solo ciò che è pertinente a questa esecuzione | Contributo al titolare corretto, con riferimento all'occorrenza |
| Chat | Selezione fissata e informazioni consentite | Ambiguità su persona, data, unità o intenzione | Proposta con la stessa semantica del percorso manuale |
| Dispositivo futuro | Identità dell'integrazione e riferimento nativo | Permesso, mappatura dei campi, riconciliazione se incerta | Ingresso previsto dal contratto, disabilitato finché manca un adattatore qualificato |

Non serve un quarto pannello di inserimento. La chat non è necessaria per creare una serie, registrare, correggere o scollegare dati. Il collegamento di un Mondo a un evento, da solo, non aggiunge un modulo. Occorre un contributo compatibile con quell'occorrenza.

### Tre gesti da tenere distinti

1. **Aggiungi** genera un nuovo fatto. Due semine uguali nello stesso giorno possono essere entrambe vere.
2. **Correggi** prende di mira un fatto specifico e la versione che la persona ha visto. Le rettifiche mantengono l'identità di origine.
3. **Mostra anche qui** aggiunge una vista. Non chiama il comando di registrazione.

Se nella chat scrivo “erano 6,5”, Dante deve identificare con certezza la corsa da modificare. Se ce ne sono due, mostra solo le candidate autorizzate e aspetta una scelta. Se mancano i permessi, nessuna proposta deve rivelare la corsa nascosta.

## 3. Modello logico e responsabilità

| Concetto | Identità e versione | Responsabilità |
|---|---|---|
| Definizione del campo | Riferimento e versione semantica | Tipo, dimensione, unità ammesse, precisione, cardinalità, regole di mancanza, operazioni lecite |
| Fonte | Titolare e riferimento stabile entro il suo ambito | Soggetto, autorizzazioni, inventario ammesso, conservazione |
| Fatto | ownerKind + nativeRef entro l'ambito attestato | Valore, istante o giorno, stato ed eventuale riferimento all'esecuzione |
| Versione letta | materialRef + ownerRevision | Concordanza con l'originale e base della rettifica |
| Provenienza | rootRef, eventuale episodeRef e origini del calcolo | Distinzione tra copia, contributo indipendente e possibile stesso episodio |
| Comando | requestRef associato all'operazione presso il titolare | Ripetizione controllata della stessa intenzione |
| Consegna | deliveryRef | Riconoscimento delle riconsegne, senza determinare l'identità di un fatto |
| Vista | viewId e configurazione | Filtri, grafica e accesso contestuale |

Un nome non identifica una serie. Un valore non identifica un episodio. Un collegamento a una pagina non autorizza automaticamente un uso nella memoria personale. Il soggetto della misura può differire dalla persona autenticata. Il server ricava l'attore dal contesto verificato e risolve i riferimenti nel perimetro ammesso.

### Significato dei dati prima del tipo grafico

| Dato | Forma minima | Operazione utile | Errore da prevenire |
|---|---|---|---|
| Peso | Misura puntuale con dimensione massa | Ultimo valore per istante, andamento | Sommare il peso dei giorni |
| Semine | Episodi o incrementi distinti | Conteggio o quantità riferita | Eliminare due azioni uguali |
| Entrate | Movimento in valuta con verso | Totale per valuta e periodo | Sommare valute diverse o scambiare un saldo per un'entrata |
| Corsa | Distanza legata alla sessione attestata | Totale di contributi distinti | Sommare programma ed effettivo |
| Pranzo | Piano versionato, righe e varianti, evidenza separata | Confrontare previsto e consumato | Interpretare la quantità prevista come già consumata |
| Studio | Tempo registrato e posizione nel percorso | Durata, tappe ed avanzamento separati | Inferire il completamento dalle sole ore |
| Diario | Testo riferito a un giorno o episodio | Consultazione e ricerca autorizzata | Trattare una nota come misura verificata |

Una data civile conserva il giorno scelto. Un istante richiede riferimento temporale non ambiguo e contesto di zona. L'ora di ricezione rimane distinta dall'ora del fatto. Nel cambio d'ora una data locale ambigua richiede offset o disambiguazione. La ricorrenza e le eccezioni appartengono a Temporal.

## 4. M-C07 · Registrare

L'esempio seguente è una proposta logica per una misura locale. Non esiste una rotta HTTP implicita. I valori sono sintetici.

```json
{
  "schema": "M-C07.v1",
  "operationId": "op_101",
  "sourceRef": "peso_1",
  "field": "mass",
  "definitionVersion": 1,
  "observedAt": "2026-12-30T08:10:00+01:00",
  "value": "72.4",
  "unit": "kg"
}
```

1. Risolvere la fonte e l'azione consentita prima di rivelare metadati. Verificare nuovamente il permesso prima di restituire una ricevuta.
2. Validare struttura, definizione pubblicata, soggetto, dimensione, precisione ed eventuale esecuzione. Rifiutare i campi estranei. Una versione sconosciuta richiede aggiornamento del modulo.
3. Associare operationId al requestRef del titolare. Delimitare la chiave per soggetto autorizzato, attore, titolare e ambito. Confrontare il contenuto canonico, inclusi operazione e destinazione.
4. Presso il proprietario salvare fatto, revisione iniziale e ricevuta in una transazione. Vincolo univoco sulla chiave nell'ambito. Due tentativi simultanei devono convergere sullo stesso esito.
5. Le viste rileggono il dato attuale dalla fonte. Se una consegna fallisce dopo il commit, riconciliare il comando esistente. Non generare un secondo fatto per riparare la vista.

**Vincolo di cardinalità.** Se l'esecuzione ammette una sola risposta per campo, il titolare applica anche un vincolo sulla coppia esecuzione e campo entro la fonte. La seconda richiesta con chiave diversa deve proporre una rettifica. Per un diario di episodi questa restrizione sarebbe errata.

## 5. M-C08 · Correggere

```json
{
  "schema": "M-C08.v2-proposta",
  "operationId": "op_102",
  "sourceRef": "peso_1",
  "nativeRef": "misura_85",
  "field": "mass",
  "definitionVersion": 1,
  "expectedRevision": 1,
  "value": "72.1",
  "unit": "kg"
}
```

Nello Studio 10 il riferimento run_b puntava direttamente a un'esecuzione dimostrativa. Per una serie generica servono la fonte e il fatto specifico. L'esempio separa i due riferimenti per evitare di aggiornare per errore l'ultima misura quando nel frattempo ne è arrivata un'altra. Il passaggio da v1 è ammesso solo se la mappatura è univoca.

Prima di confrontare expectedRevision riconoscere un eventuale ritento già riuscito, sempre nel perimetro autorizzato. Altrimenti usare una scrittura condizionata alla revisione corrente del fatto. Se la revisione è superata non sostituire i valori correnti. Una risposta tardiva può confermare la vecchia operazione ma non sovrascrive sul client una revisione più recente. Nessun aggiornamento della posizione o del colore della vista deve entrare nella revisione del fatto.

| Esito | Risultato per il titolare | Recupero nell'interfaccia |
|---|---|---|
| Confermato | Nuova revisione del fatto scelto | Rilettura autorizzata, evidenza dell'aggiornamento |
| Ripetuto | Nessuna seconda mutazione | Recuperare lo stato corrente separatamente dalla ricevuta originale |
| Invariato | Stesso valore canonico senza altro cambiamento | Uscire dalla modifica senza sommare una registrazione |
| Chiave in conflitto | Stessa chiave con effetto richiesto diverso | Rivedere l'intento prima di crearne un altro |
| Dato cambiato | Revisione superata | Confrontare valore proposto e valore corrente se accessibile |
| Non valido | Nessuna modifica | Tenere il testo locale correggibile e indicare il campo |
| Non accessibile | Nessuna esposizione di dettagli riservati | Rimuovere dalla superficie i dati non più permessi |
| Esito incerto | Il chiamante non conosce l'esito | Ricercare la ricevuta o riprovare la stessa chiave, entro la finestra garantita |

Superata la durata garantita della ricevuta, l'assenza di un esito non prova che il comando sia fallito. Interrompere i ritenti alla cieca e richiedere riconciliazione. Durata, limite di ritenti e recupero dopo riavvio vanno qualificati con ogni titolare.

## 6. Interfaccia e aggiornamento delle analisi

- In italiano “72,” resta testo in modifica. Alla conferma “72,10” può diventare “72.1” se la definizione lo ammette. Rifiutare le rappresentazioni ambigue, i valori non finiti e gli arrotondamenti distruttivi. Evitare i numeri binari in virgola mobile per contabilità e misure decimali esatte.
- Senza rilevazione mostrare assenza. Zero richiede un valore esplicito. Un pasto saltato e un pasto ancora da registrare hanno due stati diversi.
- Mantenere l'operazione collegata alla vista originale quando cambia la pagina. La risposta di una pagina precedente non deve cambiare il focus. La revoca prevale sul recupero del testo.
- La rettifica invalida gli aggregati dipendenti dalla versione precedente. Se cambia il giorno coinvolge sia l'intervallo precedente sia il nuovo. Per le letture incrementali seguire la copertura attestata dal titolare e rileggere in caso di salto.
- Un contributo presente due volte con la stessa identità e revisione pesa una volta. Con revisioni discordanti richiedere lo stato corrente. Una corrispondenza tra due produttori vale per le revisioni verificate. Dopo una rettifica riesaminarla.
- Separare uso operativo, analisi, sintesi AI e apprendimento. Un produttore che supporta soltanto la lettura locale può comunque alimentare una vista ammessa. Non inoltrare automaticamente il contenuto dell'intera lavagna.

## 7. Collaudo richiesto prima dell'integrazione

Questi sono casi di accettazione proposti. Non sono coperti integralmente dalle simulazioni dello Studio 11.

| ID | Preparazione e azione | Risultato osservabile |
|---|---|---|
| I01 | Due semine identiche con chiavi distinte, più ritento della seconda | Due episodi |
| I02 | Due richieste simultanee per un singolo campo dello stesso pasto | Un solo esito effettivo, nessuna sovrascrittura nascosta |
| I03 | Rettifica dopo inserimento di una misura successiva | Cambia la misura selezionata |
| I04 | La risposta si perde dopo il commit, poi scade il permesso | Nessun doppione e nessun dato esposto dalla ricevuta |
| I05 | Due dispositivi correggono la stessa revisione | Una modifica confermata e un conflitto visibile |
| I06 | Spostamento di un fatto fra settimane | Entrambe le settimane ricalcolate, totale complessivo coerente |
| I07 | Cambio di unità con valore non rappresentabile | Nessuna alterazione silenziosa dello storico |
| I08 | Ora locale ripetuta nel cambio d'ora | Identità temporale univoca prima dell'invio |
| I09 | La stessa sessione appare in due Mondi e arriva una possibile copia da un dispositivo | La sessione interna vale una volta. La copia resta da riconciliare |
| I10 | Rimozione dell'ultimo Mondo con una serie autorizzata | Accesso alla fonte dal flusso di creazione senza salvare un nuovo Mondo |
| I11 | Stessa persona, campo e valore attraverso chat e percorso manuale | Stesse regole applicate. Due intenzioni distinte non vengono fuse dal solo valore |
| I12 | Programma con 42 pasti, nessun consuntivo | Nessun consumo derivato dal solo piano |
| I13 | L'analisi era autorizzata, la sintesi AI è vietata | Il risultato locale ammesso resta consultabile, nessun inoltro al modello |
| I14 | Cancellazione originale mentre il grafico è aperto | Rilettura o stato indisponibile, mai recupero da una copia in chat |

## 8. Confini della proposta

Restano aperti il responsabile fisico dei nuovi tipi di fonte, l'eventuale unicità delle misure per giornata, la durata delle ricevute e le condizioni per eliminare i dati originali. I tipi strutturati richiedono contratti propri, in particolare la correzione di una sola riga di un pasto già registrato. Non è previsto un archivio universale che replichi i domini esistenti.

Raccordo con la conoscenza personale nel candidato AI verificato. Consultare in [fonti.json](../11/fonti.json) le voci k15 per K13–22, k23 per K23–26, k46 per K43–48 e decisions per l'integrazione. Questi riferimenti distinguono il lavoro già previsto in Dante dalle estensioni proposte per Mondi.
