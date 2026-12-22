# Revisione H01–H14 · Dalla frase all’occasione di contatto

[Indice comune](../42-high-level-design/README.md#indice) · [Fonte delle scelte](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [Evidenze](../42-high-level-design/10-14-evidenze.md) · [100 scenari](10-14-accettazione.md) · [Revisione precedente](09-accettazione.md#insieme)

**22 dicembre 2026 · Stato del progetto.** Progettazione congiunta H10–14, 33 specifiche logiche e 100 nuovi scenari. Il totale dei casi descritti sale a 244 considerando H05–H14. Nessuna prova eseguita, nessuna nuova capacità attivata. La revisione qui documentata precede il consolidamento. H01–04 costituiscono il quadro generale, H05 un percorso circoscritto. L’ampiezza dei capitoli non misura la percentuale di software realizzata.

<a id="percorso"></a>

## Una sequenza completa con punti di arresto

Il caso delle due ore è una proposta di estensione rispetto al profilo di disponibilità singola H05. Si assume un programma strutturato, già leggibile da Dante, e la conferma che la persona voglia fare 120 minuti **aggiuntivi**. Si può usare il percorso senza allegati, motore vettoriale, modello personalizzato o canale esterno.

| Momento e passaggio | Dati e decisione | Impegno risultante o motivo di arresto |
|---|---|---|
| Lunedì 11 gennaio 2027 · Interpretazione | H06 separa recupero, verifica di fattibilità, preferenza, divieto di modifica e possibile incarico. H07 presenta le parti risolte senza assorbire «se cambia qualcosa» nel comando di lettura. | Lavoro immediato. Nessun monitoraggio implicito. |
| H08–10 · Versioni | Il riferimento al corso risolve una scelta adottata. L’edizione corretta esclude la preparazione, contiene limiti di 30–60 minuti e ammette una seduta al giorno. La nota vale sul periodo. | Se la nota è inaccessibile, evitare un piano certo. Il testo storico da 20 minuti non vale come deroga. |
| H09–11 · Persona | La preferenza di evitare una sera vale per questa richiesta. La fascia dalle 18 è definita per l’esempio. Non ci sono prove sufficienti per uno spareggio personale. | E0 attivo nel turno. E2 resta neutro. Nessun nuovo profilo durevole. |
| H12 · Obiettivi | 120 minuti esatti, agenda invariata, preservare la sera quando possibile. Richiedere anche una variante che lasci libero il fine settimana. | Nessun mandato di adozione. |
| H13 · Fattibilità | Con le quattro finestre di [C13-03](13-piani.md#c13-03) sono verificabili A e B. Prima del cambiamento le due maggiori finestre diurne coprono al massimo 100 minuti attivi. | Possibili tre sedute diurne. Due sole diurne escluse nel perimetro dimostrato. |
| H12 → H08 → H07 · Risposta | Esporre la proposta in tre sedute, il prezzo di una preparazione aggiuntiva e il vantaggio della variante in due. Preservare l’identità della vista proposta. | Concludere la simulazione. La domanda residua riguarda solo la condizione di avviso. |
| H05 e H14 · Conferma separata | La persona precisa «avvisami una volta nel pannello prima delle 14 di venerdì se trovi due sedute diurne nella settimana». Le sedute possono avvenire dopo la scadenza, entro la settimana. | Solo in presenza di profilo qualificato e mandato attuale. Accettare dopo aver riletto la condizione iniziale, verificato risorse e registrato lavoro e ricevuta. Altrimenti dare il solo piano. |
| Giovedì 14 · Cambio di disponibilità | La finestra del sabato diventa di 70 minuti. Rivalidare la situazione da giovedì in avanti. Venerdì e sabato restano futuri. La sera di martedì è trascorsa. | Il nuovo piano ha 60 + 60 attivi e due preparazioni. Il vecchio A non è un'opzione ancora disponibile. |
| H14 · Decisione | Proteggere insieme le premesse che possono cambiare la conclusione. Se autorizzato pubblicare una volta prima delle 14 di venerdì 15, con riscontro autonomo. | Nessuna prenotazione, nessun invio al telefono. Una lettura sul telefono non equivale a una seconda pubblicazione. |
| Apertura o rettifica | Se si rioccupa il sabato, la proposta perde validità. Se la persona chiede di applicarla comunque, avviare una nuova valutazione e verificare le facoltà pertinenti. | La ricevuta del contatto rimane distinta dalla disponibilità attuale. Una correzione non rinnova la quota. |

La frase di conferma va resa inequivocabile nell’interfaccia. Esempio più diretto, «Controlla fino a venerdì alle 14. Se trovi due sedute diurne nella settimana, mostrami una sola proposta nel pannello». In [C14-03](14-contatto.md#c14-03) il confronto è sul tempo di decisione della pubblicazione. Il termine di completamento del programma resta la fine della settimana.

## Come comporre i servizi senza un secondo orchestratore

Ogni chiamata conserva l'identità di lavoro e la revisione di H05–06, gli ID delle clausole pertinenti, il contesto di autorità risolto dal server e i limiti della richiesta. Sono parametri logici del servizio. Non inviare indiscriminatamente questo insieme a un modello. La regia mantiene l'elenco delle dipendenze aperte e chiuse per clausola. Un servizio di dominio può chiedere una nuova acquisizione precisa. Solo la regia decide se rientrare in P3. Questo impedisce che una ricerca, un ordinatore e il pianificatore si richiamino senza limite.

| Passaggio interno proposto | Ingresso → ritorno | Vincolo al confine |
|---|---|---|
| Acquisizione | InformationNeed + ContextStrategy → EvidenceBundle → ContextFragment ammessi e limiti | Il bundle giustifica il frammento di C08-01. ContextReadiness resta una valutazione per destinatario. Nessun materiale scartato entra in ConsumerContext. |
| Misura | EvaluationSpec + riferimenti di origine → contributi revisionati e stato del criterio | Fissare prima la definizione della misura. H11 può usare solo una popolazione coerente con quella definizione. |
| Stima | Popolazione + politica + tempo di osservazione → descrizione E1 o astensione | Un valore mancante non diventa durata zero. Applicare E0 prima di proporre il ricorso a una stima per coprire un valore ignoto. |
| Compilazione | Criteri e vincoli + proiezione temporale → PlanningProblem | Conservare gli ID delle condizioni protette e la loro traduzione. Rifiutare un compilatore che perde un divieto senza segnalarlo. |
| Ricerca del piano | PlanningProblem → candidati, limiti e riscontri del verificatore | Nessun solver controlla direttamente le tabelle operative o il pannello. |
| Ordinamento | Alternative verificate → classi di equivalenza → eventuale E2 → vista | H12 stabilisce il perimetro di E2. Un risultato E2 non riapre il problema di pianificazione. |
| Monitoraggio | Condizione concordata + risorse + autorità → ricevuta o mancata ammissione | Un’opzione presentata non è un incarico. Il riferimento persistente del mandato resta gestibile anche fuori dalla chat. |
| Ripresa | Segnale o termine → controllo del proprietario → rivalutazione limitata → decisione H14 | Un evento di dominio invalida una premessa. Solo la nuova valutazione può attestare la condizione. |

### Revisione del problema e revisione delle fonti

Nel caso guida il mandato conserva lo scopo della revisione 4 del problema. Alle verifiche successive il server istanzia una nuova base di lettura. Non può riutilizzare il calendario della revisione 8 come se fosse ancora attuale.

| Passo | Piano di lettura e prova | Effetto ammesso |
|---|---|---|
| Verifica iniziale | Calendario 8, metodo 3. Le due migliori finestre diurne coprono al massimo 100 minuti. | Condizione iniziale falsa dimostrata. Accettazione dell'incarico solo dopo T1. |
| Nuova verifica | Calendario 9, stesso metodo e scopo. Il sabato è diventato sufficiente. | Testimone positivo con due sedute. Preparare una card senza pubblicarla ancora. |
| Conflitto prima della pubblicazione | Calendario 10 sostituisce il 9 mentre il worker attende. | Scartare la prova se il cambiamento interessa la base o se il dominio non sa circoscriverlo. Rileggere entro il termine con la stessa identità di occasione. |
| Cambio di versione del metodo | Il corso passa a 75 minuti obbligatori per seduta. | Verificare se il mandato consente questa variante. Se ne cambia il significato, non trasformare la condizione automaticamente. |
| Invio già deciso ed esito ambiguo | Un ritentativo rilegge una ricevuta con base diversa. | Prima riconciliare il tentativo originale. Il cambio di calendario non giustifica un nuovo effetto sullo stesso avviso. |

La coppia (revisione dello scopo, revisione dell'osservazione) non sostituisce la generazione di presa in carico del worker. La prima distingue cosa è stato richiesto, la seconda quali dati sono stati verificati, la generazione quale esecutore può avanzare. Il controllo finale deve mantenere vere tutte e tre le condizioni applicabili.

## Interfacce e invalidazione a cascata

| Cambia | Invalidare o riesaminare | Si conserva |
|---|---|---|
| Revisione della regola sui minuti attivi | Prove di metodo, gruppi comparabili di H11, residuo, piani e occasioni dipendenti. | Fatti effettivi e misura storica con la propria definizione se ancora ammessa. |
| Nuova occupazione nell’intervallo | Chiusura della disponibilità e testimoni toccati. Anche un nuovo oggetto può smentire una prova negativa. | Identità del mandato e regole personali non dipendenti. |
| Dato cancellato da una conversazione | Materiale derivato e motivi di suggerimento sostenuti solo da quella fonte. Controllare anche ranking, cache e viste in coda. | Regole adottate autonomamente, dati operativi e mandati ancora validi. |
| Perdita dell’accesso a una fonte | Riletture, proiezioni esposte e occasioni che richiedono quella prova. | Stato minimo gestibile dell’incarico nei limiti del diritto corrente. |
| Una scelta è corretta in un'altra vista | La precedente selezione come segnale E2, la proposta non più corrente e l’eventuale revisione confermata. | Il contesto realmente disponibile al momento della scelta se ammesso. |
| Varia la politica di contatto | Uscite pendenti, ammissibilità della superficie e prossima ora di verifica. | La nuova politica non equivale a un nuovo incarico e non cancella le ricevute. |
| Modello o solver cambia versione | Qualificazione della traduzione e delle garanzie interessate. Ricontrollo delle proposte ancora aperte. | Identità di dominio, metodo adottato e volontà della persona. |

L’invalidazione deve poter interrompere il riuso prima della pulizia costosa. Se la dipendenza non è individuabile selettivamente, sospendere una partizione più ampia. Ripristinare la disponibilità solo dopo ricostruzione verificata. Non disattivare globalmente funzioni indipendenti per una lacuna locale.

<a id="insieme"></a>

## Controllo dei capitoli precedenti

| Capitolo | Punto di collisione | Risoluzione e limite |
|---|---|---|
| H01 · Perimetro | La ricerca potrebbe continuare il lavoro di una chat ripresa. | La lettura non rinnova il mandato. Se la persona chiede solo il punto attuale, la risposta termina lì. |
| H02 · Requisiti | L’ottimizzazione potrebbe nascondere la perdita di una garanzia. | Tracciare risultati e divieti separati. Matrice sotto. |
| H03 · Attori | Le informazioni disponibili al server potrebbero raggiungere il fornitore o lo schermo sbagliato. | Query esterna minimizzata, confronto locale, rilettura per destinatario. H18 e H20 devono definire perimetri concreti. |
| H04 · Proprietà | La graduatoria potrebbe diventare un nuovo stato canonico. | Il dominio conserva fatti e adozioni. H10, H11 e H13 producono proiezioni e proposte. |
| H05 · Incarichi | Un avviso per una finestra di 45 minuti potrebbe essere riutilizzato per una pianificazione combinata. | Nessun ampliamento del caso C05-01. C14-03 richiede profilo distinto, costo e condizioni rivalutati. |
| H06 · Orchestrazione | Un fallimento della ricerca potrebbe attivare un altro agente o ripetere una scrittura. | P1 per percorsi coperti, P2 per clausole libere congiunte, P3 riapre la dipendenza cambiata nei limiti del budget. |
| H07 · Dialogo | Un testo generato potrebbe dichiarare completato un effetto o diventare prova. | Query e motivazione sono proposte. Il riscontro del servizio, il verificatore e la ricevuta di pubblicazione sostengono conclusioni distinte. |
| H08 · Contesto | La nota decisiva, l’eccezione o la versione mostrata possono sparire nella compressione. | Gruppi indivisibili, rilettura e nuova verifica per l’uso richiesto. Una risposta parziale non autorizza un effetto. |
| H09 · Memoria | Un piano proposto dal sistema potrebbe diventare evidenza di gusto personale. | C11 collega solo opportunità confrontabili. C10 e C14 rispettano l’esclusione di una deduzione anche dopo ricostruzione. |

### Tracciabilità dei requisiti trasversali

Gli ID rimandano alla [specifica di accettazione](10-14-accettazione.md). La tabella mostra casi rappresentativi da tenere insieme ai precedenti 144.

| Requisito | Punti di controllo | Caso negativo o discriminante |
|---|---|---|
| AI-REQ-01 | C10-03, C12-06, C13-06 | AC10-09, AC12-19, AC13-18. Negazione, bersaglio e ambito della serie. |
| AI-REQ-02 | C10-02, C11-02, C14-05 | AC10-05 e 08, AC11-06, AC14-14. Diritti, possibilità effettive e scopo. |
| AI-REQ-03 | C10-02–04, C12-03, C13-05 | AC10-03 e 04, AC12-10–13, AC13-15. Completezza relativa alla proposizione. |
| AI-REQ-04 | C14-01–03 e C05-05 | AC14-01–03 e 07–09. Il servizio non accetta una promessa inestricabile dalla chat. |
| AI-REQ-05 | C14-02 e 06 | AC14-05, 06, 16 e 17. Unicità, stop e stato remoto ignoto. |
| AI-REQ-06 | C10-05, C11-05, C14-07 | AC10-14–16, AC11-16–18, AC14-19–20. Correzione anche dei derivati. |
| AI-REQ-07 | C14-04 e 05 | AC14-10–15. Tempo, superficie, silenzio e budget. |
| AI-REQ-08 | C11-01–04 | AC11-05–09, 13 e 20. Scelta distinta da esecuzione e preselezione. |
| AI-REQ-09 | C12-02, C13-04, C14-06 | AC12-09, AC13-13, AC14-17–18. Livelli di risultato non intercambiabili. |
| AI-REQ-10 | C10-03 e 06, C13-07, C14-05 | AC10-11 e 19, AC13-20, AC14-13. Confini di costo e di dati anche al ripiego. |

### Sei famiglie e lavoro ancora necessario

| Famiglia iniziale | Cosa diventa più preciso | Cosa manca per l'implementazione |
|---|---|---|
| Ripresa di un’altra chat | Ricerca per ramo e rettifiche, stop al confine richiesto. | Contratto effettivo di accesso e conservazione delle viste tra dispositivi. |
| Lettura del programma | Edizione, collegamento fra nota e tabella, pagina parziale. | Per i file resta condizionata la filiera di acquisizione. Possibile percorso su programma nativo. |
| Decisione di iniziare | Confronto con rinvio, costo opportunità e variabilità. | Fonte reale dei prerequisiti e facoltà di accettare o assumere un impegno. |
| Spostamento necessario | Prova di necessità specifica, verifica della variante, rispetto della serie. | Comando di adozione, gestione dei conflitti e delle conseguenze indirette. |
| Avviso a termine | Unicità, novità e arbitraggio, compreso il limite per dispositivo. | Protocollo durevole e prove delle garanzie su canale, calendario e recupero. |
| Valutazione del miglioramento | Denominatore, comparabilità, incertezza e separazione della causalità. | Proprietari dei risultati e soglie di qualificazione per famiglia. |

## Differenze rispetto alle decisioni già prese

Le sette direzioni e le tre regole dello [studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) restano in vigore. Non sono state aggiunte dipendenze obbligatorie. In particolare il modello sul server o tramite API dipende dai controlli di H18. Il profilo economico di H22 non concede diritti superiori e non cambia i criteri di prova.

Le proposte nuove da riesaminare in sede di convergenza includono E2 inizialmente binario e neutro in mancanza di politica qualificata, esplorazione per interessi deboli solo in superficie abilitata, interruzioni facoltative inizialmente disattivate e supporto di anteprime verificate quando la ricerca non ha provato l’ottimo. Nessuna sceglie al posto della persona l’autonomia da concedere.

Restano i tre confronti del [filtro concordato](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#filtro-prove). Il primo riguarda comprensione e modelli. Il secondo distingue recupero lessicale, vettori esatti e riordinamento se necessario. Il terzo confronta due perimetri di pianificazione a motore costante. Le prove di correttezza, necessarie prima del rilascio, sono distinte dai confronti tra alternative. Per E2, indici approssimati, nuovo solver e canali aggiuntivi servono motivazioni specifiche prima di aprire altri confronti.

## Ripresa proposta per H15–H17

Seguire due varianti sullo stesso piano verificato. «Fammi vedere e basta» termina dopo la presentazione. «Sposta solo questa se è ancora possibile, poi avvisami» richiede facoltà, oggetto e revisione, esito di adozione, identità dell’effetto, sopravvivenza oltre il turno, stop, concorrenza, sincronizzazione e riconciliazione. Tenere separata la delega a ottenere un risultato dalla conferma della versione mostrata. Usare anche l'esempio di un connettore che perde la risposta dopo una possibile scrittura. Il piano 44 resta successivo alla convergenza.

**Raccordo con H15–H18.** Il [percorso H15–H18](15-18-revisione.md#percorso) riprende entrambe le varianti e specifica come verificare le conseguenze senza dipendere da un modello.
