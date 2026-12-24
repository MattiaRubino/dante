# 45 · Conoscenza personale di DANTE · Disegno di alto livello

[Indice comune](../README.md) · [11 · Confini, classificazione e percorsi di lettura](11-confini.md) · [Riesame dell’integrazione](../47-personal-knowledge-integration/07-revisione.md)

**Riferimento di progetto del candidato · 24 dicembre 2026.** [Autorità delle sezioni e stato delle decisioni](../README.md). Le estensioni restano specifiche di progetto finché qualificate nel 44.

## Cinque approfondimenti collegati

1. [06 · Quali contenuti possono entrare](06-rappresentazione.md) — dati configurabili, tipi, significato e limiti di riuso.
2. [07 · A chi e a cosa si riferiscono](07-identita.md) — omonimi, relazioni, doppioni e separazione.
3. [08 · Quando valgono](08-tempo.md) — cambiamenti, rettifiche, prove disponibili e conflitti.
4. [09 · Che cosa può imparare Dante](09-apprendimento.md) — osservazioni, deduzioni e adattamento.
5. [10 · Come la persona conserva il controllo](10-gestione.md) — trovare, capire, correggere e ritirare.

[Un esempio attraverso tutti e cinque i passaggi](../47-personal-knowledge-integration/05-guida-integrata.md)

## Letture di base

**Per iniziare** · [Come Dante conosce la persona](00-come-funziona.md). Esempi di corsa, libri, studio e correzioni raccontati dal punto di vista della persona.

**Tre ingressi** · [04 · Architettura di acquisizione](04-tre-ingressi.md) · [05 · Confronto tra prodotti, studi e progetti aperti](05-confronto.md)

Mondi, chat e Timeline sono ingressi della conoscenza personale. La provenienza del dato è distinta dall’interfaccia che lo mostra. Gli strumenti dei Mondi sono in progettazione. La lettura di un dato personale da parte di uno strumento rimane una questione distinta e non è autorizzata da questo studio.

[01 · Dominio e dieci famiglie](01-dominio.md) · [02 · Casi, validità, conflitti e oblio](02-decisioni.md) · [03 · Confronti esterni e scelte architetturali](03-riscontri.md)

Per leggere un caso dall’inizio alla fine, partire dagli orari abituali in 02, seguire K02, K04 e K09 nel 46 e confrontare PK07/08/23/33 con l’inventario del 47. Nessuna decisione sulle destinazioni future dei dati è implicita.

**Perimetro.** Specifica della conoscenza personale. Per le capacità applicative e le prove consultare il [registro](../../../workstreams/44-implementation-plan/registro.md#memoria-h09) e le [decisioni ancora aperte](../47-personal-knowledge-integration/03-consegna.md).

[46 · Specifiche tecniche](../46-personal-knowledge-lld/README.md) · [47 · Raccordo con l’AI e piano di integrazione](../47-personal-knowledge-integration/README.md)

## Domanda di progetto

Che cosa sa DANTE di una persona, da dove lo sa, quanto è attendibile, quando vale e per quali scopi può usarlo? La risposta deve essere comprensibile anche mesi dopo, da una chat diversa o dal pianificatore, e deve poter cambiare con la persona.

Studiare caratteristiche personali, conoscenze e competenze, interessi, preferenze, abitudini, vincoli, condizioni temporanee, risorse e disponibilità. Gli esempi servono a verificare il modello. L’elenco delle frasi riconosciute oggi non delimita il dominio.

## Criteri del disegno

1. **Partire dal dominio storico.** Per ogni famiglia identificare il soggetto, chi ha fornito l’informazione, quale parte di DANTE ne governa il significato e cosa rimane incerto. Distinguere le decisioni già accettate dalle questioni rinviate.
2. **Confrontare studi e codice.** Compilare la [matrice del 47](../47-personal-knowledge-integration/README.md) già durante l’analisi. Segnalare le divergenze tra documenti e implementazione, indicando il caso concreto che cambia per la persona. Portare al proprietario le scelte di prodotto aperte.
3. **Progettare il 45.** Descrivere acquisizione, uso tra domini, validità, conflitti, spiegazione, correzione, ritiro e oblio. Motivare le alternative con fonti e casi contrari. Affidare al 46 i contratti tecnici e al 47 la sequenza di integrazione.

## Fonti da leggere

I riferimenti di confronto puntano al candidato `codex/phase-2-ai` alla revisione `e03d12949`. Per il confronto usare la copia locale aggiornata e annotare la revisione esaminata. Lo stato di integrazione in main va verificato separatamente.

- **Prodotto** · [Visione](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/product-identity-and-north-star.md>) · [Profilo progressivo](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-onboarding-and-profile.md>) · [Contesto e vincoli](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-user-context-and-safety.md>) · [Apprendimento adattivo](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-adaptive-intelligence-and-future-social.md>) · [Dati sensibili e ritiro](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/product/v1-data-history-and-privacy.md>).
- **Dominio** · [Atlante](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/README.md>) · [Observation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/observation.md>) · [Provenance](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/provenance.md>) · [Evidence](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/evidence.md>) · [Confirmation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/confirmation.md>) · [Criterion / Evaluation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/criterion-evaluation.md>) · [Reconciliation](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/reconciliation.md>) · [Temporal Constraint](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/temporal-constraint.md>). Seguire anche le continuazioni dei documenti.
- **Conoscenza e storico** · [Modello logico D](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1.md>) · [Applicabilità e incertezza](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1-part-2.md>) · [Casi TC-R20–TC-R29](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/test-corpus-v1-part-4.md#L223>).
- **Studi precedenti** · [Modello della persona](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/04b-user-modeling-and-adaptive-learning.md) · [Fatti personali](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/21-personal-facts.md) · [Ciclo della memoria](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/31-memory-lifecycle-review.md) · [Adattamento](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/32-personal-adaptation.md) · [Prove delle preferenze](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/33-preference-evidence.md).

## Casi da seguire fino alle conseguenze

- «Ho studiato inglese per 200 ore», «credo di essere B2» e «ho superato un esame B2». Quale conclusione è giustificata in ciascun caso?
- «Oggi mi sono alzato alle 9» e «di solito mi alzo alle 9». Cosa resta valido domani? Cosa succede dopo una correzione o il ritiro della fonte?
- «Da lunedì passo a 30 minuti». Confrontare una serie quotidiana di Inglese già esistente, una preferenza per i piani futuri e un contesto ambiguo. Distinguere decorrenza, durata, frequenza ed effetti sull’agenda.
- «Sono celiaco». Separare dichiarazione personale, diagnosi verificata, vincolo applicabile e autorizzazione al trattamento. Riconciliare la raccolta ordinaria con le regole specifiche sui dati sensibili prima di proporre il comportamento.
