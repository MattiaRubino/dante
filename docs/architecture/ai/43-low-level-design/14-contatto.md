# H14 · Proattività e attenzione · Specifiche

**Decisione di superficie B12.** Per le iniziative facoltative la consultazione privata avviene nella [Home](../../../frontend/home/suggestions.md#superfici). «Per te» ospita le opportunità informative, «In evidenza» le proposte concrete. Le [autorizzazioni](../../../frontend/home/suggestions.md#impostazioni) sono indipendenti dagli avvisi concordati. La dicitura pannello privato per H05 conserva il significato seguente.

**Profilo H05.** Il pannello privato corrisponde al [centro Notifiche globale](../../../frontend/app-shell/notifications.md). La conferma esplicita avviene in Monitoraggi. Le risposte di presa in carico presuppongono la conferma e il commit del servizio.

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#iniziativa-canali) · [Architettura](../42-high-level-design/14-proattivita.md) · [Fonti e codice](../42-high-level-design/10-14-evidenze.md#h14) · [Scenari](10-14-accettazione.md#ac14) · [Revisione](10-14-revisione.md)

**22 dicembre 2026 · Contratti logici.** Queste specifiche estendono la progettazione oltre il caso [C05-01](05-contratti.md#c05-01). Il canale H05 resta il pannello privato. Invii esterni, finestre ricorrenti e notifiche spontanee sono profili distinti da qualificare.

<a id="c14-01"></a>

## C14-01 · Contratto di osservazione

| Profilo | Richiede | Cosa si può promettere |
|---|---|---|
| Alla visita | Lettura aggiornata e regola di esposizione. | Situazione osservabile alla visita. |
| A un istante | Scadenza, fuso, politica di cambio data, canale e comportamento tardivo. | Passaggio specifico nei limiti del canale concordato. |
| Stato campionato | Fonte interrogabile, intervallo di verifica ammissibile e titolo a continuare. | Condizione vera in una lettura verificata. Possibili transitori non osservati. |
| Entrata in uno stato | Valore iniziale, transizioni ordinate e recuperabili o semantica dichiaratamente limitata ai campioni. | Cambiamento osservato con il grado di copertura concordato. |
| Persistenza per una durata | Inizio e fine verificabili, copertura degli intervalli e regola per segnali mancanti. | Continuità solo se dimostrabile. Due estremi veri non bastano. |
| Ogni occorrenza | Identità di periodo o evento, ordine, recupero di buchi, scadenze e politica per ritardi. | Esiti separati per le occorrenze effettivamente coperte. |

Una fonte corrente recuperata dopo un’interruzione può tornare utile per rispondere «è libero adesso?». Non ricostruisce tutti gli istanti in cui si era liberata. Se la persona chiede la prima apparizione assoluta, rifiutare quella garanzia o concordare prima dell’ammissione una variante osservabile.

Il [controllo di continuità](../../../../apps/backend/src/dante/modules/intelligence/application/attention.py) ammette intervalli attestati per la stessa condizione e già noti. Un punto non copre il tratto fino alla lettura seguente. Un buco di un microsecondo impedisce di affermare la continuità. Il campionamento H05 non genera questi intervalli.

Per una verifica puntuale `observed_at` usa solo fatti già noti, relativi alla condizione richiesta, che attestano l’istante esatto o un intervallo che lo comprende con fine esclusa. Due fatti applicabili in conflitto lasciano l’esito ignoto. Confrontare istanti assoluti anche nell’ora ripetuta. La conoscenza tardiva di un fatto non concede un titolo al contatto.

Per ricostruire gli ingressi con `recovered_entries` il proprietario fornisce lo stato iniziale e l’ultima posizione inclusa di uno storico ordinato e recuperabile. Esigere stessa condizione ed epoca, valori noti al momento della lettura, posizioni contigue e tempi effettivi non decrescenti. Una ripetizione identica conta una volta. Con lacune o versioni discordanti sospendere la conclusione fino a una nuova lettura completa. Restituire solo i passaggi da falso a vero. Un elenco vuoto su base completa è distinto da un esito ignoto.

<a id="c14-02"></a>

## C14-02 · Identità, revisione e novità

Applicare due verifiche distinte. Prima stabilire se è ammessa la [nuova iniziativa](cicli-automazioni.md#classi), poi verificare la novità dell’occasione. L’aggiornamento della card e la sua lettura non rinnovano da soli nessuno dei due presupposti.

`Opportunity` porta origine, titolare, destinatario, scopo, tema, bersaglio, chiave di occasione, revisione del contenuto, differenza materiale, basi e termini. Assegnare chiavi canoniche dai proprietari, senza includere prompt, modello, ID della notifica, dispositivo o istante del ritentativo.

**Controllo dei ritorni.** Per entrambe le destinazioni silenziose confrontare i riferimenti di causa con le identità delle schede già pubblicate e le loro revisioni correnti per account e persona. La verifica comprende gli altri temi e precede deduplicazione, soglia per fonte e ordinamento. Ripeterla dopo il calcolo prima di conservare o pubblicare una preparazione. Una corrispondenza esclude l’iniziativa anche se una fonte la descrive come visita o variazione esterna. L’assenza di una corrispondenza lascia intatti tutti i requisiti sull’origine. I riferimenti indiretti richiedono la [discendenza certificata](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-09) del produttore. Una copia con un nuovo identificativo non diventa un evento indipendente.

- **Avviso unico.** Identità del mandato autonomo e una sola occasione nel suo ambito. Modifica del termine o del testo non ripristina il limite. Un nuovo incarico separato richiede intenzione distinta.
- **Riepilogo periodico.** Identità della serie, destinatario e periodo logico assegnato dalla politica civile. Definire cosa accade nel cambio di zona o nell’ora ripetuta. Una revisione non deve creare due periodi già coperti. Al cambio di regola conservare un confine esplicito tra vecchio e nuovo calendario.
- **Suggerimento facoltativo.** Tipo di opportunità, obiettivo o oggetto, destinatario e periodo pertinente. Collegare rilevazioni indipendenti della stessa opportunità. In caso di fusione incerta evitare invii concorrenti e mantenere separate le identità di dominio.
- **Soppressione.** Può avere portata maggiore della singola occasione. Un rifiuto del corso vale anche sulla fonte duplicata secondo il controllo scelto. Un divieto per argomento prevale sulle nuove edizioni finché attivo.

Separare aggiornamento di presentazione, correzione di fatto e variazione che cambia la decisione possibile. Per il corso la comparsa di una seconda finestra valida da 70 minuti può cambiare il numero minimo di sedute. Una differenza di grafica o l’aggiornamento della data di indicizzazione non lo cambia. Anche una variazione materiale non rinnova un avviso unico consumato o un tema disattivato.

**Periodo civile.** Il proprietario assegna l’ordinale stabile della serie, gli estremi risolti e il confine già coperto. `periodic_digest` richiede la posizione finale inclusa e intervalli conclusi contigui. Il primo intervallo della nuova regola dichiara regola e fuso sostituiti. Confrontare gli estremi come istanti, anche nel passaggio ripetuto. L’identità del periodo usa serie e ordinale. Mantenerla nelle revisioni prima di applicare l’arbitraggio e la ricevuta per destinatario. Questo controllo interno non stabilisce frequenza, fuso o politica di risoluzione e non avvia un riepilogo.

**[Ripresa del produttore locale](../../../workstreams/44-implementation-plan/registro.md#fonti-settimana).** Sotto protezione del titolare, [observe](../../../../apps/backend/src/dante/modules/watches/progress.py) chiede al lettore autorizzato uno storico a partire dall’ultima posizione verificata. In assenza di cursore esigere un’origine attestata. Per avanzare occorre continuità di posizione e confine nella stessa storia. Accettare la ripetizione dell’ultimo lotto solo a parità di contenuto canonico e ricalcolare l’ammissibilità temporale. Rileggere la fonte prima di concludere la transazione. Una lacuna, una revoca o una correzione incompatibile lasciano intatto il prefisso precedente. Conservare solo i [riferimenti di avanzamento](../../../database/dictionary/tables/attention_progress.json). Il produttore conserva la responsabilità di fornire lo storico e attestare i suoi confini.

Per prenotare un’occasione di quel periodo, `reserve_period` verifica nuovamente disponibilità della fonte, autorità, ultimo lotto e appartenenza dell’occasione sotto la stessa protezione del budget, prima e dopo la scrittura. Il cursore di osservazione non costituisce ricevuta di consegna. Per l’avviso unico la ricevuta resta vincolante anche se la scheda cessa di essere visibile e il permesso di esposizione viene poi ripristinato.

<a id="c14-03"></a>

## C14-03 · Esempio di profilo successivo a H05

Dopo chiarimento, accettazione e controlli, il compilatore potrebbe produrre il seguente oggetto parziale. Nessun campo sostituisce la ricevuta server o i diritti verificati.

```json
{
  "v": 1,
  "contract": "two_daytime_sessions",
  "mandate_ref": "m7",
  "revision": 1,
  "initial": "verified_false",
  "observation": "sample_current_state",
  "problem": "eng-week@4",
  "constraints": {
    "active_minutes": 120,
    "session_count": 2,
    "allow_evening": false,
    "allow_existing_moves": false
  },
  "surface": "private_panel",
  "publish_before": "2027-01-15T14:00:00+01:00",
  "zone": "Europe/Rome",
  "max_publications": 1
}
```

Il riferimento al problema fissa scopo e metodo. Le disponibilità devono essere rilette alle nuove revisioni. Dichiarare quali cambiamenti si possono assorbire e quali obbligano a sospendere e chiarire, per esempio abbandono del corso, nuova durata obbligatoria o metodo sostituito. Se la condizione è già vera all'ammissione, dare il risultato corrente e non assumere un mandato per un futuro «ritorno» senza definire la nuova transizione. Se è ignota, evitare di registrarla come falsa.

**Differenza rispetto a H05.** Restano valide presa in carico, esclusione dei worker superati e pubblicazione unica. Cambiano la condizione di dominio, il costo di osservazione, il certificato di H13 e il vincolo di autorizzazione sulle fonti. Il profilo H07 attuale non deve accettare campi ignoti per simulare questa estensione. Occorrono una versione dedicata e verifica delle capacità prima di offrire il monitoraggio.

**[Prova interna su PostgreSQL](../../../workstreams/44-implementation-plan/registro.md#piano-condizionale).** Il [servizio dedicato](../../../../apps/backend/src/dante/modules/watches/plan_watch.py) riceve dal titolare scopo, finestre, dose, metodo, fuso, limite, cadenza e capacità. Il contratto v1 usa un problema finito completo senza spostamenti, prenotazioni o itinerari. Il primo istante ammesso è successivo o uguale al limite di pubblicazione. Le sole variazioni assorbibili sono occupazioni personali e indisponibilità documentate entro le finestre. Per un cambio di termini o di storia interrompere il controllo e ottenere una nuova autorizzazione. Il campione mancante non attesta un esito negativo.

Il produttore deve risolvere la condizione e fornire una conferma indipendente corrispondente all’offerta. La [posizione](../../../database/dictionary/tables/plan_watch.json) viene riservata prima del calcolo, che si svolge fuori transazione. Una posizione interrotta non prova continuità. Rileggere fonte, calendario e mandato prima della pubblicazione, serializzata con lo stop. Alla consultazione verificare solo le collocazioni originarie, con sessione corrente. Nessuna adozione implicita o ripubblicazione. Il contratto non abilita acquisizione da Home, pianificazione periodica in esercizio o trasporto esterno.

<a id="c14-04"></a>

## C14-04 · Quando vale ancora la pena agire

Per gli avvisi condizionali distinguere [scadenze delle verifiche e singola pubblicazione esigibile](raccordi.md#misure). La mancata osservazione di una finestra non è una prova di indisponibilità continua.

Separare tempo dell’evento, disponibilità della fonte, osservazione, decisione, registrazione, consegna, visibilità, azione umana e fine di utilità. Definire `deadline` con il passaggio a cui si riferisce. Per il pannello H05 vale la decisione logica prima del limite, efficace se la transazione conclude con successo. Non promettere che il dispositivo abbia mostrato la card entro quell'istante.

Per un obiettivo di decisione utile entro U riservare tempo di scelta e di esecuzione. Dalla scadenza del passaggio richiesto sottrarre, una sola volta lungo il percorso critico, ritardi di osservazione, coda, lettura, pianificazione e pubblicazione. Usare limiti garantiti per promesse forti. Percentili empirici servono a obiettivi statistici, senza sommarli come se bastassero a garantire il percentile finale. Se i margini sono ignoti o negativi proporre una promessa più debole prima dell'accettazione.

**[Calcolo del margine](../../../workstreams/44-implementation-plan/registro.md#tempo-attenzione).** Nel [motore locale](../../../../apps/backend/src/dante/modules/intelligence/application/attention.py) `Timing` distingue pubblicazione, accettazione, consegna e visibilità. La fonte indipendente deve attestare proprio il passaggio richiesto. Per una scelta umana richiedere la visibilità. Il chiamante fornisce i limiti garantiti dei due tratti critici separati dalla prenotazione, al netto dell’attesa di campionamento. Le fasi parallele indipendenti incidono secondo il cammino più lungo. Valori mancanti, negativi o uno scarto fra orologi oltre il margine impediscono la promessa.

In ammissione `admit_timing` comprende l’attesa fino alla lettura e il lavoro ancora da svolgere. Un esito favorevole indica quando ricontrollare. Non crea un mandato. Alla prenotazione sottrarre dalla scadenza assoluta solo scelta, azione, tratto successivo e margine. Il tempo già trascorso compare nella lettura dell’orologio server. La quiete copre anche l’ultimo istante possibile di esposizione nel tratto successivo. Se il primo intervallo disponibile è insufficiente, sospendere in assenza di una nuova base. Senza una garanzia temporale qualificata rimane il solo limite logico interno, senza deduzioni sul dispositivo.

**Esempio su carta.** Occasione disponibile alle 09.20, scadenza 09.30, quattro minuti per decidere e uno per concludere. Per ottenere visibilità entro le 09.25 restano cinque minuti. Con ritardi massimi ipotetici sequenziali di 30, 40 e 20 secondi restano 210 secondi per la distanza fra letture, assumendo che tutti gli altri ritardi siano coperti. Un controllo ogni cinque minuti non soddisfa quel caso. Se il canale conferma solo la consegna al provider, neppure una cadenza più frequente garantisce la visibilità.

Per una quiete che attraversa mezzanotte calcolare la prossima finestra ammessa nella zona della politica. Gestire l’ora saltata e quella ripetuta con il dominio. Se manca un’interpretazione certa, preferire non interrompere. Alla ripresa rivalutare lo stato. Non inviare arretrati divenuti inutili. Un avviso che richiede consegna durante un divieto già noto va chiarito all'accettazione.

Nel [pannello locale](../../../../apps/backend/src/dante/modules/watches/suggestions.py) la scrittura può attendere anche dopo l’ultima lettura. Quando si registrano schede, rileggere orologio, autorità e fonti dopo la scrittura SQL prima del commit. Se la vista è scaduta o superata, annullare il lotto e restituire la vista senza schede. Alla visita seguente valutare di nuovo le opportunità. Per la prenotazione interna ripetere il controllo di ammissibilità dopo la scrittura. Applicare la quiete anche al primo istante consentito dopo concentrazione e limiti di frequenza. [Prova di contesa](../../../workstreams/44-implementation-plan/registro.md#criteri-vigenti).

Confrontare per istante anche il rinvio della persona, il termine della proposta e la fine della concentrazione nelle autorizzazioni rilette. Durante l’ora ripetuta due indicazioni di orologio identiche possono limitare due permessi diversi. Su un orario civile inesistente sospendere il passaggio.

**Tempo di consegna.** Per le [offerte del pannello](../../../../apps/backend/src/dante/modules/watches/panel.py) calcolare la prima verifica utile dopo l’attesa per le teste di conversazione. Se la prima verifica cade sul termine escluso, omettere l’offerta. La conferma richiede comunque la propria verifica. L’apertura di una notifica riguarda solo la scheda visibile indicata. Dopo la scrittura verificare di nuovo autorizzazione temporale, sessione e visibilità. Se la transazione fallisce la scheda resta da leggere. La lettura di un fatto storico può sopravvivere al termine dei controlli, nei limiti del permesso corrente.

<a id="c14-05"></a>

## C14-05 · Arbitraggio e budget

`decide(opportunity, current_policy, current_basis, attention_state, now)` restituisce una decisione motivata. Il lavoro può rimanere attivo anche se una singola osservazione non porta a nessun contatto.

Per i suggerimenti silenziosi riconciliare il problema effettivo e l’eventuale adozione del metodo prima di accorpare le fonti. A parità di occasione, una discordanza nei vincoli o nella revisione sospende la proposta. Per il calcolo del lotto usare un solo termine monotono, inclusi attesa del worker e controllo del risultato. Un lotto scaduto non pubblica i primi risultati parziali.

| Esito | Condizione | Conseguenza |
|---|---|---|
| DROP | Oggetto superato, divieto persistente o termine trascorso. | Chiudere la singola occasione. Applicare separatamente lo stato dovuto al mandato. |
| RECHECK | Fonte temporaneamente incerta o cambiamento durante la lettura. | Pianificare rilettura utile entro termine, altrimenti dichiarare il limite. |
| DEFER | Quiete, rinvio, sessione attiva o budget temporaneamente esaurito. | Conservare la prima nuova verifica utile se consentito. |
| PANEL | Pannello ammesso e contenuto valido. | Pubblicazione o aggiornamento coerente con identità e limite. |
| DIGEST | Più opportunità compatibili e ancora utili alla data prevista. | Aggregare riferimenti e ricontrollarli prima della presentazione. |
| INTERRUPT | Canale attivo, urgenza utile, facoltà esplicita, novità e budget riservato. | Passare al singolo percorso di consegna autorizzato. |

Ordine di valutazione proposto per iniziative facoltative.

1. Verificare revoche, destinatario, contenuto, visibilità, scadenza e novità prima di competere per il budget. Il beneficio atteso non supera un divieto.
2. Dedicare code e capacità distinguibili ai mandati espliciti. Quando due obblighi entrano in conflitto con limiti condivisi, governare in ammissione oppure dichiarare la limitazione. Non sopprimere una promessa già accettata come se fosse pubblicità.
3. Per persona e tema considerare limite su finestra mobile, intervallo minimo dall’ultima interruzione, rinvii e prenotazioni ancora incerte. Contare una sola volta il medesimo contatto. Usare orologio server e stato condiviso tra dispositivi. Le soglie sono dati di politica versionati. Politica assente implica nessuna interruzione facoltativa.
4. Fra candidati ammessi ordinare per ultima opportunità utile, beneficio verificabile e novità. A parità usare ordine stabile e rotazione fra temi per evitare saturazione. Accorpare opportunità con uguale decisione e scadenza compatibile. Preservare i limiti di visibilità di ogni voce.
5. Serializzare la prenotazione contro lo stesso stato di attenzione e le dimensioni coinvolte in ordine stabile. Due worker non devono entrambi vedere l’ultimo posto libero. Prima dell'uscita ricontrollare dopo l’attesa. Se il fallimento è certamente precedente all’invio liberare la prenotazione. Se è ambiguo mantenerla prudenzialmente contabilizzata fino alla riconciliazione o alla fine del relativo intervallo, conservando il blocco contro duplicati dell'occasione.

**[Arbitraggio interno](../../../../apps/backend/src/dante/modules/watches/attention_budget.py).** `reserve_next` chiede al produttore un lotto immutabile con limite esplicito, sotto il blocco del titolare. Rifiutare l’eccedenza senza troncare il confronto. Escludere prima della competizione le origini disattivate, i destinatari diversi, le schede già pubblicate, le cause riconducibili alle loro identità o revisioni e i posti già consumati. La certificazione degli antenati indiretti resta al produttore. Una discordanza tra copie sospende la singola occasione. Politiche incompatibili sul limite personale condiviso o sullo stesso tema sospendono l’arbitraggio.

Per ogni occasione calcolare il primo istante ammissibile nello stesso storico di utilizzo. Tra quelle pronte usare prima il termine effettivo più vicino, poi il beneficio maggiore. A parità ripartire dal tema successivo all’ultima prenotazione ancora contabilizzata e applicare l’ordine stabile. Senza candidati pronti restituire il primo rinvio utile, se esiste. `reserve` usa lo stesso percorso con una sola proposta. `reserve_period` vi aggiunge la prova dello storico civile. Prima e dopo SQL riesaminare autorità, termine e ordine del lotto. Un cambio di vincitore annulla la scrittura. Nessuna sostituzione implicita o consegna automatica. Il deposito H05 mantiene la propria capacità.

<a id="c14-06"></a>

## C14-06 · Effetto e recupero

Per la card H05 rispettare [T1–T4](05-esecuzione.md#concorrenza). In una transazione scrivere card, ricevuta e PUBLISHED previa verifica di revisione, generazione, stato, controllo su nuove occupazioni e tempo attuale. Se la card non è più visibile, la ricevuta impedisce una nuova emissione. La rimozione della card non riapre ACTIVE. Se un calcolo oneroso avviene fuori transazione, al rientro verificare tutte le dipendenze che possono rovesciarlo, comprese le fonti che avrebbero potuto aggiungere vincoli.

Per canali esterni futuri distinguere `intent → attempt → accepted | rejected | unknown`. Delivery, esposizione, apertura e azione sono eventi separati con prova e disponibilità specifiche per canale. Inserire localmente intenzione e outbox nella stessa transazione ove supportato. Prima dell’invio ricontrollare revoca, destinatario, termine, autorizzazione e prenotazione. Usare la stessa identità logica per ogni ritentativo ammesso, con ID di tentativo distinto. Una lease protegge l’avanzamento locale. Un servizio remoto non consapevole della lease può ancora accettare una richiesta già partita.

- Dopo timeout, consultare la ricevuta o lo stato remoto se disponibili. Ripetere solo se la capacità di deduplica è ancora valida per l’intero intervallo oppure se il mancato effetto è certo. In caso contrario conservare esito ignoto e non passare automaticamente a un secondo canale.
- Una notifica sostituibile può invitare il client a sincronizzare il pannello. Non costituisce una garanzia di ricezione singola. Sulla schermata bloccata preferire un richiamo generico quando consentito. Rivalidare il contenuto all’apertura.
- Alla revoca interrompere nuove uscite. Se un effetto era già stato accettato esternamente, distinguere tentativo di ritiro, esito e limiti. Nessuna promessa di cancellare quanto è già stato letto.
- Dopo ripristino riallineare stato delle pubblicazioni, esclusioni, mandati e invii incerti prima di riattivare la coda. Un ripristino che perde le ricevute non rende sicura una ripetizione.

**[Inventario dei piani](../../../workstreams/44-implementation-plan/registro.md#ripresa-piano).** Al recupero confrontare separatamente gli incarichi su un intervallo e quelli su un piano, anche se hanno lo stesso riferimento. Conservare le prove di pubblicazione e gli stop successivi alla copia. L’esito del confronto è storico e non abilita la coda.

**[Confronto dell’attenzione](../../../workstreams/44-implementation-plan/registro.md#ripresa-attenzione).** Leggere le decisioni e i cursori dell’intero titolare solo quando tutte le sue epoche sono isolate. Includere temi disattivati, rinvii e scarti. Per ogni posizione preesistente esigere la stessa decisione o un avanzamento compatibile. Uno scarto o un’accettazione restano definitivi. Per uscire dall’incertezza occorre correlare entrambe le versioni al tentativo originario. Nessuna riattivazione dal solo confronto.

**Ricevuta interna senza deduplicazione.** Nel [registro dell’attenzione](../../../../apps/backend/src/dante/modules/watches/attention_budget.py) distinguere chiave dell’occasione, revisione del tentativo riservato e revisione del suo esito. Dopo una risposta persa conservare il blocco, anche se il primo processo è caduto prima di registrare l’incertezza. Il proprietario può attestare un esito tardivo soltanto per la stessa chiave e lo stesso tentativo. Una seconda ricezione dello stesso esito non sposta l’orologio. Una prova certa di mancata accettazione consente un nuovo arbitraggio, subordinato alle autorizzazioni e al tempo residuo. Non riaprire automaticamente prenotazioni storiche prive di correlazione. [Verifica locale](../../../workstreams/44-implementation-plan/registro.md#ricevuta-interruzione). Il canale esterno rimane fuori dal profilo attivo.

<a id="c14-07"></a>

## C14-07 · Risposta della persona e governo dell’attenzione

Prima di attivare o modificare le origini di un tema applicare anche il controllo di [lettura per scopo](../../personal-knowledge/46-personal-knowledge-lld/01-contratti.md#lettura-scopo). Sotto lo stesso blocco del titolare verificare la versione delle impostazioni e del catalogo. Se il catalogo usa contributi personali, pausa o generazione superata impediscono di registrare il permesso. Conservare la possibilità di spegnere il tema. Le fonti indipendenti restano utilizzabili secondo le proprie autorizzazioni.

Nel [servizio dei suggerimenti](../../../../apps/backend/src/dante/modules/watches/suggestions.py) completare anche la scrittura dell’ultima origine prima della verifica finale. Per «Più tardi» controllare che il tema sia attivo e riconfermare catalogo, facoltà e istante futuro dopo l’attesa SQL. Se il rinvio decade, annullare la modifica mantenendo la versione precedente. «Scarta» e la disattivazione restano disponibili senza richiedere di poter mostrare nuovamente il contenuto.

| Segnale | Stato da cambiare | Cosa rimane invariato |
|---|---|---|
| Apri o chiudi | Stato di consultazione se osservabile e ammesso. | Preferenze e risultato dell’attività. |
| Più tardi | Termine di sospensione, con nuova verifica a quel momento. | Nessun nuovo avviso unico automatico. Se la persona chiede un nuovo promemoria, creare un mandato distinto e visibile. |
| Scarta questa proposta | Soppressione della stessa occasione e contenuti equivalenti sulla medesima base. | Interesse generale e impegni già presi. |
| Non suggerire questo tema | Controllo persistente se sostenibile, disattivazione delle iniziative pertinenti e rivalutazione del pendente. | Le attività esistenti non vengono cancellate. Rendere esplicito se un mandato separato resta attivo. |
| Ferma l’avviso | Stop serializzato con l'eventuale pubblicazione e riscontro dell'esito. | Le vecchie card già registrate non sono mai descritte come non inviate. |
| Cancella la chat | Regola concordata di H09 per ipotesi e derivati. | Un incarico autonomo valido rimane accessibile separatamente. Se perde una premessa indispensabile, fermare il passaggio dipendente. |

Rileggere autorizzazioni, fonti e soppressioni in gruppi limitati per titolare e tipo. Ripetere i controlli alla ripresa del blocco dopo il calcolo. In [opportunities](../../../../apps/backend/src/dante/modules/watches/opportunities.py) contare una sola causa per riga respinta alla prima verifica fallita, senza etichette personali. Verificare l’ambito prima delle cause specifiche. Contare a parte le occasioni distinte escluse per conflitto e quelle oltre la capienza del lotto. Le valutazioni si ripetono fra preparazione e visita. Per lo stato delle pubblicazioni usare il registro persistente. Una pubblicazione locale non dimostra l’esposizione sul dispositivo.

Per la diagnosi separare occasioni idonee, bloccate per causa, pubblicazioni logiche, interruzioni effettivamente osservabili, esiti ignoti, duplicati e decisioni arrivate in tempo. Distinguere utilità dichiarata, revoche e azioni successive. Per «opportunità perse» usare solo finestre con fonte di riferimento adeguata. Il sistema che campiona non conosce il numero esatto di tutti i transitori mancati.

**Raccordo con H15–H18.** Per una nuova richiesta di modifica dopo la segnalazione consultare [C15-04](15-mandati.md#c15-04) e [C16-04](16-ripresa.md#c16-04). Il mandato monouso già consumato non copre la pubblicazione successiva.

**Raccordo con H19–H22.** Per ultima partenza utile, capacità già impegnata e conteggio dei controlli consultare [C21-03](21-capacita.md#c21-03) e [C22-07](22-risorse.md#c22-07).
