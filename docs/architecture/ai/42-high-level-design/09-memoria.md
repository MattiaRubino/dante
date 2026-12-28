# H09 · Memoria personale di Dante

**Perimetro di H09.** Questo capitolo descrive il comportamento visto dalla chat e dai consumatori AI. La classificazione personale dei tre ingressi, la regola per famiglia e la lettura autorizzata sono definite in [45.11](../../personal-knowledge/45-personal-knowledge-hld/11-confini.md) e [46.12–15](../../personal-knowledge/46-personal-knowledge-lld/README.md). Le sintesi, il turno e gli ancoraggi linguistici restano nella componente AI.

[Indice 42](README.md#indice) · [Studi e scelte](09-evidenze.md) · [Ammissione](../43-low-level-design/09-ammissione.md) · [Regole](../43-low-level-design/09-regole.md) · [Consolidamento](../43-low-level-design/09-consolidamento.md) · [Controllo e oblio](../43-low-level-design/09-controllo.md) · [Revisione H01–H09](../43-low-level-design/09-accettazione.md)

**22 dicembre 2026 · Disegno.** L’indirizzo B+C e le [regole concordate](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) restano vincolanti. I criteri operativi, gli esempi di comportamento e l’attivazione per famiglie descritti qui sono proposte tecniche. Nessuna modifica delle autorizzazioni o della persistenza applicativa è stata eseguita.

**Decisione di prodotto B08.** [Account → Profilo → Conoscenza personale](../../../frontend/app-shell/memory.md) è una vista facoltativa delle stesse informazioni gestite in chat. La persona può dichiararle e correggerle conversando, senza aprire il profilo. Una modifica sostituisce il valore corrente del singolo campo nel suo ambito. Per eliminare una preferenza adottata servono un riepilogo e la conferma della persona. Il ritiro contestuale di una dichiarazione appena resa segue invece le condizioni specifiche di [C09-14](../43-low-level-design/09-controllo.md#c09-14). [Perimetro e prove](../../../workstreams/44-implementation-plan/registro.md#esito-b08).

<a id="obiettivo"></a>

## Che cosa deve saper fare Dante

Una persona deve poter riprendere un lavoro senza raccontare di nuovo tutto, capire perché ha ricevuto un consiglio e cambiare ciò che Dante ha imparato. La memoria ha valore se migliora una decisione futura precisa. Per Dante distinguerei tre domande in ogni passaggio.

1. **Serve adesso?** Il pranzo di oggi può delimitare una finestra utile nella conversazione in corso.
2. **Vale la pena conservarlo oltre questo lavoro?** Una regola sui giorni in ufficio può tornare utile. Un singolo pranzo non stabilisce quell’abitudine.
3. **È pertinente e permesso usarlo qui?** Anche una regola valida sui giorni in ufficio può essere irrilevante quando si chiede l’orario di un treno.

La scelta B+C consente di individuare autonomamente informazioni utili e costruire una conoscenza personale ampia nelle fonti ammesse. La prima proposta è farlo in larga parte **rileggendo in modo intelligente la storia che Dante possiede già**, integrandola con regole esplicite, ricordi circoscritti e ipotesi controllabili. La ricchezza della conoscenza dipende anche dalla capacità di ricostruire relazioni valide fra dati. Copiare tutte le chat in un altro archivio aumenterebbe i punti da correggere e cancellare.

Un comando autonomo come «Non memorizzare quello che sto per dirti» limita l’acquisizione del prossimo messaggio nella stessa chat. Il comando è silenzioso. La cronologia resta consultabile. La persona può continuare a fare domande o chiedere operazioni con le normali verifiche. Vedi [C09-14](../43-low-level-design/09-controllo.md#c09-14).

<a id="caso"></a>

## Il caso della corsa, del pranzo e della fotocamera

Nel [confronto delle misure](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) il racconto senza riferimento certo resta separato dal totale registrato. Anche dopo un collegamento esplicito, la rettifica della misura richiede di verificare nuovamente quel collegamento. Il testo della chat non conserva da solo il valore che il produttore ha ritirato.

La [lettura del Profilo](../../../workstreams/44-implementation-plan/registro.md#rilettura-personale) tiene separati il valore e la sua eventuale spiegazione. Una conversazione occupata, archiviata o eliminata può togliere il rimando, lasciando intatta la regola personale. Il confronto di vincoli protetti resta locale anche quando le alternative provengono da una richiesta della chat. Nessun dato, conteggio o esito di quel confronto entra nel contesto del modello.

Scenario sintetico. La persona scrive «Oggi voglio andare a correre, mangio alle 12 e ho comprato una macchina fotografica». Nessun incarico attivo. Il turno può essere utile senza produrre tre scritture.

| Passaggio | Interpretazione lecita | Uso e durata proposti | Conseguenza da evitare |
|---|---|---|---|
| Oggi voglio correre | Intenzione con orizzonte giornaliero. | Nel turno o nella proposta di giornata se richiesta. | Aprire una sessione, marcarla svolta o imparare una frequenza settimanale. |
| Mangio alle 12 | Indicazione temporale. Durata e ricorrenza ignote. | Vincolo situazionale per una proposta pertinente. | Creare ogni giorno una pausa di un’ora. |
| Ho comprato una fotocamera | Episodio dichiarato di acquisto. L’uso personale è incerto. | Se la famiglia e lo scopo sono ammessi, candidato collegato alla fonte. Altrimenti resta nel racconto. | Deducere automaticamente proprietà attuale, modello, prezzo, passione per la fotografia o registrazione contabile. |

La prima risposta può essere «Vuoi che cerchi uno spazio per correre prima di pranzo?». Se la persona aveva già chiesto di pianificare la giornata, Dante può dare direttamente una proposta basata su disponibilità e durata risolte. Se invece il racconto era soltanto un esempio da commentare, non si forma alcun fatto personale. H06 verifica l’atto comunicativo prima dell’estrazione.

### Come cambia la conoscenza nei giorni successivi

| Nuova informazione | Cambiamento | Risposta o azione corretta |
|---|---|---|
| «Era un regalo per mia sorella» | Collegare la precisazione all’episodio giusto. Ritirare l’eventuale ipotesi di disponibilità personale e le raccomandazioni dipendenti. | «Terrò conto che la fotocamera era un regalo.» Se è cambiato solo il turno, circoscrivere il riscontro alla conversazione. Evitare di creare un profilo della sorella. |
| «Nei giorni in ufficio pranzo sempre alle 12» | Possibile regola condizionale. Distinguere dichiarazione, scelta di conservarla e regola effettivamente adottata. | Verificare che il giorno sia di ufficio prima di applicarla. Se la condizione è ignota, evitare un blocco automatico. |
| «Ricordati che per le corse brevi preferisco 30 minuti» | Richiesta esplicita, bersaglio e ambito da risolvere. | Con servizio abilitato e corrispondenza univoca, una sola scrittura governata e riscontro dopo conferma del proprietario. |
| «Da lunedì preferisco studiare Inglese per 30 minuti» | Cambio della durata preferita dalla data indicata, indipendente dalla frequenza. | Una proposta preparata oggi per martedì considera già la nuova durata. Conservare gli impegni confermati. Nessuna nuova ricorrenza. |
| «Questa volta ne faccio 20» | Eccezione alla singola istanza. | Il prossimo giorno la preferenza di 30 rimane disponibile. |
| «Perché mi proponi sempre la sera?» | Richiesta di spiegazione. | Distinguere orari disponibili, preferenze dichiarate ed eventuale stima. Offrire correzione senza modificare nulla per il solo fatto che è stata posta una domanda. |
| «Cancella la conversazione di lunedì» | Eliminare il dialogo e i suoi derivati esclusivi. | Conservare tutte le voci personali già salvate, gli effetti confermati e gli incarichi autonomi. Revocare i riferimenti al testo e le ipotesi prive di altra base. |

### Tre domande sulla stessa fotografia

«Cosa ti avevo raccontato?» può essere sostenuto da un passaggio autorizzato della chat. «Che fotocamera possiedo?» richiede informazioni sulla disponibilità attuale. «Che obiettivo dovrei comprare?» richiede almeno modello compatibile, utilizzo e condizioni personali pertinenti. Una risposta corretta alla prima domanda può essere insufficiente per le altre due. Se la fonte è stata ritirata, la capacità di ricostruire una frase da un vecchio riassunto non autorizza il recupero.

<a id="automatico"></a>

## Come funziona B+C quando la persona non dice «ricordati»

La [decisione D1](../../personal-knowledge/45-personal-knowledge-hld/02-decisioni.md#d1) separa il ciclo di vita della conversazione da quello delle informazioni personali già salvate. La chat controlla il turno in ingresso. Il dominio personale decide ammissione e riuso. Una dichiarazione salvata non richiede un secondo comando per sopravvivere alla chat. Adottare una regola operativa o modificare l’agenda conserva i propri requisiti. [Stato del codice](../../../workstreams/44-implementation-plan/registro.md#memoria-h09).

**Decisione del proprietario per il riuso, aggiornata in H09.** La conoscenza personale appartiene alla persona nell’account. [Account → Profilo → Conoscenza personale](../../../frontend/app-shell/memory.md) ne espone origine, correzioni, divieti e ritiro. L’analisi delle nuove informazioni pertinenti è automatica. «Memoria» nelle impostazioni riguarda le chat e le loro sintesi. La separazione dei dialoghi non separa le informazioni personali ammesse. Una frase occasionale resta nel dialogo. Una dichiarazione, un’osservazione, un’ipotesi e una regola adottata hanno valore e ciclo di vita propri. Restano necessari il controllo per scopo e fonte, il trattamento dedicato delle categorie sensibili e la distinzione tra rifiuto della deduzione e divieto sulla famiglia.

**Orari abituali.** Nel profilo ogni voce conserva tipo, condizione e valore. L’eventuale rinvio alla fonte è revocabile. La persona può correggere o eliminare la singola voce. Il divieto riguarda l’intero gruppo «Orari abituali». Un altro gruppo raccoglie le preferenze di fascia oraria di tutte le attività. La durata e le fasce espressamente vietate restano indipendenti. «Mi sveglio alle 8» e «Mi alzo alle 9» descrivono due cose diverse. Correggere la sveglia lascia invariata l’alzata. Conoscere anche l’ora in cui si va a letto non autorizza a stimare la durata del sonno o a creare una registrazione sanitaria. Queste dichiarazioni non generano una routine, un impegno o una sveglia nel calendario.

1. **Lunedì.** «Quando sono in ufficio pranzo sempre alle 12, a casa dipende». H06 riconosce due condizioni e un solo orario determinato. Una volta ammessa la dichiarazione, il titolare registra il pranzo in ufficio alle 12. Nessun dato preciso per casa, nessun evento.
2. **Giovedì, in un’altra conversazione.** «Domani sarò in ufficio. Trovami un posto per la corsa prima di pranzo». C’è un bisogno concreto per H08. Il turno identifica la condizione ufficio. H09 recupera la dichiarazione ammissibile, verifica che non sia stata rettificata e distingue l’abitudine da un impegno certo. Il calendario e l’eventuale durata della corsa vengono risolti separatamente.
3. **Proposta.** Se la persona ha chiesto 30 minuti e la fascia è disponibile, Dante può dire «Nei giorni in ufficio mi avevi detto che pranzi alle 12. Ho trovato 30 minuti dalle 11 alle 11.30». L’orario abituale è una premessa visibile e correggibile. Non occorre chiederlo di nuovo per formulare una proposta reversibile. Prima di un effetto che richiede certezza va rispettato il mandato specifico.
4. **Rettifica.** «Da questo mese in ufficio pranzo alle 13». La nuova dichiarazione limita la precedente solo nel periodo pertinente. Le proposte non più attuali perdono la vecchia premessa. Una corsa già confermata rimane al suo posto.
5. **Eliminazione della chat.** La dichiarazione aggiornata resta disponibile alle 13, anche se la correzione proviene dalla stessa chat. Il profilo continua a permetterne la gestione. Un’altra chat legge il valore per lo scopo ammesso senza recuperare messaggi o citazioni.
6. **Oblio personale.** «Dimentica a che ora pranzo in ufficio» ritira la voce secondo C09-14. Non ripescare le 12, né recuperare le 13 da una sintesi. La cronologia di altre chat e la corsa già confermata restano intatte.

La persona può gestire ciò che è stato registrato anche se non ha più la conversazione. Le ipotesi e le proposte restano distinte dalle dichiarazioni salvate e dalle regole operative adottate.

**Salute.** Il [percorso protetto D5](../../personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5) ammette dichiarazioni personali per gli scopi autorizzati. Restano separate dalle preferenze ordinarie. D1 ne tutela l’indipendenza dalla chat. Il dominio valuta il vincolo pertinente prima di proporre alternative, senza comunicarlo a un modello esterno. Le condizioni di attivazione e le prove restano nel 47 e nel 46.

Una domanda autonoma sull’agenda conserva i propri permessi anche accanto a una dichiarazione protetta. Se il permesso sanitario manca, Dante non interpreta la dichiarazione come dato personale. Il [percorso di prova](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) separa i due esiti senza trasferire il messaggio al modello.

<a id="architettura"></a>

## Componenti e proprietà dei dati

La [verifica delle versioni personali](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) separa tre effetti. La dichiarazione ammessa appartiene alla persona. Il collegamento alla chat scompare con la conversazione. Un lavoro in attesa deve ancora dimostrare di poter leggere, rispondere o modificare l’agenda. Una risposta già consegnata non autorizza il comando successivo.

Per il ritiro di una fonte vale la [matrice dei controlli e delle prove indipendenti](../43-low-level-design/raccordi.md#fonti). Per distinguere l’isolamento di una chat, la pausa della personalizzazione, il rifiuto di una deduzione e il blocco di nuove acquisizioni vedere [C09-14](../43-low-level-design/09-controllo.md#c09-14). La [compatibilità delle preferenze](../43-low-level-design/09-regole.md#c09-08) riguarda anche la lettura delle versioni precedenti.

```mermaid
flowchart TD
    A["Turno di chat"] --> B["Regia H06 e vincoli H08"]
    B --> C{"Scopo e classe risolti?"}
    C -->|Solo lavoro corrente| D["Stato temporaneo H05"]
    C -->|Possibile utilità futura| E["Ammissione per famiglia"]
    C -->|Divieto o rettifica| F["Controllo immediato del riuso"]
    N["Contributo nativo autorizzato"] --> E
    E --> G{"Chi possiede il significato?"}
    G -->|Dominio| H["Comando al proprietario"]
    G -->|Fonte già disponibile| I["Rilettura o calcolo mirato"]
    G -->|Derivato giustificato| J["Proiezione con dipendenze"]
    G -->|Nessuna base valida| K["Scarto o chiarimento"]
    F --> H
    F --> J
    H --> L["Verifica attuale di scopo e prove"]
    I --> L
    J --> L
    L --> M["Vista H08 per il destinatario"]
```

Il diagramma mostra le responsabilità. I divieti emersi nel turno si applicano prima di qualsiasi acquisizione, anche se la parte da correggere richiede ancora identificazione. Una richiesta mista può terminare in più rami. Per le voci personali già salvate la fonte da autorizzare è la voce corrente del proprietario. Il testo di origine ha un controllo distinto.

| Componente logico | Ruolo nel monolite modulare sul server | Stato di cui risponde |
|---|---|---|
| Regia e canale | Riconoscere istruzioni dirette, citazioni, correzioni, pausa e ambito. Collegare un riscontro a ogni parte richiesta. | Turno e stato della presentazione. |
| Proprietari applicativi | Stabilire eventi, attività, risultati, obiettivi e regole personali adottate. Applicare mutazioni autorizzate. | Oggetti canonici PostgreSQL, revisioni e ricevute pertinenti. |
| Controlli personali e politica | Decidere uso, conservazione, destinatari, soppressioni e loro durata. | Decisioni che devono sopravvivere alla ricostruzione delle proiezioni. |
| Intelligence | Proporre interpretazioni linguistiche ancorate e dichiarare il bisogno del turno. | Stato di lavoro e collegamento ai frammenti autorizzati. |
| Conoscenza personale | Verificare significato, ammissibilità, indipendenza, pertinenza e limiti delle prove dei tre ingressi. | Regole personali e viste ricostruibili. Persistenza aggiuntiva solo con ragione e ciclo di vita dimostrabili. |
| Ricerca e contesto H08–10 | Delimitare le fonti utilizzabili, trovare prove, risolvere revisioni e comporre il necessario. | Rappresentazioni ricostruibili, copertura e basi della conclusione. |
| Apprendimento H11 | Stabilire quando l’insieme di scelte legittime supporta una stima e con quali limiti. | Metodo, qualità, incertezza e periodo di applicabilità. |
| Esecutore e riconciliazione | Aggiornare derivati ammessi, invalidare copie e recuperare operazioni interrotte. | Posizione di avanzamento, versione del lavoro ed eventuali obblighi durevoli. |
| Controllo utente | Mostrare quanto è riusabile, perché, durata, provenienza e operazioni consentite. | Vista ricostruita dai proprietari. Nessuna seconda copia autorevole del profilo. |

### Dove collocare fisicamente ogni famiglia

La [baseline AI-03B](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-03b-retrieval-memory-architecture.md) distingue nove famiglie. La [specifica di materializzazione AI-03C](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/dante-ai-03c-destructive-validation-materialization-blueprint.md) richiede di motivare la sopravvivenza oltre l’esecuzione. Le applicherei così.

| Famiglia | Scelta per Dante | Errore evitato |
|---|---|---|
| Stato applicativo canonico | Leggere il dominio. Se occorre modificarlo, usare il suo percorso di effetto. | Due calendari o due durate entrambe considerate vere. |
| Continuità di interazione | Riferimenti, opzioni e ambito del ramo finché utili e ammessi. | Scambiare la trascrizione per una dichiarazione personale verificata. |
| Memoria di lavoro | Risposte intermedie, ipotesi di calcolo e candidati temporanei. | Conservare per sempre una bozza scartata. |
| Sintesi o punto di ripresa | Solo continuità autorizzata e collegamento alle fonti forti. | Perdere l’eccezione e trattare il riassunto come verità. |
| Memoria personale derivata | Calcolo ricostruibile per impostazione iniziale. Tipi circoscritti e controllo utente per eventuali derivati durevoli. | Un’inferenza opaca che nessuno può correggere. |
| Esperienza operativa | Evidenze verificate per capacità, ambiente e versione, rivalutate a ogni cambio pertinente. | Trasformare un’anomalia tecnica di un provider in preferenza personale o regola di sicurezza. |
| Stato del provider | Ottimizzazione condizionata alla possibilità di limitare il trattamento e interrompere il riuso. | Dipendere dal fornitore per ricostruire il profilo o ritirarlo. |
| Rappresentazioni di ricerca | Indici, estratti, sintesi e vettori sostituibili, ciascuno legato a una generazione. | Sopravvivenza di un’informazione attraverso copie dimenticate. |
| Prove di esecuzione | Riscontri minimi del proprietario e dell’operazione, con finalità propria. | Usare i log per rigenerare un ricordo eliminato. |

<a id="ibrido"></a>

**Serie e conoscenza personale.** La conferma di un impegno ricorrente riguarda l’agenda. Una preferenza dichiarata autonomamente nello stesso messaggio può guidare scelte ancora aperte per il bersaglio indicato. Se attività e serie sono entrambe plausibili, chiarire l’ambito prima di proporre la creazione. La sola preferenza lascia invariati gli impegni già fissati. [Contratto fra proprietari](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#serie-lunghe).

Per una serie già presente, una dichiarazione diretta e univoca consente di salvare o aggiornare la preferenza. Se manca l’identità, chiedere il tipo e la data di inizio. Distinguere la richiesta di un orario possibile per una sessione aggiuntiva dalla decisione di inserirla. La prima richiede una lettura dell’agenda e si conclude con una risposta in chat.

## Quando apprendere senza interrompere la persona

Userei tre momenti diversi. Il comando esplicito, la rettifica, la pausa e il divieto vengono trattati nel turno. L’identificazione di possibili informazioni durevoli avviene solo negli ambiti ammessi e può essere differita se non cambia la risposta. Il consolidamento fra episodi può avvenire sul server quando esistono nuove prove o una correzione, con recupero degli arretrati. Nessun obbligo di scansionare ogni notte l’intera vita della persona.

| Caso | Comportamento iniziale proposto | Controllo visibile |
|---|---|---|
| Richiesta esplicita chiara su classe abilitata a basso impatto | Applicare direttamente se l’ordine è già sufficiente e il servizio è autorizzato. | Risposta naturale con il solo ambito utile. Nessun avviso di salvataggio, scheda o rinvio sistematico al profilo. |
| Dichiarazione stabile non formulata come comando | Valutare automaticamente pertinenza e ammissione per famiglia. Salvare il dato autorizzato nel profilo senza dipendenza dal dialogo. | Distinguere il valore riferito da una regola operativa adottata. |
| Segnale ripetuto e reversibile | Se la famiglia è attiva e le prove sono indipendenti, possibile stima debole e correggibile. | Mostrare ragione e incertezza quando incide sul consiglio. Nessun vincolo rigido implicito. |
| Eccezione a termine | Limitare all’istanza, al lavoro o all’intervallo indicato. | Data o condizione di fine. Ritorno alla regola ancora valida. |
| Categoria sensibile, terzo, ambito ambiguo o effetto rilevante | Escludere l’ammissione automatica generica. Usare il percorso specifico se esiste ed è autorizzato. | Domanda puntuale solo quando può cambiare legittimamente la decisione. |
| Informazione occasionale senza utilità futura identificata | Conservare esclusivamente quanto serve al compito ammesso. | Nessun pannello di conferma e nessuna nuova voce permanente. |

**Preferenze di fascia ricavate da scelte volontarie.** Una serie di impegni al mattino può riflettere un vincolo. Dante considera solo la scelta tra due piani equivalenti presentati insieme e ancora disponibili al momento della conferma. La [regola di proposta](../43-low-level-design/09-consolidamento.md#c09-11) richiede almeno sei scelte concordi in tre settimane distinte negli ultimi novanta giorni e la stessa preferenza a posizioni invertite. La persona può adottarla sia dalla chat su richiesta sia da Profilo → Conoscenza personale → Deduzioni. Fino alla conferma non modifica il calendario, le preferenze o l’ordine delle alternative.

La dichiarazione personale chiara e la rettifica univoca autorizzate sono sufficienti. Anche quando il sistema conserva una ricevuta tecnica, non richiede un secondo assenso e non aggiunge una notifica. Il profilo resta disponibile su richiesta. Chiedere solo il dettaglio mancante se cambia il risultato. Vedi [C09-04](../43-low-level-design/09-ammissione.md#c09-04). Il consenso generale alla memoria non equivale a una delega per modificare l’agenda. «Ricordati che corro prima di pranzo» non autorizza a prenotare la fascia, attivare notifiche o comunicare il fatto ad altri. Se la persona chiede espressamente anche una modifica dell’agenda, Dante espone gli esiti separati nella stessa risposta. L’autorizzazione, il rifiuto o l’impossibilità di una parte non determinano l’esito dell’altra.

<a id="scelte"></a>

## Quali bivi chiuderei per Dante

| Bivio | Scelta iniziale motivata | Condizione che riapre la scelta |
|---|---|---|
| Profilo unico in prosa o dati circoscritti | Regole e asserzioni tipizzate, fonti originali e sintesi ricostruibile per orientamento. Una rettifica può interessare una sola dimensione. | Aggiungere famiglie solo se esiste un uso e un controllo comprensibile. |
| Tutto sincrono o tutto in background | I controlli che limitano il riuso hanno effetto immediato al confine governato. Le elaborazioni costose possono proseguire dopo. | Anticipare un calcolo soltanto se il ritardo osservato peggiora la risposta e il trattamento è ammesso. |
| Salvare ogni deduzione o ricostruirla | Ricalcolo dalle fonti autorizzate. Persistenza eccezionale con necessità dimostrata e garanzie di ritiro. | Ripetizione costosa, continuità o riproducibilità che richiedono davvero una proiezione dedicata. |
| Relazionale, vettoriale o grafo | PostgreSQL per oggetti e controlli, relazioni esplicite fra revisioni. Lettura diretta e ricerca appropriata H10. | Indice semantico su lacune lessicali misurate. Motore a grafo solo se le relazioni temporali complesse giustificano un altro sistema da governare. |
| Un estrattore universale o più specialisti | Interpretazione congiunta H06 per conservare i legami, verificatori e comandi limitati per famiglia. | Separare un estrattore se riduce errori e costo a parità di clausole e copertura. |
| Memoria del provider o proprietà Dante | Il servizio applicativo mantiene identità, controlli, effetti e possibilità di cambiare modello. | Eventuali servizi gestiti solo dietro adattatore e dopo verifica puntuale dell’intero ciclo di vita. |

Prima di passare a un piano d’implementazione usare la [verifica finale](../43-low-level-design/09-accettazione.md#uscita). Nessuna tecnologia di memoria esterna viene selezionata come dipendenza obbligatoria di H09.
