# H24 · Continuità, ripristino e servizio ridotto

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-stato) · [Contratti](../43-low-level-design/24-recupero.md) · [Fonti](23-26-evidenze.md#h24) · [Scenari](../43-low-level-design/23-26-accettazione.md#ac24) · [Revisione](../43-low-level-design/23-26-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** La disponibilità si dichiara per capacità e per insieme di dati verificato. Un database che risponde può contenere una sessione revocata, una chat ritirata, una lezione superata e un messaggio già partito che appare ancora da inviare. Il principio di H24 è poter riaprire ciò che è dimostrabile, mantenendo isolato il resto e rendendo visibile il limite.

## Quattro problemi diversi

| Evento | Prima domanda | Risposta e confine |
|---|---|---|
| Cade il processo, l’archivio integro conserva tutta la storia | Esiste un tentativo con possibile uscita? | H16 recupera il lavoro scaduto, legge la ricevuta e riconcilia gli ignoti. Nessun ripristino del database. |
| Provider o motore indisponibile | La parte residua ha senso da sola? | Proseguire con operazioni native indipendenti. Nessuna scorciatoia verso un altro destinatario. H18 e H22 governano un eventuale percorso già ammesso. |
| Perso il nodo, promossa una replica | Qual è l’ultimo commit effettivamente disponibile e chi può ancora scrivere? | Isolare il vecchio primario e i suoi esecutori. Dimostrare continuità oppure trattare il divario come perdita di storia. |
| Errore logico, corruzione, perdita del sito o copia antecedente | Quali fatti successivi devono sopravvivere al ritorno indietro? | Ricostruzione isolata e controllo di ogni famiglia. Una replica può aver copiato lo stesso errore. Un recupero al secondo precedente può perdere operazioni corrette anche di altri utenti. |

Una sola lezione corrotta suggerisce una copia laterale per ricostruire le prove, seguita da correzione puntuale tramite il proprietario sul presente. Riportare l’intera installazione a ieri per correggere quel record comprometterebbe tutto ciò che è avvenuto dopo. La copia laterale è soggetta agli stessi vincoli di ritiro, accesso e distruzione.

Il [controllo del perimetro](../43-low-level-design/24-recupero.md#c24-01) usa la generazione della capacità interessata. Se la generazione o la separazione fra i titolari non sono dimostrabili, sospendere l'intero insieme potenzialmente colpito. La prova della ricostruzione fisica e quella dell'autorizzazione a ripartire restano distinte.

## La scelta per Dante

Resta il server con PostgreSQL, monolite modulare e processi separabili. Sul PC si sviluppa. La continuità di produzione dipenderà dalla sistemazione del server, dalle copie fuori dal medesimo dominio di guasto, dalle chiavi recuperabili e dalle prove sulla configurazione reale. Sfrutterei pgBackRest e il percorso di recupero già studiato. La replica interviene se i tempi misurati lo richiedono. Un secondo motore per i job non risolve la perdita di una ricevuta esterna.

**Tre tipi di prova con durate diverse.**

1. Copia fisica coerente, WAL, versione del software, configurazione, chiavi e oggetti referenziati consentono di ricostruire uno stato. La catena di recupero del database da sola non contiene tutti gli oggetti o la configurazione.
2. Una protezione indipendente conserva il minimo per impedire la ricomparsa di dati, poteri e invii. La proposta estende il principio del registro di soppressione di Dante. Identità opache, ambito, operazione, stato, ordine e copertura verificabili. Vietato copiare il testo della chat, la risposta del modello o i dati di calendario in un secondo archivio per sicurezza.
3. Il proprietario dell’effetto, il servizio di consegna o il fornitore di consumi possono confermare cosa è realmente accaduto. Il registro del punto 2 può bastare a interdire una ripetizione pur senza dimostrare l’esito. Se manca una prova positiva il risultato resta non determinato.

**Decisione con costo esplicito.** Per garantire la sopravvivenza di un divieto già confermato occorre una prova indipendente prima del riscontro definitivo, oppure una fonte esterna esaustiva e aggiornata da poter interrogare al recupero. Per un’uscita irreversibile serve una traccia protetta del possibile invio prima di varcare il confine, oppure riconciliazione equivalente già garantita. Un’esportazione asincrona a fine giornata lascia una finestra scoperta. Se si sceglie una soluzione più economica con quella finestra, si accetta di sospendere l’intero perimetro potenzialmente colpito fino a verifica. Non è lecito promettere recupero automatico selettivo nelle due configurazioni allo stesso modo.

## Quanto servizio resta utilizzabile

| Dipendenza degradata | Funzione ancora sensata | Impegno da sospendere | Indicazione per la persona |
|---|---|---|---|
| Solo inferenza | Agenda, comandi espliciti già nativi e lettura delle ricevute autorizzate | Nuova interpretazione, stima o revisione necessaria | «Puoi modificare la lezione dall’agenda. Non ho elaborato la richiesta.» |
| Indice ricostruibile | Accedere all’identità esatta autorizzata, quand’è sufficiente | Conclusioni di completezza o assenza da ricerca incompleta | «Ho verificato questa lezione. La ricerca nelle altre fonti è parziale.» |
| Fonte esterna o delta incompleto | Mostrare dati locali con data e perimetro leciti | Promettere disponibilità complessiva o eseguire un “solo se libero” dipendente dalla fonte | «Non riesco a verificare quel calendario.» |
| Canale di avviso | Mostrare l’esito dell’operazione già provata | Cambiare canale, avvisare fuori finestra o ripetere un invio ignoto | «Lo spostamento risulta registrato. Sto verificando l’avviso.» |
| Contabilità o capacità | Funzioni indipendenti a costo consentito e risorse protette per arresti, revoche e riscontri | Inferenze onerose di cui non si può limitare il rischio | «L’elaborazione aggiuntiva è sospesa.» |
| Identità, accesso o ritiri non verificabili | Stato generico del servizio, canale di recupero identità separato | Anche sola lettura dei contenuti colpiti, anteprime e cache | «Questi dati non sono disponibili durante il recupero.» |

Una bozza è ammessa solo se esiste un percorso di salvataggio sicuro, esplicito e riconoscibile. Una richiesta digitata durante un guasto non diventa un ordine da eseguire al ritorno del servizio. Una revoca deve poter chiudere l’accesso prima di ogni tentativo di smaltire la coda.

## Perdita e tempo di riapertura

Separare il punto obiettivo di ripristino (RPO) dal tempo obiettivo per riavere una funzione utilizzabile (RTO). I [requisiti di Dante](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/requirements/nonfunctional-multidevice-recovery.md#L86-L98) non forniscono qui valori di produzione qualificati. Proporre secondi precisi ora maschererebbe il rischio. Fissiamo cosa misurare e cosa fare se l’obiettivo manca.

| Famiglia | Limite logico all’apertura | Misura da qualificare e ordine |
|---|---|---|
| Identità, ritiri e revoche | Nessuna riabilitazione implicita. Copertura fino alla nuova presa di controllo o perimetro chiuso | Primo tempo di interdizione, poi tempo di accesso verificato. |
| Dati adottati, serie, sessioni e ricevute | Rendere esplicito l’eventuale divario di storia. Scritture solo sulle basi stabilizzate | Ultimo commit verificabile per proprietario, tempo alla lettura affidabile e alla prima scrittura valida. |
| Avvisi, prenotazioni economiche e uscite | Nessuna ripetizione automatica di conseguenza incerta | Tempo per riclassificare ogni tentativo, esposizione massima ancora aperta e finestre perse. |
| Memoria, preferenze, materiali derivati | Derivazioni solo da fonti correnti e consentite. Distinguere scelte esplicite da stime ricostruibili | Età delle fonti utilizzabili, copertura e tempo di ricostruzione per scopo. |
| Telemetria facoltativa | Perdita dichiarata, segnali insufficienti bloccano promozioni che ne dipendono | Intervallo senza copertura e primo riscontro indipendente. |

Per ogni obiettivo futuro servono volume, sito perso, banda effettiva, tempo di reperimento chiavi, durata di riproduzione WAL, arretrato e capacità riservata per la verifica. Un obiettivo sotto il tempo minimo per ricostruire i dati motiva una replica o una diversa promessa di servizio. Il tempo di riconciliazione con un terzo non ha un limite garantito senza un accordo con quel terzo.

## Il caso del sabato dopo una perdita

Se il server si riavvia sullo stato corrente, e1 ha una ricevuta e il pannello riprende e2 una sola volta nei limiti del mandato. Se la copia precede e1, l’orario delle 10 può essere soltanto il passato ricostruito. Una foto della card alle 11.30 aiuta a indagare. Non autorizza una modifica, non prova lo stato attuale e non ripristina la chat. Il [contratto di recupero](../43-low-level-design/24-recupero.md#c24-08) distingue le combinazioni possibili, compreso il caso in cui non si possa più stabilire la verità completa.
