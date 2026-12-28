# H08 · Algoritmo di composizione, ordine e budget

**Ingresso personale.** La [proiezione K48](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k48) distingue risultato interno, risposta locale e contenuto ammesso al modello. Mantenere insieme numero, unità, perimetro e incertezza decisiva. Se l’insieme non entra nel budget, limitare l’asserzione anziché separarla dalle condizioni.

[HLD](../42-high-level-design/08-contesto.md) · [Contratti](08-contratti.md) · [Continuità](08-continuita.md) · [Accettazione](08-accettazione.md)

Il risultato di questa fase è una vista utilizzabile da un destinatario preciso per un compito delimitato. Per un calcolo nativo può essere un insieme di intervalli ordinati. Per un interprete è una sequenza di messaggi con origini distinte. Per un verificatore sono le conclusioni da controllare e le prove ammesse. La specifica non richiede un modello per costruire tutte queste viste.

<a id="c08-05"></a>

## C08-05 · Sequenza applicativa

Firma proposta `compose(work_revision, part_group, stage, consumer_profile, plan_revision, access_basis, deadline) → vista valutata oppure limitazione motivata`. La vista iniziale viene costruita dopo l’ammissione del turno e prima della chiamata P2. Le parti di cui ancora non si conosce lo scopo rimangono nel compito limitato di interpretazione. Una volta risolte possono richiedere un altro piano.

1. **Verificare il perimetro.** Confermare revisione, canale, modalità, operazione pendente, destinatari e budget. Recuperare un esito esistente prima di reinterpretare un comando ripetuto. Applicare stop, revoca ed esclusioni anche se agenti o indici non sono aggiornati.
2. **Formare il nucleo obbligatorio.** Includere il turno pertinente senza separare una disposizione dalla propria condizione, i vincoli condivisi, l’origine di citazioni e dati, la domanda aperta e gli eventuali riferimenti mostrati. L’identità tecnica resta sul server. Stabilire quali obblighi devono essere leggibili dal destinatario e quali sono garantiti interamente dal dominio.
3. **Risolvere i riferimenti.** Usare prima [C08-09](08-continuita.md#c08-09). Se il referente è indeterminato, esaminare solo gli indizi ammessi utili alla disambiguazione. Evitare di caricare l’intero contenuto di più agende per capire di quale si parli.
4. **Individuare la lacuna.** Per ciascun bisogno scegliere una strategia e una fonte. In assenza di lacune rilevanti saltare ulteriori letture. Per richieste esplicite a perimetro già definito si può interrogare subito il proprietario.
5. **Acquisire e validare.** Applicare [C08-03](08-contratti.md#c08-03) e ricostruire gli insiemi di prova. Ammettere concorrenza soltanto fra letture indipendenti entro il budget comune. Unire i risultati per riferimento. Prima della conclusione verificare la coerenza attraverso fonti e revisioni.
6. **Proiettare.** Costruire dal piano la sola vista necessaria al destinatario. Valutare sensibilità derivata ed eventuali restrizioni di combinazione. Se una trasformazione perde un requisito, ripristinare la rappresentazione idonea oppure fermare la parte.
7. **Misurare e ridurre.** Eseguire C08-06 e C08-07. Verificare nuovamente tutti gli obblighi sul contenuto effettivamente serializzato. Una selezione provvisoria superata non autorizza il tentativo.
8. **Confermare le condizioni d’uso.** Valutare C08-04 per questa vista e ricontrollare le basi al confine di invio. Ottenere autorizzazione di esposizione, ammissione di risorse ed eventuale autorizzazione di uscita. Separare le registrazioni di C08-11.
9. **Ricevere e ricomporre.** Il risultato rientra tramite [C07-05](07-esecuzione.md#c07-05). Se richiede altro materiale, identificare il bisogno e ripetere soltanto i passi interessati. Per un effetto già affidato al dominio, risolvere prima l’incertezza della ricevuta.
10. **Chiudere.** Verificare la base del risultato e il destinatario finale. Liberare dati temporanei e trasmettere al proprietario solo la continuità necessaria per quanto resta aperto.

**Condizione di arresto.** Una ripetizione deve poter cambiare la conoscenza utile. Confrontare bisogno, perimetro, strategia, versione della fonte, regione o pagina già coperta e impedimento. Stessa lacuna, stessa fonte immutata e stessa copertura chiudono il tentativo. Una pagina nuova può estendere la copertura anche senza cambiare revisione. Un altro modello non crea la pagina mancante. Il limite complessivo vale anche quando ogni singolo passo sembra ragionevole.

Nel recupero distante di Home contare insieme i vincoli prioritari e le decisioni o finalità da preservare. Un semplice riferimento temporale non consuma la quota obbligatoria. Leggere un elemento oltre il limite per distinguere il caso esatto dall’eccesso. Se la parte obbligatoria non è coperta, fermarsi prima del modello. Una riduzione per budget o autorizzazione deve mantenere la lacuna anche nella prova ricostruita dal consumatore.

### Chi riceve cosa

| Destinatario | Proiezione utile | Esclusioni specifiche |
|---|---|---|
| Selettore di percorso | Capacità necessarie, tipo di prova, requisiti linguistici e tecnici, classi di trattamento e stime. | Dati personali integrali salvo bisogno autonomo verificato. Anche un classificatore esterno è un destinatario. |
| Interprete P2 | Istruzione, segmenti, limiti, modalità ed eventuali opzioni indispensabili. | Nessun mandato operativo, segreto o accesso diretto. Per H05 usare [vista H07](07-contratti.md#c07-01). |
| Ricerca, embedding, riordinamento | Domanda circoscritta, universo autorizzato, eventuali passaggi ammessi per quel motore. | Una query può rivelare informazioni personali anche senza allegati. Non inoltrarla a un altro fornitore per automatismo. |
| Servizio Temporal | Ambito autorizzato, date, durata, criterio e identificatori risolti. | Motivazioni, conversazioni e profilo generale estranei. |
| Pianificatore | Intervalli occupati, blocchi, durata, criteri, alternative praticabili e incertezza. | Titoli e dettagli personali quando basta l’indisponibilità. Mantenere separati limiti rigidi e preferenze. |
| Specialista delegato | Sottoproblema identificato, uscita attesa, limiti ereditati, fonti pertinenti e residuo di risorse assegnato. | Nessun accesso implicito agli altri rami o strumenti del coordinatore. |
| Verificatore | Conclusione proposta, prove originali necessarie, copertura e condizioni del risultato. | La sola descrizione prodotta dall’interprete non prova la propria correttezza. |
| Compositore finale | Risultati ammissibili, eventuali limiti e riscontri delle azioni. | Escludere premesse private che il destinatario non può conoscere o da cui non può ricevere inferenze. |
| Worker dell’incarico | Riferimento e revisione correnti, mandato, termine e dati freschi della singola osservazione. | Nessuna necessità automatica della chat iniziale o di una sessione remota. |

<a id="c08-06"></a>

## C08-06 · Unità indivisibili, selezione e ordine

Usare due ordinamenti separati. La **priorità di ammissione** stabilisce che cosa può entrare. L’**ordine di presentazione** conserva il significato nel formato del destinatario. L’ultimo messaggio non è automaticamente la fonte più autorevole.

| Gruppo da conservare insieme | Pericolo di una riduzione ingenua | Regola |
|---|---|---|
| Istruzione, negazione, condizione, eccezione, validità e destinatario | «Solo venerdì» diventa una regola permanente. | Nessuna perdita del qualificatore. Conservare il riferimento all’istruzione e all’ambito. |
| Lista, versione, ordine pertinente e selezione | La posizione rinvia a un’opzione diversa. | Ridurre a identità risolta e attributi necessari se l’applicazione ha già verificato la corrispondenza. |
| Correzione, campo modificato e oggetto originario | «30» diventa numero di sessioni anziché durata. | Risolvere unità e portata prima della riduzione. |
| Riga di tabella, intestazione, unità e nota | Un prezzo mensile diventa costo totale. | Preservare struttura e versione o dichiarare insufficienza. |
| Affermazione, prove e contestazioni materiali | Una sola fonte sembra unanime. | Rendere disponibile il conflitto, con provenienze separate. |
| Richiesta di strumento, risultato, riferimento ed eventuale errore | Risultato orfano o attribuito alla chiamata sbagliata. | Rispettare il protocollo. Per nuovo compito indipendente usare un risultato validato con propria provenienza, se ammesso. |
| Misura, denominatore, copertura e periodo | Due ore pianificate sembrano due ore svolte. | Aggregazione del dominio con semantica esplicita, esclusioni e lacune. |

**Procedura di selezione.** Raggruppare i frammenti con le loro dipendenze e calcolare l’insieme minimo congiunto prima di aggiungere arricchimenti. Se un frammento copre più bisogni, conteggiarlo una volta sola per rappresentazione effettiva. Se servono due versioni per spiegare una rettifica, mantenerle distinte. Una fonte duplicata in due canali conserva una sola origine materiale.

Priorità iniziale proposta, applicata dopo i filtri di ammissibilità.

1. Obblighi protetti derivati dalla politica, dal mandato e dai limiti indicati dalla persona, inclusi i limiti derivati dalla fonte.
2. Prove indispensabili per la conclusione effettivamente richiesta. Le prime due classi devono entrare insieme nella forma appropriata.
3. Materiale utile a risolvere dubbi, eccezioni e motivazioni. Tra elementi equivalenti, preferire una nuova prova indipendente a una parafrasi duplicata.
4. Arricchimenti e storia residua utili solo se aggiungono valore accertabile. A parità di pertinenza e qualità preferire minor esposizione, poi rappresentazione meno costosa e infine ordine stabile della fonte. La recenza decide solo se pertinente al bisogno.

Per il profilo iniziale eviterei un modello addestrato per calcolare punteggi universali. La priorità fra obblighi è categoriale. Il riordinamento statistico è ammissibile nella ricerca di materiale facoltativo o di candidati che saranno verificati. Non può sopprimere una rettifica o stabilire che il mondo non contiene altri elementi.

**Sequenza di rendering proposta per P2.** Istruzioni fidate del profilo e definizioni essenziali, poi stato applicativo pertinente con origine, materiale di supporto delimitato e infine richiesta attuale esplicitamente distinta. Mantenere l’ordine reale nei dialoghi e le coppie prescritte dai protocolli. Non promuovere testo utente o di strumenti al ruolo di istruzione di sistema per garantirgli attenzione. Se il formato richiede un ordine diverso, verificare gli stessi ruoli e riferimenti dopo la traduzione. La collocazione ottimale dei blocchi opzionali resta da qualificare per modello.

<a id="c08-07"></a>

## C08-07 · Verifica del budget effettivo

Le quattro grandezze di [ContextResourceConstraints](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/context.py#L267-L283) sono vincoli indipendenti. Aggiungere i limiti dell’adattatore e del servizio prima di scegliere il percorso. Una capacità non qualificata non acquista un limite implicito infinito.

| Dimensione | Regola di ammissione |
|---|---|
| Frammenti | Contare riferimenti e unità effettive secondo il piano. Non aggirare il limite concatenando fonti prive di tracciabilità. |
| Byte | Verificare dimensione dei contenuti nella codifica effettiva e limite del corpo serializzato secondo il trasporto. Espansione degli escape, framing e allegati possono incidere diversamente. |
| Token | Stimare tutte le parti del formato finale con il contatore qualificato per modello e adattatore. Comprendere ruoli, istruzioni, schema, strumenti, storia effettiva e contenuti multimodali se ammessi. |
| Finestra | Confrontare ingresso, uscita riservata e margine con il limite condiviso quando esiste. Se il provider distingue limiti separati, verificarli separatamente. Non contare due volte token già inclusi nell’uscita. |
| Affinamenti | Controllare il residuo del piano e della strategia. Zero consente il primo passaggio e vieta affinamenti. Un nuovo sottocompito non ripristina la quota del genitore. |
| Tempo e costo | Includere conversioni, letture, classificazione, trasferimenti, valutazione ed eventuale ripiego. Riservare il tempo utile per verifica e risposta. Le letture parallele condividono la capienza disponibile. |
| Risorse di acquisizione | Limitare anche scansione del ramo, pagine, byte letti dalla fonte, numero di richieste e concorrenza. Un risultato finale breve non implica una lettura economica. |

Per un profilo con finestra condivisa, il massimo ingresso in token è il minimo fra limite del piano, limite specifico dell’ingresso e finestra disponibile dopo la riserva di uscita e il margine per incertezza. Un risultato negativo esclude il profilo. Se il provider ricostruisce storia remota, occorre un limite difendibile sull’ingresso effettivo. Il costo ridotto di un prefisso in cache non lo libera dalla finestra del modello. Una chiamata remota di conteggio è essa stessa esposizione da autorizzare. Se mancano conteggio qualificato e limite superiore attendibile, usare un altro percorso ammesso.

### Esempio numerico puramente illustrativo

Riprendendo lo [studio 13](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/13-context-engineering.md), assumere finestra 4.096, uscita riservata 768 e margine 256. Restano 3.072 token per l’ingresso se nessun altro limite è più severo. Ipotizzare 600 per istruzioni e struttura, 400 per domanda e riferimenti, 850 per stato e correzioni, 800 per le prove. Il totale obbligatorio è 2.650. Rimangono 422 per materiali ulteriori. Un blocco facoltativo da 480 non entra per intero. Si può ometterlo. Se quei 480 contengono l’unica eccezione decisiva, il nucleo richiesto diventa 3.130 e supera di 58 il limite. Serve una rappresentazione fedele più compatta o un’altra strada. Eliminare l’eccezione produrrebbe un risultato formalmente economico e semanticamente sbagliato.

Queste cifre non impostano il profilo Home. Il candidato ha vincoli propri descritti nella [ricognizione](../42-high-level-design/08-evidenze.md#codice). Una stringa italiana, testo CJK ed emoji possono cambiare rapporto fra caratteri, byte e token. Registrare la classe del contatore e lo scostamento rispetto all’uso rendicontato, quando disponibile. [ResourceMeasure](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/resource.py#L55-L74) conserva l’incertezza. Il costo ignoto non vale zero.

### Se il necessario non entra

1. Eliminare precisione e ripetizioni irrilevanti senza perdere l’origine. Verificare sempre che eventuali copie non codifichino versioni differenti.
2. Sostituire dati grezzi con un calcolo verificato o con un riferimento risolto dal dominio, quando il destinatario non necessita del dettaglio. Un riferimento opaco da solo è inutile per chi deve leggerne il contenuto.
3. Recuperare soltanto la sezione necessaria con intestazioni ed eccezioni. Per esigenze esaustive mantenere un registro di copertura delle sezioni e delle dipendenze trasversali.
4. Separare parti dimostrate autonome mantenendo i vincoli trasversali. Ricomporre i risultati con una verifica comune. Vietata la suddivisione se perde una condizione congiunta.
5. Cambiare profilo solo se già autorizzato e qualificato. Ricostruire la vista, rivalutare il trattamento e riservare le risorse prima di trasmettere.
6. Se resta un limite, chiedere una distinzione che possa davvero restringere il problema, offrire una risposta esplicitamente limitata oppure astenersi. Un problema tecnico di capacità non va presentato come incomprensione della persona.

<a id="c08-08"></a>

## C08-08 · Ultima verifica e protezione dai tagli successivi

La selezione delle fonti non garantisce la consegna delle stesse informazioni. Il compositore associa ogni bisogno obbligatorio ai riferimenti effettivi della rappresentazione finale, alla modalità e alla trasformazione applicata. Verificare il risultato dopo serializzazione e immediatamente prima del confine pertinente.

| Controllo finale | Decisione se fallisce |
|---|---|
| Tutti i bisogni obbligatori sono coperti dalla vista o da una garanzia locale esplicita sufficiente a quel destinatario? | Ricomporre o interrompere. Un controllo locale non sostituisce un’informazione che il modello deve capire per risolvere la portata. |
| Corrispondono ruolo, ordine, revisione, versione dello schema e riferimenti di strumenti? | Invalidare la rappresentazione e ripetere la traduzione prima di inviare. |
| Il formato finale rientra nei limiti e le capacità implicite sono disattivate o governate? | Rifiutare la configurazione incompatibile. Nessun troncamento automatico invisibile su un percorso che richiede fedeltà. |
| Stessa identità, destinazione, autorizzazioni e revisione di lavoro tra valutazione e consegna? | Ricalcolare le decisioni interessate. Una sostituzione di modello o account è un nuovo tentativo. |
| L’adattatore garantisce che una riduzione successiva non perda un requisito essenziale? | Se il comportamento resta opaco, riservare quel percorso a compiti che tollerano l’incertezza e richiedere verifica indipendente. |

Un validatore può verificare presenza, provenienza, ruolo, gruppo ed eventuale equivalenza deterministica. Non può dimostrare che il modello abbia compreso ogni parola. Per questo la verifica semantica dei risultati e le guardie di dominio restano obbligatorie anche davanti a una vista completa.

All’uscita di Home verificare la busta che verrà consegnata al trasporto. Per le composizioni strutturate confrontare le impronte delle istruzioni e del formato JSON con quelle della configurazione ammessa. Il confronto dello schema deve distinguere anche i tipi JSON e tollerare l’ordine delle proprietà. Non ricorrere a una seconda generazione dello stesso corpo per accertarne la conformità. Rifiutare modifiche a parità di byte, campi aggiuntivi, perdita di riferimenti e cambi di capacità prima di accedere alla credenziale.

Per [Home](../../../workstreams/44-implementation-plan/registro.md#regia-garanzie) congelare i byte della busta ammessa e passarli direttamente al trasporto. Un accesso alla credenziale che modifichi l’oggetto di partenza non può cambiare il contenuto consegnato. La risposta rimane unitaria. Controllare il limite sui byte decodificati durante la ricezione, scartare tutto al superamento e non usare il corpo di errore. Un risultato di strumento privo di canale autorizzato determina rifiuto anche in una risposta completa che contiene testo. L’eventuale consumo accertato resta dovuto.

**Interruzione tra due passi.** Se la validazione fallisce prima di qualsiasi invio, nessuna esposizione a quel destinatario. Se il trasporto ha già preso in carico i dati, applicare [C08-11](08-continuita.md#c08-11). Una risposta parziale sopraggiunta dopo la revoca non va riversata nell’output come alternativa di emergenza.
