# H19 · Dati, proprietari e migrazioni

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#costo-cambiamento) · [Contratti](../43-low-level-design/19-persistenza.md) · [Fonti](19-22-evidenze.md#h19) · [Scenari](../43-low-level-design/19-22-accettazione.md#ac19) · [Revisione](../43-low-level-design/19-22-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** La decisione del 41 è un monolite modulare sul server con PostgreSQL 18 come autorità canonica. Il lavoro ora è identificare quale servizio può cambiare ciascun dato, dentro quale transazione e cosa può ancora essere ricostruito dopo una rettifica. Proposta iniziale di una sola base canonica, con responsabilità separate. Nessun nuovo motore richiesto.

<a id="caso"></a>

## Cosa deve sopravvivere quando la conversazione sparisce

Nel [caso di sabato](../43-low-level-design/15-18-revisione.md#percorso), l’azione e1 riguarda l'occorrenza oc16 della lezione. L’avviso e2 può seguire in differita. Ora la persona elimina la chat dopo il commit di e1. Il server riparte con e2 ancora dovuto. Quattro domande hanno risposte indipendenti.

| Domanda | Proprietario e prova | Effetto della cancellazione |
|---|---|---|
| A che ora si tiene ora la lezione? | Temporal e stato corrente della collocazione. | La modifica adottata sopravvive. Una correzione successiva prevale per la vista attuale. |
| Era stato chiesto un avviso separato? | Servizio incarichi, mandato autonomo ammesso e stato della pubblicazione. | Se la promessa è autonoma, resta elencata e arrestabile. Se manca una dipendenza essenziale, sospendere quel passo. |
| Possiamo dedurre che preferisce studiare tardi? | Memoria e apprendimento con prove indipendenti, scelta libera e circostanze. | Sospendere la deduzione basata solo sulla chat. L’orario spostato rimane un dato operativo, insufficiente a fondare quella preferenza. |
| Quanto è stato consumato? | Tentativo e ricevuta di risorse. | La cancellazione del testo non trasforma in gratuita una richiesta spedita. Preservare la minima prova autorizzata per il periodo pertinente. |

Il [candidato Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_203_home_chat.py#L39-L77) lega il turno alla conversazione e il [tentativo](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_204_chat_attempts.py#L20-L50) al turno. Questo va bene per comprenderne lo storico. Un nuovo incarico durevole può avere origine nella chat, nell'interfaccia del calendario o in una regola. Fargli dipendere la vita dalla chiave della chat renderebbe ambigua la cancellazione. Separare il collegamento facoltativo di provenienza dal collegamento obbligatorio alla facoltà che lo sostiene.

## Dove collocare la responsabilità

| Famiglia | Autorità della scrittura | Chi la usa e come |
|---|---|---|
| Identità, accesso e contesto applicativo | Access/Auth per account e sessione. Risoluzione del contesto applicativo per la persona di riferimento. | H20 ricava ogni volta l’ambito ammesso. La chiave account da sola non identifica tutti gli oggetti di quella persona. |
| Conversazioni, rami e viste mostrate | Chat per testo e struttura. Il servizio che produce la proposta conserva il vincolo fra versione e scelta. | H06–08 conservano riferimenti alla base selezionata. Una ricostruzione dell'interfaccia non genera una nuova approvazione. |
| Attività, serie, piano operativo, registrazioni | Servizi di dominio, procedure e versioni native. [Piano e stato attuale](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/database/mappings/plan_work.py#L22-L153). | L’assistente propone. Per applicare richiama il proprietario. Programma di studio, piano Temporal e lavoro di esecuzione restano concetti diversi. |
| Fonti e connessioni | Connettore per stato di acquisizione e identità esterna. Il produttore rimane fonte dei campi che governa. | H10 conosce copertura e freschezza. Una replica completa al tempo t non impegna il calendario del fornitore al tempo t+1. |
| Ipotesi, regole, evidenze e controllo del riuso | Memoria per famiglia, con regole esplicite distinte dalle inferenze. | H11 legge le sole informazioni applicabili. H09 governa sospensioni e ritorno alle prove. L’indice serve a trovare candidati. |
| Mandato, lavoro, tentativo, uscita | Servizi applicativi di autorità ed esecuzione. Il destinatario attesta il proprio esito. | H15–17 possono rileggere il risultato anche dopo la chiusura del turno. Il pannello possiede la pubblicazione, il canale ricevente la consegna che può provare. |
| Tariffe, riserve, costi e contatori | Responsabile delle risorse H22, coordinato con il proprietario del tentativo. | Il gateway produce misure e riferimenti. Nessun secondo conteggio del riepilogo chat. |

**Regola di integrazione.** Ogni servizio espone operazioni e letture tipizzate, con precondizioni e prova di esito. Un’applicazione può comporre più operazioni nella stessa unità PostgreSQL senza trasferire l’autorità sulle tabelle. L’operazione applicativa esterna decide commit e rollback. Operazioni che aprono una propria transazione richiedono un punto di composizione dedicato prima di promettere atomicità.

## Disponibilità condizionata e cambiamenti concorrenti

Bloccare l’evento che si vuole muovere non impedisce un nuovo impegno in un’altra riga. L’obiettivo è attestare la condizione **alla decisione**. Dante può legittimamente rappresentare sovrapposizioni, bozze, promemoria e attività che non bloccano tempo. Un divieto SQL globale di sovrapposizione cambierebbe il prodotto.

| Strategia | Quando la sceglierei | Limite determinante |
|---|---|---|
| Riga di controllo per insieme di occupazione, revisione e rilettura protetta | Prima opzione proposta per l’agenda interna personale dove manca una protezione comune già sufficiente. Costi di ragionamento e recupero contenuti. | Ogni scrittore pertinente deve partecipare. Possibile attesa anche fra due giorni lontani dello stesso insieme. |
| Segmenti di tempo ordinati | Solo dopo contesa osservata fra finestre indipendenti. | Gestire vecchio e nuovo intervallo, margini, fusi, serie e modifiche fuori finestra. Richiede un controllo superiore per cambiamenti globali. |
| Transazioni serializzabili sul perimetro completo | Alternativa per predicati articolati con tutte le operazioni concorrenti incluse e ripetizione sostenibile. | Una sola transazione isolata più fortemente non dimostra l’invariante con scrittori estranei al protocollo. |
| Vincolo di esclusione su risorsa esclusiva | Eventuale risorsa con esclusività come regola di dominio permanente. | Inadatto come regola per ogni agenda. |
| Lock applicativo per singolo evento o cache di disponibilità | Utili per ridurre lavoro ridondante e collisioni sul bersaglio. | Insufficienti per garantire assenza di altri impegni. |

Il [contratto C19-04](../43-low-level-design/19-persistenza.md#c19-04) precisa il punto di serializzazione. La scelta iniziale resta subordinata all’inventario degli scrittori. Privilegiare un controllo a grana più larga, comprensibile e verificabile, prima di ottimizzare per finestre.

## Ricerca, proiezioni e costo del cambiamento

La lettura puntuale per ID, il calcolo di disponibilità e l’inventario completo usano viste controllate dai proprietari. Il richiamo approssimato di ricordi può combinare lessico e vettori entro il perimetro ammesso. La domanda «è l’unico?» richiede copertura esplicita. Un insieme dei migliori risultati, per quanto ben ordinato, non dà quella prova.

All’inizio userei indici PostgreSQL mirati e proiezioni ricostruibili. Per semantica vettoriale prima un confronto esatto sul sottoinsieme ammesso se sostenibile. [pgvector e scansioni iterative](19-22-evidenze.md#h19) restano condizionati all’utilità misurata. Una versione nuova degli embedding costruisce un indice affiancato. Le distanze di spazi diversi non formano un ordinamento comune. Cambiare l’indice resta reversibile se sono conservati fonte, trasformazione e diritto di rigenerare. Una fonte ritirata resta esclusa anche se il vecchio indice è ancora integro.

**Scelte da evitare ora.** Database per singolo modulo, partizionamento preventivo, registro universale degli eventi, replica di lettura usata come arbitro dei permessi e duplicazione sistematica del contenuto in ogni coda. La migrazione ad altra tecnologia richiederebbe dimostrare integrità referenziale, ricostruzione, revoca e passo atomico anche durante il passaggio. Per oggi i benefici non compensano l’introduzione di una seconda autorità.

**Passaggio di versione.** La [verifica locale](../43-low-level-design/19-persistenza.md#c19-09) richiede due prove indipendenti. Il vecchio esecutore deve aver cessato il lavoro e gli indici devono essere utilizzabili. Un processo disconnesso o un aggiornamento arrivato alla revisione prevista non bastano.

**Prima della consegna.** [C19-01–09](../43-low-level-design/19-persistenza.md) definiscono chiavi, consistenza, recupero e migrazione. Occorrono riconciliazione con il Dictionary del ramo di consegna, inventario completo delle scritture, tempi per famiglia e verifica PostgreSQL nel processo previsto da Dante. Nessun DDL proposto qui è già installato.
