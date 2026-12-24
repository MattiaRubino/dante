# 47 · Conoscenza personale di DANTE · Integrazione e guida per Codex

[Indice comune](../README.md) · [07 · Revisione 42–47, mappa C09, limiti del candidato e PK120–135](07-revisione.md) · [Contratti di ingresso e uscita](../46-personal-knowledge-lld/15-scambi.md)

**Riferimento di progetto del candidato · 24 dicembre 2026.** [Autorità delle sezioni e stato delle decisioni](../README.md). Le estensioni restano specifiche di progetto finché qualificate nel 44.

**Integrazione dei cinque approfondimenti** · [05 · Dipendenze, caso completo di Inglese e istruzioni per Codex](05-guida-integrata.md) · [06 · PK70–119, criteri di accettazione](06-prove.md)

**Consegna** · [04 · Guida per Codex, mappa di codice e test, primo percorso verticale](04-guida-codex.md)

La guida estende la sequenza del 03 con i produttori dei tre ingressi. Mantiene separati i percorsi disponibili nel candidato e l’ingresso futuro dagli strumenti dei Mondi. Lo stato delle prove si aggiorna solo nel 44.

[01 · Fonte, codice e Dictionary](01-inventario.md) · [02 · Matrice e 52 scenari AC09](02-raccordo.md) · [03 · Decisioni e consegna al 44](03-consegna.md)

Per discutere le scelte residue aprire 03. Per verificare cosa esiste già usare 01 e 02. Il registro del candidato rimane l’unico luogo dove aggiornare l’avanzamento dell’implementazione.

**Riferimenti del mandato.** [45 · Mandato](../45-personal-knowledge-hld/README.md) · [46 · Specifiche](../46-personal-knowledge-lld/README.md) · [42 · HLD](../../ai/42-high-level-design/README.md) · [43 · LLD](../../ai/43-low-level-design/README.md) · [44 · Piano AI](../../../workstreams/44-implementation-plan/README.md)

Per lo stato corrente leggere il [registro H09](../../../workstreams/44-implementation-plan/registro.md#memoria-h09), la [mappa dei componenti](../../../workstreams/44-implementation-plan/componenti.md) e i [controlli della persona](../../../frontend/app-shell/memory.md). I conteggi in 47.2 descrivono soltanto la revisione indicata.

## Verifiche di raccordo

| Caso | Punto di confronto | Questione da risolvere |
|---|---|---|
| Orario abituale corretto nel profilo | [Memoria](../../ai/42-high-level-design/09-memoria.md), C09, `modules/memory/declarations.py` | Quale valore e quale prova restano dopo archiviazione, cambio di ramo o eliminazione della conversazione? |
| Preferenza, divieto e serie esistente | [Pianificazione](../../ai/42-high-level-design/13-pianificazione.md), C09, Temporal | Chi applica ciascuna regola e quando serve un comando distinto per modificare l’agenda? |
| Ipotesi ricavata da scelte libere | [Apprendimento](../../ai/42-high-level-design/11-apprendimento.md), C11, `modules/memory/period_choices.py` | Come distinguere scelta, ipotesi e adozione? Cosa invalida la deduzione? |
| Dato personale usato in un altro contesto | [Contesto](../../ai/42-high-level-design/08-contesto.md), [accesso](../../ai/43-low-level-design/20-accesso.md), C09 | Quali informazioni sono pertinenti, utilizzabili e divulgabili per quello scopo? |

I percorsi `modules/` partono da `apps/backend/src/dante/` nel candidato. Per ogni riga aggiungere fonte di dominio, contratto e caso di accettazione, comportamento osservabile nel codice, divergenza, decisione richiesta, intervento proposto e prova attesa. Distinguere il codice letto dalle verifiche eseguite.

## Consegna alla chat di implementazione

Preservare la distinzione approvata tra **Account → Profilo → Conoscenza personale** e **Account → Impostazioni → Memoria**. L’isolamento delle chat riguarda lo scambio di sintesi. Il riuso delle informazioni personali segue i controlli del rispettivo dominio.

Indicare cosa mantenere, estendere, sostituire o ritirare. Per ogni decisione approvata identificare la sezione da aggiornare in 42, 43 o 44 e il collegamento al 45 o 46. Consegnare una sequenza unica con dipendenze, migrazioni, criteri di accettazione e questioni ancora aperte. Evitare due piani esecutivi concorrenti. La storia Git del ramo di studio resta separata.
