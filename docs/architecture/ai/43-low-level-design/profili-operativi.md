# Profili operativi H01–H26

[Indice 43](README.md) · [Consolidamento 42](../42-high-level-design/consolidamento.md) · [Evidenza esterna](../42-high-level-design/consolidamento-fonti.md) · [Casi trasversali](raccordi-casi.md)

**Raccordi di consegna.** [F01–F17](../42-high-level-design/architettura-integrata.md) · [Home](chat-home.md) · [Regia](regia-modelli.md) · [Persistenza personale](dati-personali.md) · [Operazioni](operazioni.md) · [B00–B14](../../../workstreams/44-implementation-plan/blocchi.md)

**Vincolo comune.** Per ogni produttore o consumatore di lavoro seguire [classificazione](cicli-automazioni.md#classi), [transazioni](cicli-automazioni.md#transazioni) e [arresto selettivo](cicli-automazioni.md#esercizio). Verificare insieme [V31–V50](raccordi-casi.md#cicli) e le regressioni del profilo specifico.

**22 dicembre 2026 · Specifica di progetto.** Questo testo specializza i contratti numerati nei punti emersi dalla [prima revisione](../42-high-level-design/convergenza.md#copertura). Le decisioni approvate sono nel [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata). Nomi di interfaccia e valori di esempio descrivono il disegno. I limiti dei servizi nativi continuano a valere. Nessuna capacità si considera già disponibile per la sola presenza in questa specifica.

Per i tre punti che coinvolgono più proprietari usare direttamente [Temporal](protezione-temporale.md), [incarichi e ricevute](incarichi-ricevute.md) e [riapertura](riapertura.md). Per le altre famiglie la verifica finale di ciascuna sezione indica cosa richiede riscontri sul ramo destinatario.

<a id="h01"></a>

## H01 · Perimetro della risposta

[HLD](../42-high-level-design/01-sistema.md#h01) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Il servizio risponde con un elenco ordinato di clausole e dipendenze, ognuna con stato, fatto verificato, azione successiva ammessa ed eventuale prova consultabile. La frase finale non sostituisce le ricevute. Una lettura può concludersi con avviso non attivo. Un piano proposto non appare tra le modifiche apportate. Se due parti sono dichiarate indivisibili nessuna può concludersi da sola. I controlli di stop e revoca hanno percorso proprio.

| Profilo iniziale di capacità | Composizione massima ammessa dalla specifica | Limite esplicito |
|---|---|---|
| Consultazione propria e H05 | Una domanda di disponibilità e al massimo un monitoraggio condizionale privato | Nessun movimento, prenotazione o consegna a terzi. |
| Movimento singolo | Una sola occorrenza, anteprima o applicazione attraverso il dominio, eventuale seguito privato | Nessuna trasformazione della serie. Il seguito richiede il [confine di commit](incarichi-ricevute.md#commit). |
| Episodio e correzione | Candidato di memoria, sostegno e rettifica per dimensione | Una frase di acquisto non prova possesso attuale. |
| Programma | Interpretazione, simulazione, confronto e adozione autorizzata per operazioni supportate | Un’operazione nativa mancante non può essere simulata scrivendo direttamente sulle tabelle. |
| Controllo | Consultare, limitare, revocare o fermare sul riferimento risolto | Se il bersaglio è ambiguo sospendere le sole nuove dipendenze identificabili. |

**Verifica sulla base di consegna.** Verificare il sottoinsieme esposto da ogni superficie.

<a id="h02"></a>

## H02 · Qualità

[HLD](../42-high-level-design/01-sistema.md#h02) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Applicare i dieci AI-REQ per composizione e stadio. L’identità della verifica comprende requisito, capacità, versione di policy, ambiente, popolazione e finestra. Per gli invarianti basta un controesempio confermato per bloccare il percorso. Una popolazione vuota o non osservabile resta senza evidenza.

| Requisiti | Osservazione discriminante | Causa di esclusione |
|---|---|---|
| 01, 02 | Confrontare clausole, bersaglio e destinatari prima dell’effetto e al confine di uscita | Clausola negativa persa, ampliamento o destinatario non ammesso. |
| 03, 06 | Ripercorrere origine, correzioni, validità e derivati effettivamente usati | Fonte ritirata o assenza dedotta da un sottoinsieme. |
| 04, 05 | Collegare accettazione, identità dell’effetto e ricevute dopo interruzione | Promessa irrecuperabile o doppia conseguenza. |
| 07, 09 | Separare decisione, commit, consegna e lettura con orologi qualificati | Stadio dichiarato superiore alla prova o azione tardiva. |
| 08, 10 | Controllare scelte esposte, limiti e destinazioni in ogni ripiego | Automazione appresa come scelta, riserva o accesso mancanti. |

**Verifica sulla base di consegna.** Versionare popolazione, ambiente e fonte di ogni misura.

<a id="h03"></a>

## H03 · Distribuzione

[HLD](../42-high-level-design/01-sistema.md#h03) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Il client conserva la vista autorizzata e le bozze consentite. In assenza di collegamento può indicare l’ultimo aggiornamento, mai confermare un effetto server. Alla riconnessione ricontrollare epoca, account, ramo e revisione. Invalidare la cache al cambio di identità e separare eventuali dati offline dalle proiezioni sincronizzate.

Il registro destinazioni associa ambiente, servizio, titolare tecnico, operazione, finalità, classi ammesse, area di trattamento quando richiesta, ritenzione, versione del contratto e scadenza. Righe distinte per modello, strumenti, monitoraggio, backup e canale. Nessuna destinazione implicita attraverso log o segnalazione errori. Il server futuro ospita i servizi. Un ambiente di sviluppo privo di identità di produzione non può inviare con quelle credenziali.

**Verifica sulla base di consegna.** Inventario effettivo di endpoint, cache e credenziali.

<a id="h04"></a>

## H04 · Responsabilità

[HLD](../42-high-level-design/01-sistema.md#h04) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Riusare i confini osservati nel candidato. Il nome di una porta proposta non implica la creazione di un package o di un servizio separato.

| Confine | Possiede | Interfaccia e direzione |
|---|---|---|
| [Chat](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py#L76-L117) | Conversazione, turno, ramo e presentazione | Inoltra una richiesta autorizzata alla regia e proietta i risultati. Non concede diritti per posizione nella conversazione. |
| Intelligence, applicazione | Interpretazione, piano delle prove, dipendenze e composizione | Richiede letture ai proprietari, invoca il gateway mediante porta tipizzata, riceve proposte senza permessi. |
| Temporal | Regole di tempo, occupazioni e comandi di dominio | `assess` e operazioni native. Il proprietario di commit include eventuali obblighi accettati. |
| Memoria e incarichi | Prove ammesse, derivazioni e stato autonomo secondo i rispettivi contratti | Espongono comandi circoscritti. Niente letture dirette della cronologia da worker generici. |
| Piattaforma | Sessioni, identità tecniche, rete, telemetria, limiti e persistenza operativa | Gli adattatori eseguono soltanto operazioni ammesse. Nessuna sessione SQL mutabile condivisa fra task concorrenti. |

**Verifica sulla base di consegna.** Associare i moduli logici alle interfacce del ramo di consegna.

<a id="h05"></a>

## H05 · Incarico

[HLD](../42-high-level-design/05-lavoro.md) · [contratti](05-contratti.md) · [esecuzione](05-esecuzione.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Applicare [ingresso e schema relazionale](incarichi-ricevute.md#comandi). Una richiesta senza avviso termina alla lettura. Con avviso condizionale, WINDOW soddisfa la domanda senza attivazione, NO_WINDOW completo passa all’ammissione, UNKNOWN e DENIED la impediscono. Se manca il termine e l’avviso è ancora necessario chiedere solo quel dato. Distinguere il ramo superfluo dal ramo il cui significato resta ambiguo. Un cambio di termine non azzera l’occasione. L’incarico può essere consultato o fermato anche dopo l’eliminazione della conversazione.

**Verifica sulla base di consegna.** Verificare epoche, presa e disponibilità del pannello.

<a id="h06"></a>

## H06 · Regia

[HLD](../42-high-level-design/06-orchestrazione.md) · [regia](06-regia.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Il grafo della richiesta usa nodi identificati dal server e archi di condizione, dipendenza di dato, esclusione, indivisibilità o seguito. Una correzione crea una revisione e invalida soltanto i discendenti dipendenti. La parola “poi” da sola non rende due operazioni un’unica transazione. Ciclo irrisolto, bersaglio ambiguo o effetto senza consumatore autorizzato impediscono il ramo interessato.

Ordine di valutazione per ogni nodo. Prima riconciliare gli effetti forse già partiti. Applicare stop e divieti, sostituzioni e limitazioni a sola anteprima. Verificare che gli antecedenti siano soddisfatti, risolvere dati mancanti e ammettere risorse. Parallelizzare solo letture senza dipendenza né vincoli di snapshot comune non rispettabili. Un errore del ramo facoltativo non può riscrivere il risultato del proprietario. Ogni nodo deve arrivare al compositore anche quando è stato escluso.

**Verifica sulla base di consegna.** Inventariare le operazioni native realmente disponibili.

<a id="h07"></a>

## H07 · Interpretazione

[HLD](../42-high-level-design/07-comunicazione.md) · [contratti](07-contratti.md) · [esecuzione](07-esecuzione.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per H05 resta valido [C07-02](07-contratti.md#c07-02). Per il movimento singolo ecco lo schema locale completo dell’[esempio esistente](raccordi.md#interpretazione). È un contratto di proposta. Un adattatore che supporta meno parole chiave può delegare i vincoli mancanti al validatore locale, preservando il risultato accettato.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["profile", "parts"],
  "properties": {
    "profile": {"const": "single_move_interpretation_v1"},
    "parts": {
      "type": "array", "minItems": 1,
      "items": {
        "type": "object", "additionalProperties": false,
        "required": ["segment", "quote", "role", "applies_to"],
        "properties": {
          "segment": {"type": "string", "minLength": 1},
          "quote": {"type": "string", "minLength": 1},
          "role": {"enum": ["move", "target", "one_occurrence", "new_start", "only_if_free", "panel_after_success", "protect_series", "preview_only", "reported", "other", "unresolved"]},
          "applies_to": {"enum": ["change", "followup", "both", "neither", "unresolved"]}
        }
      }
    }
  }
}
```

Prima del parsing imporre budget e completamento, respingere chiavi duplicate, rifiuto, troncamento o blocchi inattesi. Dopo lo schema verificare citazioni letterali, segmenti, ruoli e portate. Per il comando applicabile risolvere un solo movimento, bersaglio, ambito singolo e ora, al massimo un seguito. Un frammento ripetuto e ambiguo richiede disambiguazione. Una rettifica finale a sola anteprima prevale. Nessun campo di identità operativa, approvazione o permesso generato dal modello.

Per memoria e programmi la prima versione usa i tipi interni di C09 e C13 tramite risolutori autorizzati. Non esporre un generico JSON di mutazione. Senza adattatore dedicato qualificato è disponibile solo la parte interpretativa supportata. Un programma complesso che richiede altri vincoli torna alla regia.

**Verifica sulla base di consegna.** Qualificare il sottoinsieme di schema di ogni adattatore.

<a id="h08"></a>

## H08 · Contesto

[HLD](../42-high-level-design/08-contesto.md) · [contratti](08-contratti.md) · [composizione](08-composizione.md) · [continuita](08-continuita.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

`PresentedView` lega sessione, ramo, superficie, destinatario, revisione, ordinamento, base e termine. `DisplayAck` identifica quella revisione e il sottoinsieme effettivamente presentato con l’ordine locale ammesso. La stessa revisione con due ordinamenti incompatibili richiede una nuova vista. Il numero ordinale si risolve nella porzione dichiarata, poi si controllano la versione materiale e l’autorità corrente. In Home, se è richiesta la stessa sessione, un altro dispositivo deve ripresentare la proposta. Un riscontro di rendering non vale come approvazione.

Calcolare il residuo sul messaggio serializzato effettivo dopo strumenti, istruzioni, schema, involucro, output riservato e margine dell’adattatore. Includere insieme regola, eccezione e rettifica necessarie. Se il gruppo obbligatorio supera la capacità richiedere una proiezione esatta più piccola, una rotta già ammessa o fermare il ramo. Evitare troncamenti successivi invisibili. Rivalidare la provenienza al momento dell’uscita.

**Verifica sulla base di consegna.** Verificare il rendering del client e il conteggio reale.

<a id="h09"></a>

## H09 · Memoria

[HLD](../42-high-level-design/09-memoria.md) · [ammissione](09-ammissione.md) · [regole](09-regole.md) · [consolidamento](09-consolidamento.md) · [controllo](09-controllo.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Il servizio conserva per ogni proposizione soggetto, dimensione, valore tipizzato, validità del fatto, istante di conoscenza, modalità, fonte e versione, gruppo di origine, finalità e stato di ritiro. Per le regole adottate mantenere l’atto autonomo e la versione materiale. Una correzione parziale esplicita distingue campo invariato, valore sostituito, rimozione e sospensione temporanea. Una versione attesa superata richiede riesame sui campi concorrenti.

| Evidenza | Trattamento iniziale | Invalidazione |
|---|---|---|
| Intenzione di correre oggi | Valida per il giorno civile risolto. Nessun automatismo di calendario o abitudine permanente. | Cambio giorno, rettifica o esito operativo indipendente. |
| «Mangio alle 12» | Risolvere se episodio o regola. Se la differenza cambia l’azione, chiedere. | Eccezione circoscritta prevale nel suo intervallo, poi riesaminare la regola di base. |
| «Ho comprato una macchina fotografica» | Episodio datato per quanto sostenuto. Nessuna inferenza certa su modello o possesso odierno. | Vendita successiva aggiorna lo stato corrente e preserva l’acquisto storico se ammesso. |
| Contenuto archiviato, sensibile o di terzi | Lettura specificamente consentita separata da estrazione e profilazione continuative. | Ritiro della finalità interrompe derivazione, indicizzazione e riuso dipendenti. |
| Regola adottata o attività confermata | Proprietario separato dalla chat e controllo autonomo per l’utente. | Modifica o ritiro presso il proprietario. Non eliminare con una cascata dalla conversazione. |

Per il passaggio da [Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261221_205_home_knowledge.py#L24-L51) distinguere valore assente, pausa esplicita e condizione applicabile. Una pausa assente conserva la semantica storica del percorso esistente senza autorizzare il nuovo apprendimento. Se si elimina A e B contiene soltanto «sì» riferito ad A, B non è fondamento indipendente. Prima interdire la lettura tramite versione corrente, poi invalidare discendenti, ricostruire dagli altri sostegni e verificare che una vecchia proiezione non rientri. Misurare separatamente tempo al primo blocco e tempo alla pulizia completa.

**Verifica sulla base di consegna.** Convalidare migrazione, propagazione e durata per classe.

<a id="h10"></a>

## H10 · Ricerca

[HLD](../42-high-level-design/10-ricerca.md) · [prove](10-prove.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

`SourceResult` espone ambito autorizzato, versione, cursore di lettura, finestra, zone, pagine concluse, lacune ed evidenze utilizzabili. Un risultato negativo esige copertura completa per quel predicato. Per un fatto identificato interrogare il proprietario per ID. Per testo libero partire con full text PostgreSQL, configurazione coerente fra indice e richiesta, identificatori separati, indice GIN per il testo dove opportuno. Usare trigrammi per candidati da risolvere, senza sostituire i vincoli esatti. Prima del taglio includere smentite, eccezioni e versioni successive.

Conservare il ramo vettoriale esatto come confronto condizionale di C25-06. L’integrazione documentale completa rimane separata. Senza acquisizione isolata, gestione permessi, provenienza, rimozione e ricostruzione delle proiezioni, escludere caricamento e indicizzazione. Una citazione autorizzata nella richiesta è utilizzabile nel suo perimetro senza creare un archivio permanente.

**Verifica sulla base di consegna.** Verificare copertura e invalidazione di ogni fonte.

<a id="h11"></a>

## H11 · Apprendimento

[HLD](../42-high-level-design/11-apprendimento.md) · [stime](11-stime.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per E0 applicare regole esplicite e circostanze. Per E1 separare minuti attivi e occupati, occasioni complete, non svolte, escluse e ignote. Una registrazione in verifica non vale zero. Per E2 formare un confronto binario entro classe equivalente H12. Identificare episodio, insieme fattibile, offerte effettive, posizione, selezione, causa, eventuale automatismo e provenienza indipendente. Una conferma obbligata non aumenta i conteggi.

La configurazione di E2 richiede finestra di validità, minimo di episodi e periodi indipendenti, dimensione del vantaggio e controllo dell’ordine. Iniziare con la direzione del confronto semplice di C11-04 e verificarla escludendo a turno ciascun periodo dominante e un singolo episodio. Inversione, margine insufficiente, esposizione non distinguibile o configurazione assente producono ordine neutro. L’utente può ritirare il sostegno e ottenere ricalcolo. Nessuna autorizzazione, frequenza di contatto o modifica del metodo deriva da E2.

**Verifica sulla base di consegna.** Calibrare per famiglia solo con episodi confrontabili.

<a id="h12"></a>

## H12 · Criteri

[HLD](../42-high-level-design/12-decisioni.md) · [criteri](12-criteri.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Usare una firma definita dal proprietario composta da obiettivo, metodo e versione o classe dichiarata equivalente, dose o volume con unità, recupero, calendario ammissibile, impegni protetti e conseguenze per terzi. Valore ignoto non significa equivalenza. Per due ore attive distinguere 120 minuti effettivi da 120 minuti occupati. Due sedute con 10 minuti di preparazione ciascuna occupano 140 minuti, tre ne occupano 150. Se la distribuzione cambia il metodo, mostrare alternative distinte anche a parità di volume.

Eliminare prima gli scenari non ammessi, distinguere condizionati da verificati, conservare gli incomparabili. Applicare dominanza e priorità esplicite prima dello spareggio personale. Se l’esito dipende da un valore mai dichiarato chiedere la preferenza che cambia la scelta, oppure presentare le conseguenze senza inventare un vincitore. L’ordine neutro deterministico consente di riprodurre la vista.

**Verifica sulla base di consegna.** Definire le unità e i metodi di ciascuna famiglia.

<a id="h13"></a>

## H13 · Piano

[HLD](../42-high-level-design/13-pianificazione.md) · [piani](13-piani.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per la disponibilità semplice utilizzare l’unione degli intervalli del dominio. Per il programma vincolato usare CP-SAT come riferimento con coordinate intere nell’unità esatta qualificata dal proprietario. Se il profilo usa minuti e la sorgente contiene secondi significativi, rifiutare la riduzione imprecisa o passare a una scala esatta supportata. Conservare fusi, offset, giorni civili e significato tutto il giorno. Nel percorso Home mantenere i [rifiuti correnti](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/timeline_checks.py#L40-L74). Verificare fuori dal solver durata, sequenza, recupero, capacità, eccezioni, limiti di modifica e serie protette.

`MODEL_INVALID` segnala un difetto della formulazione, `UNKNOWN` una risposta insufficiente, `FEASIBLE` un testimone da verificare. `INFEASIBLE` vale per la formulazione effettivamente esplorata. Anche `OPTIMAL` richiede controllo di obiettivo, tolleranze e copertura. Per un minimo esatto impedire arresti per gap positivo o produrre un limite indipendente che escluda valori migliori. Il [percorso nativo](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/plan_admission.py#L159-L178) conserva i suoi controlli. La necessità richiede il [controfattuale a bersaglio fermo](protezione-temporale.md#garanzia). Una riuscita del solver non concede facoltà di applicazione.

**Verifica sulla base di consegna.** Dimostrare il predicato anche per aggiornamenti concorrenti.

<a id="h14"></a>

## H14 · Proattività

**Canali assegnati.** [Home e impostazioni](../../../frontend/home/suggestions.md) per iniziativa facoltativa, [Notifiche](../../../frontend/app-shell/notifications.md) per gli avvisi richiesti. La consultazione privata delle proposte non usa il contatore H05.

[HLD](../42-high-level-design/14-proattivita.md) · [contatto](14-contatto.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

La chiave dell’occasione include destinatario, causa, oggetto e cambiamento rilevante. Una nuova formulazione del testo o un tentativo non crea una nuova occasione. Per suggerimenti spontanei, il profilo iniziale è consultazione nel pannello se abilitato. In assenza di policy di interruzione il budget di interruzioni è zero. Un suggerimento invariato aggiorna la stessa voce, senza generare un altro richiamo. Un rinvio sospende fino al termine scelto, un rifiuto esplicito si applica al suo ambito. Ignorare una voce non dimostra disinteresse.

Per H05 la pubblicazione richiesta ha un solo posto riservato. La quiete delle interruzioni non annulla un deposito silenzioso già autorizzato. Se è vietato anche il pannello rispettare il divieto. Non sostituire il pannello con email, push o avatar. Se il canale diventa indisponibile applicare RECHECK solo entro termine. Un eventuale avatar futuro dovrà consumare la stessa occasione e avere permesso esplicito di esposizione.

**Verifica sulla base di consegna.** Configurare le superfici senza invio implicito.

<a id="h15"></a>

## H15 · Mandato

[HLD](../42-high-level-design/15-autorita.md) · [mandati](15-mandati.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

| Operazione | Base sufficiente nel profilo | Quando fermarsi |
|---|---|---|
| Lettura o simulazione | Richiesta attuale, fonti ed esposizione ammesse | Un’altra persona o fonte è fuori perimetro. |
| Singola modifica | Comando inequivoco ammesso dal proprietario oppure conferma specifica o delega che copre l’intero effetto | Il servizio richiede conferma, il bersaglio è cambiato o l’impatto supera il mandato. |
| Modifica di serie o metodo | Ambito e conseguenze espressamente inclusi, servizio nativo compatibile | Un’estensione alla serie non deriva dalla scelta di una data. |
| Comunicazione esterna | Destinatario, classe dei dati, canale e contenuto coperti | Nuovo partecipante, allegato, destinatario dinamico o canale non qualificato. |
| Iniziativa automatica | Politica attiva, trigger, limiti di tempo, risorse e facoltà specifiche | Una preferenza appresa non sostituisce la delega. |
| Stop e ritiro | Identità e bersaglio verificati, potere di controllo corrente | Una conseguenza già partita va riconciliata. Annullarla può richiedere un comando distinto. |

Scadenza effettiva pari al primo limite applicabile di decisione, mandato, versione della proposta, sorgente e utilità. Se il profilo richiede un limite e questo è assente, fermarsi. Un consenso puntuale si consuma con l’effetto attestato. Una correzione materiale lo supera anche prima della scadenza.

**Verifica sulla base di consegna.** Mappare capacità, scadenze e inversioni del dominio.

<a id="h16"></a>

## H16 · Esecuzione

[HLD](../42-high-level-design/16-esecuzione.md) · [ripresa](16-ripresa.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per lavoro locale breve basta la transazione del proprietario. Per una promessa oltre turno usare [incarico, generazione e riscontro](incarichi-ricevute.md#dati). Se un worker perde la presa, può consegnare una prova tardiva al riconciliatore senza riottenere il diritto di avanzamento. Conflitto su effetto già registrato richiede confronto del contenuto. Scadenza del lavoro blocca nuovi tentativi ordinari e conserva il recupero dei fatti precedenti. Non trasferire al gateway del modello la decisione di ritentare una conseguenza.

**Verifica sulla base di consegna.** Dimostrare esiti e recuperabilità a ogni confine.

<a id="h17"></a>

## H17 · Integrazioni

[HLD](../42-high-level-design/17-integrazioni.md) · [connettori](17-connettori.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

| Esempio documentato | Capacità ammissibile se adottato | Limite da propagare |
|---|---|---|
| Google Calendar, FreeBusy | Verificare calendari richiesti, intervallo e singoli errori. | HTTP riuscito con errori per calendario o gruppo lascia incompleta la conclusione interessata. |
| Google Calendar, sincronizzazione | Importare pagine in una generazione separata con parametri coerenti e salvare il cursore finale solo a completamento. | Con 410 invalidare il cursore e ricostruire completamente. Non svuotare l’agenda canonica o trattare il vuoto transitorio come disponibilità. |
| Google Calendar, risorsa con ETag | Usare la precondizione supportata sulla versione del singolo oggetto. | Un conflitto impone rilettura e nuova verifica. La precondizione non protegge tutti gli eventi della fascia. |
| Microsoft Graph, creazione evento | Riutilizzare transactionId per lo stesso inserimento secondo la specifica del servizio. | Non estendere la proprietà a modifiche, inviti, altri oggetti o durata illimitata. |
| Terzo con risposta asincrona | Verificare ID di operazione, stato, correlazione e risultato per effetto. | Se la prova non è più recuperabile e manca una garanzia sufficiente, sospendere il reinvio. |

Sono profili di riferimento, nessuna integrazione accesa. Per ogni connessione qualificare anche account remoto, revisione del collegamento, scadenza, filtri, eccezioni spostate, cancellazioni e cambio di diritti. Una notifica è un invito alla rilettura. Prima del passaggio a una nuova generazione ricontrollare che la connessione sia ancora la stessa.

**Verifica sulla base di consegna.** Qualificare versioni, identità remote e finestre di ricerca.

<a id="h18"></a>

## H18 · Modelli

[HLD](../42-high-level-design/18-modelli.md) · [gateway](18-gateway.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Risolvere nell’ordine operazione nativa sufficiente, vincoli di dati e ubicazione, protocollo e schema richiesti, qualità qualificata, spazio effettivo, termine, capacità e spesa. Applicare l’ordine preferito fra le sole rotte rimaste. Un modello locale indisponibile non libera il dato per un servizio esterno. Il profilo di qualità determina il budget e l’insieme di configurazioni idonee per attività. Non introdurre logica commerciale nei servizi di dominio.

Registrare per composizione modello e versione risolta, adattatore, prompt, schema, strumenti, tokenizer o metodo di stima, tagli, conservazione, versione tariffaria e limiti di tentativo. Modalità sincrona e background sono profili distinti. Un rifiuto, un output interrotto o una chiamata di strumento non ammessa non attivano una mutazione. Una sola revisione mirata nel profilo iniziale, se ammessa e utile, con nuova prenotazione o quota già vincolata. Se il problema è una fonte mancante tornare alla fonte.

**Verifica sulla base di consegna.** Qualificare la composizione reale e i limiti del provider.

<a id="h19"></a>

## H19 · Persistenza

[HLD](../42-high-level-design/19-dati.md) · [persistenza](19-persistenza.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Applicare [inventario degli scrittori](protezione-temporale.md#scrittori), [ordine e revisioni](protezione-temporale.md#protocollo), [transazioni autonome](protezione-temporale.md#multicommit) e [vincoli di ricevuta](incarichi-ricevute.md#dati). Inserire i nuovi controlli nel Dictionary e nei proprietari delle strutture prima dell’attivazione. Riempire le radici esistenti, controllare duplicati e assenze, poi imporre il protocollo a tutti gli scrittori. Prima di tale passaggio mantenere inibite le conclusioni forti. Nessun nuovo archivio generalista dell’AI.

**Verifica sulla base di consegna.** Chiudere l’inventario SQL e i privilegi sul ramo scelto.

<a id="h20"></a>

## H20 · Accesso

[HLD](../42-high-level-design/20-sicurezza.md) · [accesso](20-accesso.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

L’attore umano autorizza la richiesta, l’identità di servizio è limitata al passo e il destinatario deve poter vedere il risultato. Controllare scopo, perimetro, versione delle regole, classificazione dei derivati e destinazione prima di lettura, contesto, trasferimento, strumento, pubblicazione e riuso. Una causa riservata può consentire solo «occupato» se anche questo dato è autorizzato. In caso contrario indicare che la copertura è insufficiente senza esporre la causa.

Separare titolare delle strutture, migrazione e runtime secondo [ADR-010](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/decisions/ADR-010-postgresql-persistence-constitution.md#L100-L114). Il worker dispone delle sole operazioni necessarie, il riconciliatore può leggere ricevute senza ordine di trasmissione, il processo diagnostico legge proiezioni minime. Verificare ruoli effettivi, funzioni con privilegi elevati e riuso di connessioni fra persone. Un’identità di servizio non eredita la sessione utente scaduta. Al ritiro bloccare gli usi nuovi e separare il recupero minimo dei fatti già prodotti.

**Verifica sulla base di consegna.** Verificare ruoli e percorsi effettivi inclusi log e backup.

<a id="h21"></a>

## H21 · Capacità

[HLD](../42-high-level-design/21-server.md) · [capacita](21-capacita.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Applicare il bilancio di C21-02 includendo la sovrapposizione fra vecchi e nuovi processi. Per un pool condiviso con capacità utilizzabile P, riserva controlli R, altre attività massime A e k connessioni figlie simultanee per ogni padre che mantiene la propria connessione, ammettere al massimo `floor((P − R − A) / (1 + k))` padri omogenei, con minimo zero e nel rispetto degli ulteriori limiti. Con 10 posti effettivi, 2 riservati, 2 altri e un figlio per padre, il massimo prudente è 3. Esempio aritmetico, nessuna misura del server. Acquisire la capacità del gruppo prima di iniziare. Con pool separati rispettare ciascun limite e il totale del database.

Proteggere stop, revoca e verifica da code di inferenza. Il controllo di ammissione considera attesa, tempo residuo, lavoro utile e margine di commit. Se la finestra utile è persa, scartare l’iniziativa facoltativa e rendere esplicita la lacuna di un lavoro dovuto. Stimare separatamente memoria residente, cache per sequenza, parallelismo e picco di cambio modello. Il PC attuale non fissa la configurazione di produzione.

**Verifica sulla base di consegna.** Dimensionare sul server effettivo e durante aggiornamenti.

<a id="h22"></a>

## H22 · Risorse

[HLD](../42-high-level-design/22-economia.md) · [risorse](22-risorse.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

[Registro di passaggio](incarichi-ricevute.md#passaggio). Un profilo associa capacità, classe di qualità, rotte ammesse, durata, invocazioni massime, unità di costo, finestre e limiti di concorrenza. I vincoli si intersecano con quelli di sistema e persona. In caso di conflitto prevale il limite più restrittivo applicabile. Ogni prenotazione deve riuscire su tutti i limiti pertinenti o essere annullata integralmente. Verificare anche la finestra di addebito al momento della partenza.

Usare unità esatte e arrotondare per eccesso la prenotazione quando necessario. Il saldo usa l’importo provato e tiene distinto il massimo residuo. Un timeout mantiene il rischio. Credito tecnico, costo effettivo e prezzo commerciale sono tre valori separati. Un eventuale livello di abbonamento potrà cambiare i parametri del servizio senza concedere un nuovo scopo di trattamento.

**Verifica sulla base di consegna.** Qualificare tariffa e saldo iniziale senza doppi conteggi.

<a id="h23"></a>

## H23 · Diagnosi

[HLD](../42-high-level-design/23-diagnosi.md) · [osservabilita](23-osservabilita.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

La vista privata legge i fatti autorizzati dal proprietario. La metrica aggregata usa solo capacità, fase, esito chiuso, codice di causa, classe di versione e finestra controllata. Escludere prompt, nomi, ID di persona, orari personali, frammenti di fonti, attributi dinamici e URL con parametri. Una traccia interna con correlazione opaca resta separata dalle etichette delle metriche. Filtrare alla sorgente e prima dell’esportazione. In caso di filtro mancante sospendere l’export interessato conservando gli obblighi transazionali.

Per ogni occasione distinguere data del fatto e data di conoscenza. La prima fotografia delle scadenze resta consultabile, con eventuali rettifiche successive. Un allarme di coda dipende dall’età e dalla prossima scadenza utile, un allarme di integrità da una singola evidenza di uscita incompatibile. Destinare i primi all’esercizio, i secondi anche al proprietario della capacità. Verificare il segnale di funzionamento del canale di diagnosi prima di interpretare il silenzio.

**Verifica sulla base di consegna.** Ispezionare i dati effettivamente esportati e gli allarmi.

<a id="h24"></a>

## H24 · Continuità

[HLD](../42-high-level-design/24-continuita.md) · [recupero](24-recupero.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Classificare il guasto prima di riavviare. Applicare [registro indipendente](riapertura.md#registro), [riconciliazione](riapertura.md#riconciliazione) e [obiettivi per famiglia](riapertura.md#obiettivi). Un ritardo di replica, il ripristino di un backup e il semplice riavvio del processo richiedono prove differenti. Prima si risolve l’autorità H24, poi la capacità di leggere lo storico H26, infine H16 può riprendere. Clausole scadute e invii incerti non diventano di nuovo eseguibili.

**Verifica sulla base di consegna.** Qualificare indipendenza, durata e tempi reali di recupero.

<a id="h25"></a>

## H25 · Qualificazione

[HLD](../42-high-level-design/25-valutazione.md) · [qualificazione](25-qualificazione.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per ogni scenario registrare ID, invarianti, punto di osservazione, stato iniziale, variante, fatto atteso e risultato vietato. Distinguere ciò che si può derivare dal documento da ciò che richiederà verifica eseguibile sulla build corretta. Riutilizzare una prova esistente soltanto se osserva la medesima conseguenza e la stessa composizione. Uno screenshot non dimostra l’unicità di un commit. Una ricevuta SQL non dimostra il rendering al destinatario.

Applicare il [filtro dei confronti](../42-high-level-design/consolidamento.md#confronti). Per ogni confronto futuro stabilire prima la popolazione e la classe di danno bloccante, soglia utile, incertezza ammissibile, limite di costo e criterio di arresto. Usare casi appaiati e separare i dati usati per correggere il sistema dai casi riservati. Con evidenza insufficiente resta la soluzione semplice e si esplicita il limite. Nessuna prova eseguita in questa revisione.

**Verifica sulla base di consegna.** Collegare ogni requisito alle asserzioni esistenti prima di aggiungerne.

<a id="h26"></a>

## H26 · Evoluzione

[HLD](../42-high-level-design/26-evoluzione.md) · [compatibilita](26-compatibilita.md) · [Decisioni e dipendenze](../42-high-level-design/consolidamento.md#capitoli)

Per ciascun cambio dichiarare lettore minimo, scrittore attivo, versione semantica, epoca, formati degli obblighi pendenti, ripristino supportato e limite di rientro. Prima introdurre lettura compatibile e strutture additive. Riempire e confrontare in affiancamento senza seconda autorità. Drenare i produttori incompatibili, trasferire l’epoca e abilitare la nuova scrittura. Conservare il lettore storico finché copie, ricevute o callback possono richiederlo.

Al primo fatto non rappresentabile dal vecchio sistema, impedire il ritorno indiscriminato al binario precedente. Conservare il controllo degli incarichi, sospendere le sole nuove partenze incompatibili e correggere in avanti. Se una vecchia generazione ritorna con una prova vera, acquisire il fatto attraverso il riconciliatore. Non accettare il suo tentativo di riaprire un mandato. Le undici alternative di H26 rimangono inattive finché non si presenta il rispettivo limite osservabile.

**Verifica sulla base di consegna.** Verificare il primo dato incompatibile e l’ultimo lettore residuo.
