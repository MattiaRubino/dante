# H07 · Contratto di interpretazione e trasformazione verso H05

[HLD H07](../42-high-level-design/07-comunicazione.md) · [Regia](06-regia.md) · [Esecuzione](07-esecuzione.md) · [Casi](06-07-accettazione.md)

Specifica proposta per un solo profilo. Le forme JSON in questa pagina illustrano il confine interno del modello. L’API pubblica, lo schema fisico dei dati e le configurazioni qualificate non sono oggetto di questa edizione.

<a id="c07-01"></a>

## C07-01 · Vista di interpretazione

Firma logica `interpret(view, profile, limits) → Candidate | Refusal | Incomplete | Invalid | Unavailable | Cancelled`. L’adattatore lega fuori dal messaggio generato il riferimento del tentativo, il lavoro e la revisione, la versione del profilo richiesto, il contratto di uscita, il termine e le regole di esposizione. Il modello non può riscriverli.

Il vincolo è stabilito prima dell’invio. Verificare anche la fonte, la segmentazione, i riferimenti e le posizioni, la lingua, l’istante civile con il fuso, i limiti e il contenuto effettivamente esposto. Una vista integrale deve corrispondere alla segmentazione della fonte. Per una vista mascherata le lunghezze dei segnaposto possono differire da quelle dei brani originali. Due fonti con identica rappresentazione pubblica restano distinte. Il legame privato rimane locale e temporaneo. Alla ricezione confrontare la vista inviata e quella ancora ammissibile prima di risolvere i riferimenti.

Per il [caso guida](../42-high-level-design/05-lavoro.md#caso) l’applicazione prepara questa vista minima. Le lettere sono riferimenti locali generati dal server. Le tre righe sono ordinate, co-presenti e fedeli al messaggio, compresa la punteggiatura. La classificazione dell’origine riguarda il contenitore. Il testo diretto può ancora includere una citazione.

| Segmento | Origine verificata | Testo disponibile |
|---|---|---|
| a | Messaggio della persona | Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. |
| b | Messaggio della persona | Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio pannello prima delle 14. |
| c | Messaggio della persona | Non spostare niente. |

Il profilo comunica le categorie ammesse e il compito di associare significati a espressioni letterali. Conservare negazioni, unità, eccezioni e portata. In caso di ambiguità indicare il brano interessato come unresolved. Non completare valori mancanti con conoscenze generali. Non produrre orari assoluti, identificatori di risorse, verifiche di accesso, conferme di successo o richieste di scrittura. Il modello non necessita del contenuto di un singolo evento, dei documenti dell’utente o del mandato persistente.

Se per un altro turno occorre una lista mostrata, l’applicazione usa una vista autorizzata circoscritta a quella revisione. Il profilo sotto non accetta ordinali o comandi di modifica. Un riferimento esterno al profilo resta irrisolto e torna a [C06-04](06-regia.md#c06-04). In presenza di più domande di disponibilità o più avvisi, non assegnare tutti i limiti allo stesso avviso.

<a id="c07-02"></a>

## C07-02 · Schema proposto per una domanda e al massimo un avviso

[Consolidamento · Schema complementare per il movimento singolo](profili-operativi.md#h07)

Il profilo è ristretto a H05. Per un movimento singolo usare la [specializzazione proposta](raccordi.md#interpretazione), che conserva riferimenti alla fonte e separa la clausola dell’avviso. Non allargare le enumerazioni qui sotto per abilitare comandi diversi.

Il profilo usa tipi, oggetti chiusi, proprietà obbligatorie, array ed enumerazioni. La relazione di condizione ha una sola destinazione possibile per questo profilo. Nessun campo libero può contenere un comando da inoltrare. Il valore di quote è sempre trattato come dato. Le regole di conteggio, lunghezza, cardinalità, dipendenza e portata sono controlli applicativi separati, anche dove un provider offrisse un vincolo ulteriore.

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "profile": {
      "type": "string",
      "enum": [
        "availability_watch_v1"
      ]
    },
    "parts": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "segment": {
            "type": "string"
          },
          "quote": {
            "type": "string"
          },
          "role": {
            "type": "string",
            "enum": [
              "ask",
              "day",
              "window_start",
              "window_end",
              "duration",
              "continuous",
              "when_absent",
              "recheck",
              "publish",
              "at_most_one",
              "private_panel",
              "before",
              "forbid_move",
              "reported",
              "hypothetical",
              "other",
              "unresolved"
            ]
          },
          "applies_to": {
            "type": "string",
            "enum": [
              "query",
              "watch",
              "both",
              "neither",
              "unresolved"
            ]
          }
        },
        "required": [
          "segment",
          "quote",
          "role",
          "applies_to"
        ]
      }
    }
  },
  "required": [
    "profile",
    "parts"
  ]
}
```

**Scelta della forma.** Una struttura con un campo obbligatorio per ciascun valore finale indurrebbe a compilare termine e canale anche per la sola domanda. Una lista di riferimenti permette di rappresentare sia l’assenza di un’informazione sia un’espressione presente ma ambigua. I ruoli sono chiusi. Il costo cresce con i riferimenti. In una capacità diversa si definisce il nucleo necessario a quella capacità, mantenendo identico il controllo di copertura. Nessuna pretesa di portabilità certificata tra provider.

<a id="esempio-json"></a>

### Esempio di risposta completa del modello

```json
{
  "profile": "availability_watch_v1",
  "parts": [
    {"segment":"a","quote":"Controlla se","role":"ask","applies_to":"query"},
    {"segment":"a","quote":"oggi","role":"day","applies_to":"query"},
    {"segment":"a","quote":"tra le 15","role":"window_start","applies_to":"query"},
    {"segment":"a","quote":"e le 18","role":"window_end","applies_to":"query"},
    {"segment":"a","quote":"45 minuti","role":"duration","applies_to":"query"},
    {"segment":"a","quote":"consecutivi","role":"continuous","applies_to":"query"},
    {"segment":"b","quote":"Se ora non ci sono","role":"when_absent","applies_to":"watch"},
    {"segment":"b","quote":"ricontrolla","role":"recheck","applies_to":"watch"},
    {"segment":"b","quote":"pubblica","role":"publish","applies_to":"watch"},
    {"segment":"b","quote":"un solo avviso","role":"at_most_one","applies_to":"watch"},
    {"segment":"b","quote":"nel mio pannello","role":"private_panel","applies_to":"watch"},
    {"segment":"b","quote":"prima delle 14","role":"before","applies_to":"watch"},
    {"segment":"c","quote":"Non spostare niente","role":"forbid_move","applies_to":"both"}
  ]
}
```

La proposta non attesta che esista una finestra o che l’avviso sia stato attivato. Nel segmento a il pronome implicito in «ho» resta rilevante al controllo del soggetto anche se non forma un parametro separato. «E» nel segmento b collega ricontrollo e pubblicazione. Il risolutore confronta la proposta col testo intero, conserva i connettivi e controlla che non vi siano ulteriori ambiti, soggetti o eccezioni. Un estratto omesso non va considerato irrilevante per definizione.

<a id="c07-03"></a>

## C07-03 · Vincoli semantici oltre lo schema

| Gruppo | Cardinalità e portata in questo profilo | Verifica indipendente |
|---|---|---|
| ask, day, window_start, window_end, duration, continuous | Esattamente un valore risolto per ciascun ruolo di query per avviare questa lettura. | Atto di consultazione, giorno determinabile, durata con unità e continuità, fascia riferita alla stessa domanda. Nessun calendario di terzi. |
| when_absent | Una sola condizione per il ramo watch del caso H05. | L’antecedente è l’assenza attuale di quella finestra. «Non controllare» non è un’assenza. «Se domani non ci sono» cambia il tempo della condizione. |
| recheck, publish | Una richiesta risolta per entrambi per il mandato H05. | Verificare che siano disposizioni attuali e collegate. «Non pubblicare» inibisce la pubblicazione. Una domanda ipotetica non crea alcun mandato. |
| at_most_one, private_panel, before | Un valore risolto per ruolo nel mandato del caso guida. | Limite di una registrazione complessiva, proprietario del pannello e termine esclusivo applicato alla registrazione. Nessuna inferenza di push o email. |
| forbid_move | Zero o più occorrenze. Portata verificata sul testo e sulla richiesta. | Il percorso esclude comunque mutazioni dell’agenda. Se il divieto esplicito manca dalla proposta, recuperarlo con certezza dalla fonte o sospendere le parti interessate. |
| reported, hypothetical | Nessuna disposizione deducibile dal solo contenuto riportato. | La modalità del contenitore e la richiesta esterna governano l’uso. Se la portata è chiara, applicare neither al solo esempio. |
| other, unresolved | Zero o più, con residuo tracciato. | Conservare il collegamento al brano, valutare portata e autonomia. Una seconda richiesta operativa non può sparire in other. |

Un ruolo mancante non equivale a una negazione. La presenza di un qualunque indizio di avviso, anche nel solo testo originale, richiede di determinarne il destino. In assenza verificata di richiesta di monitoraggio usare la sola query. Se manca un dato necessario soltanto all’avviso, applicare [C06-05](06-regia.md#c06-05). Due espressioni dello stesso ruolo con valori incompatibili richiedono risoluzione esplicita di un’eventuale rettifica o chiarimento. Vietato scegliere il primo o l’ultimo elemento dell’array come regola generale.

**Identificazione delle parole.** Ogni quote deve essere non vuoto, contenuto letteralmente in un unico punto del segmento indicato e associato alla sua revisione. Per produrre la vista preservare la sequenza Unicode originale. Nessuna rimozione di accenti, sostituzione di virgolette o conversione di indici fra client e provider. Se la stessa espressione ricorre due volte nello stesso segmento, chiedere un riferimento più ampio o distinguere i segmenti alla fonte senza separare le condizioni. Un’eventuale normalizzazione per numeri e calendario opera su una copia dopo il legame con la fonte. Proposte duplicate identiche sono anomale e vanno respinte. Sovrapposizioni sono ammesse solo se ruoli e portate restano coerenti e distinti.

Per i tre profili distinguere la partizione originale dalla vista mascherata. Ricostruire la prima dal turno diretto, la seconda dalle posizioni delle parti nel testo originale. Gli indici della vista possono avere salti. Controllare i tipi di profilo, modalità, revisione e posizione anche se due rappresentazioni si confrontano come uguali. Confrontare gli istanti sulla linea UTC mantenendo separato il fuso della richiesta. Un’altra occorrenza della stessa ora civile non autorizza il riuso della prova. Ripetere il controllo alla ricezione e alla [consegna al proprietario](../../../workstreams/44-implementation-plan/registro.md#ammissione-turno).

Nel [percorso Home](../../../workstreams/44-implementation-plan/registro.md#regia-durate) verificare la portata interrogativa prima di separare i costituenti. Per una forma che potrebbe essere dichiarativa, come «ho tempo libero», il punto interrogativo deve appartenere allo stesso segmento. Conservare questo segnale nella vista mascherata. Un esempio, una citazione o una seconda frase interrogativa non autorizzano la lettura. La richiesta di una durata libera o di un singolo spazio soddisfa il ruolo `continuous` secondo [C05-01](05-contratti.md#c05-01). Il controllo esclude richieste di totale, alternative non risolte, condizioni residue e indicazioni di altri titolari.

Nel filtro delle richieste incomplete distinguere una richiesta di verifica da un racconto che contiene un ausiliare e un orario isolato. Senza una domanda nello stesso segmento, l’orario isolato non basta a fermare il dialogo. Restano rilevanti gli indizi di disponibilità, la fascia completa e i termini che qualificano il tempo libero. Per l’inversione interrogativa inglese si può trattenere una richiesta incompleta anche senza punteggiatura. Il filtro non può delegare una lettura. Restano indipendenti i controlli locali su abitudini, preferenze e contenuti protetti.

Per [fasce e chiarimenti](../../../workstreams/44-implementation-plan/registro.md#regia-finestre) confrontare entrambi gli estremi con la fonte. La vista contiene `from [time]` e `until [time]` anche quando il testo utilizza un trattino. La ricostruzione delle ore resta locale. Una coppia incompleta o con indicazioni AM/PM incompatibili non autorizza la lettura e non abilita il passaggio al dialogo esterno.

<a id="c07-04"></a>

## C07-04 · Costruzione della richiesta interna

| Destinazione [C05-01](05-contratti.md#c05-01) | Trasformazione sul caso guida | Origine che autorizza il valore |
|---|---|---|
| schema_version, question | Versione interna 1, continuous_availability | Adattatore di dominio dopo validazione del profilo. Versionamento indipendente da quello del provider. |
| calendar_scope | own_dante_calendar | Soggetto risolto dalla frase e dall’ambito autenticato, accesso alla sola agenda Dante prevista. |
| zone, window_start, window_end | Europe/Rome, 14 gennaio 2027, [15.00, 18.00) locali | Orologio ammesso alle 12.00, giorno relativo e fuso verificati. Controllare offset e ambiguità. |
| duration_minutes | 45 minuti consecutivi | Intero positivo derivato dalla durata con unità. Nessuna somma di intervalli separati. |
| conditional_request.when | verified_no_window_now | Relazione risolta. Il valore di verità arriverà solo da C05-02. |
| observe | sample_current_state | Profilo di osservazione accettato, con frequenza comunicata e compatibile. |
| publish_before | 14 gennaio 2027 alle 14.00 locali, limite esclusivo | Testo, ambito del termine e semantica accettata di H05. |
| surface, max_publications | private_panel, 1 | Destinatario risolto e mandato limitato. |
| protected_constraints | no_calendar_mutation, no_external_delivery | Combinazione di istruzioni e limiti del servizio con provenienza distinta. |

L’oggetto normalizzato completo è mantenuto una volta sola in [C05-01](05-contratti.md#c05-01). Il contesto di autorità, il limite di frequenza, la prova di quale servizio fosse stato presentato e il legame ai frammenti restano separati. Se il profilo di osservazione non era noto o l’evento che scatena la card è ambiguo, la sola lettura può essere pronta. Per il caso con mandato completo si assume una scelta esplicita compatibile con H05. Il JSON dell’interprete da solo non la fornisce.

Per [AC07-15](06-07-accettazione.md#ac07) distinguere il servizio disponibile dalla modalità richiesta. Una scelta non risolta fra avviso al rilevamento e riepilogo finale lascia `conditional_request` assente anche quando il servizio supporta già una frequenza. Conservare il presupposto «se ora non ci sono» solo dove espresso. Se lo spazio esiste, quel presupposto chiude il ramo. In assenza del presupposto la modalità resta da chiarire. Il ritiro prevale e l’indisponibilità del servizio non diventa una richiesta di scelta. Nessuna promessa di osservazione continua o di riepilogo.

**Evoluzione.** Un cambiamento del significato di un ruolo o delle cardinalità richiede un nuovo profilo e una nuova qualificazione. Il lettore riconosce le versioni ammesse prima di elaborare. Un profilo sconosciuto interrompe l’interpretazione. Un incarico già accettato continua con la versione del contratto persistente che lo governa, secondo [AC05-18](05-accettazione.md#casi). Non reinterpretare la conversazione per migrare un incarico.
