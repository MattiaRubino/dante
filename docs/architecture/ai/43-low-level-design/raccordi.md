# 43 · Regole comuni nei punti di passaggio

[Quadro della revisione](../42-high-level-design/convergenza.md) · [Confronti e codice](../42-high-level-design/convergenza-fonti.md) · [Indice 43](README.md) · [Varianti di accettazione](raccordi-casi.md)

**22 dicembre 2026 · Specifica.** Queste regole precisano contratti esistenti. Le sigle dei campi sono logiche, confinabili negli oggetti già proprietari. Un nome proposto qui non crea un tipo pubblico, una tabella, una chiamata remota o un servizio da installare. Dove il proprietario non sostiene ancora una garanzia, il percorso resta limitato. Le regole di prodotto ancora da scegliere sono [separate dalle soluzioni tecniche](../42-high-level-design/convergenza.md#decisioni).

<a id="ingresso"></a>

## 1 · Da una richiesta al suo esito, anche senza la chat

[C05-03](05-contratti.md#c05-03) · [C06-01](06-regia.md#c06-01) · [C07-07](07-esecuzione.md#c07-07) · [C08-09](08-continuita.md#c08-09) · [C16-01](16-ripresa.md#c16-01) · [C19-03](19-persistenza.md#c19-03)

### Identità e ripetizione

| Livello | Chi assegna e quando | Chiave e verifica | Cosa sopravvive |
|---|---|---|---|
| Invio Home esistente | Client prima di inviare | Account verificato, chat risolta e request. Confronto della tupla già accettata da Home | La risposta di Home resta soggetta alla vita della chat e al suo accesso. |
| Ingresso nuovo con conseguenze autonome | Canale prima del primo tentativo. Il server lega in modo univoco la chiave al suo ambito | Titolare, dominio di ingresso e request. Legare attore e delega originari, sorgente e revisione, contenuto accettato, lingua, zona, selezione, ramo e versione dell’operazione | Riferimento minimo di ricevuta e periodo di riconoscimento del comando ammesso. La richiesta non è riutilizzabile come credenziale. |
| Comando per clausola | Regia al primo piano ammesso | Ricevuta di ingresso, ID di clausola persistito e famiglia di comando. Conservare normalizzazione e versione. Mai usare l’indice restituito dal modello | Il legame resta utilizzabile nei limiti del suo scopo, anche quando il testo non è più accessibile. |
| Conseguenza | Proprietario all’ammissione della conseguenza | Identità di intento, occasione e ruolo semantico, oggetto e destinatario vincolati. Mutare il payload sostanziale richiede un successore esplicito | Una sola conseguenza logica anche con nuovi tentativi, worker o versione. La ricevuta del dominio resta leggibile separatamente se autorizzata. |

Non convertire una request di Home in chiave globale. Due chat storiche possono legittimamente contenere lo stesso UUID di richiesta nel rispettivo ambito. Per un eventuale passaggio storico conservare il riferimento completo, risolvere la corrispondenza univoca dal proprietario, classificare ogni conflitto e vietare la rigenerazione di comandi dai messaggi. Se il nuovo ingresso riceve una chiave già legata a una diversa chat, utente o finalità, verificare prima l’accesso. Su ambito non autorizzato risposta indistinguibile da risorsa assente. Solo un richiedente ammesso può ricevere il conflitto sui contenuti.

**Ordine dell’operazione.**

1. Validare dimensioni, versione, identità, accesso e riferimenti del chiamante. Cercare una ricevuta nell’ambito autorizzato prima di generare clausole, consultare dati personali non necessari o avviare inferenze. Una preparazione puramente locale non impegna il sistema.
2. Se esiste già una ricevuta, confrontare con il contratto originario. Stessa operazione ancora aperta, restituire riferimento e fase osservabile. Conclusa, recuperare fatto storico e proiezione corrente ammessa separatamente. Stessa chiave e variazione materiale, conflitto. Prova di confronto ormai insufficiente, vietare la ripetizione automatica. Nessuna nuova spesa per reinterpretare un comando già riconosciuto.
3. Per un nuovo ingresso contendere l’identità con unicità persistente. Se la preparazione comprende rete, fissare prima la responsabilità del lavoro e l’eventuale tentativo, chiudere la transazione, calcolare e rientrare con revisione e generazione. Un concorrente legge lo stato ammesso o attende entro budget. L’avvenuta ricezione del testo non è accettazione del monitoraggio.
4. Registrare insieme identità di comando, intenzione ammessa, decisione, obblighi e ricevuta al confine C19-03. Se la risposta si perde, interrogare lo stesso ambito. Una pagina della cronologia che non contiene il turno dimostra soltanto l’assenza da quella pagina.
5. Se la chat viene eliminata, l’ingresso Home resta soggetto al suo controllo di esistenza. Usare l’inventario autorizzato degli incarichi per interrogare o fermare le conseguenze autonome. Non rendere nuovamente leggibili domanda, estratti, risposte o proposte interne. Il chiamante non acquisisce diritti sul lavoro tramite il vecchio ID.

**Richieste oltre il periodo di riconoscimento.** Un UUID opaco da solo non consente di distinguere una vecchia richiesta dimenticata da una nuova. Per i nuovi ingressi durevoli scegliere la [seconda protezione, con epoca emessa dal server](incarichi-ricevute.md#comandi). Per i percorsi storici verificare la copertura di almeno una delle seguenti protezioni. Conservare una barriera minima fino alla fine di tutte le possibili riconsegne, oppure richiedere un riferimento di ingresso con epoca e scadenza verificabili dal server, vincolato a operazione e ambito. Nel secondo caso chiudere l’epoca prima di eliminare le barriere corrispondenti. Una ricevuta assente per epoca non più ammessa non diventa un comando nuovo. L’ora dichiarata dal client non è una prova. La scadenza riguarda la creazione, non preclude la consultazione separata di fatti ancora accessibili. Se non si può dimostrare un orizzonte finito preferire la seconda protezione. Non conservarne il testo per convenienza.

### Composizione del ramo H05

Ordine applicabile al ramo, dopo accesso e recupero delle decisioni precedenti. Il contenitore logico della risposta può avere lettura assente, esito di ammissione, eventuale stato del lavoro, prova di esposizione e limitazioni. La parola “assente” qui descrive un campo non prodotto. Non aggiungerla all’enumerazione della disponibilità.

| Prima condizione decisiva | Lettura | Ammissione | Cosa comunicare |
|---|---|---|---|
| Frase riportata o esempio senza richiesta operativa | Assente | Nessun comando operativo. Se si rappresenta un esito di avviso, NOT_REQUESTED | Spiegare l’esempio senza consultare l’agenda. |
| Nessuna richiesta di avviso accertata | Esito dell’eventuale consultazione autonoma, anche DENIED o UNKNOWN | NOT_REQUESTED | Solo quanto è lecito affermare sulla lettura. |
| Avviso richiesto, divieto già decisivo | DENIED se è la lettura negata, altrimenti solo l’eventuale lettura indipendente | REFUSED | Nessuna domanda per perfezionare un’operazione comunque vietata. |
| Antecedente non determinato | Eventuale consultazione indipendente | UNRESOLVED | Non dedurre la falsità da una finestra relativa ad altro predicato. |
| Antecedente noto, lettura necessaria incompleta o parametro comune irrisolto | UNKNOWN se iniziata, altrimenti assente | UNRESOLVED | Indicare il limite, chiarire solo se l’utente può risolverlo. |
| Condizione identificata e falsa | WINDOW | CONDITION_FALSE | Nessun monitoraggio. Non chiedere un termine inutile. |
| Condizione vera, manca il solo termine | NO_WINDOW | UNRESOLVED | Chiedere il termine. Dopo la risposta, rivalutare “ora” conservando la data originaria. |
| Condizione vera e completa, controllo non sostenibile | NO_WINDOW | REFUSED | Nessuna promessa o attivazione opportunistica. |
| Ammissione tentata | Prova al momento della decisione | ACCEPTED solo con prova. OUTCOME_UNKNOWN se l’esito si perde | Leggere la ricevuta prima di una nuova decisione. |

Si applica la prima riga pertinente, fatto salvo il recupero prioritario dei tentativi esistenti. Se C05-03 rileva che la disponibilità è variata prima della decisione di ammissione, ripartire dalla prova aggiornata. Non conservare il NO_WINDOW iniziale come giustificazione di un monitoraggio nuovo. Una contraddizione sul fatto stesso che l’avviso sia richiesto non è assenza accertata. Chiarire la portata se può cambiare il risultato. Limitare la risposta su una ragione di diniego che rivelerebbe una fonte protetta. Se il server non sa se la richiesta è arrivata, il client mostra incertezza di trasporto senza inventare una lettura positiva o negativa.

<a id="interpretazione"></a>

## 2 · Contratti del modello e operazioni ammesse

[C06-02](06-regia.md#c06-02) · [C07-02](07-contratti.md#c07-02) · [C08-08](08-composizione.md#c08-08) · [C18-05](18-gateway.md#c18-05)

Il profilo `availability_watch_v1` esprime una lettura con un solo avviso condizionale. L’esempio di [C18-03](18-gateway.md#c18-03) usa il profilo `intent_it_v2` e il contratto `single_move_interpretation_v1`. Il riferimento originario a `move_candidate_v2` non identifica un ulteriore profilo da registrare. Non esiste un contratto generico di esecuzione ricavabile da questi nomi. L’inventario seguente delimita la portabilità del disegno.

| Famiglia | Il modello può proporre | Il server deve risolvere o provare | In mancanza |
|---|---|---|---|
| Lettura e avviso C05 | Ruoli e frammenti di C07, residui e relative portate | Soggetto, giornata, copertura, autorizzazioni, durata, termine, prova di ammissione | [Esito del ramo](#ingresso). |
| Movimento singolo | Riferimenti a frammenti di bersaglio, trasformazione, ambito, condizione, divieti e seguito | Risorse da vista ammessa, occorrenza, base, differenze e precondizioni, politica di conferma e ricevuta nativa | Solo anteprima se determinabile. Altrimenti chiarimento o arresto. |
| Episodio o correzione di memoria | Affermazioni con autore, soggetto indicato, intervallo, modalità, negazione e possibili riferimenti al precedente | Provenienza reale, permesso, versione, indipendenza, durata, rifiuti, rettifica ed eventuale richiesta di adozione | Nessuna promozione automatica a regola o possesso attuale. |
| Programma con vincoli | Obiettivo, quantità testuali, priorità dichiarate, condizioni e parti indecise | Unità e metodo, occupazioni, vincoli e verificatore di piano. Per “necessario” anche il controfattuale | Mostrare soltanto la parte comprovata, senza adottare il piano. |
| Comando di controllo | Bersaglio e portata ipotizzati se espressi in linguaggio naturale | Precedenza a stop, revoca e limitazione. Un comando nativo identificato non richiede un modello, una quota di generazione o un’attesa in coda ordinaria | Bloccare le nuove dipendenze identificabili. Non cancellare indiscriminatamente altri oggetti. |

**Proposta minima per un movimento singolo.** Sul profilo iniziale riusare i segmenti immutabili di C07. Etichette chiuse e collegamenti proposti fra parti. Le citazioni devono poter essere verificate nel segmento fornito. Il server assegna le identità durevoli soltanto dopo la risoluzione. Esempio ridotto, versione di studio distinta dal nome esemplificativo di C18.

```json
{
  "profile": "single_move_interpretation_v1",
  "parts": [
    {"segment":"a","quote":"Sposta","role":"move","applies_to":"change"},
    {"segment":"a","quote":"solo la lezione di sabato","role":"target","applies_to":"change"},
    {"segment":"a","quote":"solo","role":"one_occurrence","applies_to":"change"},
    {"segment":"a","quote":"alle 11.30","role":"new_start","applies_to":"change"},
    {"segment":"a","quote":"se c’è ancora spazio","role":"only_if_free","applies_to":"change"},
    {"segment":"b","quote":"Poi avvisami qui nel pannello","role":"panel_after_success","applies_to":"followup"},
    {"segment":"c","quote":"Non toccare la serie","role":"protect_series","applies_to":"change"}
  ]
}
```

Per questo profilo la radice contiene esattamente `profile` e `parts`. Ogni parte ha le quattro stringhe non vuote dell’esempio. Ruoli ammessi, quelli dell’esempio più `preview_only`, `reported`, `other` e `unresolved`. Destinazioni ammesse `change`, `followup`, `both`, `neither`, `unresolved`. Vietati valori aggiuntivi, chiavi duplicate e dati di autorità. Verificare contro la vista della richiesta intera. Il profilo richiede un solo movimento, un bersaglio risolto, una singola occorrenza, una nuova partenza e al più un seguito nel pannello. I ruoli `move`, `target`, `one_occurrence` e `new_start` sono riferiti a `change`. `panel_after_success` appartiene al solo `followup`. Anche se il modello lo propone, il risolutore stabilisce se la richiesta consente la conseguenza e a quali condizioni. `reported` non abilita effetti. Le portate contraddittorie o non risolte tornano a C06. Sono facoltativi la condizione di spazio e il divieto esplicito sulla serie, che rimane comunque protetta. La relazione del seguito a una modifica riuscita deve risultare dalla richiesta confermata, senza dedurla meccanicamente dalla sola parola “poi”.

Una seconda modifica, una ricorrenza futura o una consegna ad altri escono dal profilo. Restituire alla regia le parti residue e la loro dipendenza. `preview_only` esclude il commit. Se manca un vincolo espresso nella fonte, ricostruirlo con certezza indipendente oppure fermare l’effetto coinvolto. La validazione qualifica una proposta. Solo C15 decide se occorre conferma o è sufficiente una delega. Solo il dominio attesta applicazione. Il costo del tentativo è separato anche in caso di rifiuto o risposta inutilizzabile.

<a id="fonti"></a>

## 3 · Memoria, ricerca, correzioni e pubblico del risultato

[C08-11](08-continuita.md#c08-11) · [C09-14](09-controllo.md#c09-14) · [C10-05](10-prove.md#c10-05) · [C11-04](11-stime.md#c11-04) · [C20-03](20-accesso.md#c20-03)

### Il perimetro di una decisione

Per ogni contributo distinguere almeno produttore, soggetto, sorgente e versione, scopo consentito, possibilità di accedere ai dettagli, derivazioni ammesse, destinatario, termine di uso e cause di invalidazione. Al momento del consumo controllare il permesso per la combinazione concreta e la versione corrente. La visibilità del pannello non concede accesso al materiale del servizio. Una sintesi non perde automaticamente le restrizioni delle fonti.

**Esempio.** Un calendario consente al proprietario di Dante di conoscere la sola occupazione. Il servizio autorizzato può restituire un intervallo bloccante, senza titolo, note o partecipanti. Se il permesso copre anche il calcolo della disponibilità per quella persona, è possibile rispondere «fra le 11 e le 12 non trovo un’ora libera». Il destinatario di un invito può ricevere la proposta di un altro orario solo entro il mandato relativo. Non gli si offre la motivazione privata. Se manca perfino l’autorizzazione al predicato “occupato”, il dato non entra nel calcolo per quello scopo. Non dedurre disponibilità piena dal silenzio della fonte.

**Regola di riduzione.** Per ciascuna affermazione scegliere un insieme sufficiente di prove autorizzate al nuovo uso. Se una fonte è esclusa, eliminare anche ordinamento, stima, riferimenti, estratti, ragioni e azioni che ne dipendono. Ricalcolare il risultato dalle altre basi. Togliere una citazione dal testo già generato non rimuove il contributo della fonte. Se il proprietario offre intenzionalmente una proiezione meno rivelatrice, verificarne il contratto di accesso per scopo e pubblico. In assenza, nessun abbassamento automatico della riservatezza.

| Fonte o controllo | Può contribuire al turno corrente? | Nuovo apprendimento o lavoro successivo | Rettifica e recupero |
|---|---|---|---|
| Citazione o esempio | Come materiale da discutere | Nessuna attribuzione personale o mandato sulla sola citazione | Conservare la modalità quando il ramo è ricostruito. |
| «Non memorizzare questo» | Per la risposta autorizzata alla richiesta, se consentito | Bloccare estrazione, consolidamento, profilo, stime e importazione futura da quel materiale | Conservare solo il limite minimo necessario secondo politica. La frase non promette implicitamente che la chat non sia salvata. |
| Sospensione della memoria | Solo per ambiti che restano ammessi, distinguendo il contesto esplicito del turno | Nessuna nuova dipendenza dal profilo sospeso. Gli incarichi autonomi richiedono una base residua valida | Al ritorno non importare la finestra esclusa. Rileggere controlli e rifiuti correnti. |
| Chat archiviata | Dipende dalla politica esplicita di ricerca e dall’accesso | L’archiviazione in sé non concede nuove facoltà e non crea una revoca generale | Se il nuovo profilo di riuso non è definito, non ampliare l’uso in background. |
| Chat eliminata | No, incluse estrazioni dalla copia ripristinata | Fermare usi del dialogo e dei suoi derivati. Conservare ogni dato personale salvato secondo [D1](../../personal-knowledge/45-personal-knowledge-hld/02-decisioni.md#d1), regole adottate e attività confermate | Gli incarichi autonomi restano consultabili e arrestabili. Le stime si ricalcolano. |
| Sessione temporanea, se offerta | Solo entro il profilo dichiarato | Scopi di cronologia, accesso alla memoria, scrittura di memoria e lavoro durevole devono essere espliciti | Se il profilo vieta una persistenza obbligatoria per un mandato, spiegare il limite prima di accettare. |

### Quando una prova sopravvive davvero

Rappresentare una giustificazione come alternativa fra insiemi, congiunti al loro interno. Per esempio `(A e B) oppure C`. A è il suggerimento in chat, B la risposta «sì» riferita proprio a quel suggerimento, C una regola completa adottata separatamente con propria autorità. Rimuovere A rende B da sola insufficiente. C resta utilizzabile per il proprio scopo se indica effettivamente oggetto, valore, ambito e validità. Se C è soltanto una copia testuale di A, la seconda giustificazione non è indipendente.

1. Alla rettifica o al ritiro interrompere immediatamente il riuso della revisione coinvolta. Registrare nuova generazione e obbligo di propagazione nel confine di C19-03.
2. Rivalutare insiemi sufficienti tramite riferimenti alla versione precisa. Se l’origine è sconosciuta, interdire il derivato. Non riattivare una deduzione già rifiutata da una parafrasi o da un nuovo embedding.
3. Per la stima scartare gli episodi invalidati e ricalcolare con gli altri dati ammessi. Per la decisione già compiuta preservare il fatto storico con la minimizzazione dovuta. Per la decisione ancora aperta invalidare o ricalcolare. Non trasferire al nuovo caso l’approvazione di un risultato materialmente diverso.
4. Ad ogni ricostruzione verificare che la generazione della sorgente non sia superata. Una fonte rimossa mentre si genera un indice non può diventare nuovamente interrogabile al cambio di indice. Una lettura già proiettata ma non inviata attraversa l’ultima verifica di H20. Se l’invio è già possibile, separare il contenimento locale dall’esposizione da riconciliare.

**Apprendimento senza auto-conferma.** C11 registra insieme di opzioni praticabili, insieme mostrato, ordine, preselezione, vincoli e scelta effettiva entro scopo ammesso. Se la sera era l’unica opzione finanziabile, l’episodio non prova preferenza per la sera. Se il suggerimento viene sempre mostrato per primo, l’effetto dell’ordine resta confuso con la preferenza. E2 resta neutro quando le basi sono insufficienti. Non introdurre casualità nell’esperienza per produrre dati. Se la selezione di un elemento non prova l’esposizione agli altri, non trattare gli altri come rifiutati.

<a id="tempo"></a>

## 4 · La stessa fascia per lettura, pianificazione e commit

[C05-02](05-contratti.md#c05-02) · [C10-02](10-prove.md#c10-02) · [C12-04](12-criteri.md#c12-04) · [C13-02](13-piani.md#c13-02) · [C15-06](15-mandati.md#c15-06) · [C17-02](17-connettori.md#c17-02) · [C19-04](19-persistenza.md#c19-04)

### Una lettura con perimetro esplicito

Il proprietario temporale restituisce un’osservazione della disponibilità su queste dimensioni. Il chiamante seleziona il profilo di prova prima della ricerca. Il profilo H05 richiede copertura completa per entrambi gli esiti definitivi. Una consultazione informativa più limitata non può alimentare il commit protetto senza una nuova verifica.

| Parte della prova | Contenuto minimo | Quando non è utilizzabile |
|---|---|---|
| Perimetro | Identità della persona e delle risorse, predicato e politica di occupazione, fonti necessarie e autorizzate, intervallo richiesto ed estensioni rilevanti | Fonte obbligatoria non risolta, filtro di presentazione scambiato per perimetro. |
| Tempo | Estremi civili con zona applicabile a ciascuno, istanti risolti se pertinenti, regola di durata, precisione, versione o base verificabile delle regole temporali | Ora doppia senza risoluzione, ora inesistente, durata ambigua o arrotondamento che crea una disponibilità artificiale. |
| Provenienza | Per fonte, risorsa e partizione, base, istante osservato, eventuale limite di validità, pagine o segmenti attesi, stato e motivo di copertura | Ultima pagina assente, errore interno alla risposta, cache incompleta, cambio di sorgente o lacuna. |
| Occupazioni | Intervalli qualificati con quantità e categorie ammesse. Identità stabili delle istanze e posizioni correnti. Vincoli di transizione | Una vista di soli titoli, un calendario nascosto o un ordinamento di ricerca non dimostrano l’assenza di conflitti. |
| Applicazione | Profilo di concorrenza sostenuto, insieme dei predicati protetti, revisione del bersaglio, basi di metodo e autorizzazione | Lettura valida ma impossibilità di proteggere il predicato richiesto fino alla decisione. |

**Composizione delle fonti.** Un 200 di trasporto non prova il successo di ogni calendario. Esaminare anche errori per gruppo, risorsa e pagina. Se un servizio segnala troppi risultati, è ammessa una suddivisione solo se ogni parte ha semantica equivalente, gli elementi che attraversano il confine sono inclusi, la versione è coerente e rimangono tempo e risorse. Se una parte resta irrisolta, usare UNKNOWN per la copertura incompleta. Un accesso negato al perimetro richiesto segue DENIED. Non rivelare quale calendario privato ha causato il diniego. Un risultato parziale può rispondere soltanto a una domanda più ristretta dichiarata come tale.

### Regole di tempo e di identità

- Conservare l’ancoraggio di “oggi” alla prima ammissione dell’ingresso. Per “c’è ancora spazio?” usare il momento della nuova lettura. Non ricalcolare la data originaria al retry oltre mezzanotte. Se la data non è più attuabile spiegare l’impedimento.
- Per un evento assoluto usare gli istanti. Per un intervallo flottante risolvere la base civile richiesta dal dominio. Per fusi differenti conservare entrambi e verificare la durata sul significato effettivo. Una giornata intera termina al confine del giorno civile successivo nella base pertinente. L’occupazione dipende dalla politica del dominio.
- Esempio civile per Europe/Rome secondo le regole contemplate dal caso. Al ritorno all’ora solare, `02:15 +02:00 → 02:45 +01:00` dura 90 minuti trascorsi pur apparendo di 30 sul quadrante. La sola sottrazione degli orari locali non può attestare la disponibilità di 45 minuti. Se l’utente chiede una durata civile diversa, risolvere il significato prima di usare la prova. Il caso non attribuisce un difetto al rendering della timeline.
- Per le serie distinguere la posizione originaria che identifica la ricorrenza dalla collocazione corrente che occupa tempo. Un’eccezione spostata da fuori fascia a dentro conta. Una spostata fuori non lascia un blocco fantasma al vecchio orario. Una cancellazione non genera una seconda istanza. Non ricostruire la serie dal solo elenco di card materializzate.
- Nel caso oc16 i dieci minuti sono inclusi nei settanta occupati. L’intervallo è `[11:30,12:40)`. Un impegno alle 12.40 non si sovrappone per il solo intervallo ma può violare viaggio o preparazione. Se la preparazione ha collocazione autonoma, cambia la base materiale e vanno rivalidati anche gli intervalli aggiuntivi.
- Una singola occorrenza, “questa e successive” e “dalla prossima” sono tre decisioni di dominio. Non trattare il limite di materializzazione come chiusura del modello futuro. Conservare il confine della serie, le eccezioni protette e i vincoli delle sessioni già attive o registrate.

### Verifica e decisione

Il percorso di sola lettura ottiene una prova datata. La pianificazione aggiunge obiettivi e ripercussioni anche fuori fascia. La convalida dell’effetto controlla di nuovo sotto le protezioni effettive di C19. Per “solo se libero” verificare il predicato di disponibilità. Per “solo se indispensabile” proteggere anche tutte le basi che possono aver reso valida un’alternativa a elemento fermo. Una cancellazione alle 15 può rendere superata una prova di necessità per le 11.30.

Se l’insieme cambia, abbandonare il calcolo superato e ricominciare con budget e autorità validi. Un vincolo ETag sull’evento remoto non protegge l’intero intervallo da altri inserimenti. Nessun solver o modello trasforma una lettura esterna non atomica in prenotazione. Se la richiesta riguarda un insieme misto senza protezione equivalente, restituire una proposta circoscritta e dichiararne il limite. Nessuna riduzione tacita da “tutti i calendari” al solo calendario locale.

<a id="uscite"></a>

## 5 · Stato di un effetto esterno e di un’operazione lunga

[C15-07](15-mandati.md#c15-07) · [C16-02](16-ripresa.md#c16-02) · [C17-06](17-connettori.md#c17-06) · [C18-04](18-gateway.md#c18-04) · [C20-06](20-accesso.md#c20-06) · [C24-05](24-recupero.md#c24-05)

**Prima distinzione.** Uno spostamento locale nel database, la pubblicazione nel pannello locale, l’esportazione verso terzi e il calcolo di un modello hanno ricevute distinte. La macchina di C16 riguarda ogni conseguenza elementare richiesta. Per un’inferenza l’esito tecnico del calcolo non concede il potere di eseguire un comando di dominio.

### Proiezione comune del riscontro

| Campo logico | Vincolo |
|---|---|
| `effect_ref` e `attempt_ref` | Identità logica ed esecuzione materiale distinte. Correlare la risposta con ambiente, destinatario, account, tipo operazione e versione. |
| `operation_ref` | Identità del lavoro presso il terzo se disponibile. Non trattare un ID diagnostico di richiesta come ID interrogabile. |
| `phase` e `evidence_kind` | Fase tecnica e livello effettivamente provato, per esempio accettazione, completamento, consegna o stato letto. |
| `provider_position`, `observed_at` | Posizione usata come ordine soltanto se il protocollo lo garantisce. L’ora locale di ricezione non ordina gli eventi del terzo. |
| `result_scope` | Quali conseguenze sono comprese nel riscontro e quali restano aperte. Separare effetto primario, azioni secondarie e costo. |
| `next_check_at` e `reconcile_until` | Prossima verifica ammessa e orizzonte della procedura ordinaria. Non prolungano il mandato di agire. |
| `source_generation` e `current_owner` | Quale generazione ha avviato il tentativo e chi oggi può riconciliare il fatto. La vecchia generazione non ottiene il diritto di pubblicare. |

Informazioni mancanti restano sconosciute. Una risposta da identificatore non associabile viene isolata e verificata, senza inventare la corrispondenza da titolo, orario, vicinanza del costo o testo della risposta.

### Eventi e transizioni consentite

| Evento | Registrazione e stato | Azione ammessa |
|---|---|---|
| Risposta 202 con riferimento di operazione valido, nessun esito finale | Accettazione provata, `PendingRemote` | Attendere evento o verificare la stessa operazione. Nessun secondo comando. |
| Risposta 202 senza tracciabilità e senza garanzia finale | Accettazione provata, conseguenza `Uncertain` | Conciliare tramite le sole prove ammesse. Nessuna dichiarazione di applicazione. |
| Consultazione scaduta mentre il riferimento resta valido | Conservare `PendingRemote` e registrare il fallimento della sola consultazione | Ripetere solo la verifica entro limiti. Nessun nuovo tentativo di creazione. |
| Operazione non più interrogabile o ricevuta scaduta | `Uncertain` se prima mancava un risultato terminale | Verificare fonti alternative ammesse. Un 404 fuori dalla finestra di conservazione non prova mancata applicazione. |
| Ultimo stato remoto “fallito” dopo un’esecuzione parziale | Classificare per conseguenza ciò che risulta applicato, escluso o incerto | Non ripetere l’intero gruppo. Isolare i risultati contraddittori. |
| Correlazione ritrovata su operazione in corso | `Uncertain → PendingRemote` con prova di identità | Proseguire la verifica. Il termine originale resta invariato. |
| Stop mentre il terzo sta eseguendo | Il lavoro locale non autorizza nuovi effetti. L’operazione remota resta pendente o incerta | Se disponibile e ammessa, richiesta di annullamento associata all’esatta operazione. Attendere una prova finale. |
| Esito positivo dopo lo stop | `Applied` sul singolo effetto provato. Lo stop rimane valido per i successivi | Accertare stato attuale del dominio. Nessun avviso scaduto, ripresa della chat o azione inversa automatica. |
| Callback più vecchia dopo un terminale | Conservare il terminale. Su prove attendibili incompatibili isolare il conflitto | Non far regredire l’effetto e non scegliere il messaggio arrivato per ultimo. Una correzione esplicita segue la sua procedura. |

**Tre orologi.** Il limite per iniziare o concludere l’azione, la finestra entro la quale il destinatario garantisce la deduplicazione e il periodo di riconciliazione sono indipendenti. La scadenza del primo blocca nuove azioni. La scadenza del secondo elimina una protezione per eventuali ripetizioni. La scadenza del terzo richiede il trattamento d’eccezione esplicito, non trasforma l’incertezza in fallimento certo. Le letture di riconciliazione richiedono uno scopo ancora valido, accesso dedicato e budget proprio.

**Regola per la ripetizione sotto incertezza.** Di base consentire soltanto lettura dello stato o arrivo di prove. L’eccezione di C17-06 richiede che il contratto del destinatario sia qualificato per la stessa operazione, stesso account e destinazione, chiave e contenuto invariati, stessa identità logica, copertura di ogni copia già in transito e finestra residua sufficiente anche all’arrivo. Se il primo invio potrebbe non essere arrivato, la ritrasmissione potrebbe creare l’effetto per la prima volta. Verificare allora mandato, precondizioni, revoche, costo e tempo come per un nuovo attraversamento. Se una di queste prove manca, nessuna ritrasmissione. Mai usare un secondo provider per “verificare” il primo.

Un puro risultato di stato può risultare già soddisfatto da altri. Se il mandato lo consente, chiudere l’obiettivo come soddisfatto senza attribuirne l’autore a Dante. Il tentativo originale può rimanere da riconciliare ai fini di notifica, addebito o conseguenze collaterali. Non usarne lo stato aggregato per segnare `Applied` sull’operazione ignota.

<a id="risorse"></a>

## 6 · Capacità, trasferimento e costo condividono il tentativo

[C18-04](18-gateway.md#c18-04) · [C20-05](20-accesso.md#c20-05) · [C21-04](21-capacita.md#c21-04) · [C22-05](22-risorse.md#c22-05) · [C26-06](26-compatibilita.md#c26-06)

**Un solo conteggio per unità.** Nel primo profilo del gateway un’invocazione ammette un solo tentativo materiale. L’eventuale revisore è un’altra invocazione soggetta ai massimi aggregati. Il profilo di esempio limitato a una sola invocazione per passo non autorizza di per sé la revisione nello stesso passo. Il limite di due registrazioni per turno del candidato Home non concede automaticamente due tentativi per ogni nuova invocazione.

| Evento | Cosa conta per Dante | Quale dato resta indipendente |
|---|---|---|
| Invocazione preparata e mai inviata con prova | Decisione e prenotazione rilasciabile | Tempo locale consumato. |
| Client trasmette, gateway ripete o SDK riprova | Ogni possibile nuova trasmissione richiede autorizzazione, limite e prova. Se non controllabile, percorso escluso dal profilo a tentativo unico | Numero di inferenze o addebiti effettivi. |
| Il fornitore riprova internamente sotto la stessa operazione | Una richiesta osservata da Dante, comportamento interno descritto nel profilo e delimitato | Non inventare quanti tentativi interni ci siano stati. Verificare separatamente possibili oneri, durata ed esposizione. |
| Poll dello stato | Operazione di verifica, con proprio limite di rete, dati e costo se applicabile | Nessuna seconda generazione o nuovo effetto originario. |
| Webhook e poll confermano lo stesso risultato | Due osservazioni correlabili e una sola conseguenza logica | Il consumo finanziario si regola sulla ricevuta pertinente anche se arriva dopo. |
| Il lavoro richiede un altro strumento o un secondo invio al modello | Nuovo attraversamento esplicito, se ammesso dalla regia | Il riferimento al lavoro remoto precedente non estende le facoltà. |

**Ordine proposto nel monolite.** Precalcolo delle alternative fuori dai lock. In una transazione breve acquisire i riferimenti di autorità e lavoro necessari, poi i limiti coinvolti in ordine deterministico compatibile con il percorso reale. Trasferire una volta la quota già prenotata, aggiungere l’eventuale differenza ammessa, vincolare destinazione e versione e registrare il tentativo esclusivo. Se una dimensione manca annullare la prenotazione combinata. Non trattenere una connessione sul provider.

Se serve la protezione indipendente di C24, completarla prima della prima possibilità di trasmissione. Un arresto intervenuto dopo la prenotazione può impedire il passaggio. Ricontrollare immediatamente prima dell’uscita. Liberare la quota esposta soltanto con evidenza sufficiente. Una prova “può essere partito” in presenza di un guasto non è un’istruzione di trasmissione. Se una risorsa non è prenotabile atomicamente con il database, rappresentare l’attesa o il fallimento e definire la liberazione delle sole risorse sicuramente non consumate.

**Caso con risposta persa.** Riserva massima 10 unità, costo certo 3, limite massimo residuo 7. Incidenza sul tetto 10. Poi ricevuta definitiva 6 per lo stesso tentativo. Incidenza 6 e liberazione 4. La consegna duplicata dello stesso riscontro resta a 6. Se una rettifica documentata sostituisce 6 con 11, registrare 11, scostamento di 1 sul massimo e sospensione del percorso da riesaminare. Se l’11 è una voce aggiuntiva, non trattarla come saldo finale sostitutivo. Le unità dell’esempio non sono crediti o importi acquistati dall’utente.

<a id="misure"></a>

## 7 · Un incarico può avere più scadenze senza contare due volte

[C05-06](05-esecuzione.md#concorrenza) · [C14-04](14-contatto.md#c14-04) · [C21-03](21-capacita.md#c21-03) · [C23-06](23-osservabilita.md#c23-06) · [C25-04](25-qualificazione.md#c25-04)

**Separare la verifica periodica dalla pubblicazione condizionata.** La prima si misura sui punti della griglia effettivamente dovuti mentre il controllo è attivo. La seconda si misura sulle occasioni uniche per cui si è realizzata la condizione impegnativa definita dal prodotto. L’esito favorevole di una lettura poi invalidata da un nuovo conflitto prima della decisione protetta non autorizza la card. Una perdita tecnica non deve diventare una comoda prova di mancata occasione.

| Storia H05 | Verifiche | Pubblicazione |
|---|---|---|
| Nessuna finestra in tutti i controlli validi | Contare le verifiche eseguite e puntuali | Nessuna pubblicazione dovuta. Non chiamarla mancata consegna. |
| Un punto saltato e nessuna finestra osservata | Registrare il punto mancato, senza simularlo al ritorno | Nessuna prova che la fascia sia sempre rimasta occupata. Segnalare copertura incompleta. |
| Una finestra valida alla decisione protetta | Terminare la griglia nel momento previsto dal contratto | Una sola occasione di pubblicazione. Successive letture della stessa card non incrementano il denominatore. |
| Stop valido prima del prossimo punto | Conservare le omissioni precedenti, chiudere le future | Non cancellare dalla misura un obbligo già dovuto prima dello stop. |
| Fallimento dopo l’osservazione qualificata e prima della registrazione della card | Verifica e pubblicazione hanno esiti differenti | Registrare mancata o incerta pubblicazione secondo prova. Se il denominatore non è ricostruibile non qualificare l’indicatore. |

Per un incarico ammesso alle 12, cadenza 15 minuti e termine **esclusivo** alle 14, senza chiusura anticipata, i punti dovuti sono sette, da 12.15 a 13.45. Se il server riprende alle 13.46, una lettura autorizzata dello stato corrente può essere ancora utile. Non può essere conteggiata come sette controlli o come un’ottava scadenza regolare. Un segnale fuori griglia non sposta automaticamente l’origine della griglia.

**Momento della promessa.** Per H05 il momento rilevante è l’inserimento logico protetto prima di D, efficace se la transazione conclude con successo. La presenza nel pannello è attestabile solo a commit provato. Se il dato diventa visibile dopo D, distinguere “registrazione logica tempestiva” da “visibilità tempestiva”. Un contratto che prometta la seconda non può usare il primo indicatore. Un commit incerto al momento della misura resta ignoto fino al riscontro.

**Prospetto rettificabile.** Per ogni capacità definire `(obbligo, occasione o punto di griglia, stadio)`, scadenza, regola di esigibilità, tempo osservato del fatto e tempo di conoscenza. Selezionare per scadenza in intervallo semiaperto. Alla data di conoscenza scelta, una sola classificazione per chiave fra in tempo, tardivo, mancato e ignoto. Esporre a parte gli esclusi con motivo e la copertura dell’inventario. La somma delle quattro classi deve coincidere con il totale dovuto verificabile. Nessun dato individuale fra le etichette delle metriche.

Esempio C23 con 93 tempestivi, 2 tardivi, 3 mancati e 2 ignoti. Un riscontro tardivo prova che uno dei due ignoti era in tempo. La fotografia alla prima scadenza rimane 93/100. La versione successiva sullo stesso insieme diventa 94 tempestivi, 2 tardivi, 3 mancati, 1 ignoto. Non produrre 101 occasioni né aggiungere una seconda osservazione alla serie delle prime classificazioni. Se emerge un obbligo prima assente, rettificare anche la copertura e la versione del denominatore.

<a id="ripresa"></a>

## 8 · Un solo responsabile fra recupero, cambio di versione e riapertura

[C19-09](19-persistenza.md#c19-09) · [C24-04](24-recupero.md#c24-04) · [C24-05](24-recupero.md#c24-05) · [C26-03](26-compatibilita.md#c26-03) · [C26-08](26-compatibilita.md#c26-08)

| Stato del mondo | Autorità che decide | Come riprendere |
|---|---|---|
| Processo interrotto, storia completa | Proprietario persistente H16 | Nuova assegnazione dopo scadenza. Rileggere terminali e tentativi. |
| Cambio di versione, storia completa | Autorità di assegnazione H26 e proprietario del lavoro | Verificare compatibilità del significato e dei dati. Trasferire a un solo esecutore. |
| Perdita o divergenza di storia | Autorità di esercizio H24 prima del proprietario | Isolare, verificare la storia e riapplicare ritiri prima di consentire accesso o riavviare lavoro. |
| Perdita di storia insieme al cambio di versione | Prima H24, poi lettore compatibile H26, infine H16 | Nessun nuovo scrittore ordinario prima della barriera. Sospendere la capacità se il vecchio formato non è interpretabile in sicurezza. |

**Caso incrociato.** La persona ha approvato e1 su oc16. Lo stato locale viene riportato a una copia precedente, il vecchio worker ha già tentato e2 e arriva un aggiornamento della fattura. La nuova versione non crea un incarico per riempire il buco. Confronta le prove indipendenti, blocca gli invii dello stesso ambito, verifica l’effettiva collocazione dal proprietario, applica il ritiro della chat e riconcilia in modo indipendente il conto. Se manca il nesso con e2, non produrre un secondo avviso. Se il terzo non consente verifica, mantenere esplicita la conseguenza irrisolta. Il ritorno alla versione precedente non colma il buco storico.

**Vincolo per la selezione del supporto.** Una copia asincrona fuori server riduce la perdita probabile ma non garantisce di conoscere le revoche o le uscite fra l’ultima copia e il guasto. Per riaprire selettivamente in automatico, servono copertura indipendente dimostrabile e isolamento del vecchio esecutore. Se si accetta riapertura assistita, limitare l’automazione senza indebolire le interdizioni. Anche una riapertura assistita richiede prove. Il solo consenso di un operatore non ricostruisce un fatto perduto.
