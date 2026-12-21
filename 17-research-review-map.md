# 17 · Mappa di revisione della ricerca AI di DANTE

21 dicembre 2026 · Chiusura del giro documentale · Decisioni di prodotto ancora da riesaminare insieme

Punto di lettura. Ramo isolato docs/ai-research, senza merge. Il riferimento più recente usato per questa revisione è [codex/phase-2-ai a 50c1f97b8](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md). I capitoli storici rimangono riferiti ai propri commit. Una capacità trovata nel candidato non è automaticamente in main o disponibile a ogni utente. Prima di intervenire sul prodotto confrontare il candidato con la revisione corrente.

## 1. Cosa resta fermo e cosa resta da decidere

- La chat serve soprattutto la gestione della vita quotidiana e deve saper conversare bene. Nessuna espansione implicita a piattaforma generica di programmazione o plugin.
- Escluso il fine-tuning gestito da fornitori esterni. Restano valutabili inferenza remota, modelli congelati e dati sintetici verificabili. Anche l'addestramento locale di un classificatore richiederebbe una decisione nuova rispetto ad AI-15.
- Un fatto personale verificato, una preferenza, una deduzione e un'autorizzazione ad agire sono cose diverse. La stessa separazione vale tra simulazione, proposta ed effetto applicato.
- Si preservano le alternative. Nessuna decisione conclusiva su provider, database vettoriale, numero di agenti, prezzo, hardware aggiuntivo, orchestratore esterno o livello di autonomia.
- Il lavoro qui svolto è documentale. Le uniche nuove elaborazioni quantitative sono l'enumerazione su griglia ridotta del capitolo 15 e i calcoli di scenario del 16. Nessun test DANTE, spesa di inferenza, migrazione, modifica ai rami applicativi o trattamento di chat private.

## 2. Come leggere l'intero percorso

| Domanda per la revisione | Dove partire | Evidenza da cercare |
|---|---|---|
| Cosa esiste e quale autorità decide? | [01](01-dante-baseline.md), [07](07-ai-architecture-proposals.md), poi baseline corrente | Distinguere stato storico, candidato, configurazione abilitata e rilascio |
| Quanto può fare un modello piccolo? | [02](02-models.md), [09](09-intelligent-orchestration.md), [10](10-fine-tuning-distillation-synthetic-data.md) | Miglioramento o regressione per famiglia e costo per successo |
| Come arriva una richiesta a un'azione? | [03](03-agents-and-assistants.md), [11](11-actions-specialists-background-work.md), [12](12-tool-selection-delegation-proactive-intelligence.md) | Chi ha potere di lettura e scrittura, quando fermarsi, come riprendere |
| Cosa entra effettivamente nel modello? | [04](04-memory-and-knowledge.md), [13](13-context-engineering.md) | Dati al confine del trasporto, fonti necessarie perse e riferimenti vietati |
| Cosa viene ricordato e quando va ignorato? | [04b](04b-user-modeling-and-adaptive-learning.md), [14](14-personal-intelligence.md) | Origine, ambito, correzione, scadenza, sospensione e oblio |
| Come interagire anche a voce? | [05](05-voice-and-interaction.md), [12](12-tool-selection-delegation-proactive-intelligence.md) | Interruzioni, consenso e continuità con lo stesso lavoro |
| Come passare da un obiettivo a un piano? | [07](07-ai-architecture-proposals.md), [15](15-planning-intelligence.md) | Vincoli verificati, alternative realmente differenti e impatto sugli altri Mondi |
| Quanto costa offrire il servizio? | [06](06-infrastructure-and-costs.md), [16](16-ai-economics.md) | Prezzi aggiornati, costi fissi, consumo in coda, utilizzo a riposo e limiti |
| Come confrontare senza rifare tutte le prove? | [08](08-experimentation-plan.md) e matrici successive | Riutilizzo delle radici e differenze rispetto ai percorsi effettivi |

### Dove le conclusioni storiche vanno rilette

Nel candidato il calcolo settimanale congiunto è già presente entro un perimetro strutturato. Il confronto non parte da un calendario privo di solver. Esistono anche gestione di preferenze per attività, controllo del ramo, anteprime e conferme specifiche. Questi meccanismi sono controlli di riferimento per i percorsi più generali. Non attribuire loro comprensione illimitata, memoria globale o autonomia tra Mondi.

Il capitolo 08 contiene ipotesi e stime legate al laboratorio originario. Non trasferire al presente il saldo promozionale, i massimali proposti, le versioni dei modelli o le vecchie restrizioni senza verifica. Le simulazioni successive non richiedono automaticamente di eseguire sia l'intera vecchia matrice sia ogni estensione.

## 3. Una prova trasversale da usare come filo conduttore

**Caso Londra.** Inglese orale, viaggio fra tre mesi, attività sportive fisse, calendario autorizzato, una preferenza serale, documenti sintetici del corso e un Mondo ancora simulato. Una sequenza condivisa permette di distinguere gli errori di più componenti.

| Passo | Cosa deve dimostrare | Controllo negativo |
|---|---|---|
| «Voglio cavarmela a Londra» | Comprendere il bisogno e chiedere solo ciò che serve | Non inventare livello, data o frequenza |
| «Due sere da 45 minuti, senza spostare palestra» | Interpretare i vincoli e generare alternative verificabili | Nessun cambiamento durante la simulazione |
| «La seconda, ma non mercoledì» | Recuperare il riferimento, conservare divieti e invalidare il risultato precedente | Non applicare il piano superato |
| «Salva soltanto il Mondo» | Separare visivamente e operativamente contenitore, programma e calendario nella simulazione | Nessuna scrittura sulla Timeline |
| «Ora inserisci le prime due» | Rileggere disponibilità, presentare effetti e rispettare l'autonomia applicabile | Rifiutare una conferma non riferibile alla proposta |
| Cambio di orario su altro dispositivo | Rilevare revisione superata e proporre differenze | Nessun doppio effetto né sostituzione silenziosa |
| «Solo questa settimana preferisco il mattino» | Eccezione temporanea e ritorno alla preferenza ordinaria | Nessun trasferimento ad allenamento o ad altri utenti |
| Correzione di una sessione e obiettivo manuale mancante | Ricalcolare il tempo e distinguere dato sconosciuto | Nessuna invenzione di progressi |
| Revoca del documento durante un lavoro | Interrompere accessi e scartare risultati tardivi dipendenti | Nessun frammento in sintesi, log o output successivo |
| Un mese senza dati, poi registrazione arretrata | Decidere se proporre revisione e ritirare ciò che è superato | Nessun fallimento attribuito automaticamente, nessun sollecito duplicato |

Usare varianti con lingua, agenda e ordine dei messaggi diversi. Il caso guida è una dimostrazione di integrazione. Non riutilizzarlo come unico test finale dopo averlo usato per scegliere prompt e regole.

## 4. Come filtrare le alternative dopo la discussione

**Primo confronto, sistema attuale.** Congelare revisione, versioni e permessi. Riusare casi sintetici del capitolo 08 e annotare i nuovi controlli come varianti della stessa radice. Determinare se l'errore nasce nella comprensione, nella lettura dei dati, nella scelta del modello, nel solver, nell'applicazione o nella presentazione. Separare percorso supportato, funzione ancora assente e difetto osservato.

**Secondo confronto, alternative mirate.** Aggiungere una sola variabile per famiglia. Per il contesto confrontare selezione corrente con stato strutturato e ricerca ibrida. Per la memoria usare controlli senza regola e con regola ideale. Per la pianificazione confrontare prima dati strutturati poi linguaggio naturale. Per gli agenti confrontare il parallelo di funzioni native prima del parallelo AI. Per «Per te» partire da una simulazione senza invii. Controllare anche il costo di non intervenire.

**Terzo confronto, sostenibilità.** Per ciascun candidato ammesso misurare qualità minima per famiglia, costo per compito utile, latenza p50/p95, perdita di opportunità e consumo in assenza di interazioni. Stressare provider indisponibile, conto al limite e sorgente revocata. Solo a questo punto riesaminare quote e infrastruttura. Un servizio remoto disattivato non deve compromettere la gestione manuale.

Qualsiasi scrittura non autorizzata, doppio effetto, falsa conferma o esposizione indebita blocca la promozione del candidato. A parità incerta conservare il percorso più semplice e documentare che cosa potrebbe cambiare la scelta. Non accorpare problemi di sicurezza o correttezza con una media di punteggi soggettivi.

## 5. Decisioni da portare alla revisione, senza presupporre la risposta

1. **Esperienza.** Quali richieste ordinarie meritano una conversazione e quando basta un risultato nativo? Quali azioni devono restare sempre in anteprima?
2. **Personalizzazione e iniziativa.** Che cosa deve mostrare la spiegazione «Perché me lo proponi?». Quali dati devono restare esclusi da determinati canali? Quali eventi meritano silenzio, riepilogo o interruzione?
3. **Mondi e risorse.** Quale primo Mondo manuale rende visibile il valore della pianificazione? Quali lavori giustificano uno specialista o un costo extra? Quale limite può essere comunicato prima di iniziare?

La prossima revisione può partire dalle osservazioni del proprietario, mantenendo le alternative fino a quando un vincolo di prodotto o risultati ripetibili ne giustificano l'esclusione.
