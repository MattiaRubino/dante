# H07 · Validazione, strumenti e presentazione del risultato

[Contratto](07-contratti.md) · [Regia](06-regia.md) · [Ricevute H05](05-contratti.md#c05-04) · [Accettazione](06-07-accettazione.md)

<a id="c07-05"></a>

## C07-05 · Adattatore e controlli in ordine

L’adattatore conosce modello, versione, modalità di generazione, schema e capacità ammesse. La regia conosce l’esito applicativo. L’adattatore non assegna il permesso di agire. La capacità strutturata è utilizzabile solo se la combinazione è qualificata per questo profilo. L’accettazione di una richiesta HTTP da parte di un provider non dimostra l’applicazione di tutti i vincoli.

| Passo | Cosa verificare | Se fallisce |
|---|---|---|
| 1 · Prima di uscire | Motivo del trattamento, destinatario tecnico ammesso, minimizzazione, accesso corrente, cancellazione, schema disponibile, tempo e costo residui. | Nessun invio. Percorso locale già ammesso, richiesta del dato o indisponibilità. |
| 2 · Ricezione | Identità di tentativo e revisione, stato terminale, eventuale rifiuto, troncamento, contenuto assente o misto, dimensione massima. | Separare Refusal, Incomplete, Cancelled, Unavailable e Invalid. Scartare frammenti e risposte per una revisione superata. |
| 3 · Decodifica | Una sola radice JSON, niente testo residuo tranne spazi ammessi, Unicode valido, limiti di byte e profondità, chiavi uniche anche dopo decodifica degli escape e negli oggetti annidati. | Rifiutare prima di trasformare in mappa che sovrascriva chiavi. Niente estrazione da Markdown o ricerca del primo blocco plausibile. |
| 4 · Forma | Versione e profilo richiesti, tipi esatti, chiavi chiuse, elementi richiesti, enumerazioni, limiti di elementi e lunghezza. | Nessuna coercizione, valori predefiniti inventati o sostituzione di campi sconosciuti. |
| 5 · Origine | Segmenti della vista corrente, quote univoci e coerenti, modo diretto o riportato, collegamento alla corretta fonte. | Sospendere la proposta priva di origine affidabile. Non cercare in altre chat per completare la frase. |
| 6 · Significato | Copertura di testo e connettivi, polarità, cardinalità, dipendenze, conflitti, ruoli e portata delle eccezioni. | Individuare la minima parte irrisolta. Applicare [C06-03](06-regia.md#c06-03) per stabilire se altro resta utilizzabile. |
| 7 · Dominio | Risoluzione del referente e delle unità, data, zona, durata, termine, finestra, regole di servizio e prerequisiti. | Rifiuto motivato o chiarimento mirato. Non arrotondare per entrare nel profilo. |
| 8 · Esecuzione | Controllare nuova revisione, diritti, mandato, attualità e identità dell’operazione al confine pertinente. | Nessuna mutazione su presupposti superati. Riconciliare le operazioni già affidate. |
| 9 · Uscita | Legare ogni affermazione a un risultato utilizzabile e autorizzare il destinatario al momento della presentazione. | Omettere il dettaglio non esponibile o trattenere la risposta. Conservare lo stato reale del lavoro. |

In profili numerici escludere NaN e infinito, booleani usati come interi, conversioni da stringa e valori fuori dai limiti del dominio. Nel profilo corrente i numeri appartengono agli estratti testuali e vengono risolti dall’applicazione. Un adattatore che riceve solo oggetti già convertiti deve dimostrare la politica di unicità del parser a monte o usare una forma che preservi il testo prima della conversione. In assenza di tale garanzia il percorso è escluso da questo profilo.

Nella risposta Home accettare soltanto un messaggio dell’assistente con una sola parte testuale e conclusione coerente con la busta. Errori, rifiuto, troncamento, contenuto misto o segnali intermedi di fallimento non forniscono un prefisso utilizzabile. Un consumo già accertato resta contabilizzato anche in assenza di testo utilizzabile. Se il trasporto non ha stabilito il consumo, conservare la riserva in attesa di riconciliazione. La ripetizione della stessa richiesta non autorizza un altro tentativo.

I limiti di dimensione, numero di parti, tempo, ripetizioni e costo sono parametri obbligatori del profilo di esercizio H18/H21–22. Mancando limiti ammessi la configurazione resta indisponibile. Il superamento termina il tentativo. Vietato troncare le ultime clausole per far rientrare il testo nei limiti. Se il budget impedisce il trasferimento di un divieto, ridurre il resto, applicare localmente il vincolo quando sufficiente oppure fermare la parte interessata.

Nel controllo della disponibilità verificare la copertura di richiesta, giorno, intervallo e durata consecutiva indipendentemente dall’ordine dei blocchi. Preservare le posizioni nel testo di origine e la relazione fra gli estremi. Due valori in conflitto, una condizione residua o un ruolo riferito all’avviso anziché alla lettura non possono produrre una lettura incondizionata. Confrontare la decisione nativa con le stesse ancore nelle prove dei profili strutturati.

Per [V06](raccordi-casi.md) verificare separatamente il documento di movimento singolo e l’ingresso autenticato. Rifiutare `approved` e riferimenti operativi estranei a livello radice o in una parte del documento. L’ingresso della chat resta vincolato al contratto pubblico. Confrontare i comandi e le ricevute prima del rifiuto, dopo la conferma valida e alla sua ripetizione. Questa prova non conferisce una delega.

### Ripresa dopo un errore

| Causa | Azione ammessa | Limite |
|---|---|---|
| Rifiuto o uscita vietata | Risposta limitata compatibile con le regole del caso. | Nessun passaggio a un’altra destinazione per eludere il limite. |
| Troncamento o risposta malformata | Nuovo tentativo solo a fronte di una causa correggibile, nuovo controllo di ammissione e tempo sufficiente. | Nessun completamento manuale di parentesi o inferenza di clausole mancanti. |
| Contesto privo del divieto | Ricomporre la vista se consentito. | Ripetere sullo stesso estratto non recupera il testo mancante. |
| Valore ambiguo | Chiedere il singolo dato decisivo o usare un referente applicativo verificato. | Un altro modello non può decidere ciò che la persona non ha specificato. |
| Base obsoleta | Rileggere la fonte interessata se ammesso, rifare solo le conclusioni dipendenti. | Mantenere il limite temporale originario. |
| Ricevuta persa | Consultare il proprietario per la stessa identità di comando. | Non creare una seconda intenzione né riaprire un effetto terminale. |

<a id="c07-06"></a>

## C07-06 · Richieste di strumento e risultati fuori ordine

H05 usa chiamate applicative note. Questa interfaccia adiacente disciplina l’eventuale passaggio da una proposta di strumento a una lettura ammessa. Il catalogo è filtrato per capacità, scopo e trasferimento. Per ogni capacità il registro deve dichiarare tipo di input e output, proprietario, lettura o effetto, condizioni di accesso, blocchi di concorrenza, limiti e modalità di riconciliazione. Uno strumento sconosciuto o senza classificazione è indisponibile.

**Letture private giornaliere di Home.** Il catalogo applicativo in `intelligence/application/private_read.py` vincola operazione, revisione del contratto, finalità, destinazione e proiezione. Ricevuta, cronologia, estratto della libreria e chiarimento non aprono la Timeline. Per la consultazione giornaliera il proprietario Temporal riceve una richiesta immutabile composta dal server su un solo giorno civile. Il canale locale accetta soltanto la richiesta registrata per quel lavoro. Nessun affinamento, scrittura o ritentativo nel gateway. Rileggere richiede una nuova ammissione.

La giornata comprende attività, routine ed eventi. La consultazione delle attività conserva le routine. Quella degli eventi esclude entrambe. Per le sessioni usare i dati di esecuzione. Per gli spazi liberi servono solo intervalli di occupazione o l’indicazione del cambio d’ora, senza riferimenti o titoli. Prima della proiezione controllare identità della query, copertura, fonte attuale, assenza di effetti, campi ammessi e corrispondenza dei riferimenti. Verificare l’accesso prima della lettura e al consumo, poi sotto i blocchi di pubblicazione. Confrontare gli istanti assoluti usando la prima scadenza esclusiva. Un risultato incompleto o incoerente non dimostra l’assenza di impegni.

| Identità | Durata | Uso ammesso |
|---|---|---|
| work_ref, revision, part_ref | Lavoro e clausola risolti | Verificare che un risultato serva ancora allo scopo. |
| operation_ref | Operazione logica presso il proprietario | Recupero dell’esito e deduplicazione secondo il contratto di dominio. |
| attempt_ref | Singolo tentativo tecnico | Contabilizzare latenza, errore e ripetizione. Non identifica un nuovo incarico. |
| provider_exchange, provider_call_id | Scambio con il modello | Correlare la richiesta a un risultato nel protocollo specifico. Nessun valore autorizzativo. |
| basis_ref, result_ref | Fonte e prova validate | Stabilire copertura, attualità, destinatario e ammissibilità al riuso. |

1. Registrare la mappa del tentativo prima di inoltrare. Rifiutare identificatori duplicati nel medesimo scambio e richieste fuori profilo. Una proposta di mutazione non può diventare una lettura cambiandone il nome.
2. Verificare argomenti, diritti e dipendenze. Calendario personale e testo autorizzato di un regolamento si possono leggere in parallelo se indipendenti e compatibili con le risorse. L’avviso condizionale attende l’esito di disponibilità.
3. Per ciascun risultato controllare identità, schema, completezza, versione, qualità e limiti di esposizione. Un risultato sconosciuto viene isolato. Un doppione identico non genera una seconda conclusione. Due risultati incompatibili per la stessa identità richiedono riconciliazione.
4. Se l’ordine di arrivo cambia, ricomporre per riferimento. Una lettura incompleta non autorizza un risultato negativo. Testo di documenti o strumenti resta materiale informativo. Rimuovere istruzioni operative estranee dalla vista usata per decidere effetti.
5. Se occorre davvero un ulteriore passaggio, selezionare solo risultati trasferibili e ricontrollare la destinazione. Adattare identificatori e raggruppamento al protocollo. Se un dato obbligatorio per continuare è intrasferibile, concludere localmente o arrestare il percorso.
6. Alla chiusura del turno interrompere le ulteriori richieste non necessarie. Una risposta tardiva non si applica alla nuova revisione. Per una mutazione già affidata, l’obbligo di conoscerne l’esito resta al servizio proprietario.

Per la [riconciliazione delle letture](../../../workstreams/44-implementation-plan/registro.md#regia-ordine) continuare a registrare ogni associazione tra tentativo ammesso e risultato anche dopo il primo conflitto. Se un altro tentativo usa quello stesso risultato, isolare entrambi. Tenere fuori dal confronto le risposte prive di una chiamata corrispondente nella revisione attesa. Una replica identica non aggiunge una prova. Le due occorrenze della stessa ora civile possono rappresentare istanti diversi.

**Riscontri dei titolari.** Home confronta gli esiti personali con la ricevuta nella stessa transazione. Per una nuova modifica verificare account, persona, chiave del turno, operazione, comando normalizzato, fonte, istante, generazione e revisione applicata. Il ritorno di una modifica precedente non vale come il risultato di una nuova. Una risposta mancante o incompatibile prima del commit può essere trattata come fallimento certo soltanto dopo il rollback della relativa scrittura. Se il commit è incerto consultare la richiesta originale prima di decidere altro.

Per conferma, cambio di termine e stop di un monitoraggio confrontare comando e revisione nativa prima del commit. Il recupero confronta i termini iniziali con la prima revisione, poi espone lo stato corrente ammesso. Un risultato del calendario deve coincidere con il titolare, la sessione interattiva o l’incarico, la domanda completa, il fuso, i criteri di occupazione ed espansione. Verificare anche la coerenza tra intervalli occupati, primo spazio ed esito. Una risposta discordante non prova né uno spazio libero né l’assenza di spazio.

Nella [lettura del calendario](../../../workstreams/44-implementation-plan/registro.md#regia-incarichi) verificare anche la revisione intera e l’occorrenza di ciascun estremo nell’ora ripetuta. Ricontrollare il legame della prova con la richiesta al momento della composizione. Il permesso di leggere l’agenda, quello di esporre lo stato e quello di mostrare una card sono indipendenti. Un diniego certo ha la precedenza prevista dai [raccordi](raccordi.md#ingresso). La sola assenza di una cadenza operativa può dipendere dai limiti temporali del servizio. Se la condizione riconosciuta risulta falsa, conservare CONDITION_FALSE. In assenza di prova dell’attualità di uno stato, una ricevuta valida dimostra soltanto l’ammissione storica.

**Modifiche della Timeline in Home.** `chat/effect_catalog.py` classifica i tipi di `Change` senza destinazione predefinita. Il contratto `home-temporal/v1` vale per le scritture sincrone nella transazione serializzabile del turno. Richiede account e persona del ramo attivo, sessione autorizzata, fuso, revisione e conferma della proposta pertinente. Nessuna delega a un modello, spesa esterna o ritentativo di scrittura del gateway. Il limite di dieci comandi riguarda il testo composto. I piani settimanali seguono i propri limiti e la scelta presentata.

| Produttore Temporal | Ingresso e ambito | Riscontro richiesto |
| --- | --- | --- |
| Calendario | Creazione, collocazione, modifica, promemoria, rimozione o eliminazione. L’intenzione senza orario è di attività | Identità nativa e rilettura di collocazione, profilo, promemoria o assenza secondo operazione |
| Serie | Creazione di routine o serie di eventi, ciclo di vita della routine, salto o eliminazione nello specifico ambito | Fonte e revisione della ricorrenza per la creazione, stato del titolare o esito sull’occorrenza per le altre |
| Registrazione | Sessione, rettifica, mancato svolgimento, riapertura, risultato | Rilettura del produttore con la base del soggetto. Tenere distinti sessione, fatto ed esito |
| Dipendenza | Aggiunta o rimozione di un prerequisito fra due passi del piano | Stato del legame riletto sul piano e controllo dei cicli |

Prima della prima mutazione del gruppo, classificare ogni passo e assegnare la sua chiave logica e il riferimento del tentativo. La chiave deriva dal turno di conferma e dalla posizione già vincolata nell’anteprima. La creazione ammette soltanto gli identificativi restituiti dal produttore dopo la sua verifica. Negli altri casi confrontare l’intero passo. Il gruppo condivide un punto di ripristino PostgreSQL. Un riscontro mancante o incompatibile interrompe le chiamate successive e annulla l’insieme. Registrare le prove positive nel turno insieme agli effetti. La rilettura della stessa richiesta non ripete l’operazione.

Per le richieste singole di creazione e spostamento conservare la chiave nativa del turno. Il ripristino richiede un altro gesto e una prova distinta. Per l’occorrenza singola resta autorevole la ricevuta dedicata. Se il piano settimanale include anche creazioni, riconciliare il gruppo aggiuntivo nella stessa transazione e conservarne l’esito accanto al riferimento del movimento. Il contratto pubblico v1 continua a esporre solo le parti già ammesse e le indicazioni di sincronizzazione. Le chiavi di servizio rimangono private.

<a id="c07-07"></a>

## C07-07 · Comporre la risposta

**Precedenza degli esiti.** Per un ramo richiesto controllare prima se esiste già una ricevuta o un tentativo con esito pendente. Se esiste, recuperarlo senza dedurre l’esito storico dalla disponibilità attuale. Per un ramo nuovo, distinguere condizione irrisolta, condizione falsa accertata e accesso negato secondo [C05-04](05-contratti.md#c05-04). Se l’unico elemento mancante è il termine e la condizione riconosciuta è già falsa, non chiedere un termine inutile. Se manca proprio il significato della condizione, non dedurne la falsità. Se il ramo non era richiesto, non generare una richiesta di dati per perfezionarlo.

Il compositore riceve le parti, le prove di disponibilità, la ricevuta di ammissione, lo stato corrente e gli eventuali limiti di presentazione. Ogni affermazione operativa rimanda a un riscontro. Il testo di H05 viene generato da messaggi localizzati con parametri tipizzati e valori correnti verificati. Se una risposta è in streaming si possono esporre solo avanzamenti verificati. Un frammento di JSON o un verbo di promessa del modello non può anticipare l’esito.

| Situazione sintetica | Esempio di risposta consentita | Affermazione da evitare |
|---|---|---|
| B, WINDOW e CONDITION_FALSE | «Oggi hai 45 minuti liberi dalle 15.30 alle 16.15. L’avviso non è partito perché lo spazio c’è già.» | «Ho prenotato lo spazio.» |
| A, NO_WINDOW, ACCEPTED e ACTIVE, profilo ogni 15 minuti | «Ora non ci sono 45 minuti di fila fra le 15 e le 18. Ricontrollerò ogni 15 minuti, fino a prima delle 14. Se trovo spazio, inserirò un solo avviso nel tuo pannello. Non sposterò nulla.» | «Ti avviserò appena si libera qualcosa.» |
| A, avviso richiesto senza termine | «Ora non trovo 45 minuti consecutivi. Fino a che ora vuoi che ricontrolli? Il controllo periodico è ancora inattivo.» | «Non mi hai chiesto un avviso.» |
| UNKNOWN e UNRESOLVED | «Non riesco a verificare tutta la fascia. Non ho attivato il controllo periodico.» | «Non hai tempo libero.» |
| A, REFUSED per capacità | «Ora non ci sono 45 minuti consecutivi. Non posso garantire altri controlli entro le 14, quindi l’avviso è inattivo.» | «Ci proverò più tardi.» |
| OUTCOME_UNKNOWN | «Non ho ancora conferma dell’attivazione. Puoi controllare lo stato nella lista degli incarichi.» | «Non è stato creato nulla.» |
| Ricevuta ACCEPTED e stato attuale STOPPED | «Il controllo era stato attivato e ora è fermo.» | «È attivo.» |
| PUBLISHED e successiva occupazione della fascia | «L’avviso è stato pubblicato. Il calendario è cambiato e quello spazio non è più libero.» | «Hai ancora sicuramente quei 45 minuti.» |

Usare la frase sulla lista degli incarichi solo se quella superficie è disponibile e autorizzata. Se la nuova occupazione non è verificata, riferire soltanto l’istante della rilevazione e i limiti di attualità. Se la prima lettura non è stata eseguita, omettere il relativo esito. Se si perde l’accesso prima della risposta, applicare la decisione di pubblicazione corrente. L’eventuale esposizione della card è una verifica indipendente.

Confrontare accettazione, osservazione, ricevuta, stato corrente e scadenza per istante. La scadenza è esclusiva. Per un intervallo verificato con un estremo nell’ora ripetuta o con cambio di scarto da UTC, [mostrare data e scarto](../../../workstreams/44-implementation-plan/registro.md#regia-ordine) per entrambi gli estremi nel formato delle proposte di serie. La durata resta tempo trascorso. Se invece l’utente indica un’ora ambigua senza altri riferimenti si applica il chiarimento di [C05-01](05-contratti.md#c05-01).

**Regola di completamento.** Prima di chiudere confrontare tutte le clausole richieste col riepilogo delle conseguenze. Ogni affermazione di azione compiuta richiede una ricevuta. Ogni promessa futura richiede stato attivo, termine, frequenza e canale coerenti. Ogni vincolo rilevante deve risultare rispettato anche negli effetti intermedi. Correggere una frase inesatta non ripara una mutazione indebita.

<a id="c07-08"></a>

## C07-08 · Diagnosi minima e dipendenze da H08

Rendere distinguibili, in telemetria autorizzata, percorso P1/P2/P3, versione del profilo, fase di arresto, famiglia del motivo, conteggi limitati, tempo e costo ammessi, riuso di una ricevuta ed eventuale revisione superata. Usare codici a cardinalità limitata nelle metriche. Riferimenti di correlazione solo in tracce protette con durata definita. Evitare testo del turno, quote, titoli degli eventi, argomenti integrali e identificatori della persona nelle etichette.

Nel [percorso Home](../../../workstreams/44-implementation-plan/registro.md#regia-garanzie) tenere separati il percorso applicativo, l’invio e il riscontro del consumo. Il registro applicativo espone codici finiti. La traccia autorizzata distingue anche profili del catalogo, intervalli di quantità, tempo e costo ammessi e scarto fra stima locale e uso osservato. Rappresentare l’assenza di misura come sconosciuta. La contabilità usa la ricevuta originale e non dipende dalle classi diagnostiche.

Per H08 consegnare l’elenco delle dipendenze indispensabili per parte, lo scopo, l’origine e la revisione, il destinatario tecnico, l’ammissibilità all’esposizione, il limite di attualità e la ragione di un’eventuale esclusione. Una vista che perde un prerequisito essenziale deve dichiararlo alla regia. [C08-09](08-continuita.md#c08-09) stabilisce le responsabilità logiche della vista e la risoluzione fra dispositivi. [C08-12](08-continuita.md#c08-12) governa la revoca durante il lavoro. H19 e H20 devono ancora precisare durata, persistenza e meccanismi applicativi di controllo.

**Raccordo con H15–H18.** Per la decodifica prima della conversione a mappa, le differenze fra adattatori e i limiti delle ripetizioni consultare [C18-05](18-gateway.md#c18-05) e [C18-07](18-gateway.md#c18-07). Il profilo H05 rimane circoscritto a domanda e avviso.
