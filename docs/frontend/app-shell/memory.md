# Memoria nelle impostazioni

[Home e chat](../home/chat.md) · [Controlli della memoria](../../architecture/ai/43-low-level-design/09-controllo.md#c09-13) · [Esito B08](../../workstreams/44-implementation-plan/registro.md#esito-b08)

## Sincronizzazione con la chat

Un comando di memoria concluso segnala la rilettura con `X-Dante-Chat-Sync: memory`. Al recupero di una risposta persa vale `sync` di [chatTurnOutcome](../../architecture/ai/43-low-level-design/chat-home.md). La scheda aperta rilegge le preferenze della sessione corrente. Una modifica già avviata resta legata alla revisione, al fuso e, se necessario, alla settimana mostrati all’apertura. Un aggiornamento concorrente non sposta automaticamente la conferma sulla nuova versione.

## Dove gestirla

**Account → Impostazioni → Memoria** è la vista privata delle preferenze confermate per le proprie attività. Si raggiunge anche dopo aver eliminato la conversazione. La voce separata **Assistente AI** continua a mostrare le altre opzioni in anteprima. Le notifiche e i monitoraggi restano in [Notifiche](notifications.md).

Per ogni attività la vista indica durata in minuti e fascia oraria, regola di base o eccezione, stato d’uso, origine, momento della conferma ed eventuale scadenza con fuso. Una chat eliminata non è più disponibile come fonte. Un’attività ritirata resta identificabile per la rimozione e non partecipa alla personalizzazione. L’elenco mostra 25 attività per pagina e permette di caricare le successive. La chat riassume fino a 100 campi, con indicazione di altri risultati.

## Cambiare idea

Se oggi confermi «Per Inglese preferisco 45 minuti la sera» e domani decidi di fare 30 minuti, puoi usare **Modifica** sulla durata e poi **Salva**, oppure scrivere «Per Inglese preferisco 30 minuti» e confermare la nuova proposta. In entrambi i casi la durata corrente diventa 30 e la sera rimane. Il valore precedente serve solo alla ricostruzione storica. Una conferma rimasta aperta prima della modifica non può ripristinarlo.

Se scrivi «Ricordati che per Inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina», Dante mostra un solo riepilogo. La conferma salva insieme la durata, la fascia di base e l’eccezione. Quando scade la settimana, torna la sera. Se il secondo periodo contiene una condizione non risolta, Dante non salva una parte della richiesta.

Un’eccezione «Questa settimana per Inglese preferisco al mattino» cambia solo la fascia fino al lunedì successivo escluso nel fuso dell’eccezione. Nel frattempo modificare la durata di base cambia anche quella ereditata. **Sospendi questa settimana** esclude il singolo campo fino al termine mostrato. Un campo sospeso resta privo di valore applicabile anche se esiste una base. Togliere l’eccezione riattiva l’eventuale base.

Per escludere le preferenze da una singola lettura dell’agenda o da un confronto tra corsi, aggiungi alla domanda [«Ignora le mie preferenze per questa risposta»](../home/chat.md#preferenze-singola-risposta). Le regole salvate restano invariate.

**Metti in pausa** impedisce l’uso delle preferenze e il salvataggio di nuovi valori. Permette ancora di consultarli e cancellarli. **Riattiva memoria** rende nuovamente applicabili le scelte rimaste valide. La pausa non importa conversazioni precedenti.

## Eliminare

Ogni cancellazione mostra il perimetro e richiede conferma. Annullare lascia i valori invariati.

| Comando | Cosa elimina |
|---|---|
| Rimuovi | Il campo scelto al livello indicato e le sue versioni precedenti. Un’eccezione autonoma resta valida se si rimuove la base. |
| Dimentica attività oppure «Dimentica Inglese» in chat | Tutte le preferenze dell’attività, comprese eccezioni, versioni superate e legami di provenienza. L’attività resta in calendario. |
| Dimentica tutta la memoria | Le stesse informazioni per ogni attività dell’account, incluse le pagine non ancora caricate. |

Restano separati cronologia dei messaggi, dati Temporal, monitoraggi confermati e ricevute tecniche prive dei valori. Per eliminare i messaggi occorre eliminare la chat. Eliminare soltanto la chat toglie i riferimenti alla conversazione e alle copie che ne dipendono. Una preferenza confermata autonomamente rimane gestibile.

Se la memoria cambia altrove, la vista richiede una nuova lettura. In caso di esito incerto controllare lo stato corrente prima di ripetere una modifica. L’ambito B08 locale comprende le sole preferenze esplicite delle attività. Nessun apprendimento automatico da discussioni, notifiche, bozze o risposte generate.
