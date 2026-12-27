# 50B · Compatibilità del codice di Dante con le tecnologie del 50A

[Indice generale](../README.md) · [50A · Sorgenti e licenze](../50a-repository-review/README.md) · [50 · Specializzazione](../50-specialization-techniques/README.md)

**Decisione consigliata al 27 dicembre 2026. Proseguire con le cinque tappe del 44.** Non emerge una nuova dipendenza necessaria per completare il perimetro corrente. Il solo componente delle 23 repository da mantenere come dipendenza applicativa già confermata in questo studio è OR-Tools. Non propongo una nuova tappa di sviluppo, una migrazione preventiva o l'apertura simultanea di esperimenti.

La condizione per riaprire una scelta è un miglioramento apprezzabile negli incarichi che Dante deve portare a termine, oppure la rimozione di un limite concreto di costo, affidabilità o tempo. I requisiti già concordati restano da soddisfare anche se nessuna libreria esterna risulta utile. Il [registro 44](https://github.com/MattiaRubino/dante/blob/1b1e0bd2db8647c0433bb113065afaf04e9a7d10/docs/workstreams/44-implementation-plan/registro.md#L25-L54) rimane l'unico stato del lavoro.

## 1. Cosa conta per chi sta scrivendo il codice adesso

| Quando | Evidenza | Indicazione |
|---|---|---|
| Adesso, blocco A | [C06-03](https://github.com/MattiaRubino/dante/blob/1b1e0bd2db8647c0433bb113065afaf04e9a7d10/docs/workstreams/44-implementation-plan/registro.md#L119) riparte dalle parafrasi e dalle destinazioni non qualificate. Una sonda italiana ha evidenziato la perdita del segnale interrogativo nella proiezione | Localizzare il primo passaggio che perde il significato. Non far accettare al validatore un'interpretazione sbagliata per aumentare la copertura |
| Quando si estende H09 | La memoria ricostruisce le dichiarazioni dalla fonte. La chat le ha già riconosciute nel proprio percorso | Conservare la verifica del proprietario. Non sostituire una funzione locale condivisa con una doppia chiamata al modello |
| Quando si interviene su H10 | Il riordinatore è facoltativo e il chiamante Home non lo fornisce. Il calcolo si inserirebbe in un percorso che può avere un blocco condiviso | Evitare inferenze lente dentro l'ammissione in transazione. Prima distinguere fonte assente, fonte classificata male e fonte tagliata |
| Al prossimo cambio di modello, tariffa o istruzioni | La ricostruzione delle ricevute precedenti dipende da riferimenti storici. Anche le istruzioni contribuiscono all'identità della rotta | Verificare che un vecchio tentativo rimanga riconciliabile alle condizioni precedenti, anche dopo il ritiro della rotta |
| Prima di aggiungere invii allo stesso turno | Il mandato di interpretazione è singolo. Il dialogo può autorizzare una revisione. PostgreSQL ammette solo ordinali 1 e 2 | Scegliere fra modelli e concatenare modelli sono modifiche diverse. Rivedere il contratto solo se si dimostra indispensabile una nuova sequenza |

Il [caso reale registrato nel 44](https://github.com/MattiaRubino/dante/blob/1b1e0bd2db8647c0433bb113065afaf04e9a7d10/docs/workstreams/44-implementation-plan/registro.md#L96-L117) è il motivo principale per evitare di partire dal fine-tuning. L'informazione distintiva c'era nella richiesta dell'utente ed era stata persa prima che il modello la ricevesse. Il controllo finale aveva correttamente bloccato la proposta. Le sonde riportate dopo la modifica sono circoscritte a quel caso.

## 2. Costo del cambio di scelta

Le classi stimano quante responsabilità occorre riaprire. Non sono stime di giornate o garanzie di compatibilità.

| Cambio ipotetico | Impatto previsto | Persistenza e ritorno alla versione precedente |
|---|---|---|
| Provare un altro trainer sullo stesso incarico sintetico | Basso per l'applicazione. Possibile costo alto nel laboratorio | Nessuna tabella di Home richiesta. Eliminare l'artefatto sperimentale è sufficiente finché resta fuori servizio |
| Cambiare istruzione o modello su una rotta già supportata | Medio. Prompt, formato, identità, abilitazione, stima e qualificazione | Nessuna necessità automatica di migrazione. Conservare il profilo storico per le ricevute e ripristinare solo configurazioni ancora ammesse |
| Riordinare pochi candidati autorizzati | Basso offline, medio nel servizio per concorrenza e scadenza | Nessun indice persistente obbligatorio. Mantenere l'ordine di base come confronto e ripiego quando le prove restano valide |
| Aggiungere una ricerca semantica persistente | Alto. Acquisizione, indici, autorizzazioni, ricostruzione e ritiro | Se si memorizzano vettori in PostgreSQL, progettare schema e migrazione. Un archivio esterno sposta il problema di coerenza e cancellazione |
| Aggiungere il primo modello locale a Home | Medio-alto. Trasporto, destinazione, risorse, prova di costo, arresto, qualificazione | Il solo cambio del destinatario non esige un terzo ordinale. Verificare se il formato dei consumi e le evidenze attuali bastano |
| Mandare tre invocazioni registrate nello stesso turno | Alto. Regia, autorizzazione, prenotazione, ripresa e test di errore | Incompatibile con gli ordinali correnti. Serve rivedere il modello dei passi e la persistenza prima di abilitarlo |
| Incorporare informazioni personali nei pesi | Alto e difficile da invertire | Rettifica e ritiro diventano problemi di gestione degli artefatti. Scelta esclusa dal percorso proposto |

## 3. Collocazione nel lavoro già programmato

Le [cinque tappe esistenti](https://github.com/MattiaRubino/dante/blob/1b1e0bd2db8647c0433bb113065afaf04e9a7d10/docs/workstreams/44-implementation-plan/chiusura-ai-conoscenza.md#L74-L86) restano valide. Le indicazioni seguenti si applicano quando il codice relativo è già oggetto di modifica. Non sono nuove righe da aggiungere al registro.

1. **Chat, profilo e autorizzazioni.** Separare riconoscimento linguistico, ammissione e scrittura. Conservare divieti, correzioni, indipendenza della memoria dalla chat ed esiti a destinazione non disponibile.
2. **Agenda, sessioni e letture.** Le domande sui progressi usano i dati e i criteri del dominio. Una ricerca semantica può contribuire all'identificazione di un riferimento, senza sostituire la verifica dei conteggi. Per il recupero distinguere disponibilità e ordinamento.
3. **Fonti, apprendimento e proposte.** Conservare l'origine delle prove e l'indipendenza del verificatore dei piani. Distinguere il motore già disponibile dalla sua raggiungibilità per una specifica richiesta Home.
4. **Sicurezza, esecuzione e ripristino.** Tenere visibile ogni invio, compresi eventuali tentativi aggiuntivi. Conservare i profili storici. Le quote condivise e il ripristino restano requisiti del 44 anche senza gateway esterno.
5. **Revisione e consegna.** Usare gli esiti e i limiti già riportati nel 44 per capire se rimane un difetto misurabile. Riaprire soltanto la riga pertinente della matrice. Restano validi i [rinvii di voce, documenti e produttori futuri](https://github.com/MattiaRubino/dante/blob/1b1e0bd2db8647c0433bb113065afaf04e9a7d10/docs/workstreams/44-implementation-plan/chiusura-ai-conoscenza.md#L182).

## 4. Materiale per decidere

- [50B.1 · Memoria e ricerca](01-memoria-e-ricerca.md) segue la richiesta dalla classificazione alla verifica sul dato, con esempi di omissione e di contesa.
- [50B.2 · Modelli, formati, costi e migrazioni](02-modelli-e-costi.md) mette a confronto i contratti generali con il percorso Home e distingue cosa richiederebbe una modifica del database.
- [50B.3 · Matrice delle 23 repository e criteri di verifica](03-scelte-e-verifica.md) stabilisce quali alternative riaprire, cosa misurare e quando interrompere il confronto.
- [Riferimenti al candidato](04-fonti.csv) elenca i file del progetto citati, gli intervalli di righe e le relative revisioni Git.

## 5. Nota per Codex

> Prosegui dal punto attivo del 44. Il 50B non chiede nuove integrazioni. Per C06-03 distingui errore di riconoscimento, perdita di significato nella vista mascherata, risposta errata e destinazione non qualificata. Mantieni i controlli indipendenti di memoria e dominio. Quando tocchi H10 evita di inserire elaborazioni lente nel tratto di ammissione sotto blocco condiviso. Quando modifichi una rotta o tariffa verifica la rilettura di un tentativo della versione precedente e il trattamento delle ricevute tardive. Nessun aumento preventivo di invocazioni, nuove tabelle o dipendenze. Se emerge un limite concreto, documenta il caso nel 44 prima di proporre la tecnologia.

Questa nota è facoltativa. Nessuna modifica urgente al mandato in corso.

## 6. Perimetro e riproducibilità

Valutazione statica del candidato [codex/phase-2-ai a 1b1e0bd2db](https://github.com/MattiaRubino/dante/tree/1b1e0bd2db8647c0433bb113065afaf04e9a7d10) rispetto allo [studio 50A a 4d6e1b6024](https://github.com/MattiaRubino/dante/tree/4d6e1b60243d53603d87f1cd3ce34527d278761b/50a-repository-review). Il riferimento [main a 950384e7c8](https://github.com/MattiaRubino/dante/tree/950384e7c899c0054c5eb50641e62151610f2fac) è distinto. Le conclusioni sul candidato non sono affermazioni sul ramo integrato o sulla produzione.

La ricerca dei punti di chiamata ha coperto 146 file Python di Chat, Memory e Intelligence, escludendo gli inizializzatori di pacchetto. La lettura di dettaglio è mirata ai percorsi citati, ai relativi contratti, mapping, migrazioni, specifiche e prove esistenti. Non è una certificazione dell'intero prodotto, di altri rami o di codice non pubblicato. Una prova esistente indica cosa controllare. Gli esiti attribuiti al 44 sono quelli già registrati dagli autori. Questo studio non ha eseguito prove applicative, sonde a pagamento o installazioni. Il backend e il registro sono invariati.
