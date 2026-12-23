# H09 · Regole personali, dimensioni, tempo e conflitti

[HLD](../42-high-level-design/09-memoria.md) · [Ammissione](09-ammissione.md) · [Transazioni](09-consolidamento.md#c09-10) · [Controllo](09-controllo.md) · [Casi](09-accettazione.md)

Il caso principale riprende [R01](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r01-regole) e la [base del candidato](../42-high-level-design/09-evidenze.md#codice). La famiglia scelta è una preferenza su una specifica attività. Altre famiglie possono condividere il protocollo di decisione ma devono definire valori e comportamento propri.

<a id="c09-05"></a>

## C09-05 · Identità, dimensione e tempo

Distinguere chi possiede la regola, a chi si applica, quale oggetto descrive, quale proprietà cambia e in quali circostanze. La chiave logica di ricerca comprende compartimento, titolare, soggetto, famiglia, identificatore stabile del bersaglio, dimensione e scopo. Condizione, validità, livello e revisione distinguono le possibili disposizioni sulla stessa chiave. Il titolo è un ausilio alla risoluzione. Una rinomina non sposta automaticamente la regola su un’altra attività.

| Dimensione | Valore e unità | Semantica del caso iniziale |
|---|---|---|
| Durata preferita | Minuti interi positivi. Il candidato accetta 1–1.440 per la propria grammatica. | Obiettivo morbido riferito alla durata del blocco. Temporal verifica i limiti reali dell’attività e la compatibilità con sessioni e offerta. |
| Fascia preferita | Mattino, pomeriggio o sera nel vocabolario supportato. | Valutare l’inizio nella [fascia civile concordata](#fasce-attivita). Un orario esterno resta proponibile se compatibile con i vincoli. |
| Indisponibilità o divieto | Predicato di dominio distinto dalla preferenza, con condizione e durata. | «Mai la sera» esclude qualsiasi sovrapposizione con la sera per l’attività risolta. Un divieto non può essere compensato da un punteggio migliore. |
| Sospensione di eredità | Nessun valore preferito per la sola dimensione interessata durante il perimetro indicato. | Blocca la ricaduta sulla preferenza di livello inferiore e sulle sue inferenze sostitutive. Non rimuove un’indisponibilità. |

**Validità civile.** Intervalli semiaperti con inizio incluso e fine esclusa. Nel profilo italiano dell’esempio, «questa settimana» detto giovedì 14 gennaio 2027 alle 12 in Europe/Rome vale per le nuove decisioni dalla sua adozione fino a lunedì 18 alle 00.00 locali. Non aggiornare implicitamente i giorni precedenti. Una data retroattiva esplicita richiede anche il tempo di registrazione della correzione. Usare il calendario locale per il confine e poi l’istante corrispondente. Non aggiungere un numero fisso di ore alle settimane con passaggio DST.

**Decorrenza futura delle preferenze di attività.** Risolvere la data civile nel fuso dell’agenda al momento della dichiarazione e mostrare data e fuso prima della conferma. Un giorno della settimana indica la prossima occorrenza di quel giorno. La conferma rivalida la richiesta originale, il bersaglio, il fuso e la revisione. Rifiutare una conferma tardiva senza spostare la data. Il cambio riguarda solo durata e/o fascia preferita per l’attività individuata. Lascia intatti frequenza, collocazioni, consuntivi ed eccezioni indipendenti.

Conservare separati istante di adozione e inizio di validità. Tra le disposizioni note e applicabili dello stesso livello e campo, confrontare il più recente fra adozione e decorrenza di ciascuna e, a parità, la generazione. Una correzione del valore corrente fatta prima della decorrenza non annulla il cambio futuro. A parità di data e campo, mostrare solo l’ultima versione programmata. Una modifica dal profilo conserva istante e zona originali. L’annullamento confermato ritira tutte le versioni di quel solo campo alla data ancora futura. Impedire che una pagina precedente alla decorrenza modifichi per errore la regola entrata in vigore.

**Applicazione alla data bersaglio.** Una domanda posta domenica per il lunedì successivo utilizza la validità del lunedì. Per una preferenza di inizio usare l’inizio candidato. Per un divieto di occupazione controllare qualsiasi sovrapposizione. Per una regola che deve coprire tutto il blocco verificare entrambe le estremità. Per un riepilogo di giornata con più regole attive in momenti diversi restituire segmenti della giornata o dichiarare la variazione. Non ridurre il giorno intero a un solo valore scelto arbitrariamente.

**Cambio di fuso.** Un’eccezione già adottata mantiene il confine nel fuso originario. Una preferenza che segue l’ora locale della persona richiede una modalità esplicita e un riferimento alla zona applicabile. Una data risolta in un turno precedente non scorre con il dispositivo. Se prima della conferma cambiano zona, settimana o bersaglio, riesaminare la proposta e non riusare il vecchio «sì» per un significato diverso.

<a id="c09-06"></a>

## C09-06 · Modifica parziale e sospensione

Firma proposta `prepare_rule_change(target, layer, validity, conditions, field_operations, expected_revision, request_scope) → proposta verificata oppure motivo di arresto`. La vista di confronto mostra sia la regola direttamente modificata sia l’impatto sulla preferenza applicabile. Il comando inoltrato al proprietario è costruito dall’applicazione dopo la risoluzione.

| Operatore proposto | Frase | Effetto sul livello interessato |
|---|---|---|
| KEEP | «Il resto uguale» oppure campo non menzionato in una modifica parziale. | Nessuna modifica. Conserva valore e origine del livello, compresa l’eventuale assenza che lascia ereditare. |
| SET | «Porta la durata di base a 30 minuti». | Imposta quel valore sul livello indicato, con unità e validità verificate. |
| REMOVE_OVERRIDE | «Annulla l’eccezione del mattino». | Rimuove la disposizione locale interessata. Ricalcola l’eredità dalla base attuale. |
| MASK | «Questa settimana non ho preferenze di orario». | Sospende la preferenza di fascia per quel perimetro, senza recuperare la base o una stima equivalente. |
| RETIRE_BASE | «Non tengo più la sera come preferenza di base». | Ritira soltanto quella dimensione durevole. Eventuali altre eccezioni autonome vengono valutate distintamente. |
| RESTRICT | «Mai la sera». | Inoltra una proposta di limite al proprietario competente. Se non è supportata, dichiararlo senza simulare la regola con un campo vuoto. |

<a id="fasce-attivita"></a>

**Decisione del titolare per AC09-17.** Nell’ora civile dell’agenda, notte [00, 06), mattina [06, 12), pomeriggio [12, 18), sera [18, 24). Per una fascia preferita conta l’inizio. Il vocabolario delle preferenze resta quello di C09-05. Un divieto vale per qualunque sovrapposizione positiva con una delle quattro fasce. Le 18 esatte sono un termine consentito per «mai la sera». Una fine alle 18:01 viola il limite.

RESTRICT esplicito, diretto e univoco salva subito il limite per l’attività indicata o identificata nel turno precedente del ramo. Senza bersaglio certo chiedere il titolo. Nessuna estensione a tutte le attività di studio. Il limite è indipendente dai campi di base e settimanali, prevale su una preferenza incompatibile e si rimuove solo dopo riepilogo e conferma. RETIRE_BASE ritira il solo campo indicato e non introduce limiti. Una rettifica con sostituzione mostra insieme valore precedente e nuovo.

Non accettare null come operazione implicita. Una sola operazione per dimensione e livello in una modifica normalizzata. Se il testo contiene una rettifica inequivoca, mantenerne la traccia e applicare l’ultima intenzione risolta. Se contiene istruzioni incompatibili prive di rettifica, chiedere la distinzione. Non interpretare «cancella tutto» come modifica parziale se il perimetro è incerto.

### Esempio del comando interno

Esempio illustrativo per «da ora porta la durata di base a mezz’ora e lascia il resto uguale». L’attività è già risolta. Gli alias non sono identificatori pubblici. La revisione attesa appartiene alla base. Poiché il riscontro descrive anche la settimana, il compositore deve rileggere l’eccezione corrente dopo la modifica.

```json
{
  "family": "activity_preference",
  "version": 1,
  "target_ref": "inglese-A",
  "layer": "base",
  "expected_revision": "base-7",
  "request_ref": "turn-42",
  "clause_ref": "duration-change",
  "field_operations": [
    {"field": "minutes", "op": "SET", "value": 30},
    {"field": "period", "op": "KEEP"}
  ]
}
```

La chiave dell’operazione comprende anche titolare e tipo di comando derivati nel perimetro autenticato. Il servizio non accetta un identificativo di titolare dichiarato dal modello. KEEP non copia nell’oggetto di base il valore della fascia momentaneamente visibile per effetto dell’eccezione. Se l’effetto approvato è «mantieni invariato anche il risultato settimanale» allora la revisione dell’eccezione diventa parte delle precondizioni del comando.

### Sequenza di riferimento

| Passo | Base | Eccezione settimanale | Risultato nella settimana | Risultato dopo la settimana |
|---|---|---|---|---|
| 0 · Iniziale | 45, sera | Assente | 45, sera | 45, sera |
| 1 · Solo questa settimana al mattino | 45, sera | Fascia mattino. Durata ereditata. | 45, mattino | 45, sera |
| 2 · Durata di base 30, resto uguale | 30, sera | Fascia mattino. Durata ereditata. | 30, mattino | 30, sera |
| 3 · Nessuna fascia preferita questa settimana | 30, sera | Fascia sospesa | 30, libera da preferenza | 30, sera |
| 4 · Annulla la sospensione locale, torna alla base | 30, sera | Nessuna disposizione locale di fascia | 30, sera | 30, sera |
| 5 · Togli la preferenza serale di base | 30, nessuna fascia | Nessuna | 30, nessuna fascia | 30, nessuna fascia |

Nel passo 3 la sospensione sostituisce la disposizione settimanale sulla stessa dimensione. Il passo 4 elimina il livello locale. «Annulla l’ultima modifica» è una richiesta diversa. Se la versione precedente è ancora disponibile e ripristinabile, proporre il ripristino del mattino come nuova revisione. Se è stata legittimamente eliminata o un altro client è intervenuto, non inventare il valore precedente.

<a id="c09-07"></a>

## C09-07 · Applicabilità e precedenza

Firma proposta `resolve_effective_rules(subject, target, purpose, target_interval, evaluation_time, knowledge_cutoff, current_access) → decisioni per dimensione con basi e limiti`. La lettura non aggiorna la stabilità del dato. Per ogni dimensione distinguere valore applicato, maschera attiva, assenza di valore, condizione irrisolta, conflitto o esclusione. Filtrare i motivi esposti in base ai diritti del destinatario.

1. Verificare autorità attuale, compartimento, esclusioni, pausa e soppressioni prima della selezione. Una restrizione di uso personale non disabilita un limite operativo inderogabile posseduto dal dominio.
2. Verificare soggetto e bersaglio. Se l’attività è ritirata non passare la regola a una nuova attività omonima. Se un’operazione di dominio ha stabilito un’identità successiva, usare solo la relazione ammessa.
3. Stabilire quali versioni erano note entro la data di conoscenza richiesta e quali coprono il momento da valutare. Per una query corrente usare il dato attuale ammesso. In una ricostruzione storica applicare comunque i diritti di oggi.
4. Valutare ciascuna condizione con esito vero, falso o ignoto. Le condizioni false escludono la regola. Per quelle ignote confrontare le conseguenze plausibili. Non imporre il ramo più probabile. Se il risultato utile è lo stesso con entrambe le interpretazioni, proseguire senza domanda.
5. Applicare prima i limiti vincolanti riconosciuti da dominio e mandato. Se incompatibili fermare il risultato interessato o proporre una modifica esplicita. Un’eccezione morbida non consente di infrangere un vincolo.
6. Fra preferenze applicabili, rispettare la sostituzione esplicita e l’ordine dei livelli della famiglia. Nel caso iniziale una decisione sulla singola istanza può prevalere su un’eccezione settimanale pertinente, che può prevalere sulla base. I livelli agiscono separatamente per proprietà. A parità di proprietà una MASK impedisce il ripiego su livelli inferiori.
7. Fra ambiti diversi confrontare la reale inclusione. Se una regola vale in ufficio e una il venerdì, nessuna contiene necessariamente l’altra. Se portano a risultati incompatibili nel venerdì in ufficio, chiedere soltanto quando il conflitto incide sulla scelta. Non scegliere con il timestamp dell’ultima scrittura.
8. Una stima ammessa da H11 può ordinare alternative ancora aperte. Non sovrascrive una dichiarazione attuale, un’eccezione, una sospensione o un vincolo. Se il risultato è una proposta, l’autorizzazione dell’effetto rimane distinta.
9. Restituire per ciascun valore l’origine effettiva, la validità, l’eventuale condizione e le dipendenze da invalidare. Confrontare nuovamente la base prima di assumere una conseguenza rilevante.

### Quando il valore ereditato cambia

Una settimana che indica solo il mattino eredita la durata corrente. Se la durata di base passa da 45 a 30, il risultato cambia pur restando identica la riga dell’eccezione. Una cache deve quindi dipendere anche dalla revisione di base e dall’assenza di eventuali ulteriori eccezioni applicabili. Una nuova regola inserita dopo una lettura può cambiare l’esito pur lasciando intatte tutte le regole lette. Usare un controllo della popolazione pertinente o rivalutare la query al confine dell’effetto.

**Regola copiata e regola ereditata.** «Usa sempre 45 per questa settimana» fissa il valore al livello settimanale. «Lascia la durata di base» mantiene l’eredità. Se lunedì prossimo l’attività ha già un appuntamento confermato da 45 minuti, la modifica della preferenza non modifica quell’evento. H13 e H15 governano ogni ripianificazione.

### Rettifica retroattiva

Mercoledì la persona dichiara «da lunedì sono passato a 30 minuti». Se il profilo consente una rettifica retroattiva, il valore ha efficacia da lunedì e conoscenza da mercoledì. «Qual era la mia preferenza lunedì secondo ciò che sappiamo oggi?» può usare 30. «Perché martedì mi avevi proposto 45?» deve riferirsi alle premesse disponibili martedì, se la storia è ancora consultabile. Se il valore precedente era errato fin dall’origine, marcare la rettifica come tale. Se è cambiato nel tempo, chiudere il vecchio intervallo senza falsificare il passato. Nessuna riscrittura automatica delle attività già svolte.

<a id="c09-08"></a>

## C09-08 · Compatibilità con il candidato e percorso di evoluzione

**Base storica della revisione 205.** Due record per attività, base e temporaneo. La lettura componeva durata e fascia per proprietà. La scrittura sostituiva il record del livello indicato. Una sostituzione confermata con quella semantica mantiene il significato originario.

**Contratto corrente.** Le modifiche agiscono sui soli campi indicati. Un’eccezione settimanale conserva l’eredità degli altri campi. Un divieto esplicito è indipendente dai due livelli. Il [percorso applicativo](../../../workstreams/44-implementation-plan/produttori.md#memoria-b08) distingue il titolare della regola dalle superfici di chat e profilo.

| Passo di progettazione | Cosa preservare | Condizione che impedisce la migrazione automatica |
|---|---|---|
| Inventario | Chiavi account, persona, attività, livello, zona, periodo, conferma e revisione già disponibili. | Una riga non prova quale formulazione originaria mancasse. Nessuna inferenza di intenzioni perse. |
| Lettura compatibile | Un campo mancante nel temporaneo storico mantiene la semantica di eredità. Un campo mancante nella base storica rimane privo di preferenza esplicita. | Nessuna creazione automatica di MASK, divieti, consensi a nuove categorie o cronologia non disponibile. |
| Nuova forma | Separare operazioni per campo, revisione dell’aggregato, validità, origine dell’adozione, forza e controlli. Riutilizzare il proprietario applicativo se idoneo. | Client e worker incapaci di rappresentare la sospensione non possono scrivere una versione che la perderebbe. |
| Confronto della vista | A parità di dati compatibili, stesso risultato prima e dopo l’evoluzione. Conservare casi con durata sola, fascia sola, due livelli e fuso diverso. | Differenze di significato non motivate sospendono il passaggio. Nessuna doppia scrittura indipendente tra vecchia e nuova autorità. |
| Attivazione | Un solo proprietario scrive. Versionamento delle letture, percorsi incompatibili in sola consultazione limitata o indisponibili. | Se la versione precedente trasformerebbe una maschera in eredità, il ripristino deve impedire quel riuso. Non ripristinare dati rimossi. |

**Due differenze operative da preservare.** La [migrazione 205](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261221_205_home_knowledge.py#L24-L51) introduce `memory_paused` e `memory_revision` ammettendo valori nulli. La [lettura della revisione 205](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/preferences.py#L368-L394) richiede `IS NOT TRUE` per la pausa. Questo consente la lettura delle preferenze storiche nel perimetro di quel percorso anche quando il controllo non è mai stato impostato. Il valore nullo non è consenso a nuove estrazioni, apprendimento, trasferimenti o iniziative. Una pausa esplicita prevale. Per il primo controllo di una nuova famiglia serve la politica di quella famiglia. Una revisione nulla non può essere trattata come jolly di una proposta di conferma.

Quella lettura storica valutava il periodo applicabile rispetto all’inizio utile della giornata e richiedeva copertura fino a fine giornata. Il risolutore per il singolo inizio proposto di C09-05 ha granularità diversa. Per esempio, un’eccezione che scade alle 12 nel fuso di consultazione può coprire un inizio alle 10 ma non l’intera giornata. Il lettore giornaliero non deve restituire l’eccezione come valida per tutta la data. Il nuovo lettore puntuale può usarla alle 10 solo con una base temporale e un permesso corretti. Una lettura alle 12 è già fuori dall’intervallo. Distinguere il profilo nella chiave di cache e nella qualifica del lettore, senza riscrivere le regole esistenti.

L’evoluzione dello schema procede in avanti. Prima di introdurre dati con una semantica nuova, escludere lettori e scrittori che perderebbero maschere, esclusioni o rifiuti. Per le revisioni fisiche e le condizioni di distribuzione consultare il [riferimento del database](../../../database/README.md).
