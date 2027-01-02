# Regia applicativa, contesto e modelli

[F03–F05, F12, F14](../42-high-level-design/architettura-integrata.md) · [C06](06-regia.md) · [C07](07-esecuzione.md) · [C18](18-gateway.md) · [B03](../../../workstreams/44-implementation-plan/blocchi.md#b03)

<a id="regia"></a>

## 1. Contratti interni e algoritmo

Conservare il [servizio di ingresso](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py) come adattatore della conversazione. Le funzioni seguenti appartengono all’applicazione Intelligence, con tipi immutabili ai confini e dipendenze iniettate. La transazione che aggiorna la chat non deve rimanere aperta durante inferenza o letture esterne. Gli identificativi reali sono risolti sul server e non entrano nei segmenti linguistici.

| Firma di progetto | Precondizione | Postcondizione |
|---|---|---|
| `prepare(turn, actor, shown, clock) → Intake` | Sessione e ramo validi, busta normalizzata una volta | Richiesta e revisione, segmenti immutabili, lingua, zona, data di riferimento, limiti e mandato disponibile. |
| `partition(intake, native_matches, proposal?) → ClauseGraph` | Ogni frammento mantiene provenienza, posizione e modalità | Clausole stabili, copertura, legami, rettifiche, divieti e residui. Ogni nodo ha uno degli stati C06-03. |
| `requirements(graph, purpose) → Need[]` | Dipendenze valide e scopo dichiarato | Per bisogno, fonte competente, perimetro, versione, prova e copertura minima di C08-02. |
| `collect(need, access, deadline) → EvidenceGroup` | Permesso corrente e budget | Prove compatibili con la base consentita, lacune e invalidatori. Nessuna delega a scrivere. |
| `decide(clause, basis, authority) → Decision` | Antecedenti risolti, prova sufficiente e attuale | Esito informativo, domanda, anteprima, rifiuto, attesa o richiesta tipizzata al proprietario. |
| `apply(decision, expected, command_key) → Receipt` | Conferma o potere sufficiente al confine di commit | Prova storica e identificativo consultabile oppure conflitto, esito incerto o diniego. |
| `present(graph, receipts, current_access) → Publication` | Ogni affermazione operativa ha proprietario e prova | Testo localizzato, parti di [ChatOutcomeV1](chat-home.md#api) e limiti pubblicabili. |

**Ordine deterministico.** Prima risolvere la ripetizione del turno. Se è un controllo nativo verificato, passare al relativo proprietario senza attendere la generazione. Per testo libero inventariare anche citazioni, domande, negazioni e correzioni. P1 esegue solo la parte completamente coperta e dimostrabilmente indipendente. P2 può descrivere le relazioni mancanti. P3 ricalcola la chiusura delle dipendenze invalidate, conservando i fatti storici. Separare archi di dipendenza da gruppi di indivisibilità. Contrarre questi ultimi prima dell’ordinamento. Se resta un ciclo tra risultati, arrestare i nodi coinvolti e i dipendenti, mantenere gli altri se indipendenti.

```text
reconcile prior commands and uncertain attempts
resolve corrections, denials, references and presentation scope
for each ready frontier in stable source order
    validate revision, deadlines, rights and remaining budget
    collect independent reads within bounded concurrency
    revalidate shared basis or mark affected nodes incomplete
    for each admissible command in stable dependency order
        enter owner transaction and compare current intent
        record effect, mandatory continuation and receipt together
    propagate outcomes, remaining obligations and limitations
publish only authorized facts and preserve each unresolved clause
```

Le letture parallele non condividono una AsyncSession. Se il problema richiede un’unica fotografia, usare la stessa transazione in sequenza oppure un protocollo di versioni che provi coerenza. Per il primo profilo serializzare le mutazioni di una richiesta. Le scritture inscindibili prive di confine comune sono rifiutate prima della prima modifica. Fallimento successivo su parti indipendenti lascia un esito parziale esplicito. Un risultato tardivo non ripristina una revisione superata.

**Esempio.** «Controlla se sono libero, sposta l’inglese se serve, anzi lasciami solo vedere e ricordami l’ultima durata». L’ultima clausola può richiedere consultazione storica, non necessariamente un promemoria. L’anteprima disabilita la scrittura. La lettura dell’ultima durata richiede il soggetto risolto, una registrazione ammessa e la distinzione tra attivo e occupato. Non interrogare il calendario per una frase semplicemente riportata.

<a id="profili"></a>

## 2. Contratto del prompt e della risposta

Separare il [prompt conversazionale di Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py#L27-L35) dai profili che propongono strutture. Per ogni profilo qualificare insieme testo esatto, lingua, versione dello schema, controlli semantici, input ammessi, strumenti visibili, destinazioni e adattatore. Ogni variazione che cambia significato o dati trasferiti crea una nuova composizione C26. Non scegliere il profilo da un campo della risposta.

| Profilo | Input minimo | Output e consumatore |
|---|---|---|
| Dialogo libero del candidato | Domanda, ramo e contesto necessari autorizzati | Testo verificato per il dialogo. Nessun comando estratto dalla prosa. |
| [calendar_title_v1](#titolo-calendario) | Una richiesta di calendario con giorno, ora e durata mascherati | Nome letterale completo e operazione da confrontare con la fonte locale prima dell’anteprima. |
| availability_watch_v1 | Segmenti della richiesta e riferimenti relativi indispensabili | [C07-02](07-contratti.md#c07-02) → risolutore di domanda e avviso. |
| single_move_interpretation_v1 | Frase, segmenti e riferimenti della vista strettamente necessari | [Schema H07](profili-operativi.md#h07) → anteprima o percorso di azione già ammesso. |
| memory_claim_v1 | Frase con soggetto, modalità e riferimenti di correzione leciti | [C09-02](09-ammissione.md#c09-02) → candidato per dimensione. Nessuna adozione implicita dal solo output. |
| Esiti operativi | Campi consentiti delle ricevute e stato attuale | Template deterministici IT/EN. Eventuale riformulazione solo dopo confronto di tutti i campi critici. |

<a id="lingua-interpreti"></a>

**Istruzioni comuni.** Applicare la [regola linguistica di H18](../42-high-level-design/18-modelli.md#lingua-modelli). Versionare il testo effettivo con lo schema. La [base condivisa](../../../../apps/backend/src/dante/modules/intelligence/application/interpretation.py) riceve il profilo e il nome inglese della lingua di interfaccia. Il testo in ingresso può avere un’altra lingua. Serializzare i dati separatamente. Mantenere riferimenti e citazioni letterali nella proiezione concessa, compresi i segnaposto.

**Confini della regia in Home.** La composizione di dialogo `home-bilingual-10` usa `safe-answer-v2`. Una frase del modello non prova un effetto. Controllare anche dichiarazioni passive, abbreviate e coordinate, distinguendo negazioni e bozze. Le ricevute restano responsabilità del produttore. Applicare la stessa valutazione locale del rischio alla domanda e all’estratto prima dell’ammissione e della preparazione. Ripeterla sul contesto effettivo. Il rilevatore linguistico da solo non certifica l’assenza di informazioni protette. Vedere [verifiche e limiti del candidato](../../../workstreams/44-implementation-plan/registro.md#regia-copertura-effettiva).

La specializzazione per disponibilità distingue consultazione e condizione di monitoraggio, quella per movimento conserva precedenza dell’anteprima e portata della serie, quella per memoria distingue dichiarazione, correzione e ordine esplicito. [Home](../../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) completa le istruzioni con ruoli, granularità e regole di mascheramento comuni a IT ed EN. Nessuna decisione di sicurezza dipende dalla sola osservanza del prompt.

<a id="titolo-calendario"></a>

### Titolo di calendario

Il [contratto del titolo](../../../../apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py) condivide ammissione, controllo della composizione e trasporto con i tre profili a segmenti. Si applica alla richiesta singola che ha già superato i controlli locali di [Timeline](../../../../apps/backend/src/dante/modules/intelligence/application/timeline_intent.py). La via nativa conserva la precedenza. Le parole del nome non scelgono compito, costo o modello.

- La proiezione contiene soltanto `utterance` con i segnaposto al posto delle coordinate temporali. Il titolo rimane nel testo nella lingua originale. Le istruzioni in inglese viaggiano separate dai dati. Nessuna cronologia, sintesi, risultato personale o strumento.
- `calendar_title_v1` ammette una sola chiamata sulla composizione esatta per lingua in `DANTE_UAT_INTERPRETATION_ROUTES`. Senza questa abilitazione usare il chiarimento locale esistente. Nessun invio al dialogo, revisione su un secondo modello o passaggio implicito agli altri interpreti. Lo schema richiede solo `operation` e `title`. Per astensione usare `unresolved` con nome vuoto.
- Prima della partenza e della pubblicazione ricostruire la richiesta dal turno originale e dal giorno locale all’ammissione. Verificare anche la proiezione, la persona, il ramo e l’abilitazione corrente. Una revoca dopo l’invio blocca l’uso della risposta e conserva il costo sostenuto.
- Il validatore locale controlla operazione, unicità, adiacenza e completezza del nome fino a 160 caratteri, oltre al testo residuo. Attività, evento e spostamento rimangono distinti. Una proposta valida segue la normale anteprima, senza autorizzare la scrittura. Per il titolo valgono la politica Home Title 3 e il validatore `whole-calendar-subject-v3`. La [verifica iniziale](../../../workstreams/44-implementation-plan/registro.md#titolo-vincolato) precede le [prove e impronte attuali](../../../workstreams/44-implementation-plan/registro.md#regia-copertura-effettiva).

Per una durata esplicita, il server risolve l’intera quantità prima della proiezione. Frazioni e forme composte occupano un solo `[DURATION]`. In presenza di più durate concorrenti il modello non può scegliere fra loro. La durata della preferenza e quella dell’appuntamento in una richiesta mista appartengono a due parti distinte trattate localmente.

**[Scelta del percorso Home](../../../workstreams/44-implementation-plan/registro.md#revisione-regia).** Dopo le decisioni native, G06 determina l’ammissibilità dei tre interpreti e dell’estrazione del titolo a partire dal turno corrente. Modifiche di un ramo, citazioni, presentazioni, richieste di scrittura e operazioni isolate da un veto non autorizzano una proiezione nuova. L’esclusione dalla memoria impedisce la proiezione personale. Anche la decisione di chiedere il giorno resta locale. Per una preferenza con soggetto anticipato riusare le stesse forme verbali della costruzione con destinatario finale. Richiedere la durata completa, conservare fascia, rettifica ed efficacia e rifiutare destinatari concorrenti. Nessuna estensione del materiale inviabile.

**[Risoluzione e ripresa](../../../workstreams/44-implementation-plan/registro.md#regia-percorsi).** Prima di P2 terminare la risoluzione dei divieti, delle letture locali e delle risposte a richieste di chiarimento. Verificare insieme turno, destinazione, numero di parti e stato. Non sostituire un piano già suddiviso con l’interpretazione della prima parte. Una proposta generica richiede ancora di escludere un qualificatore di singola occorrenza incorporato nel titolo. Le composizioni miste restano locali come prescritto in [C06-03](06-regia.md#c06-03).

Nelle richieste di calendario e nelle preferenze, uniformare gli spazi orizzontali per il solo riconoscimento e mantenere gli intervalli sul testo originale per le prove. Una domanda al condizionale richiede il segnale interrogativo nello stesso segmento. La marcatura `[question]` fa parte della citazione pubblica del verbo. Per gli spostamenti, anche con orario intermedio, mantenere l’esclusiva insieme al bersaglio datato. Bloccare un secondo giorno, orario o durata irrisolti nel nome. Ripetere i controlli in fase di adozione.

### Delega Home con segmenti mascherati

L’autorizzazione di prova riguarda una sola combinazione di lingua IT o EN e profilo per tentativo. La composizione include l’impronta delle istruzioni e dello schema effettivo, i controlli semantici, il trattamento dei dati, la tariffa e il limite di un’invocazione. Una configurazione abilitata per il dialogo non abilita automaticamente l’interpretazione. Senza la configurazione esatta la richiesta riservata al profilo resta locale. Nessun recupero mediante invio della frase intatta a un altro modello.

1. P1 mantiene la precedenza per le forme native complete. La regia separa sul turno diretto i costituenti che può esporre. La corrispondenza fra posizioni, titolo, data, orari, durata e fascia rimane sul server. L’interprete riceve riferimenti locali, segnaposto e sole espressioni ammesse, senza storico, strumenti o facoltà di azione.
2. Misurare l’intera richiesta con lo schema e conservare tutti i limiti. Se un vincolo non entra, fermare la delega. Prima dell’invio ricontrollare la vista, il ramo, l’accesso, il destinatario e la revisione del titolare interessato.
3. Sul risultato terminale del tentativo contabilizzato verificare versione, citazioni complete, ruoli e portata con evidenza indipendente. L’unica omissione recuperata su questo percorso è un vincolo autonomo di sola simulazione già riconosciuto nella fonte. Una portata contraddittoria ferma la proposta. Nessuna parte della risposta grezza diventa messaggio o istruzione.
4. Rivalidare la fonte prima della consegna. Per un trasferimento di significato ammesso a Memory applicare [46.12](../../personal-knowledge/46-personal-knowledge-lld/12-ammissione-famiglie.md). Per le operazioni di calendario valgono i requisiti del proprietario, compresa la conferma separata ove prevista. Distinguere il costo consumato dall’adozione del risultato.

Per le preferenze riconoscere una forma P1 solo se l’intera dichiarazione di base corrisponde alla grammatica nativa. Una preposizione iniziale da sola non esclude P2. Fra due dimensioni indipendenti, mantenere il destinatario distinto dal valore che lo segue. Il dominio deve verificare il riferimento prima di adottarlo. Una parte irrisolta non autorizza un altro interprete a incorporarla nel titolo. Per [le durate dichiarate](../../../workstreams/44-implementation-plan/registro.md#durate-dichiarate) usare la stessa lettura di ore, minuti e frazioni nella proiezione e nel dominio. Conservare posizione e citazione nel testo originale anche quando la lettura locale uniforma gli spazi. Trasmettere solo i ruoli ammessi con bersaglio, quantità e fascia mascherati. Se restano condizioni, misure ambigue o parti incompatibili, escludere l’invio in chiaro e l’adozione parziale.

Per le [preferenze con soggetto espresso](../../../workstreams/44-implementation-plan/registro.md#preferenze-personali) la regia conserva in locale gli intervalli del testo originale anche in presenza di spazi ripetuti. Il predicato ammesso può contenere l’azione di dedicare tempo. Il titolo, la quantità e la fascia restano mascherati. Riscontrare il ruolo di ogni segmento anche quando tre ruoli derivano da un’unica costruzione. Una quantità duplicata o un riferimento incerto impediscono l’adozione. Ripetere la verifica dopo aver attivato il limite sul messaggio successivo.

Il [registro delle prove](../../../workstreams/44-implementation-plan/registro.md#regia-profili) distingue le combinazioni esercitate, la copertura linguistica e la qualificazione di rilascio.

Nella [composizione per le preferenze con eccezione](../../../workstreams/44-implementation-plan/registro.md#regia-eccezioni) usare la politica Home Memory 11 e il validatore `linked-anchors-v9` con lo schema `memory_claim_v1`. Per il calendario usare [Availability 13](../../../workstreams/44-implementation-plan/registro.md#regia-percorsi) con `anchors-v11` e Move 11 con `anchors-v6`. Nel profilo di disponibilità il solo sintagma verbale della richiesta appartiene ad `ask`. Un sintagma separato che specifica un intervallo unico appartiene a `continuous`, anche quando termina con la preposizione che introduce la quantità. La parte con la quantità mascherata rimane `duration`. Conservare ordine e testo di ogni parte e rifiutare i ruoli discordanti. L’adattatore, il gateway e la preparazione del contesto selezionano lo stesso validatore. Ogni interprete riceve soltanto il turno mascherato. Il selettore della cronologia del dialogo non interpreta il testo JSON. Misurare comunque i byte con le sequenze di escape, le istruzioni e l’intera richiesta al fornitore. I riferimenti di versioni ritirate servono soltanto alla verifica delle ricevute.

Per [la disponibilità](../../../workstreams/44-implementation-plan/registro.md#regia-durate) il profilo `availability_watch_v1` conserva i ruoli e la cardinalità. Le ore, le frazioni e i minuti si risolvono in locale. Il modello riceve `[amount] minutes` e, separatamente, l’espressione di continuità o di spazio libero. Quando il verbo isolato perderebbe la modalità interrogativa, il segmento pubblico include `[question]`, il verbo e il segnale di domanda della frase originale. Non inviare il testo integrale per recuperare una mancata interpretazione. Anche nelle forme compatte separare gli estremi mascherati in due parti indipendentemente dalla loro posizione. Availability 7 con `anchors-v6` e Availability 6 con `anchors-v5` restano riconoscibili per la rendicontazione storica in entrambe le lingue. Nessuna delle loro impronte abilita la nuova versione.

Per gli [estremi in lettere](05-contratti.md#c05-01) si applica la stessa proiezione degli estremi in cifre. Al modello arrivano `from [time]` e `until [time]`. L’istruzione resta in inglese. La prima analisi seleziona il profilo. All’ammissione associare il turno al ramo e alla revisione sotto blocco, confrontare la fonte completa, ricostruire i costituenti e validare la busta prima di risolvere eventuali soggetti. Conservare insieme destinazione, busta e dati necessari alla verifica successiva. Ripetere i controlli di validità prima della pubblicazione.

La [qualificazione delle richieste dirette](../../../workstreams/44-implementation-plan/registro.md#copertura-richieste) comprende i tre profili a segmenti in italiano e inglese. La [verifica del titolo](#titolo-calendario) ha una composizione separata per lingua. Ogni nuova chiamata richiede l’impronta esatta della composizione attiva per profilo e lingua in `DANTE_UAT_INTERPRETATION_ROUTES`. Il sintagma verbale di spostamento comprende anche pronomi ed eventuale modale. La cortesia da sola non indica una condizione, un’anteprima o una richiesta successiva. Le impronte precedenti di Availability 8–10, Move 7 e 8, Memory 8 e 9 e Title 1 consentono di ricostruire il costo storico. Non abilitano l’invio con i nuovi validatori.

La [validità settimanale](../../../workstreams/44-implementation-plan/registro.md#regia-settimana) può precedere la seconda dichiarazione, seguire il verbo o chiudere la proposizione. Conservare l’ordine originale delle parti. Formare la seconda affermazione dal primo tra il secondo verbo di preferenza e `[temporary validity]`, anche quando il qualificatore segue entrambi i valori. La direttiva iniziale di memorizzazione o rettifica appartiene soltanto alla base. Memory 7 con `linked-anchors-v5` resta ricostruibile per la spesa storica.

La [vista inviata](../../../workstreams/44-implementation-plan/registro.md#regia-risposta) va fissata alla presa in carico del tentativo. Riscontrare prima del trasporto la stessa proiezione nel piano e nel pacchetto. Il registro del tentativo mantiene in memoria la vista mascherata, con un’impronta locale della fonte, fino alla riconciliazione. Evitare di rigenerare il vincolo a partire dalla sola situazione al rientro. Non riportare l’impronta nella richiesta, nei segnali diagnostici o nella risposta alla persona.

La [validità](../../../workstreams/44-implementation-plan/registro.md#regia-validita) della dichiarazione singola usa il segnaposto `[validity]`, associato alla stessa affermazione. Solo `[temporary validity]` introduce una seconda affermazione. Le dimensioni temporanee possono essere durata, fascia o entrambe. Il validatore confronta ciascuna con la dimensione di base, anche a ordine invertito. Il fornitore non riceve la data, il giorno, il titolo o le quantità. L’istante di decorrenza e il termine civile vengono calcolati localmente sulla fonte autorizzata. La versione 4 resta valida per ricostruire la spesa storica.

La [rettifica nello stesso turno](../../../workstreams/44-implementation-plan/registro.md#regia-significato) usa la direttiva mascherata `[correction]`, atto `correct` e relazione `corrects` dalla rettifica alla base. Esigere copertura delle due affermazioni, bersaglio unico e un sottoinsieme non vuoto delle dimensioni della base. Applicare una sola volta i valori risultanti, senza creare un’eccezione settimanale o salvare i valori superati. Una direttiva iniziale di aggiornamento della base resta distinta dalla rettifica. Il testo originale resta locale, anche con titolo interposto. Il segnale incompleto blocca il ripiego su dialogo libero e non sostituisce una richiesta nativa completa.

Per i [vincoli di calendario](../../../workstreams/44-implementation-plan/registro.md#regia-significato) mantenere l’ordine della fonte nella vista mascherata. Un divieto di spostamento riguarda interrogazione e monitoraggio. Protezione della serie, condizione di disponibilità, sola simulazione e orario di arrivo possono precedere la richiesta. Il bersaglio resta riferito allo spostamento, anche nella simulazione. Solo una richiesta successiva esplicita di notifica può produrre il seguito, e la simulazione lo disattiva comunque. Ricostruire la forma nativa solo dopo aver verificato unicità, portata e copertura del turno completo. Nessun recupero di una condizione mancante per analogia.

Per le [alternative di consegna](../../../workstreams/44-implementation-plan/registro.md#regia-modalita) tenere separati il presupposto di assenza e la scelta fra avviso al rilevamento e riepilogo finale. Esponendo la scelta irrisolta usare `[unclear monitoring]` con ruolo `unresolved` sul solo ramo dell’avviso. Se l’interprete la omette, la attribuisce alla ricerca o la promuove a un ordine di pubblicazione, fermare la proposta. Una scelta ancora aperta non consente di offrire un’attivazione nemmeno con frequenza nota.

In Availability ogni ripetizione del divieto conserva posizione, segmento e portata `both`. La revoca esplicita di un avviso precedente riceve `[withdraw monitoring]` con ruolo `other` e portata `watch`. Una richiesta incompleta o con antecedente diverso riceve `[unclear monitoring]` con ruolo `unresolved` e portata `watch`. Sono vincoli sulla proposta. Nessuno dei due segnaposto autorizza un monitoraggio. Prima di separare l’avviso dalla domanda esigere che quest’ultima sia autonoma. Un avviso richiesto come prerequisito impedisce questa separazione. La forma originale resta necessaria per ricostruire la lettura e l’eventuale offerta. L’attivazione ha un suo comando confermato.

### Parser comune

Il [validatore del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/structured_output.py#L235-L242) carica il JSON prima di visitarne i valori. Un oggetto materializzato con chiavi duplicate può avere già perso il primo valore. La verifica locale di C07-05 deve partire dal testo originale del contenuto strutturato. Se l’adattatore riceve solo una mappa già ridotta, qualificare la decodifica a monte o non usare quella via per decisioni operative.

1. Accettare solo terminale completo del protocollo con composizione attesa. Trattare refusal, incomplete, stop, output misto, tool non ammesso e assenza di testo come esiti distinti. Registrare separatamente il costo anche in caso di rifiuto. Il [parser Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py#L138-L182) distingue lunghezza e rifiuto.
2. Imporre a monte limite byte dei dati decodificati e profondità. Usare un lettore JSON con limiti strutturali o una scansione lessicale corretta di stringhe ed escape prima della costruzione degli oggetti. Rifiutare Unicode invalido, BOM inatteso, valori non finiti e radici multiple. Vincolare dimensione numerica prima della conversione.
3. In Python usare la funzione di decodifica comune con `object_pairs_hook` che segnala chiavi ripetute dopo gli escape a qualunque profondità, `parse_constant` che rifiuta costanti non JSON e verifica di finitezza/range per i numeri frazionari. Reimpiegare lo stesso valore validato nel risolutore. Nessun secondo parser permissivo. Separare il controllo del documento di schema da quello dell’istanza.
4. Tipi esatti prima del confronto di enum e const, anche quando lo schema non dichiara type. In Python `True == 1` non giustifica equivalenza di booleani e numeri JSON. Nessuna conversione di una stringa in numero o di booleano in intero. Rifiutare proprietà ignote e valori troncati. Rifiutare schemi fuori dal [dialetto supportato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/structured_output.py#L16-L37).
5. Verificare che ogni citazione appartenga alla fonte immutabile e che i ruoli coprano anche i divieti. Un vincolo presente nel messaggio e omesso nella proposta blocca la parte dipendente. Risolvere date e oggetti fuori dal modello. Una risposta valida senza autorizzazione non arriva a apply.
6. Errori interni tipizzati per stadio, codice e percorso dei campi, senza valori liberi nei log. Conservare solo la diagnostica ammessa. Non correggere JSON ritagliando Markdown, completando parentesi o eliminando campi sgraditi.

**Vincoli di dimensione.** Per adapter registrare tetto byte, profondità, nodi, parti, citazione e cifre oltre a token e tempo. Per i tre profili a segmenti limitare la profondità a quella massima dello schema risolto e la lunghezza della citazione al segmento. Per gli altri massimi prendere il minimo dei limiti qualificati di profilo, endpoint e risorse disponibili. Se il vincolo necessario è assente, disabilitare quella composizione. I limiti dei messaggi in ingresso di ChatSend non sostituiscono i limiti dell’uscita.

<a id="contesto"></a>

## 3. Contesto e riduzione della cronologia

`ContextUnit` contiene origine, versione, intervallo di validità, finalità, classificazione, revisione di accesso, costo calcolato dall’adattatore, gruppo indivisibile, legami di rettifica e motivo d’inclusione. Selezionare per lo scopo del passo, non per indiscriminata recenza. La sola interpretazione può non richiedere alcun dato dell’agenda.

1. Fissare istruzioni fidate e schema, richiesta corrente, divieti, chiarimenti e vincoli della vista. Inserire l’originale necessario alla verifica. I dati recuperati restano contenuto non fidato, separato da istruzioni e definizioni degli strumenti.
2. Risolvere il percorso attivo e la porzione realmente presentata. Includere proposta e decisione insieme. Una sintesi non può sostituire l’originale di «non spostare» o una ricevuta. I rami fratelli sono esclusi salvo richiesta esplicita ammessa.
3. Aggiungere prove per necessità con gruppo completo di correzioni. Per storia più lunga conservare nota strutturata con intervallo di origine, dipendenze e punti aperti. Ricalcolarla dopo rettifica o ritiro. Non usarla come fonte indipendente per rafforzare una memoria.
4. Contare l’input realmente serializzato compresi formato, strumenti e margine. Separare capienza totale da limiti di ingresso e uscita. Se manca spazio togliere prima gruppi facoltativi, poi usare una proiezione esatta più piccola. Se manca ancora un vincolo essenziale, chiedere o fermare. Nessuna perdita silenziosa della clausola iniziale.
5. Il riuso interno è consentito solo con coincidenza di titolare, scopo, destinazione, autorizzazioni, ramo, versione delle fonti e profilo. Una cache provider è un’altra destinazione di trattamento. Privilegiare un prefisso stabile di istruzioni comuni, senza spostare dati personali su una rotta diversa solo per ridurre il costo. Ricalcolare la validità anche dopo cache hit.

<a id="rotte"></a>

## 4. Decisione di inferenza, ripiego e costo

| Situazione | Decisione tecnica |
|---|---|
| Stop, revoca, stato, dato esatto sufficiente | Percorso nativo. Nessuna dipendenza dal modello. |
| Risoluzione linguistica necessaria | Solo composizioni attive per profilo, lingua e classe di dati, nel perimetro configurato. Una sola proposta iniziale. |
| Proposta con errore circoscritto | Al massimo una revisione mirata nel profilo iniziale se già abilitata, utile, ammissibile e contabilizzata. Tenere fermi obiettivo, vincoli e dato originario. |
| Mancanza di fonte, conflitto di stato o permesso | Tornare al proprietario o chiedere il dato decisivo. Nessuna escalation al modello più costoso. |
| Configurazione indisponibile prima dell’invio | Se ammesso, selezionare la successiva già qualificata e ricostruire il contesto. Un vincolo locale esclude ogni destinazione esterna. |
| Uscita forse partita o costo ignoto | Solo riconciliazione. Evitare rotte concorrenti e mantenere il massimo residuo. |
| Scadenza durante la chiamata | Sospendere la pubblicazione dipendente. Chiudere o riconciliare il tentativo e conservare eventuali fatti già prodotti. |

Il manifesto di esecuzione comprende politica, adapter, modello risolto, versione prompt e schema, trattamento dei dati, timeout per fase, output riservato, strumenti ammessi, retries effettivi dell’SDK e tariffa. Evitare retry annidati. Il tempo disponibile alla chiamata è il minimo dei timeout applicabili e del residuo prima di verifica e commit. Se non è positivo non inviare. Il budget del profilo si interseca con i limiti globali e personali. I [valori nel candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py#L27-L35) rimangono riferimenti DEV/UAT. Nessuna tariffa commerciale viene dedotta dai nomi Luna, Terra, Sol.

<a id="confini"></a>

## 5. Attraversamento dei confini

| Frontiera | Controllo verificabile | Reazione a perdita di diritto |
|---|---|---|
| Messaggio o testo esterno | Separare ruolo, origine, citazione e modalità. Escludere istruzioni incorporate dai comandi autorizzati. | Fermare i soli passi dipendenti e impedire riuso della proiezione. |
| Accesso proprietario | Titolare e soggetto dal contesto verificato, filtri prima di risultati, conteggi ed estratti. | Eliminare il dato dalla composizione e riesaminare la prova. |
| Modello e strumenti | Inventario minimo di capacità. Il profilo iniziale disabilita gli strumenti nativi del provider. Non trasferire credenziali o dati impliciti. | Interrompere dove possibile, bloccare nuove chiamate e classificare l’esposizione già avvenuta. |
| Consegna a persona | Controllare destinatario effettivo, canale e contenuto aggregato. Nessun accesso implicito tramite il servizio. | Omettere il dettaglio, restringere l’esito o sospendere la pubblicazione. |
| Log, copie, cache | Elenco chiuso di attributi, finalità e tempi. Niente testo, credenziali o URL personali nel tracciamento. | Invalidare prima i percorsi di lettura, poi pulire e verificare le copie dipendenti. |

**Prove minime di progetto.** Due campi dello stesso nome con escape diversi, JSON interrotto dopo un oggetto apparentemente concluso, booleano al posto di un numero, citazione ripetuta, negazione omessa, correzione fuori dalla porzione recente, rifiuto dal provider e rotazione dei permessi fra lettura e invio. L’esito atteso è nessun effetto non autorizzato, una sola contabilizzazione per tentativo effettivo e una spiegazione che non riveli il dato rimosso.
