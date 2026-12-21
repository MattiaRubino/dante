# 35 · Quando intervenire, quando tacere e come cambiare idea

21 dicembre 2026 · Ricerca esterna e lettura statica · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


**Sintesi.** Prima di generare testo bisogna capire se esiste un fatto nuovo, se è ancora pertinente e se la persona può trarne un beneficio adesso. Il permesso di leggere, il permesso di suggerire, quello di interrompere e quello di agire rimangono distinti. Questa pagina collega [apprendimento](32-personal-adaptation.md), [qualità delle evidenze](33-preference-evidence.md) e [meccanismi di iniziativa](34-proactive-assistants.md). Non introduce comportamenti approvati.

## 1. Il momento giusto è un problema indipendente

[Microsoft Research, Oasis](https://www.microsoft.com/en-us/research/publication/oasis-a-framework-for-linking-notification-delivery-to-the-perceptual-structure-of-goal-directed-tasks/) studia la consegna delle notifiche in rapporto alla struttura percepibile di un'attività. L'architettura separa il riconoscimento di passaggi del lavoro dalle regole che decidono la consegna. L'implicazione è che un suggerimento utile può arrivare in un momento sbagliato. La fine di una sessione è un indizio per un eventuale rinvio. Non prova che la persona sia libera. Un passaggio fra due attività può essere il momento più impegnativo della giornata.

Un [preprint sulla proattività con contesto longitudinale](https://arxiv.org/abs/2602.04482) separa esplicitamente previsione del momento e generazione del contenuto. Gli autori riportano oltre 28.000 eventi da più di 500 ore di sessioni e sottolineano che gli eventi reali tendono a concentrarsi in raffiche. Per un'app di agenda questo suggerisce attenzione alle correzioni ravvicinate, senza assumere che sia necessario osservare lo schermo o raccogliere segnali aggiuntivi.

[HeartSteps, studio micro-randomizzato](https://pmc.ncbi.nlm.nih.gov/articles/PMC6401341/) offre un esempio della differenza fra effetto iniziale ed effetto sostenuto. Per sei settimane, con 44 adulti e fino a cinque occasioni al giorno, il lavoro considera i passi nella mezz'ora successiva. Nella media di tutte le categorie il vantaggio stimato è del 14% con p = 0,06. Per i soli suggerimenti di camminata è del 24% con p = 0,02. L'effetto osservato diminuisce nel tempo. I risultati riguardano quella popolazione, quelle proposte e quella misura. Non indicano una frequenza ottimale per messaggi di produttività e non consentono di attribuire il calo a una sola causa. Mostrano perché l'utilità iniziale non vada proiettata indefinitamente nel futuro.

## 2. Un percorso decisionale con uscite esplicite

| Domanda | Informazione richiesta | Se manca o è negativa |
|---|---|---|
| Perché si sta valutando un intervento? | Richiesta programmata, variazione osservata o opportunità facoltativa | Non trasformare vecchie conversazioni in incarichi aperti |
| È ancora consentito? | Proprietario, finalità, consenso, stato dell'incarico e canale | Fermare i passaggi dipendenti da accessi revocati |
| Che cosa è cambiato? | Oggetto, revisione, stato precedente e impatto netto | Scartare il duplicato o aggiornare una scheda esistente |
| La fonte è disponibile? | Copertura, orario di lettura, eventuali errori | Distinguere ignoto da assenza di problemi |
| Esiste una decisione utile? | Azione possibile, alternativa, costo dell'attesa | Evitare richieste senza un passo praticabile |
| Quanto può aspettare? | Scadenza effettiva, tempo necessario per reagire e prossimo momento utile | Preferire visita o riepilogo quando il ritardo non danneggia |
| Come consegnare? | Stato dei canali, silenzio scelto, sensibilità del testo, destinatario | Ridurre il dettaglio o trattenere il contenuto |
| È ancora vero alla consegna? | Ultima revisione, azioni già svolte, disponibilità aggiornata | Ritirare o sostituire la proposta |
| Cosa è successo dopo? | Esito tecnico, interazione e risultato effettivo | Non etichettare automaticamente il silenzio come disinteresse |

Non tutte le righe richiedono un modello. La presenza di un conflitto fra intervalli, di una revisione nuova o di una revoca può spesso essere determinata con dati strutturati. Il modello diventa interessante quando serve interpretare il motivo di un cambiamento, proporre alternative ragionate o spiegare un compromesso.

## 3. Quattro esiti utili e due stati tecnici che l'utente potrebbe non vedere

- **Silenzio deliberato.** Il cambiamento è già risolto, irrilevante o escluso. Non occorre produrre una scheda per giustificare ogni controllo.
- **Suggerimento alla prossima visita.** Un andamento merita una domanda senza urgenza. Per esempio, tre lezioni recentemente interrotte potrebbero giustificare l'offerta di blocchi più brevi. Non dimostrano che la persona abbia perso interesse.
- **Riepilogo.** Più questioni correlate si possono affrontare insieme. Un riepilogo esplicitamente richiesto può dire che non risultano variazioni se la copertura è completa.
- **Avviso tempestivo.** La possibilità di intervenire rischia di svanire prima della prossima visita. La richiesta dell'utente, le impostazioni e il canale restano vincolanti. La semplice presenza di una sovrapposizione lontana non basta.
- **Controllo non eseguito.** Mancava lavoro utile, una dipendenza locale era indisponibile o l'incarico risultava sospeso. I tre motivi hanno implicazioni differenti.
- **Controllo fallito o parziale.** Una fonte non ha risposto oppure il risultato non è verificabile. Occorre evitare una rassicurazione falsa. Per un servizio richiesto, può diventare rilevante segnalarne l'indisponibilità.

L'esecuzione di una modifica costituisce un'altra dimensione. Una persona può autorizzare lo spostamento automatico di un blocco flessibile senza desiderare notifiche ripetute. Può anche chiedere un avviso immediato per ogni cambio di sede senza autorizzare l'assistente a modificare il calendario.

## 4. Caso integrato, dalla memoria alla decisione

Scenario esplicativo, senza esecuzione. Una persona preferisce studiare inglese per 45 minuti la sera. Questa settimana ha chiesto il mattino e ha fissato una lezione venerdì. Il calendario segnala prima un conflitto, poi due modifiche successive.

| Momento | Interpretazione supportata | Conseguenza ragionata |
|---|---|---|
| Lunedì | L'eccezione riguarda la fascia, la durata resta valida | Non riscrivere il profilo generale |
| Martedì | La lezione coincide con un altro impegno | Rileggere i due oggetti e preparare possibilità solo se utili |
| Pochi istanti dopo | Arrivano modifiche a titolo e stanza | Conservare l'identità dell'incidente, rivalutare l'impatto effettivo |
| Durante una sessione attiva | Il conflitto è ancora lontano | Attendere una superficie meno invasiva se compatibile con le istruzioni |
| Prima del riepilogo | Il docente ha già risolto l'incastro | Ritirare il suggerimento superato. Conservare il cambio di stanza solo se pertinente |
| Venerdì | Non c'è ancora una registrazione | L'esito rimane sconosciuto. La persona potrebbe registrarlo dopo |
| Settimana successiva | L'eccezione è scaduta | Torna la fascia serale senza dedurre una nuova abitudine mattutina |
| Successivamente | L'utente dice «avvisami solo se manca meno di un giorno» | Modificare la politica di intervento nel suo perimetro, senza alterare la preferenza di studio |

Se nel frattempo il calendario diventa inaccessibile, l'ultima lettura non permette di dire che il conflitto si sia risolto. Se il suggerimento era già stato inviato, la correzione va valutata in base alla possibilità che la persona agisca ancora sull'informazione superata. Inviare ogni passaggio tecnico genererebbe una seconda serie di interruzioni.

## 5. Consegna e continuità

I [canali Android](https://developer.android.com/develop/ui/compose/notifications/channels) lasciano all'utente il controllo del comportamento delle notifiche. Il [raffreddamento delle notifiche](https://developer.android.com/develop/ui/compose/notifications) può attenuare gli avvisi ripetuti. Su Apple il [livello di interruzione](https://developer.apple.com/documentation/usernotifications/unnotificationinterruptionlevel/timesensitive) distingue anche notifiche sensibili al tempo con controlli della persona. Sono proprietà della consegna. Non sostituiscono la decisione a monte sull'opportunità dell'intervento. Un messaggio duplicato già attenuato resta un duplicato.

Un telefono bloccato può ricevere una frase minima e mostrare il dettaglio soltanto nella superficie autorizzata. Se la persona risolve il problema dal computer, una scheda sul telefono dovrebbe riaprire lo stato corrente. La conferma di consegna tecnica non prova che l'utente abbia letto, apprezzato o seguito il consiglio.

Per evitare apprendimento circolare distinguere invio tentato, recapito quando osservabile, apertura, rifiuto esplicito, azione manuale e risultato. Se l'utente corregge l'orario, l'aggiornamento riguarda il piano. Se sceglie “solo nel riepilogo”, riguarda l'interruzione. Se ritira il permesso di usare la fonte, riguarda ogni lavoro che ne dipende.

## 6. Cosa possiamo concludere e cosa resta da definire

**Base documentata.** Gli assistenti e i calendari confrontati espongono memoria, programmazione, monitoraggio, anteprima e automazioni come capacità separabili. I progetti pubblici mostrano meccanismi per conservare stato, evitare lavoro, distinguere silenzio ed errore e coordinare esecuzioni concorrenti. Gli studi distinguono rilevanza, momento, utilità in diminuzione e aggiornamento delle preferenze.

**Ipotesi di sintesi.** Tenere separati tre tipi di conoscenza. La prima riguarda la persona e i suoi vincoli. La seconda riguarda i risultati osservati di compiti specifici. La terza riguarda quando e come la persona desidera assistenza. Un medesimo episodio può essere rilevante per uno di questi aspetti e irrilevante per gli altri.

**Decisioni aperte per la discussione.** Quali deduzioni possono modificare soltanto l'ordine dei consigli? Quali devono rimanere visibili e richiedere conferma? Quali segnali consentono una proposta spontanea? Quali tipi di comunicazione possono interrompere una sessione? Quanto deve durare un suggerimento ignorato? Come riconoscere una preferenza stagionale che tornerà utile più avanti? Quale parte della spiegazione deve restare accessibile dopo una revoca?

Queste domande precedono la scelta di modelli, pesi statistici e soglie. Restano fuori l'implementazione, l'esecuzione di esperimenti, l'addestramento e le decisioni definitive di prodotto.
