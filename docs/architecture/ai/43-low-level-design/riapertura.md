# Ripristino selettivo e prove che sopravvivono alla perdita del database

[C20-06](20-accesso.md#c20-06) · [C24-04](24-recupero.md#c24-04) · [C24-05](24-recupero.md#c24-05) · [C26-04](26-compatibilita.md#c26-04) · [Fonti](../42-high-level-design/consolidamento-fonti.md#recupero)

**Profilo di progetto.** Conservare PostgreSQL e il percorso di backup e ripristino già previsto. Per riaprire automaticamente una capacità che dipende da ritiri o da possibili invii oltre il punto recuperato, occorre una prova minima in un dominio di perdita indipendente. La configurazione iniziale senza tale prova isola la capacità dubbia. Anche un server singolo può ripartire con funzioni ridotte. Il PC di sviluppo non è una dipendenza del servizio.

## Classificare prima di riavviare

| Evento | Prima evidenza da stabilire | Percorso |
|---|---|---|
| Cade solo il worker, stessa autorità e storia intatta | Continuità del database, assegnazione scaduta, stesso mandato e versione | C16. Nuova generazione, ripresa dei soli passi locali dimostrati. Riconciliare i tentativi forse partiti. |
| Cambio di primario | Esclusione del vecchio scrittore anche dai canali esterni, punto di replica e continuità confermati | Se la storia è completa trasferire l’autorità. In presenza di intervallo dubbio usare la procedura di perdita. |
| Ripristino da backup con WAL fino a un punto | Identità della copia e della storia PostgreSQL, posizione effettivamente recuperata, intervallo mancante | Avvio isolato. Confrontare anche le prove successive. Ricostruire policy, barriere e saldi prima dei worker. |
| Corruzione logica replicata | Ultima versione semanticamente valida e perimetro di propagazione | Recupero laterale, confronto col proprietario, reintegrazione selettiva. Una replica può aver propagato lo stesso errore. |
| Indice derivato perso, canonico sano | Versioni sorgente, revoche e completezza della proiezione | Lettura canonica circoscritta, ricostruzione separata e sostituzione a copertura verificata. |
| Registro non decifrabile, ruolo mancante o chiave di lettura ritirata | Perimetro che dipende dalla prova e possibilità di ottenere un lettore autorizzato | Nessun azzeramento. Restringere la riapertura, recuperare il lettore o giustificare la chiusura dell’obbligo con prove equivalenti. |

<a id="registro"></a>

## Specifica del registro indipendente

Il [runbook esistente](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/operations/postgres-recovery-runbook.md#L180-L236) separa preparazione, commit canonico, rilettura e chiusura, poi tratta la quarantena email. [Registro di soppressione](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/recovery/suppression_ledger.py#L34-L62) e [percorso email](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/recovery/email_post_restore.py#L46-L82) sono precedenti. Servono formati separati per nuove famiglie. Non modificare la semantica dei record storici.

**Implementazione di riferimento per il disegno.** Registro append-only fuori host e fuori dal ripristino del database, con scrittura sequenziale condizionata alla versione della testa e riscontro durevole. Un segmento immutabile per lotto, indice di copertura e testa monotona indipendentemente verificabile. Inserire una piccola operazione per volta finché non servono lotti. Servono protezione da rollback della testa, controllo di concorrenza e separazione amministrativa dalla cancellazione delle copie. Una cartella sullo stesso volume, una seconda tabella ripristinata insieme al DB o la sola lista degli oggetti rimasti non attestano completezza. Se manca la capacità condizionale o il riscontro indipendente, disattivare la riapertura automatica interessata.

| Campo minimo | Tipo logico e regola |
|---|---|
| Formato e proprietario | Famiglia chiusa, versione positiva, autorità di emissione ed epoca. Un formato ignoto impedisce di saltare il record. |
| Posizione | Flusso, sequenza monotona contigua, precedente attestato e riferimento al segmento. Posizioni confrontabili solo all’interno del flusso. |
| Perimetro | Riferimento opaco risolvibile anche dopo la rimozione dell’oggetto, generazione sorgente e classe di impatto. Niente testo, token, motivazione libera o corpo di invio. |
| Operazione | ID stabile, fase, riferimento alla preparazione o al tentativo, istante osservato, scadenza quando significativa. Una stessa identità e fase con contenuto diverso è un conflitto. |
| Dati specifici | Per ritiri, soggetto e portata minima da interdire. Per uscita, effetto, tentativo, destinazione opaca, finestra, identità di deduplica e massimale con unità e tariffa. Per passaggio, vecchia e nuova epoca e capacità trasferita. |
| Prova di recupero | Identità del backup e della storia, cursore verificato per flusso e insieme dei pendenti al taglio. La posizione WAL e la sequenza del registro appartengono a spazi diversi. |

**Scrittura.** Verificare autorità ed epoca. Inserire con identità stabile e predecessore atteso. In caso di timeout leggere l’esito di quella identità, confrontare significato e posizione, mai inferire assenza dal timeout. Solo dopo l’attestazione della testa indipendente il record vale come protezione. Un segmento caricato ma non attestato resta da riconciliare. Un salto di sequenza, una testa arretrata o due successori divergenti impongono chiusura. Non affidarsi all’orologio per ricostruire l’ordine.

**Separazione delle funzioni.** Il servizio operativo può aggiungere record ammessi senza cancellare la storia. Il processo di recupero legge evidenze e prepara l’elenco, senza credenziali per inviare. Il proprietario canonico applica o conferma il ritiro. Una verifica separata attesta la riapertura per classe e generazione. La gestione delle copie e la scadenza dei record richiedono privilegi separati. Trattare anche i riferimenti opachi come dati protetti.

<a id="ritiri"></a>

## Ordine vincolante per ritiri e uscite

1. **Ritiro.** Bloccare subito i nuovi usi identificabili. Registrare PREPARED indipendente, applicare la modifica canonica e l’invalidazione delle dipendenze in un commit, rileggere con una transazione separata e chiudere con COMMITTED legato alla preparazione. Se il registro è indisponibile mantenere il diniego locale, segnalare la copertura incompleta e impedire una riapertura automatica da una copia che potrebbe precederlo. Non comunicare una protezione completa inesistente.
2. **Interruzione.** PREPARED da solo impedisce il riuso. Non attesta l’avvenuta cancellazione. Con prova di commit recuperabile, completare la rilettura e la chiusura. Se è dimostrato l’annullamento applicare la procedura esplicita di risoluzione del proprietario. Un ritiro richiesto e ancora valido resta da soddisfare. Una nuova autorizzazione non ricrea contenuti rimossi.
3. **Uscita.** Registrare l’obbligo interno, riservare la spesa se richiesta e identificare il tentativo. Attestare in modo indipendente il rischio «può essere partito» prima che sia possibile trasmettere. Il proprietario verifica infine epoca, mandato, arresto, termini, contenuto, destinazione e riserva. Solo con il commit di autorizzazione riuscito permettere la trasmissione. Nessuna connessione SQL trattenuta durante I/O esterno. Se si arresta tra attestazione e invio, accettare il falso sospetto e procedere per riscontro.
4. **Riscontro.** Associare esito remoto e addebito separatamente allo stesso tentativo. Una ricevuta di consegna non prova la lettura. Una fattura non dimostra l’effetto funzionale. In caso di prova esterna incompleta conservare l’esposizione prudenziale e impedire il reinvio incompatibile. Un fatto tardivo può cambiare il saldo anche quando l’incarico è già terminale.
5. **Buco non registrato.** Un registro che tace non può provare che il processo primario non abbia operato fuori protocollo. Per la riapertura automatica occorre dimostrare la copertura di tutti i produttori e del tratto finale fino all’esclusione della vecchia autorità. Se si ammettono ritiri locali durante un’interruzione senza barriera indipendente, al ripristino trattare l’intero intervallo come incerto finché un’altra prova completa non lo chiude.

<a id="segmento-personale"></a>

### Riscontro di un segmento personale chiuso

1. Mantenere isolata la copia. Dal responsabile della storia indipendente ottenere chiave pubblica, emittente, destinatario, finestra autorizzata, orizzonte delle copie, posizione attesa e impronta. La posizione comprende copia, storia, epoca, flusso, cursore iniziale, predecessore, sequenza finale e segmento. Per questo flusso contare una posizione per ritiro confermato, incluse le decisioni sanitarie. A cursore fermo conservare il predecessore come testa. Esigere una prova anche a lotto vuoto.
2. Invocare [reconcile_copy](../../../../apps/backend/src/dante/modules/memory/recovery_proof.py) con un limite positivo del responsabile, l’orologio e una lettura locale immediata della concessione. Se manca continuità del controllo locale restituire assenza di concessione. Il documento firmato `personal-withdrawals-v1` deve attestare copertura completa, zero preparazioni irrisolte, esclusione dei produttori precedenti e protezione sufficiente. Le due letture remote sono esterne alle transazioni SQL. La seconda può avere una nuova firma sullo stesso contenuto.
3. Confrontare la sequenza con i comandi e i punti di controllo del titolare. L’[impronta v1](../../../../apps/backend/src/dante/modules/memory/recovery.py) usa SHA-256 con prefisso `dante.personal-withdrawals.v1` e righe JSON in ASCII, chiavi ordinate, senza spazi, ciascuna terminata da LF come il prefisso. Due righe di intestazione, numero di operazioni e una riga per posizione da zero. Ogni riga operativa lega famiglia, comando tipizzato, revisione assegnata, istante UTC al microsecondo e formato della ricevuta. Non trasmettere queste righe nel documento firmato.
4. Dopo il commit verificare la stessa attestazione e ricontrollare la copia in una nuova transazione. Una perdita di risposta o un cambiamento impone quarantena. Non compensare una cancellazione. Il solo successo locale non attesta custodia fuori host, copertura di tutti i produttori o autorizzazione alla riapertura.

**Acquisizione sul primario.** Il [produttore delle prove](../../../../apps/backend/src/dante/modules/memory/withdrawal_source.py) confronta sotto blocco il punto affidato al custode con lo stato dell'utente. Il custode registra la preparazione legata a quel punto e al comando esatto prima della scrittura del titolare. Anche in caso di risposta persa, rileggere in una nuova transazione il risultato persistito, il formato della ricevuta e il nuovo punto. Non ripetere il comando. Per una pausa poi superata dalla revoca occorre la prova raccolta prima della revoca.

Prima di firmare il segmento confrontare ogni passo con la chiusura del custode nello stesso ordine, esigere continuità fra punti e validare anche l'intero lotto. La custodia durevole e l'esclusione degli altri produttori spettano al servizio indipendente. Il produttore locale non registra da solo le transizioni fuori host.

<a id="riconciliazione"></a>

## Algoritmo di ricostruzione

- Isolare accessi, worker, invii, callback eseguibili e ripopolamento delle cache. Verificare la dismissione dell’autorità precedente anche per eventuali operazioni fuori host. Una nuova epoca nel DB ripristinato da sola non spegne il vecchio processo. Acquisire una nuova autorità verificabile, altrimenti restare isolati.
- Determinare per ogni flusso l’ultimo taglio di cui si conoscono copertura e pendenti. Se manca, partire dal primo segmento ancora verificabile soltanto con una base completa attestata. Verificare la continuità fino alla testa indipendente. Una coda troncata alla fine può avere tutti i numeri intermedi corretti.
- Costruire l’unione delle identità in copia, preparazioni pendenti anche antecedenti al taglio, registro successivo, callback ricevuti in quarantena e inventario esterno autorizzato. Duplicati esatti confluiscono. Conflitti di identità o importo sospendono la famiglia minima dimostrabile.
- Applicare prima ritiro, oblio, revoca, stop, disconnessione e chiusura di epoca. Esaminare anche indici, riassunti, stime, proposte e cache client. Per un originale eliminato con discendenti ancora presenti impedire il riuso e ricostruire soltanto da fonti indipendenti. Rifiutare i replay offline precedenti.
- Classificare le uscite. Prova di applicazione significa nessuna ripetizione. Accettazione remota verificabile significa interrogazione limitata. Assenza definitiva provata consente di riprendere solo dopo nuova ammissione dell’obbligo ancora valido. Incertezza significa quarantena. Un tentativo presente solo fuori copia resta rischio e saldo da ricomporre, mai un comando ricostruito dal registro minimo.
- Verificare interpreti e contratti della versione attuale prima di affidare il lavoro all’esecutore. Riabilitare per stadi [C24-07](24-recupero.md#c24-07). Per ogni stadio registrare capacità, ambito, generazione, cursori, insiemi isolati, prove, decisione, titolare e validità. In caso di nuova lacuna invalidare anche le concessioni dipendenti.
- Ripartire da controlli e letture ammesse, poi operazioni native, conciliazione limitata e infine uscite specifiche. Ricalcolare scadenze e minimi di risorsa. Saltare occasioni scadute mantenendo il buco storico. Una ripresa senza capacità residua per lo stop non è ammissibile.

**Confronto degli incarichi privati isolati.** [Il lettore](../../../../apps/backend/src/dante/modules/watches/recovery.py) ammette una fotografia finale completa della famiglia già isolata con attestazione separata della testa, controllo esclusivo, nuova storia, epoca e generazione superiori. Confronta il prefisso delle revisioni per incarico, stop, pubblicazione e prima apertura. Una voce attiva resta da chiarire. Il rapporto non ricrea card, non contiene testo, non emette comandi e non abilita la riapertura. La sola impronta calcolata dalla copia non attesta la copertura. [La prova locale](../../../workstreams/44-implementation-plan/registro.md#ripresa-incarichi) sostituisce l’attestatore e non qualifica il registro fuori host.

**Dopo la verifica indipendente.** Per una storia già ammessa passare a [resume](../../../../apps/backend/src/dante/modules/watches/resumption.py) concessione, testa approvata, lettore locale aggiornato, perimetro di capacità, margine temporale e disponibilità del database. Tenere separata la data di ammissione dell’esecutore. Per il servizio continuativo usare `Restart.running()` con la stessa politica, senza ripiegare sull’avvio ordinario se il controllo fallisce. La perdita del flusso invalida l’esecutore. Riesaminare il perimetro prima di riprovare. La verifica locale non modifica lo stato delle epoche né certifica il recupero del primario.

<a id="obiettivi"></a>

### Rientro del lettore privato

La protezione consegnata al [lettore ripristinato](../../../../apps/backend/src/dante/modules/watches/resumption.py) comprende la concessione per capacità descritta in [C24-07](24-recupero.md#c24-07). Il responsabile esterno attesta le prove, le dipendenze e l'eventuale separazione. Il lettore esige la fase operativa completa per il proprio gruppo anche dopo la prima verifica. Mantiene chiusa la sessione dopo perdita di continuità, scadenza o sostituzione del campione approvato. La perdita durante una lettura impedisce di pubblicarne il risultato. Una copia locale non può attribuirsi nuove decisioni.

La misura di ripresa considera gli incarichi del gruppo e quelli precedenti privi di prenotazione. Un impegno attivo di un altro gruppo resta a quel gruppo. Una durata o revisione incompatibile dello stesso gruppo ferma la ripresa. Per le misure e i limiti vedere [le verifiche](../../../workstreams/44-implementation-plan/registro.md#capacita-futura).

## Perdita, tempo e conservazione

| Famiglia | Obiettivo di integrità nel progetto | Evidenza da ottenere per fissare un valore di esercizio |
|---|---|---|
| Dati adottati, piano e incarichi | Segnalare le modifiche confermate che non si possono ricostruire. Il registro minimo non recupera il contenuto perso. | Ultimo punto canonico realmente recuperabile, frequenza di archiviazione, disponibilità WAL, volume e tempo di riproduzione. Se occorre conservare ogni conferma malgrado perdita del nodo, qualificare una seconda persistenza sincrona indipendente e il comportamento durante indisponibilità. |
| Ritiri e poteri | Nessun riuso di dati o permessi dubbi. | Copertura di tutte le copie ancora ripristinabili, dipendenze e vecchi produttori fino alla chiusura del rischio. |
| Uscite e debito | Zero ripetizioni autorizzate sulla sola assenza dalla copia. Trattenere il rischio non riconciliato. | Durata della ricerca esterna, finestra effettiva della chiave, disponibilità dei riferimenti, evidenze economiche e periodo di rettifica. |
| Indici e stime | Scartabili se esistono fonti ammesse, versione del calcolo e via di ricostruzione. | Velocità netta, quota dedicata, arretrato e validità delle fonti. Una stima non ricostruibile resta assente. |
| Pannello, consegne e dispositivi | Una card vista prima del guasto può essere assente dalla copia. In caso di dubbio non crearne una seconda. | Protezione dell’occasione oltre il taglio o blocco selettivo, contratto di visibilità, durata delle cache e scadenza dei client. |

Per ogni capacità misurare la distanza fra incidente e ultimo punto coerente recuperato per ciascuna fonte canonica. Dichiarare la peggiore distanza richiesta per quella capacità e le lacune puntuali. Una posizione ignota non equivale a RPO zero. Per il tempo di ripresa contare dall’inizio dell’indisponibilità fino alla verifica di utilizzabilità della capacità, inclusi rilevazione, isolamento, recupero, verifiche e autorizzazione. Sommare gli stadi seriali e considerare il percorso più lento fra quelli paralleli, tenendo conto delle risorse condivise. Con arretrato B, capacità utile μ e arrivi λ omogenei, il tempo ideale di smaltimento è `B / (μ − λ)` solo per μ maggiore di λ. In caso contrario limitare nuovi ingressi e ricalcolare. Non assegnare minuti o disponibilità senza ambiente e misure.

**Ritiro delle prove.** Calcolare per ogni famiglia l’ultima esigenza tra copie ancora utilizzabili, lavoro pendente, replay, rettifica ed effetti fuori sistema, nel limite della durata ammessa. Se la durata ammissibile è più breve, dismettere prima le copie o i percorsi incompatibili, oppure assicurare che la famiglia resti esclusa dal recupero. Non prolungare automaticamente la conservazione di informazioni personali per comodità operativa.

**Caso congiunto.** Backup prima dello spostamento di oc16. In seguito il dominio conferma lo spostamento, parte un tentativo esterno e la chat viene eliminata. Si perde il nodo. Il recupero applica il ritiro alle ipotesi e non annulla per questo l’operazione adottata. Cerca prova dello stato nativo, preserva il rischio di uscita e il costo, impedisce un secondo invio. Se manca la nuova collocazione canonica non può ricostruirla dalla sola traccia del tentativo. Rende esplicita la discrepanza. Una versione incapace di interpretare il riferimento conserva la quarantena anche con database tecnicamente sano.
