# C20 · Sicurezza, identità e trasferimenti · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b12a) · [Disegno](../42-high-level-design/20-sicurezza.md) · [Fonti](../42-high-level-design/19-22-evidenze.md#h20) · [Scenari](19-22-accettazione.md#ac20) · [Revisione](19-22-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Obiettivo di C20 è impedire trasferimenti, modifiche e pubblicazioni privi di facoltà, inclusi quelli prodotti indirettamente da recupero, diagnosi e riavvio. I nomi descrivono contratti interni. Nessuna estensione pubblica di Access/Auth.

<a id="c20-01"></a>

## C20-01 · Identità al confine del servizio

| Elemento | Provenienza | Invariante |
|---|---|---|
| Principale interattivo | Sessione verificata da Access/Auth sul server | Vita limitata alla richiesta. Rispettare provenienza browser, protezioni delle mutazioni, requisiti di riautenticazione e stato corrente del conto. |
| Persona di riferimento | Risoluzione del contesto applicativo | La mappatura è verificata dal servizio. Un ID nel testo o nel corpo JSON indica un possibile bersaglio, mai la prova di titolarità. |
| Attore tecnico | Esecutore abilitato a una famiglia di lavori, con identità operativa propria | Può presentare solo una richiesta coperta da mandato valido per quel servizio. Vietato conservare cookie, token del browser o Principal serializzato nella coda. |
| Autore del mandato | Decisione puntuale, delega o regola di iniziativa ammessa | Ambito, oggetti, limiti consumabili e precedente stato controllati dal proprietario. Una delega a leggere periodicamente non include il potere di modificare. |
| Soggetto e altri interessati | Riferimenti di dominio e contesto delle fonti | Distinguere chi ha scritto, di chi si parla e chi può conoscere la risposta. Un pronome ambiguo con conseguenze diverse sospende l'azione. |
| Destinatario e superficie | Servizio proprietario del canale con identità corrente | Verificare chi può materialmente leggere, il tipo di superficie e il dettaglio consentito. |

Risolvere l’ambito prima di cercare risorse per ID. Per ID sconosciuto o estraneo restituire l’esito pubblico omogeneo previsto dalla risorsa, senza comunicare titolo, numero di risultati nascosti, autore o stato di ripetizione. Limitare e rilevare differenze di tempo osservabili senza dichiarare tempi costanti per l’intero servizio. Applicare il controllo anche a file esportati, anteprime, collegamenti diretti, conteggi, cronologia e stato dei lavori.

**Calendario personale.** Per le [letture protette](../../../../apps/backend/src/dante/modules/temporal/availability.py) ricavare la persona dal contesto autenticato o dall’incarico verificato. Controllare account e persona prima di acquisire la radice, dopo l’attesa e prima di emettere la prova. La funzione SQL riceve la persona già autorizzata. Non esporre questo parametro come scelta del client. [Prove con due titolari](../../../workstreams/44-implementation-plan/registro.md#fonti-personali-calendario).

**Identità e costo delle letture.** Nel [controllo per account](../../../workstreams/44-implementation-plan/registro.md#ricerca-per-ambito) confrontare anche il lavoro richiesto al database dal piano riutilizzato. Per una chiave estranea o assente scartare la richiesta puntuale prima di leggere il testo dei turni. Ripetere la verifica di titolarità su rilettura dell’esito e della ricevuta, anche se il client presenta gli identificativi effettivi della precedente sessione.

<a id="c20-02"></a>

## C20-02 · Contratto di decisione

Ogni servizio applica una funzione verificabile con versione e responsabilità esplicite. Schema indicativo della richiesta interna, generata sul server. Esempio del solo avviso e2.

```json
{
  "v": 1,
  "boundary": "publication",
  "actor_kind": "authorized_worker",
  "actor_ref": "svc-panel",
  "principal_basis": "independent_mandate",
  "account_ref": "a7",
  "subject_ref": "person4",
  "mandate_ref": "m21",
  "mandate_revision": 2,
  "work_revision": 3,
  "effect_ref": "e2",
  "source_versions": ["temporal-receipt-r8"],
  "purpose": "private_move_receipt",
  "operation": "panel.publish",
  "audience_ref": "private-a7",
  "destination_profile": "panel.private.v1",
  "requested_fields": ["start", "end", "result"],
  "access_generation": 17,
  "policy_revision": 6
}
```

Gli alias sono leggibili nell’esempio, i riferimenti reali sono tipizzati. Integrare la richiesta con tempo del server, limite di validità, identità dell’operazione, restrizioni e versioni per fonte, prova della decisione se richiesta e generazione della presa. La generazione singola dell’esempio rappresenta un solo ambito. Per più fonti servono dipendenze individuali oppure una generazione comune realmente aggiornata da tutte.

1. Risolvere configurazione, versione dell'operazione e controllo dell'attore. Un valore nuovo non riconosciuto è inammissibile.
2. Intersecare accesso alle fonti, scopo, facoltà dell’operazione, vincoli del soggetto, clausole protette, pubblico, trattamento della destinazione e validità temporale. Ogni divieto applicabile prevale su un permesso generale.
3. Produrre `ALLOW` o `DENY` come nel [contratto esistente](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/policy.py#L11-L24), con riferimenti minimi alle basi e motivo interno circoscritto. Se una vista ridotta è utile, ricostruire un candidato tipizzato meno ampio e valutarlo nuovamente. Non reinterpretare un diniego come consenso parziale.
4. Associare l’esito alla versione del materiale realmente utilizzato e alla destinazione. Scartare l’esito se una dipendenza perde validità. Decisione, uso e riscontro sono fatti diversi.
5. Se la decisione è lecita, verificare ancora possibilità tecnica, risorse ed eventuale termine. Un guasto di policy lascia la singola capacità indisponibile. Mantenere i percorsi indipendenti di stop, restrizione e controllo che possono ancora essere verificati.

Un diniego su e2 già necessario al momento dell’ammissione impedisce e1 se e2 è obbligatorio. Un ritiro successivo a e1 già concluso impedisce e2 e conserva una rappresentazione fedele dell’esito parziale consultabile quando lecito.

**Selezione locale.** Il [motore di scelta](../../../../apps/backend/src/dante/modules/intelligence/application/dispatch.py) tratta il vincolo di elaborazione locale come un requisito anche sulla revisione. Un valore incerto chiude la scelta. Il vincolo non abilita rotte né sostituisce una destinazione esplicitamente vincolata. La sola zona dichiarata non qualifica un adattatore. I due profili interni ammessi per le prove sintetiche richiedono anche trasporto, protocollo, indirizzo, conservazione e classe compatibili. La [verifica in esecuzione](../../../../apps/backend/src/dante/modules/intelligence/application/dialogue.py) ripete il controllo. Nessun modello di laboratorio diventa disponibile per i dati Home.

**Spiegazione del piano.** La [rilettura](../../../../apps/backend/src/dante/modules/chat/presentation.py) richiede ancora la pagina riscontrata, la stessa sessione, la testa corrente e il fuso effettivo. Rivalidare la sessione prima della restituzione. La coincidenza delle prove di lettura non concede l’adozione del piano. Una conferma conserva il controllo della revisione completa anche quando il [motivo](../../../workstreams/44-implementation-plan/registro.md#motivi-piano) resta verificabile.

**Operazioni sulla stessa risposta.** Nella [lettura privata](../../../../apps/backend/src/dante/modules/chat/access.py) acquisire una volta per fase lo stato della stessa sessione, persona e richiesta. Ogni operazione mantiene una decisione distinta e richiede il proprio permesso sia all’ingresso sia alla pubblicazione. Rifiutare l’intera restituzione se manca un solo permesso o se l’istante di consegna precede l’ammissione. Per il piano verificare cronologia, dettaglio del giorno, disponibilità e sessioni. Nessun riuso fra richieste o destinatari.

**Avvisi privati e proposte.** Se la concessione dipende dagli orologi del servizio e della base, [verificarli insieme](../../../../apps/backend/src/dante/modules/watches/authority.py) anche dopo le attese. Per elenco e contatore ripetere una verifica comune per epoca, poi verificare la visibilità di ogni scheda con il permesso specifico. Per le [ricevute degli spostamenti](../../../../apps/backend/src/dante/modules/chat/move_receipt.py) controllare la sessione dopo il conteggio e le scritture di consegna e apertura. Una sessione scaduta non autorizza quel passaggio e non annulla lo spostamento già confermato.

**Agenda con snapshot fisso.** Nel [lettore protetto](../../../../apps/backend/src/dante/modules/temporal/availability.py) la riga dell’agenda non intercetta da sola le modifiche a identità e accesso. Dopo l’ammissione, in REPEATABLE READ e SERIALIZABLE usare anche il [blocco dell’account](../../../database/dictionary/routines/acquire_account_security_lock.json) e, per la richiesta interattiva, quello della sessione corrispondente. Una modifica successiva allo snapshot richiede l’annullamento della transazione e una nuova valutazione nei limiti del [protocollo temporale](protezione-temporale.md). In READ COMMITTED conservare la rivalidazione a ogni passaggio e la possibilità di revoca prima della consegna. L’incarico autonomo conserva la propria prova di autorizzazione. [Casi di concorrenza sul candidato](../../../workstreams/44-implementation-plan/registro.md#carico-servizi-locali).

<a id="c20-03"></a>

## C20-03 · Classificazione e propagazione ai derivati

Le classi seguenti sono convenzioni operative iniziali. Si applicano per campo e combinazione, anche a identificatori e metadati. Non sostituiscono le classi legali. Tutti i percorsi reali richiedono la qualifica del trattamento specifico.

| Materiale | Trattamento interno proposto | Modello o servizio esterno |
|---|---|---|
| Dato sintetico controllato o pubblico | Verificare licenza, provenienza e scopo. Il collegamento a una persona può cambiarne la classe. | Ammissibile su profilo qualificato se anche la richiesta circostante è compatibile. |
| Testo e attività personali ordinarie | Minimo necessario per ciascun consumatore. Indici privati separati per scopo e accesso. | Solo sottoinsieme ammesso dal profilo e dalla scelta applicabile. Altrimenti percorso interno disponibile o servizio ridotto. |
| Informazioni intime, dati delicati, inferenze altamente identificative o riferimenti a terzi | Regola specifica per famiglia. Nel dubbio sospendere l’inferenza e l’indicizzazione facoltative. | Esclusi dal profilo esterno iniziale. Una futura abilitazione richiede specifica qualificazione di dati, uso e destinatario. |
| Credenziali, segreti del servizio, token, materiale di autenticazione | Solo il componente tecnico competente li usa per il proprio protocollo. Intercettare gli inserimenti accidentali prima della persistenza facoltativa. | Mai presenti in prompt, memoria, vettori, argomenti generati dal modello, log o output. Il trasporto autenticato usa il proprio canale tecnico. |
| Provenienza o classificazione irrisolta | Interrompere il trattamento dipendente e risolvere la fonte. | Nessun invio finché la classificazione richiesta è incerta. |

**Composizione.** Per una sintesi derivata da A e B il perimetro di riuso è al più l’intersezione delle facoltà pertinenti, con durata limitata dalla prima dipendenza necessaria che decade. La combinazione può essere più sensibile delle parti. Identificatori sostitutivi, vettori, output del modello, punteggi, motivi di esclusione, distanze e dati di valutazione possono ancora identificare o rivelare la fonte. Per separare A da B ricalcolare davvero sul solo A e ripetere la valutazione. Non rimuovere soltanto il riferimento a B.

**Ramo e segnali congiunti.** Il [pianificatore](../../../../apps/backend/src/dante/modules/chat/planner.py) valuta gli scambi originali e gli antenati delle citazioni. Dopo aver escluso gli eventuali gruppi facoltativi non ammessi, verifica la combinazione delle dipendenze superstiti con la richiesta. Ripete il controllo sul testo effettivo, anche prima del trasferimento. Il [controllo locale](../../../../apps/backend/src/dante/modules/chat/protected_content.py) combina soltanto i segnali previsti dalla regola congiunta, senza concatenare frasi di interlocutori diversi. Una reazione personale e il contesto alimentare possono trovarsi in frammenti distinti. Nel dubbio la combinazione resta esclusa anche se l’estratto omette un segnale. La decisione può quindi essere prudente in una conversazione con più argomenti. Non si registra alcuna diagnosi. Questi segnali coprono un sottoinsieme linguistico.

La [verifica del ramo](../../../../apps/backend/src/dante/modules/chat/context.py) riguarda la fonte e la sua storia. Il cambio di testa e il ritiro di una fonte sono distinti. La testa corrente è verificata separatamente prima dell’uscita e della pubblicazione. Dopo il ritiro di un contributo non basta tagliare l’elenco delle fonti. Per una sintesi ammessa della parte superstite occorrono una lettura nuova e un nuovo piano.

**Disponibilità per un destinatario distinto.** Il [controllo del motore](../../../../apps/backend/src/dante/modules/integrations/availability.py) richiede al titolare una concessione corrente che unisca visibilità dell’oggetto alla revisione indicata e diritto alla specifica conclusione. Vincolare destinatario, superficie, scopo, intervallo e piano completo delle fonti. Applicare la prima scadenza anche al tempo massimo di lettura. Ripetere i controlli durante l’accesso e alla restituzione. Per una motivazione serve il predicato effettivamente usato nella decisione. Se la nuova lettura lo contraddice, sospendere la spiegazione.

Il risultato ammesso per quella chiamata indica soltanto se la fascia è libera. Nessun identificativo, orario di osservazione, motivo privato o metadato delle fonti accompagna il risultato. Una prova insufficiente e un permesso mancante danno lo stesso esito indeterminato. Proposta, spiegazione e avviso richiedono concessioni distinte. Indice e telemetria sono esclusi. Questo controllo interno non abilita condivisioni in Home né invii.

**Materiale tecnico esplicito in Home.** La [classificazione locale](../../../../apps/backend/src/dante/platform/credential_material.py) restituisce unicamente una decisione sul campo. Accertare il materiale riconoscibile anche in testo misto, citazione, titolo e ricerca. Rifiutare l’ingresso prima di creare il turno o attivare il canale salute. In ripresa ripetere il controllo. Escludere gli scambi storici interessati dalla proiezione verso il modello. Se il risultato contiene materiale riconosciuto, trattenere la risposta e conservare il riscontro economico del tentativo. Nei log oscurare l’intero campo prima di troncarlo. Un identificatore opaco da solo non attesta che sia una credenziale. Questa barriera aggiuntiva non autorizza alcun componente a passare segreti tecnici come testo.

**Derivati delle preferenze.** Nel [riscontro del piano](../../../workstreams/44-implementation-plan/registro.md#motivi-piano) distinguere le posizioni che ereditano una durata e quelle in cui la fascia ha cambiato il confronto. Non esporre l’elenco delle fasce preferite dei giorni esaminati. I vincoli obbligatori restano separati. Escludere titoli, valori e identità dalle misure di verifica.

**Attestazione dei ritiri personali.** Trattare come protetti anche impronta e riferimenti opachi. Il [lettore isolato](../../../../apps/backend/src/dante/modules/memory/recovery_proof.py) richiede una concessione locale corrente. La firma usa il [verificatore comune](../../../../apps/backend/src/dante/auth/jose.py) con chiave pubblica fissata dall’operatore. Formato, destinatario e autorizzazione restano specifici del recupero. Il documento esclude comandi, dati del titolare e motivazioni. Non esporre documento o chiavi nella diagnostica. Perdita della concessione prima del commit rilevata in transazione comporta annullamento. Se rilevata dopo, conservare le restrizioni e mantenere la quarantena.

<a id="c20-04"></a>

## C20-04 · Ingresso, recupero e strumenti

Risoluzione lato servizio della [provenienza](cicli-automazioni.md#classi). Il chiamante può fornire un riferimento da verificare. Non può assegnarsi radice indipendente, profondità, storia, privilegi o capienza. Rifiutare i riferimenti fuori ambito senza rivelare la catena.

- Acquisire testo, note di eventi e descrizioni degli strumenti come dati con provenienza [esplicita](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/context.py#L122-L129). L’istruzione della persona nel turno attuale è distinta dalla citazione di altre istruzioni. Il rilevamento di contenuto sospetto può sospendere o restringere, mai introdurre una nuova facoltà.
- Applicare i vincoli autorizzativi nell’accesso alla raccolta. Se il motore non può rispettare il perimetro richiesto, isolare la proiezione o cambiare lettore. Non inoltrare risultati estranei al riordinatore o al modello per poi nasconderli nel testo finale.
- Dopo il recupero ricontrollare versione e diritto correnti presso il proprietario per candidati e citazioni. Una fonte diventata inaccessibile invalida i derivati dipendenti. La [verifica delle citazioni del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/context.py#L166-L188) mostra un precedente utile per la compatibilità della destinazione.
- Uno strumento richiede registrazione dell’operazione, schema e versione verificati, destinazioni circoscritte, effetti impliciti dichiarati, autorizzazione effettiva e budget. Il modello non sceglie i segreti, l’host o la credenziale. Per accesso a servizi esterni circoscrivere anche reindirizzamenti, protocolli, dimensione, decompressione e tempi. Rifiutare destinazioni non previste.
- Separare connettori di sola lettura, simulazioni e scritture. Un token emesso per Dante non viene inoltrato arbitrariamente a un altro servizio. Per OAuth usare il flusso supportato con autorizzazione del destinatario previsto, ambiti minimi e meccanismi di revoca. Al rinnovo non estendere autonomamente i permessi.
- Per gli eventuali allegati valgono [i limiti del 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#perimetro-file). Nessuna nuova abilitazione implicita di parser, OCR, scaricamenti o esecuzione di contenuti attivi.

**Riordinamento.** Il [selettore](../../../../apps/backend/src/dante/modules/intelligence/application/conversation.py) non consegna materiali a funzioni di ordinamento. Per il confronto sintetico riceve solo una tupla di identificativi già ordinati. Scarta ripetizioni e riferimenti fuori insieme prima di applicare il limite. In Home il recupero resta locale. Un futuro riordinatore esterno richiederà una propria decisione di uscita.

**Materiale tecnico.** Applicare [C17-07](17-connettori.md#c17-07) anche alle fonti secondarie e alle operazioni di verifica. Verificare la disponibilità del materiale per il verbo ammesso dopo le attese e prima del contatto. Mantenere possibile l’arresto locale a materiale scaduto. Nessuna credenziale nel piano, nella copia o nel registro degli effetti.

Nel [ciclo di lettura](18-gateway.md#c18-06) rivalidare il profilo risolto a ogni contatto e dopo la risposta complessiva. Quando l’autorità fornisce una decisione legata al tempo, usarla anche sul campione aggiornato prima dell’uscita e per le fonti secondarie.

**Fonti congiunte in Home.** Nel [servizio](../../../../apps/backend/src/dante/modules/chat/service.py) il confronto delle alternative di calendario mantiene le due decisioni su giornata e cronologia. Per un totale indicato direttamente verificare giornata e obiettivi. Quando si deve risalire al turno precedente, aggiungere la cronologia. Ripetere tutti e tre i controlli quando si proietta il risultato. Non delegare al gruppo il controllo della singola osservazione.

Per proporre una sessione aggiuntiva di una serie servono insieme dettaglio e disponibilità. [Applicare la stessa regola](../../../../apps/backend/src/dante/modules/chat/access.py) al motivo della proposta, anche se la domanda riguarda la sola durata adottata. Prima autorizzare la lettura del turno di origine, poi richiedere entrambi i permessi se il motivo dipende da quella proposta. La spiegazione di un’abitudine o di una preferenza consultata direttamente rimane indipendente dalla disponibilità. [Evidenza](../../../workstreams/44-implementation-plan/registro.md#acquisizione-congiunta).

**Catalogo delle proposte.** La [decisione temporale](../../../../apps/backend/src/dante/modules/watches/suggestions.py) riguarda una transazione e un titolare. Ripeterla prima di leggere le fonti ammesse, dopo il controllo delle cause prima dell’ordinamento e dopo la lettura delle soppressioni prima del calcolo. Verificare anche la revisione del catalogo, il termine e le origini. Un motivo non più verificabile rimane indisponibile. Anche in una visita senza schede, le versioni delle impostazioni e le origini abilitate sono dati privati. Se la prova temporale cade durante la lettura o la pubblicazione, escludere anche questi campi. Controllare nuovamente dopo la registrazione di una preparazione personale, la riattivazione di una fonte, la pubblicazione, il rinvio, la prenotazione e l’avanzamento della posizione del produttore. L’arresto volontario e lo scarto restano indipendenti dall’abilitazione a proporre. [Prove con perdita del permesso](../../../workstreams/44-implementation-plan/registro.md#tempo-superfici-private).

<a id="c20-05"></a>

## C20-05 · Trasferimento e prova di esposizione

Registro versionato per combinazione di fornitore, account tecnico o progetto, endpoint, funzionalità, area di trattamento ove necessaria, versione, modalità di conservazione, eventuali strumenti a valle, classi permesse, limiti e data di riesame. Separare risposta sincrona, background del provider, file, ricerca gestita, cache e telemetria. L’invio a un valutatore o servizio di embedding è una destinazione a sé.

Prima dell’invio ricostruire l’effettiva richiesta serializzata con istruzioni, cronologia, esempi, metadati, tool, risultati e allegati ammessi. Confrontarla con il manifesto dei campi, la versione dell’adattatore e il profilo attivo. Non registrare la richiesta in chiaro come prova. Un adattatore che introduce campi non controllabili resta indisponibile per quelle classi.

| Ultimo fatto | Registrazione compatibile con [EgressAttempt](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/egress.py#L15-L42) | Conseguenza |
|---|---|---|
| Preparazione fallita senza uscita | `not_started` o `failed_before_send` secondo evidenza | Nessuna esposizione a quel destinatario se la prova lo esclude. Rilasciare solo le riserve certamente non consumate. |
| Invio avviato e timeout | `dispatched` con accettazione possibile e risultato temporale separato | Registrare esposizione possibile, gestire incertezza della spesa, vietare un nuovo invio implicito. |
| Risposta di rifiuto dopo ricezione | Consegna al destinatario attestata, risultato rifiutato | La mancata esecuzione non ritira il materiale già trasmesso. Verificare il consumo dalla prova propria. |
| Risposta positiva tardiva con accesso revocato | Esito tecnico associato al tentativo nei limiti ammessi | Niente pubblicazione o ulteriore uso del contenuto. Riconciliare la quota senza duplicare il testo. |

Tra la decisione durevole di uscita e la rete resta un intervallo. Il processo deve controllare lo stop osservabile finché può impedire l’invio. Una revoca dopo l’autorizzazione esclusiva e prima del riscontro può intersecare un invio ormai possibile. Se il prodotto richiede garanzia più forte, serve un protocollo del destinatario che la offra o si esclude quell’azione. Mai promettere cancellazione distribuita dal solo commit locale.

**Lettura congiunta e controllo dei riscontri.** Alla chiusura del confronto ricontrollare il piano e il diritto su ogni fonte, anche se il primo titolare è ancora autorizzato. La perdita del secondo accesso impedisce il rilascio del predicato combinato. Un segnale non verificato o la perdita di attendibilità del produttore di una ricevuta di annullamento non possono consolidare un fatto nel giornale. [Prova di revoca](../../../workstreams/44-implementation-plan/registro.md#profilo-generazione).

**Ultimo controllo del connettore interno.** Il [giornale](../../../../apps/backend/src/dante/modules/integrations/journal.py) conserva in memoria i controlli locali necessari alla singola chiamata. Dopo il commit, prima di consegnare materiale all’adattatore, ricontrolla autorità, concessione, destinatario, profilo e basi dell’operazione. Al tempo PostgreSQL aggiunge il tempo monotono trascorso dal campionamento per non estendere una scadenza durante il commit. Nessuna nuova query e nessuna rete sotto il blocco del titolare. La regola vale per [lettura e sincronizzazione](../../../../apps/backend/src/dante/modules/integrations/synchronization.py) e per [modifica, creazione, verifica e annullamento](../../../../apps/backend/src/dante/modules/integrations/effects.py). Resta possibile una revoca concorrente non ancora osservabile localmente. Non si dichiara annullato ciò che potrebbe essere già uscito. [Prove e limiti](../../../workstreams/44-implementation-plan/registro.md#controllo-prima-uscita).

**Presa di un tentativo Home.** [Il gateway](../../../../apps/backend/src/dante/modules/intelligence/home_gateway.py) considera la spesa effettiva del turno anche prima della misura della richiesta di revisione. Dopo la misura ricontrolla la stessa destinazione, il percorso dal primo tentativo e il termine, rifiutando anche un arretramento del tempo. Il [registro](../../../../apps/backend/src/dante/modules/chat/ledger.py) usa insieme profilo e dimensione restituiti per la proiezione della stessa presa. Restano separati il controllo della concessione dopo il commit e quello dei byte realmente inviati.

**Applicazione in Home.** Il [mandato](../../../../apps/backend/src/dante/modules/intelligence/application/gateway.py) distingue la disattivazione del salvataggio della risposta dalla prova sulla cache. Nessun profilo corrente qualifica la seconda. Una classe che la richiede rimane esclusa anche se la rotta è fissata in precedenza. Dopo il commit della presa il [registro dei tentativi](../../../../apps/backend/src/dante/modules/chat/ledger.py) rivaluta profilo, abilitazione e termine. Se la rotta è cambiata, interrompe il tentativo senza trasferire il corpo composto. Un nuovo lavoro richiede una composizione nuova.

Un rifiuto esplicito, integro e riconducibile al profilo prova l’arrivo dei dati anche senza contatori validi. In [chat_attempt](../../../database/dictionary/tables/chat_attempt.json) `refused` con tutti i contatori nulli conserva la riserva. Una prova monetaria parziale o finale aggiorna il saldo secondo H22. Il rifiuto non autorizza la pubblicazione, nemmeno dopo la rettifica. Il timeout mantiene esposizione possibile e costo incerto. Un errore HTTP di ammissione da solo non attesta un rifiuto del modello. [Prove e limiti](../../../workstreams/44-implementation-plan/registro.md#uscita-e-diagnosi).

Nel [giornale del connettore](../../../../apps/backend/src/dante/modules/integrations/journal.py) il secondo campione di tempo deve essere almeno pari a quello iniziale della transazione. Due controlli separati della scadenza del mandato non bastano. Se il tempo arretra, annullare la presa prima dell'invio oppure impedire la pubblicazione e la consegna di una lettura già preparata. L'arresto locale resta disponibile. Per la verifica di ammissibilità delle versioni Home vale il [doppio controllo del profilo](18-gateway.md#c18-09).

<a id="c20-06"></a>

## C20-06 · Revoca, stop e ripresa

La [barriera di revoca di Access/Auth](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/access-auth-security-contract.md#L129-L170) è il commit. Non cancella ogni richiesta già ammessa. Per i confini futuri con requisiti più forti, coordinare in transazione decisione di avanzamento e revisione della facoltà corrispondente. Cercare ricevute prima di riaprire un’azione.

| Evento | Lavoro interattivo | Incarico autonomo già ammesso |
|---|---|---|
| Browser chiuso o disconnesso | Non dedurre revoca o esito dall’assenza di connessione. Applicare il profilo della richiesta. | Prosegue se valido. Nessun bisogno del dispositivo di sviluppo. |
| Logout o revoca di una sessione | Le nuove ammissioni su quella sessione falliscono. Ricontrollare esposizione e pubblicazione ancora evitabili. | Se realmente indipendente dalla sessione può continuare. Se il profilo lo lega a quella sessione si ferma. |
| Account disabilitato o ritiro generale pertinente | Bloccare nuovi usi e pubblicazioni. | Sospendere. Eventuale riconciliazione tecnica minima con finalità e autorità autonome. Niente ripartenza automatica di ordini scaduti. |
| Ritiro di un calendario | Rimuovere prove e derivati e controllare la nuova copertura. | Sospendere soltanto i passi dipendenti. Un collegamento ricreato è una nuova generazione. |
| Eliminazione della conversazione | Interdire testo, citazioni e deduzioni dipendenti secondo H09. | Proseguono soltanto i mandati autonomi ancora validi con tutte le prove necessarie ottenibili separatamente. |
| Stop di una promessa | Mostrare esito già applicato e ciò che è ancora arrestabile. | Serializzare con la presa e la decisione di uscita. Nessun nuovo effetto sulla base fermata. |

La riattivazione di una connessione o un nuovo login non ripristina una delega revocata. Un'azione inversa richiede una nuova operazione. Se manca la fonte delle revoche aggiornata dopo ripristino, applicare C19-08 e isolare le famiglie interessate.

**Esercizio sul candidato.** Il [lettore nativo](../../../../apps/backend/src/dante/modules/watches/runtime.py) riapre il lavoro solo dopo verifica della storia e del titolare. Ripetendo una conferma dopo il riavvio si rilegge l’incarico originario nel suo stato corrente. Né il nuovo accesso né la ripetizione rimuovono uno stop. La disabilitazione del conto prima del deposito impedisce la pubblicazione, una nuova presa e il ritorno in servizio del lettore per quel titolare. [Prova di revoca e ripresa](../../../workstreams/44-implementation-plan/registro.md#superfici-private).

<a id="c20-07"></a>

## C20-07 · Superfici, cache e pubblicazione

Prima della pubblicazione ricontrollare titolare del canale, dispositivo o contesto di sessione quando richiesto, versione del lavoro, accessi alle fonti, mandato, risultato attestato e canale. Usare [PublicationDecisionStatus](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/publication.py#L15-L28) separatamente dal riscontro di scrittura. Una riduzione può evitare dettagli opzionali soltanto se resta veritiera e compatibile con lo scopo.

- In una chat con streaming consentire esclusivamente le parti che possono essere esposte senza dipendere da una futura verifica. Rinviare dichiarazioni operative, citazioni incerte e istruzioni di strumenti. Una revoca interrompe le parti successive. I byte già ricevuti restano già esposti.
- Per pannello o storico conservare riferimenti e vista minima. Ricontrollare a ogni lettura ed esposizione successiva inclusi anteprima, badge e ricerca. Se cambiano account o sessione, interrompere flussi precedenti e svuotare le viste locali interessate prima di renderizzare le nuove.
- Per risposte personali sensibili proporre `Cache-Control: no-store` e regole coerenti di client, service worker e proxy. Il controllo HTTP non cancella copie preesistenti o stato applicativo. Qualsiasi persistenza offline futura richiede un contratto di ritiro dedicato.
- Errori, metriche e tracce contengono famiglia operativa, versione della politica, categoria di esito e correlazione opaca circoscritta. Evitare testo, query con valori, credenziali, intestazioni, ID personali come etichette, stack o messaggi remoti grezzi. Proteggere anche il registro minimo degli accessi e limitarne la consultazione.

**Cambio di sessione nel client web.** [AppShell](../../../../apps/web/src/app-shell/ui/app-shell.tsx) delimita le viste private con la coppia account e sessione. Cambiare anche un solo riferimento o uscire dismette la vista precedente, inclusi ricerca e pannelli. Interrompere osservazioni e comandi di chat e Notifiche, anche durante il recupero. Una risposta tardiva non può ripopolare il contatore o la nuova vista. Chiudere soltanto il pannello della chat interrompe l’osservazione, lasciando concludere il comando. Home riceve risposte complete. Il flusso incrementale di token resta fuori dalla prova.

**Applicazione locale.** Il [middleware HTTP](../../../../apps/backend/src/dante/platform/http/problem.py) applica `Cache-Control: no-store` e la correlazione della richiesta a Chat, Memoria, Notifiche e Suggerimenti, compresi risposte senza corpo ed errori. L’[esportazione OpenAPI](../../../../apps/backend/src/dante/bootstrap/openapi_export.py) usa le stesse famiglie. La singola operazione non può indebolire la direttiva. Il client richiede la stessa protezione.

[Home](../../../../apps/web/src/features/home/ui/orientation/suggestions.tsx) e [Impostazioni](../../../../apps/web/src/features/access/ui/suggestion-settings.tsx) associano anche le modifiche dei suggerimenti alla vista di origine. Alla sua dismissione interrompere l’attesa e ignorare il risultato tardivo, senza dedurre il ritiro di una scrittura. Il cambio di sessione comprende lo stesso account. [Prove con due sessioni e due titolari](../../../workstreams/44-implementation-plan/registro.md#superfici-private).

<a id="c20-08"></a>

## C20-08 · Ruoli PostgreSQL, gestione operativa e prova di isolamento

Rispettare [ruoli separati](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/decisions/ADR-010-postgresql-persistence-constitution.md#L100-L114). Il runtime attuale verifica [identità e percorso di ricerca](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/database/runtime.py#L22-L56). I worker necessitano privilegi minimi per il compito. Se si introduce un ruolo di servizio distinto aggiornare esplicitamente provisioning, verifica di avvio, permessi, procedure e prova di mancato accesso alle altre tabelle. Nessuna disattivazione del controllo esistente per rendere comodo il nuovo ruolo. I processi di inferenza non ricevono accesso al database canonico.

Per ogni tabella privata documentare chi può selezionare, scrivere, correggere ed esportare e come sono filtrate letture per ID, join e aggregazioni. Se si adotta RLS, impostare l’ambito esclusivamente nella transazione corrente dopo l’autenticazione, negare in assenza di contesto, verificare riuso della stessa connessione da due account, owner e funzioni privilegiate, `USING` e `WITH CHECK`, conflitti UNIQUE/FK e viste. Un parametro di sessione arbitrario non è una prova di identità.

**Dossier prima dell’attivazione.** Per ciascun percorso collegare decisione e prova negativa con due account, due dispositivi, fonte ritirata, trigger indiretto, cambio di modello, ripresa e copia di recupero. Mappare [SEC-01–17](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/requirements/security-privacy-retention-recovery.md#L28-L164) su acquisizione e minimizzazione (01–05), ciclo di vita (06–11), contesto AI e classi particolari (12–13), verifica, recupero, copie ed errori (14–17). Conservare esiti e scadenza della qualifica separati dallo stato commerciale del piano. In assenza di evidenze sufficienti ammettere solo il perimetro già qualificato.

**Autorità tecnica della copia.** Prima di riconoscere la corrispondenza fisica, il [riscontro dei ruoli](../../../../apps/backend/src/dante/platform/recovery/restore_catalog.py) esige i quattro ruoli del [provisioning](../../../../apps/backend/src/dante/platform/database/provisioning.py), le due sole appartenenze ammesse con le relative opzioni, il percorso di ricerca dei tre ruoli di accesso e le facoltà previste sul database e sugli schemi. Confrontare anche identità fisiche, limiti delle connessioni, ACL del database e privilegi predefiniti. Escludere segreti e valori di configurazione estranei. Le modifiche agli oggetti e alle colonne restano nel confronto del catalogo. Il risultato non autorizza la riapertura di un nodo né sostituisce la decisione applicativa sulla persona. [Prove](../../../workstreams/44-implementation-plan/registro.md#ruoli-ripristino).

**Perimetro del candidato per il riuso della connessione.** Alla [prova di isolamento](../../../../apps/backend/tests/integration/database/test_adaptation_sources.py) concorrono il controllo interattivo e la separazione dei riferimenti applicativi. Nessuna identità viene ricavata da un parametro della connessione. I percorsi sotto non si affidano a RLS.

| Oggetti | Lettura e aggregazione | Scrittura e correzione | Esportazione |
| --- | --- | --- | --- |
| `chat_conversation`, `chat_turn` | `dante_runtime` tramite [storico](../../../../apps/backend/src/dante/modules/chat/history.py). Il servizio ricava l’account dalla sessione e circoscrive elenco, ricerca e finestra al titolare. | [Servizio](../../../../apps/backend/src/dante/modules/chat/service.py) e storico verificano la chat del titolare prima di usare turno, genitore o revisione. Identificativi client e richiesta riusabili da conti distinti. | Nessuna facoltà di esportazione concessa da questi percorsi. |
| `occurrence_generation` tramite `get_self_routine_inventory_seed(uuid,uuid)` | Il runtime può eseguire la funzione di `dante_owner`, senza SELECT diretto. Il chiamante verifica la persona, la funzione limita il risultato a persona e fonte. Percorso di ricerca fissato a `pg_catalog,dante,pg_temp`. | Nessuna scrittura o correzione tramite la funzione. | Nessuna esportazione tramite la funzione. |
| `occurrence_generation` tramite [list_self_scheduled_occurrences](../../../database/dictionary/routines/list_self_scheduled_occurrences.json) | `dante_runtime` ha EXECUTE e non può leggere direttamente le generazioni. La funzione di `dante_owner` usa il percorso fisso `pg_catalog,dante,pg_temp` e restituisce solo riferimenti delle fonti della persona indicata dal servizio. [Prova di aggiornamento](../../../../apps/backend/tests/integration/database/test_migrations.py) con due persone e un identificativo assente sulla stessa connessione. | Nessuna modifica di fonti o collocazioni tramite il lettore. | Nessuna esportazione tramite il lettore. |

Il [giornale del connettore](../../../database/dictionary/tables/connector_record.json) usa il ruolo `dante_runtime` per SELECT e INSERT. UPDATE è ammesso solo su `payload`, `changed_at` e `version_ref`. Nessun DELETE o percorso di esportazione. La chiave comprende account e persona prima di tipo e riferimento. Per i controlli congiunti la selezione usa la stessa coppia e verifica storia, generazione, collegamento e accesso per ogni fonte. La copia e la rotazione sono distinte dalle prove del comando. [Prova su connessione riusata](../../../workstreams/44-implementation-plan/registro.md#ciclo-letture).

**Conoscenza personale.** Le dieci tabelle sono di `dante_owner`. Sulla revisione 253 `dante_runtime` ha SELECT e INSERT su tutte. Il ruolo `dante_observer` non ha facoltà di lettura né di modifica. La separazione fra persone è responsabilità del servizio. L'accesso SQL del runtime non equivale a un permesso dell'utente. Il [blocco del titolare](../../../../apps/backend/src/dante/modules/memory/owner.py) verifica insieme account autenticato e persona. La [prova su sessione riusata](../../../workstreams/44-implementation-plan/registro.md#isolamento-personale) alterna anche revoca e ripetizione del comando. Nessun percorso qui descritto autorizza esportazioni.

| Oggetti | Lettura per identificativo, join e aggregazioni | Altre scritture del runtime |
| --- | --- | --- |
| [activity_preference](../../../database/dictionary/tables/activity_preference.json), [memory_support](../../../database/dictionary/tables/memory_support.json) | [Destinatari](../../../../apps/backend/src/dante/modules/memory/targets.py) e [sostegni](../../../../apps/backend/src/dante/modules/memory/evidence.py) vincolano la selezione alla coppia account e persona prima di comporre campi e versioni. | DELETE. Una sostituzione passa dal proprietario, senza UPDATE diretto. |
| [memory_receipt](../../../database/dictionary/tables/memory_receipt.json) | Il [riscontro](../../../../apps/backend/src/dante/modules/memory/owner.py) richiede entrambi i riferimenti del titolare, chiave della richiesta e confronto del comando. | Nessun UPDATE o DELETE. |
| [memory_habit](../../../database/dictionary/tables/memory_habit.json), [memory_habit_origin](../../../database/dictionary/tables/memory_habit_origin.json) | [Orari e provenienza](../../../../apps/backend/src/dante/modules/memory/habit_store.py) si uniscono nel perimetro del titolare per voce e revisione. | DELETE su entrambe. UPDATE solo su revisione, minuto, generazione, istante di salvataggio e indicatore di correzione della voce. |
| [memory_health_permission](../../../database/dictionary/tables/memory_health_permission.json) | [Decisione](../../../../apps/backend/src/dante/modules/memory/health_permission.py) del titolare con scopo, informativa e revisione verificati. | Nessun DELETE. UPDATE limitato a revisione, richiesta, predecessore, versione informativa, consenso, data, decisione e testa della raccolta. |
| [memory_health_statement](../../../database/dictionary/tables/memory_health_statement.json), [memory_health_receipt](../../../database/dictionary/tables/memory_health_receipt.json) | [Gestione riservata](../../../../apps/backend/src/dante/modules/memory/health_store.py) dopo verifica interattiva e della decisione. Dichiarazioni e riscontri restano legati alla coppia account e persona anche con chiavi di richiesta coincidenti. | DELETE senza UPDATE. La revoca non invalida il registro ordinario. |
| [memory_period_work](../../../database/dictionary/tables/memory_period_work.json) | [Presa](../../../../apps/backend/src/dante/modules/memory/period_work.py) e applicazione verificano titolare e generazione del lavoro. | DELETE e UPDATE limitato a prossima esecuzione, presa, tentativi e prova. |
| [memory_copy](../../../database/dictionary/tables/memory_copy.json) | [Pulizia](../../../../apps/backend/src/dante/modules/memory/cleanup.py) per titolare e riferimento della copia. Nessun accesso al contenuto da un semplice identificativo. | DELETE senza UPDATE. |

**Matrice del candidato alla revisione 253.** La [verifica PostgreSQL](../../../../apps/backend/tests/integration/database/test_recovery_access.py) confronta la stessa fotografia con il [Dizionario corrente](../../../database/dictionary/scope.json). Comprende proprietario, diritti effettivi dei tre ruoli di accesso per oggetto e colonna, facoltà di concederli, modalità di esecuzione e percorso di ricerca delle funzioni. L'identità tecnica del migratore non dispone di lettura diretta delle [ricevute di realizzazione](../../../database/dictionary/tables/actual_realization_operation.json). Il passaggio esplicito al proprietario è distinto. L'applicazione usa la [verifica di appartenenza del risultato](../../../database/dictionary/routines/_reconciliation_outcome_owned.json) con la persona autenticata prima di elencare le riconciliazioni.

Per le famiglie seguenti il lettore applicativo è `dante_runtime`. Le colonne modificabili sono quelle dichiarate in `security.expected_grants` per ciascuna tabella. Il ruolo osservatore non legge i dati applicativi. Nessuna autorizzazione di esportazione deriva da queste facoltà SQL.

| Tabelle | Perimetro di lettura, aggregazione e correzione | Scrittura del runtime |
| --- | --- | --- |
| `chat_attempt`, `chat_charge_proof` | [Contabilità](../../../../apps/backend/src/dante/modules/chat/billing.py) dal tentativo al turno e alla conversazione del titolare. La prova economica conserva anche account e persona. | INSERT su entrambe, UPDATE limitato sul tentativo. |
| `chat_budget_control`, `chat_quota_policy` | [Quote](../../../../apps/backend/src/dante/modules/chat/quota.py) di progetto separate dall'aggregato per account. I parametri sono del gestore. | Solo lettura. |
| `availability_guard`, `availability_cycle` | [Disponibilità](../../../../apps/backend/src/dante/modules/chat/availability.py) per persona e [ciclo](../../../../apps/backend/src/dante/modules/temporal/availability_cycle.py) per persona, operazione e fonte. | UPDATE limitato, INSERT solo per il ciclo. |
| `watch_epoch`, `watch_command`, `watch_revision`, `watch_consumption`, `watch_publication` | [Epoca](../../../../apps/backend/src/dante/modules/watches/authority.py) per account e persona. [Comandi](../../../../apps/backend/src/dante/modules/watches/commands.py) e [consegna](../../../../apps/backend/src/dante/modules/watches/queue.py) conservano il titolare per incarico, revisione e riscontro. | Per l'epoca solo UPDATE della guardia. Per gli altri registri solo INSERT. |
| `private_watch`, `watch_check`, `plan_watch`, `plan_move_receipt` | [Coda](../../../../apps/backend/src/dante/modules/watches/queue.py), [piano](../../../../apps/backend/src/dante/modules/watches/plan_watch.py) e [ricevuta](../../../../apps/backend/src/dante/modules/chat/move_receipt.py) per account e persona prima della decisione sul singolo incarico o movimento. | INSERT e UPDATE limitato, senza DELETE. |
| `attention_entry`, `attention_progress` | [Proposte](../../../../apps/backend/src/dante/modules/watches/suggestions.py) del titolare e [posizione](../../../../apps/backend/src/dante/modules/watches/progress.py) per titolare e flusso. | INSERT e UPDATE limitato. |
| `delegation_record` | [Delega](../../../../apps/backend/src/dante/modules/integrations/delegation.py) per account e persona prima di applicare ambito, revisione e limiti. | INSERT e UPDATE limitato a stato, istante e versione. |
| `execution_pool`, `execution_slot`, `watch_rotation` | [Capacità](../../../../apps/backend/src/dante/modules/watches/capacity.py) condivisa per gruppo di esecuzione. Occupazione per tentativo, [rotazione](../../../../apps/backend/src/dante/modules/watches/rotation.py) per gruppo e titolare. | Per il gruppo solo UPDATE della sequenza. INSERT e DELETE sulle occupazioni e sulla rotazione. UPDATE limitato sulla rotazione. |
| `service_incident`, `service_alert` | [Stato tecnico](../../../../apps/backend/src/dante/modules/intelligence/service_incident.py) per ambiente, servizio e responsabile. La coda degli avvisi operativi resta separata dalle notifiche personali. | INSERT e UPDATE limitato, DELETE solo sull'avviso operativo. |

Il confronto SQL non dimostra l'isolamento end-to-end delle identità applicative. Resta necessario il dossier per percorso con dispositivi, ritiri, cambi di modello, ripresa e copie.
