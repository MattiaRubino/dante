# 42 · Quando un’automazione può attivarne un’altra

[Architettura integrata](architettura-integrata.md) · [43 · Protocollo esecutivo](../43-low-level-design/cicli-automazioni.md) · [44 · Consegna](../../../workstreams/44-implementation-plan/cicli-automazioni.md)

**22 dicembre 2026 · Vincolo trasversale di progetto.** Vale per F03, F06–F11 e F13–F17. La prima capacità rimane H05. Si riusano il servizio applicativo, i proprietari dei dati, PostgreSQL, i lavoratori e i registri di H16–H22. Nessun motore di regole, archivio a grafo o sistema di messaggistica aggiuntivo è richiesto.

<a id="decisione"></a>

## 1. Il problema che sopravvive alla fine di un turno

Una persona sposta una riunione. Una regola autorizzata A ricalcola il piano e sposta una sessione. Il connettore vede la modifica e invia una notifica nuova. Una regola B reagisce alla disponibilità e cambia nuovamente il calendario. A potrebbe ripartire con una nuova richiesta, una versione diversa della sessione e una chiave tecnicamente inedita. Anche con un solo effetto per richiesta, ogni turno potrebbe essere corretto preso separatamente e il sistema continuare a lavorare senza fine.

Dante deve conservare il fatto che la sessione è cambiata. Deve aggiornare la vista, invalidare una proposta obsoleta e verificare un avviso già assunto, se pertinente. Aprire un altro incarico autonomo è una decisione distinta. La decisione va presa **prima** di pagare un’inferenza, pubblicare, pianificare un altro lavoro o modificare dati per il nuovo incarico.

| Passaggio | Autorità che decide | Vincolo |
|---|---|---|
| Turno e suoi passi | H06–H07 | Piano finito e validato. Il modello non decide origine, regole attivabili o nuove facoltà. |
| Completamento dell’incarico | H05, H15–H16 | Stessa promessa, stessi confini e identità. Un seguito previsto resta soggetto alle proprie precondizioni. |
| Lettura di un cambiamento | H08–H11, H17, H19 | Un fatto verificato può aggiornare conoscenza e invalidare viste senza aprire un’azione. |
| Nuova iniziativa automatica | Proprietario della regola con H15, H16, H21 e H22 | Occorre una causa affidabile, un passaggio consentito e capienza residua comune. |
| Contatto con la persona | H14 | Anche dopo l’ammissione valgono novità, opportunità, canale e attenzione disponibili. |
| Controllo e ripresa | H20, H23–H26 | Revoca, arresto, registrazione di fatti tardivi e riconciliazione restano possibili senza generare iniziative. |

<a id="confine"></a>

## 2. Cosa conta come nuova causa

- **Gesto indipendente.** La persona richiede davvero un’altra operazione. Anche a parità di oggetto o testo, il servizio distingue l’intenzione dalla ripetizione del trasporto. Confermare, correggere o riprendere la stessa operazione non azzera la sua storia. Una sostituzione con conseguenze diverse richiede la nuova decisione di H15 e la chiusura o delimitazione del lavoro precedente.
- **Scadenza autonoma.** Una ricorrenza esplicitamente ammessa ha un’identità per occorrenza e validità proprie. Riaccodamento, rinvio, cambio d’ora, riavvio e recupero dell’arretrato non moltiplicano le occorrenze. Un effetto derivato non può fondare un nuovo orologio indipendente con cui aggirare il limite.
- **Cambiamento esterno indipendente.** Ammesso soltanto quando il connettore può provarne ambito, versione e indipendenza secondo il profilo della sorgente. Un calendario condiviso può contenere azioni di altre automazioni. Una notifica autenticata, da sola, non identifica chi abbia fatto la modifica.
- **Effetto di Dante.** Mantiene origine e passaggi precedenti attraverso transazioni, code, strumenti, pianificazioni differite, sincronizzazioni e rientri. Copiare l’effetto in una nota, un indice o una memoria non gli conferisce l’autorità di una scelta umana.
- **Origine incerta.** Consentire le letture autorizzate necessarie a ristabilire lo stato e proteggere il lavoro già assunto. Escludere l’apertura di nuovi incarichi da questa origine. Un segnale perso o una storia incompleta non costituiscono prova di indipendenza.

Una nuova radice identifica una causa. Servono comunque una regola ammessa e il mandato richiesto per agire. La radice non è un permesso delegabile e non collega utenti o spazi privati diversi.

<a id="passaggi"></a>

## 3. Scelta per Dante e alternative escluse

**Di partenza nessuna regola automatica può attivarne un’altra.** Per aggiungere un passaggio serve una dichiarazione finita e versionata del produttore, del tipo di cambiamento, del destinatario e dei limiti ammessi. L’attivazione iniziale da un ingresso indipendente ha un proprio elenco di regole. La prima consegna non richiede alcuna eccezione fra regole. I seguiti necessari di una singola operazione si descrivono nel contratto dell’operazione.

1. Alla pubblicazione della configurazione rifiutare i cicli riconoscibili, le destinazioni dinamiche senza insieme finito e le regole prive di identità stabile. Una regola che cambia versione rimane la stessa lungo il percorso.
2. Durante l’esecuzione controllare la catena effettiva. Se una regola ricompare fra gli antenati, fermare quel ramo. Evitare anche una conseguenza già prenotata da un ramo parallelo. Le due verifiche risolvono problemi diversi.
3. Limitare anche i percorsi senza cicli. Due figli per ogni passaggio possono produrre molta più attività di una sola catena lunga. Profondità, ampiezza, lavoro totale, spesa e termine si valutano insieme su tutti i lavoratori.
4. Contenere a parte le raffiche di cause apparentemente indipendenti. Anche quando un servizio esterno perde la correlazione, una singola integrazione non deve occupare l’intera capacità o ripetere contatti.

Una finestra di silenzio da sola perderebbe modifiche legittime ravvicinate e lascerebbe passare un ritorno tardivo. Confrontare solo il contenuto confonderebbe due richieste vere e non riconoscerebbe un ciclo che cambia il valore ogni volta. Un divieto indiscriminato sui cambiamenti prodotti da Dante impedirebbe invece di tenere aggiornata la disponibilità. Il registro delle cause e i limiti risolvono il problema senza subordinare ogni passaggio a un clic.

<a id="percorsi"></a>

## 4. Percorsi da preservare nella stessa giornata

| Fatto | Deve proseguire | Deve fermarsi |
|---|---|---|
| A scrive una sessione, il calendario rimanda la stessa versione | Riscontro dell’effetto, aggiornamento della vista e una sola invalidazione logica | Una nuova A, o una seconda consegna verso B già trattata localmente |
| L’utente sposta ancora la sessione mentre arriva il riscontro vecchio | Nuova revisione verificata, ricalcolo attuale se autorizzato, registrazione separata del fatto vecchio | Sovrascrittura della versione recente e soppressione del gesto autentico per vicinanza temporale |
| Una modifica libera la finestra chiesta in H05 | Verifica dello stesso incarico attivo sulla base completa, pubblicazione privata al massimo una volta se ancora valida | Creazione di un secondo avviso, nuova regola alla lettura della card o pubblicazione scaduta |
| Un piano ammette e1 e prevede e2 solo a certe condizioni | Rilettura delle condizioni e gestione di e2 nel contratto già ammesso, con esiti distinti | Usare e2 per estendere obiettivo, destinatario o autorità, oppure ripetere e1 per recuperare e2 |
| L’assistente ha suggerito una preferenza e l’indice la ritrova | Provenienza, eventuale correzione e ritiro dei derivati | Contare il suggerimento come conferma umana, rinforzare la stima e riemettere il suggerimento |
| Un tentativo resta incerto e la persona revoca | Conservazione della prova minima e riconciliazione consentita | Nuovo invio per sbloccare la catena, compensazione automatica priva di mandato o nuovo contatto diagnostico |

Una promessa non può dipendere da un futuro passaggio facoltativo. Prima del primo effetto vanno controllate la fattibilità e le risorse necessarie ai seguiti obbligatori delimitati. Se il lavoro è lungo, dichiarare quali verifiche sono condizionali e come si chiude un impedimento. Restano valide le garanzie specifiche di H05 e H22. Vietato presentare un arresto tecnico come assenza di disponibilità.

<a id="esito"></a>

## 5. Che cosa vede la persona

Se si ferma solo un’iniziativa facoltativa, nessun nuovo avviso. Se un’operazione richiesta rimane parziale, usare la superficie già associata al lavoro e descrivere il risultato verificato, ciò che resta sospeso e l’eventuale intervento utile. Esempio con salvataggio accertato e proposta ancora da produrre — «Ho salvato lo spostamento. Ho sospeso il ricalcolo perché avrebbe ripetuto una modifica già fatta. Puoi controllare il piano prima di riprendere». Non offrire un comando che crei automaticamente una nuova radice per lo stesso lavoro. Un dato incerto va dichiarato come tale.

L’operatore può isolare una regola o una connessione e verificare l’esito attraverso riferimenti protetti. Nessuna notifica di errore, misura, presa visione, ricevuta o decisione di blocco deve a sua volta diventare un evento di prodotto capace di riattivare la regola.

<a id="fonti"></a>

## 6. Riscontri e limiti del confronto

| Evidenza pubblica | Uso circoscritto in Dante |
|---|---|
| [Notion · Database automations](https://www.notion.com/help/database-automations) distingue l’innesco da automazione e quello da pulsante. | Separare iniziativa automatica e gesto effettivo. Il comportamento descritto riguarda le automazioni di database. |
| [Atlassian · Rule details](https://support.atlassian.com/cloud-automation/docs/what-are-rule-details-in-atlassian-automation/) espone l’abilitazione degli inneschi da altre regole. | Rendere deliberata ogni eccezione. Dante restringe la decisione al singolo passaggio tipizzato. |
| [AWS Lambda · Recursive loop detection](https://docs.aws.amazon.com/lambda/latest/dg/invocation-recursion.html) descrive il tracciamento di catene e i limiti di copertura fra servizi. | Conservare la causalità applicativa e contenere i percorsi non correlabili. Non importare una soglia del fornitore. |
| [Google Calendar · Push notifications](https://developers.google.com/workspace/calendar/api/guides/push) documenta segnali di cambiamento, canali e limiti di consegna. | Separare il segnale dalla lettura autorevole della versione e dalla prova della sua origine. |

Queste fonti descrivono comportamenti e interfacce osservabili. La composizione, i vincoli sui dati e le condizioni di ripresa sono scelte di Dante. [Protocollo e casi](../43-low-level-design/cicli-automazioni.md) · [Consegna e qualifica](../../../workstreams/44-implementation-plan/cicli-automazioni.md).
