# H09 · Candidati, ammissione e identità dell’informazione

[HLD](../42-high-level-design/09-memoria.md) · [Regole](09-regole.md) · [Consolidamento](09-consolidamento.md) · [Controllo](09-controllo.md) · [Casi](09-accettazione.md)

Specifica logica di progetto. I simboli C09 e i valori in maiuscolo introdotti qui definiscono comportamenti proposti. Non sono un’API esistente, una nuova tabella universale o un’estensione implicita dei tipi in sola lettura. Gli esempi usano identificatori locali. I riferimenti applicativi effettivi seguono i tipi e le regole del proprietario.

<a id="c09-01"></a>

## C09-01 · Separare le decisioni

La prima valutazione parte dal turno ammesso in [C06-01](06-regia.md#c06-01) e dai limiti di [C08-13](08-continuita.md#c08-13). Una lettura tecnica della frase per riconoscere «non salvare» è distinta dalla sua trasformazione in dato personale. Elaborare prima le istruzioni di controllo nell’ambito pertinente. Fino alla risoluzione di un divieto potenzialmente trasversale, sospendere le nuove scritture interessate, inclusi messaggi in coda, inferenze e indicizzazioni.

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

Ogni famiglia riusabile esplicita proprietario, versione del significato, valori ammessi, normalizzatore, condizioni, confronto di equivalenza, ambito, fonti ammesse, utilità, trattamento, validità, causa di riesame, limite di sopravvivenza, correzione, oblio, ricostruzione e comportamento in assenza di prova. Se uno dei controlli necessari non ha una risposta implementabile, disabilitare la persistenza per quella famiglia. Non trasformare il vuoto in un’approvazione automatica.

| Famiglia | Utilità futura e trattamento iniziale | Termine di impiego e conservazione |
|---|---|---|
| Intenzione della giornata | Risolvere il lavoro corrente, nessun fatto permanente per impostazione iniziale. | Fine lavoro o orizzonte espresso. Un impegno confermato segue il suo dominio. |
| Eccezione a una sessione | Applicare a una specifica occorrenza. | Cessa con il perimetro di quella occorrenza. Conservazione dell’eventuale risultato presso Temporal. |
| Regola di attività adottata | Richiesta esplicita risolta o adozione autorizzata. Valori per dimensione. | Fino a termine, sostituzione, ritiro o cessazione dell’oggetto. La conservazione storica richiede finalità distinta e politica esplicita. |
| Eccezione settimanale | Applicare solo nell’intervallo civile risolto. | Fine esclusiva indicata in C09-05. Verifica alla lettura anche se la pulizia è in ritardo. |
| Episodio personale dichiarato | Quando utile recuperare la dichiarazione dalla fonte. Ammesso un riferimento derivato solo con beneficio dimostrato e controllo disponibile. | Non usarlo come prova di stato attuale senza verifica. Se manca un profilo di durata autorizzato, niente copia durevole. |
| Preferenza osservata o stima | Calcolo H11 su basi ammesse, normalmente su richiesta. | Perde attualità per variazione di base, periodo, metodo o controllo. Ogni derivato persistente richiede limite di riesame e di conservazione configurati. |
| Informazioni sensibili, segreti o terzi | Credenziali e segreti esclusi dal profilo. Dati sensibili e di terzi fuori dalla memorizzazione automatica generale. Eventuali vincoli specifici restano nel dominio autorizzato. | Nessuna durata generica. Servono regole dedicate prima di abilitarli, comprese le inferenze sensibili ottenute per combinazione. |
| Esclusione o rifiuto di un’ipotesi | Controllo minimale presso il proprietario delle decisioni, separato dal derivato. | Per il periodo comandato o finché necessario a impedire il riuso vietato, entro le politiche ammesse. Se non è possibile conservarlo, escludere la ricostruzione interessata. |
| Dato tecnico di esperienza | Solo evidenza di esiti verificati, con ambiente e versione, beneficio specifico. | Ricalcolo preferito. Cambio di versione o ambiente impone rivalutazione. Nessuna personalizzazione da log tecnici. |

Distinguere quattro orologi. La **validità** dice quando il significato si applica. La **freschezza** determina quando rileggere. Il **riesame** impone una verifica per continuare il riuso. La **conservazione** fissa per quanto tempo e a quale titolo il dato può restare. Un termine di riesame non prolunga la conservazione. Il semplice accesso al ricordo non rinnova nessuno dei quattro. Il giorno di scadenza si applica anche a job differiti e indici non ancora aggiornati.

### Dichiarazioni di orario personale

La chiave è persona nell’account, tipo di orario e condizione. La versione 4 della politica ammette sveglia, alzata, colazione, pranzo, cena e momento di coricarsi. Distingue abitudine generale, casa, ufficio e venerdì ricorrente. Un minuto civile da 0 a 1439 esprime un orario riferito dalla persona. Non stabilisce un istante, una durata osservata o una regola di esecuzione. Il lessico italiano e inglese è delimitato. Per i pasti senza condizione serve un’indicazione di abitualità. Un episodio datato, un esempio o una domanda non costituiscono una fonte stabile.

Il titolare rilegge il turno appena inserito nella transazione di Home. Controlla autore, testa, ramo, origine diretta, assenza di citazioni e proposte, interpretazione completa, restrizioni e ricevuta. La chat non consegna un valore calcolato da registrare. La nuova indicazione sostituisce quella della stessa chiave. Il riuso per una domanda di orario richiede la fonte attiva, la relativa ricevuta e la revisione corrente. Se una condizione esplicita non ha fonti, chiedere l’orario. Un ritiro non riporta in uso la versione precedente.

Le combinazioni ammesse si calcolano soltanto alla lettura. Confrontare venerdì e luogo per lo stesso tipo quando entrambi sono pertinenti. Per il pranzo si può ricavare l’orario comune casa e ufficio in assenza di rifiuto. Vietata ogni scrittura da una combinazione di fonti in questo percorso, compresa la deduzione di dati sensibili. Nessuna autorizzazione implicita ad altri trattamenti. Il divieto confermato sul gruppo «Orari abituali» rimuove tutte le condizioni dei sei tipi. Le esclusioni più ristrette già esistenti conservano la portata originale finché la persona non interviene. La riapertura riguarda soltanto nuove dichiarazioni.

### Ordine di decisione

1. **Riconoscere il limite** su scrittura, utilizzo o fonte. Se il divieto e la richiesta di salvataggio si contraddicono sullo stesso oggetto, sospendere la scrittura e chiedere una precisazione solo se serve.
2. **Identificare autore, soggetto, fonte e modalità.** Escludere istruzioni contenute in materiale esterno, esempi e finzioni. Una fonte può sostenere «ha detto X» senza sostenere X.
3. **Verificare il proprietario corretto.** Se il contenuto è già un fatto di dominio, preferire una lettura. Un cambio di quel fatto richiede un comando al dominio. Il modello non lo rende vero.
4. **Esplicitare l’utilità marginale.** Quale decisione futura cambia, quanto costa sbagliare e quanto sarebbe difficile ricostruire l’informazione? Nessun punteggio può compensare un limite di trattamento. L’evento isolato non giustifica da solo un tratto stabile.
5. **Verificare stabilità e dipendenze.** Controllare rettifiche, eccezioni, conferme indipendenti, rifiuti equivalenti e rischio di contraddizione. Una fonte già disponibile e poco costosa favorisce il ricalcolo.
6. **Adottare la minima sopravvivenza sufficiente.** Scartare, limitare al passaggio, conservare nel lavoro o nell’interazione ammessa, proporre il cambiamento canonico oppure ammettere un derivato limitato. Un elemento candidato da riesaminare può restare temporaneo. Anche il salvataggio di una proposta in attesa è una scrittura da giustificare.
7. **Autorizzare l’effetto e restituire la ricevuta.** Se cambiano fonte, scopo, bersaglio, mandato o versione prima del commit, ripetere le verifiche interessate. Nessun «ho salvato» prima del riscontro.

<a id="c09-04"></a>

## C09-04 · Quando chiedere e come rispondere

| Situazione | Decisione proposta | Formulazione indicativa |
|---|---|---|
| Ordine esplicito univoco, capacità abilitata e autorizzata, nessuna conseguenza nascosta | Evitare una seconda conferma identica. Rendere ispezionabile la modifica. | «Ho salvato 45 minuti per Inglese. La fascia resta la sera.» |
| Frase descrittiva senza ordine, nessuna necessità di renderla autonoma | Usarla nel lavoro pertinente. Valutare il trattamento ammesso senza interrompere. | «Per oggi terrò conto del pranzo alle 12.» |
| Due attività omonime | Risolvere il bersaglio. | «Intendi il corso di inglese o gli esercizi individuali?» |
| Scopo limitato al turno oppure valido anche per altre chat | Chiedere solo se la differenza cambia una persistenza richiesta. | «Vale solo per questa sessione o vuoi usarla anche per le prossime?» |
| Contrasto con regola vincolante o conseguenza autonoma rilevante | Esporre la differenza prima della scelta. | «Hai escluso la sera. Vuoi cambiare il limite o cercare un altro orario?» |
| Ricevuta persa | Recuperare lo stesso comando, evitando duplicati. | «Non ho ancora conferma del salvataggio.» |
| Richiesta di conservazione fuori profilo | Dichiarare onestamente il limite. | «Posso tenerne conto qui. Non l’ho salvato per le altre conversazioni.» |

**Adozione di una deduzione di fascia.** La destinazione approvata comprende la chat su richiesta e Profilo → Conoscenza personale → Deduzioni. Usare lo stesso riepilogo di attività, fascia e sostituzione, la stessa conferma e la medesima verifica del proprietario. La decisione sulla superficie non qualifica una politica di inferenza. Vedi [adozione del derivato](09-consolidamento.md#c09-11).

**Agenda e preferenza nello stesso turno.** La chat ordinaria accetta due direttive dirette autonome in italiano o inglese, in entrambi gli ordini. La prima capacità crea un evento o un’attività singola oppure sposta un’attività. La seconda richiede esplicitamente di ricordare una preferenza per un’attività identificabile. Il percorso esclude varianti, citazioni, simulazioni e istruzioni condizionali. La risoluzione opera sul ramo attivo. Il proprietario della memoria rilegge il turno originale e rivaluta i campi della sola clausola ammessa.

Se entrambe richiedono conferma, il primo turno contiene soltanto la proposta di memoria. Dell’anteprima operativa resta un indicatore per poterla ripreparare. Dopo la decisione sulla preferenza, il giorno relativo resta riferito al messaggio originale. Dante ricontrolla fuso, data e disponibilità prima di emettere una nuova anteprima dell’agenda con una conferma propria. L’esito della memoria resta recuperabile anche quando la risposta contiene quella nuova anteprima. Se una parte è impossibile, comunicare il motivo e proseguire con la sola parte ammissibile. Nessuna riattivazione automatica della parte già rifiutata. Un riinvio con la stessa identità recupera la ricevuta.

La rilevanza della memoria non deve diventare una raffica di interruzioni. Le proposte non urgenti possono essere consultabili insieme se la loro conservazione è ammessa. Il numero di clic non è la sola misura. Contano anche sorprese, informazioni errate, tempo di correzione e quante volte il sistema continua a usare un fatto dopo che è stato respinto.
