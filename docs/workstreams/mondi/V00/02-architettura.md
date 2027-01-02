# 02 · HLD e invarianti condivise

[Indice](README.md) · [Registro dei contratti](contratti.csv) · [Persistenza](04-persistenza.md)

## 1. Il confine del prodotto

Un Mondo è un contesto scelto dall'utente per organizzare un interesse, un obiettivo, un periodo o una passione. Può continuare senza scadenza, concludersi o cambiare nel tempo. Non ogni obiettivo o Life Area deve produrre un Mondo. Un Mondo vuoto è valido e non ha bisogno di dati inventati per risultare utilizzabile.

La proposta riusa i sei confini M-H dello Studio 10. Sono responsabilità logiche dentro l'architettura Dante. Non richiedono sei servizi, sei archivi o un nuovo sistema di messaggistica.

```mermaid
flowchart TD
    U["Persona"] --> E["M-H02 · Editor manuale"]
    U --> C["M-H06 · Chat e conoscenza"]
    C -->|Proposta con riferimenti| E
    E -->|Salva struttura| W["M-H01 · Spazio Mondi"]
    W -->|Identità e viste ammesse| V["Interfaccia in uso"]
    V -->|Registra o correggi| P["M-H03 · Produttore"]
    V -->|Intento temporale| T["M-H04 · Temporal"]
    V -->|Richiedi analisi| A["M-H05 · Analisi"]
    A -->|Lettura per scopo| P
    A -->|Lettura per scopo| T
    A -->|Risultato consentito| C
```

Le frecce indicano richieste o risultati logici. Il disegno non concede accesso diretto fra database o componenti UI. Ogni lettura e mutazione attraversa il confine applicativo competente.

| Responsabilità | Decide | Riceve ed espone | Limite da proteggere |
|---|---|---|---|
| M-H01 · Spazio Mondi | Identità, ciclo di vita, struttura pubblicata e riferimenti | Elenco, dettaglio, revisioni, salvataggio e impatto | Un collegamento non conferisce diritto sui dati |
| M-H02 · Editor | Bozza, anteprima, selezione, cronologia locale e proiezioni | Intenzioni manuali o proposte, differenze e operazioni | La conferma persistente viene dal server |
| M-H03 · Produttori | Significato, esecuzione, vincoli e rettifiche del dato nativo | Definizioni, fatti versionati, capacità, esiti | Un adattatore non inventa un secondo originale |
| M-H04 · Temporal | Impegni, serie, istanze, tempi, sessioni e consuntivi propri | Riferimenti temporali, anteprime ed esiti per azione | Il contenuto strutturato del programma resta al titolare |
| M-H05 · Analisi | Popolazione, periodo, grana, aggregazione e dipendenze | Risultato, copertura, base e omissioni consentite | Una statistica non corregge la fonte |
| M-H06 · Chat e conoscenza | Interpretazione, destinatario, proposta e sintesi ammesse | Richieste tipizzate, evidenze ammesse e riferimenti | Il permesso per la vista manuale non si estende automaticamente a memoria e modello |

Il componente che rende la UI mostra il dato. Il comando va a chi decide se può cambiarlo. Una vista di un fatto Temporal lo rimanda alle operazioni Temporal anche quando appare in uno strumento M-H03.

## 2. Oggetti e identità

```mermaid
erDiagram
    MONDO ||--|{ PAGINA : contiene
    PAGINA ||--o{ ELEMENTO : dispone
    TIPO ||--o{ ELEMENTO : definisce
    ELEMENTO ||--o{ LEGAME : usa
    FONTE ||--o{ LEGAME : alimenta
    FONTE ||--o{ FATTO : identifica
    FATTO ||--|{ VERSIONE : evolve
```

Cardinalità della composizione pubblicata proposta. Una fonte esterna può esporre proiezioni senza materializzare i fatti dentro Dante. Il diagramma descrive identità, non tabelle obbligatorie. Ogni Mondo ha una sola pagina iniziale tra quelle che possiede.

| Identità proposta | Durata | Quando cambia | Errore che evita |
|---|---|---|---|
| worldId | Vita del contesto | Nuovo Mondo o copia | Due Mondi con lo stesso nome confusi |
| pageId | Vita della pagina | Nuova pagina o duplicazione | Perdere il collegamento al riordino |
| viewId | Vita della collocazione operativa o di lettura | Nuova vista o duplicazione. Lo spostamento lo conserva | Trattare un secondo grafico come una seconda misura |
| kind + schemaVersion | Tipo e formato di configurazione | Evoluzione esplicita con lettore compatibile | Interpretare dati vecchi con regole nuove |
| bindingId + ruolo | Collegamento di una vista a un ingresso | Sostituzione dell'ingresso o del suo significato | Scambiare la serie di riferimento con quella di confronto |
| ownerKind + sourceRef | Serie o risorsa presso il titolare nel suo ambito | Creazione di una serie indipendente | Confondere una fonte con il punto da cui la si apre |
| nativeRef + ownerRevision | Originale e versione nel perimetro del titolare | Rettifica avanza la versione, non l'identità | Aggiornare la misura più recente anziché la selezionata |
| templateRef + versione | Definizione pubblicata del modello | Nuova edizione dichiarata | Modificare retroattivamente Mondi già creati |
| operationId | Un intento e i suoi tentativi | Cambia se cambia l'effetto richiesto | Doppia creazione dopo timeout |
| generation | Durata di una lettura o presentazione | Nuova richiesta o cambio contesto | Mostrare una risposta tardiva sulla pagina corrente |

Gli ID sono opachi. L'ambito verificato è parte dell'indirizzamento anche se non compare nel payload. Nomi, icone, posizioni, etichette tradotte e indici della griglia non fungono da chiavi. Un identificatore temporaneo di bozza viene risolto dal server e sostituito attraverso una mappa, mai accettato implicitamente come oggetto pubblicato.

### Quando serve un'identità ulteriore

Una semplice Misura richiede elemento e riferimento alla serie. La rimozione dell'elemento lascia le osservazioni al produttore. Un Programma condiviso che ha versioni, assegnazioni e regole proprie richiede un'identità di programma presso il produttore anche quando ha una sola vista. Aggiungere una generica istanza intermedia per tutti i tipi è giustificato solo quando due collocazioni devono condividere qualcosa che non appartiene già alla fonte o alla configurazione della vista.

## 3. Invarianti da mantenere da V01

| Regola | Conseguenza progettuale | Prova minima |
|---|---|---|
| I01 · Isolamento | Ogni operazione risolve soggetto, attore, scopo e contesto prima di restituire informazioni | Secondo account con ID noto, inclusi link e ricevute |
| I02 · Integrità | Un Mondo pubblicato ha una pagina iniziale propria valida. Ogni vista appartiene a una pagina | Rimozione dell'iniziale senza sostituzione rifiutata |
| I03 · Originale unico | La vista conserva riferimenti, non copie autorevoli dei fatti | Una correzione aggiorna due viste una sola volta |
| I04 · Ripetizione | La stessa operazione non produce due effetti | Perdita della risposta dopo commit |
| I05 · Concorrenza | Una modifica su base superata non sostituisce silenziosamente la nuova base | Due schede modificano lo stesso Mondo |
| I06 · Indipendenza | Rimuovere una composizione non cancella originali, impegni o storico esterni | Ultima vista, Mondo condiviso e attività futura |
| I07 · Stabilità | Aprire chat, cambiare larghezza o ricevere una proposta non salva il layout | Confrontare revisione e coordinate prima e dopo |
| I08 · Parità manuale | Una funzione fondamentale è attivabile senza AI | Completare il percorso senza servizi AI disponibili |
| I09 · Correttezza temporale | Pianificato, svolto, saltato e sconosciuto sono distinguibili | Un pranzo previsto non produce un consuntivo |
| I10 · Ritiro | Revoca e cambio account invalidano anche risultati tardivi e derivati | Revoca durante analisi e consegna alla chat |
| I11 · Compatibilità | Un elemento di versione sconosciuta non viene eliminato da un salvataggio del resto | Aprire da un client precedente e rinominare il Mondo |
| I12 · Veridicità | Assenza, zero, parzialità ed errore hanno rappresentazioni distinte | Analisi con una fonte indisponibile e una a zero |

## 4. Stato e versioni indipendenti

Separare lo stato della composizione pubblicata, lo stato della modifica in corso, la disponibilità delle fonti e lo stato di eventuali effetti temporali. Un Mondo può essere leggibile, avere una bozza in conflitto, una fonte revocata e una pianificazione in attesa. Una sola enumerazione di stato perderebbe informazioni.

| Dimensione | Esempi | Proprietario |
|---|---|---|
| Esistenza | In creazione locale, pubblicato, rimosso. Archivio eventuale | M-H01 per la parte persistita |
| Modifica | Pulita, modificata, in invio, conflitto, esito incerto | M-H02 con ricevuta M-H01 |
| Disponibilità | Caricamento, disponibile, vuoto, parziale, superato, errore, indisponibile | Proiezione interessata |
| Effetto remoto | Da confermare, in attesa, parziale, completato, da riconciliare | Titolare dell'operazione |
| Autorizzazione | Ammessa per lo scopo verificato, negata, da rivalidare | Controllo applicativo del titolare |

Una revisione del Mondo protegge la composizione. Una rettifica del peso cambia la versione della misura. Una modifica del formato cambia la versione dello schema. Un cambiamento delle autorizzazioni rende necessaria una nuova verifica. Il confronto numerico di versioni appartenenti a titolari diversi non è significativo.

## 5. Alternative considerate

| Alternativa | Vantaggio reale | Motivo della scelta proposta |
|---|---|---|
| Salvare tutto il Mondo in un unico documento libero | Prima serializzazione rapida | Identità, relazioni, rimozioni e scritture concorrenti richiedono vincoli espliciti. Usare configurazioni tipizzate solo per le proprietà variabili |
| Costruire subito un motore generale di plugin | Permette estensioni indipendenti | Il catalogo è finito. Un registro di tipi ammessi è più verificabile e soddisfa il confine della piattaforma |
| Una struttura diversa per ogni ambito, per esempio Dieta o Corsa | Flusso molto specifico | Separare composizione riutilizzabile e regole di dominio conserva la possibilità di personalizzare senza moltiplicare le pagine speciali |
| Separare ogni motore in un servizio autonomo | Isolamento operativo | Aggiungere comunicazione distribuita prima di aver definito i titolari complica la riconciliazione. Iniziare con moduli e transazioni locali |
| Preparare ogni tabella prima di V01 | Anticipa alcune dipendenze | Materializzare solo gli oggetti utilizzati dal primo gesto. Verificare in anticipo gli invarianti con casi futuri |
