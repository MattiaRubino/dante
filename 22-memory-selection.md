# 22 · Che cosa merita memoria e quando è meglio tacere

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


Una scadenza fra venti minuti può essere decisiva adesso e inutile domani. Un modello di fotocamera può essere inutile adesso e prezioso fra due mesi. Una preferenza vera può essere inappropriata in una pagina condivisa. Questi tre casi impediscono di ridurre l'importanza a un unico punteggio.

## 1. Decisioni osservabili in sistemi diversi

| Meccanismo | Dove agisce | Beneficio e rischio |
|---|---|---|
| Istruzioni per lo strumento, [Open WebUI](https://github.com/open-webui/open-webui/blob/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4/backend/open_webui/tools/builtin.py#L1071-L1106) | Durante la conversazione | Esclude eventi quotidiani effimeri salvo richiesta. È un'indicazione linguistica, non una garanzia del server |
| Selezione per categoria, [LobeHub](https://github.com/lobehub/lobehub/blob/ed829178f39eed9ea69b341985169c49c9613626/packages/memory-user-memory/src/extractors/gatekeeper.ts) | Prima degli estrattori | Può escludere tutte le categorie. Un falso negativo impedisce al relativo estrattore di vedere il caso |
| Analisi parallela, [MemOS](https://github.com/MemTensor/MemOS/blob/6c63b6eb8c0345c3075d00014899736b527d9073/src/memos/memories/textual/prefer_text_memory/extractor.py#L178-L217) | Durante la lettura delle porzioni di testo | Mantiene distinte preferenze esplicite e implicite. La sovrapposizione delle porzioni può moltiplicare lo stesso indizio |
| Stati di approvazione, [WeKnora](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/service.go#L490-L503) | Prima dell'attivazione | Una deduzione può restare pendente. Se l'estrattore la etichetta come dichiarazione diretta il controllo a valle può ricevere la premessa sbagliata |
| Sintesi differita, [OpenAI](https://openai.com/index/chatgpt-memory-dreaming/) e [Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) | Tra conversazioni | Permette di considerare un arco più lungo. Restano da gestire ritardo, obsolescenza e differenza fra riepilogo visibile e contesto effettivo |

Queste strategie rispondono a domande diverse. Un estrattore può riconoscere perfettamente un acquisto senza avere alcun motivo di conservarlo. La valutazione dell'utilità è successiva alla comprensione. Il permesso di riuso non deriva automaticamente da nessuna delle due.

## 2. Una griglia per ragionare sull'importanza

**Prima l'ammissibilità.** Di chi è il dato? È una frase propria, una fonte citata, una domanda, un racconto ipotetico, un testo da tradurre, una vecchia deduzione o una lettura di servizio? Esiste un divieto, un canale escluso o un motivo per non esporre il dettaglio? L'utilità stimata non compensa un divieto.

**Poi l'orizzonte.** Distinguere il turno, un impegno, la settimana, un progetto e una regola durevole. «Solo oggi», «fino a venerdì», «quando viaggio» e «di solito» esprimono condizioni diverse. Una scadenza ignota non significa per sempre. Per una data relativa conta il tempo del messaggio originale, anche durante il lavoro differito.

**Poi il valore marginale.** Quale scelta futura cambierebbe grazie a questa informazione? È già disponibile da una fonte più affidabile e aggiornabile? Il costo di chiedere di nuovo è superiore al costo di ricordare male? Per un orario in calendario conviene rileggere la fonte. Per una preferenza di stile trasversale può avere senso una regola compatta. Per un apparecchio occasionale può bastare la conversazione.

**Infine il costo dell'errore.** Un suggerimento superfluo, un riassunto condiviso con la persona sbagliata e un appuntamento creato senza consenso hanno conseguenze diverse. Una dichiarazione ben documentata resta separata dall'autorizzazione operativa.

| Frase sintetica | Utilità nel turno | Possibile futuro | Errore più grave |
|---|---|---|---|
| «Pranzo alle 12» | Vincolo se si sta organizzando oggi | Da chiarire solo se serve una regola ricorrente | Bloccare tutti i giorni |
| «Nei giorni in ufficio pranzo sempre alle 12» | Vincolo condizionato | Regola limitata ai giorni in ufficio, se ammessa | Perdere la condizione |
| «Ho comprato una fotocamera» | Spesso solo conversazione | Indizio utile per compatibilità o assistenza futura | Inventare marca, prezzo, passione o proprietà attuale |
| «Era per un regalo» | Corregge l'interpretazione | Ridimensiona l'ipotesi di utilizzo personale | Mantenere il vecchio profilo perché indicizzato prima |
| «Mi alleno quasi sempre presto perché dopo lavoro» | Spiega un vincolo | Ipotesi sulle opportunità disponibili | Deducere che preferisca alzarsi presto |
| «Non parlarne nel riepilogo del gruppo» | Limite sul destinatario | Restrizione sul riuso | Ometterlo in risposta dopo averlo già trasmesso a un destinatario escluso |

## 3. Due errori opposti che sembrano successi

**Ripetizione senza nuove prove.** La chat menziona l'acquisto. Una sintesi lo ripete. Il riepilogo settimanale riprende la sintesi. Tre documenti, una sola origine. Contare le tre occorrenze come conferme indipendenti gonfia l'affidabilità. Una risposta dell'assistente ripetuta dall'assistente non crea evidenza personale.

**Scelta condizionata.** L'utente accetta tre proposte serali perché le uniche finestre offerte erano serali. Il sistema può finire per proporre sempre la sera e interpretare i propri suggerimenti come una preferenza. Il [capitolo 14](14-personal-intelligence.md) ricostruisce il problema delle occasioni effettive. Servono anche alternative disponibili, ordine e motivazione esplicita, quando nota.

## 4. Controllo e limiti documentati

[OP-Bench](https://aclanthology.org/2026.emnlp-main.1168/) distingue irrilevanza, ripetizione e compiacenza in 1.700 istanze verificate. Il recupero di una memoria corretta può peggiorare la risposta. Citare la fotocamera ogni volta che si propone una passeggiata è una forma di personalizzazione eccessiva. Il rischio esiste anche se il profilo è accurato.

[MemCtrl](https://arxiv.org/abs/2612.16892), preprint, separa tre istruzioni spesso accorpate. Non conservare il nuovo dato, eliminare qualcosa di già acquisito e ignorarlo temporaneamente. Gli autori riportano difficoltà in tutte le famiglie esaminate. Le percentuali dello studio dipendono da versioni, configurazioni e casi controllati. Non stimano la frequenza su un prodotto diverso.

[Memory Sandbox](https://arxiv.org/abs/2308.01542) affronta la visibilità dello stato di memoria per l'utente. Il punto utile per la progettazione è distinguere «che cosa credi di sapere», «da dove viene» e «come lo cambio». Una sintesi leggibile può ridurre l'attrito, ma il suo silenzio su un dettaglio non prova la cancellazione delle fonti.

**Sintesi.** Una memoria può essere adatta alla conservazione e inadatta alla risposta corrente. Una scadenza può essere essenziale alla risposta ma inadatta alla conservazione. Il [capitolo 23](23-open-source-traces.md) mostra dove queste decisioni sono effettivamente collocate nel codice.
