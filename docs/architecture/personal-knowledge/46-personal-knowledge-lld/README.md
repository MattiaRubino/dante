# 46 · Conoscenza personale di DANTE · Specifiche tecniche

[Indice comune](../README.md) · [12 · Ammissione](12-ammissione-famiglie.md) · [13 · Regole](13-regole-personali.md) · [14 · Consolidamento e ritiro](14-consolidamento-ritiro.md) · [15 · K43–48, scambi e avanzamento](15-scambi.md) · [PK120–135 e tracciabilità C09](../47-personal-knowledge-integration/07-revisione.md)

**Riferimento di progetto del candidato · 24 dicembre 2026.** [Autorità delle sezioni e stato delle decisioni](../README.md). Le estensioni restano specifiche di progetto finché qualificate nel 44.

**Specifiche aggiuntive** · [K23–26 · Schemi e calcoli](07-schema.md) · [K27–30 · Identità](08-identita.md) · [K31–34 · Tempo](09-tempo.md) · [K35–38 · Apprendimento](10-apprendimento.md) · [K39–42 · Controlli e interfaccia](11-gestione.md)

[PK70–119 · Scenari trasversali e risultati attesi](../47-personal-knowledge-integration/06-prove.md) · [Tracciabilità e criteri di integrazione](../47-personal-knowledge-integration/05-guida-integrata.md)

**Acquisizione** · [04 · K13–K22, ingressi e riconciliazione](04-acquisizione.md) · [05 · Persistenza, lettori e ripresa](05-persistenza-ingressi.md) · [06 · Casi PK34–69](06-casi-ingressi.md)

La specifica complessiva comprende 48 contratti K e 135 casi PK proposti. Leggere K01–12 come base comune. K13–22 specializzano il comportamento per i tre ingressi. K23–42 trattano schema, identità, tempo, apprendimento e gestione. K43–48 collegano acquisizione, titolarità e letture. I dieci paragrafi C09 trasferiti dal 43 mantengono la numerazione originaria. I casi riferiti ai Mondi sono requisiti per uno strumento futuro.

[01 · Contratti K01–K12](01-contratti.md) · [02 · PostgreSQL e storico](02-postgresql.md) · [03 · Casi PK01–PK33](03-accettazione.md)

Le strutture aggiuntive sono proposte condizionate a un bisogno dimostrato e alle decisioni del 47. I casi sono specifiche, senza esecuzione.

**Riferimenti del mandato.** [45 · Mandato e fonti](../45-personal-knowledge-hld/README.md) · [47 · Integrazione](../47-personal-knowledge-integration/README.md)

Per ogni famiglia definita nel 45, descrivere un percorso completo dalla fonte alla decisione che usa l’informazione. Indicare il componente responsabile, i dati conservati e il comportamento quando le prove cambiano o vengono meno.

## Copertura richiesta dai contratti

- Identità della persona e della fonte, ambito, stato materiale, provenienza e controlli di accesso.
- Tempo di validità, momento di acquisizione, accettazione e superamento. Distinguere correzione di una rilevazione, nuova rilevazione e cambiamento effettivo.
- Dichiarazioni, osservazioni, deduzioni e prove indipendenti. Spiegare come gestire disaccordo, dati mancanti e applicabilità incerta.
- Lettura per scopo, aggiornamenti concorrenti, ripetizione della stessa richiesta, ritiro delle fonti, invalidazione e ricostruzione delle viste derivate.
- Persistenza PostgreSQL, chiavi, vincoli, indici, migrazione e costi di lettura su uno storico pluriennale. Definire casi di accettazione e risultati attesi.

## Punto di partenza tecnico

Confrontare [Dictionary e migrazioni](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/README.md>) con [dati personali nel 43](../../ai/43-low-level-design/dati-personali.md), [ammissione](../../ai/43-low-level-design/09-ammissione.md), [regole](../../ai/43-low-level-design/09-regole.md), [consolidamento](../../ai/43-low-level-design/09-consolidamento.md) e [controlli](../../ai/43-low-level-design/09-controllo.md).

Esaminare come gli obiettivi collegano `observation`, `temporal_objective_observation`, valutazione e storico nella [migrazione 125](<https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/migrations/versions/20261008_125_b14_objective_corrections.py#L484>). Confrontare poi `account_profile`, `temporal_constraint`, `activity_preference`, `memory_support` e `account_application_context.declaration_control` con i rispettivi percorsi di lettura e scrittura.

Il modello logico richiede che la vista della conoscenza sia riconducibile alle fonti tipizzate. Evitare di introdurre un archivio universale di fatti o di attribuire a una sintesi AI l’autorità della fonte. Motivare ogni eventuale estensione dello schema con un caso che le strutture esistenti non coprono.
