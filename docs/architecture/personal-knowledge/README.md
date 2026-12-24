# DANTE · Conoscenza personale

**D1 approvata.** Cancellare una conversazione lascia inalterate le informazioni già salvate. [Significato](45-personal-knowledge-hld/02-decisioni.md#d1) · [Persistenza](46-personal-knowledge-lld/02-postgresql.md#d1) · [Limiti D2–D5](47-personal-knowledge-integration/03-consegna.md#perimetro-operativo) · [Consegna unica per Codex](../../workstreams/44-implementation-plan/chiusura-ai-conoscenza.md).

**Riferimento architetturale del candidato · 24 dicembre 2026.** Il sistema di conoscenza personale governa ciò che Dante può attribuire a una persona e riusare per uno scopo determinato. La chat, la Timeline e i futuri strumenti dei Mondi possono contribuire per vie diverse. Anche con il modello spento una fonte strutturata autorizzata deve poter funzionare e una persona deve poter correggere o ritirare ciò che la riguarda.

[Spiegazione di prodotto](45-personal-knowledge-hld/00-come-funziona.md) · [45 · Architettura](45-personal-knowledge-hld/README.md) · [46 · Specifiche](46-personal-knowledge-lld/README.md) · [47 · Integrazione](47-personal-knowledge-integration/README.md) · [Registro di esecuzione](../../workstreams/44-implementation-plan/registro.md#memoria-h09)

## Dove cambiare una regola

| Domanda | Fonte da modificare | Chi la richiama |
|---|---|---|
| Che cosa significano persona, routine, occorrenza, sessione e prova? | [Dominio e decisioni](../../domain/README.md) | Produttori e lettori |
| Come cambia il calendario? | [Temporal](../temporal-api.md) e [ciclo operativo delle sessioni](../../domain/decisions/activity-session-operational-lifecycle-v2.md) | Chat, editor e pianificatore usano i comandi del proprietario |
| Come si interpreta il testo? | [Regia e parti del turno](../ai/43-low-level-design/06-regia.md) e [candidati linguistici](../ai/43-low-level-design/09-ammissione.md#c09-02) | Solo l’adattatore linguistico |
| Quale significato personale ha una prova? | [Famiglie](45-personal-knowledge-hld/01-dominio.md), [confini](45-personal-knowledge-hld/11-confini.md), [ammissione](46-personal-knowledge-lld/12-ammissione-famiglie.md) | Tutti gli ingressi con lo stesso scopo |
| Quale regola si applica e cosa succede se una fonte sparisce? | [Regole personali](46-personal-knowledge-lld/13-regole-personali.md) e [consolidamento e ritiro](46-personal-knowledge-lld/14-consolidamento-ritiro.md) | Profilo, pianificazione e consumatori autorizzati |
| Quale dato chiedere e quale risultato restituire? | [Contratti di ingresso e lettura](46-personal-knowledge-lld/15-scambi.md) con [K04](46-personal-knowledge-lld/01-contratti.md) e [K20](46-personal-knowledge-lld/04-acquisizione.md) | Client interni, inclusa la chat |
| Come circoscrivere le prove e comporre una risposta AI? | [H10](../ai/42-high-level-design/10-ricerca.md), [C10](../ai/43-low-level-design/10-prove.md) e [C08](../ai/43-low-level-design/08-composizione.md) | Risposta locale o invocazione ammessa |
| Quali oggetti esistono davvero? | [Dictionary](../../database/README.md), migrazioni e servizi della revisione esaminata | [47.1](47-personal-knowledge-integration/01-inventario.md) e [47.7](47-personal-knowledge-integration/07-revisione.md) documentano il confronto |
| Cosa è disponibile e cosa rimane aperto? | [Riesame dei confini](47-personal-knowledge-integration/07-revisione.md), [D1–D5](47-personal-knowledge-integration/03-consegna.md), [registro 44](../../workstreams/44-implementation-plan/registro.md) | Il 47 specifica l’integrazione. Solo il registro dà lo stato delle prove |

## Come interpretare lo stato

1. **Regole vigenti.** Restano valide le decisioni di prodotto e dominio e le garanzie già assunte in [42/43](../ai/README.md). Lo spostamento dei paragrafi comuni C09 nel 46 conserva identificativi, obblighi, eccezioni e natura degli esempi. Le pagine del 43 specificano l’uso in chat e mantengono le ancore esistenti.
2. **Disegno di destinazione.** La separazione fra ingressi, classificazione comune, lettori e consumatori è il riferimento per progettare nuovi incrementi. I contratti logici descrivono ciò che occorre dimostrare. Nomi tecnici proposti, scenari PK, esempi UI e ipotesi di schema non attestano una migrazione, un endpoint o un comportamento già disponibile.
3. **Proposte condizionate.** Rispettare le condizioni D2–D5 e lo stato di ogni produttore. Un esempio sulla fotografia, sull’inglese o su un Mondo non attiva una nuova categoria. Prima di ampliare il perimetro qualificare la singola capacità e aggiornare la sede proprietaria.
4. **Evidenza.** [Origine degli studi](https://github.com/MattiaRubino/dante/tree/9a2610715ac33135242458800c04ca6fbe269514) e [base applicativa esaminata](https://github.com/MattiaRubino/dante/tree/e03d12949aaef80755d2a86aa3c13a04ca23af1e) sono fotografie. I rimandi locali seguono questa versione. Prima di sviluppare ricontrollare il ramo effettivo. Lo stato di main si verifica separatamente.

## Identificativi e manutenzione

Scrivere **PK.F02** per la famiglia pratica e risultati del 45 e **AI.F02** per il flusso omonimo del 42 nelle tabelle tra domini. Nei rispettivi cataloghi restano i codici brevi F01–F10 e F01–F17. K identifica un contratto di conoscenza, C un contratto di origine AI, PK seguito da cifre uno scenario di conoscenza e AC una verifica AI. Non sommare i conteggi delle due suite.

Per ogni modifica aggiornare prima la definizione proprietaria, poi i rimandi dei consumatori, un caso positivo e uno di rifiuto o indisponibilità e infine le prove nel registro quando eseguite. Conservare nel 47 la corrispondenza tra le versioni. Non copiare la procedura del proprietario nei singoli client.
