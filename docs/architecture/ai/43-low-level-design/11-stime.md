# H11 · Apprendimento personale e adattamento · Specifiche

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r07) · [Architettura](../42-high-level-design/11-apprendimento.md) · [Fonti e codice](../42-high-level-design/10-14-evidenze.md#h11) · [Scenari](10-14-accettazione.md#ac11) · [Revisione](10-14-revisione.md)

**22 dicembre 2026 · Contratti logici.** Le tracce seguenti sono proiezioni logiche con finalità distinte. La loro identità non richiede una nuova tabella o un nuovo servizio di rete. Una famiglia priva di regola di riuso e conservazione opera entro il lavoro corrente oppure resta neutra.

<a id="c11-01"></a>

## C11-01 · Osservazioni ammissibili

Confrontare istante del fatto e istante di ricezione in UTC prima della deduplicazione. Due rappresentazioni dello stesso istante devono coincidere. Due occorrenze diverse della stessa ora civile restano distinte. Una fonte ritirata invalida il denominatore che contribuiva a dimostrare, anche se non forniva direttamente alcuna registrazione. Valutare a parte le misure che hanno ancora una base indipendente.

**[Provenienza delle registrazioni](../../../workstreams/44-implementation-plan/registro.md#fonti-stime).** Per ogni tentativo la base della stima distingue la sessione, la versione temporale corrente, la prima modalità di acquisizione e l’eventuale rettifica. Il [lettore PostgreSQL](../../../database/dictionary/routines/list_self_activity_estimate_attempts.json) riconosce le ricevute di avvio e di inserimento manuale, inclusa la creazione nell’editor. Senza prova univoca lascia ignota l’origine. Chiudere un timer non costituisce una rettifica. Il risultato finale attestato separatamente conserva la provenienza delle durate.

Per il profilo interno, identificare ogni contributo con radice, versione e riferimento della fonte. Distinguere inserimento manuale, timer, importazione, ricostruzione e automatismo. A parità di osservazione accettare più ricevute solo se il fatto del titolare coincide, inclusi istanti, versione, stato, radici e intervalli. Una copia aggiunge provenienza senza aumentare il campione. Il ritiro di una copia lascia valide le altre prove autorizzate. Ritirare la radice o la revisione rende inutilizzabili anche le copie. Se viene meno una radice necessaria ricalcolare l’aggregato dalla fonte. Non considerare il dato mancante uno zero. Gli adattatori esterni rimangono esclusi dal percorso nativo.

Per il [tempo attivo personale](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove) risolvere prima revisioni e pause della singola sessione, poi unire i segmenti in istanti assoluti entro il periodo civile. Per il numero di sessioni contare invece le identità distinte. La stima di una singola attività mantiene la sua popolazione. Non sommare stime o durate per attività per ricostruire il tempo personale.

`Observation(ref, rev, subject, kind, event_time, received_at, origin, occurrence_ref, measure, capture_state, lineage, applicability, controls)`. Chi esegue un comando può essere diverso dal soggetto. La provenienza distingue inserimento manuale, timer, importazione, ricostruzione e azione automatica. Risolvere revisioni e sostituzioni prima delle aggregazioni. Se mancano collegamenti certi, evitare l’unione automatica di record simili.

| Stato della fonte | Durata di esercizio | Frequenza e comportamento |
|---|---|---|
| Pianificata futura | Nessuna durata effettiva. | Non ancora un’occasione conclusa. |
| In corso o in pausa | Solo segmento accertato se chiesto. | Esclusa dalle durate complete. Una pausa non chiude una sessione. |
| Interruzione attestata come esito finale | Solo intervalli documentati, esclusi dal campione delle durate complete. | Esito risolto senza completamento. Una pausa o la semplice fine di una registrazione non attestano un’interruzione. Vedi [K35](../../personal-knowledge/46-personal-knowledge-lld/10-apprendimento.md). |
| Da verificare | Mancante per le domande che esigono chiusura. | Conservare nel conteggio delle occasioni attese quando eleggibile. |
| Non svolta esplicita | Nessun campione di durata di una seduta svolta. | Può contare come occasione non realizzata secondo il criterio. Le figlie a cascata non sono ulteriori scelte indipendenti. |
| Registrazione pari a zero | Valore osservato se valido per la misura. | Non dedurre automaticamente «non svolta». Verificare regola di completamento. |
| Svolta con pause o figlie | Per lavoro attivo usare la definizione del dominio. Unione dei segmenti ammessi sulla stessa risorsa evitando duplicazioni padre/figlie. | Distinguere sessione, sottosessione e attività come unità statistiche. |
| Correzione tardiva | Sostituire il contributo attivo quando la lettura è corrente. | Per «cosa mi avevi suggerito» distinguere l'evidenza disponibile allora dal ricalcolo odierno, sempre sotto permessi correnti. |

Un log di modifica prova l’avvenuta modifica. Non prova la causa. Si può registrare la ragione fornita dalla persona se pertinente e consentita, senza completare i campi ignoti per inferenza.

<a id="c11-02"></a>

## C11-02 · Contratto di confronto

`ChoiceContext` collega un insieme di soluzioni verificate alla vista di C08, alla scelta e alle eventuali correzioni. Esempio ridotto per un confronto mattina/pomeriggio.

```json
{
  "v": 1,
  "choice": "c17",
  "question": "first_slot_am_vs_pm",
  "eligibility_revision": "offer-4",
  "comparison_group": "same-work-same-cost",
  "feasible_classes": ["am", "pm", "evening"],
  "presented": [{"class":"am","rank":1},{"class":"pm","rank":2}],
  "exposure_basis": "rendered_same_view",
  "default": null,
  "policy_revision": "neutral-2",
  "selection": {"class":"pm","actor":"person","mode":"manual"},
  "opportunity_changed": false,
  "outcome": "pending"
}
```

Il server deriva identità e relazione con le offerte dalla vista emessa. Gli eventi del client segnalano esposizione tecnica con affidabilità limitata. Non provano lettura. Ammettere il confronto solo se entrambe le alternative sono identificate nella revisione mostrata, praticabili alla scelta e comparabili rispetto alla domanda. Una selezione sul secondo dispositivo riferita alla medesima decisione non crea un secondo campione. Una scelta di pm in questo esempio non è una vittoria su evening. Se il motivo decisivo era un prezzo diverso mancante nel gruppo, declassare la confrontabilità.

Proiettare le proprietà minime necessarie, per esempio presenza di un’alternativa mattutina, posizione e classe di costo, senza memorizzare l’elenco privato degli impegni. Se il lavoro richiede la possibilità di riesaminare una dimensione mai registrata, ricominciare a raccogliere solo con la facoltà pertinente. Evitare di ricostruirla dal calendario di oggi.

<a id="c11-03"></a>

## C11-03 · E0 ed E1

1. Risolvere dimensione, data ed eccezioni secondo C09-05–07. Un divieto o un valore dichiarato applicabile prevalgono sulla stima per il medesimo ambito. Per «fammi vedere com’è andata» la regola di proposta non altera le misure consuntive.
2. Fissare prima del calcolo unità, periodo civile, versione del metodo, misura, inclusioni, esclusioni, popolazione attesa e disegno di confronto. Distinguere giorni feriali, turni o altro solo se rilevante e ammesso. Se lo strato è troppo piccolo, consentire aggregazione più ampia esclusivamente se conserva il significato e dichiararne l'ambito.
3. Chiudere con H10 il denominatore quando necessario. Assegnare ogni occasione a un solo esito di osservazione pertinente. Tenere separati incerto, escluso con motivo e valore presente. Una popolazione attesa ignota consente al più «tra le registrazioni disponibili». Non costruire una copertura percentuale fittizia.
4. Sulle durate attive comparabili ordinate usare mediana, estremi osservati e numerosità. Con n pari la mediana è la media dei due centrali. Per valori discreti mantenere l’unità e distinguere un valore descrittivo da una durata ammessa dal metodo. Quantili opzionali richiedono convenzione di calcolo e versione. Nessuna garanzia predittiva dai soli estremi storici.
5. Restituire `Estimate(question, cohort_rev, as_of, units, observed, missing, excluded, denominator_status, location, spread, use_limit, invalidators)`. Limiti separati per descrizione, scenario prudenziale e uso ordinante. Un indicatore di confidenza del modello linguistico non entra nel calcolo.

**Esempio.** Otto occasioni concluse eleggibili. Cinque sedute complete di 30, 35, 40, 50 e 60 minuti, una non svolta e due da verificare. Mediana delle complete 40. Stati conosciuti 6 su 8. Se conta ogni seduta completa, il numero finale è fra 5 e 7 su 8 sotto quelle ipotesi. La frequenza condizionata alle sole occasioni risolte è 5 su 6 e risponde a una domanda diversa. Il margine di 10 minuti necessario a prepararsi rimane esterno ai minuti di esercizio. Se i due mancanti sono sistematicamente le attività più lunghe, la mediana osservata può sottostimare la durata tipica.

Per il conteggio delle occasioni, ogni unità obbligatoria deve appartenere all’inventario della popolazione richiesta. Due letture della stessa fonte con revisioni o permessi discordanti impediscono la chiusura. Una ripetizione identica è neutra. Restano descrivibili le misure autorizzate indipendentemente dal totale. Senza denominatore verificato restano ignoti copertura e limite superiore dei completamenti, anche con zero osservazioni. La distinzione fra unità e dipendenze in [H10](10-prove.md#c10-02) resta valida per i fatti che condividono una stessa origine.

<a id="c11-04"></a>

## C11-04 · E2 come spareggio reversibile

Il produttore del confronto privato deve attestare l’insieme ordinato e la concessione vigente. Per un’attività associare a ciascuna alternativa il suo intervallo e dichiarare il fuso dell’agenda. Verificare l’identità attiva e le [regole applicabili](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-07) prima di aprire lo storico e prima di consegnare l’ordine. Il semplice diritto di consultare il gruppo rimane distinto dall’idoneità di una collocazione. Se manca un riscontro o cambia la generazione restituire l’ordine neutro del pianificatore. Questo controllo non autorizza alcuna modifica dell’agenda.

Confrontare le revisioni e gli istanti in UTC. Contare solo decisioni manuali indipendenti con tipi verificati. Il ritiro di una radice già noto alla data di valutazione esclude anche le copie sotto un altro identificativo. Ricontrollare la popolazione e la concessione anche a parità di contenuto. La ripresa dopo una pausa richiede una nuova lettura delle autorizzazioni.

Per la [consegna di un gruppo](../../personal-knowledge/46-personal-knowledge-lld/10-apprendimento.md#spareggio-interno) il permesso vale per l’elenco esatto in quell’ordine. Il pianificatore resta responsabile della fattibilità. Vincoli, durata e contenuto delle alternative rimangono invariati. In assenza del permesso non leggere la storia delle scelte.

Il chiamante consegna un gruppo di equivalenza definito esplicitamente da H12, l’ordine neutro deterministico e le dimensioni ammissibili. Se non esiste un gruppo valido, restituire l’ordine ricevuto senza consultare il profilo. Prima proposta limitata a **un confronto binario** entro gruppo. Per più opzioni raggruppare su una sola caratteristica autorizzata, preservare l'ordine interno e tornare a neutro in presenza di dipendenze o preferenze cicliche. Evitare confronti a coppie non transitivi passati direttamente a un algoritmo di ordinamento.

Per ogni episodio indipendente con entrambe le opzioni esposte, distinguere scelta A, scelta B, rinuncia, automatismo e ignoto. Escludere precompilazioni confermate senza vera scelta, decisioni già obbligate e ripetizioni. Conservare rinunce ed esclusioni come diagnostica se ammesso. Un cambio prima dell’adozione sostituisce la selezione nell’episodio. La rettifica successiva è collegata e può invalidare la sua interpretazione.

La [proposta di fascia da confermare](09-consolidamento.md#c09-11) usa le scelte volontarie per mostrare un’ipotesi. La sua soglia non abilita lo spareggio E2 né il riordino di un piano.

**Specifica conservativa.** La politica per famiglia indica intervallo massimo di osservazione, minimo di episodi e periodi indipendenti, dimensione minima del vantaggio e fattori di confondimento da verificare. Senza politica qualificata E2 rimane neutro. Confrontare la direzione del vantaggio per periodo e per posizione di esposizione quando rilevante. Se una sola posizione rende impossibile distinguere scelta e ordine, oppure la direzione si ribalta rimuovendo un periodo dominante, astenersi. Richiedere margine anche rispetto all'influenza di un singolo episodio.

Una variante regolarizzata valutabile è `d = (a − b) / (a + b + 2λ)`, con λ positivo e conteggi indipendenti delle scelte A e B. L’indice tende a zero su pochi dati. Con 3 contro 1 e λ illustrativo pari a 2 si ottiene 0,25. Non è una probabilità di preferenza e non risolve la selezione distorta. Non applicarlo per decidere se violare un limite o informare spontaneamente. Il confronto con la regola semplice richiede un problema osservato, senza introdurre un quarto esperimento prioritario.

<a id="c11-05"></a>

## C11-05 · Fasi temporali, invalidazione e riuso

| Evento | Azione immediata | Ripresa |
|---|---|---|
| Nuovo regime dichiarato | Chiudere applicabilità del vecchio intervallo per le dimensioni coinvolte. | E0 attivo, E1 separato per periodo, E2 neutro finché necessario. |
| Correzione di durata o soggetto | Bloccare le stime dipendenti, anche le finestre cui il record apparteneva prima. | Ricalcolare vecchia e nuova popolazione. Se cambia la selezione dei comparabili ricostruire la coorte. |
| Nuova registrazione tardiva | Invalidare aggregati per intervallo e criteri, inclusi quelli che risultavano vuoti. | Ricalcolare in tempo dell’evento, registrando l’istante di conoscenza. |
| Ritiro di una fonte o rifiuto della deduzione | Escludere subito il suo uso nella risposta, nella graduatoria e nelle occasioni accodate. | Da basi indipendenti soltanto se ancora ammesse e se l’esclusione di C09-15 lo permette. |
| Indicazioni recenti incoerenti | Ridurre il peso fino al ritorno a neutro. Nessuna nuova regola automatica. | Riesaminare su nuovi dati comparabili oppure chiedere un chiarimento se la scelta cambia materialmente. |

Legare ogni proiezione a revisione della politica, frontiere delle popolazioni e generazione di revoca. Un worker che completa dopo un ritiro deve fallire il controllo di pubblicazione. Se una misura è ricostruibile a costo accettabile, conservarla solo nella richiesta. I dati necessari a spiegare una proposta passata sono soggetti agli stessi limiti dei dati di partenza.

<a id="c11-06"></a>

## C11-06 · Scoperta e prova di utilità

La scoperta ammette un tema solo con scopo e superficie abilitati. Deduplicare le fonti della stessa menzione. Registrare separatamente richiesta per sé, per altri, esempio, citazione e contenuto suggerito dal sistema. Le interazioni generate dalla stessa raccomandazione appartengono alla medesima origine. Se il catalogo è esterno inviare solo criteri pubblicabili. L'incontro fra opportunità e agenda avviene nel servizio Dante. Passare a H14 motivo leggibile, validità, livello di evidenza, eventuale conflitto e controllo di soppressione. Nessuna consegna diretta da H11.

**[Profilo locale](../../../workstreams/44-implementation-plan/registro.md#criteri-vigenti).** Separare i contenuti già qualificati dal titolare del catalogo dalle occasioni derivate da prove personali. Per queste ultime vincolare persona, occasione, versione materiale, politica, generazione e termine. Scartare conflitti e soppressioni. Il profilo ammette una dichiarazione diretta indipendente. Una richiesta per sé, da sola, non equivale a tale dichiarazione. Ricondurre le copie alla stessa radice, escludere quelle originate dalle schede e ripetere il controllo alla restituzione. Il produttore deve fornire le ascendenze complete. Questo controllo non attiva la ricerca di interessi deboli.

**[Provenienza tra più fonti](../../../workstreams/44-implementation-plan/registro.md#origini-scoperta).** Valutare le dichiarazioni rispetto al metodo effettivo e alla relativa versione materiale. Una catena con origine indotta, un ciclo e le copie dipendenti non costituiscono una dichiarazione autonoma. Conservare le altre radici indipendenti. Per la stessa occasione e versione, le fonti ammesse devono concordare sulle radici qualificate. Una copia priva del vincolo personale non consente di aggirarlo. Tra prove equivalenti mantenere il termine più vicino e ripetere il controllo alla consegna.

Per i criteri di [confronto appaiato e validità temporale](../../personal-knowledge/46-personal-knowledge-lld/10-apprendimento.md) applicare K37–38. La proposta di fascia K36 resta indipendente dall’ordinamento E2.

Nel [confronto per famiglia](../../../workstreams/44-implementation-plan/registro.md#letture-comparabili) verificare il legame con la stessa decisione per ogni coppia prima di aggregare. Due previsioni scambiate possono lasciare invariato l’insieme degli identificativi. Mostrare separatamente le esclusioni osservabili, raggruppando come indisponibili quelle fuori ambito. Non ricavare una motivazione da un’assenza di prove.

Per una futura qualificazione dividere i casi per tempo e per episodio. Le caratteristiche devono essere disponibili alla data della previsione. Confrontare errori assoluti di durata, sottostime, tasso di astensione e copertura per famiglia. Per E2 confrontare con l’ordine neutro sullo stesso insieme, separando correzioni esplicite, omissioni, scelte forzate e posizioni. Su dati prodotti da una politica deterministica senza supporto per altre azioni non dichiarare l'utilità causale di quelle mai presentate. Un incremento di clic non equivale a progresso nell’obiettivo.
