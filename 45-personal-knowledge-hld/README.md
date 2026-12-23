# 45 · Conoscenza personale di DANTE · Disegno di alto livello

**Da qui inizia lo studio.** Queste pagine preparano il lavoro della prossima chat. La progettazione è aperta. Su questo ramo si lavora solo alla documentazione. L’implementazione riprenderà separatamente dopo la revisione con il proprietario.

[46 · Specifiche tecniche](../46-personal-knowledge-lld/README.md) · [47 · Raccordo con l’AI e piano di integrazione](../47-personal-knowledge-integration/README.md)

## Domanda di progetto

Che cosa sa DANTE di una persona, da dove lo sa, quanto è attendibile, quando vale e per quali scopi può usarlo? La risposta deve essere comprensibile anche mesi dopo, da una chat diversa o dal pianificatore, e deve poter cambiare con la persona.

Studiare caratteristiche personali, conoscenze e competenze, interessi, preferenze, abitudini, vincoli, condizioni temporanee, risorse e disponibilità. Gli esempi servono a verificare il modello. L’elenco delle frasi riconosciute oggi non delimita il dominio.

## Primo incarico per la chat di ricerca

1. **Partire dal dominio storico.** Per ogni famiglia identificare il soggetto, chi ha fornito l’informazione, quale parte di DANTE ne governa il significato e cosa rimane incerto. Distinguere le decisioni già accettate dalle questioni rinviate.
2. **Confrontare studi e codice.** Compilare la [matrice del 47](../47-personal-knowledge-integration/README.md) già durante l’analisi. Segnalare le divergenze tra documenti e implementazione, indicando il caso concreto che cambia per la persona. Portare al proprietario le scelte di prodotto aperte.
3. **Progettare il 45.** Descrivere acquisizione, uso tra domini, validità, conflitti, spiegazione, correzione, ritiro e oblio. Motivare le alternative con fonti e casi contrari. Affidare al 46 i contratti tecnici e al 47 la sequenza di integrazione.

## Fonti da leggere

Il ramo di studio è orfano. I riferimenti seguenti puntano al candidato `codex/phase-2-ai` alla revisione `e03d12949`. Per il confronto usare la copia locale aggiornata e annotare la revisione esaminata. Lo stato di integrazione in main va verificato separatamente.

- **Prodotto** · [Visione](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/product-identity-and-north-star.md>) · [Profilo progressivo](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-onboarding-and-profile.md>) · [Contesto e vincoli](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-user-context-and-safety.md>) · [Apprendimento adattivo](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-adaptive-intelligence-and-future-social.md>) · [Dati sensibili e ritiro](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-data-history-and-privacy.md>).
- **Dominio** · [Atlante](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/README.md>) · [Observation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/observation.md>) · [Provenance](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/provenance.md>) · [Evidence](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/evidence.md>) · [Confirmation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/confirmation.md>) · [Criterion / Evaluation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/criterion-evaluation.md>) · [Reconciliation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/reconciliation.md>) · [Temporal Constraint](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/temporal-constraint.md>). Seguire anche le continuazioni dei documenti.
- **Conoscenza e storico** · [Modello logico D](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1.md>) · [Applicabilità e incertezza](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1-part-2.md>) · [Casi TC-R20–TC-R29](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/test-corpus-v1-part-4.md#L223>).
- **Studi precedenti** · [Modello della persona](../04b-user-modeling-and-adaptive-learning.md) · [Fatti personali](../21-personal-facts.md) · [Ciclo della memoria](../31-memory-lifecycle-review.md) · [Adattamento](../32-personal-adaptation.md) · [Prove delle preferenze](../33-preference-evidence.md).

## Casi da seguire fino alle conseguenze

- «Ho studiato inglese per 200 ore», «credo di essere B2» e «ho superato un esame B2». Quale conclusione è giustificata in ciascun caso?
- «Oggi mi sono alzato alle 9» e «di solito mi alzo alle 9». Cosa resta valido domani? Cosa succede dopo una correzione o il ritiro della fonte?
- «Da lunedì passo a 30 minuti». Confrontare una serie quotidiana di Inglese già esistente, una preferenza per i piani futuri e un contesto ambiguo. Distinguere decorrenza, durata, frequenza ed effetti sull’agenda.
- «Sono celiaco». Separare dichiarazione personale, diagnosi verificata, vincolo applicabile e autorizzazione al trattamento. Riconciliare la raccolta ordinaria con le regole specifiche sui dati sensibili prima di proporre il comportamento.
