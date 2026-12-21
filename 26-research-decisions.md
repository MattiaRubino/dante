# 26 · Dalla frase all'effetto, quadro per la revisione

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Mappa precedente](17-research-review-map.md)


**Risultato della ricerca.** È possibile riconoscere molti significati con un numero limitato di operazioni. Una frase può aggiornare il dialogo, rendere pertinente una lettura, fornire un indizio per il futuro e non autorizzare alcuna scrittura. La domanda centrale è quale parte del messaggio serva a chi, per quale scopo e fino a quando. La scelta del formato segue queste risposte.

Questa pagina estende la [mappa 17](17-research-review-map.md) e il [confronto 18](18-structured-communication.md). Il riferimento è il branch isolato di ricerca. Le descrizioni dell'applicazione nei capitoli storici rimangono legate alle rispettive revisioni. Non è stato svolto un nuovo audit del candidato.

## 1. Mappa rapida del percorso

| Decisione | Fonte principale | Indicazione emersa | Cosa le fonti non determinano |
|---|---|---|---|
| Cosa vuole la persona? | [19 · Significati multipli](19-mixed-utterances.md) | Conservare relazioni, condizioni e natura del discorso | Quanto debba essere proattiva la chat |
| Come comunicano i componenti? | [20 · Formati e servizi](20-model-service-protocols.md) | Distinguere input tipizzati, contenuto libero, riferimenti e ricevute | Il formato interno privato di ciascuna app |
| Quanto sappiamo davvero? | [21 · Fatti personali](21-personal-facts.md) | Collegare affermazioni e fonte, separare correzione e cambiamento | Un vocabolario universale di oggetti e abilità |
| Che cosa dovrebbe restare? | [22 · Importanza](22-memory-selection.md) | Separare utilità, ammissibilità, orizzonte e opportunità del riuso | Quali categorie l'utente voglia rendere automatiche |
| Dove avvengono le scelte? | [23 · Codice pubblico](23-open-source-traces.md) | Le responsabilità sono distribuite tra istruzioni, selettori, servizi e persistenza | Quale sistema sia più affidabile o veloce su DANTE |
| Quando aggiornare? | [24 · Consolidamento](24-background-consolidation.md) | Distinguere la risposta immediata dal lavoro differibile | Cadenza e costi effettivi |
| Che cosa si può dichiarare concluso? | [25 · Coerenza](25-cross-system-consistency.md) | Riferire l'esito di ogni operazione, inclusi limiti e incertezze | Garanzie di transazione fra servizi ancora da scegliere |

## 2. Un'interazione osservata da quattro destinatari

Prendiamo il caso composito del capitolo 19. Il contesto è una richiesta di aiuto per organizzare lo sport. La persona cita nuoto, pranzo e acquisto.

| Destinatario | Informazione utile | Informazione normalmente superflua | Esito riconoscibile |
|---|---|---|---|
| Conversazione | Ultimo turno, domanda aperta, alternativa indicata | Cronologia biografica completa | Risposta o chiarimento mirato |
| Calendario | Giorno, fuso, finestre, durata se nota, obiettivo di lettura | Acquisto e relativo prezzo | Intervalli con copertura, revisione ed errori |
| Memoria personale | Solo fonti ammesse, eventuale nuova affermazione e correzioni | Dettagli delle riunioni, autorizzazioni operative del calendario | Nessuna acquisizione, candidato, aggiornamento o esclusione |
| Presentazione finale | Esiti verificati, punti mancanti, prossimo passo | Ragionamenti privati dei modelli, note escluse o candidati irrilevanti | Frase comprensibile e fedele allo stato |

Sono quattro responsabilità logiche. Possono richiedere zero, una o più chiamate a modelli. Un unico processo può coprirne diverse. La presenza di quattro righe non giustifica quattro agenti.

## 3. Alternative architetturali che rimangono aperte

| Famiglia | Dove può essere preferibile | Costo nascosto o motivo per cambiare direzione |
|---|---|---|
| Funzioni native e singolo interprete | Operazioni note, parametri stabili, molte letture deterministiche | Cresce la difficoltà con più riferimenti, correzioni ed eccezioni |
| Un solo oggetto strutturato per turno | Serve una vista coerente di diverse richieste correlate | Schema ampio, campi spesso inutili, un errore può scartare tutto, dati mescolati fra destinatari |
| Chiamate iterative di strumenti | Il prossimo passo dipende dall'esito precedente | Attesa cumulativa, nuove occasioni di errore, necessità di arresto |
| Selettore e specialisti per categoria | I percorsi hanno fonti, formati o finalità molto diverse | Costo di selezione, omissioni iniziali, risultati duplicati o contraddittori |
| Sintesi differita e recupero su richiesta | Valore personale distribuito nel tempo | Ritardi, correzioni e revoche da propagare, costo anche fuori dalla chat |
| Grafo temporale con episodi | Molte domande su relazioni, evoluzione e identità | Fusioni errate, manutenzione, dipendenze fra più fonti |

Queste alternative si combinano. Per una chat quotidiana sostenibile la prima ipotesi da discutere è una regia leggera che usa il servizio competente quando la richiesta è chiara, mantiene i vincoli effimeri nel lavoro corrente e separa la memoria durevole. Un interprete unico resta interessante finché le richieste sono coese. Uno specialista ha una motivazione più forte se richiede dati o controlli diversi, non soltanto un'etichetta diversa. Questa è una deduzione progettuale, senza selezione definitiva.

## 4. Decisioni di prodotto da affrontare in ordine

1. **Mandato della conversazione.** Differenziare racconto libero, richiesta di consigli, organizzazione già avviata e delega. Stabilire quando una lettura personale è attesa e quando è preferibile offrire aiuto.
2. **Confine della memoria.** Decidere quali fatti espliciti siano utili oltre la chat, quali richiedano conferma, quali restino confinati al progetto e quali non vadano raccolti. Separare esplicitamente le deduzioni e le informazioni su terze persone.
3. **Controlli della persona.** Chiarire differenza fra ignorare oggi, sospendere, correggere, dimenticare e cancellare la fonte. Definire cosa accade alle vecchie proposte, ai documenti condivisi e ai lavori in corso.
4. **Autorità dei dati e degli effetti.** Concordare chi risolve l'identità di un oggetto, quando basta mostrare una proposta e che cosa vale come conferma. Una memoria approvata non conferisce una delega.
5. **Esperienza dei casi incompleti.** Stabilire quando è accettabile una risposta parziale e quando occorre fermarsi. Distinguere indisponibilità, informazione mancante e risposta negativa.
6. **Scelte tecniche ed economiche.** Solo una volta noto il comportamento desiderato diventano confrontabili modello locale o remoto, contesto, indici, cadenza, costi e limiti. I [capitoli 09](09-intelligent-orchestration.md), [12](12-tool-selection-delegation-proactive-intelligence.md), [13](13-context-engineering.md) e [16](16-ai-economics.md) conservano il dettaglio delle alternative.

## 5. Che cosa sappiamo e che cosa resta incerto

- **Documentato dai produttori.** Le API mostrano messaggi e correlazioni. Notion documenta la scelta di un Markdown esteso per il server MCP ospitato. OpenAI e Anthropic descrivono sintesi tra conversazioni. Da questi dati non si ricavano prompt privati, database interni o classificatori non pubblicati.
- **Osservato a revisione fissa.** Qwen-Agent, Open WebUI, LobeHub, WeKnora, MemOS, ReMe, Google Calendar MCP, LangExtract, Graphiti e Mem0 sono collegati a sorgenti o documentazione versionata nei capitoli 20–25. Un percorso presente nel repository non dimostra l'attivazione in produzione. Le guide online senza revisione sono riferite alla data di consultazione.
- **Evidenza scientifica.** I lavori su intenti multipli, ambiguità, controllo e personalizzazione eccessiva separano capacità che spesso vengono confuse. I preprint restano evidenze provvisorie. I dati pubblicati non sono risultati applicativi locali.
- **Limite della ricerca.** Non è emersa una pubblicazione completa e verificabile dei sistemi interni di ChatGPT, Claude, Gemini o Notion Agent. Le analogie con implementazioni pubbliche restano confronti. Nessun esempio didattico è una cattura del loro traffico.
- **Stato del lavoro.** Solo studio, lettura statica e documentazione. Nessuna prova applicativa o sperimentale, esecuzione dei progetti, chiamata di inferenza, spesa, addestramento o modifica ai rami di prodotto. I precedenti protocolli sperimentali non sono stati avviati.

Il punto di ripresa è il mandato della conversazione e la politica di memoria per categoria. Resta aperta anche l'opzione di chiedere meno, conservare meno ed eseguire un calcolo nativo quando ciò basta alla persona.
