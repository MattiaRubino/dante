# H15 · Autorizzazioni, conferme e deleghe · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r02) · [Architettura](../42-high-level-design/15-autorita.md) · [Evidenze](../42-high-level-design/15-18-evidenze.md#h15) · [Scenari](15-18-accettazione.md#ac15) · [Revisione](15-18-revisione.md)

**22 dicembre 2026 · Contratti logici.** I record sono interni e proposti. ID abbreviati per leggibilità. Gli identificatori reali seguono i tipi nativi. [WorkContract](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/work.py#L13-L20) rimane di sola lettura e [EffectOutcome](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/effects.py#L38-L65) richiede NO_EFFECT senza riferimenti proposti o eseguiti per quel profilo. Servono un profilo separato e un passaggio autorizzato al proprietario prima di attivare queste operazioni. Nessun ampliamento del primo Ask.

<a id="c15-01"></a>

## C15-01 · Soggetto, capacità e perimetro

`resolve_authority_context(authenticated_entry, work_ref, clause_ref, operation_family, purpose) → ActorContext | Blocked`. Derivare dal server principale autenticato, attore effettivo, soggetto rappresentato quando presente, titolare della risorsa, destinatario, superficie e compartimento. Per un worker risolvere identità di servizio, mandato, beneficiario e autorizzazioni ancora applicabili. Non serializzare il token della sessione come potere permanente.

| Informazione | Chi può fornirla | Controllo |
|---|---|---|
| Principale e sessione | Servizio di autenticazione. | Vincolo richiesto dal profilo, scadenza, eventuale nuova autenticazione. Un runner non simula la presenza dell’utente. |
| Oggetto e stato | Proprietario mediante riferimento tipizzato e vista autorizzata. | Risorsa corretta, versione, stato materiale, visibilità, soggetto e occorrenza. |
| Capacità | Registro di operazioni ammesse e versione dell’adattatore. | Lettura, simulazione, creazione di proposta, accettazione, esecuzione, consultazione di ricevuta e annullamento sono operazioni diverse. |
| Mandato | Archivio applicativo delle facoltà. | Revisione, validità, revoche, consumi, limiti su dati e conseguenze. |
| Divieti | Politica corrente e clausole protette di H06. | Nessun canale, modello o ruolo tecnico può rimuoverli copiando la richiesta. |

Il permesso effettivo è l’intersezione delle facoltà pertinenti. Richiedere la presenza di ogni dato obbligatorio per l'operazione. Un attributo assente non rende falsa una proibizione e quindi lecito il comando. Se la decisione è indeterminata, bloccare l’effetto e restituire un motivo divulgabile. Il confine di policy esistente emette ALLOW o DENY. Le richieste di chiarimento e rilettura sono esiti della regia, separati dal verdetto.

**[Profilo privato nel candidato](../../../workstreams/44-implementation-plan/registro.md#autorita-effetti).** Il [controllo comune](../../../../apps/backend/src/dante/modules/intelligence/application/mandate.py) ammette lo spostamento puntuale con eventuale richiesta di ricevuta dipendente e la pubblicazione privata su incarico. I produttori costruiscono il perimetro dalla sessione interattiva o dalla presa e dal mandato persistito. Per uno spostamento confrontare l’intera offerta, comprese le coordinate prima e dopo. Per un avviso esigere la facoltà corrente sullo specifico incarico anche dopo la scrittura e prima di concludere la transazione. La sola presa o la sola lettura della scheda non bastano. Nessuna delega a terzi discende da questo controllo.

<a id="c15-02"></a>

## C15-02 · Espansione delle conseguenze

`describe_change(resolved_clause, current_basis, target_scope) → ChangeSet | Gap`. Percorso senza effetti di dominio. Per ciascuna foglia descrivere proprietario, azione, bersaglio prima/dopo, effetto indiretto, eventuale destinatario, guardie indispensabili, ulteriori attivazioni automatiche note, dipendenze, reversibilità e se il risultato è richiesto o accessorio. Rendere esplicito il perimetro indivisibile, anche per «tutto oppure niente». Una capacità ignota di avvisare invitati è un dato mancante per la clausola «non avvisare nessuno».

**Modifica privata.** L’assenza di un comando di invito nella richiesta non dimostra l’assenza di inviti impliciti nel metodo. Prima della conferma esigere un metodo qualificato che li escluda. Ripetere il controllo all’ammissione e subito prima dell’uscita. Il [traduttore di calendario](17-connettori.md#c17-05) di prova non abilita metodi con effetti impliciti sconosciuti.

Esempio sintetico della proiezione già risolta, non formato che il modello può autorizzare.

```json
{
  "v": 1,
  "intent": "i27",
  "view": "v8",
  "option": "o3",
  "scope": "only_this",
  "zone": "Europe/Rome",
  "target": {"schedule":"s9","occurrence":"oc16","placement":"p22","policy":"mp4"},
  "from": ["2027-01-16T10:00:00+01:00","2027-01-16T11:10:00+01:00"],
  "to": ["2027-01-16T11:30:00+01:00","2027-01-16T12:40:00+01:00"],
  "guards": ["own_calendar_free_at_commit","no_active_or_recorded_session","method_unchanged"],
  "forbid": ["other_moves","series_template_change","external_delivery"],
  "effects": [
    {"ref":"e1","action":"move_placement","owner":"temporal"},
    {"ref":"e2","action":"private_panel_receipt","requires":"e1.committed"}
  ]
}
```

Il riferimento a un’occorrenza è richiesto solo se esiste davvero. Un’attività singola non genera identificativi di serie artificiali. Per una ricorrenza mappare l’ambito secondo [occurrence_edit_scope](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/occurrence_edit_scope.py#L74-L130). `only_this` protegge il modello della serie. `this_and_following` e `from_next` richiedono inventario autorevole delle istanze materializzate interessate e rappresentazione separata del modello futuro. Se esistono esclusioni protette, confrontare con il risultato promesso. Non applicare un sottoinsieme quando l’utente esige tutte le occorrenze.

**Applicazione in Home · [AC15-05](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi).** Risolvere il nome della serie con il tipo e l’eventuale inizio nel perimetro del titolare. Usare l’ordine delle istanze generate nella ricorrenza, anche per quelle saltate o con una diversa collocazione. Una data di partenza inclusa può essere protetta. Computarla una volta sola. Una data esclusa non contribuisce ai conteggi. Per tutte le prossime partire dalla prima coordinata futura. Senza identità o ordine univoco astenersi. Con protezioni indicare i conteggi per motivo e le altre istanze materializzate, mantenendo intatto il modello futuro. Questo controllo può solo rifiutare la richiesta indivisibile. Un esito privo di eccezioni non autorizza una modifica collettiva.

<a id="c15-03"></a>

## C15-03 · Proposta e conferma della versione mostrata

[Consolidamento · Matrice delle facoltà e dei limiti](profili-operativi.md#h15)

La proposta applicativa ha proprio ID, revisione, autore, attore abilitato alla decisione, vista di provenienza, conseguenze ordinate per significato, guardie, scadenza e stato. La presentazione include differenze, fuso, conflitti, destinatari, condizioni, opzioni escluse e conseguenze non reversibili. Il comando di decisione riferisce proposta e revisione, opzione stabile, azione richiesta, chiave di ripetizione e prova di interazione prevista. Il server rilegge l'originale e verifica chi sta decidendo. Una posizione nella lista o un ID del provider non bastano.

| Stato o evento | Transizione ammessa | Esito osservabile |
|---|---|---|
| PREVIEW_ONLY | Nessun percorso diretto di conferma. | «Simula» non lascia una proposta eseguibile. Una nuova volontà di agire crea un nuovo passaggio. |
| PENDING | APPROVED, DECLINED, EXPIRED, SUPERSEDED o REVOKED previa verifica della revisione. | Una sola decisione vincente. La ripetizione compatibile restituisce la decisione già registrata entro i diritti correnti. |
| APPROVED | Consumabile per il solo effetto previsto. Può decadere prima dell’applicazione. | «Hai approvato» non equivale a «ho spostato». |
| Correzione materiale | Nuova revisione, precedente inutilizzabile per nuove operazioni. | Una correzione di orario, fuso, partecipante o cardinalità annulla il riuso della scelta. |
| Riuso tentato dopo effetto | Consultare l’esito originale, senza ripetere l’azione. | Se la collocazione è cambiata di nuovo, distinguere risultato storico e stato corrente. |

Recuperare «la seconda» dalla vista H08 effettivamente presentata. Se la formulazione dedicata della chat del candidato richiede la stessa sessione, una conferma da altro dispositivo deve ripassare dal percorso ammesso. Per una proposta ancora attiva, [rifiutare la conferma da una sessione diversa](../../../workstreams/44-implementation-plan/registro.md#confine-transazione) prima di avanzare il ramo. La sessione originaria può ancora rispondere. Dopo il commit la richiesta identica può recuperare la ricevuta con accesso corrente, senza una nuova adozione. Una futura conferma multipiattaforma richiede un contratto di vista durevole con le stesse garanzie di identità e freschezza. La modifica di una nota non pertinente può superare il riesame selettivo solo quando la dipendenza è dimostrabilmente estranea. Nel profilo iniziale conservare il controllo più restrittivo già previsto.

**Fuso della proposta.** Per ricostruire la pagina usare il fuso Timeline esplicito del turno, se presente. Per autorizzare l’effetto vale il fuso della richiesta corrente. Un riferimento esplicito valido alla vecchia proposta permette di spiegare la differenza, senza autorizzare l’esecuzione. Rappresentare lo stesso istante nei due fusi, con la data pertinente, e distinguere gli orari ripetuti. Per intervalli multipli verificare ogni intervallo. Per una serie finita ricostruire le coordinate della versione originaria e accorpare solo tratti consecutivi con gli stessi scarti UTC. Se mancano riscontri o la base non è dimostrabile, non ricostruire orari presunti. Chiudere la vecchia conferma senza effetto, chiedere quale orario usare e richiedere una nuova anteprima per agire. [Casi e limiti](../../../workstreams/44-implementation-plan/registro.md#versioni-presentate).

<a id="c15-04"></a>

## C15-04 · Delega a risultato e iniziativa

`Grant` contiene concedente, beneficiario autorizzato, attore di servizio, finalità, famiglie ammesse, predicati sugli oggetti, risorse, vincoli rigidi, limiti per azione e periodo, facoltà di scegliere, massimi effetti indiretti, canali, calendario civile, estremi di validità, politica di sospensione, revisione e visibilità. Niente subdelega implicita. Una regola di iniziativa aggiunge segnali ammissibili e condizione di attivazione. La presenza di un trigger non amplia il Grant.

Esempio «Per le prossime tre settimane puoi collocare due lezioni a settimana dalle 18 alle 20 senza spostare altro». Risolvere prima quali settimane, fuso, lezioni, giorni, durata, se si tratta di massimo o risultato obbligatorio, eventuale preparazione e disponibilità. Se il mandato richiede due lezioni congiunte, una sola non realizza la promessa. Il sistema può mostrare una soluzione parziale senza applicarla. Nessun riporto delle quote inutilizzate a una settimana successiva in assenza di facoltà esplicita.

Per limiti consumabili associare una prenotazione logica a mandato, effetto, unità di costo e periodo. Valutare `consumato + riservato + richiesto ≤ massimo` sotto protezione concorrente per tutti i limiti coinvolti. Su commit locale consumare una sola volta. Su fallimento certo liberare secondo contratto. Con esito esterno indeterminato mantenere la riserva rilevante e il vincolo di unicità. Un cambio di periodo non risolve l'esito precedente. Una modifica del mandato non azzera consumi o riserve. La revoca ferma i nuovi utilizzi e conserva la possibilità di riconciliazione se autorizzata.

**[Profilo privato del motore](../../../workstreams/44-implementation-plan/registro.md#quote-delega).** Il concedente è il titolare verificato. Il servizio riceve istruzione, regole e limiti da un emittente indipendente dal modello. Verificare anche la base corrente e la condizione di attivazione tramite l’emittente. Una richiesta puntuale non diventa un segnale automatico. Ogni effetto deve corrispondere a una regola per famiglia, oggetto, canale e destinatario. Ogni conseguenza indiretta ha un genitore diretto. Verificare insieme tutti gli elementi obbligatori, i massimi e le finestre. Il proprietario locale applica tutto nella stessa transazione e restituisce l’insieme esatto. Un risultato parziale interrompe il commit.

Per ciascun limite contare effetti, unità dichiarate o secondi effettivi. Usare il periodo dell’esecuzione o dell’inizio previsto secondo la base approvata. Il calendario è quello del mandato, con giorni civili, settimane da lunedì, mesi e tetto complessivo. Una revisione conserva titolare, finalità, servizio, calendario e identità dei contatori. La sospensione è reversibile, la revoca è terminale. Nessuna delega viene creata automaticamente per gli incarichi esistenti.

**Segnalazione monouso.** Una volta pubblicata, la ripetizione della conferma ritrova lo stesso avviso. Il successivo spostamento di un’occorrenza richiede la propria conferma. Solo una richiesta esplicita associata alla proposta accettata autorizza anche la sua ricevuta. Nel centro globale le due pubblicazioni hanno identità e aperture indipendenti. [Incrocio delle scelte e recupero fra conversazioni](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi).

<a id="c15-05"></a>

## C15-05 · Verifica finale e scelta di percorso

La conferma vincola l’operazione e le conseguenze ammesse. Non consente di azzerare la storia, espandere il mandato o aggirare un [passaggio non autorizzato](cicli-automazioni.md#ammissione). Una decisione causale favorevole non sostituisce la verifica finale di autorità.

Ordine applicativo proposto. Le operazioni prive di effetto possono concludersi prima. La restituzione di un risultato precedente richiede una verifica propria di accesso anche quando il mandato originario è scaduto.

```text
resolve actor, purpose, clause and intended consequence
check permission to inspect the requested operation
look up command identity and compare normalized intent
if same command exists: project its authorized receipt or unresolved status
if the command identity conflicts: refuse reuse
expand current direct and indirect consequences
if a target is ambiguous: request the minimum clarification
if a prohibition applies: withhold that action
if no authority covers every required leaf: prepare a permitted proposal or stop
select the owner protocol able to enforce all required conditions
if no such protocol exists: limit to a simulation
at the owner boundary: recheck current basis, authority, time and consumable limits
apply or persist the allowed pending operation, record the actual outcome
```

La prima ricerca per chiave è un’ottimizzazione. Una garanzia di unicità transazionale deve risolvere i concorrenti che la superano insieme. Il confronto riguarda intenzione, oggetto, perimetro e conseguenze normalizzati. Una chiave con contenuto diverso è un conflitto. Non includere nel confronto l’orario del ritentativo o la generazione del worker. Una nuova scelta sostanziale genera un nuovo effetto collegato al precedente dopo riconciliazione.

**Innesto concreto.** [request_schedule_move_in_session](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/temporal/schedule_move.py#L225-L300) può applicare direttamente o registrare una proposta in base alla politica. Non chiamarlo per produrre una simulazione né per ottenere obbligatoriamente una proposta quando l'autorizzazione permette solo la preparazione. In quest’ultimo caso serve un comando di sola proposta oppure una precondizione protetta che escluda il ramo diretto per tutta la decisione. Una lettura della politica prima della chiamata non basta.

Per `pending_confirmation` conservare il riferimento nativo e comunicare la necessità della scelta. [L’accettazione](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/migrations/versions/20260919_39_b04_schedule_move_accept_replay_fix.py#L102-L169) ricontrolla collocazione e politica. Richiesta e accettazione hanno identità di comando distinte collegate alla stessa intenzione. Non eseguire una nuova richiesta quando occorre accettare quella esistente. Per un candidato di piano usare anche la [verifica delle dipendenze](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/migrations/versions/20260929_93_b12_c_reviewed_single_move.py#L35-L143) quando applicabile. Le verifiche locali non certificano la disponibilità globale di una fascia su tutti i calendari.

<a id="c15-06"></a>

## C15-06 · Quando una condizione è realmente garantibile

La clausola «se è ancora libero» riguarda la decisione protetta del proprietario. Verificare anche nuovi inserimenti che non cambiano la revisione del bersaglio. Due strategie locali compatibili con C05-06 sono revisione dell’intervallo aggiornata e protetta da tutti gli scrittori pertinenti, oppure protocollo di serializzazione verificato per l'intero insieme di letture e scritture. H19 deve stabilire quale è sostenibile per ogni famiglia. Se la protezione manca, presentare una possibilità osservata con il suo limite. Non indebolire la richiesta in silenzio.

«Solo se indispensabile» richiede la prova specifica di [C13-05](13-piani.md#c13-05) valida anche alla decisione. Una nuova alternativa libera può invalidare la necessità senza occupare il bersaglio. Il perimetro da proteggere comprende allora anche l’insieme delle alternative. Se è troppo ampio per la garanzia offerta, sospendere quel comando. Per un effetto remoto valutare la condizione che il destinatario sa imporre al momento pertinente secondo C17.

Nel [profilo di prova](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi), la precondizione sulla versione dell’evento non copre gli altri inserimenti nella raccolta. Per una condizione di spazio libero restituire al motore solo l’intervallo richiesto, il riscontro temporale verificato se disponibile e il limite di protezione. Non offrire una conferma eseguibile. Se manca la copertura o viene meno un permesso, applicare le regole di lettura parziale senza estendere le facoltà.

<a id="c15-07"></a>

## C15-07 · Stop, correzione e operazioni inverse

| Momento | Comportamento |
|---|---|
| Prima dell’autorizzazione | Revocare la proposta o chiudere la richiesta. Nessun comando operativo. |
| Dopo autorizzazione, prima dell’applicazione locale | Serializzare stop e applicazione sullo stesso incarico, mandato e risorse interessate. Se vince lo stop, invalidare la presa. |
| Dopo commit locale | Dichiarare l’applicazione anche se la risposta chat è andata persa. Una richiesta di ritorno è una nuova azione con versione e condizioni correnti. |
| Consegna esterna possibile | Fermare i nuovi invii, cercare il riscontro se permesso e mantenere visibile l’incertezza. Il ritiro della delega non cancella un messaggio già ricevuto. |
| Effetto primario applicato e avviso assente | Riconciliare la sola pubblicazione se ancora permessa. Non ripetere lo spostamento. |
| Precedente posizione occupata al momento dell'annullamento | Preservare il nuovo impegno e proporre alternative se richiesto. Evitare di liberare automaticamente la vecchia fascia. |

Ogni inversa richiede bersaglio attuale, facoltà specifica, verifica delle conseguenze e nuova ricevuta collegata. La correzione di una regola di memoria, il ritiro di una proposta e il ripristino del calendario hanno proprietari diversi. Una richiesta generica «annulla» con più effetti plausibili torna alla risoluzione di H06.

**Ritorno di una singola occorrenza · [scelta per Home](../../../frontend/home/chat.md#spostare-una-sola-occorrenza).** Legare la richiesta al turno appena applicato sul ramo attivo, alla proposta originale e alla ricevuta con la stessa impronta. Escludere le decisioni composte. Verificare identità, sessione, fuso, revisione, regola, occorrenza, collocazione risultante e disponibilità dell’intero intervallo precedente. Se libero, mostrare la nuova anteprima e attendere la decisione esplicita. Alla conferma ripetere la verifica sullo stato corrente. Conservare entrambe le ricevute collegate dalla catena dei turni e dalla transizione di stato della stessa collocazione. L’autorizzazione alla notifica precedente non si trasferisce.

**Ritorno su calendario di prova.** Richiedere l’esito applicato, il bersaglio e la stessa revisione nella vista corrente. Confrontare l’intervallo precedente con quello del nuovo piano di lettura autorizzato. Ripetere la verifica sul proprietario e sulle fonti dopo la lettura. Anche a fascia osservata libera, il [profilo senza protezione della raccolta](17-connettori.md#c17-05) restituisce soltanto un’osservazione. Uno stop locale ha facoltà propria e non invia una cancellazione remota.

**Raccordo con H19–H22.** Per la differenza fra sessione interattiva e mandato autonomo consultare [C20-01](20-accesso.md#c20-01) e [C20-06](20-accesso.md#c20-06).
