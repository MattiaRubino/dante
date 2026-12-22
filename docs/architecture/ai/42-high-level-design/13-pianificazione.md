# H13 · Pianificazione e ripianificazione

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r08) · [Contratti](../43-low-level-design/13-piani.md) · [Fonti e codice](10-14-evidenze.md#h13) · [Scenari](../43-low-level-design/10-14-accettazione.md#ac13) · [Revisione](../43-low-level-design/10-14-revisione.md)

**22 dicembre 2026 · Architettura.** Il pianificatore può esplorare orari, distribuzione, metodo e strategia dell'intero programma secondo la scelta 2.4. Entro questi livelli si distinguono facoltà di simulare, facoltà di proporre e facoltà di applicare. Il caso del corso consente solo le prime due sul calendario.

## Architettura del pianificatore

Il [contratto temporale condiviso](../43-low-level-design/raccordi.md#tempo) riguarda letture, proposte e controllo prima dell’effetto. Le capacità che dipendono da fusi, serie e finestre concorrenti sono limitate al profilo realmente supportato da ciascun ingresso. Vedere i [limiti verificati sul candidato](convergenza-fonti.md#dante).

```mermaid
flowchart TD
    A["Obiettivo, metodo e lavoro residuo"] --> B["Compilazione con vincoli e revisioni"]
    B --> C{"Scelte accoppiate?"}
    C -->|No| D["Finestre e assegnazioni"]
    C -->|Sì| E["Riparazione o ricerca congiunta"]
    D --> F["Verificatore indipendente"]
    E --> F
    F -->|Confine troppo stretto| G["Riapri le dipendenze"]
    G --> B
    F -->|Piano ricontrollato| H["Confronto H12 e vista H07"]
    F -->|Limite decisivo| I["Esito circoscritto o ignoto"]
```

Il compilatore legge il contratto di H12. Ogni vincolo deve avere origine, revisione, forza ed equivalente nel motore scelto oppure una verifica esterna dichiarata. Un motore che ignora un vincolo non supportato non può produrre una proposta senza nuova verifica. Il verificatore riceve input di dominio e risultato ricostruito. Deve poter individuare anche un errore nella traduzione verso il solver. Per questo evita di riutilizzare come unica verifica lo stesso modello compilato.

## Quattro gradi di libertà

| Livello | Esempio | Identità e conseguenza |
|---|---|---|
| A · Collocazione | Anticipare la stessa lezione di 20 minuti. | Proposta sulla stessa istanza se il dominio lo ammette. Controllare eventuali messaggi, spostamenti di terzi e vincoli di sessione. |
| B · Distribuzione | Passare da due a tre sedute valide con lo stesso lavoro attivo. | Nuove corrispondenze tra attività, lavoro residuo e occorrenze. Conservare completamenti già maturati. |
| C · Metodo | Sostituire una pratica assistita con lavoro autonomo o cambiare prerequisiti. | Richiede equivalenza documentata o variante dichiarata e nuova scelta. Non inventare credito formativo. |
| D · Strategia | Ridistribuire moduli per otto settimane, spostare un traguardo o cambiare percorso. | Nuova revisione di programma o di obiettivo con dipendenze e conseguenze esposte. |

«Prova anche una strategia diversa» permette una simulazione. «Sposta solo questa» limita il bersaglio dell'effetto. «Solo se indispensabile» aggiunge un obbligo di prova. Il modello non deduce da queste frasi un permesso generale a riscrivere il calendario.

## Più motori con un contratto comune

| Strumento | Condizione utile | Limite e percorso di uscita |
|---|---|---|
| Algebra di intervalli | Un blocco, finestre note, occupazioni e margini determinabili. | Se la posizione cambia anche risorse o altre scelte, riaprire il problema. |
| Assegnazione o flusso a costo minimo | Scelte discrete con capacità, compatibilità e costi additivi rappresentabili senza perdere continuità. | Se il compito deve rimanere contiguo, una soluzione di flusso frazionata può valere solo come limite teorico. |
| Riparazione locale | Piano già buono e modifica isolata. | Risorsa condivisa o dipendenza al confine impone espansione. Un fallimento locale non prova impossibilità globale. |
| OR-Tools CP-SAT | Scelte combinate, intervalli opzionali, precedenze, cardinalità, riposi e obiettivi gerarchici. | Costi di compilazione e ricerca. Rappresentare direttamente durate e finestre quando possibile. Esiti e limiti espliciti. |
| Timefold o ricerca euristica alternativa | Pianificazione continua su scala dove la prima soluzione valida e la stabilità contano più della prova di ottimo. | Valutare solo se il problema resta dopo aver corretto modellazione e perimetro. Nuovo runtime e nuove garanzie operative da sostenere. |

**Scelta iniziale.** Riutilizzare l’aritmetica di intervalli e la famiglia CP-SAT già presente nel repository. Separare il processo di calcolo dal percorso interattivo quando l'occupazione di CPU lo richiede. Il monolite può assegnare il problema a un worker limitato sul server. L’elaborazione con budget breve non diventa automaticamente un incarico persistente. Se occorre promettere un risultato successivo, l'ammissione passa da H05 e H16. Nessun requisito di lasciare acceso il PC personale.

## Come ripianificare senza destabilizzare la giornata

Per una variazione individuare occorrenza e risorsa toccate. Congelare ciò che è passato, attivo, protetto o fuori mandato. Esplorare innanzitutto sostituzioni di orario compatibili. Se non bastano, riaprire durata, cardinalità, giorni e strategie solo nelle classi ammesse. Il costo di modifica include numero di oggetti toccati, ampiezza dello spostamento, anticipo disponibile e conseguenze collaterali. Un orario comunicato e protetto resta fuori da questo scambio.

Esempio. Se la prima finestra del [programma](12-decisioni.md) sparisce, il piano A perde 60 minuti. Tenere il venerdì da 60 e aggiungere 30 + 30 nel fine settimana salva il lavoro. Ridistribuire 50 + 40 + 30 riduce il massimo giornaliero. Si può preferire il primo se il venerdì era già confermato e invariabile. Se il venerdì è fisso a 60, il secondo è inammissibile. Questa scelta dipende dalla natura del vincolo, non dalla bravura del generatore.

## Dai prossimi giorni al programma completo

- **Eseguito e protetto.** Conservare registrazioni, preparazioni già pagate, attività interrotte, comunicazioni e vincoli di ripresa. Oggetti protetti anche lontani nel futuro possono limitare le scelte odierne.
- **Dettaglio pubblicabile.** Verificare puntualmente solo il tratto sul quale si può assumere un impegno. La persona distingue proposte e istanze già operative.
- **Dettaglio di ricerca.** Guardare oltre la data di pubblicazione fino ai primi colli di bottiglia. Una scelta di oggi può consumare l’unica risorsa richiesta la settimana successiva.
- **Orizzonte aggregato.** Per periodi lontani mantenere lavoro residuo per modulo, finestre con capacità utile, scadenze intermedie, prerequisiti e risorse rare. Un totale sufficiente di ore è una condizione necessaria debole. Quando la scelta dipende dai blocchi, riaprire il dettaglio.
- **Avanzamento.** Confrontare consuntivo e piano, trasferire solo il lavoro ancora valido, ricalcolare i segmenti dipendenti, preservare identità e motivi delle revisioni. Evitare di sommare il debito di una vecchia edizione al lavoro sostitutivo della nuova.

## Che cosa sopravvive al cambio di solver

L’obiettivo, il metodo, i contributi e le istanze adottate sono del dominio. La proposta ha versione, base, validità, differenze e facoltà di modifica. Un solver può cambiare senza migrare il calendario se tali elementi sono conservati. Sono invece da riqualificare copertura degli operatori, interpretazione delle tolleranze, stabilità e prestazioni. Non rendere durevoli i numeri interni delle variabili del solver come identità delle attività.
