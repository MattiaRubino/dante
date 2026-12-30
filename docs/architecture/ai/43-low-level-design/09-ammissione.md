# H09 · Candidati, ammissione e identità dell’informazione

[HLD](../42-high-level-design/09-memoria.md) · [Regole](09-regole.md) · [Consolidamento](09-consolidamento.md) · [Controllo](09-controllo.md) · [Casi](09-accettazione.md)

Specifica logica di progetto. I simboli C09 e i valori in maiuscolo introdotti qui definiscono comportamenti proposti. Non sono un’API esistente, una nuova tabella universale o un’estensione implicita dei tipi in sola lettura. Gli esempi usano identificatori locali. I riferimenti applicativi effettivi seguono i tipi e le regole del proprietario.

<a id="c09-01"></a>

## C09-01 · Separare le decisioni

La prima valutazione parte dal turno ammesso in [C06-01](06-regia.md#c06-01) e dai limiti di [C08-13](08-continuita.md#c08-13). Una lettura tecnica della frase per riconoscere «non salvare» è distinta dalla sua trasformazione in dato personale. Elaborare prima le istruzioni di controllo nell’ambito pertinente. Fino alla risoluzione di un divieto potenzialmente trasversale, sospendere le nuove scritture interessate, inclusi messaggi in coda, inferenze e indicizzazioni.

**Limite preventivo di un turno.** Applicare [C09-14](09-controllo.md#c09-14) su istruzione autonoma diretta, anche senza delega disponibile. Un esempio, una citazione, una condizione o una modifica di testo precedente non attivano il comando. Il server consulta la testa effettiva nella stessa conversazione. Completare il comando localmente con risposta vuota. Nessuna risposta automatica per una dichiarazione altrimenti destinata alla sola memoria. Restano disponibili le letture e le operazioni autonome con la loro autorizzazione. Solo il commit del successivo messaggio sposta il limite sulla fonte esclusa. Un reinvio della stessa richiesta conserva la ricevuta, un conflitto o un annullamento non consuma il limite. Ripetere il comando come nuovo messaggio protegge il successivo.

Nel [canale interno protetto](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) distinguere una richiesta completa di lettura locale da un seguito che presuppone il turno precedente. Servono un ramo corrente, un giorno determinabile e un oggetto di lettura esplicito. La parte protetta non autorizza la consultazione delle preferenze. Per l’ammissione e la ripetizione del comando vale il [contratto di ingresso](../../personal-knowledge/46-personal-knowledge-lld/02-postgresql.md).

| Decisione logica | Domanda | Esito minimo |
|---|---|---|
| process | Posso trattare questa parte per lo scopo attuale e presso quali destinatari? | Ammesso su quel percorso oppure escluso. |
| retain | Esiste una ragione autorizzata per farla sopravvivere al singolo passaggio? | Scarto, turno, lavoro, interazione, famiglia candidata, trasferimento al proprietario o ottimizzazione tecnica ammessa. |
| mutate | È autorizzata proprio questa modifica di un oggetto durevole su quella versione? | Diniego, necessità di chiarimento o approvazione, ammissione all’esecuzione. Il successo dipende dalla ricevuta. |
| recall | Al momento della domanda è lecito e utile recuperare questo elemento per questo destinatario? | Candidato, esclusione, dato superato, conflitto o necessità di rilettura. |
| apply | Quanto può influire sulla decisione richiesta? | Nessuna influenza, orientamento, preferenza esplicita, vincolo riconosciuto dal dominio. |
| publish | Quale parte si può comunicare, dove e a chi? | Comunicazione autorizzata, limitata o trattenuta. Un contatto proattivo richiede una decisione H14 distinta. |

Le decisioni non sono transitive. Un documento leggibile per la domanda corrente può essere escluso dal profilo. Una regola conservata ma sospesa può essere ispezionata dal titolare e rimanere esclusa dal pianificatore. L’accesso per amministrare i propri controlli segue una capacità specifica. La modalità temporanea non apre un percorso nascosto di consolidamento.

### Conoscenza personale e memoria delle chat

L’ammissione delle informazioni personali pertinenti opera senza un interruttore generale o per categoria. L’autorizzazione di una famiglia è un vincolo del dominio, della fonte e dell’uso richiesto. La disponibilità in più conversazioni non attribuisce permessi verso terzi. [Observation](../../../domain/concepts/observation.md) mantiene soggetto e provenienza. [Evidence](../../../domain/concepts/evidence.md) qualifica il contributo a una conclusione. [Consent](../../../domain/concepts/consent.md) resta legato a scopo e perimetro. I casi illustrativi non costituiscono l’elenco delle informazioni possibili. Nessuna ipotesi diventa un fatto per semplice ripetizione.

La consultazione e le correzioni si trovano in [Account → Profilo → Conoscenza personale](../../../frontend/app-shell/memory.md). «Memoria» gestisce le sintesi tra chat. Il blocco di una fonte, il rifiuto di una deduzione e un divieto esplicito mantengono effetti distinti. Una nuova versione non rilegge retroattivamente informazioni escluse.

### Matrice operativa iniziale

| Modalità effettiva | Nuove proposte automatiche durevoli | Riuso personale nella risposta | Controlli ed effetti |
|---|---|---|---|
| Famiglia abilitata | Solo con C09-03 e autorizzazione corrente. | Se richiesto dal bisogno e compatibile con le esclusioni. | Mutazioni sempre attribuite al proprietario. |
| «Non memorizzare questo» | Bloccare quella nuova acquisizione e le relative deduzioni. | Il turno può usarla per la sua finalità se consentito. | Distinguere storia della chat, conservazione come ricordo e richiesta di cancellazione retroattiva. |
| «Per questa risposta ignora le mie preferenze» | Non usare la richiesta come segnale inverso di preferenza. | Escludere prima di ricerca, selezione, ordinamento e generazione per la risposta interessata. | I limiti di sicurezza e le regole operative obbligatorie restano applicabili. |
| Memoria in pausa | Sospendere le elaborazioni di personalizzazione interessate dalla pausa. Le dichiarazioni personali dirette seguono i propri controlli e restano distinte dalle sintesi. | Preferenze e ipotesi sospese. I divieti orari espliciti restano vincolanti nei piani settimanali. La lettura esplicita di agenda resta possibile. | Consultazione amministrativa, rimozione e ulteriori restrizioni restano accessibili. Non riattivare per un comando ambiguo. |
| Chat ordinaria con «Isola chat» | Valgono i permessi della memoria personale dell’account. Nessuna promozione del semplice contesto. | Solo informazioni personali ammesse e pertinenti. Nessuna sintesi in entrata o in uscita. | Correzione e ritiro seguono l’informazione personale anche da una chat isolata. |
| Conversazione temporanea isolata (rinviata dal proprietario, nessuna modalità selezionabile) | Nessuna promozione automatica, anche differita. | Per il profilo isolato proposto, solo contenuto corrente e dati del compito consentito. | Un comando di persistenza incompatibile richiede un passaggio esplicito a una superficie idonea. |
| Funzione indisponibile o controllo non verificabile | Nessuna scrittura durevole. | Nessun riuso dipendente dal controllo mancante. | Dare una risposta neutra se autonoma. Esplicitare l’eventuale mancata esecuzione. |

Una richiesta «non salvare questa conversazione» è più ampia di «non aggiungerlo ai ricordi». Se il canale registra già il turno prima della valutazione, non promettere la mancata registrazione retroattiva. Il controllo preventivo sul canale e la rimozione di ciò che è già conservato sono operazioni diverse. H19–20 devono garantire il profilo prima di pubblicizzarlo.

<a id="c09-02"></a>

## C09-02 · Da testo libero a candidato verificabile

Le [preferenze esplicite indipendenti](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md#k16--ingresso-dalla-chat) restano nel percorso locale quando ciascuna dichiarazione è completa. Il limite di 16 affermazioni include le eccezioni. Un indizio di disponibilità o di preferenza senza una lettura completa può impedire il passaggio al dialogo ordinario. Da solo non fornisce alcuna autorizzazione. La qualifica del profilo esterno rimane distinta.

La produzione di candidati segue le garanzie di [H07](07-esecuzione.md#c07-05) ma richiede un profilo distinto da availability_watch_v1. Il riconoscimento di restrizioni e di esplicite richieste di memoria non deve dipendere dal classificatore facoltativo di utilità. Su testo misto conservare anche riferimenti a condizioni, citazioni, antecedenti e correzioni. Se una parte non può lasciare il server, filtrarla prima dell’invio senza amputare il significato delle parti consentite.

**Profilo ristretto proposto · memory_claim_v1.** Esempio del solo risultato linguistico per «Ricordati che per inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina». I riferimenti s1 e s2 sono assegnati dal server ai due segmenti originali. L’antecedente implicito della seconda frase viene proposto tramite la relazione fra clausole.

```json
{
  "profile": "memory_claim_v1",
  "claims": [
    {
      "local": "a",
      "kind": "preference",
      "act": "remember",
      "anchors": [
        {"segment": "s1", "role": "directive", "quote": "Ricordati"},
        {"segment": "s1", "role": "target", "quote": "inglese"},
        {"segment": "s1", "role": "attitude", "quote": "preferisco"},
        {"segment": "s1", "role": "duration", "quote": "45 minuti"},
        {"segment": "s1", "role": "period", "quote": "la sera"}
      ]
    },
    {
      "local": "b",
      "kind": "preference",
      "act": "declare",
      "anchors": [
        {"segment": "s2", "role": "validity", "quote": "Questa settimana"},
        {"segment": "s2", "role": "attitude", "quote": "preferisco"},
        {"segment": "s2", "role": "period", "quote": "la mattina"}
      ]
    }
  ],
  "links": [
    {"from": "b", "relation": "exception_to", "to": "a"}
  ]
}
```

La seconda frase è una dichiarazione. Il legame di eccezione non prova che l’ordine «ricordati» la includa. Se la regola di gestione delle eccezioni temporanee non consente l’adozione e la persona non l’ha chiesta chiaramente, applicarla nel lavoro autorizzato, mantenendo distinto il destino oltre il turno. Se l’operazione è indivisibile, fermare entrambe le scritture prima di proporre una versione parziale.

**Dichiarazioni coordinate.** Regola ed eccezione possono occupare lo stesso segmento sorgente. Nel profilo mascherato, conservare le posizioni originali dei due gruppi anche quando la separazione è interna. Richiedere due dichiarazioni complete, un solo bersaglio e un solo legame `exception_to` dall’eccezione alla regola. Una virgola può anche separare il nome dal verbo o un valore dalla validità. Validare l’intera lettura prima di separare i gruppi. Se un secondo verbo fa assorbire la prima dichiarazione nel titolo, escludere quella lettura. [Criteri K16](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md#eccezioni-coordinate).

**Rettifiche indipendenti.** Se la persona corregge separatamente più dimensioni della stessa preferenza nello stesso turno, ogni rettifica deve identificare un sottoinsieme disgiunto dei valori della dichiarazione iniziale. Nel profilo mascherato, conservare distinti i marcatori, gli eventuali predicati e i valori. Esigere per ogni rettifica un atto `correct` e un legame `corrects` verso la dichiarazione iniziale. Verificare l’insieme esatto dei legami senza usare l’ordine degli array. Un legame mancante, duplicato, rivolto a un’altra rettifica o presentato come eccezione rende inammissibile l’intera proposta. [Riscontri della regia](../../../workstreams/44-implementation-plan/registro.md#regia-significato).

**Quantità e correzione.** Conservare i due intervalli originali del [confronto](../../../workstreams/44-implementation-plan/registro.md#misure-home) quando una rettifica esplicita sostituisce un importo nella stessa dichiarazione. Riutilizzare la base esclusivamente per verificare atto, ruolo e unità. Legare la precisazione al nuovo valore e ricontrollarla anche alla riapertura. Il contratto elementare di una sola citazione continua a rifiutare i turni con rettifiche esterne alla citazione.

**[Dichiarazioni di famiglie diverse](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md).** Nel percorso diretto distinguere orari abituali e preferenza per una singola attività o serie. La partizione deve essere univoca, con ogni condizione legata al proprio predicato. Per la parte identificata il proprietario applica i controlli consueti su origine, versione, bersaglio e gruppo. Una domanda di chiarimento sulla preferenza non annulla un orario autonomo. L’esclusione preventiva vincola tutto il messaggio. Per il ripensamento sull’intero turno applicare [C09-14](09-controllo.md#c09-14).

Quando l’orario è autonomo e la preferenza rinvia al turno padre, separare le due parti prima di cercare il soggetto. La presenza del turno precedente consente di riconoscere il rinvio. La ricevuta attuale, riletta dal titolare, è necessaria per adottare la preferenza. Ricostruire il messaggio originale anche quando un conflitto fra orari impedisce la loro adozione. Nessun rinvio implicito all’agenda.

Le [rettifiche di orari](../../../workstreams/44-implementation-plan/registro.md#rettifiche-orari) identificano ognuna una proposizione originaria per abitudine e condizione. Un riferimento a un’altra rettifica non sostituisce quel legame. Per le dichiarazioni coordinate con una preferenza mantenere disgiunte anche le correzioni prima e dopo il cambio di famiglia. Risolvere l’intero gruppo prima di adottarne i valori.

Le rettifiche possono precedere altre dichiarazioni autonome nello stesso gruppo. Il collegamento è ammesso solo verso una fonte già espressa. Verificare anche la posizione delle fonti successive per escludere duplicati e ambiguità prima della scrittura. [Regole di ingresso](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md).

La [separazione fra orari e preferenza](../../../workstreams/44-implementation-plan/registro.md#dichiarazioni-congiunte) ammette anche righe autonome in entrambe le lingue. Verificare sempre citazioni, istruzioni di esclusione e residui sull’intero turno. Il calendario mantiene il proprio criterio di ammissione.

**Quantità e domanda.** Separare la dichiarazione dalla domanda sul totale. Per una voce e un giorno espliciti, la chat usa le letture private di giornata e obiettivi. Il riscontro dell’unità compete al proprietario. Mantenere separati dichiarazione e risultato fino a prova di identità o di contributo disgiunto. Una risposta di chiarimento non registra una misura. [Regola K16 e K19](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md) e [percorso verificato](../../../workstreams/44-implementation-plan/registro.md#misure-home).

**Significato prima del calcolo.** Interpretare la dichiarazione nella lingua del turno, alla luce della fonte e dei vincoli del dominio. Distinguere il dubbio sul significato della misura dal dubbio sulla sua inclusione nel registro. Mostrare una posizione o una lettura a fianco del valore registrato. Chiedere di scegliere fra incremento e nuova lettura solo con evidenza insufficiente. La risposta può precisare anche la posizione. Non usare l’unità come classificatore della frase.

La verifica del ruolo precede anche il confronto privato fra racconto e inventario additivo. Con o senza rettifica, una posizione, una lettura, un rapporto o un valore dal significato incerto non entrano fra i possibili incrementi. Vale il [contratto di riconciliazione](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md).

Per la domanda successiva senza bersaglio esplicito, la risposta precedente deve derivare da un confronto verificabile nella stessa chat, eventualmente con il relativo chiarimento. Rileggere la fonte della domanda e la misura nativa, ricontrollando il legame al chiarimento quando presente. Un riferimento esplicito diverso richiede la propria risoluzione. Una nuova quantità dichiarata resta separata dai calcoli precedenti. Nessuna ricerca implicita nelle altre chat.

Per un contributo semplice la relazione con il totale registrato può essere espressa nella domanda stessa. Se resta ambigua e cambia il totale, chiedere di precisarla. Accettare la risposta breve solo sul seguito immediato della domanda verificata, nello stesso ramo. Rileggere la fonte anche alla riapertura. Mostrare il totale registrato per la quantità compresa e distinguere totale calcolato e quota registrata per l’incremento. Una base cambiata o incoerente richiede di ricontrollare. Escludere il calcolo dalle sintesi e dal contesto del modello.

**Legame fra parti.** Conservare le coordinate della misura indipendentemente dalla posizione della domanda e dell’ambito. Una ripresa pronominale può seguire la dichiarazione nello stesso turno o rispondere al chiarimento. Verificare in entrambi i percorsi la corrispondenza con l’unica dichiarazione ammessa. Il riconoscimento di parole della risposta può bloccare un ripiego improprio ma non abilita la lettura. Una frase che contiene anche un ordine non equivale a una scelta. [Regole della misura](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md).

**Ripresa fra turni.** Per una preferenza diretta con soggetto relativo, verificare gli ancoraggi del nuovo messaggio nella lingua originale. Il rinvio deve arrivare dal turno immediatamente precedente sul ramo corrente, con lo stesso fuso e senza fonti indirette. Il [titolare della preferenza](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md) risolve il soggetto e ripete il controllo all’adozione, inclusi campi, decorrenza e scadenza. La lingua può cambiare fra i due turni. Confrontare il tipo nominato, quando presente, con il tipo della ricevuta. Il testo del modello e un eventuale omonimo letterale non autorizzano la ripresa. Per la ripresa di una quantità che richiede il totale usare il percorso di lettura privata.

**Ordine e prove del rinvio.** La regia locale può ricomporre i campi di una preferenza espressa in altri ordini. La verifica del profilo usa i segmenti sorgente e le posizioni dei ruoli nell’originale. Distinguere le correzioni di dimensioni indipendenti dall’eccezione settimanale. Un riferimento esplicito a un soggetto precedente rimane locale e non diventa un titolo nella proiezione mascherata. [Verifiche](../../../workstreams/44-implementation-plan/registro.md#riferimenti-misti).

Anche quando fra il bersaglio e il predicato compaiono più qualificatori, conservare separati durata, fascia e validità. Il richiamo del soggetto precedente rimane locale. Nel percorso mascherato l’ordine dei ruoli coincide con la fonte. [Prove con nome e rinvio](../../../workstreams/44-implementation-plan/registro.md#preferenze-personali).

**[Soggetto e destinazione del tempo](../../../workstreams/44-implementation-plan/registro.md#preferenze-personali).** Sulla fonte diretta, legare al predicato di preferenza la prima persona e gli eventuali avverbi di abitualità riconosciuti. Distinguere il nome da un valore temporale completo immediatamente prima del predicato. Se la persona indica quanto tempo preferisce dedicare a qualcosa, mantenere separati predicato, durata, bersaglio e fascia eventuale. Verificare che verbo, complemento e quantità siano compatibili. La possibilità di riconoscere una preferenza è sufficiente a fermare l’inoltro generico di una dichiarazione incerta con un valore. Per adottare servono l’intera dichiarazione e il riscontro del titolare. Una domanda ordinaria con un numero o la scelta esplicita di un’opzione seguono i rispettivi percorsi.

| Blocco | Forma chiusa proposta | Controllo oltre la forma |
|---|---|---|
| Radice | profile costante, claims e links array obbligatori. Tutti gli oggetti chiusi e tutte le chiavi dichiarate presenti. | Limiti dell’adattatore C08-07 e parser C07-05. Un array vuoto è ammesso solo se non perde un comando o un limite. |
| Claim | local stringa non vuota univoca nella risposta, kind fra preference, episode, observation, control, unresolved. act fra remember, declare, correct, retract, restrict, report, hypothetical, unresolved. anchors array non vuoto. | Nessun identificatore locale conferisce identità durevole. La classe ammessa dipende dal registro applicativo. Un controllo richiede riconoscimento della portata fuori dal modello. |
| Anchor | segment e quote stringhe, role fra directive, target, subject, attitude, duration, period, validity, condition, negation, value, exception, source_mode, scope, unresolved. | Estratto letterale univoco nella versione corretta. Fonte, soggetto e autorità verificati dall’applicazione. Controllare il residuo non rappresentato. |
| Link | from, to stringhe, relation fra exception_to, corrects, refers_to, restricts, unresolved. | Estremi esistenti e distinti, dipendenze coerenti, nessun ciclo di rettifiche. Per riferimenti alla storia usare il bersaglio risolto da H08, senza fidarsi di ID inventati. |

I ruoli indicano dove leggere il valore. La normalizzazione appartiene al dominio. Se «inglese» corrisponde a due attività chiedere quale usare prima della persistenza. Se «ricordati» compare dentro un testo citato, il canale non attribuisce l’atto alla persona. Un modello non sceglie scadenza tecnica, autonomia dopo cancellazione, permessi, priorità di legge, livello di affidabilità definitivo o avvenuta scrittura.

### Candidato interno dopo la risoluzione

| Gruppo | Informazioni minime | Perché servono |
|---|---|---|
| Identità e revisione | Lavoro, richiesta, clausola stabile, versione della fonte, candidato e revisione, eventuale predecessore. | Gestire retry, correzioni e più dispositivi. Nessun uso dell’indice dell’array come identità. |
| Soggetti | Proprietario, attore, autore della frase, soggetto, eventuale rappresentato e compartimento. | «Mia sorella corre» è distinto da «corro». Chi riporta una frase non ne diventa il soggetto. |
| Significato | Famiglia e versione, oggetto risolto, dimensione, valore tipizzato e unità, modalità, negazione, condizione e forza. | Discriminare preferenza, divieto, evento dichiarato, ipotesi e limite del lavoro. |
| Tempo | Data del fatto se nota, intervallo di validità, istante di conoscenza, riferimento del turno e zona, eventuale riesame. | Una correzione retroattiva non deve sembrare nota al sistema prima di quando è arrivata. |
| Base | Riferimenti, tipi e revisioni, porzioni se ammesse, originali indipendenti, trasformazioni, copertura, prove contrarie. | Ricalcolo, spiegazione e prevenzione dell’autoconferma. |
| Governo | Scopo, utilità concreta, sensibilità anche derivata, usi ed esclusioni, stato dei controlli, destinatari, politica di conservazione, percorso di rettifica. | Separare disponibilità e applicabilità. Controllare anche il riuso futuro. |
| Esito | Motivazione codificata, decisione di durata, proprietario, ricevuta se applicabile e limiti da mostrare. | Ricostruire il comportamento senza creare una copia completa del testo. |

Separare un’identità fisica di versione, un’identità logica dell’oggetto e la chiave semantica della singola asserzione. Due proprietà della stessa attività possono avere storie diverse. Un acquisto ripetuto in due date non si fonde per semplice uguaglianza del prodotto.

<a id="c09-03"></a>

## C09-03 · Ammissione per famiglia

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/12-ammissione-famiglie.md#c09-03) · La chat consegna al dominio i candidati ancorati di C09-02 e i limiti del turno. Riceve un esito per parte. Una proposta linguistica valida non basta a produrre una memoria durevole.

Per le [dichiarazioni verificate](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi), il proprietario rilegge la parte ammessa, anche quando il turno contiene un comando. Mantiene distinti il riferimento al turno, la richiesta e il lavoro di adozione. La verifica della fascia e dell’eccezione settimanale richiede la stessa origine della durata. Una modifica riferita a una serie resta legata al tipo e al riferimento nativo risolti. La conferma della sola agenda non autorizza un altro campo personale.

Nella [verifica di ingresso](../../../workstreams/44-implementation-plan/registro.md#ammissione-turno) controllare il turno ammesso prima di isolarne una direttiva. Ricostruire il testo da solo perderebbe la distinzione fra discorso riportato e dichiarazione diretta. La lingua della dichiarazione deve coincidere con quella registrata per quel turno. Una conferma successiva può avere la propria lingua. Vincolarla alla proposta ancora valida. Per una serie verificare anche la sessione dell’adozione. Se due proposte hanno identici atto, tipo e riferimenti letterali, cambiare un’etichetta locale o l’ordine dei riferimenti non le rende distinte. Rifiutare i duplicati, inclusa la ripetizione della stessa ancora nella stessa proposta.

Nel percorso interpretato confrontare le [basi locali](../../../workstreams/44-implementation-plan/registro.md#fonti-ammissione) prima dell’invio e alla consegna. L’identità del bersaglio non si trasferisce a un nuovo oggetto con lo stesso titolo. Se la base è cambiata, fermare il turno. Prima dell’invio non nasce un tentativo. Dopo l’invio tenere distinta la ricevuta della spesa dall’effetto personale. Alla scadenza durante la scrittura annullare l’effetto e trattenere la risposta.

<a id="c09-04"></a>

## C09-04 · Quando chiedere e come rispondere

**Decisione di prodotto · interazione ordinaria.** La dichiarazione diretta o la correzione chiara in una famiglia ammessa autorizza la modifica dei soli campi indicati. Unificare regola ed eccezione esplicite nella stessa scrittura. Nessun passaggio obbligatorio per il profilo, messaggio separato di salvataggio, pulsante o richiesta di assenso ripetuta. Chi risponde può precisare valore, decorrenza o differenza quando serve. La ricevuta del proprietario serve alla verifica tecnica e al recupero. Restano distinti il chiarimento di un’ambiguità materiale, il ritiro distruttivo, l’adozione di un’ipotesi e le autorizzazioni specifiche. Rispettare il ripensamento immediato già disciplinato da [C09-14](09-controllo.md#c09-14).

| Situazione | Decisione | Formulazione indicativa |
|---|---|---|
| Ordine esplicito univoco, capacità abilitata e autorizzata, nessuna conseguenza nascosta | Evitare una seconda conferma identica. Rendere ispezionabile la modifica. | «Per Inglese terrò conto di 45 minuti. La fascia resta la sera.» |
| Frase descrittiva senza ordine, nessuna necessità di renderla autonoma | Usarla nel lavoro pertinente. Valutare il trattamento ammesso senza interrompere. | «Per oggi terrò conto del pranzo alle 12.» |
| Due attività omonime | Risolvere il bersaglio. | «Intendi il corso di inglese o gli esercizi individuali?» |
| Scopo limitato al turno oppure valido anche per altre chat | Chiedere solo se la differenza cambia una persistenza richiesta. | «Vale solo per questa sessione o vuoi usarla anche per le prossime?» |
| Contrasto con regola vincolante o conseguenza autonoma rilevante | Esporre la differenza prima della scelta. | «Hai escluso la sera. Vuoi cambiare il limite o cercare un altro orario?» |
| Ricevuta persa | Recuperare lo stesso comando, evitando duplicati. | «Non ho ancora conferma del salvataggio.» |
| Richiesta di conservazione fuori profilo | Dichiarare onestamente il limite. | «Posso tenerne conto qui. Non l’ho salvato per le altre conversazioni.» |

**Adozione di una deduzione di fascia.** La destinazione approvata comprende la chat su richiesta e Profilo → Conoscenza personale → Deduzioni. Usare lo stesso riepilogo di attività, fascia e sostituzione, la stessa conferma e la medesima verifica del proprietario. La decisione sulla superficie non qualifica una politica di inferenza. Vedi [adozione del derivato](09-consolidamento.md#c09-11).

**Agenda e preferenza nello stesso turno.** La chat ordinaria accetta due direttive dirette autonome in italiano o inglese, in entrambi gli ordini. La prima capacità crea un evento o un’attività singola oppure sposta un’attività. La seconda richiede esplicitamente di ricordare una preferenza per un’attività identificabile. Il percorso esclude varianti, citazioni, simulazioni e istruzioni condizionali. La risoluzione opera sul ramo attivo. Il proprietario della memoria rilegge il turno originale e rivaluta i campi della sola clausola ammessa.

**[Separazione dei due atti](../../../workstreams/44-implementation-plan/registro.md#atti-misti).** La punteggiatura e le congiunzioni propongono possibili punti di separazione, anche quando si trovano dentro il titolo. Accettare una sola partizione completa. Tenere le posizioni di agenda, dichiarazione e prove dei singoli ruoli nel turno originale, anche per gli spazi ripetuti. Per una serie vale la dichiarazione autonoma indicata in [H06](06-regia.md#c06-02). Per l’operazione singola serve la richiesta esplicita di memoria. Un divieto interposto consente la sola proposta di agenda verificata interamente da un lato del divieto. Una parte del titolo e un orario ai due lati del limite non formano un comando.

**[Riferimenti ed effetti](../../../workstreams/44-implementation-plan/registro.md#riferimenti-misti).** Distinguere il riferimento tipizzato alla serie in creazione da un pronome o una posizione privi di un antecedente autorizzato. L’esistenza di un oggetto il cui titolo coincide con il riferimento non risolve il dubbio. Una nuova direttiva personale incorporata in un nome non delimitato non entra nel titolo. Se restano istruzioni di memoria senza interpretazione completa, impedire il ripiego su dialogo esterno anche quando mancano numeri e fasce. Le domande informative e le traduzioni restano soggette alla classificazione del parlante e della fonte. Il controllo negativo non risolve il bersaglio e non concede scritture.

Applicare lo stesso controllo al [predicato di preferenza](../../../workstreams/44-implementation-plan/registro.md#preferenza-nel-titolo) rimasto nel titolo di un comando. Un nome con una congiunzione o la parola «preferenze» può essere legittimo. Una dichiarazione personale richiede invece una partizione interamente verificabile. L’eventuale testo delimitato come nome letterale in un comando singolo non conferisce autorità di memoria.

Quando la preferenza è chiara, applicarla nel turno e mostrare subito l’eventuale anteprima dell’agenda. Il sì o il no successivo riguarda solo l’anteprima. Agenda occupata, cambio di disponibilità e rifiuto dell’evento non revocano una preferenza valida. Una preferenza ambigua o bloccata non impedisce l’anteprima di un comando indipendente. Per compatibilità, se restano due decisioni aperte da una versione precedente, il primo turno contiene soltanto la proposta di memoria. Dell’anteprima operativa resta un indicatore per poterla ripreparare. Dopo la decisione sulla preferenza, il giorno relativo resta riferito al messaggio originale. Dante ricontrolla fuso, data e disponibilità prima di emettere una nuova anteprima dell’agenda con una conferma propria. L’esito della memoria resta recuperabile anche quando la risposta contiene quella nuova anteprima. Se una parte è impossibile, comunicare il motivo e proseguire con la sola parte ammissibile. Nessuna riattivazione automatica della parte già rifiutata. Un riinvio con la stessa identità recupera la ricevuta.

La rilevanza della memoria non deve diventare una raffica di interruzioni. Le proposte non urgenti possono essere consultabili insieme se la loro conservazione è ammessa. Il numero di clic non è la sola misura. Contano anche sorprese, informazioni errate, tempo di correzione e quante volte il sistema continua a usare un fatto dopo che è stato respinto.
