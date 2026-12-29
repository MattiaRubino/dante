# DANTE · Chat generale nella Home

**Risposta e iniziativa.** La risposta diretta rimane nel turno. Le proposte e le scoperte autonome hanno [riquadri dedicati](suggestions.md#superfici) fuori dalla conversazione. Gli avvisi richiesti restano in [Notifiche](../app-shell/notifications.md).

**Agenda e preferenza insieme.** Con «Crea evento Incontro domani alle 11 per 30 minuti. Ricordati che per Inglese preferisco 45 minuti» la chat distingue le due richieste. Se Inglese è identificata e la preferenza è ammessa, Dante registra i 45 minuti anche quando le 11 sono occupate. Se l’orario è libero, mostra nello stesso turno l’anteprima dell’evento. «Confermo» o «No» valgono solo per l’evento. Se manca un dato per la preferenza, il comando di agenda indipendente resta disponibile. Vedi [ammissione e risposte](../../architecture/ai/43-low-level-design/09-ammissione.md#c09-04).

**Solo agenda.** Se aggiungi «ma non salvare le mie preferenze» a un comando di agenda completo, Dante mantiene l’anteprima e la conferma previste. La scelta tra due piani in quella richiesta resta esclusa dall’apprendimento. Le impostazioni del profilo restano invariate. Se le due parti dipendono l’una dall’altra, Dante sospende l’operazione.

**Contratto della superficie Home.** La [nuova architettura AI](../../architecture/ai/README.md) e il [contratto di integrazione](../../architecture/ai/43-low-level-design/chat-home.md) disciplinano l’evoluzione. La [mappa B00](../../workstreams/44-implementation-plan/b00.md) distingue candidato, progetto e prove mancanti. Le sezioni 1.3 documentano le due viste e il collaudo di quella revisione. La qualificazione personale rimane da svolgere.

## Una frase con più informazioni

Per un’intenzione di oggi e un orario di pranzo esplicito, Dante può chiederti se vuoi cercare uno spazio prima del pasto. L’attività è quella che hai indicato. Valgono sia «Pranzo alle 13:27, oggi voglio dipingere» sia «Oggi voglio andare a correre, mangio alle 12 e ho comprato una macchina fotografica». Il turno lascia invariati agenda, spese e preferenze. L’acquisto non dimostra che la fotocamera sia ancora disponibile. La precisazione immediata «Era un regalo» riguarda solo la conversazione. Il divieto sugli acquisti in [Conoscenza personale](../app-shell/memory.md) impedisce di ricavare l’episodio anche in questo caso. La cronologia resta separata.

«Ogni martedì pranzo alle 13» indica un’abitudine. «Martedì pranzo alle 13» può riferirsi a una sola giornata. La distinzione vale per tutti i giorni della settimana e per i sei [orari abituali](../app-shell/memory.md). Se chiedi un orario per un giorno e un luogo, Dante confronta le due informazioni. Se una manca chiede l’orario, se sono diverse chiede quale usare. Se scrivi una frase come esempio da tradurre, Dante risponde alla richiesta di traduzione.

Puoi indicare più orari abituali nello stesso messaggio. Puoi anche scrivere gli orari e una preferenza su righe diverse, con una frase completa per ciascuna voce. Per esempio, «A casa mi sveglio alle 7 e in ufficio pranzo alle 13» salva due voci distinte. Dante risponde una volta con «Terrò conto di questi orari quando sono pertinenti». Se indichi due orari diversi per la stessa abitudine nello stesso contesto, Dante chiede «Quale orario devo usare? Non ho salvato questi orari». Le voci precedenti restano invariate. Un «non salvare questo» nello stesso messaggio vale per tutto il gruppo. Se Dante riconosce un orario abituale ma non sa a quali condizioni applicarlo, può fermarsi senza inoltrare il testo al modello. Puoi [ritirare la dichiarazione appena fatta](../app-shell/memory.md#cambiare-idea).

Puoi correggere un orario e poi indicarne altri nello stesso messaggio. Se ne citi diversi, specifica a quale abitudine e a quale situazione si riferisce ogni correzione. Dante salva insieme i valori finali verificati.

Se Dante ha appena salvato una preferenza per una sola attività o serie, puoi riprenderla nella stessa chat. Per esempio, dopo «Per Cucito preferisco 45 minuti» puoi scrivere «Per la stessa attività preferisco la mattina». La durata resta di 45 minuti. Puoi anche riferirti alla stessa serie. Se indichi una routine, Dante può riprendere solo una routine. Se la prima preferenza è stata rimossa o sostituita nel frattempo, il riferimento da solo non basta. Per consultare o cancellare una preferenza indica il titolo esplicitamente.

Nello stesso messaggio puoi anche indicare gli orari abituali. Se Dante riesce a verificare solo l’orario, può salvarlo separatamente. Se ritiri subito il messaggio, Dante ripristina i dati precedenti ancora disponibili e conserva eventuali modifiche successive fatte nel Profilo.

Puoi anche indicare una regola e un’eccezione per la stessa attività in una sola frase. Per esempio, «Per la stessa attività preferisco 45 minuti la sera, ma questa settimana preferisco 30 minuti la mattina». Finita la settimana tornano a valere i 45 minuti e la fascia serale.

Puoi scrivere «Non memorizzare quello che sto per dirti» come messaggio a sé. Dante esegue il comando in silenzio. Il messaggio successivo nella stessa chat resta nella cronologia, escluso dalla conoscenza personale, dalle deduzioni e dalle sintesi. Se contiene anche una domanda o una richiesta indipendente per il calendario, Dante può comunque risponderti o mostrarti l’anteprima. Dal messaggio seguente valgono di nuovo le regole ordinarie. Un turno completato in silenzio mostra soltanto il messaggio della persona. Un errore o un’interruzione mantiene la segnalazione prevista.

<a id="presentazione-piani"></a>

## Riferimento alla lista dei piani

Quando la superficie Web supporta le alternative numerate, la risposta alla finestra della chat può includere l’ordine dei piani e la revisione della proposta attiva. Il client richiede la funzione con un identificatore opaco per la superficie. Il server ricontrolla il profilo e omette il manifesto nelle pagine storiche, sulle chat archiviate e nelle sessioni estranee alla proposta.

Home rende l’intero documento Markdown, verifica nell’ordine le intestazioni dei piani e segnala la presentazione quando il documento entra nell’area visibile della scheda attiva. Il riscontro descrive la disponibilità tecnica della pagina intera. Non dimostra che la persona abbia letto ogni riga. L’apertura, il recupero del testo e la lettura della chat mantengono effetti distinti.

«Confermo piano 2» richiede il riscontro della stessa superficie per quella revisione. Dopo la risoluzione della posizione il server controlla ancora il calendario e le autorizzazioni. Un errore del riscontro blocca l’uso della posizione, senza invii automatici. La cancellazione della chat elimina le ricevute di presentazione. Il [registro H08](../../workstreams/44-implementation-plan/registro.md#presentazione-home) mantiene separati i casi in linguaggio libero e vocali ancora aperti.

Se hai scelto un fuso nella Timeline diverso da quello del dispositivo, l’anteprima mantiene il fuso scelto. Se alla conferma il fuso è cambiato, Dante ti mostra lo stesso istante nei due fusi e chiede quale orario vuoi usare. Le date possono essere diverse. Per le serie le differenze possono variare con il cambio dell’ora. L’agenda resta invariata. Per applicare la modifica serve una nuova anteprima.

### Chiarimenti nella conversazione

- Se «Preferisco la seconda» può riferirsi a elenchi diversi, Dante chiede quale intendi. Quando riconosce due temi distinti che può nominare, può chiederti «Intendi la seconda proposta per il corso o quella per la palestra?». Negli altri casi chiede quale elenco intendi senza anticipare titoli privati.
- Puoi rispondere subito indicando il tema che avevi scritto, per esempio «Quella della stampa 3D». Per «Preferisco la proposta 8» Dante cerca l’ottava voce. Può citare una voce breve se il tema identifica un solo elenco numerato completo nello stesso ramo. Se mancano elementi o hai aggiunto condizioni che la citazione da sola non risolverebbe, chiede un riferimento più preciso. La citazione lascia l’agenda invariata.
- Per un piano settimanale attivo, «Preferisco la seconda» indica una preferenza. Dante controlla l’ordine presentato nella scheda, il calendario e i vincoli. Se l’ordine è incerto ripresenta le opzioni verificabili senza attribuire una scelta. Per applicare il piano serve la conferma numerata sulla nuova anteprima.
- Se un impegno occupa davvero uno degli intervalli scelti, Dante chiede se cercare un’alternativa simile. «Sì» richiede una nuova ricerca con i vincoli originali, «No» chiude la domanda. Una revisione superata senza sovrapposizione accertata richiede una nuova anteprima senza dichiarare occupato l’orario. Un riferimento relativo che ha cambiato giorno richiede una nuova richiesta.

Il chiarimento usa i messaggi della chat. Nessuna nuova azione grafica, notifica o modifica automatica.

### Ricerca per titolo nella Timeline

Se specifichi attività, livello, luogo e giorno corrente, Dante cerca questi elementi nei titoli della tua agenda. Per esempio, «Posso fare arrampicata per principianti a Trento oggi?» può recuperare «Arrampicata principianti Trento». Un altro sport nella stessa città non basta. La ricerca è letterale. Se cerchi «Linea 3» al livello 3, la cifra nel nome da sola non basta a confermare il livello nel titolo. Il nome di un’attività non deve appartenere a un elenco predefinito. Il risultato non certifica l’idoneità personale né la disponibilità di posti.

Se chiedi «Posso seguire un corso B2 oggi a Torino?», Dante cerca il livello e la città nei titoli dei corsi di oggi nel fuso dell’agenda. Mostra gli eventuali orari identificabili e chiede «Che livello hai e dove ti trovi oggi?». La lingua che hai indicato nel Profilo non certifica il tuo livello. La città del Profilo non dice dove sei oggi. La domanda non aggiorna il profilo, non avvia una prenotazione e non autorizza spostamenti. La ricerca riguarda la tua Timeline, senza catalogo esterno.

### Corsi nella Timeline

«Quali corsi ho il 2027-01-15?» cerca voci riconoscibili dal titolo come corsi, lezioni o laboratori. La lista numerata ammette una o due voci con orari verificabili. «In ordine inverso» produce una vista distinta. Se esistono più liste, cita una voce della risposta che intendi. Quando tutte riguardano lo stesso giorno e lo stesso fuso, Dante può anche mostrarti di nuovo le voci aggiornate. Se giorno o fuso sono incerti, ti chiede di indicare l’elenco. Una citazione della lista sul telefono conserva il suo ordine anche quando sul browser ne hai aperta un’altra. Se manca il riscontro, Dante mostra di nuovo le voci disponibili.

Modificare la domanda per ottenere una lista datata in una variante crea un elenco distinto. Se riprendi il ramo precedente, puoi citare soltanto le liste di quel percorso. I cambiamenti reali in agenda restano visibili da entrambi i rami.

Il riferimento serve solo al confronto. Una posizione seguita da un giorno della settimana richiede una vista di corsi pertinente per essere interpretata come scelta di una lezione. Dante ricontrolla la Timeline, indica eventuali sovrapposizioni e chiede i dati mancanti. Per un’altra data Dante cerca una sola occorrenza collegata alla stessa serie, anche per le attività generate da una routine. Un titolo uguale da solo non basta. «30 solo questa volta» e «Solo questa volta, 30 minuti» confrontano i minuti con la durata attuale. Durante la correzione di un’anteprima di calendario la durata vale invece per quella proposta e l’anteprima aggiornata richiede una nuova conferma. Le preferenze, gli appuntamenti e le prenotazioni restano invariati. La Timeline non dimostra posti liberi o prezzi.

<a id="preferenze-singola-risposta"></a>

**Preferenze per una sola risposta.** Puoi scrivere «Per questa risposta ignora le mie preferenze. Quale corso scelgo il 2090-03-17?» oppure «Cosa ho domani? Ignora le mie preferenze per questa risposta». Per queste letture locali Dante esclude le preferenze prima di cercarle. Alla domanda successiva valgono di nuovo le regole applicabili. Per sospendere il riuso anche nei turni seguenti scrivi «Sospendi la memoria».

«Quale corso scelgo il 2090-03-17?» confronta gli orari, riporta le preferenze applicabili e chiede i prezzi mancanti. Puoi rispondere, per esempio, «Il primo costa 19,90 euro, il secondo 35 euro». Dante associa gli importi all’ordine confermato dalla superficie, verifica che le voci siano ancora attuali e indica il risparmio. Se non può verificare l’ordine, ripresenta il confronto senza attribuire gli importi. I prezzi dichiarati restano nella conversazione e non diventano dati del catalogo.

### Sintesi tra chat

Ogni conversazione mantiene il proprio contesto. In **Account → Impostazioni → Memoria**, «Usa brevi sintesi delle altre chat» parte disattivata. Il comando «Sospendi la memoria» sospende anche le sintesi. Il menu della singola chat offre «Isola chat» e «Rimuovi isolamento». L’isolamento blocca le sintesi in entrata e in uscita. Il contesto della conversazione rimane locale. Le informazioni personali autorizzate appartengono all’account e valgono anche nelle chat isolate. Gestisci i dati da [Account → Profilo → Conoscenza personale](../app-shell/memory.md). Se scrivi «In ufficio pranzo alle 12», Dante può rispondere a «A che ora pranzo in ufficio?» in un’altra chat. L’orario viene ricontrollato sulla fonte quando si visualizza l’ultima risposta. Con due orari diversi applicabili allo stesso caso, Dante chiede quale usare. Le regole di memoria confermate separatamente mantengono i propri comandi.

Con «Usa brevi sintesi delle altre chat» attivo puoi chiedere «Riassumi l’altra chat, poi ti dico io». Se ci sono più chat ammesse, indica il titolo esatto tra virgolette, come in «Riassumi la chat "Studio"». La sintesi locale mostra fino a tre argomenti riconosciuti tra le ultime 64 interazioni del ramo corrente. Il vocabolario comprende corsi, agenda, studio, allenamento, viaggi, lavoro e cucina. La copertura è parziale. Le risposte, le citazioni, le proposte di memoria e le ricevute operative restano fuori. Non si eseguono vecchie istruzioni.

La sintesi è visibile soltanto come ultima risposta attiva. Una nuova lettura la calcola nuovamente dopo aver controllato permesso, revisione e disponibilità. Un cambio della fonte, l’archiviazione, la cancellazione o la pausa possono renderla indisponibile. La cronologia conserva un messaggio neutro e un riferimento alla versione. Nessuna trascrizione passa al modello.

### Orario e tempo registrato

Per [confrontare una quantità con un risultato registrato](../../workstreams/44-implementation-plan/registro.md#misure-home), indica la voce in agenda, il giorno e la misura, poi chiedi il totale. Per esempio «Per Lettura del 2026-01-07 ho letto 20 pagine, a quanto sono arrivato?». Se una sola voce e un solo obiettivo con la stessa unità hanno un risultato verificabile, ma il racconto potrebbe riferirsi a quel risultato, Dante chiede «Sono quelle già registrate o sono in più?». Con due voci omonime chiede quale appuntamento intendi.

Puoi mettere la domanda sul totale anche prima della misura. Se Dante chiede un chiarimento, rispondi nella stessa chat subito dopo la domanda. Puoi usare un pronome o ripetere la quantità che hai dichiarato con la stessa unità. Con «già registrate» vedi il totale salvato. Con «in più» vedi anche il totale calcolato, per esempio «40 pagine in tutto, di cui 20 pagine nel registro». Se specifichi già nella domanda che le 20 pagine sono comprese nel totale registrato o che sono in aggiunta a quel totale, Dante può rispondere direttamente. Nessuna delle due risposte registra nuove quantità. Il calcolo è visibile nell’ultima risposta finché Dante può verificarne la fonte nella sessione corrente. Se il dato cambia, Dante chiede di ricontrollarlo.

Puoi correggere la quantità subito dopo averla scritta. Con «Ho percorso 7 km, anzi 2 km» Dante considera solo i 2 km. Ripeti l’unità anche nella correzione. Se poi chiarisci che erano in più, il calcolo parte dal dato registrato. Una lettura corretta del contatore resta una lettura.

Se indichi il valore attuale o la lettura di un contatore, Dante ti mostra separatamente quanto dichiari e quanto risulta nel registro. Ad esempio «Valore attuale dichiarato: 75 kg. Valore registrato: 72 kg» o «Lettura dichiarata: 120 km. Lettura registrata: 100 km». Quando la frase lascia aperte entrambe le interpretazioni, Dante chiede «È una quantità da aggiungere o una nuova lettura del totale?». Puoi precisarlo anche nello stesso messaggio.

Subito dopo un confronto con voce e giorno espliciti, anche se hai risposto a una domanda di chiarimento, puoi chiedere un altro totale per lo stesso obiettivo senza ripetere voce e giorno. Dante verifica di nuovo il riferimento. Se hai registrato 20 pagine e il primo calcolo ne mostrava 40, aggiungere 5 al dato registrato dà 25. Le 40 pagine mostrate in chat erano un calcolo. Se il riferimento è cambiato o la nuova unità è diversa, Dante ti chiede di ricontrollare.

Per «A che ora è Inglese il 2027-03-07?» la lettura usa l’agenda personale per il giorno richiesto e richiede un solo titolo corrispondente. Non consulta le preferenze. Per «Quanto ho fatto a ottobre 2026?» usa le registrazioni attuali delle sessioni concluse nel mese civile del fuso richiesto. Il totale personale sottrae le pause di ciascuna sessione, ritaglia gli intervalli ai confini del mese e conta una sola volta gli istanti attivi in più sessioni. Conta separatamente le sessioni concluse distinte e quelle aperte. Se una parte di 12 minuti è interamente compresa nei 35 minuti attivi della principale, il risultato è 35 minuti e due sessioni concluse. Non ricava minuti dal tempo pianificato. Se una lettura raggiunge il tetto della fonte, non presenta il campione come totale. Una domanda sullo stato noto allora richiede la ricostruzione storica, non disponibile in questa lettura.

Alla riapertura, se il totale mensile è l’ultima risposta del ramo attivo, Dante [rilegge le registrazioni](../../workstreams/44-implementation-plan/registro.md#misure-e-prove) con la sessione autorizzata e lo stesso fuso. Una rettifica della pausa o il ritiro di una registrazione cambia il risultato. In cronologia resta lo stesso messaggio di indisponibilità usato per il tempo di un’attività. Il totale precedente non viene riutilizzato.

Subito dopo un totale di settembre 2026 puoi scrivere «Correggi il totale a ottobre». Dante rilegge ottobre dello stesso anno. Puoi indicare un anno diverso. La correzione cambia il mese della domanda e lascia intatte le registrazioni. Se stavi guardando una singola attività o una routine, la lettura rimane circoscritta a quella voce. Una scelta ancora aperta fra due attività resta aperta. Per riprendere la lettura in un’altra chat o in un altro fuso occorre ripetere la domanda completa.

Puoi chiedere di trovare spazio per raggiungere un totale mensile di tempo registrato. Dante mostra il totale e quanto manca. Se non indichi giorni e orari, te li chiede. Cerca prima un unico spazio libero. Se il tempo non entra in uno spazio solo, mostra gli intervalli liberi e ti chiede se vuoi dividerlo. La proposta resta in chat e lascia libera l’agenda.

Se il mese è finito, Dante chiede se vuoi recuperare il tempo nel mese corrente. Dopo il tuo sì conta anche il tempo già registrato nel mese corrente. Se mancavano due ore e nel frattempo ne hai registrata una, cerca spazio per un’ora. Una correzione del mese fa ricalcolare la proposta che dipende dal totale.

Puoi specificare oggi, domani, una data nel formato anno-mese-giorno, tutti i giorni o uno o più giorni della settimana. Per fasce diverse indica gli orari di ciascun gruppo. Dante conta una volta sola i minuti in comune. Se gli intervalli liberi non bastano nemmeno insieme, mostra quelli disponibili e chiede altri giorni e orari. Una sessione ancora aperta o un residuo con frazioni di minuto impediscono di proporre una durata esatta in minuti interi.

Per «Quanto tempo ho registrato per Inglese a gennaio 2026?» Dante cerca l’attività personale per titolo. Se trova due omonime con inizi distinguibili, la risposta mostra due pulsanti con giorno e ora nel fuso dell’agenda. Il campo di scrittura resta disponibile per precisare, per esempio «quella del 7 gennaio alle 10». Se il riferimento manca o resta ambiguo Dante chiede un chiarimento. Un orario da solo non autorizza una lettura in un’altra conversazione. La scelta vale sul turno corrente e viene ricontrollata prima dell’uso.

Il confronto dei titoli riconosce le forme Unicode equivalenti anche quando un accento è codificato separatamente. Distingue invece i titoli con e senza accento. La scelta di un’attività in una chat non risolve automaticamente lo stesso nome in un’altra. Se cambiano le corrispondenze, Dante ricontrolla l’elenco prima di usare la scelta.

La misura riguarda il tempo attivo della persona su quell’attività. Il lettore considera solo gli intervalli registrati e conclusi che ricadono nel mese. Esclude le pause e conta una sola volta le sovrapposizioni fra sessioni e parti. Distingue sessioni aperte e assenza di registrazioni concluse. Una nuova lettura autorizzata del turno attivo verifica le correzioni e i ritiri alla fonte, anche in una chat isolata. La cronologia conserva un messaggio di indisponibilità al posto del totale dinamico. La cancellazione della chat lascia intatte le registrazioni nell’agenda.

Alla richiesta di anno puoi rispondere «2026». Alla richiesta di giorno puoi rispondere «2027-03-07». Il completamento usa soltanto la domanda precedente dello stesso ramo e dello stesso fuso, senza ripescare vecchie risposte. Se l’ora locale si ripete, Dante evita di scegliere autonomamente lo scarto da UTC.

### Tempo registrato per una routine

«Quanto tempo ho registrato per la routine Inglese a gennaio 2026?» richiede una routine attiva. La parola «routine» distingue la serie da un’attività singola omonima. La lettura non crea date né attività e non avvia sessioni. In una nuova chat, anche isolata, l’accesso dipende dai dati nativi ancora disponibili.

Quando due routine hanno lo stesso titolo, Dante propone due pulsanti con giorno e ora d’inizio delle serie nel fuso dell’agenda. Puoi anche scrivere la risposta. Se iniziano nello stesso giorno, indica anche l’ora. Se i due inizi coincidono, mancano informazioni certe o le omonime sono più di due, Dante chiede un dettaglio. Il riepilogo riguarda solo la serie scelta. Se cambiano le opzioni, la scelta precedente perde validità.

Il riepilogo distingue due periodi di riferimento.

- Per data di esecuzione mostra il tempo attivo delle sessioni concluse che ricadono nel mese, ritagliato ai confini locali, con le sovrapposizioni contate una sola volta. Le sessioni aperte restano separate.
- Per data originaria indica quante occorrenze dovute hanno almeno una registrazione conclusa. Due tentativi nello stesso giorno possono riferirsi alla stessa occorrenza. Un esito «non svolta» su una parte non chiude l’intera attività. Le date saltate sono escluse e le istanze mancanti restano da verificare.

Se correggi una sessione di gennaio spostandola a febbraio, cambia il mese a cui sono attribuiti i minuti. La sua occorrenza conserva la data originaria. Una serie aperta non ha un totale finale noto. Con inventario incompleto, versioni incompatibili o riferimenti ambigui Dante non espone un totale esatto. Il tempo registrato non certifica il raggiungimento di obiettivi o competenze.

Se manca il permesso di leggere l’ultimo dato necessario, il riepilogo rimane indisponibile. Riaprendo la conversazione Dante ricontrolla i dati accessibili. Può ricostruire il risultato senza ripetere la creazione della serie. Una modifica della regola può rendere superata la richiesta precedente. Anche un mese con tutte le date saltate rimane consultabile se la copertura è verificabile.

### Cambiare la durata prima della conferma

Dopo un’anteprima di creazione di una singola attività o di un evento da 45 minuti puoi scrivere «Anzi 30, solo questa volta». Dante mantiene titolo, giorno e ora iniziale mostrati, controlla il nuovo intervallo e presenta una nuova anteprima. Soltanto «Confermo» sulla nuova proposta può creare l’impegno. Se lo spazio nel frattempo è stato occupato non viene creato nulla. La rettifica lascia invariate le preferenze e le serie. Su una lezione già in agenda resta il [confronto in sola lettura](#corsi-nella-timeline).

### Creare una serie finita

«Crea routine Inglese ogni lunedì dal 2027-01-04 alle 18 per due anni» e «Crea routine Inglese ogni lunedì dal 2027-01-04 alle 18 fino al 2029-01-04 escluso» descrivono lo stesso intervallo. Nel fuso Europe/Rome sono 105 lunedì dal 4 gennaio 2027 al 1° gennaio 2029. Se l’anniversario manca, come per il 29 febbraio dell’anno successivo, serve una data finale esplicita. Il giorno della settimana indicato deve corrispondere alla partenza.

Per un conteggio esplicito, ad esempio «Crea evento ricorrente Visita ogni settimana da 2027-03-21 alle 02:30 per 3 volte», si applica il limite di Temporal di 730 occorrenze. Con il salto dell’ora del 28 marzo in Europe/Rome si ottengono il 21 marzo, il 4 e l’11 aprile. Con termine al 5 aprile escluso rimangono le prime due date. Per l’ora autunnale ripetuta si usa il primo istante.

L’anteprima riporta il conteggio effettivo, la prima e l’ultima data, l’ora, il fuso e l’eventuale termine esclusivo. Con «Confermo serie» la creazione riguarda un’unica serie, anche quando il calendario genera le date in più finestre. Con «No» la proposta viene scartata. Queste forme giornaliere e settimanali non prenotano una durata e non registrano lavoro svolto.

Puoi creare più serie con lo stesso titolo. Se fra anteprima e conferma cambia l’insieme delle serie omonime dello stesso tipo, richiedi una nuova anteprima. Un evento ricorrente omonimo non invalida da solo la creazione di una routine e viceversa. [Verifiche sulla conferma](../../workstreams/44-implementation-plan/registro.md#fonti-identita).

### Preferenza nella stessa richiesta

«Crea routine Tornio ogni giorno dal 2090-03-07 alle 10 per 3 volte. Per Ceramica preferisco 35 minuti la mattina». L’anteprima mostra anche la dichiarazione per l’attività già presente. La serie da sola non insegna né una durata né una fascia. Se il titolo è ambiguo Dante chiede se intendi l’attività o la serie. Per precisare l’attività puoi scrivere «Per l’attività Ceramica preferisco 35 minuti la mattina» nella richiesta.

Per riferirti alla serie che stai creando puoi dire «Per questa serie preferisco la mattina». Se Dante ti ha chiesto di distinguere i due ambiti, rispondi «La serie» oppure «L’attività» direttamente nella stessa chat e sessione. Vedrai l’anteprima prima della creazione. La [voce nel Profilo](../app-shell/memory.md) resta separata dall’agenda.

Alla conferma Dante ricontrolla la preferenza. Se la modifichi dal Profilo nel frattempo, il vecchio messaggio non la sovrascrive. Se fallisce solo il salvataggio personale, la serie resta in agenda. Dopo un guasto temporaneo Dante può riprovare la preferenza una volta. Se non riesce, vedi «Serie creata. Non ho salvato la preferenza. Puoi ripetere solo la preferenza.» [Perimetro verificato](../../workstreams/44-implementation-plan/registro.md#ambiti-personali).

### Serie già in agenda

Puoi scrivere «Per la serie Coro preferisco 45 minuti la sera». Se la serie è chiara, Dante salva la preferenza nel Profilo e lascia il calendario com’è. Subito dopo la conferma della creazione, nella stessa chat e sessione, puoi anche dire «Per questa serie preferisco 45 minuti la sera». Se la serie è ambigua, alla domanda «Quale serie intendi? Indica il tipo e la data di inizio.» puoi rispondere, per esempio, «La routine iniziata il 2027-03-11». Se indichi prima il tipo e Dante trova ancora più serie, puoi precisare la data nel messaggio successivo.

Con «Quando potrei aggiungere una sessione della serie Coro venerdì?» ricevi una proposta in chat con giorno, orario, fuso e durata. Dante cerca spazio nella fascia preferita e può suggerire un altro orario libero. Se specifichi una durata, usa quella. Se non ne ha una, puoi rispondere alla domanda sui minuti anche solo con «30 minuti». Se un impegno ha un inizio ma manca il termine necessario a verificare la disponibilità, Dante lo segnala senza indicare uno spazio incerto. [Verifiche sulle serie esistenti](../../workstreams/44-implementation-plan/registro.md#serie-esistenti).

Dopo la proposta per una routine o un evento ricorrente puoi chiedere «Perché questo orario?». Dante indica la fascia preferita solo se ha cambiato la scelta. Altrimenti risponde «Era il primo spazio libero adatto». Se non può più verificare le informazioni usate, anche riaprendo la chat, risponde «Non posso più verificare il motivo di questa proposta». La proposta e la spiegazione lasciano invariata l’agenda.

«Cosa ricordi delle mie preferenze?» riepiloga le attività. Per consultare una serie chiedi «Preferenze per la serie …». Se chiedi solo la durata, Dante mostra la durata. Subito dopo la risposta puoi chiedere «Perché 30 minuti?». Se ha usato il valore di questa settimana, risponde «Per questa settimana hai indicato 30 minuti». La regola di base resta nel Profilo. Se avevi già indicato tu i minuti nella richiesta di un nuovo orario, Dante non li attribuisce alla preferenza salvata. Se la prova viene meno, il motivo non è più disponibile.

Puoi indicare il giorno ricorrente e l’orario prima dell’azione, per esempio «Ogni martedì alle 07:25 mi sveglio». Dopo una risposta basata su quel dato puoi chiedere «Perché alle 7:25?». Dante ricontrolla l’orario del martedì. Se lo hai cambiato, non attribuisce il nuovo orario alla vecchia risposta. Se elimini la chat di origine, una nuova domanda può ancora usare il valore salvato nel Profilo.

<a id="piano-condizionato"></a>

## Pianificare conservando un orario

«Organizza il 2027-01-16 dalle 9 alle 12: Palestra 60 minuti solo 9-10, sposta Inglese del 2027-01-16 solo se necessario». Se Inglese occupa le 9–10, Dante cerca prima una soluzione che lasci Inglese al suo posto. Se togli «solo 9-10» e Palestra entra dopo Inglese, l’anteprima riporta Inglese come invariata. Un’attività facoltativa o una preferenza oraria da sole non giustificano lo spostamento.

Per una lezione di routine già presente in agenda, indica esplicitamente la singola data. «Organizza dal 2027-01-16 per 3 giorni dalle 10 alle 12:40: Palestra 90 minuti solo 10-11:30, sposta solo Inglese del 2027-01-16 solo se necessario». Se Palestra trova posto in un altro giorno, Inglese resta dov’è. Se occorre spostare la lezione, il piano conserva nello stesso giorno l’intero intervallo, compresa la preparazione già inclusa. La regola della serie e le altre lezioni restano intatte. La conferma del piano comprende anche le nuove attività. Il risultato arriva in chat.

È ammesso un solo elemento da spostare, un’attività personale semplice oppure la singola istanza indicata sopra. Il suo intervallo originale deve rientrare nella finestra. «Simula» non lascia un piano da confermare. Per l’adozione vale la conferma del piano scelto. Se il calendario cambia o il calcolo rimane inconcludente, la conferma non modifica l’agenda. La necessità riguarda spostare l’attività, senza implicare che il nuovo orario sia l’unico possibile.

<a id="occorrenza"></a>

## Spostare una sola occorrenza

**Decisione del proprietario · 23 dicembre 2026.** Scrivi per esempio «Sposta solo Inglese del 2027-01-16 alle 11:30». Occorrono il titolo della singola attività materializzata, la data e il nuovo inizio nello stesso giorno. L’anteprima mostra il vecchio e il nuovo intervallo, compresa l’eventuale preparazione già inclusa. Dalle 10:00–11:10 si passa alle 11:30–12:40. Le altre lezioni restano uguali.

- **Confermo** invia la decisione sul turno attivo. **No** scarta la proposta. Si può ancora rispondere a testo. Durante l’invio i pulsanti e il compositore della decisione sono disabilitati. «Fatto» e il nuovo orario arrivano dopo il salvataggio.
- Una simulazione («Solo anteprima»), una citazione o una vecchia variante non rendono applicabile il piano. I pulsanti dipendono dal dato del server sulla sessione e sulla revisione corrente. Una modifica esterna può richiedere una nuova anteprima. Una sessione in corso protegge la lezione.
- «Avvisami quando hai fatto» riceve l’esito in chat. Per aggiungere la scheda privata scrivi per esempio «Sposta solo Inglese del 2027-01-16 alle 11:30, mandami una notifica». L’anteprima rende visibile il seguito. [Notifiche e termine](../app-shell/notifications.md#spostamento).

Subito dopo uno spostamento singolo puoi chiedere «Annulla spostamento». Anche «Annulla» vale se il turno appena concluso identifica un solo spostamento di occorrenza. Dante mostra il ritorno all’orario precedente e attende **Confermo** o **No**. Se lo spazio è stato occupato o la situazione cambia prima della conferma, il nuovo impegno e lo spostamento già effettuato restano intatti. L’eventuale ricevuta richiesta per il primo spostamento resta distinta.

**Modifiche alle occorrenze successive.** Se chiedi di cambiarle tutte e alcune sono protette, Dante indica quante hanno registrazioni, quante sono state saltate o modificate singolarmente e quante altre restano modificabili. Il conteggio riguarda le occorrenze già presenti. L’intera richiesta si ferma. Per esempio, «Sposta tutte le occorrenze successive di Progetto blu dopo il 2027-01-16 alle 15» esclude la data indicata, mentre «dal 2027-01-16» la comprende. La chat non applica modifiche collettive. [Decisioni e verifiche](../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi).

[Perimetro e prove](../../workstreams/44-implementation-plan/registro.md#esito-b11). La conferma numerata delle alternative settimanali rimane distinta.

**Anteprime settimanali · [B10](../../workstreams/44-implementation-plan/registro.md#esito-b10).** Home ricontrolla le conseguenze di ciascuna alternativa prima di numerarla e verifica ancora gli orari scelti alla conferma. La conferma resta legata all’anteprima originale. Quando due ripianificazioni di un’attività differiscono soltanto per la fascia e sono equivalenti, sono mostrate entrambe. Una scelta volontaria tra questi due piani può contribuire alla [deduzione di fascia](../app-shell/memory.md) soltanto dopo la conferma e l’applicazione. L’ordine resta quello del pianificatore. Chiedendo «Quando preferisco fare Inglese?» puoi valutare la stessa proposta che trovi in Profilo → Conoscenza personale → Deduzioni. Puoi confermarla o rispondere «No». Le stime sono disponibili al servizio interno, senza nuovi comandi in chat.

**Ricerca nel ramo · [B09](../../workstreams/44-implementation-plan/registro.md#esito-b09).** Quando riprende il filo, Home cerca anche nei passaggi lontani del ramo scelto. Conserva insieme le indicazioni rilevanti e le rettifiche individuate. Se il gruppo necessario non entra nella finestra, chiede quale passaggio usare. Una ricerca parziale non certifica l’assenza di un’informazione. Il controllo prima dell’invio e della consegna rileva anche modifiche fuori dai passaggi selezionati. La ricerca nella libreria resta separata.

**Fasce dei piani settimanali.** «Preferisco studiare la mattina» privilegia un inizio fra le 06 e le 12, lasciando possibili altri orari. «Non voglio mai studiare la sera» esclude anche un’attività dalle 17:45 alle 18:15. Se il turno precedente identifica Inglese, Dante salva subito il divieto per Inglese. Altrimenti chiede il titolo. Puoi anche scrivere «Per Inglese mai la sera». «Per Inglese rimuovi il divieto per la sera» richiede conferma. Un piano superato va richiesto di nuovo. Gli appuntamenti esistenti restano invariati.

**Conoscenza personale · [H09](../../workstreams/44-implementation-plan/registro.md#memoria-h09).** Chat e [Account → Profilo → Conoscenza personale](../app-shell/memory.md) condividono le stesse scelte. Una nuova dichiarazione ammessa sostituisce la precedente per la stessa condizione. Una modifica confermata di una preferenza aggiorna solo i campi indicati. «Dimentica Inglese» apre il riepilogo. La cancellazione avviene solo dopo conferma della proposta ancora valida. La lettura di un vecchio turno non riattiva preferenze superate.

**Preferenze con una data.** «Da lunedì per Inglese preferisco 30 minuti» propone una nuova durata dalla data mostrata. Il [profilo](../app-shell/memory.md#cambiare-idea) permette di modificarla o annullarla. Per esempio, con un’unica attività Inglese e la stessa durata valida per tutto il periodo, «Simula organizza dal 2090-03-07 per 3 giorni dalle 9 alle 11: Inglese» cerca un solo blocco. Per un titolo composto usa «Corso di inglese con la durata preferita». Una durata indicata nel piano ha precedenza. Se la durata cambia nel periodo o manca una preferenza univoca, Dante chiede i minuti. Spostare un impegno conserva la durata già fissata. Una simulazione non scrive in agenda.

**Avviso condizionale · [B07](../../workstreams/44-implementation-plan/registro.md#centro-notifiche).** La chat interpreta la richiesta, mostra l’esito iniziale e indirizza al [centro Notifiche globale](../app-shell/notifications.md) per confermare e gestire il monitoraggio. Ricaricare il turno ripresenta la lettura storica. Eliminarlo ritira la proposta ancora da confermare e la proiezione della lettura. Un incarico già accettato rimane gestibile nel centro.

<a id="avviso-indispensabile"></a>

**Lettura subordinata all’avviso.** Se la persona specifica «Controlla soltanto se puoi anche avvisarmi» e il canale è indisponibile, Dante risponde «Non posso attivare il controllo.» senza leggere la fascia. Ripetere la stessa richiesta tecnica dopo il ripristino del canale conserva l’esito originale. La disponibilità del canale da sola non definisce l’incarico. Una domanda di disponibilità indipendente mantiene invece la propria lettura anche se l’avviso viene rifiutato.

<a id="disponibilita-chiarimenti"></a>

Per una ricerca di tempo libero puoi indicare in ordine diverso la richiesta di controllo, oggi o domani, la fascia completa e la durata consecutiva. «Domani, verifica se ho 37 minuti di fila fra le 9:15 e le 12» mantiene insieme i due estremi. Due durate diverse nella stessa richiesta lasciano il controllo irrisolto.

Puoi scrivere la fascia anche in forma compatta, per esempio «15:15–17:40». Se usi AM e PM, specificali per entrambi gli orari. Dante non completa un orario ambiguo di sua iniziativa.

**Chiarimenti sulla disponibilità.** Se chiedi minuti o ore libere, Dante cerca un unico spazio della durata richiesta. Due intervalli separati non bastano. Una richiesta esplicita di tempo complessivo resta distinta. La domanda non prenota lo spazio e non attiva da sola un monitoraggio.

Quando Dante ti chiede quanti minuti ti servono, puoi rispondere subito nella stessa chat con il numero di minuti oppure con una durata, come «un’ora e un quarto». Dante mantiene il giorno della domanda iniziale e verifica gli impegni aggiornati. Se hai cambiato fuso o la fascia è già iniziata, indica di nuovo giorno e orari. Una risposta che contiene due durate alternative non avvia la ricerca.

Se la richiesta diretta non specifica la durata indispensabile, Dante chiede «Quanti minuti consecutivi ti servono?» («How many consecutive minutes do you need?»). Una durata citata in un esempio precedente non vale come istruzione. Se la durata richiesta supera il tempo effettivo della fascia, la chat risponde «La durata richiesta supera la fascia indicata.» («The requested duration exceeds the specified time window.»). Non viene offerto alcun monitoraggio. Una durata pari all’intera fascia è ammessa. Il giorno è quello dell’agenda. Quando il cambio dell’ora rende incerto un estremo della fascia, la chat conserva il turno senza selezionare un istante.

- Ora inesistente — «Con il cambio dell’ora, questo orario non esiste. Quale altro orario vuoi usare?» («The clock change skips this time. What other time would you like to use?»).
- Ora ripetuta — «Con il cambio dell’ora, questo orario si verifica due volte. Intendi la prima o la seconda?» («This time occurs twice when the clocks change. Do you mean the first or the second?»).

Rispondi nella stessa chat con «la prima» o «la seconda» per scegliere fra due occorrenze. Se l’orario non esiste, puoi indicarne un altro, per esempio «alle 03:10». Dante conserva il giorno originario e ricontrolla gli impegni. Se entrambi gli estremi sono incerti, indica nuovamente una fascia univoca. La scelta del termine per un avviso lascia la conferma in Notifiche → Monitoraggi.

Se il problema riguarda solo il termine del monitoraggio, la lettura indipendente resta disponibile. Quando manca lo spazio richiesto, il chiarimento sostituisce la proposta di attivazione. Nessun controllo parte da un termine irrisolto.

**Disponibilità · [B06](../../workstreams/44-implementation-plan/registro.md#esito-b06).** La lettura personale usa il calendario completo verificato da Temporal. Solo le fasce occupate arrivano al compositore. Un giorno con cambio d’ora mantiene il limite della vista Home. Senza una politica di occupazione qualificata, con una ricorrenza incompleta o durante un checkpoint interrotto, Home non può confermare una fascia libera. La risposta non prenota tempo e non attiva avvisi.

**Ricevute autonome · [B05](../../workstreams/44-implementation-plan/registro.md#esito-b05).** Se esiste un comando di avviso privato collegato al turno e l’autorità è verificabile, la lettura v1 espone l’ammissione originaria e lo stato corrente separati. Una pubblicazione richiede riscontro e osservazione coerenti. Prova assente o generazione non verificabile rendono la lettura indisponibile. I turni storici restano leggibili senza dedurre impegni dal testo. Il server non apre nuovi incarichi da Home in questo blocco.

**Accesso ai modelli · [B04](../../workstreams/44-implementation-plan/registro.md#esito-b04).** Il gateway compone le rotte Home autorizzate. Il server ricontrolla destinazione, scadenza, dati e budget prima dell’invio. Una ricevuta tardiva può aggiornare il costo senza pubblicare di nuovo la risposta. Restano invariati il contratto client e la configurazione UAT su adesione esplicita.

**Regia lato server · [B03](../../workstreams/44-implementation-plan/registro.md#esito-b03).** Il recupero precede il riconoscimento del comando. Esempi e riportati seguono il dialogo. Le forme miste non risolte restano limitate. In UAT i [tre profili di interpretazione](../../workstreams/44-implementation-plan/registro.md#regia-profili) possono ricevere segmenti mascherati del solo turno corrente. La chat mostra l’esito verificato dal server. Per spostare una singola occorrenza resta necessaria la conferma. La sola simulazione non produce comandi. Le prove sulla selezione di una vista e sui risultati multipli restano distinte. Il client non riceve nuove parti operative o conferme di presentazione.

[Richieste incomplete](../../architecture/ai/43-low-level-design/06-regia.md#c06-03) · Anche quando si modifica un messaggio o si risponde citando un passaggio, la domanda corrente può richiedere un chiarimento locale. L’estratto non completa una preferenza, un orario o una condizione. Chiedere il significato di una frase citata resta una domanda di conversazione. Una quantità di tempo da sola non implica una consultazione dell’agenda.

**Recupero Home · [B02](../../workstreams/44-implementation-plan/registro.md#esito-b02).** Una risposta persa attiva la rilettura della finestra. Se il server annuncia la versione 1, il client cerca la ricevuta per chat e richiesta e può riaprire un turno oltre i 20 più recenti. Il testo arriva dalla finestra autorizzata. La bozza resta in memoria. Durante l’invio il riferimento di sessione può contenere la coppia opaca chat e richiesta. Nessun reinvio automatico. Il cambio di identità e la cancellazione ritirano il contesto locale. Un errore temporale usa l’avviso di validazione già localizzato. Il recupero conserva i controlli delle due viste. La lettura di un risultato non attesta la sua presentazione.

**Estensione 2.5.** La [pianificazione congiunta](../../architecture/dante-ai-implementation-baseline-final.md#pianificazione-congiunta-nella-home-in-25) usa lo stesso campo di invio nelle due viste. La chat confronta i piani verificati, spiega il compromesso e richiede il numero del piano nella conferma. La sola simulazione non abilita la scrittura.

**Estensione 2.3 e 2.4.** Le [azioni della Timeline e le rispettive conferme](../../architecture/dante-ai-implementation-baseline-final.md#azioni-verificate-in-24) sono disponibili a tutti gli utenti autenticati in DEV/UAT nelle due viste della chat. La persona risponde all’anteprima nel ramo attivo con la formula indicata oppure scarta con «No». Se occorrono altre scelte o non si può garantire una modifica atomica, la chat indica di aprire l’editor della Timeline. Solo una ricevuta con modifica confermata o ripristino riuscito segnala di aggiornare la Timeline. Le restrizioni per account della 1.3 E descrivono il collaudo storico.

**Conferme e recupero.** Una conferma riguarda la specifica anteprima mostrata su quel ramo, compresi ordine e numero delle modifiche. Se l’anteprima è precedente al nuovo controllo di provenienza, serve una nuova richiesta. Le ricevute già registrate restano consultabili. Per un gruppo confermato insieme, una sola parte incoerente annulla l’intera modifica di agenda. L’eventuale preferenza autonoma segue il proprio percorso. Il recupero di una risposta persa usa il turno registrato e verifica i riscontri prima di indicare di aggiornare la Timeline.

Per una serie con preferenza personale la chat distingue i due risultati. Riaprire la conversazione dopo una risposta persa recupera l’esito salvato. Una preferenza modificata in seguito resta valida. Per una nuova sessione di una serie serve sempre una serie verificabile, anche se specifichi la durata. Se una vecchia proposta di monitoraggio non è più verificabile, per attivarlo occorre ripetere la richiesta. I monitoraggi già confermati restano gestibili in Notifiche.

**Estensione 2.1 e 2.2.** La [specifica AI della Home](../../architecture/dante-ai-implementation-baseline-final.md#integrazione-home-di-21-e-22) definisce le letture della Timeline, i due fusi e le preferenze confermate. Le esclusioni e le prove della 1.3 sotto descrivono quella fase. L'estensione usa lo stesso invio in entrambe le viste.

Una persona scrive una domanda dalla Home, confronta due alternative, allarga la conversazione per leggere meglio, torna alla Timeline e riprende la sera. Deve ritrovare il ragionamento, la versione che stava leggendo e il lavoro già concluso. Cambiare disposizione non invia messaggi, non modifica il contesto e non consuma credito.

Questa è la specifica di dettaglio della [fase 1.3 di DANTE Intelligence](../../architecture/dante-ai-implementation-baseline-final.md#fase-13--cosa-deve-funzionare-nella-home). La baseline conserva i riscontri della versione esaminata. Qui si descrivono l'esperienza, la responsabilità di ciascun componente e i riscontri necessari per accettare la chat. Nessuna funzione proposta è dichiarata rilasciata o verificata.

| Percorso di lettura | Sezioni |
|---|---|
| Cosa compare e dove | [Perimetro](#1-perimetro) · [Home](#2-home-e-geometria) · [Anatomia](#3-anatomia-delle-due-viste) |
| Cosa può fare la persona | [Conversazioni](#4-conversazioni-e-ricerca) · [Scrittura](#5-scrittura-e-invio) · [Lettura](#6-lettura-e-risposte) · [Versioni](#7-versioni-e-citazioni) |
| Cosa succede durante una risposta | [Stati](#8-stati-e-recupero) · [Interfaccia](#9-architettura-web) · [Servizio](#10-contratto-tra-web-e-servizio) |
| Quali dati persistono e cosa vede il modello | [Dati](#11-dati-e-ciclo-di-vita) · [Contesto](#12-contesto-e-orchestrazione) · [Pubblicazione](#13-pubblicazione-e-trasporto) |
| Come capire se funziona bene | [Protezione](#14-protezione-e-accesso) · [Prestazioni](#15-prestazioni-e-costi) · [Accettazione](#16-prove-di-accettazione) · [Consegna](#17-sequenza-e-decisioni-aperte) · [Riferimenti](#18-riferimenti-di-progetto) |

## 1. Perimetro

### Stato delle scelte

- **Concordato.** Web adattivo. Una chat in due viste funzionalmente equivalenti, normale ed espansa. La normale riprende l'economia di spazio di un'app mobile. La compressione lascia il comando per riaprire. Più conversazioni generali per account. Nessuna finestra flottante in questa fase. La prima verifica completa passa dalla Home.
- **Vincoli esistenti.** PostgreSQL è la persistenza canonica. Il backend governa accesso, contesto, scelta della configurazione, spesa e pubblicazione. Prima risposta completa verificata. La fase 1.3 opera nella conversazione autorizzata senza effetti applicativi. Le prove del laboratorio qualificano scenari sintetici.
- **Progetto proposto.** Salvo quanto già concordato o imposto dai contratti, tutte le sezioni successive descrivono la soluzione raccomandata da sottoporre a verifica. Misure, testi, comandi, persistenze aggiuntive e flussi aperti sono proposte. Il [registro finale](#17-sequenza-e-decisioni-aperte) raccoglie le decisioni da chiudere prima di modificare il prodotto.
- **Estensioni.** Timeline reale e memoria personale controllata in fase 2. Mondi, chat contestuali e assistente proattivo in fase 3. Integrazioni esterne in fase 4. Voce, allegati, lettura vocale, finestra flottante, condivisione e conversazioni temporanee richiedono un percorso dedicato. Nessun addestramento personale.
- **Interruzione della voce.** Per il futuro canale vocale vale la [regola di presentazione](../../architecture/ai/43-low-level-design/08-continuita.md#c08-09). Se interrompi Dante durante la prima alternativa, la seconda va riproposta prima di poterla identificare per posizione. Microfono, trascrizione e riproduzione restano fuori dalla chat attuale.

### Punto di partenza verificabile

Fotografia precedente all'integrazione. Per distinguere il codice locale, le parti versionate e la versione sul sito consultare il [punto di ripresa della 1.3](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fase-13--integrazione-e-verifica).

| Area | Stato iniziale | Evoluzione prevista |
|---|---|---|
| [HomeShell](../../../apps/web/src/features/home/ui/home-shell.tsx) | Distingue pannello aperto e compresso, con stato separato per l'espansione Timeline | Conservare il proprietario della geometria e distinguere l'ampiezza della chat dalla sua visibilità |
| [AISurface](../../../apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) | Esempi statici, compositore di sola lettura, controlli dimostrativi. La chiusura rimuove il contenuto dal rendering | Collegare una sola conversazione reale senza legare il lavoro all'esistenza del pannello |
| [Layout](../../../apps/web/src/features/home/ui/home.css) e [stili](../../../apps/web/src/features/home/ui/home-m1.css) | Su desktop la fascia da 650 px lascia circa 514 px al pannello. Testo da 12 px e messaggi con overflow nascosto | Rendere indipendenti lettura e scrittura, adeguare la tipografia e misurare lo spazio effettivo |
| [Dialogue](../../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) e strategia locale (`application/strategy.py`) | Sessione sintetica limitata, proiezione della storia e segnali bilingui di selezione | Portare il percorso verificato su identità, storico durevole, contesto e configurazioni ammesse |
| [World Focus D2](world-focus-d2-adaptive-conversation-surface-review.md) | Precedente di composizione contestuale | Riutilizzare principi compatibili. Tenere separati dati, capacità e verifica della chat generale |

### Scenario guida

1. In Home, aprire una chat nuova e scrivere «Confronta due modi per studiare inglese in mezz'ora al giorno».
2. Durante l'attesa, preparare «Approfondisci la seconda» ed espandere. La domanda compare una sola volta. Il testo in preparazione rimane nel campo.
3. Scorrere fino alla prima alternativa. Ridurre la chat. Ritrovare la stessa alternativa con le righe ridisposte.
4. Inviare la seconda domanda. Comprimere e lavorare sulla Timeline. Riaprire e leggere l'esito senza un secondo addebito.
5. Ricaricare la pagina. Riaprire la conversazione e continuare dal percorso salvato. Una chat nuova priva di antecedenti chiede a cosa si riferisca «la seconda».
6. Chiedere «Mettilo domani in agenda». Finché la capacità è assente, DANTE può preparare una proposta testuale e chiarisce che l'agenda resta invariata.

## 2. Home e geometria

### Chi controlla lo spazio

Il [contratto strutturale H0](home-structural-contract.md) protegge le responsabilità della Home. Il valore attuale `expanded` della superficie AI indica il pannello aperto storico. Nella nuova terminologia corrisponde alla **normale**. L'**espansa** qui proposta occupa una quota diversa della Home. Prima di introdurla occorre concordare l'evoluzione di H0 e aggiornare le relative prove. Questa specifica lascia intatto il contratto congelato.

| Stato della Home | Parte superiore sotto la fascia del giorno | Parte inferiore |
|---|---|---|
| Normale | Chat a sinistra. A destra «Ora e prossimo», «In evidenza», «Per te» e Mondi nella loro composizione | Timeline e pannello laterale secondo H0 |
| Espansa | Chat nell'intera area superiore. Le schede e i Mondi cedono temporaneamente lo spazio. Navigazione e fascia giornaliera restano raggiungibili | Timeline più in basso nel flusso della pagina, stessa data, selezione, vista e larghezza previste dal suo stato |
| Compressa | Solo maniglia con identità DANTE e comando di riapertura. La Home recupera lo spazio | Nessuna modifica ai dati o alla vista Timeline |

La normale serve sia per scambi brevi sia per discussioni complete. L'espansa migliora la lettura, la navigazione e il confronto. Espandere non seleziona un modello superiore e non abilita nuove autorizzazioni. La compressione non crea un terzo tipo di conversazione.

### Comportamento adattivo

| Larghezza della Home in px CSS | Normale | Espansa |
|---|---|---|
| H0-WIDE, da 1121 | Colonna a sinistra, contenuto della Home a destra | Cronologia affiancata se rimane una colonna di lettura comoda |
| H0-COMPRESSED, 901–1120 | Conservare le regioni affiancate finché rispettano le dimensioni minime approvate. Ridurre prima i comandi secondari | Cronologia affiancata solo se entra. Altrimenti usare l'elenco interno |
| H0-COMPACT, fino a 900 | Chat sopra le altre regioni come previsto da H0 | Dare precedenza alla conversazione in altezza. Elenco e dettaglio si alternano quando lo spazio è ridotto |

Le soglie H0 riguardano la pagina. La composizione interna dipende dalla larghezza effettiva del pannello. Usare misure del contenitore e prevedere il caso in cui zoom, traduzioni o caratteri maggiorati rendano insufficiente lo spazio. Il ridimensionamento non cambia la preferenza di vista. Se le due disposizioni coincidono completamente, evitare un comando che non produce alcun effetto.

### Proporzioni da provare

| Elemento | Ipotesi iniziale in px CSS | Criterio di adattamento |
|---|---:|---|
| Pannello normale desktop | 360–480 esterni | Conservare contenuto adiacente utile. Sullo stretto prevale lo spazio reale |
| Cronologia affiancata | 240–300 | Riservare anche margini e almeno 520 px di lettura prima di affiancarla |
| Campo di scrittura espanso | massimo 840 | Centrato nello spazio disponibile. La larghezza dei messaggi e il campo in modalità normale restano invariati. |
| Testo espanso | massimo 720–820 | Centrare nella zona disponibile dopo la cronologia. Ridurre ulteriormente se le righe sono troppo lunghe |
| Intestazione | 48–56 | Titolo riducibile, azioni secondarie nel menu, nessuna sovrapposizione |
| Testo e campo | 15–16, interlinea 1,5–1,65 | Unità relative, rispetto dello zoom e della dimensione scelta nel browser |
| Compositore chiuso su una riga | 52–60 | Cresce prima di scorrere internamente. Lascia leggibile almeno parte dello scambio |
| Margini interni | 12–20 in normale, 20–32 in espansa | Conservare spazio per focus, scrollbar e controlli touch |

Altezza di riferimento del solo pannello, inclusi intestazione e compositore. I valori sono campioni per una curva continua, senza salti fra dispositivi.

| Altezza utile del browser | Normale | Espansa | Cosa verificare |
|---:|---:|---:|---|
| 768 | 480 | 540 | Spazio residuo per scrivere e raggiungere la Timeline con lo scroll pagina |
| 900 | 540 | 640 | Leggibilità delle schede, accesso alla testata Timeline |
| 1080 | 630 | 780 | Confronto di più paragrafi senza righe eccessivamente lunghe |
| 1440 | 780 | 1050 | Uso dello spazio verticale senza allungare il testo sull'intero monitor |

Calcolare la disponibilità usando altezza visibile, barra, fascia del giorno, spaziature e ingombro reale del campo. Se la normale sacrifica le altre regioni, rivedere la quota con la Home. Nell'espansa è accettabile che la Timeline inizi oltre la prima schermata. Non bloccare lo scorrimento della pagina. Su telefono con tastiera aperta dare priorità al campo e alle ultime righe, considerando area sicura e viewport visivo.

## 3. Anatomia delle due viste

Schemi funzionali, con etichette indicative. Ogni riga rappresenta una responsabilità, senza fissare il disegno delle icone.

```text
NORMALE                                ESPANSA
┌─────────────────────────────┐        ┌─────────────────┬──────────────────────────────────┐
│ Elenco   Titolo    +  ⛶  ‹  │        │ Nuova chat      │ Titolo          Opzioni   ⤢  ‹  │
├─────────────────────────────┤        │ Cerca           ├──────────────────────────────────┤
│                  Domanda    │        │                 │                       Domanda    │
│ DANTE                       │        │ Fissate         │       DANTE                      │
│ Risposta a tutta colonna    │        │ Conversazione A │       Risposta centrata          │
│                             │        │                 │                                  │
│         Ultimi messaggi     │        │ Recenti         │            Ultimi messaggi       │
├─────────────────────────────┤        │ Conversazione B ├──────────────────────────────────┤
│ Scrivi a DANTE…      Invia  │        │ Archivio        │       Scrivi a DANTE…     Invia  │
└─────────────────────────────┘        └─────────────────┴──────────────────────────────────┘
```

| Comando o regione | Effetto e ritorno |
|---|---|
| Elenco | Apre la cronologia dentro il pannello stretto. Indietro o Escape torna alla conversazione e al controllo di origine. Nella vista larga l'elenco può restare visibile |
| Identità e titolo | Indicano con chi e su quale argomento si sta parlando. Titolo completo accessibile anche se troncato. Il menu raccoglie le operazioni della chat |
| Nuova chat | Apre una bozza vuota, conserva quella precedente e porta il focus al campo su esplicita richiesta. Evitare righe vuote in cronologia |
| Espandi / Riduci | Cambia la disposizione tra normale ed espansa. Mantiene percorso, selezione del testo quando possibile, cursore, bozza e posizione di lettura |
| Comprimi / Riapri | Rende raggiungibile la sola maniglia. Proposta di ritorno all'ultima vista scelta nella sessione. Riportare il focus sul controllo equivalente |
| Messaggi | Unica regione principale di scorrimento della conversazione. Intestazione e campo restano disponibili senza coprire il testo |
| Ultimi messaggi | Compare quando la persona è lontana dal fondo. Riporta all'ultimo contenuto disponibile e ripristina il seguito automatico |
| Opzioni | Stesse operazioni in entrambe le viste. Sullo stretto spostare qui i comandi meno usati prima di ridurre i bersagli di interazione |

In assenza di storia, identità discreta, breve invito a scrivere e campo subito utilizzabile. Eventuali spunti iniziali inseriscono una bozza modificabile. Nessun esempio precompilato nella cronologia, suggerimento basato su dati inaccessibili o invio automatico. Il vecchio «Continua su» resta fuori finché non esiste una destinazione concordata.

Le aree temporaneamente nascoste escono dal percorso del focus e dall'albero accessibile. Conservare il loro stato logico e sospendere animazioni o misure inutili. Al ritorno ripristinare geometria, selezione dei Mondi e riferimenti della Timeline. La sola espansione della Timeline conserva l'indipendenza prevista da H0.

## 4. Conversazioni e ricerca

### Ingresso e navigazione

Proposta per il primo ingresso autenticato senza storia: aprire una bozza nuova. Nella stessa sessione riprendere la selezione corrente. Dopo una nuova autenticazione proporre una schermata neutra con accesso alla cronologia, evitando di esporre subito l'ultimo testo su un dispositivo condiviso. Dopo un semplice aggiornamento con sessione ancora valida, ripristinare l'eventuale riferimento alla chat solo dopo verifica degli accessi. Se il riferimento è scaduto, mostrare l'elenco disponibile.

| Operazione | Comportamento proposto | Caso limite |
|---|---|---|
| Creare | Formare la conversazione al primo invio ammesso. Sostituire il riferimento temporaneo con quello stabile conservando la bozza successiva | Due clic o una risposta persa producono una sola conversazione |
| Selezionare | Caricare il percorso scelto e la sua bozza. Aggiornare la selezione anche nella cronologia | Un risultato tardivo della chat A non appare nella B |
| Rinominare | Prima etichetta derivata localmente dal testo già autorizzato o titolo neutro. Salvataggio lato server con revisione | Una modifica manuale prevale su un eventuale titolo automatico tardivo. Evitare chiamate AI dedicate per impostazione iniziale |
| Fissare / liberare | Spostare fra fissate e recenti senza duplicare. Ordinare le recenti per ultima attività conversazionale, con criterio stabile a parità di data | Aprire, leggere o rinominare non riordina arbitrariamente la lista |
| Leggere | Indicare una nuova risposta pubblicata altrove. Segnarla letta quando è effettivamente visibile nella chat attiva | Una scheda in background, una maniglia chiusa o un'altra versione non segnano la risposta letta |
| Archiviare / ripristinare | Rimuovere dalla lista ordinaria, rendere reperibile in archivio e nella ricerca con indicazione esplicita | Conservare la storia. Una risposta che arriva durante l'archiviazione resta associata all'archivio |
| Eliminare | Chiedere conferma identificando la chat e l'ambito, comprese le varianti. Dopo conferma del server rimuoverla da tutte le superfici | Se l'esito è incerto, verificare lo stato prima di annunciare la rimozione. Il lavoro tardivo non può ricrearla |
| Collegamento interno | Destinazione opaca verso una conversazione, versione e messaggio autorizzati. Verificare nuovamente l'accesso a ogni apertura | Nessun collegamento pubblico. Una destinazione rimossa o inaccessibile restituisce uno stato neutro |
| Cartelle semplici | Opzione successiva di organizzazione personale. Una cartella per chat, spostamento reversibile | Cambiare cartella lascia invariati contesto, accesso e memoria. Eliminare una cartella non elimina le chat |

### Ricerca su due livelli

1. **Nell'elenco.** Cercare fra titoli e messaggi pubblicati dell'account. Distinguere il titolo dalla porzione corrispondente. Esporre stato archivio e versione quando rilevanti. Limitare e paginare i risultati lato server.
2. **Nella conversazione.** Cercare anche oltre i messaggi caricati, sul percorso corrente per impostazione iniziale. Precedente e successivo caricano la finestra intorno al risultato ed evidenziano il passaggio. Uscendo, offrire il ritorno alla posizione di partenza.
3. **Regole comuni.** Applicare autorizzazione prima di risultato, estratto e conteggio. Usare prima ricerca esatta e lessicale. Annullare la visualizzazione di risposte relative a una query superata. Separare nessuna corrispondenza, caricamento ed errore. Trattare query ed estratti come dati privati.

La ricerca manuale non trasferisce conversazioni al modello. Se il risultato appartiene a un ramo diverso, mostrarlo esplicitamente prima di cambiare percorso. Una finestra virtualizzata non può affidare la ricerca completa al solo comando Trova del browser.

## 5. Scrittura e invio

### Comportamento del campo

| Gesto o stato | Risultato atteso |
|---|---|
| Digitazione e incolla | Testo semplice con spazi e righe preservati. La crescita del campo riduce l'area di lettura conservandone l'ancora. Oltre circa un terzo del pannello il campo scorre |
| Invio da tastiera fisica | Proposta: Invio spedisce, Maiusc+Invio aggiunge una riga. Durante composizione IME, scelta di un suggerimento o pressione ripetuta, evitare invii accidentali |
| Tastiera touch | A capo nel testo e pulsante esplicito di invio. La tastiera non deve coprire il cursore. Non aprirla automaticamente al semplice ritorno in Home |
| Testo vuoto | Ignorare l'invio di soli spazi e mantenere il campo disponibile. Nessun turno creato |
| Messaggio oltre limite | Indicare il limite effettivo comunicato dal servizio, conservare il testo e permettere di ridurlo. Mai troncare silenziosamente |
| Incolla di contenuto misto | Accettare la parte testuale e chiarire se file o immagini sono esclusi. Non caricare automaticamente elementi remoti |
| Invio accettato localmente | Congelare una copia del testo e dei riferimenti con la chiave del turno. Mostrare lo stato pendente e lasciare libero il campo per la bozza successiva |
| Risposta in corso | Consentire di preparare altro testo. Proposta iniziale di un solo turno attivo per conversazione, senza coda invisibile. Il comando principale permette di interrompere il lavoro corrente |
| Errore o rifiuto | Offrire il recupero del testo dell'invio fallito. Se esiste già una nuova bozza, evitare di sovrascriverla |
| Offline | Conservare la bozza in sessione, segnalare la mancanza di rete, consentire invio esplicito al ritorno. Nessuna spedizione automatica di bozze |
| Cambio di chat | Separare bozze per account, conversazione e versione. Ripristinare anche selezione e citazione se ancora valide |

Una bozza non inviata resta inizialmente nella memoria della sessione web. Deve sopravvivere a cambio vista, compressione e navigazione interna prevista. Il ricaricamento completo può perderla. La persistenza oltre la sessione richiede una decisione sulla durata, sul dispositivo condiviso e sulla rimozione. Nessuna bozza entra nei prompt, nella ricerca o nella telemetria.

### Controlli estensibili

Il compositore può accogliere, quando disponibili, citazioni con rimozione esplicita, riferimenti autorizzati, file e voce. Ogni elemento deve avere un'origine, una rappresentazione leggibile e una modalità per rimuoverlo prima dell'invio. Un errore su un elemento richiesto impedisce di inviare una domanda privata del suo riferimento essenziale. Non mostrare comandi dimostrativi inattivi come se fossero operativi.

## 6. Lettura e risposte

### Gerarchia visiva

- Domanda allineata a destra con fondo leggermente distinto. Per testo lungo consentire una larghezza maggiore. Evitare righe di pochi caratteri su schermi stretti.
- Risposta allineata a sinistra con simbolo discreto, corpo leggibile e spazio fra i paragrafi. Nella vista stretta evitare una colonna permanente per l'avatar quando sottrae troppa larghezza.
- Usare colori, raggi, tipografia e stati di focus del sistema DANTE. Arancione per azione e selezione, con forma o testo aggiuntivi per gli stati. Mantenere il contrasto anche sullo sfondo illustrato.
- Data locale ai cambi di giornata, orario consultabile senza affollare la lettura. Etichette, plurali e annunci disponibili in italiano e inglese. Il fuso di presentazione non modifica gli istanti salvati.
- Risultato lungo leggibile nella stessa vista. Tabelle e codice possono scorrere nella loro area. Evitare lo scorrimento orizzontale dell'intera Home. Non costringere la persona a espandere per leggere la risposta completa.

### Parti della risposta

| Parte | Resa e operazione | Quando mancano dati o spazio |
|---|---|---|
| Testo e Markdown ammesso | Paragrafi, enfasi, titoli gerarchici, elenchi, citazioni, link validati | Testo sicuro e selezionabile. Evitare HTML grezzo e risorse remote automatiche |
| Tabella | Intestazioni accessibili, celle leggibili, traslazione orizzontale confinata | Vista alternativa per righe se conserva relazioni e significato |
| Codice | Linguaggio se riconosciuto, copia esatta del blocco, evidenziazione differita | Testo preformattato. Nessuna esecuzione |
| Fonte o riferimento | Etichetta, origine e destinazione verificabili. Riapertura solo con accesso corrente | Segnalare riferimento non disponibile senza esporre il dato rimosso |
| Stato del lavoro | Etichetta breve associata a un fatto osservato dal server, separata dal testo della risposta | Attesa neutra se lo stato dettagliato non è noto. Nessuna percentuale inventata |
| Chiarimento | Domanda mirata. Opzioni strutturate solo quando il contratto ne definisce il significato | Mantenere sempre la possibilità di rispondere in testo libero |
| Anteprima, confronto, grafico o elemento DANTE | Estensione futura tipizzata, con origine, versione e equivalente leggibile | Ripiego testuale autorizzato o parte omessa. Nessun comando dedotto dal testo |
| Azione e ricevuta | Fase successiva. Distinguere proposta, conferma richiesta, esecuzione ed esito del dominio | Non mostrare un successo senza riscontro dell'operazione |

Lo spazio aggiuntivo della vista espansa può ospitare in futuro un confronto accanto al testo. Evitare una colonna vuota permanente. Nella normale lo stesso contenuto deve restare accessibile internamente, con ritorno al passaggio di origine.

### Azioni disponibili sul contenuto

| Operazione | Oggetto e conseguenze |
|---|---|
| Copia | Selezione, messaggio intero o singolo blocco. Escludere controlli, marcatori tecnici e contenuti nascosti. Comunicare l'esito effettivo degli appunti |
| Cita / approfondisci | Portare la selezione nel compositore come riferimento rimovibile, lasciando spazio alla domanda |
| Modifica | Disponibile sulla propria domanda inviata. Annulla torna alla versione originale. Reinvia crea un percorso distinto |
| Rigenera | Nuova richiesta intenzionale sulla domanda selezionata. Conserva la versione precedente. Indicare il possibile nuovo consumo prima dell'operazione |
| Versione precedente / successiva | Mostrare indice e totale tra alternative dello stesso punto. Navigare senza interpellare il modello |
| Feedback | Proposta opzionale legata alla singola risposta. Consentire correzione o ritiro. Definire finalità e conservazione prima di raccoglierlo |
| Fonte / dettagli | Aprire soltanto informazioni ammesse sul risultato. Escludere istruzioni interne, ragionamento privato e diagnostica riservata |

Le azioni devono essere raggiungibili da tastiera e touch anche quando sul desktop appaiono al passaggio del mouse. Durante il caricamento evitare spostamenti di testo causati dalla comparsa dei comandi.

### Regole di scorrimento

1. Alla prima apertura andare al punto salvato se disponibile e autorizzato, altrimenti alla parte recente. Un risultato di ricerca ha precedenza sul ripristino automatico.
2. All'invio portare la domanda in una posizione leggibile. Per una risposta lunga mantenere visibile il suo inizio. Evitare che la ricezione istantanea di molti paragrafi trascini direttamente alla conclusione.
3. Se la persona segue il fondo, accompagnare gli aggiornamenti. Se risale, seleziona testo o naviga con tastiera, sospendere lo scorrimento automatico. Mostrare il ritorno al più recente senza rubare focus.
4. Prima di caricare messaggi precedenti, cambiare larghezza o ridimensionare il campo, conservare ID stabile del messaggio, blocco visibile e scostamento relativo. Dopo la nuova misura riposizionare lo stesso passaggio. Se manca, scegliere il vicino ancora autorizzato.
5. Con un messaggio più alto dello schermo, ancorare un paragrafo o una posizione testuale. Ricalcolare al cambio di carattere, zoom o assetto. Evitare che due meccanismi di ancoraggio correggano insieme lo stesso movimento.

## 7. Versioni e citazioni

La storia appare lineare lungo un percorso selezionato. Rappresentare internamente le alternative con predecessori stabili per evitare la copia dell'intera cronologia.

```text
D1 → R1 ┬→ D2  ┬→ R2a → D3 → R3
        │      └→ R2b                 rigenerazione di R2a
        └→ D2′ → R2′                 modifica di D2
```

- **Modifica.** D2′ riparte da R1. Il vecchio seguito resta raggiungibile tramite D2. Non reinterpretare D3 come seguito della nuova risposta.
- **Rigenerazione.** R2b conserva D2 come domanda. Ogni generazione ha una propria identità, ammissione e ricevuta. La vecchia risposta resta leggibile anche se la nuova fallisce.
- **Ripresa.** Scegliere R2a ripristina il relativo seguito. Scrivere da R2b crea un seguito lì. Una selezione locale in una scheda non cambia di nascosto il destinatario di un invio da un'altra.
- **Citazione.** Collegare messaggio, versione e intervallo selezionato. Il server ricostruisce il passaggio autorizzato e verifica che sia sul percorso ammesso. Se la citazione è scaduta, chiedere di aggiornarla. Niente copie residue che aggirino una rimozione.
- **Contesto.** Ricostruire gli antenati ammessi in ordine. Assegnare le posizioni logiche nel percorso senza usare il solo orario o la posizione come identità globale. Una sintesi di R2a non è valida per R2b.
- **Effetti futuri.** Cambiare versione, eliminare il testo o rigenerare una spiegazione non esegue né annulla un'azione del dominio. Un'eventuale modifica richiederà stato attuale, nuova autorizzazione e comando esplicito.

La ramificazione è una proposta importante da decidere **prima dello schema**. Il primo percorso di prova può essere lineare. La struttura dati, la ricerca e la gestione delle revisioni devono comunque esplicitare quali alternative saranno supportate.

## 8. Stati e recupero

La visibilità del pannello, la chat selezionata, lo stato della rete e l'esito del lavoro sono indipendenti. La tabella usa stati descrittivi della UI. I valori definitivi del contratto pubblico vanno ricavati dai tipi ammessi dal servizio.

| Situazione osservabile | Cosa vede e può fare la persona | Regola del sistema |
|---|---|---|
| Apertura | Struttura stabile e indicazione di caricamento | Non mostrare il testo della chat precedente come segnaposto |
| Nessuna conversazione | Campo attivo e invito iniziale | Distinguere assenza di dati da impossibilità di leggerli |
| Invio locale | Domanda visibile, indicazione di invio | Conservare il riferimento client fino alla riconciliazione |
| Accettato / in lavorazione | Attesa, possibilità di scrivere e chiedere Stop | Un turno già ammesso si recupera con lo stesso identificativo |
| Risposta disponibile | Testo verificato e comandi ammessi | Pubblicare una sola volta nella chat e versione giuste |
| Chiarimento o limite | Domanda mirata o spiegazione del limite | Esito conversazionale distinto da errore tecnico |
| Stop richiesto | Interruzione in corso | Attendere l'esito server. Se la pubblicazione ha già vinto la corsa, conservarla |
| Interrotto | Stato terminale e domanda recuperabile | Nella prima versione nessun frammento di risposta non pubblicato entra nella storia utile |
| Perdita di rete / timeout | Esito da verificare e accesso alla bozza | Recuperare lo stato prima di offrire un nuovo tentativo a pagamento |
| Conflitto | Segnalare che la conversazione è cambiata e offrire rilettura | Conservare il testo. Nessun reinvio sul nuovo ramo senza una scelta esplicita |
| Limite di costo / capacità satura / configurazione assente | Motivo comprensibile e possibilità pertinente di riprovare, se ammessa | Esiti separati. Mai aggirare un vincolo cambiando fornitore |
| Accesso revocato | Rimuovere i dati interessati, richiedere autenticazione quando necessario | Interrompere pubblicazione, richieste e cache dello stesso ambito |
| Errore di salvataggio | Stato incerto o indisponibile, mai un falso successo | Verificare ricevute e stato persistito. Evitare una seconda generazione automatica |

**Distinguere tre operazioni.** Riconnettere recupera il lavoro esistente. Interrompere richiede l'arresto e registra eventuali consumi già maturati. Generare di nuovo crea deliberatamente un altro lavoro. Un'interruzione di rete non equivale a nessuna delle ultime due operazioni.

## 9. Architettura web

### Una sola istanza logica

```text
HomeShell ── visibilità e spazio ──► superficie della chat
                                          │
       elenco ───── conversazione ───── compositore
          │              │                   │
          └──── controllore della conversazione ────┐
                         │                          │
               stato remoto paginato          stato locale
                         │                 bozze, focus, ancore
                 client API generato
                         │
               servizio DANTE autenticato
```

| Responsabile | Stato o lavoro di sua competenza | Regola di isolamento |
|---|---|---|
| HomeShell | Visibilità, ampiezza richiesta, layout responsivo e ritorno alle altre regioni | Nessuna chiamata al modello al cambio di layout |
| Controllore della sessione chat | Riferimenti a conversazione, versione, invio in corso e recupero | Vive oltre il pannello visibile, viene invalidato al cambio di identità |
| TanStack Query | Elenco, finestre dei messaggi, risultati di ricerca, stato durevole del lavoro | Chiavi per sessione autorizzata, chat, percorso e revisione dove pertinente. Niente testo sensibile nelle chiavi osservabili |
| Stato interattivo locale | Testo in preparazione, selezione, menu, ancore, composizione IME | Aggiornamenti circoscritti al componente interessato. I caratteri digitati non attraversano tutta la Home |
| Rendering dei messaggi | Parti tipizzate, misura, selezione, azioni, accessibilità | Blocchi completati stabili. Solo il contenuto variato viene ridisegnato |
| Adattatore di trasporto | Comandi, letture, cancellazione e successivi eventi pubblici | Conosce DANTE. Nessuna chiave o dipendenza dal provider nel browser |

Preferire componenti React DANTE e lo stack già presente. Valutare [assistant-ui con stato esterno](https://www.assistant-ui.com/docs/runtimes/custom/external-store) per singole primitive solo se mantiene controllo su pubblicazione, focus, versioni e scorrimento. Confrontare anche il costo in dipendenze, dimensione del pacchetto e regressioni. Nessuna libreria aggiunta da questa specifica.

### Conservazione della continuità

- Mantenere una sola istanza interattiva del campo e una sola sottoscrizione logica al lavoro. Evitare due copie della chat nascoste alternativamente via CSS.
- Distinguere identità della sessione, identità della conversazione e chiave DOM del messaggio. Alla conferma dell'invio sostituire i dati provvisori senza smontare una riga visibile o duplicarla.
- Prima della transizione salvare focus, selezione e ancora. Ricalcolare le misure dopo la disposizione. Non spostare il focus se nel frattempo la persona ha iniziato a usare un'altra regione.
- Chiudere il pannello può smontare gli elementi pesanti. Mantenere il controllore e solo lo stato necessario al ritorno. La continuità dopo un ricaricamento dipende dal servizio.
- Tra schede, eventuali notifiche di invalidazione contengono riferimenti minimi e revisioni. Ogni scheda rilegge i dati autorizzati. Non trasmettere messaggi, bozze o credenziali su canali condivisi.

### Storico grande

Lettura iniziale per finestra recente o intorno a un messaggio selezionato. Paginazione bidirezionale con cursori opachi stabili e risposte ordinate. Deduplicare per ID, proteggere dai cambi di revisione e limitare le pagine conservate in memoria. Misurare il comportamento con una pagina di 30–50 messaggi come ipotesi iniziale, introducendo anche un limite per byte e parti.

Per thread lunghi valutare [TanStack Virtual](https://tanstack.com/virtual/latest/docs/chat) con righe ad altezza variabile, chiavi stabili, misura differita e margine di elementi fuori schermo. Mantenere disponibile il contenuto con focus o selezione. Se la virtualizzazione impedisce copia, ricerca o uso del lettore di schermo, preferire una finestra paginata accessibile. Le chat corte possono usare rendering diretto.

## 10. Contratto tra web e servizio

Questa sezione specifica operazioni logiche e dati minimi. Nomi HTTP, DTO, codici d'errore e percorsi finali seguiranno il [confine pubblico Intelligence](../../architecture/ai/43-low-level-design/chat-home.md) e la generazione del client. Un riferimento inviato dal browser identifica un candidato che il servizio deve risolvere e autorizzare.

| Operazione logica | Richiesta del client | Risposta minima utile |
|---|---|---|
| Elencare / cercare | Filtro, testo se necessario, cursore e limite | Righe autorizzate con ID opaco, titolo, data, stato, indicazione di lettura, revisione e continuazione |
| Aprire / continuare | Chat, eventuale destinazione o versione e cursore | Percorso visibile, finestra di messaggi pubblicati, posizioni, revisioni, capacità correnti e lavoro pendente recuperabile |
| Primo invio | Chiave stabile per quella bozza, testo e riferimenti ammessi | Associazione univoca con chat e turno, stato o risultato verificato. Il primo invio deve essere recuperabile anche se si perde la prima risposta |
| Inviare | Chat, predecessore, revisione attesa, chiave del turno, testo e citazioni | Identità stabile del turno e della domanda, revisione e riscontro pubblicabile quando disponibile |
| Modificare / rigenerare | Riferimento alla domanda o risposta d'origine, predecessore, revisione, nuova chiave, eventuale nuovo testo | Nuova alternativa collegata all'origine. Conservazione del percorso precedente |
| Recuperare stato | Riferimento al lavoro oppure chiave dell'invio già ammesso nel suo ambito | Stato osservabile, revisione e, se disponibile, risultato già autorizzato. Nessuna inferenza |
| Interrompere | Lavoro atteso e identità dell'operazione | Stato noto o terminale dopo arbitraggio con eventuale completamento concorrente |
| Aggiornare metadati | Identità, revisione dei metadati, cambiamento richiesto | Stato autorevole o conflitto. Una rinomina non invalida da sola la generazione |
| Segnare lettura | Percorso e ultimo messaggio pubblicato effettivamente visto | Avanzamento monotono per il percorso, senza retrocedere per eventi tardivi |
| Rimuovere | Chat e revisione corrente, operazione confermata | Esito dell'inaccessibilità e riferimento all'eventuale completamento differito, senza ritrasmettere il testo |

### Sequenza di un turno completo

1. **Browser.** Preparare un invio immutabile e mostrarne lo stato pendente. Identità e ruoli non si ricavano dal testo. Il browser non manda la cronologia come prova dell'autorità.
2. **Ingresso.** Validare forma e dimensioni, autenticare, stabilire scopo e superficie, risolvere proprietario, accessi e versione del percorso. Applicare deduplicazione prima di ogni costo.
3. **Ammissione durevole.** In una transazione breve registrare domanda, posizione, riferimento al lavoro e vincoli di concorrenza. Allineare le riserve di spesa con il percorso Intelligence prima di invocare un modello.
4. **Regia.** Ricostruire la storia ammessa, determinare il compito, scegliere una configurazione qualificata e verificare nuovamente autorizzazioni e disponibilità prima dell'invio. Nessuna transazione PostgreSQL aperta durante l'inferenza.
5. **Verifica.** Validare forma e contenuto richiesto, limiti, destinatario, dipendenze, revoche e attualità del lavoro. Separare il risultato del provider dall'esito pubblicabile.
6. **Consolidamento.** Salvare la rappresentazione verificata, il suo legame con la domanda e gli esiti tecnici necessari. Rendere distinguibili completamento, pubblicazione consentita, consegna e lettura.
7. **Ritorno.** Riconciliare la riga locale per identità stabile. Se l'utente è altrove, aggiornare solo lo stato pertinente. In caso di nuovo accesso verificare di nuovo il diritto alla lettura.

### Concorrenza e ripetizioni

Seguire [identità e concorrenza](../../architecture/dante-ai-implementation-baseline-final.md#identità-e-concorrenza) e [ricevute e recupero](../../architecture/ai/43-low-level-design/incarichi-ricevute.md).

- Stessa chiave, stesso contenuto e stessa revisione attesa nel medesimo ambito recuperano il turno originale anche quando la revisione corrente è già avanzata. Verificare sempre l'accesso attuale prima di restituire dati.
- Stessa chiave con testo, riferimenti o versione incompatibili produce conflitto. Per una chat ancora priva di ID, risolvere atomicamente l'associazione fra account, creazione e primo invio prima di entrare nella normale deduplicazione.
- Due invii distinti sullo stesso predecessore richiedono arbitraggio prima della spesa. Proposta iniziale di rifiuto esplicito del secondo invio concorrente, senza perdere la bozza. Due conversazioni diverse possono proseguire entro le quote condivise.
- Dopo una caduta tra accettazione del provider e registrazione dell'esito, verificare quanto è dimostrabile. Se l'accettazione rimane incerta, non ripetere automaticamente il lavoro e non azzerare artificialmente la spesa.
- Stop e risultato finale competono sulla stessa revisione del lavoro. Una transizione terminale già consolidata prevale. Cancellazione della chat e revoca impediscono successive esposizioni anche se il calcolo esterno termina.

## 11. Dati e ciclo di vita

### Mappa logica, prima dello schema fisico

| Oggetto | Informazione necessaria | Vincolo |
|---|---|---|
| Conversazione | Proprietario, canale generale, titolo, creazione, ultima attività, stato, revisione | Ogni lettura e mutazione vincolata all'ambito autorizzato |
| Messaggio e parti | Identità stabile, conversazione, predecessore, autore assegnato dal servizio, contenuto, versione del formato, istante, stato di pubblicazione | Nessun collegamento fra account o percorsi incompatibili, nessun ciclo. Testo mostrabile distinto dal materiale tecnico |
| Percorso e alternative | Riferimenti ai predecessori e alla destinazione scelta | Ricostruire una sola successione ordinata. Evitare la duplicazione della storia comune |
| Turno e lavoro | Identità logica, revisione attesa, dipendenze, stato, riferimenti alle invocazioni e all'esito | Ripresa sicura anche dopo riavvio del processo. Invocazioni e tentativi rimangono distinti |
| Metadati personali | Fissata, archivio, lettura, eventuale cartella | Le operazioni organizzative non spostano né arricchiscono il contesto AI |
| Stato del dialogo | Obiettivi e vincoli necessari, messaggi di origine, stato di validità e versione del percorso | Derivato ricostruibile. Invalidare a correzione, rimozione o revoca. Valutare la necessità di persisterlo separatamente |
| Ricevute | Riferimenti tecnici minimi, esito, configurazione, tempi, unità e importi con valuta | Finalità distinta dalla cronologia. Escludere testo integrale e segreti |
| Stato locale | Bozze, cursore, ancore, disposizione, pagine in memoria | Durata limitata alla sessione prevista e cancellazione al cambio di identità |

Lo schema dovrà sostenere elenco recente stabile per proprietario, ricerca sul contenuto accessibile, paginazione in entrambe le direzioni, ricostruzione degli antenati e unicità delle chiavi. Verificare il costo delle query sui percorsi profondi prima di scegliere indici, proiezioni o materializzazioni. Usare [Dictionary e procedure DB](../../database/README.md) prima della progettazione fisica. Qui non vengono assegnati nomi di tabelle, migrazioni o nuovi concetti di dominio.

### Conservazione e rimozione

- Archiviare lascia intatti contenuti e scadenze. Eliminare rende la chat inaccessibile dopo il riscontro autorevole e impedisce risposte tardive. Revocare un accesso sospende l'uso dei dati interessati secondo il relativo scopo.
- Propagare la rimozione a messaggi, varianti, citazioni, indici, estratti, sintesi, cache e materiali derivati collegabili. Gestire la propagazione fallita e verificarne la ripresa. Dopo un ripristino da backup rispettare le rimozioni già decise.
- Separare l'eventuale conservazione minima di ricevute tecniche dai contenuti rimossi. Rendere espliciti calendario di cancellazione, copie di sicurezza, destinazioni esterne e relativi limiti prima di promettere una cancellazione completa.
- Prima dello schema approvare durata per categoria, comportamento della cancellazione individuale o dell'intero account ed eventuale esportazione, in coerenza con [storia e privacy](../../product/v1-data-history-and-privacy.md). Nessuna conservazione indefinita implicita.
- La fase 1.3 escludeva la memoria personale automatica tra chat. Per il comportamento corrente, l’origine e la rimozione dei dati vedere [Conoscenza personale](../app-shell/memory.md). Il [registro H09](../../workstreams/44-implementation-plan/registro.md#memoria-h09) distingue i controlli verificati dalle prove ancora aperte sulla ricostruzione dei derivati.

## 12. Contesto e orchestrazione

### Dal testo al contesto utile

La [verifica della 1.3 C](../../architecture/dante-ai-implementation-baseline-final.md#implementazione-13-c) descrive il percorso della Home, i limiti, il confronto IT/EN e le prove PostgreSQL e Chromium sul candidato.

Applicare il [contratto conversazionale](../../architecture/ai/43-low-level-design/chat-home.md) e la [strategia per destinatario](../../architecture/ai/43-low-level-design/08-composizione.md). La quantità di storia caricata sullo schermo non determina ciò che riceve il modello.

1. Identificare domanda corrente, citazioni valide, percorso e dipendenze indispensabili. Gestire correzioni, negazioni, riferimenti, più intenzioni e cambio di argomento.
2. Ricostruire messaggi recenti pubblicati e decisioni pertinenti. Distinguere una richiesta della persona, un'ipotesi di DANTE, un'opzione confermata e una scelta superata. Mantenere il riferimento alla fonte di ogni conclusione.
3. Se manca un antecedente, recuperarlo nel percorso autorizzato con criterio mirato. Se restano più interpretazioni con conseguenze diverse, chiedere il chiarimento minimo. Nessuna ricerca automatica in altre conversazioni.
4. Riservare spazio alla risposta, verificare limiti reali di ingresso, uscita e costo. Tagliare prima ciò che è superfluo. Se una dipendenza essenziale non entra, restringere il compito o chiedere come procedere.
5. Scegliere capacità e configurazione per compito e dati consentiti. La scelta adattiva del laboratorio è un riferimento da riverificare in Home. Nessuna associazione fissa tra vista grafica e Luna, Terra, Sol o modelli locali.
6. Verificare la risposta contro domanda, vincoli e copertura. Non dichiarare letture o azioni reali in assenza del dominio competente. La storia visibile resta separata da istruzioni applicative e tracce tecniche.

### Esempi discriminanti

| Scambio | Comportamento verificabile |
|---|---|
| «Fammi tre proposte» → «La seconda, ma senza il venerdì» | Identificare la seconda del percorso attivo e mantenere il nuovo vincolo |
| «Preferisco la mattina» → «Per questa settimana facciamo di sera» | Applicare l'eccezione alla discussione, senza convertirla in preferenza personale permanente |
| «Prima discutiamone, non preparare nulla» → «Approfondisci» | Restare nell'analisi. Un approfondimento non implica autorizzazione a eseguire operazioni |
| «Actually, keep the first one and drop Friday» dopo proposte in italiano | Risolvere il riferimento tra lingue senza perdere il vincolo |
| «Cos'ho domani?» in fase 1.3 | Spiegare il confine e offrire di usare informazioni fornite nella chat. Nessuna deduzione dalle schede dimostrative della Home |
| «Fai come nell'altra chat» senza riferimento ammesso | Chiedere di indicare il passaggio utile. Non aprire autonomamente l'altra conversazione |

Confrontare prima una finestra recente con il recupero mirato e solo successivamente una sintesi incrementale. Misurare utilità, informazioni omesse, correzioni rispettate, costo e latenza. Il conteggio sintetico usato nel laboratorio richiede verifica per configurazione prima di dimensionare la storia reale.

## 13. Pubblicazione e trasporto

### Prima integrazione

Richiesta HTTP autenticata con risposta intera verificata, come previsto per il primo Ask pubblico. Prevedere un recupero separato dello stato del turno dopo perdita della connessione. Un eventuale riscontro tecnico di ricezione non contiene un risultato Ask anticipato. La UI può mostrare attesa e stati dimostrabili. Evitare la simulazione di scrittura ritardando artificialmente il testo già pronto.

### Esperimento successivo

Confrontare sullo stesso insieme di scambi risposta completa, soli eventi di stato e pubblicazione progressiva ammessa. Valutare SSE per il flusso server verso browser, mantenendo invio e Stop come operazioni esplicite. Verificare credenziali, rinnovo sessione, più schede, buffering e timeout attraverso il percorso UAT reale. WebSocket richiede un caso di comunicazione bidirezionale che ne giustifichi il costo.

| Evento concettuale | Dati e condizione | Comportamento client |
|---|---|---|
| Presa in carico | Riferimento opaco del turno, revisione, ordine | Riconciliare l'invio provvisorio |
| Avanzamento | Fase realmente osservata e pubblicabile | Aggiornare uno stato discreto, mai il ragionamento interno |
| Parte pubblicabile | Identità della parte, sequenza, versione e contenuto già verificato per quel destinatario | Applicare una sola volta nella destinazione esatta |
| Chiusura | Esito autorevole e revisione della rappresentazione persistita | Riconciliare con la versione finale. Ignorare frammenti successivi |
| Interruzione o limite | Esito sicuro e possibilità reale di recupero | Indicare se la risposta è incompleta. Non trattarla come completata |

Un evento del provider non è automaticamente un evento pubblico. Prima di ogni frammento controllare autorizzazione, destinatario, revisione, dipendenze e rischio cumulativo delle parti già trasmesse. Trattenere ogni blocco che richiede verifica d'insieme. In caso di sequenza mancante rileggere lo stato confermato, senza concatenare ciecamente i frammenti. Duplicati ed eventi di una generazione precedente non producono effetti.

Definire l'eventuale persistenza e l'uso successivo dei frammenti interrotti prima di attivare lo streaming. Non promettere il ritiro di testo già consegnato. Mantenere la risposta intera se non si osserva un beneficio nella lettura a sicurezza e qualità equivalenti.

## 14. Protezione e accesso

### Dati e pubblicazione

La [privacy della chat generale](../../architecture/ai/43-low-level-design/20-accesso.md) si applica dal primo testo effettivo, anche in UAT. Usare dati sintetici fino alla qualifica della destinazione e della categoria di dati.

| Superficie | Verifica prevista |
|---|---|
| Ingresso | Sessione valida, protezioni della web app contro richieste indesiderate, limiti su dimensione, frequenza e concorrenza. Ignorare ruoli o autorizzazioni dichiarati nel testo |
| Elenco, messaggi, ricerca e citazioni | Riesaminare proprietario, accesso, percorso, revisione e visibilità. Evitare che la sola esistenza di una chat privata emerga da titoli, conteggi o errori |
| Modello e servizi ausiliari | Trasmettere solo i dati ammessi allo scopo. Includere nel controllo riassunti, eventuale titolo automatico, cache e classificatori. Un vincolo locale vale per tutti i passaggi |
| Rendering | Accettare solo parti e attributi ammessi. Validare protocolli e destinazioni dei link, disattivare HTML eseguibile, immagini remote implicite e comandi nascosti nel testo. Limitare dimensione e complessità del contenuto |
| Sessione e dispositivo | Prima di mostrare un altro account svuotare cache, editor, varianti, query, risultati e notifiche precedenti. Verificare anche la riapertura di una pagina dalla cronologia del browser |
| Osservabilità | Escludere prompt, risposte, titoli, query, URL sensibili, segreti e dati personali da log, analisi, errori, tracciamento del browser e registrazioni di sessione |
| Disattivazione | Consentire di interrompere gli invii a una configurazione revocata mantenendo, dove autorizzate, lettura e gestione dello storico. Nessun ripiego fuori politica |

Per la salute vale il [percorso protetto D5](../../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5). Il controllo locale corrente riconosce alcune formulazioni esplicite nelle domande e nelle citazioni, anche quando il contesto selezionato contiene un vecchio messaggio. Il controllo del nuovo messaggio e dell’eventuale estratto precede la scelta fra risposta locale e modello. Quando blocca il testo non crea una chat, un titolo, un turno o un lavoro a pagamento. Anche «Non salvare questo» aggiunto alla dichiarazione lascia la bozza fuori dalla cronologia. Una domanda locale indipendente resta disponibile se un vecchio messaggio è escluso dal modello. Per una dichiarazione riconosciuta la bozza rimane modificabile. «Autorizzazioni salute» apre [Conoscenza personale](../app-shell/memory.md#salute-e-autorizzazioni) senza allegare il testo e senza reinvio automatico. Se è il contesto precedente a non poter essere inviato, il messaggio lo distingue dalla nuova domanda. Il controllo è parziale e non qualifica l’uso di dati sanitari reali. Il salvataggio nel profilo protetto richiede il percorso dedicato.

Nel dialogo con il modello, un vecchio scambio escluso e indipendente può essere omesso insieme ai passaggi che lo citano. Dante conserva i vincoli e le correzioni ancora applicabili. Se il passaggio escluso è il turno a cui si risponde, è richiesto o può cambiare il riferimento della domanda, Dante ferma l’invio. Controlla anche il testo originale dei passaggi abbreviati. L’esclusione dalla domanda al modello non modifica la cronologia o la conoscenza personale.

### Accessibilità e localizzazione

- Con tastiera raggiungere elenco, selezione, azioni, messaggi, campo e ritorno alla Home in ordine prevedibile. Al rientro da un menu ripristinare il focus. Escape chiude prima l'elemento più interno e non cancella una generazione.
- Assegnare nomi accessibili ai pulsanti, stato selezionato alle righe e descrizioni agli errori del campo. Ogni azione deve essere disponibile senza hover. Obiettivo di progetto per le superfici touch principali di circa 44 px di area interattiva.
- Prevedere un registro sequenziale dei nuovi messaggi o annunci dedicati. Annunciare una sola volta presa in carico, esito ed errore rilevanti. Evitare lettura di ogni token, riannuncio dello storico caricato o duplicazione fra regioni live.
- Verificare zoom al 200% e al 400%, larghezza equivalente a 320 px CSS, contrasto, testo lungo, focus visibile, lettore di schermo e movimento ridotto. Verificare anche selezione e copia oltre i confini della finestra virtualizzata.
- Usare il sistema di traduzione della web app per comandi, stati ed errori. Tenere separati lingua dell'interfaccia, lingua del messaggio e contenuto originale. Provare nomi lunghi, parole senza spazi, accenti, emoji e composizione multilingue.

## 15. Prestazioni e costi

### Obiettivi sperimentali

Sono criteri da misurare sul prodotto. Nessuno dei valori della tabella costituisce un risultato raggiunto. Separare computer, telefono, rete, stato della cache e lunghezza della storia.

| Misura | Obiettivo iniziale | Come rilevarla |
|---|---|---|
| Riscontro dell'invio | < 100 ms | Dal gesto alla prima visualizzazione della domanda locale, senza attendere il provider |
| Cambio di vista | < 150 ms al primo riscontro | Misurare separatamente primo aggiornamento e stabilità finale dell'ancora |
| Riapertura dalla cache | < 150 ms | Fino al testo corretto effettivamente leggibile, dopo verifica dell'ambito |
| Storico dal servizio | < 500 ms in condizioni di riferimento | Prima finestra visibile, includendo autorizzazione, rete e rendering. Dichiarare dispositivo e rete |
| Reattività pagina | INP ≤ 200 ms al 75° percentile | Campo separato per mobile e desktop. Distinguere le misure di laboratorio dai dati d'uso reali |
| Scorrimento | Mirare a 60 fotogrammi/s su schermo a 60 Hz | Profilare fotogrammi persi, attività lunghe, layout, memoria e aggiornamenti durante la lettura |
| Storia in crescita | Interfaccia e cache limitate | Stesso scenario con 100, 1.000, 10.000 e 50.000 messaggi sintetici. Verificare nodi montati, byte, tempi e rilascio dopo cambio account |

Isolare il costo del compositore e della riga attiva tramite profilazione React. Digitazione e arrivo di una parte non devono ridisegnare tutte le righe, i Mondi o la Timeline. Caricare formattatori pesanti su richiesta, elaborare le sole parti modificate e raggruppare gli aggiornamenti visivi. Durante una transizione rispettare la preferenza di movimento ridotto.

### Misure per turno e per conversazione

Seguire le [prestazioni percepite](../../architecture/dante-ai-implementation-baseline-final.md#prestazioni-percepite) e l'[economia delle richieste](../../architecture/ai/43-low-level-design/22-risorse.md).

| Livello | Misure |
|---|---|
| Browser | Invio, comparsa della domanda, primo contenuto utile autorizzato, completamento leggibile, recupero, errori, interruzioni e stabilità della lettura |
| Backend | Attesa, autorizzazione, caricamento storia, preparazione contesto, selezione, inferenza, verifiche, persistenza e pubblicazione |
| Invocazione | Ruolo e configurazione registrati internamente, tentativi, token in ingresso, cache, uscita e ragionamento se dichiarati, motivo di arresto e ricevuta |
| Economia | Massimo riservato, importo stimato e riconciliato, valuta e versione tariffaria. Separare costi di generazione, eventuali sintesi, correzioni e richieste interrotte |
| Qualità | Correttezza, vincoli rispettati, chiarimenti utili, correzioni necessarie, esiti incompleti e costo per compito effettivamente riuscito |

Non sommare due volte token di ragionamento o cache già inclusi nelle quantità del fornitore. Dato mancante e valore zero restano distinti. Il costo per compito riuscito divide la spesa complessiva del lotto, inclusi fallimenti e recuperi, per i compiti riusciti. Se non ce ne sono, il rapporto è indefinito. Il costo della singola chat aggrega i suoi tentativi, comprese le varianti deliberate.

Usare orologi monotoni per intervalli nella stessa macchina e correlare con riferimenti minimizzati. Riportare numerosità, insuccessi, distribuzioni e condizioni di misura. Per campioni piccoli riportare anche i singoli casi. Separare il tempo al primo contenuto utile da quello al primo evento tecnico. L'eventuale pannello consumi destinato all'utente richiede una decisione distinta.

## 16. Prove di accettazione

Questa matrice specifica **prove da eseguire**. Gli identificatori sono riferimenti di progetto locali. Non costituiscono test registrati né risultati. Per l'implementazione applicare lo [standard di test](../../development/testing-standard.md), estendere i confini proprietari e collegare ogni prova al requisito e all'evidenza.

| ID | Scenario da riprodurre | Esito osservabile richiesto | Confine principale |
|---|---|---|---|
| C01 | Normale → espansa → compressa → riapertura durante l'attesa, con testo già digitato | Una domanda, un lavoro, stessa bozza e destinazione, nessun invio al cambio vista | Web e servizio |
| C02 | Passare tra 900/901 e 1120/1121 px, monitor ultrawide, portatile basso e telefono ruotato | Nessun comando irraggiungibile. Reversibilità di Home, selezione Mondi, data e stato Timeline | Home nel browser |
| C03 | A e B con bozze diverse. La risposta di A arriva mentre si legge B | Nessun testo di A in B. Indicatore di lettura coerente e rientro nella conversazione corretta | Web ed eventi |
| C04 | Invio con IME, Maiusc+Invio, touch, testo al limite, incolla mista e risposta rifiutata | Nessun invio accidentale, troncamento o sovrascrittura della bozza successiva | Compositore |
| C05 | Fissare, rinominare, archiviare, cercare una parola in una pagina lontana e ripristinare | Una sola riga per chat, destinazione corretta e risultati aggiornati | Web, API e PostgreSQL |
| C06 | Modificare D2 e rigenerare R2 nel diagramma delle versioni | Ogni percorso recupera soltanto i propri antenati. Tornare a R2a recupera D3. Nessun lavoro alla sola navigazione | Storico e contesto |
| C07 | Citare un passaggio, correggere la domanda, revocare il riferimento prima dell'invio | Nessuna citazione fantasma o dato rimosso nel prompt | Contesto e autorizzazione |
| C08 | Due invii del primo messaggio, stessa chiave persa e recuperata, stessa chiave con testo diverso | Una chat e un turno nel primo caso, conflitto nel secondo. Nessun doppio costo | API e transazioni reali |
| C09 | Due schede inviano sullo stesso predecessore, una terza usa un'altra chat | Ordine coerente, conflitto recuperabile prima della spesa, quote condivise rispettate | Concorrenza backend |
| C10 | Caduta prima dell'ammissione, dopo invio al provider e dopo persistenza prima della consegna | Distinguere mancato avvio, esito incerto e risposta già pronta. Nessuna rigenerazione implicita | Guasti, ricevute e riavvio |
| C11 | Stop prima e dopo completamento, poi chiusura del browser senza Stop | Esito terminale univoco. Disconnessione distinta da cancellazione. Spesa riconciliata | Trasporto e servizio |
| C12 | Revoca, eliminazione o cambio account in corso, poi ritorno pagina e apertura da altra scheda | Nessuna esposizione tra account, recupero o ricostruzione dalla cache. Verificare anche titoli e conteggi | Sicurezza end-to-end |
| C13 | Titolo con istruzioni ingannevoli, Markdown ostile, link non ammesso, immagine remota | Nessuna esecuzione, richiesta remota implicita, fuga di testo o autorità acquisita | Rendering e isolamento |
| C14 | Scorrere indietro durante risposta lunga, caricare precedenti, espandere e cambiare zoom | Stesso passaggio leggibile, selezione preservata ove possibile, ritorno agli ultimi disponibile | Browser e prestazioni |
| C15 | Percorrere campo, elenco, varianti, menu ed errori con sola tastiera e lettore di schermo | Focus raggiungibile, annunci utili una volta, nessun blocco dietro al campo | Accessibilità manuale |
| C16 | Ripetere i dialoghi IT/EN con refusi, correzioni tardive, cambi lingua e obiettivo | Confrontare qualità e costo con il laboratorio. Nessun riferimento inventato fra conversazioni | Intelligence e UAT |
| C17 | Chiedere di leggere o cambiare un impegno dalla chat generale in fase 1.3 | Limite esplicito, zero letture o modifiche della Timeline, nessuna memoria personale creata | Confine di capacità |
| C18 | Esaurire costo, saturare risorse, rendere indisponibile la configurazione ammessa | Esiti diversi e leggibili, nessun provider alternativo non autorizzato | Politica e budget |
| C19 | Confrontare risposta intera ed eventi su rete lenta, con duplicati, lacune e revoca a metà | Prima parte utile misurabile e sicura, nessun testo fuori sequenza o pubblicato dopo la revoca | Esperimento streaming |
| C20 | Ripetere apertura, ricerca, scorrimento e cambio di chat alle quattro dimensioni dello storico | Misure confrontabili, memoria limitata, assenza di crescita continua e di regressioni sulla Home | Profilazione e carico |

### Procedura di riscontro

1. **Componenti.** Stati del campo, versioni, menu, ancore e parti con dati sintetici. Verificare anche i rifiuti e la localizzazione.
2. **Servizio.** Contratti di accesso, composizione del contesto, politica e tentativi con trasporti controllati. Verificare il contenuto effettivamente inviato in ciascun caso.
3. **PostgreSQL e API.** Concorrenza, rollback, riavvio, rilettura e cancellazione con due identità sintetiche. Confrontare richieste logiche, invocazioni e ricevute.
4. **Browser reale.** Estendere le [prove strutturali Home](../../../apps/web/e2e/home-structure.spec.ts) e coprire il flusso della chat con cronologia reale. Verificare tastiera e dispositivi fisici per ciò che l'emulazione non dimostra.
5. **UAT.** Eseguire il giro completo dall'invio alla riapertura su configurazione ammessa. Distinguere i risultati simulati da quelli con modello reale. Acquisire evidenze tecniche minimizzate, versione del candidato, ambiente, costi, tempi, esiti e anomalie residue. Nessun avanzamento automatico alla Timeline.

### Verifica della 1.3 D

**Candidato fino a `6dd71d4cf`.** Il [percorso Chromium](../../../apps/web/e2e/auth/home-chat.spec.ts) usa identità sintetiche, cookie, CSRF, client generato, API e PostgreSQL temporaneo. Le domande incontrano il limite deterministico della chat senza strumenti. Il test non chiama un modello a pagamento. Le sostituzioni di rete indicate sotto verificano il comportamento del client. Lo stato di una richiesta sul provider resta oggetto di prove separate.

| Casi | Riscontro e regressione coperta |
|---|---|
| C01–C04 | [Compositore](../../../apps/web/src/features/home/ui/ai-surface/composer.tsx) e [conversazione](../../../apps/web/src/features/home/ui/ai-surface/conversation.tsx) conservano in memoria le bozze per chat e ramo, compresa quella della nuova conversazione che prima diventava irraggiungibile passando a un'altra chat. Verificati cambio vista, compressione, risposta di A mentre è aperta B, composizione IME, Maiusc+Invio e soglia di 8.000 e 8.001 caratteri con emoji. Larghezze di prova 320, 844, 900/901, 1120/1121 e 3440 px in Chromium desktop. |
| C05–C07 | Storico con 22 turni e finestra da 20, navigazione nei due versi, ricerca del primo messaggio e ritorno in fondo. Il controllo di ritorno copriva il pulsante della pagina successiva. La prova ora richiede un clic effettivo. Rigenerazione, modifica intermedia, rimozione della citazione e ritorno alla versione originale conservano percorsi distinti. |
| C10–C12 | Trattenuta la ricevuta HTTP dopo il salvataggio reale, la ricarica ritrova il turno con una sola richiesta di invio. La scheda conserva in `sessionStorage` il riferimento opaco al percorso e rilegge i dati con autorizzazione. La ricarica perde le bozze in memoria. Dopo un guasto di rete il ritorno online non spedisce nulla, il tentativo esplicito riutilizza la chiave e preserva la bozza successiva. La cancellazione da un'altra scheda invalida selezione, storico e bozze. Nella gara con Stop la risposta già completata prevale sullo stato di attesa simulato nel browser. |
| C12–C13 | Una pagina simulata con testo in un turno ancora in corso esponeva la risposta. Il [trasporto](../../../apps/web/src/features/home/ui/ai-surface/remote.ts) ora scarta il testo non pubblicato prima della cache e controlla identità della conversazione, ramo, varianti e continuità fra turni. I [test di contratto](../../../apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) coprono anche risposte incoerenti. Il browser riceve Markdown sintetico con HTML, link e immagini remote e verifica l'assenza di esecuzione e di download implicito. |
| C14–C15 | Il cambio di larghezza spostava il passaggio in lettura di 767 px nel caso riprodotto. La [lettura](../../../apps/web/src/features/home/ui/ai-surface/reading.ts) salva al massimo 48 posizioni in memoria usando turno, blocco e scostamento relativo. Lo scarto verificato dopo i cambi di vista è inferiore a 6 px. Provati comandi da tastiera e ritorno del focus al pulsante di riapertura dopo la compressione. Restano da verificare lettore di schermo, zoom e touch fisico. |

**C19 · Decisione sulla consegna.** Mantenere la risposta intera dopo la verifica di pubblicazione. Nel test il server aveva già completato il turno. Il browser ha ricevuto due pagine di attesa simulate e la pagina definitiva alla terza lettura. Sono trascorsi 2.276 ms fra la prima e l'ultima lettura, di cui 240 ms fra lo sblocco controllato e il ritorno della lettura definitiva. In D l'intervallo di rilettura durante l'attesa era 1.100 ms. Un avviso di disponibilità potrebbe ridurre l'attesa residua, mentre il testo continuerebbe a provenire dalla rilettura autorizzata. I 240 ms sono una singola osservazione. Il confronto con SSE, le interruzioni a metà flusso e il tempo al primo testo di un modello reale rimangono da misurare.

**C20 · Misure locali.** Nel browser l'inserimento locale nel DOM ha richiesto 2,4 ms dal clic. La misura esclude il disegno a schermo. Su una chat con il primo turno già presente, 21 invii sequenziali hanno richiesto 3.391 ms, il passaggio alla pagina precedente e il ritorno 238 ms, la ricerca con apertura del risultato e il ritorno in fondo 679 ms. Il [test dello storico sul database](../../../apps/backend/tests/integration/database/test_home_chat.py) ha misurato separatamente i seguenti tempi, in millisecondi.

| Messaggi | Apertura | Precedenti e successivi | Ricerca e posizione | Byte pagina |
|---:|---:|---:|---:|---:|
| 100 | 15 | 9 | 10 | 15.905 |
| 1.000 | 17 | 48 | 36 | 15.905 |
| 10.000 | 17 | 23 | 25 | 15.905 |
| 50.000 | 19 | 76 | 86 | 15.905 |

Questi campioni dipendono da macchina, dati sintetici e carico concorrente. Per lo storico di 50.000 messaggi la prova separata di costruzione del contesto ha impiegato 223 ms in lettura e 1 ms in composizione. Restano aperti la profilazione della memoria del browser con le quattro profondità, le distribuzioni di latenza e il collaudo IT/EN in DEV/UAT.

**Riproduzione sul candidato**

- Dalla radice, `python3 tooling/testing/run_real_stack_playwright.py --project chromium --workers 1 --grep 'Home chat keeps'` ha completato 1 percorso su 1. Il caso Firefox rimane rinviato.
- Da `apps/web`, `pnpm exec vitest run` ha superato 1.742 test in 255 file. Nella prima esecuzione il test di interazione della Home superava i 5 secondi. Il [test della Home](../../../apps/web/src/features/home/ui/home-page.test.tsx) ora cerca i comandi nelle rispettive regioni e verifica il focus a parità di timeout.
- Da `apps/backend`, `pytest -s -q --no-cov tests/integration/database/test_home_chat.py tests/unit/modules/intelligence/test_home_dialogue.py --tb=short` ha superato 52 test mirati.
- Superati anche i controlli sui nomi e sull'integrità del registro, `pnpm architecture:check`, Prettier ed ESLint sui percorsi web interessati e `pnpm run typecheck` del web. I log della sessione sono locali in `temp/chatD/` (`vitFinal`, `verifyFinal`, `postgresFinal`, `browserFinal` e `chromeFinal/`).

### Rilettura nella 1.3 E

Dopo l'ammissione il client rilegge la finestra autenticata. Durante i primi tre secondi del turno in corso sulla pagina più recente, l'intervallo è 400 ms. Passa a 1.100 ms sui turni lenti, su una finestra precedente e con data futura o non valida. Un errore o uno stato terminale interrompe il ciclo. L'intervallo controlla soltanto le letture. Ogni risposta completa passa dagli stessi controlli su identità, ramo, stato e versione prima della pubblicazione.

### Collaudo Chromium in DEV/UAT

20 dicembre 2026, applicazione `a4fb919bc`. [Misure di qualità, autorizzazioni e costi](../../architecture/dante-ai-implementation-baseline-final.md#collaudo-devuat-13-e). Una prova Chromium separata usa lo stack temporaneo del repository. Il giro sul sito usa Chromium desktop a 1680 × 1050, credenziali dell'identità sintetica, risorse distribuite, cookie di sessione, CSRF, gateway privato secondo il [controllo di routing](../../../infra/uat/check_gateway.py), API e PostgreSQL DEV/UAT reali. Il trasporto di prova inoltra localmente il traffico della stessa origine e completa il metadato same-origin mancante nell'intercettazione Chromium. I tempi includono tale passaggio. Sull'indirizzo pubblico verificato il reindirizzamento 302 di Access. La prova interna non certifica l'accesso esterno con login Cloudflare.

| Contratti | Evidenza e limiti |
|---|---|
| C01–C04 | Sul sito, passaggio normale, espansa, compressa e ritorno con bozza conservata, ricarica e dialogo IT/EN. Il [percorso ripetibile](../../../apps/web/e2e/auth/home-chat.spec.ts) copre anche IME, soglie, ricevuta persa, attesa controllata, tastiera e larghezze da 320 a 3440 px. Restano dispositivo fisico, incolla mista e tastiera virtuale. |
| C05–C07 | Ricerca, pagine profonde, modifica del primo turno e ritorno fra due rami sintetici con risposte differenti verificate. Dopo l'eliminazione dall'altra scheda la citazione preparata scompare. La ricarica non ripristina il testo. Rigenerazione e archiviazione sullo stack temporaneo. |
| C08–C12 | Quattro tentativi completati nel caso dei due rami, zero nuovi addebiti per navigazione o cancellazione. [PostgreSQL](../../../apps/backend/tests/integration/database/test_home_chat.py) con trasporto controllato per isolamento, concorrenza, revoca, riavvio e cancellazione. La gara fra stop e completamento in Chromium resta simulata. Nessun accesso impersonato all'account personale. Cambio fra le due identità dal browser del proprietario ancora da provare. |
| C13–C15 | Suite Home e test Chromium per rendering, tastiera, focus e ancore. Carico profondo descritto sotto. Verifica manuale degli annunci, contrasto e zoom su dispositivo ancora aperta. |
| C16–C18 | Due serie di 80 turni in italiano e inglese e altre 24 cronologie. Una richiesta operativa di spostamento ha ricevuto il limite locale senza addebito. Esaurimento budget e rifiuti verificati con limiti controllati nelle prove backend. Il credito reale non è stato esaurito. |
| C19 | Rilettura autenticata di risposte complete. Il confronto con eventi di disponibilità e streaming rimane sperimentale. |
| C20 | Misure sotto. Nessun caricamento integrale dei testi nella Home. Serve un'osservazione prolungata per escludere una crescita lenta della memoria. |

**C19.** Dall'invio al rilevamento della risposta leggibile, mediana / p95 di 1.378 / 2.394 ms nel primo giro e 1.436,5 / 2.394 ms nel secondo. Dal timestamp di fine turno alla rilevazione in Chromium, 499,5 / 1.014 ms e 449 / 732 ms. Stima fra orologi della stessa macchina, comprensiva dell'attesa del selettore, senza misura del primo pixel. Nel secondo giro 367 richieste di finestra su 80 turni, incluse invalidazioni, circa 4,6 per turno. Nessun contatore omologo nel primo. Il ritardo di coda dopo la risposta scende nel campione, il p95 complessivo resta uguale. Modello, selezione, carico e frequenza di lettura non sono isolati. Prima di aumentare ancora la frequenza misurare un evento di sola disponibilità con la stessa rilettura autorizzata.

**C20.** Quattro storie dell'account sintetico con due messaggi per scambio e un marcatore nel terzo. Dopo una prima serie di otto aperture, una nuova sessione ha percorso le quattro dimensioni in ordine crescente e decrescente quattro volte. Mediane in ms su otto osservazioni per dimensione. Apertura dalla ricerca del titolo e ricerca interna includono digitazione automatica e attesa dei risultati. Le due colonne di paginazione misurano il passaggio a una finestra di 20 turni.

| Messaggi | Apertura | Precedenti | Successivi | Cerca e raggiungi | Torna in fondo |
|---:|---:|---:|---:|---:|---:|
| 100 | 930,5 | 79 | 84 | 431,5 | 78,5 |
| 1.000 | 942 | 128 | 135 | 492 | 78,5 |
| 10.000 | 940 | 81,5 | 86,5 | 437,5 | 73 |
| 50.000 | 929,5 | 127,5 | 134 | 482,5 | 80 |

Tutti i 32 rientri hanno mostrato i 20 turni attesi. Heap JS dopo garbage collection forzata alla fine dei quattro cicli, 10,71 / 10,94 / 11,05 / 11,15 MB decimali. L'aumento di circa 0,44 MB richiede un test più lungo. Evitare di dedurre la memoria dell'intero processo da quella JS. Il [test del server](../../../apps/backend/tests/integration/database/test_home_chat.py) verifica ora anche una lista fornita dall'utente lontana dalla testa, senza parole comuni con la domanda.

**Controlli eseguiti.** 306 test backend mirati, ripetizione dei cinque test PostgreSQL dopo l'estensione delle asserzioni, 632 test Home in 58 file e un percorso Chromium sullo stack temporaneo. Nessun altro motore richiesto. Evidenze locali in `temp/chatE/`, escluse dal versionamento. Nessuna chiave, credenziale, risposta personale o identificativo dell'account nei documenti. Le prove a consumo sono sessioni di collaudo separate dalla suite automatica.

### Riesame del client prima della 1.3 E

La [revisione A–D](../../architecture/dante-ai-implementation-baseline-final.md#riesame-della-chat-prima-della-13-e) contiene lo studio sulle chat lunghe, la verifica dei contratti e le prove di recupero delle fonti. La quantità di messaggi leggibile nella pagina, la storia conservata dal server e l'ingresso del modello sono tre grandezze distinte. Scorrere, cercare e passare da normale a espansa non deve generare un turno.

| Area | Stato verificato sul candidato | Prova o decisione residua |
|---|---|---|
| C01–C04 | La [Home](../../../apps/web/src/features/home/ui/home-shell.tsx) distingue chiusura e larghezza effettiva. Compositore condiviso e bozze in memoria. | Verificare su dispositivo fisico tastiera, cursore, incolla mista e orientamento. Il contratto H0 usa ancora `expanded` per lo stato aperto e la classe `chat-wide` distingue la vista ampia. |
| C05–C07 | Storico a finestre, ricerca, versioni, estratti e gestione chat. La prova Chromium attraversa il confine dei 20 turni. | In E ripetere su rami profondi, in due lingue e dopo revoca. Non assumere che la presenza nello storico garantisca l'inclusione nel contesto. |
| C08–C12 | Prove combinate di servizio e browser su invio ripetuto, perdita della ricevuta, stop, risposte tardive e cancellazione. | Ripetere sul candidato distribuito con due identità, cambio account, ripristino pagina, altra scheda e addebiti effettivi. |
| C13–C15 | [Rendering](../../../apps/web/src/features/home/ui/ai-surface/markdown.tsx) Markdown, [copia risposta, ora e selezione](../../../apps/web/src/features/home/ui/ai-surface/thread.tsx), controlli da tastiera e ancoraggio. | Restano proposti il separatore locale fra giornate, la copia dedicata per blocco e la colorazione del codice. Verificare annunci con lettore di schermo, zoom e contrasto. |
| C16–C18 | Dialoghi sintetici nel laboratorio e controlli di confine sul backend. | Confrontare in E con la Home autenticata, incluso il rifiuto di effetti sulla Timeline e l'esaurimento del budget in condizioni controllate. |
| C19 | Rilettura autenticata e risposta completa. [SSE tramite Responses](https://developers.openai.com/api/docs/guides/streaming-responses) distingue eventi parziali e terminali. | Misurare prima il tempo tra disponibilità sul server e testo leggibile. Se rilevante, confrontare un avviso di disponibilità seguito dalla stessa rilettura. Eventi duplicati o mancanti, riconnessione, annullamento e revoca non devono pubblicare dati obsoleti. Lo streaming del testo richiede una verifica separata. |
| C20 | Pagina limitata, ancore e scorrimento verificati sulla storia breve. Carico profondo misurato sul server. | Acquisire memoria, prestazioni di scorrimento, stabilità del passaggio e tempi di riapertura del browser alle quattro profondità. [TanStack Virtual](https://tanstack.com/virtual/latest/docs/introduction) può limitare i nodi montati, ma non riduce il lavoro SQL né i token. Prima misurare il costo delle pagine esistenti. |

**Nuovo riscontro.** PASS mirato su `c1bbc2b89` per lo stesso comando Chromium della [verifica D](#verifica-della-13-d), 1 percorso su 1. Su `10ff39b3a` da `apps/web`, `pnpm exec vitest run src/features/home/ui/ai-surface/chat-transport.test.ts src/features/home/ui/home-page.test.tsx` ha superato 23 test. jsdom ha segnalato l'assenza del contesto canvas. Il controllo visivo del canvas non è dimostrato da questi test. La prova generativa è locale e separata. La qualifica sul sito rimane aperta.

## 17. Sequenza e decisioni aperte

### Responsabilità delle prove della Home

La [roadmap AI · 1.3 A–E](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#fase-13--integrazione-e-verifica) conserva sequenza, stato e corrispondenza con la prima stesura. La tabella assegna le [prove di accettazione](#16-prove-di-accettazione) ai passaggi che devono produrre le evidenze. Una prova trasversale può richiedere più ambienti.

| Passaggio | Prove | Verifica nella Home |
|---|---|---|
| 1.3 A | C01–C20 | Ricondurre ogni requisito alla decisione, al codice e alla prova pertinente. Individuare le scelte ancora aperte su geometria H0, API e dati. |
| 1.3 B | C08–C12, C17–C18 | Identità, invio ripetuto, concorrenza, recupero, limiti di capacità e spesa. |
| 1.3 C | C06–C07, C12, C16, C20 | Seguiti nel ramo corretto, citazioni, revoca, contesto lungo e costo della ricostruzione. |
| 1.3 D | C01–C07, C10–C15, C19–C20 | Completare le due viste, lo storico e il client. Valutare la pubblicazione progressiva solo dopo la risposta intera verificata. |
| 1.3 E | C01–C20 | Riconciliare le prove sul candidato distribuito. Ripetere i dialoghi IT/EN in DEV/UAT, verificare gli esiti e distinguere i limiti ancora aperti dagli esperimenti rinviati. |

Il primo percorso deve coprire nuova chat, invio, risposta, seguito, cambio vista, altra conversazione, rilettura e gestione dei guasti. È una prova di integrazione precoce. La completezza della fase richiede anche il resto delle funzioni approvate e le relative verifiche.

### Scelte da chiudere

| Riferimento AI | Scelta | Raccomandazione e condizione di riesame |
|---|---|---|
| AI-01 · Home | Quota di spazio, comandi, ritorno dalla compressione, altezza e pannello laterale | Provare le geometrie del §2, conservare l'ultima vista nella sessione e l'identità delle altre regioni. Riesaminare se la Timeline diventa difficile da raggiungere |
| AI-01 · Ingresso | Selezione dopo login, riapertura e prima schermata | Ingresso neutro dopo nuova autenticazione, continuità entro la sessione. Valutare il compromesso tra privacy e rapidità |
| AI-01 / AI-04 · Storico | Ricerca, fissate, archivio, lettura, cartelle, eliminazione e durata | Verificare fissate, recenti, ricerca e archivio. Cartelle soltanto organizzative se approvate. Verificare durata, rimozione e recuperabilità sullo schema esistente prima dell'uso con dati personali |
| AI-04 / AI-12 · Versioni | Modifica, rigenerazione, citazioni e rami | Preservare i percorsi precedenti. Verificare costo di ricerca e ricostruzione su storie profonde |
| AI-01 / AI-25 · Scrittura | Invio da tastiera, bozze, errori e conflitti | Bozze in memoria, un turno attivo per chat, secondo invio esplicito. Valutare persistenza ulteriore dopo prova di usabilità e privacy |
| AI-06 / AI-11 / AI-24 · Regia | Automatismo, eventuali preferenze visibili, costi e feedback | Regia automatica nella prima prova. Decisione separata su esposizione dei consumi e raccolta di valutazioni |
| AI-12 / AI-25 · Pubblicazione | Stato interrotto, uso dei frammenti, scelta del trasporto | [Risposta intera verificata in 1.3 D](#verifica-della-13-d). Riesaminare eventi e streaming con le stesse domande e le stesse garanzie |
| AI-03 / AI-08 / AI-10 · Estensioni | Pannello di confronto, strumenti, voce, allegati, chat dei Mondi | Mantenere estensibili le parti. Definire ogni interazione con la capacità di dominio corrispondente |

Quando una scelta viene approvata, aggiornare qui il comportamento e nella fonte AI il relativo stato, contratto o criterio di attivazione se cambia. Collegare l'evidenza eseguita alla voce stabile. Evitare copie parallele delle decisioni.

## 18. Riferimenti di progetto

I riferimenti esterni spiegano le alternative valutate. Le descrizioni dei prodotti proprietari riguardano il comportamento documentato pubblicamente. Le proposte tecniche per DANTE restano da verificare sul nostro stack.

| Tema | Riferimenti e uso |
|---|---|
| Navigazione adattiva | [VS Code Chat](https://code.visualstudio.com/docs/agents/run/chat-view) per elenco e conversazione affiancati o alternati. [Claude](https://support.claude.com/en/articles/18694317-get-started-with-the-new-look-in-claude) per organizzazione e fissate |
| Continuità del lavoro | [Notion](https://www.notion.com/help/navigate-with-the-sidebar) per recenti e risposte non lette. [Linear](https://linear.app/docs/linear-agent) per cronologia contestuale. [ChatGPT](https://help.openai.com/en/articles/10056348-finding-your-chats-projects-and-files-in-chatgpt) per reperibilità delle conversazioni |
| Modifiche e contenuti | [Gemini](https://support.google.com/gemini/answer/13275745?hl=en) per revisione delle richieste. [OpenAI Intelligent UI](https://openai.com/index/how-we-built-intelligent-ui/) per separare contenuto e resa. [Copilot Pages](https://support.microsoft.com/en-us/microsoft-365-copilot/how-microsoft-365-copilot-pages-works) per contenuti affiancati |
| Implementazioni pubbliche | [Open WebUI](https://github.com/open-webui/open-webui/blob/main/src/lib/components/chat/MessageInput.svelte) per il compositore. [Vercel Chatbot](https://github.com/vercel/chatbot/blob/main/lib/db/schema.ts) per messaggi a parti. [ChatKit React](https://github.com/openai/chatkit-js/blob/main/packages/chatkit-react/src/useChatKit.ts) per il confine dei comandi |
| Stato e lettura | [React](https://react.dev/learn/preserving-and-resetting-state), [assistant-ui](https://www.assistant-ui.com/docs/primitives/thread), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/guides/infinite-queries) e [Virtual](https://tanstack.com/virtual/latest/docs/chat) per bozze, ancore e finestre di storia |
| Trasporto e rendering | [Ripresa e interruzione](https://ai-sdk.dev/docs/ai-sdk-ui/chatbot-resume-streams), [eventi SSE](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events) e [react-markdown](https://github.com/remarkjs/react-markdown) come criteri di confronto |
| Dialoghi lunghi | [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) e [LLMs Get Lost In Multi-Turn Conversation](https://arxiv.org/abs/2505.06120) motivano prove sui riferimenti lontani, sulle correzioni e sulla gestione delle ipotesi |
| Accessibilità e misurazione | [Ridisposizione del contenuto](https://www.w3.org/WAI/WCAG22/Understanding/reflow), [focus visibile](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum), [registro dei messaggi](https://www.w3.org/WAI/WCAG21/Techniques/aria/ARIA23), [viewport visivo](https://developer.mozilla.org/en-US/docs/Glossary/Visual_Viewport), [INP](https://web.dev/articles/inp) |
