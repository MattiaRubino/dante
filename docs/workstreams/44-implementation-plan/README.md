# 44 · Piano di implementazione Dante AI

**Ripresa per Codex** · [Completamento congiunto di Chat AI e conoscenza personale](chiusura-ai-conoscenza.md). Seguire le [cinque tappe](chiusura-ai-conoscenza.md#tappe) a partire dal [ciclo personale D1 e D5](chiusura-ai-conoscenza.md#d1) e mantenere il [registro](registro.md#completamento) come unica fonte di avanzamento.

**Conoscenza personale · [indice 45–47](../../architecture/personal-knowledge/README.md) · [riesame e lacune](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md).** Nel completamento integrato conservare le chiavi C09 e la [matrice AC09](../../architecture/personal-knowledge/47-personal-knowledge-integration/02-raccordo.md). Usare gli scenari PK come requisiti aggiuntivi per il percorso autorizzato. Le [righe K e PK](registro.md#registro-pk) riportano tappa, stato e residuo. [Ricalcolare le due tabelle](chiusura-ai-conoscenza.md#ricalcolo) dopo ogni incremento.

> **[Completamento integrato in corso](registro.md#completamento) · B00–B14 restano evidenze locali. Validazione finale rinviata.** [Stato e handoff](b00.md) · [Mappa di implementazione](componenti.md) · [Confronto dei 180 contratti](contratti-b00.md) · [Produttori](produttori.md) · [Roadmap esecutiva e transizione](transizione.md) · [Riscontri](riscontri-b00.md). Aggiornare questo piano temporaneo e l’handoff a ogni blocco. Le schede conservano la sequenza e le condizioni del 44 di origine. I collegamenti B00 portano ai riscontri sul candidato.

[42 · Architettura integrata](../../architecture/ai/42-high-level-design/architettura-integrata.md) · [43 · Specifiche](../../architecture/ai/43-low-level-design/README.md) · [41 · Scelte confermate](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata)

**23 dicembre 2026 · [Esito B14](registro.md#esito-b14).** [B00](b00.md) comprende il [riscontro dei due cluster locali](riscontri-b00.md#r2). Il piano definisce sequenza e prove per il passaggio a Codex. L’avvio dello sviluppo, il rilascio, l’uso di API a pagamento e la modifica di ambienti rimangono azioni separate. Non applicare il ramo orfano di ricerca al codice.

## Dove iniziare

Aprire il [registro di avanzamento](registro.md#completamento) insieme all’[handoff B00](b00.md). Il [piano operativo B01](blocchi.md#piano-b01) dettaglia la prima consegna storica. Per ricostruire il primo ciclo consultare gli esiti di [B01](registro.md#esito-b01), [B02](registro.md#esito-b02), [B03](registro.md#esito-b03), [B04](registro.md#esito-b04), [B05](registro.md#esito-b05) e [B06](registro.md#esito-b06), poi le [prove locali B07](registro.md#centro-notifiche) e la [scheda B08](blocchi.md#b08). Aggiornare gli stati nello stesso registro per tutta la durata del 44. Le righe di B00 conservano i risultati dell’audit iniziale.

1. [Compatibilità e prerequisiti](compatibilita.md). Riconciliare la versione corrente di main e il candidato con il lavoro già integrato.
2. [Inventario delle differenze](inventario.md). Individuare dipendenze da mantenere, adattare, rigenerare o lasciare separate.
3. [Schede esecutive](blocchi.md). Per ogni blocco leggere profili, specifiche, ordine, punti di intervento, file di test da esaminare e condizioni di arresto.
4. [Copertura](copertura.md). Raggiungere contratti e scenari dal capitolo e risalire al responsabile della loro verifica.
5. [Verifiche e passaggio di consegne](verifiche.md). Registrare prove, limiti, rientro e prossima operazione sicura per una nuova sessione.
6. [Cicli fra automazioni](cicli-automazioni.md). Censire i produttori già in B00, proteggere il primo incarico e verificare i passaggi fra lavori durante ciascun blocco.

<a id="sequenza-proposta"></a>

## Sequenza B00–B14 del primo ciclo

| Blocco | Dipende da | Capitoli interessati |
|---|---|---|
| [B00 · Base di consegna e differenze](blocchi.md#b00) | Nessuno | H01, H02, H03, H04 |
| [B01 · Identità, facoltà e prova minima](blocchi.md#b01) | B00 | H15, H20, H23 |
| [B02 · Contratto Home e recupero](blocchi.md#b02) | B01 | H05, H07, H08, H23 |
| [B03 · Regia e interpretazione senza effetti](blocchi.md#b03) | B01, B02 | H06, H07, H08 |
| [B04 · Gateway, costo e capacità](blocchi.md#b04) | B01, B03 | H18, H21, H22 |
| [B05 · Persistenza, esecutore e recupero](blocchi.md#b05) | B01, B02, B04 | H16, H19, H24, H26 |
| [B06 · Disponibilità e scrittori Temporal](blocchi.md#b06) | B01, B05 | H13, H19 |
| [B07 · Prima capacità completa, avviso privato](blocchi.md#b07) | B02, B03, B04, B05, B06 | H05, H14, H16, H23 |
| [B08 · Memoria personale e ritiro](blocchi.md#b08) | B02, B03, B05 | H09, H20, H24 |
| [B09 · Ricerca e contesto integrati](blocchi.md#b09) | B03, B04, B08 | H08, H10, H17 |
| [B10 · Stime e adattamento](blocchi.md#b10) | B08, B09 | H11, H12, H25 |
| [B11 · Piano e comandi di dominio](blocchi.md#b11) | B03, B05, B06, B09, B10 | H12, H13, H15, H16 |
| [B12 · Proattività e attenzione](blocchi.md#b12) | B07, B08, B10, B11 | H14, H15, H21, H23 |
| [B13 · Confine delle integrazioni](blocchi.md#b13) | B04, B05, B09, B11 | H17, H18, H20, H24 |
| [B14 · Accettazione, migrazione e passaggio di consegne](blocchi.md#b14) | B07, B08, B09, B10, B11, B12, B13 | H21, H22, H23, H24, H25, H26 |

L’ordine della tabella è una sequenza lineare valida. I prerequisiti esprimono le dipendenze minime e permettono di recuperare lavoro già verificato. Il completamento progettuale di un blocco non consente di anticipare l’attivazione di una capacità con controlli mancanti.

- **Primo risultato leggibile.** B00–B03 permettono di ricostruire il percorso, preservare la chat corrente e ottenere esiti strutturati senza nuove mutazioni. B04 qualifica l’accesso al modello, B05 garantisce la durata. Le loro capacità possono essere sviluppate con sostituti senza inviare dati a provider.
- **Primo risultato operativo completo.** B06–B07 portano dalla disponibilità all’avviso privato. Verificare anche la prosecuzione a browser chiuso. Nessun movimento è richiesto per questo percorso.
- **Personalizzazione e azioni.** B08–B12 introducono progressivamente conoscenza, recupero, stime, piani ed iniziativa. Non disattivare funzioni native sane del candidato nell’attesa. I nuovi privilegi sono limitati alle capacità effettivamente qualificate.
- **Chiusura della consegna.** B13 qualifica il confine delle integrazioni, anche con fornitori disabilitati. B14 ricompone le evidenze. Per una consegna parziale applicare in anticipo gli stessi controlli B14 sull’insieme esatto dei blocchi e relativi prerequisiti, lasciando il resto esplicitamente escluso.

## Regola di decisione

In caso di errore verificare prima se la specifica è violata, una fonte è incompleta o l’integrazione è obsoleta. Solo dopo aprire, se ricorrono le condizioni, [uno dei tre confronti](../../architecture/ai/42-high-level-design/consolidamento.md#confronti). I normali controlli su costi, persistenza, API, UI, ripristino e sicurezza sono verifiche della soluzione scelta. Le undici alternative tecnologiche non sono dipendenze d’installazione.

**Fuori dal perimetro iniziale.** Nuovi Mondi, avatar, caricamento e gestione generalizzata di allegati, infrastrutture distribuite non necessarie, listini commerciali, accesso generico a connettori e addestramento sui dati della persona. Conservare le interfacce già previste senza introdurre implementazioni speculative.

## Istruzione di avvio per Codex

> Leggi il 44 alla revisione documentale concordata. Parti dalla tappa attiva del registro e verifica il suo stato sul codice reale con AGENTS.md e lo standard di test vigente. Se non c’è un handoff affidabile inizia da B00. Usa il 42 per responsabilità e invarianti, il 43 per contratti e casi, il 45–47 per la conoscenza personale e la sua integrazione. Per ogni produttore di lavoro applica anche la scheda cicli-automazioni.md del 44 e le varianti pertinenti V31–V50. Non sostituire i comportamenti nativi con ricostruzioni dall’output del modello. Prima di ogni cambio individua il test proprietario e la regressione richiesta. A fine blocco registra ciò che hai verificato, le prove mancanti e il prossimo passaggio sicuro secondo il modello in verifiche.md. Non estendere il perimetro di prodotto per risolvere una lacuna tecnica.
