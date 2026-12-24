# 42 · Dante AI — High-Level Design

[45 · Dominio della conoscenza personale](../../personal-knowledge/45-personal-knowledge-hld/11-confini.md) · [Letture tra domini e responsabilità di H08–H11](../../personal-knowledge/47-personal-knowledge-integration/07-revisione.md). Nei riferimenti tra domini AI.F indica un flusso del 42 e PK.F una famiglia del 45.

> **Riferimento ufficiale del candidato.** [Autorità, rettifiche e provenienza](../README.md) · [Implementazione osservata e limiti](../../../workstreams/44-implementation-plan/b00.md). Le indicazioni di revisione interne appartengono all’edizione importata.

**Edizione integrata · 22 dicembre 2026**  
[Studio ed evidenze](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [Sistema e requisiti](01-sistema.md) · [Identità e durata del lavoro](05-lavoro.md) · [Fonti e compatibilità](fonti.md) · [43 · Low-Level Design](../43-low-level-design/README.md)

Dante aiuta la persona a confrontare possibilità, scegliere impegni sostenibili, portarli avanti e imparare dai risultati. La prima decisione progettuale è capire che cosa l’assistente deve ancora alla persona dopo aver risposto. Una domanda sul calendario, una simulazione e un monitoraggio possono iniziare dallo stesso messaggio e terminare in momenti diversi.

**Ingresso per lo sviluppo.** [Architettura integrata e famiglie F01–F17](architettura-integrata.md) · [Confronti e compatibilità](riscontri-finali.md) · [Piano 44](../../../workstreams/44-implementation-plan/README.md)

**Consolidamento del 22 dicembre.** [Esito e tre scelte strutturali](consolidamento.md#impatto) · [H01–H26 e profili attuativi](consolidamento.md#capitoli) · [Tre confronti condizionali](consolidamento.md#confronti) · [Nuove evidenze](consolidamento-fonti.md)

**Prima revisione del 22 dicembre.** [Esito dei controlli](convergenza.md#risultati) · [Analisi iniziale dei capitoli](convergenza.md#copertura) · [Scelte e impatto](convergenza.md#scelte) · [Sei applicazioni delle scelte confermate](convergenza.md#decisioni) · [Codice e confronto esterno](convergenza-fonti.md) · [Raccordi del 43](../43-low-level-design/raccordi.md)

## Come leggere la coppia 42–43

**Automazioni.** Leggere il [confine fra obbligo esistente e nuova iniziativa](cicli-automazioni.md) insieme a H05, H06 e H14–H17. I limiti condivisi e la ripresa coinvolgono H19–H26. [Specifiche](../43-low-level-design/cicli-automazioni.md) · [Consegna](../../../workstreams/44-implementation-plan/cicli-automazioni.md).

Il **42** descrive responsabilità, confini, flussi, qualità richiesta e motivi delle scelte. Il **43** precisa i contratti e i comportamenti osservabili, inclusi quelli in caso di guasto. Il [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md) conserva ricerca e motivazioni storiche. Il [44](../../../workstreams/44-implementation-plan/README.md) stabilisce dipendenze, sequenza di consegna e passaggio all’implementazione.

**Autorità nel candidato.** Il 42 e il 43, inclusi consolidamento e raccordi, definiscono integralmente la nuova architettura AI. Le scelte precedenti incompatibili sono superate. Il [44](../../../workstreams/44-implementation-plan/README.md) ne governa la consegna. Per provenienza e ricollocazione vedere il [passaggio documentale](fonti.md#passaggio).

**Primo percorso di lettura.** Leggere il [quadro del sistema](01-sistema.md), seguire il [caso di una finestra che si libera](05-lavoro.md#caso) e confrontare il comportamento atteso con la [specifica di accettazione](../43-low-level-design/05-accettazione.md). I dati d’esempio sono sintetici.

<a id="indice"></a>

## Mappa di copertura

Questa tabella è l’indice comune dei due documenti. Le sigle H01–H26 identificano capitoli logici. Il numero si conserva anche se cambiano i nomi dei file. Un punto trattato nel percorso H05 copre soltanto quel percorso. I rimandi al 41 indicano le evidenze da cui ripartire.

| Cap. | Responsabilità e decisione da rendere verificabile | Riferimento 41 | Copertura attuale |
|---|---|---|---|
| H01 | Visione e perimetro. Che cosa significa completare un incarico | [Direzioni](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#indirizzi-prodotto) | [HLD](01-sistema.md#h01) |
| H02 | Requisiti. Cosa conta come errore e quale garanzia dichiarare | [Qualità](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#profili-servizio) | [HLD](01-sistema.md#h02) |
| H03 | Persone, sistemi, confini tra client, server e terzi | [R10](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-confini) | [HLD](01-sistema.md#h03) |
| H04 | Componenti, dipendenze, proprietà dello stato | [Struttura](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#struttura-stato) | [HLD](01-sistema.md#h04) |
| H05 | Identità, revisione, durata e ripresa del lavoro | [Incarichi](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#struttura-incarichi) | [HLD](05-lavoro.md) e [LLD](../43-low-level-design/05-contratti.md) su un caso circoscritto |
| H06 | Orchestrazione P1/P2/P3, clausole e correzioni | [R05](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r05-percorsi) | [HLD](06-orchestrazione.md) e [LLD](../43-low-level-design/06-regia.md) |
| H07 | Contratti AI, risoluzione riferimenti, validazione e presentazione | [Dialogo](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b7a) | [HLD](07-comunicazione.md), [profilo H05](../43-low-level-design/07-contratti.md) e [controlli](../43-low-level-design/07-esecuzione.md) |
| H08 | Composizione del contesto, scopo, ordine e budget | [Contesto](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#contesto) | [HLD](08-contesto.md), [evidenze](08-evidenze.md) e [LLD](../43-low-level-design/08-contratti.md) |
| H09 | Ammissione, consolidamento, rettifica e ritiro dei ricordi | [Memoria](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#struttura-memoria) | [HLD](09-memoria.md), [ricerca](09-evidenze.md) e [LLD](../43-low-level-design/09-ammissione.md) |
| H10 | Ricerca, prove, indici, allegati e copertura | [R06](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r06) | [HLD](10-ricerca.md), [LLD](../43-low-level-design/10-prove.md) e [scenari](../43-low-level-design/10-14-accettazione.md#ac10), [file condizionali](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#perimetro-file) |
| H11 | Apprendimento, osservazioni e stime E0–E2 | [R07](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r07-adattamento) | [HLD](11-apprendimento.md), [LLD](../43-low-level-design/11-stime.md) e [scenari](../43-low-level-design/10-14-accettazione.md#ac11) |
| H12 | Criteri di decisione, alternative, costo opportunità e risultati | [R04](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r04-criteri) | [HLD](12-decisioni.md), [LLD](../43-low-level-design/12-criteri.md) e [scenari](../43-low-level-design/10-14-accettazione.md#ac12) |
| H13 | Programmi, metodi, solver, ripianificazione e verifica | [R08](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r08) | [HLD](13-pianificazione.md), [LLD](../43-low-level-design/13-piani.md) e [scenari](../43-low-level-design/10-14-accettazione.md#ac13) |
| H14 | Proattività, attenzione, pannello, avvisi e superfici | [Canali](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#iniziativa-canali) | [HLD](14-proattivita.md), [LLD](../43-low-level-design/14-contatto.md) e [scenari](../43-low-level-design/10-14-accettazione.md#ac14) |
| H15 | Autorizzazioni, conferme puntuali, deleghe ed effetti | [R02](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r02) | [HLD](15-autorita.md), [LLD](../43-low-level-design/15-mandati.md) e [scenari](../43-low-level-design/15-18-accettazione.md#ac15) |
| H16 | Esecuzione durevole, worker, outbox, interruzione e recupero | [R09](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-runtime) | [HLD](16-esecuzione.md), [LLD](../43-low-level-design/16-ripresa.md) e [scenari](../43-low-level-design/15-18-accettazione.md#ac16) |
| H17 | Servizi Dante, connettori, sincronizzazione e riconciliazione | [Integrazioni](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b11b) | [HLD](17-integrazioni.md), [LLD](../43-low-level-design/17-connettori.md) e [scenari](../43-low-level-design/15-18-accettazione.md#ac17) |
| H18 | Modelli, strumenti, gateway, scelta e qualificazione dei percorsi | [Routing](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-routing) | [HLD](18-modelli.md), [LLD](../43-low-level-design/18-gateway.md) e [scenari](../43-low-level-design/15-18-accettazione.md#ac18) |
| H19 | Dati, proprietari, versioni, cache e migrazioni | [Costo del cambiamento](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#costo-cambiamento) | [HLD](19-dati.md), [LLD](../43-low-level-design/19-persistenza.md) e [scenari](../43-low-level-design/19-22-accettazione.md#ac19) |
| H20 | Sicurezza, separazione dei soggetti, trasferimenti e revoche | [Contenimento](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b12a) | [HLD](20-sicurezza.md), [LLD](../43-low-level-design/20-accesso.md) e [scenari](../43-low-level-design/19-22-accettazione.md#ac20) |
| H21 | Distribuzione, server, carico, isolamento e concorrenza | [Capacità](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-locale) | [HLD](21-server.md), [LLD](../43-low-level-design/21-capacita.md) e [scenari](../43-low-level-design/19-22-accettazione.md#ac21) |
| H22 | Costi, quote e profili indipendenti dalle autorizzazioni | [Economia](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b13c) | [HLD](22-economia.md), [LLD](../43-low-level-design/22-risorse.md) e [scenari](../43-low-level-design/19-22-accettazione.md#ac22) |
| H23 | Diagnosi, spiegazioni, correlazione e minimizzazione | [Diagnosi](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14a) | [HLD](23-diagnosi.md), [LLD](../43-low-level-design/23-osservabilita.md) e [scenari](../43-low-level-design/23-26-accettazione.md#ac23) |
| H24 | Guasti, continuità, recupero, servizio ridotto | [Ripresa](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r09-stato) | [HLD](24-continuita.md), [LLD](../43-low-level-design/24-recupero.md) e [scenari](../43-low-level-design/23-26-accettazione.md#ac24) |
| H25 | Criteri di accettazione, valutazione AI e rilascio | [Qualificazione](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14b) | [HLD](25-valutazione.md), [LLD](../43-low-level-design/25-qualificazione.md) e [scenari](../43-low-level-design/23-26-accettazione.md#ac25) |
| H26 | Evoluzione, incompatibilità e sostituzione delle tecnologie | [Alternative](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#alternative-condizionate) | [HLD](26-evoluzione.md), [LLD](../43-low-level-design/26-compatibilita.md) e [scenari](../43-low-level-design/23-26-accettazione.md#ac26) |

## Come cresce il disegno

Per ogni capacità si parte da un lavoro completo della persona. Si identifica chi decide, si verifica il codice su entrambi i riferimenti, si confrontano evidenze pertinenti e si motivano le alternative scartate. Si sviluppano poi HLD, contratti, stati, dati e scenari di accettazione nella stessa revisione. Una modifica che cambia gli assunti di un altro capitolo riapre anche quel capitolo.

**Secondo percorso.** Seguire [come vengono riconosciuti gli impegni](06-orchestrazione.md#esempio), [cosa comunica il modello](07-comunicazione.md#livelli) e [l’esempio JSON](../43-low-level-design/07-contratti.md#esempio-json). Consultare [fonti e innesti](06-07-fonti.md) e [32 nuovi scenari](../43-low-level-design/06-07-accettazione.md) per valutare la proposta insieme a H05.

**Terzo percorso.** Seguire [«la seconda, ma venerdì»](08-contesto.md#seconda) e il [caso dell’avviso](08-contesto.md#h05). Verificare [composizione e budget](../43-low-level-design/08-composizione.md), [continuità tra dispositivi e revoche](../43-low-level-design/08-continuita.md) e [40 scenari H08](../43-low-level-design/08-accettazione.md). La [comparativa](08-evidenze.md) collega il progetto al codice e agli studi esterni.

**Quarto percorso.** Seguire [la frase mista](09-memoria.md#caso) e [il riuso automatico fra chat](09-memoria.md#automatico). Approfondire [regole ed eccezioni](../43-low-level-design/09-regole.md), [consolidamento](../43-low-level-design/09-consolidamento.md) e [oblio](../43-low-level-design/09-controllo.md). La [revisione di insieme](../43-low-level-design/09-accettazione.md#insieme) collega i capitoli H01–H09 e distingue i requisiti ancora da qualificare.

**Quinto percorso.** [Programma e disponibilità](10-ricerca.md#caso) → [apprendimento dalle scelte](11-apprendimento.md) → [decisione e alternative](12-decisioni.md) → [ripianificazione](13-pianificazione.md) → [occasione di contatto](14-proattivita.md). Consultare [ricerca e codice](10-14-evidenze.md), [100 scenari](../43-low-level-design/10-14-accettazione.md) e [revisione H01–H14](../43-low-level-design/10-14-revisione.md#insieme).

**Sesto percorso.** [Conferma e delega](15-autorita.md#caso) → [modifica e seguito](16-esecuzione.md) → [limiti del destinatario](17-integrazioni.md). [Scelta dei modelli e degli strumenti](18-modelli.md) interviene nei passi che la richiedono. Consultare [fonti e codice](15-18-evidenze.md), [80 scenari](../43-low-level-design/15-18-accettazione.md) e [revisione H01–H18](../43-low-level-design/15-18-revisione.md#insieme).

**Settimo percorso.** [Stato e proprietari](19-dati.md#caso) → [facoltà e trasferimenti](20-sicurezza.md) → [capacità sul server](21-server.md) → [risorse e servizio](22-economia.md). Consultare [fonti e codice](19-22-evidenze.md), [80 scenari](../43-low-level-design/19-22-accettazione.md) e [revisione H01–H22](../43-low-level-design/19-22-revisione.md#insieme).

**Ottavo percorso.** [Diagnosi di una doppia card](23-diagnosi.md#caso) → [continuità e ripristino](24-continuita.md) → [valutazione](25-valutazione.md) → [compatibilità e alternative](26-evoluzione.md). Consultare [fonti e codice](23-26-evidenze.md), [80 scenari](../43-low-level-design/23-26-accettazione.md), [catalogo dei 484 scenari](../43-low-level-design/25-qualificazione.md#c25-01) e [revisione H01–H26](../43-low-level-design/23-26-revisione.md#insieme).

La prima [revisione di convergenza](convergenza.md) collega il 41 ai 26 capitoli del 42 e alle specifiche del 43. Il [consolidamento](consolidamento.md) fissa i profili iniziali. Restano da verificare sulla base di consegna le [dipendenze tecniche](../43-low-level-design/README.md#dipendenze). La prima attività prevista dal 44 è [B00](../../../workstreams/44-implementation-plan/blocchi.md#b00). Nessuno sviluppo avviato da questo piano.

Non duplicare la tabella delle decisioni del 41. Una nuova scelta sostanziale viene motivata nel capitolo responsabile, collegata alla specifica tecnica e ai casi che la smentirebbero. I numeri dei capitoli indicano dipendenze di lettura, senza imporre un ordine di implementazione.
