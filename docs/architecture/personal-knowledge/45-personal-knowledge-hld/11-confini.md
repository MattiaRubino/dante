# 45.11 · Tre ingressi, regole comuni, letture mirate

[Indice](../README.md) · [Ingresso per fonte](04-tre-ingressi.md) · [Specifiche](../46-personal-knowledge-lld/15-scambi.md) · [Riesame sul candidato](../47-personal-knowledge-integration/07-revisione.md)

## Decisione di architettura

Collocare nel monolite un confine applicativo di conoscenza personale indipendente dalla disponibilità della chat. Riutilizzare i moduli esistenti quando rispettano questo confine. L’indipendenza riguarda chi decide il significato e chi può correggerlo. Non richiede un nuovo database, una chiamata di rete per contributo o una copia di ogni dato. Il dominio originario resta responsabile dell’oggetto nativo e delle sue regole operative.

```mermaid
flowchart TD
    C["Chat · intenzione e testo"] --> A["Adattatore del turno"]
    T["Temporal · stato verificato"] --> B["Adattatore temporale"]
    M["Mondi · strumenti futuri"] --> D["Adattatore dello strumento"]
    A --> E["Classificazione personale per scopo"]
    B --> E
    D --> E
    A -->|Comando richiesto| N["Proprietario nativo"]
    N -->|Ricevuta o nuova versione| B
    E --> F{"Uso consentito e sostenuto?"}
    F -->|Solo locale| G["Nessuna nuova memoria"]
    F -->|Ambiguo| H["Astensione o chiarimento mirato"]
    F -->|Ammesso| I["Riferimento, regola o calcolo"]
    I --> J["Vista autorizzata per domanda"]
    J --> K["Profilo o pianificatore"]
    J --> L["Composizione della risposta AI"]
```

Nello schema il comando illustrato è temporale. Ogni altro comando segue il proprio produttore. La ricevuta del comando attesta l’effetto entro il suo perimetro. La creazione di un appuntamento prova la programmazione. L’esecuzione richiede una registrazione distinta. Il risultato di una valutazione richiede un criterio. Lo stesso atto può alimentare più letture senza diventare più prove indipendenti.

## Classificare non significa autorizzare

| Passaggio | Decisione e proprietario | Esito se manca la base |
|---|---|---|
| Comprensione locale | Chat riconosce atti, negazioni, citazioni e riferimenti. Lo strumento conosce campo e versione. Temporal interpreta lo stato della registrazione | Conservare il significato nativo lecito. Chiarire solo quando necessario |
| Classificazione comune | Conoscenza personale confronta soggetto, relazione, stadio, tempo, qualità e famiglia ammessa. Una voce può restare fuori dal profilo | Nessuna categoria approssimata per poter scrivere |
| Ammissione | Il dominio personale decide scopo, destinatario, dipendenze, durata e controlli. Il produttore può imporre limiti ulteriori | L’operazione nativa indipendente resta disponibile se consentita |
| Uso | Il lettore ricalcola l’applicabilità e restituisce valori e lacune. Il consumatore decide la presentazione nei limiti del risultato | Risposta limitata oppure sospensione dell’azione dipendente |

«Ho studiato 45 minuti» può essere una dichiarazione su un episodio, una rettifica o una risposta a una conferma. «Registra 45 minuti» è un comando che richiede un bersaglio e un esito del proprietario. «Di solito preferisco 45 minuti» riguarda una preferenza. La sola presenza del numero e dell’argomento non decide la famiglia. Una metrica esplicitamente configurata come durata di studio può fornire gli stessi attributi senza estrazione linguistica. Le due fonti conservano la propria qualità probatoria.

## Scegliere il percorso più corto che possa rispondere

| Domanda | Percorso | Cosa evitare |
|---|---|---|
| «Che cosa ho domani?» | Finestra Temporal della persona e del fuso richiesti | Caricare il profilo completo o transitare obbligatoriamente per conoscenza personale |
| «Quanto ho registrato per questa serie?» | Identità di serie verificata, lettore Temporal per insieme e intervallo | Cercare nel testo di tutte le conversazioni o stimare dal tempo pianificato |
| «Che fascia preferisco per questa attività?» | Lettore personale con attività, dimensione e data | Rieseguire un’analisi statistica se esiste una regola esplicita applicabile |
| «Come procede il mio inglese?» | Risolvere l’ambito. Coordinare pratica, obiettivi e, se prevista, valutazione. Esporre copertura per dimensione | Tradurre ore di pratica in una certificazione o confondere serie e argomento |
| «Perché mi hai suggerito la sera?» | Traccia d’uso consultabile e basi ancora ammesse | Ricostruire oggi una motivazione non documentata allora |

Una nuova chat può ottenere dati del dominio autorizzato anche senza recuperare la chat di origine. «Quella» da sola, senza riferimento leggibile né selezione corrente, non autorizza a indovinare una serie o a riaprire altre conversazioni. L’isolamento delle sintesi rimane indipendente dalle informazioni personali ammesse. Un Mondo acquisisce permessi di ingresso secondo la sua configurazione. Il suo eventuale diritto di interrogare il profilo richiede una decisione distinta.

## Confine fra aggregazione, apprendimento e azione

Temporal determina occorrenze, esecuzione, pause e risultati. Conoscenza personale identifica relazioni ammesse fra fonti, indipendenza, comparabilità, finestre, copertura e possibilità di usare una deduzione. H11 governa i metodi AI e la loro qualificazione per il consumatore, H12–13 la scelta e la fattibilità del piano, H14 l’opportunità di un contatto. Una modifica a un’ipotesi non muta una serie, non registra sessioni e non genera da sola un avviso.

Preferire lettori interni sui dati canonici. Rivalutare una proiezione persistente solo se una misura su volumi realistici dimostra il collo di bottiglia e si può garantire ritiro, ricostruzione e confronto con il lettore nativo. Evitare di imporre lo stesso archivio a dati con proprietà, scadenze e procedure di correzione diverse.
