# DANTE AI · Architettura ufficiale

**Confine con la [conoscenza personale](../personal-knowledge/README.md).** 42 e 43 governano la componente AI. Per la parte comune ai produttori, i paragrafi C09 trasferiti nel 46 restano parte della specifica richiamata, con gli stessi identificativi e limiti. [Mappa di proprietà e copertura](../personal-knowledge/47-personal-knowledge-integration/07-revisione.md). Il riferimento di prodotto e lo stato delle prove sono distinti.

**Riferimento evolutivo del candidato.** Il [42 · High-Level Design](42-high-level-design/README.md) e il [43 · Low-Level Design](43-low-level-design/README.md) costituiscono insieme la specifica vincolante. Il codice si conforma alla specifica integrale. L’assenza di una capacità nel candidato non riduce il requisito. Un esempio di interfaccia, una soglia illustrativa o una tecnologia in valutazione conservano il significato attribuito dal testo.

| Per orientarsi | Fonte e responsabilità |
|---|---|
| Che cosa deve ottenere la persona | [North Star](../../product/product-identity-and-north-star.md), [intelligenza adattiva](../../product/v1-adaptive-intelligence-and-future-social.md), [decisioni confermate nel 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) |
| Che cosa deve garantire il sistema | [H01–H04 e AI-REQ-01–10](42-high-level-design/01-sistema.md), [indice H01–H26](42-high-level-design/README.md#indice), [integrazione F01–F17](42-high-level-design/architettura-integrata.md), [consolidamento](42-high-level-design/consolidamento.md) |
| Come realizzarlo | [Profili operativi](43-low-level-design/profili-operativi.md), contratti, esecuzione e accettazione in [43](43-low-level-design/README.md), [raccordi](43-low-level-design/raccordi.md) e [varianti](43-low-level-design/raccordi-casi.md) |
| Quali confini attraversa | [Home](43-low-level-design/chat-home.md), [regia e modelli](43-low-level-design/regia-modelli.md), [dati personali](43-low-level-design/dati-personali.md), [operazioni](43-low-level-design/operazioni.md), [scrittori Temporal](43-low-level-design/protezione-temporale.md), [incarichi e ricevute](43-low-level-design/incarichi-ricevute.md), [riapertura](43-low-level-design/riapertura.md), [cicli](43-low-level-design/cicli-automazioni.md) |
| Che cosa è disponibile | [Stato integrato](../../PROJECT-STATUS.md), [mappa del candidato](../../workstreams/44-implementation-plan/b00.md), [superficie Home](../../frontend/home/chat.md) e [API Temporal](../temporal-api.md) |
| Quale ordine seguire | [44 · Piano temporaneo](../../workstreams/44-implementation-plan/README.md), [copertura](../../workstreams/44-implementation-plan/copertura.md) e [passaggio di consegne](../../workstreams/44-implementation-plan/transizione.md) |
| Quali prove e decisioni sono anteriori | [Destinazione delle fonti precedenti](fonti-precedenti.md) |

## Autorità e versioni

Importazione selettiva dalla [revisione f602a8008](https://github.com/MattiaRubino/dante/tree/f602a8008c619eae06ec21280ee90f9567961ee8) del ramo indipendente `docs/ai-research`. I 39 documenti del 42 e i 53 del 43 sono assunti integralmente con i loro riferimenti e rettifiche. Le diciture di revisione descrivono l’elaborazione originale. Le correzioni esplicite prevalgono sulle alternative discusse prima. Il 41 conserva le motivazioni. Le fotografie di codice collegate con SHA rimangono prove della revisione citata. Per lo sviluppo rileggere il codice destinatario.

Il [gateway sostituibile](../../decisions/ADR-005-ai-gateway.md), il [contratto degli effetti](../governed-operation-effect-contract.md), [Access](../access-auth-architecture.md), i [concetti di dominio](../../domain/concepts/), il [Dictionary](../../database/README.md) e lo [standard di test](../../development/testing-standard.md) mantengono le proprie responsabilità. Una proposta AI non supera una conferma imposta dal servizio. Un conflitto sostanziale sospende il percorso coinvolto e va registrato prima di cambiare il prodotto.

Il 44 si aggiorna durante lo sviluppo. Alla chiusura trasferire contratti e rettifiche qui e nei rispettivi proprietari, prove durevoli nelle evidenze di validazione, requisiti residui nella roadmap. Rimuovere il materiale temporaneo e riconciliare i collegamenti al piano prima dell’integrazione secondo la [policy](../../development/documentation-lifecycle-policy.md).
