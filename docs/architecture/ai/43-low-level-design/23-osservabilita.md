# C23 · Diagnosi, spiegazioni e tracciabilità · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14a) · [Disegno](../42-high-level-design/23-diagnosi.md) · [Fonti](../42-high-level-design/23-26-evidenze.md#h23) · [Scenari](23-26-accettazione.md#ac23) · [Revisione](23-26-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Punto di partenza [OBS-01–05](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/search-observability-calendar-solver-boundaries.md#L266-L353) e [contratto di piattaforma](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/observability-runtime-contract.md#L72-L150). I nomi di segnale sono proposti. Prima dell’attivazione verificare metriche effettivamente esportate, trasformazioni OTLP, limiti di cardinalità, regole e destinazioni dell’ambiente.

<a id="c23-01"></a>

## C23-01 · Identità e legami causali

I riferimenti di [causalità funzionale](cicli-automazioni.md#dati) restano nel registro protetto anche quando manca la trace. Non usare l’identità della trace come prova di indipendenza. Le metriche aggregate e i riscontri tecnici non producono attivazioni di prodotto.

| Chiave o riferimento | Cardinalità e uso | Vincolo |
|---|---|---|
| Richiesta del canale | Uno per scambio di trasporto | Un reinvio può cambiare questa identità. Non abilita a leggere il lavoro. |
| Comando normalizzato | Ambito e chiave H19, con confronto della stessa intenzione | Permette di ritrovare risultato o incertezza anche se cambia traccia. |
| Incarico, revisione e occasione | Uno a molte revisioni e occasioni | Un nuovo tentativo tecnico non crea una nuova occasione. |
| Decisione, proposta, mandato | Riferimenti applicativi alle basi davvero usate | Una conferma vale per una versione. Una delega a risultato porta un perimetro di variazione diverso. |
| Effetto, operazione nativa e riscontro | e1 ed e2 distinti, più eventuali esiti propri del destinatario | Una sessione di lavoro non è un’operazione nativa. Un singolo effetto può attraversare proposta e accettazione. |
| Invocazione, tentativo e movimento | Una revisione del modello può generare una seconda invocazione. Un tentativo ha più misure o rettifiche. | La prova di costo è collegata al tentativo. Non dedurre il numero di invii da quello degli span. |
| Traccia, span e collegamento | Segmento diagnostico campionabile, riferibile a più fasi | Non usarlo per autorizzare la richiesta, riattivare un lavoro o deduplicare un effetto. |

Per correlare due attività asincrone conservare nell’operazione l’identità funzionale e, solo se ammesso, un riferimento diagnostico opaco limitato nel tempo. Aprire una nuova traccia alla ripresa e collegarla alla precedente tramite link se ancora disponibile. Per un batch con più cause evitare di attribuire tutti i lavori al primo utente. Limitare numero e classi dei link tecnici. Il riferimento diagnostico può scadere lasciando integra la catena applicativa.

Al confine browser conservare la [gestione del contesto HTTP](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/observability/middleware.py#L26-L46). Input del client e trace ID non fondano fiducia. Non propagare baggage arbitrario ai servizi downstream. Generare o filtrare nuovamente il contesto alla frontiera esterna. Non inviare l’ID di correlazione privato a un provider per comodità di ricerca.

<a id="c23-02"></a>

## C23-02 · Vista della decisione e spiegazione

Richiesta interna di spiegazione con riferimento tipizzato, soggetto risolto dal servizio, aspetto richiesto, momento della consultazione e superficie. Consultare solo le proiezioni correntemente accessibili dei proprietari. Esempio ridotto, con riferimenti locali leggibili per il documento.

```json
{
  "v": 1,
  "subject": "e1",
  "question": "why_changed",
  "decision_kind": "confirmed_option",
  "scope": "only_this",
  "basis_at_decision": "verified",
  "result_at_decision": "committed",
  "current_state": "changed_later",
  "followup": {
    "effect": "e2",
    "publication": "confirmed",
    "visibility": "unknown"
  },
  "limitations": ["source_text_retired"]
}
```

Questo oggetto è una vista interna autorizzata. Non spedirlo come log. Se il mandato è autonomo distinguere ciò che la persona ha autorizzato dalla scelta tecnica dell’alternativa. Dire «La regola permetteva di spostare questa lezione entro la mattina» solo se la versione applicata conserva quella facoltà e oggi è dichiarabile. Se il testo è stato ritirato non inventare una citazione e non riaprirlo per produrre una risposta più dettagliata.

| Domanda | Dato da risolvere | Limite della spiegazione |
|---|---|---|
| Perché questa risposta? | Fonti accessibili, copertura, correzioni, criterio effettivamente usato | Se la prova si è ridotta riportare la limitazione. Nessuna ricostruzione delle deliberazioni private del modello. |
| Perché questo orario? | Vincoli applicati, alternative effettivamente considerate, criterio e stato di ottimalità H13 | Non presentare una soluzione praticabile come unica. Una motivazione controfattuale richiede un confronto realmente disponibile e ammesso. |
| Perché ricordi questo? | Famiglia di memoria, origine ancora consultabile, valore dichiarato o stimato, validità | Consentire correzione, sospensione e ritiro. Non rivelare altre persone o contenuti non più accessibili. |
| Perché nessun avviso? | Ammissione, copertura, occasione, termine, decisione di contatto, prova di pubblicazione | Distinguere mancata occasione, assenza di osservazione, silenzio deliberato, errore e consegna ignota. |
| Perché questo costo? | Numero di tentativi, classe tariffaria, consumo confermato, importo in sospeso e regola applicabile | Separare costo tecnico e credito commerciale. Una stima non diventa un addebito. |

Risposte standard dai fatti per gli esiti operativi. Una riformulazione opzionale riceve solo il sottoinsieme ammesso. Ricontrollare attribuzioni, quantità, date, divieti e incertezze prima della pubblicazione. Conservare il percorso standard se la riformulazione fallisce o costerebbe una nuova invocazione non ammessa.

**Applicazione alle ricevute di spostamento.** Il [lettore privato](../../../../apps/backend/src/dante/modules/chat/move_diagnosis.py) verifica l’accesso prima della ricerca e alla restituzione. Una sola lettura coerente collega l’operazione del turno alla pubblicazione facoltativa e alle ultime prove contabili per tentativo. Per il fatto storico usare la ricevuta di conferma. Per l’orario attuale seguire separatamente la collocazione corrente dello stesso oggetto. Una successiva revisione manuale non crea un secondo effetto della chat. Dopo il ritiro della conversazione questa diagnosi per turno si chiude. Restano autonomi i fatti ammessi in agenda e nel pannello.

Per una segnalazione di doppia card confrontare soltanto prove di visualizzazione verificate per lo stesso account, persona e pubblicazione. Una ripetizione del medesimo evento conta una volta. Eventi diversi sulla stessa superficie e superfici diverse sono casi distinti. Senza prova la visualizzazione resta ignota anche con deposito confermato. Nessuna inferenza sulla causa del difetto, nessuna marcatura come letta e nessun nuovo invio.

**Motivi e avvisi.** Per una spiegazione delegata usare soltanto la [condizione autorizzata](20-accesso.md#c20-03) che il titolare attesta come determinante. Per l’avviso di uno spostamento il [lettore dedicato](../../../../apps/backend/src/dante/modules/chat/move_diagnosis.py) controlla il turno corrente ed estrae stato, riferimento della card e presenza dell’apertura. Non carica il prospetto dei costi. Prima della pubblicazione è attestabile solo la presa in carico di una richiesta pendente. Dopo il deposito distinguere visibilità ignota, visualizzazione provata e apertura. Una riformulazione può solo riordinare le clausole tipizzate verificate. Qualunque omissione, promessa di consegna, duplicazione o testo libero lascia la versione canonica.

Dopo il ritiro della chat il [pannello](../../../../apps/backend/src/dante/modules/chat/move_receipt.py) legge direttamente le sole ricevute pubblicate per account e persona. La proiezione contiene riferimento della card, inizio, fine, fuso e prima apertura. Aprire il pannello o scorrere le pagine lascia invariata la lettura. Solo l’apertura della singola card registra il primo istante, sotto blocco.

**Monitoraggio privato.** La [spiegazione interna](../../../../apps/backend/src/dante/modules/watches/panel.py) ripete la lettura del proprietario. Mostra al chiamante autorizzato revisione, termine, stato del contatto, lacune e copertura. Una serie di controlli negativi vale solo per gli istanti osservati. Lo stato di apertura richiede la prova della singola card. Se la pubblicazione non è più visibile, la spiegazione non la ricostruisce. Non apre la card e non interroga il calendario. Per la griglia si applica anche la [verifica in ripresa](24-recupero.md#c24-03).

**Costo tecnico di un turno.** La [vista privata](../../../../apps/backend/src/dante/modules/chat/cost_diagnosis.py) lega ciascun tentativo alla tariffa storica riconosciuta e all'ultimo movimento disponibile. Conserva l'ordine e indica le posizioni senza tariffa verificabile. L'importo in nanodollari riusa il saldo Home con apertura, riserva, esposizione e conferma distinte. Una rettifica non aggiunge una chiamata. Il ritiro della chat chiude questa consultazione. Nessuna conclusione sul credito commerciale. [Evidenza](../../../workstreams/44-implementation-plan/registro.md#diagnosi-controlli).

**Contesto del dialogo.** Solo su richiesta interna durante il completamento, il [giornale](../../../../apps/backend/src/dante/modules/chat/ledger.py) può restituire una prova transitoria della pubblicazione verificata. Rileggere titolare e sessione, ultimo tentativo concluso, rotta, versione della risposta, ramo e fonti. Distinguere storia fornita, citazione, elementi contrari e selezione ridotta. Nessuna attribuzione di ragionamenti al modello. Se il turno è accessibile ma la prova manca, è scaduta o non coincide più, la base resta sconosciuta. Al ritiro del turno non restituire la vista. Nessuna serializzazione della prova o nuovo archivio di testi.

**Alternative.** Per i piani ancora in anteprima, la [presentazione](../../../../apps/backend/src/dante/modules/chat/presentation.py) esige il riscontro della pagina esatta nella stessa sessione. Il [lettore](../../../../apps/backend/src/dante/modules/chat/week.py) riprova i vincoli e le occupazioni di ciascuna alternativa, nello stesso ordine della pagina anche se cambia l'ordinamento a parità di merito. Distingue il confronto completato da quello interrotto dopo la prima soluzione valida e dall'assenza del dato nelle versioni precedenti. Una sola opzione esposta non prova l'unicità. La diagnosi non conferma il piano.

**Suggerimenti.** Verificare [versione e materiali](../../../../apps/backend/src/dante/modules/watches/suggestions.py) dopo ogni attesa rilevante. Per una proposta riprovare gli intervalli effettivamente mostrati, compresa la preparazione. Per un contenuto informativo verificare la corrispondenza del testo senza restituirlo. Il risultato attesta il sostegno attuale. Non ricostruire una motivazione storica assente. [Prove](../../../workstreams/44-implementation-plan/registro.md#prove-ripresa-diagnosi).

**Prova delle preferenze.** Per le nuove anteprime con regole personali e senza spostamento condizionato, legare al turno anche una prova separata di sola lettura. Ricalcolarla con radice corrente stabile, stessa persona, appartenenza ed epoca, richiesta, modello, occupazioni, collocazioni, versioni e fasce applicate. Verificare tutte le opzioni esposte e la disponibilità sull’intero intervallo. Senza questa prova pretendere l’identità della revisione completa. La conferma richiede sempre tale identità. Il [riscontro del confronto](../../../workstreams/44-implementation-plan/registro.md#motivi-piano) non rilancia la ricerca e non autorizza modifiche.

**Decisioni congiunte.** La [lettura privata](../../../../apps/backend/src/dante/modules/chat/access.py) registra l’esito di ciascuna decisione. Il segnale complessivo per fase è unico. In presenza di un diniego alla pubblicazione emettere solo l’esito negativo del gruppo. Non dedurre la consegna da una singola autorizzazione positiva. [Evidenza](../../../workstreams/44-implementation-plan/registro.md#acquisizione-congiunta).

<a id="c23-03"></a>

## C23-03 · Proiezione diagnostica a elenco chiuso

Produttore applicativo → selezione esplicita di campi tipizzati → normalizzazione dei valori → controllo di dimensione e cardinalità → canale autorizzato. Ogni canale ha uno schema proprio. Una proprietà nuova resta esclusa fino a revisione. Vietato usare la serializzazione automatica di richieste, prove o errori dei provider.

| Canale | Ammesso per il disegno | Escluso |
|---|---|---|
| Metrica | Nome chiuso, unità, ambiente, servizio, classe di fase o esito laddove necessaria | ID individuali anche opachi, query, valori di calendario, prompt, modello arbitrario scelto dall’utente, URL grezzi. |
| Span | Nome di operazione da catalogo, durata, esito finito, classe di rotta e variante di rilascio ammessa | Argomenti dei tool, passaggi recuperati, allegati, input/output del modello, note private, intestazioni e stack. |
| Log | Tempo, severità, nome evento, tipo di errore classificato e riferimenti tecnici consentiti dal contratto | Messaggio remoto, traceback con valori, SQL con parametri, URI contenenti segreti, indirizzi, dati del soggetto. |
| Vista operativa riservata | Stato minimo da servizio proprietario sotto richiesta autorizzata, con accesso registrato | Ricerca indiscriminata per persona, esportazione delle conversazioni o collegamenti pubblici alle ricevute. |

La [redazione esistente](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/observability/logging.py#L81-L98) riduce il danno accidentale. Non può capire da sola se una normale frase italiana descrive una visita privata. Escludere il testo già alla sorgente. Per SDK o wrapper con tracing integrato verificare anche processor, callback, errori, esportatori predefiniti e span personalizzati. Se la cattura non è circoscrivibile non utilizzare quella composizione con dati privati.

Ogni insieme dichiara responsabile, scopo, destinazione, durata massima e procedura di ritiro. Vietata l’estensione della durata tramite copia in un ticket o nel laboratorio. Per una prova ripetibile creare un caso sintetico con la stessa relazione causale, senza incollare il dato originale. Un identificatore oscurato ma collegabile rimane soggetto a controllo.

**Home e trasporti di laboratorio.** La [diagnostica](../../../../apps/backend/src/dante/modules/chat/diagnostics.py) accetta tipi enumerati, versioni qualificate e fasce numeriche. Una versione sconosciuta diventa `unavailable`. Una proiezione sconosciuta non può aggiungere attributi. I contatori locali `diagnostic_losses()` distinguono versioni e segnali inattesi, errori dei canali e scarti osservati sullo span. Restano limitati al processo e non misurano le perdite a valle di un esportatore. Il mancato campionamento è distinto dalla saturazione. Le ricevute restano nel dominio anche con i canali indisponibili.

I trasporti qualificati per le prove locali filtrano separatamente errori e riferimenti tecnici. Il debug applicativo mantiene disattivati i dettagli delle richieste dei client. Il trasporto SDK isola il contesto della chiamata e restituisce un errore classificato senza concatenare l’eccezione del fornitore. Nessun nuovo fornitore abilitato in Home.

**Confine OTLP del backend.** La [proiezione finale](../../../../apps/backend/src/dante/platform/observability/projection.py) controlla classe, campi, valori, unità e ambito. L'avvio usa i modelli di rotta effettivi. Per gli eventi Home lo stesso catalogo del produttore convalida i dati prima della coda. La stima occupa nove attributi, compreso l'esito. Le metriche scartano i punti estranei prima della codifica. La [regola di piattaforma](../../observability-runtime-contract.md#91-backend-otlp-export-boundary) separa il riscontro dell'esportatore dalla conservazione a valle.

<a id="c23-04"></a>

## C23-04 · Contratto delle fasi

| Fase | Segnale diagnostico minimo | Cosa distingue |
|---|---|---|
| Interpretazione H06–07 | Classe di richiesta, numero di clausole per fascia, esito della verifica | Dubbio di riferimento, negazione persa, formato troncato o divieto rispettato. |
| Selezione H08–10 | Copertura attestabile e conteggi aggregati prima e dopo proiezione | Prova mancante nella fonte, filtro autorizzativo, limite di contesto o mancato recupero. In esercizio l’insieme ideale è spesso ignoto. |
| Adattamento e piano H11–13 | Tipo di decisione, stato solver, classe del confronto, revisione obsoleta | Scelta automatica, necessità dimostrata, soluzione praticabile o impossibilità non provata. |
| Contatto H14 | Stadio promesso, occasione e classe di esito | Nessuna occasione, arresto, regola di quiete, scadenza, pubblicazione o ricezione ancora ignota. |
| Autorità ed esecuzione H15–16 | Confine di controllo, rifiuto previsto, attesa, nuova presa, stato del riscontro | Conferma superata, blocco di dominio, doppio comando evitato, incertezza o applicazione attestata. |
| Integrazione e AI H17–18 | Tipo di chiamata, classe terminale, errore di protocollo, capacità dichiarata | Risposta valida, rifiuto, sovraccarico, mancata accettazione certa o esito incerto. |
| Persistenza e revoca H19–20 | Conflitto, età della proiezione, classe del ritiro, ritardo residuo | Ritiro efficace con pulizia in corso, dato obsoleto o base non verificabile. |
| Risorse H21–22 | Tempo in coda, saturazione, riserva trattenuta e stato della misura | Blocco di capacità, tetto economico, uso parziale o consumo ignoto. |

Evitare che un’unica dimensione combini tutte queste variabili. I valori che riguardano il caso individuale restano nel registro applicativo. Una diagnosi aggregata vede categorie generiche. Non dedurre preferenze individuali dai motivi dei rifiuti.

**Controlli discreti.** La [lettura del monitoraggio](../../../../apps/backend/src/dante/modules/watches/panel.py) distingue pubblicazione verificabile, copertura incompleta, nessuna corrispondenza ai controlli e assenza di conclusione. Un punto saltato, ignoto o una capacità compromessa impediscono una conclusione negativa sul periodo. Anche tutti i campioni negativi lasciano sconosciuti gli intervalli fra campioni.

**Tempi in Home.** L’[istogramma](../../../../apps/backend/src/dante/platform/observability/metrics.py) `dante.ai.stage.duration` in secondi usa solo `path=home` e `stage=acquire|transport`. La prima misura include attesa e transazione di presa. La seconda misura il trasporto unario, inclusi preparazione finale e decodifica, senza separare il calcolo interno del fornitore dalla rete. Le misure sono indipendenti dal campionamento della traccia e senza esemplari correlabili. Il tempo del lavoro sul server e la durata HTTP restano separati. Nessuna di queste misure attesta quando la persona ha visto la risposta. [Prove e limiti](../../../workstreams/44-implementation-plan/registro.md#uscita-e-diagnosi).

**Fasi nel candidato.** Il [raccoglitore locale](../../../../apps/backend/src/dante/platform/observability/phases.py) separa 25 dimensioni su otto fasi. Ogni osservazione incrementa una coppia ammessa di asse e classe. Le quantità sono raggruppate per intervallo. Il numero di combinazioni resta limitato anche quando aumentano i turni. I valori rifiutati sono contati separatamente. La diagnosi locale riparte con il processo. Per ricostruire gli effetti valgono le registrazioni del proprietario. [Ingressi e prove](../../../workstreams/44-implementation-plan/registro.md#produttori-servizio).

<a id="c23-05"></a>

## C23-05 · Indicatori e denominatori

Proposta di strumenti OpenTelemetry da mappare sulle serie effettive prima di creare pannelli. La lista è dedicata alla diagnosi. Per conti esatti ricondurre le osservazioni alle registrazioni durevoli, con deduplicazione per identità logica. L’eventuale ricostruzione di una finestra corregge il riepilogo di reporting, senza incrementare di nuovo i contatori di attività in tempo reale.

| Segnale proposto | Tipo, unità e attributi specifici | Popolazione corretta |
|---|---|---|
| `dante.ai.work.completed` | Counter, lavori per famiglia ed esito terminale | Una conclusione per incarico o occasione secondo la famiglia. Separare le revisioni annullate. |
| `dante.ai.stage.duration` | Istogramma in secondi, fase e classe di percorso | Una misura per occorrenza della fase, attesa separata dall’esecuzione. Misurare il percorso completo a parte. |
| `dante.ai.effect.unresolved` | Gauge, effetti aperti per categoria e fascia di anzianità | Stock ricavato dal proprietario, senza sommare repliche che osservano le stesse righe. |
| `dante.ai.promise.due` | Counter per prima classificazione alla scadenza e stadio promesso | Una sola osservazione per obbligo e stadio. Distinguere caso non osservato e non esigibile. Le rettifiche aggiornano la vista del proprietario, senza incrementare di nuovo il contatore. |
| `dante.ai.projection.lag` | Gauge in secondi per famiglia di proiezione | Età della prima modifica applicabile ancora non propagata, con stato dell’osservatore separato. |
| `dante.ai.dispatch.attempts` | Counter per classe di destinazione e accettazione alla fine del tentativo osservato | Ogni tentativo materiale. Una ricevuta tardiva chiarisce il registro senza generare un altro invio. |
| `dante.ai.resources.held` | Gauge, numero di riserve per stato e anzianità | Segnale operativo. La contabilità precisa per valuta e soggetto resta H22. |

**Esempio dimensionale.** 6 famiglie × 5 esiti × 3 ambienti × 2 release attive possono già produrre 180 combinazioni di una singola metrica. Un istogramma classico con 10 limiti finiti, bucket infinito, count e sum produce fino a 13 serie per combinazione, quindi 2.340 prima di ulteriori etichette. Tenere solo le dimensioni necessarie per quella decisione. Verificare driver, trasformazione e aggregazione reali. Vietate etichette per singolo utente, run o testo libero.

**Confronto offline.** Nei [campioni per il dimensionamento](21-capacita.md#c21-08) distinguere il numero di richieste da quello delle misure disponibili per ogni distribuzione. Tenere separati tempo totale, primo contenuto utile e completamento qualificato. Un valore mancante non equivale a zero. Ricostruire il picco di ingressi sulla finestra mobile e l'occupazione sulle sovrapposizioni reali. I risultati aggregati della prova non attestano telemetria di produzione.

**Ricostruzione delle popolazioni.** L'[inventario](../../../../apps/backend/src/dante/modules/intelligence/application/service_inventory.py) riceve pagine autorizzate dello stesso proprietario. Ogni identità identifica una conclusione, una revisione superata o un tentativo materiale nel proprio spazio. Correggere una ricevuta non riscrive l'accettazione osservata a fine tentativo. Per effetti, riserve e propagazioni prevale la revisione più alta nota al taglio, comprese le chiusure. Riserva trattenuta e irrisolta condividono la chiave e conservano l'origine temporale. Il ritardo considera la modifica aperta più vecchia della famiglia. L'uscita aggregata indica copertura, salute dell'osservatore e soglia di età fornita dal gestore. Nessun aggiornamento incrementale durante la ricostruzione.

**Stock nativo e misure proposte.** La [lettura privata](../../../../apps/backend/src/dante/modules/chat/service_inventory.py) aggrega turni, tentativi e ultima prova monetaria, ricevute in attesa, controlli e copie da pulire con un solo riferimento temporale PostgreSQL. Applica la finestra ai flussi e conserva le pendenze più vecchie. Le copie ritirate senza data certa rendono incompleta la ricostruzione. Il [laboratorio](../../../../apps/backend/tooling/ai_lab/service_series.py) usa un misuratore isolato per fotografia sintetica. Esige storia iniziale per ciascuno stadio dichiarato, stessa finestra, copertura e segnale di vita. La lettura corrente del pannello da sola non fornisce la storia iniziale. Il laboratorio verifica forma e valori OTLP a ogni raccolta. Prima di abilitare serie aggiuntive in esercizio occorre misurare cardinalità, costo e trasformazioni nello stack di destinazione.

<a id="c23-06"></a>

## C23-06 · Indicatori di servizio, allarmi e silenzio tecnico

Il contatore descrive quanto era noto alla prima classificazione. Per gli indicatori rettificati usare il [prospetto per coorte](raccordi.md#misure) calcolato dalle prove con una data di osservazione esplicita. Un grafico basato unicamente sui contatori non ricostruisce le rettifiche tardive.

Per una finestra chiusa calcolare l’indicatore sugli impegni **scaduti nella finestra**. Definire prima cosa conta come adempimento, quali rinunce precedenti rendono l’obbligo non esigibile e come il silenzio autorizzato incide sul tipo di mandato. Non rimuovere errori o esiti ignoti per migliorare la percentuale. Se la copertura dell’inventario stesso è dubbia, indicatore non qualificato.

Esempio con cento obblighi esigibili di pubblicazione. Novantatré confermati in tempo, due in ritardo, tre senza pubblicazione e due incerti. Quota provata 93%, limite superiore 95% se entrambi gli incerti risultassero puntuali. Non usare 93/95 come tasso di puntualità. Separare gli avvisi di cui si prometteva una fase diversa. Con zero obblighi, indicatore non applicabile. Una serie telemetrica assente richiede controllo indipendente della sorgente.

Per un obiettivo di disponibilità S definito sul medesimo servizio, `burn_rate = frazione_di_eventi_non_buoni / (1 − S)` con S strettamente minore di uno. Soglia e finestre richiedono un obiettivo approvato. Combinare una finestra lunga per rilevanza e una breve per stabilire se l’incidente è ancora attivo. Con traffico scarso usare anche conteggio assoluto, lavoro più vecchio e stato di vita della sorgente. Nessun budget di errore per violazioni di accesso o doppie mutazioni.

**Regole di instradamento.**

- Allarmi operativi reali limitati all’ambiente di produzione e al proprietario di servizio. Rispettare il [contratto esistente](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/development/observability-runbook.md#L401-L434) con espressione numerica e confronto separato. Un arresto volontario di sviluppo non alimenta il canale PROD.
- Raggruppare per ambiente, servizio, classe di guasto e responsabile. Sopprimere ripetizioni ridondanti durante lo stesso incidente. Concedere una nuova segnalazione per peggioramento, nuovo impatto o superamento dell’intervallo di escalation. Una regola padre può attenuare avvisi derivati ma non violazioni indipendenti di sicurezza.
- Separare assenza fisiologica di eventi e mancanza di un segnale di vita obbligatorio. Prevedere un controllo indipendente della catena di notifica. Il promemoria personale e l’alert all’operatore non si sostituiscono.
- Confermare la risoluzione con letture correnti e finestra di stabilità. Una coda svuotata eliminando lavori scaduti richiede comunque riconciliazione degli obblighi mancati.

**Attuazione nel motore.** Il [prospetto](../../../../apps/backend/src/dante/modules/intelligence/application/service_report.py) separa lavoro, tentativi e consultazioni. Per ogni stadio seleziona le scadenze nell’intervallo semiaperto e la revisione più recente conosciuta all’istante scelto. Distingue esclusioni motivate, fatti puntuali, tardivi, mancati e ignoti. Una versione in conflitto non può prevalere per ordine di arrivo. La qualifica dell’inventario e il controllo del segnale di vita sono indipendenti.

Nel [pannello privato](../../../../apps/backend/src/dante/modules/chat/move_diagnosis.py) la query aggregata considera le ricevute delle occorrenze e dei piani. Il termine è esclusivo. Una pubblicazione valida è tempestiva per costruzione, una scadenza accertata è mancata, il ritiro precedente esclude l’obbligo e la pendenza residua resta ignota. Una risposta rettificata non incrementa contatori. Questa misura della registrazione non certifica la visibilità sul dispositivo. [Esecuzione locale](../../../workstreams/44-implementation-plan/registro.md#consegna-oltre-copia).

**Due finestre.** Il [calcolo](../../../../apps/backend/src/dante/modules/intelligence/application/service_health.py) richiede uno stadio e parametri espliciti. Per ogni quota di puntualità compresa fra L e U il consumo è compreso fra `(1-U)/(1-S)` e `(1-L)/(1-S)`. Confrontare entrambi i limiti sulle due finestre. L'inventario incompleto impedisce una conclusione. La prima fotografia richiede la storia delle prove note alla scadenza. La query privata calcola entrambe le finestre correnti in una sola istruzione PostgreSQL e lascia assente la fotografia storica.

Il motore restituisce una decisione per gruppo. I segnali indipendenti di sorgente e canale sono ingressi espliciti. Una finestra storica riletta oggi conserva il proprio termine. Il ripristino richiede continuità delle letture e riconciliazione. Solo i guasti derivati di servizio sono attenuabili dal padre. Il [registro tecnico](../../../../apps/backend/src/dante/modules/intelligence/service_incident.py) serializza anche la prima lettura del gruppo, persiste stato e avviso nella stessa transazione e affida solo l'avviso più vecchio. Dopo un riscontro perso conserva l'identità di consegna e rinnova la presa. Il destinatario deve riconoscere quella stessa identità. Un riscontro scaduto non chiude una presa successiva. Il gestore fornisce gruppo di produzione, classi d'impatto, tempi, obiettivo e canale. Nessuna destinazione implicita. [Prova su PostgreSQL e destinatario isolato](../../../workstreams/44-implementation-plan/registro.md#produttori-servizio).

**Ambiente degli allarmi.** Il [generatore Grafana](../../../../tooling/observability/grafana_acceptance.py) conserva le espressioni del catalogo per gli otto identificatori operativi. Un ambiente di destinazione incompatibile ferma il piano prima dell’accesso. L’unica sonda locale conserva il proprio gruppo temporaneo. [Procedura ed evidenza necessaria per l’attivazione](../../../development/observability-runbook.md#integrated-operational-acceptance-procedure).

<a id="c23-07"></a>

## C23-07 · Campionamento, guasti e diagnosi ripetibile

Mantenere come riferimento la [configurazione di base](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/observability-runtime-contract.md#L238-L285) con campionamento predefinito delle tracce backend al 10%, sessioni Web al 10% e buffer limitati. Verificare le impostazioni effettive. Una traccia non campionata all’origine non può essere recuperata con una selezione successiva. Eventuale campionamento a fine traccia richiede memoria, attesa, instradamento coerente e prova di minimizzazione sul percorso completo. Nessun evento obbligatorio dipende dal campionamento.

**Procedura di diagnosi della doppia card.**

1. Verificare chi può conoscere l’esito e individuare una sola occasione con riferimenti consentiti. Se mancano dati, chiedere il minimo indizio utile oppure dichiarare il limite.
2. Ricostruire decisione, stato attuale, numero di effetti nativi e di pubblicazioni, tentativi e revisioni. Separare due operazioni da una sola operazione resa due volte.
3. Verificare se il problema è nato prima dell’uscita, nel consumo, nella superficie o nella riconciliazione. In assenza di telemetria di visualizzazione non attribuire il difetto al dispositivo.
4. Se l’azione potrebbe ripetersi, contenerla presso il proprietario. Conservare la prova minima dell’anomalia. Correggere una vista o un saldo mediante l’operazione autorizzata, senza rieseguire la richiesta.
5. Trasferire a H25 un caso sintetico riproducibile con ordine degli eventi, esito atteso e segnali che permettono di distinguerlo. Chiudere con esito provato o incertezza specifica, mai con la sola scomparsa dell’alert.

Con Alloy o Grafana indisponibili devono rimanere attivi il limite locale, la chiusura controllata e la segnalazione di perdita quando osservabile. Evitare code illimitate, arresto dell'applicazione per indisponibilità del vendor e scrittura di payload su file di emergenza. Se invece mancano la ricevuta obbligatoria o il controllo di accesso, bloccare la singola conseguenza dipendente.


**Perdite osservabili.** Il [riepilogo del processo](../../../../apps/backend/src/dante/platform/observability/export_health.py) separa scarto di proiezione, errore di esportazione e residuo dopo lo svuotamento. Un arresto incerto lascia ignoto il residuo. I dati non campionati non entrano nel conteggio. Le [prove mirate](../../../workstreams/44-implementation-plan/registro.md#segnali-servizio) usano il trasporto HTTP reale verso un ricevitore isolato senza coinvolgere la destinazione operativa.
