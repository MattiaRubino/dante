# H15 · Autorizzazioni, conferme e deleghe

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r02) · [Contratti](../43-low-level-design/15-mandati.md) · [Evidenze](15-18-evidenze.md#h15) · [Scenari](../43-low-level-design/15-18-accettazione.md#ac15) · [Revisione](../43-low-level-design/15-18-revisione.md)

**22 dicembre 2026 · Disegno.** La scelta 2.2 dello [studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#indirizzi-prodotto) comprende proposta, conferma puntuale, delega circoscritta e iniziativa autonoma autorizzata. Ogni modalità lascia alla persona un modo comprensibile per sapere cosa Dante può fare, limitarlo e fermarlo. I valori iniziali per famiglia qui sotto sono proposte da qualificare.

<a id="caso"></a>

## Dalla proposta al primo cambiamento reale

Nel [corso di inglese](../43-low-level-design/10-14-revisione.md#percorso) la persona aveva vietato ogni modifica. Il pannello ha segnalato una possibilità. **La card da sola non crea una sessione da spostare.** Distinguere tre situazioni prima di calcolare l’autorità.

| Situazione al nuovo turno | Interpretazione verificabile | Passo successivo |
|---|---|---|
| Esiste solo l’alternativa nel pannello | «Sposta quella» non identifica un oggetto operativo. | Chiarire se modificare la simulazione o creare una nuova attività. Nessun aggiornamento implicito. |
| È stata adottata separatamente una singola attività con orario, senza sessioni avviate | «Sposta solo questa» può identificare la collocazione di quell’attività. | Verificare identità, istanza, vincoli e autorità attuali. Conservare durata, metodo e resto della serie. |
| Si parla della registrazione di una sessione già svolta o di una parte interna della scaletta | Il bersaglio e la natura del cambiamento sono differenti. | Non usare lo spostamento della schedulazione per correggere il consuntivo o alterare una sessione figlia. Usare il percorso del proprietario se disponibile. |

Variante guida, indipendente dalle operazioni precedenti. Venerdì 15 gennaio 2027, Europe/Rome. In un passaggio separato è stata adottata una serie di attività. L’occorrenza di sabato 16 ha una sola collocazione dalle 10 alle 11.10, compresi dieci minuti di preparazione. Ora la persona scrive «Sposta solo la lezione di sabato alle 11.30, se c’è ancora spazio. Poi avvisami qui nel pannello. Non toccare la serie». Si assume disponibilità da verificare separatamente per il nuovo intervallo 11.30–12.40. Il ritrovamento del vecchio piano non la dimostra. Non si presume che la finestra precedente si sia estesa.

La richiesta attuale apre una nuova intenzione di spostamento limitata a quel bersaglio. Il vecchio mandato di sola segnalazione non acquista poteri e la sua eventuale pubblicazione resta consumata. Se la persona si riferisce invece a un divieto ancora attivo a livello di impostazione o di dominio, rispettarlo.

## Chi decide e quando

```mermaid
flowchart TD
    A["Clausole, soggetto e limiti"] --> B["Conseguenze calcolate dal dominio"]
    B --> C{"Effetto richiesto?"}
    C -->|No| D["Vista di simulazione"]
    C -->|Sì| E{"Base autorizzativa valida?"}
    E -->|Manca una scelta| F["Anteprima e decisione puntuale"]
    E -->|Sì| G["Controllo finale del proprietario"]
    E -->|Divieto| H["Arresto della clausola"]
    F -->|Scelta verificata| G
    G -->|Condizione protetta| I["Esito del comando"]
    G -->|Base superata| J["Rilettura mirata"]
    I --> K["Riscontro e contatto ammessi"]
```

Il confine applicativo è comune ai canali. Il gestore interpreta la richiesta e il dominio descrive il cambiamento. Il servizio di autorità verifica diritti, scopo, destinatario, mandato e condizioni. Il proprietario del dato applica la decisione e i propri vincoli nello stesso punto in cui può garantire il cambiamento. Un esito positivo di policy è una prova limitata nel tempo. Non trasferisce da solo un diritto a un processo futuro.

Il sistema distingue almeno quattro verifiche già espresse in [PolicyBoundary](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/policy.py#L11-L25). Consultare e comporre il contesto, inviare dati a un modello, produrre un effetto e pubblicare un risultato. Un esito positivo a un confine non vale automaticamente per gli altri. «Pianifica con i miei dati» può consentire letture interne e vietare l'invio a un provider. «Mandami un avviso» specifica un destinatario e un canale da risolvere, senza attribuire facoltà sul calendario.

## Come ridurre conferme inutili

| Modalità | Oggetto della decisione | Autorità che sopravvive | Regola proposta |
|---|---|---|---|
| A · Simulazione | Valutare o spiegare alternative. | Nessun mandato di modifica. | Nessuna conferma di scrittura. Salvare una bozza è una richiesta distinta. |
| B · Puntuale | Approvare una conseguenza precisa su oggetti e versioni identificati. | Fino ad applicazione, revoca, decadenza o sostituzione. | Una sola scelta informata sul cambiamento completo se interfaccia e proprietario possono riferirsi alla stessa decisione. |
| C · Delega | Autorizzare un insieme di soluzioni entro limiti dichiarati. | Resta consultabile fuori chat per la durata autorizzata. | Nessuna nuova domanda per ogni scelta interna all’insieme. Fermarsi davanti a un superamento materiale. |
| D · Iniziativa ammessa | Permettere al sistema di rilevare e gestire un’occasione senza turno corrente. | Regola autonoma, controllabile, circoscritta a eventi, effetti e destinatari. | La scoperta può produrre una proposta. L’esecuzione autonoma richiede facoltà esplicite per quella famiglia. |

Una scelta può essere acquisita dalla superficie di dominio quando mostra la stessa conseguenza e il contratto ne certifica l’identità. Un secondo clic generico non protegge da un cambiamento nascosto. Se il dominio richiede una propria proposta pendente e la conferma della chat non può essere associata a quella proposta, usare la superficie del dominio, senza approvare al posto dell’utente. Il profilo interattivo del candidato con formula dedicata rimane invariato.

## Matrice iniziale per famiglia

| Famiglia | Comportamento iniziale proposto | Quando riaprire |
|---|---|---|
| Lettura e confronto | Accesso per scopo, verifica di visibilità, nessuna nuova conferma rituale. | Nuova fonte, dati di terzi o trasferimento fuori dal perimetro consentito. |
| Memoria | H09 regola l’ammissione. Distinguere riuso, adozione esplicita, ritiro e oblio esteso. | La correzione cambia una regola più ampia, il soggetto è ambiguo o si estende il riuso. |
| Attività personale singola | Anteprima precisa nel percorso iniziale di modifica. Delega futura solo con protezioni qualificate. | Cambia il bersaglio, il periodo, una protezione, la durata o un effetto dipendente. |
| Modifica ricorrente o programma | Mostrare regola futura, oggetti toccati, esclusioni, conseguenze indirette e possibilità di ripresa. | La serie acquista nuove occorrenze protette o cambia la definizione stessa del piano. |
| Comunicazione e condivisione | Esplicitare platea, canale, contenuto, notifiche implicite e limiti del ritiro. | Cambia anche un solo destinatario materiale. Il possesso di una connessione non è una delega. |
| Avviso a sé | Usare il mandato di H14 con identità propria. | Cambia superficie, frequenza, termine o soggetto visibile. |
| Eliminazione o effetto difficile da invertire | Percorso specifico con anteprima del perimetro e conferma quando richiesta dal proprietario. | L’operazione coinvolge copie distribuite, dipendenze o nuovi destinatari non mostrati. |

## Tecnologia e costo del cambiamento

Partirei da regole applicative tipizzate, verifiche esplicite nei servizi e decisioni versionate nello stesso monolite. Usare PostgreSQL per serializzare i consumi e le revoche locali che devono competere con una modifica. Se più domini iniziano a duplicare regole relazionali difficili da mantenere, valutare un motore dichiarativo come Cedar dietro una porta comune. Richiedere attributi completi e trattare separatamente errori di valutazione e divieti. Un motore di policy non riserva una fascia oraria.

La dipendenza più costosa è un modello di consenso che memorizza solo «ha detto sì». Per ricostruire una decisione servono l’effetto che la persona ha visto, ciò che doveva rimanere invariato, la facoltà esercitata e la revisione applicata. Conservare il minimo necessario per quel contratto, separatamente dalla telemetria generale. La durata fisica e i profili di accesso restano in H19–20.
