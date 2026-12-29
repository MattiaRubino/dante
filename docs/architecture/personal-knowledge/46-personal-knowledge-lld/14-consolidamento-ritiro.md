# 46.14 · Consolidamento, scrittura, soppressione e ripresa

[Indice 46](README.md) · [K06–12](01-contratti.md) · [Persistenza](05-persistenza-ingressi.md) · [Comandi di profilo e chat](../../ai/43-low-level-design/09-controllo.md#c09-14)

**Sede della regola condivisa.** Gli identificativi C09 sono mantenuti per la tracciabilità delle verifiche AI. Qui si applicano ai produttori e ai consumatori pertinenti secondo il loro scopo. Gli esempi che richiedono un turno, un ramo o una conferma conversazionale valgono per quel canale. Per un ingresso nativo usare K13–17 e una prova del proprietario. Restano in vigore i limiti di attivazione e le [decisioni D1–D5](../47-personal-knowledge-integration/03-consegna.md). Nessuna nuova famiglia viene attivata dallo spostamento del contratto.

<a id="c09-09"></a>

## C09-09 · Identità e indipendenza delle prove

Per ogni famiglia definire una chiave di significato tipizzata e una base di evidenza. Un’asserzione descrive una proprietà, un episodio o una relazione delimitata. Lo stesso soggetto può avere due fotocamere, due corsi chiamati Inglese e più finestre di disponibilità. Un’unica chiave titolare più testo normalizzato perderebbe queste differenze. L’unificazione incerta rimane una proposta, mai una fusione irreversibile.

| Dimensione | Cosa confrontare | Conseguenza |
|---|---|---|
| Identità della fonte | Proprietario, origine, elemento, versione, porzione, modalità ed eventuale copia importata. | Riconoscere il ritentativo di elaborazione e distinguere una rettifica della fonte. |
| Identità dell’episodio | Fatto, soggetto, oggetto, momento o intervallo, riferimento indipendente ove esiste. | Due descrizioni dello stesso evento non valgono due eventi. Due acquisti distinti non vanno fusi perché la descrizione coincide. |
| Significato | Famiglia, soggetto, bersaglio, dimensione, valore normalizzato, forza, condizione e intervallo. | Confrontare equivalenza, estensione, eccezione o incompatibilità. Due famiglie non comparabili restano separate. |
| Discendenza | Origini materiali, relazioni di copia, trasformazioni, versioni e dipendenze condivise. | Una sintesi di una sintesi non genera nuova conferma. |
| Controllo | Ambito del ritiro per fonte, uso, famiglia o inferenza con relativo limite temporale. | La ripubblicazione da un altro modello o indice non supera il controllo. |

**Citazioni esplicite nella chat.** Risalire da ogni estratto alla risposta citata sullo stesso ramo, anche oltre la finestra recente. Ogni collegamento richiede un turno completato anteriore e il passaggio letterale. Un collegamento mancante, incompatibile o oltre il limite di verifica impedisce di usare la catena. Le fonti aggiuntive necessarie al controllo non entrano per questo nel testo inviato al modello. Rivalidare le versioni di tutte le dipendenze selezionate prima dell’invio e della consegna. L’indicizzazione di una risposta o di un suo riassunto lascia invariato il numero delle dichiarazioni personali.

**Riepiloghi per il valutatore.** Risolvere in un solo attraversamento le origini delle alternative sostenute. Separare le revisioni di origine dalle osservazioni indipendenti attestate per episodio e dimensione. Una provenienza nota può avere zero osservazioni. Il riepilogo è un derivato locale, senza autorità di conferma o di iniziativa. Se tutte le alternative perdono la base, la causa resta sconosciuta. Per il ritorno delle pubblicazioni al pannello vale anche il [controllo per identità e revisione](../../ai/43-low-level-design/14-contatto.md#c14-02).

**Osservazioni native.** Nell’inventario ammesso ogni identificativo di osservazione può occupare una sola posizione, data dall’episodio e dall’eventuale parte certificata. Una provenienza ulteriore per la stessa posizione non aumenta la misura. Una collocazione incompatibile invalida il calcolo. Applicare questo controllo dopo avere escluso elementi fuori inventario, parti non certificate e collegamenti privi del loro riscontro. Una conferma riguarda la coppia verificata, anche se rimane un’altra misura equivalente dello stesso episodio. [Prove con ritiro](../../../workstreams/44-implementation-plan/registro.md#rilettura-episodi).

### Regole di consolidamento

1. Ricavare i dati dalle fonti permesse e distinguere affermazioni dirette, ipotesi e materiale riportato. Limitare la ricerca ai candidati compatibili per identità, periodo e scopo.
2. Verificare prima gli identificatori stabili. Somiglianza fra testi, vicinanza vettoriale o relazione suggerita da un modello servono a trovare candidati. Non risolvono autonomamente l’identità della persona o della cosa.
3. Separare le revisioni della stessa origine dagli eventi distinti. Una correzione di una registrazione sostituisce la precedente ai fini del calcolo corrente. Se una fonte è un’aggregazione della prima, usarla come rappresentazione alternativa.
4. Calcolare quali radici informative sono comuni. Se una conclusione deriva da A e B e un’altra da B e C, il supporto combinato non è quattro osservazioni. A, B e C sono al massimo tre radici distinte. Stabilire inoltre se rappresentino davvero fatti indipendenti.
5. Confrontare significato e periodo. Stesso valore e stessa origine producono un riuso idempotente. Stesso valore con prova indipendente può rafforzare la base ammessa. Una nuova versione può sostituire, limitare nel tempo, rettificare o contraddire. Le conclusioni incompatibili conservano provenienze separate fino a riconciliazione.
6. Controllare i divieti e i rifiuti prima dell’ammissione e di nuovo al momento della scrittura. Verificare se il risultato è utile senza essere persistito. Favorire il ricalcolo dagli originali.
7. Collegare ogni derivato sopravvissuto alle sue dipendenze e predisporre controllo, riesame, scadenza e invalidazione. Se manca un percorso affidabile di ritiro, non attivare quel derivato.

**Esempio.** Una corsa registrata da Dante, il suo duplicato sincronizzato, una descrizione in chat e il riassunto settimanale possono riferirsi a un solo episodio. Se la persona dice «la corsa era di 25, non 40 minuti», conservare il contrasto fra dichiarazione e dato registrato. «Correggi la registrazione» richiede un comando Temporal distinto. In assenza di tale comando il riepilogo può segnalare la discrepanza. Non sommare 25 e 40, né aggiornare l’attività con un’operazione sulla memoria.

### Basi estese

Per mille registrazioni usare, quando sufficiente, un riferimento ricostruibile alla popolazione. Conservare proprietario, perimetro di soggetti, predicato e versione, intervallo, esclusioni, regola di conteggio, copertura, riferimento alla revisione coerente, generazione dei controlli e metodo. Il proprietario deve rilevare inserimenti, rimozioni e correzioni che cambiano la popolazione. Una lista di ID precedenti non rileva da sola una nuova registrazione. Un contatore tecnico o un’impronta non diventano MaterialStateRef. Se la base non è riproducibile, limitare il risultato all’osservazione o ricalcolarlo.

<a id="c09-10"></a>

## C09-10 · Scritture, ripetizioni e concorrenza

Ogni scrittura deve avere un proprietario, un’identità logica stabile e una condizione di applicazione verificabile. Il coordinatore non usa un contratto di lettura per modificare una regola. Gli esiti proposti per l’interfaccia sono APPLIED, UNCHANGED, REJECTED, NEEDS_INPUT, REVISION_CONFLICT, OUTCOME_UNKNOWN e, per la sola accettazione di lavoro differito autorizzato, QUEUED. Un riscontro di coda non equivale al salvataggio del ricordo.

| Comando logico | Precondizioni rilevanti | Esito controllabile |
|---|---|---|
| apply_rule_change | Bersaglio esatto, operazioni C09-06, livello, mandato, stato dei controlli, revisioni attese. | Nuova revisione verificata o assenza di modifica. |
| adopt_proposal | Identità e contenuto della versione presentata, ambito, validità, origine della decisione e conseguenze mostrate. | Un’unica adozione. La proposta precedente cessa di operare come autorità autonoma. |
| record_control | Soggetto, famiglia o fonte interessata, azione, durata, usi colpiti e controllo sui poteri dell’attore. | Nuovo confine efficace per invii, letture e usi successivi. |
| evaluate_candidate | Fonte e revisione disponibili, politica attuale, scopo di elaborazione, versione dell’estrattore. | Nessun cambiamento autonomo del dominio. Risultato temporaneo o proposta successiva autorizzabile. |
| publish_projection | Base ricostruibile e attuale, generazione autorizzata, controlli immutati, sopravvivenza giustificata. | Proiezione utilizzabile tramite verifiche correnti oppure risultato scartato. |
| reconcile_projection | Perimetro di verifica, generazione attesa, stato corrente del proprietario. | Copia allineata, esclusa o segnalata per riparazione. Nessuna riabilitazione implicita. |

### T1 · Mutazione esplicita sul proprietario locale

1. Autenticare e circoscrivere il comando. Cercare una ricevuta accessibile mediante titolare, tipo operazione, richiesta e riferimento stabile della clausola. Un retry non crea una nuova intenzione.
2. Confrontare contenuto normalizzato e riferimenti ammessi. Stessa chiave con significato differente produce conflitto. Stessa operazione confermata restituisce ricevuta e stato attuale separati. Se il valore è stato successivamente cancellato, la ricevuta non ne riespone il contenuto ritirato.
3. Leggere con coerenza adeguata versione dell’oggetto, eventuale stato della proposta e controlli pertinenti. Serializzare le modifiche concorrenti sullo stesso oggetto e sul perimetro delle nuove eccezioni. Per due creazioni concorrenti proteggere anche l’assenza iniziale, ad esempio tramite vincolo di unicità appropriato o revisione del contenitore.
4. Verificare l’effetto con il proprietario. Una modifica atomica di durata e fascia deve riuscire interamente oppure lasciare invariata la regola precedente. Se gli oggetti appartengono a domini senza garanzia comune, non promettere atomicità.
5. Nello stesso confine transazionale applicare cambiamento, revisione, eventuale chiusura della proposta, registrazione minima dell’esito e avviso di invalidazione durevole ove necessario. Non mantenere una transazione aperta durante un’inferenza remota.
6. Dopo commit comporre il riscontro dalla regola e dalla vista applicabile attuali. Se la risposta si perde, interrogare il proprietario con la medesima identità. Un timeout non autorizza una seconda creazione.

### T2 · Consolidamento differito sul server

```mermaid
sequenceDiagram
    participant S as Fonte
    participant Q as Coda
    participant W as Esecutore
    participant P as Proprietario
    S->>Q: Riferimento e revisione ammissibili
    Q->>W: Assegnazione con scadenza
    W->>P: Leggi controlli e generazione
    W->>S: Recupera materiale ancora ammesso
    W->>W: Normalizza e verifica la base
    W->>P: Proponi risultato e precondizioni
    alt Base e facoltà ancora valide
        P->>P: Commit e invalidazioni correlate
        P-->>W: Ricevuta
    else Correzione, pausa o ritiro
        P-->>W: Rifiuta il risultato superato
    end
    W->>Q: Avanzamento riconciliato
```

Per una funzione di arricchimento facoltativa non acquisire prima della decisione di trattamento. Mettere in coda, quando ammesso, un riferimento minimale e una revisione verificabile. Un incarico garantito dopo la chiusura della chat deve seguire [H05](../../ai/43-low-level-design/05-esecuzione.md#c05-05) e H16. Non definire una promessa di apprendimento per ogni messaggio. Il riferimento a una fonte ritirata non autorizza a ricrearla dal testo in una coda.

**Identità della lavorazione.** Collegare titolare, famiglia, origine e versione, perimetro, versione del metodo e generazione dei controlli. La sostituzione del metodo può richiedere ricalcolo ma non costituisce una nuova prova indipendente. I retry usano lo stesso riferimento logico. Una nuova generazione esclude i risultati della precedente. Il lavoro costoso avviene fuori dalla breve transazione di pubblicazione.

**Lavori Home già ammessi.** Per il recupero dei turni interrotti ordinare per istante di ingresso e identificatore stabile. Se una riga è impegnata, lasciarla fra i candidati alla scansione successiva. Leggere insieme i soli dati di controllo e contabilità dei tentativi dei turni acquisiti. Una ricevuta remota tardiva può precisare la spesa senza riaprire un turno concluso, ripetere l’invio o applicare il risultato. Il recupero dei turni resta distinto dalla coda di consolidamento facoltativo T2.

**Posizione di avanzamento.** Usare l’ordine di acquisizione affidabile del proprietario, con discriminante stabile in caso di parità. Avanzare sul prefisso di elementi conclusi o conservare esplicitamente le lacune. Se l’elemento 42 fallisce e 43 riesce, il semplice avanzamento a 43 non deve perdere 42. Dopo una cancellazione, 42 può diventare escluso con esito terminale senza conservarne il contenuto. Gli elementi fuori ordine e le versioni corrette si confrontano con la versione attuale. Un dato importato oggi che racconta un evento di un anno fa ha due date diverse.

**Guasti.** Se il worker cade dopo il commit prima di aggiornare il cursore, la ricevuta evita una seconda scrittura. Se scade l’assegnazione, il vecchio esecutore non può pubblicare sopra il nuovo. Se il riferimento non è accessibile, distinguere indisponibilità temporanea, ritiro definitivo e autorizzazione negata. Ripetere solo un passo ancora utile e ammesso, entro i limiti di servizio. Una coda bloccata non deve rallentare la ricezione di pause o revoche.

<a id="lavoro-fasce"></a>

#### T2 applicato alle scelte di fascia

Il produttore è il medesimo di T3. Solo dopo l’applicazione dello spostamento, con due piani equivalenti presentati, selezione volontaria, assenza di esclusione e controlli favorevoli, registrare nella stessa transazione un [lavoro per turno](../../../database/dictionary/tables/memory_period_work.json). Nessuna iscrizione retroattiva. Lo scopo è riutilizzare la verifica strutturale di una prova già ammessa. Non crea un voto, una preferenza, un incarico garantito o una comunicazione.

**Lettura puntuale.** Nella stessa istruzione che proietta la prova, verificare account, persona, generazione dei controlli, assenza di pausa e conversazione attiva. Per un lavoro T2 verificare anche turno, evento, metodo, data della scelta, identificatore e termine della presa ancora aperta. L’assegnazione consente di evitare la ricerca preliminare di altre scelte nella conversazione. Seguire i predecessori dalla testa fino al turno incluso e controllare comunque il suo genitore per la presentazione. Un turno di un altro ramo resta escluso. Non usare l’ordine delle date per dedurre l’appartenenza. In lettura complessiva e in adozione ricostruire tutte le prove pertinenti. [Misura e controprove](../../../workstreams/44-implementation-plan/registro.md#presa-fasce).

1. Acquisire in ordine di disponibilità, istante della scelta e identificatore del turno con `SKIP LOCKED`. Ogni assegnazione usa un nuovo riferimento opaco. La versione 1 ha tre tentativi e 30 secondi per tentativo, limitati alla finestra esclusiva di 90 giorni della scelta. L’orologio è quello di PostgreSQL. Il termine di una riga non fa avanzare un cursore sulle altre.
2. Ricontrollare account, persona, generazione, metodo, ramo, evento di presentazione, controllo delle deduzioni e finestra. Leggere solo la proiezione della prova corrente. Verificare fuori transazione identità delle opzioni, pagina, variante simmetrica, intervalli e fasce. Alla pubblicazione rileggere la fonte sotto i blocchi brevi del proprietario e della conversazione. Se sono impegnati rinviare la presa. Confrontare l’impronta e verificare nuovamente il termine nell’aggiornamento condizionato.
3. Il commit della verifica registra l’impronta e chiude l’assegnazione nella stessa riga. Ripetere il risultato della stessa presa restituisce l’esito storico senza seconda scrittura. Il token sostituito non è valido. Indisponibilità del database e interruzione lasciano un lavoro recuperabile. Esclusione, assenza della prova e incompatibilità del contenuto scartano il lavoro facoltativo. A esaurimento o scadenza rimuovere i riferimenti in gruppi di massimo 64.
4. Anche con la ricevuta, la lettura richiede la prova originale tuttora pertinente. Confrontare la versione completa e applicare i controlli correnti prima di utilizzare la verifica. In caso di assenza o differenza eseguire il controllo ordinario. La conferma ricostruisce le prove senza utilizzare l’ottimizzazione. Escludere subito fonti revocate o uscite dal ramo. Ritirare le righe disponibili senza attendere quelle occupate. Le seconde restano soggette ai controlli e alla scadenza. La ricostruzione isolata scarta assegnazioni e ricevute locali.
5. Il processo locale, di sviluppo e UAT è gestito dal ciclo di vita del backend. La coda è indipendente dalla ripresa dei turni Home. Nessuna chiamata a modelli o ad altri servizi. [Prove del candidato](../../../workstreams/44-implementation-plan/registro.md#lavoro-fasce).

### T3 · Adozione e perdita di autorità del derivato

**Criterio approvato per la proposta di fascia.** Nel profilo Home due ripianificazioni di un’attività esistente sono equivalenti quando la sola differenza è l’inizio nella stessa data. Si controllano durata, altri intervalli, vincoli e tutte le misure del piano, compresi spostamento assoluto e spazio libero residuo. Con un solo spostamento a durata invariata, l’unica altra ora a uguale distanza è quella simmetrica rispetto all’ora di origine. Convalidare di nuovo entrambe sotto il blocco del calendario. La posizione iniziale è deterministica e indipendente dalla conoscenza personale. Restano esclusi simulazioni, spostamenti condizionati, nuove attività, serie e scelte prive di riscontro della pagina.

Per la stessa attività e lo stesso fuso, leggere solo decisioni confermate nei 90 giorni precedenti, dal ramo corrente delle conversazioni disponibili. Il consenso riguarda le nuove scelte. Per ciascuna data dell’attività vale al massimo l’ultima decisione. Servono almeno 6 date, decisioni in almeno 3 settimane civili distinte, unanimità sulla fascia di inizio e almeno una coppia di fasce presentata in entrambi gli ordini. La deduzione resta una proposta. Nessuna esposizione se la fascia è vietata, esiste già una regola di fascia applicabile o i controlli lo impediscono. La proiezione richiede attività, fonte, ricevuta della pagina e piano scelto ancora verificabili. Il rifiuto del gruppo impedisce la raccolta e il rientro dei vecchi esempi.

La [ricevuta interattiva](../../ai/43-low-level-design/19-persistenza.md#ricevute-home) termina con la proposta. Solo per la scelta ammessa, mantenere sul turno proponente i riferimenti opachi alla conversazione e al turno, vista, versione, pagina, ordine delle due opzioni ed evento. Eliminare l’identificativo della superficie. Al consumo verificare nuovamente tutti i requisiti T2. Se viene meno il collegamento o termina la finestra di 90 giorni escludere subito la prova e ritirarla anche dal turno alla scansione successiva. La scadenza della sessione interattiva non disfa una decisione già confermata.

Al momento di adottare ricostruire sotto blocco e confrontare versione della proposta, nome, identità dell’attività, campo e fascia. Se qualcosa cambia, richiedere una nuova lettura. La conferma aggiorna soltanto la fascia di base e ritira i collegamenti di apprendimento per l’attività. Una successiva eliminazione non ricrea la stessa ipotesi. La scelta «No» chiude la proposta corrente lasciando disponibili le prove ammesse.

Una proposta «sembra che tu preferisca studiare al mattino» può essere adottata come regola esplicita. Mostrare proprietà, oggetto, eventuale durata, sostituzione di una regola esistente e autonomia rispetto alla chat. Una volta confermata la scrittura canonica, la precedente ipotesi non influenza una seconda volta il risultato. Se la pulizia è differita, il controllo in lettura deve già escludere la doppia autorità. Un rifiuto della proposta non implica sempre la negazione del contenuto. «Non ora» chiude o rinvia la proposta, «è sbagliato» apre la rettifica, «non inferirlo più» richiede una disposizione di soppressione.

<a id="c09-11"></a>

## C09-11 · Stati separati e rivalutazione

Non rappresentare tutto con un singolo booleano remembered. Le dimensioni seguenti cambiano indipendentemente. Le etichette sono concettuali e vanno mappate agli oggetti dei rispettivi proprietari.

| Asse | Stati o proprietà | Chi decide |
|---|---|---|
| Provenienza | Dichiarato, osservato, inferito, derivato tecnico. | Verificatore della fonte e discendenza. |
| Fondamento | Supportato per lo scopo, insufficiente, contestato, obsoleto o superato. | Verificatore di dominio o famiglia. |
| Adozione | Non proposta, proposta pendente, adottata, rifiutata, ritirata. | Persona o soggetto autorizzato alla decisione specifica. |
| Applicabilità | Fuori periodo, condizione non risolta, applicabile, sospesa, esclusa. | Risolutore al momento della richiesta. |
| Conservazione | Temporanea, ammessa per durata definita, ritiro in corso, rimossa, residuo tecnico governato. | Proprietario e regole di conservazione. |
| Rappresentazione | Da costruire, utilizzabile, da riallineare, esclusa, eliminata. | Servizio derivato con controllo della base corrente. |

Esempio. Una preferenza adottata è ancora valida per il prossimo mese, ma la persona ha sospeso il riuso e l’indice remoto ha una versione vecchia. La voce può apparire nella gestione privata come sospesa. Nessuna sua versione deve influenzare la risposta ordinaria. La fine della pausa non abilita automaticamente l’indice superato.

### Che cosa riapre una conclusione

- Una dichiarazione successiva può porre fine a un periodo o contestare il significato attribuito all’episodio precedente. Riesaminare il contenuto interessato anche quando la fonte originale esiste ancora.
- Una variazione di scopo, persona, disponibilità, calendario o condizione può cambiare l’applicazione senza cambiare la regola memorizzata.
- Una nuova registrazione indipendente può cambiare il denominatore di una stima. Le prove precedenti rimangono vere e la vecchia stima diventa obsoleta.
- Una migrazione di tassonomia, lingua, modello o normalizzatore deve riallineare anche i controlli di equivalenza e i rifiuti. Non consentire a un nuovo nome di famiglia di azzerare una scelta della persona.

<a id="c09-15"></a>

## C09-15 · Impedire che una deduzione rifiutata ritorni

Un’ipotesi rifiutata può riapparire perché rimangono veri i fatti di partenza. Memorizzare il testo «non preferisco la sera» come esempio aggiuntivo in un indice semantico potrebbe persino renderlo più facile da recuperare. Il controllo deve operare sulla decisione di inferire o usare, anche prima dell’ingresso nel modello.

**Decisione di prodotto sui gruppi.** La singola voce offre correzione e rimozione. Il gruppo «Preferenze di fascia oraria di attività e serie» comprende tutte le attività, le routine e gli eventi ricorrenti. «Non dedurlo più» impedisce l’uso della comparazione per dedurre una preferenza di fascia, anche cambiando lingua, modello o popolazione. Una dichiarazione volontaria resta possibile. «Non memorizzare» richiede conferma, ritira tutte le revisioni di fascia, incluse le eccezioni settimanali, e impedisce nuove scritture nel gruppo. Le durate, le fasce escluse esplicitamente e gli episodi leciti per conteggi rimangono distinti. Alla riattivazione la nuova base per l’apprendimento parte dal momento della scelta. Il gruppo «Orari abituali» copre insieme tutti gli orari personali. Le vecchie esclusioni parziali restano consultabili e la loro rimozione richiede conferma.

### Controllo minimo proposto

| Campo logico | Funzione |
|---|---|
| Soggetto, compartimento e titolare verificati | Impedire che il controllo di una persona si applichi ad altri o riveli informazioni fra account. |
| Famiglia e versione del significato, riferimento al bersaglio e dimensione | Identificare cosa non deve riapparire, anche se cambia la lingua o il modo di descriverlo. |
| Tipo di disposizione | Fonte inammissibile, uso vietato, significato corretto, ipotesi respinta su una base, inferenza futura esclusa, ritiro della conservazione. |
| Base e portata | Riferimenti minimi alle origini o popolazione ricostruibile, periodo, eventuale limite di acquisizione, scopi e destinatari. |
| Efficacia, termine e revisione del controllo | Stabilire se un nuovo comando esplicito può modificare la disposizione e quale versione deve verificare un lavoro già avviato. |
| Trattamento del controllo | Visibilità, durata, procedura di rimozione e motivazione minima, senza ricopiare il contenuto da dimenticare. |

Anche il controllo minimale può essere sensibile. Evitare il testo originale o un’impronta facilmente riconducibile alla frase. Preferire un’esclusione per famiglia e oggetto quando sufficiente. Se la richiesta impedisce di mantenere un marcatore specifico, applicare una restrizione più ampia ammessa o disabilitare quella ricostruzione e rendere chiaro il limite. Non conservare segretamente una copia del fatto per ricordare di dimenticarlo.

### Equivalenza della base

Un significato già risolto dal titolare ha una chiave canonica. Per una chiave locale il titolare deve risolvere produttore, famiglia, versione e identificatore entro lo stesso perimetro di lettura. In assenza di una corrispondenza univoca escludere l’ipotesi e le proiezioni che la richiedono. Conservare le alternative sostenute in modo indipendente. Controllare ancora la corrispondenza e il rifiuto prima di riusare i risultati. Se cambiano, ricostruire la selezione. Una conferma di rifiuto richiede un riscontro booleano positivo riferito alla proposta esatta. La corrispondenza è un contratto del produttore, senza abilitazione implicita di nuove fonti.

Ricontrollare le deduzioni ammesse prima del riuso e alla consegna anche quando la revisione delle fonti non è cambiata. Verificare una volta per significato distinto a ogni controllo del gruppo. Se una decisione non è più verificabile, sospendere l’uso della vista preparata. Ricostruire dalla base attuale per mantenere utilizzabili le dichiarazioni dirette e le alternative indipendenti.

1. Ricondurre il candidato alla famiglia tipizzata. Per una preferenza di orario, «ama studiare tardi», «serale» ed «evening preference» possono designare lo stesso valore entro un vocabolario supportato. Non estendere automaticamente il rifiuto a un’attività diversa.
2. Verificare se il controllo riguarda fonte, uso, inferenza o significato. Un divieto di inferenza assoluto entro un ambito copre anche dati nuovi. Un rifiuto relativo a una vecchia base ha portata più limitata.
3. Risalire alle origini materiali. Una traduzione, un nuovo modello, un indice ricostruito, il cambio di ordine, la rimozione di qualche riga o l’aggiunta di una copia non costituiscono novità sostanziale. Una popolazione che riusa gli stessi episodi non ottiene una nuova autorizzazione cambiando di poco l’intervallo.
4. Per il rifiuto circoscritto valutare se rimane una base realmente indipendente e sufficiente escludendo il contributo contestato. Un singolo episodio aggiuntivo non riabilita da solo una vecchia inferenza. Nel profilo iniziale mantenere la conclusione respinta esclusa dall’adattamento automatico finché manca una nuova decisione esplicita o una politica di nuova valutazione qualificata per la famiglia.
5. Se l’equivalenza non può essere risolta in modo affidabile, fermare l’inferenza nel perimetro interessato. Un classificatore facoltativo può individuare somiglianze da verificare. Non può concedere il riuso. Una dichiarazione successiva «adesso preferisco davvero la sera» è un possibile nuovo atto esplicito. Se esiste anche un divieto di conservarla, occorre risolvere quel limite prima di salvarla.

**Rischio di influenza indiretta.** Anche se il testo respinto non compare tra i frammenti finali, potrebbe avere escluso un’alternativa durante la ricerca, orientato una query o condizionato una sintesi. Ricostruire selezione, ordinamento, alternative e risultati dalla base consentita. Se un modello vede ancora la storia originale e potrebbe ricostruire proprio l’ipotesi vietata, usare un’aggregazione neutra o un percorso che non trasferisca quelle premesse. Un’istruzione testuale di ignorarle non basta come garanzia.

<a id="c09-16"></a>

## C09-16 · Ritiro selettivo e prove alternative

Usare la struttura di [R01](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r01-ritiro). A è il programma del corso, B una conferma indipendente del docente, C la copertura corrente dell’agenda, D una vecchia sintesi del programma A. Si assume che A e B siano ciascuna sufficiente per l’orario quando ammessa.

| Conclusione | Dipendenza minima | Ritiro di A |
|---|---|---|
| «Nel programma era scritto 18» | A e il passaggio esatto. | Nessuna citazione recuperata da D. |
| «La lezione è alle 18» | A oppure B, attuale e sufficiente. | Nuova verifica su B. Il testo generato con A non diventa indipendente cambiando soltanto la citazione. |
| «La lezione è compatibile con il calendario» | Una fonte sufficiente per l’orario insieme a C, con durata e condizioni coerenti. | Ricalcolare con B e C. Se manca C resta possibile parlare solo dell’orario. |
| «Il corso è il migliore fra tutti quelli disponibili» | Insieme di confronto coperto, criteri, dati e versioni pertinenti. | Riesaminare universo e ordinamento. Un’alternativa prima esclusa può cambiare il risultato. |
| «La persona si è iscritta» | Ricevuta o rilettura del servizio competente. | Nessuna combinazione di A, B, C e D dimostra l’effetto. |

Distinguere supporti alternativi, requisiti congiunti e dipendenze di popolazione. Per conteggi, negazioni e graduatorie conservare anche il perimetro da cui dipendono omissioni e assenze. Non usare una formula di provenienza per query positive come se risolvesse da sola giudizi, negazioni, permessi o conoscenza generata.

**Origine di una preferenza adottata direttamente.** La dichiarazione dell’utente conta una volta. Se il turno è stato interpretato da un modello, verificare sul tentativo completato l’identità registrata per la lingua e lo scopo memoria, inclusi percorso, modello e tariffa. La consultazione dello storico non abilita nuove chiamate. Continuano a servire la ricevuta del proprietario, la corrispondenza del campo e l’accesso attuale al ramo. Un tentativo incoerente rende indisponibile quel collegamento. Se la chat viene eliminata, D1 conserva la preferenza adottata e gli eventuali altri supporti indipendenti.

**Perimetro Timeline.** La lettura autorizzata del singolo orario usa la collocazione corrente, risolvendo gli intervalli locali mobili nel fuso dell’agenda. Per valutare una sovrapposizione serve anche la copertura della giornata della stessa persona, sessione e zona. Identità della pianificazione, versione e intervallo devono coincidere in una sola registrazione. Se manca questa seconda prova, sospendere il confronto. Le due letture della stessa pianificazione hanno una radice comune. L’importazione del programma e la conferma autonoma del docente restano rinviate.

### Eliminare una correzione non equivale a ripristinare il vecchio valore

Prima identificare ciò che viene ritirato. Per [D1](02-postgresql.md#d1) eliminare la chat non elimina l’orario salvato né una sua correzione. Per una revoca o una scadenza che riguarda la voce personale stessa distinguere tre casi. Una sospensione a termine lascia tornare la base ancora valida alla propria scadenza. Una rettifica che aveva invalidato il vecchio significato non lo rende di nuovo vero con la sua eliminazione. Una revoca esplicita di tutte le preferenze non deve riattivare una versione precedente o una copia. Quando è lecito conservare la sola condizione di superamento, usarla per impedire il ripiego. Se manca una base affidabile per ricostruire il valore corrente, lasciare il campo ignoto e risolverlo solo quando serve.

### Sequenza di ritiro

1. **Rendere efficace la disposizione.** Il proprietario registra il perimetro e cambia la generazione pertinente. Da quel confine ogni operazione successiva deve verificare il controllo corrente. Se manca un riscontro di commit, non dichiarare completato il ritiro.
2. **Bloccare gli usi.** Escludere da accesso diretto pertinente, ricerca, composizione H08, estrattori, riordinamento, profili, stime, proposte e uscite pendenti. Interrompere il lavoro superato dove possibile. Un destinatario che ha già ricevuto il dato richiede trattamento storico onesto.
3. **Classificare i derivati.** Eliminare o rendere indisponibili copie e sintesi dipendenti. Ricalcolare su fonti residue sufficienti le proiezioni miste. Se non separabili, mantenerle escluse. Verificare la base autonoma di oggetti e incarichi prima di lasciarli attivi.
4. **Rimuovere le copie governate.** Ogni archivio registra responsabilità, generazione, stato del tentativo e riscontro. Comprendere indici, vettori, cache, copie tecniche, materiale esportato verso destinatari governabili e ubicazioni note dei dati. La possibilità di cancellazione presso un terzo dipende dalle sue capacità e dal contratto ammesso.
5. **Riconciliare.** Una verifica ripetibile individua derivati ormai inammissibili anche se un evento è perso. Verificare nuove generazioni, indicizzatori riavviati e ripristini. L’assenza da una ricerca approssimata non ne certifica la cancellazione.
6. **Restituire l’esito.** Distinguere riuso bloccato, pulizia in corso, rimozione confermata nel perimetro verificato, oggetti autonomi rimasti, eventuali limitazioni e azioni separate. Una conferma di cancellazione logica non garantisce da sola la scomparsa istantanea da tutte le copie.

Nel connettore di calendario il ritiro chiude la generazione e svuota la vista locale, il caricamento intermedio e i canali locali. Le ricevute degli effetti restano separate. La mancanza di una capacità attestata di cancellazione remota lascia l’esito remoto non confermato. Ripetere il ritiro non riapre la sessione.

### Esempio di riscontro consentito

> Ho escluso questa informazione dai suggerimenti. La rimozione delle copie di ricerca è ancora in corso. L’attività di venerdì e la regola che avevi salvato separatamente restano disponibili. Puoi gestirle dalle rispettive schede.

Usare questo messaggio solo se ogni affermazione è verificata e le schede esistono. In caso di ritiro esteso che include la regola autonoma, indicare il suo esito effettivo. L’utente non deve ricorrere alla ricerca testuale nelle vecchie chat per correggere un oggetto oggi autonomo.

<a id="c09-17"></a>

## C09-17 · Ricostruzione, migrazioni e recupero

| Guasto o variazione | Protezione necessaria | Criterio di ripresa |
|---|---|---|
| Worker già in volo al momento dell’oblio | Confrontare versione e generazione nel confine di commit. Se superate, scartare. | Una nuova elaborazione è ammessa solo sulla base superstite. |
| Nuovo job riparte dalla storia grezza | Rispettare esclusioni per elemento e limite storico di azzeramento anche sul contesto precedente usato dall’estrattore. | Nessuna porzione ritirata rientra come materiale ausiliario. |
| Purga interrotta o evento di invalidazione perso | Stato tecnico riprendibile e riconciliazione indipendente dalla consegna singola. | Copia esclusa finché verificata o rimossa. L’assenza di messaggi in coda non basta. |
| Indice ricostruito con nuovo modello | Costruire una nuova generazione isolata, recuperare modifiche e soppressioni intervenute, verificare copertura e commutare atomicamente il riferimento attivo. | Ogni richiesta usa una sola generazione coerente. Non ripiegare su quella vecchia se non rispetta i controlli attuali. |
| Backup anteriore a una cancellazione | Ripristinare prima le autorità, riconciliare i ritiri successivi con una base indipendente affidabile, poi riallineare derivati e code. | Bloccare il servizio interessato se non si può dimostrare la corretta applicazione delle esclusioni. |
| Provider remoto opaco o non raggiungibile | Rendere indisponibile la vecchia sessione, evitare il reinvio, seguire la procedura di rimozione prevista. | Nuova vista da fonti correnti. Non dichiarare cancellazione remota priva di conferma. |
| Sostituzione dell’algoritmo di normalizzazione | Migrare anche regole di equivalenza, controlli, rifiuti e corrispondenze tra famiglie. | La nuova versione non deve permettere un significato precedentemente vietato. |

**Percorso PostgreSQL del candidato.** La ricerca privata richiede una catena viva fino alla radice prima di ammettere risultati e contesto adiacente. Una cancellazione intermedia interrompe anche la scansione degli argomenti per le sintesi. La costruzione concorrente dell’indice usa la visibilità delle righe canoniche, indipendentemente da una notifica applicativa. La [riapertura locale](../../../../apps/backend/src/dante/modules/memory/evidence.py) verifica un riscontro indipendente sullo stato delle fonti e sui controlli. Il manifesto v9 comprende identità e titolo della conversazione, dati di ammissione del turno, bersaglio della proposta, orari personali, permesso e raccolta protetta. I riscontri precedenti non autorizzano la riapertura. La custodia indipendente e il ripristino operativo restano da qualificare.

**Origini interpretate e continuità.** Includere anche il primo tentativo del turno che può comprovare una dichiarazione, con identità, invocazione, esito, strategia, politica, percorso, modello e tariffa. Il controllo della copia precede il riuso, anche se la generazione coincide e non vi sono ritiri da ripetere. Verificare in ordine tutte le ricevute ordinarie dalla generazione 2, il formato storico, la disponibilità degli identificativi di chiave necessari e la revisione finale. Le preferenze di prima generazione provengono dalla migrazione. Le altre devono corrispondere a una modifica dello stesso titolare, generazione e revisione. La pausa sospende l’uso anche se i controlli riescono. Un manifesto vecchio non si aggiorna a partire dalla sola copia da verificare.

**Rilettura locale.** Sotto lo stesso blocco del titolare, ripartire le identità native in gruppi di massimo 512. Mantenere unite le versioni di ciascun bersaglio e risolverle agli stessi istanti. Verificare i collegamenti solo per campi adottati dalla chat ancora applicabili al livello considerato. Comporre l’insieme dei risultati solo a lettura conclusa. La dimensione del gruppo non limita il numero di preferenze.

Per il recupero del ramo Home ripetere il confronto del manifesto locale dopo la decisione indipendente. Anche un cambio di isolamento a parità di generazione può invalidare la copia. Vedere [C19-08](../../ai/43-low-level-design/19-persistenza.md#c19-08).

La capacità del lettore di verificare le ricevute va controllata sia prima della ricostruzione sia al rientro dalla decisione indipendente, anche con memoria sospesa. Se manca una versione necessaria, mantenere la quarantena anche a manifesto invariato. Una rotazione che conserva tutte le versioni necessarie resta ammissibile.

Prima di ricostruire gli indici verificare la raggiungibilità di tutti i turni della persona partendo dalle radici delle rispettive conversazioni. Il vincolo di genitore unico rende la visita discendente finita anche in presenza di un ciclo separato. Richiedere la stessa cardinalità dei turni del manifesto, inclusi rami secondari e turni ritirati. Questo controllo strutturale non autorizza la lettura di un ramo ritirato.

Entrambi gli ingressi di recupero eliminano i riferimenti locali di preparazione ed esportazione e gli incarichi di verifica delle scelte prima di restituire la proiezione, anche in pausa. Gli obblighi esterni rimangono nel manifesto. Al ritorno dalla decisione indipendente verificare anche l’assenza di riferimenti locali e di incarichi ricomparsi. Se la quarantena è cambiata, interrompere il recupero e richiedere un nuovo passaggio completo. [Prove del recupero](../../../workstreams/44-implementation-plan/registro.md#viste-ripristino).

Per [riconciliare una copia precedente](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) vedere il [confine del recupero](02-postgresql.md#conservazione-e-uscita). Anche dopo la verifica della copia, non riportare un lavoro già in coda alla generazione nuova. Una revoca senza cambiamento della generazione ordinaria invalida comunque il vecchio manifesto.

Il [registro di recupero presente in main](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/platform/recovery/suppression_ledger.py#L1-L32) è dedicato alla riconciliazione in caso di disastro e alla famiglia MaterialStateRef. Non assumerlo automaticamente come registro dei controlli di memoria. H19, H20 e H24 devono precisare quali controlli necessitano di sopravvivenza indipendente al ripristino, con quale proprietario e per quali copie. In assenza di tale meccanismo una famiglia che non può prevenire il ritorno di dati ritirati resta esclusa dalla persistenza.

La memoria qui progettata agisce sui dati applicativi e sui loro derivati. Non introduce addestramento sui contenuti personali. Un futuro uso dei dati per addestramento aprirebbe un problema di trattamento e ritiro ulteriore che non può essere dichiarato risolto dalla cancellazione di un indice.

**Raccordo con H19–H22.** Per la propagazione dei ritiri, il ciclo di vita dei dati e la ripresa dopo revoca consultare [C19-08](../../ai/43-low-level-design/19-persistenza.md#c19-08) e [C20-06](../../ai/43-low-level-design/20-accesso.md#c20-06).
