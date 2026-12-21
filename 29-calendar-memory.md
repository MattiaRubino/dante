# 29 · Cosa ricordano i calendari e cosa ricalcolano

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


La distinzione più utile emerge quando lo stesso prodotto dispone di chat, preferenze e automazioni. Una memoria può orientare una proposta futura. Un'abitudine configurata può riservare tempo. Un evento può occupare uno spazio. Una registrazione può attestare un'esecuzione. Confondere questi livelli produce errori anche se il linguaggio è stato interpretato alla perfezione.

## 1. Reclaim 2.0 · memoria, revisione e automazioni

La [guida ufficiale a Reclaim Chat](https://help.reclaim.ai/en/articles/17124965-reclaim-chat-overview-ai-assistant-for-your-calendar) descrive un assistente che riceve precisazioni durante il dialogo, analizza problemi della settimana e conserva istruzioni esplicite chiamate Memories. L'utente può consultarle ed eliminarle dal segnalibro della chat. Il caso illustrato nella guida riguarda gli inviti del responsabile. Anche una formulazione assoluta come «accetta sempre» guida il suggerimento, senza produrre l'accettazione automatica.

Il riferimento a un ruolo come «il mio responsabile» ha una dipendenza specifica. La guida richiede i dati organizzativi forniti tramite SCIM per risolvere questi rapporti. In assenza della struttura servono nome o email. Un testo perfettamente riconosciuto può dunque essere inutilizzabile finché manca una relazione verificabile. Memorizzare il nome attuale al posto del ruolo porterebbe a rivolgersi alla persona sbagliata dopo una riorganizzazione.

### Dalla proposta al calendario

1. Reclaim può riesaminare di notte gli impegni futuri, individuando conflitti, inviti senza risposta, link mancanti o partecipanti indisponibili. Il riepilogo può arrivare via email o Slack. Aprendolo si torna ai suggerimenti nella chat.
2. Le modifiche proposte dalla chat entrano in Preview Mode. La [FAQ della versione 2.0](https://help.reclaim.ai/en/articles/15280604-reclaim-2-0-faq) precisa che le automazioni abilitate operano sulla vista di anteprima e che il calendario reale continua a sincronizzarsi. Diventa visibile anche l'effetto sulle altre collocazioni.
3. È possibile scartare suggerimenti singoli, chiedere varianti, lasciare il lavoro pendente e rimuovere ulteriori modifiche nella revisione finale. Le modifiche della chat vengono applicate e gli eventuali partecipanti avvisati dopo approvazione.
4. La FAQ descrive separatamente automazioni continuative per abitudini, intervalli di margine e concentrazione. La conferma delle proposte della chat non implica che ogni modifica delle automazioni esistenti richieda una nuova conferma manuale.

**Questione aperta.** Le guide non specificano la struttura interna della copia, il controllo transazionale alla conferma o la gestione esatta di una modifica concorrente. Se si scarta lo spostamento che liberava lo spazio necessario a una seconda proposta, la seconda va rivalutata. Questa è una conseguenza logica delle dipendenze, non un'affermazione sull'implementazione.

### Le guide precedenti descrivono un'altra distinzione

[Time Defense](https://help.reclaim.ai/en/articles/4129290-time-defense-settings-for-habits) descrive la visibilità libera o occupata di un'abitudine in funzione di disponibilità e priorità. [Auto-lock 1.0](https://help.reclaim.ai/en/articles/6750250-auto-lock-your-focus-time-habits-tasks-and-smart-meetings-1-0) documenta un blocco che ostacola ripianificazioni automatiche tardive. [Gestione delle singole abitudini](https://help.reclaim.ai/en/articles/8825115-managing-habit-events-on-your-calendar) descrive anche il salto di un singolo giorno. Questi riferimenti sono utili per confrontare i concetti. La disponibilità degli stessi controlli nella versione 2.0 non va presunta.

## 2. Motion e Notion Calendar · stato derivato e visibilità

[Motion](https://www.usemotion.com/help/time-management/auto-scheduling/reference-auto-scheduling/how-auto-scheduling-works-behind-the-scenes) espone durata, data iniziale, scadenza, priorità, impegno, orari di lavoro ed eventi esistenti come ingressi della pianificazione. Può suddividere attività lunghe, riposizionarle dopo conflitti e segnalare quelle senza spazio. Una previsione di completamento è distinta dalla scadenza. La presenza di un blocco sul calendario non prova che la persona abbia terminato il lavoro.

[Notion Calendar](https://www.notion.com/help/blocking) permette di bloccare un singolo evento o gli eventi di un intero calendario su un altro. Si può scegliere se trasferire i dettagli o mostrare solo l'occupazione. Un impegno privato incide così sulla disponibilità professionale senza divulgarne il titolo. La guida segnala anche difficoltà nel rimuovere l'automatismo quando si è perso l'accesso al calendario originario. Una copia operativa può quindi richiedere una gestione propria alla disconnessione.

**Conseguenza comune.** L'occupazione può essere un dato sufficiente per cercare spazio, insufficiente per spiegare perché una riunione sia stata spostata e inappropriata come prova di preferenza. Se un calendario contiene sia l'originale sia il blocco derivato, un conteggio per righe rischia di attribuire due impegni alla stessa persona. La disponibilità usa l'unione degli intervalli, il conteggio degli impegni richiede identità e provenienza.

## 3. Google Calendar e Microsoft Graph · come evitare di ricordare lo stato sbagliato

| Problema | Google Calendar | Microsoft Graph |
|---|---|---|
| Prima acquisizione | [Sincronizzazione completa](https://developers.google.com/workspace/calendar/api/guides/sync) e token successivo | [Vista delta](https://learn.microsoft.com/en-us/graph/delta-query-events) legata a calendario e finestra |
| Risultato incompleto | Continuare le pagine della stessa richiesta fino al nuovo token | Seguire il collegamento `@odata.nextLink` finché arriva `@odata.deltaLink` |
| Cambiamenti | La risposta incrementale include anche cancellazioni | Il collegamento opaco permette di seguire il cambiamento della vista richiesta |
| Ambito | Rispettare i parametri ammessi nella sincronizzazione incrementale | Tenere separati i calendari e gli intervalli seguiti |
| Stato non più valido | Un 410 sul token richiede ricostruzione della replica interessata | Una vista tracciata per una settimana non certifica la copertura di settimane diverse |

Google documenta che il token può essere invalidato anche da variazioni delle autorizzazioni. La ricostruzione della copia locale riguarda il contenuto sincronizzato. Non autorizza a cancellare i dati dell'utente presso il servizio originale. La sincronizzazione può essere tecnicamente riuscita e tuttavia riguardare la finestra sbagliata per la domanda.

Per le [ricorrenze Google](https://developers.google.com/workspace/calendar/api/guides/recurringevents), `originalStartTime` individua l'istanza dentro la serie anche quando l'inizio effettivo è stato spostato. Per «rimetti quella di martedì al suo posto» cercare solo eventi che oggi iniziano martedì perde l'istanza trasferita a giovedì. Occorrono identità della serie, posizione originaria ed eccezione corrente. Questo esempio riguarda il contratto di Google, senza imporre gli stessi nomi ad altri calendari.

## 4. Nextcloud · esempio ispezionabile di disponibilità

Il [client Calendar](https://github.com/nextcloud/calendar/blob/c5cfd7c1157839e31373399831817eb66cfb318e/src/services/freeBusySlotService.js#L27-L71) prepara una richiesta free/busy con organizzatore, partecipanti, intervallo e fuso. In modalità aggregata include l'organizzatore e può riportare blocchi senza il nome individuale. Serializza la richiesta in iCalendar, usa l'outbox e passa al convertitore anche l'esito per risorsa. In quel percorso un fuso sconosciuto produce un ripiego su UTC con segnalazione nei log. Un'app che promette una risposta in ora locale deve decidere come rendere visibile tale incertezza.

Nel [server DAV di Nextcloud](https://github.com/nextcloud/server/blob/a0937d5788a9b2f25340e739ab6c518f903027f3/apps/dav/lib/CalDAV/Schedule/Plugin.php#L648-L711) è ispezionabile anche un uso del generatore Sabre VObject e la valutazione di componenti VFREEBUSY e proprietà FBTYPE. I due collegamenti fissano revisioni indipendenti. Non si presume che il secondo metodo sia la destinazione diretta di ogni richiesta del primo. Il [capitolo 23](23-open-source-traces.md) mostra un altro percorso, il gestore MCP per Google che può restituire un elenco vuoto insieme a errori.

## 5. Tre domande che richiedono tre fonti

«Quando ho tempo per correre?» richiede copertura e disponibilità. «Quando preferisco correre?» richiede dichiarazioni o un'analisi prudente delle alternative realmente avute. «Quanto ho corso?» richiede esecuzioni o misure. Dieci appuntamenti serali pianificati automaticamente potrebbero corrispondere a zero corse effettive e a nessuna scelta libera della fascia serale. Il calendario è un contesto prezioso per la memoria, ma non è una biografia affidabile senza queste distinzioni.
