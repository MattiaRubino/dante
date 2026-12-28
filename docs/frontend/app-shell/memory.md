# Conoscenza personale e memoria delle chat

**Orari salvati · D1.** [Separazione fra chat e dati personali](../../architecture/personal-knowledge/45-personal-knowledge-hld/02-decisioni.md#d1). La cancellazione di una chat lascia gestibili tutte le informazioni già salvate. Quando manca la fonte, il profilo indica «Chat di origine non disponibile». La correzione e la rimozione restano accessibili. [Verifiche richieste](../../architecture/personal-knowledge/46-personal-knowledge-lld/03-accettazione.md#d1). Le indicazioni seguenti descrivono il comportamento di destinazione salvo dove indicato.

Per il disegno della consultazione estesa vedere [45.10](../../architecture/personal-knowledge/45-personal-knowledge-hld/10-gestione.md) e [K39–42](../../architecture/personal-knowledge/46-personal-knowledge-lld/11-gestione.md). I filtri aggiuntivi e la selezione multipla sono rinviati per scelta del proprietario. Questa pagina descrive il comportamento del candidato.

[Home e chat](../home/chat.md) · [Controlli della memoria](../../architecture/ai/43-low-level-design/09-controllo.md#c09-13) · [Stato H09](../../workstreams/44-implementation-plan/registro.md#memoria-h09)

## Sincronizzazione con la chat

Un comando di memoria concluso segnala la rilettura con `X-Dante-Chat-Sync: memory`. Al recupero di una risposta persa vale `sync` di [chatTurnOutcome](../../architecture/ai/43-low-level-design/chat-home.md). La scheda aperta rilegge le preferenze della sessione corrente. Una modifica già avviata resta legata alla revisione, al fuso e, se necessario, alla settimana mostrati all’apertura. Se durante la modifica cambia la versione, il fuso, la settimana o l’efficacia del campo selezionato, la vecchia bozza non può essere inviata. «Ricarica memoria» riporta alla vista aggiornata, dove puoi scegliere di nuovo la voce se è ancora disponibile.

Se cambia un orario che stai correggendo, lo stesso avviso mostra «La tua modifica: 13:15» e «Ora salvato: 14:00». Il primo valore viene dalla bozza valida, il secondo dalla rilettura autorizzata. Se la voce è stata rimossa, entrambi spariscono. Vale anche per durata e fascia della stessa attività o serie. Non si confrontano attività omonime, contesti diversi, date programmate diverse o valori nascosti. Se il salvataggio riceve un conflitto prima del segnale, il Profilo rilegge senza inviare di nuovo la modifica. Durante la verifica o se la lettura fallisce il confronto resta nascosto.

Quando la chat segnala una modifica durante il primo caricamento, il Profilo interrompe la lettura precedente. Nelle altre schede con Home attiva nella stessa sessione, il canale della chat trasmette solo il segnale `memory`. Il destinatario rilegge i dati autorizzati senza ritrasmettere il segnale. La vista aperta aggiorna i dati anche quando torna visibile o si riconnette. Il confronto delle revisioni sul server rimane necessario anche se un segnale non arriva.

## Come funziona in chat

Puoi usare Dante senza mai aprire questa pagina. Se scrivi «Per Inglese preferisco 45 minuti la sera» e l’attività è identificata, Dante tiene conto di entrambi i dati dalla prima risposta. Se poi scrivi «Preferisco studiare la mattina» nello stesso contesto, cambia solo la fascia. Con due attività omonime e nessun riferimento certo, ti chiede quale intendi. Una citazione o un comando per l’agenda non basta a creare una preferenza.

Per gli orari, «Oggi mi sono alzato alle 9» riguarda un episodio. «Di solito mi sveglio alle 8» descrive un’abitudine diversa. Puoi correggerla in chat. Dante non apre finestre né invia notifiche per il salvataggio. Una deduzione da confermare, una cancellazione o un’azione sull’agenda hanno una decisione propria.

## Dove gestirla

**Account → Impostazioni → Memoria** gestisce le sintesi delle altre chat. Aprire questa voce non carica l’elenco delle informazioni personali.

**Account → Profilo → Conoscenza personale** mostra le informazioni della persona, le regole adottate e i comandi per correggere o rimuovere i dati. Puoi arrivarci anche dopo aver eliminato la conversazione. Le notifiche e i monitoraggi restano in [Notifiche](notifications.md).

In **Account → Profilo → Conoscenza personale**, «Cerca» trova le attività e le serie per nome anche oltre la pagina visibile. Puoi anche cercare l’etichetta di un orario, la sua condizione, l’ora o il nome di una deduzione. Titoli e messaggi delle chat non partecipano alla ricerca. Svuota il campo per tornare alla lista completa e ai comandi generali. La ricerca rimane separata da Impostazioni → Memoria e dalla chat.

Per ogni attività o serie la vista indica durata in minuti e fascia oraria, regola di base o eccezione, stato d’uso, origine, momento della registrazione ed eventuale scadenza con fuso. Una chat eliminata non è più disponibile come fonte. Un’attività ritirata resta identificabile per la rimozione e non partecipa alla personalizzazione. L’elenco mostra 25 voci per pagina. Se sono presenti serie, «Mostra altre voci» carica la pagina successiva. La chat riassume fino a 100 campi di attività, con indicazione di altri risultati. Una continuazione vale solo nella sessione e nella settimana della lettura iniziale. Se nel frattempo entra in vigore una preferenza o scade un’eccezione, anche in un altro fuso, il server richiede di rileggere dalla prima pagina. Il profilo rifiuta di unire pagine con revisioni, generazioni, fusi, scadenze settimanali o stati di pausa diversi.

Se una modifica fatta da un’altra finestra supera una bozza aperta, al termine della rilettura puoi usare la tastiera per ricaricare il Profilo. Il contenuto di una pagina interrotta non viene aggiunto alle voci già lette. Rimangono disponibili soltanto le categorie previste da Dante.

Se la risposta a un salvataggio si interrompe, il Profilo mostra «Sto verificando se la modifica è stata salvata» mentre controlla la richiesta originale. Non ripete la modifica. Se non riesce a verificarla, ricarica le informazioni prima di decidere di nuovo. Il controllo delle autorizzazioni salute riguarda solo la scelta ancora valida.

Se una preferenza ha un’eccezione attiva, vedi prima il valore che vale ora e subito sotto la regola di base per la stessa durata o fascia. Ogni comando continua ad agire sulla voce a cui appartiene.

Il cambio di account, di sessione o di sezione tra profilo e memoria delle chat chiude la bozza e l’eventuale conferma precedente. Una risposta tardiva della vecchia sessione non può ripopolare il nuovo editor. Anche lo stato di attesa e il messaggio di salvataggio appartengono alla sessione che ha avviato il comando. Un cambio di sessione lascia utilizzabili i comandi della nuova finestra.

Quando apri una conferma di rimozione con la tastiera, il focus parte da «Annulla». Tab e Maiusc+Tab restano sui comandi della conferma. Prima dell’invio, Esc annulla e torna al comando di partenza se la vista è ancora la stessa. Dopo la rimozione puoi ripartire da «Cerca». «Mostra altre attività» porta al primo titolo aggiunto all’elenco delle preferenze. La navigazione nel Profilo non cambia l’agenda.

Una preferenza di routine o evento ricorrente compare come **Serie · [titolo]**. Puoi cambiare o eliminare la preferenza anche dopo aver eliminato la chat. La voce dell’attività con lo stesso nome resta separata. Il calendario mantiene gli orari e le durate già fissati. Per una proposta di spostamento la fascia può aiutare a scegliere fra orari liberi. Puoi anche dichiarare la preferenza [in chat](../home/chat.md) dopo la creazione. Quando chiedi un orario per una sessione aggiuntiva, la durata salvata serve solo se ometti quella desiderata.

## Dichiarazioni, deduzioni e divieti

Dante valuta le nuove informazioni personali ordinarie senza chiederti di attivare la raccolta. Ogni informazione personale salvata rimane nel profilo anche se elimini la chat. Il contenuto occasionale resta nella conversazione. I divieti esistenti continuano a valere. Un’eventuale disattivazione precedente delle dichiarazioni è conservata come blocco della famiglia interessata. Nessun recupero retroattivo.

**Copertura attuale.** Gli orari abituali distinguono sveglia, alzata, colazione, pranzo, cena e ora di coricarsi. Una voce può valere in generale, a casa, in ufficio oppure in uno specifico giorno ricorrente della settimana. Ogni giorno ha una voce distinta. Per esempio, se modifichi «Pranzo del martedì», il pranzo del lunedì e quello in ufficio rimangono invariati. Il comando sul gruppo «Orari abituali» comprende tutti i giorni. Sono inoltre disponibili le preferenze e le fasce escluse per attività. Il riconoscimento di altre informazioni personali, comprese le categorie sensibili, richiede il rispettivo percorso di dominio.

- **Dichiarazioni** mostra tipo, condizione, orario e data. Il collegamento alla chat di origine compare solo se ancora disponibile e autorizzato. Per esempio «Sveglia · a casa · 09:00». Una nuova dichiarazione aggiorna soltanto il tipo e la condizione indicati. Puoi correggere l’orario o rimuovere la voce dopo conferma. La correzione resta anche se elimini la chat. Rimuovere la voce non ripristina il vecchio orario.
- **Deduzioni** mostra l’orario di pranzo comune quando le dichiarazioni su casa e ufficio concordano. «Non dedurlo più» conserva i due orari separati e impedisce di ricavare di nuovo l’orario comune, anche cambiando lingua.
- In **Deduzioni** puoi trovare una fascia per un’attività. Dante deve aver visto almeno 6 scelte concordi tra piani equivalenti in 3 settimane diverse negli ultimi 90 giorni, anche con l’ordine invertito. «Usa come preferenza» apre il riepilogo. La conferma salva solo la fascia di base, anche per le altre chat. Una preferenza già presente o una fascia vietata impediscono la proposta. Una scelta obbligata o un orario già in agenda non bastano. Se la deduzione cambia o viene ritirata mentre la stai valutando, il riepilogo lascia posto all’avviso di conflitto. Ricarica il Profilo per esaminare le proposte ancora disponibili.
- **Divieti** distingue «Orari abituali», «Preferenze di fascia oraria di attività e serie» e acquisti. Per correggere o eliminare una sola voce usa i comandi della voce. Il blocco di «Orari abituali» elimina dopo conferma tutti gli orari personali, compresi quelli condizionali. Se avevi già vietato alcuni tipi, puoi vedere quali sono e scegliere se estendere o rimuovere quei divieti.
- Per le **preferenze di fascia oraria di attività e serie**, «Non dedurlo più» blocca le deduzioni per tutte le attività. Puoi ancora dichiarare una preferenza. «Non memorizzare questo tipo di informazione» richiede conferma, cancella le preferenze di fascia di attività e serie, anche settimanali, e impedisce di salvarne altre. Durate e divieti espliciti come «mai la sera» restano intatti. La rimozione di un divieto richiede conferma e lascia fuori i dati esclusi in precedenza.

Un messaggio inviato durante la pausa delle sintesi resta escluso dalle sintesi successive anche dopo la riattivazione. La pausa non rimuove le dichiarazioni personali dirette.

Per consultare un messaggio serve un ramo accessibile. Per usare un dato salvato serve una voce personale valida e ammessa. «Isola chat» impedisce lo scambio di sintesi. La conoscenza personale resta disponibile anche fra due chat isolate. Ad esempio, se scrivi «In ufficio pranzo alle 12», puoi chiedere l’orario in un’altra chat. Dante controlla la voce nel profilo e usa solo l’orario pertinente. Un commento come «oggi è Capodanno» resta nella sua conversazione.

## Salute e autorizzazioni

**Disponibile sul candidato.** «Autorizzazioni salute» registra il consenso, la sospensione dell’uso, la riattivazione e la revoca confermata. La pagina rilegge la scelta dal server dopo la modifica. Se la versione è cambiata, ricaricare prima di decidere di nuovo. Il permesso non contiene dati sanitari. La [prova di ingresso](../../workstreams/44-implementation-plan/registro.md#f08-ingresso) usa un canale interno con dati sintetici. Il salvataggio da chat e la consultazione delle voci sanitarie nel profilo restano indisponibili agli utenti. In questa versione non inserire dati sanitari reali.

**Salvataggio delle informazioni, in sviluppo.** [D5](../../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5) prevede un consenso revocabile in Account → Profilo → Conoscenza personale per salvare le tue dichiarazioni sulla salute e considerare i vincoli nelle proposte pertinenti. Se lo concedi, Dante salva le dichiarazioni chiare senza chiedertelo ogni volta. Se il significato è incerto chiede un chiarimento. Prima di eliminare una voce chiede conferma. Puoi gestirla anche dopo aver eliminato la conversazione.

Senza consenso, il messaggio resta modificabile e la chat offre un collegamento alle autorizzazioni nel profilo. Se attivi la funzione, decidi tu se reinviare il messaggio. Nessuna acquisizione dalle conversazioni precedenti e nessun invio di questi dati ai modelli esterni.

In «Autorizzazioni salute» puoi sospendere l’uso mantenendo le voci già salvate. Durante la pausa Dante non aggiunge informazioni e non le usa per le proposte. Puoi riattivare l’uso in seguito. Se scegli la revoca con eliminazione definitiva, Dante ti mostra l’ambito prima di chiederti conferma. La scelta riguarda solo la conoscenza sanitaria.

## Fasce escluse per attività

In ogni attività, «Fascia esclusa» indica il divieto espresso in chat e quando è stato salvato. La notte va dalle 00 alle 06, la mattina dalle 06 alle 12, il pomeriggio dalle 12 alle 18, la sera dalle 18 a mezzanotte. Si usa il fuso dell’agenda. Nei piani settimanali basta un minuto nella fascia esclusa per scartare l’orario. Le preferenze di inizio incompatibili restano inattive. «Rimuovi» mostra l’attività e la fascia prima della conferma. La rimozione lascia intatte durata, eccezioni e altre fasce. Una preferenza ancora valida può tornare applicabile.

## Cambiare idea

Subito dopo aver dichiarato uno o più orari abituali, «Anzi, non salvare questo» ritira automaticamente gli orari appena salvati con quel messaggio e rimasti invariati. Se hai già corretto una voce nel Profilo, la correzione resta. Il messaggio resta nella chat. Una domanda, una citazione o un altro turno nel mezzo impediscono il ritiro implicito.

Per una preferenza adottata, «Per Inglese non preferisco più la sera, ora preferisco la mattina» sostituisce la sera con la mattina e mostra la variazione. Se non indichi una nuova fascia Dante propone di rimuovere soltanto quella di base. Durata ed eccezioni restano indipendenti.

Se oggi scrivi «Per Inglese preferisco 45 minuti la sera» e domani decidi di fare 30 minuti, puoi usare **Modifica** sulla durata e poi **Salva**, oppure scrivere «Per Inglese preferisco 30 minuti». In entrambi i casi la durata corrente diventa 30 e la sera rimane. Il valore precedente serve solo alla ricostruzione storica. Una conferma rimasta aperta prima della modifica non può ripristinarlo.

Puoi anche dire «Da lunedì preferisco studiare Inglese per 30 minuti». In **Conoscenza personale** trovi i 45 minuti attuali e i 30 minuti con la data di inizio e il fuso. Puoi usare **Modifica** o **Rimuovi** sulla voce datata. In chat puoi correggerla indicando la stessa data oppure scrivere «Annulla il cambio di durata per Inglese da lunedì». L’annullamento richiede conferma. La stessa regola vale per la fascia preferita.

Se Inglese è previsto solo il martedì, la nuova durata vale dalla proposta di martedì. La data non aggiunge una lezione il lunedì e non cambia gli impegni già fissati.

Se scrivi «Ricordati che per Inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina», Dante applica insieme la durata, la fascia di base e l’eccezione e le riassume nella risposta. Quando scade la settimana, torna la sera. Se il secondo periodo contiene una condizione non risolta, Dante non salva una parte della richiesta.

Un’eccezione «Questa settimana per Inglese preferisco al mattino» cambia solo la fascia fino al lunedì successivo escluso nel fuso dell’eccezione. Nel frattempo modificare la durata di base cambia anche quella ereditata. **Sospendi questa settimana** esclude il singolo campo fino al termine mostrato. Un campo sospeso resta privo di valore applicabile anche se esiste una base. Togliere l’eccezione riattiva l’eventuale base.

Se cambi fuso, la modifica di un’eccezione mantiene la data, l’ora di fine e il fuso che leggi sulla voce. Una nuova sospensione usa la scadenza indicata sul comando. Quando cambia la settimana o entra in vigore una modifica, il Profilo aperto richiede i dati aggiornati anche se nessuno ha salvato altre modifiche. I valori vengono riletti dal server.

Per escludere le preferenze da una singola lettura dell’agenda o da un confronto tra corsi, aggiungi alla domanda [«Ignora le mie preferenze per questa risposta»](../home/chat.md#preferenze-singola-risposta). Le regole salvate restano invariate.

Il comando in chat «Sospendi la memoria» sospende le sintesi e l’uso delle preferenze. Durante la pausa puoi consultare e rimuovere le preferenze, mentre il salvataggio di nuovi valori di preferenza è sospeso. I piani settimanali rispettano i divieti orari già registrati. Le dichiarazioni personali dirette restano disponibili, correggibili e soggette alle proprie esclusioni. «Riattiva memoria» rende nuovamente applicabili le preferenze rimaste valide.

## Eliminare

Per le voci già adottate, ogni cancellazione mostra il perimetro e richiede conferma. Annullare lascia i valori invariati. Il ripensamento immediato sulla dichiarazione appena fatta segue il caso descritto in [Cambiare idea](#cambiare-idea).

| Comando | Cosa elimina |
|---|---|
| Rimuovi | Per la voce attuale elimina il campo scelto e le sue versioni precedenti. Per una voce futura elimina solo il cambio a quella data e le sue correzioni. Le eccezioni autonome e gli altri cambi programmati restano validi. |
| Dimentica attività oppure «Dimentica Inglese» in chat | Tutte le preferenze dell’attività, compresi divieti orari, eccezioni, cambi programmati, versioni superate e legami di provenienza. L’attività resta in calendario. |
| Dimentica preferenze della serie | Dopo conferma rimuove le preferenze e le versioni della sola serie indicata. La serie resta in calendario. |
| Dimentica tutte le informazioni personali elencate | Le stesse informazioni per ogni attività e serie dell’account, incluse le pagine non ancora caricate, e le dichiarazioni elencate con le relative correzioni. Restano i permessi e i divieti di memorizzazione e deduzione. I divieti orari delle attività vengono eliminati. |

Restano separati cronologia dei messaggi, dati Temporal, monitoraggi confermati e ricevute tecniche prive dei valori. Per eliminare i messaggi occorre eliminare la chat. Eliminare soltanto la chat toglie i riferimenti alla conversazione e alle copie che ne dipendono. Tutte le informazioni personali salvate rimangono gestibili, incluse dichiarazioni e correzioni.

Se la memoria cambia altrove, la vista richiede una nuova lettura. In caso di esito incerto controllare lo stato corrente prima di ripetere una modifica. Nessun apprendimento automatico da discussioni, notifiche, bozze o risposte generate.
