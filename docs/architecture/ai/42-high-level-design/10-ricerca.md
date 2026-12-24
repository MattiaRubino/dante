# H10 · Ricerca, prove e copertura

**Instradamento.** Per una domanda interamente temporale il coordinatore può leggere direttamente Temporal. Per collegare pratica, competenza e altre fonti personali richiede una [vista per scopo K46–48](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k46). H10 verifica che le prove coprano la domanda, evitando una seconda aggregazione dei risultati già risolti. La ricerca di candidati non certifica la completezza di un insieme.

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r06) · [Contratti](../43-low-level-design/10-prove.md) · [Fonti e codice](10-14-evidenze.md#h10) · [Scenari](../43-low-level-design/10-14-accettazione.md#ac10) · [Revisione](../43-low-level-design/10-14-revisione.md)

**22 dicembre 2026 · Architettura.** La decisione strutturale resta quella del [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata). Dante possiede i dati operativi e può ricostruire gli indici. Qui si specifica come riconoscere una risposta fondata anche quando la ricerca ha restituito risultati plausibili ma incompleti.

<a id="caso"></a>

## Una richiesta che attraversa cinque capitoli

«Riprendi il programma di inglese di cui parlavamo. Riesco a fare le due ore di esercizi questa settimana senza spostare niente? Preferirei non perdere un'altra serata. Se cambia qualcosa fammi vedere le alternative nel pannello, una volta sola entro venerdì alle 14. Non modificare l’agenda».

Il caso è sintetico. La persona ha identificato la settimana dell’11 gennaio 2027, Europe/Rome. Il perimetro di disponibilità dichiarato è l’agenda Dante. Per l’avviso bisognerà precisare quale cambiamento conta. La risposta immediata può procedere indipendentemente. Il programma dice «due ore», una nota dell’edizione corrente esclude la preparazione. Un messaggio precedente ammetteva blocchi da venti minuti. L’edizione adottata consente 30–60 minuti di esercizio, al massimo una seduta al giorno, con 10 minuti aggiuntivi di preparazione per seduta. Questa divergenza decide se il tempo basta.

| Domanda interna | Fonte appropriata | Cosa può dire Dante |
|---|---|---|
| A quale corso si riferisce? | Ramo di conversazione e scelta effettiva, poi riferimento del programma. | Se ci sono due corsi ancora plausibili, chiedere quale. La parola inglese da sola è insufficiente. |
| Quale metodo governa la settimana? | Versione adottata e decorrenza, rettifiche, eventuale eccezione personale valida. | Distinguere il piano adottato dalla versione più recente disponibile sul sito. |
| Quanto resta? | Contributi distinti verificati dal dominio e criterio della settimana. | 120 minuti residui solo se il lavoro già svolto è noto o se la richiesta riguarda 120 minuti aggiuntivi. |
| Quali finestre sono valide? | Disponibilità dell’agenda nel perimetro richiesto e chiusura del dominio rispetto a vincoli e ricorrenze. | Uno spazio è candidato finché durata, risorse e metodo non sono verificati. |
| Cosa significa «un'altra serata»? | Preferenza di questo turno. Eventuale definizione personale ammessa di sera. | Confrontare fasce definite o esplicitare la convenzione. Evitare di dedurre una regola permanente. |
| Che cosa merita l’avviso? | Condizione osservabile concordata, piano di riferimento e ricevuta autonoma. | Il ritrovamento di una vecchia richiesta di avviso non crea un mandato. |

Il risultato utile di H10 è un insieme di prove separabili. [H11](11-apprendimento.md) qualifica le stime. [H12](12-decisioni.md) decide quali differenze contano. [H13](13-pianificazione.md) cerca e verifica le alternative. [H14](14-proattivita.md) può chiedere una nuova lettura. Se l'utente si ferma dopo «riprendi», i quattro passaggi successivi non partono automaticamente.

## Distribuzione delle responsabilità

Il monolite ospita un coordinatore di lettura. Riceve i bisogni circoscritti di [H08](../43-low-level-design/08-contratti.md#c08-02). Il dominio sceglie la semantica dei propri dati. Search trova candidati, il lettore autorizzato conferma revisione e visibilità, H09 applica le condizioni di riuso. Il coordinatore ritorna al compositore con prove e lacune. Un adattatore comune può esprimere limiti omogenei senza imporre un unico formato interno a chat, calendario e obiettivi.

```mermaid
flowchart TD
    A["Bisogno e prova richiesta"] --> B{"Identità certa?"}
    B -->|Sì| C["Leggi la revisione"]
    B -->|No| D{"Insieme chiuso?"}
    D -->|Sì| E["Interroga il dominio"]
    D -->|No| F["Cerca candidati ammessi"]
    F --> C
    E --> G["Verifica copertura e conflitti"]
    C --> G
    G -->|Lacuna risolvibile| H["Acquisizione mirata"]
    H --> G
    G -->|Esito circoscritto| I["Prove e limiti a H08"]
```

Il ritorno da H08 a H10 deve specificare la lacuna da colmare. Un tentativo identico su una fonte immutata esaurita non è progresso. Il modello può proporre una ricerca linguistica. Le decisioni sul perimetro, sull’esaurimento e sulla validità restano riproducibili dal servizio.

## Cosa determina la garanzia

Per dimostrare «esiste» può bastare un testimone valido con tutti i vincoli che lo riguardano chiusi. Per «non esiste» occorre chiudere ogni fonte e grado di libertà rilevante oppure avere una prova equivalente del proprietario. Per «è l’ultimo» servono ordinamento autorevole, gestione dei pari e prova che nulla di successivo sia sfuggito. Per «qual è il migliore» oltre alla ricerca servono criteri e limiti di ottimalità. Sono quattro contratti distinti.

Una riunione certa in un intervallo esclude quella disponibilità anche con una seconda agenda mancante, se il modello di occupazione aggiunge soltanto vincoli e quella riunione non può essere annullata dall’altra fonte. Lo spazio vuoto nella prima agenda non basta invece a dichiarare libertà su entrambe. Il servizio usa questa asimmetria solo se il proprietario garantisce la direzione della dipendenza.

## Tecnologie in ordine di utilità

| Percorso | Scelta per Dante | Quando ampliare |
|---|---|---|
| R0 · Oggetti noti | Chiavi e revisioni dei servizi proprietari. Attraversamento esplicito di sostituzioni e note obbligatorie. | In assenza di identità ripartire dalla risoluzione. Un oggetto ritirato non autorizza una ricerca sostitutiva. |
| R1 · Dati e testo | Query tipizzate, aggregazioni del dominio, B-tree per uguaglianza e intervalli adatti, PostgreSQL full text con GIN, nomi e codici esatti separati, pg_trgm mirato ai refusi. | Se indicizzazione e lingua sono corrette ma sfuggono parafrasi necessarie, valutare R2. |
| R2 · Somiglianza | Candidato pgvector con distanza esatta su insieme autorizzato, fusione per rango e verifica dei gruppi di prove. | Ricerca approssimata solo quando costo o tempi lo esigono. Misurare perdita dopo i filtri. |
| R3 · Arricchimento | Titolo, percorso e vicinato pertinente. Eventuale contesto derivato separato dall’originale. | Riordinatore se la prova entra nei candidati e si perde dopo. Indice esterno solo con necessità dimostrata e garanzie di ritiro equivalenti. |

Un dizionario italiano può ridurre forme flesse ma anche perdere negazioni o codici. La ricerca suggerisce dove guardare. Per «non il B2-17» il servizio mantiene l’esclusione fuori dal punteggio. Il costo di cambiare embedding include la ricostruzione delle proiezioni interessate, il doppio spazio transitorio, il ritiro nelle due generazioni e la nuova qualificazione sulle lingue supportate. Il dominio conserva gli stessi identificatori.

## Documenti e ricerca esterna

Manteniamo il [perimetro concordato](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#perimetro-file). Il riferimento a una fonte versionata serve già ora. Se l’inbox fornirà acquisizione, cancellazione e controlli riutilizzabili, il primo incremento ragionevole sarà il testo semplice per una richiesta. PDF nativo successivo solo con copertura per pagina e limiti dichiarabili. Scansioni, tabelle complesse e biblioteca persistente restano opzioni separate. Il caso del corso funziona anche con un programma strutturato già disponibile.

Una ricerca pubblica per opportunità usa solo criteri trasferibili alla fonte autorizzata. Se possibile scaricare il catalogo per luogo e periodo generici, poi incrociare disponibilità e preferenze sul server Dante. Separare orario pubblicato, posti effettivamente disponibili e possibilità di iscriversi. Riportare data e provenienza. Un catalogo parziale può dare esempi, mai l’intera offerta di una città.

## Guasti che cambiano la scelta

Se l’indice resta indietro dopo una correzione, privilegiare il proprietario e ciò che si può rileggere. Se il connettore perde la continuità, sospendere le negazioni e gli effetti dipendenti. Se una prova non entra nel contesto, riusare una lettura strutturata autorizzata oppure ridurre la conclusione. Registrare a quale passaggio la prova è mancata. Cambiare ordinamento ha senso soltanto quando il problema è davvero l'ordinamento.
