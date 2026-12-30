# 43 · Causalità, limiti e arresto fra automazioni

[42 · Decisione](../42-high-level-design/cicli-automazioni.md) · [Casi V31–V50](raccordi-casi.md#cicli) · [44 · Ordine di lavoro](../../../workstreams/44-implementation-plan/cicli-automazioni.md)

**Specifica normativa trasversale.** Specializza C05, C06, C14–C17 e C19–C26. I nomi logici indicano dati e vincoli da garantire. Nel candidato riusare prima le chiavi e le transazioni equivalenti. Non introdurre una seconda macchina a stati per incarichi, uscite o fatture.

<a id="classi"></a>

## 1. Classificare prima di attivare

Il chiamante autenticato e il proprietario dell’operazione determinano la classe. Il modello, i dati importati, un header di correlazione e il client non possono selezionarla. Il consumatore ricarica il riferimento dal registro del produttore nel perimetro ammesso. Se manca la prova, non ricostruire un evento indipendente dal payload.

| Classe logica | Prova minima | Trattamento |
|---|---|---|
| `USER_COMMAND` | Intenzione nuova ammessa dal servizio, ambito e chiave C19, revisione e vincoli materiali | Una sola radice per comando logico. Ripetizione uguale rilegge la ricevuta, riuso difforme è conflitto. |
| `SCHEDULE_OCCURRENCE` | Mandato indipendente valido, serie e identità nativa dell’occorrenza dovuta, regola temporale applicata | Una radice per occorrenza. Versione della serie e fuso sono precondizioni, non moltiplicatori della stessa occorrenza. |
| `EXTERNAL_CHANGE` | Sorgente abilitata, ambito verificato, cambiamento canonico distinto e attribuzione positiva di indipendenza | Una radice per mutamento indipendente ammesso. Senza questa capacità il connettore resta utilizzabile per la lettura autorizzata. |
| `DERIVED` | Evento persistito dal produttore, effetto o nodo di origine verificabile | Eredita radice, causa immediata e limiti. Per aprire un nuovo nodo applicare il [punto 3](#ammissione). |
| `CONTINUATION` | Riferimento a un passo previsto dal contratto ammesso, vincoli e indice di avanzamento | Riprende la stessa operazione. Controllare unicità, versione, tentativi e termine del passo. Nessuna nuova regola per questa via. |
| `CONTROL` | Autorità distinta per revoca, stop, riscontro, ritiro o recupero | Solo l’operazione di controllo ammessa. Nessun avvio automatico a valle. |
| `UNKNOWN` | Provenienza incompleta, mista non separabile, versione ignota o storia ambigua | Aggiornare solo fatti provati secondo C17. Nessun nuovo nodo. Riconciliare separatamente se autorizzato. |

Le classi sono interne al servizio. Conferma e correzione della stessa iniziativa si collegano all’operazione originaria. Una conferma vincola le conseguenze ammesse e non rende indipendente il produttore precedente. Se cambia la sostanza, invalidare la proposta e applicare C15. Vietato convertire la risposta alla conferma in una nuova serie di eventi utente. Un comando indipendente esplicito può riferirsi allo stesso oggetto.

<a id="dati"></a>

## 2. Contratto dei dati e chiavi minime

`scope` indica il perimetro verificato del proprietario, compresi gli eventuali vincoli di delega. Per tutte le chiavi sotto è parte dell’identità e delle FK. Tipi nativi, riferimenti delimitati e migrazioni seguono [C19](19-persistenza.md#c19-02). Un identificatore tecnico di consegna è valido solo nel suo canale. Non usare un ID di trace come chiave di lavoro.

| Proiezione logica | Minimo persistente | Invariante verificabile |
|---|---|---|
| Causa | `event_id, root_event_id, causation_id, origin_kind, producer_ref, source_fact_ref, schema_version` | Identità evento univoca. Per una radice `root_event_id = event_id` e `causation_id` nullo. Per ogni derivato genitore esistente, stessa radice, stesso ambito, nessuna riscrittura del genitore. |
| Ingresso | Chiave canonica di comando, occorrenza o fatto esterno secondo la famiglia, versione di confronto e riferimento alla radice | Unicità dell’ingresso canonico anche se arrivano due buste diverse. Usare vincoli distinti per famiglia con componenti obbligatorie valorizzate. |
| Attivazione | `node_id, root_event_id, parent_node_id, trigger_event_id, rule_id, rule_version, policy_version, depth, consequence_ref, deadline` | Un solo padre di esecuzione. La prima regola ha profondità 1. Il padre di un figlio è il produttore automatico comprovato più vicino. La catena di cause può includere più fatti intermedi. |
| Ricevuta di decisione | Evento canonico, destinatario stabile, effetto richiesto normalizzato, esito, motivo, riferimento al nodo se ammesso | Un solo esito definitivo per la stessa proposta. Per una richiesta in corso o un commit dubbio cercare l’esito originale. |
| Conseguenza | Chiave funzionale proprietaria, radice, nodo vincente, uscita e tentativi C16 | Vincolo aggiuntivo su radice e conseguenza canonica condiviso dai rami. Restano validi i vincoli nativi più ampi, anche fra radici. |
| Limiti | Radice, profilo fissato, termine assoluto, contatori, riserve e riferimento al registro C22, revisione | Una sola autorità di aggiornamento per ambito e radice. Il numero di figli è imputato al padre. Usare la radice come padre sintetico iniziale. |
| Rientro esterno | Connessione e generazione, raccolta, operazione, effetto, risorsa e versione autorevole quando disponibili | Un riscontro esatto riconduce all’effetto originale. Un indice sulla risorsa da solo serve solo alla ricerca dei candidati. |

La chiave di conseguenza appartiene al dominio. Per H05 è l’unica pubblicazione ammessa per l’incarico, per un piano è la specifica modifica normalizzata con oggetto, portata, destinazione e precondizioni materiali. Includere il destinatario quando cambia il risultato. Escludere percorso, versione del worker, tentativo e tempo di consegna. Per un calcolo senza scritture identificare lo scopo e la base materiale. Lo stesso identificatore con significato diverso produce conflitto. Un hash può accelerare la ricerca, la decisione richiede confronto canonico versionato. Una revisione irrilevante non genera novità.

L’inserimento dei fatti è immutabile e ordinato per dipendenza. Il produttore può riferirsi soltanto a un padre già registrato e verificato. Su importazione controllare anche riferimenti mancanti, cicli e profondità incoerente. Per la verifica degli antenati seguire i nodi fino alla radice con limite pari alla profondità ammessa, insieme degli ID visitati e controllo del decremento unitario. Un indice, una cache o un elenco di antenati nel messaggio non sostituiscono la verifica. Nessun attraversamento libero di un grafo di dati personali.

### Esempio di attraversamento dei registri

Riferimenti simbolici nella stessa area privata. Le righe descrivono fatti persistiti, non il payload accettato da un client. Nel profilo sintetico è consentito A→B. In produzione iniziale il percorso si fermerebbe prima di B.

| Evento | Radice | Causa immediata | Nodo produttore | Interpretazione |
|---|---|---|---|---|
| R1 | R1 | assente | nessuno | Comando indipendente accettato. La regola iniziale A riceve il nodo N1 a profondità 1. |
| E1 | R1 | R1 | N1 | Effetto registrato con uscita. Una prima consegna propone B e ottiene N2 con padre N1 e profondità 2. |
| E2 | R1 | E1 | N2 | B produce un secondo cambiamento distinto. Un tentativo di riattivare A dal nuovo fatto incontra N1 fra gli antenati. |
| R2 | R2 | assente | nessuno | La persona cambia autonomamente lo stesso oggetto. La nuova intenzione verificata ha limiti propri e condivide i controlli globali. |

Una consegna successiva di E1 con ID di trasporto diverso resta E1. Un’eco esatta di E1 dopo R2 si collega all’effetto originale, senza ripresentare B né riportare l’oggetto alla versione di E1. Un insieme di riferimenti privo della relazione E2→E1 non è sufficiente per eseguire un figlio di E2.

<a id="ammissione"></a>

## 3. Regole, configurazione e decisione

Il profilo dichiara gli ingressi indipendenti ammessi, le regole stabili, i tipi di effetto, gli archi `(produttore, tipo di fatto, destinatario)`, i vincoli di ambito, le conseguenze, le versioni leggibili e i massimi finiti. Ogni alias di una regola deve risolvere la stessa identità stabile. Un cambio di nome non la rende un’altra regola. Gli eventi di controllo sono esclusi a monte.

**Prima della pubblicazione.** Espandere soltanto enumerazioni finite. Rifiutare destinatari ignoti, identità ambigue, archi riflessivi e componenti fortemente connesse con più di un vertice, incluse connessioni fra moduli. È sufficiente anche un ordinamento topologico completo dopo il controllo delle identità. Validare l’insieme effettivo, comprese le estensioni locali. Pubblicare la revisione intera o mantenere quella valida precedente. Una revoca ha effetto indipendente dalla riuscita della nuova configurazione. Il controllo statico non copre servizi esterni e lavori già avviati.

Nel [profilo locale](../../../workstreams/44-implementation-plan/produttori.md#conteggi), `RuleBook` risolve entrambi gli estremi degli archi e gli ingressi prima della verifica del grafo. Pubblica in memoria solo revisioni crescenti validate integralmente. L’autorità corrente è esterna al profilo. La regola installata per le notifiche private resta `watch` v1 senza archi opzionali. Per una pubblicazione, il comando iniziale identifica la radice, l’incarico il produttore e la scheda il fatto. Rileggerli insieme alla verifica nativa, alla catena di revisioni e ai permessi di esposizione. La decisione interna non crea permessi di esecuzione. Soltanto la prova isolata usa un destinatario sintetico e una casella PostgreSQL dedicata.

**Durante l’esecuzione.** La revisione fissata all’ammissione e quella corrente devono entrambe consentire il passaggio. Per i limiti applicare il vincolo più restrittivo senza azzerare il consumo. Se non sono confrontabili, sospendere l’espansione. Una revisione più permissiva non riapre decisioni chiuse.

```text
decidi(proposta, contesto verificato)
  verifica ambito, accesso alla ricevuta, formato e significato canonico
  se decisione definitiva esistente -> restituisci il riferimento consentito
  se provenienza non dimostrata -> CAUSE_UNPROVEN
  se controllo o continuazione -> instrada solo al contratto proprietario
  ricostruisci radice, nodo produttore e antenati
  se catena incompleta o incompatibile -> HISTORY_UNSAFE
  se regola destinataria fra gli antenati -> RULE_REENTRY
  se ingresso o arco non ammesso nelle due revisioni -> EDGE_DENIED
  se mandato, generazione o condizioni non validi -> AUTHORITY_CHANGED
  se termine raggiunto -> DEADLINE
  se conseguenza equivalente già impegnata -> riferisci il vincitore, senza nuovo nodo
  se isolamento attivo -> SOURCE_PAUSED
  se un massimo sarebbe superato -> LIMIT con dimensione
  registra ammissione, riserve, nodo e lavoro nella stessa unità atomica
```

Il controllo iniziale può scartare proposte prive di autorità senza restituire dettagli. Le verifiche decisive avvengono sotto protezione come al punto 5. I codici sono diagnostici interni. Un conflitto di formato, una contesa temporanea o un commit ignoto non valgono come rifiuto definitivo. Ripetere solo se previsto da C19, sempre con la stessa chiave. Una ricevuta positiva non autorizza da sola un’esecuzione successiva.

**Convergenza.** A genera B e C. B e C mirano allo stesso risultato D. Se davvero equivalente, il primo commit ottiene la conseguenza e il secondo si collega al riferimento consentito senza rieseguire. Se D richiede entrambi come prerequisiti, dichiarare prima il coordinatore e i passi dello stesso incarico, attendere entrambi e concludere secondo quel contratto. Nessuna scelta arbitraria del genitore più conveniente. Un’unione di più radici può informare una lettura, ma non aprire una nuova automazione. Il lavoro già autorizzato può consultare quella lettura nel proprio perimetro.

<a id="limiti"></a>

## 4. Contabilità e terminazione

| Dimensione | Momento di imputazione | Condizione di arresto |
|---|---|---|
| Profondità | `depth(parent) + 1` per regola entrante, radice a zero | Oltre `max_depth`, anche con ID nuovi |
| Figli e nodi | Una volta al commit del nodo, per padre e per radice | Superamento di `max_children` oppure `max_nodes`. Nessuna restituzione dei posti usati per errore, annullamento o completamento. |
| Esame dei candidati | Enumerazione limitata per evento e radice, con cursore stabile e decisioni univoche | Oltre `max_candidates` fermare la scansione senza materializzare i restanti. Limitare anche dimensione delle pagine e lavoro per turno C21. |
| Effetti e inferenze | Prenotare le conseguenze e le chiamate previste prima di eseguirle | Superamento dei rispettivi massimi. Una richiesta al modello per «capire se ripartire» è già consumo. |
| Tentativi | Contare ogni nuova presa esecutiva o trasmissione secondo la rispettiva classe, compresi fallimenti e timeout | Esauriti i tentativi del passo o della radice, nessuna nuova uscita. I duplicati del trasporto senza esecuzione consumano capacità d’ingresso C21, non una seconda conseguenza. |
| Costo e token | Riserva collegata alla stessa esposizione C22 per tutti i limiti coinvolti | Stima superiore incompatibile, costo ignoto senza limite o riserva insufficiente. Mantenere impegnata la quota incerta. |
| Tempo | Termine esclusivo minimo fra catena, incarico, mandato, validità dell’effetto e politica corrente | A `now >= deadline` nessuna nuova decisione di effetto. Backoff, attesa in coda, rinnovo della presa e cambio di giorno non spostano il termine. |

Il profilo iniziale per l’espansione **fra regole** ha elenco vuoto e zero passaggi derivati. Una regola iniziale esplicitamente ammessa può lavorare a profondità 1 nei propri limiti. Senza massimi qualificati non abilitare l’espansione. Non derivare un tetto monetario da un esempio e non aggiungere retry automatici a una classe che non li ammette. Un incarico continuativo conserva la durata, il campionamento e il bilancio dichiarati dal suo contratto. La catena non genera un addebito aggiuntivo per lo stesso tentativo.

**Esempio sintetico di verifica.** In un profilo di prova, profondità 3, due figli per padre e quattro nodi totali. A occupa il primo posto, B e C il secondo e il terzo. B propone D e C propone E. Anche se entrambe le profondità sono 3, rimane un solo posto. Dopo il commit di D, E è esclusa per quantità. Se C propone lo stesso D equivalente, il riferimento è quello di D e il consumo resta quattro. Se D tenta A, il controllo degli antenati interviene anche con un budget più ampio. Sono valori per una prova deterministica.

**Perché termina.** Una radice non può produrre più nodi del tetto condiviso. Ogni nodo ha scansioni, passi e tentativi limitati e un termine esclusivo. Un ritardo non rigenera alcun limite. Ogni percorso ammesso si esaurisce a condizione che gli accessi abbiano timeout e che il recupero non riapra lavoro concluso. Questo ragionamento delimita gli effetti di una radice. Le raffiche esterne richiedono anche l’isolamento del punto 8.

**Applicazione del limite iniziale.** Anche la prima regola consuma un figlio del padre sintetico. Una radice che dichiara nodi già ammessi e zero figli iniziali non prova lo storico. Ai livelli successivi contare i figli del padre corrente, mantenendo i totali della radice. Il limite corrente può restringere quello fissato prima di impegnare capacità.

**Scansione interna dei monitoraggi.** Per una sequenza immutabile già autorizzata, il proprietario fornisce un lettore locale senza I/O e una posizione legata a incarico e revisione. Nel lock della radice controllare la quota prima di richiedere ogni elemento. Limitare anche le riconsegne per pagina. L’identità della causa decide il riuso della ricevuta. Avanzare la posizione solo dopo commit. Al limite degli esami chiudere senza acquisire il candidato seguente. [Contesa e ripresa](../../../workstreams/44-implementation-plan/registro.md#ripresa-quote).

<a id="transazioni"></a>

## 5. Confini transazionali e concorrenza PostgreSQL

**Produzione.** Per un effetto locale salvare mutazione, riferimento causale, prova ed eventuale voce di uscita nella transazione proprietaria [C16-04](16-ripresa.md#c16-04). Se un seguito obbligatorio non può essere registrato, annullare la mutazione locale indivisibile. Prima di accettare una promessa riservare la parte obbligatoria secondo C22. Un seguito facoltativo non sospende la validità dell’effetto già compiuto. Nessuna chiamata a modello, connettore o solver sotto lock.

**Consumo e ammissione di un figlio.**

1. Identificare canale autorizzato, evento canonico, versione e consumatore. Fermare richieste fuori perimetro prima di leggere ricevute private. Determinare preventivamente tutte le chiavi. Una voce che rappresenta più destinatari richiede posizioni durevoli per destinatario o un cursore che dimostri l’avanzamento senza perdite.
2. Seguire [C19-03/04](19-persistenza.md#c19-04). Prenotare la chiave di comando e della decisione. Bloccare autorità, lavoro e limiti in ordine deterministico comune. Includere la riga della radice tra i lavori e il padre dopo la radice, poi i limiti coinvolti in ordine stabile. Serializzare i fratelli sulla radice. Per chiavi ancora assenti usare vincolo univoco e inserimento controllato o la guardia proprietaria. Nessun lock su un risultato vuoto.
3. Se la decisione richiede protezione temporale stabilizzare appartenenza e insieme dopo i vincoli precedenti. Rileggere con il protocollo di isolamento di C19. Se emerge una chiave ulteriore, ripartire con l’insieme completo. Non acquisire a ritroso la radice dal gestore di una modifica. In quel caso pubblicare l’evento nella transazione locale e demandare l’ammissione al consumatore.
4. Rileggere ricevuta, mandato, assegnazione, profili, stato, antenati e contatori. Su proposta già decisa non reiterare neppure l’addebito di esame. Su formula nuova verificare con aritmetica controllata `richiesta <= massimo - impegnato` per ogni dimensione. Registrare esame e decisione insieme. Su rifiuto definitivo consumare il solo esame dovuto, nessuna nuova riserva di effetto. A scansione esaurita chiudere il cursore con motivo aggregato.
5. Sul percorso ammesso registrare insieme ricezione del consumatore, decisione, relazione padre–figlio, conseguenza, contatori, riserve e unico lavoro durevole per l’esecutore. Sul duplicato equivalente collegare il vincitore. Se il vincolo proprietario è conteso da un’altra radice, risolvere la collisione secondo C19-05 dopo rollback completo, senza presupporre equivalenza. Confermare la consegna al trasporto solo dopo commit provato.
6. La presa breve in coda usa C16-03. `SKIP LOCKED` riguarda solo lavori disponibili. Prima di un effetto ricontrollare versione, termine, facoltà, generazione, isolamento e prenotazione. Completare l’operazione locale con i suoi vincoli. Per I/O remoto durabilizzare il tentativo e la correlazione prima di uscire, chiudere la transazione, chiamare e poi registrare il fatto. Una revoca dopo l’invio può impedire il seguito, senza cancellare l’invio già avvenuto.

| Interruzione | Ripresa consentita |
|---|---|
| Prima del commit di ammissione | Nessun nuovo nodo visibile. Ripetere la stessa decisione solo su rollback accertato e nel limite originario. |
| Commit incerto | Consultare l’autorità di scrittura con la stessa chiave. Fino a esito certo nessuna seconda prenotazione o trasmissione. |
| Dopo commit, prima della conferma al trasporto | Rileggere ricevuta e lavoro esistenti. Il duplicato non incrementa contatori funzionali. |
| Dopo possibile accettazione remota | Stato incerto secondo C16–C17. Riconciliare la singola conseguenza. Non rilanciare il produttore. |
| Cambio di worker | La nuova presa conserva radice e consumi. Una prova valida del precedente può chiudere l’incertezza, senza restituirgli autorità. |

<a id="rientro"></a>

## 6. Echi di calendario, pagine miste e modifiche concorrenti

Usare [C17-03–06](17-connettori.md#c17-04). Registrare prima dell’uscita l’associazione fra operazione, generazione della connessione e conseguenza. Completare con prova del provider quando disponibile. Il segnale in ingresso aggiorna il bisogno di sincronizzazione. La decisione riguarda il singolo cambiamento letto dalla sorgente, anche se il webhook precede la risposta alla scrittura.

| Prova disponibile | Azione ammessa |
|---|---|
| Operazione correlata e versione risultante esatta dimostrata nella connessione corretta | Collegare all’evento canonico esistente. Se il produttore ha già emesso il fatto, il rientro è solo riscontro. Se il primo fatto certo è il rientro, produrre una sola volta il derivato con la causa originale. |
| Nuova versione autorevole, attribuzione indipendente dimostrata, profilo abilitato | Valutare il cambiamento autonomo una volta. Confrontare lo stato materiale e proteggere la revisione corrente. Un’eco vecchia non ripristina lo stato precedente. |
| Stesso testo, stessa ora, semplice ETag differente, stesso attore tecnico o segnale vicino all’invio | Indizi insufficienti da soli. Aggiornare le informazioni autorizzate senza dedurre il successo della scrittura né una nuova intenzione. |
| Segnale prima della ricevuta o effetto potenzialmente uscito senza riscontro | Conservare il riferimento incerto. Solo una prova successiva sufficiente può completare la classificazione, con chiave invariata, termine e autorità ancora validi. |
| Token scaduto, prima importazione, ricostruzione o cambio di connessione | Ricostruire la base. Nessuna nuova ondata di automazioni sullo storico. Vecchie prove restano legate alla generazione originaria. |

Su una pagina con eco, modifica indipendente e elemento incerto, trattare i tre fatti separatamente. Se sono fusi in una sola versione non scomponibile, applicare la regola prudente alla versione intera. Non confrontare lessicograficamente versioni opache. Avanzare il cursore solo con applicazione durevole o affidamento durevole dei fatti. Un segnale durante il recupero lascia un’altra verifica dovuta. L’assenza di correlazione dopo scadenza dello storico non prova indipendenza.

<a id="continuita"></a>

## 7. H05 e altri seguiti autorizzati

- **T1.** Una richiesta reale e `NO_WINDOW` su prova completa possono creare un solo incarico `ACTIVE` secondo [C05-06](05-esecuzione.md#concorrenza). Salvare il riferimento causale con l’incarico e la ricevuta. La regola di osservazione ha il proprio calendario di verifiche finito entro il termine concordato.
- **T2.** Un cambiamento della disponibilità può invalidare la lettura. Accorpare le invalidazioni sull’incarico esistente. Un segnale può anticipare la verifica passando per la stessa presa in carico. Tenere separata l’identità del segnale da quella dello slot e rispettare la [griglia prevista](operazioni.md#contatto). Nessun nuovo incarico, promessa di rilevamento continuo o moltiplicazione delle verifiche. La causa del cambiamento è evidenza della lettura, non il nuovo padre dell’incarico.
- **T3 e T4.** Verificare diritto, revisione, presa, copertura temporale e termine nel punto protetto. Decisione logica prima di D e commit riuscito per una sola card privata, ricevuta e `PUBLISHED`. Uno stop vincente, revoca o scadenza impedisce l’uscita. Nessun nuovo stato H05 per il blocco di un ramo estraneo. Una prova incompleta non vale `NO_WINDOW`.
- **Passi successivi.** Un contratto dichiara insieme finito di passi, predecessori, esito atteso, criteri di arresto e chiave per passo. Ogni avanzamento chiude un passo o consuma un tentativo consentito. Una reiterazione differita richiede un indice di progresso limitato, compatibile con il termine. Nessun passo può nominare una nuova regola come continuazione. Per e1 ed e2 preservare [C16-04](16-ripresa.md#c16-04), compreso il caso di esito parziale.
- **Memoria e attenzione.** Conservare la provenienza di proposta, fatto e risposta esplicita. Un indice ricostruito, il testo generato, un segnale di lettura e l’avviso di arresto non attestano una nuova preferenza. Applicare separatamente i limiti H14 anche se una nuova radice è valida.

<a id="esercizio"></a>

## 8. Arresto selettivo, ripristino e ritiro

**Portata.** Un arco vietato, un rientro o il limite di un padre fermano solo quel passaggio o i figli di quel padre. Il tetto totale esaurito ferma l’espansione della radice. I lavori ammessi proseguono soltanto nei limiti già riservati, con autorità attuale. Se scadono mandato o termine fermare anche le uscite interessate. Riconciliazione, revoca e ritiro seguono i propri limiti protetti. Nessun budget aggiuntivo per azioni di prodotto in loro nome.

**Raffiche fra radici.** Riutilizzare l’ammissione C21 per proprietario, regola e connessione, con limite anche aggregato. Il profilo fissa finestra, massimo di nuovi ingressi, concorrenza, durata di pausa e criterio di rientro. Senza profilo lasciare chiusa la relativa espansione. Al superamento sospendere nuovi avvii di quella sorgente e accorpare le invalidazioni. Conservare posizione e prova minima. La scadenza della pausa consente a un solo titolare di effettuare una rilettura senza effetti. Su base attuale verificata, autorità valida e carico rientrato, riaprire gradualmente per cambiamenti ancora utili. Su fallimento mantenere la pausa, con tentativi finiti ed escalation tecnica aggregata. Non riprodurre in massa i segnali trattenuti.

**Diagnosi.** Nel registro protetto mantenere classe, motivo, revisione, riferimenti minimi di radice e decisione, dimensione esaurita e istante. Nelle metriche usare solo categorie finite per esito, classe e motivo. Rilevare anche il rapporto fra avvii e cause indipendenti, i rientri incerti e il numero di sorgenti isolate. Nessun ID di utente, regola libera, calendario o evento nelle etichette, nessun testo personale nei log. Le tracce campionate possono mancare. Non determinano deduplicazione o mandato.

**Ripristino.** Dopo failover o migrazione verificare autorità esclusiva della generazione, compatibilità, cause, ricevute, progressi e saldi contro le prove conservate secondo [C24](24-recupero.md) e [riapertura](riapertura.md). Una copia precedente all’ultima uscita nota non può dimostrare disponibilità residua. Isolare i percorsi incerti fino a riconciliazione. Non impostare a zero i contatori mancanti e non ricalcolare una storia cancellata dai contenuti. Riaprire con lo stesso identificativo solo i lavori ancora autorizzati e dimostrabili.

**Durata.** Applicare [C19-08](19-persistenza.md#c19-08) e il ritiro per famiglia. Delimitare l’orizzonte di replay, ritorno esterno e ripristino. Conservare solo i riferimenti minimi ammessi per proteggere gli effetti ancora raggiungibili. Se il diritto di conservarli termina prima, chiudere il percorso interessato e impedire il replay della vecchia generazione. Alla cancellazione non lasciare copie narrative nella catena. Un evento troppo vecchio o privo di prova non torna a essere un ingresso nuovo.
