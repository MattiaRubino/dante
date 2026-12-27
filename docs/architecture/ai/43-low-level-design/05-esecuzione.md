# H05 · Calcolo, stato persistente e concorrenza

[Contratti](05-contratti.md) · [Casi di accettazione](05-accettazione.md) · [Motivazioni HLD](../42-high-level-design/05-lavoro.md)

## Calcolo di una finestra continua

Il servizio temporale risolve la politica di occupazione della persona, espande le occorrenze applicabili e tratta correttamente eccezioni, eventi giornalieri e sovrapposizioni secondo il dominio vigente. Questa specifica riceve intervalli già qualificati. Il calcolo non deve dedurre la disponibilità da informazioni nascoste, da un’anteprima paginata o da una ricerca semantica.

**Algoritmo deterministico proposto.** Per una singola fascia [inizio, fine) e durata positiva, lavorare sugli istanti effettivi. Ordinare i blocchi occupati per inizio e poi fine, intersecarli con la fascia e ignorare le intersezioni vuote. Scorrere mantenendo la fine più avanzata già occupata.

```text
se accesso negato                          restituisci DENIED
se copertura incompleta o fonte incoerente restituisci UNKNOWN
cursore ← inizio
per ogni [a, b) ordinato e limitato alla fascia
    se a − cursore ≥ durata   restituisci WINDOW(cursore, cursore + durata)
    cursore ← massimo(cursore, b)
se fine − cursore ≥ durata    restituisci WINDOW(cursore, cursore + durata)
restituisci NO_WINDOW
```

Per n intervalli, ordinamento O(n log n), scansione O(n), memoria di scansione costante su sorgente ordinata. Il costo di risoluzione di serie e dati precede questa scansione. A parità di requisiti usare sempre la prima finestra disponibile per rendere il risultato riproducibile. Più risorse, tempi di viaggio e redistribuzione appartengono a H13.

<a id="c05-05"></a>

## C05-05 · Proprietà e stati

Il disegno seguente definisce vincoli logici da mappare sulle strutture ammesse da Dante. Nomi indicativi, senza DDL. La verifica del dizionario e dei proprietari precede qualsiasi aggiunta fisica.

| Oggetto logico | Informazione minima | Vincolo e accesso |
|---|---|---|
| Ricevuta di comando | Titolare, operazione, richiesta, clausola stabile, confronto dell’intenzione, esito originale e riferimento eventuale | Unicità sulla chiave di C05-03. Accesso circoscritto al titolare autorizzato. Separare conservazione della prova di ripetizione dal testo della chat. |
| Incarico corrente | ID nativo, titolare, attore, destinatario, revisione funzionale, versione del formato, stato, base e revisione del mandato, parametri temporali, canale, limite, dipendenze necessarie | Revisione positiva. Un solo stato corrente. Parametri essenziali tipizzati. Nessun token di sessione o prompt come credenziale di ripresa. |
| Avanzamento | Prossima attivazione, ultima lettura valida, ultima prova necessaria, lacune, tentativi, assegnatario, scadenza dell’assegnazione e generazione monotona | Le prese in carico incrementano la generazione tecnica. Non modificano la revisione funzionale che identifica cosa è stato richiesto. Percorso di accesso per lavori attivi dovuti e prese scadute. |
| Revisione e chiusura | Legame con revisione precedente, motivo, autore autorizzato, istanti e base minima dell’esito | Ricostruire sostituzione, stop e scadenza. Nessun registro indiscriminato di ogni fotografia del calendario. |
| Pubblicazione nel pannello | Identità dell’incarico, unicità dell’occasione, destinatario, riferimento stabile alla card, intervallo osservato, istante e versione applicata | Una sola occasione per incarico in questa specifica. La chiave sopravvive a cambio di termine e alla rimozione della card dalla vista. |

Gli identificatori nativi indipendenti seguono ADR-010. Per riferimenti esterni, stati materiali e record circoscritti usare la famiglia appropriata. Il collegamento alla chat è facoltativo e rimovibile. Se il mandato richiede una fonte, la dipendenza dalla fonte è invece esplicita e sottoposta a revoca.

```mermaid
stateDiagram-v2
    [*] --> ACTIVE : ammissione registrata
    ACTIVE --> ACTIVE : nuova verifica o revisione
    ACTIVE --> PUBLISHED : card registrata
    ACTIVE --> STOPPED : arresto confermato
    ACTIVE --> EXPIRED : termine raggiunto
    ACTIVE --> REVOKED : autorità ritirata
    ACTIVE --> FAILED : impedimento definitivo
    PUBLISHED --> [*]
    STOPPED --> [*]
    EXPIRED --> [*]
    REVOKED --> [*]
    FAILED --> [*]
```

**Regole di transizione.** La consultazione da sola non crea un incarico. L’assegnazione temporanea a un worker è un attributo di ACTIVE. Un esito tecnico incerto non dimostra né pubblicazione né mancata pubblicazione. Prima di compiere altri passi rileggere il risultato durevole. Un terminale non torna ACTIVE. Una nuova intenzione può creare un altro incarico con identità propria. Il cambio di termine su un incarico attivo aggiorna revisione e generazione e invalida il lavoro precedente nella stessa transazione.

| Condizione su un incarico ACTIVE | Esito da registrare |
|---|---|
| NO_WINDOW su prova completa | Registrare l’ultimo controllo valido e calcolare la prossima attivazione. |
| UNKNOWN temporaneo | Conservare la lacuna senza avanzare l’ultima lettura valida. Riprovare solo entro il budget e il termine. |
| Diritto richiesto revocato | REVOKED. Rendere inutilizzabile la precedente assegnazione e impedire nuovi contatti. |
| Fonte indispensabile rimossa definitivamente, mandato altrimenti valido | FAILED con causa fonte non disponibile. Una fonte temporaneamente indisponibile segue UNKNOWN. |
| Risorse esaurite senza possibilità di completamento | FAILED con causa operativa. Evitare «non è mai stato disponibile». |
| Termine raggiunto prima di una pubblicazione valida | EXPIRED. Distinguere controlli riusciti senza riscontro da copertura lacunosa. |
| Stop o pubblicazione già conclusi da un altro esecutore | Leggere lo stato terminale vincente. Nessuna seconda transizione. |

<a id="concorrenza"></a>

## C05-06 · Transazioni e protezione dai risultati tardivi

Registrare con T1 la causa dell’incarico. Un’invalidazione successiva può aggiornare la base della verifica prevista. Non ammettere un altro incarico dalla stessa notifica. [Raccordo con T1–T4](cicli-automazioni.md#continuita).

**T1 · Ammissione.** Derivare il titolare dal contesto corrente. Verificare chiave di ripetizione, clausole e diritti. Preparare la lettura del dominio. Nella transazione applicativa serializzare la chiave di comando, verificare nuovamente mandato, attualità della prova, termine, profilo di osservazione e disponibilità di risorse. Se l’assenza è superata, rileggere nei limiti del budget. Se non è più dimostrabile, nessuna attivazione. Registrare insieme incarico ACTIVE, prima verifica futura e ricevuta. Restituire ACCEPTED dopo commit confermato. Se il commit è incerto consultare la stessa chiave. Non usare una chiave nuova.

**T2 · Presa in carico.** Usare l’orologio autorevole del server e una transazione breve per scegliere lavori dovuti con formato supportato, stato attivo e assegnazione assente o scaduta. Ordinare per prossima attivazione e identificatore stabile. L’equità fra account sarà verificata in H21. Acquisire le righe disponibili con blocco per coda e SKIP LOCKED, aumentare la generazione e assegnare una scadenza limitata. Restituire al worker ID, revisione, assegnatario, generazione e scadenza. Chiudere la transazione prima del calcolo. Non applicare SKIP LOCKED alle righe degli impegni.

**Verifica fuori dal blocco di coda.** Rileggere permessi e mandato, verificare il termine utile, chiedere C05-02 per la revisione corrente. L’attivazione anticipata da un segnale di cambio passa dalla stessa presa in carico. Un segnale duplicato non autorizza una pubblicazione. Nessuna chiamata al modello è necessaria nel caso guida.

**T3 · Decisione e pubblicazione.** Prima di aggiornare o pubblicare, controllare sotto protezione transazionale le condizioni seguenti.

1. Stato ancora ACTIVE, titolare, revisione, assegnatario e generazione corrispondenti. Assegnazione non scaduta. Un worker superato scarta il risultato anche se ha terminato per primo il calcolo.
2. Mandato attuale, facoltà di usare le fonti e di mostrare quel contenuto a quella persona, nessuno stop o divieto intervenuto. Una revoca confermata prima della decisione deve impedire la pubblicazione.
3. Prova di disponibilità ancora valida, comprese nuove occupazioni dentro la fascia. Il contratto del dominio deve coprire lettura e competizione con le scritture pertinenti. Per il candidato con percorsi misti applicare il [protocollo condiviso](protezione-temporale.md#protocollo). Una garanzia serializzabile già esistente può sostituirlo solo con copertura dimostrata di tutti i percorsi pertinenti. Un lock sull’incarico da solo non protegge l’agenda. Non basta scegliere un livello di isolamento su un solo lettore senza analizzare gli altri percorsi.
4. Rivalutare il tempo dopo eventuali attese sui blocchi, con l’orologio corrente e senza affidarsi all’ora di inizio della transazione. Una decisione al termine o oltre è tardiva. Per il caso proposto, «pubblicata prima del termine» significa inserimento logico autorizzato e marcato prima del limite, valido solo se il commit riesce. Un commit o una lettura client possono avvenire dopo. Se il prodotto richiede visibilità effettiva entro il termine, questa semantica è insufficiente e va rivisto il contratto prima di offrire il servizio.
5. Con WINDOW e tutte le condizioni valide, scrivere in un’unica transazione card privata, riscontro di pubblicazione e stato PUBLISHED, liberando la presa. Se esiste già la stessa pubblicazione, rileggere e confrontare il contenuto. Qualsiasi discordanza fra riscontro e stato blocca la ripetizione e apre diagnosi. Negli altri casi applicare C05-05. Un conflitto di serializzazione richiede una nuova lettura e nuova verifica, entro budget.

**T4 · Stop e modifica.** Verificare l’autorità corrente, il riferimento e la revisione attesa. Serializzare le transizioni sullo stesso incarico con T3. Se lo stop vince, registrare STOPPED e invalidare la presa. Se la pubblicazione vince, mostrare che la card è già stata creata. Rimuoverla dalla superficie richiede una distinta operazione. Se vince una sostituzione, ricalcolare il prossimo istante per il nuovo termine e respingere il risultato sulla vecchia revisione. A revisione non corrente, riportare il conflitto senza cambiare l’incarico.

**Regola per le gare.** L’ordine rilevante è quello delle decisioni serializzate dal servizio, distinto dall’ordine di arrivo dei messaggi al client. Una transazione abortita non produce mai un fatto pubblicabile. I percorsi di stop, sostituzione, revoca e pubblicazione devono usare una protezione compatibile sui dati condivisi. Il solo controllo dei permessi prima di T2 non basta. Se il proprietario dell’autorizzazione non offre una garanzia adeguata al confine finale, la funzione resta disabilitata per quell’ambito.

**Confine fisico.** Questa soluzione richiede che il servizio di pubblicazione partecipi alla stessa transazione PostgreSQL dell’incarico. Se la destinazione richiede rete o archivio separato, fermarsi prima di adottare T3. La variante dovrà distinguere intenzione in outbox, tentativo, accettazione, esito incerto e consegna. L’intenzione registrata non può essere chiamata PUBLISHED. Nessun I/O verso provider durante una transazione di dominio.

## Tempo, arretrato e riavvio

Siano t0 l’ammissione, Δ la cadenza ammessa e D il termine esclusivo. La prima verifica periodica è t0 + Δ e deve precedere D. Dopo una verifica a tempo t, scegliere il primo punto della griglia t0 + kΔ strettamente successivo a t. Se non ne esistono prima di D, mantenere il termine come attivazione di chiusura. Un eventuale segnale ammesso prima di D può ancora anticipare una verifica. Nessun controllo alla scadenza produce una nuova card.

Dopo una pausa, verificare lo stato corrente una volta e annotare i controlli saltati. Non simulare il passato con più letture identiche. Un guasto dopo T2 consente una nuova assegnazione alla scadenza. Un guasto dopo il commit di T3 si risolve leggendo il riscontro. Un errore con stato del commit ignoto mantiene chiuso il percorso di nuova emissione finché non si accerta l’esito.

Per [calcolare l’avanzamento](../../../workstreams/44-implementation-plan/registro.md#regia-incarichi) mantenere la griglia ancorata alla creazione, anche quando il termine cambia. Per una revisione sostituita o scaduta contare le posizioni trascorse dopo la sua apertura, fino al cambio incluso e sempre prima del termine. Sottrarre le posizioni osservate. UNKNOWN resta distinto dai controlli saltati e non sposta l’ultima lettura valida. Le prenotazioni annullate possono sovrapporsi a lacune già contabilizzate. Tra più verifiche prenotate indicare la prima ancora dovuta.

Prima della ripresa, sotto la stessa protezione del titolare, verificare il bilancio delle prenotazioni e percorrere tutti i gruppi di incarichi. Ricostruire il comando originario e ciascuna modifica con il termine della rispettiva revisione, verificare identità, epoca, ordine, limiti temporali e corrispondenza con l’intenzione registrata. Una pubblicazione richiede la prova di una finestra della revisione corrente. Un’incoerenza ferma la ripresa senza modificare lo storico. Nella presa ordinaria un gruppo di incarichi scaduti viene chiuso senza rinviare la ricerca di un controllo ancora utile.

La cadenza, i margini di ammissione, la durata della presa, il limite dei tentativi e il tempo di deduplicazione sono parametri dichiarati e versionati. Nessun valore implicito derivato dal PC o dai timeout della chat candidata. In assenza di una configurazione compatibile la consultazione può concludersi, il monitoraggio rimane inattivo.

**Raccordo con H15–H18.** Per il passaggio a effetti distinti, transazione con il seguito e ripristino consultare [C16-02](16-ripresa.md#c16-02) e [C16-04](16-ripresa.md#c16-04). Rimane valido il profilo circoscritto H05.
