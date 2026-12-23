# H05 · Dalla richiesta all’incarico sul server

**Profilo H05.** Il pannello privato corrisponde al [centro Notifiche globale](../../../frontend/app-shell/notifications.md). La conferma esplicita avviene in Monitoraggi. Le risposte di presa in carico presuppongono la conferma e il commit del servizio.

[Indice 42](README.md) · [Requisiti](01-sistema.md#h02) · [Contratti](../43-low-level-design/05-contratti.md) · [Esecuzione](../43-low-level-design/05-esecuzione.md) · [Accettazione](../43-low-level-design/05-accettazione.md)

**Perimetro.** Primo disegno trasversale. Applica la [distinzione concordata fra consultazione e incarico](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#struttura-incarichi). Il contratto circoscritto riguarda una disponibilità nel calendario personale di Dante e una sola segnalazione privata nel pannello. Sono esclusi messaggi a terzi, push, risorse esterne, modifiche del calendario e monitoraggio di ogni transizione.

<a id="caso"></a>

## Caso guida

Scenario sintetico. Giovedì 14 gennaio 2027, alle 12 locali, una persona chiede «Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. Se ora non ci sono, ricontrolla e pubblica un solo avviso in Notifiche prima delle 14. Non spostare niente». Il fuso scelto per l’esempio è Europe/Rome. L’osservazione è periodica e riguarda le fasce libere al momento dei controlli. La frequenza e la copertura ammesse devono essere comunicate prima dell’accettazione. Nel caso guida il termine governa l’istante di registrazione logica della card in una transazione poi confermata. Non si può garantire quando la persona la leggerà. Se occorre che sia già visibile entro le 14, applicare il limite di [C05-06](../43-low-level-design/05-esecuzione.md#concorrenza) prima di accettare.

| Esito del controllo iniziale | Cosa deve dire Dante | Conseguenza |
|---|---|---|
| Finestra valida | «Hai 45 minuti dalle 16 alle 16.45. Non ho attivato il monitoraggio.» | Il lavoro si chiude. |
| Nessuna finestra, dato completo, mandato e risorse sufficienti | «Ora non ci sono 45 minuti consecutivi. Ho attivato i controlli fino alle 14. Ti segnalerò in Notifiche la prima finestra che rilevo.» | Mostrare frequenza prevista e comando per fermare l’incarico. Soltanto dopo il commit. |
| Copertura insufficiente | «Non riesco a verificare tutta la fascia. Il monitoraggio non è attivo.» | Nessuna deduzione di assenza. Chiarire la fonte mancante se divulgabile. |
| Calendario verificato, seconda parte non ammessa | «Ora non ci sono 45 minuti consecutivi. Non ho potuto attivare i controlli.» | Conservare il risultato della consultazione. Nessuna promessa futura. |
| Riscontro di attivazione perduto | La UI segnala che l’attivazione è da verificare. | Cercare l’esito originario prima di consentire un nuovo invio equivalente. |

L’avviso indica l’ora di verifica e la finestra osservata. Non riserva lo spazio. Se la persona apre più tardi, il client distingue la rilevazione storica dalla disponibilità corrente. Leggere nuovamente prima di proporre l’uso della fascia. Se il pannello non può essere visto prima delle 14, una pubblicazione puntuale non diventa una garanzia di lettura.

## Cinque identità da conservare

Per distinguere la richiesta Home da un incarico che può sopravvivere alla conversazione, vedere [identità, ripetizioni e ordine degli esiti](../43-low-level-design/raccordi.md#ingresso). La verifica periodica e l’avviso condizionale hanno [misure distinte](../43-low-level-design/raccordi.md#misure).

| Identità | Durata | Perché è separata |
|---|---|---|
| Richiesta del client | Finestra di deduplicazione dichiarata | Recuperare l’esito dopo perdita di connessione. |
| Lavoro di interpretazione o consultazione | Una richiesta con riferimento alla sua versione | Una correzione di significato riapre anche le dipendenze. |
| Incarico autonomo | Dall’accettazione allo stato terminale, poi secondo conservazione ammessa | Il server lo ritrova senza riaprire la conversazione. |
| Intenzione di pubblicazione | Una segnalazione per questo incarico | Un riavvio del worker o un nuovo dispositivo non generano una nuova occasione. |
| Tentativo tecnico | Singola esecuzione | Capire quando e perché si è fallito, senza cambiare l’intenzione. |

Il mandato è la base che consente l’azione, identificata e versionata separatamente. La proposta e la versione del calendario utilizzato sono ulteriori riferimenti. Nessuno degli identificatori rappresenta di per sé un permesso.

## Percorso di accettazione e ripresa

```mermaid
sequenceDiagram
    participant UI as Client
    participant App as Applicazione
    participant Dom as Agenda e permessi
    participant DB as PostgreSQL
    participant W as Worker
    UI->>App: Richiesta con riferimento di ripetizione
    App->>Dom: Controlla ambito e finestra
    Dom-->>App: Disponibilità, copertura e versione
    alt Finestra già presente o assenza incerta
        App-->>UI: Esito qualificato, nessun incarico
    else Assenza certa e incarico ammesso
        App->>DB: Registra incarico e ricevuta con precondizioni
        DB-->>App: Commit confermato
        App-->>UI: Attivo, termine e possibilità di stop
        W->>DB: Prendi il lavoro dovuto
        W->>Dom: Rivaluta mandato, dati e termine
        Dom-->>W: Stato verificato o limite
        alt Finestra trovata
            W->>DB: Rivalida e registra card e chiusura insieme
        else Finestra assente o fonte incompleta
            W->>DB: Pianifica controllo o termina con motivo
        end
    end
```

La disponibilità può cambiare fra la lettura e il salvataggio. La verifica conclusiva richiede un contratto di coerenza con il proprietario dell’agenda. Con il solo identificativo di un evento non si rileva un’altra attività apparsa in una fascia prima libera. Il [LLD descrive le condizioni per la scrittura](../43-low-level-design/05-esecuzione.md#concorrenza). Senza copertura sufficiente il servizio limita la conclusione.

## Decisioni e alternative

| Decisione | Motivo e alternativa esclusa dal primo caso | Quando riaprire |
|---|---|---|
| Lavoro corrente distinto dall’incarico | Un promemoria condizionale dura oltre la richiesta. Salvare tutti i turni come workflow aumenterebbe copie e costo. Una callback nel processo web può cessare col processo. | Un altro tipo di attività richiede continuità con regole proprie. |
| Dati del dominio riletti dal server | Conservare l’intera fotografia del calendario produce risultati superati ed espone informazioni non necessarie. | La fonte supporta revisioni storiche indispensabili a una spiegazione autorizzata. |
| Controllo deterministico della finestra | I parametri sono già risolti. Chiamare un modello a ogni controllo introduce costi senza migliorare il calcolo. | Cambia il significato della richiesta, il soggetto o la fonte. Riaprire H06 per la parte interessata. |
| Una card privata nello stesso confine transazionale | La presenza della card nel pannello è osservabile dal server. Evita una seconda scrittura distribuita nel percorso minimo. | Se la superficie usa un archivio separato, introdurre pubblicazione con outbox, deduplicazione e riscontro. |
| Controlli periodici con eventuale risveglio anticipato | L’ultima fotografia non ricostruisce tutte le aperture transitorie. Una notifica interna può anticipare una lettura, ma non prova da sola la disponibilità. | Se si promette ogni apertura, servono storico completo e controllo della continuità. |
| Una sola autorità per la prossima esecuzione | PostgreSQL e worker separabili sono la base. Il recupero non deve dipendere dal ciclo di vita della UI. | [Alternative condizionali](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#alternative-condizionate) se le attese, il rilascio o la diagnosi diventano ingestibili. |

## Cosa succede dopo il turno

- **Chiusura della chat o del browser.** Il mandato valido continua. La sessione interattiva non viene riutilizzata dal worker.
- **Eliminazione della chat.** Se il mandato è stato esplicitamente ammesso come autonomo e non dipende più dal testo, resta consultabile e arrestabile. Se una fonte necessaria è stata rimossa, bloccare quel passaggio. Una nuova autorizzazione non si presume.
- **Stop.** «Interrompi risposta» agisce sul turno. «Ferma monitoraggio» agisce sull’incarico individuato. Se il riferimento è ambiguo, non applicare annullamenti ad altri lavori. Se la pubblicazione è già avvenuta comunicarlo.
- **Cambio del termine.** Una richiesta «fino alle 13» cambia l’obbligo. Occorrono nuova versione e invalidazione di eventuali elaborazioni precedenti. Il primo LLD accetta la sostituzione atomica dei parametri entro lo stesso scopo prima della pubblicazione.
- **Guasto o rilascio.** Una presa in carico scaduta è recuperabile. L’esecutore precedente perde la facoltà di concludere il lavoro. Una versione che non sa interpretare lo stato salvato non lo consuma.
- **Ritiro del permesso dopo pubblicazione.** La card già resa disponibile è un fatto storico. Il lettore ricontrolla l’accesso prima di esporla ancora. Nascondere il contenuto non genera un secondo diritto di pubblicazione.

## Conseguenze per gli altri capitoli

[H06](06-orchestrazione.md#esempio) e [H07](07-comunicazione.md#flusso) distinguono condizione, scopo, durata, fascia, termine, canale e divieto. Nella variante positiva si assume che la persona conosca e accetti la singola card soltanto quando si libera spazio e le condizioni del servizio. Se il testo lascia aperta anche l’ipotesi di un riepilogo finale, chiarire prima dell’ammissione secondo [AC07-15](../43-low-level-design/06-07-accettazione.md#ac07). [H08](08-contesto.md#h05) specifica cosa riceve ogni componente e quali dati devono essere riletti quando riparte il server. [H09](09-memoria.md#obiettivo) e H11 non trasformano «45 minuti» in una durata preferita. Per il ritiro della fonte e lo stop separato vedere [C09-14](../43-low-level-design/09-controllo.md#c09-14). H13 e H17 definiscono cosa occupa la fascia e garantiscono la lettura coerente. H14 assegna una sola occasione logica. H15 e H20 verificano l’autorità fuori sessione. H16 e H19 rendono atomiche le transizioni locali. H21–H25 coprono capacità, costo, osservabilità, guasti e qualificazione. Il [registro delle dipendenze aperte](../43-low-level-design/README.md#dipendenze) impedisce che una proposta non risolta diventi un comportamento implicito.
