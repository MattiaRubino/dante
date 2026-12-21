# 37 · Come riconoscere una risposta plausibile ma sbagliata

21 dicembre 2026 · Studio comparativo esterno e lettura statica · [Indice](README.md) · Nessuna esecuzione o scelta di prodotto


«Ho spostato la corsa a venerdì alle 18.» La frase può essere impeccabile e falsa in almeno cinque modi. L'utente aveva chiesto una simulazione, l'orario indicava la fine, la modifica ha interessato tutta la serie, una fonte era irraggiungibile oppure la scrittura è rimasta senza esito. Ciascun errore richiede un controllo diverso. Un unico punteggio perde proprio l'informazione utile a correggerlo.

## 1. Quale affermazione stiamo verificando

| Livello | Prova disponibile | Cosa sfugge | Risposta a un fallimento |
|---|---|---|---|
| Forma | parsing, tipi, campi ammessi, valori enumerati | data valida ma diversa da quella richiesta | correggere la forma se il significato è univoco |
| Fedeltà | confronto con frammenti della richiesta originale e correzioni | impliciti, sarcasmo, riferimenti non disponibili | conservare il dubbio preciso |
| Identità | appartenenza dell'ID alle opzioni visibili nella revisione mostrata | opzioni recuperate dalla lista sbagliata | risalire al turno e alla lista corretti |
| Ambito | confronto tra oggetti che cambierebbero e quantificatori come «solo» | effetti indiretti, notifiche, partecipanti | ridurre l'operazione o mostrarne l'estensione |
| Fattibilità | intervalli, calendari coperti, eccezioni, fuso, conflitti | una fonte esterna cambia subito dopo | aggiornare prima di un effetto |
| Facoltà di procedere | permessi attuali, intento e conferma applicabile | revoca o cambio d'identità | interrompere l'effetto |
| Esecuzione | risposta del servizio, identificatore, stato successivo | timeout dopo la scrittura | riconciliare il risultato |
| Resoconto | ogni verbo di risultato ha una prova associata | omissione di un ramo fallito | separare riuscito, proposto e incerto |

[Google Calendar sulle ricorrenze](https://developers.google.com/workspace/calendar/api/guides/recurringevents) distingue istanza, serie e modifica delle istanze successive. Quest'ultima può richiedere due richieste distinte. Se la prima tronca la serie e la seconda fallisce, un semplice «errore, riprovo tutto» nasconde uno stato intermedio reale. [Il controllo di versione](https://developers.google.com/workspace/calendar/api/guides/version-resources) permette di condizionare la modifica a un ETag con If-Match. Una risposta 412 indica che la precondizione non vale più. Rileggere l'oggetto e rivalutare l'intento è diverso dal ripetere con la nuova versione alla cieca. La versione del singolo oggetto non protegge tutti gli altri calendari da cambiamenti concorrenti.

## 2. Cosa misurano i segnali probabilistici

**Probabilità dei token.** Una stringa frequente e prevedibile può essere fattualmente falsa. La probabilità congiunta penalizza inoltre risposte lunghe. Con grammatica vincolata il modello potrebbe avere un solo token lecito nel punto in cui si misura la sicurezza. Separare le scelte semantiche dai caratteri obbligatori evita di scambiare la punteggiatura per evidenza. Un'API può anche non esporre i punteggi necessari.

**Autovalutazione.** [Language Models (Mostly) Know What They Know](https://arxiv.org/abs/2207.05221) distingue la valutazione di una risposta specifica, P(True), dalla capacità stimata di saper rispondere. La prima dipende dal candidato, la seconda può orientare il percorso prima di produrlo. Un numero dichiarato a parole richiede calibrazione per compito, lingua e condizioni. [Lo studio sull'autocorrezione intrinseca](https://arxiv.org/abs/2310.01798) mostra limiti del riesame senza informazioni esterne in compiti di ragionamento. Una seconda lettura con il testo originale e un conflitto concreto offre più elementi di un generico «sei sicuro?».

**Accordo fra campioni.** [Self-consistency](https://arxiv.org/abs/2203.11171) aggrega conclusioni di percorsi diversi. Per una proposta di calendario la chiave di equivalenza potrebbe includere oggetto, giorno locale, istante, durata, ambito ed effetto. «Alle 18» e «dalle 18 alle 18:45» coincidono solo se la durata era già fissata. Se tutti i campioni ereditano lo stesso riferimento errato, l'accordo è fuorviante. Generare più candidati per confrontarli deve rimanere separato dall'esecuzione di azioni.

**Entropia semantica.** [Farquhar e colleghi](https://pmc.ncbi.nlm.nih.gov/articles/PMC11186750/) raggruppano risposte per significato e studiano la dispersione fra gruppi. Se le masse sono pᵢ, l'entropia è −Σ pᵢ log pᵢ. Tre formulazioni della stessa data esprimono meno divergenza di tre date incompatibili. È un segnale per alcune confabulazioni. Una falsa convinzione coerente può dare entropia minima. Il raggruppamento aggiunge costo e può fondere proprio dettagli cruciali come «da venerdì» e «solo venerdì».

**Giudice e modello di ricompensa.** Un classificatore può attribuire un valore a una risposta, un giudice generativo può motivare una preferenza tra due alternative, un verificatore di processo può localizzare un passaggio contestabile. [RewardBench](https://arxiv.org/abs/2403.13787) confronta modelli di ricompensa. [MT-Bench](https://arxiv.org/abs/2306.05685) discute sensibilità all'ordine, alla verbosità e all'origine della risposta. Invertire l'ordine e occultare il nome del candidato riduce alcune scorciatoie. Un disaccordo al cambio d'ordine rende debole il verdetto. [OpenAI sulla supervisione dei passaggi](https://openai.com/index/improving-mathematical-reasoning-with-process-supervision/) studia problemi matematici. Per un assistente l'analogo osservabile è una sequenza di richieste, letture ed effetti documentati. Non occorre trasferire ragionamenti privati del modello.

## 3. Calibrazione, copertura e costo dell'errore

Per stimare la probabilità di correttezza occorre definire l'evento. «Ha estratto la data giusta», «tutti i vincoli rispettati» e «operazione confermata» hanno etichette diverse. Un utente che non risponde non fornisce un'etichetta positiva. Se si conoscono solo i casi contestati, il campione sovrarappresenta certi errori.

- **Affidabilità per fascia.** Fra casi valutati circa 0,8 dovrebbero riuscirne circa otto su dieci. Verificare solo la media può nascondere sovrastima sulle correzioni in italiano e sottostima sulle domande semplici. L'errore di calibrazione atteso pesa la differenza assoluta tra confidenza e successo nelle fasce per la loro frequenza. Dipende da come si costruiscono le fasce.
- **Brier score.** Media di (p − y)² con y binario. Un errore a 0,95 costa 0,9025, a 0,55 costa 0,3025. Una previsione costante pari alla prevalenza può essere ben calibrata e inutile per decidere a chi delegare.
- **Copertura e rischio selettivo.** La prima è la quota risolta direttamente. Il secondo è la quota errata fra quelle risolte direttamente. Esempio inventato a scopo matematico. Su 100 richieste, 80 accolte con 4 errori danno copertura 80% e rischio 5%. Accoglierne 40 con un errore porta il rischio al 2,5%, ma lascia da gestire 60 richieste. Se tutte le richieste difficili vengono respinte, la sola accuratezza sui casi accolti racconta poco.
- **Costo atteso.** In un modello semplificato, il costo dell'errore evitabile passando al secondo percorso vale (p₂ − p₁) × danno. Il beneficio deve superare il costo aggiuntivo, incluso il ritardo. p₂ va stimata sugli stessi casi difficili. Un vincolo di autorizzazione rimane obbligatorio qualunque sia il beneficio.

[BFCL](https://proceedings.mlr.press/v267/patil25a.html) separa aspetti della chiamata a strumenti e della gestione di più turni. [τ-bench](https://arxiv.org/abs/2406.12045) guarda anche allo stato finale dell'ambiente e alla ripetibilità. La probabilità di ottenere almeno un successo in k tentativi e quella di riuscire tutte le k volte rispondono a domande opposte. Con tentativi indipendenti e probabilità illustrativa 0,9, per tre tentativi si ottengono rispettivamente 0,999 e 0,729. L'indipendenza è un'ipotesi forte. In un calendario riprovare può già aver duplicato un effetto.

## 4. Quando terminare e quando cambiare percorso

| Osservazione | Intervento che aggiunge informazione | Criterio di arresto |
|---|---|---|
| Risultato deterministico completo | presentarlo direttamente | nessun vincolo irrisolto |
| Due letture cambiano l'effetto | domanda mirata, «Solo venerdì o anche i successivi?» | attendere la scelta |
| Vincolo ignorato in un piano | riesame con originale e discrepanza circoscritta | piano coerente oppure dubbio esplicito |
| Fonte mancante | tentare la fonte autorizzata o delimitare il risultato | copertura dichiarata |
| Risposta dello strumento persa | cercare ricevuta o effetto osservabile | esito noto oppure incertezza segnalata |
| Secondo interprete ripete la stessa ipotesi senza prova | astenersi dalla parte incerta | nessuna ulteriore chiamata equivalente |

[CALM](https://www.research.google/blog/accelerating-text-generation-with-confident-adaptive-language-modeling-calm/) studia un'altra accezione di uscita anticipata, fermare il calcolo a determinati strati per alcuni token. [LayerSkip](https://arxiv.org/abs/2404.16710) collega addestramento, uscita anticipata e verifica speculativa interna. Questi meccanismi richiedono supporto del modello e del motore. Un orchestratore che interrompe una cascata a risultato verificato agisce invece sul numero di chiamate. Il [capitolo 40](40-inference-economics.md) distingue il costo delle due leve.

Il limite documentale resta preciso. Nessuna fonte fornisce una soglia pronta per le correzioni italiane, le ricorrenze o i costi personali di un errore. È possibile specificare quali prove servono prima di sapere quanto spesso un dato modello le produrrà.
