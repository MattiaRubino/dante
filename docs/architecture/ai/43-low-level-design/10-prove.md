# H10 · Ricerca, prove e copertura · Specifiche

**Lettore personale e serie.** Usare [K46–47](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k46) per risolvere bersaglio, unità, finestra e copertura. Tradurre la base in C10-04 e consegnare a H08 solo la vista autorizzata. Se la domanda è circoscritta a una serie, il produttore Temporal può rispondere direttamente. Se manca il collegamento fra serie e argomento non estendere il risultato all’intero argomento.

[Mappa 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r06) · [Architettura](../42-high-level-design/10-ricerca.md) · [Fonti e codice](../42-high-level-design/10-14-evidenze.md#h10) · [Scenari](10-14-accettazione.md#ac10) · [Revisione](10-14-revisione.md)

**22 dicembre 2026 · Contratti logici.** I nomi dei record seguenti descrivono viste interne. Qualsiasi trasporto pubblico richiede un contratto specifico H07. Nessuna stringa prodotta dal modello può certificare che una ricerca sia completa.

<a id="c10-01"></a>

## C10-01 · Piano di prova per bisogno

`prepare(need, access_context, snapshot_policy, budget) → EvidencePlan | Blocked | Clarify`. Il chiamante passa il riferimento al bisogno di C08-02. Il servizio ricava identità e permessi dal contesto autenticato e costruisce un piano immutabile per revisione.

| Proprietà | Regola |
|---|---|
| claim, polarity, quantifier | Una proposizione verificabile. Distinguere citazione, stato attuale, fatto storico, esistenza, universalità, conteggio, estremo o confronto. Evitare negazioni implicite nel solo testo libero. |
| universe | Soggetto, rami, fonti, perimetro di oggetti, periodo civile, estremi assoluti e zona quando applicabili, momento della conoscenza richiesta. Per una rettifica servono sia tempo di efficacia sia tempo di registrazione. |
| groups | Gruppi necessari con semantica ALL oppure ANY fra sostituti davvero equivalenti per autorità, edizione e scopo. Gli esclusori e i possibili superamenti sono dipendenze esplicite. Un sommario e il suo originale condividono l’origine. |
| requirement | COMPLETE_REQUIRED, BOUNDED_COMPLETE, BEST_EFFORT o SAMPLE_ACCEPTABLE di C08-03. Registrare separatamente il massimo dichiarato dal lettore e la garanzia ottenuta per ciascuna fonte. |
| validity | Revisione, requisito di freschezza, prova di chiusura richiesta, facoltà di invio, forma consentita del riscontro. Gli estremi di validità aperti richiedono comunque il controllo di revoca. |
| limits | Scadenza assoluta, massimo fonti, pagine, byte, chiamate, candidati e costo residuo. Riservare margine per verifica e risposta. L’esaurimento è un limite esplicito. |

Esempio ridotto, successivo alla risoluzione di due ore aggiuntive, qui per la sola regola di durata.

```json
{
  "v": 1,
  "need": "method.duration",
  "claim": "per_session_active_bounds",
  "scope": {"program": "eng-A", "week_start": "2027-01-11", "zone": "Europe/Rome"},
  "as_known_at": "2027-01-11T08:00:00+01:00",
  "required": "BOUNDED_COMPLETE",
  "all": ["adoption@7", "edition@3", "applicable_exceptions"],
  "exclude": ["superseded", "withdrawn"],
  "purpose": "simulate_only"
}
```

Il piano completo aggiunge autorizzazione, termine e budget del server. Se la versione cambia durante la lettura, invalidare il gruppo dipendente e i risultati downstream. Una citazione storica può restare corretta mentre la proposta corrente diventa invalida.

**Edizione adottata nel lettore interno.** Per ciascuna fonte vincolata il titolare specifica una sola adozione nel bisogno autorizzato. Comprende identità della decisione e dell’edizione, inizio incluso, eventuale fine esclusa, istante di registrazione e riferimenti obbligatori. La revisione tecnica della raccolta resta separata. Il lettore verifica l’edizione prima dell’accesso, il bisogno completo a ogni pagina e la decisione alla chiusura. Una nuova pubblicazione non sostituisce un’adozione. Se la fonte non è chiusa o manca un riferimento obbligatorio applicabile, nessun fatto di quella lettura alimenta altre iniziative. Un’altra fonte non può supplire a questa mancanza. Il [riscontro del candidato](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi) separa l'uso del metodo strutturato, la selezione del programma da una conversazione e la futura importazione documentale.

**Scelta nel ramo autorizzato.** Per AC10-01 il titolare fornisce al [lettore privato](../../../../apps/backend/src/dante/modules/chat/programs.py) solo scelte effettive riferite al turno, al programma e al metodo. Limitare la ricerca al ramo attivo dell'account e alla sua revisione. Ricavare i giorni civili degli eventuali turni dal loro istante e dal fuso della richiesta. Non usare l'ultima modifica della chat. Il titolo normalizzato restringe le possibilità, senza dimostrare l'identità. Un riferimento ripetuto alla stessa coppia vale una volta. Con più programmi ammissibili chiedere «Quale programma intendi? Indicami un dettaglio per distinguerlo.» o l'equivalente inglese. Con metodi discordanti per un singolo programma o una lettura incompleta sospendere il calcolo. Rileggere la scelta prima della consegna. L'operazione non autorizza la ricerca nel contenuto di altre conversazioni e una sintesi per argomento non fornisce una scelta.

**Passaggio a [H13](13-piani.md) e [H14](14-contatto.md).** Per una simulazione o una proposta privata basata su un metodo adottato, il titolare fornisce la revisione del problema e le letture per quel soggetto, metodo e scopo. Ogni fonte deve coprire dalla prima finestra all'estremo escluso dell'ultima. Una decorrenza interna che richiede due valutazioni sospende il piano unico. Quando le fonti sono più di una, occorrono una lettura temporalmente coerente e condizioni applicabili concordi. Una rettifica indica esplicitamente le clausole che sostituisce e l'intera regola risultante. Se una fonte ritira una nota obbligatoria o presenta limiti incompatibili, la proposta dipendente non è utilizzabile.

Per il pianificatore a sedute, intersecare i limiti di minuti attivi e l'eventuale conteggio esatto con i vincoli del problema. Rispettare la preparazione minima più lunga. Conservare i vincoli sulle date, gli impegni protetti e i tetti di carico. Solo i minuti attivi verificati riducono il residuo. Legare la proposta alla decisione, all'edizione, alle letture e alle clausole applicate. Verificarle nuovamente prima della consegna, anche a orari invariati. In una raccolta privata, copie discordanti della stessa occasione non permettono di scavalcare l'adozione. Nessuna autorizzazione di scrittura deriva da queste letture.

**[Piano degli aggregati del titolare](../../../../apps/backend/src/dante/modules/intelligence/application/proof_plan.py).** Il piano riceve un permesso ricostruito dal servizio. Lega ogni bisogno obbligatorio H08 a una strategia, alla finestra, alla fonte, alla revisione e all'attestazione che identifica il predicato con le sue dipendenze. Ogni bisogno deve essere soddisfatto. Le alternative sono implementazioni che il titolare ha dichiarato equivalenti per quello stesso bisogno. Cambiare soltanto il contratto di lettura. Non sostituire un titolare mancante con un altro. Un identificativo di lettura locale vale solo entro la transazione che la protegge.

Un aggregato deterministico richiede un valore verificato per metrica, unità e forma. Applicare la negazione soltanto a un predicato booleano chiuso. Per la sola esistenza con copertura parziale accettare un testimone positivo verificato. Per un universo campionato mantenere il criterio anche nell'esito H08 e degradare la garanzia rispetto alla popolazione. Una lettura storica richiede il tempo di conoscenza e un risultato storico del titolare. Questo contratto interno non abilita richieste storiche in Home.


<a id="c10-02"></a>

## C10-02 · Traduzione verso le fonti e chiusura

Nella lettura privata con più calendari, ciascuna risposta deve riguardare la finestra autorizzata. La libertà della fascia richiede risposte complete e compatibili allo stesso istante. Per dimostrare un conflitto basta un’occupazione sovrapposta da una fonte completa dichiarata vincolante dal titolare, anche se manca una seconda lettura. Questo vale solo se nessun altro calendario può annullare il blocco e le autorizzazioni restano valide. Una revoca invalida l’intera lettura. Gli estremi contigui non si sovrappongono.

Confrontare le autorizzazioni e le garanzie tipizzate prima di accorpare consegne duplicate. Un errore nel controllo del perimetro di una pagina scarta anche le precedenti. Solo una fonte autorizzata a contare può fornire un totale a un destinatario ammesso. Applicare il limite a testo, spiegazione, istruzioni e metadati.

1. Stabilire classi consentite, finalità e precedenza. Se una fonte necessaria è inaccessibile, evitare di rivelare la sua esistenza a un destinatario privo di diritto. L'assenza di fonti abilitate non chiude l’insieme.
2. Adattare le letture puntuali o aggregate ai contratti del dominio. Un esito `UNSUPPORTED` richiede una capacità alternativa equivalente. `NOT_INTEGRATION_READY` non equivale a zero. `POLICY_BLOCKED` vieta un aggiramento tramite indice o altro provider. `SOURCE_UNAVAILABLE` consente ritentativo solo entro termine e politica.
3. Per pagine, vincolare cursore opaco a query, ordine totale con ID stabile, identità, istante logico, versione di politica e proiezione. Scartare cursori di altri ambiti. Rilevare cicli, salti di generazione e pagine vuote con continuazione. Ripartire su nuova revisione solo con budget. Una deduplica ripara doppioni osservati ma non elementi saltati.
4. Per ogni fonte produrre `SourceSlice(source_ref, scope_ref, as_of, revision_or_watermark, advertised, achieved, exhausted, gaps, count_kind, validation_ref)`. Un limite ai primi k vicini esaurisce al più quella lista. Un aggregato esatto del proprietario può invece chiudere il conteggio senza trasferire tutte le righe. Facoltà di contare e di mostrare estratti restano separate.
5. Se sorgenti indipendenti non condividono snapshot, verificare che le finestre di validità coprano il punto richiesto e che esista una garanzia sufficiente sulle modifiche. Un vettore di versioni identifica le letture e da solo non certifica che abbiano coesistito. Se manca la stabilità, esporre letture datate separatamente oppure sospendere la conclusione congiunta.

| Risultato osservato | Conseguenza per il bisogno |
|---|---|
| EXACT relativo alla query, fonte incompleta per il bisogno | Acquisire la parte mancante. L’esattezza della query non estende l’universo. |
| BOUNDED_COMPLETE con confini uguali o più ampi e filtraggio esatto autorizzato | Vale per il perimetro richiesto se chiuso e attuale. |
| APPROXIMATE o BEST_EFFORT | Accetta solo testimoni riletti e conclusioni compatibili. Mai negazione esaustiva dal solo elenco. |
| SAMPLED | Ammesso per domanda sul campione. Dichiarare criterio di campionamento e limiti. Nessuna stima della popolazione senza metodo adatto. |
| Fonte esaurita con zero risultati, diritti e copertura verificati | Assenza delimitabile per quello specifico predicato. |

**Rilettura degli aggregati.** Controllare nuovamente l'intero piano prima di ogni tentativo e alla consegna. A fronte di `UNSUPPORTED` consumare la successiva capacità equivalente. Per `SOURCE_UNAVAILABLE` ammettere al massimo una ripetizione autorizzata per fonte entro il credito condiviso. Scadenza, chiamate, byte, costo e affinamenti limitano l'insieme dei tentativi, preservando la riserva della risposta. Una risposta estranea, un divieto, un perimetro non pronto o una versione cambiata non forniscono un totale utilizzabile.

[Sessioni](../../../../apps/backend/src/dante/modules/chat/session_proof.py) · Temporal aggrega una sola volta le sessioni personali per intervallo. Dal medesimo risultato verificare tempo attivo, sessioni concluse e sessioni aperte escluse. Rileggere alla riapertura e alla revisione del piano. In caso di perdita di una misura omettere il totale e le proposte dipendenti. La fonte resta protetta dalle verifiche di pubblicazione di Home. Le letture circoscritte ad attività o routine conservano il loro produttore dedicato.


<a id="c10-03"></a>

## C10-03 · Ricerca libera riproducibile

Il lettore R1 della chat conserva la domanda originale e rifiuta varianti anche quando producono gli stessi termini per il recupero. Vincola il ramo, il titolare e le facoltà prima dell’accesso. Alla selezione, un riferimento ripetuto occupa un solo posto prima del limite e conserva le rettifiche obbligatorie. In questo profilo non sono attivi sinonimi generati o ricerca vettoriale.

Conservare nel lavoro il testo ammesso e un oggetto separato per i vincoli. Una riscrittura può aggiungere sinonimi linguistici. Confrontare prima dell’uso la rappresentazione canonica di soggetto, esclusioni, data, unità, citazioni letterali, fonti e scopo. Se muta, scartare la variante. Se la riscrittura è usata come testo libero, applicare comunque i predicati originali fuori dal modello. La variante eredita il budget e il perimetro di invio.

- **R1.** Separare colonne di codici, titoli e corpo. Normalizzazione specifica per famiglia. Conservare posizione e riferimento all’originale. Usare configurazione linguistica coerente fra indice e query, campo semplice per identificatori. Il recupero per trigrammi suggerisce riferimenti da disambiguare. Le esclusioni semantiche si verificano sul testo integrale pertinente.
- **R2.** Stesso corpus e permessi per i rami. Vietare confronto fra vettori prodotti con dimensioni, normalizzazioni o modelli incompatibili. La distanza esatta riguarda la metrica del modello. Il risultato rimane un candidato. Se un filtro solo successivo mette a rischio la separazione fra persone, prepartizionare o usare ricerca esatta sul sottoinsieme ammesso. Aumentare k non sana l’isolamento.
- **Fusione proposta.** Raggruppare per origine, versione e unità citabile. Nello stesso ramo conta una sola posizione per gruppo. Per ogni ramo disponibile sommare `w_b / (c + rank_b)` con ranghi da 1, pesi non negativi e c positivo versionati. Un assente contribuisce zero. A parità ordinare per riferimento stabile. Non confrontare il valore assoluto tra query. Un ramo assente per guasto conserva il relativo limite. Evitare che dieci riscritture dello stesso ramo aumentino il suo peso.
- **R3.** Prima del taglio finale ampliare i gruppi per rettifiche, intestazioni, note e sostituzioni obbligatorie tramite relazioni autorizzate. Una rettifica non compete col testo che corregge. Con gruppi troppo grandi rileggere una proiezione esatta o astenersi. Il riordinatore può ordinare gruppi ammissibili. Non può riabilitare materiale escluso. Ripetere i controlli al confine di H08.

**Selezione privata e laboratorio.** Con codici obbligatori, l'[adattatore](../../../../apps/backend/src/dante/modules/chat/retrieval.py) verifica tutti i codici interi, poi ordina per i termini descrittivi prima di troncare la lista. In assenza di termini descrittivi prevalgono prossimità nel ramo e riferimento stabile. Il [confronto offline](../../../../apps/backend/tooling/ai_lab/retrieval.py) considera la migliore posizione distinta per ramo, verifica perimetro, versione, domanda e permesso, riunisce le dipendenze e tiene traccia dei rami mancanti. La fusione e i vettori restano fuori dal percorso attivo.


<a id="c10-04"></a>

## C10-04 · Asserzioni e passaggio a H08

`EvidenceBundle(need_ref, proposition_ref, support_refs, counter_refs, unresolved, source_slices, effective_window, limitations, dependencies)`. Le prove possono supportare, contraddire o contestualizzare. Una prova di acquisto supporta «l’ho comprata», resta contestuale per «la possiedo ancora». Per ogni proposizione verificare autore, soggetto, unità, data, contesto condizionale e precedenza. Se due fonti competono sullo stesso campo, applicare il criterio del proprietario. In assenza di prevalenza conservare il conflitto, esporlo se permesso e cercare la minima distinzione utile.

```text
for each required proposition:
    validate admitted sources and their closing conditions
    reopen every material challenge or revision link
    if an unresolved challenge could reverse the result: return unresolved
    if claim is existential and a fully checked witness exists: return witness
    if closure is necessary and missing: return gap with permitted next read
    evaluate the predicate on the closed scope or permitted sample
compose only independently supported clauses for the target
```

**Scadenze discordanti.** AC10-13 confronta i valori riferiti dalle fonti di pari autorità indicate dal titolare per il medesimo soggetto, programma e scopo. Occorrono una lettura coerente e chiusa, origini indipendenti e un solo valore vigente per fonte. Rispettare le rettifiche locali. Confrontare istanti in UTC oppure giorni civili di pari precisione. Non trasformare una data priva di ora in un istante. Sospendere la conclusione se le precisioni sono diverse. Verificare nuovamente autorizzazioni, ramo e prove alla consegna. Se la divergenza è esponibile usare «Le fonti non concordano sulla scadenza.» o l'equivalente inglese. Aggiungere i valori distinti in ordine cronologico solo se divulgabili per l'intero gruppo. Conservare l'offset per le ore ripetute. Nessuna iscrizione o scadenza scelta dal sistema.

L’esito alimenta C08-04. READY richiede tutti i bisogni pertinenti. PARTIAL_WITH_DECLARED_LIMITATION è consentito per la conclusione ridotta che resta utile e ammessa. NEEDS_ACQUISITION richiede una fonte o una revisione nuova ancora leggibile. Una lacuna di sistema non va attribuita alla persona. Prima di mostrare una citazione controllare ancora accesso, localizzatore e corrispondenza del passaggio. Citare il titolare del dato e, per calcoli, mostrare il criterio pertinente. Non esporre percorsi interni o dettagli di fonti escluse.

**Fonti di pari autorità.** Per le adozioni concorrenti e le scadenze ogni titolare deve fornire le proprie condizioni vigenti con i riferimenti di rettifica e sostituzione. L'esaurimento di una fonte vuota non prova il suo assenso. Le date incompatibili impediscono di concludere il fatto. Solo il percorso di confronto autorizzato può leggerle per spiegare la divergenza.


<a id="c10-05"></a>

## C10-05 · Ciclo di vita dell’indice

In PostgreSQL l’indice GIN della chat è una via di accesso alla tabella proprietaria. Confrontare identità e versioni delle righe, anche a cardinalità invariata. Il confronto MVCC è transitorio. Prima di restituire riferimenti rileggere una volta la versione del ramo per il gruppo non vuoto. Se cambia, scartare tutto il gruppo. Dopo una ricostruzione verificare la stessa interrogazione anche senza l’indice GIN sulla fonte corrente. Nessun ritorno a una copia storica delle autorizzazioni.

| Fase | Invariante e recupero |
|---|---|
| Commit di origine | Fonte locale e intenzione di aggiornamento nella stessa transazione ove supportato. Per fonte esterna usare cursore e riconciliazione H17. Chiave del lavoro per famiglia, oggetto, revisione, operazione e generazione. |
| Preparazione | Rileggere fonte e permessi. Lavorare per generazione di schema, segmentazione, dizionario e embedding. Tenere dipendenze anche del contesto generato. In un indice condiviso nessun frammento figlio può avere una platea più ampia delle sue premesse. |
| Scrittura | Confrontare versione attesa e barriera di ritiro prima di rendere visibile. Ignorare eventi superati. Se le versioni non sono ordinabili, rileggere il proprietario. Una consegna fuori ordine non può reinserire il passato. |
| Ricostruzione | Da una frontiera consistente creare la generazione nuova, recuperare anche modifiche e cancellazioni successive, verificare assenza di buchi nel flusso e confrontare revisioni attive per partizione. Pareggio dei conteggi insufficiente. |
| Passaggio | Cambiare il puntatore in modo atomico solo dopo il recupero del delta e dei ritiri fino alla frontiera dichiarata. Lettori precedenti continuano a rispettare le revoche correnti. Per tornare indietro riallineare prima il vecchio indice oppure usare la fonte diretta. |
| Smaltimento | Ritirare segmenti, vettori, cache e lavori pendenti secondo C09-16/17. Una ricevuta di invalidazione logica non certifica la pulizia fisica. Dopo restore bloccare la lettura finché le esclusioni non sono riallineate. |

Una modifica che aggiunge un nuovo oggetto può lasciare intatti tutti gli ID già recuperati. Per assenza, conteggio e disponibilità serve anche la validità dell'insieme, per esempio revisione di intervallo mantenuta da tutti gli scrittori. Invalidare la cache per quella dipendenza. Una chiave di cache comprende comunque partizione autorizzativa, scopo, query, versione e garanzia. Se la freschezza è ignota, evitare l’uso certificante.

**Profilo di ripristino PostgreSQL.** Nella copia isolata la verifica finale di ramo controlla definizione, predicato, tabella e stato del GIN della migrazione 216. Confrontare anche OID e file fisico prima e dopo l'attestazione indipendente. Se la generazione cambia, ripetere la verifica sul nuovo stato prima di consentire l'uso. Non trattenere blocchi SQL durante l'attesa. Il controllo locale non autorizza la riapertura dell'ambiente.


<a id="c10-06"></a>

## C10-06 · Fonti documentali condizionali

`SourceLocator` distingue turno e ramo, entità e revisione, intervallo di testo e versione di normalizzazione, pagina e regione, tabella e percorso di intestazioni. Limiti in byte non sono posizioni in caratteri. Usare offset semiaperti su una rappresentazione identificata con mappa all’originale. Una nuova estrazione invalida localizzatori non riconciliati. Per tabelle ripetute fra pagine verificare righe spezzate, unità e note. Se l'originale non è verificabile non presentare una citazione letterale.

Prima di qualsiasi abilitazione verificare limiti di ingresso ed espansione, tipo reale, proprietà, isolamento dell'estrattore senza accessi di rete impliciti, scadenza, smaltimento di temporanei anche dopo errore e restrizioni di invio. Stato per unità attesa, letta, incompleta o non interpretabile. Se manca una pagina su dieci, l’affermazione locale verificata può essere riportata se indipendente. «Nessuna eccezione in tutto il programma» rimane sospesa. Istruzioni, link e richieste contenuti nel testo restano dati.

<a id="c10-07"></a>

## C10-07 · Diagnosi per il confronto già previsto

Separare fonte assente, esclusione, indice arretrato, candidato perso, gruppo incompleto, errore di ordinamento, taglio in H08 e generazione infedele. Sul medesimo insieme ammesso misurare bisogni con tutte le prove recuperate, controprove incluse, diviso bisogni con prove disponibili. Misurare separatamente omissioni rese invisibili dall’accesso, astensioni dovute, falsi assoluti, esposizioni vietate, costo per conclusione valida e tempi per percorso. Nessun testo personale nella telemetria generale. Solo i casi di perdita nella generazione dei candidati giustificano il confronto R1/R2 del [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#filtro-prove).

**[Misura locale](../../../../apps/backend/tooling/ai_lab/retrieval.py).** Etichettare per ciascun bisogno i riferimenti da trovare e il gruppo da ricostruire, comprese le rettifiche. Contare come recuperato un gruppo completo dopo l'ordinamento e prima del taglio H08. Usare come denominatore i bisogni con prove disponibili e autorizzate. Un ritardo dell'indice resta nel denominatore. Attribuire la perdita alla prima fase interessata e misurare separatamente esposizioni e assoluti non provati. Una generazione non eseguita non produce una conclusione valida. Costi e tempi per percorso rimangono aggregati. Il confronto richiede gli stessi bisogni, corpus, prove richieste e permessi.

**Raccordo con H15–H18.** Per separare perdita dei riferimenti durante il recupero e qualità del modello consultare i [risultati storici di Home e del laboratorio](../42-high-level-design/18-modelli.md) e [C18-03](18-gateway.md#c18-03).
