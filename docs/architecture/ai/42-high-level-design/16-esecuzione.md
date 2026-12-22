# H16 · Esecuzione durevole e recupero

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-runtime) · [Contratti](../43-low-level-design/16-ripresa.md) · [Evidenze](15-18-evidenze.md#h16) · [Scenari](../43-low-level-design/15-18-accettazione.md#ac16) · [Revisione](../43-low-level-design/15-18-revisione.md)

**22 dicembre 2026 · Disegno.** La promessa all’utente determina quale stato sopravvive. Una spiegazione esaurita nel turno, una scelta ancora da compiere, una modifica già conclusa e una consegna incerta hanno necessità diverse. La decisione del [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#struttura-incarichi) mantiene il controllo sul server di Dante, inizialmente con PostgreSQL, worker applicativi e outbox transazionale.

## Quando il lavoro diventa durevole

| Caso | Minimo da poter recuperare | Cosa evita |
|---|---|---|
| Consultazione conclusa | Stato previsto dal percorso conversazionale e prova di eventuale uscita, se necessaria. | Non trasformare ogni domanda in un processo persistente. |
| Anteprima confermabile | Conseguenza, versione mostrata, controlli, ambito e scadenza se la promessa sopravvive alla vista. | Conferma di un’opzione diversa. |
| Modifica immediata locale | Ricevuta del comando e stato di dominio dopo commit. | Una risposta HTTP persa non obbliga a spostare di nuovo l’attività. |
| «Se si libera entro le 14» | Mandato autonomo, condizione, termine, origine dei fatti, prossima verifica e limite di contatto. | Dipendenza da chat aperta, browser o PC di sviluppo. |
| Invio a un servizio esterno | Intenzione registrata, tentativi e prove di accettazione o incertezza. | Un doppio invio dopo riavvio. |
| Strategia in più fasi | Solo decisioni che vincolano la fase successiva, avanzamento verificato, lavoro residuo e revisioni. | Reinventare il piano dal testo del vecchio modello. |

Non esiste un unico stato «finito». Dante può aver completato il cambio di orario, aver perso la risposta della chat e dover ancora segnalare l’esito. Lo stop al monitoraggio può impedire i prossimi passaggi lasciando aperta una riconciliazione. La vista utente compone questi fatti con regole esplicite.

## Componenti e proprietà

Il produttore conserva insieme all’effetto la sua causa. Il consumatore distingue una continuazione già prevista da una [nuova attivazione](cicli-automazioni.md#decisione). L’unicità di consegna copre il duplicato, il controllo degli antenati copre il ritorno con una consegna diversa.

- **Servizio incarichi.** Ammette promesse che può sostenere, ne mantiene identità e revisione, espone consultazione, modifica e stop. Conserva una definizione eseguibile senza vecchie credenziali utente o prompt completi.
- **Pianificatore delle verifiche.** Calcola le scadenze con il dominio temporale. Riceve segnali premonitori da H17 e risveglia lavori dovuti. Una scansione periodica recupera risvegli persi.
- **Esecutori.** Prendono in carico singole occorrenze con durata limitata. Fuori dalle transazioni di coda rileggono, calcolano e preparano una decisione. Il proprietario dell’avanzamento controlla la generazione al ritorno.
- **Servizi proprietari.** Temporal decide la mutazione, H14 governa la presentazione, H18 le invocazioni. Nessun worker ottiene un accesso generale alle tabelle operative.
- **Outbox e riconciliazione.** Separano la registrazione locale dell’intenzione dalla trasmissione. Il servizio che ha ricevuto un messaggio conserva una prova di elaborazione quando necessaria. Se un destinatario esterno non dispone di tale capacità, rimane un limite della singola operazione.

## Una lezione, due conseguenze

Per le eventuali uscite remote, [C16-02](../43-low-level-design/16-ripresa.md#c16-02) distingue una presa in carico tracciabile da un esito ignoto. La [regola sui riscontri](../43-low-level-design/raccordi.md#uscite) spiega quando si può ancora attendere, quando riconciliare e perché uno stop locale non dimostra l’annullamento remoto.

Per la [richiesta del sabato](15-autorita.md#caso) lo spostamento è e1, la card di esito e2. e2 dipende da una ricevuta positiva di e1. Una risposta della chat si limita a riportare lo stato. Non è automaticamente la card richiesta.

**Stessa transazione disponibile.** Se la persona richiede entrambe le cose insieme e i due proprietari possono aderire a un’unica transazione locale, registrare spostamento, card e ricevute nello stesso commit dopo tutti i controlli. Se uno dei passaggi obbligatori fallisce, annullare la transazione. Questo profilo richiede che la card sia autorizzabile in quel momento e che entrambi i servizi possano partecipare alla stessa unità di lavoro.

**Pubblicazione successiva ammessa.** Se l’avviso è un seguito ammesso in differita, registrare nello stesso commit dello spostamento la ricevuta e il lavoro di pubblicazione. L’utente può vedere «Spostata alle 11.30. L’avviso nel pannello è in attesa». Non promettere questo profilo quando il salvataggio del seguito non è affidabile. Dopo un guasto si riparte dalla consegna, senza rieseguire e1.

**Connettore esterno.** Un commit in PostgreSQL non conclude il lavoro del provider. H17 deve classificare il riscontro. Fino alla certezza richiesta, evitare «spostata». Se serve aggiornare la persona sull’incertezza, farlo come stato dell’incarico nell’ambito consentito, senza consumare un avviso di successo.

## Perché cominciare con PostgreSQL

| Scelta | Vantaggio reale | Segnale che giustifica un’altra soluzione |
|---|---|---|
| Worker applicativo e PostgreSQL | Coerenza locale tra intenzione, cambio di stato e attivazione. Stesso linguaggio dei proprietari esistenti. | Contesa di coda, ritardi o consumo del database misurati dopo separazione dei carichi e indicizzazione. |
| Coda specializzata | Distribuzione di carico, isolamento e priorità operative. | Adottarla se il collo di bottiglia è la distribuzione. L’incarico, la ricevuta e il mandato restano in Dante. |
| DBOS | Possibile riduzione del codice di avanzamento per sequenze recuperabili. | Verificare che identità delle operazioni, transazioni, retention e migrazione siano conciliabili con i dati già governati. |
| Temporal come motore di workflow | Storia, timer e coordinamento di processi longevi con molte attese. | Valutarlo con flussi complessi, compatibilità fra versioni e costo operativo adeguato. Il nome è distinto dal dominio temporale di Dante. |
| Grafo di esecuzione AI | Può facilitare la ripresa interna di una strategia conversazionale. | Utilizzabile come componente delimitato. Evitare due coordinatori che registrino separatamente la stessa autorizzazione. |

Il precedente più vicino è la piattaforma email di Dante. Riutilizzerei le proprietà di presa in carico e gestione dell’ambiguità. I tempi, la cancellazione del contenuto e il tipo di ricevuta delle email appartengono a quel dominio. Nessun nuovo motore viene richiesto adesso.

## Regola operativa per il rilascio

Conservare il significato della promessa durante il passaggio di versione. Un nuovo worker può riprendere un incarico solo se comprende scopo, vincoli e prova richiesta. Prima del passaggio verificare chi gestirà i lavori ancora in attesa, chi riconcilierà gli effetti incerti e come verranno letti i vecchi formati. Se nessuna versione disponibile li comprende, sospendere il percorso interessato e renderlo visibile. Non ricreare tutti gli incarichi dai messaggi di chat.
