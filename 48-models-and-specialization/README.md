# 48 · Dove conviene specializzare i modelli di Dante

**Dante · Ricerca AI · 27 dicembre 2026**

Studio documentale per `docs/ai-research`. Riferimento tecnico `codex/phase-2-ai`. Nessun modello promosso, nessun accesso aggiuntivo, nessuna nuova esecuzione.

## Decisione proposta

Conservare la regia applicativa e misurare separatamente il recupero delle fonti e l'interpretazione linguistica. La prima opportunità è portare **le fonti giuste e ancora valide** alla risposta. La seconda è far produrre a un modello piccolo una proposta verificabile, compresa la scelta di astenersi. Il beneficio di addestrare pesi propri rimane da dimostrare per ciascun compito.

Il caso che cambia l'ordine del lavoro viene dal laboratorio di Dante. In un percorso con PostgreSQL sono rimaste 16 fonti attese su 18 dopo la prima ricerca e 14 dopo la selezione. Un riordinatore posto in fondo avrebbe potuto intervenire sulle due perdite della selezione, ma le due fonti già escluse da SQL erano fuori dalla sua portata. In un esperimento separato con accesso al corpus sintetico, BGE ha conservato 18/18 fonti e permesso 16/18 risposte esatte con circa l'81% di token in ingresso in meno rispetto alla storia integrale. I due percorsi hanno popolazioni di candidati diverse.

## Guida alla lettura

| Parte | Domanda | Risultato da usare |
|---|---|---|
| [48.1 · Responsabilità e prove Dante](01-dante.md) | Dove si perde qualità oggi? | Mappa di 22 compiti, confini e prove precedenti |
| [48.2 · Evidenze esterne](02-evidenze.md) | Quali problemi sono già stati risolti altrove? | Casi aziendali, evidenze trasferibili e limiti |
| [48.3 · Modelli](03-modelli.md) | Quali pesi meritano un confronto? | Inventario storico, shortlist, formati e licenze |
| [48.4 · Codice riutilizzabile](04-componenti.md) | Cosa possiamo recuperare senza riscrivere Dante? | Innesti, dipendenze, alternative e criteri di esclusione |
| [48.5 · Architetture e decisioni](05-architetture.md) | Quali combinazioni restano? | Decisioni reversibili, rischi, casi di controllo e passaggio al 49 |

## Come interpretare lo studio

- **Osservato in Dante** significa documento, configurazione o codice consultato alla revisione indicata. I numeri sono quelli delle prove storiche. Il 48 non le ha replicate.
- **Risultato esterno** significa dichiarazione del produttore o risultato dello studio collegato. Dipende da dataset, lingua, piattaforma, metrica e versione.
- **Proposta** significa ipotesi da usare per il confronto. Non modifica i contratti 42–47. Il 44 e il 47 restano guide di consegna.
- **Incognito** significa che manca una misura comparabile. Nessun valore è stato imputato da classifiche generiche, numero di parametri o velocità di una singola richiesta.

## Fonti interne e perimetro di verifica

Le sorgenti sono collegate a revisioni immutabili. Il ramo di ricerca è separato dal codice. I riferimenti descrivono una fotografia del lavoro in corso.

| Rif. | Documento o codice | Uso nel 48 |
|---|---|---|
| I1 | [Studi 38](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/38-small-model-systems.md) e [39](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/39-multi-model-continuity.md), [indice](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/README.md) | Riduzione del compito, continuità fra modelli e ricerca già fatta |
| I2 | [Relazione originale del laboratorio](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) | Confronti storici dei paragrafi su hardware, dialogo, recupero e regia 1.2.5 |
| I3 | [H18](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/42-high-level-design/18-modelli.md), [C06](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/06-regia.md), [regia e modelli](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/ai/43-low-level-design/regia-modelli.md) | Mandato, capacità, budget e profili proposti |
| I4 | [K43–K48](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md), [consegna congiunta](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/workstreams/44-implementation-plan/chiusura-ai-conoscenza.md) | Responsabilità di conoscenza, uso e cancellazione |
| I5 | [Registro 44](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/docs/workstreams/44-implementation-plan/registro.md) | Stato e limiti della verifica, schema candidato 20261227_235 |
| I6 | [Pesi](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/config/intelligence/lab/weights.json), [Qwen](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/config/intelligence/lab/lab-qwen-v1.json), [LFM](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/config/intelligence/lab/lab-lfm-v1.json) | Distinzione tra inventario e abilitazione |
| I7 | [Strategia](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/strategy.py), [scelta](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/intelligence/application/dispatch.py), [letture chat](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/src/dante/modules/chat/ask.py) | Ispezione statica mirata delle definizioni e delle regole native |

Revisioni osservate su GitHub il 27 dicembre 2026.

- Ricerca · `9a2610715ac33135242458800c04ca6fbe269514`.
- Implementazione · `f24246f78494e2aac9a1db2f6252f1d6a615bfe8`.
- Laboratorio storico collegato da H18 · `d4ccaf6051fa393036eed984ce6afce52e7f68d5`.

Il controllo diretto ha riguardato i punti indicati, senza audit riga per riga dell'intero backend o riesame completo delle 906 voci. Nel registro consultato risultano 473 verificate, 2 implementate, 309 in corso e 122 da fare. Le righe hanno peso diverso. Il conteggio non misura la qualità dei modelli o la percentuale di prodotto funzionante.

## Risultato minimo da conservare

1. Un controllo nativo valido può terminare senza inferenza.
2. Una fonte esclusa prima del riordino richiede un intervento sulla ricerca iniziale.
3. Il modello può interpretare una frase. La decisione di salvare, mostrare o eseguire rimane al proprietario applicativo.
4. Si qualifica una combinazione di compito, lingua, modello, formato, adattatore e politica di dati. Una buona risposta in inglese non abilita l'italiano.
5. Il confronto futuro deve dimostrare un vantaggio sul percorso intero, inclusi errori, richieste aggiuntive, attesa e costo di gestire il servizio.
