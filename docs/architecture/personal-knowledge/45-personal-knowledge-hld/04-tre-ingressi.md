# 45.4 · Architettura di acquisizione dai tre ingressi

[Spiegazione di prodotto](00-come-funziona.md) · [Famiglie F01–F10](01-dominio.md) · [Ricerca comparata](05-confronto.md) · [LLD](../46-personal-knowledge-lld/04-acquisizione.md)

**Direzione indicata dal proprietario, 23 dicembre 2026.** La conoscenza della persona si arricchisce dai dati inseriti negli strumenti dei Mondi, dalle conversazioni e dalle attività, dagli eventi e dalle registrazioni della Timeline. I Mondi sono futuri produttori. Questo disegno non assegna loro alcun accesso generale al profilo. Le forme di acquisizione sotto sono proposte da qualificare.

## 1. La distinzione che evita di duplicare i dati

Un ingresso è il posto dal quale arriva un segnale. Il proprietario semantico è il componente che può attestare e correggere quel dato. L’origine è l’episodio o la scelta dai quali discendono le sue rappresentazioni. Un inserimento nell’Inspector relativo a una riga di una Scheda può essere ricevuto dall’interfaccia della Timeline e scritto dallo strumento. Una distanza nativa può invece essere corretta dall’interfaccia del Mondo e scritta da Temporal. Non si può scegliere il proprietario dal nome della schermata.

La superficie personale è una via di gestione diretta verso gli stessi proprietari. Un’informazione inserita lì può essere autonoma. Non serve simulare una chat o un Mondo per crearla. I tre ingressi non esauriscono le identità native già presenti in Account.

```mermaid
flowchart TD
    M[Strumenti dei Mondi] --> S[Comando tipizzato]
    T[Timeline] --> S
    C[Chat] --> P[Interpretazione ammessa]
    P --> V{Scopo e autorità}
    V -->|Solo turno| E[Uso transitorio]
    V -->|Decisione valida| S
    S --> O[Proprietario del dato]
    O --> R[Versione e origine]
    R --> A[Controllo per uso]
    A --> F[Prova ammissibile]
    A --> X[Esclusione o incertezza]
    F --> D[Vista per domanda]
    F --> H[Ipotesi revocabile]
    H --> U[Revisione personale]
```

La sequenza si applica al contributo personale. La registrazione nativa può avere una propria finalità indipendente. La valutazione della sua ammissibilità per ulteriori scopi viene ripetuta a ogni uso. Una correzione manuale valida torna al proprietario attraverso un nuovo comando identificato, senza ripubblicare la vista come fonte.

## 2. Cosa recuperiamo dalla progettazione storica

| Decisione storica | Effetto sul nuovo disegno |
|---|---|
| [Identità e riferimenti](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/identity-reference-v1.md) | L’identità della riga, la versione vista, la fonte e l’oggetto descritto risolvono domande diverse. Rinominare un libro non ne crea uno nuovo |
| [Intenzione ed esecuzione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/intention-execution-v1.md#L457) | Modello di scheda, contenuto assegnato ed esecuzione osservata rimangono separati. Cambiare il modello di domani non aggiorna ieri |
| [Sessione e collocazione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/session.md#L180-L254) e [Actual](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/actual.md) | Un impegno può avere più sessioni. Un evento previsto non attesta presenza. Non creare sessioni sintetiche per ogni elemento di una lista |
| [Osservazioni](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/observation.md#L910-L969) e [Outcome](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/outcome.md#L727-L747) | Soggetto, osservatore e autore possono divergere. Una misura può essere utile senza costituire un risultato o la conclusione di un obiettivo |
| [Quantità](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/quantity.md#L199-L221) e [Valori monetari](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/quantity-part-2.md#L47-L78) | Compatibilità di unità necessaria ma insufficiente. Tempo attivo e tempo occupato restano separati. Valute diverse richiedono cambio, data e fonte |
| [Modello E](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/resources-values-capacity-v1.md#L73-L177) e [Decisioni successive](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/resources-values-capacity-v1-part-2.md#L9-L96) | Risorsa è un ruolo di un oggetto identificabile. Accesso, assegnazione, disponibilità e consumo sono distinti. Una prenotazione non consuma il bene |
| [Modello D](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1.md#L36-L89) e [Incertezza e recupero](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1-part-2.md#L129-L147) | Rileggere la versione pertinente. Separare cronologia, conoscenza accettata, validità, finalità e visibilità. La vista non è un archivio universale |

**Precisazione a 46.2, F09.** La parola «Risorsa» nello schema logico identifica il ruolo o il collegamento verso il bene. Riutilizzare l’identità nativa quando già disponibile. Per un bene censito solo in una Raccolta, il proprietario dell’identità è la Raccolta. Prima di introdurre un nuovo aggregato verificare che serva davvero un ciclo di vita autonomo oltre la fonte.

## 3. Mondo come ingresso strutturato

Riferimento di prodotto — *Dante · Mondi · Studio 02.5, 23 dicembre 2026*, §§1–7, catalogo proposto di nove strumenti. Di seguito si definisce il contratto di ingresso anche in assenza del codice dei Mondi. Il progetto non dipende dalla conferma di quei nove strumenti come catalogo definitivo.

| Strumento futuro | Unità effettiva di registrazione | Quando arricchisce la conoscenza | Errore da escludere |
|---|---|---|---|
| Registro | Un episodio con identità propria e data, anche ripetuto nello stesso giorno | Evento dichiarato o nota tipizzata. Identificare prima chi o cosa riguarda | Due semine identiche non sono necessariamente duplicate. La crescita di una pianta non è una misura della persona |
| Misura | Campione con quantità, unità, soggetto, momento e modalità | Serie puntuale, incremento o contatore definito. Se esiste già il risultato nativo, collegarlo | Sommare posizioni, duplicare il risultato o prolungare una misura puntuale |
| Raccolta | Elemento, appartenenza e stato con transizioni distinte | Un libro terminato può sostenere un risultato. Un bene con ruolo dichiarato può sostenere disponibilità | Attribuire desiderio, possesso, completamento o interesse stabile alla sola presenza in lista |
| Checklist | Riga del modello e spunta della singola esecuzione | Evidenza della voce spuntata in quell’occasione. Eventuale risultato se il criterio lo prevede | Trasferire spunte alla settimana successiva o interpretare una spunta come tempo svolto |
| Scheda | Versione del modello, assegnazione, esecuzione e riga ripetibile | Serie svolte, carichi, risposta o valutazione esplicitamente registrati | Confondere 3×10 prescritto con 3×10 eseguito. Ricostruire risultati dal modello aggiornato |
| Movimenti | Operazione avvenuta con verso, quantità, risorsa e controparte quando necessaria | Consumo o variazione confermata. Distinguere movimento da rettifica inventariale | Inventare un consumo dalla differenza fra due conteggi o sommare entrambi i lati di un trasferimento |
| Programma | Versione del piano e voce assegnata alla data | Contesto dell’intenzione e collegamento all’esecuzione. Il dato effettivo viene dal proprietario del risultato | Trattare una ricorrenza come abitudine osservata, o l’orario imposto come scelta libera |
| Percorso | Tappa, criterio, eventuale prova e stato della progressione | Traguardo raggiunto secondo quel criterio, possibilmente senza evento | Dedurre l’abilità dal nome della tappa o annullarla al cambio di calendario |
| Obiettivo | Versione del criterio e base di valutazione | Confronto tra soglia e rilevazione individuata, con periodo e copertura | Creare una seconda misura dal verdetto o usare il target come risultato |

### Campi configurabili senza tassonomia infinita

Classificare il **campo e l’uso richiesto**, non il nome del Mondo. Una riga di una stessa Scheda può contenere nome dell’esercizio, carico previsto, carico eseguito, numero di serie, sensazione soggettiva e una nota. Ogni colonna ha un ruolo diverso. Il nome «Peso» potrebbe descrivere corpo, zaino, bilanciere o raccolto.

1. Un template può precompilare tipo, unità, soggetto, modalità e destinazione d’uso visibile. La persona può rivedere la configurazione senza AI.
2. Una colonna personalizzata mantiene identità e versione indipendenti dall’etichetta. Un alias grafico lascia invariata la semantica. Un cambio da quantità cumulata a incremento apre una nuova definizione con decorrenza.
3. Per i campi liberi consentire l’uso originario anche in assenza di una corrispondenza personale. Per nuovi riusi proporre esempi con il secondo inserimento e mostrare cosa cambierebbe. Niente interpretazione fondata sul titolo soltanto.
4. Distinguere soggetto persona, attività, bene, ambiente, altra persona e ignoto. Un dato su un oggetto può entrare in una relazione esplicita con la persona. Evitare di attribuire automaticamente al proprietario dell’account il ruolo di soggetto.
5. Una formula o un grafico deriva dai dati sorgente. Se mancano dipendenze identificabili o il risultato combina categorie protette, limitarlo al perimetro qualificato. Una formula non diventa una prova indipendente.
6. Duplicare un template genera struttura nuova senza fatti. Duplicare un elemento con contenuto conserva l’origine dei valori copiati finché non nasce un nuovo episodio esplicito. Collegare un elemento conserva identità. Rimuovere una vista non ritira la registrazione.

## 4. Chat come ingresso linguistico

Separare il testo nelle proposizioni che condividono soggetto e dipendenze. Classificare per ciascuna ruolo, negazione, fonte, tempo, precisione, grado di impegno, scopo e legame con entità native. Una proposta di modello non può scegliere da sola un identificativo sconosciuto o autorizzare il proprio salvataggio. Validazione lessicale e semantica sono distinte.

| Frase | Trattamento atteso |
|---|---|
| «Ho fatto i 35 minuti che vedi segnati» | Cercare solo nel perimetro ammesso. Se la sessione è univoca legare il racconto, zero nuovi minuti |
| «Ho fatto altri 35 minuti per conto mio» | Possibile nuovo episodio. Distinguere dichiarazione da comando di registrazione e risolvere eventuale sovrapposizione |
| «Sul foglio c’è scritto “ho corso 5 km”» | Testo riferito, nessuna attribuzione personale |
| «Ho letto 80 pagine, anzi sono a pagina 80» | La seconda clausola corregge anche il significato. Nessun incremento di 80 |
| «Non segnare la spesa, ricordami solo di riportare il libro» | Rispettare il divieto. Trattare l’eventuale incarico con autorizzazione e ricevuta proprie |
| «Preferisco la mattina, ma questa settimana solo dopo pranzo» | Separare ambito e natura di «solo». Chiarire se cambia la fattibilità e il significato non è risolto |
| Un testo generato propone una qualità della persona | Zero sostegno autonomo. Una scelta esplicita successiva può adottare una regola ammessa |

## 5. Timeline come ingresso operativo

Il tempo personale è la durata coperta almeno una volta dai segmenti attivi. Una sessione compresa in un’altra conserva la propria identità. Il conteggio delle sessioni e la somma delle durate attribuite alle singole attività rispondono a domande diverse. Per l’evento distinguere l’invito, il suo svolgimento e la presenza della persona. [Misure e prove](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove).

Una definizione di attività descrive ciò che si potrebbe fare. La pianificazione ne colloca un’istanza. Una sessione registra esecuzione e pause. Una rilevazione misura qualcosa. Un criterio valuta la rilevazione. La presenza di un evento non dimostra partecipazione. La cancellazione di un appuntamento non autorizza a inventare un esito negativo.

- Distinguere aperta, da verificare, non svolta, conclusa con valore zero e registrazione assente. Solo il proprietario può attestare uno zero effettivo.
- Per un obiettivo di durata distinguere tempo attivo, occupazione, pausa e continuità. Una sottosessione già inclusa nel totale principale può restare utile per descrivere la composizione. Non sommarla di nuovo al totale personale.
- Una singola eccezione a una serie non modifica le altre istanze. Il cambio di modello o di frequenza non riscrive risultati storici. Controllare anche attività spostate fuori dalla finestra e rettifiche senza cambio d’orario.
- Durante la compilazione progressiva di una ricorrenza, una pagina mancante o un orizzonte non materializzato non dimostrano assenza. Propagare il limite di copertura.
- Per un evento raccogliere distintamente partecipazione attesa, eventuale presenza attestata e risultato. Se manca un lettore qualificato della presenza, rispondere solo sulla programmazione.

## 6. Quali dati diventano personali

| Famiglia | Ingresso utile | Inferenza vietata o soglia di arresto |
|---|---|---|
| F01 Caratteristiche | Correzione del profilo dal proprietario. La chat può chiedere un aggiornamento | Un valore misurato su un oggetto non aggiorna il profilo |
| F02 Pratica | Sessione conclusa, prova svolta, totale riferito | Non sommare due conteggi parzialmente sovrapposti senza base |
| F03 Competenze | Risultato, autovalutazione e tappa qualificata | Un traguardo o una percentuale non stabiliscono un livello generale |
| F04 Interessi | Dichiarazione e scelta esplicita, possibile ipotesi separata | Creare una lista per lavoro o per un regalo non dimostra passione |
| F05 Preferenze | Decisione personale, ipotesi da alternative equivalenti | Un programma imposto non produce voti |
| F06 Abitudini | Orari dichiarati, episodi con contesto e copertura | Una serie automatica non costituisce abitudine |
| F07 Vincoli | Divieto personale o regola nativa per l’oggetto | Un ostacolo isolato non diventa divieto permanente |
| F08 Misure | Campo tipizzato con soggetto ed eventuale percorso protetto | Un campo ordinario non abilita automaticamente dati sensibili |
| F09 Risorse | Relazione esplicita, prestito o movimento identificato | Una lista o una prenotazione non prova possesso o consumo |
| F10 Disponibilità | Lettura aggiornata di calendario e vincoli | Vuoto non qualificato non equivale a disponibilità |

## 7. Scelta architetturale

[Confini condivisi](11-confini.md) · [Dalla fonte al risultato K43–48](../46-personal-knowledge-lld/15-scambi.md)

Conservare il valore dove viene corretto. Per ogni famiglia abilitata definire un lettore tipizzato, applicare i controlli comuni al momento dell’uso e ricostruire le viste su richiesta. Aggiungere proiezioni persistenti solo dove servono ricalcolo, costo o gestione autonoma. Un’attività senza chat deve funzionare, una lista senza calendario deve funzionare e una frase senza strumenti deve restare comprensibile.

Rinunciando a una copia indiscriminata serve gestire esplicitamente l’indisponibilità. Se un proprietario non risponde, una domanda descrittiva può indicare il sottoinsieme coperto. Una decisione che richiede quel dato deve attendere o restare neutra. L’assenza di fonti leggibili non cancella la storia.
