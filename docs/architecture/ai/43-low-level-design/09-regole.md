# H09 · Regole personali, dimensioni, tempo e conflitti

[HLD](../42-high-level-design/09-memoria.md) · [Ammissione](09-ammissione.md) · [Transazioni](09-consolidamento.md#c09-10) · [Controllo](09-controllo.md) · [Casi](09-accettazione.md)

Il caso principale riprende [R01](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r01-regole) e la [base del candidato](../42-high-level-design/09-evidenze.md#codice). La famiglia scelta è una preferenza su una specifica attività. Altre famiglie possono condividere il protocollo di decisione ma devono definire valori e comportamento propri.

<a id="c09-05"></a>

## C09-05 · Identità, dimensione e tempo

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-05) · Il turno individua bersaglio, dimensione e decorrenza. Mostrare alla persona le date civili effettive prima dell’adozione. Per il vocabolario delle [fasce di attività](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#fasce-attivita) usare la stessa definizione del profilo.

<a id="c09-06"></a>

## C09-06 · Modifica parziale e sospensione

<a id="fasce-attivita"></a>

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-06) · Trasmettere solo le operazioni richieste sulla versione mostrata. Mantenere distinti omissione, sospensione e ritorno alla base. Ripetere l’anteprima se cambia il significato.

Per la modifica e la rimozione di un’eccezione esistente usare il termine mostrato per quella dimensione. Una nuova sospensione segue il termine offerto per la settimana corrente. Dopo un cambio di fuso possono differire. Il [contratto temporale](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-05) identifica gli istanti da confrontare.

<a id="c09-07"></a>

## C09-07 · Applicabilità e precedenza

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-07) · Chiedere al risolutore gli intervalli effettivi per la finestra del piano. Non campionare un solo giorno né ricavare una regola operativa dalla risposta generata.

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

Un’interruzione dopo l’inizio della migrazione può lasciare selezionato il vecchio lettore anche con uno schema aggiornato. Nel lanciatore locale conservare lo stato di aggiornamento incompleto attraverso il riavvio. Ripetere la procedura coordinata prima di permettere l’avvio ordinario. La sola uguaglianza delle revisioni dei database non attesta la versione del consumatore selezionato.

Per Home nel lanciatore locale provare direttamente il lettore dell’immagine selezionata prima di inizializzare o riavviare. In aggiornamento provare la nuova immagine prima di arrestare i servizi. Esercitare le restrizioni di memoria e sintesi, la prova autonoma delle scelte e i riferimenti di confronto. Un campo di controllo ignorato deve bloccare il passaggio come un errore di lettura. Vedere [verifica e perimetro](../../../workstreams/44-implementation-plan/registro.md#fermo-lettori).
