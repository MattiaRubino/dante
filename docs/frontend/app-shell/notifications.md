# Notifiche globali

**Decisione di prodotto · 23 dicembre 2026 · H05 / B07.** Questo è il riferimento di interfaccia per il «pannello privato» di [42](../../architecture/ai/42-high-level-design/05-lavoro.md) e [43](../../architecture/ai/43-low-level-design/05-contratti.md). La [barra globale](p1-global-app-shell.md) ospita una campanella fra launcher e account. Lo stesso centro è raggiungibile da Home, Mondi e Oggi, anche senza una conversazione aperta. Escape o Chiudi restituiscono il controllo alla pagina.

**Confine con la Home.** La campanella raccoglie gli avvisi richiesti e i relativi incarichi. [Per te e In evidenza](../home/suggestions.md#superfici) ospitano le iniziative facoltative. Rinvii, scarti e rotazione delle proposte lasciano invariati contatore e monitoraggi. Per regolare i temi usare [Impostazioni → Suggerimenti](../home/suggestions.md#impostazioni).

| Sezione | Cosa vede e può fare il titolare |
|---|---|
| Notifiche | Una sola scheda per avviso pubblicato. Per la disponibilità l’apertura mostra finestra, fuso, ora della verifica e carattere storico. «Verifica ora» legge di nuovo il calendario e presenta un risultato distinto. Nessuno spazio viene prenotato. |
| Monitoraggi | Proposte da confermare e incarichi attivi. Per ogni incarico mostra condizioni, termine, ultima verifica valida, prossima verifica se prevista, controlli saltati o inconcludenti ed eventuali difficoltà. Permette di cambiare il termine o interrompere. |
| Cronologia | Esiti conclusi, inclusa l’avvenuta pubblicazione. L’avviso rimane in Notifiche in un solo esemplare. |

<a id="spostamento"></a>

## Spostamento confermato

**Decisione del proprietario · 23 dicembre 2026.** Per una [singola occorrenza](../home/chat.md#occorrenza) l’esito ordinario è «Fatto» in chat. Anche «avvisami quando hai fatto» resta in chat. Solo la richiesta esplicita di una notifica o di un alert aggiunge una ricevuta privata dopo la conferma. Dopo lo spostamento il server tenta subito di depositare la ricevuta, anche senza aprire la campanella. Se il deposito rimane in sospeso, il contatore o l’elenco lo riprendono con una sessione valida fino al nuovo inizio escluso. L’anteprima segnala il termine. Una mancata pubblicazione non annulla lo spostamento.

La scheda **Spostamento confermato** mostra all’apertura data, orario confermato e fuso, senza il titolo privato. Attesta l’operazione già riuscita. Non avvia controlli periodici. Segue la stessa regola di conteggio e prima apertura degli altri avvisi. [Verifiche](../../workstreams/44-implementation-plan/registro.md#esito-b11).

## Dalla domanda al controllo

1. La [chat Home](../home/chat.md) risponde alla domanda sulla disponibilità continua nel calendario DANTE personale. Se c’è già spazio, l’incarico condizionale non parte. Un dato incompleto non dimostra l’assenza di spazio.
2. Dopo un’assenza verificata, il titolare apre **Notifiche → Monitoraggi**. Prima della conferma legge fascia, durata continua, zona, frequenza di **15 minuti**, termine esclusivo e impegno a pubblicare qui al massimo un avviso al primo riscontro utile. La frequenza riguarda i monitoraggi del calendario. La pubblicazione e la lettura entro il termine non sono garantite.
3. Solo **Conferma monitoraggio** autorizza il servizio a rivalutare condizione, proposta corrente, diritti, capacità e tempo residuo. Aprire il centro o ricaricare il turno non dà consenso. La proposta decade se il turno perde la posizione corrente, la conversazione è ritirata o il servizio non può più verificare l’autorizzazione di origine. Una vecchia proposta non può riattivare un monitoraggio già fermato. Un incarico accettato è indipendente dalla chat. Per fermarlo usare Monitoraggi anche dopo aver eliminato la conversazione.
4. La prima verifica è a 15 minuti dall’ammissione. Alle 12 con termine alle 14 sono ammessi sette controlli, dalle 12.15 alle 13.45. Una modifica del termine usa la zona dell’incarico e conserva la griglia. Un’ora ambigua o inesistente richiede correzione. La scadenza blocca nuove pubblicazioni. Un arresto non cancella una pubblicazione già conclusa.

<a id="rifiuto-capacita"></a>

### Rifiuto all’attivazione

Se al momento della conferma mancano le risorse per eseguire il numero di controlli richiesto, il servizio rifiuta l’incarico. La lettura iniziale resta nella chat. Per il rifiuto esplicito di capacità (409 `watch.capacity`), Monitoraggi mostra il messaggio approvato nella lingua corrente.

- Italiano — «Monitoraggio non attivato. Non posso garantire il numero di controlli richiesto. Non riceverai avvisi per questa richiesta.»
- Inglese — «Monitoring was not activated. I can’t guarantee the requested number of checks. You won’t receive alerts for this request.»

Una risposta persa lascia l’esito incerto e comporta una rilettura dello stato. Il rifiuto di una modifica al termine non rende inattivo il monitoraggio esistente.

## Conteggio e confini

Il permesso di mostrare una scheda viene ricontrollato prima della consegna. In caso di ritiro spariscono la scheda, il riferimento nella ricevuta della chat e il contributo al contatore. Un’apertura respinta lascia invariato il dato di lettura. Il titolare ancora autorizzato al controllo può consultare lo stato storico dell’incarico. Una risposta tardiva non sostituisce la revisione corrente. Prima di ulteriori comandi il centro rilegge gli incarichi.

La campanella conta le schede visibili senza prima apertura. **Solo aprire la singola scheda la segna come letta.** Consultare l’elenco, la cronologia o il contatore lascia invariato il dato. Le sessioni dello stesso titolare rileggono lo stesso stato dal server. Aperture ripetute conservano il primo istante. Se una scheda viene aperta in un’altra sessione mentre il conteggio attende l’accesso, il server tiene conto dell’apertura già registrata. Il dato attesta l’apertura, senza inferire comprensione, preferenze o disinteresse.

Gli incarichi sono ordinati dal più recente per data di creazione, con identificativo come criterio a parità di data. L’elenco e il dettaglio riportano la prima verifica ancora dovuta. Dopo un cambio di termine i controlli saltati si contano una volta per posizione della griglia. Un controllo dall’esito incerto resta distinto da una verifica saltata.

Le richieste usano il [client generato](../../../packages/api-client/src/index.ts), sessione, CSRF e riferimenti opachi. I dati della vista restano in memoria per identità e sessione. In caso di risposta incerta si rilegge lo stato. Il [servizio](../../../apps/backend/src/dante/modules/watches/api.py) valida il titolare e la revisione. Il [worker](../../../apps/backend/src/dante/modules/watches/runtime.py) richiede autorità indipendente fornita dall’host. Senza i prerequisiti il server non promette nuovi controlli. Nessun invio esterno, iniziativa spontanea o modifica del calendario.

[Stato di verifica e limiti del candidato](../../workstreams/44-implementation-plan/registro.md#centro-notifiche) · [Implementazione della barra](../../../apps/web/src/app-shell/ui/notifications.tsx)
